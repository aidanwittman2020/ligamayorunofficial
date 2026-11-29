"""Muñequito de coach (gorra, audífonos, polo con los colores del equipo y tabla de jugadas). Mismo estilo de pixel
que los jugadores; diseño provisional del sitio (Aidan conseguirá un diseño base)."""
import os, hashlib
from PIL import Image

VERSION = 1
MAP = r"""
...........KKKKKKKKKK.............
.........KKCCCCCCCCCCKK...........
........KCCCCCCLLCCCCCCK..........
.......KCCCCCCLLLLCCCCCCK.........
......HHHHHHHHHHHHHHHHHHHH........
.......KccccccccccccccccK.........
.......KBBBBBBBBBBBBBBBBBBBK......
......HHKfffffffffffffffKHH.......
.....HHHKfkkkfffffkkkffKHHH.......
.....HHHKfkekffffkekfffKHHH.......
.....HHHKffffffnffffffffKHH.......
......HKKffffffnnfffffffK.H.......
......mmmKffffffffffffffK.........
.........KfffffkkkfffffK..........
..........KKfffffffffKK...........
....KKKKKKKOOKffffffKOOKKKKKK.....
...KJJJJJJKOOOKKKKKKOOOKJJJJJK....
..KJJJJJJJJKOOOObbOOOOKJJJJJJJK...
.KJJJJJJJJJJKKJJbbJJKKJJJJJJJJJK..
.KJJJJJJJJJJJJJJJJJJJJJJJJJJJJJK..
.KsssJJJJJJJJJJJJJJJJJJJJJJJsssK..
.KaaaKJJJJJJJJJJJJJJJJJJJJJKaaaK..
.KaaaKJJJJJJJJJJJJJJJJJJJJJKaaaK..
.KaaaKJJJJJJJJJJJJJJJJJJJKKKggKKK.
.KaaaKJJJJJJJJJJJJJJJJJJKPPPPPPPPK
.KaaaKJJJJJJJJJJJJJJJJJJKPllllllPK
.KaaaKJJJJJJJJJJJJJJJJJJKPPPPPPPPK
.KaaaKJJJJJJJJJJJJJJJJJaaaPllllPPK
.KaaKKJJJJJJJJJJJJJJJJaaaaPPPPPPPK
.KaaKKJJJJJJJJJJJJJJJJKaaaPlllllPK
.KKKKKJJJJJJJJJJJJJJJJKKKKPPPPPPPK
....KKKKKKKKKKKKKKKKKKK..KKKKKKKKK
....KTTTTTTTTTTTTTTTTTK...........
....KTTTTTTTTTTTTTTTTTK...........
"""
ROWS = [r for r in MAP.strip('\n').split('\n')]
W = max(len(r) for r in ROWS)
ROWS = [r.ljust(W, '.') for r in ROWS]
SIZE = 40


def hx(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def sh(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def render(u, skin):
    j = hx(u['j'])
    cap = j if sum(j) < 650 else hx(u['h'])
    lg = hx(u['hd']) if hx(u['hd']) != cap else (255, 255, 255)
    col = hx(u.get('ss') or '#FFFFFF')
    if col == j:
        col = hx(u['hd']) if hx(u['hd']) != j else (245, 245, 245)
    sk = hx(skin)
    pal = {'K': (20, 20, 22), 'C': cap, 'c': sh(cap, .8), 'L': lg, 'H': (32, 32, 36), 'm': (120, 124, 130), 'f': sk, 'k': (28, 24, 22), 'e': (250, 250, 250),
           'J': j, 'O': col, 'b': sh(col, .85), 's': col, 'a': sk, 'P': (214, 170, 110), 'l': (70, 70, 70), 'T': (60, 62, 70), 'B': sh(cap, .6), 'n': sh(sk, .85), 'g': (170, 174, 180)}
    im = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    ox, oy = (SIZE - W) // 2, SIZE - len(ROWS)
    for y, r in enumerate(ROWS):
        for x, ch in enumerate(r):
            if ch != '.':
                im.putpixel((ox + x, oy + y), pal[ch] + (255,))
    return im


def img(u, skin, size=112, title=''):
    key = hashlib.md5(repr((VERSION, sorted(u.items()), skin)).encode()).hexdigest()[:12]
    rel = f'/img/av/c{key}.png'
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site', 'img', 'av', 'c' + key + '.png')
    if not os.path.exists(fp):
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        render(u, skin).save(fp, optimize=True)
    return f'<img class="pxp" src="{rel}" width="{size}" height="{size}" alt="{title}" loading="lazy" style="image-rendering:pixelated">'
