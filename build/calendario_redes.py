#!/usr/bin/env python3
"""Plantilla maestra de los carruseles de calendario (aprobada dic 2026): portada «videojuego» + una foto por semana.

Portada: estadio nocturno en pixel art, logo apilado de la liga, CALENDARIO + año, datos de la temporada,
los muñequitos de cada equipo (avatar2, medio cuerpo, sin tocar poses ni proporciones) en dos líneas escalonadas,
y la llamada «Desliza para ver el calendario».
Semana: tarjeta por partido (escudos, nombres, VISITA/LOCAL, VS) y franja con día · hora · estadio; barra de progreso.

Cada liga es un diccionario (LIGAS): color, logo, equipos (nombre, escudo, uniforme) y los partidos por semana.
Para una competencia nueva basta con agregar su entrada. Todo sale en 1080 x 1350 (4:5), sin suavizar el pixel art.

Uso:  LFA_JUEGOS_JSON=<hoja LFA, pestaña Juegos, en JSON> python3 build/calendario_redes.py lfa <carpeta>
      python3 build/calendario_redes.py int <carpeta>
"""
import os, sys, json, re, zlib
from PIL import Image, ImageDraw
import ogcards as O
import avatar as AV
import avatar2 as A2
import calendario_bocetos as B
import calendario_posts as CP

W, H, M = 1080, 1350, 72
F = O.font
txt, fit = B.txt, B.fit
HANDLE, WEB = B.HANDLE, B.WEB
POSES = CP.POSES


# ---------------------------------------------------------------- recursos
def esc(path, size):
    """Escudo nítido: pixel art de 64 px guardado a 192 (x3) → se baja a su retícula y se sube a múltiplo entero."""
    im = Image.open(os.path.join(O.SITE, path.lstrip('/'))).convert('RGBA')
    if size % 64 == 0 and im.size == (192, 192):
        return im.resize((64, 64), Image.NEAREST).resize((size, size), Image.NEAREST)
    return im.resize((size, size), Image.NEAREST)


def jugador(k, u, px, i=0):
    """Muñequito del perfil (40 x 40) llevado a px de alto con vecino más cercano (sin suavizar)."""
    skin = AV.SKIN[zlib.crc32(k.encode()) % len(AV.SKIN)]
    im = A2.png(POSES[i % len(POSES)], u, '27', skin)
    return im.resize((px, px), Image.NEAREST)


def estadio(gradas=.55):
    """El estadio de la propuesta A con las gradas atenuadas (gradas = opacidad del público, 1 = como en el boceto)."""
    im = B.estadio(campo_y=230).crop((0, 0, W, H))
    if gradas < 1:
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rectangle([0, 128 * 4, W, 230 * 4 - 32], fill=(16, 21, 32, int(255 * (1 - gradas))))   # tribunas
        im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    return im


def pie(im, d, acc, fuente, linea=True):
    if fuente:
        txt(d, (M, 1180), 'Fuente: ' + fuente, 24, 600, 100, fill=O.MUTED)
    if linea:
        d.line([M, 1232, W - M, 1232], fill='#26302A', width=2)
    txt(d, (M, 1256), HANDLE, 26, 800, 100, fill=O.GRAY)
    txt(d, (W - M, 1256), WEB, 26, 700, 100, fill=O.MUTED, anchor='ra')
    d.rectangle([0, H - 16, W, H], fill=acc)


def cta(d, acc, y, s='DESLIZA PARA VER EL CALENDARIO'):
    f = F(28, 800, 100)
    tw = d.textlength(s, font=f)
    x0 = W // 2 - (tw + 40) / 2
    d.text((x0, y), s, font=f, fill='#FFFFFF')
    ax = x0 + tw + 18
    for dx, dy in ((0, 0), (4, 4), (8, 8), (12, 12), (8, 16), (4, 20), (0, 24)):
        d.rectangle([ax + dx, y + 2 + dy, ax + dx + 4, y + 6 + dy], fill=acc)
    d.line([M, y + 15, x0 - 28, y + 15], fill='#3A4A41', width=2)
    d.line([ax + 40, y + 15, W - M, y + 15], fill='#3A4A41', width=2)


