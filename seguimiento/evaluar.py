"""Compara las notas nuevas de Letterboxd con las predicciones guardadas antes (fotos/ + retenidas), las añade a historial.csv
(conjuntos estricta / ampliada / excluida), reclasifica lo ampliado si llega información nueva y recalcula metricas.json.
Va justo después de sync.py y antes de cualquier reentrenamiento. Idempotente."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *

def main():
    films = model.load_films()
    hoy = N.dia_local(ahora())
    est = N.leer_json(EST, {})
    fotos, ret, hist = leer_fotos(), N.leer(RET, N.RET_COLS), N.leer(HIST, N.HIST_COLS)
    cands = N.unir([fotos, ret[N.FOTO_COLS]], N.FOTO_COLS).drop_duplicates(['usuario', 'clave', 'fecha_pred'])
    meta = {}
    for f in films.values():
        meta.setdefault(N.clave(f), (f.get('name', ''), f.get('year') or '', f['slug'], str(f.get('tmdb') or '')))
    notas, vistas = {}, {}
    for u in USUARIOS:
        notas[u], vistas[u] = notas_y_vistas(u, films)
    cono = est.get('conocidas')
    if cono:  # protección: si ratings.csv se hubiera quedado corto (fallo de lectura), no evaluar
        for u in USUARIOS:
            if len(notas[u]) < 0.9 * len(cono.get(u, [])):
                print(f'seguimiento: {u} tiene {len(notas[u])} notas y antes {len(cono[u])}; no se evalúa esta vez'); return
    n0 = len(hist)
    hist, cono_n, retener, res = N.evaluar(cands, hist, notas, vistas, cono, hoy, meta, **contexto(est))
    if len(hist) < n0: raise SystemExit('seguimiento: el historial encogería; no se guarda nada')
    ret = N.actualizar_retenidas(ret, cands, retener, hist, hoy)
    N.escribir(hist, HIST, N.HIST_COLS); N.escribir(ret, RET, N.RET_COLS)
    est['conocidas'] = cono_n
    est['evaluaciones'] = (est.get('evaluaciones', []) + [{'fecha': ahora(), **res}])[-30:]
    N.escribir_json(est, EST)
    N.escribir_json(N.metricas(hist, hoy, NOMBRES, {N.clave(f) for f in films.values() if model.es_concierto(f)}), METR)
    print('seguimiento/evaluar:', res)
    for p in N.integridad(fotos, ret, hist, est.get('fotos', [])): print('seguimiento: AVISO integridad:', p)

if __name__ == '__main__':
    main()
