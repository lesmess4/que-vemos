"""Cartelera en España (TMDB now_playing, region ES) -> enlaza con Letterboxd adivinando el slug y comprobando el id de TMDB.
Salida: data/cines.json [{tmdb, uri, title_es, date}]; las pelis se añaden a data/films.json."""
import os, sys, json, re, urllib.request, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import model, scrape
KEY = open(os.path.join(model.BASE, 'data', '.tmdb_key')).read().strip()
OUT = os.path.join(model.BASE, 'data', 'cines.json')

def api(path):
    return json.load(urllib.request.urlopen(f'https://api.themoviedb.org/3/{path}&api_key={KEY}', timeout=20))

def slugify(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s.replace("'", '')).strip('-')

def find(m, by_tmdb):
    if m['id'] in by_tmdb: return by_tmdb[m['id']]
    y = (m.get('release_date') or '')[:4]
    names = [m.get('original_title') or '']
    try:
        en = api(f"movie/{m['id']}?language=en-US").get('title')
        if en: names.append(en)
    except Exception:
        pass
    for n in dict.fromkeys(names):
        s = slugify(n)
        if not s: continue
        for c in [s, f'{s}-{y}', f'{s}-{int(y) - 1}' if y else None, f'{s}-{int(y) + 1}' if y else None]:
            if not c: continue
            url = f'https://letterboxd.com/film/{c}/'
            try:
                u, h = scrape.get(url)
                t = re.search(r'data-tmdb-id="(\d+)"', h)
                if t and int(t.group(1)) == m['id']:
                    return url
            except Exception:
                pass
    return None

if __name__ == '__main__':
    films = model.load_films()
    by_tmdb = {f['tmdb']: u for u, f in films.items() if f.get('tmdb')}
    res = []
    p, pages = 1, 1
    while p <= min(pages, 10):
        d = api(f'movie/now_playing?region=ES&language=es-ES&page={p}')
        pages = d.get('total_pages', 1); res += d['results']; p += 1
    sp = os.path.join(model.BASE, 'data', 'sesiones.json')
    if os.path.exists(sp):
        ya = {m['id'] for m in res}
        for t in json.load(open(sp)):
            if int(t) not in ya:
                try: res.append(api(f'movie/{t}?language=es-ES'))
                except Exception: pass
    with ThreadPoolExecutor(6) as ex:
        uris = list(ex.map(lambda m: find(m, by_tmdb), res))
    out = [{'tmdb': m['id'], 'uri': u, 'title_es': m.get('title'), 'date': m.get('release_date')} for m, u in zip(res, uris) if u]
    films = scrape.ensure([o['uri'] for o in out], cache=films)
    json.dump(out, open(OUT, 'w'), ensure_ascii=False)
    print(len(res), 'en cartelera;', len(out), 'enlazadas con Letterboxd')
