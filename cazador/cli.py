"""
La línea de comandos.

Hay subcomandos (buscar, linkedin, airtable, configurar...) pero la forma
clásica sigue funcionando: si el primer argumento no es un subcomando conocido,
se asume `buscar`. Así `cazador.py -n barberías -c Getafe` hace lo de siempre.

    python cazador.py                              asistente
    python cazador.py -n barberías -c Getafe       forma clásica
    python cazador.py buscar -n x -c y --airtable  forma explícita
    python cazador.py linkedin --cargo CEO ...     canal decisores
    python cazador.py airtable crear whatsapp      crea la tabla del canal
"""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

from . import airtable, coste, entorno, exclusiones, exportar, pantalla
from . import rastrear, paises
from .fuentes import descubrir

SUBCOMANDOS = ("buscar", "linkedin", "airtable", "configurar", "estado",
               "excluir", "gasto", "ayuda")

AYUDA = """
  EL CAZADOR 2.0 — de un nicho o un cargo a leads con los que trabajar

  DOS CANALES
    WhatsApp   negocios locales, sacados de Google Maps.  Gratis.
    LinkedIn   quien decide en la empresa, con su email.  ~$0,014 por lead.

  LO QUE VAS A USAR

    python cazador.py
        Te hace cuatro preguntas y sale a cazar. Empieza por aquí.

    python cazador.py -n "barberías" -c "Getafe"
        Negocios de un nicho y una ciudad, con su WhatsApp.

    python cazador.py linkedin --cargo "director de marketing" --ciudad Madrid
        Decisores con email verificado. Te dice lo que cuesta antes de gastar.

    python cazador.py configurar
        Conecta tu Airtable y tu Apify. Valida las claves en el momento.

    python cazador.py airtable crear whatsapp
        Te crea la base y la tabla del canal. También 'linkedin'.

  Y ADEMÁS
    estado                  qué tienes activo y qué desbloquea cada clave
    excluir <tel|email>     alguien te pidió la baja: no vuelve a salir
    gasto                   cuánto llevas gastado en Apify este mes
    airtable subir <csv>    sube un CSV que ya tenías

  OPCIONES DE 'buscar'
    -n --nicho        tipo de negocio          -p --pais     código de 2 letras (ES)
    -c --ciudad       ciudad o barrio          -l --limite   cuántos revisar (100)
    -f --fuente       maps|osm|web|serper|todas
    --airtable        guarda también en tu Airtable
    --confianza alta  solo los que tienen botón de WhatsApp
    --todos           incluye los que no tienen WhatsApp
    -m --mensaje      plantilla del primer mensaje (mensaje.txt)
    --detalle         enseña por qué descarta cada número
    --rapido          no entra en las webs (más rápido, menos aciertos)

  OPCIONES DE 'linkedin'
    --cargo           repetible, o separado por comas
    --ciudad          --sector      inmobiliaria, marketing, software...
    --limite          --empleados   1-10, 11-50, 51-200, 201-500...
    --presupuesto     techo de gasto en dólares. Con 0 solo te dice el precio.
    --sin-email       más barato, sin buscar el correo
    --solo-buscar     lista los perfiles y para, sin enriquecer
    --filtrar-cargo   descarta en local antes de pagar por el email

  Documentación completa:  docs/
"""


# --------------------------------------------------------------------- ayudas

def _preguntar(texto: str, defecto: str = "") -> str:
    pista = f" [{defecto}]" if defecto else ""
    try:
        r = input(f"{texto}{pista}: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCacería cancelada.")
        sys.exit(0)
    return r or defecto


def leer_plantilla(ruta: str) -> str:
    if not ruta:
        return ""
    p = Path(ruta)
    if not p.exists():
        p = Path(__file__).resolve().parent.parent / ruta
    if not p.exists():
        print(f"! No encontré la plantilla '{ruta}', sigo sin mensaje.")
        return ""
    lineas = [ln for ln in p.read_text(encoding="utf-8").splitlines()
              if not ln.lstrip().startswith("#")]
    return "\n".join(lineas).strip()


