"""Añade a web/recs.json, lookup.json y cines.json la ruta del cartel ('pp') y del fotograma ('bp') de TMDB, 'cc' = 1 si es concierto o especial musical,
y escribe web/sinopsis.json {slug: sinopsis}. Va después de build_web, build_lookup y build_cines."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model
W = os.path.join(model.BASE, 'web')
D = lambda f: os.path.join(model.BASE, 'data', f)
films = model.load_films()
tm = {f['slug']: str(f['tmdb']) for f in films.values() if f.get('tmdb')}
ac = {f['slug']: ', '.join((f.get('actors') or [])[:6]) for f in films.values()}
nr = {f['slug']: f.get('n_ratings') or 0 for f in films.values()}
cc = {f['slug'] for f in films.values() if model.es_concierto(f)}   # conciertos y especiales musicales (filtro de la web)
pp = json.load(open(D('poster_paths.json'))) if os.path.exists(D('poster_paths.json')) else {}
de = json.load(open(D('details_es.json'))) if os.path.exists(D('details_es.json')) else {}
tr = json.load(open(D('trailers.json'))) if os.path.exists(D('trailers.json')) else {}
nov = json.load(open(D('novedades.json'))) if os.path.exists(D('novedades.json')) else {}
# Referencias de «Os recuerda a»: 'ra'/'rb' (y 'ka'/'kb' en lookup) son «Título (nota)». Se resuelven a la peli vista
# por (título, nota) entre las notas de esa persona; si hay más de una candidata, queda sin resolver (la web muestra el texto).
# 'ia'/'ib' = índices en web/refs.json alineados con cada referencia (-1 = sin resolver). refs.json solo lleva slug, título,
# año, cartel, título ES y si tiene ficha en la web (1/0) de pelis ya citadas (vuestras notas ya están en el propio texto).
# Protección ante cachés desincronizadas: 'ir' en cada registro con índices = huella de la lista de refs.json ('id');
# la web solo usa los índices si coinciden, y además comprueba que el título de la entrada es el de la referencia.
import re, hashlib
A, B = 'lesmess4', 'raquelalonso22'
_cand = {}
for u in (A, B):
    m = {}
    for f, x in zip(*(lambda r: (r.film, r.Rating))(model.load_ratings(u, films))):
        m.setdefault((f['name'], f'{x:g}'), set()).add(f['slug'])
    _cand[u] = m
bys = {f['slug']: f for f in films.values()}
tes = json.load(open(D('titles_es.json'))) if os.path.exists(D('titles_es.json')) else {}
REF, RIX = [], {}
_rx = re.compile(r'(.+?) \((\d(?:\.\d)?)\)(?:, |$)')
def _idx(texto, u):
    out = []
    for t, x in _rx.findall(texto or ''):
        ss = _cand[u].get((t, x)) or set()
        if len(ss) != 1: out.append(-1); continue
        sl = next(iter(ss))
        if sl not in RIX:
            f = bys[sl]; tt = str(f.get('tmdb') or '')
            te = tes.get(sl) or tes.get(tt) or ''
            RIX[sl] = len(REF); REF.append([sl, f['name'], f.get('year'), (pp.get(tt) or '') if tt else '', te if te and te != f['name'] else ''])
        out.append(RIX[sl])
    return out
# Pelis con ficha abrible desde una referencia (la web las busca en recs.json y lookup.json)
FICHA = set()
for fn in ('recs.json', 'lookup.json'):
    if os.path.exists(os.path.join(W, fn)): FICHA |= {r['u'] for r in json.load(open(os.path.join(W, fn)))}
sin, CON_IX, SAL = {}, [], []
for fn in ('recs.json', 'lookup.json', 'cines.json'):
    p = os.path.join(W, fn)
    if not os.path.exists(p): continue
    rs = json.load(open(p))
    for r in rs:
        t = tm.get(r['u'])
        r['pp'] = (pp.get(t) or '') if t else ''
        d = de.get(t) if t else None
        r['bp'] = d[0] if d else ''
        if d and d[1]: sin[r['u']] = d[1]
        r['tr'] = (tr.get(t) or '') if t else ''
        r['ac'] = ac.get(r['u'], '')
        r['n'] = nr.get(r['u'], 0)
        if r['u'] in cc: r['cc'] = 1
        else: r.pop('cc', None)
        r.pop('nv', None)
        for k, i, u in (('ra', 'ia', A), ('rb', 'ib', B), ('ka', 'ia', A), ('kb', 'ib', B)):
            if k in r:
                ix = _idx(r[k], u)
                if any(v >= 0 for v in ix): r[i] = ix
                else: r.pop(i, None)
        r.pop('ir', None)
        if 'ia' in r or 'ib' in r: CON_IX.append(r)
        if t and t in nov and fn != 'cines.json':
            last = max(nov[t].values())
            r['nv'] = [last, sorted(p for p, dd in nov[t].items() if dd == last)]
    SAL.append((p, rs))
    print(fn, len(rs), sum(1 for r in rs if r['pp']), 'carteles', sum(1 for r in rs if r['bp']), 'fotogramas', sum(1 for r in rs if r.get('tr')), 'tráileres', sum(1 for r in rs if r.get('nv')), 'novedades')
for e in REF: e.append(1 if e[0] in FICHA else 0)
RID = hashlib.sha1(json.dumps(REF, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()[:10]
for r in CON_IX: r['ir'] = RID
for p, rs in SAL: json.dump(rs, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'v': 2, 'id': RID, 'f': REF}, open(os.path.join(W, 'refs.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('refs', len(REF), 'sin ficha', sum(1 for e in REF if not e[5]), 'huella', RID)
json.dump(sin, open(os.path.join(W, 'sinopsis.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('sinopsis', len(sin))
