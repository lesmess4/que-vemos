# Seguimiento del rendimiento del modelo

Compara lo que el modelo predijo **antes** de que vierais una película con la nota que le pusisteis después.
Funciona en segundo plano, solo en la rama `motor`. No toca la app ni el algoritmo.

## Flujo
- **Domingo** (`refresh.sh`):
  1. `sync.py` trae las notas nuevas.
  2. `seguimiento/evaluar.py` las compara con las predicciones pendientes, las añade al historial y recalcula las métricas.
  3. Se reentrena y se regenera la app como siempre.
  4. `seguimiento/foto.py` guarda las predicciones nuevas de todo lo que cada uno no ha visto.
- **Lunes a sábado** (`refresh_cines.sh`): `foto.py --solo-nuevas` añade la predicción de las películas que entran en la cartelera.
- Si algo falla aquí, el refresco de la app sigue adelante (`|| echo aviso`).

## Archivos (`data/seguimiento/`)
| Archivo | Qué es |
|---|---|
| `pendientes.csv.gz` | Últimas 2 predicciones de cada película no vista, por persona. Se reescribe cada semana. |
| `historial.csv` | Una fila por película contrastada y persona. Permanente: solo se añaden filas (y `nota_actual` si cambia la nota). |
| `metricas.json` | Por persona: total, por versión, mensual y acumulado. Pensado para una futura sección de estadísticas. |
| `estado.json` | Notas conocidas en la última evaluación y registro de fotos y evaluaciones. |

Campos clave del historial:
- `pred`: modelo personalizado.
- `pred_base`: solo la media de Letterboxd (a + b·media).
- `err` = predicción − nota real.
- `valida=no` + `motivo_exclusion`: no entra en las métricas.

## Garantías
- **Sin fuga**: solo se guardan predicciones de películas que esa persona no tenía ni vistas ni puntuadas. El modelo que las generó no conocía la nota. Si hay una fecha de visionado fiable (RSS), se usa la predicción anterior a esa fecha.
- **Sin duplicados**: clave `(usuario, id TMDB)`. Cada película se evalúa una vez por persona, con su primera nota. Volver a ejecutar no cambia nada.
- **Robustez**:
  - Escritura atómica.
  - Si `ratings.csv` pierde más del 10 % de las notas, no se evalúa.
  - Si una foto semanal sale con menos del 70 % de las películas de la anterior, no se guarda.
  - El historial nunca encoge.

## Casos especiales
- **Primera ejecución**: solo fija la línea de partida. Las notas anteriores nunca se evalúan.
- **Sin predicción previa**: `valida=no`, `sin_prediccion`. Solo cuenta para la cobertura.
- **Vista sin nota**: su predicción se congela hasta que se puntúe, con un máximo de 6 meses.
- **Cambio de nota**: las métricas usan la primera. `nota_actual` y `fecha_cambio_nota` guardan la nueva.
- **Revisionado**: si ya estaba vista, no hay predicción válida y no se evalúa.

## Cambiar el algoritmo
Sube `MODEL_VERSION` en `model.py`. `hash_modelo` detecta cambios aunque se olvide hacerlo.
Para comparar dos versiones de forma justa, `foto.py` puede guardar las dos a la vez (otra columna `pred_<versión>`) durante unas semanas, sobre las mismas películas.

## Cómo leer las métricas
- `mejora_mae > 0` significa que el modelo personalizado acierta más que el base.
- `conclusion` solo dice algo distinto de «no concluyente» si hay 30 casos o más y el intervalo de confianza del 95 % (bootstrap pareado) no incluye 0.
- **Sesgo de selección**: solo se evalúa lo que elegís ver, y lo elegís en parte por la propia app. El error no representa a todo el catálogo.

## Pruebas
`python3 -I seguimiento/test_seguimiento.py`
