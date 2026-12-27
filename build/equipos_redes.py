#!/usr/bin/env python3
"""Presentación de equipos LFA (dic 2026): carrusel de 3 imágenes 1080 x 1350 por equipo, para Facebook e Instagram.

1) «Ellos son los ...»: estadio nocturno, escudo, ciudad, estadio, fundación, títulos, temporada 2026 y tres muñequitos.
2) Su calendario 2027 (las 10 semanas, con rival, fecha, hora y estadio).
3) Refuerzos 2027: firmas, renovaciones y trades que llegan (hasta 5), con la fila de la plantilla de fichajes.
Todo sale de la página del equipo en el sitio (/lfa/equipos/<slug>/) y de lfa_hist; no se inventa nada.

Uso:  python3 build/equipos_redes.py <carpeta> [CLAVE ...]
"""
import os, re, sys, html
from PIL import Image, ImageDraw
import ogcards as O
import redes2 as R
import avatar as AV
import calendario_bocetos as B
import calendario_redes as C
import lfa_hist as H
import fichajes_redes as F
import json, unicodedata, zlib
import avatar2 as A2

SLUG = {'CAU': 'caudillos-chihuahua', 'DIN': 'dinos-saltillo', 'GAL': 'gallos-negros-queretaro', 'MEX': 'mexicas-cdmx', 'OSO': 'osos-monterrey',
        'RAP': 'raptors-valle-de-mexico', 'REY': 'reyes-jalisco', 'TOR': 'toros-edomex', 'MAK': 'makos-cancun', 'PAN': 'panteras-cdmx'}
K_OF = {v: k for k, v in SLUG.items()}
CORTO = {'CAU': 'CAUDILLOS', 'DIN': 'DINOS', 'GAL': 'GALLOS NEGROS', 'MEX': 'MEXICAS', 'OSO': 'OSOS', 'RAP': 'RAPTORS', 'REY': 'REYES',
         'TOR': 'TOROS', 'MAK': 'MAKOS', 'PAN': 'PANTERAS'}
ACC, ACC_D = '#F26A5F', '#8E1A22'
W, H_ = C.W, C.H


def limpio(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()


def datos(k):
    t = open(os.path.join(O.SITE, 'lfa', 'equipos', SLUG[k], 'index.html'), encoding='utf-8').read()
    nombre = limpio(re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S).group(1))
    dd = lambda lab: limpio((re.search(r'<dt>' + lab + r'</dt><dd>(.*?)</dd>', t, re.S) or [None, ''])[1])
    ciudad, estadio, cap, hc, debut = dd('Ciudad'), dd('Estadio'), dd('Capacidad'), dd('Head coach'), dd('Primera temporada')
    r_ = re.search(r'<b>(\d+-\d+)</b><span>Récord 2026</span></div><div><b>(\d+)°</b><span>Lugar de (\d+)</span>', t)
    rec = (r_.group(1), f'{r_.group(2)}.º de {r_.group(3)}') if r_ else None
    cal = []
    i = t.find('Calendario 2027</h2>')
    for tr in re.findall(r'<tr><td class="pos">(S\d+)</td><td class="team"><a href="/lfa/equipos/([^/]+)/">(vs|en) ([^<]+)</a><div[^>]*>([^<]*)</div></td><td class="r num">([^<]+)</td></tr>', t[i:i + 9000]):
        cal.append(dict(sem=tr[0], k=K_OF.get(tr[1]), local=tr[2] == 'vs', rival=html.unescape(tr[3]), estadio=html.unescape(tr[4]), fecha=html.unescape(tr[5])))
    S = H.SEASONS.get(k, [])
    titulos = sorted(y for y, *_, po in S if po.startswith('Campeón'))
    finales = sum(1 for *_, po in S if 'Tazón México' in po and not po.startswith('Campeón'))
    fund = (H.TEAM.get(k) or {}).get('fundado', '')
    return dict(k=k, finales=finales, nombre=nombre, ciudad=ciudad, estadio=estadio, cap=cap, hc=hc, debut=debut, cal=cal, titulos=titulos,
                fund=re.search(r'\d{4}', fund).group(0) if re.search(r'\d{4}', fund) else '', rec=rec)