def _destino(*partes) -> str:
    """
    Nombre de archivo seguro. Sin tildes ni eñes a propósito: un CSV llamado
    'barberías' se rompe al subirlo a según qué sitio o al abrirlo en otro
    sistema, y el alumno no sabría por qué.
    """
    import re

    from .filtros import sin_acentos
    limpio = []
    for p in partes:
        if not p:
            continue
        t = re.sub(r"[^a-z0-9]+", "-", sin_acentos(str(p))).strip("-")
        if t:
            limpio.append(t)
    return "resultados/" + "-".join(limpio) + "-" + datetime.now().strftime("%Y%m%d-%H%M")


# ------------------------------------------------------------------ asistente

def asistente() -> argparse.Namespace:
    print(pantalla.BANNER)
    primera = not entorno.ruta_env().exists() and not Path("resultados").exists()
    if primera:
        print("\n  Primera vez por aquí. Te hago cuatro preguntas y salimos a cazar.")
        print("  No necesitas cuenta, tarjeta ni API key: Google Maps va gratis.\n")
    else:
        print("\n  Te hago cuatro preguntas y salgo a cazar.\n")

    nicho = ""
    while not nicho:
        print("  1. ¿Qué tipo de negocio buscas?")
        print(pantalla.c("     En plural y corto funciona mejor: barberías, gimnasios,", "gris"))
        print(pantalla.c("     clínicas dentales, inmobiliarias, talleres, asesorías...", "gris"))
        nicho = _preguntar("  >")

    ciudad = ""
    while not ciudad:
        print("\n  2. ¿En qué ciudad, barrio o comuna?")
        ciudad = _preguntar("  >")

    print(f"\n  3. ¿País?")
    print(pantalla.c(f"     {paises.listado()}", "gris"))
    pais = ""
    while pais.upper() not in paises.PAISES:
        pais = _preguntar("  >", "ES")
        if pais.upper() not in paises.PAISES:
            print("     ! Ese código no está en la lista. Prueba otro.")

    print("\n  4. ¿Cuántos negocios reviso?")
    print(pantalla.c("     50 tarda cosa de un minuto. 200 tarda cuatro.", "gris"))
    limite = _preguntar("  >", "50")

    ns = argparse.Namespace()
    ns.nicho, ns.ciudad, ns.pais = nicho, ciudad, pais.upper()
    ns.limite = int(limite) if limite.isdigit() else 50
    ns.fuente = "todas"
    ns.salida = ""
    ns.concurrencia = 10
    ns.todos = False
    ns.ignorar_robots = False
    ns.firecrawl = True
    ns.mensaje = "mensaje.txt"
    ns.airtable = bool(entorno.clave("AIRTABLE_PAT"))
    ns.confianza = ""
    ns.detalle = False
    ns.rapido = False
    ns.depurar_maps = False

    print()
    pantalla.regla()
    print(f"   Voy a por:   {nicho} en {ciudad}, {paises.obtener(ns.pais).nombre}")
    print(f"   Máximo:      {ns.limite} negocios")
    print(f"   Fuentes:     Google Maps + OpenStreetMap + búsqueda web")
    print(f"   Coste:       0,00 €")
    pantalla.regla()
    _preguntar("\n  Enter para cazar, Ctrl+C para salir")
    return ns


# ------------------------------------------------------------------- 'buscar'