# ---------------------------------------------------------------- portada
def portada(L, path):
    acc, acc_d = L['acc'], L['acc_d']
    im = estadio()
    im = B.oscurecer(im, 0, 560, 170, 70)
    d = ImageDraw.Draw(im)
    lg = Image.open(os.path.join(O.SITE, 'img', 'marca', L['marca'], 'apilado-movil.png')).convert('RGBA')
    lg = lg.resize((lg.width * 6, lg.height * 6), Image.NEAREST)
    im.paste(lg, (W // 2 - lg.width // 2, 70), lg)
    y = 70 + lg.height
    txt(d, (W // 2, y + 26), 'CALENDARIO', 50, 900, 100, fill='#FFFFFF', anchor='ma')
    txt(d, (W // 2 + 8, y + 92), str(L['anio']), 236, 900, 75, fill=acc_d, anchor='ma')
    txt(d, (W // 2, y + 84), str(L['anio']), 236, 900, 75, fill='#FFFFFF', anchor='ma')
    sub = L['sub']
    tw = d.textlength(sub, font=F(28, 800, 100))
    yb = y + 334
    d.rectangle([W // 2 - tw / 2 - 22, yb - 10, W // 2 + tw / 2 + 22, yb + 40], fill='#0E1511')
    txt(d, (W // 2, yb), sub, 28, 800, 100, fill=O.INK, anchor='ma')
    # jugadores: dos líneas escalonadas, orden alfabético alternado; los de atrás en el hueco entre dos de adelante
    ks = sorted(L['equipos'], key=lambda k: L['equipos'][k][0])
    atras, adelante = ks[1::2], ks[0::2]
    px, paso = L['px'], L['paso']
    n = len(adelante)
    y_at = yb + 96
    y_ad = y_at + round(px * .6)
    pos = [(k, W // 2 + (i - (n - 1) / 2) * paso + paso / 4, y_at, i) for i, k in enumerate(atras)] + \
          [(k, W // 2 + (i - (n - 1) / 2) * paso - paso / 4, y_ad, i + 1) for i, k in enumerate(adelante)]
    for j_, (k, cx, yy, i) in enumerate(pos):
        if j_ == len(atras):
            im = B.oscurecer(im, y_at + round(px * .6), y_at + px, 0, 200, color=(20, 52, 28))
        sp = jugador(k, L['equipos'][k][2], px, i)
        bb = sp.getbbox()
        assert cx - sp.width / 2 + bb[0] >= 8 and cx - sp.width / 2 + bb[2] <= W - 8, f'{k} se sale del cuadro'
        im.paste(sp, (round(cx - sp.width / 2), yy), sp)
    fin = y_ad + px
    im = B.oscurecer(im, fin - 90, fin + 20, 0, 235)
    im = B.oscurecer(im, fin + 20, H, 235, 255)
    d = ImageDraw.Draw(im)
    cta(d, acc, max(fin + 48, 1120))
    pie(im, d, acc, '', linea=False)
    im.save(path)


# ---------------------------------------------------------------- semana
def dia_txt(f):
    return re.sub(r'^(\w+)', lambda m: CP.DIA.get(m.group(1), m.group(1)), f).upper()


def semana(L, path, n, total, J):
    acc = L['acc']
    EQ = L['equipos']
    im = Image.new('RGB', (W, H), O.BG)
    d = ImageDraw.Draw(im)
    lg = Image.open(os.path.join(O.SITE, 'img', 'marca', L['marca'], 'horizontal-2x.png')).convert('RGBA')
    lg = lg.resize((round(lg.width * 48 / lg.height), 48), Image.LANCZOS)
    im.paste(lg, (M, 52), lg)
    txt(d, (W - M, 62), f'CALENDARIO {L["corto"]} {L["anio"]}', 28, 900, 100, fill=acc, anchor='ra')
    d.line([M, 140, W - M, 140], fill='#26302A', width=2)
    txt(d, (M, 164), f'SEMANA {n}', 84, 900, 75)
    txt(d, (M, 262), CP.rango([j[0] for j in J]).upper(), 30, 800, 100, fill=O.GRAY)
    txt(d, (W - M, 184), f'{n} / {total}', 34, 900, 100, fill=acc, anchor='ra')
    for i in range(total):
        x = W - M - (total - i) * 22 + 8
        d.rectangle([x, 240, x + 12, 252], fill=acc if i + 1 == n else '#34443B')
    y0 = 316
    rh = min(172, (1162 - y0) // len(J))
    band = 48
    E = 96 if rh - 14 - band >= 104 else 64          # 96 = tamaño de la plantilla; con 6 partidos baja a 64 (retícula exacta)
    SZ = min(fit(d, EQ[k][0].upper(), 42 if E == 96 else 36, 900, 75, 250) for j in J for k in (j[2], j[3]))
    for i, (f, h, v, l, est) in enumerate(J):
        y = y0 + i * rh
        top, bot = y, y + rh - 14
        d.rounded_rectangle([M, top, W - M, bot], radius=12, fill='#1A2620', outline='#33463C', width=2)
        d.rectangle([M, top + 12, M + 6, bot - 12], fill=acc)
        eje = top + (bot - band - top) // 2
        e = esc(EQ[v][1], E); im.paste(e, (M + 26, eje - E // 2), e)
        e = esc(EQ[l][1], E); im.paste(e, (W - M - 26 - E, eje - E // 2), e)
        lab = 20 if E == 96 else 18
        yn = eje - (SZ + 6 + lab) // 2
        txt(d, (M + 26 + E + 22, yn), EQ[v][0].upper(), SZ, 900, 75)
        txt(d, (M + 26 + E + 22, yn + SZ + 6), 'VISITA', lab, 900, 100, fill='#A9BBB0')
        txt(d, (W - M - 26 - E - 22, yn), EQ[l][0].upper(), SZ, 900, 75, anchor='ra')
        txt(d, (W - M - 26 - E - 22, yn + SZ + 6), 'LOCAL', lab, 900, 100, fill=acc, anchor='ra')
        txt(d, (W // 2, eje), 'VS', 32, 900, 100, fill='#B9C8BF', anchor='mm')        # más contraste que el boceto
        d.rounded_rectangle([M + 2, bot - band, W - M - 2, bot - 2], radius=10, fill='#0B110E')
        d.rectangle([M + 2, bot - band, W - M - 2, bot - band + 10], fill='#0B110E')
        partes = [(dia_txt(f), '#FFFFFF'), (f'{h} H' if h else 'HORA POR CONFIRMAR', '#FFFFFF'), (est.upper(), '#D5DED8')]
        fs = 28                                      # 28 px a 1080 = ~10 pt en un celular de 390 px de ancho
        while True:
            fnt = F(fs, 800, 100)
            ws = [d.textlength(p_, font=fnt) for p_, _ in partes]
            tot = sum(ws) + 2 * 40
            if tot <= W - 2 * M - 40 or fs <= 18:
                break
            fs -= 1
        x = W // 2 - tot / 2
        yc = bot - band // 2 - 1
        for j_, ((p_, c_), w_) in enumerate(zip(partes, ws)):
            d.text((x, yc), p_, font=fnt, fill=c_, anchor='lm')
            x += w_
            if j_ < 2:
                d.rectangle([x + 17, yc - 3, x + 23, yc + 3], fill=acc)
                x += 40
        L.setdefault('_fs', []).append((n, fs))
    pie(im, d, acc, L['fuente'])
    im.save(path)


# ---------------------------------------------------------------- ligas
def liga_lfa():
    import lfa as LF
    V = json.load(open(os.environ['LFA_JUEGOS_JSON']))['values']
    sem = {}
    for r in V[1:]:
        if r and r[0].isdigit():
            sem.setdefault(int(r[0]), []).append((r[1], r[2], r[3], r[6], r[8] if len(r) > 8 else ''))
    eq = {k: (LF.SHORT[k], f'/img/lfa/{k}.png', AV.uniform('LFA', k)) for k in LF.SHORT}
    return dict(clave='lfa', corto='LFA', anio=2027, acc='#F26A5F', acc_d='#C2342B', marca='lfa', equipos=eq, semanas=sem,
                px=220, paso=186, sub='10 EQUIPOS  ·  10 SEMANAS  ·  27 FEB – 9 MAY', fuente='calendario 2027 de la LFA')


def liga_int():
    import intermedia as I
    sem = {}
    for ln in open(I.DATA, encoding='utf-8'):
        if ln.startswith('#') or not ln.strip():
            continue
        s, f, h, l, v, est = ln.rstrip('\n').split('|')[:6]
        sem.setdefault(int(s), []).append((f, h, v, l, est))
    def uni(k):
        if k in ('TIG', 'PUM', 'AGU'):
            return AV.uniform('14G', k)
        if k == 'LAM':
            return AV.uniform('14G', 'LAN')
        if k in ('LQR', 'PAC', 'FRA', 'BUH', 'PSA'):
            return AV.uniform('NAC', k)
        return {'CHE': dict(h='#FFFFFF', hd='#0F7A3A', hm='#0F7A3A', j='#0F7A3A', s='#0F7A3A', ss='#FFFFFF', n='#FFFFFF', no=None, deco='stripe', p='#FFFFFF', g='#0F7A3A'),
                'UDG': dict(h='#151515', hd='#C9A227', hm='#C9A227', j='#151515', s='#151515', ss='#B3202A', n='#C9A227', no='#B3202A', deco='stripe', p='#C9A227', g='#151515'),
                'LAG': dict(h='#3B1E6E', hd='#F2C200', hm='#F2C200', j='#3B1E6E', s='#3B1E6E', ss='#F2C200', n='#F2C200', no=None, deco='stripe', p='#F2C200', g='#3B1E6E')}[k]
    eq = {k: (t[1], t[4], uni(k)) for k, t in I.TEAMS.items()}
    return dict(clave='int', corto='INTERMEDIA', anio=2027, acc='#6FA0F2', acc_d='#2F5FB8', marca='intermedia', equipos=eq, semanas=sem,
                px=180, paso=158, sub='12 EQUIPOS  ·  6 SEMANAS  ·  5 MAR – 17 ABR', fuente=f'calendario de {I.FUENTE[0]}')


def verificar(L):
    """Antes de exportar: cada semana con todos los equipos una sola vez, claves conocidas y datos completos."""
    eq, err = set(L['equipos']), []
    for n, J in sorted(L['semanas'].items()):
        vistos = [k for j in J for k in (j[2], j[3])]
        if set(vistos) - eq:
            err.append(f'semana {n}: equipo desconocido {set(vistos) - eq}')
        if len(vistos) != len(set(vistos)):
            err.append(f'semana {n}: equipo repetido')
        if len(vistos) != len(eq):
            err.append(f'semana {n}: {len(vistos)} de {len(eq)} equipos')
        for j in J:
            if not j[0] or not j[4]:
                err.append(f'semana {n}: falta fecha o estadio en {j}')
    return err


if __name__ == '__main__':
    q, out = sys.argv[1], sys.argv[2]
    L = liga_lfa() if q == 'lfa' else liga_int()
    err = verificar(L)
    if err:
        sys.exit('No se exporta:\n' + '\n'.join(err))
    os.makedirs(out, exist_ok=True)
    total = max(L['semanas'])
    portada(L, os.path.join(out, '00-portada.png'))
    for n in sorted(L['semanas']):
        semana(L, os.path.join(out, f'{n:02d}-semana-{n}.png'), n, total, L['semanas'][n])
    print(f'{len(L["semanas"]) + 1} imágenes en {out}; letra de la franja por semana: {L["_fs"]}')
