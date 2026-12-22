"""Pósters: rutas TMDB (es-ES si hay) -> descarga w92 -> mosaicos de 25 (5x5) en web/p/<n>.jpg.
data/posters.json {tmdb: [sprite, celda]}. Orden: por popularidad para que la mayoría de vistas carguen pocos mosaicos."""
import os, sys, json, urllib.request, time, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import model
KEY = open(os.path.join(model.BASE, 'data', '.tmdb_key')).read().strip()
PATHS = os.path.join(model.BASE, 'data', 'poster_paths.json')
IMG = '/tmp/posters_w92'
OUT = os.path.join(model.BASE, 'web', 'p')
MAP = os.path.join(model.BASE, 'data', 'posters.json')
W, H, N = 92, 138, 5

def imagenes(i, filtro=''):
    return json.load(urllib.request.urlopen(f'https://api.themoviedb.org/3/movie/{i}/images?api_key={KEY}{filtro}', timeout=20)).get('posters', [])

mejor = lambda ps: max(ps, key=lambda p: (p.get('vote_average', 0), p.get('vote_count', 0)))['file_path']

def api(i):
    for k in range(4):
        try:
            ps = imagenes(i, '&include_image_language=es,null,en')
            for lang in ('es', None, 'en'):
                c = [p for p in ps if p.get('iso_639_1') == lang]
                if c: return i, mejor(c)
            # Sin cartel en español, inglés o sin texto: vale el de cualquier otro idioma (cine indio, francés...)
            ps = imagenes(i)
            return i, mejor(ps) if ps else ''
        except Exception as e:
            if getattr(e, 'code', None) == 404: return i, ''
            time.sleep(2 * (k + 1))
    return i, None

def dl(item):
    i, path = item
    f = os.path.join(IMG, f'{i}.jpg')
    if os.path.exists(f) or not path: return
    for k in range(3):
        try:
            open(f, 'wb').write(urllib.request.urlopen(f'https://image.tmdb.org/t/p/w92{path}', timeout=20).read()); return
        except Exception:
            time.sleep(2)

if __name__ == '__main__':
    films = model.load_films()
    ids = {}
    for f in films.values():
        if f.get('tmdb'): ids[str(f['tmdb'])] = max(ids.get(str(f['tmdb']), 0), f.get('n_ratings') or 0)
    paths = json.load(open(PATHS)) if os.path.exists(PATHS) else {}
    todo = [i for i in ids if not paths.get(i)]   # también las que no tenían cartel: puede haberse añadido después
    with ThreadPoolExecutor(8) as ex:
        for i, p in ex.map(api, todo):
            if p is not None: paths[i] = p
    json.dump(paths, open(PATHS, 'w'))
    os.makedirs(IMG, exist_ok=True)
    mp0 = json.load(open(MAP)) if os.path.exists(MAP) else {}
    full = '--rebuild' in sys.argv or '--resheet' in sys.argv
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(dl, [(i, paths.get(i)) for i in ids if full or i not in mp0]))
    have = sorted((i for i in ids if os.path.exists(os.path.join(IMG, f'{i}.jpg'))), key=lambda i: -ids[i])
    os.makedirs(OUT, exist_ok=True)
    # Estable: los pósters ya colocados no se mueven; los nuevos van a mosaicos nuevos al final
    # (así solo hay que subir los mosaicos nuevos). --rebuild reordena todo por popularidad.
    mp = {} if '--rebuild' in sys.argv else (json.load(open(MAP)) if os.path.exists(MAP) else {})
    if not mp:
        for old in os.listdir(OUT): os.remove(os.path.join(OUT, old))
    if '--resheet' in sys.argv:  # rehace todos los mosaicos existentes con la resolución actual, sin mover nada
        by = {}
        for i, (sp, c) in mp.items(): by.setdefault(sp, []).append((c, i))
        for sp, cs in by.items():
            sheet = Image.new('RGB', (W * N, H * N), (30, 20, 22))
            for c, i in cs:
                try: sheet.paste(Image.open(os.path.join(IMG, f'{i}.jpg')).convert('RGB').resize((W, H), Image.LANCZOS), ((c % N) * W, (c // N) * H))
                except Exception: pass
            sheet.save(os.path.join(OUT, f'{sp}.jpg'), quality=70, optimize=True, progressive=True)
        print('rehechos', len(by), 'mosaicos')
    new = [i for i in have if i not in mp]
    start = (max((v[0] for v in mp.values()), default=-1) + 1)
    changed = []
    for k, s0 in enumerate(range(0, len(new), N * N)):
        sheet = Image.new('RGB', (W * N, H * N), (30, 20, 22))
        for c, i in enumerate(new[s0:s0 + N * N]):
            try:
                im = Image.open(os.path.join(IMG, f'{i}.jpg')).convert('RGB').resize((W, H), Image.LANCZOS)
            except Exception:
                continue
            sheet.paste(im, ((c % N) * W, (c // N) * H)); mp[i] = [start + k, c]
        sheet.save(os.path.join(OUT, f'{start + k}.jpg'), quality=70, optimize=True, progressive=True); changed.append(start + k)
    json.dump(mp, open(MAP, 'w'))
    json.dump(changed, open(os.path.join(model.BASE, 'data', 'posters_new.json'), 'w'))
    print(len(mp), 'pósters;', len(new), 'nuevos en mosaicos', changed)
