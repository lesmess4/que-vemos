"""Firma de los modelos publicados: garantiza que todos los archivos publicados usan la misma versión de cada modelo
y la misma fecha de referencia. La firma se guarda en DOS sitios y solo se da por buena si coinciden ambos con la actual:
  - web/p/modelos_publicados.json: viaja con la web (se publica en main en el mismo commit que recs/lookup/cines y
    actualizar.sh lo restaura desde main) -> dice qué hay REALMENTE publicado. Si falla la construcción o la subida
    a main, sigue la firma anterior.
  - data/modelos_publicados.json (motor): se escribe tras la foto de seguimiento -> dice que la foto existe. Si falla
    guardar motor, se pierde junto con la foto.
Cualquier discrepancia (o ausencia) hace que el siguiente diario regenere todo: la recuperación es automática.
  python3 firma_modelos.py comprobar   -> 0 si ambas coinciden con la actual, 1 si no (dice cuál)
  python3 firma_modelos.py fecha       -> fecha de referencia registrada (o hoy si no hay)
  python3 firma_modelos.py hoy         -> hoy (Madrid)
  python3 firma_modelos.py marcar_web  -> escribe la firma actual en la web (tras generar todos sus archivos)
  python3 firma_modelos.py registrar   -> escribe la firma actual en motor (tras la foto de seguimiento)
La firma cambia si cambia model.py o la versión activa/sombra de algún usuario (data/modelos.json): despliegue o reversión.
  python3 firma_modelos.py comprobar_expl -> 0 si la web publicada tiene la firma de «Os recuerda a» actual (firma_expl)
La firma de «Os recuerda a» se guarda aparte (campo explicaciones) y NO entra en comprobar: cambiarla no genera foto de seguimiento."""
import os, sys, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model
PUB = os.path.join(model.BASE, 'data', 'modelos_publicados.json')
WEB = os.path.join(model.BASE, 'web', 'p', 'modelos_publicados.json')

def firma():
    m = model.modelos()
    return {'model_py': hashlib.sha1(open(os.path.join(model.BASE, 'model.py'), 'rb').read()).hexdigest()[:10],
            'activo': m['activo'], 'sombra': m['sombra']}

def firma_expl():
    """Firma de «Os recuerda a» (no afecta a las notas): modo de data/funciones.json y, si es "rrf", el código y la
    configuración semántica (modelo, revisión, media fija del centrado). Si cambia, el diario regenera recomendaciones
    y buscador (sin foto de seguimiento: las predicciones son las mismas). Cambiar "recuerda" a "knn" = revertir."""
    try:
        sys.path.insert(0, os.path.join(model.BASE, 'semantica')); import explicaciones
        c = explicaciones.config()
        if c['recuerda'] != 'rrf': return 'knn'
        h = hashlib.sha1(json.dumps(c, sort_keys=True).encode())
        for rel in ('explicaciones.py', 'semantica/e5.py', 'data/vectores/e5C/meta.json'):
            p = os.path.join(model.BASE, rel)
            if os.path.exists(p):
                with open(p, 'rb') as fh: h.update(fh.read())
        return 'rrf-' + h.hexdigest()[:10]
    except Exception as e:
        return f'error-{type(e).__name__}'

def publicada(p=PUB):
    try:
        with open(p) as fh: return json.load(fh)
    except Exception: return {}

def _guardar(p):
    f = firma(); f['fecha_referencia'] = model.hoy_madrid().strftime('%Y-%m-%d'); f['explicaciones'] = firma_expl()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as fh: json.dump(f, fh, ensure_ascii=False, indent=1, sort_keys=True)
    return f

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'comprobar'
    if cmd == 'comprobar':
        f = firma(); mal = []
        for nom, p in (('web publicada', WEB), ('motor (foto)', PUB)):
            x = publicada(p); x = {k: x.get(k) for k in f}
            if x != f: mal.append(f'{nom}: {json.dumps(x, sort_keys=True)}')
        mw, mp = publicada(WEB).get('fecha_referencia'), publicada(PUB).get('fecha_referencia')
        if not mal and mw != mp: mal.append(f'fecha de referencia distinta: web {mw}, motor {mp}')
        if mal: print(f'firma de modelos distinta de la actual {json.dumps(f, sort_keys=True)} en ' + '; '.join(mal), file=sys.stderr)
        sys.exit(1 if mal else 0)
    elif cmd == 'comprobar_expl':   # 0 si la web publicada tiene la firma de «Os recuerda a» actual
        x, f = publicada(WEB).get('explicaciones'), firma_expl()
        if x != f: print(f'firma de «Os recuerda a» publicada {x} ≠ actual {f}', file=sys.stderr)
        sys.exit(0 if x == f else 1)
    elif cmd == 'fecha':
        print(publicada().get('fecha_referencia') or model.hoy_madrid().strftime('%Y-%m-%d'))
    elif cmd == 'hoy':
        os.environ.pop('MODELO_T_REF', None); print(model.hoy_madrid().strftime('%Y-%m-%d'))
    elif cmd == 'registrar':
        print('firma registrada en motor', _guardar(PUB))
    elif cmd == 'marcar_web':
        print('firma marcada en la web', _guardar(WEB))
    else:
        sys.exit(f'orden desconocida: {cmd}')
