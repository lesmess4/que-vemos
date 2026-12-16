"""Sagas (TMDB collections): para cada peli, las partes anteriores. -> data/sagas.json {tmdb: [ids anteriores]}"""
import os, sys, json, urllib.request, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import model
KEY = open(os.path.join(model.BASE, 'data', '.tmdb_key')).read().strip()
OUT = os.path.join(model.BASE, 'data', 'sagas.json')
COLL = os.path.join(model.BASE, 'data', 'collections.json')

def api(path):
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(f'https://api.themoviedb.org/3/{path}?api_key={KEY}', timeout=20))
        except Exception as e:
            if getattr(e, 'code', None) == 404: return {}
            time.sleep(2 * (i + 1))
    return None

def main():
    films = model.load_films()
    ids = sorted({f['tmdb'] for f in films.values() if f.get('tmdb')})
    memb = json.load(open(OUT + '.memb')) if os.path.exists(OUT + '.memb') else {}
    todo = [i for i in ids if str(i) not in memb]
    def job(i):
        d = api(f'movie/{i}')
        if d is None: return i, None
        return i, (d.get('belongs_to_collection') or {}).get('id', 0)
    with ThreadPoolExecutor(8) as ex:
        for i, c in ex.map(job, todo):
            if c is not None: memb[str(i)] = c or 0
    json.dump(memb, open(OUT + '.memb', 'w'))
    colls = json.load(open(COLL)) if os.path.exists(COLL) else {}
    need = sorted({c for c in memb.values() if c and str(c) not in colls})
    with ThreadPoolExecutor(8) as ex:
        for c, d in zip(need, ex.map(lambda c: api(f'collection/{c}'), need)):
            if d: colls[str(c)] = {'name': d.get('name'), 'parts': [(p['id'], p.get('release_date') or '9999', p.get('title')) for p in d.get('parts', [])]}
    json.dump(colls, open(COLL, 'w'), ensure_ascii=False)
    sagas = {}
    for i, c in memb.items():
        if not c or str(c) not in colls: continue
        parts = sorted((p for p in colls[str(c)]['parts'] if p[1] != '9999'), key=lambda p: p[1])
        mine = next((p for p in parts if str(p[0]) == i), None)
        if mine:
            sagas[i] = [[p[0], p[2]] for p in parts if p[1] < mine[1]]
    json.dump(sagas, open(OUT, 'w'), ensure_ascii=False)
    print(len(memb), 'pelis revisadas;', sum(1 for v in sagas.values() if v), 'son secuelas')

if __name__ == '__main__':
    main()