def portada(D, path):
    k = D['k']
    im = B.oscurecer(C.estadio(), 0, 620, 185, 90)
    d = ImageDraw.Draw(im)
    C.txt(d, (W // 2, 92), 'ELLOS SON LOS', 44, 900, 100, fill=O.MUTED, anchor='ma')
    nm = CORTO[k]
    sz = 150 if len(nm) <= 8 else 118
    C.txt(d, (W // 2 + 7, 150 + 7), nm, sz, 900, 75, fill=ACC_D, anchor='ma')
    C.txt(d, (W // 2, 150), nm, sz, 900, 75, fill='#FFFFFF', anchor='ma')
    ciudad = D['ciudad'].upper()
    pre = 'DEL ' if ciudad.startswith('ESTADO') else 'DE LA ' if ciudad.startswith('CIUDAD') else 'DE '
    C.txt(d, (W // 2, 150 + sz + 22), (pre + ciudad) if ciudad else '', 34, 800, 100, fill=ACC, anchor='ma')
    # escudo grande al centro
    c = O.Card('lfa', '/tmp/_x.png'); c.im = im; c.d = d
    c.img(f'/img/lfa/{k}.png', (W // 2 - 110, 400, 220))
    # ficha: 4 datos en 2 columnas
    fichas = [('ESTADIO', D['estadio']), ('FUNDACIÓN', D['fund']) if D['fund'] else ('PRIMERA TEMPORADA', D['debut'] or '2027'),
              ('TÍTULOS DE LA LFA', (str(len(D['titulos'])) + ' · ' + ', '.join(map(str, D['titulos']))) if D['titulos']
               else (f"Ninguno · {D['finales']} final{'es' if D['finales'] > 1 else ''}" if D['finales'] else 'Todavía ninguno')),
              ('TEMPORADA 2026', (D['rec'][0] + ' · ' + D['rec'][1]) if D['rec'] else 'Debuta en 2027')]
    y0, cw = 660, (W - 2 * C.M - 24) // 2
    for j, (lab, val) in enumerate(fichas):
        x = C.M + (j % 2) * (cw + 24); y = y0 + (j // 2) * 118
        d.rectangle([x, y, x + cw, y + 104], fill='#0E1511')
        d.rectangle([x, y, x + 6, y + 104], fill=ACC)
        C.txt(d, (x + 26, y + 16), lab, 20, 800, 100, fill=O.MUTED)
        f = O.font(30, 800, 100)
        if d.textlength(val, font=f) <= cw - 46:
            C.txt(d, (x + 26, y + 52), val, 30, 800, 100, fill='#FFFFFF')
        else:   # dos renglones más chicos (nombres de estadio largos)
            f2 = O.font(22, 800, 100); w_ = val.split(); l1 = ''
            while w_ and d.textlength((l1 + ' ' + w_[0]).strip(), font=f2) <= cw - 46:
                l1 = (l1 + ' ' + w_.pop(0)).strip()
            C.txt(d, (x + 26, y + 44), l1, 22, 800, 100, fill='#FFFFFF')
            C.txt(d, (x + 26, y + 72), ' '.join(w_), 22, 800, 100, fill='#FFFFFF')
    # tres muñequitos del equipo
    u = AV.uniform('LFA', k)
    px = 200
    for i, dx in enumerate((-230, 0, 230)):
        sp = C.jugador(k, u, px, i)
        im.paste(sp, (W // 2 + dx - px // 2, 912), sp)
    im = B.oscurecer(im, 1040, 1120, 0, 235)
    im = B.oscurecer(im, 1120, H_, 235, 255)
    d = ImageDraw.Draw(im)
    C.cta(d, ACC, 1146, 'DESLIZA PARA CONOCERLOS')
    C.pie(im, d, ACC, '', linea=False)
    im.save(path)


def calendario(D, out, rel):
    p = R.Post('lfa', rel, f'{D["nombre"]} · LFA 2027', 'Su calendario 2027', f'{len(D["cal"])} partidos de temporada regular', marca='lfa')
    y, rh = 300, (1196 - 300) // max(len(D['cal']), 1)
    for g in D['cal']:
        p.d.rectangle([R.M - 12, y, W - R.M + 12, y + rh - 8], fill='#121A15')
        p.text((R.M + 8, y + (rh - 8) // 2 - 16), g['sem'], 28, 800, 75, fill=ACC)
        if g['k']:
            p.img(f'/img/lfa/{g["k"]}.png', (R.M + 78, y + (rh - 8 - 56) // 2, 56))
        p.text((R.M + 150, y + 10), ('vs ' if g['local'] else 'en ') + g['rival'], 28, 800, 75, max_w=560)
        p.text((R.M + 150, y + 46), g['estadio'], 20, 600, 100, fill=O.MUTED, max_w=560)
        p.text((W - R.M - 4, y + (rh - 8) // 2 - 14), g['fecha'].upper(), 24, 800, 100, fill='#FFFFFF', anchor='ra')
        y += rh
    return p.save()


def refuerzos(k, movs, av, rel):
    ms = [m for m in movs if (m.get('a') or '').upper() == k and (m.get('tipo', '').lower() in ('firma', 'trade') or
          (m.get('tipo', '').lower().startswith('renov')))]
    ms = sorted(ms, key=lambda m: m.get('fecha', ''), reverse=True)[:5]
    if not ms:
        return None
    p = R.Post('lfa', rel, 'Movimientos · LFA', 'Llegadas y renovaciones', f'Lo más reciente de {CORTO[k].title()} rumbo a 2027', marca='lfa')
    y, rh = 316, min(196, (1190 - 316) // len(ms))
    for m in ms:
        F.fila(p, y, m, av, rh)
        y += rh
    return p.save()


STK = {'GAL': 'GAN'}   # clave de Gallos Negros en las estadísticas de 2026
NZ = lambda x: unicodedata.normalize('NFD', x.lower()).encode('ascii', 'ignore').decode()


def nombres():
    D = json.load(open(os.path.join(os.path.dirname(__file__), 'data', 'ids_lfa.json'), encoding='utf-8'))
    return [(NZ(v['name']).split(), v['name']) for v in D.values()]


SUF = {'Iii': 'III', 'Ii': 'II', 'Iv': 'IV', 'Jr': 'Jr.', 'Sr': 'Sr.'}


def bonito(nm, NOM):
    n = _bonito(nm, NOM)
    return ' '.join(SUF.get(x, x) for x in n.split())


def _bonito(nm, NOM):
    """Nombre del perfil del sitio para el nombre en mayúsculas de stats.lfa.mx (si no hay, en tipo título)."""
    w = NZ(nm).split()
    for pw, full in NOM:
        if w and all(x in pw for x in w):
            return full
    return ' '.join(x for x in nm.title().split() if len(x) > 1)   # sin iniciales sueltas al final («... D»)


def lideres(k, movs, NOM):
    """Líder de su equipo en 2026 en pase, tierra, recepción, tackles y sacks, sin los que ya se fueron (trade, baja o firma en otro equipo)."""
    sk = STK.get(k, k)
    fuera = [set(NZ(m['jugador']).replace('«', ' ').replace('»', ' ').split()) for m in movs if (m.get('de') or '').upper() == k and (m.get('a') or '').upper() != k]
    se_fue = lambda n: any(f and f <= set(NZ(n).split()) for f in fuera)   # todas las palabras del movimiento están en su nombre
    J = []
    for ln in open(os.path.join(os.path.dirname(__file__), 'data', 'lfa_stats_2026.txt'), encoding='utf-8'):
        if ln.startswith('#') or not ln.strip():
            continue
        c = ln.rstrip('\n').split('|')
        if len(c) < 7 or c[2] != sk:
            continue
        st = {x[0]: [int(float(v or 0)) for v in x[2:].split(',')] for x in c[6:] if len(x) > 2 and x[1] == ':'}
        J.append(dict(nm=c[1], num=c[3], pos=c[4], st=st))
    out = []
    usados = set()
    for cat, key, f, txt in (('PASE', 'P', lambda s: s[2], lambda s: f'{s[2]:,} yds de pase · {s[3]} TD'),
                             ('TIERRA', 'R', lambda s: s[1], lambda s: f'{s[1]:,} yds por tierra · {s[2]} TD'),
                             ('RECEPCIÓN', 'C', lambda s: s[2], lambda s: f'{s[1]} recepciones · {s[2]:,} yds · {s[3]} TD'),
                             ('TACKLES', 'D', lambda s: s[0] + s[1], lambda s: f'{s[0] + s[1]} tackles' + (f' · {s[2]} sacks' if s[2] else '')),
                             ('SACKS', 'D', lambda s: s[2], lambda s: f'{s[2]} sacks · {s[0] + s[1]} tackles')):
        minimo = {'PASE': 500, 'TIERRA': 150, 'RECEPCIÓN': 150}.get(cat, 1)   # un suplente con 117 yds no es «a seguir»
        cand = [j for j in J if key in j['st'] and f(j['st'][key]) >= minimo and bonito(j['nm'], NOM) not in usados
                and not se_fue(bonito(j['nm'], NOM)) and not se_fue(j['nm'])]
        if not cand:
            continue
        j = max(cand, key=lambda j: f(j['st'][key]))
        n = bonito(j['nm'], NOM)
        usados.add(n)
        out.append(dict(cat=cat, nombre=n, num=j['num'], pos=j['pos'], txt=txt(j['st'][key])))
    return out[:5]


def a_seguir(k, L, rel):
    if not L:
        return None
    p = R.Post('lfa', rel, 'Jugadores a seguir · LFA', 'Jugadores a seguir', f'Los líderes de {CORTO[k].title()} en 2026', marca='lfa')
    y, rh = 316, min(196, (1190 - 316) // len(L))
    u = AV.uniform('LFA', k)
    for x in L:
        p.d.rectangle([R.M - 12, y, W - R.M + 12, y + rh - 14], fill='#121A15')
        im = A2.png(F.pose(x['pos']), u, x['num'] or '00', AV.SKIN[zlib.crc32(x['nombre'].encode()) % len(AV.SKIN)]).resize((120, 120), Image.NEAREST)
        p.im.paste(im, (R.M, y + (rh - 14 - 120)), im)
        xx = R.M + 142
        p.text((xx, y + (rh - 14) // 2 - 44), x['nombre'], 34, 800, 75, max_w=W - R.M - xx - 170)
        p.text((xx, y + (rh - 14) // 2 + 4), f"{x['pos']} · {x['txt']}", 24, 600, 100, fill=O.MUTED, max_w=W - R.M - xx - 20)
        p.text((W - R.M - 4, y + 18), x['cat'], 20, 800, 100, fill=ACC, anchor='ra')
        y += rh
    return p.save()


def main(out, claves, movs_json):
    os.makedirs(out, exist_ok=True)
    V = F.json.load(open(movs_json))['values']
    h = [x.strip().lower() for x in V[0]]
    movs = [dict(zip(h, r + [''] * (len(h) - len(r)))) for r in V[1:]]
    av = F.avatares()
    NOM = nombres()
    for k in claves:
        D = datos(k)
        assert D['cal'] and D['estadio'], f'{k}: faltan datos en la página del equipo'
        sub = os.path.join(out, k.lower())
        os.makedirs(sub, exist_ok=True)
        portada(D, os.path.join(sub, '1-portada.png'))
        R.OUT = sub; R.IG = False
        calendario(D, sub, '2-calendario.png')
        L = lideres(k, movs, NOM)
        a_seguir(k, L, '3-a-seguir.png')
        refuerzos(k, movs, av, '4-llegadas.png' if L else '3-llegadas.png')
        print('ok', k, D['nombre'], D['ciudad'], D['estadio'], D['fund'], D['titulos'], D['rec'], len(D['cal']))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[3:] or list(SLUG), sys.argv[2])
