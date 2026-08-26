"""
Airtable: de un CSV suelto a un CRM con seguimiento.

DOS CANALES, DOS TABLAS
Un negocio local y un director de empresa no se trabajan igual, así que no
comparten tabla. A una barbería le mandas un audio por WhatsApp; a un CEO le
mandas un email y antes una invitación. Meter los dos en la misma tabla obliga
a dejar media hoja en blanco en cada fila.

    Tabla "WhatsApp"    7 columnas   negocios locales
    Tabla "LinkedIn"   11 columnas   decisores: cargo, empresa, perfil, calidad del email

Las dos viven en la misma base, así que el alumno solo configura una vez. Puede
crear una hoy y la otra dentro de un mes: `cazador airtable crear whatsapp` y
`cazador airtable crear linkedin` son independientes y no se pisan.

Son tablas cortas a propósito. El CSV se lo lleva todo; aquí solo va lo que
te hace tomar una decisión. Ver más abajo la regla para añadir columnas.

TODO ES IDEMPOTENTE
Si la base ya existe se reutiliza. Si la tabla ya existe se reutiliza y solo se
añaden los campos que falten. Si un lead ya está, no se duplica. Se puede
ejecutar mil veces seguidas sin romper nada.
"""

import time

import httpx

from . import entorno

API = "https://api.airtable.com/v0"
META = f"{API}/meta"

# Los permisos que necesita el token. Se comprueban ANTES de tocar nada: un 403
# pelado de Airtable es el error que más tiempo hace perder de todo el proyecto.
SCOPES = ["data.records:read", "data.records:write",
          "schema.bases:read", "schema.bases:write"]

BASE_POR_DEFECTO = "Cazador — Leads"

# --------------------------------------------------------------------- estados

# Las 8 etapas del usuario, más "No contactado" al principio: un lead recién
# cazado no es lo mismo que uno al que escribiste y no te contestó.
ESTADOS_WHATSAPP = [
    "No contactado", "No respondió", "Primer mensaje enviado", "Audio enviado",
    "Loom enviado", "Respondió", "Interesado", "Reunión agendada",
    "Cerrado / No interesado",
]

# En frío por email el ciclo arranca distinto (invitación, secuencia), pero de
# "Respondió" en adelante se piensa igual que en WhatsApp a propósito: así las
# dos tablas se leen con la misma cabeza.
ESTADOS_LINKEDIN = [
    "No contactado", "Invitación enviada", "Primer email enviado",
    "Seguimiento enviado", "Loom enviado", "Respondió", "Interesado",
    "Reunión agendada", "Cerrado / No interesado",
]


def _sel(opciones):
    return {"choices": [{"name": o} for o in opciones]}


# --------------------------------------------------------------------- esquemas

# (nombre, tipo, opciones). El orden es el de las columnas en Airtable: de lo
# que más se mira a lo que menos.
#
# LA REGLA PARA AÑADIR UNA COLUMNA AQUÍ
# Que cambie lo que haces a continuación. Si solo sirve para consultarla algún
# día, no va en la tabla: va en el CSV, que lleva todo. Una tabla de
# prospección con treinta columnas se convierte en una que no abre nadie.
#
# Fuera quedaron, y por qué:
#   dirección, categoría, teléfono fijo  no los usas para escribir
#   rating       parece señal y no lo es: 4.9 = les va bien (menos necesidad),
#                3.2 = les va mal (menos presupuesto). No decide nada. Como
#                filtro al scrapear sí sirve; como columna, no.
#   ciudad, nicho, fuente, tags   no cambian lo que haces a continuación
#   confianza    va en el CSV, que es donde se ordena antes de importar
#
# Todo eso sigue estando en el CSV y en el JSON de cada caza, que no recortan
# nada. Aquí solo va lo que se mira mientras se trabaja la lista.

# Estas son exactamente las columnas que el autor ya usaba en producción, con
# sus mismos nombres. No se tocan: llevan campañas reales encima y funcionan.
CAMPOS_WHATSAPP = [
    ("Nombre",              "singleLineText", None),
    ("Correo",              "email",          None),
    ("WhatsApp",            "phoneNumber",    None),
    ("Sitio Web",           "url",            None),
    ("Estado",              "singleSelect",   _sel(ESTADOS_WHATSAPP)),
    ("N° follow-ups",       "number",         {"precision": 0}),
    ("Próximo seguimiento", "date",           {"dateFormat": {"name": "iso"}}),
]

