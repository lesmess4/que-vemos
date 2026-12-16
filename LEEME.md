# Motor de «Qué vemos esta noche»
Código y datos del recomendador. Los workflows de la rama `main` (`.github/workflows/`) lo ejecutan:
- **semanal.yml**: domingo ~7:13 (Madrid) → `refresh.sh` completo.
- **diario.yml**: lunes a sábado ~8:47 → `refresh_cines.sh` (cartelera y sesiones).
Publican la web en `main` y guardan aquí los datos actualizados. El registro de la última ejecución queda en `registro/`.
La clave TMDB es el secreto `TMDB_KEY` del repo (nunca en el código).
