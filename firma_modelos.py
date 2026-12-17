"""Firma de los modelos publicados: garantiza que todos los archivos publicados usan la misma versión de cada modelo
y la misma fecha de referencia.
  python3 firma_modelos.py comprobar  -> sale con 0 si coincide con la última publicada (data/modelos_publicados.json), 1 si no
  python3 firma_modelos.py fecha      -> fecha de referencia de la última regeneración completa (o hoy si no hay)
  python3 firma_modelos.py hoy        -> hoy (Madrid)
  python3 firma_modelos.py registrar  -> guarda la firma actual con la fecha MODELO_T_REF (tras regenerar todo)
La firma cambia si cambia model.py o la versión activa/sombra de algún usuario (data/modelos.json): despliegue o reversión."""
import os, sys, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model
PUB = os.path.join(model.BASE, 'data', 'modelos_publicados.json')

def firma():
    m = model.modelos()
    return {'model_py': hashlib.sha1(open(os.path.join(model.BASE, 'model.py'), 'rb').read()).hexdigest()[:10],
            'activo': m['activo'], 'sombra': m['sombra']}

def publicada():
    try: return json.load(open(PUB))
    except Exception: return {}

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'comprobar'
    if cmd == 'comprobar':
        p, f = publicada(), firma()
        igual = {k: p.get(k) for k in f} == f
        if not igual: print(f'firma de modelos distinta: publicada {json.dumps({k: p.get(k) for k in f}, sort_keys=True)} '
                            f'actual {json.dumps(f, sort_keys=True)}', file=sys.stderr)
        sys.exit(0 if igual else 1)
    elif cmd == 'fecha':
        print(publicada().get('fecha_referencia') or model.hoy_madrid().strftime('%Y-%m-%d'))
    elif cmd == 'hoy':
        os.environ.pop('MODELO_T_REF', None); print(model.hoy_madrid().strftime('%Y-%m-%d'))
    elif cmd == 'registrar':
        f = firma(); f['fecha_referencia'] = model.hoy_madrid().strftime('%Y-%m-%d')
        json.dump(f, open(PUB, 'w'), ensure_ascii=False, indent=1, sort_keys=True); print('firma registrada', f)
    else:
        sys.exit(f'orden desconocida: {cmd}')
