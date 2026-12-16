"""Ordena la watchlist por nota prevista -> watchlist_<user>.csv"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, model, scrape
user = sys.argv[1] if len(sys.argv) > 1 else 'lesmess4'
films = model.load_films(); r = model.load_ratings(user, films)
m = model.TasteModel().fit(list(r.film), r.Rating.values)
w = pd.read_csv(os.path.join(model.USERS, user, 'watchlist.csv'))
films = scrape.ensure(list(w['Letterboxd URI']), cache=films)
w = w[w['Letterboxd URI'].isin(films)]
fl = [films[u] for u in w['Letterboxd URI']]
w['prevista'] = m.predict(fl).round(2)
w['media_lbx'] = [f.get('avg') for f in fl]; w['director'] = [', '.join(f.get('directors') or []) for f in fl]
w['generos'] = [', '.join(f.get('genres') or []) for f in fl]; w['min'] = [f.get('runtime') for f in fl]
w['razones'] = [' · '.join(m.explain(f)) for f in fl]
w = w.sort_values('prevista', ascending=False)[['Name', 'Year', 'prevista', 'media_lbx', 'director', 'generos', 'min', 'razones', 'Letterboxd URI']]
out = os.path.join(model.BASE, f'watchlist_{user}.csv'); w.to_csv(out, index=False); print(out); print(w.head(10)[['Name', 'Year', 'prevista', 'media_lbx']].to_string(index=False))
