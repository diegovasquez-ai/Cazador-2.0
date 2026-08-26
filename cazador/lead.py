"""
El contrato: qué lleva un lead desde que se descubre hasta que se guarda.

Un lead es un dict normal y corriente. Este módulo solo garantiza que SIEMPRE
tenga todas las claves (aunque estén vacías), para que nadie tenga que escribir
.get() defensivo en cada línea.

Por dónde pasa y qué le añade cada etapa:

    fuentes/   ->  nombre, web, telefono, direccion...   (lo que publique la fuente)
    rastrear   ->  + whatsapp, confianza, email          (entrando en su web)
    exportar   ->  + whatsapp_bonito, enlace_whatsapp, mensaje

DOS TIPOS DE LEAD
  "negocio"  tiene web y/o teléfono. Se rastrea su web a por el WhatsApp.
             Lo devuelven las fuentes maps, osm, web y serper.
  "persona"  tiene cargo y empresa. No se rastrea (no tiene web propia), salvo
             que traiga la de su empresa. Lo devuelve la fuente linkedin.

¿Por qué un dict y no una dataclass? Porque rastrear hace dict(negocio) y
exportar hace json.dumps(filas): con dicts eso sale gratis. Y porque Maps y
LinkedIn traen campos disjuntos de verdad — una clase con 25 campos de los que
la mitad están siempre vacíos documenta peor que esta tabla.
"""

NEGOCIO = "negocio"
PERSONA = "persona"

# Todas las claves que puede tener un lead, con su valor por defecto.
CAMPOS = {
    # --- comunes a los dos canales ---------------------------------------
    "tipo": NEGOCIO,
    "nombre": "",
    "fuente": "",       # google_maps, osm, web, serper, linkedin
    "web": "",
    "email": "",
    "telefono": "",     # tal cual lo publica la fuente, sin normalizar
    "direccion": "",
    "ciudad": "",
    "nicho": "",
    # --- los rellena rastrear.py ------------------------------------------
    "whatsapp": "",       # móvil en E.164, ya validado
    "whatsapp_osm": "",   # el que OSM declara en la etiqueta contact:whatsapp
    "confianza": "",      # alta | media | baja
    # --- solo Google Maps --------------------------------------------------
    "rating": "",
    "categoria": "",
    "lat": "",
    "lng": "",
    # --- solo LinkedIn -----------------------------------------------------
    "cargo": "",
    "empresa": "",
    "linkedin_url": "",
    "linkedin_id": "",
}


def nuevo(**datos) -> dict:
    """
    Un lead con todas las claves. Lo que no pases queda como "".

        >>> l = nuevo(nombre="Barbería Grasso", telefono="+34641556164")
        >>> l["cargo"]        # existe aunque sea un negocio
        ''
    """
    lead = dict(CAMPOS)
    for clave, valor in datos.items():
        if valor is None or valor == []:
            continue
        lead[clave] = valor
    return lead


def fusionar(a: dict, b: dict) -> dict:
    """
    Une dos leads del mismo negocio. Gana el valor no vacío; si los dos tienen,
    gana el primero (que viene de la fuente más fiable, porque descubrir()
    consulta Maps antes que OSM).

    Sin esto perderíamos datos: cuando Maps y OSM traen la misma inmobiliaria,
    Maps aporta el rating y OSM a veces el email. Quedarse solo con uno de los
    dos tira la mitad de la información.
    """
    salida = dict(a)
    for clave, valor in b.items():
        if valor and not salida.get(clave):
            salida[clave] = valor
    return salida


def clave_dedup(lead: dict) -> str:
    """
    Con qué decidimos que dos leads son el mismo. En este orden porque va de
    más identificativo a menos: dos negocios distintos no comparten WhatsApp,
    pero sí pueden llamarse parecido.
    """
    for campo in ("whatsapp", "email", "linkedin_id", "web"):
        valor = (lead.get(campo) or "").strip().lower()
        if valor:
            return valor
    return (lead.get("nombre") or "").strip().lower()
