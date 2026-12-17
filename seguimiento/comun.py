"""Rutas y lectura de datos reales para foto.py y evaluar.py."""
import os, sys, re, glob, hashlib, datetime, json
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ); sys.path.insert(0, AQUI)
import pandas as pd, model
import nucleo as N
USUARIOS = ['lesmess4', 'raquelalonso22']
NOMBRES = {'lesmess4': 'Adrián', 'raquelalonso22': 'Raquel'}
DIR = os.path.join(RAIZ, 'data', 'seguimiento')
FOTOS = os.path.join(DIR, 'fotos')
RET, HIST, METR, EST = (os.path.join(DIR, f) for f in ('retenidas.csv.gz', 'historial.csv', 'metricas.json', 'estado.json'))

def hash_version(v):
    """Huella de una versión: código de model.py + definición de la versión."""
    h = hashlib.sha1(open(os.path.join(RAIZ, 'model.py'), 'rb').read())
    h.update(json.dumps({v: model.VERSIONES[v]}, sort_keys=True).encode())
    return h.hexdigest()[:10]

def version(u):
    """(versión activa del usuario, huella)."""
    v = model.version_activa(u)
    return v, hash_version(v)

def ahora():
    """Momento actual en UTC, 'AAAA-MM-DDTHH:MM'."""
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M')

def leer_fotos():
    fs = sorted(glob.glob(os.path.join(FOTOS, '*.csv.gz')))
    return N.unir([N.leer(f, N.FOTO_COLS) for f in fs], N.FOTO_COLS)

def contexto(est):
    """inicio del sistema, foto más antigua conservada y si alguna se borró (para distinguir predicciones caducadas)."""
    cat = est.get('fotos', [])
    vivas = [c for c in cat if not c.get('borrada')]
    return dict(inicio_sistema=min((N.dia_local(c['fecha']) for c in cat), default=''),
                inicio_ventana=min((N.dia_local(c['fecha']) for c in vivas), default=''),
                hay_caducadas=any(c.get('borrada') for c in cat))

def _fecha(x):
    return x if isinstance(x, str) and re.fullmatch(r'\d{4}-\d\d-\d\d', x) else ''

def notas_y_vistas(u, films):
    """({clave: (nota, fecha_vista fiable o '', revisionado)}, set de claves vistas) desde ratings.csv y watched.csv.
    La fecha de un revisionado no se usa como fecha de visionado."""
    d = os.path.join(model.USERS, u)
    rd = lambda fn: pd.read_csv(os.path.join(d, fn), dtype=str, keep_default_na=False) if os.path.exists(os.path.join(d, fn)) else pd.DataFrame(columns=['Letterboxd URI'])
    R, W = rd('ratings.csv'), rd('watched.csv')
    for df in (R, W):
        for c in ('Date', 'Rewatch'):
            if c not in df: df[c] = ''
    vista, rew, vistas = {}, set(), set()
    for uri, fecha, rw in zip(W['Letterboxd URI'], W['Date'], W['Rewatch']):
        f = films.get(uri)
        if not f: continue
        k = N.clave(f); vistas.add(k)
        if rw == 'Yes': rew.add(k)
        elif _fecha(fecha): vista.setdefault(k, fecha)
    notas = {}
    for uri, n, fecha, rw in zip(R['Letterboxd URI'], R['Rating'], R['Date'], R['Rewatch']):
        f = films.get(uri)
        if not f or not n: continue
        k = N.clave(f); vistas.add(k)
        if rw == 'Yes': rew.add(k)
        fv = '' if k in rew else (_fecha(fecha) if rw != 'Yes' else '') or vista.get(k, '')
        notas[k] = (float(n), fv, k in rew)
    return notas, vistas
