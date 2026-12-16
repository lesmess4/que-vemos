"""Perfil de gustos: nota media y desviación frente a la media de Letterboxd por rasgo. Escribe perfil_<user>.md"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, model
user = sys.argv[1] if len(sys.argv) > 1 else 'lesmess4'
r = model.load_ratings(user)
r['avg'] = r.film.map(model.lbx_avg); r['d'] = r.Rating - r.avg
for k in ['year', 'runtime', 'n_ratings']: r[k] = r.film.map(lambda f: f.get(k))
L = [f'# Perfil de gustos — {user}', '',
     f'{len(r)} notas · media {r.Rating.mean():.2f} (Letterboxd: {r.avg.mean():.2f}) · correlación con la media de Letterboxd {r[["Rating","avg"]].corr().iloc[0,1]:.2f}', '',
     'Columnas: n = pelis, nota = tu media, Δ = tu nota − media de Letterboxd (positivo = te gusta más que al público).', '']
def tbl(key, title, minn, top=None):
    rows = collections.defaultdict(list)
    for _, x in r.iterrows():
        for v in set(x.film.get(key) or []): rows[v].append((x.Rating, x.d))
    df = pd.DataFrame([(k.replace('-', ' '), len(v), np.mean([a for a, _ in v]), np.nanmean([b for _, b in v])) for k, v in rows.items() if len(v) >= minn], columns=[title, 'n', 'nota', 'Δ']).sort_values('Δ', ascending=False)
    if top and len(df) > 2 * top: df = pd.concat([df.head(top), df.tail(top)])
    L.extend([f'## {title}', '', df.round(2).to_markdown(index=False), ''])
def bins(col, edges, title, fmt):
    g = r.groupby(pd.cut(r[col], edges), observed=True).agg(n=('Rating', 'size'), nota=('Rating', 'mean'), Δ=('d', 'mean')).round(2)
    g.index = [fmt(i) for i in g.index]; g.index.name = title
    L.extend([f'## {title}', '', g.reset_index().to_markdown(index=False), ''])
tbl('genres', 'Género', 5); tbl('countries', 'País', 4); tbl('directors', 'Director', 3, 10); tbl('actors', 'Actor', 4, 8); tbl('themes', 'Temática', 8, 8)
bins('year', [1900, 1980, 1990, 2000, 2010, 2020, 2030], 'Época', lambda i: f'{int(i.left)+1}–{int(i.right)}')
bins('runtime', [0, 90, 110, 130, 150, 400], 'Duración (min)', lambda i: f'{int(i.left)+1}–{int(i.right)}')
bins('n_ratings', [0, 1e4, 1e5, 1e6, 1e8], 'Popularidad (nº votos)', lambda i: f'{int(i.left):,}–{int(i.right):,}')
x = r.dropna(subset=['d']).sort_values('d')
L += ['## Mayores discrepancias', '', '**Te gustaron mucho más que al público:**', '']
L += [f'- {a.Name} ({a.Year}): {a.Rating} vs {a.avg:.2f}' for a in x.tail(8).iloc[::-1].itertuples()]
L += ['', '**Te gustaron mucho menos:**', ''] + [f'- {a.Name} ({a.Year}): {a.Rating} vs {a.avg:.2f}' for a in x.head(8).itertuples()]
out = os.path.join(model.BASE, f'perfil_{user}.md'); open(out, 'w').write('\n'.join(L) + '\n'); print(out)
