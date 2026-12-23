#!/usr/bin/env python3
"""Carrusel de calendario para Instagram y Facebook (1080x1350; con REDES_IG=1, sin la franja de arriba).

Foto 1: portada con los muñequitos de cada equipo (avatar.svg, con su uniforme) y su escudo.
Fotos 2…: una por semana, con cada partido (visita · local, día, hora y estadio).
Usa la retícula de redes2.Post, los escudos de site/img y los muñequitos de avatar.py; no genera escudos nuevos.

Uso:  python3 build/calendario_posts.py lfa  <salida>      (calendario de la hoja LFA, pestaña Juegos, guardado en JSON)
      python3 build/calendario_posts.py int  <salida>      (build/data/intermedia_2027.txt)
"""
import os, sys, io, re, json
import redes2 as R
import ogcards as O
import avatar as AV

W, H, M = R.W, R.H, R.M
MES = {'ene': 'enero', 'feb': 'febrero', 'mar': 'marzo', 'abr': 'abril', 'may': 'mayo', 'jun': 'junio'}
DIA = {'lun': 'Lun', 'mar': 'Mar', 'mié': 'Mié', 'jue': 'Jue', 'vie': 'Vie', 'sáb': 'Sáb', 'dom': 'Dom'}


POSES = ('qb', 'rb', 'line', 'def')


