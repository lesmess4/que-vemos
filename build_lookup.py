"""web/lookup.json: todas las pelis conocidas con nota prevista para A, B y pareja (+ nota real si la vieron)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, model, explicaciones
from couple import couple_score, watched_slugs
A, B = 'lesmess4', 'raquelalonso22'
films = model.load_films()
fl = list({f['slug']: f for f in films.values() if (f.get('runtime') or 0) <= 240}.values())
P, real, seen = {}, {}, {}
for u in (A, B):
    r = model.load_ratings(u, films)
    m = model.ajustar_usuario(u, films, r=r)
    S, idx = m._nn(fl)
    P[u] = np.clip(m.nivel(fl) + m.affinity(fl, S, idx), .5, 5)
    P[u + "b"] = explicaciones.parecidas(m, fl, 2, S, idx)
    real[u] = {f['slug']: x for f, x in zip(r.film, r.Rating)}
    seen[u] = watched_slugs(u, films)
pp = couple_score(P[A], P[B])
prov = json.load(open(os.path.join(model.BASE, 'data', 'providers_ES.json')))
# Solo estas plataformas (pedido por Adrián; no añadir otras)
PLATAFORMAS = {'Filmin', 'Movistar Plus+', 'Amazon Prime Video', 'Disney Plus', 'Netflix', 'FlixOlé', 'rtve', 'SkyShowtime', 'MUBI', 'Rakuten TV', 'HBO Max'}
def norm(n):
    n = n.strip().replace(' Amazon Channel', '').replace('Sky Showtime', 'SkyShowtime')
    return 'Movistar Plus+' if n.startswith('Movistar Plus+') else n
tes = json.load(open(os.path.join(model.BASE, 'data', 'titles_es.json')))
post = json.load(open(os.path.join(model.BASE, 'data', 'posters.json'))) if os.path.exists(os.path.join(model.BASE, 'data', 'posters.json')) else {}
out = []
for i, f in enumerate(fl):
    sl = f['slug']
    out.append({'t': f['name'], 'pi': post.get(str(f.get('tmdb'))), 'te': tes.get(str(f.get('tmdb')), ''), 'y': f.get('year'), 'u': sl, 'd': ', '.join(f.get('directors') or [])[:60], 'l': f.get('avg'),
                'a': round(float(P[A][i]), 2), 'b': round(float(P[B][i]), 2), 'p': round(float(pp[i]), 2),
                'ka': ', '.join(P[A + 'b'][i]), 'kb': ', '.join(P[B + 'b'][i]),
                'sp': sorted({norm(n) for n in prov.get(str(f.get('tmdb')), {}).get('sub', [])} & PLATAFORMAS), 'al': prov.get(str(f.get('tmdb')), {}).get('alq', False),
                'xa': real[A].get(sl, 'x' if sl in seen[A] else None), 'xb': real[B].get(sl, 'x' if sl in seen[B] else None)})
open(os.path.join(model.BASE, 'web', 'lookup.json'), 'w').write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n]')
print(len(out))
