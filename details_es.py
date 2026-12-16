"""Fotograma (backdrop) y sinopsis en español de TMDB -> data/details_es.json {tmdb: [backdrop_path, sinopsis]}. Incremental."""
import os, sys, json, urllib.request, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import model
KEY = open(os.path.join(model.BASE, 'data', '.tmdb_key')).read().strip()
OUT = os.path.join(model.BASE, 'data', 'details_es.json')

def j(u):
    return json.load(urllib.request.urlopen(u, timeout=20))

def get(i):
    for k in range(4):
        try:
            d = j(f'https://api.themoviedb.org/3/movie/{i}?api_key={KEY}&language=es-ES')
            ov = d.get('overview') or ''
            if not ov:
                ov = j(f'https://api.themoviedb.org/3/movie/{i}?api_key={KEY}').get('overview') or ''
            return i, [d.get('backdrop_path') or '', ov[:1500]]
        except Exception as e:
            if getattr(e, 'code', None) == 404: return i, ['', '']
            time.sleep(2 * (k + 1))
    return i, None

if __name__ == '__main__':
    c = json.load(open(OUT)) if os.path.exists(OUT) else {}
    ids = [str(i) for i in sorted({f['tmdb'] for f in model.load_films().values() if f.get('tmdb')}) if str(i) not in c or len(c[str(i)][1]) == 420]
    print('pendientes', len(ids), flush=True)
    with ThreadPoolExecutor(10) as ex:
        for n, (i, t) in enumerate(ex.map(get, ids)):
            if t is not None: c[i] = t
            if n % 1000 == 999:
                json.dump(c, open(OUT, 'w'), ensure_ascii=False); print(n + 1, flush=True)
    json.dump(c, open(OUT, 'w'), ensure_ascii=False)
    print(len(c))
