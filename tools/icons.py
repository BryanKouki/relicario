"""Gera os ícones PNG do app (o Android pede PNG) a partir das pétalas do logo.svg.  python tools/icons.py"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

WEB = Path(__file__).resolve().parent.parent / 'relicario' / 'web'
# Mesmo desenho do logo.svg: M50 50 C38 47 27 36 29 22 C31 10 44 5 54 10 C63 15 64 27 58 37 C55 42 52 46 50 50Z
CURVES = [((50, 50), (38, 47), (27, 36), (29, 22)), ((29, 22), (31, 10), (44, 5), (54, 10)),
          ((54, 10), (63, 15), (64, 27), (58, 37)), ((58, 37), (55, 42), (52, 46), (50, 50))]
COLORS = ['#F2545B', '#F7B32B', '#1FAE7A', '#3A6FF0']


def petal(rot):
    pts = []
    for p0, p1, p2, p3 in CURVES:
        for i in range(24):
            t = i / 24
            x = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * p3[0]
            y = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * p3[1]
            a = math.radians(rot)
            dx, dy = x - 50, y - 50
            pts.append((50 + dx * math.cos(a) - dy * math.sin(a), 50 + dx * math.sin(a) + dy * math.cos(a)))
    return pts


def icon(size, logo_frac, bg='#ffffff', round_bg=True):
    s = size * 4  # desenha grande e reduz: bordas suaves
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if bg:
        d.rounded_rectangle((0, 0, s - 1, s - 1), radius=s * 0.22 if round_bg else 0, fill=bg)
    k, off = s * logo_frac / 100, s * (1 - logo_frac) / 2
    for rot, color in zip((0, 90, 180, 270), COLORS):
        d.polygon([(off + x * k, off + y * k) for x, y in petal(rot)], fill=color)
    r = 7 * k
    d.ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), fill='#ffffff')
    return im.resize((size, size), Image.LANCZOS)


if __name__ == '__main__':
    icon(192, 0.86).save(WEB / 'icon-192.png')
    icon(512, 0.86).save(WEB / 'icon-512.png')
    icon(512, 0.62, round_bg=False).save(WEB / 'icon-maskable-512.png')  # o Android recorta em círculo: logo dentro da zona segura
    icon(180, 0.8, round_bg=False).save(WEB / 'apple-touch-icon.png')
    icon(256, 0.86).save(WEB.parent.parent / 'tools' / 'relicario.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print('ícones gerados em', WEB)