def parsear(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="cazador buscar", add_help=True,
        description="Encuentra negocios y su WhatsApp a partir de un nicho y una ciudad.",
        epilog=f"Países soportados: {paises.listado()}")
    p.add_argument("-n", "--nicho", help="Tipo de negocio. Ej: 'peluquerías'")
    p.add_argument("-c", "--ciudad", help="Ciudad, barrio o comuna. Ej: 'Getafe'")
    p.add_argument("-p", "--pais", default="ES", help="Código ISO de 2 letras (ES)")
    p.add_argument("-l", "--limite", type=int, default=100, help="Máximo de negocios (100)")
    p.add_argument("-f", "--fuente", default="todas",
                   choices=["maps", "osm", "web", "serper", "todas"],
                   help="De dónde sacarlos. 'maps' es gratis y el que más rinde.")
    p.add_argument("-s", "--salida", default="", help="Archivo de salida sin extensión")
    p.add_argument("--concurrencia", type=int, default=10, help="Webs en paralelo (10)")
    p.add_argument("--todos", action="store_true",
                   help="Exporta también los negocios sin WhatsApp")
    p.add_argument("--confianza", default="", choices=["", "alta", "media"],
                   help="Quédate solo con esta confianza o mejor")
    p.add_argument("--ignorar-robots", action="store_true",
                   help="No leer robots.txt del sitio (no recomendado)")
    p.add_argument("--firecrawl", action="store_true",
                   help="Reintentar con Firecrawl las webs que cargan por JS")
    p.add_argument("--rapido", action="store_true",
                   help="No entrar en las webs: más rápido, menos aciertos")
    p.add_argument("--detalle", action="store_true",
                   help="Enseña de dónde sale cada número")
    p.add_argument("--depurar-maps", action="store_true",
                   help="Guarda el JSON crudo de Google para depurar")
    p.add_argument("--airtable", action="store_true",
                   help="Guarda también en tu Airtable (tabla WhatsApp)")
    p.add_argument("-m", "--mensaje", nargs="?", const="mensaje.txt", default="",
                   help="Plantilla del primer mensaje. Sin valor usa mensaje.txt")
    return p.parse_args(argv)


def cazar(ns: argparse.Namespace) -> int:
    try:
        pais = paises.obtener(ns.pais)
    except KeyError:
        pantalla.aviso(f"El país '{ns.pais}' no está soportado.\n"
                       f"Soportados: {paises.listado()}")
        return 2

    inicio = time.time()
    print(pantalla.BANNER)
    print(f"\n  {ns.nicho} · {ns.ciudad}, {pais.nombre} (+{pais.dial})")
    print(pantalla.c(f"  máximo {ns.limite} · coste 0,00 €\n", "gris"))

    negocios = descubrir(ns.nicho, ns.ciudad, pais, ns.fuente, ns.limite,
                         depurar_maps=getattr(ns, "depurar_maps", False))
    if not negocios:
        return _sin_resultados(ns, pais)

    negocios = negocios[:ns.limite]
    print(f"> {len(negocios)} negocios únicos, sin repetir.")

    if not getattr(ns, "rapido", False):
        detalle = pantalla.latido if getattr(ns, "detalle", False) else None
        negocios = rastrear.enriquecer(
            negocios, pais,
            concurrencia=ns.concurrencia,
            respetar_robots=not ns.ignorar_robots,
            usar_firecrawl=ns.firecrawl,
            detalle=detalle,
        )

    filas = exportar.preparar(
        negocios, pais, ns.nicho, ns.ciudad,
        solo_whatsapp=not ns.todos,
        plantilla=leer_plantilla(getattr(ns, "mensaje", "")),
        canal="whatsapp")

    if getattr(ns, "confianza", ""):
        permitidas = {"alta": ("alta",), "media": ("alta", "media")}[ns.confianza]
        filas = [f for f in filas if f.get("confianza") in permitidas]

    destino = ns.salida or _destino(ns.nicho, ns.ciudad)
    csv_p, json_p = exportar.escribir(filas, destino, canal="whatsapp")

    print()
    pantalla.regla()
    print(f"  CACERÍA TERMINADA{' ' * 20}{ns.nicho} · {ns.ciudad}")
    pantalla.regla()
    print()
    print(exportar.resumen(filas, len(negocios), canal="whatsapp"))
    print()
    print("  Archivos")
    print(f"    {pantalla.ruta(str(csv_p))}    ábrelo en Excel o Sheets")
    print(f"    {pantalla.ruta(str(json_p))}   para n8n, Make o código")

    if getattr(ns, "airtable", False):
        print()
        _a_airtable("whatsapp", filas)
    elif entorno.clave("AIRTABLE_PAT"):
        print(f"\n  Airtable    apagado. Añade --airtable para guardarlo allí.")
    else:
        print(f"\n  Airtable    apagado. Actívalo con:  python cazador.py configurar")

    print(f"\n  Tiempo {time.time() - inicio:.0f}s   ·   Coste 0,00 €")
    print()
    if filas:
        print("  Los 3 primeros")
        for f in filas[:3]:
            print(f"    • {f['nombre'][:28]:<28} {f.get('whatsapp_bonito',''):<17} "
                  f"{f.get('confianza',''):<6} {pantalla.ruta(f.get('enlace_whatsapp','')[:44])}")
        print()
        print("  Siguiente paso")
        print("    1. Abre el CSV y filtra la columna  confianza = alta.")
        print("    2. Mira su web 10 segundos y cámbiale la primera frase al mensaje.")
        print("    3. Pega el enlace de  enlace_whatsapp  en el navegador.")
        print()
        print(pantalla.c("    20 mensajes al día escritos a mano rinden más que 200 iguales.", "gris"))
        print(pantalla.c("    Y desde un número nuevo, 200 de golpe te lo bloquean.", "gris"))
    pantalla.regla()
    return 0


