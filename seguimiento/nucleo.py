"""Lógica del seguimiento del rendimiento del modelo (sin red ni entrenamiento): funciones puras sobre DataFrames,
probadas con datos de juguete en test_seguimiento.py.

Conjuntos de evaluación de cada nota nueva (columna `conjunto` del historial):
- estricta: hay una predicción guardada en un día (hora de Madrid) ANTERIOR al día del visionado, con fecha de
  visionado fiable y sin ser revisionado. Es la base de las métricas principales.
- ampliada: la predicción es anterior a la detección de la nota, pero no se puede garantizar que sea anterior al
  visionado (fecha desconocida o predicción del mismo día). Solo para métricas de referencia. Se reclasifica sola
  si más tarde llega una fecha fiable o se sabe que fue un revisionado.
- excluida: no hay predicción válida (motivo en `motivo`).
En ningún caso el modelo conocía la nota: las fotos solo predicen películas que esa persona no tenía vistas ni puntuadas."""
import os, json, gzip, tempfile, datetime
import numpy as np, pandas as pd
try:
    from zoneinfo import ZoneInfo
    MADRID = ZoneInfo('Europe/Madrid')
except Exception:  # sin base de datos de zonas: hora central europea aproximada (UTC+1)
    MADRID = datetime.timezone(datetime.timedelta(hours=1))

FOTO_COLS = ['usuario', 'clave', 'tmdb', 'slug', 'fecha_pred', 'foto', 'version', 'hash_modelo', 'n_entreno',
             'pred', 'pred_base', 'media_lb', 'n_notas_lb', 'origen', 'sombras']
RET_COLS = FOTO_COLS + ['retener_hasta', 'motivo_retencion']
PRED_CAMPOS = ['fecha_pred', 'foto', 'version', 'hash_modelo', 'n_entreno', 'pred', 'pred_base', 'media_lb', 'n_notas_lb', 'origen', 'sombras']
# sombras: predicciones de versiones en sombra calculadas a la vez que `pred` ('versión=nota;…'; vacío si no hay).
# Columna añadida el 17-dic-2026: en las fotos anteriores no existe y se lee como vacía.
HIST_COLS = ['usuario', 'clave', 'tmdb', 'slug', 'titulo', 'anio', *PRED_CAMPOS,
             'nota_real', 'fecha_vista', 'fecha_vista_fiable', 'revisionado', 'fecha_detectada',
             'err', 'err_abs', 'err_base', 'err_abs_base', 'dias_pred_a_vista', 'conjunto', 'motivo',
             'reclasificada', 'conjunto_anterior', 'fecha_pred_anterior', 'nota_actual', 'fecha_cambio_nota']
VENTANA_DIAS = 56        # las fotos (archivos) se conservan 8 semanas
RET_AMPLIADA = 84        # predicciones de observaciones ampliadas: 12 semanas para poder reclasificarlas
RET_SIN_NOTA = 183       # predicciones de pelis vistas sin nota: 6 meses
MIN_FOTO = 0.7           # una foto semanal con menos del 70 % de películas que la anterior no se guarda
TXT = {c: str for c in ('usuario', 'clave', 'tmdb', 'slug', 'fecha_pred', 'foto', 'version', 'hash_modelo', 'origen', 'sombras', 'titulo',
                        'fecha_vista', 'fecha_vista_fiable', 'revisionado', 'fecha_detectada', 'conjunto', 'motivo', 'reclasificada',
                        'conjunto_anterior', 'fecha_pred_anterior', 'fecha_cambio_nota', 'retener_hasta', 'motivo_retencion')}

def clave(f):
    """Identificador estable: id de TMDB; si no hay, el slug de Letterboxd."""
    return str(f['tmdb']) if f.get('tmdb') else 'lb:' + f['slug']

def dia_local(fecha_pred):
    """'AAAA-MM-DDTHH:MM' en UTC -> 'AAAA-MM-DD' en Madrid."""
    t = datetime.datetime.strptime(fecha_pred[:16], '%Y-%m-%dT%H:%M').replace(tzinfo=datetime.timezone.utc)
    return t.astimezone(MADRID).strftime('%Y-%m-%d')

