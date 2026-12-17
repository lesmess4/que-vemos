"""Comprueba una publicación simulada (prueba de integración). Uso:
  python3 -I comprobar_publicacion.py <motor> <web publicada> [<motor de referencia «antes»>]
<motor>: copia de la rama motor tras refresh_cines.sh / refresh.sh; <web>: copia de main tras sincronizar site/.
Verifica que TODO lo publicado (recomendaciones, buscador, cartelera) y la última foto de seguimiento usan la versión
activa de cada usuario y la misma fecha de referencia registrada, recalculando cada predicción desde cero.
Con <antes>: Adrián idéntico, Raquel = antes + δ, sombra = antes, estructura de archivos igual, historial intacto."""
import os, sys, json, glob, gzip, hashlib
M, W = sys.argv[1], sys.argv[2]; ANTES = sys.argv[3] if len(sys.argv) > 3 else None
sys.path.insert(0, M); sys.path.insert(0, os.path.join(M, 'seguimiento'))
import numpy as np, pandas as pd
import model, nucleo as N
A, B = 'lesmess4', 'raquelalonso22'
fallos, notas = [], []
def ok(c, msg):
    (notas if c else fallos).append(('✓ ' if c else '✗ ') + msg)

# 1) firma publicada = firma actual; fecha de referencia común
pub = json.load(open(os.path.join(M, 'data', 'modelos_publicados.json')))
sys.argv = ['x']; import firma_modelos as FM
ok({k: pub.get(k) for k in FM.firma()} == FM.firma(), f'firma en motor = actual ({pub["activo"]}, sombra {pub["sombra"]})')
pw = json.load(open(os.path.join(W, 'p', 'modelos_publicados.json')))
ok(pw == pub, f'firma en la web publicada = firma en motor (fecha de referencia {pw.get("fecha_referencia")})')
T = pd.Timestamp(pub['fecha_referencia'])
films = model.load_films(); bys = {f['slug']: f for f in films.values()}
Mod = {u: model.ajustar_usuario(u, films, t_ref=T) for u in (A, B)}
ok(all(Mod[u].version == pub['activo'][u] for u in (A, B)), f'versiones activas {[(u, Mod[u].version) for u in (A, B)]}, t_ref {T.date()}')

def pred(u, slugs):
    fl = [bys[s] for s in slugs]; return Mod[u].predict(fl)
L = {r['u']: r for r in json.load(open(os.path.join(W, 'lookup.json')))}
Rc = {r['u']: r for r in json.load(open(os.path.join(W, 'recs.json')))}
Ci = {r['u']: r for r in json.load(open(os.path.join(W, 'cines.json')))}

# 2) cada archivo = recálculo desde cero con la versión activa y la fecha registrada (redondeo a 2 decimales)
for nom, D in (('lookup', L), ('recs', Rc), ('cines', Ci)):
    sl = [s for s in D if s in bys]
    for u, k in ((A, 'a'), (B, 'b')):
        p = np.round(pred(u, sl), 2); x = np.array([D[s][k] for s in sl], float)
        d = np.abs(p - x); ok(d.max() <= 0.0051, f'{nom}.{k} ({u}) = recálculo con {Mod[u].version} a {T.date()}: {len(sl)} pelis, máx. dif. {d.max():.4f}')
# 3) coherencia entre archivos para la misma película
for nom, D in (('recs', Rc), ('cines', Ci)):
    com = [s for s in D if s in L]
    for k in ('a', 'b'):
        d = max((abs(D[s][k] - L[s][k]) for s in com), default=0)
        ok(d <= 1e-9, f'{nom}.{k} = lookup.{k} en {len(com)} pelis comunes (máx. dif. {d:.4f})')
    d = max((abs(D[s]['p'] - L[s]['p']) for s in com), default=0)
    ok(d <= 0.0101, f'{nom}.p ≈ lookup.p (pareja; máx. dif. {d:.4f}; recs calcula la pareja con las notas ya redondeadas, como antes)')
