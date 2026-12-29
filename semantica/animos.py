"""Ánimos («Según el ánimo»): qué películas encajan en cada ánimo de data/animos.json. NO interviene en la nota prevista:
el ánimo decide qué entra y la web ordena con 50 % encaje y 50 % nota prevista (percentiles en la lista completa, sin filtros).
  python3 -I semantica/animos.py          (tras enrich_web.py; necesita web/recs.json)
  python3 -I semantica/animos.py activo   -> 0 si la función está activada en data/funciones.json
Escribe web/animos.json {v: 2, u: [slugs], g: [[grupo, [[id, texto, [índices en u]], …]], …]}
(los índices van de MÁS a MENOS encaje: de esa posición saca la web el percentil de encaje) y web/funciones.json {"animos": true|false},
que es lo que mira la web para enseñar la pestaña. Con "animos": false en data/funciones.json (o si algo falla) no hay pestaña.
Puntuación de una película en un ánimo = parecido semántico (harrier: consultas del ánimo frente a sinopsis + keywords, en
desviaciones típicas y descontando lo que se parece a TODOS los ánimos) + 1 por temática de Letterboxd que cuadra (máx. 2)
− 1,5 si tiene alguna contraria. Con "suma_contrarias" resta 1,5 por CADA contraria (máx. 3) y "resta_generos" quita puntos por
género sin prohibirlo (ambos solo en «ligera»: variante S2 de investigacion/animos). Los géneros son requisito. Entran las n mejores con puntuación > 1,5.
Los vectores de las consultas se guardan en data/vectores/harrierC/consultas.json: harrier solo se descarga si cambian."""
import os, sys, json, hashlib
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import vectores, harrier
N, MINIMO, P_TEMA, MAX_TEMAS, P_CONTRA, MAX_CONTRA = 150, 1.5, 1.0, 2, 1.5, 3.0
WEB = os.path.join(BASE, 'web')

def activo():
    try:
        with open(os.path.join(BASE, 'data', 'funciones.json')) as f: return bool(json.load(f).get('animos'))
    except Exception: return False

def leer():
    with open(os.path.join(BASE, 'data', 'animos.json')) as f: return json.load(f)['grupos']

def consultas(animos):
    """Vector medio de las consultas de cada ánimo (con caché por texto)."""
    clave = lambda c: hashlib.sha1((harrier.ID + '\n' + harrier.CONSULTA + c).encode()).hexdigest()[:16]
    cache = vectores._leer('consultas.json', {}); todas = [c for a in animos for c in a['consultas']]
    faltan = sorted({c for c in todas if clave(c) not in cache})
    if faltan:
        for c, v in zip(faltan, harrier.Codificador().codificar(faltan, harrier.CONSULTA)): cache[clave(c)] = [round(float(x), 5) for x in v]
    vivas = {clave(c) for c in todas}
    if faltan or set(cache) - vivas: vectores._escribir('consultas.json', {k: v for k, v in cache.items() if k in vivas})
    Q = np.asarray([np.mean([cache[clave(c)] for c in a['consultas']], 0) for a in animos], np.float32)
    return Q, len(faltan)

def puntuar(animos, Q, X, generos, temas):
    """Matriz películas × ánimos; −inf donde no cumple los géneros."""
    S = X @ Q.T
    S = (S - S.mean(0)) / S.std(0); S -= S.mean(1, keepdims=True); S /= S.std(0)
    for j, a in enumerate(animos):
        si, todos, no = set(a.get('generos', [])), set(a.get('todos', [])), set(a.get('sin', []))
        mas, menos = set(a.get('temas', [])), set(a.get('sin_temas', []))
        contra = (lambda n: min(P_CONTRA * n, MAX_CONTRA)) if a.get('suma_contrarias') else (lambda n: P_CONTRA * bool(n))
        S[:, j] += [P_TEMA * min(len(t & mas), MAX_TEMAS) - contra(len(t & menos)) for t in temas]
        for g0, r in a.get('resta_generos', {}).items(): S[:, j] -= [r * (g0 in g) for g in generos]
        S[[i for i, g in enumerate(generos) if (si and not g & si) or not todos <= g or g & no], j] = -np.inf
    return S

def elegir(a, y, slugs):
    fuera = set(a.get('fuera', [])); n = a.get('n', N)
    return [int(i) for i in np.argsort(-y, kind='stable') if y[i] > MINIMO and slugs[i] not in fuera][:n]

def construir():
    grupos = leer(); animos = [a for g in grupos for a in g['animos']]
    ids = [a['id'] for a in animos]
    if len(ids) != len(set(ids)): raise ValueError('ids de ánimo repetidos')
    vectores.usar('harrier'); v = vectores.cargar()
    if v is None: raise RuntimeError('sin vectores harrier')
    pos, X = v
    with open(os.path.join(BASE, 'data', 'films.json')) as f: films = {x['slug']: x for x in json.load(f).values()}
    with open(os.path.join(WEB, 'recs.json')) as f: recs = json.load(f)
    R = [r['u'] for r in recs if not r.get('cc') and films.get(r['u'], {}).get('tmdb') in pos]
    Q, nuevas = consultas(animos)
    F = [films[u] for u in R]
    S = puntuar(animos, Q, X[[pos[f['tmdb']] for f in F]], [set(f.get('genres') or []) for f in F], [set(f.get('themes') or []) for f in F])
    sel = {a['id']: elegir(a, S[:, j], R) for j, a in enumerate(animos)}
    usados = sorted({i for s in sel.values() for i in s}); ix = {i: k for k, i in enumerate(usados)}
    sal = {'v': 2, 'u': [R[i] for i in usados], 'g': [[g['grupo'], [[a['id'], a['texto'], [ix[i] for i in sel[a['id']]]] for a in g['animos']]] for g in grupos]}
    print(f'ánimos: {len(animos)}, consultas nuevas {nuevas}, candidatas con vector {len(R)} de {len(recs)}, películas distintas {len(usados)}, '
          f'por ánimo {min(map(len, sel.values()))}–{max(map(len, sel.values()))}')
    return sal

def _guardar(nombre, obj):
    p = os.path.join(WEB, nombre)
    with open(p + '.tmp', 'w') as f: json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)

if __name__ == '__main__':
    if sys.argv[1:] == ['activo']: sys.exit(0 if activo() else 1)
    p = os.path.join(WEB, 'animos.json')
    if os.path.exists(p): os.remove(p)
    _guardar('funciones.json', {'animos': False})
    if not activo(): print('ánimos: desactivados'); sys.exit(0)
    _guardar('animos.json', construir()); _guardar('funciones.json', {'animos': True})
