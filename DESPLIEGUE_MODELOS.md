# Versiones del modelo por usuario: despliegue y reversión

- Versiones disponibles: `VERSIONES` en `model.py` (`v2-knn20`; `v2-knn20+e1i182` = v2 + corrección de nivel E1, semivida 182 d, k0 = 10).
- Versión de cada persona: `data/modelos.json` (`activo`) y versiones calculadas en paralelo para el seguimiento (`sombra`).
  Si falta, no se puede leer o nombra una versión inexistente → todos con `v2-knn20` (aviso en el registro).
- Fecha de referencia (E1): `MODELO_T_REF`, la fija cada ejecución; la diaria reutiliza la de la última regeneración
  completa (`data/modelos_publicados.json`), así recomendaciones, buscador, cartelera y seguimiento usan la misma.
- Firma = huella de `model.py` + `activo` + `sombra`. `refresh_cines.sh` (diario) la compara con la publicada; si difiere,
  regenera todo lo que depende del modelo (márgenes, recomendaciones, buscador, cartelera, foto `<día>-despliegue`) y
  solo entonces registra la firma. `refresh.sh` (semanal) regenera siempre todo y la registra al final.

## Desplegar (o revertir)
1. Cambiar `data/modelos.json` en la rama `motor` (revertir Raquel: `"raquelalonso22": "v2-knn20"`, sombra `["v2-knn20+e1i182"]`).
2. Lanzar el diario: `gh api -X POST repos/lesmess4/que-vemos/actions/workflows/diario.yml/dispatches -f ref=main`
   (o esperar al siguiente diario/semanal: el cambio se publica entero en la primera ejecución, nunca a medias).
3. Comprobar en `registro/diario.log` (rama motor) la línea «cambio de modelo» y «firma registrada».
No lanzar el semanal el mismo día que otro semanal (sustituiría la foto de seguimiento de ese día).

## Pruebas
`cd /tmp && python3 -I <motor>/pruebas/test_e1.py` (modelo) y `python3 -I <motor>/seguimiento/test_seguimiento.py`.
Integración sobre copias: `TMDB_KEY_FILE=… bash pruebas/simular_actualizar.sh <copia motor> <copia main> diario` y
`python3 -I pruebas/comprobar_publicacion.py <copia motor> <copia main> [<motor antes>]`.
