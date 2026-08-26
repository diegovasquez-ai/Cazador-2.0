"""
El dinero. Todo lo que pueda costar un céntimo pasa por aquí.

Solo una cosa de El Cazador cuesta dinero: buscar personas en LinkedIn a través
de Apify. Google Maps, OpenStreetMap, la búsqueda web y Airtable son gratis.

REGLA: no se gasta nada sin que el usuario haya escrito algo a propósito.
Con terminal, escribiendo SI en mayúsculas. Sin terminal (n8n, cron, un
script), escribiendo un --presupuesto en dólares. Un flag tipo --si se copia
y se pega sin pensar; una cifra obliga a decidir.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Precios reales de los actores de harvestapi en Apify, por resultado.
PRECIO_PAGINA_BUSQUEDA = 0.10    # una página de hasta 25 perfiles
PRECIO_PERFIL = 0.004            # datos del perfil, sin email
PRECIO_PERFIL_EMAIL = 0.010      # datos del perfil + búsqueda de email
PERFILES_POR_PAGINA = 25

# La primerísima búsqueda se capa aunque pidan más: que el alumno vea qué
# devuelve de verdad antes de gastar en serio.
TOPE_PRIMERA_VEZ = 10

REGISTRO = Path("gastos.json")


class Cancelado(Exception):
    """El usuario dijo que no, o no había forma de preguntárselo."""


def paginas_para(limite: int) -> int:
    return max(1, (limite + PERFILES_POR_PAGINA - 1) // PERFILES_POR_PAGINA)


def estimar(limite: int, con_email: bool = True) -> dict:
    """Coste máximo de una búsqueda de LinkedIn. El real suele ser menor."""
    paginas = paginas_para(limite)
    busqueda = paginas * PRECIO_PAGINA_BUSQUEDA
    por_perfil = PRECIO_PERFIL_EMAIL if con_email else PRECIO_PERFIL
    return {
        "paginas": paginas,
        "busqueda": busqueda,
        "por_perfil": por_perfil,
        "perfiles": limite * por_perfil,
        "total": busqueda + limite * por_perfil,
    }


def techo_busqueda(limite: int) -> float:
    """
    Lo que hay que reservarle a Apify para el paso de búsqueda.

    No vale con reservar el coste de las páginas: el actor pide sitio para una
    página ENTERA de 25 perfiles aunque tú solo quieras 10, y si no lo tiene
    devuelve cero resultados sin dar ningún error. Cuesta media hora
    averiguarlo, así que queda escrito aquí.

        1 página =  $0,10 (la página)  +  25 x $0,004 (los perfiles)  =  $0,20

    Es un techo, no un cargo: solo se paga lo que de verdad se produzca.
    """
    return paginas_para(limite) * (PRECIO_PAGINA_BUSQUEDA
                                   + PERFILES_POR_PAGINA * PRECIO_PERFIL)


def techo_enriquecer(cuantos: int, con_email: bool = True) -> float:
    """Reserva para el enriquecimiento, con un 20% de margen."""
    precio = PRECIO_PERFIL_EMAIL if con_email else PRECIO_PERFIL
    return cuantos * precio * 1.2


def euros(dolares: float) -> float:
    """Aproximado y a propósito: es para dar idea de magnitud, no contabilidad."""
    return dolares * 0.92


def hay_terminal() -> bool:
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except Exception:
        return False


def es_primera_vez() -> bool:
    return not REGISTRO.exists()


def confirmar(detalle: dict, presupuesto: float | None = None,
              entrada=input, log=print, terminal=None) -> None:
    """
    Deja pasar o lanza Cancelado. `detalle` describe la búsqueda para pintarla.

    `entrada` y `terminal` se pueden inyectar para poder probar esto sin stdin
    y sin que ningún test acabe gastando dinero de verdad.
    """
    coste = detalle["coste"]
    if terminal is None:
        terminal = hay_terminal()

    if presupuesto is not None:
        # --presupuesto 0 es el simulacro: dime el precio y no gastes.
        # Va antes que el techo, porque si no, 0 se leería como "no te cabe".
        if presupuesto == 0:
            log(_panel(detalle))
            raise Cancelado("--presupuesto 0: solo te digo el precio. No he gastado nada.")
        # Techo duro. Si no cabe, ni se pregunta.
        if coste["total"] > presupuesto + 1e-9:
            raise Cancelado(
                f"La búsqueda costaría hasta ${coste['total']:.2f} y tu "
                f"--presupuesto es ${presupuesto:.2f}.\n"
                f"   Baja el --limite o sube el presupuesto. No he gastado nada."
            )
        log(_panel(detalle))
        log(f"  Dentro de tu presupuesto de ${presupuesto:.2f}. Adelante.")
        return

    # Sin terminal y sin presupuesto: falla cerrado, siempre.
    if not terminal:
        raise Cancelado(
            "LinkedIn no se ejecuta sin confirmación.\n\n"
            "   Estoy corriendo dentro de un script: no hay nadie a quien preguntar,\n"
            f"   y esto puede costar hasta ${coste['total']:.2f} de tu cuenta de Apify.\n\n"
            "   Dime cuánto aceptas gastar como máximo, en dólares:\n"
            f"       --presupuesto {coste['total']:.2f}\n\n"
            "   Con --presupuesto 0 te digo el precio y no gasto nada."
        )

    # 3) Con humano delante: que escriba SI.
    log(_panel(detalle))
    log("")
    log("  ¿Lanzo la búsqueda?")
    log("  Escribe  SI  (en mayúsculas) y pulsa Enter. Cualquier otra cosa la cancela.")
    try:
        respuesta = entrada("  > ").strip()
    except (EOFError, KeyboardInterrupt):
        raise Cancelado("Cancelado. No se ha gastado nada.")
    if respuesta != "SI":
        raise Cancelado(
            "Cancelado. No se ha gastado nada.\n"
            f"   Si querías gastar menos:  --limite 10  (${estimar(10)['total']:.2f})"
        )


def _panel(detalle: dict) -> str:
    c = detalle["coste"]
    filtros = detalle.get("filtros", {})
    lineas = [
        "",
        "  ┌────────────────────────────────────────────────────────────────┐",
        "  │  LINKEDIN  ·  ESTO CUESTA DINERO REAL DE TU CUENTA             │",
        "  └────────────────────────────────────────────────────────────────┘",
        "",
        "    Qué busco",
    ]
    for etiqueta, valor in filtros.items():
        if valor:
            lineas.append(f"      {etiqueta:<12} {valor}")
    lineas += [
        f"      {'Máximo':<12} {detalle['limite']} personas"
        + (" con email verificado" if detalle.get("con_email") else " (sin buscar email)"),
        "",
        "    Cuánto cuesta",
        f"      {'Búsqueda':<12} ${c['busqueda']:.2f}   ({c['paginas']} página(s) de hasta 25)",
        f"      {'Por persona':<12} ${c['por_perfil']:.3f}",
        f"      {'Máximo':<12} ${c['total']:.2f}   ≈ {euros(c['total']):.2f} €",
        "      Solo pagas lo que salga: las personas sin email no se cobran.",
    ]
    saldo = detalle.get("saldo")
    if saldo is not None:
        lineas += [
            "",
            "    Tu cuenta de Apify",
            f"      {'Disponible':<12} ${saldo:.2f}"
            f"      ->  después, ${max(0.0, saldo - c['total']):.2f} como mucho",
        ]
    lineas += [
        "",
        "    Esto es lo único de El Cazador que cuesta dinero.",
        "    Maps, OpenStreetMap, la búsqueda web y Airtable son gratis.",
    ]
    return "\n".join(lineas)


def apuntar(descripcion: str, leads: int, dolares: float) -> None:
    """Deja constancia del gasto para que `cazador gasto` pueda contarlo."""
    try:
        historial = json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else []
    except Exception:
        historial = []
    historial.append({
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "descripcion": descripcion,
        "leads": leads,
        "dolares": round(dolares, 4),
    })
    try:
        REGISTRO.write_text(json.dumps(historial, ensure_ascii=False, indent=1),
                            encoding="utf-8")
    except Exception:
        pass


def resumen_gastos() -> list[dict]:
    try:
        return json.loads(REGISTRO.read_text(encoding="utf-8"))
    except Exception:
        return []
