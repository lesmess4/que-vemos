"""web/cines.json: cartelera de España con notas previstas (A, B, pareja), afinidad y parecidas."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, model, explicaciones
from couple import couple_score, watched_slugs
A, B = 'lesmess4', 'raquelalonso22'
films = model.load_films()
cines = json.load(open(os.path.join(model.BASE, 'data', 'cines.json')))
post = json.load(open(os.path.join(model.BASE, 'data', 'posters.json')))
sp = os.path.join(model.BASE, 'data', 'sesiones.json')
SES = json.load(open(sp)) if os.path.exists(sp) else {}
if SES:  # solo las que se proyectan en vuestros cines
    cines = [c for c in cines if str(c['tmdb']) in SES]
fl, meta = [], []
for c in cines:
    f = films.get(c['uri'])
    if f and f['slug'] not in {x['slug'] for x in fl}: fl.append(f); meta.append(c)
R = {}
for u in (A, B):
    r = model.load_ratings(u, films)
    m = model.ajustar_usuario(u, films, r=r)
    S, idx = m._nn(fl)
    aff = m.affinity(fl, S, idx)
    R[u] = (np.clip(m.nivel(fl) + aff, .5, 5), aff, explicaciones.parecidas(m, fl, 3, S, idx), watched_slugs(u, films))
pp = couple_score(R[A][0], R[B][0])
fa, fb = R[A][1], R[B][1]
fp = (fa + fb) / 2 - 0.5 * np.abs(fa - fb)
out = []
for i, (f, c) in enumerate(zip(fl, meta)):
    out.append({'t': f['name'], 'te': c.get('title_es') or '', 'y': f.get('year'), 'm': f.get('runtime'), 'l': f.get('avg'),
                'n': f.get('n_ratings') or 0, 'd': ', '.join(f.get('directors') or [])[:60], 'g': ', '.join(f.get('genres') or []), 'c': ', '.join(f.get('countries') or []),
                'u': f['slug'], 'pi': post.get(str(f.get('tmdb'))), 'fecha': c.get('date'),
                'a': round(float(R[A][0][i]), 2), 'b': round(float(R[B][0][i]), 2), 'p': round(float(pp[i]), 2),
                'fa': round(float(fa[i]), 2), 'fb': round(float(fb[i]), 2), 'fp': round(float(fp[i]), 2),
                'ra': ', '.join(R[A][2][i]), 'rb': ', '.join(R[B][2][i]),
                'va': 'x' if f['slug'] in R[A][3] else None, 'vb': 'x' if f['slug'] in R[B][3] else None,
                'ss': SES.get(str(c['tmdb']), {}).get('ss', [])})
json.dump(out, open(os.path.join(model.BASE, 'web', 'cines.json'), 'w'), ensure_ascii=False)
print(len(out), 'pelis en cartelera;', sum(1 for o in out if o['l'] is None or o['n'] < 50), 'sin media fiable')
