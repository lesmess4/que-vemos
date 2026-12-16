#!/bin/bash
# Lo ejecutan los workflows. Uso: actualizar.sh semanal|diario
# Espera: ./web-repo = rama main (la web publicada), ./motor = rama motor (código + datos). TMDB_KEY en el entorno.
set -uo pipefail
MODO=$1; W=$PWD/web-repo; M=$PWD/motor; LOG=$M/registro/$MODO.log
mkdir -p $M/registro $M/web
exec > >(tee $LOG) 2>&1
echo "== $MODO $(date -u '+%F %T') UTC"
# Restaura lo generado que vive en la web (mosaicos y JSON) para que los pasos incrementales partan de ahí
cp -r $W/p $M/web/ 2>/dev/null; for f in recs lookup cines sinopsis; do [ -f $W/$f.json ] && cp $W/$f.json $M/web/; done
echo "-- acceso desde este servidor:"
for u in https://letterboxd.com/dave/list/official-top-250-narrative-feature-films/ https://letterboxd.com/director/bong-joon-ho/ https://letterboxd.com/film/parasite-2019/ https://letterboxd.com/lesmess4/rss/ https://letterboxd.com/lesmess4/films/ https://www.sensacine.com/_/showtimes/theater-E0606/d-$(date +%F)/; do
  echo "   $(curl -s -o /dev/null -w '%{http_code}' -A 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36' "$u") $u"; done
[ -n "${TMDB_KEY:-}" ] || { echo "FALTA el secreto TMDB_KEY"; cd $M; git add registro; git commit -qm "Registro $MODO"; { git pull -q --rebase origin motor; git push -q origin HEAD:motor; }; exit 1; }
printf %s "$TMDB_KEY" > $M/data/.tmdb_key
if [ $MODO = semanal ]; then S=refresh.sh; else S=refresh_cines.sh; fi
bash $M/$S; RC=$?
rm -f $M/data/.tmdb_key
if [ $RC -ne 0 ]; then echo "== FALLO en $S (código $RC); no se publica"; else
  bash $M/build_site.sh || RC=$?
fi
if [ $RC -eq 0 ]; then
  rsync -a --delete --exclude .git --exclude .github $M/site/ $W/
  cd $W; git add -A
  if git diff --cached --quiet; then echo "web sin cambios"; else
    git commit -qm "Actualización $MODO $(date -u +%F)" && { git pull -q --rebase origin main; git push -q origin HEAD:main; } && echo "web publicada" || RC=1; fi
fi
echo "== fin $(date -u '+%T') código $RC"
cd $M && rm -rf site web/p web/*.json recomendaciones.csv __pycache__; git add -A
git diff --cached --quiet || { git commit -qm "Datos $MODO $(date -u +%F)" && { git pull -q --rebase origin motor; git push -q origin HEAD:motor; }; }
exit $RC
