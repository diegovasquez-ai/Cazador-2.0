# Cuando algo falla

Antes de nada:

```bash
python cazador.py doctor
```

Imprime tu versión de Python, tu sistema, qué claves tienes puestas (sin enseñar su contenido) y qué está fallando. **Pega esa salida** al pedir ayuda: resuelve en un mensaje lo que si no cuesta diez.

---

## `python no se reconoce como un comando`

**Windows.** No marcaste la casilla `Add python.exe to PATH` al instalar. Es pequeña, está abajo del todo y viene desmarcada.

Desinstala Python desde `Configuración → Aplicaciones`, vuelve a instalarlo y **marca la casilla**. Luego cierra la terminal y abre una nueva: la vieja no ve el Python recién instalado.

**Mac.** Prueba `python3` en lugar de `python`. Si funciona, usa `python3` siempre.

---

## `No module named httpx`

Faltan las librerías:

```bash
pip install -r requirements.txt
```

Si `pip` tampoco se reconoce: `python -m pip install -r requirements.txt`.

---

## No encuentro esa ciudad

```
  ! No encuentro "Getafee" en España.
```

Casi siempre es una errata o un nombre demasiado local. El Cazador te propone los candidatos reales que sí existen; elige uno de esos.

Si buscas un barrio muy pequeño, prueba con la ciudad entera. Google devuelve resultados por cercanía, así que caza igual lo del barrio.

---

## Salen 0 resultados, pero la ciudad sí se encontró

Eso significa que el mapa respondió y no había nada con ese nombre. Casi siempre es el nicho:

- **En plural y con el nombre común.** `peluquerías`, no `salón unisex premium`.
- **En el idioma del país.** En México `estéticas`, no `barberías`.
- Prueba un sinónimo: `gimnasios` / `centros deportivos`, `clínicas dentales` / `dentistas`.

Para ver qué está descartando y por qué:

```bash
python cazador.py -n "x" -c "y" --detalle
```

---

## Salen pocos negocios con WhatsApp

Es lo normal, y conviene saber el número real en vez de uno inflado. Medido sobre 95 barberías de Madrid:

```
  46%  el teléfono de Google Maps ya era un móvil
  51%  era un fijo: no sirve para WhatsApp
  80%  de esos fijos se rescatan entrando en su web
  ---
 ~86%  acaban con un móvil
```

Si te sale bastante por debajo del 70%, casi seguro es el nicho: los negocios que atienden por teléfono fijo (clínicas grandes, gestorías, concesionarios) publican menos móviles que los que atienden por WhatsApp (barberías, entrenadores, tatuadores).

---

## Google Maps deja de devolver resultados de golpe

Te has pasado de volumen y te han limitado la IP un rato. **No es un baneo permanente ni pasa nada grave**: espera un rato largo y vuelve.

Mientras tanto, las otras fuentes siguen funcionando:

```bash
python cazador.py -n "barberías" -c "Getafe" -f osm
```

Para no volver a llegar ahí: volúmenes de persona, no de empresa. Unos cientos al día, no decenas de miles.

---

## Airtable: error de permisos

Casi siempre es el mismo: creaste el token, pusiste los cuatro scopes, y **te saltaste el apartado `Access`**. Sin él el token es válido y no ve ninguna base.

Vuelve a [airtable.com/create/tokens](https://airtable.com/create/tokens), edita tu token, `+ Add a base` → «All current and future bases in all current and future workspaces».

`python cazador.py configurar` te comprueba los scopes uno a uno y te dice cuál falta.

---

## Airtable: no me deja crear la base

No es un fallo tuyo. **Airtable no permite crear bases desde la API con un token personal**, hace falta permiso de workspace.

Crea una base a mano en [airtable.com](https://airtable.com) (`Create a base`, dos clics, el nombre da igual) y vuelve a lanzar `airtable crear`. La tabla sí se crea sola dentro.

---

## Códigos de salida (para n8n, Make o cron)

| Código | Qué significa |
|---|---|
| `0` | Todo bien |
| `1` | Sin resultados |
| `2` | Problema de configuración (falta una clave, permisos) |
| `3` | Falló un servicio externo |

---

## Nada de esto es lo mío

```bash
python cazador.py doctor
```

y pega la salida en la comunidad.