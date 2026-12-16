"""Construye el conjunto de candidatas: listas de Letterboxd + filmografías de directores afines + watchlists."""
import sys, os, re, json, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, model, scrape

LISTS = {
    'official/list/top-100-spanish-films': 1, 'official/list/top-100-japanese-films': 1, 'official/list/top-100-german-films': 1,  # url base: nº máx. de páginas (100 pelis/página)
    'official/list/letterboxds-top-500-films': 5, 'official/list/top-250-films-with-the-most-fans': 3,
    'official/list/top-250-horror-films': 3, 'official/list/top-250-animated-films': 3,
    'official/list/top-250-science-fiction-films': 3, 'official/list/top-250-documentary-films': 3,
    'official/list/top-250-biographical-films': 3, 
    
    'official/list/top-50-courtroom-drama-films': 1, 'peterstanley/list/1001-movies-you-must-see-before-you-die': 11,
    'browsehorror/list/horror-movies-everyone-should-watch-at-least': 3, 'stautis/list/good-films-90-minutes-or-less': 15,
    'cinemaparadisa/list/comfort-movies': 3,
    # Listas elegidas por Adrián (dic 2026); 15 páginas máx., las vacías se ignoran
    'fcbarcelona/list/movies-everyone-should-watch-at-least-once': 15, 'vampren/list/gothic-winter': 15,
    'phoibee/list/stop-motion': 15, 'millow123/list/the-wild-project-376-w-alejandro-g-calvo': 15,
    'purecinema1/list/south-korea': 15, 'bruce_tetsuya/list/bruces-favorite-films-1': 15,
    'sethsreviews/list/seths-100-must-watch-movies-before-you-die': 15, 'magrosleau/list/psychosexual-dramas-nihilistic-fever-dreams': 15,
    'odynheimer/list/people-say-greatest-movie-ever-then-it-lives': 15, 'adriaanreyesm/list/top-150-sensacine': 15,
    'bailey0/list/therapy-in-movie-form': 15, 'ellefnning/list/for-when-you-want-to-feel-something': 15,
    'cianmulligan/list/all-time-favourites': 15, 'superextrahot/list/filmin-espana': 15,
    'tediously_brief/list/what-is-reality': 15, 'lucidforest/list/cartoons-are-for-children': 15,
    'rauldilla/list/jordi-maquiavello-the-wild-project': 15, 'jetboyd11/list/stop-motion': 15,
    # Listas de Adrián (14-dic, 2.ª tanda)
    'xotiffany/list/korean': 15,
    'official/list/top-250-crime-films': 15,
    'official/list/top-100-film-noir-films': 15,
    'official/list/top-100-live-action-fantasy-films': 15,
    'official/list/top-250-mystery-films': 15,
    'official/list/top-250-romantic-comedy-films': 15,
    'official/list/top-250-war-films': 15,
    'official/list/top-100-western-films': 15,
    'official/list/top-100-sports-films': 15,
    'official/list/top-250-action-films': 15,
    # Cine por país: 1.ª página (hasta 100) de cada top oficial
    'official/list/top-100-french-films': 1,
    'official/list/top-100-italian-films': 1,
    'official/list/top-100-british-films': 1,
    'official/list/top-100-south-korean-films': 1,
    'official/list/top-100-hong-kong-films': 1,
    'official/list/top-100-taiwanese-films': 1,
    'official/list/top-100-indian-films': 1,
    'official/list/top-100-iranian-films': 1,
    'official/list/top-250-mexican-films': 1,
    'official/list/top-100-argentinian-films': 1,
    'official/list/top-250-brazilian-films': 1,
    'official/list/top-100-polish-films': 1,
    'official/list/top-100-swedish-films': 1,
    'official/list/top-100-danish-films': 1,
    'official/list/top-100-czech-films': 1,
    'official/list/top-100-hungarian-films': 1,
    'official/list/top-100-turkish-films': 1,
    'official/list/top-50-thai-films': 1,
    'official/list/top-100-belgian-films': 1,
    'official/list/top-100-dutch-films': 1,
    'official/list/top-100-canadian-films': 1,
    'official/list/top-100-australian-films': 1,
    'official/list/top-100-romanian-films': 1,
    'official/list/top-50-finnish-films': 1,
    'official/list/top-50-chilean-films': 1,
    'official/list/top-50-colombian-films': 1,
    'official/list/top-100-egyptian-films': 1,
    'official/list/top-100-georgian-films': 1,
    'official/list/top-50-serbian-films': 1,
    'official/list/top-50-ukrainian-films': 1,
    'official/list/top-50-austrian-films': 1,
    'official/list/top-50-icelandic-films': 1,
    'official/list/top-50-new-zealand-films': 1,
    'official/list/top-100-filipino-films': 1,
    'official/list/top-100-greek-films': 1,
    'official/list/top-100-norwegian-films': 1,
    'official/list/top-50-catalan-films': 1,
    'official/list/top-100-indonesian-films': 1,
    'official/list/top-50-vietnamese-films': 1,
    'official/list/top-50-moroccan-films': 1,
    'official/list/top-50-peruvian-films': 1,
}
# Cine por país: solo las N primeras de cada top (más en países con más tradición), pedido por Adrián
CAPS = {'official/list/top-50-courtroom-drama-films': 3, 'official/list/top-100-french-films': 30, 'official/list/top-100-italian-films': 30, 'official/list/top-100-british-films': 30, 'official/list/top-100-south-korean-films': 30, 'official/list/top-100-hong-kong-films': 30, 'official/list/top-100-taiwanese-films': 30, 'official/list/top-100-indian-films': 30, 'official/list/top-100-iranian-films': 30, 'official/list/top-250-mexican-films': 30, 'official/list/top-100-argentinian-films': 10, 'official/list/top-250-brazilian-films': 30, 'official/list/top-100-polish-films': 30, 'official/list/top-100-swedish-films': 30, 'official/list/top-100-danish-films': 10, 'official/list/top-100-czech-films': 10, 'official/list/top-100-hungarian-films': 10, 'official/list/top-100-turkish-films': 10, 'official/list/top-50-thai-films': 10, 'official/list/top-100-belgian-films': 10, 'official/list/top-100-dutch-films': 10, 'official/list/top-100-canadian-films': 10, 'official/list/top-100-australian-films': 10, 'official/list/top-100-romanian-films': 10, 'official/list/top-50-finnish-films': 3, 'official/list/top-50-chilean-films': 10, 'official/list/top-50-colombian-films': 3, 'official/list/top-100-egyptian-films': 10, 'official/list/top-100-georgian-films': 10, 'official/list/top-50-serbian-films': 3, 'official/list/top-50-ukrainian-films': 3, 'official/list/top-50-austrian-films': 3, 'official/list/top-50-icelandic-films': 3, 'official/list/top-50-new-zealand-films': 3, 'official/list/top-100-filipino-films': 10, 'official/list/top-100-greek-films': 10, 'official/list/top-100-norwegian-films': 10, 'official/list/top-50-catalan-films': 3, 'official/list/top-100-indonesian-films': 10, 'official/list/top-50-vietnamese-films': 3, 'official/list/top-50-moroccan-films': 3, 'official/list/top-50-peruvian-films': 3}
CACHE = os.path.join(model.BASE, 'data', 'pool.json')

