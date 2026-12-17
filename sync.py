"""Sincronización incremental desde Letterboxd (perfil público). Letterboxd solo deja leer sin bloqueo:
RSS (últimas ~50 entradas del diario, con nota), la 1.ª página de /films/ (72 últimas vistas, con nota) y la 1.ª de /watchlist/.
Añade lo nuevo a ratings/watched/watchlist.csv; nunca borra. Si hay más de ~50 pelis nuevas entre sincronizaciones, mejor un export."""
import os, sys, re, csv, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, model, scrape

def grid(user, kind):
    try:
        _, h = scrape.get(f'https://letterboxd.com/{user}/{kind}/')
    except Exception as e:
        print('aviso:', user, kind, e, file=sys.stderr); return []
    out = []
    for b in re.split(r'<li class="griditem', h)[1:]:
        m = re.search(r'data-item-slug="([^"]+)"', b)
        if not m: continue
        nm = html.unescape((re.search(r'data-item-name="([^"]+)"', b) or m).group(1))
        r = re.search(r'rated-(\d+)', b)
        y = re.search(r'\((\d{4})\)$', nm)
        out.append({'slug': m.group(1), 'name': re.sub(r'\s*\(\d{4}\)$', '', nm), 'year': y.group(1) if y else '', 'rating': int(r.group(1)) / 2 if r else None, 'date': ''})
    return out

def rss(user):
    try:
        _, h = scrape.get(f'https://letterboxd.com/{user}/rss/')
    except Exception as e:
        print('aviso: rss', user, e, file=sys.stderr); return []
    out = []
    for it in h.split('<item>')[1:]:
        g = lambda t: (re.search(rf'<letterboxd:{t}>(.*?)</letterboxd:{t}>', it, re.S) or [None, None])[1]
        link = re.search(r'<link>https://letterboxd.com/[^/]+/film/([^/]+)/', it)
        if not link or not g('filmTitle'): continue
        r = g('memberRating')
        out.append({'slug': link.group(1), 'name': html.unescape(g('filmTitle')), 'year': g('filmYear') or '', 'rating': float(r) if r else None, 'date': g('watchedDate') or '', 'rewatch': g('rewatch') or ''})
    return out[::-1]  # de más antigua a más reciente

def sync(user, films):
    d = os.path.join(model.USERS, user)
    slug_of = {u: f['slug'] for u, f in films.items()}
    by_slug = {}
    for u, f in films.items(): by_slug.setdefault(f['slug'], u)
    uri = lambda s: by_slug.get(s, f'https://letterboxd.com/film/{s}/')
    R = pd.read_csv(os.path.join(d, 'ratings.csv')); Wt = pd.read_csv(os.path.join(d, 'watched.csv')); L = pd.read_csv(os.path.join(d, 'watchlist.csv'))
    for df in (R, Wt):
        if 'Rewatch' not in df: df['Rewatch'] = ''
        df['Date'] = df['Date'].astype(object); df['Rewatch'] = df['Rewatch'].astype(object)
    # referencia a la fila: entero = fila ya existente del CSV; dict = fila nueva de esta sincronización
    rated = {slug_of.get(u, u): i for i, u in enumerate(R['Letterboxd URI'])}
    seen = {slug_of.get(u, u): i for i, u in enumerate(Wt['Letterboxd URI'])}
    inwl = {slug_of.get(u, u) for u in L['Letterboxd URI']}
    vacio = lambda x: x is None or (isinstance(x, float) and pd.isna(x)) or x == ''
    get = lambda df, ref, c: ref.get(c) if isinstance(ref, dict) else df.at[ref, c]
    def put(df, ref, c, v):
        if isinstance(ref, dict): ref[c] = v
        else: df.at[ref, c] = v
    def completar(df, ref, e):
        """/films/ no trae fecha ni revisionado; el RSS sí. La fecha de un revisionado no es la del primer visionado."""
        rw = e.get('rewatch')
        if rw == 'Yes': put(df, ref, 'Rewatch', 'Yes')
        elif rw == 'No' and vacio(get(df, ref, 'Rewatch')): put(df, ref, 'Rewatch', 'No')
        if e['date'] and rw != 'Yes' and vacio(get(df, ref, 'Date')): put(df, ref, 'Date', e['date'])
    newW, newR, upd, newL = [], [], 0, []
    for e in grid(user, 'films') + rss(user):
        row = {'Date': e['date'], 'Name': e['name'], 'Year': e['year'], 'Letterboxd URI': uri(e['slug']), 'Rewatch': e.get('rewatch', '')}
        if e['slug'] not in seen:
            ref = dict(row); seen[e['slug']] = ref; newW.append(ref)
        else:
            completar(Wt, seen[e['slug']], e)
        if e['rating']:
            if e['slug'] in rated:
                ref = rated[e['slug']]
                if get(R, ref, 'Rating') != e['rating']:
                    put(R, ref, 'Rating', e['rating'])
                    if not isinstance(ref, dict): upd += 1
                completar(R, ref, e)
            else:
                ref = {**row, 'Rating': e['rating']}; rated[e['slug']] = ref; newR.append(ref)
    for e in grid(user, 'watchlist'):
        if e['slug'] not in inwl:
            inwl.add(e['slug']); newL.append({'Date': '', 'Name': e['name'], 'Year': e['year'], 'Letterboxd URI': uri(e['slug'])})
    if newR: R = pd.concat([R, pd.DataFrame(newR)], ignore_index=True)
    if newW: Wt = pd.concat([Wt, pd.DataFrame(newW)], ignore_index=True)
    if newL: L = pd.concat([L, pd.DataFrame(newL)], ignore_index=True)
    R.to_csv(os.path.join(d, 'ratings.csv'), index=False); Wt.to_csv(os.path.join(d, 'watched.csv'), index=False); L.to_csv(os.path.join(d, 'watchlist.csv'), index=False)
    print(f'{user}: +{len(newW)} vistas, +{len(newR)} notas, {upd} notas cambiadas, +{len(newL)} en watchlist', file=sys.stderr)
    return [r['Letterboxd URI'] for r in newW + newL]

if __name__ == '__main__':
    films = model.load_films()
    uris = []
    for u in sys.argv[1:]:
        uris += sync(u, films)
    scrape.ensure(uris, cache=films)
