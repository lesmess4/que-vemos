"""Uso: python3 predict.py [--user lesmess4] <URL de Letterboxd | slug | título [año]> ...
Devuelve la nota prevista con margen (80 %) y razones."""
import sys, os, re, json, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, model, scrape

def slugify(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def resolve(q, films):
    q = q.strip()
    if q.startswith('http'):
        return q
    m = re.match(r'(.+?)\s*\(?(\d{4})\)?$', q)
    title, year = (m.group(1), int(m.group(2))) if m else (q, None)
    # 1) ya en caché por título
    for u, f in films.items():
        if slugify(f['name']) == slugify(title) and (year is None or f.get('year') == year):
            return u
    # 2) adivinar slug
    s = slugify(title)
    cands = ([f'{s}-{year}'] if year else []) + [s]
    for c in cands:
        url = f'https://letterboxd.com/film/{c}/'
        try:
            u, h = scrape.get(url)
            f = scrape.parse(u, h)
            if year is None or f.get('year') == year:
                return url
        except Exception:
            pass
    return None

def main(argv):
    """predict.py [--users a,b] consulta...  -> nota para cada usuario y, si son dos, para la pareja."""
    users = ['lesmess4', 'raquelalonso22']
    if argv[:1] == ['--users']:
        users, argv = argv[1].split(','), argv[2:]
    from couple import couple_score, watched_slugs
    films = model.load_films()
    M, meta, real, seen = {}, {}, {}, {}
    for u in users:
        r = model.load_ratings(u, films)
        M[u] = model.TasteModel().fit(list(r.film), r.Rating.values)
        meta[u] = json.load(open(os.path.join(model.USERS, u, 'model_meta.json')))
        real[u] = {f['slug']: x for f, x in zip(r.film, r.Rating)}
        seen[u] = watched_slugs(u, films)
    for q in argv:
        u = resolve(q, films)
        if not u:
            print(f'✗ No encuentro "{q}". Pasa la URL de Letterboxd.'); continue
        films = scrape.ensure([u], cache=films)
        f = films.get(u)
        if not f:
            print(f'✗ No pude leer {u}'); continue
        print(f"{f['name']} ({f.get('year')}) — {', '.join(f.get('directors') or [])} · media Letterboxd {f.get('avg')}")
        ps = []
        for us in users:
            p = float(M[us].predict([f])[0]); ps.append(p)
            lo, hi = meta[us]['err_q10'], meta[us]['err_q90']
            vis = f" · la vio{(': ' + str(real[us][f['slug']])) if f['slug'] in real[us] else ''}" if f['slug'] in seen[us] else ''
            print(f'  {us}: {p:.1f}  (80 %: {max(.5, p + lo):.1f}–{min(5, p + hi):.1f}){vis}')
            for x in M[us].explain(f)[1:]: print('     ·', x)
        if len(users) == 2:
            print(f'  pareja: {float(couple_score(np.array([ps[0]]), np.array([ps[1]]))[0]):.1f}')

if __name__ == '__main__':
    main(sys.argv[1:])
