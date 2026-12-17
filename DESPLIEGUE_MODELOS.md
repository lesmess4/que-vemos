# Versiones del modelo por usuario: despliegue y reversión

- Versiones disponibles: `VERSIONES` en `model.py` (`v2-knn20`; `v2-knn20+e1i182` = v2 + corrección de nivel E1, semivida 182 d, k0 = 10); sufijo `+sc` = las grabaciones de conciertos y especiales musicales (`es_concierto`) no entran en el entrenamiento y se predicen solo con la recta (+ δ)).
- Conciertos: `model.es_concierto` (géneros solo música/documental/TV + título; ante la duda, no). Casos sueltos: `CONCIERTO_SI` / `CONCIERTO_NO` en `model.py`. La web los marca con `cc` y los oculta salvo en Watchlist, Buscador y En cines, o con el interruptor «Incluir conciertos y especiales musicales».
- Versión de cada persona: `data/modelos.json` (`activo`) y versiones calculadas en paralelo para el seguimiento (`sombra`).
  Si falta, no se puede leer o nombra una versión inexistente → todos con `v2-knn20` (aviso en el registro).
- Fecha de referencia (E1): `MODELO_T_REF`, la fija cada ejecución; la diaria reutiliza la de la última regeneración
  completa (`data/modelos_publicados.json`), así recomendaciones, buscador, cartelera y seguimiento usan la misma.
- Firma = huella de `model.py` + `activo` + `sombra` + fecha de referencia, guardada en dos sitios:
  `web/p/modelos_publicados.json` (viaja con la web a main en el mismo commit; actualizar.sh la restaura → refleja lo
  realmente publicado) y `data/modelos_publicados.json` (motor; se escribe tras la foto de seguimiento).
  `refresh_cines.sh` (diario) exige que ambas coincidan con la actual; si no (cambio de versión, o una publicación de
  main o un guardado de motor fallidos), regenera todo lo que depende del modelo (márgenes, recomendaciones, buscador,
  cartelera, foto `<día>-despliegue`). `refresh.sh` (semanal) regenera siempre todo y escribe ambas.

## Desplegar (o revertir)
1. Cambiar `data/modelos.json` en la rama `motor` (revertir Raquel: `"raquelalonso22": "v2-knn20"`, sombra `["v2-knn20+e1i182"]`).
2. Lanzar el diario: `gh api -X POST repos/lesmess4/que-vemos/actions/workflows/diario.yml/dispatches -f ref=main`
   (o esperar al siguiente diario/semanal: el cambio se publica entero en la primera ejecución, nunca a medias).
3. Comprobar en `registro/diario.log` (rama motor) la línea «cambio de modelo» y «firma registrada».
No lanzar el semanal el mismo día que otro semanal (sustituiría la foto de seguimiento de ese día).

## Pruebas
`cd /tmp && python3 -I <motor>/pruebas/test_e1.py` y `pruebas/test_conciertos.py` (modelo) y `python3 -I <motor>/seguimiento/test_seguimiento.py`.
Integración sobre copias: `TMDB_KEY_FILE=… bash pruebas/simular_actualizar.sh <copia motor> <copia main> diario` y
`python3 -I pruebas/comprobar_publicacion.py <copia motor> <copia main> [<motor antes>]`.
Fallos de publicación: `TMDB_KEY_FILE=… bash pruebas/test_fallos_publicacion.sh <motor> <main> <dir temporal>`.
