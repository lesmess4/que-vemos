"""Títulos en español (TMDB es-ES) -> data/titles_es.json {tmdb: título}"""
import os, sys, json, urllib.request, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import model
KEY = open(os.path.join(model.BASE, 'data', '.tmdb_key')).read().strip()
OUT = os.path.join(model.BASE, 'data', 'titles_es.json')

def get(i):
    for k in range(4):
        try:
            d = json.load(urllib.request.urlopen(f'https://api.themoviedb.org/3/movie/{i}?api_key={KEY}&language=es-ES', timeout=20))
            return i, d.get('title') or ''
        except Exception as e:
            if getattr(e, 'code', None) == 404: return i, ''
            time.sleep(2 * (k + 1))
    return i, None

if __name__ == '__main__':
    c = json.load(open(OUT)) if os.path.exists(OUT) else {}
    ids = [str(i) for i in sorted({f['tmdb'] for f in model.load_films().values() if f.get('tmdb')}) if str(i) not in c]
    with ThreadPoolExecutor(8) as ex:
        for i, t in ex.map(get, ids):
            if t is not None: c[i] = t
    json.dump(c, open(OUT, 'w'), ensure_ascii=False)
    print(len(c))
