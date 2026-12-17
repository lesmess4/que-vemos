#!/bin/bash
# Prueba de recuperación ante publicaciones fallidas (sobre copias; red real; ≈4 min).
# Uso: TMDB_KEY_FILE=… bash test_fallos_publicacion.sh <motor (rama a probar)> <main (web publicada)> <dir de trabajo>
# Para cada fallo (construcción, subida a main, guardado de motor): 1) diario con el cambio de modelo que genera bien
# predicciones y foto y luego falla; 2) se comprueba que lo publicado y motor quedan como quedarían en GitHub;
# 3) diario normal: debe detectar la discrepancia, regenerar todo y dejar la publicación coherente.
set -u
P=$(cd "$(dirname "$0")" && pwd); MO=$1; WE=$2; T=$3; FALLOS=0
mal() { echo "✗ $*"; FALLOS=$((FALLOS+1)); }; bien() { echo "✓ $*"; }
for F in construccion main motor; do
  echo "===== fallo: $F"; rm -rf $T/$F; mkdir -p $T/$F
  (cd $MO && git ls-files -co --exclude-standard -z | tar --null -T - -cf - | tar -xf - -C $T/$F) ; mv $T/$F $T/$F.m; mkdir $T/$F; mv $T/$F.m $T/$F/motor
  (cd $WE && tar --exclude=.git -cf - . ) | (mkdir -p $T/$F/web && tar -xf - -C $T/$F/web)
  M=$T/$F/motor; W=$T/$F/web; md5w=$(md5sum < $W/lookup.json)
  FALLO=$F bash $P/simular_actualizar.sh $M $W diario > $T/$F/1.log 2>&1
  grep -q "cambio de modelo" $T/$F/1.log && grep -q "firma marcada en la web" $T/$F/1.log && grep -q "firma registrada en motor" $T/$F/1.log \
    && bien "1.ª ejecución: predicciones, firma y foto generadas antes del fallo" || mal "1.ª ejecución no llegó al fallo simulado"
  if [ $F = motor ]; then
    [ "$(md5sum < $W/lookup.json)" != "$md5w" ] && bien "main publicada con E1" || mal "main no se publicó"
    [ ! -f $M/data/modelos_publicados.json ] && ! ls $M/data/seguimiento/fotos | grep -q despliegue && bien "motor perdió firma y foto (como en GitHub)" || mal "motor no simuló la pérdida"
  else
    [ "$(md5sum < $W/lookup.json)" = "$md5w" ] && [ ! -f $W/p/modelos_publicados.json ] && bien "main sigue con la web anterior y sin firma" || mal "main cambió"
    [ -f $M/data/modelos_publicados.json ] && bien "motor guardó la firma y la foto (como en GitHub)" || mal "motor sin firma"
  fi
  (cd /tmp && python3 -I $M/firma_modelos.py comprobar) 2>/dev/null && mal "la firma da por buena una publicación incoherente" || bien "la firma detecta la discrepancia"
  bash $P/simular_actualizar.sh $M $W diario > $T/$F/2.log 2>&1 && bien "2.º diario sin fallos" || mal "2.º diario falló"
  grep -q "cambio de modelo" $T/$F/2.log && bien "2.º diario regenera todo" || mal "2.º diario no regeneró"
  (cd /tmp && python3 -I $P/comprobar_publicacion.py $M $W > $T/$F/comprobacion.log 2>&1) && bien "coherencia tras recuperar: $(tail -1 $T/$F/comprobacion.log)" || { mal "incoherente tras recuperar"; grep ✗ $T/$F/comprobacion.log; }
  bash $P/simular_actualizar.sh $M $W diario > $T/$F/3.log 2>&1; grep -q "cambio de modelo" $T/$F/3.log && mal "3.º diario vuelve a regenerar" || bien "3.º diario ya no regenera (estable)"
done
echo "===== $FALLOS fallos"; exit $FALLOS