# 4) seguimiento: la última foto completa usa la misma versión, hash y fecha; coincide con lo publicado
D_ = os.path.join(M, 'data', 'seguimiento'); est = json.load(open(os.path.join(D_, 'estado.json')))
full = [c for c in est['fotos'] if c.get('modo') in ('semanal', 'despliegue') and not c.get('borrada')][-1]
fo = N.leer(os.path.join(D_, 'fotos', full['foto'] + '.csv.gz'), N.FOTO_COLS)
sys.path.insert(0, os.path.join(M, 'seguimiento')); import comun
for u, k in ((A, 'a'), (B, 'b')):
    g = fo[fo.usuario == u]
    ok(set(g.version) == {Mod[u].version} and set(g.hash_modelo) == {comun.hash_version(Mod[u].version)},
       f'foto {full["foto"]} ({u}): versión {set(g.version)} y hash actuales')
    sl = [s for s in g.slug if s in bys]
    d = np.abs(np.round(pred(u, sl), 3) - g.set_index('slug').loc[sl, 'pred'].astype(float).values).max()
    ok(d <= 1e-9, f'foto {full["foto"]} ({u}) = recálculo con {Mod[u].version} a {T.date()} (3 decimales): {len(sl)} pelis, máx. dif. {d:.4f}')
    com = [(s, p) for s, p in zip(g.slug, g.pred) if s in L]
    d = max(abs(float(p) - L[s][k]) for s, p in com)
    ok(d <= 0.0051, f'foto {full["foto"]} ({u}) ≈ lookup.{k} en {len(com)} pelis (3 decimales frente a 2; máx. dif. {d:.4f})')
    if Mod[u].version != 'v2-knn20' or model.versiones_sombra(u):
        ok(g.sombras.notna().all() == bool(model.versiones_sombra(u)), f'foto ({u}): columna sombras {"rellena" if model.versiones_sombra(u) else "vacía"}')
cat_ok = N.integridad(comun.leer_fotos(),
                      N.leer(os.path.join(D_, 'retenidas.csv.gz'), N.RET_COLS), N.leer(os.path.join(D_, 'historial.csv'), N.HIST_COLS), est['fotos'])
ok(cat_ok == [], f'integridad del seguimiento (fotos, retenidas, historial y catálogo): {cat_ok or "sin problemas"}')

# 5) frente a «antes»
if ANTES:
    claves = lambda D: sorted({k for r in D.values() for k in r})
    WA = {n: {r['u']: r for r in json.load(open(os.path.join(ANTES, 'web', n + '.json')))} for n in ('lookup', 'recs', 'cines')}
    for n, D in (('lookup', L), ('recs', Rc), ('cines', Ci)):
        ok(claves(D) == claves(WA[n]), f'{n}.json: mismos campos que antes')
        com = [s for s in D if s in WA[n]]
        for k in ('a', 'fa', 'ra', 'ka', 'va', 'xa'):
            if k in WA[n][com[0]]:
                dif = sum(D[s].get(k) != WA[n][s].get(k) for s in com)
                ok(dif == 0, f'{n}.{k} (Adrián) idéntico a antes en {len(com)} pelis (distintas: {dif})')
        for k in ('fb', 'rb', 'kb'):
            if k in WA[n][com[0]]:
                dif = sum(D[s].get(k) != WA[n][s].get(k) for s in com)
                ok(dif == 0, f'{n}.{k} (afinidad/explicación de Raquel) idéntica a antes: E1 no toca vecinos ({dif} distintas)')
        d = np.array([D[s]['b'] - WA[n][s]['b'] for s in com if .6 < WA[n][s]['b'] < 4.9 and .6 < D[s]['b'] < 4.9])
        ok(np.abs(d - Mod[B].delta).max() <= 0.0101, f'{n}.b (Raquel) = antes {Mod[B].delta:+.3f} (máx. desvío {np.abs(d - Mod[B].delta).max():.4f} por redondeo)')
    fa = N.leer(os.path.join(ANTES, 'data', 'seguimiento', 'fotos', '2026-12-17-semanal.csv.gz'), N.FOTO_COLS).set_index(['usuario', 'clave'])
    fn = fo.set_index(['usuario', 'clave'])
    i = fa.index.intersection(fn.index); ia = [x for x in i if x[0] == A]; ib = [x for x in i if x[0] == B]
    for c in ('pred', 'pred_base'):
        ok((fa.loc[ia, c].astype(float).values == fn.loc[ia, c].astype(float).values).all(), f'seguimiento Adrián: {c} idéntico a antes ({len(ia)} pelis)')
    ok((fa.loc[ib, 'pred_base'].astype(float).values == fn.loc[ib, 'pred_base'].astype(float).values).all(), f'seguimiento Raquel: pred_base (recta LB) idéntico ({len(ib)} pelis)')
    if model.versiones_sombra(B) == ['v2-knn20']:
        s = np.array([N.sombras_dict(x)['v2-knn20'] for x in fn.loc[ib, 'sombras']])
        ok((np.round(fa.loc[ib, 'pred'].astype(float).values, 3) == s).all(), f'seguimiento Raquel: sombra v2-knn20 = predicción de antes ({len(ib)} pelis)')
print('\n'.join(notas + fallos)); print(f'\n{len(notas)} correctas, {len(fallos)} fallos')
sys.exit(1 if fallos else 0)
