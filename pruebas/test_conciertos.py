"""Pruebas de la exclusión de conciertos (versiones …+sc) con los datos reales de data/.
Uso: cd /tmp && python3 -I <motor>/pruebas/test_conciertos.py"""
import os, sys, unittest
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)
import numpy as np, pandas as pd
import model

A, B = 'lesmess4', 'raquelalonso22'
FILMS = model.load_films(); BYS = {f['slug']: f for f in FILMS.values()}
UNI = list({f['slug']: f for f in FILMS.values() if (f.get('runtime') or 0) <= 240}.values())
CONC = np.array([model.es_concierto(f) for f in UNI])
R = {u: model.load_ratings(u, FILMS) for u in (A, B)}

def salida(m, fl=UNI):
    S, idx = m._nn(fl)
    return {'pred': m.predict(fl, S, idx), 'nivel': m.nivel(fl), 'afinidad': m.affinity(fl, S, idx), 'porque': m.because(fl, 3, S, idx)}

class T1_Clasificacion(unittest.TestCase):
    SI = ['taylor-swift-the-eras-tour', 'harry-styles-one-night-in-manchester', 'adele-live-at-the-royal-albert-hall',
          'billie-eilish-live-at-the-o2-extended-cut', 'one-direction-where-we-are-the-concert-film', 'pink-floyd-live-at-pompeii']
    NO = ['whiplash-2014', 'a-complete-unknown', 'coco-2017', 'louis-tomlinson-all-of-those-voices', 'moonage-daydream',
          'miss-americana', 'searching-for-sugar-man', 'sound-of-metal', 'school-of-rock', 'kpop-demon-hunters', 'rocketman',
          'bohemian-rhapsody-2018', 'la-la-land', 'oppenheimer-2023']
    def test_ejemplos(self):
        for s in self.SI:
            if s in BYS: self.assertTrue(model.es_concierto(BYS[s]), s)
        for s in self.NO:
            if s in BYS: self.assertFalse(model.es_concierto(BYS[s]), s)
    def test_ficcion_musical_nunca(self):
        for f in FILMS.values():
            g = set(f.get('genres') or [])
            if g - {'music', 'documentary', 'tv-movie'}: self.assertFalse(model.es_concierto(f), f['slug'])
    def test_valoradas(self):
        self.assertEqual([f['slug'] for f in R[A].film if model.es_concierto(f)], [])
        self.assertEqual(sorted(f['slug'] for f in R[B].film if model.es_concierto(f)),
                         ['harry-styles-one-night-in-manchester', 'taylor-swift-the-eras-tour'])

class T2_Versiones(unittest.TestCase):
    def test_activas_y_sombras(self):
        self.assertEqual(model.version_activa(A), 'v2-knn20+sc')
        self.assertEqual(model.version_activa(B), 'v2-knn20+e1i182+sc')
        self.assertEqual(model.versiones_sombra(B), ['v2-knn20+e1i182', 'v2-knn20'])

class T3_Adrian(unittest.TestCase):
    def test_convencionales_identicas_y_conciertos_solo_base(self):
        v = salida(model.ajustar_usuario(A, FILMS, 'v2-knn20', r=R[A])); n = salida(model.ajustar_usuario(A, FILMS, r=R[A]))
        for k in ('pred', 'nivel', 'afinidad'): self.assertTrue(np.array_equal(v[k][~CONC], n[k][~CONC]), k)
        self.assertEqual([p for p, c in zip(v['porque'], CONC) if not c], [p for p, c in zip(n['porque'], CONC) if not c])
        self.assertTrue(np.array_equal(n['afinidad'][CONC], np.zeros(CONC.sum())))
        self.assertTrue(np.allclose(n['pred'][CONC], np.clip(n['nivel'][CONC], .5, 5)))
        self.assertTrue(all(p == [] for p, c in zip(n['porque'], CONC) if c))

class T4_Raquel(unittest.TestCase):
    def test_igual_que_sin_esas_notas(self):
        """…+sc con todas sus notas = versión anterior entrenada sin las de conciertos (en películas convencionales)."""
        r = R[B]; sin = r[~r.film.map(model.es_concierto)].reset_index(drop=True)
        a = model.ajustar_usuario(B, FILMS, r=r); b = model.ajustar_usuario(B, FILMS, 'v2-knn20+e1i182', r=sin)
        self.assertEqual(a.delta, b.delta); self.assertEqual((a.a, a.b), (b.a, b.b))
        sa, sb = salida(a), salida(b)
        for k in ('pred', 'nivel', 'afinidad'): self.assertTrue(np.array_equal(sa[k][~CONC], sb[k][~CONC]), k)
        self.assertTrue(np.allclose(sa['pred'][CONC], np.clip(sa['nivel'][CONC], .5, 5)))
    def test_concierto_futuro_no_cambia_nada(self):
        r = R[B]; c = next(f for f in UNI if model.es_concierto(f) and f['slug'] not in set(x['slug'] for x in r.film))
        r2 = pd.concat([r, pd.DataFrame([{**r.iloc[-1].to_dict(), 'film': c, 'Rating': 0.5, 'Name': c['name']}])], ignore_index=True)
        a, b = salida(model.ajustar_usuario(B, FILMS, r=r)), salida(model.ajustar_usuario(B, FILMS, r=r2))
        for k in ('pred', 'nivel', 'afinidad'): self.assertTrue(np.array_equal(a[k], b[k]), k)
    def test_explicacion(self):
        m = model.ajustar_usuario(B, FILMS, r=R[B])
        self.assertIn('solo cuenta la media de Letterboxd', ' '.join(m.explain(BYS['taylor-swift-the-eras-tour'])))

if __name__ == '__main__':
    unittest.main(verbosity=1)
