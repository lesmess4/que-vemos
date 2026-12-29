# Infraestructura semántica (fase 0) y «Os recuerda a» con RRF (fase 1)

**Qué hace.** «Os recuerda a» puede ordenar las películas que os gustaron por RRF(KNN tradicional, e5·C·centrado), con k = 60 y pesos iguales. Las notas previstas, las afinidades, el ranking y el seguimiento **no cambian**: solo cambia el texto de las referencias. Las reglas están en `explicaciones.py`.

**Interruptor: `data/funciones.json`**
- `{"recuerda": "rrf", "recuerda_reglas": "v1"}` activa RRF.
- `"recuerda": "knn"` (o que falte el archivo) devuelve exactamente lo de siempre (`TasteModel.because`).
- `"recuerda_reglas": "v2"` es la propuesta más estricta, no activada.
- **Revertir:** poner `"knn"` en motor y lanzar el diario. `firma_modelos.py comprobar_expl` ve que la firma de «Os recuerda a» publicada ya no coincide y el diario regenera recomendaciones y buscador con la misma fecha de referencia y sin foto de seguimiento, porque las notas son las mismas. La firma de modelos (`comprobar`) no cambia.

**Vectores** (`semantica/vectores.py`, en `refresh.sh` y `refresh_cines.sh`; si fallan, se sigue sin ellos y nada se bloquea):
- **Qué se guarda:** en `data/vectores/e5C/` solo vectores float16 (`bNNNN.npy`, bloques que solo se añaden), hashes (`indice.json`) y la media fija del centrado (`meta.json`). **Los textos de TMDB nunca se guardan**: se descargan, se convierten en receta C en memoria y se descartan.
- **Cuándo se actualiza:**
  - Diario: solo películas nuevas.
  - Semanal: además revisa 1/4 del catálogo. Si el hash del texto de la receta cambió, recodifica, así que cada película se revisa cada ~4 semanas.
- **Modelo:** e5-small int8 ONNX (Xenova, revisión y sumas SHA-256 fijas), sin torch. Se descarga a `~/.cache/que-vemos` si falta y se comprueba la suma. Lote 1, porque la cuantización dinámica int8 depende del lote; así el resultado es reproducible bit a bit.
- **Validación frente a la F5** (`semantica/validar.py`): coseno medio 0,996 y solapamiento medio del top-10 de 0,84 frente al float32 de la F5. Los criterios, fijados de antemano, eran ≥ 0,99 y ≥ 0,80.
- **Reconstruir:** `python3 -I semantica/vectores.py actualizar --reconstruir` vuelve a descargarlo todo y recalcula la media del centrado (la única vez que cambia). También ocurre solo si cambia la configuración (`e5.ID`).
- **Fallos:**
  - Sin vectores o con un error: «Os recuerda a» usa el KNN de siempre.
  - Si falta el vector de una película, solo esa usa el rango tradicional.
  - Una película puntuada sin vector aporta solo su rango tradicional.

**Coste medido** (contenedor de 4 hilos):
- Construcción completa: 4,5 min, casi todo descarga de TMDB (10 128 llamadas).
- Codificación: 13 ms por película. RAM pico: 0,6 GB.
- Revisión semanal: ~40 s.
- Repositorio: 7,6 MB de vectores más 0,4 MB de índice. Cada película nueva añade 768 bytes.

**Pruebas:**
- `cd /tmp && python3 -I <motor>/pruebas/test_recuerda.py` (10 pruebas).
- Comparación completa knn/rrf y simulación de firma y reversión en `recomendador/mejoras/p4_validar.sh` y `p5_simular_firma.sh`.

## «Según el ánimo» (fase 3 de las mejoras)

**Qué hace.** Una pestaña en «En casa» con 33 ánimos. Al elegir uno salen las películas que encajan, con los filtros de siempre. Las notas previstas **no cambian**.

- **Orden:** 50 % encaje y 50 % nota prevista del perfil activo, cada uno como percentil dentro de la lista completa del ánimo (antes de filtrar). El encaje va implícito en la posición dentro de `animos.json`; la nota la pone la web. La nota visible no cambia.
- **Comedia ligera (S2):** solo en `ligera`, cada temática triste resta 1,5 (máx. 3) y el drama 0,75 (`suma_contrarias`, `resta_generos`).
- **Investigación:** `investigacion/animos/` (alternativas de orden, películas sin temáticas y piloto con películas de referencia, este último NO incorporado). Cerrada el 29-dic. `estudio.py` describe la selección anterior: reproduce sus cifras en el commit 6bd02da.
- **Lista de ánimos:** `data/animos.json`, editable a mano (instrucciones en `_ayuda`). `fuera` veta una película concreta en un ánimo. El siguiente diario o semanal lo aplica.
- **Interruptor:** `"animos": true` en `data/funciones.json`. Con `false`, el siguiente diario publica la web sin la pestaña ni `animos.json`.
- **Cálculo** (`semantica/animos.py`, tras `enrich_web.py`): requisito de géneros; parecido semántico de harrier (consultas del ánimo frente a sinopsis + keywords, sin títulos) y temáticas de Letterboxd que suman o restan. Solo harrier daba listas malas: las sinopsis dicen de qué va una película, no qué tono tiene.
- **Vectores:** `data/vectores/harrierC/` (13 MB). El semanal codifica las películas nuevas y revisa 1/4 del catálogo; el diario solo recalcula las listas (< 1 s, sin modelo). El modelo (ONNX fp16, 553 MB, sin torch) se descarga solo si hay algo que codificar. Los textos de TMDB no se guardan.
- **Fallos:** si fallan los vectores se usan los anteriores; si falla `animos.py`, la web sale sin la pestaña.
- **Peso en el móvil:** `animos.json` ≈ 37 KB comprimido, y solo al abrir la pestaña.
- **Pruebas:** `pruebas/animos/tests.js` (13).
