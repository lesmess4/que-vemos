"""Compara las notas nuevas de Letterboxd con las predicciones guardadas antes (data/seguimiento/pendientes.csv.gz),
las añade a historial.csv y recalcula metricas.json. Va justo después de sync.py y antes de cualquier reentrenamiento.
Idempotente: ejecutarlo dos veces con los mismos datos no cambia nada."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
import nucleo as N

def main():
    films = model.load_films()
    hoy = ahora()[:10]
    est = N.leer_json(EST, {})
    pend, hist = N.leer(PEND, N.PEND_COLS), N.leer(HIST, N.HIST_COLS)
    notas, vistas, meta = {}, {}, {}
    for f in films.values():
        meta.setdefault(N.clave(f), (f.get('name', ''), f.get('year') or '', f['slug'], str(f.get('tmdb') or '')))
    for u in USUARIOS:
        notas[u], vistas[u] = notas_y_vistas(u, films, N.clave)
    cono = est.get('conocidas')
    if cono:  # protección: si ratings.csv se hubiera quedado corto (fallo de lectura), no evaluar
        for u in USUARIOS:
            if len(notas[u]) < 0.9 * len(cono.get(u, [])):
                print(f'seguimiento: {u} tiene {len(notas[u])} notas y antes {len(cono[u])}; no se evalúa esta vez'); return
    n0 = len(hist)
    hist, pend, cono_n, res = N.evaluar(pend, hist, notas, vistas, cono, hoy, meta)
    if len(hist) < n0: raise SystemExit('seguimiento: el historial encogería; no se guarda nada')
    N.escribir(hist, HIST, N.HIST_COLS); N.escribir(pend, PEND, N.PEND_COLS)
    est['conocidas'] = cono_n
    est['evaluaciones'] = (est.get('evaluaciones', []) + [{'fecha': ahora(), **res}])[-30:]
    N.escribir_json(est, EST)
    N.escribir_json(N.metricas(hist, hoy, NOMBRES), METR)
    print('seguimiento/evaluar:', res)

if __name__ == '__main__':
    main()
