#!/bin/bash
# Simula .github/actualizar.sh (main) sin git ni red de publicación, sobre COPIAS:
#   bash simular_actualizar.sh <motor> <web> diario|semanal
# Requiere la clave TMDB en $TMDB_KEY_FILE (se copia y se borra como en Actions). No hace commit ni push.
# FALLO=construccion|main|motor simula, respectivamente: fallo de build_site.sh, fallo al subir main (la web no cambia
# pero motor sí se guarda, como hace actualizar.sh) y fallo al guardar motor tras publicar main (se pierden sus cambios).
set -uo pipefail
M=$1; W=$2; MODO=$3; FALLO=${FALLO:-}
rm -rf $M.copia && cp -a $M $M.copia   # estado de motor «en GitHub» antes de esta ejecución
rm -rf $M/site $M/web/p $M/web/*.json $M/recomendaciones.csv
cp -r $W/p $M/web/ 2>/dev/null; for f in recs lookup cines sinopsis; do [ -f $W/$f.json ] && cp $W/$f.json $M/web/; done
cp "$TMDB_KEY_FILE" $M/data/.tmdb_key
if [ $MODO = semanal ]; then S=refresh.sh; else S=refresh_cines.sh; fi
bash $M/$S; RC=$?
rm -f $M/data/.tmdb_key
if [ $RC -eq 0 ]; then
  if [ "$FALLO" = construccion ]; then echo "SIMULADO: falla build_site.sh"; RC=1; else bash $M/build_site.sh || RC=$?; fi
fi
if [ $RC -eq 0 ]; then
  if [ "$FALLO" = main ]; then echo "SIMULADO: falla la subida a main; la web no cambia"; RC=1
  else find $W -mindepth 1 -maxdepth 1 ! -name .git ! -name .github -exec rm -rf {} +; cp -a $M/site/. $W/; echo "web «publicada» en $W"; fi
else echo "FALLO ($RC): no se publica la web"; fi
rm -rf $M/site $M/web/p $M/web/*.json $M/recomendaciones.csv   # limpieza de actualizar.sh antes de guardar motor
if [ "$FALLO" = motor ]; then echo "SIMULADO: falla guardar motor; se pierden sus cambios"; rm -rf $M; mv $M.copia $M; else rm -rf $M.copia; fi
echo "== fin código $RC"
exit $RC
