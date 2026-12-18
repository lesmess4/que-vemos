"""Recomendador: candidatas no vistas, ordenadas por nota prevista (o por pareja).
Uso: python3 recommend.py lesmess4 [raquelalonso22] [--genero horror] [--decada 1990] [--max-min 120] [--top 30] [--incluir-docs]
Salidas: recomendaciones.csv y data/recs.json (para la página interactiva)."""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, model, explicaciones
from couple import couple_score, watched_slugs

def candidates(films, users, pool):
    """Excluye solo lo que han visto TODOS; lo visto por uno se marca (columna 'vista por')."""
    W = [watched_slugs(u, films) for u in users]
    seen = set.intersection(*W)
    pool = dict(pool)
    for u in users:  # lo que ha visto uno es candidata para el otro
        for fn in ('watched.csv', 'ratings.csv'):
            pth = os.path.join(model.USERS, u, fn)
            if os.path.exists(pth):
                for x in pd.read_csv(pth)['Letterboxd URI']: pool.setdefault(x, 'vista por ' + u)
    ep = os.path.join(model.BASE, 'data', 'estrenos_plat.json')
    if os.path.exists(ep):
        for x in json.load(open(ep)): pool.setdefault(x, 'estreno plataforma')
    out, slugs = [], set()
    for u, src in pool.items():
        f = films.get(u)
        if not f or f['slug'] in seen or f['slug'] in slugs: continue
        rt = f.get('runtime') or 0
        if rt > 240 or rt < 40 or 'tv-movie' in (f.get('genres') or []): continue  # series, cortos, TV
        # estrenos de plataforma: fuera los muy minoritarios (mín. 10.000 notas en Letterboxd; españolas, 150)
        if (f.get('n_ratings') or 0) < ((150 if 'spain' in (f.get('countries') or []) else 10000) if src == 'estreno plataforma' else 500): continue
        slugs.add(f['slug']); out.append((f, src))
    return out

def table(users):
    films = model.load_films()
    pool = json.load(open(os.path.join(model.BASE, 'data', 'pool.json')))
    C = candidates(films, users, pool)
    fl = [f for f, _ in C]
    Wd = {u: watched_slugs(u, films) for u in users}
    df = pd.DataFrame({'Película': [f['name'] for f in fl], 'Año': [f.get('year') for f in fl],
                       'min': [f.get('runtime') for f in fl], 'media_lbx': [f.get('avg') for f in fl],
                       'director': [', '.join(f.get('directors') or []) for f in fl],
                       'géneros': [', '.join(f.get('genres') or []) for f in fl],
                       'países': [', '.join(f.get('countries') or []) for f in fl],
                       'fuente': [s for _, s in C],
                       'vista por': [','.join(u for u in users if f['slug'] in Wd[u]) for f in fl], 'url': ['https://letterboxd.com/film/%s/' % f['slug'] for f in fl]})
    for u in users:
        r = model.load_ratings(u, films)
        m = model.ajustar_usuario(u, films, r=r)
        S, idx = m._nn(fl)
        aff = m.affinity(fl, S, idx)
        df[u] = np.clip(m.nivel(fl) + aff, .5, 5).round(2)
        df['afinidad ' + u] = aff.round(2)  # lo que suman (o restan) tus gustos frente al público
        df['parecidas ' + u] = [', '.join(b) for b in explicaciones.parecidas(m, fl, 3, S, idx)]
    if len(users) == 2:
        df['pareja'] = couple_score(df[users[0]].values, df[users[1]].values).round(2)
        fa, fb = df['afinidad ' + users[0]], df['afinidad ' + users[1]]
        df['afinidad pareja'] = ((fa + fb) / 2 - 0.5 * (fa - fb).abs()).round(2)
    return df

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('users', nargs='+'); ap.add_argument('--genero'); ap.add_argument('--decada', type=int)
    ap.add_argument('--max-min', type=int); ap.add_argument('--top', type=int, default=30); ap.add_argument('--incluir-docs', action='store_true')
    o = ap.parse_args()
    df = table(o.users)
    key = 'pareja' if len(o.users) == 2 else o.users[0]
    df = df.sort_values(key, ascending=False)
    df.to_csv(os.path.join(model.BASE, 'recomendaciones.csv'), index=False)
    json.dump(json.loads(df.to_json(orient='records', force_ascii=False)), open(os.path.join(model.BASE, 'data', 'recs.json'), 'w'), ensure_ascii=False)
    v = df
    if not o.incluir_docs: v = v[~v['géneros'].str.contains('documentary')]
    if o.genero: v = v[v['géneros'].str.contains(o.genero)]
    if o.decada: v = v[(v['Año'] >= o.decada) & (v['Año'] < o.decada + 10)]
    if o.max_min: v = v[v['min'] <= o.max_min]
    print(v.head(o.top)[['Película', 'Año', *o.users, *(['pareja'] if len(o.users) == 2 else []), 'min', 'director']].to_string(index=False))

if __name__ == '__main__':
    main()
