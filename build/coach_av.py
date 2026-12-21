"""Muñequito de coach: gorra, audífonos, polo con los colores del equipo y tabla de jugadas. Mismo estilo de pixel
que los jugadores (versión 2, con sombras). Diseño provisional del sitio."""
import os, hashlib
from PIL import Image

VERSION = 3
M = """
...........KKKKKKKKKKKK...........
.........KKhhhCCCCCCCCCKK.........
........KhhCCCCCCCCCCCCccK........
.......KhCCCCCCCLLLLCCCCCcK.......
.......KCCCCCCCLLLLCCCCCcK.......
.......KccccccccccccccccccK.......
......KBBBBBBBBBBBBBBBBBBBBK......
.......KKKKKKKKKKKKKKKKKKKK.......
.......KrrffffffffffffffrrK.......
......QKrffkkkffffffkkkffrKQ......
.....KHKfffffffffffffffffFKHK.....
.....KHKffkekffffffkekfFFFKHK.....
.....KHKffffffffFfffffffFFKHK.....
.......KKfffffffFFffffffFKK.......
........KffffffffffffffFFK........
........KffffkfffffkffffFK........
.........KffffkkkkkffffFK.........
..........KKffffffffFFKK..........
.....KKKKKKOOKFFFFFFKOOKKKKKK.....
....KiJJJJKOOOoKKKKoOOOKJJJJjK....
...KiJJJJJJKOOOObbOOOOKJJJJJjjK...
..KiJJJJJJJJKKKJbbJKKKJJJJJJjjjK..
..KiJJJJJJJJJJJJJJJJJJJJJJJJjjjK..
..KsssJJJJJJJJJJJJJJJJJJJJJJsssK..
..KaaaKJJJJJJJJJJJJJJJJJJJJKaaAK..
..KaaaKJJJJJJJJJJJJJJJJJJJjKKKKKK.
..KaaaKJJJJJJJJJJJJJJJJJJKggggggK.
..KaaaKJJJJJJJJJJJJJJJJJKPWWWWWWPK
..KaaAKJJJJJJJJJJJJJJJJJKPWllllWPK
..KaaAKJJJJJJJJJJJJJJJJaaPWWWWWWPK
..KKaAKJJJJJJJJJJJJJJJaaaPWlllWWPK
...KKKKJJJJJJJJJJJJJJjaaaPWWWWWWPK
......KJJJJJJJJJJJJJjjKaaPWllllWPK
......KKKKKKKKKKKKKKKKKKKPPPPPPPPK
......KTTTTTTTTTTTTTTTTK.KKKKKKKKK
"""
ROWS = [r for r in M.strip('\n').split('\n')]
W = max(len(r) for r in ROWS)
ROWS = [r.ljust(W, '.') for r in ROWS]
SIZE = 40
HAIR = ['#2A1C14', '#3B2A1E', '#1E1712', '#5A5A5E']


