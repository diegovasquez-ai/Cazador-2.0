# Úsalo con cabeza

No soy abogado y esto no es asesoramiento legal. Es lo que hay que saber antes de escribirle a nadie, explicado sin adornos.

---

## De qué datos estamos hablando

**El WhatsApp de una barbería es un dato de empresa.** Lo han publicado ellos, en su web y en su ficha de Google, precisamente para que les escribas. Escribirles es lo que esperan.

Eso no es un cheque en blanco: sigue siendo un contacto de una persona real que atiende ese número.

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

## Resumen en cuatro líneas

1. Es un dato de empresa, publicado para que les escribas. Escribe como quien contacta a un negocio.
2. Di en el primer mensaje quién eres. Una línea basta.
3. Si alguien te pide la baja: `cazador excluir`, y se acabó.
4. Volúmenes de persona. Pocos y buenos. Si dudas de si un mensaje está bien, es que no lo está.