# Instalar El Cazador

Esto está escrito para alguien que **nunca ha abierto una terminal**. Si ya tienes Python, vete al [README](README.md) y tardas 30 segundos.

Hay dos caminos. Elige uno.

---

## Camino A — Sin instalar nada (recomendado para empezar)

Se llama **GitHub Codespaces**. Te da un ordenador con todo puesto dentro del navegador. Gratis, 60 horas al mes.

1. Crea una cuenta en [github.com](https://github.com) si no la tienes.
2. Entra en la página del proyecto.
3. Botón verde **`Code`** → pestaña **`Codespaces`** → **`Create codespace on main`**.
4. Espera un minuto. Se abre un editor con una terminal abajo.
5. En esa terminal escribe esto y pulsa Enter:

```bash
python cazador.py -n "barberías" -c "Getafe"
```

Ya está cazando.

**Lo que has evitado**: instalar Python, instalar git, que `pip` falle, el PATH de Windows y el encoding de la consola. Los cinco motivos por los que la gente abandona en el minuto 3.

> Cuando cierras la pestaña, el Codespace se queda dormido pero **no se borra**. Vuelves por `Code → Codespaces` y sigue todo donde lo dejaste, con tu `.env` incluido.

---

## Camino B — En tu ordenador

### Paso 1: instala Python

**Windows**

1. Ve a [python.org/downloads](https://www.python.org/downloads/) y pulsa el botón amarillo grande.
2. Abre el archivo descargado.
3. **Antes de pulsar Install**, marca la casilla de abajo: **`Add python.exe to PATH`**.

   Es una casilla pequeña y viene desmarcada. Si no la marcas, la terminal te dirá *"python no se reconoce como un comando"* y no sabrás por qué. Si ya instalaste sin marcarla: desinstala y repite.
4. `Install Now` → `Close`.

**Mac**

Ya trae Python, pero una versión antigua. Instala la buena:

1. [python.org/downloads](https://www.python.org/downloads/) → botón amarillo → abre el `.pkg` → siguiente, siguiente.

### Paso 2: abre una terminal

- **Windows**: tecla `Windows`, escribe `powershell`, Enter.
- **Mac**: `Cmd + Espacio`, escribe `terminal`, Enter.

Aparece una ventana negra (o blanca) con un cursor. Aquí se escriben comandos y se pulsa Enter. Nada de lo que escribas puede romper el ordenador.

Comprueba que Python está:

```bash
python --version
```

Tiene que responder algo como `Python 3.12.1`.

<details>
<summary>Si dice "no se reconoce" o "command not found"</summary>

- **Windows**: no marcaste la casilla `Add python.exe to PATH`. Desinstala Python desde `Configuración → Aplicaciones` y vuelve al paso 1.
- **Mac**: prueba con `python3 --version`. Si funciona, usa `python3` en lugar de `python` en todos los comandos de este documento.
- Después de instalar, **cierra la terminal y abre una nueva**. La vieja no ve el Python recién instalado.

</details>

### Paso 3: descarga El Cazador

**Con git** (si lo tienes):

```bash
git clone https://github.com/diegovasquez-ai/Cazador-2.0
cd Cazador-2.0
```

**Sin git** (más fácil):

1. En la página del proyecto: botón verde `Code` → `Download ZIP`.
2. Descomprime el ZIP donde quieras. Por ejemplo en tu Escritorio.
3. En la terminal, entra en esa carpeta:

```bash
cd Escritorio/Cazador-2.0
```

> **Truco para no escribir la ruta a mano**: escribe `cd ` (con el espacio) y **arrastra la carpeta** desde el explorador hasta la ventana de la terminal. La ruta se escribe sola. Enter.

### Paso 4: instala las tres librerías

```bash
pip install -r requirements.txt
```

Son tres: `httpx`, `beautifulsoup4` y `lxml`. Tarda medio minuto.

<details>
<summary>Si pip falla</summary>

Prueba con:

```bash
python -m pip install -r requirements.txt
```

En Mac, `python3 -m pip install -r requirements.txt`.

Si dice `Permission denied`, añade `--user` al final.

</details>

### Paso 5: caza

```bash
python cazador.py -n "barberías" -c "Getafe"
```

Si ves negocios apareciendo con su teléfono, ya está. El CSV te espera en la carpeta `resultados/`.

---

## La primera vez, sin escribir comandos

Si no te apetece pelearte con los guiones y las comillas, ejecuta esto y te va preguntando:

```bash
python cazador.py
```

Cuatro preguntas —qué buscas, dónde, qué país, cuántos— y sale a cazar. Sin cuenta, sin tarjeta y sin ninguna API key.

---

## Cuando quieras guardarlo en Airtable

Ya cazando, el siguiente paso es dejar de tener CSVs sueltos. **Solo necesitas el token de Airtable**, ninguna otra clave:

```bash
python cazador.py configurar        # pega tu token, lo valida en el momento
python cazador.py airtable crear    # te crea la tabla dentro de tu base
```

A partir de ahí, cualquier caza puede ir directa a tu base:

```bash
python cazador.py -n "barberías" -c "Getafe" --airtable
```

Detalle completo en [docs/04-airtable.md](docs/04-airtable.md).

---

## Si algo va mal

```bash
python cazador.py doctor
```

Imprime un informe con tu versión de Python, tu sistema, qué claves tienes puestas (sin enseñarlas) y qué falla. **Pega esa salida** cuando pidas ayuda en la comunidad: con eso se resuelve en un mensaje lo que si no cuesta diez.

Los cinco errores más comunes están explicados uno a uno en [docs/08-errores.md](docs/08-errores.md).

---

## Comprobar que todo está bien

```bash
python pruebas.py
```

58 comprobaciones, sin internet y sin gastar nada. Si todas dicen `ok`, tu instalación está perfecta.
