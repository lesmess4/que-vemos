"""Márgenes de error de la versión activa de cada usuario (data/modelos.json) -> data/users/<u>/model_meta.json.
- Versiones sin componente temporal: validación cruzada (10 particiones × 5 semillas), como siempre.
- Versiones temporales: validación temporal por trimestres desde 2025T1 (entreno = notas anteriores al inicio del
  trimestre, fecha de referencia = ese inicio; prueba = notas del trimestre). La VC no sirve: mezclaría futuro y pasado."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, model

INICIO_VT, MIN_ENTRENO = pd.Period('2025Q1'), 100

def _m(e):
    e = np.asarray(e, float)
    return {'MAE': float(np.abs(e).mean()), 'RMSE': float(np.sqrt((e ** 2).mean())), 'sesgo': float(e.mean()),
            'acierto ±0,5': float((np.abs(e) <= .5 + 1e-9).mean()), 'acierto ±1': float((np.abs(e) <= 1 + 1e-9).mean())}

def validacion_temporal(r, version, hasta=None):
    """Errores (nota − predicción) de la versión dada, de v2-knn20 y de la recta sola, en origen móvil trimestral."""
    fe = model.fechas_de(r).dt.normalize().to_numpy(); y = r.Rating.values.astype(float); fl = list(r.film)
    hasta = hasta or pd.Period(pd.Timestamp(np.nanmax(fe)), 'Q')
    E = {version: [], model.MODEL_VERSION: [], 'solo media Letterboxd': []}; pasos = []
    for q in pd.period_range(INICIO_VT, hasta, freq='Q'):
        a, b = np.datetime64(q.start_time.date()), np.datetime64(q.end_time.date())
        tr = np.where(fe < a)[0]; te = np.where((fe >= a) & (fe <= b))[0]
        if not len(te) or len(tr) < MIN_ENTRENO: continue
        ftr, fte = [fl[j] for j in tr], [fl[j] for j in te]
        for v in dict.fromkeys([version, model.MODEL_VERSION]):
            m = model.TasteModel(version=v).fit(ftr, y[tr], fe[tr], pd.Timestamp(a))
            p = m.predict(fte); E[v].append(y[te] - p)
            if v == model.MODEL_VERSION: E['solo media Letterboxd'].append(y[te] - np.clip(m._base(fte), .5, 5))
        pasos.append({'trimestre': str(q), 'n_entreno': int(len(tr)), 'n_prueba': int(len(te))})
    return {k: np.concatenate(v) for k, v in E.items() if v}, pasos

def main(user):
    r = model.load_ratings(user); v = model.version_activa(user)
    if model.VERSIONES[v].get('sin_conciertos'):   # márgenes sobre películas convencionales (los conciertos no se modelan)
        r = r[~r.film.map(model.es_concierto)].reset_index(drop=True)
    if not model.VERSIONES[v]['temporal']:
        t, e = model.cross_validate(list(r.film), r.Rating.values)
        for n, x in t.items():
            print(f'{n:24s} ' + '  '.join(f'{k} {z:.3f}' for k, z in x.items()))
        meta = {'err_q10': float(np.quantile(e, .1)), 'err_q90': float(np.quantile(e, .9)), 'cv': t, 'n': len(r)}
    else:
        E, pasos = validacion_temporal(r, v)
        e = E[v]
        t = {n: _m(x) for n, x in E.items()}
        for n, x in t.items():
            print(f'{n:24s} ' + '  '.join(f'{k} {z:.3f}' for k, z in x.items()))
        meta = {'err_q10': float(np.quantile(e, .1)), 'err_q90': float(np.quantile(e, .9)), 'esquema': 'temporal',
                'version': v, 'vt': t, 'trimestres': pasos, 'n_prueba': int(len(e)), 'n': len(r)}
    json.dump(meta, open(os.path.join(model.USERS, user, 'model_meta.json'), 'w'), ensure_ascii=False, indent=1)
    print('margen 80 %:', round(meta['err_q10'], 2), round(meta['err_q90'], 2))

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'lesmess4')
