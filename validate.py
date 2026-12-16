"""Validación cruzada (10 particiones × 5 semillas) y guarda los márgenes de error."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, model
user = sys.argv[1] if len(sys.argv) > 1 else 'lesmess4'
r = model.load_ratings(user)
t, e = model.cross_validate(list(r.film), r.Rating.values)
for n, v in t.items():
    print(f'{n:24s} ' + '  '.join(f'{k} {x:.3f}' for k, x in v.items()))
meta = {'err_q10': float(np.quantile(e, .1)), 'err_q90': float(np.quantile(e, .9)), 'cv': t, 'n': len(r)}
json.dump(meta, open(os.path.join(model.USERS, user, 'model_meta.json'), 'w'), ensure_ascii=False, indent=1)
print('margen 80 %:', round(meta['err_q10'], 2), round(meta['err_q90'], 2))
