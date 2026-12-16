"""Modo pareja: compatibilidad + recomendaciones que no ha visto ninguno.
Uso: python3 couple.py userA userB [--top 40] [--incluir-series] [--genero g] [--decada 1990] [--max-min 140]
Salida: pareja_<A>_<B>.md y pareja_<A>_<B>.csv"""
import sys, os, re, argparse, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, model, scrape

POOL_LISTS = ['https://letterboxd.com/official/list/letterboxds-top-500-films/page/%d/' % i for i in range(1, 6)]
HATE = 3.0  # por debajo de esto para alguno -> descartada

def list_films(url):
    try:
        _, h = scrape.get(url)
    except Exception:
        return []
    return ['https://letterboxd.com/film/%s/' % s for s in dict.fromkeys(re.findall(r'data-target-link="/film/([^/"]+)/"', h))]

def watched_slugs(user, films):
    s = set()
    for fn in ('watched.csv', 'ratings.csv'):
        p = os.path.join(model.USERS, user, fn)
        if os.path.exists(p):
            for u in pd.read_csv(p)['Letterboxd URI']:
                if u in films: s.add(films[u]['slug'])
    return s

def couple_score(a, b):
    """Prioriza que les guste a los dos: media penalizada por el peor de los dos."""
    return 0.5 * (a + b) - 0.5 * np.abs(a - b) * 0.5 + 0.25 * (np.minimum(a, b) - 0.5 * (a + b))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('a'); ap.add_argument('b'); ap.add_argument('--top', type=int, default=40)
    ap.add_argument('--incluir-series', action='store_true'); ap.add_argument('--genero'); ap.add_argument('--decada', type=int)
    ap.add_argument('--max-min', type=int)
    o = ap.parse_args()
    films = model.load_films()
    R = {u: model.load_ratings(u, films) for u in (o.a, o.b)}
    M = {u: model.TasteModel().fit(list(R[u].film), R[u].Rating.values) for u in R}
    L = [f'# Modo pareja — {o.a} + {o.b}', '']

    # --- compatibilidad ---
    ra = R[o.a].assign(slug=R[o.a].film.map(lambda f: f['slug']))[['slug', 'Name', 'Year', 'Rating']]
    rb = R[o.b].assign(slug=R[o.b].film.map(lambda f: f['slug']))[['slug', 'Rating']]
    j = ra.merge(rb, on='slug', suffixes=('_a', '_b'))
    d = j.Rating_a - j.Rating_b
    L += ['## Compatibilidad', '',
          f'- Pelis que habéis puntuado los dos: {len(j)}',
          f'- Correlación de notas: {j.Rating_a.corr(j.Rating_b):.2f}',
          f'- Diferencia media: {d.abs().mean():.2f} estrellas · misma nota ±0,5: {(d.abs() <= .5).mean():.0%} · ±1: {(d.abs() <= 1).mean():.0%}',
          f'- Media en las comunes: {o.a} {j.Rating_a.mean():.2f} · {o.b} {j.Rating_b.mean():.2f}', '']
    jj = j.assign(d=d).sort_values('d')
    L += [f'**Más le gustaron a {o.b}:** ' + '; '.join(f'{x.Name} ({x.Rating_a} vs {x.Rating_b})' for x in jj.head(6).itertuples()), '',
          f'**Más le gustaron a {o.a}:** ' + '; '.join(f'{x.Name} ({x.Rating_a} vs {x.Rating_b})' for x in jj.tail(6).iloc[::-1].itertuples()), '',
          '**Os encantaron a los dos:** ' + '; '.join(f'{x.Name}' for x in j[(j.Rating_a >= 4.5) & (j.Rating_b >= 4.5)].itertuples()), '']
    # diferencias por género (Δ vs Letterboxd)
    rows = []
    for u in (o.a, o.b):
        r = R[u]; dd = r.Rating - r.film.map(lambda f: model.lbx_avg(f) if model.lbx_avg(f) is not None else np.nan)
        acc = collections.defaultdict(list)
        for f, x in zip(r.film, dd):
            for g in f.get('genres') or []: acc[g].append(x)
        rows.append({g: (np.nanmean(v), len(v)) for g, v in acc.items()})
    gs = [g for g in rows[0] if g in rows[1] and rows[0][g][1] >= 5 and rows[1][g][1] >= 5]
    gt = pd.DataFrame([(g.replace('-', ' '), rows[0][g][1], rows[0][g][0], rows[1][g][1], rows[1][g][0]) for g in gs],
                      columns=['género', f'n {o.a}', f'Δ {o.a}', f'n {o.b}', f'Δ {o.b}']).sort_values(f'Δ {o.b}', ascending=False)
    L += ['Δ = nota propia − media de Letterboxd en ese género.', '', gt.round(2).to_markdown(index=False), '']

    # --- candidatas ---
    pool = []
    for u in (o.a, o.b):
        p = os.path.join(model.USERS, u, 'watchlist.csv')
        if os.path.exists(p): pool += list(pd.read_csv(p)['Letterboxd URI'])
    for url in POOL_LISTS: pool += list_films(url)
    films = scrape.ensure(pool, cache=films)
    seen = watched_slugs(o.a, films) | watched_slugs(o.b, films)
    wl = {u: {films[x]['slug'] for x in pd.read_csv(os.path.join(model.USERS, u, 'watchlist.csv'))['Letterboxd URI'] if x in films} for u in (o.a, o.b)}
    cand = {}
    for u in pool:
        f = films.get(u)
        if not f or f['slug'] in seen or f['slug'] in cand: continue
        rt = f.get('runtime') or 0
        if not o.incluir_series and rt > 240: continue
        if o.max_min and rt > o.max_min: continue
        if o.genero and o.genero not in (f.get('genres') or []): continue
        if o.decada and not (f.get('year') and o.decada <= f['year'] < o.decada + 10): continue
        cand[f['slug']] = f
    fl = list(cand.values())
    pa, pb = M[o.a].predict(fl), M[o.b].predict(fl)
    df = pd.DataFrame({'Película': [f['name'] for f in fl], 'Año': [f.get('year') for f in fl],
                       o.a: pa.round(2), o.b: pb.round(2), 'pareja': couple_score(pa, pb).round(2),
                       'media_lbx': [f.get('avg') for f in fl], 'min': [f.get('runtime') for f in fl],
                       'director': [', '.join(f.get('directors') or []) for f in fl], 'géneros': [', '.join(f.get('genres') or []) for f in fl],
                       'watchlist': [', '.join(u for u in (o.a, o.b) if f['slug'] in wl[u]) for f in fl],
                       f'razones {o.a}': [' · '.join(M[o.a].explain(f)[1:]) for f in fl], f'razones {o.b}': [' · '.join(M[o.b].explain(f)[1:]) for f in fl],
                       'url': ['https://letterboxd.com/film/%s/' % f['slug'] for f in fl]})
    yrs = {u: np.array([f.get('year') or 0 for f in R[u].film]) for u in R}
    def near(u, y): return int(np.sum(np.abs(yrs[u] - (y or 0)) <= 10))
    df['confianza'] = ['alta' if min(near(o.a, y), near(o.b, y)) >= 10 else 'baja' for y in df['Año']]
    df['descartada'] = (df[o.a] < HATE) | (df[o.b] < HATE)
    df = df.sort_values('pareja', ascending=False)
    ok = df[~df.descartada]
    base = os.path.join(model.BASE, f'pareja_{o.a}_{o.b}')
    df.to_csv(base + '.csv', index=False)
    cols = ['Película', 'Año', o.a, o.b, 'pareja', 'min', 'director', 'watchlist']
    L += [f'## Recomendaciones (ninguno la ha visto; {len(ok)} candidatas válidas de {len(df)})', '',
          'Fuente: vuestras watchlists + Top 500 de Letterboxd. Se descartan las que alguno puntuaría por debajo de 3. Sin series (> 240 min).',
          'Confianza alta = los dos tenéis al menos 10 notas de pelis de esa época (±10 años).', '',
          '### Confianza alta', '', ok[ok.confianza == 'alta'].head(o.top)[cols].to_markdown(index=False), '',
          '### Clásicos (confianza baja: pocas notas de esa época)', '', ok[ok.confianza == 'baja'].head(15)[cols].to_markdown(index=False), '']
    gap = ok.assign(gap=lambda x: x[o.a] - x[o.b])
    L += ['## Mejor por separado (mayor desacuerdo previsto)', '',
          f'**Más para {o.a}:**', '', gap.sort_values('gap', ascending=False).head(8)[['Película', 'Año', o.a, o.b]].to_markdown(index=False), '',
          f'**Más para {o.b}:**', '', gap.sort_values('gap').head(8)[['Película', 'Año', o.a, o.b]].to_markdown(index=False), '']
    open(base + '.md', 'w').write('\n'.join(L) + '\n'); print(base + '.md')

if __name__ == '__main__':
    main()
