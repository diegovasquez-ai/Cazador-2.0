"""
LinkedIn a través de Apify: las personas que deciden, no los negocios.

Este es el único módulo que cuesta dinero. Todo lo demás en El Cazador es
gratis. Por eso aquí no se llama a nadie sin pasar antes por cazador/coste.py.

DOS PASOS, Y EL ORDEN IMPORTA
  1. BUSCAR   harvestapi/linkedin-profile-search   modo Short, barato.
              Devuelve nombre, cargo, empresa y ciudad de cada perfil.
  2. FILTRAR  aquí, en local y gratis. Descartamos por cargo lo que no encaje.
  3. ENRIQUECER  harvestapi/linkedin-profile-scraper  con búsqueda de email.
              Solo sobre los que pasaron el filtro.

Enriquecer solo lo filtrado es lo que hace esto barato: buscar cuesta $0,004
por perfil y enriquecer con email $0,010. Si de 25 perfiles te sirven 9, pagas
por 9 emails, no por 25.

OJO CON LA URL EN MODO SHORT
La búsqueda devuelve linkedinUrl con el id ofuscado (/in/ACwAAAZ2gCMB...).
La dirección legible sale al enriquecer. No es un problema: el id sirve como
entrada del segundo actor.
"""

import json
import time
from pathlib import Path

import httpx

from .. import coste, entorno, lead

BUSCAR = "harvestapi~linkedin-profile-search"
ENRIQUECER = "harvestapi~linkedin-profile-scraper"
API = "https://api.apify.com/v2"

MODO_ENRIQUECER_EMAIL = "Profile details + email search ($10 per 1k)"
MODO_ENRIQUECER_SIN = "Profile details no email ($4 per 1k)"

# Sectores más pedidos, para no obligar al alumno a buscar códigos numéricos.
# La lista completa está en docs/03-linkedin.md
SECTORES = {
    "inmobiliaria": ["44", "1770"],
    "inmobiliario": ["44", "1770"],
    "construccion": ["48", "408"],
    "construcción": ["48", "408"],
    "software": ["4"],
    "tecnologia": ["4", "6"],
    "tecnología": ["4", "6"],
    "marketing": ["1862"],
    "publicidad": ["1862"],
    "salud": ["14"],
    "educacion": ["68"],
    "educación": ["68"],
    "hosteleria": ["31"],
    "hostelería": ["31"],
    "restaurantes": ["32"],
    "legal": ["9", "10"],
    "finanzas": ["43", "45"],
    "logistica": ["116"],
    "logística": ["116"],
    "retail": ["27"],
    "gimnasio": ["124"],
    "fitness": ["124"],
}

# Niveles de responsabilidad, por si quieren afinar sin mirar la tabla.
SENIORITY = {
    "director": "220",
    "vp": "300",
    "cxo": "310",
    "ceo": "310",
    "propietario": "320",
    "socio": "320",
    "senior": "120",
}


class ErrorApify(Exception):
    """Algo que el alumno puede arreglar. El mensaje ya viene explicado."""


def _token() -> str:
    t = entorno.clave("APIFY_TOKEN")
    if not t:
        raise ErrorApify(
            "Para buscar en LinkedIn necesitas una cuenta de Apify.\n\n"
            "   Es gratis y regalan $5 al mes (unos 357 leads con email):\n"
            "     1. https://console.apify.com/sign-up   (sin tarjeta)\n"
            "     2. Tu avatar -> Settings -> API & Integrations\n"
            "     3. Copia el «Personal API token» (empieza por apify_api_)\n\n"
            "   Luego ejecuta:  python cazador.py configurar\n\n"
            "   No he gastado nada."
        )
    return t


def saldo() -> float | None:
    """Cuánto le queda al usuario este mes. None si no se puede saber."""
    try:
        r = httpx.get(f"{API}/users/me/limits", params={"token": _token()}, timeout=20)
        if r.status_code != 200:
            return None
        d = r.json().get("data", {})
        tope = (d.get("limits") or {}).get("maxMonthlyUsageUsd")
        gastado = (d.get("current") or {}).get("monthlyUsageUsd")
        if tope is None:
            return None
        return max(0.0, float(tope) - float(gastado or 0))
    except Exception:
        return None


