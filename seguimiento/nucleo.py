"""Lógica del seguimiento del rendimiento del modelo (sin E/S de Letterboxd ni entrenamiento).
Funciones puras sobre DataFrames para poder probarlas con datos de juguete (test_seguimiento.py)."""
import os, json, datetime, tempfile
import numpy as np, pandas as pd

PEND_COLS = ['usuario', 'clave', 'tmdb', 'slug', 'fecha_pred', 'version', 'hash_modelo', 'pred', 'pred_base',
             'media_lb', 'n_notas_lb', 'n_entreno', 'origen', 'vista_sin_nota']
HIST_COLS = ['usuario', 'clave', 'tmdb', 'slug', 'titulo', 'anio', 'fecha_pred', 'version', 'hash_modelo', 'pred', 'pred_base',
             'media_lb', 'n_notas_lb', 'n_entreno', 'origen', 'nota_real', 'fecha_vista', 'fecha_vista_fiable', 'fecha_detectada',
             'err', 'err_abs', 'err_base', 'err_abs_base', 'semanas_desde_pred', 'valida', 'motivo_exclusion',
             'nota_actual', 'fecha_cambio_nota']
POR_PELI = 2                 # predicciones que se guardan por película y persona: la actual y la anterior
CADUCA_SIN_NOTA = 183        # días que se espera la nota de una peli vista sin puntuar
MIN_FOTO = 0.7               # una foto con menos del 70 % de filas que la anterior no se guarda
TXT = {c: str for c in ('usuario', 'clave', 'tmdb', 'slug', 'fecha_pred', 'version', 'hash_modelo', 'origen', 'vista_sin_nota',
                        'titulo', 'fecha_vista', 'fecha_detectada', 'valida', 'motivo_exclusion', 'fecha_cambio_nota')}

def clave(f):
    """Identificador estable: id de TMDB; si no hay, el slug de Letterboxd."""
    return str(f['tmdb']) if f.get('tmdb') else 'lb:' + f['slug']

def leer(path, cols):
    if not os.path.exists(path): return pd.DataFrame(columns=cols)
    d = pd.read_csv(path, dtype={c: t for c, t in TXT.items() if c in cols}, keep_default_na=False, na_values=[''])
    for c in cols:
        if c not in d: d[c] = np.nan
    return d[cols]

