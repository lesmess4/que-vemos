"""Pruebas de «Os recuerda a» con RRF (fases 0 y 1, rama recuerda-rrf) con los datos reales de data/.
No toca data/: los cambios de configuración se simulan sustituyendo funciones en memoria.
Uso: cd /tmp && python3 -I <motor>/pruebas/test_recuerda.py"""
import os, sys, json, unittest
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ); sys.path.insert(0, os.path.join(RAIZ, 'semantica'))
import numpy as np
import model, explicaciones as X, vectores

A, B = 'lesmess4', 'raquelalonso22'
FILMS = model.load_films()
UNI = list({f['slug']: f for f in FILMS.values() if (f.get('runtime') or 0) <= 240}.values())
M = {u: model.ajustar_usuario(u, FILMS, r=model.load_ratings(u, FILMS)) for u in (A, B)}
NN = {u: M[u]._nn(UNI) for u in (A, B)}
V = vectores.cargar()
def con(modo, reglas='v1'):
    X.config = lambda: {'recuerda': modo, 'recuerda_reglas': reglas}
def titulo(c): return c.rsplit(' (', 1)[0]

class T1_Notas(unittest.TestCase):
    def test_predicciones_identicas(self):
        for u in (A, B):
            S, idx = NN[u]; p0 = M[u].predict(UNI, S, idx).copy(); a0 = M[u].affinity(UNI, S, idx).copy()
            con('rrf'); X.parecidas(M[u], UNI, 3, S, idx)
            np.testing.assert_array_equal(p0, M[u].predict(UNI, S, idx)); np.testing.assert_array_equal(a0, M[u].affinity(UNI, S, idx))

class T2_Modos(unittest.TestCase):
    def test_knn_es_lo_de_siempre(self):
        for u in (A, B):
            S, idx = NN[u]; con('knn')
            self.assertEqual(X.parecidas(M[u], UNI, 3, S, idx), M[u].because(UNI, 3, S, idx))
    def test_sin_archivo_es_knn(self):
        X.config = X.__class__ and __import__('importlib').reload(X).config   # config real con archivo ausente
        X.FUNCIONES = '/nonexistent/funciones.json'
        self.assertEqual(X.config()['recuerda'], 'knn')
    def test_rrf_cambia_solo_explicaciones_y_0_a_3(self):
        for u in (A, B):
            S, idx = NN[u]; con('rrf'); L = X.parecidas(M[u], UNI, 3, S, idx)
            self.assertTrue(all(0 <= len(l) <= 3 for l in L))
            self.assertTrue(any(len(l) == 0 for l in L))                   # se permite no mostrar ninguna

class T3_Reglas(unittest.TestCase):
    def test_historial_propio_nota_y_conciertos(self):
        for u in (A, B):
            S, idx = NN[u]; con('rrf'); L = X.parecidas(M[u], UNI, 3, S, idx); m = M[u]
            nota = {t['name']: y for t, y in zip(m.train, m.y)}
            for f, l in zip(UNI, L):
                if model.es_concierto(f): self.assertEqual(l, [], f['name'])
                for c in l:
                    self.assertIn(titulo(c), nota, f'{u}: {c} no está en su historial')
                    self.assertGreaterEqual(float(c.rsplit('(', 1)[1][:-1]), 3.5)
            conc_tr = {t['name'] for t in m.train if model.es_concierto(t)}
            self.assertFalse(conc_tr & {titulo(c) for l in L for c in l})
    def test_mismo_director_primero(self):
        f = next(x for x in UNI if x['slug'] == 'psycho')
        S, idx = M[A]._nn([f]); con('rrf')
        self.assertEqual(titulo(X.parecidas(M[A], [f], 3, S, idx)[0][0]), 'Rear Window')

class T4_Fallos(unittest.TestCase):
    def test_sin_vectores_vuelve_a_knn(self):
        con('rrf'); X._cache['v'] = None
        try:
            for u in (A, B):
                S, idx = NN[u]; self.assertEqual(X.parecidas(M[u], UNI, 3, S, idx), M[u].because(UNI, 3, S, idx))
        finally: X._cache['v'] = V
    def test_error_vuelve_a_knn(self):
        con('rrf'); X._cache['v'] = (None, None)
        try:
            S, idx = NN[A]; self.assertEqual(X.parecidas(M[A], UNI, 3, S, idx), M[A].because(UNI, 3, S, idx))
        finally: X._cache['v'] = V
    def test_falta_un_vector_no_apaga_el_resto(self):
        con('rrf'); S, idx = NN[A]; base = X.parecidas(M[A], UNI, 3, S, idx)
        vistas = {t.get('tmdb') for t in M[A].train}
        f0 = next(i for i, f in enumerate(UNI) if f.get('tmdb') in V[0] and base[i] and f.get('tmdb') not in vistas)
        pos = dict(V[0]); del pos[UNI[f0]['tmdb']]; X._cache['v'] = (pos, V[1])
        try:
            L = X.parecidas(M[A], UNI, 3, S, idx)
            distintas = sum(1 for i, (a, b) in enumerate(zip(base, L)) if a != b and i != f0)
            self.assertEqual(distintas, 0)                             # el resto sigue igual, con RRF
            self.assertNotEqual(L, M[A].because(UNI, 3, S, idx))
        finally: X._cache['v'] = V

class T5_Firma(unittest.TestCase):
    def test_firma_expl_cambia_con_el_modo(self):
        import firma_modelos as F, importlib
        sys.modules['explicaciones'].config = lambda: {'recuerda': 'knn', 'recuerda_reglas': 'v1'}
        a = F.firma_expl()
        sys.modules['explicaciones'].config = lambda: {'recuerda': 'rrf', 'recuerda_reglas': 'v1'}
        b = F.firma_expl()
        sys.modules['explicaciones'].config = lambda: {'recuerda': 'rrf', 'recuerda_reglas': 'v2'}
        c = F.firma_expl()
        self.assertEqual(a, 'knn'); self.assertTrue(b.startswith('rrf-')); self.assertNotEqual(b, c)
        self.assertNotIn('explicaciones', F.firma())                  # no entra en la firma de modelos (sin foto)

if __name__ == '__main__':
    unittest.main(verbosity=2)
