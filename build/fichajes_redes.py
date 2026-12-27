#!/usr/bin/env python3
"""Post diario de fichajes (dic 2026): los movimientos de un día de la pestaña Movimientos, con la retícula de redes2.

Feed 1080 x 1350 (Facebook) y 1080 x 1246 (Instagram, sin encabezado), y una historia 1080 x 1920.
Cada fila: muñequito del perfil (o escudo del equipo), nombre, posición · procedencia, y a la derecha el escudo del
equipo nuevo con el tipo de movimiento. Hasta 5 por imagen; si hay más, salen varias (1/2, 2/2).

Uso:  python3 build/fichajes_redes.py <movimientos.json> <AAAA-MM-DD> <carpeta>
"""
import os, re, sys, json, html
from PIL import Image, ImageDraw
import ogcards as O
import redes2 as R
import zlib
import avatar as AV
import avatar2 as A2

SITE = O.SITE
TIPO = {'firma': ('FIRMA', '#3DBE73'), 'renovación': ('RENOVACIÓN', '#6FA0F2'), 'renovacion': ('RENOVACIÓN', '#6FA0F2'),
        'trade': ('TRADE', '#E8B21E'), 'baja': ('BAJA', '#E0413A')}
MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
POR_IMG = 5


def fecha_larga(f):
    y, m, d = map(int, f.split('-'))
    return f'{d} de {MES[m - 1]} de {y}'


def avatares():
    """{nombre: ruta del muñequito} tomando el enlace de cada jugador en /lfa/movimientos/ y el avatar de su perfil."""
    out = {}
    t = open(os.path.join(SITE, 'lfa', 'movimientos', 'index.html'), encoding='utf-8').read()
    for href, nm in re.findall(r'<a href="(/jugadores/[^"]+/)"[^>]*>([^<]+)</a>', t):
        fp = os.path.join(SITE, href.strip('/'), 'index.html')
        if os.path.exists(fp):
            m = re.search(r'src="(/img/av/[^"]+\.png)"', open(fp, encoding='utf-8').read())
            if m:
                out[html.unescape(nm).strip()] = m.group(1)
    return out


def leer(path, fecha):
    V = json.load(open(path))['values']
    h = [x.strip().lower() for x in V[0]]
    rows = [dict(zip(h, r + [''] * (len(h) - len(r)))) for r in V[1:]]
    return [r for r in rows if r.get('fecha') == fecha]


def team_img(k):
    k = (k or '').upper()
    p = f'/img/lfa/{k}.png'
    return p if os.path.exists(os.path.join(SITE, p.lstrip('/'))) else None


def pose(pos):
    pos = pos.upper()
    return 'qb' if pos == 'QB' else 'rb' if pos in ('RB', 'WR', 'TE', 'FB', 'KR') else 'line' if pos in ('OL', 'OT', 'IOL', 'OG', 'C') else 'def'


