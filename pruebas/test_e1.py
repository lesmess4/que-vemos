"""Pruebas del despliegue de E1 (solo Raquel) a nivel de modelo, con los datos reales de data/.
Uso: cd /tmp && python3 -I <motor>/pruebas/test_e1.py   (≈1–2 min)
Referencias congeladas en pruebas/referencia/: model_v2_17dic.py (model.py de producción a 17-dic-2026, commit 953c2f6)
y marco_modelos_fase2.py (implementación experimental de la Fase 2, solo con la importación adaptada)."""
import os, sys, json, tempfile, unittest, io, contextlib
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ); sys.path.insert(0, os.path.join(AQUI, 'referencia'))
import numpy as np, pandas as pd
import model, model_v2_17dic as V2, marco_modelos_fase2 as MARCO

A, B = 'lesmess4', 'raquelalonso22'
FILMS = model.load_films()
UNI = list({f['slug']: f for f in FILMS.values() if (f.get('runtime') or 0) <= 240}.values())  # universo del buscador
HOY = model.hoy_madrid()
R = {u: model.load_ratings(u, FILMS) for u in (A, B)}

def salida(m, fl=UNI):
    """Predicción completa: nota, nivel (recta+δ), afinidad, vecinos y explicaciones."""
    S, idx = m._nn(fl)
    return {'pred': m.predict(fl, S, idx), 'nivel': m.nivel(fl), 'afinidad': m.affinity(fl, S, idx), 'idx': idx,
            'porque': m.because(fl, 3, S, idx)}

def salida_v2(m, fl=UNI):
    """Lo mismo con el modelo de producción anterior (sin nivel ni predict con vecinos precalculados)."""
    S, idx = m._nn(fl)
    return {'pred': m.predict(fl), 'nivel': m._base(fl), 'afinidad': m.affinity(fl, S, idx), 'idx': idx, 'porque': m.because(fl, 3, S, idx)}

def iguales(t, x, y, msg=''):
    for k in x:
        if k == 'porque': t.assertEqual(x[k], y[k], msg + k)
        else: t.assertTrue(np.array_equal(x[k], y[k]), f'{msg}{k}: máx. dif. {np.max(np.abs(np.asarray(x[k], float) - np.asarray(y[k], float)))}')

class T1_AdrianIdentico(unittest.TestCase):
    def test_version_activa(self):
        # desde la exclusión de conciertos (17-dic) la activa es v2-knn20+sc: ver test_conciertos.py
        self.assertIn(model.version_activa(A), ('v2-knn20', 'v2-knn20+sc'))
        self.assertEqual(model.versiones_sombra(A), [])
    def test_prediccion_completa_identica_al_modelo_anterior(self):
        viejo = V2.TasteModel().fit(list(R[A].film), R[A].Rating.values)
        nuevo = model.ajustar_usuario(A, FILMS, 'v2-knn20', r=R[A])
        self.assertEqual(nuevo.delta, 0.0)
        iguales(self, salida_v2(viejo), salida(nuevo), 'Adrián ')
        self.assertTrue(np.array_equal(viejo.ridge.coef_, nuevo.ridge.coef_))  # pool.fav_directors usa la Ridge

class T2_RaquelConfigExperimental(unittest.TestCase):
    def test_igual_a_la_fase2_I182(self):
        r = R[B]; fe = model.fechas_de(r).to_numpy('datetime64[D]')
        ref = MARCO.Modelo(('I', 182, 'actual')).fit(list(r.film), r.Rating.values, fe, np.datetime64(HOY.date()))
        nuevo = model.ajustar_usuario(B, FILMS, 'v2-knn20+e1i182', r=r)
        self.assertEqual(nuevo.version, 'v2-knn20+e1i182')
        self.assertAlmostEqual(nuevo.delta, ref.delta, places=12)
        o = ref.predecir(UNI); s = salida(nuevo)
        self.assertLess(np.max(np.abs(o['pred'] - s['pred'])), 1e-12)
        self.assertLess(np.max(np.abs(o['base_modelo'] - s['nivel'])), 1e-12)
        self.assertLess(np.max(np.abs(o['afinidad'] - s['afinidad'])), 1e-12)
        print(f'\n  δ Raquel (t_ref {HOY.date()}) = {nuevo.delta:+.4f}')
    def test_se_recalcula_con_la_fecha_y_las_notas(self):
        d0 = model.ajustar_usuario(B, FILMS, r=R[B]).delta
        d7 = model.ajustar_usuario(B, FILMS, r=R[B], t_ref=HOY + pd.Timedelta(days=7)).delta
        self.assertNotEqual(d0, d7); self.assertLess(abs(d0 - d7), 0.005)
        r2 = R[B].copy(); r2.loc[r2.index[-1], 'Rating'] = 5.0; r2.loc[r2.index[-1], 'Date'] = HOY.strftime('%Y-%m-%d')
        self.assertNotEqual(model.ajustar_usuario(B, FILMS, r=r2).delta, d0)  # una nota nueva lo mueve: no es una corrección fija