# El mismo esqueleto que la de WhatsApp, más lo que solo tiene sentido aquí.
CAMPOS_LINKEDIN = [
    ("Nombre",              "singleLineText", None),
    ("Cargo",               "singleLineText", None),
    ("Empresa",             "singleLineText", None),
    ("Perfil LinkedIn",     "url",            None),
    ("Correo",              "email",          None),
    # La más importante y la que casi nadie pone: mandar a un 'risky' te quema
    # la reputación del dominio. A los 'valid' se les escribe; los 'risky' se
    # verifican aparte antes de gastar un envío en ellos.
    ("Calidad email",       "singleSelect",   _sel(["valid", "risky", "invalid", "sin email"])),
    # Aquí sí van el asunto y el cuerpo, porque un email los necesita y no hay
    # ningún enlace que los lleve, al contrario que en WhatsApp.
    #
    # El titular y el «sobre» del perfil NO están: la personalización tiene que
    # acabar dentro de «Primer mensaje», no quedarse como materia prima en una
    # columna. El titular además suele repetir el cargo o ser humo, y el perfil
    # está a un clic. Los dos siguen en el CSV para quien quiera hilar fino.
    ("Asunto",              "singleLineText", None),
    ("Primer mensaje",      "multilineText",  None),
    ("Estado",              "singleSelect",   _sel(ESTADOS_LINKEDIN)),
    ("N° follow-ups",       "number",         {"precision": 0}),
    ("Próximo seguimiento", "date",           {"dateFormat": {"name": "iso"}}),
]

CANALES = {
    "whatsapp": {
        "tabla": "WhatsApp",
        "campos": CAMPOS_WHATSAPP,
        "var_tabla": "AIRTABLE_TABLA_WHATSAPP",
        "dedup": ("WhatsApp", "Correo"),
        "titulo": "negocios locales con WhatsApp",
    },
    "linkedin": {
        "tabla": "LinkedIn",
        "campos": CAMPOS_LINKEDIN,
        "var_tabla": "AIRTABLE_TABLA_LINKEDIN",
        "dedup": ("Correo", "Perfil LinkedIn"),
        "titulo": "decisores con email verificado",
    },
}


class ErrorAirtable(Exception):
    """Algo que el alumno puede arreglar. El mensaje ya viene explicado."""


def _cab() -> dict:
    pat = entorno.clave("AIRTABLE_PAT")
    if not pat:
        raise ErrorAirtable(
            "No tienes configurado el token de Airtable.\n"
            "   Ejecuta:  python cazador.py configurar"
        )
    return {"Authorization": f"Bearer {pat}", "Content-Type": "application/json"}


def _pedir(metodo: str, url: str, **kw):
    """Una llamada a Airtable, con reintento si nos limitan el ritmo."""
    for intento in range(3):
        r = httpx.request(metodo, url, headers=_cab(), timeout=45, **kw)
        if r.status_code == 429:
            time.sleep(2 ** intento)
            continue
        return r
    return r


# ------------------------------------------------------------------- preflight

def comprobar() -> dict:
    """
    Valida el token antes de tocar nada.

    Ojo: /meta/whoami NO siempre devuelve la lista de scopes — depende de cómo
    se creara el token. Cuando no la devuelve no podemos afirmar que falte
    nada, así que en vez de inventarnos un diagnóstico probamos lo único que
    de verdad sabemos: si /meta/bases responde, hay permiso de lectura de
    esquema. Lo demás se sabrá al crear la tabla, y para eso el error de
    creación ya explica qué hacer.

    Devuelve {"usuario", "scopes", "faltan", "comprobable", "bases"}.
    """
    r = _pedir("GET", f"{META}/whoami")
    if r.status_code in (401, 403):
        raise ErrorAirtable(
            "Tu token de Airtable no es válido o ha caducado.\n"
            "   Crea uno nuevo en https://airtable.com/create/tokens\n"
            "   y vuelve a ejecutar:  python cazador.py configurar"
        )
    if r.status_code != 200:
        raise ErrorAirtable(f"Airtable respondió {r.status_code} al comprobar el token.")

    datos = r.json()
    concedidos = datos.get("scopes") or []
    comprobable = bool(concedidos)

    rb = _pedir("GET", f"{META}/bases")
    if rb.status_code in (401, 403):
        raise ErrorAirtable(
            "Tu token es válido, pero no puede ver ninguna base.\n\n"
            "   Casi siempre es el bloque «Access», que se salta todo el mundo:\n"
            "   los «Scopes» dicen QUÉ puede hacer el token y «Access» dice DÓNDE.\n"
            "   Hay que rellenar los dos.\n\n"
            "     1. https://airtable.com/create/tokens\n"
            "     2. Pulsa sobre tu token (no crees uno nuevo).\n"
            "     3. En «Access» pulsa «+ Add a base» y elige tu base,\n"
            "        o «All current and future bases...» para todas.\n"
            "     4. «Save changes» y vuelve aquí."
        )
    bases = rb.json().get("bases", []) if rb.status_code == 200 else []

    faltan = [s for s in SCOPES if s not in concedidos] if comprobable else []
    return {"usuario": datos.get("id", ""), "scopes": concedidos,
            "faltan": faltan, "comprobable": comprobable, "bases": bases}