def fila(p, y, m, av, rh, big=False):
    """Una fila de movimiento en el lienzo p (Post) a la altura y."""
    M = R.M
    W = p.im.width
    sz = 140 if big else 120
    p.d.rectangle([M - 12, y, W - M + 12, y + rh - 14], fill='#121A15')
    # muñequito de medio cuerpo (avatar2, sin piernas) con el uniforme del equipo al que llega y su número (00 si no se conoce)
    k_ = (m.get('de') if m.get('tipo', '').strip().lower() == 'baja' else m.get('a') or '').upper()
    try:
        u = AV.uniform('LFA', k_)
        im = A2.png(pose(m.get('posición') or m.get('posicion') or ''), u, ((m.get('número') or m.get('numero') or '').strip() or '00'), AV.SKIN[zlib.crc32(m['jugador'].encode()) % len(AV.SKIN)])
        im = im.resize((sz, sz), Image.NEAREST)
        p.im.paste(im, (M, y + (rh - 14 - sz)), im)
    except Exception:
        if team_img(m.get('a')):
            p.img(team_img(m['a']), (M + 10, y + (rh - 14 - 72) // 2, 72))
    x = M + sz + 22
    tp, col = TIPO.get(m.get('tipo', '').strip().lower(), (m.get('tipo', '').upper(), '#3DBE73'))
    p.text((x, y + (rh - 14) // 2 - 44), m['jugador'].strip(), 40 if big else 34, 800, 75, max_w=W - M - x - 190)
    pos = m.get('posición') or m.get('posicion') or ''
    pr = [x.strip() for x in (m.get('procedencia') or '').split(';') if x.strip()]
    pr = pr[-1] if pr else ''   # estándar: solo la procedencia más reciente (la trayectoria completa va en el perfil)
    if m.get('tipo', '').strip().lower() == 'baja' and m.get('a') and not team_img(m['a']):
        pr = 'Rumbo a ' + m['a']
    sub = ' · '.join(x_ for x_ in (pos, pr) if x_)
    p.text((x, y + (rh - 14) // 2 + (8 if big else 4)), sub, 26 if big else 24, 600, 100, fill=O.MUTED, max_w=W - M - x - 190)
    # derecha: escudo del equipo (al que llega; en bajas, del que sale) y el tipo de movimiento
    k = m.get('de') if m.get('tipo', '').strip().lower() == 'baja' else m.get('a')
    ti = team_img(k)
    cx = W - M - 70
    if ti:
        p.img(ti, (cx - 32, y + 12, 64))
    p.text((cx, y + rh - 14 - 38), tp, 20, 800, 100, fill=col, anchor='ma')


def feed(rel, ms, fecha, av, parte=''):
    p = R.Post('lfa', rel, 'Movimientos · LFA', 'Fichajes del día', fecha_larga(fecha) + parte, marca='lfa')
    y, rh = 316, min(196, (1190 - 316) // max(len(ms), 1))
    for m in ms:
        fila(p, y, m, av, rh)
        y += rh
    return p.save()


def historia(path, ms, fecha, av, parte=''):
    """Historia 1080 x 1920: mismo contenido, más aire; zona segura arriba y abajo para la interfaz de Instagram."""
    O.W, O.H, O.M = 1080, 1920, R.M
    p = O.Card('lfa', path)
    p.im = Image.new('RGB', (1080, 1920), O.BG); p.d = ImageDraw.Draw(p.im)
    lg = Image.open(os.path.join(SITE, 'img', 'marca', 'lfa', 'horizontal-2x.png')).convert('RGBA')
    lg = lg.resize((round(lg.width * 56 / lg.height), 56), Image.LANCZOS)
    p.im.paste(lg, (1080 // 2 - lg.width // 2, 220), lg)
    p.text((540, 330), 'FICHAJES DEL DÍA', 84, 800, 75, anchor='ma')
    p.text((540, 432), (fecha_larga(fecha) + parte).upper(), 30, 800, 100, fill=p.acc, anchor='ma')
    y, rh = 520, min(220, (1560 - 520) // max(len(ms), 1))
    for m in ms:
        fila(p, y, m, av, rh, big=True)
        y += rh
    p.text((540, 1600), 'TODOS LOS MOVIMIENTOS EN', 26, 700, 100, fill=O.MUTED, anchor='ma')
    p.text((540, 1640), R.WEB, 38, 800, 100, anchor='ma')
    p.d.rectangle([0, 1904, 1080, 1920], fill=p.acc)
    p.im.save(path)
    O.W, O.H, O.M = 1200, 630, 60
    return path


def main(js, fecha, out):
    ms = leer(js, fecha)
    if not ms:
        sys.exit(f'Sin movimientos el {fecha}')
    av = avatares()
    os.makedirs(out, exist_ok=True)
    grupos = [ms[i:i + POR_IMG] for i in range(0, len(ms), POR_IMG)]
    for i, g in enumerate(grupos):
        parte = f' · {i + 1}/{len(grupos)}' if len(grupos) > 1 else ''
        suf = f'-{i + 1}' if len(grupos) > 1 else ''
        R.OUT = out
        R.IG = False; feed(f'fichajes-{fecha}{suf}-fb.png', g, fecha, av, parte)
        R.IG = True; feed(f'fichajes-{fecha}{suf}-ig.png', g, fecha, av, parte)
        historia(os.path.join(out, f'fichajes-{fecha}{suf}-historia.png'), g, fecha, av, parte)
    print('ok', len(ms), 'movimientos', len(grupos), 'imagen(es)', [m['jugador'] for m in ms])


if __name__ == '__main__':
    main(*sys.argv[1:4])
