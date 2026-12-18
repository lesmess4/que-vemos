"""Receta C de la Fase 5 (sinopsis EN, o ES si falta, + keywords filtradas). Sin título, director, reparto ni estudio.
Los textos de TMDB NUNCA se guardan en el repo: viven solo en memoria o en la caché privada del ejecutor (fuera del repo)."""
import re, json, time, urllib.request, urllib.error
KW_PROD = {'aftercreditsstinger', 'duringcreditsstinger', 'woman director', 'based on novel or book', 'based on comic',
           'based on manga', 'based on play or musical', 'based on short story', 'based on video game', 'based on tv series',
           'based on young adult novel', 'based on memoir or autobiography', 'remake', 'sequel', 'prequel', 'reboot', '3d',
           'independent film', 'anime', 'live action remake', 'short film', 'shot on video', 'duringcredits', 'aftercredits',
           'animation', 'cgi animation', 'adult animation', 'musical', 'biography', 'documentary', 'concert film', 'concert',
           'live performance', 'based on true story', 'based on real person', 'semi autobiographical', 'loosely based on true story',
           'directorial debut', 'female protagonist', 'male protagonist', 'remake of foreign film', 'cult film', 'b movie',
           'sequel to cult favorite', 'part of trilogy'}
LUGARES = {'usa', 'united states', 'france', 'japan', 'italy', 'germany', 'spain', 'england', 'mexico', 'korea', 'south korea',
           'china', 'hong kong', 'india', 'russia', 'ireland', 'scotland', 'australia', 'canada', 'brazil', 'argentina', 'iran',
           'new york city', 'new york', 'california', 'texas', 'new jersey', 'las vegas', 'florida'}
def es_lugar(k): return bool(re.search(r', [a-z .]+$', k)) or k in LUGARES
def kw_utiles(d): return [k for k in d.get('keywords', []) if k not in KW_PROD and not es_lugar(k)]
def ov_en(d): return (d.get('overview_en_api') or (d.get('traducciones', {}).get('en-US') or {}).get('overview') or '').strip()
def ov_es(d):
    t = d.get('traducciones', {})
    return ((t.get('es-ES') or {}).get('overview') or (t.get('es-MX') or {}).get('overview') or '').strip()
def receta_c(d):
    k = kw_utiles(d); a = ov_en(d) or ov_es(d)
    return (a + ('\nKeywords: ' + ', '.join(k) if k else '')).strip()

def descargar(tmdb, key, intentos=5):
    """Una llamada: /movie/{id}?language=en-US&append_to_response=keywords,translations. None si 404; excepción si falla."""
    url = f'https://api.themoviedb.org/3/movie/{tmdb}?api_key={key}&language=en-US&append_to_response=keywords,translations'
    for n in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'que-vemos'}), timeout=30) as r:
                d = json.loads(r.read())
            tr = {}
            for t in (d.get('translations') or {}).get('translations', []):
                k = f"{t['iso_639_1']}-{t['iso_3166_1']}"
                if k in ('en-US', 'es-ES', 'es-MX') and (t.get('data') or {}).get('overview'): tr[k] = {'overview': t['data']['overview']}
            return {'overview_en_api': d.get('overview') or '', 'keywords': [k['name'] for k in (d.get('keywords') or {}).get('keywords', [])],
                    'traducciones': tr}
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if n == intentos - 1: raise
        except Exception:
            if n == intentos - 1: raise
        time.sleep(2 ** n)
