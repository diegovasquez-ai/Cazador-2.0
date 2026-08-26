# El Cazador 2.0

**Le dices un nicho y una ciudad. Te devuelve los negocios con su WhatsApp.**
**Le dices un cargo y un sector. Te devuelve a quien decide, con su email.**

Sin cuenta, sin tarjeta y sin API key para empezar.

```
$ python cazador.py -n "barberías" -c "Getafe"

  barberías · Getafe, España (+34)
  máximo 40 · coste 0,00 €

> Google Maps                                             [fuente 1 de 1]
  página 1    20 negocios     19 con teléfono   16 con web
  página 2    20 negocios     20 con teléfono   10 con web
  28 nuevos, 12 que ya tenía (fusionados)

> 28 negocios únicos, sin repetir.
> 9 con móvil directo del mapa | 14 webs por visitar | 5 sin web ni móvil
  (entro en la portada y el contacto de cada una, 10 a la vez)
  · 14/14 webs visitadas · 20 con móvil

════════════════════════════════════════════════════════════════
  CACERÍA TERMINADA                    barberías · Getafe
════════════════════════════════════════════════════════════════

   28  negocios revisados
   20  con móvil                            71% de acierto
       alta     3   tienen botón de WhatsApp en su propia web   <- empieza por aquí
       media   17   móvil publicado junto a la palabra "WhatsApp"
    5  con email
    8  sin forma de contacto      (los sacas igual con  --todos)

  Archivos
    resultados/barberias-getafe-20260826-0933.csv    ábrelo en Excel o Sheets
    resultados/barberias-getafe-20260826-0933.json   para n8n, Make o código

  Tiempo 34s   ·   Coste 0,00 €
```

Eso es una ejecución real, no un ejemplo inventado.

---

## Los dos canales

| | **WhatsApp** | **LinkedIn** |
|---|---|---|
| A quién llega | El **negocio**: barbería, gimnasio, clínica, inmobiliaria | La **persona que decide**: CEO, director, fundador |
| De dónde sale | Google Maps + su propia web | Apify (buscar → filtrar → enriquecer) |
| Qué te da | Móvil con WhatsApp y su nivel de confianza | Nombre, cargo, empresa, perfil y email verificado |
| Coste | **0 €** | **$0,014 por lead** |
| Cuándo usarlo | Negocio local, ticket bajo o medio | B2B, ticket alto |

Los dos terminan en tu Airtable, en **dos tablas distintas**, porque a una barbería le mandas un audio y a un director un email: no se trabajan igual y no deben compartir columnas.

**Tabla WhatsApp** (7 columnas) — Nombre · Correo · WhatsApp · Sitio Web · **Estado** · N° follow-ups · Próximo seguimiento

**Tabla LinkedIn** (11 columnas) — Nombre · **Cargo** · **Empresa** · **Perfil LinkedIn** · Correo · **Calidad email** · Asunto · Primer mensaje · **Estado** · N° follow-ups · Próximo seguimiento

Son cortas a propósito: **una columna solo se queda si cambia lo que haces a continuación.** El resto de los datos van en el CSV, que se lo lleva todo. Una tabla de prospección con treinta columnas acaba siendo una que no abre nadie.

Las dos que más te van a cambiar el día:

- **Estado** — tu embudo, de "No contactado" a "Reunión agendada". Es la columna sobre la que filtras cada mañana.
- **Calidad email** — mandar a un `risky` te quema la reputación del dominio. Escribe a los `valid` y verifica los `risky` aparte.

La **confianza** del WhatsApp y el enlace de chat directo van en el CSV, no en Airtable: sirven para decidir a quién escribes primero, no para llevarle el seguimiento.

Cada tabla tiene sus propias etapas y se crean por separado: puedes empezar por una y añadir la otra cuando quieras.

---

## Empieza en 2 minutos

```bash
git clone https://github.com/diegovasquez-ai/Cazador-2.0
cd Cazador-2.0
pip install -r requirements.txt

python cazador.py -n "barberías" -c "Getafe"
```

Ya está. No hay que registrarse en nada.