def nulo(x):
    return x is None or (isinstance(x, float) and np.isnan(x)) or x == ''

def filtra(df, cond):
    return df[np.array(list(cond), dtype=bool)] if len(df) else df

def unir(dfs, cols):
    dfs = [d for d in dfs if len(d)]
    return pd.concat(dfs, ignore_index=True).reindex(columns=cols) if dfs else pd.DataFrame(columns=cols)

# ---------------------------------------------------------------- E/S
def leer(path, cols):
    if not os.path.exists(path): return pd.DataFrame(columns=cols)
    d = pd.read_csv(path, dtype={c: t for c, t in TXT.items() if c in cols}, keep_default_na=False, na_values=[''])
    for c in cols:
        if c not in d: d[c] = np.nan
    return d[cols]

def _tmp(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix='.tmp'); os.close(fd); return tmp

def escribir(df, path, cols):
    """Escritura atómica (temporal + renombrado). gzip sin fecha interna: mismo contenido = mismos bytes."""
    tmp = _tmp(path)
    txt = df.reindex(columns=cols).to_csv(index=False, float_format='%.4g').encode()
    with open(tmp, 'wb') as f: f.write(gzip.compress(txt, mtime=0) if path.endswith('.gz') else txt)
    os.chmod(tmp, 0o644); os.replace(tmp, path)

def leer_json(path, defecto):
    return json.load(open(path)) if os.path.exists(path) else defecto

def escribir_json(obj, path):
    tmp = _tmp(path)
    with open(tmp, 'w') as f: json.dump(obj, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o644); os.replace(tmp, path)

# ---------------------------------------------------------------- clasificación
def clasificar(cands, hoy, fv, fiable, revisado, inicio_sistema, inicio_ventana, hay_caducadas):
    """cands: predicciones de (usuario, película) disponibles (DataFrame FOTO_COLS). Devuelve (conjunto, motivo, fila elegida o None).
    inicio_sistema: día de la primera foto que existió. inicio_ventana: día de la foto más antigua que aún se conserva.
    hay_caducadas: si existieron fotos anteriores a inicio_ventana que ya se han borrado."""
    if len(cands):
        cands = cands.assign(_d=[dia_local(x) for x in cands.fecha_pred]).sort_values('fecha_pred')
        antes = cands[cands._d < hoy]   # anteriores a la detección
    else:
        antes = cands
    ult = antes.iloc[-1] if len(antes) else None
    if revisado:
        return 'excluida', 'revisionado', ult
    if ult is None:
        return 'excluida', 'sin_prediccion', None
    if not fiable:
        return 'ampliada', 'fecha_vista_desconocida', ult
    previas = antes[antes._d < fv]
    if len(previas): return 'estricta', '', previas.iloc[-1]
    mismo = antes[antes._d == fv]
    if len(mismo): return 'ampliada', 'mismo_dia', mismo.iloc[-1]
    primera = antes.iloc[0]
    if inicio_sistema and fv <= inicio_sistema:
        return 'excluida', 'visionado_anterior_al_sistema', primera
    if hay_caducadas and inicio_ventana and primera._d <= inicio_ventana:
        return 'excluida', 'prediccion_previa_caducada', primera  # pudo existir una anterior, ya borrada
    return 'excluida', 'prediccion_posterior_al_visionado', primera

def _poner_pred(r, p, nota):
    for c in PRED_CAMPOS: r[c] = p[c] if p is not None else np.nan
    if p is None:
        for c in ('err', 'err_abs', 'err_base', 'err_abs_base', 'dias_pred_a_vista'): r[c] = np.nan
        return
    r['err'] = round(float(p['pred']) - nota, 3); r['err_abs'] = abs(r['err'])
    r['err_base'] = round(float(p['pred_base']) - nota, 3); r['err_abs_base'] = abs(r['err_base'])
    fv = r.get('fecha_vista')
    r['dias_pred_a_vista'] = (pd.Timestamp(fv) - pd.Timestamp(dia_local(p['fecha_pred']))).days if not nulo(fv) else np.nan

