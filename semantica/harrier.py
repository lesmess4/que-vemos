"""Codificador harrier-oss-v1-270m en ONNX fp16 (onnx-community), sin torch. Revisión y sumas fijas; se descarga si falta (~570 MB).
Solo lo usan los ánimos (semantica/animos.py) y solo en Actions. Equivale a la configuración de recuperación de la F5
(microsoft/harrier-oss-v1-270m float32, receta C sin prefijo; consultas con la instrucción web): coseno medio 1,0000 en 120 películas."""
import os, hashlib, urllib.request, numpy as np
REPO, REV = 'onnx-community/harrier-oss-v1-270m-ONNX', 'd59c919d0159aea2c19ed7d04288fcdd048d0f9c'
ARCH = {'onnx/model_fp16.onnx': 'f32fe4e7f95f363197ad35e40853149ac8a633bb646ae0ba55b04df1f8df72d1',
        'onnx/model_fp16.onnx_data': '88b6bccba5dcc413cf55ed0f4363a36dd496b4c93c7f584995f132ef9e500222',
        'tokenizer.json': 'ec95be298bea26f90370854faa650744c9fb0a04ca5e5ff95dd3913393ac5e45'}
ID = f'harrier-270m-fp16@{REV[:10]}|C|max2048'            # identifica la configuración: entra en la clave de cada vector
CONSULTA = 'Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: '
CACHE = os.environ.get('QV_CACHE') or os.path.join(os.path.expanduser('~'), '.cache', 'que-vemos')

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def preparar():
    d = os.path.join(CACHE, 'harrier', REV)
    for rel, sha in ARCH.items():
        p = os.path.join(d, rel)
        if os.path.exists(p) and _sha(p) == sha: continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(f'https://huggingface.co/{REPO}/resolve/{REV}/{rel}', p + '.tmp')
        if _sha(p + '.tmp') != sha: os.remove(p + '.tmp'); raise RuntimeError(f'suma distinta en {rel}')
        os.replace(p + '.tmp', p)
    return d

class Codificador:
    def __init__(self, hilos=None):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        d = preparar()
        so = ort.SessionOptions(); so.intra_op_num_threads = hilos or os.cpu_count() or 2
        self.s = ort.InferenceSession(os.path.join(d, 'onnx/model_fp16.onnx'), so, providers=['CPUExecutionProvider'])
        self.t = Tokenizer.from_file(os.path.join(d, 'tokenizer.json')); self.t.enable_truncation(2048)

    def codificar(self, textos, prefijo=''):   # de una en una: sin relleno, cada vector es independiente del lote
        out = []
        for x in textos:
            ids = np.array([self.t.encode(prefijo + (x or '.')).ids], np.int64)
            v = self.s.run(None, {'input_ids': ids, 'attention_mask': np.ones_like(ids)})[0][0].astype(np.float32)
            out.append(v / np.linalg.norm(v))
        return np.vstack(out).astype(np.float32) if out else np.zeros((0, 640), np.float32)
