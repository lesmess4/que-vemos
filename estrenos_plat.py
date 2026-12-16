"""Estrenos recientes en las plataformas de la lista (TMDB discover, España, suscripción) -> Letterboxd.
data/estrenos_plat.json {uri: {'tmdb': id, 'rd': fecha de estreno}}. recommend.py los añade a las candidatas
y novedades.py cuenta como llegada los que aparecen por primera vez con estreno de los últimos 60 días. Ir antes de recommend.py."""
import os, sys, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import model, scrape
from cines import api, find
OUT = os.path.join(model.BASE, 'data', 'estrenos_plat.json')
PROV = '8|119|337|2241|149|63|64|35|1773|393|1899|11|541'  # Netflix, Prime, Disney, Movistar, Filmin, Rakuten, SkyShowtime, FlixOlé, HBO Max, MUBI, rtve
if __name__ == '__main__':
    films = model.load_films()
    by_tmdb = {f['tmdb']: u for u, f in films.items() if f.get('tmdb')}
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    known = {v['tmdb'] for v in old.values()}
    desde = (datetime.date.today() - datetime.timedelta(days=365)).isoformat()
    res = []
    for p in range(1, 16):
        d = api(f'discover/movie?watch_region=ES&with_watch_providers={PROV}&with_watch_monetization_types=flatrate'
                f'&primary_release_date.gte={desde}&with_runtime.gte=40&sort_by=popularity.desc&language=es-ES&page={p}')
        res += d['results']
        if p >= d.get('total_pages', 1): break
    res = [m for m in res if m['id'] not in known]
    with ThreadPoolExecutor(6) as ex:
        uris = list(ex.map(lambda m: find(m, by_tmdb), res))
    for m, u in zip(res, uris):
        if u: old[u] = {'tmdb': m['id'], 'rd': m.get('release_date') or ''}
    scrape.ensure(list(old), cache=films)
    json.dump(old, open(OUT, 'w'))
    print(len(res), 'nuevas consultadas;', sum(1 for u in uris if u), 'enlazadas;', len(old), 'en total')