# Apify no acepta runs con un techo de gasto por debajo de esto.
MINIMO_APIFY = 0.10


def _correr(actor: str, entrada: dict, techo: float | None = None) -> list:
    """
    Lanza un actor y espera su resultado.

    El techo va en la URL como maxTotalChargeUsd a propósito: así quien corta
    el gasto es Apify y no nuestro código. Si tuviéramos un bug aquí dentro, el
    gasto seguiría acotado por la plataforma.

    Ojo: Apify rechaza el run si el techo baja de $0.10, así que se sube a ese
    mínimo. No significa que se gaste: solo pagas lo que produzca.
    """
    params = {"token": _token()}
    if techo is not None:
        params["maxTotalChargeUsd"] = f"{max(techo, MINIMO_APIFY):.2f}"
    try:
        r = httpx.post(f"{API}/acts/{actor}/run-sync-get-dataset-items",
                       params=params, json=entrada, timeout=300)
    except httpx.TimeoutException:
        raise ErrorApify(
            "La búsqueda tardó demasiado y he cortado.\n"
            "   Prueba con menos resultados (--limite 10) o sin email (--sin-email).\n"
            "   Revisa en https://console.apify.com si el proceso llegó a cobrarse."
        )
    except Exception as e:
        raise ErrorApify(f"No pude hablar con Apify ({type(e).__name__}).")

    if r.status_code in (401, 403):
        raise ErrorApify(
            "Tu APIFY_TOKEN no es válido.\n"
            "   Cópialo otra vez de https://console.apify.com/settings/integrations\n"
            "   y ejecuta:  python cazador.py configurar\n\n"
            "   No he gastado nada."
        )
    if r.status_code == 402 or "hard limit" in r.text.lower():
        queda = saldo()
        extra = f"\n   Te quedan ${queda:.2f}." if queda is not None else ""
        raise ErrorApify(
            "Te has quedado sin crédito de Apify este mes." + extra + "\n\n"
            "   Tres salidas:\n"
            "     1. Baja el --limite y vuelve a intentarlo.\n"
            "     2. Espera al reinicio mensual (el plan gratis da $5).\n"
            "     3. Añade saldo en https://console.apify.com/billing\n\n"
            "   Mientras tanto, los negocios locales siguen siendo gratis:\n"
            "       python cazador.py -n inmobiliarias -c Madrid"
        )
    if r.status_code >= 400:
        raise ErrorApify(f"Apify respondió {r.status_code}: {r.text[:200]}")
    try:
        return r.json()
    except Exception:
        return []


def diagnosticar(actor: str) -> str:
    """
    Por qué una búsqueda ha vuelto vacía.

    Apify devuelve 201 y una lista vacía tanto si de verdad no hay perfiles
    como si le ha pasado algo (has topado el límite de runs del plan gratis, se
    ha quedado sin presupuesto...). Sin esto le diríamos al usuario "ningún
    perfil coincide" y se pondría a cambiar filtros para nada.

    Solo se llama cuando ya ha salido vacío, así que no cuesta nada en el
    camino feliz.
    """
    try:
        # El id del actor va con tilde en la URL: es la convención de Apify
        # para "usuario~actor". Cambiarla por una barra rompe la ruta.
        r = httpx.get(f"{API}/acts/{actor}/runs",
                      params={"token": _token(), "limit": 1, "desc": "1"}, timeout=20)
        if r.status_code != 200:
            return ""
        runs = r.json().get("data", {}).get("items") or []
        if not runs:
            return ""
        d = httpx.get(f"{API}/actor-runs/{runs[0]['id']}",
                      params={"token": _token()}, timeout=20).json().get("data", {})
        mensaje = (d.get("statusMessage") or "").lower()
    except Exception:
        return ""

    if "run limit" in mensaje:
        return (
            "Has agotado las ejecuciones gratuitas de este actor.\n\n"
            "   No es culpa de tus filtros: la búsqueda estaba bien. El actor\n"
            "   de LinkedIn permite 10 ejecuciones EN TOTAL a las cuentas\n"
            "   gratuitas de Apify. Es un tope del desarrollador del actor.\n\n"
            "   ESPERAR NO SIRVE: no se reinicia ni cada día ni cada mes.\n\n"
            "   Qué hacer\n"
            "     1. Pasa tu cuenta de Apify a un plan de pago:\n"
            "        https://console.apify.com/billing\n"
            "     2. O usa otra cuenta de Apify, con sus 10 ejecuciones.\n\n"
            "   El otro canal sigue siendo gratis e ilimitado:\n"
            "       python cazador.py -n inmobiliarias -c Madrid"
        )
    if "max charge" in mensaje:
        return (
            "Apify ha parado la búsqueda al llegar a su techo de gasto.\n\n"
            "   Sube el --presupuesto o baja el --limite y vuelve a intentarlo."
        )
    if mensaje:
        return f"Apify paró la búsqueda: {d.get('statusMessage')}"
    return ""


