"""
Las claves del usuario: leerlas, guardarlas y decir qué desbloquea cada una.

El archivo .env se lee y se escribe desde aquí, sin python-dotenv, para que
instalar El Cazador siga siendo `pip install -r requirements.txt` y punto.

El alumno no debería tener que abrir nunca este archivo a mano: para eso está
`cazador configurar`, que lo escribe por él.
"""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def ruta_env() -> Path:
    """El .env del directorio actual manda; si no, el de al lado del paquete."""
    local = Path.cwd() / ".env"
    return local if local.exists() else RAIZ / ".env"


def cargar() -> None:
    """
    Lee un .env sencillo (CLAVE=valor) si existe. Usa setdefault, así que una
    variable de entorno de verdad siempre gana sobre el archivo.
    """
    for ruta in (Path.cwd() / ".env", RAIZ / ".env"):
        if not ruta.exists():
            continue
        for linea in ruta.read_text(encoding="utf-8", errors="ignore").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, _, valor = linea.partition("=")
            os.environ.setdefault(clave.strip(), valor.strip().strip("'\""))


def guardar(nuevas: dict) -> Path:
    """
    Escribe o actualiza claves en el .env conservando comentarios y orden.

    Conservar los comentarios importa: el .env del alumno es también su
    chuleta de dónde sacó cada clave y qué cuesta cada cosa.
    """
    ruta = ruta_env()
    lineas = []
    if ruta.exists():
        lineas = ruta.read_text(encoding="utf-8", errors="ignore").splitlines()
    elif (RAIZ / ".env.example").exists():
        lineas = (RAIZ / ".env.example").read_text(encoding="utf-8",
                                                   errors="ignore").splitlines()

    pendientes = dict(nuevas)
    salida = []
    for linea in lineas:
        desnuda = linea.strip()
        if desnuda and not desnuda.startswith("#") and "=" in desnuda:
            clave = desnuda.split("=", 1)[0].strip()
            if clave in pendientes:
                salida.append(f"{clave}={pendientes.pop(clave)}")
                continue
        salida.append(linea)

    if pendientes:
        salida.append("")
        for clave, valor in pendientes.items():
            salida.append(f"{clave}={valor}")

    ruta.write_text("\n".join(salida).rstrip() + "\n", encoding="utf-8")
    for clave, valor in nuevas.items():
        os.environ[clave] = valor

    # En Mac y Linux, que no lo lea todo el sistema.
    try:
        if os.name != "nt":
            ruta.chmod(0o600)
    except Exception:
        pass
    return ruta


def clave(nombre: str) -> str:
    return os.environ.get(nombre, "").strip()


# Qué hay disponible y qué desbloquea. El orden es el de la pantalla de estado:
# primero lo que funciona sin hacer nada, luego lo opcional.
CAPACIDADES = [
    ("Google Maps",    None,             "gratis, sin registro",  "negocios locales con teléfono y web"),
    ("OpenStreetMap",  None,             "gratis, sin registro",  "completa el mapa"),
    ("Búsqueda web",   None,             "gratis, sin registro",  "los que no salen en el mapa"),
    ("Airtable",       "AIRTABLE_PAT",   "gratis",                "guardar leads con estado y seguimiento"),
    ("LinkedIn",       "APIFY_TOKEN",    "de pago, ~$0,014/lead", "CEOs y directores con email"),
    ("Firecrawl",      "FIRECRAWL_KEY",  "gratis, 500/mes",       "rescata webs que cargan por JavaScript"),
]


def estado() -> list[tuple]:
    """[(nombre, activo, coste, beneficio)] para pintar la tabla de estado."""
    filas = []
    for nombre, var, coste, beneficio in CAPACIDADES:
        activo = True if var is None else bool(clave(var))
        filas.append((nombre, activo, coste, beneficio, var))
    return filas


def hay_internet() -> bool:
    """
    Solo se llama cuando algo ya ha fallado: distinguir 'no hay resultados' de
    'no hay red' cambia por completo el mensaje que le damos al alumno.
    """
    import httpx
    for url in ("https://www.google.com/generate_204",
                "https://connectivitycheck.gstatic.com/generate_204"):
        try:
            httpx.head(url, timeout=3)
            return True
        except Exception:
            continue
    return False
