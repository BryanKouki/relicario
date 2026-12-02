"""IA leve: só sugere, nunca apaga. Roda na miniatura que já foi decodificada (custo quase zero)."""
import numpy as np
from PIL import Image

BLURRY = 60.0  # variância do Laplaciano abaixo disso = provavelmente tremida/desfocada
SIMILAR_BITS = 8  # distância de Hamming máxima entre dHashes para "parecidas"
SIMILAR_WINDOW = 15 * 60  # só compara fotos tiradas com até 15 min de diferença (rajadas, repetições)


def analyze(im: Image.Image):
    """Devolve (dhash 64 bits com sinal, nitidez)."""
    g = im.convert('L')
    d = np.asarray(g.resize((9, 8), Image.BILINEAR), dtype=np.int16)
    bits = np.packbits((d[:, 1:] > d[:, :-1]).ravel())
    dh = int.from_bytes(bits.tobytes(), 'big')
    s = np.asarray(g.resize((256, 256), Image.BILINEAR), dtype=np.float32)
    lap = s[:-2, 1:-1] + s[2:, 1:-1] + s[1:-1, :-2] + s[1:-1, 2:] - 4 * s[1:-1, 1:-1]
    return dh - (1 << 64) if dh >= 1 << 63 else dh, float(lap.var())  # SQLite só guarda inteiro com sinal


def is_screenshot(name: str, ext: str, tags: dict) -> bool:
    n = name.lower()
    return 'screenshot' in n or 'captura' in n or 'screen_shot' in n or (ext == '.png' and not tags.get('Make'))


def similar_groups(rows):
    """rows: (id, taken, dhash, blur) ordenados por data. Devolve grupos [[id, ...]] com a mais nítida primeiro."""
    parent = {r[0]: r[0] for r in rows}

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, (a, ta, ha, _) in enumerate(rows):
        for b, tb, hb, _ in rows[i + 1:i + 40]:
            if tb - ta > SIMILAR_WINDOW:
                break
            if ((ha ^ hb) & ((1 << 64) - 1)).bit_count() <= SIMILAR_BITS:
                parent[root(b)] = root(a)
    groups, blur = {}, {r[0]: r[3] or 0 for r in rows}
    for r in rows:
        groups.setdefault(root(r[0]), []).append(r[0])
    return [sorted(g, key=lambda i: -blur[i]) for g in groups.values() if len(g) > 1]