def _entrada_busqueda(cargos, ciudad, sector, seniority, empleados,
                      limite, consulta, cambio_reciente) -> dict:
    entrada = {
        "profileScraperMode": "Short",
        "maxItems": limite,
        "takePages": coste.paginas_para(limite),
    }
    # searchQuery es texto libre que LinkedIn busca por TODO el perfil, y se
    # suma a los demás filtros. Meter aquí el cargo cuando ya va en
    # currentJobTitles sobre-restringe tanto que devuelve cero resultados sin
    # avisar de nada. Aquí va el sector, o lo que escriba el usuario. Nunca el
    # cargo.
    if consulta:
        entrada["searchQuery"] = consulta
    elif sector:
        entrada["searchQuery"] = sector

    if cargos:
        entrada["currentJobTitles"] = cargos
    if ciudad:
        entrada["locations"] = [ciudad]
    if sector:
        ids = SECTORES.get(sector.lower().strip())
        if not ids and sector.isdigit():
            ids = [sector]
        if ids:
            entrada["industryIds"] = ids
    if seniority:
        ids = [SENIORITY.get(s.lower().strip(), s) for s in seniority]
        entrada["seniorityLevelIds"] = [i for i in ids if i]
    if empleados:
        entrada["companyHeadcount"] = empleados
    if cambio_reciente:
        entrada["recentlyChangedJobs"] = True
    return entrada


def _de_busqueda(p: dict) -> dict:
    """Un resultado del paso 1 (modo Short) a lead nuestro."""
    pos = (p.get("currentPositions") or [{}])[0]
    nombre = f"{p.get('firstName','')} {p.get('lastName','')}".strip()
    return lead.nuevo(
        tipo=lead.PERSONA,
        nombre=nombre,
        cargo=(pos.get("title") or "").strip(),
        empresa=(pos.get("companyName") or "").strip(),
        linkedin_id=p.get("id", ""),
        linkedin_url=p.get("linkedinUrl", ""),
        ciudad=((p.get("location") or {}).get("linkedinText") or "").strip(),
        fuente="linkedin",
    )


