"""Avatares de pixeles a partir de plantillas (build/data/poses/*.png): se recolorea cada zona con el uniforme del equipo
y se dibuja el número real del jugador."""
import os, zlib, hashlib, json
import numpy as np
from PIL import Image
from scipy import ndimage

VERSION = 15
HERE = os.path.dirname(os.path.abspath(__file__))
POSE_OF = {}
for k in ('OL', 'DL', 'OT', 'OG', 'C', 'DT', 'DE', 'NT', 'G', 'T'): POSE_OF[k] = 'line'
for k in ('RB', 'FB', 'HB', 'PB'): POSE_OF[k] = 'rb'
for k in ('WR', 'TE', 'K', 'P', 'LS', 'KR'): POSE_OF[k] = 'rb'
POSE_OF['QB'] = 'qb'
FONT = {'0': ["01110", "11011", "11011", "11011", "11011", "11011", "11011", "01110"], '1': ["0110", "1110", "0110", "0110", "0110", "0110", "0110", "1111"],
        '2': ["01110", "11011", "00011", "00110", "01100", "11000", "11000", "11111"], '3': ["11110", "00011", "00011", "01110", "00011", "00011", "00011", "11110"],
        '4': ["00011", "00111", "01011", "11011", "11111", "00011", "00011", "00011"], '5': ["11111", "11000", "11000", "11110", "00011", "00011", "00011", "11110"],
        '6': ["01110", "11000", "11000", "11110", "11011", "11011", "11011", "01110"], '7': ["11111", "00011", "00011", "00110", "00110", "01100", "01100", "01100"],
        '8': ["01110", "11011", "11011", "01110", "11011", "11011", "11011", "01110"], '9': ["01110", "11011", "11011", "11011", "01111", "00011", "00011", "01110"]}


