"""«Os recuerda a»: qué películas que os gustaron se parecen a una candidata. NO interviene en la nota prevista.
Modo según data/funciones.json → "recuerda":
  "knn" (o si falta el archivo): exactamente lo de siempre, TasteModel.because (vecinos del KNN de la predicción).
  "rrf": RRF(tradicional, e5·C·centrado), k=60, pesos iguales (Fase 5, aprobado por Adrián el 18-dic), con:
    - «os gustó» (solo aquí): nota ≥ 3,5 y (residuo > 0,2 o nota ≥ 4,5). Entrenamiento y predicciones no cambian.
    - vecindario: las 20 primeras por RRF entre todas tus puntuadas (como K_NN = 20); no se rellena: de 0 a k citas.
    - evidencia mínima por cita: similitud tradicional > 0,12 o coseno e5 ≥ 0,20 (p99 de pares aleatorios del catálogo).
      El rango semántico solo cuenta si coseno ≥ 0,131 (abstención: p95).
    - mismo director: si entre los 3 primeros vecinos tradicionales hay una que os gustó del mismo director con
      similitud tradicional > 0,12, va la primera.
    - reglas "intermedia" (ACTIVA, elegida por Adrián el 18-dic): como v1, pero una cita sin apoyo tradicional
      (similitud ≤ 0,12) necesita coseno ≥ 0,227 (p99,5) en vez de 0,20. Sin la condición de director/actor de v2.
    - reglas "v2" (propuesta, no activa), «evidencia de los dos sistemas o una fuerte»:
      una cita sin apoyo semántico (coseno < 0,131) necesita compartir director o actor (las temáticas/géneros genéricos
      no bastan); una cita sin apoyo tradicional (similitud ≤ 0,12) necesita coseno ≥ 0,227 (p99,5 de pares aleatorios).
  Fallos: sin vectores (o error) → modo "knn" para todo; sin vector de una película → esa película usa solo el rango
  tradicional con las mismas reglas; una puntuada sin vector solo aporta su rango tradicional."""
import os, sys, json
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.join(AQUI, 'semantica'))
import model
FUNCIONES = os.path.join(model.BASE, 'data', 'funciones.json')
K_RRF, VENTANA, TAU_ABST, TAU_CITA, S_MIN = 60, 20, 0.131, 0.20, 0.12
TAU_SOLO_SEM_V2 = 0.227
_cache = {}

def config():
    try:
        with open(FUNCIONES) as f: c = json.load(f)
    except Exception: c = {}
    return {'recuerda': c.get('recuerda', 'knn'), 'recuerda_reglas': c.get('recuerda_reglas', 'v1')}

def _vectores():
    if 'v' not in _cache:
        import vectores
        _cache['v'] = vectores.cargar()
    return _cache['v']

def gusta(m):
    return (m.y >= 3.5) & ((m.res > 0.2) | (m.y >= 4.5))

def _rangos(M):
    o = np.argsort(-M, axis=1, kind='stable'); r = np.empty_like(o)
    np.put_along_axis(r, o, np.broadcast_to(np.arange(1, M.shape[1] + 1), M.shape), 1)
    return r

def parecidas(m, films, k, S, idx, detalle=False):
    c = config()
    if c['recuerda'] != 'rrf': return m.because(films, k, S, idx)
    try:
        V = _vectores()
        if V is None: raise RuntimeError('sin vectores')
        return _rrf(m, films, k, S, idx, V, c['recuerda_reglas'], detalle)
    except Exception as e:
        print(f'aviso: «Os recuerda a» vuelve al KNN tradicional ({type(e).__name__}: {e})', file=sys.stderr)
        return m.because(films, k, S, idx)

def _rrf(m, films, k, S, idx, V, reglas, detalle):
    pos, X = V; tr = m.train
    tp = np.array([pos.get(f.get('tmdb'), -1) for f in tr]); cp = np.array([pos.get(f.get('tmdb'), -1) for f in films])
    C = np.full(S.shape, -1.0, np.float32)
    okc, okt = cp >= 0, tp >= 0
    if okc.any() and okt.any(): C[np.ix_(okc, okt)] = X[cp[okc]] @ X[tp[okt]].T
    slug_t = {f.get('slug'): j for j, f in enumerate(tr)}
    for i, f in enumerate(films):                       # no compararse consigo misma (como _nn)
        j = slug_t.get(f.get('slug'))
        if j is not None: C[i, j] = -1.0
    Csem = np.where(C >= TAU_ABST, C, -np.inf)
    rr = 1.0 / (K_RRF + _rangos(S)) + np.where(np.isfinite(Csem), 1.0 / (K_RRF + _rangos(np.where(np.isfinite(Csem), Csem, -9.0))), 0.0)
    g = gusta(m); dirs = [set(f.get('directors') or []) for f in tr]; acts = [set((f.get('actors') or [])[:6]) for f in tr]
    sinc = m.cfg.get('sin_conciertos')
    out = []
    for i, f in enumerate(films):
        if sinc and model.es_concierto(f): out.append([]); continue
        vent = np.argsort(-rr[i], kind='stable')[:VENTANA]
        di, ai = set(f.get('directors') or []), set((f.get('actors') or [])[:6])
        def vale(j):
            if not g[j]: return False
            if not (S[i, j] > S_MIN or C[i, j] >= (TAU_SOLO_SEM_V2 if reglas == 'intermedia' else TAU_CITA)): return False
            if reglas == 'v2':
                if C[i, j] < TAU_ABST and not (di & dirs[j] or ai & acts[j]): return False
                if S[i, j] <= S_MIN and C[i, j] < TAU_SOLO_SEM_V2: return False
            return True
        js = [int(j) for j in vent if vale(j)]
        dj = [int(j) for j in idx[i][:3] if g[j] and S[i, j] > S_MIN and di & dirs[j]]
        js = (dj[:1] + [j for j in js if j not in dj[:1]])[:k]
        if detalle: out.append([(j, float(S[i, j]), float(C[i, j]), float(rr[i, j])) for j in js])
        else: out.append([f"{tr[j]['name']} ({m.y[j]:g})" for j in js])
    return out