def bases_escribibles(bases: list[dict]) -> list[dict]:
    """Las bases donde el token puede crear tablas."""
    return [b for b in bases if b.get("permissionLevel") in ("create", "edit", "owner")]


def _explicar_permisos(faltan: list[str]) -> str:
    lineas = [
        "A tu token de Airtable le faltan permisos.",
        "",
        "   Le falta:",
    ]
    lineas += [f"     {s}" for s in faltan]
    lineas += [
        "",
        "   Arreglarlo son 60 segundos:",
        "     1. Abre https://airtable.com/create/tokens",
        "     2. Pulsa sobre tu token (no crees uno nuevo).",
        "     3. En «Scopes» añade los de arriba, uno por uno.",
        "     4. En «Access» pulsa «+ Add a base» y elige",
        "        «All current and future bases in all current and future workspaces».",
        "        <- Este paso se lo salta casi todo el mundo. Sin él el token no ve nada.",
        "     5. «Save changes» y vuelve aquí.",
    ]
    return "\n".join(lineas)


# ------------------------------------------------------------------------ base

def _tablas_de(base_id: str):
    r = _pedir("GET", f"{META}/bases/{base_id}/tables")
    if r.status_code == 200:
        return r.json().get("tables", [])
    return None


def _crear_base(nombre: str, workspace_id: str, primera_tabla: dict) -> str:
    r = _pedir("POST", f"{META}/bases", json={
        "name": nombre, "workspaceId": workspace_id, "tables": [primera_tabla],
    })
    if r.status_code != 200:
        raise ErrorAirtable(
            f"No pude crear la base ({r.status_code}).\n"
            f"   {r.text[:200]}\n\n"
            "   Alternativa que siempre funciona: crea tú la base a mano en\n"
            "   airtable.com (2 clics), copia su id de la URL (empieza por 'app')\n"
            "   y ejecuta:  python cazador.py airtable crear <canal> --base appXXXX"
        )
    return r.json()["id"]


def _workspace() -> str:
    """
    El workspaceId es donde se atasca todo el mundo: Airtable no siempre lo
    expone por API. Si no lo encontramos, se lo pedimos enseñándole dónde está.
    """
    guardado = entorno.clave("AIRTABLE_WORKSPACE_ID")
    if guardado:
        return guardado
    r = _pedir("GET", f"{META}/workspaces")
    if r.status_code == 200:
        ws = r.json().get("workspaces") or []
        if ws:
            entorno.guardar({"AIRTABLE_WORKSPACE_ID": ws[0]["id"]})
            return ws[0]["id"]
    raise ErrorAirtable(
        "No he podido averiguar tu workspace de Airtable.\n\n"
        "   Dos salidas, las dos rápidas:\n"
        "     a) Abre airtable.com, entra en tu workspace y copia de la URL el\n"
        "        trozo que empieza por 'wsp'. Ponlo en tu .env como\n"
        "        AIRTABLE_WORKSPACE_ID=wspXXXXXXXX\n"
        "     b) O crea tú la base a mano (2 clics) y pásame su id:\n"
        "        python cazador.py airtable crear <canal> --base appXXXXXXXX"
    )


