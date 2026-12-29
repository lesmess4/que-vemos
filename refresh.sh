#!/bin/bash
# Actualización completa. Uso: bash refresh.sh   (luego publicar web/index.html, recs.json y lookup.json en el artifact)
set -e
D=$(cd "$(dirname "$0")" && pwd)
cd /tmp
pip install -q scikit-learn pandas tabulate pillow 2>/dev/null || true
pip install -q onnxruntime==1.24.4 tokenizers==0.22.2 2>/dev/null || echo "aviso: sin dependencias semánticas («Os recuerda a» usará el KNN tradicional)"
A=lesmess4; B=raquelalonso22
# Misma fecha de referencia para todas las predicciones de esta ejecución (y para las diarias hasta la próxima)
export MODELO_T_REF=$(python3 -I $D/firma_modelos.py hoy)
python3 -I $D/sync.py $A $B
python3 -I $D/seguimiento/evaluar.py || echo "aviso: falló seguimiento/evaluar.py (no afecta a la app)"
python3 -I $D/pool.py $A $B 2>&1 | grep -v '^[0-9]*/' || true
python3 -I $D/validate.py $A >/dev/null; python3 -I $D/validate.py $B >/dev/null
python3 -I $D/estrenos_plat.py
# Vectores e5: nuevas + revisión de 1/4 del catálogo. Si falla, «Os recuerda a» usa el KNN tradicional; no bloquea nada.
python3 -I $D/semantica/vectores.py actualizar --semanal || echo "aviso: falló semantica/vectores.py (se sigue con los vectores anteriores)"
# Vectores harrier de los ánimos (solo si están activados). Si falla, se sigue con los anteriores.
if python3 -I $D/semantica/animos.py activo; then
  python3 -I $D/semantica/vectores.py actualizar --modelo harrier --semanal || echo "aviso: fallaron los vectores de los ánimos (se sigue con los anteriores)"
fi
python3 -I $D/recommend.py $A $B --top 1 >/dev/null
python3 -I $D/streaming.py $([ -z "$QUICK" ] && echo --refresh)
python3 -I $D/novedades.py
python3 -I $D/sagas.py
python3 -I $D/sesiones.py
python3 -I $D/cines.py
python3 -I $D/titles_es.py
python3 -I $D/posters.py
python3 -I $D/build_web.py
python3 -I $D/build_lookup.py
python3 -I $D/build_cines.py
python3 -I $D/details_es.py
python3 -I $D/trailers.py
python3 -I $D/enrich_web.py
python3 -I $D/semantica/animos.py || echo "aviso: falló semantica/animos.py (la web sale sin la pestaña «Según el ánimo»)"
python3 -I $D/firma_modelos.py marcar_web  # viaja con la web: solo cuenta si main se publica
if python3 -I $D/seguimiento/foto.py; then python3 -I $D/firma_modelos.py registrar
else echo "aviso: falló seguimiento/foto.py (no afecta a la app); la firma no se registra y la próxima diaria lo repetirá"; fi
echo "OK $(date -u +%F)"
