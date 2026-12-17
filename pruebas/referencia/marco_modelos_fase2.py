"""Variantes experimentales del modelo. Heredan del modelo de producción (copia exacta verificada) sin modificarlo.

Config = (temporal, h, norma):
  temporal ∈ {None, 'A', 'I'}   A = recta sobre la media LB ponderada por antigüedad; I = desplazamiento del intercepto
  h        semivida en días (None si temporal es None)
  norma    ∈ {'actual', 'completa', 'lineal'}  actual = producción; completa = coseno exacto (rasgos desconocidos
           cuentan en la norma) = S·sqrt(masa conocida); lineal = S·(masa conocida) [exploratoria]
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import numpy as np
import model_v2_17dic as M

K0_INTERCEPTO = 10.0
EXP_NORMA = {'actual': 0.0, 'completa': 0.5, 'lineal': 1.0}


def nombre(cfg):
    t, h, n = cfg
    s = 'P' if t is None else f'{t}{h}'
    return s + ('' if n == 'actual' else f'+{n}')


class Modelo(M.TasteModel):
    def __init__(self, cfg=(None, None, 'actual')):
        super().__init__()
        self.temporal, self.h, self.norma = cfg
        self.cfg = cfg

    def fit(self, films, y, fechas=None, t_ref=None):
        y = np.asarray(y, float)
        if self.temporal is not None:
            edad = (np.datetime64(t_ref, 'D') - np.asarray(fechas, 'datetime64[D]')).astype(float)
            if (edad < 0).any(): raise ValueError('información futura en el entrenamiento')
            w = 0.5 ** (edad / self.h)
        else:
            w = np.ones(len(y))
        av = np.array([M.lbx_avg(f) if M.lbx_avg(f) is not None else np.nan for f in films]); ok = ~np.isnan(av)
        if self.temporal == 'A':
            self.b, self.a = np.polyfit(av[ok], y[ok], 1, w=np.sqrt(w[ok]))
        else:
            self.b, self.a = np.polyfit(av[ok], y[ok], 1)
        self.fill = M.PRIOR
        res = y - self._base(films)
        self.delta = float((w * res).sum() / (w.sum() + K0_INTERCEPTO)) if self.temporal == 'I' else 0.0
        # vecinos: idéntico a producción (la Ridge no interviene en predict y se omite)
        import collections, math
        self.df = collections.Counter((g, v) for f in films for g in M.SIMW for v in set(f.get(g) or []))
        self.N = len(films)
        self.dv = M.DictVectorizer()
        self.T = M.normalize(self.dv.fit_transform([self._feat(f) for f in films]))
        self.res, self.y, self.train = res, y, films
        self.dirs_vistos = set(d for f in films for d in (f.get('directors') or []))
        return self

    def _conocida(self, films):
        """Fracción de la masa (norma²) del vector de cada peli que existe en el vocabulario de entrenamiento."""
        feats = [self._feat(f) for f in films]
        X = self.dv.transform(feats)
        tot = np.array([sum(v * v for v in d.values()) for d in feats])
        return np.asarray(X.multiply(X).sum(1)).ravel() / np.maximum(tot, 1e-12)

    def _nn(self, films):
        S, idx = super()._nn(films)
        g = EXP_NORMA[self.norma]
        if g:
            S = S * (self._conocida(films) ** g)[:, None]  # factor constante por fila: no cambia qué vecinos, solo cuánto pesan
        return S, idx

    def predecir(self, films):
        S, idx = self._nn(films)
        base = self._base(films)
        af = self.affinity(films, S, idx)
        w = np.take_along_axis(S, idx, 1)
        return {'pred': np.clip(base + self.delta + af, .5, 5), 'base_modelo': base + self.delta, 'afinidad': af,
                'sim1': w[:, 0], 'suma_sim': w.sum(1), 'conocida': self._conocida(films),
                'director_nuevo': np.array([not (set(f.get('directors') or []) & self.dirs_vistos) for f in films]),
                'n_porque': np.array([sum(1 for j in idx[i] if S[i, j] > 0.12 and (self.res[j] > .2 or self.y[j] >= 4.5)) for i in range(len(films))])}


class Base(Modelo):
    """Referencia B: solo la recta de producción sobre la media LB."""
    def __init__(self):
        super().__init__((None, None, 'actual'))

    def predecir(self, films):
        out = super().predecir(films)
        out['pred'] = np.clip(self._base(films), .5, 5); out['afinidad'] = np.zeros(len(films))
        return out