# ---------------------------------------------------------------- evaluación
def evaluar(cands, hist, notas, vistas, conocidas, hoy, meta, inicio_sistema, inicio_ventana, hay_caducadas):
    """cands: predicciones disponibles (fotos de la ventana + retenidas), FOTO_COLS.
    notas: {usuario: {clave: (nota, fecha_vista o '', revisionado bool)}}. vistas: {usuario: set de claves vistas}.
    conocidas: {usuario: [claves puntuadas en la ejecución anterior]} o None (primera ejecución: solo fija la línea de partida).
    meta: {clave: (titulo, anio, slug, tmdb)}. hoy: día de detección (Madrid).
    Devuelve (hist, conocidas_nuevas, retener, resumen); retener = [(usuario, clave, hasta, motivo)]."""
    cono_n = {u: sorted(n) for u, n in notas.items()}
    if conocidas is None:
        return hist.reindex(columns=HIST_COLS), cono_n, [], {'primera_ejecucion': True}
    res = {u: {'nuevas': 0, 'estricta': 0, 'ampliada': 0, 'excluida': 0, 'reclasificadas': 0, 'cambios_nota': 0, 'vistas_sin_nota_pendientes': 0} for u in notas}
    por = {k: g for k, g in cands.groupby(['usuario', 'clave'])} if len(cands) else {}
    vacio = pd.DataFrame(columns=FOTO_COLS)
    ctx = dict(inicio_sistema=inicio_sistema, inicio_ventana=inicio_ventana, hay_caducadas=hay_caducadas)
    hist = hist.reindex(columns=HIST_COLS).reset_index(drop=True)
    hist = hist.astype({c: object for c in TXT if c in HIST_COLS})
    ya = set(zip(hist.usuario, hist.clave))
    retener, filas = [], []
    # 1) notas nuevas
    for u, nu in notas.items():
        cono = set(conocidas.get(u, nu.keys()))   # persona nueva: su pasado no se evalúa
        for k in sorted(set(nu) - cono):
            if (u, k) in ya: continue
            nota, fv, rev = nu[k]
            t, y, sl, tm = meta.get(k, ('', '', '', ''))
            c, m, p = clasificar(por.get((u, k), vacio), hoy, fv, bool(fv), rev, **ctx)
            r = {'usuario': u, 'clave': k, 'tmdb': tm, 'slug': sl, 'titulo': t, 'anio': y, 'nota_real': nota, 'nota_actual': nota,
                 'fecha_vista': fv, 'fecha_vista_fiable': 'si' if fv else 'no', 'revisionado': 'si' if rev else 'no',
                 'fecha_detectada': hoy, 'conjunto': c, 'motivo': m}
            _poner_pred(r, p, nota)
            filas.append(r); ya.add((u, k)); res[u]['nuevas'] += 1; res[u][c] += 1
            if c == 'ampliada':
                retener.append((u, k, (pd.Timestamp(hoy) + pd.Timedelta(days=RET_AMPLIADA)).strftime('%Y-%m-%d'), 'ampliada'))
    # 2) reclasificación de lo ya registrado si cambia lo que sabemos (fecha fiable que llega tarde, revisionado)
    for i in hist.index:
        u, k = hist.at[i, 'usuario'], hist.at[i, 'clave']
        n = notas.get(u, {}).get(k)
        if not n: continue
        nota, fv, rev = n
        nueva_fecha = hist.at[i, 'fecha_vista_fiable'] != 'si' and bool(fv)
        nuevo_rev = rev and hist.at[i, 'revisionado'] != 'si'
        if nueva_fecha or nuevo_rev:
            propia = hist.loc[[i], FOTO_COLS] if not nulo(hist.at[i, 'fecha_pred']) else vacio
            cs = unir([por.get((u, k), vacio), propia], FOTO_COLS).drop_duplicates('fecha_pred')
            c, m, p = clasificar(cs, hist.at[i, 'fecha_detectada'], fv, bool(fv), rev, **ctx)
            antes = (hist.at[i, 'conjunto'], hist.at[i, 'fecha_pred'])
            r = hist.loc[i].to_dict()
            r.update(fecha_vista=fv, fecha_vista_fiable='si' if fv else 'no', revisionado='si' if rev else 'no', conjunto=c, motivo=m,
                     reclasificada=hoy, conjunto_anterior=antes[0], fecha_pred_anterior=antes[1])
            _poner_pred(r, p, float(hist.at[i, 'nota_real']))
            for col, v in r.items(): hist.at[i, col] = v
            res[u]['reclasificadas'] += 1
        # cambio de nota: se apunta; las métricas usan la primera
        if not nulo(hist.at[i, 'nota_actual']) and float(nota) != float(hist.at[i, 'nota_actual']):
            hist.at[i, 'nota_actual'] = nota; hist.at[i, 'fecha_cambio_nota'] = hoy; res[u]['cambios_nota'] += 1
    # 3) vistas sin nota: se retienen sus predicciones (anteriores a verla) hasta que la puntúe
    for u, vs in vistas.items():
        for k in vs - set(notas.get(u, {})):
            if (u, k) not in ya and (u, k) in por:
                retener.append((u, k, (pd.Timestamp(hoy) + pd.Timedelta(days=RET_SIN_NOTA)).strftime('%Y-%m-%d'), 'vista_sin_nota'))
                res[u]['vistas_sin_nota_pendientes'] += 1
    if filas: hist = unir([hist, pd.DataFrame(filas)], HIST_COLS)
    return hist[HIST_COLS], cono_n, retener, res

