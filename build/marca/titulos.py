import os
import numpy as np
from PIL import Image

OUT = (5, 7, 6, 255)
WHITE = (246, 248, 247, 255)
FACE2 = (214, 222, 217, 255)
FACE3 = (176, 188, 181, 255)
SHINE = (255, 255, 255, 255)
GOLD = (232, 194, 74, 255)
BG = (11, 13, 12, 255)

def hexc(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)

# brand colours: ribbon base, light, dark, extrusion light, extrusion dark, text shadow
BRANDS = {
 'mayor':  dict(c='#3DBE73', l='#7CE4A5', d='#22844C', e1='#22844C', e2='#12522E', s='#0B3A20'),
 'lfa':    dict(c='#E0433A', l='#F58A7F', d='#A3261F', e1='#A3261F', e2='#621410', s='#4A0E0B'),
 'inter':  dict(c='#3A7BEA', l='#8DB6FA', d='#1F4FA8', e1='#1F4FA8', e2='#112D63', s='#0C2049'),
 'juv':    dict(c='#F09A2B', l='#FAC57A', d='#B5650E', e1='#B5650E', e2='#6E3C06', s='#4F2B04'),
 'master': dict(c='#3DBE73', l='#7CE4A5', d='#22844C', e1='#C99A24', e2='#6E5010', s='#0B3A20'),
}
BRANDS = {k: {kk: hexc(vv) for kk, vv in v.items()} for k, v in BRANDS.items()}

def G(rows): return np.array([[ch == 'X' for ch in r] for r in rows], bool)

BIG = {
 'L': G(["XX......"]*8 + ["XXXXXXXX"]*2),
 'I': G(["XXXXXX"]*2 + ["..XX.."]*6 + ["XXXXXX"]*2),
 'G': G([".XXXXXX.","XXXXXXXX","XX....XX","XX......","XX......","XX..XXXX","XX..XXXX","XX....XX","XXXXXXXX",".XXXXXX."]),
 'A': G(["..XXXX..",".XXXXXX.","XX....XX","XX....XX","XX....XX","XXXXXXXX","XXXXXXXX","XX....XX","XX....XX","XX....XX"]),
 'M': G(["XX......XX","XXX....XXX","XXXX..XXXX","XX.XXXX.XX","XX..XX..XX"] + ["XX......XX"]*5),
 'Y': G(["XX....XX"]*3 + [".XX..XX.","..XXXX.."] + ["...XX..."]*5),
 'O': G([".XXXXXX.","XXXXXXXX"] + ["XX....XX"]*6 + ["XXXXXXXX",".XXXXXX."]),
 'R': G(["XXXXXXX.","XXXXXXXX","XX....XX","XX....XX","XXXXXXXX","XXXXXXX.","XX..XX..","XX...XX.","XX....XX","XX....XX"]),
 'F': G(["XXXXXXXX"]*2 + ["XX......"]*2 + ["XXXXXX.."]*2 + ["XX......"]*4),
 'T': G(["XXXXXXXX"]*2 + ["...XX..."]*8),
 'B': G(["XXXXXXX.","XXXXXXXX","XX....XX","XX....XX","XXXXXXX.","XXXXXXX.","XX....XX","XX....XX","XXXXXXXX","XXXXXXX."]),
 'U': G(["XX....XX"]*8 + ["XXXXXXXX",".XXXXXX."]),
 'N': G(["XX....XX","XXX...XX","XXXX..XX","XX.XX.XX","XX.XX.XX","XX..XXXX","XX...XXX","XX....XX","XX....XX","XX....XX"]),
 'E': G(["XXXXXXXX"]*2 + ["XX......"]*2 + ["XXXXXX.."]*2 + ["XX......"]*2 + ["XXXXXXXX"]*2),
 'D': G(["XXXXXX..","XXXXXXX.","XX...XXX"] + ["XX....XX"]*4 + ["XX...XXX","XXXXXXX.","XXXXXX.."]),
 'J': G(["...XXXXX"]*2 + ["......XX"]*5 + ["XX....XX","XXXXXXXX",".XXXXXX."]),
 'V': G(["XX....XX"]*5 + [".XX..XX."]*2 + ["..XXXX.."]*2 + ["...XX..."]),
 ' ': np.zeros((10, 3), bool),
}
SMALL = {
 'U': G(["XX..XX"]*5 + ["XXXXXX",".XXXX."]),
 'N': G(["XX..XX","XXX.XX","XXXXXX","XX.XXX","XX..XX","XX..XX","XX..XX"]),
 'O': G([".XXXX.","XXXXXX","XX..XX","XX..XX","XX..XX","XXXXXX",".XXXX."]),
 'F': G(["XXXXXX","XXXXXX","XX....","XXXXX.","XX....","XX....","XX...."]),
 'I': G(["XXXX"] + [".XX."]*5 + ["XXXX"]),
 'C': G([".XXXXX","XXXXXX","XX....","XX....","XX....","XXXXXX",".XXXXX"]),
 'A': G([".XXXX.","XXXXXX","XX..XX","XXXXXX","XX..XX","XX..XX","XX..XX"]),
 'L': G(["XX...."]*5 + ["XXXXXX"]*2),
}