def _sin_resultados(ns, pais) -> int:
    from .geo import candidatas
    if not entorno.hay_internet():
        pantalla.aviso("No hay conexión a internet.\n\n"
                       "   Comprueba el wifi y vuelve a lanzar el mismo comando.\n"
                       "   Si estás en la red de una empresa o con VPN, suele ser el cortafuegos.")
        return 3

    otras = candidatas(ns.ciudad, pais)
    if not otras:
        pantalla.aviso(f"No he podido ubicar '{ns.ciudad}' en el mapa.\n\n"
                       "   Suele ser una errata, o un nombre que se repite.\n"
                       "   Prueba a escribirla con la provincia:\n"
                       f"       -c \"{ns.ciudad}, <provincia>\"")
        return 1

    pantalla.aviso(f"He encontrado la ciudad, pero ningún negocio de ese tipo.\n\n"
                   f"   Lo que no cuadra es '{ns.nicho}'. Prueba el nombre de todos\n"
                   "   los días, más corto y en plural:\n"
                   "       'salón unisex premium'  ->  'peluquerías'\n"
                   "       'centro de estética avanzada'  ->  'estética'\n\n"
                   "   Las categorías que mejor rinden están en docs/02-fuentes.md")
    return 1


def _a_airtable(canal: str, filas: list[dict]) -> None:
    try:
        base_id, tabla_id = airtable.asegurar(canal, log=pantalla.latido)
        airtable.subir(canal, filas, base_id)
        print(f"              {pantalla.ruta(airtable.url_tabla(base_id, tabla_id))}")
    except airtable.ErrorAirtable as e:
        pantalla.aviso(str(e))
        print("\n  Tus leads están a salvo en el CSV. Cuando lo arregles, súbelos con:")
        print(pantalla.c(f"      python cazador.py airtable subir <el csv de arriba>", "gris"))


# ----------------------------------------------------------------- 'linkedin'

def parsear_linkedin(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="cazador linkedin", add_help=True,
        description="Encuentra decisores (CEOs, directores, fundadores) con su email.")
    p.add_argument("--cargo", action="append", default=[],
                   help="Cargo a buscar. Repetible, o separa por comas.")
    p.add_argument("--ciudad", default="", help="Ej: 'Madrid'")
    p.add_argument("--sector", default="", help="inmobiliaria, marketing, software...")
    p.add_argument("--seniority", action="append", default=[],
                   help="director, vp, cxo, propietario")
    p.add_argument("--empleados", action="append", default=[],
                   help="Tamaño de empresa: 1-10, 11-50, 51-200, 201-500")
    p.add_argument("--consulta", default="", help="Texto libre de búsqueda")
    p.add_argument("-l", "--limite", type=int, default=25, help="Cuántas personas (25)")
    p.add_argument("--presupuesto", type=float, default=None,
                   help="Techo de gasto en dólares. Con 0 solo te dice el precio.")
    p.add_argument("--sin-email", action="store_true", help="No buscar el email (más barato)")
    p.add_argument("--solo-buscar", action="store_true", help="Lista y para, sin enriquecer")
    p.add_argument("--filtrar-cargo", default="",
                   help="Palabras, por comas. Descarta en local antes de pagar el email.")
    p.add_argument("--cambio-reciente", action="store_true",
                   help="Solo quien cambió de trabajo en los últimos 90 días")
    p.add_argument("--sin-tope", action="store_true", help="Levanta el tope de la primera vez")
    p.add_argument("-s", "--salida", default="", help="Archivo de salida sin extensión")
    p.add_argument("--airtable", action="store_true",
                   help="Guarda también en tu Airtable (tabla LinkedIn)")
    p.add_argument("-m", "--mensaje", nargs="?", const="", default="",
                   help="Plantilla del primer email")
    return p.parse_args(argv)


