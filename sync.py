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
        out.append({'slug': link.group(1), 'name': html.unescape(g('filmTitle')), 'year': g('filmYear') or '', 'rating': float(r) if r else None, 'date': g('watchedDate') or ''})
    return out[::-1]  # de más antigua a más reciente

def sync(user, films):
    d = os.path.join(model.USERS, user)
    slug_of = {u: f['slug'] for u, f in films.items()}
    by_slug = {}
    for u, f in films.items(): by_slug.setdefault(f['slug'], u)
    uri = lambda s: by_slug.get(s, f'https://letterboxd.com/film/{s}/')
    R = pd.read_csv(os.path.join(d, 'ratings.csv')); Wt = pd.read_csv(os.path.join(d, 'watched.csv')); L = pd.read_csv(os.path.join(d, 'watchlist.csv'))
    rated = {slug_of.get(u, u): i for i, u in enumerate(R['Letterboxd URI'])}
    seen = {slug_of.get(u, u) for u in Wt['Letterboxd URI']}
    inwl = {slug_of.get(u, u) for u in L['Letterboxd URI']}
    newW, newR, upd, newL = [], [], 0, []
    for e in grid(user, 'films') + rss(user):
        row = {'Date': e['date'], 'Name': e['name'], 'Year': e['year'], 'Letterboxd URI': uri(e['slug'])}
        if e['slug'] not in seen:
            seen.add(e['slug']); newW.append(row)
        if e['rating']:
            if e['slug'] in rated:
                i = rated[e['slug']]
                if R.at[i, 'Rating'] != e['rating']: R.at[i, 'Rating'] = e['rating']; upd += 1
                if e['date'] and (pd.isna(R.at[i, 'Date']) or R.at[i, 'Date'] == ''): R.at[i, 'Date'] = e['date']  # /films/ no trae fecha; el RSS sí
            else:
                rated[e['slug']] = len(R) + len(newR); newR.append({**row, 'Rating': e['rating']})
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