¿No tienes Python o nunca has usado una terminal? → **[INSTALAR.md](INSTALAR.md)**

¿Prefieres que te vaya preguntando? Ejecuta `python cazador.py` sin nada más.

---

## Los comandos que vas a usar

```bash
# Negocios de tu ciudad, con su WhatsApp
python cazador.py -n "gimnasios" -c "Valencia" -l 100 -m

# Quien decide, con su email  (te dice el precio antes de gastar)
python cazador.py linkedin --cargo "director de marketing" \
    --sector inmobiliaria --ciudad Madrid --limite 25 --presupuesto 0.40

# Conecta tu Airtable y tu Apify. Valida las claves en el momento.
python cazador.py configurar

# Crea la tabla del canal que vayas a usar
python cazador.py airtable crear whatsapp
python cazador.py airtable crear linkedin

# ¿Tienes varias bases? Dile en cuál
python cazador.py airtable crear whatsapp --base appXXXXXXXXXXXX

# Qué tienes activo
python cazador.py estado

# Alguien te pidió la baja: no vuelve a salir en ninguna lista tuya
python cazador.py excluir +34600000001 --motivo "pidió baja"
```

---

## Las tres confianzas

Es la columna que más te va a ahorrar. Google Maps publica el teléfono del negocio, pero **la mitad son fijos**, y un fijo no sirve para WhatsApp. Así que El Cazador entra en su web a buscar el móvil, y te dice de dónde ha salido cada número:

| Confianza | De dónde sale | Qué significa |
|---|---|---|
| **alta** | Enlace `wa.me` en su propia web | El dueño ha dicho literalmente "escríbeme por WhatsApp". Empieza por estos. |
| **media** | Móvil junto a la palabra "WhatsApp", o publicado en el mapa | Casi seguro que es su WhatsApp. |
| **baja** | Un móvil suelto en la página | Suele serlo, pero míralo antes de escribir. |

Medido sobre 95 barberías de Madrid:

```
  46%  el teléfono de Maps ya era un móvil
  51%  era un fijo: inservible para WhatsApp
  80%  de esos fijos se rescatan entrando en su web
  ---
 ~86%  acaban con un móvil
```

La mayoría de los rescates son de confianza **baja**. Decir que están confirmados sería mentirte, y por eso la columna existe.

---

## Qué te llevas

**Canal WhatsApp** — `nombre, whatsapp, whatsapp_bonito, enlace_whatsapp, confianza, email, web, telefono, categoria, rating, direccion, ciudad, nicho, fuente, mensaje`

**Canal LinkedIn** — `nombre, cargo, empresa, linkedin_url, email, email_calidad, titular, web, empresa_linkedin, ciudad, antiguedad, seguidores, contactos, nicho, fuente, asunto, mensaje, sobre`

Las columnas que van vacías en toda la tabla no se escriben.

`enlace_whatsapp` se abre en el navegador y arranca la conversación con el mensaje ya escrito. El botón de enviar lo pulsas tú.

---

## El primer mensaje

`mensaje.txt` es tu plantilla. Acepta `{nombre}`, `{ciudad}`, `{nicho}`, `{web}` y, en LinkedIn, `{cargo}` y `{empresa}`.

```
Hola {nombre}, os vi entre las {nicho} de {ciudad}.
```

Cámbialo. En serio: la plantilla tal cual se nota a un kilómetro.

> **20 mensajes al día escritos a mano rinden más que 200 iguales.**
> Y desde un número nuevo, 200 de golpe te lo bloquean.

---

## Cuánto cuesta

| | |
|---|---|
| Google Maps, OpenStreetMap, búsqueda web | **gratis**, sin registro |
| Airtable | **gratis** |
| Firecrawl (opcional) | gratis, 500 páginas/mes |
| **LinkedIn vía Apify** | **$0,014 por lead con email** |

Apify regala $5 al mes: unos **357 leads con email** sin poner tarjeta.

LinkedIn es lo único que cuesta dinero, y hay cuatro barreras antes de gastar un céntimo:

1. El techo lo impone Apify, no nuestro código.
2. Se comprueba tu saldo antes de lanzar nada.
3. Tu primera búsqueda se capa a 10 personas, para que veas qué devuelve.
4. Hay que escribir **`SI`** en mayúsculas. Y si no hay nadie en la terminal (n8n, cron), exige `--presupuesto` y falla cerrado.

```bash
# ¿Cuánto costaría? Te lo digo sin gastar nada:
python cazador.py linkedin --cargo CEO --ciudad Madrid --presupuesto 0

# Cuánto llevas gastado
python cazador.py gasto
```

---

## Úsalo con cabeza

- Son datos de contacto **profesionales y públicos**, publicados por los propios negocios para que les escribas. Trátalos así.
- Se respeta el `robots.txt` de la web de cada negocio.
- **Google Maps**: se lee el mismo endpoint que usa su web. Sus condiciones no permiten el acceso automatizado; es incumplimiento contractual, no delito, y la consecuencia real de abusar es que te bloqueen la IP un rato. Volúmenes de persona, no de empresa. Si prefieres no usarlo: `-f osm`, o `CAZADOR_SIN_MAPS=1` en tu `.env`.
- **LinkedIn son datos personales de gente identificada.** Cambia el marco: el RGPD te obliga a decirle en tu primer mensaje quién eres y de dónde sacaste su contacto. Una línea basta, y la plantilla la trae.
- **Si alguien te pide la baja**: `python cazador.py excluir <su número>`. A partir de ahí no vuelve a salir en ningún CSV, JSON ni Airtable tuyo. **No hay ningún flag para saltarse esa lista**, y es a propósito.
- **WhatsApp no te va a demandar, te va a banear el número.** Máximo 20-30 mensajes al día la primera semana con un número nuevo, nunca el mismo texto exacto, y sin enlaces en el primer mensaje.

Más detalle en [docs/09-legal.md](docs/09-legal.md).

---

## Preguntas frecuentes

**¿Necesito pagar algo?**
No. Los negocios locales con WhatsApp salen gratis y sin registrarte. Solo el canal de LinkedIn cuesta, y te avisa antes.

**¿Por qué de 100 negocios solo saco 30?**
No todos publican un móvil. La tasa real ronda el 70-86% según el nicho, y verás el desglose al final de cada caza. Es mejor saber la cifra de verdad que inflarla.

**Me salen pocos resultados.**
Prueba con el nombre común y en plural (`peluquerías`, no `salón unisex premium`), y con la ciudad completa. `python cazador.py -n x -c y --detalle` te enseña qué está descartando y por qué.

**¿Funciona fuera de España?**
Sí, en 26 países. Probado en España, Chile, México y Estados Unidos. `-p CL`, `-p MX`...

**¿Puedo automatizarlo?**
Sí. Todo sale también en JSON, y los códigos de salida son estables (0 ok, 1 sin resultados, 2 configuración, 3 servicio externo). En scripts, LinkedIn exige `--presupuesto`.

---

## Cómo está hecho

```
cazador/
  fuentes/       maps.py  osm.py  web.py  serper.py  linkedin.py
  rastrear.py    entra en la web del negocio a por el WhatsApp
  airtable.py    crea las tablas y sube deduplicando
  coste.py       lo que impide que se gaste dinero solo
  exclusiones.py el opt-out, sin forma de desactivarlo
  lead.py        el contrato de datos entre capas
```

**¿Quieres añadir tu propia fuente?** Copia `cazador/fuentes/osm.py`, escribe tu `buscar()` y añade una línea en `cazador/fuentes/__init__.py`. Nada más.

```bash
python pruebas.py      # 80 comprobaciones, sin internet y sin gastar nada
```

Tres dependencias: `httpx`, `beautifulsoup4`, `lxml`. Nada más, a propósito.

---

## Quién hay detrás

Construido por Diego Vasquez. Lo uso a diario para prospectar en **[Setterless 360°](https://setterless.es)**, mi CRM con IA para inmobiliarias.

Si te sirve, dile a alguien que le pueda servir.

## Licencia

MIT. Haz lo que quieras con él.