def word_mask(word, font, gap, scale):
    gl = [font[ch] for ch in word]
    h = gl[0].shape[0]
    w = sum(g.shape[1] for g in gl) + gap * (len(gl) - 1)
    m = np.zeros((h, w), bool); x = 0
    for g in gl:
        m[:, x:x + g.shape[1]] = g; x += g.shape[1] + gap
    return np.kron(m, np.ones((scale, scale), bool))

def shift(m, dy, dx):
    out = np.zeros_like(m); H, W = m.shape
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = m[ys, xs]; return out

def dilate(m): return m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)

class Canvas:
    def __init__(s, W, H):
        s.W, s.H = W, H; s.img = np.zeros((H, W, 4), np.uint8)
    def mask(s): return np.zeros((s.H, s.W), bool)
    def paint(s, m, col): s.img[m] = col
    def rows(s): return np.arange(s.H)[:, None] * np.ones((1, s.W), int)

def big_word(cv, word, y, x, br, scale=2, ext=3):
    m = word_mask(word, BIG, 1, scale)
    face = cv.mask(); face[y:y + m.shape[0], x:x + m.shape[1]] = m
    extr = cv.mask()
    for k in range(1, ext + 1): extr |= shift(face, k, 0)
    extr &= ~face
    outline = dilate(face | extr) & ~(face | extr)
    h = m.shape[0]; rows = cv.rows() - y
    cv.paint(outline, OUT); cv.paint(extr, br['e2']); cv.paint(extr & shift(face, 1, 0), br['e1'])
    cv.paint(face, WHITE); cv.paint(face & (rows >= int(h * .55)), FACE2); cv.paint(face & (rows >= int(h * .8)), FACE3)
    cv.paint(face & ~shift(face, 1, 0) & ~shift(face, 0, 1), SHINE)
    cv.paint(face & ~shift(face, 0, -1) & (rows >= int(h * .55)), FACE3)
    return m.shape

def big_size(word, scale=2):
    m = word_mask(word, BIG, 1, scale); return m.shape  # (h, w) of face only

def ribbon(cv, y, x, br, tails=True):
    t = word_mask('UNOFFICIAL', SMALL, 2, 1)
    padx, pady = 6, 3
    w, h = t.shape[1] + 2 * padx, t.shape[0] + 2 * pady
    body = cv.mask(); body[y:y + h, x:x + w] = True
    tl = cv.mask()
    if tails:
        tw = 9
        for side in (-1, 1):
            xs = x - tw + 3 if side < 0 else x + w - 3
            tl[y + 3:y + h + 3, max(xs, 0):xs + tw] = True
            cx = xs if side < 0 else xs + tw - 1
            mid = y + 3 + h // 2
            for k in range(4):
                xx = cx + (k if side < 0 else -k)
                tl[mid - (3 - k):mid + (3 - k) + 1, xx] = False
        tl &= ~body
    fold = (shift(body, 3, 0) & ~body) & tl
    outline = dilate(body | tl) & ~(body | tl)
    cv.paint(outline, OUT); cv.paint(tl, br['d']); cv.paint(fold, br['e2']); cv.paint(body, br['c'])
    cv.paint(body & ~shift(body, 1, 0), br['l']); cv.paint(body & ~shift(body, -1, 0), br['d'])
    st = cv.mask()
    for xx in range(x + 2, x + w - 2, 2): st[y + 1, xx] = True; st[y + h - 2, xx] = True
    cv.paint(st & body, GOLD)
    tm = cv.mask(); tm[y + pady:y + pady + t.shape[0], x + padx:x + padx + t.shape[1]] = t
    cv.paint(shift(tm, 1, 1) & ~tm, br['s']); cv.paint(tm, WHITE)
    return h, w

RIB_W = word_mask('UNOFFICIAL', SMALL, 2, 1).shape[1] + 12
RIB_H = 7 + 6

