"""
Escritura de resultados: CSV (para Excel y Sheets) y JSON (para automatizar).

Los dos canales sacan columnas distintas, porque los datos son distintos: de
una barbería quieres el WhatsApp y la confianza; de un director, el cargo, la
empresa y si su email es fiable.

Las columnas que van vacías en toda la tabla no se escriben. Un CSV de
WhatsApp no lleva una columna "Cargo" en blanco de arriba abajo.
"""

import csv
import json
from pathlib import Path
from urllib.parse import quote

from . import exclusiones
from . import lead
from . import telefono as tel
from .paises import Pais

# El canal WhatsApp escribe estas columnas, en este orden.
COLUMNAS_WHATSAPP = [
    "nombre", "whatsapp", "whatsapp_bonito", "enlace_whatsapp", "confianza",
    "email", "web", "telefono", "categoria", "rating", "direccion",
    "ciudad", "nicho", "fuente", "mensaje",
]

# El canal LinkedIn, estas otras.
COLUMNAS_LINKEDIN = [
    "nombre", "cargo", "empresa", "linkedin_url", "email", "email_calidad",
    "titular", "web", "empresa_linkedin", "ciudad", "antiguedad",
    "seguidores", "contactos", "nicho", "fuente", "asunto", "mensaje", "sobre",
]

ORDEN_CONF = {"alta": 0, "media": 1, "baja": 2, "": 3}


def columnas(filas: list[dict], canal: str = "whatsapp") -> list[str]:
    """
    Las columnas del canal, quitando las que están vacías en TODAS las filas.
    Con la lista vacía devuelve el juego completo, que es lo que espera quien
    lee la cabecera para saber qué se puede recibir.
    """
    base = COLUMNAS_LINKEDIN if canal == "linkedin" else COLUMNAS_WHATSAPP
    if not filas:
        return list(base)
    return [c for c in base if any(f.get(c) not in (None, "") for f in filas)]


def _mensaje(plantilla: str, l: dict, nicho: str, ciudad: str) -> str:
    """
    Rellena la plantilla. Campos disponibles:
      {nombre} {ciudad} {nicho} {web}          en los dos canales
      {cargo} {empresa}                        solo en LinkedIn
    """
    if not plantilla:
        return ""
    try:
        return plantilla.format(
            nombre=l.get("nombre", ""),
            ciudad=ciudad or l.get("ciudad", ""),
            nicho=nicho,
            web=l.get("web", ""),
            cargo=l.get("cargo", ""),
            empresa=l.get("empresa", ""),
        ).strip()
    except (KeyError, IndexError):
        return plantilla.strip()


def preparar(leads: list[dict], pais: Pais, nicho: str, ciudad: str,
             solo_whatsapp: bool = True, plantilla: str = "",
             canal: str = "whatsapp", requiere: tuple | None = None) -> list[dict]:
    """
    Deja los leads listos para escribir: filtra, deduplica, ordena y rellena
    el primer mensaje.

    requiere=("whatsapp",)          se queda solo con los que tengan WhatsApp
    requiere=("email",)             ídem con email  (lo normal en LinkedIn)
    requiere=("whatsapp","email")   con cualquiera de los dos vale
    requiere=None                   lo decide solo_whatsapp, como en la v1
    """
    if requiere is None:
        requiere = ("whatsapp",) if solo_whatsapp else ()

    bloqueados = exclusiones.cargar()
    filas, vistos, excluidos = [], set(), 0

    for l in leads:
        if exclusiones.esta_bloqueado(l, bloqueados):
            excluidos += 1
            continue
        if requiere and not any(l.get(c) for c in requiere):
            continue

        k = lead.clave_dedup(l)
        if k and k in vistos:
            continue
        if k:
            vistos.add(k)

        msj = _mensaje(plantilla, l, nicho, ciudad)
        fila = dict(l)
        fila["mensaje"] = msj
        fila["ciudad"] = l.get("ciudad") or ciudad
        fila["nicho"] = l.get("nicho") or nicho

        if canal != "linkedin":
            wa = l.get("whatsapp", "")
            enlace = tel.enlace(wa)
            if enlace and msj:
                enlace += "?text=" + quote(msj)
            fila["whatsapp_bonito"] = tel.bonito(wa, pais)
            fila["enlace_whatsapp"] = enlace

        filas.append(fila)

    if excluidos:
        print(f"  {excluidos} contactos excluidos: te habían pedido que no les escribieras.")

    if canal == "linkedin":
        filas.sort(key=lambda f: (0 if f.get("email") else 1,
                                  (f.get("nombre") or "").lower()))
    else:
        filas.sort(key=lambda f: (ORDEN_CONF.get(f.get("confianza", ""), 9),
                                  (f.get("nombre") or "").lower()))
    return filas


def escribir(filas: list[dict], destino: str, canal: str = "whatsapp") -> tuple[Path, Path]:
    ruta = Path(destino)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    csv_p = ruta.with_suffix(".csv")
    json_p = ruta.with_suffix(".json")

    cols = columnas(filas, canal)
    # utf-8-sig para que Excel no rompa los acentos.
    with open(csv_p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)

    json_p.write_text(json.dumps(filas, ensure_ascii=False, indent=2), encoding="utf-8")
    return csv_p, json_p


def resumen(filas: list[dict], total: int, canal: str = "whatsapp") -> str:
    """El bloque de números del final. Enseña también lo que NO salió."""
    if canal == "linkedin":
        con = sum(1 for f in filas if f.get("email"))
        buenos = sum(1 for f in filas if f.get("email_calidad") == "valid")
        tasa = (con / total * 100) if total else 0
        return (f"  {total:3}  personas encontradas\n"
                f"  {con:3}  con email                            {tasa:.0f}% de acierto\n"
                f"       de los cuales {buenos} verificados como válidos")

    porconf = {}
    for f in filas:
        porconf[f.get("confianza", "")] = porconf.get(f.get("confianza", ""), 0) + 1
    con = len(filas)
    tasa = (con / total * 100) if total else 0
    lineas = [
        f"  {total:3}  negocios revisados",
        f"  {con:3}  con móvil                            {tasa:.0f}% de acierto",
    ]
    etiquetas = {
        "alta": "tienen botón de WhatsApp en su propia web   <- empieza por aquí",
        "media": 'móvil publicado junto a la palabra "WhatsApp"',
        "baja": "móvil suelto: míralo antes de escribir",
    }
    for nivel in ("alta", "media", "baja"):
        if porconf.get(nivel):
            lineas.append(f"       {nivel:<6} {porconf[nivel]:3}   {etiquetas[nivel]}")
    correos = sum(1 for f in filas if f.get("email"))
    if correos:
        lineas.append(f"  {correos:3}  con email")
    if total > con:
        lineas.append(f"  {total - con:3}  sin forma de contacto      (los sacas igual con  --todos)")
    return "\n".join(lineas)