def cazar_linkedin(ns: argparse.Namespace) -> int:
    from .fuentes import linkedin

    cargos = []
    for c in ns.cargo:
        cargos += [x.strip() for x in c.split(",") if x.strip()]
    if not cargos and not ns.consulta:
        pantalla.aviso("Dime a quién busco.\n\n"
                       "   python cazador.py linkedin --cargo \"director de marketing\" "
                       "--ciudad Madrid")
        return 2

    print(pantalla.BANNER)
    print(f"\n  {', '.join(cargos) or ns.consulta} · {ns.ciudad or 'sin filtro de ciudad'}")

    filtrar = [x for x in ns.filtrar_cargo.split(",") if x.strip()]
    inicio = time.time()
    try:
        leads = linkedin.buscar(
            cargos=cargos, ciudad=ns.ciudad, sector=ns.sector,
            seniority=ns.seniority, empleados=ns.empleados,
            limite=ns.limite, consulta=ns.consulta,
            con_email=not ns.sin_email, filtrar_cargo=filtrar,
            solo_buscar=ns.solo_buscar, presupuesto=ns.presupuesto,
            cambio_reciente=ns.cambio_reciente, sin_tope=ns.sin_tope,
            nicho=ns.sector, log=print)
    except coste.Cancelado as e:
        print()
        pantalla.aviso(str(e))
        return 0
    except linkedin.ErrorApify as e:
        print()
        pantalla.aviso(str(e))
        return 3

    if not leads:
        return 1

    pais = paises.obtener("ES")
    filas = exportar.preparar(
        leads, pais, ns.sector, ns.ciudad,
        plantilla=leer_plantilla(ns.mensaje), canal="linkedin",
        requiere=() if ns.solo_buscar or ns.sin_email else ("email",))

    destino = ns.salida or _destino("linkedin", ns.sector or "-".join(cargos)[:20], ns.ciudad)
    csv_p, json_p = exportar.escribir(filas, destino, canal="linkedin")

    print()
    pantalla.regla()
    print(f"  {len(filas)} decisores{' ' * 22}{', '.join(cargos)[:28]} · {ns.ciudad}")
    pantalla.regla()
    print()
    print(exportar.resumen(filas, len(leads), canal="linkedin"))
    print()
    print("  Archivos")
    print(f"    {pantalla.ruta(str(csv_p))}")
    print(f"    {pantalla.ruta(str(json_p))}")

    if ns.airtable:
        print()
        _a_airtable("linkedin", filas)

    print(f"\n  Tiempo {time.time() - inicio:.0f}s")
    if filas:
        print()
        print("  Los 3 primeros")
        for f in filas[:3]:
            print(f"    • {f.get('nombre','')[:24]:<24} {f.get('cargo','')[:26]:<26} "
                  f"{f.get('empresa','')[:18]:<18} {f.get('email','')}")
    pantalla.regla()
    return 0


# ----------------------------------------------------------------- 'airtable'