def _definicion(canal: str) -> dict:
    cfg = CANALES[canal]
    campos = []
    for nombre, tipo, opciones in cfg["campos"]:
        campo = {"name": nombre, "type": tipo}
        if opciones:
            campo["options"] = opciones
        campos.append(campo)
    return {"name": cfg["tabla"], "fields": campos}


def asegurar(canal: str, base_id: str = "", log=print) -> tuple[str, str]:
    """
    Deja lista la base y la tabla del canal. Devuelve (base_id, tabla_id).
    Se puede llamar mil veces: no duplica nada.
    """
    if canal not in CANALES:
        raise ErrorAirtable(f"Canal desconocido: {canal}. Usa 'whatsapp' o 'linkedin'.")
    cfg = CANALES[canal]

    info = comprobar()
    if info["faltan"]:
        raise ErrorAirtable(_explicar_permisos(info["faltan"]))

    base_id = base_id or entorno.clave("AIRTABLE_BASE_ID")
    tablas = _tablas_de(base_id) if base_id else None

    if tablas is None:
        if base_id:
            log(f"  ! La base {base_id} ya no existe o no tienes acceso.")

        # Crear una base desde la API exige permisos sobre el WORKSPACE que un
        # token normal no trae, así que ni lo intentamos primero: lo habitual
        # es reutilizar una base que ya existe y crear dentro nuestra tabla.
        # Para lo que necesitamos, da igual de quién sea la base.
        candidatas = bases_escribibles(info["bases"])

        if len(candidatas) == 1:
            base_id = candidatas[0]["id"]
            log(f"  Usaré tu base «{candidatas[0]['name']}».")
        elif len(candidatas) > 1:
            listado = "\n".join(f"       {b['id']}   {b['name']}" for b in candidatas)
            raise ErrorAirtable(
                "Tienes varias bases y no sé en cuál quieres la tabla:\n\n"
                f"{listado}\n\n"
                "   Dime cuál:\n"
                f"       python cazador.py airtable crear {canal} --base <el id>"
            )
        else:
            # Ninguna base a la vista. Último intento: crearla nosotros.
            try:
                base_id = _crear_base(BASE_POR_DEFECTO, _workspace(), _definicion(canal))
                log(f"  Base «{BASE_POR_DEFECTO}» creada.")
            except ErrorAirtable:
                raise ErrorAirtable(
                    "No tienes ninguna base donde escribir, y crear una desde\n"
                    "   aquí necesita permisos que los tokens normales no traen.\n\n"
                    "   Créala tú, son dos clics:\n"
                    "     1. Entra en https://airtable.com y pulsa «Create a base».\n"
                    "        Llámala como quieras, da igual: yo solo creo la tabla.\n"
                    "     2. Copia de la URL el trozo que empieza por «app»:\n"
                    "        airtable.com/appXXXXXXXXXXXX/...\n"
                    "     3. En https://airtable.com/create/tokens, en «Access»,\n"
                    "        añade esa base a tu token.\n"
                    "     4. Vuelve y ejecuta:\n"
                    f"          python cazador.py airtable crear {canal} --base appXXXXXXXXXXXX"
                )
        entorno.guardar({"AIRTABLE_BASE_ID": base_id})
        tablas = _tablas_de(base_id) or []

    existente = next((t for t in tablas if t["name"] == cfg["tabla"]), None)

    if existente is None:
        log(f"  Creando la tabla «{cfg['tabla']}» ({cfg['titulo']})...")
        r = _pedir("POST", f"{META}/bases/{base_id}/tables", json=_definicion(canal))
        if r.status_code != 200:
            raise ErrorAirtable(f"No pude crear la tabla ({r.status_code}): {r.text[:200]}")
        tabla_id = r.json()["id"]
        log(f"  {len(cfg['campos'])} campos creados.")
    else:
        tabla_id = existente["id"]
        tenia = {f["name"] for f in existente.get("fields", [])}
        nuevos = [c for c in cfg["campos"] if c[0] not in tenia]
        for nombre, tipo, opciones in nuevos:
            campo = {"name": nombre, "type": tipo}
            if opciones:
                campo["options"] = opciones
            _pedir("POST", f"{META}/bases/{base_id}/tables/{tabla_id}/fields", json=campo)
        if nuevos:
            log(f"  La tabla «{cfg['tabla']}» ya existía. Le he añadido "
                f"{len(nuevos)} campos que faltaban.")
        else:
            log(f"  La tabla «{cfg['tabla']}» ya existía y está completa. No toco nada.")

    entorno.guardar({"AIRTABLE_BASE_ID": base_id, cfg["var_tabla"]: cfg["tabla"]})
    return base_id, tabla_id


