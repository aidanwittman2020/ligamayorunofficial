#!/usr/bin/env python3
"""Reel del calendario (dic 2026), 1080 x 1920 a 30 fps, para Reels e historias.

1) Portada animada (la de calendario_redes): el logo baja, aparece CALENDARIO + año, los muñequitos saltan a la cancha uno por uno.
2) Las semanas (las mismas imágenes del carrusel), una tras otra, entrando desde la derecha.
3) Cierre: fecha de arranque y el sitio.
Las imágenes de 1080 x 1350 van centradas; arriba y abajo se completa con el color de su borde (zona de la interfaz de Instagram).

Uso:  LFA_JUEGOS_JSON=<json> python3 build/reel_calendario.py lfa <carpeta del carrusel> <salida.mp4>
"""
import os, sys, subprocess, math
from PIL import Image, ImageDraw
import ogcards as O
import calendario_bocetos as B
import calendario_redes as C

W, H, FPS = 1080, 1920, 30
OY = (H - C.H) // 2          # 285: dónde va la imagen de 1350 dentro del cuadro vertical
TOP, BOT = (12, 18, 18), (14, 21, 17)


def lienzo(im1350, acc='#F26A5F'):
    """La imagen de 1350 al centro; su barra de color se pasa al borde de abajo del cuadro vertical."""
    c = Image.new('RGB', (W, H), BOT)
    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, OY], fill=TOP)
    c.paste(im1350.crop((0, 0, W, C.H - 16)), (0, OY))
    d.rectangle([0, H - 16, W, H], fill=acc)
    return c


def ease(x):
    x = max(0., min(1., x))
    return 1 - (1 - x) ** 3


