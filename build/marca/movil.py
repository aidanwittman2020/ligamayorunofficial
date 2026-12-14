"""Logo apilado compacto para el encabezado en celular: el mismo diseño de titulos.py con las letras grandes a escala 1
(el listón «UNOFFICIAL» queda igual). Se guarda recortado a su contenido en 1x y 2x (vecino más cercano), nunca escalado a medias.
Correr después de regenerar los títulos:  python3 build/marca/movil.py"""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titulos as T
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'site', 'img', 'marca')
# Listón compacto para celular: letras de «UNOFFICIAL» con 1 pixel de separación (en vez de 2), menos relleno y colas más cortas.
def ribbon_movil(cv, y, x, br, tails=True):
    t = T.word_mask('UNOFFICIAL', T.SMALL, 1, 1)
    padx, pady = 4, 3
    w, h = t.shape[1] + 2 * padx, t.shape[0] + 2 * pady
    body = cv.mask(); body[y:y + h, x:x + w] = True
    tl = cv.mask()
    if tails:
        tw = 6
        for side in (-1, 1):
            xs = x - tw + 3 if side < 0 else x + w - 3
            tl[y + 3:y + h + 3, max(xs, 0):xs + tw] = True
            cx = xs if side < 0 else xs + tw - 1
            mid = y + 3 + h // 2
            for k in range(3):
                xx = cx + (k if side < 0 else -k)
                tl[mid - (2 - k):mid + (2 - k) + 1, xx] = False
        tl &= ~body
    S = T.shift
    fold = (S(body, 3, 0) & ~body) & tl
    outline = T.dilate(body | tl) & ~(body | tl)
    cv.paint(outline, T.OUT); cv.paint(tl, br['d']); cv.paint(fold, br['e2']); cv.paint(body, br['c'])
    cv.paint(body & ~S(body, 1, 0), br['l']); cv.paint(body & ~S(body, -1, 0), br['d'])
    st = cv.mask()
    for xx in range(x + 2, x + w - 2, 2): st[y + 1, xx] = True; st[y + h - 2, xx] = True
    cv.paint(st & body, T.GOLD)
    tm = cv.mask(); tm[y + pady:y + pady + t.shape[0], x + padx:x + padx + t.shape[1]] = t
    cv.paint(S(tm, 1, 1) & ~tm, br['s']); cv.paint(tm, T.WHITE)
    return h, w


T.ribbon = ribbon_movil
T.RIB_W = T.word_mask('UNOFFICIAL', T.SMALL, 1, 1).shape[1] + 8

for key, lines, d in (('mayor', ['LIGA MAYOR'], 'liga-mayor'), ('lfa', ['LFA'], 'lfa'), ('inter', ['INTERMEDIA'], 'intermedia'),
                      ('juv', ['JUVENIL'], 'juvenil'), ('master', ['FOOTBALL'], 'unofficial-football')):
    im = T.stacked(lines, T.BRANDS[key], 1, rtop=key == 'master').convert('RGBA')
    x0, y0, x1, y1 = im.getbbox()
    c = im.crop((x0 - 1, y0 - 1, x1 + 1, y1 + 1))
    c.save(os.path.join(BASE, d, 'apilado-movil.png'))
    c.resize((c.width * 2, c.height * 2), Image.NEAREST).save(os.path.join(BASE, d, 'apilado-movil-2x.png'))
    print(d, c.size)