def cazar_airtable(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="cazador airtable", add_help=True)
    p.add_argument("accion", choices=["crear", "subir", "probar"])
    p.add_argument("objetivo", nargs="?", default="",
                   help="Para 'crear': whatsapp o linkedin. Para 'subir': el CSV.")
    p.add_argument("--canal", default="", choices=["", "whatsapp", "linkedin"],
                   help="Canal al que sube un CSV (se adivina si no lo dices)")
    p.add_argument("--base", default="", help="Usa esta base en vez de crear una")
    ns = p.parse_args(argv)

    try:
        if ns.accion == "probar":
            info = airtable.comprobar()
            print(f"\n  Token válido   usuario {info['usuario']}")
            if info["comprobable"]:
                for s in airtable.SCOPES:
                    print(f"    {'[ok]' if s in info['scopes'] else '[!!]'} {s}")
                if info["faltan"]:
                    print()
                    pantalla.aviso(airtable._explicar_permisos(info["faltan"]))
                    return 2
            else:
                # Airtable no siempre expone los permisos de un token. Antes
                # los pintábamos todos como si faltaran, que era falso y
                # asustaba sin motivo. Mejor comprobar lo que sí se puede.
                print(pantalla.c("    Airtable no expone los permisos de este token,", "gris"))
                print(pantalla.c("    así que compruebo lo que sí puedo ver.", "gris"))

            escribibles = airtable.bases_escribibles(info["bases"])
            print(f"\n  Ve {len(info['bases'])} base(s), y puede escribir en {len(escribibles)}:")
            for b in info["bases"]:
                marca = "[ok]" if b in escribibles else "[  ]"
                print(f"    {marca} {b['id']}   {b['name']}   ({b.get('permissionLevel', '?')})")
            if not escribibles:
                print()
                pantalla.aviso(
                    "El token ve bases pero no puede escribir en ninguna.\n"
                    "   Revisa en https://airtable.com/create/tokens que tenga\n"
                    "   data.records:write y schema.bases:write.")
                return 2

            print("\n  Todo en orden. Ya puedes crear tus tablas:")
            print("    python cazador.py airtable crear whatsapp")
            print("    python cazador.py airtable crear linkedin")
            return 0

        if ns.accion == "crear":
            canal = ns.objetivo or _elegir_canal()
            if canal not in airtable.CANALES:
                pantalla.aviso("Dime qué canal: whatsapp o linkedin.\n"
                               "   python cazador.py airtable crear whatsapp")
                return 2
            print()
            base_id, tabla_id = airtable.asegurar(canal, ns.base, log=lambda s: print(s))
            cfg = airtable.CANALES[canal]
            print(f"\n  Tabla «{cfg['tabla']}» lista — {cfg['titulo']}")
            print(f"  {pantalla.ruta(airtable.url_tabla(base_id, tabla_id))}")
            otro = "linkedin" if canal == "whatsapp" else "whatsapp"
            print(f"\n  Cuando quieras el otro canal:")
            print(pantalla.c(f"      python cazador.py airtable crear {otro}", "gris"))
            return 0

        # subir
        if not ns.objetivo:
            pantalla.aviso("Dime qué CSV subir.\n"
                           "   python cazador.py airtable subir resultados/xxx.csv")
            return 2
        return _subir_csv(ns.objetivo, ns.canal)

    except airtable.ErrorAirtable as e:
        print()
        pantalla.aviso(str(e))
        return 2


def _elegir_canal() -> str:
    print("\n  ¿Para qué canal creo la tabla?")
    print("    1. WhatsApp   negocios locales: confianza, rating, enlace de chat")
    print("    2. LinkedIn   decisores: cargo, empresa, perfil, calidad del email")
    print(pantalla.c("\n    Puedes crear el otro más adelante, no tienes que decidir ahora.", "gris"))
    r = _preguntar("\n  >", "1")
    return {"1": "whatsapp", "2": "linkedin"}.get(r.strip(), r.strip().lower())


def _subir_csv(ruta: str, canal: str = "") -> int:
    import csv as _csv
    p = Path(ruta)
    if not p.exists():
        pantalla.aviso(f"No encuentro el archivo {ruta}")
        return 2
    with open(p, encoding="utf-8-sig", newline="") as f:
        filas = list(_csv.DictReader(f))
    if not filas:
        pantalla.aviso("Ese CSV está vacío.")
        return 1
    if not canal:
        canal = "linkedin" if "cargo" in filas[0] or "linkedin_url" in filas[0] else "whatsapp"
        print(f"  Parece un CSV de {canal}.")
    base_id, tabla_id = airtable.asegurar(canal, log=lambda s: print("  " + s.strip()))
    airtable.subir(canal, filas, base_id)
    print(f"  {pantalla.ruta(airtable.url_tabla(base_id, tabla_id))}")
    return 0


# --------------------------------------------------- configurar / estado / etc

