"""Genera web/recs.json para la página "Qué vemos esta noche" a partir de recomendaciones.csv + streaming."""
import os, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, model
A, B = 'lesmess4', 'raquelalonso22'
films = {f['slug']: f for f in model.load_films().values()}
prov = json.load(open(os.path.join(model.BASE, 'data', 'providers_ES.json')))
d = pd.read_csv(os.path.join(model.BASE, 'recomendaciones.csv'))
d = d[(d[A] >= 2.5) | (d[B] >= 2.5)]
s = lambda v: v if isinstance(v, str) else ''
sagas = json.load(open(os.path.join(model.BASE, 'data', 'sagas.json')))
from couple import watched_slugs
allf = model.load_films()
seen_t = {u: {films[sl].get('tmdb') for sl in watched_slugs(u, allf) if sl in films} for u in (A, B)}
def missing(tid, u):
    return next((n for i, n in sagas.get(str(tid), []) if i not in seen_t[u]), '')
rate = {u: {f['slug']: x for f, x in zip(model.load_ratings(u, allf).film, model.load_ratings(u, allf).Rating)} for u in (A, B)}
tes = json.load(open(os.path.join(model.BASE, 'data', 'titles_es.json')))
post = json.load(open(os.path.join(model.BASE, 'data', 'posters.json'))) if os.path.exists(os.path.join(model.BASE, 'data', 'posters.json')) else {}
rec, cnt = [], collections.Counter()
# Solo estas plataformas (pedido por Adrián; no añadir otras)
PLATAFORMAS = {'Filmin', 'Movistar Plus+', 'Amazon Prime Video', 'Disney Plus', 'Netflix', 'FlixOlé', 'rtve', 'SkyShowtime', 'MUBI', 'Rakuten TV', 'HBO Max'}
def norm(n):
    n = n.strip().replace(' Amazon Channel', '').replace('Sky Showtime', 'SkyShowtime')
    return 'Movistar Plus+' if n.startswith('Movistar Plus+') else n
for _, x in d.iterrows():
    slug = x['url'].split('/film/')[1].strip('/')
    pv = prov.get(str(films.get(slug, {}).get('tmdb')), {})
    pv = {'sub': sorted({norm(n) for n in pv.get('sub', [])} & PLATAFORMAS), 'alq': pv.get('alq', False)}
    cnt.update(pv['sub'])
    src = x['fuente']
    rec.append({'t': x['Película'], 'pi': post.get(str(films.get(slug, {}).get('tmdb'))), 'te': tes.get(str(films.get(slug, {}).get('tmdb')), ''), 'y': int(x['Año']) if pd.notna(x['Año']) else None, 'm': int(x['min']) if pd.notna(x['min']) else None,
                'l': x['media_lbx'] if pd.notna(x['media_lbx']) else None, 'd': s(x['director']), 'g': s(x['géneros']), 'c': s(x['países']),
                'w': 'wA' if src == 'watchlist ' + A else 'wB' if src == 'watchlist ' + B else '', 'u': slug,
                'a': x[A], 'b': x[B], 'p': x['pareja'], 'fa': x['afinidad ' + A], 'fb': x['afinidad ' + B],
                'fp': x['afinidad pareja'], 'ra': s(x['parecidas ' + A]), 'rb': s(x['parecidas ' + B]),
                'sp': pv.get('sub', []), 'al': pv.get('alq', False),
                'va': rate[A].get(slug, 'x') if A in s(x['vista por']) else None, 'vb': rate[B].get(slug, 'x') if B in s(x['vista por']) else None,
                'qa': missing(films.get(slug, {}).get('tmdb'), A), 'qb': missing(films.get(slug, {}).get('tmdb'), B)})
out = os.path.join(model.BASE, 'web', 'recs.json')
open(out, 'w').write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in rec) + '\n]')
print(len(rec), 'vistas por A/B:', sum(1 for r in rec if r['va'] is not None), sum(1 for r in rec if r['vb'] is not None), 'secuelas pendientes A/B:', sum(1 for r in rec if r['qa']), sum(1 for r in rec if r['qb']))
