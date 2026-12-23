#!/usr/bin/env python3
"""Bocetos del rediseño de los calendarios 2027 (LFA como referencia): 3 portadas (A videojuego, B editorial, C campaña)
y 3 distribuciones de una semana. Solo para comparar; no reemplaza build/calendario_posts.py ni sus imágenes.

Recursos: escudos de site/img/lfa (sin modificar), muñequitos de avatar2 (los de los perfiles, medio cuerpo, sin cambios)
y el calendario de la hoja LFA. Todo el pixel art se escala a múltiplos enteros con NEAREST (sin suavizar).
Uso: LFA_JUEGOS_JSON=<juegos.json> python3 build/calendario_bocetos.py <carpeta>
"""
import os, sys, json, random, zlib, math
from PIL import Image, ImageDraw
import ogcards as O
import avatar as AV
import avatar2 as A2
import lfa as L
import calendario_posts as CP

W, H, M = 1080, 1350, 72
RED = '#F26A5F'          # rojo LFA (el mismo acento de siempre)
RED_D = '#C2342B'
BG = O.BG
CARD, CARD_LINE = '#18231D', '#2C3B33'
HANDLE, WEB = '@unofficial.football.mex', 'ligamayorunofficial.com'
F = O.font


# ---------------------------------------------------------------- piezas
def esc(k, size):
    """Escudo nítido: los escudos son pixel art de 64 px dibujados a 192 (x3); se baja a su retícula y se sube a múltiplo entero."""
    im = Image.open(os.path.join(O.SITE, 'img', 'lfa', k + '.png')).convert('RGBA')
    if size % 64 == 0:
        return im.resize((64, 64), Image.NEAREST).resize((size, size), Image.NEAREST)
    return im.resize((size, size), Image.NEAREST)


def jugador(k, f, i=0):
    """Muñequito de medio cuerpo del perfil (avatar2) con el uniforme del equipo, x f."""
    skin = AV.SKIN[zlib.crc32(k.encode()) % len(AV.SKIN)]
    im = A2.png(CP.POSES[i % len(CP.POSES)], AV.uniform('LFA', k), '27', skin)
    return im.resize((im.width * f, im.height * f), Image.NEAREST)


def txt(d, xy, s, size, wt=900, wd=75, fill=O.INK, anchor='la'):
    d.text(xy, s, font=F(size, wt, wd), fill=fill, anchor=anchor)


def fit(d, s, size, wt, wd, max_w):
    while size > 10 and d.textlength(s, font=F(size, wt, wd)) > max_w:
        size -= 2
    return size


def logo(im, x=M, y=52, h=48):
    lg = Image.open(os.path.join(O.SITE, 'img', 'marca', 'lfa', 'horizontal-2x.png')).convert('RGBA')
    lg = lg.resize((round(lg.width * h / lg.height), h), Image.LANCZOS)
    im.paste(lg, (x, y), lg)


def pie(im, d, fuente, linea=True):
    if fuente:
        txt(d, (M, 1180), 'Fuente: ' + fuente, 24, 600, 100, fill=O.MUTED)
    if linea:
        d.line([M, 1232, W - M, 1232], fill='#26302A', width=2)
    txt(d, (M, 1256), HANDLE, 26, 800, 100, fill=O.GRAY)
    txt(d, (W - M, 1256), WEB, 26, 700, 100, fill=O.MUTED, anchor='ra')
    d.rectangle([0, H - 16, W, H], fill=RED)


def flecha(d, x, y, s=22, fill=RED):
    d.polygon([(x, y), (x + s, y + s * .7), (x, y + s * 1.4)], fill=fill)


def cta(d, cx, y, s='DESLIZA PARA VER EL CALENDARIO', size=30, fill=O.INK, chip=True):
    f = F(size, 900, 100)
    tw = d.textlength(s, font=f)
    x0 = cx - (tw + 60) / 2
    if chip:
        d.rounded_rectangle([x0 - 22, y - 16, x0 + tw + 60 + 22, y + size + 18], radius=8, fill=RED)
        d.text((x0, y), s, font=f, fill='#FFFFFF')
        flecha(d, x0 + tw + 22, y + 4, 22, '#FFFFFF')
    else:
        d.text((x0, y), s, font=f, fill=fill)
        flecha(d, x0 + tw + 22, y + 4, 22)