def configurar() -> int:
    print(pantalla.BANNER)
    print("\n  ¿Qué quieres activar?\n")
    print("    1. Airtable   guardar tus leads con estado y seguimiento    gratis")
    print("    2. LinkedIn   encontrar CEOs y directores con email         de pago")
    print("    3. Las dos")
    print("    4. Nada por ahora, sigo con el CSV")
    eleccion = _preguntar("\n  >", "1").strip()
    if eleccion == "4":
        print("\n  Sin problema. Google Maps sigue siendo gratis:")
        print("      python cazador.py -n barberías -c Getafe")
        return 0

    if eleccion in ("1", "3"):
        if _configurar_airtable() != 0:
            return 2
    if eleccion in ("2", "3"):
        _configurar_apify()
    return 0


def _configurar_airtable() -> int:
    import getpass
    print("\n  AIRTABLE — te va a llevar 2 minutos\n")
    print("   1. Abre https://airtable.com/create/tokens")
    print("   2. Botón «Create new token». Name: El Cazador")
    print("   3. En «Scopes» añade estos CUATRO, uno a uno:")
    for s in airtable.SCOPES:
        print(f"        {s}")
    print("   4. En «Access» pulsa «+ Add a base» y elige")
    print("      «All current and future bases in all current and future workspaces».")
    print(pantalla.c("      <- Este paso se lo salta todo el mundo. Sin él el token no ve nada.", "amarillo"))
    print("   5. «Create token» y copia el texto que empieza por  pat...")
    print(pantalla.c("      Airtable solo te lo enseña una vez.", "gris"))

    try:
        pat = getpass.getpass("\n  Pégalo aquí (no se verá mientras escribes): ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n  Cancelado.")
        return 1
    if not pat:
        print("  No has pegado nada. Lo dejamos para luego.")
        return 1

    entorno.guardar({"AIRTABLE_PAT": pat})
    print("\n  Comprobando el token...")
    try:
        info = airtable.comprobar()
    except airtable.ErrorAirtable as e:
        pantalla.aviso(str(e))
        return 2
    for s in airtable.SCOPES:
        print(f"    {'[ok]' if s in info['scopes'] else '[!!]'} {s}"
              + ("" if s in info["scopes"] else "   FALTA"))
    if info["faltan"]:
        print()
        pantalla.aviso(airtable._explicar_permisos(info["faltan"]))
        return 2

    print("\n  Airtable configurado y comprobado.")
    print("\n  Ahora crea la tabla del canal que vayas a usar:")
    print("      python cazador.py airtable crear whatsapp")
    print("      python cazador.py airtable crear linkedin")
    return 0


def _configurar_apify() -> int:
    import getpass
    from .fuentes import linkedin
    print("\n  APIFY (LinkedIn) — 3 minutos\n")
    print("   Esto es lo ÚNICO de El Cazador que cuesta dinero:")
    print("   $0,014 por cada persona con email verificado.")
    print("   Apify regala $5 al mes, unos 357 leads. Para empezar te sobra.\n")
    print("   1. https://console.apify.com/sign-up   (gratis, sin tarjeta)")
    print("   2. Tu avatar arriba a la derecha -> Settings -> API & Integrations")
    print("   3. Copia el «Personal API token» (empieza por apify_api_)")
    try:
        tok = getpass.getpass("\n  Pégalo aquí (no se verá): ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n  Cancelado.")
        return 1
    if not tok:
        return 1
    entorno.guardar({"APIFY_TOKEN": tok})
    queda = linkedin.saldo()
    if queda is None:
        pantalla.aviso("El token no responde. Revísalo en console.apify.com")
        return 2
    print(f"\n  Apify configurado. Te quedan ${queda:.2f} este mes "
          f"(~{int(queda / 0.014)} leads con email).")
    print("\n  Pruébalo sin gastar nada:")
    print("      python cazador.py linkedin --cargo CEO --ciudad Madrid --presupuesto 0")
    return 0


