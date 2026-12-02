"""Modelos de IA opcionais. Ficam em <cofre>/.relicario/modelos (vão junto com o HD).
A internet só é usada para baixá-los, quando o usuário pede; a IA roda toda no computador."""
import hashlib
import os
import threading
import urllib.request
from pathlib import Path

HF = 'https://huggingface.co/{repo}/resolve/main/{path}'
# (caminho, bytes, sha256) conferidos no Hugging Face em 01/12/2026
CATALOG = {
    'pessoas': {
        'nome': 'Pessoas (rostos)', 'repo': 'immich-app/buffalo_s', 'pronto': True,
        'nota': 'Modelos InsightFace: livres para uso pessoal, não comercial.',
        'files': [('detection/model.onnx', 2524817, '5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a'),
                  ('recognition/model.onnx', 13616099, '9cc6e4a75f0e2bf0b1aed94578f144d15175f357bdc05e815e5c4a02b319eb4f')],
    },
    'busca': {
        'nome': 'Busca por texto em português', 'repo': 'immich-app/XLM-Roberta-Base-ViT-B-32__laion5b_s13b_b90k',
        'pronto': False, 'nota': 'Busca como "praia" ou "cachorro". Pode baixar já; a busca chega numa próxima versão.',
        'files': [('config.json', 224, None), ('textual/model.onnx', 1113269728, 'ca4a815f14666700479ced66ee21cf7ab8878715ba71d144f18bc9571ef152cd'),
                  ('textual/sentencepiece.bpe.model', 5069051, 'cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865'),
                  ('textual/special_tokens_map.json', 280, None),
                  ('textual/tokenizer.json', 17082734, '3a56def25aa40facc030ea8b0b87f3688e4b3c39eb8b45d5702b3a1300fe2a20'),
                  ('textual/tokenizer_config.json', 1178, None),
                  ('visual/model.onnx', 351613724, '07a431b489757821d9e7460d5e98ecc03aa682f47ffb364b99879e1d6613a54b'),
                  ('visual/preprocess_cfg.json', 197, None)],
    },
}
STATE = {}  # chave -> {'feito', 'total', 'erro', 'baixando'}
_cancel = {}


def folder(vault, key):
    return vault.sys / 'modelos' / key


def installed(vault, key):
    d = folder(vault, key)
    return all((d / p).is_file() and (d / p).stat().st_size == size for p, size, _ in CATALOG[key]['files'])


def status(vault):
    out = []
    for key, m in CATALOG.items():
        total = sum(f[1] for f in m['files'])
        out.append({'key': key, 'nome': m['nome'], 'nota': m['nota'], 'pronto': m['pronto'], 'total': total,
                    'instalado': installed(vault, key), **STATE.get(key, {})})
    return out


def _fetch(url, dst: Path, size, sha, st, cancel):
    part = dst.with_name(dst.name + '.parte')
    h = hashlib.sha256()
    req = urllib.request.Request(url, headers={'User-Agent': 'Relicario'})
    with urllib.request.urlopen(req, timeout=60) as r, open(part, 'wb') as f:
        while b := r.read(1 << 20):
            if cancel.is_set():
                raise InterruptedError('Cancelado')
            f.write(b)
            h.update(b)
            st['feito'] += len(b)
    if part.stat().st_size != size or (sha and h.hexdigest() != sha):
        part.unlink()
        raise ValueError(f'{dst.name}: o arquivo baixado não confere com o esperado')
    os.replace(part, dst)


def download(vault, key):
    if STATE.get(key, {}).get('baixando'):
        return
    m = CATALOG[key]
    st = STATE[key] = {'feito': 0, 'total': sum(f[1] for f in m['files']), 'erro': None, 'baixando': True}
    cancel = _cancel[key] = threading.Event()

    def go():
        try:
            d = folder(vault, key)
            for path, size, sha in m['files']:
                dst = d / path
                if dst.is_file() and dst.stat().st_size == size:
                    st['feito'] += size
                    continue
                dst.parent.mkdir(parents=True, exist_ok=True)
                _fetch(HF.format(repo=m['repo'], path=path), dst, size, sha, st, cancel)
        except Exception as e:
            st['erro'] = str(e)
        st['baixando'] = False
    threading.Thread(target=go, daemon=True).start()


def cancel(key):
    if key in _cancel:
        _cancel[key].set()
