# Pendientes

## «Directores por descubrir»: algunos documentalistas llevan a una lista vacía
- **Detectado:** 22/12/2026. Es anterior a la rama `disponibilidad` (ya ocurría en la web de entonces). Sin corregir.
- **Qué pasa:** al tocar un director cuyas películas del listado son solo documentales, la portada queda en «Ninguna película por aquí».
- **Cómo reproducirlo:** Filtros → Directores por descubrir → Joshua Oppenheimer o Mstyslav Chernov (ocurre en los tres perfiles).
- **Alcance el 22/12/2026, entre los 40 primeros directores:** Los dos 4, Adrián 2, Raquel 6.
- **Causa:** `pageDirs()` (`web/index.html`) no aplica «Ocultar documentales», activo por defecto, y `filtered()` sí.
  Tampoco aplica «Ocultar si… menos de 3», que en teoría puede dar el mismo resultado.
- **Solución propuesta:** que `pageDirs()` use los mismos criterios que `filtered()` (`docOk` y el mínimo de 3), de modo que solo liste
  directores con al menos 2 películas visibles.
- **Prueba que falta:** en `pruebas/disponibilidad/tests.js`, abrir cada director del listado y comprobar que nunca aparece `#empty`.