def mostrar_estado() -> int:
    print(pantalla.BANNER)
    pantalla.tabla_estado(entorno.estado())
    if entorno.clave("AIRTABLE_PAT"):
        base = entorno.clave("AIRTABLE_BASE_ID")
        print(f"  Airtable: base {base or '(sin crear)'}")

        # Se le pregunta a Airtable, no al .env: el alumno puede haber borrado
        # la tabla a mano y el .env seguiria diciendo que existe.
        reales = None
        if base:
            try:
                tablas = airtable._tablas_de(base)
                if tablas is not None:
                    reales = {t["name"] for t in tablas}
            except Exception:
                reales = None

        for canal, cfg in airtable.CANALES.items():
            if reales is None:
                existe = bool(entorno.clave(cfg["var_tabla"]))
                nota = "" if existe else "   ->  python cazador.py airtable crear " + canal
                print(f"    tabla {cfg['tabla']:<9} {'lista' if existe else 'sin crear'}{nota}")
                continue
            existe = cfg["tabla"] in reales
            if existe:
                print(f"    tabla {cfg['tabla']:<9} lista")
            else:
                aviso = "no existe" if entorno.clave(cfg["var_tabla"]) else "sin crear"
                print(f"    tabla {cfg['tabla']:<9} {aviso}"
                      f"   ->  python cazador.py airtable crear {canal}")
        print()
    return 0


def mostrar_gasto() -> int:
    historial = coste.resumen_gastos()
    if not historial:
        print("\n  No has gastado nada todavía.")
        print("  Lo único que cuesta dinero es el canal de LinkedIn.\n")
        return 0
    print("\n  Gasto en Apify\n")
    total = 0.0
    for g in historial[-20:]:
        print(f"    {g['fecha']:<17} {g['descripcion'][:34]:<34} "
              f"{g['leads']:>4} leads   ${g['dolares']:.3f}")
        total += g["dolares"]
    print(f"\n    {'Total':<17} {'':<34} {sum(g['leads'] for g in historial):>4} leads   "
          f"${total:.2f}")
    print(pantalla.c("\n  Todo lo demás que has cazado ha sido gratis.\n", "gris"))
    return 0


def cazar_excluir(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="cazador excluir", add_help=True)
    p.add_argument("valor", nargs="?", default="", help="Teléfono, email o dominio")
    p.add_argument("--motivo", default="", help="Para acordarte de por qué")
    p.add_argument("--listar", action="store_true")
    ns = p.parse_args(argv)

    if ns.listar or not ns.valor:
        actuales = exclusiones.listar()
        if not actuales:
            print("\n  No has excluido a nadie todavía.\n")
        else:
            print(f"\n  {len(actuales)} contactos excluidos:\n")
            for a in actuales:
                print("    " + a)
            print()
        return 0

    tipo, valor = exclusiones.anadir(ns.valor, ns.motivo)
    print(f"\n  Excluido ({tipo}): {ns.valor}")
    print("  No volverá a salir en ningún CSV, JSON ni Airtable tuyo.\n")
    return 0


# ----------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    entorno.cargar()
    pantalla.preparar_consola()
    argv = sys.argv[1:] if argv is None else argv

    if not argv:
        return cazar(asistente())
    if argv[0] in ("-h", "--help", "ayuda", "--ayuda"):
        print(AYUDA)
        return 0

    # La retrocompatibilidad, en una línea: si no es un subcomando, es 'buscar'.
    # No hay ambigüedad porque ningún argumento de 'buscar' es posicional.
    if argv[0] not in SUBCOMANDOS:
        argv = ["buscar"] + argv

    comando, resto = argv[0], argv[1:]
    try:
        if comando == "estado":
            return mostrar_estado()
        if comando == "configurar":
            return configurar()
        if comando == "gasto":
            return mostrar_gasto()
        if comando == "excluir":
            return cazar_excluir(resto)
        if comando == "airtable":
            return cazar_airtable(resto)
        if comando == "linkedin":
            return cazar_linkedin(parsear_linkedin(resto))

        ns = parsear(resto)
        if not ns.nicho or not ns.ciudad:
            pantalla.aviso("Faltan datos.\n\n"
                           "   python cazador.py -n \"gimnasios\" -c \"Valencia\"\n"
                           "   O ejecútalo sin argumentos para el modo asistente.")
            return 2
        return cazar(ns)
    except KeyboardInterrupt:
        print("\nCacería interrumpida.")
        return 130