def actualizar_retenidas(ret, cands, retener, hist, hoy):
    """Copia a `retenidas` las predicciones de cada (usuario, clave, hasta, motivo) pedido, alarga la fecha si ya estaban,
    y quita lo caducado y lo que ya no puede cambiar (estricta/excluida definitivas)."""
    ret = ret.copy()
    nuevas = []
    for u, k, hasta, mot in retener:
        g = filtra(cands, ((a == u and b == k) for a, b in zip(cands.usuario, cands.clave)))
        if len(g): nuevas.append(g.assign(retener_hasta=hasta, motivo_retencion=mot))
    ret = unir([ret] + nuevas, RET_COLS)
    if len(ret):
        ret = ret.sort_values('retener_hasta').drop_duplicates(['usuario', 'clave', 'fecha_pred'], keep='last')
    estado = {(u, k): c for u, k, c in zip(hist.usuario, hist.clave, hist.conjunto)}
    def sigue(u, k, hasta, mot):
        if hasta < hoy: return False
        c = estado.get((u, k))
        if c is None: return True                     # vista sin nota aún sin puntuar
        return c == 'ampliada'                         # solo lo ampliado puede reclasificarse
    ret = filtra(ret, (sigue(*x) for x in zip(ret.usuario, ret.clave, ret.retener_hasta, ret.motivo_retencion)))
    return ret.sort_values(['usuario', 'clave', 'fecha_pred']).reset_index(drop=True)[RET_COLS]

# ---------------------------------------------------------------- métricas
def _m(e):
    e = np.asarray(e, float); a = np.abs(e)
    return {'mae': round(float(a.mean()), 3), 'rmse': round(float(np.sqrt((e ** 2).mean())), 3), 'sesgo': round(float(e.mean()), 3),
            'pct_025': round(float((a <= 0.25 + 1e-9).mean()), 3), 'pct_05': round(float((a <= 0.5 + 1e-9).mean()), 3),
            'pct_1': round(float((a <= 1 + 1e-9).mean()), 3)}

