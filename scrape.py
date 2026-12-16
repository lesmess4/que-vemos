"""Scraper de metadatos de Letterboxd con caché en data/films.json."""
import re, json, time, sys, os, html, urllib.request, csv
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, 'data', 'films.json')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}

def load_cache():
    return json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def save_cache(c):
    tmp = CACHE + '.tmp'
    json.dump(c, open(tmp, 'w'), ensure_ascii=False)
    os.replace(tmp, CACHE)

def get(url):
    for i in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30)
            return r.geturl(), r.read().decode('utf-8', 'replace')
        except Exception as e:
            if getattr(e, 'code', None) in (403, 404): raise
            time.sleep(2 * (i + 1))
    raise RuntimeError('fallo ' + url)

def slugs(h, kind):
    return [html.unescape(s) for s in re.findall(r'href="/films/%s/([^/"]+)/' % kind, h)]

def parse(url, h):
    m = re.search(r'<script type="application/ld\+json">\s*(?:/\*.*?\*/)?\s*(\{.*?\})\s*(?:/\*.*?\*/)?\s*</script>', h, re.S)
    d = json.loads(m.group(1)) if m else {}
    slug = re.search(r'/film/([^/]+)/', url).group(1)
    avg = re.search(r'twitter:data2" content="([\d.]+) out of 5"', h)
    rt = re.search(r'(\d+)&nbsp;mins', h)
    tm = re.search(r'data-tmdb-id="(\d+)"', h)
    ag = d.get('aggregateRating') or {}
    year = (d.get('dateCreated') or '')[:4] or None
    ym = re.search(r'href="/films/year/(\d{4})/"', h)
    return {
        'slug': slug, 'name': html.unescape(d.get('name', slug)),
        'year': int(ym.group(1)) if ym else (int(year) if year else None),
        'tmdb': int(tm.group(1)) if tm else None,
        'directors': [p['name'] for p in d.get('director', [])],
        'actors': [p['name'] for p in d.get('actor', [])][:12],
        'genres': slugs(h, 'genre'),
        'themes': slugs(h, 'theme') + slugs(h, 'mini-theme'),
        'countries': slugs(h, 'country'),
        'languages': slugs(h, 'language')[:1],
        'studios': [p['name'] for p in d.get('productionCompany', [])][:5],
        'runtime': int(rt.group(1)) if rt else None,
        'avg': float(avg.group(1)) if avg else ag.get('ratingValue'),
        'n_ratings': ag.get('ratingCount', 0),
        '_ld_genres': d.get('genre', []),
    }

def fetch(uri):
    url, h = get(uri)
    if '/film/' not in url:
        return None
    f = parse(url, h)
    f['genres'] = sorted(set(f['genres']) | {g.lower().replace(' ', '-') for g in f.pop('_ld_genres', [])})
    return f

def ensure(uris, workers=6, cache=None):
    """Descarga los metadatos de los URIs que faltan. Claves: URI (boxd.it o letterboxd.com)."""
    c = cache if cache is not None else load_cache()
    todo = [u for u in dict.fromkeys(uris) if u not in c]
    def job(u):
        try:
            return u, fetch(u)
        except Exception as e:
            print('ERR', u, e, file=sys.stderr); return u, None
    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for u, f in ex.map(job, todo):
            if f: c[u] = f
            done += 1
            if done % 25 == 0:
                save_cache(c); print(f'{done}/{len(todo)}', file=sys.stderr)
    save_cache(c)
    return c

if __name__ == '__main__':
    uris = []
    for p in sys.argv[1:]:
        uris += [r['Letterboxd URI'] for r in csv.DictReader(open(p))]
    ensure(uris)
