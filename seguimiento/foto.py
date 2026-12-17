"""Guarda las predicciones actuales de todas las películas que cada uno aún no ha visto (data/seguimiento/pendientes.csv.gz),
para contrastarlas cuando lleguen las notas. Usa el mismo modelo y los mismos datos que la app (mismas cifras que lookup.json).
Semanal: al final de refresh.sh. Diario (--solo-nuevas): solo añade películas que aún no tenían predicción (estrenos en cines)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
import json, numpy as np
import nucleo as N
from couple import watched_slugs

def main(solo_nuevas):
    films = model.load_films()
    cuando = ahora(); ver, h = version()
    est = N.leer_json(EST, {})
    old, hist = N.leer(PEND, N.PEND_COLS), N.leer(HIST, N.HIST_COLS)
    uni = {}
    for f in films.values():
        if (f.get('runtime') or 0) <= 240: uni.setdefault(N.clave(f), f)  # mismo universo que el buscador (lookup.json)
    p = os.path.join(model.BASE, 'data', 'cines.json')
    cine = {films[c['uri']]['slug'] for c in json.load(open(p)) if c['uri'] in films} if os.path.exists(p) else set()
    p = os.path.join(model.BASE, 'data', 'recs.json')
    cand = {r['url'].rstrip('/').rsplit('/', 1)[-1] for r in json.load(open(p))} if os.path.exists(p) else set()
    filas, vistas, cuenta = [], {}, {}
    for u in USUARIOS:
        r = model.load_ratings(u, films)
        m = model.TasteModel().fit(list(r.film), r.Rating.values)
        vs = watched_slugs(u, films)
        vistas[u] = {N.clave(f) for f in films.values() if f['slug'] in vs}
        ya = set(old.clave[old.usuario == u]) if solo_nuevas else set()
        fl = [f for k, f in uni.items() if f['slug'] not in vs and k not in ya]
        cuenta[u] = len(fl)
        if not fl: continue
        S, idx = m._nn(fl)
        base = m._base(fl)
        pred = np.clip(base + m.affinity(fl, S, idx), .5, 5)
        for f, pr, b in zip(fl, pred, base):
            filas.append({'usuario': u, 'clave': N.clave(f), 'tmdb': str(f.get('tmdb') or ''), 'slug': f['slug'], 'fecha_pred': cuando,
                          'version': ver, 'hash_modelo': h, 'pred': round(float(pr), 3), 'pred_base': round(float(np.clip(b, .5, 5)), 3),
                          'media_lb': model.lbx_avg(f), 'n_notas_lb': f.get('n_ratings'), 'n_entreno': len(r),
                          'origen': 'cine' if f['slug'] in cine else 'candidata' if f['slug'] in cand else 'buscador', 'vista_sin_nota': ''})
    if not solo_nuevas:  # protección ante datos incompletos
        sem = [x for x in est.get('fotos', []) if x.get('modo') == 'semanal']
        prev = sem[-1] if sem else {}
        for u in USUARIOS:
            if prev.get(u) and cuenta[u] < N.MIN_FOTO * prev[u]:
                print(f'seguimiento: foto de {u} con {cuenta[u]} pelis (antes {prev[u]}); no se guarda'); return
    nuevas = pd.DataFrame(filas, columns=N.PEND_COLS)
    pend = N.fusionar_foto(old, nuevas, set(zip(hist.usuario, hist.clave)), vistas, cuando[:10])
    N.escribir(pend, PEND, N.PEND_COLS)
    est['fotos'] = (est.get('fotos', []) + [{'fecha': cuando, 'modo': 'diaria' if solo_nuevas else 'semanal', 'version': ver, 'hash_modelo': h, **cuenta}])[-60:]
    N.escribir_json(est, EST)
    print('seguimiento/foto:', 'diaria' if solo_nuevas else 'semanal', cuenta, len(pend), 'filas pendientes')

if __name__ == '__main__':
    main('--solo-nuevas' in sys.argv)
