#!/usr/bin/env python3
"""Post de Navidad (dic 2026): la portada aprobada de los calendarios (estadio nocturno en pixel art, logo apilado,
muñequitos de medio cuerpo) con nieve en pixel art y el texto de felicitación. 1080 x 1350 para Facebook e Instagram.

Uso:  python3 build/navidad_redes.py <carpeta>
"""
import os, sys, random
from PIL import Image, ImageDraw
import ogcards as O
import avatar as AV
import calendario_bocetos as B
import calendario_redes as C
import generate as G

W, H = C.W, C.H
ACC, ACC_D = '#E0413A', '#8E1A22'      # rojo navideño (sombra del título en el tono oscuro)
txt = C.txt


def nieve(im, seed=25, n=260):
    """Copos cuadrados (múltiplos de 4 px, la misma retícula del estadio), más grandes y opacos los de enfrente."""
    R = random.Random(seed)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for _ in range(n):
        x, y = R.randrange(0, W, 4), R.randrange(0, H - 120, 4)
        s = R.choice((4, 4, 4, 8, 8, 12))
        a = {4: 120, 8: 190, 12: 235}[s]
        d.rectangle([x, y, x + s - 1, y + s - 1], fill=(255, 255, 255, a))
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


def post(path):
    im = C.estadio()
    im = B.oscurecer(im, 0, 600, 175, 80)
    im = nieve(im)
    d = ImageDraw.Draw(im)
    lg = Image.open(os.path.join(O.SITE, 'img', 'marca', 'unofficial-football', 'apilado-movil.png')).convert('RGBA')
    lg = lg.resize((lg.width * 5, lg.height * 5), Image.NEAREST)
    im.paste(lg, (W // 2 - lg.width // 2, 130), lg)
    y = 130 + lg.height
    txt(d, (W // 2, y + 30), 'FELIZ', 64, 900, 100, fill='#FFFFFF', anchor='ma')
    for dx, dy, c in ((8, 8, ACC_D), (0, 0, '#FFFFFF')):
        txt(d, (W // 2 + dx, y + 100 + dy), 'NAVIDAD', 190, 900, 75, fill=c, anchor='ma')
    sub = 'GRACIAS POR VIVIR LA TEMPORADA 2026 CON NOSOTROS'
    f = O.font(26, 800, 100)
    tw = d.textlength(sub, font=f)
    yb = y + 330
    d.rectangle([W // 2 - tw / 2 - 22, yb - 10, W // 2 + tw / 2 + 22, yb + 38], fill='#0E1511')
    d.rectangle([W // 2 - tw / 2 - 22, yb - 10, W // 2 - tw / 2 - 16, yb + 38], fill=ACC)
    txt(d, (W // 2, yb), sub, 26, 800, 100, fill=O.INK, anchor='ma')
    # los 14 Grandes en dos líneas escalonadas, como en la portada del calendario
    ks = sorted(G.TEAMS, key=lambda k: G.TEAMS[k]['n'])
    atras, adelante = ks[1::2], ks[0::2]
    px, paso = 168, 140
    n = len(adelante)
    y_at = yb + 92
    y_ad = y_at + round(px * .6)
    pos = [(k, W // 2 + (i - (n - 1) / 2) * paso + paso / 4, y_at, i) for i, k in enumerate(atras)] + \
          [(k, W // 2 + (i - (n - 1) / 2) * paso - paso / 4, y_ad, i + 1) for i, k in enumerate(adelante)]
    for j_, (k, cx, yy, i) in enumerate(pos):
        if j_ == len(atras):
            im = B.oscurecer(im, y_at + round(px * .6), y_at + px, 0, 200, color=(20, 52, 28))
        sp = C.jugador(k, AV.uniform('14G', k), px, i)
        bb = sp.getbbox()
        assert cx - sp.width / 2 + bb[0] >= 8 and cx - sp.width / 2 + bb[2] <= W - 8, f'{k} se sale del cuadro'
        im.paste(sp, (round(cx - sp.width / 2), yy), sp)
    fin = y_ad + px
    im = B.oscurecer(im, fin - 90, fin + 20, 0, 235)
    im = B.oscurecer(im, fin + 20, H, 235, 255)
    d = ImageDraw.Draw(im)
    s = 'NOS VEMOS EN 2027'
    yc = max(fin + 56, 1110)
    f = O.font(30, 900, 100)
    tw = d.textlength(s, font=f)
    d.text((W // 2 - tw / 2, yc), s, font=f, fill='#FFFFFF')
    d.line([C.M, yc + 16, W // 2 - tw / 2 - 28, yc + 16], fill='#3A4A41', width=2)
    d.line([W // 2 + tw / 2 + 28, yc + 16, W - C.M, yc + 16], fill='#3A4A41', width=2)
    C.pie(im, d, ACC, '', linea=False)
    im.save(path)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    post(os.path.join(out, 'navidad-2026.png'))
    print('ok', out)
