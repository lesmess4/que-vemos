"""Modelo de gustos por usuario. Predice la nota (0,5–5) de una película.

Dos etapas (elegidas por validación cruzada, ver validate.py):
 1) base = a + b·(nota media de Letterboxd)   -> captura cuánto sigue el usuario al consenso
 2) + afinidad personal: media (ponderada por parecido) del residuo de tus 20 pelis vistas más parecidas
    (temáticas, director, actores, géneros, país, estudio, década). Sustituye al ridge de la v1: valida mejor
    y permite explicar "porque te gustó X".
Pensado para varios usuarios: TasteModel().fit(...) por usuario; el modo pareja combinará modelos."""
import json, os, re, collections
import numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.feature_extraction import DictVectorizer
from sklearn.preprocessing import normalize
import math

BASE = os.path.dirname(os.path.abspath(__file__))
FILMS = os.path.join(BASE, 'data', 'films.json')
USERS = os.path.join(BASE, 'data', 'users')
GROUPS = {'genres': ('género', 3), 'countries': ('país', 3), 'directors': ('director', 2), 'actors': ('actor', 3)}
MODEL_VERSION = 'v2-knn20'  # versión por defecto (Adrián). Cada usuario usa la de data/modelos.json
# Versiones disponibles. Añadir una versión nueva = una entrada aquí (no cambiar las existentes).
#  v2-knn20: recta sobre la media de Letterboxd + afinidad kNN (20 vecinos) sobre los residuos.
#  v2-knn20+e1i182: igual + desplazamiento de nivel por deriva (E1 tipo I, Fase 2): δ = Σw·r/(Σw+10),
#     w = 0,5^(edad en días/182) respecto a la fecha de referencia, r = nota − recta. Recta, residuos y vecinos sin cambios.
#  …+sc: igual, pero las grabaciones de conciertos y especiales musicales (es_concierto) no entran en el entrenamiento
#     (recta, residuos, Ridge, vecinos y δ) y su nota prevista es solo la recta (+ δ), sin afinidad ni «porque».
VERSIONES = {'v2-knn20': {'temporal': None},
             'v2-knn20+e1i182': {'temporal': 'I', 'semivida': 182, 'k0': 10},
             'v2-knn20+sc': {'temporal': None, 'sin_conciertos': True},
             'v2-knn20+e1i182+sc': {'temporal': 'I', 'semivida': 182, 'k0': 10, 'sin_conciertos': True}}
MODELOS = os.path.join(BASE, 'data', 'modelos.json')
ALPHA = 20.0
PRIOR = 3.3  # media usada si la peli no tiene nota media fiable

def load_films():
    return json.load(open(FILMS))

def load_ratings(user, films=None):
    films = films or load_films()
    r = pd.read_csv(os.path.join(USERS, user, 'ratings.csv'))
    r['film'] = r['Letterboxd URI'].map(films)
    return r[r.film.notna()].reset_index(drop=True)

# Grabaciones de conciertos y especiales musicales (no documentales narrativos, biopics ni ficción musical).
# Regla: géneros de Letterboxd solo música (+ documental / película de TV) y un título que lo diga. Si la peli también es
# «documental», solo cuentan indicios fuertes («Live at…», «in Concert», «Concert Film»…); ante la duda, no es concierto.
# Casos sueltos: añadir su slug de Letterboxd a CONCIERTO_SI o CONCIERTO_NO.
CONCIERTO_SI, CONCIERTO_NO = set(), set()
_C_FUERTE = re.compile(r"\blive (at|in|from|on)\b|\bin concert\b|\bconcert (film|special)\b|\bconcierto\b|\ben (vivo|directo)\b"
                       r"|\bunplugged\b|\blive!|: live\b|\blive -|- live\b|\blive broadcast|\blive and direct\b|\(live\b", re.I)
_C_DEBIL = re.compile(r"\blive\b|\btour\b|\bone night\b|\bperformances?\b|\bapple music\b|\bconcert\b|\bspecial\b"
                      r"|\bstadium\b|\barena\b|\ban evening with\b|\ba night at the\b", re.I)

def es_concierto(f):
    s = f.get('slug')
    if s in CONCIERTO_SI: return True
    if s in CONCIERTO_NO: return False
    g = set(f.get('genres') or [])
    if 'music' not in g or not g <= {'music', 'documentary', 'tv-movie'}: return False
    t = f.get('name') or ''
    return bool(_C_FUERTE.search(t)) or ('documentary' not in g and bool(_C_DEBIL.search(t)))

def lbx_avg(f):
    a, n = f.get('avg'), f.get('n_ratings') or 0
    return a if a is not None and n >= 50 else None

SIMW = {'themes': 1.0, 'directors': 3.0, 'actors': 0.7, 'genres': 0.5, 'countries': 0.5, 'studios': 0.5}
K_NN, SHRINK = 20, 0.5

def modelos():
    """{'activo': {usuario: versión}, 'sombra': {usuario: [versiones]}} desde data/modelos.json.
    Fallo seguro: si falta, no se lee o nombra una versión desconocida -> v2-knn20 (con aviso)."""
    try:
        with open(MODELOS) as fh: m = json.load(fh)
        act, som = dict(m.get('activo') or {}), {u: list(v) for u, v in (m.get('sombra') or {}).items()}
    except Exception as e:
        print(f'AVISO modelos.json ilegible ({type(e).__name__}); todos con {MODEL_VERSION}', flush=True)
        return {'activo': {}, 'sombra': {}}
    for u, v in list(act.items()):
        if v not in VERSIONES:
            print(f'AVISO versión desconocida {v!r} para {u}; uso {MODEL_VERSION}', flush=True); act[u] = MODEL_VERSION
    som = {u: [v for v in vs if v in VERSIONES and v != act.get(u, MODEL_VERSION)] for u, vs in som.items()}
    return {'activo': act, 'sombra': som}