def slugify(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def page_films(url):
    try:
        _, h = scrape.get(url)
    except Exception:
        return []
    return ['https://letterboxd.com/film/%s/' % s for s in dict.fromkeys(re.findall(r'data-target-link="/film/([^/"]+)/"', h))]

def fav_directors(users, films, k=25):
    names = set()
    for u in users:
        r = model.load_ratings(u, films)
        m = model.TasteModel().fit(list(r.film), r.Rating.values)
        top = sorted(((c, v) for (g, v), c in m.coef.items() if g == 'directors' and c > 0), reverse=True)[:k]
        names |= {v for _, v in top}
        for f, x in zip(r.film, r.Rating):
            if x >= 4.5: names |= set(f.get('directors') or [])
    return sorted(names)

def build(users, films):
    urls = [f'https://letterboxd.com/{b}/page/{p}/' for b, n in LISTS.items() for p in range(1, n + 1)]
    dirs = fav_directors(users, films)
    urls += [f'https://letterboxd.com/director/{slugify(d)}/' for d in dirs]
    with ThreadPoolExecutor(6) as ex:
        out = list(ex.map(page_films, urls))
    pool = {}
    for u, fl in zip(urls, out):
        base = re.sub(r'/page/\d+/$', '', u.split('letterboxd.com/')[1])
        if base in CAPS: fl = fl[:CAPS[base]]
        src = 'director' if '/director/' in u else re.sub(r'/page/\d+/$', '', u.split('letterboxd.com/')[1])
        for f in fl: pool.setdefault(f, src)
    # Si Letterboxd bloquea una página (p. ej. 403 desde GitHub Actions), conserva lo que esa fuente aportaba antes
    ok = {}
    for u, fl in zip(urls, out):
        src = 'director' if '/director/' in u else re.sub(r'/page/\d+/$', '', u.split('letterboxd.com/')[1])
        ok[src] = ok.get(src, True) and bool(fl)
    old = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    kept = 0
    for f, s in old.items():
        if f not in pool and not ok.get(s, True): pool[f] = s; kept += 1
    if kept: print('conservadas', kept, 'pelis de páginas fallidas', file=sys.stderr)
    for u in users:
        p = os.path.join(model.USERS, u, 'watchlist.csv')
        if os.path.exists(p):
            for x in pd.read_csv(p)['Letterboxd URI']: pool[x] = 'watchlist ' + u
    json.dump(pool, open(CACHE, 'w'))
    print(len(urls), 'páginas,', len(dirs), 'directores,', len(pool), 'candidatas', file=sys.stderr)
    return pool

if __name__ == '__main__':
    films = model.load_films()
    pool = build(sys.argv[1:] or ['lesmess4'], films)
    scrape.ensure(list(pool), cache=films)
