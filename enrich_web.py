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
sin = {}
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
        if t and t in nov and fn != 'cines.json':
            last = max(nov[t].values())
            r['nv'] = [last, sorted(p for p, dd in nov[t].items() if dd == last)]
    json.dump(rs, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(fn, len(rs), sum(1 for r in rs if r['pp']), 'carteles', sum(1 for r in rs if r['bp']), 'fotogramas', sum(1 for r in rs if r.get('tr')), 'tráileres', sum(1 for r in rs if r.get('nv')), 'novedades')
json.dump(sin, open(os.path.join(W, 'sinopsis.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('sinopsis', len(sin))