class T3_Limites(unittest.TestCase):
    def test_reales(self):
        for u in (A, B):
            for v in model.VERSIONES:
                p = model.ajustar_usuario(u, FILMS, v, r=R[u]).predict(UNI)
                self.assertTrue(((p >= .5) & (p <= 5)).all(), (u, v))
    def test_extremos(self):
        for nota in (0.5, 5.0):
            r = R[B].copy(); r['Rating'] = nota; r['Date'] = HOY.strftime('%Y-%m-%d')
            m = model.ajustar_usuario(B, FILMS, r=r); p = m.predict(UNI)
            self.assertTrue(((p >= .5) & (p <= 5)).all()); self.assertTrue(np.isfinite(p).all())

class T4_SinFugaTemporal(unittest.TestCase):
    """Con fecha de referencia t, nada fechado después de t influye en la predicción completa (recta, residuos,
    vecinos, δ, explicaciones). Se comprueba en ambas versiones y para ambos usuarios."""
    T = pd.Timestamp('2025-07-01')
    def _sub(self, r, t):
        return r[model.fechas_de(r) <= t].reset_index(drop=True)
    def test_futuro_no_influye(self):
        rng = np.random.default_rng(0)
        for u in (A, B):
            r = R[u]; fut = (model.fechas_de(r) > self.T).to_numpy()
            self.assertTrue(fut.any())
            r_alt = r.copy(); r_alt.loc[fut, 'Rating'] = rng.choice(np.arange(.5, 5.01, .5), fut.sum())  # notas futuras cambiadas
            vistas = {f['slug'] for f in r.film}
            extra = [f for f in UNI if f['slug'] not in vistas][:25]                                     # + pelis futuras inventadas
            r_alt = pd.concat([r_alt, pd.DataFrame({'film': extra, 'Rating': 5.0, 'Date': '2026-01-01'})], ignore_index=True)
            for v in model.VERSIONES:
                ref = model.ajustar_usuario(u, FILMS, v, self.T, self._sub(r, self.T))   # solo el pasado
                iguales(self, salida(ref), salida(model.ajustar_usuario(u, FILMS, v, self.T, r)), f'{u} {v} con futuro ')
                iguales(self, salida(ref), salida(model.ajustar_usuario(u, FILMS, v, self.T, r_alt)), f'{u} {v} futuro alterado ')
    def test_produccion_nota_de_manana(self):
        for u in (A, B):
            r2 = pd.concat([R[u], pd.DataFrame({'film': [UNI[0]], 'Rating': [0.5], 'Date': [(HOY + pd.Timedelta(days=1)).strftime('%Y-%m-%d')]})], ignore_index=True)
            iguales(self, salida(model.ajustar_usuario(u, FILMS, r=R[u])), salida(model.ajustar_usuario(u, FILMS, r=r2)), u + ' ')
    def test_control_el_pasado_si_influye(self):
        r = R[B].copy(); pas = np.where((model.fechas_de(r) <= self.T).to_numpy())[0][:30]
        r.loc[pas, 'Rating'] = 0.5
        a = salida(model.ajustar_usuario(B, FILMS, t_ref=self.T, r=self._sub(R[B], self.T)))
        b = salida(model.ajustar_usuario(B, FILMS, t_ref=self.T, r=self._sub(r, self.T)))
        self.assertFalse(np.array_equal(a['pred'], b['pred']))  # la prueba no es trivial

class T5_SombraModeloAnterior(unittest.TestCase):
    def test_sombra_raquel_igual_al_modelo_anterior(self):
        self.assertIn('v2-knn20', model.versiones_sombra(B))
        viejo = V2.TasteModel().fit(list(R[B].film), R[B].Rating.values)
        som = model.ajustar_usuario(B, FILMS, 'v2-knn20', r=R[B])
        iguales(self, salida_v2(viejo), salida(som), 'sombra ')

class T7_FalloSeguro(unittest.TestCase):
    def _con(self, contenido):
        d = tempfile.mkdtemp(); p = os.path.join(d, 'modelos.json')
        if contenido is not None:
            with open(p, 'w') as fh: fh.write(contenido)
        viejo, model.MODELOS = model.MODELOS, p
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return model.version_activa(A), model.version_activa(B), model.versiones_sombra(B)
        finally: model.MODELOS = viejo
    def test_sin_archivo_roto_o_desconocida(self):
        for c in (None, '{roto', json.dumps({'activo': {B: 'v9-inventada'}, 'sombra': {B: ['v9', 'v2-knn20']}})):
            a, b, s = self._con(c)
            self.assertEqual((a, b), ('v2-knn20', 'v2-knn20')); self.assertEqual(s, [])
    def test_reversion(self):
        self.assertEqual(self._con(json.dumps({'activo': {B: 'v2-knn20'}, 'sombra': {B: ['v2-knn20+e1i182']}})),
                         ('v2-knn20', 'v2-knn20', ['v2-knn20+e1i182']))
    def test_temporal_sin_fechas_falla_explicitamente(self):
        with self.assertRaises(ValueError): model.TasteModel(version='v2-knn20+e1i182').fit(list(R[B].film), R[B].Rating.values)
    def test_fechas_vacias(self):
        r = R[B].copy(); r.loc[r.index[:5], 'Date'] = ''
        with contextlib.redirect_stdout(io.StringIO()) as o:
            p = model.ajustar_usuario(B, FILMS, r=r).predict(UNI[:50])
        self.assertIn('sin fecha', o.getvalue()); self.assertTrue(np.isfinite(p).all())

if __name__ == '__main__':
    unittest.main(verbosity=2)
