#!/bin/bash
# Refresco diario solo de cartelera y sesiones (rápido)
set -e
D=$(cd "$(dirname "$0")" && pwd)
cd /tmp
python3 -I $D/sesiones.py
python3 -I $D/cines.py
python3 -I $D/build_cines.py
python3 -I $D/details_es.py
python3 -I $D/trailers.py
python3 -I $D/enrich_web.py
echo OK