def version_activa(user):
    return modelos()['activo'].get(user, MODEL_VERSION)

def versiones_sombra(user):
    return modelos()['sombra'].get(user, [])

def hoy_madrid():
    """Fecha de referencia de producción (pd.Timestamp a medianoche): la variable MODELO_T_REF (AAAA-MM-DD) si existe
    (refresh.sh y refresh_cines.sh la fijan para que todos los archivos publicados usen la misma); si no, hoy en Madrid."""
    if os.environ.get('MODELO_T_REF'): return pd.Timestamp(os.environ['MODELO_T_REF']).normalize()
    import datetime
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo('Europe/Madrid')
    except Exception:
        tz = datetime.timezone(datetime.timedelta(hours=1))
    return pd.Timestamp(datetime.datetime.now(tz).date())

def fechas_de(r):
    """Fechas de las notas (columna Date de ratings.csv); vacías o ilegibles -> NaT."""
    return pd.to_datetime(r['Date'], errors='coerce') if 'Date' in r else pd.Series(pd.NaT, index=r.index)

def ajustar_usuario(user, films=None, version=None, t_ref=None, r=None):
    """Modelo de producción de un usuario: su versión activa (o la pedida) con fecha de referencia hoy (Madrid)."""
    films = films or load_films()
    r = load_ratings(user, films) if r is None else r
    v = version or version_activa(user)
    t = hoy_madrid() if t_ref is None else pd.Timestamp(t_ref)
    return TasteModel(version=v).fit(list(r.film), r.Rating.values, fechas_de(r), t)

class TasteModel:
    def __init__(self, alpha=ALPHA, version=MODEL_VERSION):
        if version not in VERSIONES: raise ValueError(f'versión desconocida: {version}')
        self.alpha, self.version, self.cfg = alpha, version, VERSIONES[version]
        self.delta = 0.0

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

    def fit(self, films, y, fechas=None, t_ref=None):
        """Con t_ref: solo se usan notas con fecha <= t_ref (recta, residuos, vecinos y δ); las posteriores se descartan
        enteras para que nada futuro influya. Notas sin fecha: se usan, pero pesan 0 en δ."""
        y = np.asarray(y, float); films = list(films)
        if self.cfg.get('sin_conciertos'):     # los conciertos no enseñan nada al modelo (ni a la recta ni a la afinidad)
            keep = np.array([not es_concierto(f) for f in films], bool)
            if fechas is not None: fechas = [x for x, k in zip(list(fechas), keep) if k]
            films = [f for f, k in zip(films, keep) if k]; y = y[keep]
        fe = None
        if fechas is not None:
            fe = pd.to_datetime(pd.Series(list(fechas)), errors='coerce').dt.normalize().to_numpy()
            if t_ref is not None:
                t_ref = pd.Timestamp(t_ref).normalize()
                fut = ~pd.isna(fe) & (fe > np.datetime64(t_ref))
                if fut.any():
                    keep = ~fut
                    films = [f for f, k in zip(films, keep) if k]; y, fe = y[keep], fe[keep]
        elif self.cfg['temporal']:
            raise ValueError(f'{self.version} necesita fechas y t_ref')
        self.t_ref = t_ref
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
        self.delta = 0.0
        if self.cfg['temporal'] == 'I':
            if t_ref is None: raise ValueError(f'{self.version} necesita t_ref')
            sin = pd.isna(fe)
            if sin.any(): print(f'AVISO {int(sin.sum())} notas sin fecha: pesan 0 en la corrección temporal', flush=True)
            edad = (np.datetime64(t_ref) - fe) / np.timedelta64(1, 'D')  # NaT -> nan
            w = np.where(sin, 0.0, 0.5 ** (np.nan_to_num(edad) / self.cfg['semivida']))
            self.delta = float((w * res).sum() / (w.sum() + self.cfg['k0']))
        return self

    def nivel(self, films):
        """Recta sobre la media de Letterboxd + corrección temporal δ (0 si la versión no la tiene)."""
        return self._base(films) + self.delta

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
        af = (w * self.res[idx]).sum(1) / (w.sum(1) + SHRINK)
        if self.cfg.get('sin_conciertos'):
            af = np.where([es_concierto(f) for f in films], 0.0, af)
        return af

    def predict(self, films, S=None, idx=None):
        return np.clip(self.nivel(films) + self.affinity(films, S, idx), 0.5, 5.0)

    def because(self, films, k=3, S=None, idx=None):
        """Pelis vistas más parecidas que te gustaron más que al público (o con nota >= 4)."""
        if S is None: S, idx = self._nn(films)
        out = []
        for i in range(len(films)):
            if self.cfg.get('sin_conciertos') and es_concierto(films[i]): out.append([]); continue
            js = [j for j in idx[i] if S[i, j] > 0.12 and (self.res[j] > 0.2 or self.y[j] >= 4.5)][:k]
            out.append([f"{self.train[j]['name']} ({self.y[j]:g})" for j in js])
        return out

    def explain(self, f, k=3):
        """Razones: punto de partida (media Letterboxd), afinidad personal y pelis parecidas que te gustaron."""
        av = lbx_avg(f)
        out = [f'media Letterboxd {av:.2f} → base {np.clip(self.a + self.b * av, .5, 5):.2f}' if av is not None
               else 'sin media fiable en Letterboxd: predicción menos segura']
        if self.delta: out.append(f'ajuste por tu forma reciente de puntuar {self.delta:+.2f}')
        if self.cfg.get('sin_conciertos') and es_concierto(f):
            out.append('concierto o especial musical: solo cuenta la media de Letterboxd'); return out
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
