"""
Datos de ejemplo para pruebas.py.

Viven aquí y no en pruebas.py para que aquel se lea de arriba abajo sin
tropezarse con mil líneas de JSON.

FICHA_MAPS es una ficha REAL de Google Maps con los datos cambiados: el nombre,
el teléfono, la web, la dirección y los identificadores son inventados, pero la
ESTRUCTURA -que es justo lo que se prueba: que el nombre esté en la posición
11, el rating en la 4-7, la dirección en la 39- es exactamente la que devuelve
Google.

Se guarda como texto JSON y no como literal de Python porque el original viene
lleno de null, y convertirlo a None lo alejaría de lo que Google manda de
verdad.

Ojo: si Google cambia el formato, estas pruebas seguirán pasando y la caza real
fallará. Ese hueco lo tapa una comprobación contra Google de verdad, no esta.
"""

import json

FICHA_MAPS = json.loads(r'''
["ue2OaqSBH8uk1sQP1NX1wQY", "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQ8BcIBSgA", ["C. Falsa, 1, 6", "C. Falsa, 1", "C. Falsa, 1"], null, [null, null, null, ["https://search.google.com/local/reviews?placeid=ChIJdQrJ5cspQg0R_rBlZAI7VOw&q=barberias+en+Madrid&authuser=0&hl=es&gl=ES", "473 reseñas", null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQ6W4IFigB"], null, null, null, 4.9, 473], null, null, null, null, [null, null, 40.4219911, -3.6988708999999997], "0xAAAA:0xBBBB", "Barbería de Prueba", null, ["Barbería", "Peluquería"], "C. Falsa, 1", null, null, null, "Barbería de Prueba, C. Falsa, 1, 6, C. Falsa, 1, C. Falsa, 1", null, null, null, null, null, null, [null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, [[[1], "Favoritos", null, 1, null, null, null, null, null, null, null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQwaQDCCMoAA"], [[2], "Lugares que visitar", null, 1, null, null, null, null, null, null, null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQwaQDCCQoAQ"], [[7], "Planes de viaje", null, 1, null, null, null, null, null, null, null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQwaQDCCUoAg"], [[4], "Sitios destacados", null, 1, null, null, null, null, null, null, null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQwaQDCCYoAw"], [[8], "Sitios guardados", null, 1, null, null, null, null, null, null, null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQwaQDCCcoBA"]], null, null, null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQ0JcGCCIoEg"], null, null, null, null, "Europe/Madrid", null, null, null, null, null, null, null, null, "C. Falsa, 1, Centro, 28001 Madrid", null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, 1, null, null, null, null, null, 1, null, null, null, null, null, null, null, [[[3, null, null, null, 21633, ["Reservar online", [null, null, ["https://barberia-de-prueba.es/UtRN7TyoHibWcZKr5KXAekJJjvlSoNprg%3D%3D", ["https://barberia-de-prueba.es/UtRN7TyoHibWcZKr5KXAekJJjvlSoNprg%3D%3D", null, null, null, ",AOvVaw2uDT-4TsitpqrwuQeEyq4l,,0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQtxwIKigA,"]]], 0, 64, 155425, null, null, "Programar cita con Barbería de Prueba", null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQ0KoKCCkoAA", "Reservar", null, 0, null, null, null, null, null, null, null, null, 0, null, [1], ["Booksy", null, ["https://lh3.googleusercontent.com/XYBxhBeYj3pGbavEGdVvxSd6z9Z5WmKirTf3y2du8kXqF0tRQKO5Ne7GlXm-7JV4MA", "Booksy", [80, 80]], 10000009]]]]], null, null, "ChIJEJEMPLO", null, null, null, ["C. Falsa, 1", "C. Falsa, 1, 6", "C. Falsa, 1, 6", "Madrid"], null, null, null, null, null, [null, "SearchResult.TYPE_PERSONAL_CARE", ["SearchResult.TYPE_PERSONAL_CARE", "ES", 32, 84, 85, 151], "Barbería de Prueba", [null, null, 188, 187, 1166, 186]], "/g/11trtm6xsr", null, null, null, null, null, null, null, null, null, null, [], null, null, null, null, null, null, null, null, null, "es", null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, 0, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, [0], null, null, null, null, null, null, null, null, null, null, "https://lh4.googleusercontent.com/-7j3g0oXSKR4/AAAAAAAAAAI/AAAAAAAAAAA/KRJ7GZYdyL8/s44-p-k-no-ns-nd/photo.jpg", null, null, null, null, null, null, null, [1], "Madrid", null, null, null, null, null, null, null, null, null, null, null, [["+34 641 55 61 64", [["+34 641 55 61 64", 1], ["+34 641 55 61 64", 2]], null, "+34 641 55 61 64", null, ["tel:641556164", null, null, "0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQ_doBCBMoDQ"]]], null, null, [null, null, null, null, null, "000000000000000000", "000000000000000000"], null, [[[7, [["Barbería de Prueba"], ["C. Falsa, 1, 6"], ["C. Falsa, 1"], ["C. Falsa, 1"]]], [2, [["Barbería de Prueba, C. Falsa, 1, 6, C. Falsa, 1, C. Falsa, 1"]]], [1, [["C. Falsa, 1, 6, C. Falsa, 1, C. Falsa, 1"]]], [4, [["Madrid"]]]], ["C. Falsa, 1", "C. Falsa, 1, 6", "C. Falsa, 1, 6", "Madrid", "28004", "Madrid", "ES"]], null, null, null, null, null, null, null, null, null, null, null, null, [null, [["0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQgLcGCBgoEA", ["Amigable con la comunidad LGBTQ+"], null, "https://gstatic.com/local/placeinfo/lgbtq_friendly_ic_24dp.png", "https://gstatic.com/local/placeinfo/lgbtq_friendly_ic_24dp.png", null, null, null, null, null, null, 1]], null, [[4, ["0ahUKEwjkwY_Xtr6WAxVLkpUCHdRqPWgQgLcGCBcoDw", ["Amigable con la comunidad LGBTQ+"], null, "https://gstatic.com/local/placeinfo/lgbtq_friendly_ic_24dp.png", "https://gstatic.com/local/placeinfo/lgbtq_friendly_ic_24dp.png", null, null, null, null, null, null, 1]]]], null, null, null, null, null, null, [[["miércoles", 3, [2026, 8, 26], [["10:30–21:00", [[10, 30], [21]]]], 0, 1], ["jueves", 4, [2026, 8, 27], [["10:30–21:00", [[10, 30], [21]]]], 0, 1], ["viernes", 5, [2026, 8, 28], [["10:30–21:00", [[10, 30], [21]]]], 0, 1], ["sábado", 6, [2026, 8, 29], [["10:30–20:00", [[10, 30], [20]]]], 0, 1], ["domingo", 7, [2026, 8, 30], [["Cerrado"]], 0, 2], ["lunes", 1, [2026, 8, 31], [["10:30–21:00", [[10, 30], [21]]]], 0, 1], ["martes", 2, [2026, 9, 1], [["11:00–21:00", [[11], [21]]]], 0, 1]], [["miércoles", 3, [2026, 8, 26], [["10:30–21:00", [[10, 30], [21]]]], 0, 1], 0, 1, null, ["Abierto · Cierre: 21:00", [[0, 7, [null, [4281040703, 4285388172]]]]], ["Abierto · Cierre: 21:00", [[0, 7, [null, [4281040703, 4285388172]]]]], null, [20], ["Abierto", [[0, 7, [null, [4281040703, 4285388172]]]]]], 3, null, null, null, 1], null, 2, null, null, null, "ChNiYXJiZXJpYXMgZW4gTWFkcmlkWhUiE2JhcmJlcmlhcyBlbiBtYWRyaWSSAQtiYXJiZXJfc2hvcJoBJENoZERTVWhOTUc5blMwVkpRMEZuU1VOeWR6aHRiM0IzUlJBQuABAPoBBAgAEEc", null, null, null, null, 2, null, null, null, null, null, null, null, null, null, null, null, null, [["0xAAAA:0xBBBB", null, null, "/g/11trtm6xsr", "ChIJEJEMPLO", "000000000000000000", "000000000000000000"]], null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, "ES", null, null, null, null, null, null, null, null, null, null, null, null, null, null, 1, 0]
''')


# --- HTML de tres webs tipo, una por cada nivel de confianza ---------------

HTML_BOTON_WA = """
<html><body>
  <h1>Barbería de Prueba</h1>
  <a class="flotante" href="https://wa.me/34615358083">Escríbenos por WhatsApp</a>
  <a href="mailto:hola@barberia-de-prueba.es">hola@barberia-de-prueba.es</a>
</body></html>
"""

HTML_MOVIL_SUELTO = """
<html><body>
  <nav><a href="/servicios">Servicios</a><a href="/donde-estamos">Dónde estamos</a></nav>
  <h1>Barbería de Prueba</h1>
  <p>Reserva llamando al 615 35 80 83 de 10 a 20h.</p>
</body></html>
"""

HTML_FIJO = """
<html><body>
  <h1>Barbería de Prueba</h1>
  <p>Teléfono: 910 34 03 63</p>
</body></html>
"""