# ---------------------------------------------------------------- estadio nocturno en pixel art (fondo de la propuesta A)
def estadio(w=270, h=338, campo_y=212, seed=7):
    """Dibujado a 1/4 y escalado x4 sin suavizar: cielo nocturno, torres de luz, tribunas con público y el campo con yardas."""
    R = random.Random(seed)
    im = Image.new('RGB', (w, h), '#070B14')
    d = ImageDraw.Draw(im)
    cielo = ['#070B14', '#0A1020', '#0D152A', '#111B33', '#15213B']
    for i, c in enumerate(cielo):          # bandas (el degradado en pixel art va por escalones)
        d.rectangle([0, i * 26, w, i * 26 + 26], fill=c)
    for y in range(130, 150, 2):            # resplandor de las luces sobre las tribunas
        d.line([0, y, w, y], fill='#1B2740' if y % 4 else '#18233A')
    for _ in range(40):
        x, y = R.randrange(w), R.randrange(110)
        d.point((x, y), fill=R.choice(['#3A4766', '#55618A', '#8A96B8']))
    # tribunas: dos niveles con el público en puntitos de colores
    d.polygon([(0, 150), (w, 150), (w, campo_y), (0, campo_y)], fill='#141A26')
    d.polygon([(0, 128), (w, 128), (w, 150), (0, 150)], fill='#10151F')
    d.rectangle([0, 148, w, 150], fill='#2A3247')
    d.rectangle([0, campo_y - 8, w, campo_y - 6], fill='#2A3247')
    gente = ['#F26A5F', '#E8E8E8', '#3A4766', '#C9A646', '#4F7CC9', '#2F3A52', '#8A96B8', '#5B2C83', '#2E7D32']
    for y in list(range(130, 147, 3)) + list(range(153, campo_y - 9, 3)):
        for x in range(1, w, 2):
            if R.random() < .55:
                d.point((x + (y // 3) % 2, y), fill=R.choice(gente))
    # torres de luz con su reflector y halo
    for x in (22, 78, 192, 248):
        d.rectangle([x, 60, x + 1, 150], fill='#2A3247')
        d.rectangle([x - 9, 50, x + 10, 60], fill='#3A4766')
        for j in range(4):
            for i_ in range(5):
                d.rectangle([x - 8 + i_ * 4, 51 + (j % 2) * 4, x - 6 + i_ * 4, 53 + (j % 2) * 4], fill='#FFF7D6')
    # campo: franjas de pasto en perspectiva y líneas de yarda
    verdes = ['#1E5A2E', '#22642F']
    y, alto, n = campo_y, 6, 0
    while y < h:
        d.rectangle([0, y, w, y + alto], fill=verdes[n % 2])
        d.line([0, y, w, y], fill='#CFE3D2' if n % 2 == 0 else '#9FC4A6')
        y += alto; alto += 3; n += 1
    big = im.resize((w * 4, h * 4), Image.NEAREST)
    # halos de las luces (capa encima, también en bloques de 4 px)
    glow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for x in (22, 78, 192, 248):
        for r, a in ((28, 18), (20, 26), (13, 40)):
            gd.ellipse([x - r, 55 - r * .6, x + r, 55 + r * .6], fill=(255, 240, 200, a))
    big.paste(Image.alpha_composite(big.convert('RGBA'), glow.resize((w * 4, h * 4), Image.NEAREST)).convert('RGB'))
    return big


def oscurecer(im, y0, y1, a0, a1, color=(14, 21, 17)):
    """Degradado a fondo oscuro (para que el texto se lea encima del estadio)."""
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(y0, y1, 4):
        t = (y - y0) / max(1, y1 - y0)
        od.rectangle([0, y, W, y + 4], fill=color + (int(a0 + (a1 - a0) * t),))
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


EQ = sorted(L.SHORT, key=lambda k: L.SHORT[k])     # orden alfabético: nadie va adelante por gusto


# ---------------------------------------------------------------- portadas
def portada_a(out):
    """A — Videojuego: estadio nocturno, 2027 gigante, los 10 jugadores grandes en dos líneas escalonadas (profundidad)."""
    im = estadio()
    im = oscurecer(im, 0, 420, 150, 40)
    im = oscurecer(im, 980, H, 0, 255)
    d = ImageDraw.Draw(im)
    logo(im)
    txt(d, (W - M, 62), 'TEMPORADA 2027', 28, 900, 100, fill=RED, anchor='ra')
    txt(d, (W // 2, 150), 'CALENDARIO', 54, 900, 100, fill=O.INK, anchor='ma')
    s = fit(d, '2027', 330, 900, 75, W - 2 * M)
    # sombra dura (pixel) + número
    txt(d, (W // 2 + 10, 196 + 10), '2027', s, 900, 75, fill=RED_D, anchor='ma')
    txt(d, (W // 2, 196), '2027', s, 900, 75, fill='#FFFFFF', anchor='ma')
    sub = 'LFA  ·  10 EQUIPOS  ·  10 SEMANAS  ·  27 FEB – 9 MAY'
    tw = d.textlength(sub, font=F(30, 800, 100))
    d.rectangle([W // 2 - tw / 2 - 24, 532, W // 2 + tw / 2 + 24, 584], fill='#0E1511')
    txt(d, (W // 2, 542), sub, 30, 800, 100, fill=O.INK, anchor='ma')
    # línea de atrás (más chica, x6) y de adelante (x7), alternando el orden alfabético para que todos se vean
    atras, adelante = EQ[1::2], EQ[0::2]
    for fila, ks, f, y, dx in ((0, atras, 6, 640, 0), (1, adelante, 7, 760, 0)):
        n = len(ks)
        paso = (W - 2 * 30) / n
        for i, k in enumerate(ks):
            j = jugador(k, f, i + fila)
            cx = 30 + paso * i + paso / 2 + (paso / 2 if fila == 0 else 0) - (paso / 4 if fila == 0 else 0)
            im.paste(j, (int(cx - j.width / 2), y), j)
    im = oscurecer(im, 1030, 1140, 0, 230)
    d = ImageDraw.Draw(im)
    paso = (W - 2 * M) / 10          # los 10 escudos en una franja, en orden alfabético
    for i, k in enumerate(EQ):
        e = esc(k, 64)
        im.paste(e, (int(M + paso * i + (paso - 64) / 2), 1052), e)
    cta(d, W // 2, 1160, size=30)
    pie(im, d, '', linea=False)
    im.save(os.path.join(out, 'A-portada-videojuego.png'))


def campo_lineas(d, y0, y1, color='#17221C'):
    """Textura sutil: líneas de yarda y marcas hash del campo."""
    for i, y in enumerate(range(y0, y1, 64)):
        d.line([0, y, W, y], fill=color, width=2)
        for x in range(M, W - M, 36):
            d.line([x, y + 30, x, y + 34], fill=color, width=2)


def portada_b(out):
    """B — Editorial: los escudos son protagonistas (grandes, en retícula), jerarquía tipográfica fuerte, banda roja."""
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    campo_lineas(d, 150, 1220)
    logo(im)
    txt(d, (W - M, 62), 'LFA · 2027', 28, 900, 100, fill=RED, anchor='ra')
    d.rectangle([0, 160, 22, 470], fill=RED)
    txt(d, (M, 170), 'CALENDARIO', 92, 900, 75, fill=O.INK)
    s = fit(d, 'TEMPORADA 2027', 140, 900, 75, W - 2 * M)
    txt(d, (M, 262), 'TEMPORADA', 92, 900, 75, fill=O.INK)
    txt(d, (M, 352), '2027', 128, 900, 75, fill=RED)
    txt(d, (W - M, 380), '10 SEMANAS', 34, 900, 100, fill=O.INK, anchor='ra')
    txt(d, (W - M, 424), '27 FEB – 9 MAY', 30, 700, 100, fill=O.GRAY, anchor='ra')
    # 10 escudos grandes (128 = x2 de su retícula), 5 x 2, con nombre
    y0, cw = 530, (W - 2 * M) // 5
    for i, k in enumerate(EQ):
        r, c = divmod(i, 5)
        cx, y = M + c * cw + cw // 2, y0 + r * 270
        d.rounded_rectangle([cx - cw // 2 + 8, y - 8, cx + cw // 2 - 8, y + 220], radius=10, fill=CARD, outline=CARD_LINE, width=2)
        e = esc(k, 128)
        im.paste(e, (cx - 64, y + 14), e)
        n = L.SHORT[k].upper()
        txt(d, (cx, y + 164), n, fit(d, n, 28, 900, 75, cw - 30), 900, 75, fill=O.INK, anchor='ma')
    cta(d, W // 2, 1100, size=30)
    pie(im, d, 'calendario 2027 de la LFA')
    im.save(os.path.join(out, 'B-portada-editorial.png'))


def portada_c(out):
    """C — Campaña: mínima y de alto impacto. Una sola idea: vuelve la LFA el 27 de febrero."""
    im = Image.new('RGB', (W, H), '#0A0F0C')
    d = ImageDraw.Draw(im)
    logo(im)
    t2 = 'EL EMPARRILLADO.'
    s2 = fit(d, t2, 120, 900, 75, W - 2 * M)
    txt(d, (M, 250), 'REGRESA', s2, 900, 75, fill=O.INK)
    txt(d, (M, 250 + int(s2 * 1.0)), t2, s2, 900, 75, fill=O.INK)
    d.rectangle([M, 530, M + 140, 542], fill=RED)
    txt(d, (M, 580), 'KICKOFF', 40, 900, 100, fill=O.GRAY)
    s = fit(d, '27.02.27', 250, 900, 75, W - 2 * M)
    txt(d, (M - 6, 620), '27.02.27', s, 900, 75, fill=RED)
    txt(d, (M, 900), 'CALENDARIO LFA 2027  ·  10 SEMANAS  ·  10 EQUIPOS', 30, 800, 100, fill=O.GRAY)
    # los 10 escudos en una sola línea (64 = su retícula 1:1)
    paso = (W - 2 * M) / 10
    for i, k in enumerate(EQ):
        e = esc(k, 64)
        im.paste(e, (int(M + paso * i + (paso - 64) / 2), 975), e)
    cta(d, W // 2, 1110, size=30, chip=False)
    pie(im, d, '')
    im.save(os.path.join(out, 'C-portada-campana.png'))


# ---------------------------------------------------------------- semanas (Semana 1 con datos reales)
def cabeza(im, d, n, total, fechas):
    logo(im)
    txt(d, (W - M, 62), 'CALENDARIO LFA 2027', 28, 900, 100, fill=RED, anchor='ra')
    d.line([M, 140, W - M, 140], fill='#26302A', width=2)
    txt(d, (M, 164), f'SEMANA {n}', 84, 900, 75)
    txt(d, (M, 262), CP.rango(fechas).upper(), 30, 800, 100, fill=O.GRAY)
    # progreso: número y puntitos
    txt(d, (W - M, 184), f'{n} / {total}', 34, 900, 100, fill=RED, anchor='ra')
    for i in range(total):
        x = W - M - (total - i) * 22 + 8
        d.rectangle([x, 240, x + 12, 252], fill=RED if i + 1 == n else '#34443B')


def hora_txt(h):
    return f'{h} H' if h else 'HORA POR CONFIRMAR'


def dia_txt(f):
    import re
    return re.sub(r'^(\w+)', lambda m: CP.DIA.get(m.group(1), m.group(1)), f).upper()


def semana_1(out, n, total, J):
    """1 — Tarjetas grandes: escudos de 112 (+55 %), nombres de 40, barra lateral roja y franja inferior con día · hora · estadio."""
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    cabeza(im, d, n, total, [j[0] for j in J])
    y0, rh = 320, 170
    for i, (f, h, v, l, est) in enumerate(J):
        y = y0 + i * rh
        d.rounded_rectangle([M, y, W - M, y + rh - 14], radius=12, fill=CARD, outline=CARD_LINE, width=2)
        d.rectangle([M, y + 10, M + 6, y + rh - 24], fill=RED)
        cy = y + 58
        for k, x, side in ((v, M + 24, 'l'), (l, W - M - 24 - 96, 'r')):
            e = esc(k, 96)
            im.paste(e, (x, cy - 48), e)
        txt(d, (M + 136, cy - 34), L.SHORT[v].upper(), fit(d, L.SHORT[v].upper(), 40, 900, 75, 300), 900, 75)
        txt(d, (M + 136, cy + 14), 'VISITA', 20, 900, 100, fill=O.MUTED)
        txt(d, (W - M - 136, cy - 34), L.SHORT[l].upper(), fit(d, L.SHORT[l].upper(), 40, 900, 75, 300), 900, 75, anchor='ra')
        txt(d, (W - M - 136, cy + 14), 'LOCAL', 20, 900, 100, fill=RED, anchor='ra')
        txt(d, (W // 2, cy - 22), 'VS', 34, 900, 100, fill='#5E7066', anchor='ma')
        d.rectangle([M + 2, y + rh - 58, W - M - 2, y + rh - 16], fill='#1F2C25')
        info = f'{dia_txt(f)}   ·   {hora_txt(h)}   ·   {est.upper()}'
        txt(d, (W // 2, y + rh - 50), info, fit(d, info, 24, 800, 100, W - 2 * M - 40), 800, 100, fill=O.INK, anchor='ma')
    pie(im, d, 'calendario 2027 de la LFA')
    im.save(os.path.join(out, 'S1-semana-tarjetas.png'))


def semana_2(out, n, total, J):
    """2 — Columna de horario: a la izquierda el día y la hora en grande; a la derecha el duelo con escudos de 96 y el estadio."""
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    cabeza(im, d, n, total, [j[0] for j in J])
    y0, rh = 320, 170
    xc = M + 210
    for i, (f, h, v, l, est) in enumerate(J):
        y = y0 + i * rh
        d.rounded_rectangle([M, y, W - M, y + rh - 14], radius=12, fill=CARD, outline=CARD_LINE, width=2)
        d.rounded_rectangle([M, y, xc, y + rh - 14], radius=12, fill=RED_D)
        d.rectangle([xc - 12, y, xc, y + rh - 14], fill=RED_D)
        dd = dia_txt(f).split()
        txt(d, ((M + xc) // 2, y + 22), ' '.join(dd[:1]), 28, 900, 100, fill='#FFE3E0', anchor='ma')
        txt(d, ((M + xc) // 2, y + 52), ' '.join(dd[1:]), 34, 900, 100, fill='#FFFFFF', anchor='ma')
        txt(d, ((M + xc) // 2, y + 96), h or 'POR CONF.', 38 if h else 24, 900, 75, fill='#FFFFFF', anchor='ma')
        cx0 = xc + 24
        e = esc(v, 96); im.paste(e, (cx0, y + 14), e)
        e = esc(l, 96); im.paste(e, (W - M - 24 - 96, y + 14), e)
        txt(d, (cx0 + 110, y + 26), L.SHORT[v].upper(), fit(d, L.SHORT[v].upper(), 34, 900, 75, 220), 900, 75)
        txt(d, (cx0 + 110, y + 66), 'VISITA', 18, 900, 100, fill=O.MUTED)
        txt(d, (W - M - 134, y + 26), L.SHORT[l].upper(), fit(d, L.SHORT[l].upper(), 34, 900, 75, 220), 900, 75, anchor='ra')
        txt(d, (W - M - 134, y + 66), 'LOCAL', 18, 900, 100, fill=RED, anchor='ra')
        txt(d, ((cx0 + W - M) // 2, y + 112), est.upper(), fit(d, est.upper(), 24, 800, 100, W - M - cx0 - 30), 800, 100, fill=O.GRAY, anchor='ma')
    pie(im, d, 'calendario 2027 de la LFA')
    im.save(os.path.join(out, 'S2-semana-horario.png'))


def semana_3(out, n, total, J):
    """3 — Agrupado por día: un encabezado por día y cada duelo centrado (escudo · VS · escudo, de 96), con hora y estadio debajo."""
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    cabeza(im, d, n, total, [j[0] for j in J])
    dias = []
    for j in J:
        if not dias or dias[-1][0] != j[0]:
            dias.append((j[0], []))
        dias[-1][1].append(j)
    y = 316
    rh = (1150 - y - 54 * len(dias)) // len(J)
    for f, js in dias:
        d.rectangle([M, y + 6, M + 10, y + 40], fill=RED)
        txt(d, (M + 24, y + 6), dia_txt(f).replace('SÁB', 'SÁBADO').replace('DOM', 'DOMINGO').replace('VIE', 'VIERNES'), 32, 900, 100)
        y += 54
        for (f_, h, v, l, est) in js:
            d.rounded_rectangle([M, y, W - M, y + rh - 12], radius=12, fill=CARD, outline=CARD_LINE, width=2)
            cy = y + (rh - 12) // 2
            e = esc(v, 96 if rh >= 175 else 64); s_ = e.width
            im.paste(e, (W // 2 - 70 - s_, cy - s_ // 2 - 18), e)
            e = esc(l, s_); im.paste(e, (W // 2 + 70, cy - s_ // 2 - 18), e)
            txt(d, (W // 2, cy - 36), 'VS', 30, 900, 100, fill='#5E7066', anchor='ma')
            txt(d, (W // 2 - 70 - s_ - 18, cy - 44), L.SHORT[v].upper(), fit(d, L.SHORT[v].upper(), 36, 900, 75, 250), 900, 75, anchor='ra')
            txt(d, (W // 2 - 70 - s_ - 18, cy - 2), 'VISITA', 18, 900, 100, fill=O.MUTED, anchor='ra')
            txt(d, (W // 2 + 70 + s_ + 18, cy - 44), L.SHORT[l].upper(), fit(d, L.SHORT[l].upper(), 36, 900, 75, 250), 900, 75)
            txt(d, (W // 2 + 70 + s_ + 18, cy - 2), 'LOCAL', 18, 900, 100, fill=RED)
            info = f'{hora_txt(h)}  ·  {est.upper()}'
            txt(d, (W // 2, cy + s_ // 2 - 6), info, fit(d, info, 24, 800, 100, W - 2 * M - 40), 800, 100, fill=O.GRAY, anchor='ma')
            y += rh
    pie(im, d, 'calendario 2027 de la LFA')
    im.save(os.path.join(out, 'S3-semana-por-dia.png'))



# ---------------------------------------------------------------- v2: refinamiento de la portada A y la semana A (aprobadas)
def sombra(im, cx, y, w):
    """Sombra de contacto en el pasto, en bloques de 4 px (pixel art)."""
    ov = Image.new('RGBA', (W // 4, H // 4), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for r, a in ((1.0, 70), (.7, 90)):
        ww = w / 4 * r
        od.ellipse([cx / 4 - ww / 2, y / 4 - 3 * r, cx / 4 + ww / 2, y / 4 + 3 * r], fill=(6, 14, 8, a))
    return Image.alpha_composite(im.convert('RGBA'), ov.resize((W, H), Image.NEAREST)).convert('RGB')


def logo_grande(im, cx, y, f=6):
    """Logo apilado de LFA (pixel art 83x36) a x f: las siglas son el protagonista."""
    lg = Image.open(os.path.join(O.SITE, 'img', 'marca', 'lfa', 'apilado-movil.png')).convert('RGBA')
    lg = lg.resize((lg.width * f, lg.height * f), Image.NEAREST)
    im.paste(lg, (cx - lg.width // 2, y), lg)
    return y + lg.height


def cta_editorial(d, y, s='DESLIZA PARA VER EL CALENDARIO'):
    """Llamada a la acción limpia: texto en mayúsculas espaciadas, filetes a los lados y una flecha de pixel."""
    f = F(28, 800, 100)
    tw = d.textlength(s, font=f)
    x0 = W // 2 - (tw + 40) / 2
    d.text((x0, y), s, font=f, fill='#FFFFFF')
    ax = x0 + tw + 18
    for i, (dx, dy) in enumerate(((0, 0), (4, 4), (8, 8), (12, 12), (8, 16), (4, 20), (0, 24))):
        d.rectangle([ax + dx, y + 2 + dy, ax + dx + 4, y + 6 + dy], fill=RED)
    d.line([M, y + 15, x0 - 28, y + 15], fill='#3A4A41', width=2)
    d.line([ax + 40, y + 15, W - M, y + 15], fill='#3A4A41', width=2)


def portada_a2(out):
    im = estadio(campo_y=230).crop((0, 0, W, H))
    im = oscurecer(im, 0, 560, 170, 70)
    d = ImageDraw.Draw(im)
    # LFA protagonista (logo apilado x6), luego CALENDARIO y el 2027 un poco más chico que en el boceto
    y = logo_grande(im, W // 2, 70, 6)
    txt(d, (W // 2, y + 26), 'CALENDARIO', 50, 900, 100, fill='#FFFFFF', anchor='ma')
    s = 236
    txt(d, (W // 2 + 8, y + 84 + 8), '2027', s, 900, 75, fill=RED_D, anchor='ma')
    txt(d, (W // 2, y + 84), '2027', s, 900, 75, fill='#FFFFFF', anchor='ma')
    sub = '10 EQUIPOS  ·  10 SEMANAS  ·  27 FEB – 9 MAY'
    tw = d.textlength(sub, font=F(28, 800, 100))
    yb = y + 84 + 250
    d.rectangle([W // 2 - tw / 2 - 22, yb - 10, W // 2 + tw / 2 + 22, yb + 40], fill='#0E1511')
    txt(d, (W // 2, yb), sub, 28, 800, 100, fill=O.INK, anchor='ma')
    # 10 jugadores del mismo tamaño (x5 = 200 px), en dos líneas escalonadas; nadie se sale del cuadro.
    # Orden alfabético alternado: los de atrás quedan en los huecos de los de adelante, todos con la cara y el número a la vista.
    f, paso = 5, 190
    atras, adelante = EQ[1::2], EQ[0::2]
    y_at, y_ad = 760, 880
    x_ad0 = W // 2 - paso * 2          # centros de adelante: -2..2 pasos; los de atrás, en medio (-1.5..2.5 → recorrido a -2.5..1.5)
    pos = []
    for i, k in enumerate(atras):        # atrás: en el hueco entre dos de adelante
        pos.append((k, W // 2 + (i - 2) * paso + paso / 4, y_at, i))
    for i, k in enumerate(adelante):
        pos.append((k, W // 2 + (i - 2) * paso - paso / 4, y_ad, i + 1))
    for n_, (k, cx, yy, i) in enumerate(pos):
        if n_ == len(atras):             # la línea de atrás se funde con el pasto antes de dibujar la de adelante
            im = oscurecer(im, y_at + 120, y_at + 200, 0, 200, color=(20, 52, 28))
        j = jugador(k, f, i)
        im.paste(j, (int(cx - j.width / 2), yy), j)
        assert 0 <= cx - j.width / 2 and cx + j.width / 2 <= W, k
    # integración con el campo: el pasto sube y se funde con la cintura de la línea de adelante
    im = oscurecer(im, 1000, 1110, 0, 235)
    im = oscurecer(im, 1110, H, 235, 255)
    d = ImageDraw.Draw(im)
    cta_editorial(d, 1140)
    pie(im, d, '', linea=False)
    im.save(os.path.join(out, 'A2-portada.png'))


def semana_a2(out, n, total, J):
    """Semana A refinada: escudos de 96 (su tamaño actual), todo alineado al eje de cada tarjeta y franja de datos con más contraste."""
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    cabeza(im, d, n, total, [j[0] for j in J])
    y0 = 316
    rh = min(172, (1160 - y0) // len(J))
    E = 96
    SZ = min(fit(d, L.SHORT[k].upper(), 42, 900, 75, 250) for j in J for k in (j[2], j[3]))   # mismo tamaño de nombre en toda la semana
    for i, (f, h, v, l, est) in enumerate(J):
        y = y0 + i * rh
        top, bot = y, y + rh - 14
        d.rounded_rectangle([M, top, W - M, bot], radius=12, fill='#1A2620', outline='#33463C', width=2)
        d.rectangle([M, top + 12, M + 6, bot - 12], fill=RED)
        band = 44
        eje = top + (bot - band - top) // 2            # eje horizontal de la fila del duelo
        # escudos centrados en el eje
        e = esc(v, E); im.paste(e, (M + 26, eje - E // 2), e)
        e = esc(l, E); im.paste(e, (W - M - 26 - E, eje - E // 2), e)
        # nombre + VISITA/LOCAL como un bloque centrado en el eje
        nv, nl = L.SHORT[v].upper(), L.SHORT[l].upper()
        sz = SZ
        yn = eje - (sz + 6 + 20) // 2
        txt(d, (M + 26 + E + 22, yn), nv, sz, 900, 75)
        txt(d, (M + 26 + E + 22, yn + sz + 6), 'VISITA', 20, 900, 100, fill='#A9BBB0')
        txt(d, (W - M - 26 - E - 22, yn), nl, sz, 900, 75, anchor='ra')
        txt(d, (W - M - 26 - E - 22, yn + sz + 6), 'LOCAL', 20, 900, 100, fill=RED, anchor='ra')
        txt(d, (W // 2, eje), 'VS', 30, 900, 100, fill='#6F8579', anchor='mm')
        # franja de datos: día y hora en blanco, estadio en gris claro, separadores rojos
        d.rounded_rectangle([M + 2, bot - band, W - M - 2, bot - 2], radius=10, fill='#0D1411')
        d.rectangle([M + 2, bot - band, W - M - 2, bot - band + 10], fill='#0D1411')
        partes = [(dia_txt(f), '#FFFFFF'), (hora_txt(h), '#FFFFFF'), (est.upper(), '#C9D3CD')]
        fs = 24
        while True:
            fnt = F(fs, 800, 100)
            ws = [d.textlength(p_, font=fnt) for p_, _ in partes]
            tot = sum(ws) + 2 * 40
            if tot <= W - 2 * M - 40 or fs <= 16:
                break
            fs -= 1
        x = W // 2 - tot / 2
        yc = bot - band // 2 - 1
        for j_, ((p_, c_), w_) in enumerate(zip(partes, ws)):
            d.text((x, yc), p_, font=fnt, fill=c_, anchor='lm')
            x += w_
            if j_ < 2:
                d.rectangle([x + 17, yc - 3, x + 23, yc + 3], fill=RED)
                x += 40
    pie(im, d, 'calendario 2027 de la LFA')
    im.save(os.path.join(out, 'A2-semana-1.png'))


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    V = json.load(open(os.environ['LFA_JUEGOS_JSON']))['values']
    sem = {}
    for r in V[1:]:
        if r and r[0].isdigit():
            sem.setdefault(int(r[0]), []).append((r[1], r[2], r[3], r[6], r[8] if len(r) > 8 else ''))
    if '--v2' in sys.argv:
        portada_a2(out); semana_a2(out, 1, max(sem), sem[1])
    else:
        portada_a(out); portada_b(out); portada_c(out)
        for fn in (semana_1, semana_2, semana_3):
            fn(out, 1, max(sem), sem[1])
    print('\n'.join(sorted(os.listdir(out))))

