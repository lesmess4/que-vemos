#!/bin/bash
# Refresco diario de cartelera y sesiones (rápido).
# Si la firma de los modelos (model.py + data/modelos.json) no coincide con la publicada (despliegue o reversión de una
# versión), regenera antes TODO lo que depende del modelo (márgenes, recomendaciones, buscador, cartelera y una foto de
# seguimiento completa), para que todos los archivos publicados usen la misma versión y fecha de referencia.
# La firma se comprueba en la web realmente publicada (restaurada desde main) y en motor: si una publicación o el
# guardado de motor fallaron, no coinciden y esta ejecución lo regenera todo (ver firma_modelos.py).
set -e
D=$(cd "$(dirname "$0")" && pwd)
cd /tmp
A=lesmess4; B=raquelalonso22
REGEN=0
if python3 -I $D/firma_modelos.py comprobar; then
  export MODELO_T_REF=$(python3 -I $D/firma_modelos.py fecha)
else
  REGEN=1; export MODELO_T_REF=$(python3 -I $D/firma_modelos.py hoy)
  echo "== cambio de modelo: se regeneran todas las predicciones (fecha de referencia $MODELO_T_REF)"
  python3 -I $D/validate.py $A >/dev/null; python3 -I $D/validate.py $B >/dev/null
  python3 -I $D/recommend.py $A $B --top 1 >/dev/null
  python3 -I $D/build_web.py
  python3 -I $D/build_lookup.py
fi
python3 -I $D/sesiones.py
python3 -I $D/cines.py
python3 -I $D/build_cines.py
python3 -I $D/details_es.py
python3 -I $D/trailers.py
python3 -I $D/enrich_web.py
python3 -I $D/firma_modelos.py marcar_web  # viaja con la web: solo cuenta si main se publica
if [ $REGEN = 1 ]; then
  if python3 -I $D/seguimiento/foto.py --despliegue; then python3 -I $D/firma_modelos.py registrar
  else echo "aviso: falló seguimiento/foto.py --despliegue (no afecta a la app); la firma no se registra y la próxima diaria lo repetirá"; fi
else
  python3 -I $D/seguimiento/foto.py --solo-nuevas || echo "aviso: falló seguimiento/foto.py (no afecta a la app)"
fi
echo OK
