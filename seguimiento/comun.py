"""Rutas y lectura de datos reales para foto.py y evaluar.py."""
import os, sys, re, hashlib, datetime
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ); sys.path.insert(0, AQUI)
import pandas as pd, model
USUARIOS = ['lesmess4', 'raquelalonso22']
NOMBRES = {'lesmess4': 'Adrián', 'raquelalonso22': 'Raquel'}
DIR = os.path.join(RAIZ, 'data', 'seguimiento')
PEND, HIST, METR, EST = (os.path.join(DIR, f) for f in ('pendientes.csv.gz', 'historial.csv', 'metricas.json', 'estado.json'))

def version():
    return getattr(model, 'MODEL_VERSION', 'sin-version'), hashlib.sha1(open(os.path.join(RAIZ, 'model.py'), 'rb').read()).hexdigest()[:10]

def ahora():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M')

def notas_y_vistas(u, films, clave):
    """({clave: (nota, fecha_vista)}, set de claves vistas) a partir de ratings.csv y watched.csv."""
    d = os.path.join(model.USERS, u)
    notas, vistas = {}, set()
    r = pd.read_csv(os.path.join(d, 'ratings.csv'), dtype=str, keep_default_na=False)
    for uri, n, fecha in zip(r['Letterboxd URI'], r['Rating'], r['Date']):
        f = films.get(uri)
        if not f or not n: continue
        k = clave(f)
        notas[k] = (float(n), fecha if re.fullmatch(r'\d{4}-\d\d-\d\d', fecha or '') else '')
        vistas.add(k)
    p = os.path.join(d, 'watched.csv')
    if os.path.exists(p):
        for uri in pd.read_csv(p, dtype=str)['Letterboxd URI']:
            f = films.get(uri)
            if f: vistas.add(clave(f))
    return notas, vistas