def back(x):   # sale de abajo con un pequeño rebote
    x = max(0., min(1., x))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def piezas_portada(L):
    """Fondo, logo, textos y los muñequitos con su posición final (lo mismo que dibuja C.portada)."""
    acc, acc_d = L['acc'], L['acc_d']
    bg = B.oscurecer(C.estadio(), 0, 560, 170, 70)
    lg = Image.open(os.path.join(O.SITE, 'img', 'marca', L['marca'], 'apilado-movil.png')).convert('RGBA')
    lg = lg.resize((lg.width * 6, lg.height * 6), Image.NEAREST)
    y = 70 + lg.height
    txt = Image.new('RGBA', (C.W, C.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    C.txt(d, (C.W // 2, y + 26), 'CALENDARIO', 50, 900, 100, fill='#FFFFFF', anchor='ma')
    C.txt(d, (C.W // 2 + 8, y + 92), str(L['anio']), 236, 900, 75, fill=acc_d, anchor='ma')
    C.txt(d, (C.W // 2, y + 84), str(L['anio']), 236, 900, 75, fill='#FFFFFF', anchor='ma')
    sub = L['sub']
    tw = d.textlength(sub, font=C.F(28, 800, 100))
    yb = y + 334
    d.rectangle([C.W // 2 - tw / 2 - 22, yb - 10, C.W // 2 + tw / 2 + 22, yb + 40], fill='#0E1511')
    C.txt(d, (C.W // 2, yb), sub, 28, 800, 100, fill=O.INK, anchor='ma')
    ks = sorted(L['equipos'], key=lambda k: L['equipos'][k][0])
    atras, adelante = ks[1::2], ks[0::2]
    px, paso = L['px'], L['paso']
    n = len(adelante)
    y_at = yb + 96
    y_ad = y_at + round(px * .6)
    pos = [(k, C.W // 2 + (i - (n - 1) / 2) * paso + paso / 4, y_at, i) for i, k in enumerate(atras)] + \
          [(k, C.W // 2 + (i - (n - 1) / 2) * paso - paso / 4, y_ad, i + 1) for i, k in enumerate(adelante)]
    sp = [(C.jugador(k, L['equipos'][k][2], px, i), round(cx - px / 2), yy) for k, cx, yy, i in pos]
    fin = y_ad + px
    pie = Image.new('RGBA', (C.W, C.H), (0, 0, 0, 0))
    base = B.oscurecer(Image.new('RGB', (C.W, C.H), (0, 0, 0)), fin - 90, fin + 20, 0, 235)   # solo para medir; el pie se dibuja abajo
    return dict(bg=bg, lg=lg, txt=txt, sp=sp, n_at=len(atras), y_at=y_at, px=px, fin=fin, acc=acc)


def frame_portada(P, L, t):
    im = P['bg'].copy()
    # logo: baja desde arriba (0 - 0.6 s)
    a = ease(t / .6)
    im.paste(P['lg'], (C.W // 2 - P['lg'].width // 2, round(70 - 260 * (1 - a))), P['lg'])
    # textos: aparecen (0.5 - 1.1 s)
    al = ease((t - .5) / .6)
    if al > 0:
        tx = P['txt'] if al >= 1 else Image.eval(P['txt'].getchannel('A'), lambda v: int(v * al))
        if al < 1:
            t2 = P['txt'].copy(); t2.putalpha(tx); tx = t2
        im.paste(tx, (0, 0), tx)
    # muñequitos: entran uno por uno saltando desde abajo (desde 1.0 s, cada 0.12 s)
    orden = sorted(range(len(P['sp'])), key=lambda j: P['sp'][j][1])
    for j_, (s, x, y) in enumerate(P['sp']):
        if j_ == P['n_at']:
            im = B.oscurecer(im, P['y_at'] + round(P['px'] * .6), P['y_at'] + P['px'], 0, 200, color=(20, 52, 28))
        k = orden.index(j_)
        b = back((t - 1.0 - .12 * k) / .45)
        if t - 1.0 - .12 * k <= 0:
            continue
        im.paste(s, (x, round(y + 260 * (1 - b))), s)
    im = B.oscurecer(im, P['fin'] - 90, P['fin'] + 20, 0, 235)
    im = B.oscurecer(im, P['fin'] + 20, C.H, 235, 255)
    d = ImageDraw.Draw(im)
    if t > 2.6:
        C.cta(d, P['acc'], max(P['fin'] + 48, 1120), 'ASÍ VIENE LA TEMPORADA')
    C.pie(im, d, P['acc'], '', linea=False)
    return lienzo(im)


def frame_cierre(L, t, cuando):
    im = B.oscurecer(C.estadio(), 0, C.H, 200, 235)
    d = ImageDraw.Draw(im)
    a = ease(t / .5)
    C.txt(d, (C.W // 2, 300), f'LA {L["corto"]} {L["anio"]} ARRANCA EL', 44, 900, 100, fill='#FFFFFF', anchor='ma')
    C.txt(d, (C.W // 2 + 8, 400 + 8), cuando, 190, 900, 75, fill=L['acc_d'], anchor='ma')
    C.txt(d, (C.W // 2, 400 - round(30 * (1 - a))), cuando, 190, 900, 75, fill='#FFFFFF', anchor='ma')
    C.txt(d, (C.W // 2, 720), 'CALENDARIO COMPLETO EN', 30, 800, 100, fill=O.MUTED, anchor='ma')
    C.txt(d, (C.W // 2, 770), 'ligamayorunofficial.com', 52, 800, 100, fill='#FFFFFF', anchor='ma')
    C.pie(im, d, L['acc'], '', linea=False)
    return lienzo(im)


def escena(path, frames, dur):
    tmp = path[:-4] + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for i in range(round(dur * FPS)):
        p.stdin.write(frames(i / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    os.replace(tmp, path)


def main(clave, carpeta, out, cuando='27 FEB'):
    L = C.liga_lfa() if clave == 'lfa' else C.liga_int()
    P = piezas_portada(L)
    tmpd = out[:-4] + '-partes'
    os.makedirs(tmpd, exist_ok=True)
    partes = [os.path.join(tmpd, '0.mp4')]
    escena(partes[0], lambda t: frame_portada(P, L, t), 4.2)
    sem = sorted(f for f in os.listdir(carpeta) if 'semana' in f)
    ims = [lienzo(Image.open(os.path.join(carpeta, f)).convert('RGB')) for f in sem]
    seg = .9
    def fs(t):
        i = min(int(t // seg), len(ims) - 1)
        u = t - i * seg
        if i == 0 or u >= .22:
            return ims[i]
        x = round(W * (1 - ease(u / .22)))
        c = ims[i - 1].copy(); c.paste(ims[i].crop((0, 0, W - x, H)), (x, 0)); return c
    partes.append(os.path.join(tmpd, '1.mp4'))
    escena(partes[1], fs, seg * len(ims))
    partes.append(os.path.join(tmpd, '2.mp4'))
    escena(partes[2], lambda t: frame_cierre(L, t, cuando), 2.6)
    lst = os.path.join(tmpd, 'lista.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in partes))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)
    print('ok', out)


if __name__ == '__main__':
    if len(sys.argv) > 4 and sys.argv[4] == 'frames':   # frames de prueba
        L = C.liga_lfa(); P = piezas_portada(L)
        for t in (0.4, 1.5, 3.8):
            frame_portada(P, L, t).save(f'/home/claude/subir/reel-t{t}.png')
        frame_cierre(L, 2.0, '27 FEB').save('/home/claude/subir/reel-cierre.png')
        print('frames ok')
    else:
        main(*sys.argv[1:4])