def _de_perfil(p: dict, base: dict) -> dict:
    """Fusiona el perfil enriquecido (paso 3) sobre lo que ya teníamos."""
    pos = (p.get("currentPosition") or [{}])[0]
    correos = p.get("emails") or []
    mejor = max(correos, key=lambda e: e.get("qualityScore", 0)) if correos else {}
    webs = p.get("companyWebsites") or []

    salida = dict(base)
    salida.update({
        "nombre": f"{p.get('firstName','')} {p.get('lastName','')}".strip() or base.get("nombre", ""),
        "cargo": (pos.get("position") or base.get("cargo") or "").strip(),
        "empresa": (pos.get("companyName") or base.get("empresa") or "").strip(),
        "linkedin_url": p.get("linkedinUrl") or base.get("linkedin_url", ""),
        "linkedin_id": p.get("id") or base.get("linkedin_id", ""),
        "email": mejor.get("email", ""),
        "email_calidad": mejor.get("status", "") or ("sin email" if not correos else ""),
        "email_calidad_score": mejor.get("qualityScore", ""),
        "titular": (p.get("headline") or "").strip(),
        "sobre": (p.get("about") or "").strip(),
        "empresa_linkedin": pos.get("companyLinkedinUrl", ""),
        "web": webs[0].get("url", "") if webs else "",
        "ciudad": ((p.get("location") or {}).get("linkedinText") or base.get("ciudad", "")).strip(),
        "antiguedad": pos.get("duration", ""),
        "seguidores": p.get("followerCount", ""),
        "contactos": p.get("connectionsCount", ""),
        "tipo": lead.PERSONA,
        "fuente": "linkedin",
    })
    return salida


def _pasa_filtro(l: dict, palabras: list[str]) -> bool:
    if not palabras:
        return True
    texto = f"{l.get('cargo','')} {l.get('empresa','')}".lower()
    return any(p.strip().lower() in texto for p in palabras if p.strip())