def bloque(d, semilla=0):
    n = len(d)
    if n == 0: return {'n': 0}
    d = d.astype({c: float for c in ('err', 'err_base', 'err_abs', 'err_abs_base')})
    out = {'n': n, 'modelo': _m(d.err), 'base': _m(d.err_base)}
    dif = (d.err_abs_base - d.err_abs).to_numpy(float)  # > 0: el modelo personalizado acierta más (mismas películas)
    cmp = {'mejora_mae': round(float(dif.mean()), 3), 'gana_modelo': int((dif > 1e-9).sum()), 'gana_base': int((dif < -1e-9).sum()),
           'empates': int((np.abs(dif) <= 1e-9).sum()), 'conclusion': 'no concluyente'}
    if n >= 2:
        bs = dif[np.random.default_rng(semilla).integers(0, n, (2000, n))].mean(1)
        lo, hi = np.percentile(bs, [2.5, 97.5])
        cmp['ic95_mejora_mae'] = [round(float(lo), 3), round(float(hi), 3)]
        if n >= 30 and (lo > 0 or hi < 0):
            cmp['conclusion'] = 'el modelo personalizado acierta más' if lo > 0 else 'el modelo base acierta más'
    out['comparacion'] = cmp
    out['aviso'] = 'muestra pequeña (menos de 30): no sacar conclusiones' if n < 30 else ''
    return out

def _serie(v):
    mes = v.fecha_detectada.str[:7]
    return {'por_version': {ver: bloque(g) for ver, g in v.groupby('version')},
            'mensual': [{'mes': m, **bloque(g)} for m, g in v.groupby(mes)],
            'acumulado': [{'hasta': m, **bloque(v[mes <= m])} for m in sorted(set(mes))]}

def metricas(hist, hoy, nombres=None, conciertos=None):
    """conciertos: claves de grabaciones de conciertos/especiales musicales (model.es_concierto, calculado al evaluar). Se excluyen de
    principal, referencia y comparacion_modelos; el historial las conserva íntegras y aquí solo se cuentan (cobertura.conciertos_excluidos)."""
    nombres, conciertos = nombres or {}, set(conciertos or ())
    res = {'generado': hoy,
           'descripcion': 'Error = predicción − nota real (estrellas). principal = solo conjunto estricto (predicción de un día anterior al '
                          'visionado, fecha fiable, no revisionado). referencia = estricto + ampliado (anterior a la detección, sin garantía '
                          'respecto al visionado). Modelo y base se comparan sobre las mismas películas; mejora_mae > 0 = el personalizado acierta más. '
                          'Desde el 17-dic-2026 las grabaciones de conciertos se excluyen de principal, referencia y comparacion_modelos '
                          '(siguen en historial.csv; recuento en cobertura.conciertos_excluidos).',
           'usuarios': {}}
    for u in sorted(set(hist.usuario)):
        h = hist[hist.usuario == u]
        cc = h.clave.astype(str).isin(conciertos)
        est, amp = h[(h.conjunto == 'estricta') & ~cc], h[h.conjunto.isin(['estricta', 'ampliada']) & ~cc]
        tot = len(h)
        cob = {'notas_nuevas': tot}
        for c in ('estricta', 'ampliada', 'excluida'):
            n = int((h.conjunto == c).sum()); cob[c] = {'n': n, 'pct': round(n / tot, 3) if tot else 0.0}
        cob['motivos'] = {m: int(x) for m, x in h[h.conjunto != 'estricta'].motivo.value_counts().items()}
        cob['conciertos_excluidos'] = {'estricta': int((cc & (h.conjunto == 'estricta')).sum()),
                                       'ampliada': int((cc & (h.conjunto == 'ampliada')).sum()),
                                       'claves': sorted(set(h.clave[cc & h.conjunto.isin(['estricta', 'ampliada'])].astype(str)))}
        res['usuarios'][u] = {'nombre': nombres.get(u, u), 'cobertura': cob,
                              'principal': {'total': bloque(est), **_serie(est)},
                              'referencia': {'total': bloque(amp), **_serie(amp)}}
        cm = {'principal': comparacion_modelos(est), 'referencia': comparacion_modelos(amp)}
        if cm['principal'] or cm['referencia']: res['usuarios'][u]['comparacion_modelos'] = cm
    return res

