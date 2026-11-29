"""Avatares de pixeles a partir de plantillas (build/data/poses/*.png): se recolorea cada zona con el uniforme del equipo
y se dibuja el número real del jugador."""
import os, zlib, hashlib
import numpy as np
from PIL import Image
from scipy import ndimage

VERSION = 11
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


def analyze(pose):
    """Clasifica cada pixel de la plantilla en una zona."""
    if pose in _CACHE:
        return _CACHE[pose]
    g = np.array(Image.open(os.path.join(HERE, 'data', 'poses', pose + '.png')).convert('RGB')).astype(float)
    H, W, _ = g.shape
    bg = np.median(np.concatenate([g[0], g[-1], g[:, 0], g[:, -1]]), axis=0)
    r, gg, b = g[..., 0], g[..., 1], g[..., 2]
    L = 0.3 * r + 0.59 * gg + 0.11 * b
    isbg = (np.abs(g - bg).sum(2) < 45) & (gg - r > 5)
    blue = (b > r + 50) & (b > gg + 20)
    white = (np.min(g, 2) > 190) & ~isbg
    grey = (np.abs(r - gg) < 22) & (np.abs(gg - b) < 22) & (L > 110) & ~white & ~isbg
    dark = (np.max(g, 2) < 75) & ~isbg
    warm = (r > gg) & (gg > b) & (r - b > 45) & ~isbg
    skin = warm & (L > 115)
    ball = warm & (L <= 115)
    # fila del cuello: primera fila (desde arriba) con mucho azul a lo ancho, después del casco
    rows_blue = blue.sum(1)
    top = np.argmax(~isbg.all(1))
    neck = next(y for y in range(top + 8, H) if rows_blue[y] > W * 0.45)
    # cara: piel por encima del cuello
    # cara: el grupo de piel por encima del cuello más cercano al centro del casco (no el brazo levantado)
    ty = top + 3
    hx_ = np.where(~isbg[ty])[0]
    hcx = (hx_.min() + hx_.max()) / 2 if len(hx_) else W / 2
    hxs = np.where(~isbg[:neck].all(0))[0]
    hw = (hxs.max() - hxs.min()) if len(hxs) else W
    sl, ns = ndimage.label(skin[:neck])
    fys, fxs = [], []
    for i in range(1, ns + 1):
        ys, xs = np.where(sl == i)
        if len(ys) >= 3 and abs(xs.mean() - hcx) < hw * 0.3:
            fys += list(ys); fxs += list(xs)
    best = (0, np.array(fys), np.array(fxs)) if fys else None
    face = (best[1].min(), best[1].max(), best[2].min(), best[2].max()) if best else (0, 0, 0, 0)
    # cinturón: fila oscura ancha por debajo del pecho
    c0, c1 = W // 4, 3 * W // 4
    belt = next((y for y in range(neck + 6, H) if dark[y, c0:c1].sum() > (c1 - c0) * 0.5), H)
    hy0 = top
    shellish = (white | grey) & ~ball
    # ancho del casco: el tramo continuo más largo de pixeles no-fondo en la fila del medio del casco (sin brazo ni balón)
    def runs(row):
        out, st = [], None
        for x in range(W + 1):
            on = x < W and row[x]
            if on and st is None: st = x
            if not on and st is not None: out.append((st, x - 1)); st = None
        return out
    best = (0, W - 1)
    for yy in range(top + 4, top + 8):
        rr = [r_ for r_ in runs(~isbg[yy] & ~ball[yy]) if r_[1] - r_[0] >= 8]
        if rr:
            cand = max(rr, key=lambda t: t[1] - t[0])
            if best == (0, W - 1) or (cand[1] - cand[0]) > (best[1] - best[0]):
                best = cand
    hx0, hx1 = best[0] - 2, best[1] + 1
    Z = np.full((H, W), '', object)
    for y in range(H):
        for x in range(W):
            if isbg[y, x]:
                Z[y, x] = 'bg'; continue
            infc = face[0] - 1 <= y <= face[1] + 1 and face[2] - 1 <= x <= face[3] + 1
            if ball[y, x] and not infc:
                Z[y, x] = 'ball'
            elif y < neck and hx0 <= x <= hx1:
                if infc and L[y, x] > 195 and dark[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any():
                    Z[y, x] = 'eye'
                elif infc and not blue[y, x] and (skin[y, x] or ball[y, x] or dark[y, x] or (white[y, x] and dark[y, max(0, x - 1):x + 2].any())):
                    Z[y, x] = 'skin' if (skin[y, x] or ball[y, x]) else 'keep'
                elif infc and grey[y, x] and not white[y, x]:
                    Z[y, x] = 'keep'
                elif blue[y, x] or (b[y, x] - r[y, x] > 25 and not infc):
                    Z[y, x] = 'mask' if (infc or (face[0] - 1 <= y and face[2] - 3 <= x <= face[3] + 3)) else 'stripe'
                elif dark[y, x] or skin[y, x]:
                    Z[y, x] = 'keep' if dark[y, x] else 'skin'
                else:
                    Z[y, x] = 'shell'
            elif y >= belt:
                Z[y, x] = 'pants' if blue[y, x] else 'keep'
            elif blue[y, x]:
                Z[y, x] = 'jersey'
            elif skin[y, x]:
                Z[y, x] = 'arm'
            else:
                Z[y, x] = 'keep'
    # número: componentes blancos grandes en el pecho
    wl, n = ndimage.label(white & (np.arange(H)[:, None] > neck) & (np.arange(H)[:, None] < belt))
    numbox = None
    for i in range(1, n + 1):
        ys, xs = np.where(wl == i)
        if len(ys) >= 8:
            Z[wl == i] = 'num'
            bx = (ys.min(), ys.max(), xs.min(), xs.max())
            numbox = bx if numbox is None else (min(numbox[0], bx[0]), max(numbox[1], bx[1]), min(numbox[2], bx[2]), max(numbox[3], bx[3]))
    # brillos del jersey: manchas claras chicas que no tocan piel ni guantes (las que sí, son muñequeras)
    hands = ndimage.binary_dilation(skin | dark & (np.arange(H)[:, None] > neck))
    ll, n = ndimage.label((white | grey | (blue & (L > 150))) & (np.arange(H)[:, None] > neck) & (np.arange(H)[:, None] < belt) & (Z != 'num'))
    for i in range(1, n + 1):
        m = ll == i
        if not (m & hands).any():
            Z[m] = 'hl'
    if numbox:
        y0, y1, x0, x1 = numbox
        light = (L > 150) & ~isbg & ~skin & ~ball
        for y in range(max(neck, y0 - 1), min(belt, y1 + 2)):
            for x in range(max(0, x0 - 1), min(W, x1 + 2)):
                if light[y, x] and Z[y, x] in ('keep', 'jersey') and not blue[y, x] or (Z[y, x] == 'jersey' and L[y, x] > 170):
                    Z[y, x] = 'num'
    # guantes: manchas oscuras pegadas a piel, balón o muñequera, por debajo del cuello
    dl, n = ndimage.label(dark & (np.arange(H)[:, None] >= neck) & (np.arange(H)[:, None] < belt + 2))
    handn = skin | ball | (white & ~(Z == 'num'))
    for i in range(1, n + 1):
        m = dl == i
        if m.sum() < 4:
            continue
        ring = ndimage.binary_dilation(m) & ~m
        nh, nj = (ring & handn).sum(), (ring & blue).sum()
        if nh > 0 and nh >= nj:
            inner = m & ~ndimage.binary_dilation(isbg)
            Z[inner] = 'glove'
    nearbg = ndimage.binary_dilation(isbg)
    for y in range(H):
        for x in range(W):
            if nearbg[y, x] and Z[y, x] in ('keep', 'hl', 'shell', 'jersey', 'pants') and not dark[y, x] and gg[y, x] >= r[y, x] - 4 and abs(r[y, x] - b[y, x]) < 40 and L[y, x] > 120:
                Z[y, x] = 'bg'
    bref = np.median(g[(Z == 'jersey')], axis=0)
    _CACHE[pose] = (g, Z, bref, numbox, neck, face, dark, (hx0, hx1, top))
    return _CACHE[pose]


def render(pose, u, num, skin='#E3B08A'):
    g, Z, bref, nb, neck, face, dark, hb = analyze(pose)
    out = g.copy()
    a = np.where(Z == 'bg', 0, 255).astype(np.uint8)
    h, hd, hm, j, s, n = (hx(u[k]) for k in ('h', 'hd', 'hm', 'j', 's', 'n'))
    p = hx(u.get('p') or u['j'])
    gl = hx(u.get('g', '#151515'))
    arm = hx(u['arm']) if u.get('arm') else None
    sk = hx(skin)
    deco = u.get('deco', 'stripe')
    gref = max(20.0, float(np.median([lum(g[yy, xx]) for yy, xx in zip(*np.where(Z == 'glove'))]))) if (Z == 'glove').any() else 40.0
    skref = np.median(g[(Z == 'skin') | (Z == 'arm')], axis=0) if ((Z == 'skin') | (Z == 'arm')).any() else sk
    H, W = Z.shape
    for y in range(H):
        for x in range(W):
            z, c = Z[y, x], g[y, x]
            if z == 'shell':
                out[y, x] = shade(h, lum(c) / 240)
            elif z == 'stripe':
                out[y, x] = shade(hd, lum(c) / lum(bref)) if deco.startswith('horn') else shade(h, 0.97)
            elif z == 'mask':
                out[y, x] = shade(hm, lum(c) / lum(bref))
            elif z in ('jersey', 'num') and lum(j) > 200:
                out[y, x] = shade(j, 1 - (1 - min(1.2, lum(c) / lum(bref))) * 0.5 if z == 'jersey' else 1.0)
            elif z in ('jersey', 'num'):
                out[y, x] = shade(j if z == 'jersey' else j, min(1.2, lum(c) / lum(bref)) if z == 'jersey' else 1.0)
            elif z == 'eye':
                out[y, x] = (250, 250, 250)
            elif z == 'hl':
                out[y, x] = shade(j, 1.25)
            elif z == 'pants':
                out[y, x] = shade(p, min(1.05, lum(c) / lum(bref)))
            elif z == 'skin':
                out[y, x] = shade(sk, lum(c) / lum(skref))
            elif z == 'arm':
                out[y, x] = shade(arm, 1.0) if arm is not None else shade(sk, lum(c) / lum(skref))
            elif z == 'glove' and False:
                out[y, x] = shade(gl, max(0.55, min(1.15, lum(c) / gref))) if lum(gl) >= 60 else gl
    # mangas (hombreras) y su franja: jersey fuera del torso, en las filas de los hombros
    ss = hx(u.get('ss') or u['s'])
    if nb:
        tx0, tx1 = nb[2] - 3, nb[3] + 3
        sl = np.zeros(Z.shape, bool)
        for y in range(neck, min(H, neck + 12)):
            for x in range(W):
                if Z[y, x] in ('jersey', 'hl') and ((x < tx0 and pose != 'qb') or x > tx1):
                    sl[y, x] = True
                    out[y, x] = shade(s, lum(g[y, x]) / lum(bref)) if Z[y, x] == 'jersey' else shade(s, 1.25)
        if lum(ss) != lum(s) or (ss != s).any():
            for side in ((range(0, max(0, tx0)),) if pose != 'qb' else ()) + (range(min(W, tx1 + 1), W),):
                bots = [np.where(sl[:, x])[0].max() for x in side if sl[:, x].sum() >= 4]
                if not bots:
                    continue
                yb = int(np.median(bots)) - 1
                for x in side:
                    for yy in (yb - 1, yb):
                        if 0 <= yy < H and sl[yy, x]: out[yy, x] = ss
    # visera polarizada
    if u.get('visor'):
        rows = [y for y in range(face[0], face[1] + 1) if dark[y, face[2]:face[3] + 1].any()][:3]
        for y in rows:
            for x in range(face[2], face[3] + 1):
                if Z[y, x] == 'skin':
                    out[y, x] = np.clip(out[y, x] * 0.25 + np.array([20, 22, 30]) * 0.75, 0, 255)
    # adornos del casco
    hx0, hx1, htop = hb
    cx = (hx0 + hx1 + 1) // 2
    if deco == 'stripe':
        for y in range(htop, max(htop + 3, face[0] - 2)):
            for x in (cx - 1, cx):
                if Z[y, x] in ('shell', 'stripe'): out[y, x] = hd
    elif deco == 'logo':
        ly, lx = htop + max(3, (face[0] - htop) // 2), hx0 + 3
        for dy in range(3):
            for dx in range(3):
                if (dy, dx) not in ((0, 0), (2, 2)) and Z[ly + dy, lx + dx] in ('shell', 'stripe'):
                    out[ly + dy, lx + dx] = hd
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
