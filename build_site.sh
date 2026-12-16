#!/bin/bash
# Copia web/ a site/ y añade lo necesario para instalarla como app (PWA)
set -e; D=$(cd "$(dirname "$0")" && pwd)
rm -rf $D/site; mkdir -p $D/site; cp -r $D/web/* $D/site/; cp $D/pwa/* $D/site/
python3 -I - "$D/site/index.html" <<'P'
import sys;p=sys.argv[1];s=open(p).read()
h='<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="apple-touch-icon.png"><meta name="theme-color" content="#12100e"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Qué vemos">'
s=s.replace('<title>',h+'<title>',1).replace('</body>','<script>if("serviceWorker" in navigator)navigator.serviceWorker.register("sw.js")</script></body>',1)
open(p,'w').write(s)
P
touch $D/site/.nojekyll; echo site OK
