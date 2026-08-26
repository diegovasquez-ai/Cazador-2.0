# Úsalo con cabeza

No soy abogado y esto no es asesoramiento legal. Es lo que hay que saber antes de escribirle a nadie, explicado sin adornos.

---

## Los dos canales no son lo mismo

Esta es la distinción que importa y casi nadie hace:

**El WhatsApp de una barbería es un dato de empresa.** Lo han publicado ellos, en su web y en su ficha de Google, precisamente para que les escribas. Escribirles es lo que esperan.

**«Ana Martín, directora de marketing en X, ana@x.com» son datos personales de una persona identificada.** Cambia el marco entero: aquí sí aplica el RGPD con todo su peso.

---

## Canal WhatsApp

- Son datos de contacto **profesionales y públicos**. Trátalos como tal: se le escribe al negocio, sobre su negocio.
- Se respeta el `robots.txt` de la web de cada negocio al rastrearla.
- **Google Maps**: El Cazador lee el mismo endpoint interno que usa la web de Google. Sus condiciones de servicio no permiten el acceso automatizado. Es **incumplimiento contractual, no delito**, y la consecuencia realista de abusar es que te limiten la IP un rato.

  Se dice aquí en vez de esconderlo, y por eso hay un interruptor para apagarlo: `-f osm`, o `CAZADOR_SIN_MAPS=1` en tu `.env`. Seguirás teniendo OpenStreetMap y la búsqueda web.

  Volúmenes de persona, no de empresa.

### Lo que de verdad te va a pasar con WhatsApp

No te van a demandar. **Te van a banear el número**, y eso sí duele porque suele ser el tuyo.

Con un número nuevo:

- **20-30 mensajes al día la primera semana.** Sube despacio a partir de ahí.
- **Nunca el mismo texto exacto.** Cambia el principio de cada mensaje.
- **Sin enlaces en el primer mensaje.** Es la señal de spam más fácil de detectar.
- **Si te bloquean 3 o 4 seguidos, para ese día.**

> 20 mensajes al día escritos a mano rinden más que 200 iguales. Y desde un número nuevo, 200 de golpe te lo bloquean el mismo día.

---

## Canal LinkedIn

Aquí hay obligaciones concretas, y son fáciles de cumplir:

- **Quién scrapea.** El Cazador no entra en LinkedIn: encarga la búsqueda a Apify, que es quien la ejecuta y quien responde de cómo obtiene los datos.
- **Artículo 14 del RGPD.** Cuando obtienes datos de alguien sin pedírselos directamente, tienes que decírselo **en el primer contacto**: quién eres y de dónde has sacado su contacto. Una línea basta, y la plantilla de `ejemplos/mensajes/b2b-linkedin.txt` ya la trae.
- **Base legal.** Interés legítimo para contacto profesional (art. 19 LOPDGDD en España), con la LSSI art. 21 vigilando el email comercial.
- **Derecho de oposición.** Tiene que poder decirte que pares, y tiene que ser fácil. Otra línea al final del mensaje.

Las dos líneas que cumplen ambas cosas caben en veinte palabras. No es burocracia: es la diferencia entre un email que se puede defender y uno que no.

---

## El opt-out no es un consejo, es un comando

```bash
python cazador.py excluir +34600000001 --motivo "pidió baja"
python cazador.py excluir ana@empresa.com
python cazador.py excluir empresa.com
```

A partir de ese momento **no vuelve a salir en ningún CSV, JSON ni Airtable tuyo**. Se filtra en toda exportación, siempre.

**No existe ningún flag para saltarse esa lista, y es deliberado.** No hay `--ignorar-exclusiones`, no lo busques. Es la diferencia entre un repo que predica ética y uno que la implementa.

La lista vive en `exclusiones.txt`, está en el `.gitignore` y es tuya: no se sube a ningún sitio.

---

## Resumen en cinco líneas

1. Negocio local = dato de empresa. Persona con nombre = dato personal, con más obligaciones.
2. En LinkedIn, di siempre quién eres y de dónde sacaste su contacto.
3. Si alguien te pide la baja: `cazador excluir`, y se acabó.
4. Volúmenes de persona. Pocos y buenos.
5. Si dudas de si un mensaje está bien, es que no lo está.
