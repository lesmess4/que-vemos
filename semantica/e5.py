"""Codificador e5-small multilingüe en ONNX int8 (Xenova), sin torch. Revisión y sumas fijas; se descarga si falta.
Equivale a la configuración de la F5 (intfloat/multilingual-e5-small, prefijo «query: », mean pooling, normalizado);
la concordancia se valida con semantica/validar.py antes de activar nada."""
import os, hashlib, urllib.request, numpy as np
REPO, REV = 'Xenova/multilingual-e5-small', '761b726dd34fb83930e26aab4e9ac3899aa1fa78'
ARCH = {'onnx/model_quantized.onnx': 'f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193',
        'tokenizer.json': '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'}
ID = f'e5-small-q8@{REV[:10]}|query: |C|mean|max512'      # identifica la configuración: entra en la clave de cada vector
CACHE = os.environ.get('QV_CACHE') or os.path.join(os.path.expanduser('~'), '.cache', 'que-vemos')

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def preparar():
    d = os.path.join(CACHE, 'e5', REV)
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
        self.s = ort.InferenceSession(os.path.join(d, 'onnx/model_quantized.onnx'), so, providers=['CPUExecutionProvider'])
        self.ent = {i.name for i in self.s.get_inputs()}
        self.t = Tokenizer.from_file(os.path.join(d, 'tokenizer.json'))
        self.t.enable_truncation(512); self.t.enable_padding(pad_id=1, pad_token='<pad>')

    def codificar(self, textos, lote=1):   # lote 1: la cuantización dinámica int8 depende del lote; así cada vector es reproducible
        out = []
        for i in range(0, len(textos), lote):
            enc = self.t.encode_batch(['query: ' + (x or '.') for x in textos[i:i + lote]])
            ids = np.array([e.ids for e in enc], np.int64); m = np.array([e.attention_mask for e in enc], np.int64)
            feed = {'input_ids': ids, 'attention_mask': m}
            if 'token_type_ids' in self.ent: feed['token_type_ids'] = np.zeros_like(ids)
            h = self.s.run(None, feed)[0]
            v = (h * m[..., None]).sum(1) / m.sum(1, keepdims=True)
            out.append(v / np.linalg.norm(v, axis=1, keepdims=True))
        return np.vstack(out).astype(np.float32) if out else np.zeros((0, 384), np.float32)
