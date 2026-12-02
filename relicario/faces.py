"""Pessoas: acha rostos (SCRFD), tira a "assinatura" de cada um (ArcFace) e agrupa por pessoa.
Roda só no computador, com onnxruntime. Nunca mexe nos arquivos: só grava no banco."""
import os

import numpy as np
from PIL import Image, ImageOps

from . import models

MIN_SCORE = 0.6     # confiança mínima de que é um rosto
MIN_SIZE = 32       # rosto menor que isso (px, na imagem de 1600) é pequeno demais para reconhecer bem
SAME_PERSON = 0.5   # similaridade (cosseno) a partir da qual dois rostos são da mesma pessoa
MIN_FACES = 3       # pessoa sem nome só aparece com pelo menos 3 fotos (evita "pessoas" de um rosto só)
WORK = 1600         # a foto é analisada reduzida a este tamanho
FACE_EXT = {'.jpg', '.jpeg', '.png', '.heic', '.heif', '.webp', '.bmp', '.tif', '.tiff', '.avif'}
ARCFACE = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
                    [41.5493, 92.3655], [70.7299, 92.2041]], np.float32)  # olhos, nariz e boca no rosto 112x112


def _nms(boxes, scores, iou=0.4):
    order, keep = scores.argsort()[::-1], []
    x1, y1, x2, y2 = boxes.T
    area = (x2 - x1) * (y2 - y1)
    while order.size:
        i = order[0]
        keep.append(i)
        w = np.maximum(0, np.minimum(x2[i], x2[order[1:]]) - np.maximum(x1[i], x1[order[1:]]))
        h = np.maximum(0, np.minimum(y2[i], y2[order[1:]]) - np.maximum(y1[i], y1[order[1:]]))
        inter = w * h
        order = order[1:][inter / (area[i] + area[order[1:]] - inter) <= iou]
    return keep


def _similarity(src, dst):
    """Transformação (giro + escala + deslocamento) que leva os 5 pontos do rosto ao modelo do ArcFace."""
    ms, md = src.mean(0), dst.mean(0)
    s0, d0 = src - ms, dst - md
    u, s, vt = np.linalg.svd(d0.T @ s0 / len(src))
    d = np.eye(2)
    if np.linalg.det(u) * np.linalg.det(vt) < 0:
        d[1, 1] = -1
    a = (s * np.diag(d)).sum() / s0.var(0).sum() * (u @ d @ vt)
    return a, md - a @ ms


class FaceAI:
    def __init__(self, folder):
        import onnxruntime as ort
        o = ort.SessionOptions()
        o.intra_op_num_threads = max(1, (os.cpu_count() or 2) // 2)  # deixa metade do PC livre
        cpu = ['CPUExecutionProvider']
        self.det = ort.InferenceSession(str(folder / 'detection/model.onnx'), o, providers=cpu)
        self.rec = ort.InferenceSession(str(folder / 'recognition/model.onnx'), o, providers=cpu)
        self.det_in, self.rec_in = self.det.get_inputs()[0].name, self.rec.get_inputs()[0].name

    def detect(self, im: Image.Image):
        w, h = im.size
        k = 640 / max(w, h)
        canvas = np.zeros((640, 640, 3), np.float32)
        canvas[:round(h * k), :round(w * k)] = np.asarray(im.resize((round(w * k), round(h * k)), Image.BILINEAR), np.float32)
        outs = self.det.run(None, {self.det_in: ((canvas - 127.5) / 128).transpose(2, 0, 1)[None]})
        # 9 saídas: notas, caixas e pontos para os passos 8, 16 e 32 (separadas pela última dimensão: 1, 4, 10)
        by = {1: [], 4: [], 10: []}
        for o in outs:
            by[o.shape[-1]].append(o.reshape(-1, o.shape[-1]))
        boxes, kpss, scores = [], [], []
        for sc, bb, kp in zip(*(sorted(by[n], key=len, reverse=True) for n in (1, 4, 10))):
            stride = int(round((640 * 640 * 2 / len(sc)) ** 0.5))
            side = 640 // stride
            c = np.stack(np.mgrid[:side, :side][::-1], -1).reshape(-1, 2).astype(np.float32) * stride
            c = np.repeat(c, 2, axis=0)  # 2 âncoras por ponto
            keep = sc[:, 0] >= MIN_SCORE
            c, bb, kp = c[keep], bb[keep] * stride, kp[keep] * stride
            boxes.append(np.hstack([c - bb[:, :2], c + bb[:, 2:]]))
            kpss.append((np.tile(c, 5) + kp).reshape(-1, 5, 2))
            scores.append(sc[keep, 0])
        boxes, kpss, scores = np.vstack(boxes) / k, np.vstack(kpss) / k, np.concatenate(scores)
        keep = [i for i in _nms(boxes, scores) if min(boxes[i, 2] - boxes[i, 0], boxes[i, 3] - boxes[i, 1]) >= MIN_SIZE]
        return [(boxes[i], kpss[i], float(scores[i])) for i in keep]

    def embed(self, im: Image.Image, kps):
        a, t = _similarity(kps, ARCFACE)
        inv = np.linalg.inv(a)
        off = -inv @ t
        face = im.transform((112, 112), Image.AFFINE, (inv[0, 0], inv[0, 1], off[0], inv[1, 0], inv[1, 1], off[1]),
                            resample=Image.BILINEAR)
        x = ((np.asarray(face, np.float32) - 127.5) / 127.5).transpose(2, 0, 1)[None]
        e = self.rec.run(None, {self.rec_in: x})[0][0]
        return (e / np.linalg.norm(e)).astype(np.float32)


def open_work(path):
    with Image.open(path) as im:
        im.draft('RGB', (WORK, WORK))
        im = ImageOps.exif_transpose(im).convert('RGB')
    im.thumbnail((WORK, WORK))
    return im


def analyze(vault, job):
    """Analisa as fotos que ainda não passaram pela IA de rostos (todas as bibliotecas)."""
    if not models.installed(vault, 'pessoas'):
        return
    todo = vault.q("SELECT id, grp, path FROM media WHERE kind='photo' AND trashed=0 "
                   "AND id NOT IN (SELECT media FROM ai_done WHERE kind='faces') ORDER BY taken DESC")
    if not todo:
        return
    ai = FaceAI(models.folder(vault, 'pessoas'))
    job.state, job.total, job.done, job.current = 'rostos', len(todo), 0, ''
    known = {}  # biblioteca -> (matriz de assinaturas, pessoa de cada linha)
    for mid, grp, path in todo:
        if job.cancel.is_set():
            return
        job.current = os.path.basename(path)
        try:
            found = []
            p = vault.root / path
            if p.suffix.lower() in FACE_EXT:
                im = open_work(p)
                found = [(box, score, ai.embed(im, kps)) for box, kps, score in ai.detect(im)]
                w, h = im.size
            if grp not in known:
                known[grp] = vault.face_matrix(grp)
            for box, score, e in found:
                m, people = known[grp]
                sims = m @ e if len(m) else np.zeros(0)
                person = people[int(sims.argmax())] if len(sims) and sims.max() >= SAME_PERSON else None
                person = vault.add_face(mid, grp, person, (box[0] / w, box[1] / h, box[2] / w, box[3] / h), score, e)
                known[grp] = (np.vstack([m, e[None]]) if len(m) else e[None], people + [person])
            vault.ai_mark(mid, 'faces')
            job.bump(rostos=len(found))
        except Exception as ex:  # foto que não abre não trava a análise das outras
            job.errors.append(f'{path}: {ex}')
            vault.ai_mark(mid, 'faces')
        job.bump(done=1)

