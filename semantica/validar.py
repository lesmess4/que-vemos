"""Validación (una vez, antes de activar): e5 int8 ONNX de producción frente al e5 float32 de la F5 (sentence-transformers),
con los MISMOS textos privados de la F5. Criterios fijados de antemano: coseno medio ≥ 0,99 y solapamiento medio del
top-10 (tras centrar, en las 1 000 películas contra todo el catálogo F5) ≥ 0,80.
Uso (fuera de Actions): python3 semantica/validar.py <tmdb_textos.jsonl> <dir emb5 F5> [salida.json]"""
import sys, os, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e5, textos
TX, EMB = sys.argv[1:3]; OUT = sys.argv[3] if len(sys.argv) > 3 else None
tx = {}
for l in open(TX):
    d = json.loads(l); tx[d['tmdb']] = d
ids = json.load(open(f'{EMB}/ids.json')); F = np.load(f'{EMB}/e5_float32_sim_C.npy').astype(np.float32)
ok = np.where(np.any(F, 1))[0]
rng = np.random.default_rng(2026); m = rng.choice(ok, 1000, replace=False)
t0 = time.time(); Q = e5.Codificador().codificar([textos.receta_c(tx[ids[i]]) for i in m]); seg = time.time() - t0
cos = (Q * F[m]).sum(1)
mu = F[ok].mean(0)
def cen(X): X = X - mu; return X / np.linalg.norm(X, axis=1, keepdims=True)
Fc, Qc = cen(F[ok]), cen(Q); pos = {int(j): k for k, j in enumerate(ok)}
sol = []
for k, i in enumerate(m):
    a = Fc @ Fc[pos[int(i)]]; b = Fc @ Qc[k]
    a[pos[int(i)]] = b[pos[int(i)]] = -9
    sol.append(len(set(np.argsort(-a)[:10]) & set(np.argsort(-b)[:10])) / 10)
r = {'n': 1000, 'coseno_medio': float(cos.mean()), 'coseno_min': float(cos.min()), 'solape_top10_medio': float(np.mean(sol)),
     'seg_por_peli': seg / 1000, 'id': e5.ID, 'aprobado': bool(cos.mean() >= 0.99 and np.mean(sol) >= 0.80)}
print(json.dumps(r, indent=1))
if OUT: json.dump(r, open(OUT, 'w'), indent=1)
