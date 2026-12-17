#!/bin/bash
# Simula .github/actualizar.sh (main) sin git ni red de publicación, sobre COPIAS: bash simular_actualizar.sh <motor> <web> diario|semanal
# Requiere la clave TMDB en $TMDB_KEY_FILE (se copia y se borra como en Actions). No hace commit ni push.
set -uo pipefail
M=$1; W=$2; MODO=$3
rm -rf $M/site $M/web/p $M/web/*.json $M/recomendaciones.csv
cp -r $W/p $M/web/ 2>/dev/null; for f in recs lookup cines sinopsis; do [ -f $W/$f.json ] && cp $W/$f.json $M/web/; done
cp "$TMDB_KEY_FILE" $M/data/.tmdb_key
if [ $MODO = semanal ]; then S=refresh.sh; else S=refresh_cines.sh; fi
bash $M/$S; RC=$?
rm -f $M/data/.tmdb_key
[ $RC -eq 0 ] && { bash $M/build_site.sh || RC=$?; }
if [ $RC -eq 0 ]; then
  find $W -mindepth 1 -maxdepth 1 ! -name .git ! -name .github -exec rm -rf {} +; cp -a $M/site/. $W/; echo "web «publicada» en $W"
else echo "FALLO en $S ($RC): no se publica"; fi
exit $RC
