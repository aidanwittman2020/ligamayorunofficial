"""Muñequito de coach: gorra, audífonos, polo con los colores del equipo y tabla de jugadas. Mismo estilo de pixel
que los jugadores (versión 2, con sombras). Diseño provisional del sitio."""
import os, hashlib
from PIL import Image

VERSION = 2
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


def img(u, skin, size=112, title='', hair='#2A1C14'):
    key = hashlib.md5(repr((VERSION, sorted(u.items()), skin, hair)).encode()).hexdigest()[:12]
    rel = f'/img/av/c{key}.png'
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site', 'img', 'av', 'c' + key + '.png')
    if not os.path.exists(fp):
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        im = render(u, skin, hair)
        can = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
        can.paste(im, ((SIZE - W) // 2, SIZE - len(ROWS)), im)
        can.save(fp, optimize=True)
    return f'<img class="pxp" src="{rel}" width="{size}" height="{size}" alt="{title}" loading="lazy" style="image-rendering:pixelated">'
