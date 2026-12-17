"""Modelo de gustos por usuario. Predice la nota (0,5–5) de una película.

Dos etapas (elegidas por validación cruzada, ver validate.py):
 1) base = a + b·(nota media de Letterboxd)   -> captura cuánto sigue el usuario al consenso
 2) + afinidad personal: media (ponderada por parecido) del residuo de tus 20 pelis vistas más parecidas
    (temáticas, director, actores, géneros, país, estudio, década). Sustituye al ridge de la v1: valida mejor
    y permite explicar "porque te gustó X".
Pensado para varios usuarios: TasteModel().fit(...) por usuario; el modo pareja combinará modelos."""
import json, os, collections
import numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.feature_extraction import DictVectorizer
from sklearn.preprocessing import normalize
import math

BASE = os.path.dirname(os.path.abspath(__file__))
FILMS = os.path.join(BASE, 'data', 'films.json')
USERS = os.path.join(BASE, 'data', 'users')
GROUPS = {'genres': ('género', 3), 'countries': ('país', 3), 'directors': ('director', 2), 'actors': ('actor', 3)}
MODEL_VERSION = 'v2-knn20'  # súbela si cambia el algoritmo (lo usa seguimiento/ para separar métricas)
ALPHA = 20.0
PRIOR = 3.3  # media usada si la peli no tiene nota media fiable

def load_films():
    return json.load(open(FILMS))

def load_ratings(user, films=None):
    films = films or load_films()
    r = pd.read_csv(os.path.join(USERS, user, 'ratings.csv'))
    r['film'] = r['Letterboxd URI'].map(films)
    return r[r.film.notna()].reset_index(drop=True)

def lbx_avg(f):
    a, n = f.get('avg'), f.get('n_ratings') or 0
    return a if a is not None and n >= 50 else None

SIMW = {'themes': 1.0, 'directors': 3.0, 'actors': 0.7, 'genres': 0.5, 'countries': 0.5, 'studios': 0.5}
K_NN, SHRINK = 20, 0.5

class TasteModel:
    def __init__(self, alpha=ALPHA):
        self.alpha = alpha

    def _base(self, films):
        return np.array([self.a + self.b * (lbx_avg(f) if lbx_avg(f) is not None else self.fill) for f in films])

    def _X(self, films):
        M = np.zeros((len(films), len(self.vocab)))
        for i, f in enumerate(films):
            for g in GROUPS:
                for v in set(f.get(g) or []):
                    j = self.idx.get((g, v))
                    if j is not None: M[i, j] = 1
        return M

    def fit(self, films, y):
        y = np.asarray(y, float)
        av = np.array([lbx_avg(f) if lbx_avg(f) is not None else np.nan for f in films]); ok = ~np.isnan(av)
        self.b, self.a = np.polyfit(av[ok], y[ok], 1)
        self.fill = PRIOR
        cnt = collections.Counter((g, v) for f in films for g in GROUPS for v in set(f.get(g) or []))
        self.vocab = [k for k, n in cnt.items() if n >= GROUPS[k[0]][1]]
        self.idx = {k: i for i, k in enumerate(self.vocab)}
        res = y - self._base(films)
        self.ridge = Ridge(alpha=self.alpha).fit(self._X(films), res)
        self.coef = dict(zip(self.vocab, self.ridge.coef_))
        # vecinos
        self.df = collections.Counter((g, v) for f in films for g in SIMW for v in set(f.get(g) or []))
        self.N = len(films)
        self.dv = DictVectorizer()
        self.T = normalize(self.dv.fit_transform([self._feat(f) for f in films]))
        self.res, self.y, self.train = res, y, films
        return self

    def _feat(self, f):
        v = {}
        for g, w in SIMW.items():
            for x in set(f.get(g) or []):
                v[g + ':' + x] = w * math.log((self.N + 1) / (self.df.get((g, x), 0) + 1))
        if f.get('year'): v['dec:%d' % (f['year'] // 10)] = 1.0
        return v

    def _nn(self, films):
        S = (normalize(self.dv.transform([self._feat(f) for f in films])) @ self.T.T).toarray()
        for i, f in enumerate(films):  # no compararse consigo misma
            for j, t in enumerate(self.train):
                if t is f or t.get('slug') == f.get('slug'): S[i, j] = 0
        idx = np.argsort(-S, axis=1)[:, :K_NN]
        return S, idx

    def affinity(self, films, S=None, idx=None):
        if S is None: S, idx = self._nn(films)
        w = np.take_along_axis(S, idx, 1)
        return (w * self.res[idx]).sum(1) / (w.sum(1) + SHRINK)

    def predict(self, films):
        return np.clip(self._base(films) + self.affinity(films), 0.5, 5.0)

    def because(self, films, k=3, S=None, idx=None):
        """Pelis vistas más parecidas que te gustaron más que al público (o con nota >= 4)."""
        if S is None: S, idx = self._nn(films)
        out = []
        for i in range(len(films)):
            js = [j for j in idx[i] if S[i, j] > 0.12 and (self.res[j] > 0.2 or self.y[j] >= 4.5)][:k]
            out.append([f"{self.train[j]['name']} ({self.y[j]:g})" for j in js])
        return out

    def explain(self, f, k=3):
        """Razones: punto de partida (media Letterboxd), afinidad personal y pelis parecidas que te gustaron."""
        av = lbx_avg(f)
        out = [f'media Letterboxd {av:.2f} → base {np.clip(self.a + self.b * av, .5, 5):.2f}' if av is not None
               else 'sin media fiable en Letterboxd: predicción menos segura']
        S, idx = self._nn([f])
        out.append(f'afinidad personal {self.affinity([f], S, idx)[0]:+.2f}')
        b = self.because([f], k, S, idx)[0]
        if b: out.append('se parece a ' + ', '.join(b))
        return out

def cross_validate(films, y, k=10, seeds=(0, 1, 2, 3, 4), alpha=ALPHA):
    y = np.asarray(y, float); res = collections.defaultdict(list); errs = []
    for s in seeds:
        folds = np.random.default_rng(s).permutation(len(y)) % k
        P = {n: np.zeros(len(y)) for n in ('modelo', 'solo media Letterboxd', 'nota media del usuario')}
        for i in range(k):
            tr, te = folds != i, folds == i
            ftr = [films[j] for j in np.where(tr)[0]]; fte = [films[j] for j in np.where(te)[0]]
            m = TasteModel(alpha).fit(ftr, y[tr])
            P['modelo'][te] = m.predict(fte)
            P['solo media Letterboxd'][te] = np.clip(m._base(fte), .5, 5)
            P['nota media del usuario'][te] = y[tr].mean()
        for n, p in P.items():
            e = y - p
            res[n].append([np.mean(np.abs(e)), np.sqrt(np.mean(e ** 2)), np.mean(np.abs(e) <= .5 + 1e-9), np.mean(np.abs(e) <= 1 + 1e-9)])
        errs.append(y - P['modelo'])
    table = {n: dict(zip(['MAE', 'RMSE', 'acierto ±0,5', 'acierto ±1'], np.mean(v, 0))) for n, v in res.items()}
    return table, np.concatenate(errs)