def hx(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def sh(c, k): return tuple(max(0, min(255, int(v * k))) for v in c)
def li(c, k): return tuple(int(v + (255 - v) * k) for v in c)


def render(u, skin='#E3B08A', hair='#2A1C14'):
    j=hx(u['j']); cap=j if sum(j)<650 else hx(u['h'])
    lg=hx(u['hd']) if hx(u['hd'])!=cap else (255,255,255)
    col=hx(u.get('ss') or '#FFFFFF')
    if col==j: col=hx(u['hd']) if hx(u['hd'])!=j else (245,245,245)
    sk=hx(skin)
    pal={'K':(20,20,22),'C':cap,'c':sh(cap,.78),'h':li(cap,.35),'L':lg,'B':sh(cap,.62),'H':(38,38,42),'Q':(95,98,105),'m':(70,72,78),
         'r':hx(hair),'f':sk,'F':sh(sk,.84),'k':(30,24,22),'e':(250,250,250),
         'J':j,'j':sh(j,.78),'i':li(j,.25) if sum(j)<650 else sh(j,.95),'O':col,'o':sh(col,.8),'b':sh(col,.7),'s':col,'a':sk,'A':sh(sk,.84),
         'P':(150,100,55),'W':(244,240,228),'l':(110,110,118),'g':(176,180,188),'T':(55,58,66)}
    im=Image.new('RGBA',(W,len(ROWS)),(0,0,0,0))
    for y,r in enumerate(ROWS):
        for x,ch in enumerate(r):
            if ch!='.': im.putpixel((x,y),pal[ch]+(255,))
    return im


SHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'coach_sheet.png')
# Cajas de los 12 muñequitos de la hoja (x0, y0, x1, y1), en orden de lectura.
_RY = [(12, 328), (351, 662), (684, 1000)]
_RX = [[(115, 372), (495, 712), (799, 1092), (1203, 1438)], [(49, 373), (444, 767), (859, 1078), (1197, 1449)], [(111, 360), (441, 768), (843, 1111), (1199, 1442)]]
POSES = [(x0, y0, x1, y1) for (y0, y1), xs in zip(_RY, _RX) for (x0, x1) in xs]
OUT = 128
_sheet = None
NAVY = (28, 45, 91)
SKIN0 = (252, 172, 104)


def _lum(c): return 0.299 * c[..., 0] + 0.587 * c[..., 1] + 0.114 * c[..., 2]


def render_pose(u, skin, pose, out=None):
    """Muñequito de la hoja del usuario: polo y gorra al color del equipo, piel al tono elegido."""
    import numpy as np
    global _sheet
    if _sheet is None:
        _sheet = Image.open(SHEET).convert('RGBA')
    x0, y0, x1, y1 = POSES[pose % len(POSES)]
    a = np.array(_sheet.crop((x0, y0, x1, y1))).astype(float)
    rgb = a[..., :3]; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    j = np.array(hx(u['j']), float)
    if j.sum() > 650:  # polo blanco: usa un gris claro para que se vea la forma
        j = np.array((236, 236, 232), float)
    sk = np.array(hx(skin), float)
    def tint(mask, base, new):
        f = (_lum(rgb) / _lum(np.array(base, float)))[..., None]
        dark = new * np.minimum(f, 1)
        light = new + (255 - new) * np.clip(f - 1, 0, 1) * .6
        out = np.where(f <= 1, dark, light)
        rgb[mask] = np.clip(out, 0, 255)[mask]
    navy = (b > r + 25) & (b > g + 10)
    skinm = (r > g + 20) & (g > b + 15) & (r > 150)
    tint(skinm, SKIN0, sk)
    tint(navy, NAVY, j)
    a[..., :3] = rgb
    im = Image.fromarray(a.astype('uint8'), 'RGBA')
    side = max(im.width, im.height) + 8
    can = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    can.paste(im, ((side - im.width) // 2, side - im.height), im)
    return can.resize((out or OUT, out or OUT), Image.LANCZOS)


def img(u, skin, size=112, title='', hair='#2A1C14', pose=0):
    key = hashlib.md5(repr((VERSION, sorted(u.items()), skin, pose)).encode()).hexdigest()[:12]
    rel = f'/img/av/c{key}.png'
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site', 'img', 'av', 'c' + key + '.png')
    if not os.path.exists(fp):
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        render_pose(u, skin, pose).save(fp, optimize=True)
    return f'<img class="pxp" src="{rel}" width="{size}" height="{size}" alt="{title}" loading="lazy">'


def big(u, skin, pose=0, size=440):
    """El mismo muñequito, dibujado directo desde la hoja al tamaño de la tarjeta para compartir (sin pasar por 128 px)."""
    key = hashlib.md5(repr((VERSION, sorted(u.items()), skin, pose, size)).encode()).hexdigest()[:12]
    rel = f'/img/av/c{key}-xl.png'
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site', 'img', 'av', 'c' + key + '-xl.png')
    if not os.path.exists(fp):
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        render_pose(u, skin, pose, size).save(fp, optimize=True)
    return rel
