"""Llegadas a las plataformas: compara data/providers_ES.json con la foto de la semana anterior (data/providers_prev.json)
y apunta en data/novedades.json {tmdb: {plataforma: 'AAAA-MM-DD'}} lo que acaba de entrar. Ir justo después de streaming.py."""
import os, sys, json, shutil, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model
D = lambda f: os.path.join(model.BASE, 'data', f)
PLATAFORMAS = {'Filmin', 'Movistar Plus+', 'Amazon Prime Video', 'Disney Plus', 'Netflix', 'FlixOlé', 'rtve', 'SkyShowtime', 'MUBI', 'Rakuten TV', 'HBO Max'}
def norm(n):
    n = n.strip().replace(' Amazon Channel', '').replace('Sky Showtime', 'SkyShowtime')
    return 'Movistar Plus+' if n.startswith('Movistar Plus+') else n
plats = lambda v: {norm(x) for x in (v or {}).get('sub', [])} & PLATAFORMAS
cur = json.load(open(D('providers_ES.json')))
nov = json.load(open(D('novedades.json'))) if os.path.exists(D('novedades.json')) else {}
hoy = datetime.date.today()
n = 0
if os.path.exists(D('providers_prev.json')):
    prev = json.load(open(D('providers_prev.json')))
    for t in cur.keys() & prev.keys():
        for p in plats(cur[t]) - plats(prev[t]):
            nov.setdefault(t, {})[p] = hoy.isoformat(); n += 1
    ep = D('estrenos_plat.json')
    if os.path.exists(ep):  # estrenos recientes que entran por primera vez en el catálogo
        lim60 = (hoy - datetime.timedelta(days=60)).isoformat()
        rec = {str(v['tmdb']) for v in json.load(open(ep)).values() if v.get('rd', '') >= lim60}
        for t in (cur.keys() - prev.keys()) & rec:
            for p in plats(cur[t]):
                nov.setdefault(t, {})[p] = hoy.isoformat(); n += 1
else:
    print('primera foto guardada: las novedades empiezan a contar desde la próxima actualización')
lim = (hoy - datetime.timedelta(days=21)).isoformat()
nov = {t: {p: d for p, d in v.items() if d >= lim} for t, v in nov.items()}
nov = {t: v for t, v in nov.items() if v}
json.dump(nov, open(D('novedades.json'), 'w'))
shutil.copyfile(D('providers_ES.json'), D('providers_prev.json'))
print(n, 'llegadas nuevas;', len(nov), 'pelis con novedades en las últimas 3 semanas')
