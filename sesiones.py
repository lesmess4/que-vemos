"""Sesiones de cine cercanas (SensaCine) -> data/sesiones.json {tmdb: {'t': título, 'ss': [[cine, 'AAAA-MM-DDTHH:MM', 'vose'|'cast'|'dob']]}}.
Cines: Van Dyck (destacado), Ocine Tormes y Megarama en Salamanca; Ocine Río Shopping, Yelmo VallSur y Broadway en Valladolid."""
import os, sys, json, re, time, datetime, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import model
KEY = open(os.path.join(model.BASE, 'data', '.tmdb_key')).read().strip()
OUT = os.path.join(model.BASE, 'data', 'sesiones.json')
CINES = {'E0606': 'Salamanca', 'E0299': 'Salamanca', 'E0796': 'Valladolid', 'E0297': 'Valladolid', 'E0333': 'Valladolid', 'E0370': 'Burgos', 'E0279': 'Burgos'}
VER = {'original': 'vose', 'local': 'cast', 'local_st': 'cast', 'local_sme': 'cast', 'dubbed': 'dob'}
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}

def get(url):
    for k in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25))
        except Exception as e:
            if getattr(e, 'code', None) == 404: return None
            time.sleep(2 * (k + 1))
    return None

def dia(c, d):
    out, p, pages = [], 1, 1
    while p <= pages:
        j = get(f'https://www.sensacine.com/_/showtimes/theater-{c}/d-{d}/' + (f'p-{p}/' if p > 1 else ''))
        if not j or j.get('error'): break
        pages = int(j.get('pagination', {}).get('totalPages') or 1); out += j.get('results') or []; p += 1
    return c, out

def nz(t):
    import unicodedata
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', t).split())

def tmdb(m):
    import difflib
    tit, ori = (m.get('title') or '').strip(), (m.get('originalTitle') or '').strip()
    y = (m.get('data') or {}).get('productionYear')
    rel = [r['releaseDate']['date'] for r in (m.get('releases') or []) if (r.get('releaseDate') or {}).get('date')]
    ys = sorted({v for v in [y, int(rel[0][:4]) if rel else None] if v})
    qs = [q for q in dict.fromkeys([ori, tit]) if q]
    best, bs = None, 0
    for q in qs:
        u = f'https://api.themoviedb.org/3/search/movie?api_key={KEY}&language=es-ES&query={urllib.parse.quote(q)}'
        try: r = json.load(urllib.request.urlopen(u, timeout=20)).get('results', [])
        except Exception: r = []
        for x in r[:10]:
            ry = (x.get('release_date') or '')[:4]
            yok = not ys or (ry.isdigit() and min(abs(int(ry) - v) for v in ys) <= 1)
            sim = max(difflib.SequenceMatcher(None, nz(q), nz(c)).ratio() for c in (x.get('title'), x.get('original_title')) for q in qs)
            sc = sim + (0.3 if yok else 0)
            if sim >= 0.85 and yok and sc > bs: best, bs = x['id'], sc
    return best

if __name__ == '__main__':
    hoy = datetime.date.today()
    tareas = [(c, (hoy + datetime.timedelta(days=i)).isoformat()) for c in CINES for i in range(8)]
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda a: dia(*a), tareas))
    pelis = {}
    for c, rs in res:
        for x in rs:
            m = x.get('movie')
            if not m: continue
            k = str(m.get('internalId'))
            e = pelis.setdefault(k, {'m': m, 'ss': set()})
            for kind, lst in (x.get('showtimes') or {}).items():
                for s in lst or []:
                    t = (s.get('startsAt') or '')[:16]
                    if t: e['ss'].add((c, t, VER.get(kind, 'vose' if s.get('diffusionVersion') == 'ORIGINAL' else 'dob')))
    cache = json.load(open(OUT + '.map')) if os.path.exists(OUT + '.map') else {}
    falta = [k for k in pelis if k not in cache]
    with ThreadPoolExecutor(6) as ex:
        for k, t in zip(falta, ex.map(lambda k: tmdb(pelis[k]['m']), falta)): cache[k] = t
    json.dump(cache, open(OUT + '.map', 'w'))
    out = {}
    for k, e in pelis.items():
        t = cache.get(k)
        if not t: continue
        o = out.setdefault(str(t), {'t': e['m'].get('title'), 'ss': []})
        o['ss'] = sorted(set(map(tuple, o['ss'])) | e['ss'])
    json.dump(out, open(OUT, 'w'), ensure_ascii=False)
    nv = sum(1 for o in out.values() if any(s[2] == 'vose' for s in o['ss']))
    print(len(pelis), 'películas en', len(CINES), 'cines;', len(out), 'enlazadas con TMDB;', nv, 'con sesiones en VOSE;', sum(1 for k in pelis if not cache.get(k)), 'sin enlazar:', [pelis[k]['m'].get('title') for k in pelis if not cache.get(k)][:10])
