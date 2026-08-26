# Airtable

El CSV está bien para la primera caza. A la tercera ya no sabes a quién escribiste, quién te contestó ni a quién tocaba seguir hoy. Ahí entra Airtable: **gratis**, y es el salto de "tengo unos ficheros" a "tengo un CRM".

---

## Necesitas una base ya creada

Empieza por aquí porque es donde se atasca todo el mundo.

**Airtable no deja crear una base desde la API con un token normal.** Hace falta permiso de workspace, y los tokens personales no lo traen. Está comprobado contra la API real, no es una suposición.

Así que:

- **Si ya tienes alguna base**, El Cazador la encuentra sola y crea sus tablas dentro. No toca nada de lo que ya hubiera.
- **Si no tienes ninguna**, créala a mano: [airtable.com](https://airtable.com) → `Create a base`. Dos clics, el nombre da igual.

---

## Paso 1: el token

```bash
python cazador.py configurar
```

Te va diciendo qué hacer. Lo mismo, por si prefieres leerlo:

1. [airtable.com/create/tokens](https://airtable.com/create/tokens) → `Create new token`
2. Name: `El Cazador`
3. En **Scopes**, añade estos cuatro, uno a uno:
   ```
   data.records:read
   data.records:write
   schema.bases:read
   schema.bases:write
   ```
4. En **Access**, pulsa `+ Add a base` y elige **«All current and future bases in all current and future workspaces»**.

   > **Este paso se lo salta todo el mundo.** El token se crea igual, parece correcto, y no ve absolutamente nada. Si más adelante te sale un error de permisos, vuelve aquí primero.
5. `Create token`, copia el texto que empieza por `pat...`

   Airtable **solo te lo enseña una vez**. Si lo pierdes, creas otro.

`configurar` te pide el token sin mostrarlo por pantalla (por si grabas o compartes escritorio) y lo comprueba en el momento contra la API. Si algo falta, te dice cuál.

---

## Paso 2: la tabla del canal que vayas a usar

**Son dos tablas distintas, y se crean por separado.**

```bash
python cazador.py airtable crear whatsapp
python cazador.py airtable crear linkedin
```

Puedes crear una hoy y la otra dentro de seis meses. No dependen entre sí.

¿Tienes varias bases y quieres elegir? Dile cuál:

```bash
python cazador.py airtable crear whatsapp --base appXXXXXXXXXXXXXX
```

El `appXXXX` sale de la URL cuando abres la base en el navegador.

**Es idempotente**: si la lanzas dos veces, la segunda dice "ya existía" y no duplica nada. Si a una tabla que ya existe le falta alguna columna, la añade sin tocar tus datos.

---

## Por qué dos tablas y no una

A una barbería le mandas un audio por WhatsApp. A un director general le mandas un email con asunto. **No se trabajan igual, no tienen las mismas etapas y no deben compartir columnas.** Una tabla mezclada te obliga a filtrar antes de hacer nada, cada día, para siempre.

### Tabla `WhatsApp` — 7 columnas

| Columna | Qué es |
|---|---|
| Nombre | El del negocio |
| Correo | Si lo publica |
| WhatsApp | El móvil, en formato internacional |
| Sitio Web | Su web |
| **Estado** | Tu embudo. Es la columna sobre la que filtras cada mañana |
| N° follow-ups | Cuántas veces le has escrito |
| Próximo seguimiento | Cuándo le toca |

Estados: `No contactado` → `No respondió` → `Primer mensaje enviado` → `Audio enviado` → `Loom enviado` → `Respondió` → `Interesado` → `Reunión agendada` → `Cerrado / No interesado`

### Tabla `LinkedIn` — 11 columnas

El mismo esqueleto, más lo que solo existe en este canal:

| Columna | Qué es |
|---|---|
| Nombre, Correo, Estado, N° follow-ups, Próximo seguimiento | Igual que arriba |
| **Cargo** | Director de marketing, CEO, fundadora... |
| **Empresa** | Dónde |
| **Perfil LinkedIn** | Link directo a su perfil |
| **Calidad email** | `valid`, `risky`, `invalid` o `sin email` |
| Asunto | El asunto propuesto |
| Primer mensaje | El email ya redactado, listo para revisar |

Estados: `No contactado` → `Invitación enviada` → `Primer email enviado` → `Seguimiento enviado` → `Loom enviado` → `Respondió` → `Interesado` → `Reunión agendada` → `Cerrado / No interesado`

**`Calidad email` es la que más dinero te ahorra.** Un `risky` es un dominio *catch-all*: acepta cualquier dirección y luego rebota. Mandar a esos te sube la tasa de rebote y te quema la reputación del dominio, y recuperarla cuesta semanas. Escribe a los `valid`; los `risky` los verificas aparte antes de tocarlos.

### Lo que NO está en Airtable, y por qué

La regla al elegir columnas fue una sola: **se queda si cambia lo que haces a continuación.** Todo lo demás va al CSV, que se lo lleva todo.

Fuera de Airtable, dentro del CSV: `confianza`, `enlace_whatsapp`, `rating`, `categoria`, `direccion`, `ciudad`, `nicho`, `telefono`, `titular`, `seguidores`, `antiguedad`.

`confianza` y `enlace_whatsapp` duelen un poco, así que la razón concreta: sirven para decidir **a quién escribes primero** —eso lo haces una vez, con el CSV delante— no para llevarle el seguimiento durante tres semanas. Una tabla de prospección con treinta columnas acaba siendo una que no abre nadie.

---

## Paso 3: subir

Directo desde la caza:

```bash
python cazador.py -n "barberías" -c "Getafe" --airtable
```

O un CSV que ya tenías:

```bash
python cazador.py airtable subir resultados/barberias-getafe-20260826-0933.csv
```

**No duplica.** Antes de escribir lee lo que ya hay y compara:

- Canal WhatsApp: por `WhatsApp` y por `Correo`
- Canal LinkedIn: por `Correo` y por `Perfil LinkedIn`

Y te dice qué ha pasado: `9 nuevos · 11 ya estaban`. Puedes lanzar la misma caza tres veces sin ensuciar nada.

> **El CSV se escribe siempre antes de intentar subir.** Si Airtable falla, se cae la red o el token caducó, el trabajo ya está en disco. Un fallo en el destino nunca destruye la caza.

---

## Comprobar qué tienes

```bash
python cazador.py estado
```

Te dice qué claves están puestas, en qué base estás y qué tablas existen ya.
