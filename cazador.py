#!/usr/bin/env python3
"""
El Cazador 2.0 — punto de entrada.

    python cazador.py                                   modo asistente
    python cazador.py -n "gimnasios" -c "Valencia"      negocios con WhatsApp
    python cazador.py airtable crear                    tu tabla en Airtable
"""

import sys

from cazador.cli import main

if __name__ == "__main__":
    sys.exit(main())