def hx(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


lum = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def shade(base, k):
    k = min(k, 1.3)
    k = min((0.55, 0.75, 0.9, 1.0, 1.15, 1.3), key=lambda t: abs(t - k))
    return np.clip(base * k, 0, 255) if k <= 1 else np.clip(base + (255 - base) * (k - 1) * 0.7, 0, 255)


_CACHE = {}


CH = {'.': 'bg', 'K': 'keep', 'W': 'keep', 'g': 'grey', 'S': 'shell', 'M': 'mask', 'f': 'skin', 'e': 'eye', 'J': 'jersey',
      'N': 'num', 'h': 'hl', 'a': 'arm', 'G': 'glove', 'B': 'ball', 'P': 'pants', 'q': 'knee', 'O': 'sock', 'C': 'cleat', 'w': 'sole'}


def analyze(pose):
    """Zonas fijas de cada plantilla: build/data/poses/{pose}.map (un carácter por pixel, ya limpio y simétrico en el casco)."""
    if pose in _CACHE:
        return _CACHE[pose]
    d = os.path.join(HERE, 'data', 'poses')
    g = np.array(Image.open(os.path.join(d, pose + '.png')).convert('RGB')).astype(float)
    meta = json.load(open(os.path.join(d, pose + '.json')))
    rows = open(os.path.join(d, pose + '.map')).read().rstrip('\n').split('\n')
    H, W, _ = g.shape
    Z = np.full((H, W), 'bg', object)
    for y, r in enumerate(rows[:H]):
        for x, ch in enumerate(r[:W]):
            Z[y, x] = CH.get(ch, 'keep')
    c2 = meta['c2']
    for y in range(meta['top'], meta['mb'] + 1):          # luminancia del casco también en espejo
        for x in range(meta['xl'], c2 // 2 + 1):
            if 0 <= c2 - x < W and c2 - x != x: g[y, c2 - x] = g[y, x]
    neck = next(y for y in range(meta['mb'], H) if (Z[y] == 'jersey').sum() > W * 0.35)
    ys, xs = np.where(Z == 'num')
    numbox = (ys.min(), ys.max(), xs.min(), xs.max()) if len(ys) else None
    ys, xs = np.where((Z[:neck] == 'skin') | (Z[:neck] == 'eye'))
    face = (ys.min(), ys.max(), xs.min(), xs.max())
    dark = Z == 'keep'
    bref = np.median(g[(Z == 'jersey')], axis=0)
    _CACHE[pose] = (g, Z, bref, numbox, neck, face, dark, meta)
    return _CACHE[pose]


# (fila del diseño anterior, distancia desde el contorno del casco)
OLD_HORN = [(2, 4), (3, 4), (4, 3), (4, 4), (4, 5), (5, 2), (6, 2), (7, 2), (7, 4), (8, 3), (8, 4)]
OLD_LOGO = [(5, 2), (5, 3), (6, 2), (6, 3), (7, 3)]
OLD_SHINE = [(2, 5), (3, 4), (3, 5), (4, 3)]


def deco_px(meta, pts, Z, both=True):
    """Puntos del diseño anterior (casco filas 2-8) llevados a cada plantilla, medidos desde el contorno de cada fila."""
    br, c2, xl = meta['brow'], meta['c2'], meta['xl']
    out = set()
    for y, off in pts:
        ny = 1 + int(round((y - 2) * (br - 2) / 6.0))
        k = next((x for x in range(xl, Z.shape[1]) if Z[ny, x] != 'bg'), None)
        if k is None: continue
        nx = k + off - 1
        out.add((ny, nx))
        if both: out.add((ny, c2 - nx))
    return out


def render(pose, u, num, skin='#E3B08A'):
    g, Z, bref, nb, neck, face, dark, meta = analyze(pose)
    out = g.copy()
    a = np.where(Z == 'bg', 0, 255).astype(np.uint8)
    h, hd, hm, j, s, n = (hx(u[k]) for k in ('h', 'hd', 'hm', 'j', 's', 'n'))
    p = hx(u.get('p') or u['j'])
    gl = hx(u.get('g', '#151515'))
    arm = hx(u['arm']) if u.get('arm') else None
    sk = hx(skin)
    deco = u.get('deco', 'stripe')
    gref = max(20.0, float(np.median([lum(g[yy, xx]) for yy, xx in zip(*np.where(Z == 'glove'))]))) if (Z == 'glove').any() else 40.0
    skref = np.median(g[((Z == 'skin') | (Z == 'arm')) & (g[..., 0] > g[..., 2] + 45)], axis=0) if ((Z == 'skin') | (Z == 'arm')).any() else sk
    H, W = Z.shape
    for y in range(H):
        for x in range(W):
            z, c = Z[y, x], g[y, x]
            if z == 'shell':
                edge = (x > 0 and Z[y, x - 1] == 'keep') or (x < W - 1 and Z[y, x + 1] == 'keep')
                out[y, x] = shade(h, 0.82) if edge and y < neck - 3 else h
            elif z == 'grey':
                out[y, x] = (92, 94, 100)
            elif z == 'keep':
                out[y, x] = c if lum(c) < 100 or y >= neck else (26, 26, 30)
            elif z == 'mask':
                out[y, x] = hm
            elif z in ('jersey', 'num') and lum(j) > 200:
                out[y, x] = shade(j, 1 - (1 - min(1.2, lum(c) / lum(bref))) * 0.5 if z == 'jersey' else 1.0)
            elif z in ('jersey', 'num'):
                out[y, x] = shade(j if z == 'jersey' else j, min(1.2, lum(c) / lum(bref)) if z == 'jersey' else 1.0)
            elif z == 'eye':
                out[y, x] = (250, 250, 250)
            elif z == 'hl':
                out[y, x] = shade(j, 1.15)
            elif z == 'pants':
                out[y, x] = shade(p, min(1.05, lum(c) / lum(bref)))
            elif z == 'knee':
                out[y, x] = shade(p, 1.18)
            elif z == 'sock':
                out[y, x] = j if lum(j) < 200 else shade(j, 0.95)
            elif z == 'cleat':
                out[y, x] = (24, 24, 28)
            elif z == 'sole':
                out[y, x] = (236, 236, 236)
            elif z == 'skin':
                warm = c[0] > c[1] > c[2] and c[0] - c[2] > 45
                out[y, x] = shade(sk, max(0.75, min(1.1, lum(c) / lum(skref)))) if warm else sk
            elif z == 'arm':
                out[y, x] = shade(arm, 1.0) if arm is not None else shade(sk, lum(c) / lum(skref))
            elif z == 'glove' and False:
                out[y, x] = shade(gl, max(0.55, min(1.15, lum(c) / gref))) if lum(gl) >= 60 else gl
    # sin número: el pecho queda liso (sin el relieve del número de la plantilla)
    if num is None and nb:
        y0, y1, x0, x1 = nb[0] - 1, nb[1] + 1, nb[2] - 1, nb[3] + 1
        for y in range(max(0, y0), min(H, y1 + 1)):
            # mismo tono que el jersey de esa fila (fuera del recuadro del número), para que no quede una mancha plana
            row = [out[y, x] for x in range(W) if Z[y, x] == 'jersey' and not (x0 <= x <= x1)]
            fill = row[len(row) // 2] if row else j
            for x in range(max(0, x0), min(W, x1 + 1)):
                if Z[y, x] in ('jersey', 'num'):
                    out[y, x] = fill
    # mangas (hombreras) y su franja: jersey fuera del torso, en las filas de los hombros
    ss = hx(u.get('ss') or u['s'])
    if nb:
        tx0, tx1 = nb[2] - 3, nb[3] + 3
        sl = np.zeros(Z.shape, bool)
        for y in range(neck, min(H, neck + 12)):
            for x in range(W):
                if Z[y, x] in ('jersey', 'hl') and ((x < tx0 and pose != 'qb') or x > tx1):
                    sl[y, x] = True
                    out[y, x] = shade(s, lum(g[y, x]) / lum(bref)) if Z[y, x] == 'jersey' else shade(s, 1.15)
        if lum(ss) != lum(s) or (ss != s).any():
            for side in ((range(0, max(0, tx0)),) if pose != 'qb' else ()) + (range(min(W, tx1 + 1), W),):
                bots = [np.where(sl[:, x])[0].max() for x in side if sl[:, x].sum() >= 4]
                if not bots:
                    continue
                yb = int(np.median(bots)) - 1
                for x in side:
                    for yy in (yb - 1, yb):
                        if 0 <= yy < H and sl[yy, x]: out[yy, x] = ss
    # visera polarizada: banda uniforme sobre la fila de los ojos
    if u.get('visor'):
        er = max(range(face[0], face[0] + 4), key=lambda y: sum(Z[y, x] == 'eye' for x in range(W)))
        for y in (er - 1, er, er + 1):
            for x in range(face[2], face[3] + 1):
                if Z[y, x] in ('skin', 'eye', 'keep'):
                    out[y, x] = (24, 26, 34)
        xs = [x for x in range(face[2], face[3] + 1) if Z[er - 1, x] in ('skin', 'eye', 'keep')]
        if xs: out[er - 1, xs[1] if len(xs) > 1 else xs[0]] = (120, 130, 150)
    # adornos del casco (mismas formas que el diseño anterior, siempre en los dos lados)
    pts = set()
    if deco in ('horn', 'horn_only'):
        pts |= deco_px(meta, OLD_HORN, Z)
    if deco == 'logo':
        pts |= deco_px(meta, OLD_LOGO, Z)
    c2 = meta['c2']
    scols = (c2 // 2,) if c2 % 2 == 0 else (c2 // 2, c2 // 2 + 1)
    if deco in ('stripe', 'horn'):
        for y in range(meta['top'] + 1, meta['brow'] - (1 if deco == 'horn' else 0)):
            for x in scols: pts.add((y, x))
    for (y, x) in deco_px(meta, OLD_SHINE, Z, both=False):
        if Z[y, x] == 'shell' and (y, x) not in pts:
            out[y, x] = shade(h, 1.3)
    for (y, x) in pts:
        if 0 <= y < H and 0 <= x < W and Z[y, x] == 'shell':
            out[y, x] = hd
    # número real
    if nb and num is not None:
        digs = [FONT[d] for d in str(num) if d in FONT][:2]
        wt = sum(len(f[0]) for f in digs) + len(digs) - 1
        cx = (nb[2] + nb[3] + 1) // 2
        x0 = cx - wt // 2
        y0 = nb[0] + max(0, (nb[1] - nb[0] + 1 - 8) // 2)
        no = hx(u['no']) if u.get('no') else None
        cells = []
        for f in digs:
            for yy, row in enumerate(f):
                for xx, v in enumerate(row):
                    if v == '1': cells.append((y0 + yy, x0 + xx))
            x0 += len(f[0]) + 1
        ok = lambda y, x: 0 <= y < H and 0 <= x < W and Z[y, x] in ('jersey', 'num')
        for (yy, xx) in cells:
            for dy, dx in ((1, 1),) if no is None else ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (yy + dy, xx + dx) not in cells and ok(yy + dy, xx + dx):
                    out[yy + dy, xx + dx] = no if no is not None else shade(j, 0.6)
        for (yy, xx) in cells:
            if ok(yy, xx): out[yy, xx] = n
    return np.dstack([out.astype(np.uint8), a])


SIZE = 40   # lienzo común (las plantillas se centran abajo)


def png(pose, u, num, skin):
    im = render(pose, u, num, skin)
    H, W, _ = im.shape
    can = np.zeros((SIZE, SIZE, 4), np.uint8)
    oy, ox = SIZE - H, (SIZE - W) // 2
    ys, xs = max(0, -oy), max(0, -ox)
    can[max(0, oy):max(0, oy) + H - ys, max(0, ox):max(0, ox) + W - xs] = im[ys:ys + SIZE, xs:xs + SIZE]
    return Image.fromarray(can, 'RGBA')


def png_full(pose, u, num, skin, w=40, h=52):
    """Cuerpo completo (comparador): misma cabeza y torso del avatar, con piernas."""
    im = render('full/' + pose, u, num, skin)
    H, W, _ = im.shape
    can = np.zeros((h, w, 4), np.uint8)
    oy, ox = h - H, (w - W) // 2
    can[oy:oy + H, ox:ox + W] = im
    return Image.fromarray(can, 'RGBA')
