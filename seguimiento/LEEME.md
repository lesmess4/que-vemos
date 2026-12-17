# Seguimiento del rendimiento del modelo

Compara lo que el modelo predijo **antes** de que vierais una película con la nota que le pusisteis después.
Funciona en segundo plano, solo en la rama `motor`. No toca la app ni el algoritmo.

## Flujo
- **Domingo** (`refresh.sh`):
  1. `sync.py` trae las notas nuevas.
  2. `seguimiento/evaluar.py` las clasifica, las añade al historial, reclasifica lo pendiente y recalcula las métricas.
  3. Se reentrena y se regenera la app como siempre.
  4. `seguimiento/foto.py` guarda la foto de la semana.
- **Lunes a sábado** (`refresh_cines.sh`): `foto.py --solo-nuevas` crea una foto diaria con las películas que aún no tenían predicción (estrenos en cines).
- Si algo de esto falla, el refresco de la app sigue adelante (`|| echo aviso`).

## Archivos (`data/seguimiento/`)
| Archivo | Qué es |
|---|---|
| `fotos/<día>-<semanal\|diaria>.csv.gz` | Una foto de predicciones por archivo, inmutable. Cada fila lleva todos sus metadatos (versión, hash del modelo, n.º de notas de entrenamiento). Se borran a las 8 semanas. |
| `retenidas.csv.gz` | Copia de las predicciones que hay que conservar más allá de 8 semanas: observaciones ampliadas (12 semanas, para reclasificarlas) y pelis vistas sin nota (6 meses). |
| `historial.csv` | Una fila por película y persona. Permanente: nunca se borran filas. |
| `metricas.json` | Por persona: `principal` (solo estricta), `referencia` (estricta + ampliada) y `cobertura`. |
| `estado.json` | Catálogo completo de fotos, que nunca se recorta (las borradas quedan marcadas), notas conocidas y registro de ejecuciones. |

## Conjuntos (`historial.csv` → `conjunto`, `motivo`)
- **estricta**: predicción de un día (hora de Madrid) **anterior** al visionado, con fecha fiable del RSS y sin ser revisionado. Se usa la más cercana al visionado. Es la base de las métricas principales.
- **ampliada**: predicción anterior a la detección de la nota, pero sin garantía de que sea anterior al visionado. Motivos: `fecha_vista_desconocida` y `mismo_dia`. Solo cuenta para las métricas de referencia.
- **excluida**: no entra en ninguna métrica. Motivos:
  - `revisionado`
  - `sin_prediccion`
  - `prediccion_posterior_al_visionado`: no hubo ninguna predicción antes de verla.
  - `prediccion_previa_caducada`: pudo haberla, pero ya se había borrado.
  - `visionado_anterior_al_sistema`

En ningún caso el modelo conocía la nota: las fotos solo predicen películas que esa persona no tenía vistas ni puntuadas.

**Reclasificación**: si más tarde llega una fecha fiable o se descubre que fue un revisionado, la fila se recalcula.
- Se elige otra predicción si hace falta y se actualizan todos sus campos.
- Quedan registrados `reclasificada`, `conjunto_anterior` y `fecha_pred_anterior`.

**Cambio de nota**: las métricas usan la primera. `nota_actual` y `fecha_cambio_nota` guardan la nueva.

## Garantías
- **Sin duplicados**: clave `(usuario, id TMDB)`. Volver a ejecutar no cambia nada, y repetir una foto el mismo día la sustituye.
- **Escritura atómica**: gzip sin fecha interna, así que el mismo contenido produce los mismos bytes.
- **Protecciones**:
  - Si `ratings.csv` pierde más del 10 % de las notas, no se evalúa.
  - Si una foto semanal sale con menos del 70 % de las películas de la anterior, no se guarda.
  - El historial nunca encoge.
- **Integridad referencial**: toda predicción (en fotos, retenidas o historial) lleva sus metadatos y apunta a una foto del catálogo con la misma versión y hash. Se comprueba en cada ejecución (`AVISO integridad` en el registro).

## Cambiar el algoritmo
Sube `MODEL_VERSION` en `model.py`. `hash_modelo` detecta cambios aunque se olvide hacerlo.
Las métricas se separan por versión. Para comparar dos versiones sobre las mismas películas, `foto.py` puede generar las dos durante unas semanas.

## Cómo leer las métricas
- `mejora_mae > 0` significa que el modelo personalizado acierta más que el base, sobre las mismas películas.
- `conclusion` solo es distinta de «no concluyente» con 30 casos o más y un IC95 (bootstrap pareado) que no incluya 0.
- **Sesgo de selección**: solo se evalúa lo que elegís ver.

## Versiones por usuario y sombras (desde el 17-dic-2026)
- `version` y `hash_modelo` son los de la versión activa de cada usuario (`data/modelos.json`); en el catálogo
  (`estado.json`) las fotos nuevas los guardan por usuario; las anteriores, como texto común (ambos formatos válidos).
- Columna `sombras` (`versión=nota;…`): predicción de las versiones en sombra con los mismos datos y fecha. Vacía en
  las fotos anteriores. `metricas.json` → `comparacion_modelos`: activo frente a sombra y frente a la recta, en las
  mismas observaciones, con IC por remuestreo pareado (aviso con menos de 30).
- Foto `<día>-despliegue` (`foto.py --despliegue`): completa, al cambiar de versión; nunca sustituye a otra.
- El hash cambia cuando cambia `model.py`; las métricas se agrupan por nombre de versión, no por hash.

## Pruebas
`python3 -I seguimiento/test_seguimiento.py`: 30 pruebas.