def _por_usuario(x, u):
    """Catálogo: hasta el 17-dic-2026 versión y hash eran comunes (texto); desde entonces, uno por usuario (dict)."""
    return x.get(u) if isinstance(x, dict) else x

def sombras_txt(d):
    return ';'.join(f'{v}={p:.3f}' for v, p in d.items())

def sombras_dict(s):
    if nulo(s): return {}
    return {v: float(p) for v, p in (x.split('=') for x in str(s).split(';') if x)}

def comparacion_modelos(h, semilla=0):
    """Activo frente a cada versión en sombra y frente a la recta, en las MISMAS observaciones (las que tienen sombra).
    Diferencia de MAE > 0 = el activo acierta más. IC por remuestreo pareado de observaciones."""
    out = {}
    if not len(h): return out
    S = [sombras_dict(s) for s in h.sombras]
    for v in sorted({v for s in S for v in s}):
        m = np.array([v in s for s in S])
        g = h[m]; n = int(m.sum())
        y = g.nota_real.astype(float).to_numpy(); act = g.pred.astype(float).to_numpy()
        som = np.array([s[v] for s, k in zip(S, m) if k]); bas = g.pred_base.astype(float).to_numpy()
        r = {'n': n, 'version_activa': sorted(set(g.version)), 'mae_activo': round(float(np.abs(act - y).mean()), 3),
             'mae_sombra': round(float(np.abs(som - y).mean()), 3), 'mae_base': round(float(np.abs(bas - y).mean()), 3)}
        for nom, otro in (('frente_sombra', som), ('frente_base', bas)):
            dif = np.abs(otro - y) - np.abs(act - y)
            r[nom] = {'mejora_mae': round(float(dif.mean()), 3)}
            if n >= 2:
                bs = dif[np.random.default_rng(semilla).integers(0, n, (2000, n))].mean(1)
                r[nom]['ic95_mejora_mae'] = [round(float(x), 3) for x in np.percentile(bs, [2.5, 97.5])]
        r['aviso'] = 'muestra pequeña (menos de 30): no sacar conclusiones' if n < 30 else ''
        out[v] = r
    return out

def integridad(fotos, ret, hist, catalogo):
    """Errores de integridad referencial: toda predicción (en fotos, retenidas o historial) debe llevar sus metadatos y
    corresponder a una foto del catálogo con la misma versión y hash. Devuelve una lista de problemas (vacía = bien)."""
    cat = {c['foto']: c for c in catalogo}
    mal = []
    for nombre, d in (('fotos', fotos), ('retenidas', ret), ('historial', hist[hist.fecha_pred.notna()] if len(hist) else hist)):
        for c in ('foto', 'version', 'hash_modelo', 'n_entreno'):
            n = int(d[c].isna().sum()) if len(d) else 0
            if n: mal.append(f'{nombre}: {n} filas sin {c}')
        if len(d):
            for (f, u, v, h), g in d.groupby(['foto', 'usuario', 'version', 'hash_modelo']):
                x = cat.get(f)
                if not x: mal.append(f'{nombre}: foto {f} no está en el catálogo ({len(g)} filas)')
                elif (_por_usuario(x['version'], u), _por_usuario(x['hash_modelo'], u)) != (v, h):
                    mal.append(f'{nombre}: foto {f} con versión/hash distintos al catálogo')
    return mal

def migrar_pendientes(old):
    """Formato v1 (pendientes.csv.gz, una tabla) -> filas de foto v2 (FOTO_COLS) con el id de foto de cada fecha."""
    d = old.copy()
    d['foto'] = [dia_local(f) + '-semanal' for f in d.fecha_pred]
    return d.reindex(columns=FOTO_COLS)  # columnas posteriores (sombras) quedan vacías
