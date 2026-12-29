"""Vectores (receta C) del catálogo, incrementales: e5 para «Os recuerda a» y, con --modelo harrier, los de los ánimos. Solo se publican VECTORES y hashes, nunca textos de TMDB.
  python3 -I semantica/vectores.py actualizar [--modelo e5|harrier] [--semanal] [--reconstruir]
    - nuevas: películas de data/films.json sin vector → descarga texto, codifica.
    - --semanal: además revisa 1/4 del catálogo (tmdb % 4 == semana ISO % 4): si el texto de la receta cambió (hash), recodifica.
      Así cada película se revisa cada ~4 semanas.
    - --reconstruir: vuelve a descargar y codificar todo y recalcula la media del centrado (la única vez que cambia).
  Guardado en data/vectores/e5C/ (o harrierC/): indice.json {tmdb: [bloque, fila, hash]}, bloques bNNNN.npy (float16, solo se añaden;
  una película recodificada apunta a su fila nueva) y meta.json (configuración, media fija del centrado).
  cargar() -> (posición por tmdb, matriz centrada y normalizada) o None si algo falla: quien la use sigue sin semántica."""
import os, sys, json, time, hashlib, datetime, concurrent.futures as cf
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
DIR = os.path.join(BASE, 'data', 'vectores', 'e5C')      # la cambia usar('harrier')
MODELO = 'e5'
NBARRIDO = 4

def usar(modelo):
    """Elige el juego de vectores de este proceso: 'e5' (por defecto) o 'harrier'."""
    global DIR, MODELO
    if modelo not in ('e5', 'harrier'): raise ValueError(f'modelo desconocido: {modelo}')
    MODELO, DIR = modelo, os.path.join(BASE, 'data', 'vectores', modelo + 'C')

def _cod():
    import importlib
    return importlib.import_module(MODELO)

def _leer(nombre, defecto):
    p = os.path.join(DIR, nombre)
    if not os.path.exists(p): return defecto
    with open(p) as f: return json.load(f)

def _escribir(nombre, obj):
    p = os.path.join(DIR, nombre); os.makedirs(DIR, exist_ok=True)
    with open(p + '.tmp', 'w') as f: json.dump(obj, f, separators=(',', ':'))
    os.replace(p + '.tmp', p)

def cargar():
    """(pos, X): X[pos[tmdb]] es el vector centrado (media fija de meta.json) y normalizado. None si no hay o falla."""
    try:
        e5 = _cod()
        meta, ind = _leer('meta.json', None), _leer('indice.json', None)
        if not meta or not ind or meta.get('id') != e5.ID: return None
        bl = {}; pos, filas = {}, []
        for t, (b, r, _) in ind.items():
            if r < 0: continue
            if b not in bl: bl[b] = np.load(os.path.join(DIR, f'b{b:04d}.npy'))
            pos[int(t)] = len(filas); filas.append(bl[b][r])
        X = np.asarray(filas, np.float32) - np.asarray(meta['media'], np.float32)
        X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
        return pos, X
    except Exception as e:
        print(f'aviso: vectores no disponibles ({type(e).__name__}: {e})', file=sys.stderr); return None

def actualizar(semanal=False, reconstruir=False):
    import textos
    e5 = _cod()
    t0 = time.time()
    films = json.load(open(os.path.join(BASE, 'data', 'films.json')))
    ids = sorted({int(f['tmdb']) for f in films.values() if f.get('tmdb')})
    meta, ind = _leer('meta.json', {}), _leer('indice.json', {})
    if meta.get('id') and meta['id'] != e5.ID:
        print(f'configuración distinta ({meta["id"]} → {e5.ID}): reconstrucción completa'); reconstruir = True
    if reconstruir: ind = {}
    sem = datetime.date.today().isocalendar()[1] % NBARRIDO
    revisar = [i for i in ids if str(i) not in ind or (semanal and i % NBARRIDO == sem)]
    key = open(os.environ.get('TMDB_KEY_FILE') or os.path.join(BASE, 'data', '.tmdb_key')).read().strip()   # en Actions la escribe actualizar.sh
    textos_nuevos, fallos = {}, 0
    def una(i):
        try: return i, textos.descargar(i, key)
        except Exception: return i, 'fallo'
    with cf.ThreadPoolExecutor(8) as ex:
        for i, d in ex.map(una, revisar):
            if d == 'fallo': fallos += 1; continue                       # se conserva el vector anterior, si lo hay
            txt = textos.receta_c(d) if d else ''
            h = hashlib.sha1((e5.ID + '\n' + txt).encode()).hexdigest()[:16]
            if ind.get(str(i), [None, None, None])[2] != h: textos_nuevos[i] = (txt, h)
    vacios = [i for i, (t, _) in textos_nuevos.items() if not t]
    for i in vacios: ind[str(i)] = [-1, -1, textos_nuevos.pop(i)[1]]
    n_cod = len(textos_nuevos)
    if textos_nuevos:
        cod = e5.Codificador(); orden = sorted(textos_nuevos)
        V = cod.codificar([textos_nuevos[i][0] for i in orden])
        existentes = [int(f[1:5]) for f in os.listdir(DIR) if f.startswith('b') and f.endswith('.npy')] if os.path.isdir(DIR) and not reconstruir else []
        b = max(existentes) + 1 if existentes else 0
        os.makedirs(DIR, exist_ok=True)
        if reconstruir:
            for f in os.listdir(DIR):
                if f.startswith('b') and f.endswith('.npy'): os.remove(os.path.join(DIR, f))
        np.save(os.path.join(DIR, f'b{b:04d}.npy'), V.astype(np.float16))
        for r, i in enumerate(orden): ind[str(i)] = [b, r, textos_nuevos[i][1]]
    if reconstruir or 'media' not in meta:
        _escribir('indice.json', ind)                                   # la media se calcula con TODO lo guardado
        pos, X = _crudos(ind)
        meta = {'id': e5.ID, 'media': [round(float(x), 6) for x in X.mean(0)], 'n_media': int(len(X)),
                'fecha_media': datetime.date.today().isoformat()}
    _escribir('indice.json', ind); _escribir('meta.json', meta)
    print(f'vectores {MODELO}C: revisadas {len(revisar)}, codificadas {n_cod}, sin texto {len(vacios)}, fallos de descarga {fallos}, '
          f'total con vector {sum(1 for v in ind.values() if v[1] >= 0)}, {time.time() - t0:.0f} s, RAM pico '
          f'{__import__("resource").getrusage(__import__("resource").RUSAGE_SELF).ru_maxrss // 1024} MB')

def _crudos(ind):
    bl, filas = {}, []
    for t, (b, r, _) in ind.items():
        if r < 0: continue
        if b not in bl: bl[b] = np.load(os.path.join(DIR, f'b{b:04d}.npy'))
        filas.append(bl[b][r])
    return None, np.asarray(filas, np.float32)

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] != 'actualizar': sys.exit(__doc__)
    if '--modelo' in sys.argv: usar(sys.argv[sys.argv.index('--modelo') + 1])
    actualizar(semanal='--semanal' in sys.argv, reconstruir='--reconstruir' in sys.argv)
