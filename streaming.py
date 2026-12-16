"""Disponibilidad en España (TMDB / JustWatch) -> data/providers_ES.json  {tmdb_id: {"sub": [...], "alq": bool}}
Clave en data/.tmdb_key. Uso: python3 streaming.py  (recorre las candidatas de recomendaciones y la caché de pelis)"""
import os, sys, json, urllib.request, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import model
KEY = open(os.path.join(model.BASE, 'data', '.tmdb_key')).read().strip()
OUT = os.path.join(model.BASE, 'data', 'providers_ES.json')
ALIAS = {'Amazon Prime Video with Ads': 'Amazon Prime Video', 'Netflix Standard with Ads': 'Netflix', 'Netflix basic with Ads': 'Netflix'}

def get(tid):
    url = f'https://api.themoviedb.org/3/movie/{tid}/watch/providers?api_key={KEY}'
    for i in range(4):
        try:
            d = json.load(urllib.request.urlopen(url, timeout=20)).get('results', {}).get('ES', {})
            sub = sorted({ALIAS.get(p['provider_name'], p['provider_name']) for k in ('flatrate', 'free', 'ads') for p in d.get(k, [])})
            return tid, {'sub': sub, 'alq': bool(d.get('rent') or d.get('buy'))}
        except Exception as e:
            if getattr(e, 'code', None) == 404: return tid, {'sub': [], 'alq': False}
            time.sleep(2 * (i + 1))
    return tid, None

def ensure(ids, refresh=False):
    c = json.load(open(OUT)) if os.path.exists(OUT) and not refresh else {}
    todo = [str(i) for i in dict.fromkeys(ids) if i and str(i) not in c]
    with ThreadPoolExecutor(8) as ex:
        for tid, v in ex.map(get, todo):
            if v is not None: c[tid] = v
    json.dump(c, open(OUT, 'w'), ensure_ascii=False)
    return c

if __name__ == '__main__':
    films = model.load_films()
    c = ensure([f.get('tmdb') for f in films.values()], refresh='--refresh' in sys.argv)
    print(len(c), 'pelis con datos;', sum(1 for v in c.values() if v['sub']), 'en alguna plataforma de suscripción')