def monito(k, u, ancho, i=0, num='27'):
    """Muñequito nuevo de medio cuerpo (avatar2, el mismo de los perfiles) con el uniforme del equipo, escalado a pixel entero."""
    import zlib
    from PIL import Image
    import avatar2 as A2
    skin = AV.SKIN[zlib.crc32(k.encode()) % len(AV.SKIN)]
    im = A2.png(POSES[i % len(POSES)], u, num, skin)

    f = max(1, ancho // im.width)
    return im.resize((im.width * f, im.height * f), Image.NEAREST)


def rango(fechas):
    """['sáb 27 feb', 'dom 28 feb'] → 'Sábado 27 y domingo 28 de febrero'."""
    dias = []
    for f in fechas:
        for parte in re.split(r'\s+o\s+', f):
            m = re.match(r'(\w+)\s+(\d+)(?:\s+(\w+))?', parte.strip())
            if m:
                dias.append((m.group(1), int(m.group(2)), m.group(3)))
    mes_ult = [d[2] for d in dias if d[2]]
    mes_ult = mes_ult[-1] if mes_ult else ''
    vistos, orden = set(), []
    for d, n, mm in dias:
        mm = mm or mes_ult
        if (n, mm) not in vistos:
            vistos.add((n, mm)); orden.append((d, n, mm))
    orden.sort(key=lambda x: (list(MES).index(x[2]) if x[2] in MES else 0, x[1]))
    meses = {o[2] for o in orden}
    partes = [f'{DIA.get(d, d).lower()} {n}' + ('' if len(meses) == 1 else f' de {MES.get(mm, mm)}') for d, n, mm in orden]
    txt = (', '.join(partes[:-1]) + ' y ' + partes[-1]) if len(partes) > 1 else partes[0]
    if len(meses) == 1:
        txt += f' de {MES.get(orden[0][2], orden[0][2])}'
    return txt[0].upper() + txt[1:]


def portada(liga, rel, titulo, sub, equipos, filas, label, fuente, nota=''):
    """equipos: [(clave, nombre corto, escudo, uniforme)]; filas: [(título de la fila o '', [claves])]."""
    p = R.Post(liga, rel, label, fuente=fuente)
    p.text((M, 176), titulo.upper(), 96, 800, 75, max_w=W - 2 * M)
    p.text((M, 290), sub, 32, 700, 100, fill=O.GRAY, max_w=W - 2 * M)
    E = {k: (n, b, u) for k, n, b, u in equipos}
    y = 372
    alto = (1120 - y) // len(filas)
    for t, ks in filas:
        if t:
            p.text((W // 2, y), t.upper(), 22, 800, 100, fill=p.acc, anchor='ma')
        cw = (W - 2 * M) // len(ks)
        av = cw - 18
        bloque = monito(ks[0], E[ks[0]][2], av).height + 110
        y0 = y + (34 if t else 0) + max(0, (alto - (34 if t else 0) - bloque) // 2)
        for i, k in enumerate(ks):
            n, b, u = E[k]
            cx = M + i * cw + cw // 2
            im = monito(k, u, av, i + (1 if y > 400 else 0))
            p.im.paste(im, (cx - im.width // 2, y0), im)
            esc = 46 if len(ks) <= 5 else 40
            p.img(b, (cx - esc // 2, y0 + im.height + 8, esc))
            p.text((cx, y0 + im.height + esc + 16), n, 22 if len(ks) <= 5 else 19, 800, 75, fill=O.INK, anchor='ma', max_w=cw - 6, min_size=14)
        y += alto
    if nota:
        p.text((W // 2 - 20, 1118), nota, 28, 800, 100, fill=O.GRAY, anchor='ma', max_w=W - 2 * M - 80)
        tw = round(p.d.textlength(nota, font=O.font(28, 800, 100)))
        ax = W // 2 - 20 + tw // 2 + 18
        p.d.polygon([(ax, 1122), (ax + 18, 1136), (ax, 1150)], fill=p.acc)   # flecha dibujada (la fuente no trae «→»)
    return p.save()


def semana(liga, rel, label, n, total, juegos, nombres, escudos, fuente):
    """juegos: [(fecha, hora, visita, local, estadio)]."""
    p = R.Post(liga, rel, label, fuente=fuente)
    p.text((M, 176), f'SEMANA {n}', 72, 800, 75, max_w=W - 2 * M)
    p.text((W - M, 196), f'{n} / {total}', 30, 800, 100, fill=p.acc, anchor='ra')
    p.text((M, 262), rango([j[0] for j in juegos]), 30, 700, 100, fill=O.GRAY, max_w=W - 2 * M)
    y0, y1 = 322, 1150
    rh = min(176, (y1 - y0) // len(juegos))
    esc = 72 if rh >= 160 else 60
    for i, (f, h, v, l, est) in enumerate(juegos):
        y = y0 + i * rh
        p.d.rounded_rectangle([M, y + 6, W - M, y + rh - 8], radius=10, fill='#151E19')
        cy = y + 6 + (rh - 14) // 2 - (16 if rh >= 160 else 24)
        # visita a la izquierda, local a la derecha
        p.img(escudos[v], (M + 20, cy - esc // 2, esc))
        p.text((M + 20 + esc + 16, cy - 20), nombres[v], 34 if rh >= 160 else 30, 800, 75, max_w=300, min_size=20)
        p.img(escudos[l], (W - M - 20 - esc, cy - esc // 2, esc))
        p.text((W - M - 20 - esc - 16, cy - 20), nombres[l], 34 if rh >= 160 else 30, 800, 75, anchor='ra', max_w=300, min_size=20)
        p.text((W // 2, cy - 18), 'VS', 30, 800, 100, fill=O.MUTED, anchor='ma')
        p.text((M + 20 + esc + 16, cy + 22), 'VISITA', 18, 800, 100, fill=O.MUTED)
        p.text((W - M - 20 - esc - 16, cy + 22), 'LOCAL', 18, 800, 100, fill=p.acc, anchor='ra')
        dia = re.sub(r'^(\w+)', lambda m: DIA.get(m.group(1), m.group(1)), f)
        det = f'{dia} · {h} h · {est}' if h else f'{dia} · hora por confirmar · {est}'
        p.text((W // 2, y + rh - 46), det, 22, 700, 100, fill=O.GRAY, anchor='ma', max_w=W - 2 * M - 40, min_size=16)
    return p.save()


def lfa(out):
    import lfa as L
    V = json.load(open(os.environ['LFA_JUEGOS_JSON']))['values']
    rows = [r for r in V[1:] if r and r[0].isdigit()]
    sem = {}
    for r in rows:
        sem.setdefault(int(r[0]), []).append((r[1], r[2], r[3], r[6], r[8] if len(r) > 8 else ''))
    ks = list(L.SHORT)
    esc = {k: f'/img/lfa/{k}.png' for k in ks}
    nombres = dict(L.SHORT)
    equipos = [(k, nombres[k], esc[k], AV.uniform('LFA', k)) for k in ks]
    orden = sorted(ks, key=lambda k: nombres[k])
    R.OUT = out
    total = max(sem)
    a = [portada('lfa', '00-portada.png', 'Calendario 2027', f'Temporada regular · {total} semanas · del 27 de febrero al 9 de mayo',
                 equipos, [('', orden[:5]), ('', orden[5:])], 'LFA · 2027', 'calendario 2027 de la LFA',
                 'Desliza para ver cada semana')]
    for n in sorted(sem):
        a.append(semana('lfa', f'{n:02d}-semana-{n}.png', 'Calendario LFA 2027', n, total, sem[n], nombres, esc, 'calendario 2027 de la LFA'))
    return a


def intermedia(out):
    import intermedia as I
    sem = {}
    for ln in open(I.DATA, encoding='utf-8'):
        if ln.startswith('#') or not ln.strip():
            continue
        s, f, h, l, v, est = ln.rstrip('\n').split('|')[:6]
        sem.setdefault(int(s), []).append((f, h, v, l, est))
    T = I.TEAMS
    nombres = {k: t[1] for k, t in T.items()}
    esc = {k: t[4] for k, t in T.items()}
    def uni(k):
        if k in ('TIG', 'PUM', 'AGU'):
            return AV.uniform('14G', k)
        if k == 'LAM':
            return AV.uniform('14G', 'LAN')
        if k in ('LQR', 'PAC', 'FRA', 'BUH', 'PSA'):
            return AV.uniform('NAC', k)
        # equipos sin uniforme en el sitio: sus colores principales (Cheyennes verde y blanco; Leones Negros negro, dorado y rojo; Lagartos morado y amarillo)
        return {'CHE': dict(h='#FFFFFF', hd='#0F7A3A', hm='#0F7A3A', j='#0F7A3A', s='#0F7A3A', ss='#FFFFFF', n='#FFFFFF', no=None, deco='stripe', p='#FFFFFF', g='#0F7A3A'),
                'UDG': dict(h='#151515', hd='#C9A227', hm='#C9A227', j='#151515', s='#151515', ss='#B3202A', n='#C9A227', no='#B3202A', deco='stripe', p='#C9A227', g='#151515'),
                'LAG': dict(h='#3B1E6E', hd='#F2C200', hm='#F2C200', j='#3B1E6E', s='#3B1E6E', ss='#F2C200', n='#F2C200', no=None, deco='stripe', p='#F2C200', g='#3B1E6E')}[k]
    equipos = [(k, nombres[k], esc[k], uni(k)) for k in T]
    jl = [k for k in T if T[k][2] == 'JL']
    mb = [k for k in T if T[k][2] == 'MB']
    R.OUT = out
    total = max(sem)
    fuente = f'calendario de {I.FUENTE[0]}'
    a = [portada('int', '00-portada.png', 'Calendario 2027', f'Temporada regular · {total} semanas · del 5 de marzo al 17 de abril',
                 equipos, [(I.CONF['JL'], jl), (I.CONF['MB'], mb)], 'Intermedia · 2027', fuente,
                 'Desliza para ver cada semana')]
    for n in sorted(sem):
        a.append(semana('int', f'{n:02d}-semana-{n}.png', 'Calendario Intermedia 2027', n, total, sem[n], nombres, esc, fuente))
    return a


if __name__ == '__main__':
    q, out = sys.argv[1], sys.argv[2]
    for f in (lfa if q == 'lfa' else intermedia)(out):
        print(f)
