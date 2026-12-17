"""Guarda en data/seguimiento/fotos/<día>-<modo>.csv.gz las predicciones actuales de todas las películas que cada uno aún no ha
visto ni puntuado, con todos sus metadatos en cada fila (versión, hash, n.º de notas de entrenamiento). Mismo modelo y datos
que la app (mismas cifras que lookup.json). Las fotos son inmutables: cada una es un archivo; se borran a las 8 semanas.
Semanal: al final de refresh.sh. Diaria (--solo-nuevas): solo películas que aún no tenían predicción (estrenos en cines).
Despliegue (--despliegue): foto completa tras cambiar de versión de modelo (id <día>-despliegue: no pisa la semanal).
Cada usuario usa su versión activa (data/modelos.json); las versiones en sombra se calculan a la vez (columna sombras)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
import numpy as np
from couple import watched_slugs

def main(modo):
    solo_nuevas = modo == 'diaria'
    films = model.load_films()
    cuando = ahora(); hoy = N.dia_local(cuando); t_ref = model.hoy_madrid()
    fid = f'{hoy}-{modo}'
    est = N.leer_json(EST, {})
    if modo == 'despliegue':  # nunca sustituye: un despliegue y una reversión el mismo día conservan ambas fotos
        ids, n = {c['foto'] for c in est.get('fotos', [])}, 1
        while fid in ids: n += 1; fid = f'{hoy}-despliegue-{n}'
    previas = leer_fotos(); ret = N.leer(RET, N.RET_COLS)
    previas = previas[previas.foto != fid]  # repetir el mismo día sustituye la foto de ese día
    uni = {}
    for f in films.values():
        if (f.get('runtime') or 0) <= 240: uni.setdefault(N.clave(f), f)  # mismo universo que el buscador (lookup.json)
    p = os.path.join(model.BASE, 'data', 'cines.json')
    cine = {films[c['uri']]['slug'] for c in json.load(open(p)) if c['uri'] in films} if os.path.exists(p) else set()
    p = os.path.join(model.BASE, 'data', 'recs.json')
    cand = {r['url'].rstrip('/').rsplit('/', 1)[-1] for r in json.load(open(p))} if os.path.exists(p) else set()
    filas, cuenta, n_ent, vers, hashes = [], {}, {}, {}, {}
    for u in USUARIOS:
        r = model.load_ratings(u, films)
        ver, h = version(u); vers[u], hashes[u] = ver, h
        m = model.ajustar_usuario(u, films, ver, t_ref, r)
        vs = watched_slugs(u, films)
        ya = set(previas.clave[previas.usuario == u]) | set(ret.clave[ret.usuario == u]) if solo_nuevas else set()
        fl = [f for k, f in uni.items() if f['slug'] not in vs and k not in ya]
        cuenta[u], n_ent[u] = len(fl), len(r)
        if not fl: continue
        S, idx = m._nn(fl)
        base = m._base(fl)
        pred = np.clip(m.nivel(fl) + m.affinity(fl, S, idx), .5, 5)
        som = {}
        for v in model.versiones_sombra(u):  # misma fecha de referencia y mismos datos; solo cambia la versión
            ms = model.ajustar_usuario(u, films, v, t_ref, r)
            som[v] = ms.predict(fl, *ms._nn(fl))
        txt = [N.sombras_txt({v: float(p[i]) for v, p in som.items()}) for i in range(len(fl))]
        for f, pr, b, st in zip(fl, pred, base, txt):
            filas.append({'usuario': u, 'clave': N.clave(f), 'tmdb': str(f.get('tmdb') or ''), 'slug': f['slug'], 'fecha_pred': cuando,
                          'foto': fid, 'version': ver, 'hash_modelo': h, 'n_entreno': len(r),
                          'pred': round(float(pr), 3), 'pred_base': round(float(np.clip(b, .5, 5)), 3),
                          'media_lb': model.lbx_avg(f), 'n_notas_lb': f.get('n_ratings'),
                          'origen': 'cine' if f['slug'] in cine else 'candidata' if f['slug'] in cand else 'buscador',
                          'sombras': st})
    cat = [c for c in est.get('fotos', []) if c['foto'] != fid]
    if not solo_nuevas:  # protección ante datos incompletos
        sem = [c for c in cat if c.get('modo') in ('semanal', 'despliegue')]
        for u in USUARIOS:
            antes = sem[-1].get('n_pred', {}).get(u) if sem else None
            if antes and cuenta[u] < N.MIN_FOTO * antes:
                print(f'seguimiento: foto de {u} con {cuenta[u]} pelis (antes {antes}); no se guarda'); return
    if filas:
        N.escribir(pd.DataFrame(filas, columns=N.FOTO_COLS), os.path.join(FOTOS, fid + '.csv.gz'), N.FOTO_COLS)
        cat.append({'foto': fid, 'fecha': cuando, 'modo': modo, 'version': vers, 'hash_modelo': hashes, 'n_entreno': n_ent, 'n_pred': cuenta,
                    'sombras': {u: model.versiones_sombra(u) for u in USUARIOS if model.versiones_sombra(u)}})
    # ventana: se borran los archivos de más de 8 semanas (el catálogo los conserva marcados como borrados)
    lim = (pd.Timestamp(hoy) - pd.Timedelta(days=N.VENTANA_DIAS)).strftime('%Y-%m-%d')
    for c in cat:
        if not c.get('borrada') and N.dia_local(c['fecha']) < lim:
            f = os.path.join(FOTOS, c['foto'] + '.csv.gz')
            if os.path.exists(f): os.remove(f)
            c['borrada'] = hoy
    est['fotos'] = cat  # catálogo completo: nunca se recorta
    N.escribir_json(est, EST)
    print(f'seguimiento/foto: {modo} {cuenta}')
    hist = N.leer(HIST, N.HIST_COLS)
    for p in N.integridad(leer_fotos(), ret, hist, cat): print('seguimiento: AVISO integridad:', p)

if __name__ == '__main__':
    main('diaria' if '--solo-nuevas' in sys.argv else 'despliegue' if '--despliegue' in sys.argv else 'semanal')
