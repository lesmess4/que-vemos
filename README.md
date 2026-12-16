# Recomendador Letterboxd

Requisitos: `pip install scikit-learn pandas tabulate`. Red: letterboxd.com.

- `data/users/<usuario>/` export de Letterboxd (ratings.csv, watchlist.csv…). Para añadir a otra persona: crea su carpeta con su ratings.csv.
- `scrape.py <csv…>` baja metadatos de cada peli a `data/films.json` (caché compartida).
- `validate.py [usuario]` validación cruzada + márgenes (`model_meta.json`).
- `profile.py [usuario]` → `perfil_<usuario>.md`.
- `predict.py [--user u] "Título (año)" | URL` → nota prevista, margen 80 % y razones.
- `rank_watchlist.py [usuario]` → `watchlist_<usuario>.csv` ordenada por nota prevista.

Limitación: las subpáginas y la búsqueda de Letterboxd están bloqueadas por Cloudflare; los títulos se resuelven adivinando el slug (si falla, usa la URL).
