"""Jugadores de cuerpo completo en movimiento (comparador), a partir de los bocetos del usuario (build/data/poses/motion/*.png).
Cada pixel se clasifica en una zona con cajas fijas por pose y se recolorea con el uniforme del equipo."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage
from avatar2 import hx, lum

HERE = os.path.dirname(os.path.abspath(__file__))
# helmet: (y0, y1, x0, x1); face: caja de la cara; num: caja del número; belt: primera fila del pantalón
CFG = {
    'qb': dict(helmet=(1, 13, 12, 28), face=(9, 13, 15, 25), num=(19, 24, 15, 23), belt=25, hands=[(19, 24, 22, 32), (8, 16, 3, 10)],
               paint=[(10, 7, 'a'), (10, 8, 'a'), (11, 6, 'a'), (11, 7, 'a'), (11, 8, 'a'), (12, 4, 'a'), (12, 5, 'a'), (12, 6, 'a'), (12, 7, 'a'), (13, 5, 'a'), (13, 6, 'a'), (13, 7, 'a'),
                     (14, 4, 'K'), (14, 5, 'x'), (14, 6, 'x'), (14, 7, 'x'), (14, 8, 'K')]),
    'rb': dict(helmet=(1, 13, 6, 22), face=(10, 17, 9, 19), num=(20, 24, 11, 19), belt=25, hands=[(18, 25, 0, 10)]),
    'line': dict(helmet=(1, 14, 10, 25), face=(9, 15, 14, 22), num=(18, 23, 13, 22), belt=24),
    'def': dict(helmet=(1, 14, 10, 25), face=(9, 15, 13, 23), num=(20, 24, 13, 23), belt=25, mirror=(1, 13, 35)),
}
FONT6 = {'0': ["0110", "1001", "1001", "1001", "1001", "0110"], '1': ["0010", "0110", "0010", "0010", "0010", "0111"],
         '2': ["0110", "1001", "0001", "0010", "0100", "1111"], '3': ["1110", "0001", "0110", "0001", "0001", "1110"],
         '4': ["0010", "0110", "1010", "1111", "0010", "0010"], '5': ["1111", "1000", "1110", "0001", "0001", "1110"],
         '6': ["0110", "1000", "1110", "1001", "1001", "0110"], '7': ["1111", "0001", "0010", "0010", "0100", "0100"],
         '8': ["0110", "1001", "0110", "1001", "1001", "0110"], '9': ["0110", "1001", "1001", "0111", "0001", "0110"]}
_C = {}


def classify(pose):
    if pose in _C:
        return _C[pose]
    g = np.array(Image.open(os.path.join(HERE, 'data', 'poses', 'motion', pose + '.png')).convert('RGB')).astype(float)
    H, W, _ = g.shape
    c = CFG[pose]
    bg = g[0, 0]
    r, gg, b = g[..., 0], g[..., 1], g[..., 2]
    L = 0.3 * r + 0.59 * gg + 0.11 * b
    isbg = (np.abs(g - bg).sum(2) < 60) & (gg > r)
    dark = (np.max(g, 2) < 85) & ~isbg
    blue = (b > r + 40) & (b > gg + 10) & ~isbg
    white = (np.min(g, 2) > 175) & ~isbg
    greyish = (np.max(g, 2) - np.min(g, 2) < 40) & (L >= 85) & ~isbg & ~white
    warm = (r > b + 35) & ~isbg & ~blue
    skin = warm & (L > 120)
    ball = warm & ~skin
    y0, y1, x0, x1 = c['helmet']; fy0, fy1, fx0, fx1 = c['face']; ny0, ny1, nx0, nx1 = c['num']
    Z = np.full((H, W), '.', object)
    for y in range(H):
        for x in range(W):
            if isbg[y, x]: continue
            inh = y0 <= y <= y1 and x0 <= x <= x1
            inf = fy0 <= y <= fy1 and fx0 <= x <= fx1
            if dark[y, x]: z = 'K'
            elif inh and inf:
                z = 'f' if skin[y, x] or ball[y, x] else ('M' if blue[y, x] or greyish[y, x] and y >= fy0 + 2 else ('e' if white[y, x] else 'M'))
            elif inh and y < fy0 + 1 and not skin[y, x]:
                z = 'H' if blue[y, x] else 'S'
            elif inh and blue[y, x] and y <= fy1:
                z = 'M' if (fx0 - 2 <= x <= fx1 + 2) else 'H'
            elif inh and (white[y, x] or greyish[y, x]) and y <= fy1:
                z = 'S'
            elif ball[y, x] and y < c['belt']: z = 'B'
            elif skin[y, x]: z = 'a'
            elif y >= c['belt']:
                z = 'P' if blue[y, x] else ('w' if white[y, x] or greyish[y, x] else 'K')
            elif ny0 <= y <= ny1 and nx0 <= x <= nx1 and (white[y, x] or greyish[y, x] or L[y, x] > 150): z = 'N'
            elif blue[y, x]: z = 'J'
            elif white[y, x] or greyish[y, x]: z = 'x'
            else: z = 'K'
            Z[y, x] = z
    # huecos de fondo encerrados -> zona vecina más común; halos claros pegados al fondo -> fondo
    bgm = Z == '.'
    lab, n = ndimage.label(bgm)
    edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    for i in range(1, n + 1):
        if i in edge: continue
        ys, xs = np.where(lab == i)
        for y, x in zip(ys, xs):
            nb = [Z[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if 0 <= y + dy < H and 0 <= x + dx < W and Z[y + dy, x + dx] not in ('.', 'K')]
            Z[y, x] = max(set(nb), key=nb.count) if nb else 'K'
    for _ in range(2):
        for y in range(H):
            for x in range(W):
                if Z[y, x] in ('x', 'w', 'S') and any(Z[y + dy, x + dx] == '.' for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)) if 0 <= y + dy < H and 0 <= x + dx < W):
                    Z[y, x] = '.'
    if c.get('mirror'):                                 # cabeza simétrica: el lado derecho (bien dibujado) se copia al izquierdo
        my0, my1, c2 = c['mirror']
        for y in range(my0, my1 + 1):
            for x in range(0, (c2 + 1) // 2):
                if 0 <= c2 - x < W and (y0 <= y <= y1 and x0 - 1 <= x):
                    Z[y, x] = Z[y, c2 - x]; g[y, x] = g[y, c2 - x]; L[y, x] = L[y, c2 - x]
    if pose == 'def':                                   # el linebacker no trae balón: lo café son guantes
        Z[Z == 'B'] = 'K'
    for y in range(max(0, fy1 - 1), H):                 # nada de cuerno a la altura de los hombros
        for x in range(W):
            if Z[y, x] == 'H': Z[y, x] = 'J'
    for y in range(y0, y1 + 1):                         # huecos claros dentro del casco
        row = [x for x in range(x0, x1 + 1) if Z[y, x] != '.']
        if row:
            for x in range(row[0], row[-1] + 1):
                if Z[y, x] == '.': Z[y, x] = 'S'
    # balón = el grupo café más grande; lo demás café es sombra de la piel (o contorno si es muy oscuro)
    lab, n = ndimage.label(Z == 'B')
    if n:
        big = max(range(1, n + 1), key=lambda i: (lab == i).sum())
        for y, x in zip(*np.where((lab > 0) & (lab != big))):
            Z[y, x] = 'a' if L[y, x] > 70 else 'K'
        by, bx = np.where(lab == big)                   # agujetas del balón: blancas, no del color del equipo
        for y in range(by.min() - 1, by.max() + 2):
            for x in range(bx.min() - 1, bx.max() + 2):
                if Z[y, x] in ('x', 'w', 'H', 'S', 'J', 'M'): Z[y, x] = 'l'
    for y, x, z in c.get('paint', []):                  # retoques a mano (p. ej. la mano del QB que agarra el balón)
        Z[y, x] = z
        if z == 'a': L[y, x] = np.median(L[Z == 'a']) if (Z == 'a').any() else 160
    # barra de la careta sobre la frente (no es adorno del casco)
    for y in range(fy0 - 1, fy0 + 1):
        for x in range(fx0 - 1, fx1 + 2):
            if Z[y, x] == 'H': Z[y, x] = 'M'
    # ojos: blanco junto a oscuro dentro de la cara
    for y in range(fy0, fy1 + 1):
        for x in range(fx0, fx1 + 1):
            if Z[y, x] == 'M' and white[y, x]: Z[y, x] = 'e'
    _C[pose] = (g, Z, L)
    return _C[pose]


def q(k):
    return min((0.62, 0.8, 1.0, 1.18, 1.32), key=lambda t: abs(t - k))


def sh(base, k):
    k = q(k)
    return np.clip(base * k, 0, 255) if k <= 1 else np.clip(base + (255 - base) * (k - 1) * 0.8, 0, 255)


def render(pose, u, num, skin='#E3B08A'):
    g, Z, L = classify(pose)
    H, W = Z.shape
    out = np.zeros((H, W, 4), np.uint8)
    col = {k: hx(u[k]) for k in ('h', 'hd', 'hm', 'j', 's', 'ss', 'n')}
    p = hx(u.get('p') or u['j']); sk = hx(skin); arm = hx(u['arm']) if u.get('arm') else None
    deco = u.get('deco', 'stripe')
    ref = {z: np.median(L[Z == z]) for z in set(Z.ravel()) if z != '.'}
    # adorno del casco
    y0, y1, x0, x1 = CFG[pose]['helmet']
    Hm = Z == 'H'
    logo = np.zeros_like(Hm)
    hcx = (x0 + x1) / 2
    for left in (True, False):                          # logo = una mancha de 2x2 por lado, en lo más bajo del cuerno
        ys, xs = np.where(Hm & ((np.arange(W)[None, :] < hcx) if left else (np.arange(W)[None, :] >= hcx)))
        if not len(ys): continue
        d = 1 if left else -1
        ym = ys.max()
        ox = xs[ys == ym].min() if left else xs[ys == ym].max()
        for yy in (ym - 1, ym):
            for xx in (ox, ox + d):
                if 0 <= xx < W and Z[yy, xx] in ('S', 'H'): logo[yy, xx] = True
    y0, y1, x0, x1 = CFG[pose]['helmet']
    top = [x for x in range(W) if Z[y0 + 1, x] in ('S', 'H')]
    cx = (min(top) + max(top)) / 2 if top else W / 2
    scol = {int(np.floor(cx)), int(np.ceil(cx))} if cx != int(cx) else {int(cx)}
    fy0 = CFG[pose]['face'][0]
    for y in range(H):
        for x in range(W):
            z = Z[y, x]
            if z == '.': continue
            k = L[y, x] / ref[z] if ref.get(z) else 1.0
            if z == 'K': c = g[y, x] if L[y, x] < 70 and g[y, x][1] <= g[y, x][0] + 8 else np.array([28, 28, 32])
            elif z in ('S', 'H'):
                isd = (z == 'H' and deco in ('horn', 'horn_only')) or (deco == 'logo' and logo[y, x]) or \
                      (deco in ('stripe', 'horn') and x in scol and y < fy0 and z in ('S', 'H'))
                c = col['hd'] if isd else sh(col['h'], k if z == 'S' else 1.0)
            elif z == 'M' and y < fy0 - 1:                 # arriba de la frente no hay careta: es cuerno (borregos) o casco
                c = col['hd'] if deco in ('horn', 'horn_only') else sh(col['h'], 1.0)
            elif z == 'M': c = col['hm']
            elif z == 'f': c = sh(sk, k)
            elif z == 'e': c = np.array([245, 245, 245])
            elif z == 'J': c = sh(col['j'], k)
            elif z == 'N': c = col['j']
            elif z == 'x': c = col['ss']
            elif z == 'a':
                hand = any(a0 <= y <= a1 and b0 <= x <= b1 for a0, a1, b0, b1 in CFG[pose].get('hands', []))
                c = arm if arm is not None and not hand else sh(sk, min(k, 1.1))
            elif z == 'B': c = g[y, x]
            elif z == 'l': c = np.array([236, 232, 222])
            elif z == 'P': c = sh(p, k)
            elif z == 'w': c = np.array([240, 240, 240]) if L[y, x] > 150 else np.array([150, 150, 156])
            else: c = g[y, x]
            out[y, x, :3] = np.clip(c, 0, 255); out[y, x, 3] = 255
    # número
    ny0, ny1, nx0, nx1 = CFG[pose]['num']
    if num is not None:
        digs = [FONT6[d] for d in str(num) if d in FONT6][:2]
        wt = sum(len(f[0]) for f in digs) + len(digs) - 1
        xs = (nx0 + nx1 + 1) // 2 - wt // 2
        ys = ny0 + max(0, (ny1 - ny0 + 1 - 6) // 2)
        no = hx(u['no']) if u.get('no') else None
        cells = []
        for f in digs:
            for yy, row in enumerate(f):
                for xx, v in enumerate(row):
                    if v == '1': cells.append((ys + yy, xs + xx))
            xs += len(f[0]) + 1
        if no is not None:
            for (yy, xx) in cells:
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    t = (yy + dy, xx + dx)
                    if t not in cells and Z[t] in ('J', 'N'): out[t][:3] = no
        for (yy, xx) in cells:
            if Z[yy, xx] in ('J', 'N', 'K', 'x'): out[yy, xx, :3] = col['n']
    return out


def png(pose, u, num, skin, w=44, h=44):
    im = render(pose, u, num, skin)
    H, W, _ = im.shape
    can = np.zeros((h, w, 4), np.uint8)
    oy, ox = h - H, (w - W) // 2
    can[max(0, oy):max(0, oy) + min(H, h), max(0, ox):max(0, ox) + min(W, w)] = im[max(0, -oy):, max(0, -ox):][:h, :w]
    return Image.fromarray(can, 'RGBA')


DIG35 = {'0': ["111", "101", "101", "101", "111"], '1': ["010", "110", "010", "010", "111"], '2': ["111", "001", "111", "100", "111"],
         '3': ["111", "001", "011", "001", "111"], '4': ["101", "101", "111", "001", "001"], '5': ["111", "100", "111", "001", "111"]}


def field(w=104, h=62, yard=40):
    """Campo pixeleado: franjas de pasto con textura, líneas de yarda (cada 5), marcas y números como en el campo real."""
    rng = np.random.RandomState(7)
    a = np.zeros((h, w, 3))
    G1, G2 = np.array([56, 130, 58]), np.array([66, 144, 64])
    for x in range(w):
        base = G1 if ((x - 12) // 20) % 2 == 0 else G2
        for y in range(h):
            t = rng.rand()
            a[y, x] = base * (0.93 if t < 0.12 else (1.05 if t > 0.9 else 1.0))
    a[:3] = np.array([40, 100, 44]); a[3] = np.array([236, 240, 232])          # banda lateral y su línea
    WH = np.array([236, 240, 232])
    lines = list(range(12, w, 40))
    for i, x in enumerate(lines):
        a[4:, x] = WH
        yd = yard - 10 * (len(lines) // 2) + 10 * i
        yd = 100 - yd if yd > 50 else yd
        s_ = str(yd)
        if len(s_) == 2:
            for k, d in enumerate(s_):
                for yy, row in enumerate(DIG35.get(d, DIG35['0'])):
                    for xx, v in enumerate(row):
                        if v == '1':
                            px = x - 4 + xx if k == 0 else x + 2 + xx
                            if 0 <= px < w: a[7 + yy, px] = WH
    for x in range(12, w, 4):                                               # marcas de cada yarda
        if (x - 12) % 20 == 0: continue
        for y in (15, h - 14):
            a[y, x] = WH
        if (x - 12) % 20 != 0 and (x - 12) % 4 == 0:
            a[4, x] = WH
    for x in range(32, w, 40):                                              # líneas de 5
        a[4:, x] = WH * 0.97
    return a


def scene(pa, pb, scale=4):
    """pa, pb = (pose, uniforme, número, piel). Dos jugadores en el campo, con sombra."""
    f = field()
    h, w, _ = f.shape
    img = Image.fromarray(f.astype(np.uint8)).convert('RGBA')
    for (pose, u, num, sk), cx in ((pa, w // 4 + 1), (pb, 3 * w // 4 - 1)):
        sp = render(pose, u, num, sk)
        H, W, _ = sp.shape
        ys, xs = np.where(sp[..., 3] > 0)
        bot = ys.max()
        x0 = cx - W // 2; y0 = h - 4 - bot
        d = np.array(img).astype(float)
        for x in range(xs.min() - 1, xs.max() + 2):            # sombra
            for dy in (0, 1):
                X, Y = x0 + x, y0 + bot + dy
                if 0 <= X < w and 0 <= Y < h and (dy == 0 or xs.min() + 1 < x < xs.max() - 1):
                    d[Y, X, :3] *= 0.72
        img = Image.fromarray(d.astype(np.uint8))
        img.alpha_composite(Image.fromarray(sp), (x0, y0))
    return img.resize((w * scale, h * scale), Image.NEAREST)


MV_VERSION = 5
POSE_MV = {}
for k in ('OL', 'OT', 'OG', 'C', 'G', 'T'): POSE_MV[k] = 'line'
for k in ('RB', 'FB', 'HB', 'PB', 'WR', 'TE', 'K', 'P', 'LS', 'KR'): POSE_MV[k] = 'rb'
POSE_MV['QB'] = 'qb'


def sprite_file(u, num, skin, pos, site):
    """PNG 44x46 del jugador con su sombra (para el comparador). Devuelve la ruta pública."""
    import hashlib
    pose = POSE_MV.get((pos or '').upper(), 'def')
    key = hashlib.md5(repr((MV_VERSION, pose, sorted(u.items()), num, skin)).encode()).hexdigest()[:12]
    fp = os.path.join(site, 'img', 'mv', key + '.png')
    if not os.path.exists(fp):
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        sp = render(pose, u, num if num != '' else None, skin)
        H, W, _ = sp.shape
        ys, xs = np.where(sp[..., 3] > 0)
        bot = ys.max()
        can = np.zeros((46, 44, 4), np.uint8)
        oy, ox = 43 - bot, (44 - W) // 2
        for x in range(xs.min() - 1, xs.max() + 2):
            for dy in (0, 1):
                X, Y = ox + x, 43 + dy
                if 0 <= X < 44 and (dy == 0 or xs.min() + 1 < x < xs.max() - 1):
                    can[Y, X] = (0, 0, 0, 72)
        part = Image.fromarray(can)
        part.alpha_composite(Image.fromarray(sp), (ox, oy))
        part.save(fp, optimize=True)
    return '/img/mv/' + key + '.png'


def field_file(site):
    fp = os.path.join(site, 'img', 'campo.png')
    Image.fromarray(field().astype(np.uint8)).save(fp, optimize=True)
    return '/img/campo.png'
