#!/bin/bash
# Construye site/ y lo sube a GitHub (lesmess4/que-vemos, rama main) para GitHub Pages
set -e; D=$(cd "$(dirname "$0")" && pwd); R=/home/user/que-vemos
bash $D/build_site.sh
[ -d $R/.git ] || git clone --depth 1 https://github.com/lesmess4/que-vemos $R
cd $R && git pull -q --ff-only || true
find $R -mindepth 1 -maxdepth 1 ! -name .git ! -name .github -exec rm -rf {} +; cp -r $D/site/. $R/
git add -A; if git diff --cached --quiet; then echo "sin cambios"; exit 0; fi
git -c user.name=lesmess4 -c user.email=lesmess4@users.noreply.github.com commit -qm "Actualización $(date -u +%F)"
git -c push.negotiate=true push -q origin main && echo "subido"