def stacked(lines, br, scale=2, tile=False, rtop=False):
    S = 128; cv = Canvas(S, S)
    if tile:
        yy, xx = np.mgrid[0:S, 0:S]; r = 14; t = np.ones((S, S), bool)
        for cy, cx in ((r, r), (r, S - 1 - r), (S - 1 - r, r), (S - 1 - r, S - 1 - r)):
            corner = ((yy < r) if cy == r else (yy > S - 1 - r)) & ((xx < r) if cx == r else (xx > S - 1 - r))
            t &= ~(corner & ((yy - cy) ** 2 + (xx - cx) ** 2 > r * r))
        border = t & ~(shift(t, 3, 0) & shift(t, -3, 0) & shift(t, 0, 3) & shift(t, 0, -3))
        cv.paint(t, BG); cv.paint(border, br['c'])
        for x_ in range(16, S - 16, 12):
            cv.img[t & (np.abs(xx - x_) < 1) & (yy > 8) & (yy < S - 8) & ~border] = (24, 30, 27, 255)
    sizes = [big_size(w, scale) for w in lines]
    total = sum(h + 4 for h, _ in sizes) + (len(lines) - 1) * 2 + 2 + RIB_H + 4
    y = (S - total) // 2
    if rtop:
        ribbon(cv, y, (S - RIB_W) // 2, br); y += RIB_H + 6
    for word, (h, w) in zip(lines, sizes):
        big_word(cv, word, y, (S - w) // 2, br, scale); y += h + 4 + 2
    if not rtop:
        ribbon(cv, y, (S - RIB_W) // 2, br)
    return Image.fromarray(cv.img, 'RGBA')

def horizontal(text, br, scale=2, rtop=False):
    h, w = big_size(text, scale)
    gap = 14
    W = 4 + w + gap + RIB_W + 12; H = h + 10
    cv = Canvas(W, H)
    if rtop:
        ribbon(cv, (H - RIB_H) // 2 - 1, 9, br)
        big_word(cv, text, 2, 9 + RIB_W + gap - 3, br, scale)
    else:
        big_word(cv, text, 2, 3, br, scale)
        ribbon(cv, (H - RIB_H) // 2 - 1, 3 + w + gap + 6, br)
    return Image.fromarray(cv.img, 'RGBA')

FAMILY = [
 ('mayor',  ['LIGA', 'MAYOR'], 'LIGA MAYOR', 2),
 ('lfa',    ['LFA'], 'LFA', 3),
 ('inter',  ['INTER', 'MEDIA'], 'INTERMEDIA', 2),
 ('juv',    ['JUVENIL'], 'JUVENIL', 2),
 ('master', ['FOOT', 'BALL'], 'FOOTBALL', 2),
]

if __name__ == '__main__':
    # Salida: carpeta 'titulos_generados' junto a este archivo. Requiere: pip install pillow numpy
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'titulos_generados')
    os.makedirs(out, exist_ok=True)
    for key, lines, htext, sc in FAMILY:
        br = BRANDS[key]
        rt = key == 'master'
        stacked(lines, br, sc, rtop=rt).save(f'{out}/{key}_128.png')
        stacked(lines, br, sc, tile=True, rtop=rt).save(f'{out}/{key}_icono_128.png')
        horizontal(htext, br, 2, rtop=rt).save(f'{out}/{key}_horizontal.png')
        icon = stacked(lines, br, sc, tile=True, rtop=rt)
        icon.resize((256, 256), Image.NEAREST).save(f'{out}/{key}_icono_256.png')
        icon.resize((512, 512), Image.NEAREST).save(f'{out}/{key}_icono_512.png')
        icon.resize((48, 48), Image.LANCZOS).save(f'{out}/{key}_favicon_48.png')
        icon.resize((32, 32), Image.LANCZOS).save(f'{out}/{key}_favicon_32.png')
        hz = horizontal(htext, br, 2, rtop=rt)
        hz.resize((hz.width * 2, hz.height * 2), Image.NEAREST).save(f'{out}/{key}_horizontal_2x.png')
        # social share image 1200x630: stacked logo at 4x on dark field
        og = Image.new('RGBA', (1200, 630), BG)
        px = Image.new('RGBA', (1200, 630), (0, 0, 0, 0))
        from PIL import ImageDraw
        dr = ImageDraw.Draw(og)
        for x_ in range(60, 1200, 60):
            dr.rectangle((x_, 0, x_ + 3, 630), fill=(22, 27, 24, 255))
        dr.rectangle((0, 618, 1200, 630), fill=br['c'])
        big = stacked(lines, br, sc, rtop=rt).resize((512, 512), Image.NEAREST)
        og.alpha_composite(big, ((1200 - 512) // 2, (630 - 512) // 2 - 6))
        og.convert('RGB').save(f'{out}/{key}_compartir_1200x630.png')
    print('ok')
