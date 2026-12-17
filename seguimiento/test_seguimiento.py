"""Pruebas del seguimiento con datos de juguete: python3 -m unittest seguimiento/test_seguimiento.py"""
import os, sys, unittest, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
import nucleo as N

def foto(u, k, fecha, pred, base=3.0):
    return {'usuario': u, 'clave': k, 'tmdb': k, 'slug': 's' + k, 'fecha_pred': fecha, 'version': 'v', 'hash_modelo': 'h', 'pred': pred,
            'pred_base': base, 'media_lb': 3.5, 'n_notas_lb': 1000, 'n_entreno': 100, 'origen': 'candidata', 'vista_sin_nota': ''}
P = lambda rows: pd.DataFrame(rows, columns=N.PEND_COLS)
H0 = pd.DataFrame(columns=N.HIST_COLS)
META = {k: ('Peli ' + k, 2020, 's' + k, k) for k in '123456789'}

class T(unittest.TestCase):
    def test_primera_ejecucion_no_evalua(self):
        h, p, c, r = N.evaluar(P([]), H0, {'a': {'1': (4.0, '')}}, {'a': {'1'}}, None, '2026-12-20', META)
        self.assertEqual(len(h), 0); self.assertEqual(c, {'a': ['1']}); self.assertTrue(r['primera_ejecucion'])

    def test_nueva_con_prediccion_y_sin_prediccion(self):
        pend = P([foto('a', '1', '2026-12-13T06:00', 3.5, 3.0)])
        notas = {'a': {'0': (3.0, ''), '1': (4.0, '2026-12-15'), '2': (2.0, '')}}
        h, p, c, r = N.evaluar(pend, H0, notas, {'a': set(notas['a'])}, {'a': ['0']}, '2026-12-20', META)
        self.assertEqual(len(h), 2)
        x = h.set_index('clave')
        self.assertEqual(x.at['1', 'valida'], 'si'); self.assertAlmostEqual(x.at['1', 'err'], -0.5); self.assertAlmostEqual(x.at['1', 'err_abs_base'], 1.0)
        self.assertEqual(x.at['2', 'valida'], 'no'); self.assertEqual(x.at['2', 'motivo_exclusion'], 'sin_prediccion')
        self.assertEqual(len(p), 0)  # lo evaluado sale de pendientes

    def test_usa_la_prediccion_anterior_al_visionado(self):
        pend = P([foto('a', '1', '2026-12-06T06:00', 3.1), foto('a', '1', '2026-12-13T06:00', 3.9)])
        notas = {'a': {'1': (4.0, '2026-12-10')}}  # vista el 10: vale la del 6, no la del 13
        h, *_ = N.evaluar(pend, H0, notas, {'a': {'1'}}, {'a': []}, '2026-12-20', META)
        self.assertEqual(h.iloc[0].fecha_pred, '2026-12-06T06:00')
        notas = {'a': {'1': (4.0, '2026-12-01')}}  # vista antes de todas: excluida
        h, *_ = N.evaluar(pend, H0, notas, {'a': {'1'}}, {'a': []}, '2026-12-20', META)
        self.assertEqual(h.iloc[0].motivo_exclusion, 'prediccion_posterior_al_visionado')
        notas = {'a': {'1': (4.0, '')}}  # sin fecha fiable: la más reciente
        h, *_ = N.evaluar(pend, H0, notas, {'a': {'1'}}, {'a': []}, '2026-12-20', META)
        self.assertEqual(h.iloc[0].fecha_pred, '2026-12-13T06:00'); self.assertEqual(h.iloc[0].fecha_vista_fiable, 'no')

    def test_idempotente(self):
        pend = P([foto('a', '1', '2026-12-13T06:00', 3.5)])
        notas = {'a': {'1': (4.0, '')}}
        h, p, c, _ = N.evaluar(pend, H0, notas, {'a': {'1'}}, {'a': []}, '2026-12-20', META)
        h2, p2, c2, _ = N.evaluar(p, h, notas, {'a': {'1'}}, c, '2026-12-20', META)
        h3, *_ = N.evaluar(p, h, notas, {'a': {'1'}}, {'a': []}, '2026-12-20', META)  # aunque se pierda el estado
        self.assertEqual(len(h2), 1); self.assertEqual(len(h3), 1)

    def test_vista_sin_nota_y_nota_posterior(self):
        pend = P([foto('a', '1', '2026-12-13T06:00', 3.5)])
        h, p, c, r = N.evaluar(pend, H0, {'a': {}}, {'a': {'1'}}, {'a': []}, '2026-12-20', META)
        self.assertEqual(p.iloc[0].vista_sin_nota, '2026-12-20')
        # la foto siguiente no la sustituye (ya vista): conserva la predicción previa
        p = N.fusionar_foto(p, P([foto('a', '1', '2026-12-20T07:00', 1.0)]), set(), {'a': {'1'}}, '2026-12-20')
        self.assertEqual(list(p.pred), [3.5])
        h, p, c, r = N.evaluar(p, h, {'a': {'1': (5.0, '')}}, {'a': {'1'}}, c, '2027-01-10', META)
        self.assertEqual(h.iloc[0].valida, 'si'); self.assertAlmostEqual(h.iloc[0].pred, 3.5)

    def test_cambio_de_nota(self):
        pend = P([foto('a', '1', '2026-12-13T06:00', 3.5)])
        h, p, c, _ = N.evaluar(pend, H0, {'a': {'1': (4.0, '')}}, {'a': {'1'}}, {'a': []}, '2026-12-20', META)
        h, p, c, r = N.evaluar(p, h, {'a': {'1': (3.0, '')}}, {'a': {'1'}}, c, '2026-12-27', META)
        x = h.iloc[0]
        self.assertEqual((x.nota_real, x.nota_actual, x.fecha_cambio_nota), (4.0, 3.0, '2026-12-27')); self.assertAlmostEqual(x.err, -0.5)

    def test_revisionado_no_se_evalua(self):
        # vista antes de la primera foto: la foto no la incluye; al puntuarla (o cambiar la nota) no hay predicción válida
        p = N.fusionar_foto(P([]), P([foto('a', '1', '2026-12-13T06:00', 3.5)]), set(), {'a': {'1'}}, '2026-12-13')
        self.assertEqual(len(p), 0)

    def test_foto_conserva_dos_y_sustituye_mismo_dia(self):
        p = P([])
        for d, v in [('2026-12-06T06:00', 3.0), ('2026-12-13T06:00', 3.2), ('2026-12-20T06:00', 3.4), ('2026-12-20T06:00', 3.5)]:
            p = N.fusionar_foto(p, P([foto('a', '1', d, v)]), set(), {'a': set()}, d[:10])
        self.assertEqual(list(p.fecha_pred), ['2026-12-13T06:00', '2026-12-20T06:00']); self.assertEqual(list(p.pred), [3.2, 3.5])

    def test_caduca_vista_sin_nota(self):
        x = foto('a', '1', '2026-01-01T06:00', 3.0); x['vista_sin_nota'] = '2026-01-05'
        p = N.fusionar_foto(P([x]), P([]), set(), {'a': {'1'}}, '2026-12-20')
        self.assertEqual(len(p), 0)

    def test_escritura_y_lectura(self):
        d = tempfile.mkdtemp(); f = os.path.join(d, 'x', 'p.csv.gz')
        p = P([foto('a', '0012', '2026-12-13T06:00', 3.456)])
        N.escribir(p, f, N.PEND_COLS); q = N.leer(f, N.PEND_COLS)
        self.assertEqual(q.clave[0], '0012'); self.assertAlmostEqual(q.pred[0], 3.456)

    def test_metricas(self):
        pend = P([foto('a', str(i), '2026-12-13T06:00', 3.0 + i / 10, 3.0) for i in range(1, 6)])
        notas = {'a': {str(i): (3.0 + i / 10, '') for i in range(1, 6)}}
        h, *_ = N.evaluar(pend, H0, notas, {'a': set(notas['a'])}, {'a': []}, '2026-12-20', META)
        m = N.metricas(h, '2026-12-20')['usuarios']['a']
        self.assertEqual(m['total']['n'], 5); self.assertEqual(m['total']['modelo']['mae'], 0.0)
        self.assertEqual(m['total']['comparacion']['conclusion'], 'no concluyente')  # n < 30
        self.assertIn('muestra pequeña', m['total']['aviso'])

if __name__ == '__main__':
    unittest.main()
