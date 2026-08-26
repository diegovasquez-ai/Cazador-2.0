#!/usr/bin/env python3
"""
Las pruebas de El Cazador. Sin pytest y sin internet.

    python pruebas.py

Sin pytest a propósito: la promesa del README es «pip install -r
requirements.txt y ya está», y meter una dependencia que no sirve para cazar
leads la rompería. Además, leer estos asserts de arriba abajo enseña qué
garantiza el código, que para una comunidad de alumnos vale más que una fila
de puntitos verdes.

Nada de aquí toca la red ni gasta un céntimo.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cazador import coste, exclusiones, exportar, filtros, lead, telefono
from cazador import airtable as at
from cazador.fuentes import maps
from cazador import cli, paises
from pruebas_datos import FICHA_MAPS, HTML_BOTON_WA, HTML_MOVIL_SUELTO, HTML_FIJO

_ok = _mal = 0


def comprobar(desc, obtenido, esperado):
    global _ok, _mal
    if obtenido == esperado:
        _ok += 1
        print(f"  ok    {desc}")
    else:
        _mal += 1
        print(f"  FALLA {desc}\n          esperaba {esperado!r}\n          obtuve   {obtenido!r}")


def seccion(titulo):
    print(f"\n== {titulo} ==")


# ---------------------------------------------------------------- teléfonos
seccion("teléfonos")
ES = paises.obtener("ES")
CL = paises.obtener("CL")
comprobar("móvil español se normaliza", telefono.normalizar("641 556 164", ES), "+34641556164")
comprobar("móvil con prefijo", telefono.normalizar("+34 641 55 61 64", ES), "+34641556164")
comprobar("fijo español se descarta", telefono.normalizar("910 34 03 63", ES), "")
comprobar("móvil chileno", telefono.normalizar("9 3512 4151", CL), "+56935124151")
comprobar("enlace de wa.me", telefono.desde_enlace_wa("34641556164", ES), "+34641556164")
comprobar("enlace de WhatsApp", telefono.enlace("+34641556164"), "https://wa.me/34641556164")

# ------------------------------------------------------------------ filtros
seccion("filtros de dominio")
comprobar("web de negocio pasa", filtros.dominio_util("https://miraben-madrid.com/"), True)
comprobar("googleusercontent NO pasa", filtros.dominio_util("https://lh5.googleusercontent.com/x"), False)
comprobar("gstatic NO pasa", filtros.dominio_util("https://fonts.gstatic.com/a"), False)
comprobar("schema.org NO pasa", filtros.dominio_util("http://schema.org/LocalBusiness"), False)
comprobar("maps.google NO pasa", filtros.dominio_util("https://maps.google.com/x"), False)
comprobar("facebook NO pasa", filtros.dominio_util("https://facebook.com/negocio"), False)
comprobar("sin acentos", filtros.sin_acentos("Peluquerías Ñoño"), "peluquerias nono")

# --------------------------------------------------------------------- lead
seccion("contrato del lead")
l = lead.nuevo(nombre="Barbería X", telefono="+34641556164")
comprobar("rellena todas las claves", set(l) == set(lead.CAMPOS), True)
comprobar("lo no dado queda vacío", l["cargo"], "")
comprobar("tipo por defecto es negocio", l["tipo"], lead.NEGOCIO)
a = lead.nuevo(nombre="X", rating="4.9")
b = lead.nuevo(nombre="X", email="hola@x.es", rating="3.0")
f = lead.fusionar(a, b)
comprobar("fusionar suma el campo que falta", f["email"], "hola@x.es")
comprobar("fusionar no pisa lo que ya había", f["rating"], "4.9")
comprobar("clave de dedup prefiere el whatsapp",
          lead.clave_dedup({"whatsapp": "+34600", "email": "a@b.c"}), "+34600")

# --------------------------------------------------------------- Google Maps
seccion("Google Maps (con una ficha real guardada)")
comprobar("g() baja por índices", maps.g([[0, 1, [0, 0, "x"]]], 0, 2, 2), "x")
comprobar("g() con índice que no existe devuelve None", maps.g([1, 2], 99), None)
comprobar("g() sobre None no revienta", maps.g(None, 1, 2), None)
n = maps._a_negocio(FICHA_MAPS, "Madrid", "barberías")
comprobar("saca el nombre", n["nombre"], "Barbería de Prueba")
comprobar("saca el teléfono", n["telefono"], "+34 641 55 61 64")
comprobar("saca la web del negocio", filtros.dominio(n["web"]), "barberia-de-prueba.es")
comprobar("descarta la foto de googleusercontent como web",
          "googleusercontent" in n["web"], False)
comprobar("saca la categoría", n["categoria"], "Barbería, Peluquería")
comprobar("saca el rating", n["rating"], "4.9")
comprobar("marca la fuente", n["fuente"], "google_maps")
# degradación: si Google cambia el formato, se pierden campos, no la ejecución
corta = FICHA_MAPS[:12]
comprobar("ficha recortada no revienta", maps._a_negocio(corta, "Madrid", "x") is not None, True)
comprobar("ficha recortada pierde la dirección, no la vida",
          maps._a_negocio(corta, "Madrid", "x")["direccion"], "")
comprobar("ficha sin nombre se descarta",
          maps._a_negocio([None] * 40, "Madrid", "x"), None)
comprobar("una lista vacía se descarta", maps._a_negocio([], "Madrid", "x"), None)

# ---------------------------------------------------- extracción de WhatsApp
seccion("extracción de WhatsApp del HTML")
r = __import__("cazador.rastrear", fromlist=["x"]).extraer(HTML_BOTON_WA, ES)
comprobar("botón de wa.me -> confianza alta", r["confianza"], "alta")
comprobar("botón de wa.me -> número correcto", r["whatsapp"], "+34615358083")
r = __import__("cazador.rastrear", fromlist=["x"]).extraer(HTML_MOVIL_SUELTO, ES)
comprobar("móvil suelto -> confianza baja", r["confianza"], "baja")
r = __import__("cazador.rastrear", fromlist=["x"]).extraer(HTML_FIJO, ES)
comprobar("un fijo NO se ofrece como WhatsApp", r["whatsapp"], "")
from cazador.rastrear import enlaces_contacto
comprobar("encuentra el enlace de contacto del menú",
          enlaces_contacto(HTML_MOVIL_SUELTO, "https://x.es"), ["https://x.es/donde-estamos"])

# ---------------------------------------------------------------- exportar
seccion("columnas del CSV")
comprobar("sin filas devuelve el juego completo de WhatsApp",
          exportar.columnas([], "whatsapp"), exportar.COLUMNAS_WHATSAPP)
comprobar("sin filas devuelve el juego completo de LinkedIn",
          exportar.columnas([], "linkedin"), exportar.COLUMNAS_LINKEDIN)
comprobar("las columnas vacías no se escriben",
          exportar.columnas([{"nombre": "X", "whatsapp": "+34600"}], "whatsapp"),
          ["nombre", "whatsapp"])
comprobar("LinkedIn saca cargo y perfil",
          exportar.columnas([{"nombre": "X", "cargo": "CEO", "linkedin_url": "u"}], "linkedin"),
          ["nombre", "cargo", "linkedin_url"])

# ---------------------------------------------------------------- exclusiones
seccion("lista de exclusión")
comprobar("un teléfono se reconoce", exclusiones.normalizar("+34 641 556 164")[0], "telefono")
comprobar("un email se reconoce", exclusiones.normalizar("a@b.es")[0], "email")
comprobar("un dominio se reconoce", exclusiones.normalizar("https://www.x.es/hola")[1], "x.es")
fuera = {"telefono": {"34641556164"}, "email": {"a@b.es"}, "dominio": {"x.es"}}
comprobar("bloquea el mismo número en otro formato",
          exclusiones.esta_bloqueado({"whatsapp": "+34641556164"}, fuera), True)
comprobar("bloquea sin prefijo de país",
          exclusiones.esta_bloqueado({"whatsapp": "641556164"}, fuera), True)
comprobar("bloquea por dominio",
          exclusiones.esta_bloqueado({"web": "https://x.es/a"}, fuera), True)
comprobar("no bloquea a quien no está",
          exclusiones.esta_bloqueado({"whatsapp": "+34600111222"}, fuera), False)

# --------------------------------------------------------------------- coste
seccion("dinero (que nunca se gasta solo)")
comprobar("25 con email cuestan $0,35", round(coste.estimar(25)["total"], 2), 0.35)
comprobar("10 sin email cuestan menos",
          coste.estimar(10, False)["total"] < coste.estimar(10, True)["total"], True)
comprobar("el techo reserva la página entera de 25", coste.techo_busqueda(10), 0.20)
mudo = lambda *a, **k: None
D = {"limite": 25, "con_email": True, "coste": coste.estimar(25), "filtros": {}}


def cancela(**kw):
    try:
        coste.confirmar(dict(D), log=mudo, **kw)
        return False
    except coste.Cancelado:
        return True


comprobar("sin terminal y sin presupuesto, no se gasta", cancela(terminal=False), True)
comprobar("presupuesto por debajo del coste, no se gasta", cancela(presupuesto=0.10), True)
comprobar("presupuesto 0 solo informa", cancela(presupuesto=0), True)
comprobar("presupuesto suficiente deja pasar", cancela(presupuesto=1.0), False)
comprobar("responder 'si' en minúscula cancela",
          cancela(terminal=True, entrada=lambda _: "si"), True)
comprobar("responder 'yes' cancela", cancela(terminal=True, entrada=lambda _: "yes"), True)
comprobar("solo 'SI' deja pasar", cancela(terminal=True, entrada=lambda _: "SI"), False)

# ------------------------------------------------------------------ airtable
seccion("esquemas de Airtable")
for canal, cfg in at.CANALES.items():
    esquema = {n for n, _, _ in cfg["campos"]}
    todo = {k: "x" for k in lead.CAMPOS}
    todo.update({"rating": 4.5, "seguidores": 10, "contactos": 5,
                 "email_calidad": "valid", "titular": "t", "sobre": "s",
                 "empresa_linkedin": "u", "antiguedad": "5 mos",
                 "enlace_whatsapp": "u", "mensaje": "m", "asunto": "a"})
    reg = at.registro(canal, todo)
    comprobar(f"[{canal}] todos los campos existen en el esquema",
              set(reg) - esquema, set())
    comprobar(f"[{canal}] los campos de dedup existen",
              [c for c in cfg["dedup"] if c not in esquema], [])
    opciones = {o["name"] for n, _, o in cfg["campos"] if n == "Estado"
                for o in o["choices"]}
    comprobar(f"[{canal}] el estado inicial es una opción válida",
              reg["Estado"] in opciones, True)
comprobar("WhatsApp lleva las 9 etapas", len(at.ESTADOS_WHATSAPP), 9)
comprobar("la primera etapa es 'No contactado'", at.ESTADOS_WHATSAPP[0], "No contactado")
comprobar("LinkedIn guarda el cargo", "Cargo" in {n for n, _, _ in at.CAMPOS_LINKEDIN}, True)
comprobar("LinkedIn guarda el perfil",
          "Perfil LinkedIn" in {n for n, _, _ in at.CAMPOS_LINKEDIN}, True)
comprobar("LinkedIn guarda la empresa", "Empresa" in {n for n, _, _ in at.CAMPOS_LINKEDIN}, True)
comprobar("las dos tablas se llaman distinto",
          at.CANALES["whatsapp"]["tabla"] != at.CANALES["linkedin"]["tabla"], True)
# Guardia contra el engorde. Una tabla de prospección crece sola hasta que
# nadie la abre. Si esto falla, relee la regla del docstring de airtable.py
# antes de subir el número: ¿la columna nueva cambia lo que haces después?
comprobar("la tabla de WhatsApp sigue siendo corta", len(at.CAMPOS_WHATSAPP) <= 8, True)
comprobar("la tabla de LinkedIn sigue siendo corta", len(at.CAMPOS_LINKEDIN) <= 12, True)
comprobar("la tabla de WhatsApp es la que ya usaba el autor",
          [n for n, _, _ in at.CAMPOS_WHATSAPP],
          ["Nombre", "Correo", "WhatsApp", "Sitio Web", "Estado",
           "N° follow-ups", "Próximo seguimiento"])

# ----------------------------------------------------------------------- cli
seccion("línea de comandos")
ns = cli.parsear(["-n", "barberías", "-c", "Getafe"])
comprobar("la forma clásica sigue funcionando", (ns.nicho, ns.ciudad, ns.pais),
          ("barberías", "Getafe", "ES"))
comprobar("el límite por defecto es 100", ns.limite, 100)
comprobar("la fuente por defecto son todas", ns.fuente, "todas")
comprobar("'maps' sigue siendo una fuente válida",
          cli.parsear(["-n", "x", "-c", "y", "-f", "maps"]).fuente, "maps")
nl = cli.parsear_linkedin(["--cargo", "CEO", "--ciudad", "Madrid", "--presupuesto", "0.4"])
comprobar("linkedin acepta cargo y presupuesto", (nl.cargo, nl.presupuesto), (["CEO"], 0.4))
comprobar("el nombre de archivo va sin tildes",
          cli._destino("barberías", "Getafe").startswith("resultados/barberias-getafe-"), True)

# ---------------------------------------------------------------------- fin
print(f"\n{'=' * 52}")
print(f"  {_ok} pasan, {_mal} fallan")
print("=" * 52)
sys.exit(1 if _mal else 0)