def url_tabla(base_id: str, tabla_id: str) -> str:
    return f"https://airtable.com/{base_id}/{tabla_id}"


# -------------------------------------------------------------------- registros

def _texto(valor, limite: int = 0) -> str:
    s = "" if valor is None else str(valor).strip()
    return s[:limite] if limite and len(s) > limite else s


def registro(canal: str, lead: dict) -> dict:
    """Traduce un lead nuestro a los campos de la tabla del canal."""
    if canal == "whatsapp":
        campos = {
            "Nombre": _texto(lead.get("nombre")),
            "Correo": _texto(lead.get("email")),
            "WhatsApp": _texto(lead.get("whatsapp")),
            "Sitio Web": _texto(lead.get("web")),
            "Estado": "No contactado",
            "N° follow-ups": 0,
        }
    else:
        campos = {
            "Nombre": _texto(lead.get("nombre")),
            "Cargo": _texto(lead.get("cargo"), 250),
            "Empresa": _texto(lead.get("empresa"), 250),
            "Perfil LinkedIn": _texto(lead.get("linkedin_url")),
            "Correo": _texto(lead.get("email")),
            "Calidad email": _texto(lead.get("email_calidad")) or "sin email",
            "Asunto": _texto(lead.get("asunto"), 250),
            "Primer mensaje": _texto(lead.get("mensaje")),
            "Estado": "No contactado",
            "N° follow-ups": 0,
        }
    return {k: v for k, v in campos.items() if v not in (None, "")}


def _ya_estan(base_id: str, tabla: str, canal: str) -> set:
    """Lee las claves de deduplicación que ya hay, sin traerse la base entera."""
    cfg = CANALES[canal]
    vistos, offset = set(), None
    while True:
        params = {"pageSize": 100}
        for i, campo in enumerate(cfg["dedup"]):
            params[f"fields[{i}]"] = campo
        if offset:
            params["offset"] = offset
        r = _pedir("GET", f"{API}/{base_id}/{tabla}", params=params)
        if r.status_code != 200:
            break
        datos = r.json()
        for reg in datos.get("records", []):
            for campo in cfg["dedup"]:
                valor = (reg.get("fields", {}).get(campo) or "").strip().lower()
                if valor:
                    vistos.add(valor)
        offset = datos.get("offset")
        if not offset:
            break
    return vistos


def subir(canal: str, leads: list[dict], base_id: str = "", log=print) -> dict:
    """
    Sube los leads a la tabla del canal, saltándose los que ya estaban.
    Devuelve {"nuevos": n, "repetidos": n, "errores": n}.
    """
    cfg = CANALES[canal]
    base_id = base_id or entorno.clave("AIRTABLE_BASE_ID")
    if not base_id:
        raise ErrorAirtable(
            "No hay ninguna base configurada.\n"
            f"   Ejecuta:  python cazador.py airtable crear {canal}"
        )
    tabla = cfg["tabla"]

    vistos = _ya_estan(base_id, tabla, canal)
    pendientes, repetidos = [], 0
    for l in leads:
        reg = registro(canal, l)
        claves = [(reg.get(c) or "").strip().lower() for c in cfg["dedup"]]
        claves = [c for c in claves if c]
        if any(c in vistos for c in claves):
            repetidos += 1
            continue
        vistos.update(claves)
        pendientes.append({"fields": reg})

    nuevos = errores = 0
    for i in range(0, len(pendientes), 10):
        lote = pendientes[i:i + 10]
        r = _pedir("POST", f"{API}/{base_id}/{tabla}",
                   json={"records": lote, "typecast": True})
        if r.status_code == 200:
            nuevos += len(lote)
        else:
            errores += len(lote)
            if errores == len(lote):     # solo avisamos del primer fallo
                log(f"  ! Airtable rechazó un lote ({r.status_code}): {r.text[:160]}")
        time.sleep(0.25)

    log(f"  Airtable    {nuevos} nuevos · {repetidos} ya estaban"
        + (f" · {errores} con error" if errores else ""))
    return {"nuevos": nuevos, "repetidos": repetidos, "errores": errores}
