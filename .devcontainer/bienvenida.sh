#!/usr/bin/env bash
# Lo primero que ve el alumno al abrir el Codespace. El comando tiene que
# estar AQUI, en su pantalla y seleccionable: si tiene que volver al README
# a buscarlo, una parte se cae por el camino.
cat <<'TXT'

  El Cazador 2.0 está listo.  Python 3.11 · 3 librerías · 0 claves necesarias.

  Copia esta línea, cambia "Getafe" por tu ciudad y pulsa Enter:

      python cazador.py -n "barberías" -c "Getafe"

  (¿No sabes qué buscar? Escribe solo:  python cazador.py )

TXT