def escribir(df, path, cols):
    """Escritura atómica: archivo temporal en la misma carpeta y renombrado."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix='.tmp'); os.close(fd)
    df[cols].to_csv(tmp, index=False, compression='gzip' if path.endswith('.gz') else None, float_format='%.4g')
    os.chmod(tmp, 0o644); os.replace(tmp, path)

def leer_json(path, defecto):
    return json.load(open(path)) if os.path.exists(path) else defecto

def escribir_json(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix='.tmp'); os.close(fd)
    with open(tmp, 'w') as f: json.dump(obj, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o644); os.replace(tmp, path)

def filtra(df, cond):
    """df filtrado por una lista de booleanos (seguro también con df vacío)."""
    return df[np.array(list(cond), dtype=bool)] if len(df) else df

def nulo(x):
    return x is None or (isinstance(x, float) and np.isnan(x)) or x == ''

# ---------------------------------------------------------------- foto
def fusionar_foto(old, nuevas, evaluadas, vistas, hoy):
    """old/nuevas: DataFrames PEND_COLS. evaluadas: set de (usuario, clave) ya en el historial.
    vistas: {usuario: set de claves vistas o puntuadas}. Devuelve las pendientes nuevas.
    - Quita lo ya evaluado y lo visto sin nota que lleva más de CADUCA_SIN_NOTA días esperando.
    - Lo visto (aún sin evaluar) conserva sus predicciones antiguas tal cual: nunca se predice después de verla.
    - Para lo no visto guarda las POR_PELI predicciones más recientes (una por fecha; repetir el mismo día sustituye)."""
    lim = (pd.Timestamp(hoy) - pd.Timedelta(days=CADUCA_SIN_NOTA)).strftime('%Y-%m-%d')
    old = filtra(old, ((u, k) not in evaluadas for u, k in zip(old.usuario, old.clave)))
    old = filtra(old, (nulo(v) or v >= lim for v in old.vista_sin_nota))
    vista = np.array([k in vistas.get(u, ()) for u, k in zip(old.usuario, old.clave)], bool)
    congeladas, resto = old[vista], old[~vista]
    nuevas = filtra(nuevas, (k not in vistas.get(u, ()) for u, k in zip(nuevas.usuario, nuevas.clave)))
    todo = pd.concat([x for x in (resto, nuevas) if len(x)] or [resto], ignore_index=True)
    todo = todo.drop_duplicates(['usuario', 'clave', 'fecha_pred'], keep='last')
    todo = todo.sort_values('fecha_pred', ascending=False).groupby(['usuario', 'clave'], sort=False).head(POR_PELI)
    out = pd.concat([x for x in (congeladas, todo) if len(x)] or [todo], ignore_index=True)
    return out.sort_values(['usuario', 'clave', 'fecha_pred']).reset_index(drop=True)[PEND_COLS]

# ---------------------------------------------------------------- evaluación
def evaluar(pend, hist, notas, vistas, conocidas, hoy, meta):
    """pend/hist: DataFrames. notas: {usuario: {clave: (nota, fecha_vista o '')}} (estado actual de ratings.csv).
    vistas: {usuario: set de claves vistas (con o sin nota)}. conocidas: {usuario: set de claves puntuadas en la
    ejecución anterior} o None si es la primera. meta: {clave: (titulo, anio, slug, tmdb)}. hoy: 'AAAA-MM-DD'.
    Devuelve (hist, pend, conocidas_nuevas, resumen). No toca nada si conocidas es None (primera ejecución)."""
    resumen = {u: {'nuevas': 0, 'validas': 0, 'excluidas': 0, 'cambios_nota': 0, 'vistas_sin_nota': 0} for u in notas}
    nuevas_con = {u: sorted(n) for u, n in notas.items()}
    if conocidas is None:
        return hist, pend, nuevas_con, {'primera_ejecucion': True}
    ya = set(zip(hist.usuario, hist.clave))
    filas = []
    for u, nu in notas.items():
        cono = set(conocidas.get(u, []))
        if u not in conocidas: cono = set(nu)  # persona nueva: su pasado no se evalúa
        for k in sorted(set(nu) - cono):
            if (u, k) in ya: continue
            nota, fv = nu[k]
            fiable = bool(fv)
            cand = pend[(pend.usuario == u) & (pend.clave == k) & (pend.fecha_pred.str[:10] < hoy)].sort_values('fecha_pred', ascending=False)
            ok = cand[cand.fecha_pred.str[:10] <= fv] if fiable else cand
            t, y, sl, tm = meta.get(k, ('', '', '', ''))
            r = {'usuario': u, 'clave': k, 'tmdb': tm, 'slug': sl, 'titulo': t, 'anio': y, 'nota_real': nota, 'nota_actual': nota,
                 'fecha_vista': fv if fiable else '', 'fecha_vista_fiable': 'si' if fiable else 'no', 'fecha_detectada': hoy}
            if len(ok):
                p = ok.iloc[0]
                for c in ('fecha_pred', 'version', 'hash_modelo', 'pred', 'pred_base', 'media_lb', 'n_notas_lb', 'n_entreno', 'origen'):
                    r[c] = p[c]
                r.update(err=round(p.pred - nota, 3), err_abs=round(abs(p.pred - nota), 3),
                         err_base=round(p.pred_base - nota, 3), err_abs_base=round(abs(p.pred_base - nota), 3),
                         semanas_desde_pred=round((pd.Timestamp(fv or hoy) - pd.Timestamp(p.fecha_pred[:10])).days / 7, 1),
                         valida='si', motivo_exclusion='')
                resumen[u]['validas'] += 1
            else:
                r.update(valida='no', motivo_exclusion='prediccion_posterior_al_visionado' if len(cand) else 'sin_prediccion')
                resumen[u]['excluidas'] += 1
            resumen[u]['nuevas'] += 1
            filas.append(r); ya.add((u, k))
    if filas:
        hist = pd.concat([hist, pd.DataFrame(filas)], ignore_index=True)
    # cambios posteriores de nota: se apuntan, pero las métricas usan la primera
    hist = hist.copy()
    for i, (u, k) in enumerate(zip(hist.usuario, hist.clave)):
        n = notas.get(u, {}).get(k)
        if n and not nulo(hist.at[i, 'nota_actual']) and float(n[0]) != float(hist.at[i, 'nota_actual']):
            hist.at[i, 'nota_actual'] = n[0]; hist.at[i, 'fecha_cambio_nota'] = hoy; resumen[u]['cambios_nota'] += 1
    # fuera de pendientes lo evaluado; lo visto sin nota se congela (conserva su predicción previa)
    hecho = set(zip(hist.usuario, hist.clave))
    pend = filtra(pend, ((u, k) not in hecho for u, k in zip(pend.usuario, pend.clave))).copy()
    for i in pend.index:
        u, k = pend.at[i, 'usuario'], pend.at[i, 'clave']
        if nulo(pend.at[i, 'vista_sin_nota']) and k in vistas.get(u, ()) and k not in notas.get(u, {}):
            pend.at[i, 'vista_sin_nota'] = hoy; resumen[u]['vistas_sin_nota'] += 1
    return hist[HIST_COLS], pend[PEND_COLS], nuevas_con, resumen

# ---------------------------------------------------------------- métricas
def _m(e):
    e = np.asarray(e, float); a = np.abs(e)
    return {'mae': round(float(a.mean()), 3), 'rmse': round(float(np.sqrt((e ** 2).mean())), 3), 'sesgo': round(float(e.mean()), 3),
            'pct_025': round(float((a <= 0.25 + 1e-9).mean()), 3), 'pct_05': round(float((a <= 0.5 + 1e-9).mean()), 3),
            'pct_1': round(float((a <= 1 + 1e-9).mean()), 3)}

def bloque(d, semilla=0):
    n = len(d)
    if n == 0: return {'n': 0}
    out = {'n': n, 'modelo': _m(d.err), 'base': _m(d.err_base)}
    dif = (d.err_abs_base - d.err_abs).to_numpy(float)  # >0: el modelo personalizado acierta más
    out['comparacion'] = {'mejora_mae': round(float(dif.mean()), 3), 'gana_modelo': int((dif > 1e-9).sum()),
                          'gana_base': int((dif < -1e-9).sum()), 'empates': int((np.abs(dif) <= 1e-9).sum())}
    if n >= 2:
        rng = np.random.default_rng(semilla)
        bs = dif[rng.integers(0, n, (2000, n))].mean(1)
        lo, hi = np.percentile(bs, [2.5, 97.5])
        out['comparacion']['ic95_mejora_mae'] = [round(float(lo), 3), round(float(hi), 3)]
        concl = n >= 30 and (lo > 0 or hi < 0)
        out['comparacion']['conclusion'] = ('el modelo personalizado acierta más' if lo > 0 else 'el modelo base acierta más') if concl else 'no concluyente'
    out['aviso'] = 'muestra pequeña (menos de 30): no sacar conclusiones' if n < 30 else ''
    return out

def metricas(hist, hoy, nombres=None):
    nombres = nombres or {}
    res = {'generado': hoy, 'descripcion': 'Errores = predicción − nota real (estrellas). Solo predicciones guardadas antes de conocer la nota. '
           'Modelo y base se comparan sobre las mismas películas. mejora_mae > 0 = el personalizado acierta más.', 'usuarios': {}}
    for u in sorted(set(hist.usuario)):
        h = hist[hist.usuario == u]; v = h[h.valida == 'si']
        v = v.assign(err=v.err.astype(float), err_base=v.err_base.astype(float), err_abs=v.err_abs.astype(float), err_abs_base=v.err_abs_base.astype(float))
        mes = v.fecha_detectada.str[:7]
        r = {'nombre': nombres.get(u, u), 'total': bloque(v),
             'cobertura': {'notas_nuevas': len(h), 'evaluadas': len(v), **{m: int(c) for m, c in h[h.valida != 'si'].motivo_exclusion.value_counts().items()}},
             'por_version': {ver: bloque(g) for ver, g in v.groupby('version')},
             'mensual': [{'mes': m, **bloque(g)} for m, g in v.groupby(mes)],
             'acumulado': [{'hasta': m, **bloque(v[mes <= m])} for m in sorted(set(mes))]}
        res['usuarios'][u] = r
    return res