def buscar(cargos: list[str], ciudad: str = "", sector: str = "",
           seniority: list[str] | None = None, empleados: list[str] | None = None,
           limite: int = 25, consulta: str = "", con_email: bool = True,
           filtrar_cargo: list[str] | None = None, solo_buscar: bool = False,
           presupuesto: float | None = None, cambio_reciente: bool = False,
           sin_tope: bool = False, nicho: str = "", log=print,
           entrada_usuario=input) -> list[dict]:
    """
    El canal completo: buscar, filtrar y enriquecer. Devuelve leads tipo persona.

    Lanza coste.Cancelado si el usuario dice que no (o si no hay forma de
    preguntarle y no puso --presupuesto). En ese caso no se ha gastado nada.
    """
    _token()

    # La primera vez se capa, para que el alumno vea qué devuelve antes de gastar.
    if not sin_tope and coste.es_primera_vez() and limite > coste.TOPE_PRIMERA_VEZ:
        log(f"  Primera búsqueda de LinkedIn: te la limito a {coste.TOPE_PRIMERA_VEZ} "
            f"personas para que veas qué devuelve.")
        log("  Cuando estés conforme, repite el comando con  --sin-tope.")
        limite = coste.TOPE_PRIMERA_VEZ

    estimado = coste.estimar(limite, con_email and not solo_buscar)
    coste.confirmar({
        "limite": limite,
        "con_email": con_email and not solo_buscar,
        "coste": estimado,
        "saldo": saldo(),
        "filtros": {
            "Cargo": ", ".join(cargos) if cargos else consulta,
            "Sector": sector,
            "Ciudad": ciudad,
            "Empresa": ", ".join(empleados) if empleados else "",
        },
    }, presupuesto=presupuesto, entrada=entrada_usuario, log=log)

    # ---------------------------------------------------------------- paso 1
    log("")
    log("> LinkedIn — buscando perfiles                                    [Apify]")
    log("  esto tarda entre 40 s y 2 minutos, no lo cortes")
    t0 = time.time()
    crudos = _correr(BUSCAR, _entrada_busqueda(cargos, ciudad, sector, seniority,
                                               empleados, limite, consulta,
                                               cambio_reciente),
                     techo=coste.techo_busqueda(limite))
    encontrados = [_de_busqueda(p) for p in crudos if p.get("id")]
    gastado = estimado["busqueda"]
    log(f"  {len(encontrados)} perfiles en {time.time() - t0:.0f}s")

    if not encontrados:
        coste.apuntar("búsqueda sin resultados", 0, gastado)
        # Vacío puede ser "no hay nadie así" o "Apify no ha podido". No es lo
        # mismo y mandar al usuario a cambiar filtros cuando el problema es
        # otro le hace perder la tarde.
        motivo = diagnosticar(BUSCAR)
        if motivo:
            raise ErrorApify(motivo)
        log("  ! Ningún perfil coincide con esos filtros.")
        log("    Prueba con menos filtros, o quita el sector, o amplía la ciudad")
        log("    (por ejemplo 'Spain' en vez de 'Getafe').")
        return []

    _guardar_crudo(encontrados, ciudad or "linkedin", log)

    # ---------------------------------------------------------------- paso 2
    if filtrar_cargo:
        antes = len(encontrados)
        encontrados = [l for l in encontrados if _pasa_filtro(l, filtrar_cargo)]
        log(f"  filtro por cargo: {len(encontrados)} de {antes} encajan "
            f"(los {antes - len(encontrados)} descartados no se enriquecen, y eso es lo que ahorra)")

    if solo_buscar or not encontrados:
        coste.apuntar(f"búsqueda {ciudad} {'/'.join(cargos)}", len(encontrados), gastado)
        for l in encontrados:
            l["nicho"] = nicho or sector
        return encontrados

    # ---------------------------------------------------------------- paso 3
    coste_enriquecer = len(encontrados) * (coste.PRECIO_PERFIL_EMAIL if con_email
                                           else coste.PRECIO_PERFIL)
    if presupuesto is not None and gastado + coste_enriquecer > presupuesto + 1e-9:
        log(f"  ! Enriquecer los {len(encontrados)} costaría ${coste_enriquecer:.2f} "
            f"y te saldría del presupuesto.")
        log("    Te devuelvo lo encontrado sin email. No he gastado de más.")
        coste.apuntar(f"búsqueda {ciudad}", len(encontrados), gastado)
        return encontrados

    log("")
    log(f"> LinkedIn — buscando el email de {len(encontrados)} personas"
        f"           (${coste_enriquecer:.2f})")
    t1 = time.time()
    detalles = _correr(ENRIQUECER, {
        "profileScraperMode": MODO_ENRIQUECER_EMAIL if con_email else MODO_ENRIQUECER_SIN,
        "profileIds": [l["linkedin_id"] for l in encontrados],
    }, techo=coste.techo_enriquecer(len(encontrados), con_email))

    por_id = {l["linkedin_id"]: l for l in encontrados}
    salida = []
    for d in detalles:
        # El actor devuelve en originalQuery el id que le pasamos, que es el
        # del paso 1; el 'id' de la respuesta es otro distinto.
        previo = (por_id.get((d.get("originalQuery") or {}).get("profileId", ""))
                  or por_id.get(d.get("id", ""))
                  or {})
        salida.append(_de_perfil(d, previo))
    # Los que Apify no devolvió, se quedan con lo del paso 1.
    devueltos = {l.get("linkedin_id") for l in salida}
    salida += [l for l in encontrados if l["linkedin_id"] not in devueltos]

    con_correo = [l for l in salida if l.get("email")]
    gastado += len(con_correo) * (coste.PRECIO_PERFIL_EMAIL if con_email else coste.PRECIO_PERFIL)
    log(f"  {len(salida)} perfiles · {len(con_correo)} con email · {time.time() - t1:.0f}s")

    for l in salida:
        l["nicho"] = nicho or sector
    coste.apuntar(f"{'/'.join(cargos) or consulta} · {ciudad}", len(con_correo), gastado)
    log(f"  Gasto real  ${gastado:.2f}   ≈ {coste.euros(gastado):.2f} €"
        f"      (los {len(salida) - len(con_correo)} sin email no se cobran)")
    return salida


def _guardar_crudo(leads: list[dict], etiqueta: str, log) -> None:
    """
    Se guarda ANTES de enriquecer. Si el segundo paso revienta, el alumno
    conserva lo que ya ha pagado.
    """
    destino = Path("resultados") / f"linkedin-{etiqueta.lower().replace(' ', '-')}-crudo.json"
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(leads, ensure_ascii=False, indent=1),
                           encoding="utf-8")
        log(f"  (guardado en {destino} por si algo falla después)")
    except Exception:
        pass
