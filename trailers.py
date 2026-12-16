"""Tráileres de YouTube según TMDB -> data/trailers.json {tmdb: clave YouTube o ''}. Prefiere español. Incremental; --refresh-empty reintenta los vacíos."""
import os, sys, json, urllib.request, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import model
KEY = open(os.path.join(model.BASE, 'data', '.tmdb_key')).read().strip()
OUT = os.path.join(model.BASE, 'data', 'trailers.json')
RANK = {'Trailer': 0, 'Teaser': 1, 'Clip': 3, 'Featurette': 4}

def best(vs):
    vs = [v for v in vs if v.get('site') == 'YouTube' and v.get('key') and v.get('type') in ('Trailer', 'Teaser')]
    vs.sort(key=lambda v: (RANK.get(v['type'], 9), not v.get('official'), -(v.get('size') or 0)))
    return vs[0]['key'] if vs else ''

def get(i):
    for k in range(4):
        try:
            u = f'https://api.themoviedb.org/3/movie/{i}/videos?api_key={KEY}'
            es = best(json.load(urllib.request.urlopen(u + '&language=es-ES', timeout=20)).get('results', []))
            if es: return i, es
            return i, best(json.load(urllib.request.urlopen(u + '&language=en-US', timeout=20)).get('results', []))
        except Exception as e:
            if getattr(e, 'code', None) == 404: return i, ''
            time.sleep(2 * (k + 1))
    return i, None

if __name__ == '__main__':
    c = json.load(open(OUT)) if os.path.exists(OUT) else {}
    redo = '--refresh-empty' in sys.argv
    ids = [str(i) for i in sorted({f['tmdb'] for f in model.load_films().values() if f.get('tmdb')}) if str(i) not in c or (redo and not c[str(i)])]
    print('pendientes', len(ids), flush=True)
    with ThreadPoolExecutor(10) as ex:
        for n, (i, t) in enumerate(ex.map(get, ids)):
            if t is not None: c[i] = t
            if n % 2000 == 1999: json.dump(c, open(OUT, 'w')); print(n + 1, flush=True)
    json.dump(c, open(OUT, 'w'))
    print(len(c), sum(1 for v in c.values() if v), 'con tráiler')
