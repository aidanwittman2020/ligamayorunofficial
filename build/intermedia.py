#!/usr/bin/env python3
"""Sección Intermedia ONEFA (/intermedia/): inicio, tabla por conferencia, calendario, equipos y página de cada equipo.

Mismas piezas que la LFA y la Liga Mayor (tarjetas .wg, tablas .lt, tarjetas de equipo .tc, encabezado .lh, tabla .cal):
no hay diseños nuevos. Los escudos son los de pixel del sitio («logos viejitos»: los mismos de cada escuela en Liga Mayor
o en la historia); Leones Negros UDG y Lagartos no tenían, así que se dibujan aquí con el mismo marco de 24x24.

Datos: build/data/intermedia_2027.txt (calendario de Tercer Cuarto). Cuando haya resultados se agregan al final de cada
línea (pts local|pts visita) y la tabla se calcula sola.
Rosters: la ONEFA no los publica. Si se agregan, en Intermedia puede haber menores de edad: solo nombre, número y posición.

Uso: python3 build/intermedia.py
"""
import datetime
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as G
import lfa as L
import lfa_logos

e = html.escape
import temporada as _TEMP
SEASON = _TEMP.INTERMEDIA   # build/data/temporada.json
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', f'intermedia_{SEASON}.txt')
FUENTE = ('Tercer Cuarto', 'https://www.instagram.com/p/DgK6IFCEeP8/')
CONF = {'JL': 'Conferencia Jacinto Licea', 'MB': 'Conferencia Mario Borges'}
# clave: (nombre, corto, conferencia, slug, escudo, página en Liga Mayor)
TEAMS = {
    'TIG': ('Auténticos Tigres UANL', 'Tigres', 'JL', 'autenticos-tigres', '/img/TIG.png', ('/equipos/autenticos-tigres/', 'Auténticos Tigres (14 Grandes)')),
    'PUM': ('Pumas CU', 'Pumas CU', 'JL', 'pumas-cu', '/img/PUM.png', ('/equipos/pumas-cu/', 'Pumas CU (14 Grandes)')),
    'AGU': ('Águilas Blancas IPN', 'Águilas Blancas', 'JL', 'aguilas-blancas', '/img/AGU.png', ('/equipos/aguilas-blancas/', 'Águilas Blancas (14 Grandes)')),
    'LQR': ('Leones Anáhuac Querétaro', 'Leones Querétaro', 'JL', 'leones-anahuac-queretaro', '/img/N_LQR.png', ('/nacional/equipos/leones-queretaro/', 'Leones Anáhuac Querétaro (sube a los 14 Grandes en 2027)')),
    'LAM': ('Leones Anáhuac México', 'Leones México', 'JL', 'leones-anahuac-mexico', '/img/LAN.png', ('/equipos/leones-anahuac-norte/', 'Leones Anáhuac Norte (14 Grandes)')),
    'CHE': ('Cheyennes IPN', 'Cheyennes', 'JL', 'cheyennes-ipn', '/img/int/CHE.png', None),
    'PAC': ('Pumas Acatlán', 'Pumas Acatlán', 'MB', 'pumas-acatlan', '/img/N_PAC.png', ('/nacional/equipos/pumas-acatlan/', 'Pumas Acatlán (Conferencia Nacional)')),
    'FRA': ('Frailes Tepeyac', 'Frailes', 'MB', 'frailes-ut', '/img/N_FRA.png', ('/nacional/equipos/frailes-ut/', 'Frailes Tepeyac (Conferencia Nacional)')),
    'BUH': ('Búhos Guinda IPN', 'Búhos Guinda', 'MB', 'buhos-guinda', '/img/N_BUH.png', ('/nacional/equipos/buhos-guinda/', 'Búhos Guinda (Conferencia Nacional)')),
    'UDG': ('Leones Negros UDG', 'Leones Negros', 'MB', 'leones-negros-udg', '/img/int/UDG.png', None),
    'LAG': ('Lagartos Football', 'Lagartos', 'MB', 'lagartos', '/img/int/LAG.png', None),
    'PSA': ('Potros Salvajes UAEM', 'Potros Salvajes', 'MB', 'potros-salvajes', '/img/N_PSA.png', ('/nacional/equipos/potros-salvajes/', 'Potros Salvajes (Conferencia Nacional)')),
}
# Escudos que faltaban: mismo marco de pixel que los demás (build/lfa_logos.py)
NUEVOS = {
    'UDG': None,   # león de Leones Anáhuac con los colores de Leones Negros (negro, dorado y rojo)
    'LAG': ('#3B1E6E', '#F2C200', """
..................
..................
..................
..........yyyy....
........yyyyyyy...
...yyyyyyyKyyyyy..
.yyyyyyyyyyyyyyyy.
yyyyyyyyyyyyyyyyy.
yWyWyWyWyWyWyyyyy.
..................
yWyWyWyWyWyWyyyyy.
yyyyyyyyyyyyyyyy..
.yyyyyyyyyyyyyy...
..........yyyy....
..................
..................
..................
..................
""", {'y': '#F2C200'}),
}
# Historia de cada equipo en la Intermedia: solo lo que dicen las fuentes (texto, [(fuente, url)])
HIST = {
    'TIG': ('El equipo más ganador de la Intermedia en la última década. Ganó siete títulos seguidos hasta 2019 (14-7 a Potros Salvajes en la final de ese año), '
            'volvió a coronarse en 2023 (48-11 a Pumas CU), 2024 (31-13 a Cheyennes) y 2025 (28-20 a Pumas CU) para el tricampeonato: diez títulos entre 2013 y 2025. '
            'En 2026 perdió la final 7-6 ante Águilas Blancas.',
            [('Receptor', 'https://receptor.com.mx/2019/05/10/autenticos-tigres-continua-con-la-hegemonia-logra-el-heptacampeonato-en-intermedia/'),
             ('ABC Noticias', 'https://abcnoticias.mx/deportes/2025/5/2/onefa-autenticos-tigres-conquista-el-tricampeonato-en-la-categoria-intermedia-244866.html')]),
    'PUM': ('Campeón invicto en 2022: 21-0 a Auténticos Tigres en el Tapatío Méndez, el título que cortó siete años seguidos de campeonatos de la UANL. '
            'Subcampeón en 2023 y 2025, las dos veces ante Tigres.',
            [('Gaceta UNAM', 'https://www.gaceta.unam.mx/campeones-invictos/')]),
    'AGU': ('Campeón de la Conferencia Jacinto Licea en 2026: terminó primero de la temporada regular y en la final venció 7-6 a los tricampeones Auténticos Tigres '
            'en su casa, el Casco de Santo Tomás, con el Dr. Jacinto Licea Mendoza en la tribuna.',
            [('Vision Sports', 'https://visionsports.com.mx/aguilas-blancas-campeones-de-intermedia-2026/')]),
    'CHE': ('El equipo de la ESIME Zacatenco del IPN, de verde y blanco. Campeón invicto de la Conferencia II de la Liga Intermedia «Enrique Estañol Lira» en 2015 '
            '(42-21 a Centinelas del Cuerpo de Guardias Presidenciales) y subcampeón de la Jacinto Licea en 2024 (13-31 ante Auténticos Tigres).',
            [('IPN', 'https://repositoriodigital.ipn.mx/jspui/bitstream/123456789/22012/2/COM-096-BIS-2015.pdf'),
             ('La Jornada Morelos', 'https://www.lajornadamorelos.mx/sociedad/dos-campeones-invictos-en-la-intermedia-de-onefa/')]),
    'PAC': ('Campeón invicto de la Conferencia Mario Borges en 2025 (19-7 a Frailes). Tenía derecho a subir a la Jacinto Licea, pero decidió no ejercerlo. '
            'En 2026 volvió a la final y la perdió 34-30 ante Búhos Guinda.',
            [('Gaceta UNAM', 'https://www.gaceta.unam.mx/pumas-acatlan-campeon-de-la-conferencia-miguel-borges-de-intermedia/'),
             ('Quadratín Edomex', 'https://edomex.quadratin.com.mx/ponen-leones-anahuac-en-duda-inicio-de-temporada-en-intermedia-onefa/')]),
    'FRA': ('El equipo de la Universidad del Tepeyac. Subcampeón de la Mario Borges en 2024 (7-10 ante Potros Salvajes) y en 2025 (7-19 ante Pumas Acatlán). '
            'Antes ganó la final de la Conferencia II B Roja 17-6 a Leones Negros UDG.',
            [('La Jornada Morelos', 'https://www.lajornadamorelos.mx/sociedad/dos-campeones-invictos-en-la-intermedia-de-onefa/'),
             ('UdeG', 'https://comsoc.udg.mx/noticia/obtienen-leones-negros-subcampeonato-en-onefa')]),
    'BUH': ('Campeón de la Conferencia Mario Borges en 2026: remontó 10 puntos para vencer 34-30 a los campeones defensores Pumas Acatlán en Santo Tomás, '
            'un día después del título de Águilas Blancas: doble campeonato para el IPN.',
            [('Receptor', 'https://receptor.com.mx/2026/05/02/buhos-le-cumple-al-ipn-y-realiza-milagroso-regreso-para-vencer-34-30-a-pumas-acatlan-en-juego-de-locura-en-santo-tomas/')]),
    'UDG': ('La Universidad de Guadalajara juega en la Intermedia y la Juvenil de la ONEFA. En su segundo año en la categoría llegó a la final de la Conferencia II B Roja '
            'y la perdió 17-6 ante Frailes Tepeyac.',
            [('UdeG', 'https://comsoc.udg.mx/noticia/obtienen-leones-negros-subcampeonato-en-onefa')]),
    'LAG': ('Lagartos de Puebla entró a la Intermedia en 2026, en la Conferencia Mario Borges.',
            [('MVT', 'https://mvt.com.mx/potros-salvajes-reciben-uniformes-y-se-declaran-listos-para-la-temporada-2026-de-intermedia/')]),
    'PSA': ('Campeón invicto de la Conferencia Mario Borges en 2024 (10-7 a Frailes Tepeyac, con la remontada en los minutos finales). '
            'En 2019 jugó la final contra Auténticos Tigres y la perdió 14-7.',
            [('La Jornada Morelos', 'https://www.lajornadamorelos.mx/sociedad/dos-campeones-invictos-en-la-intermedia-de-onefa/')]),
}
# Campeones conocidos (año, Jacinto Licea, final, Mario Borges / Conferencia II, final)
CAMPEONES = [
    (2026, 'AGU', '7-6 a Auténticos Tigres', 'BUH', '34-30 a Pumas Acatlán'),
    (2025, 'TIG', '28-20 a Pumas CU', 'PAC', '19-7 a Frailes Tepeyac'),
    (2024, 'TIG', '31-13 a Cheyennes', 'PSA', '10-7 a Frailes Tepeyac'),
    (2023, 'TIG', '48-11 a Pumas CU', None, ''),
    (2022, 'PUM', '21-0 a Auténticos Tigres', None, ''),
    ('2020-21', None, 'Sin temporada presencial por la pandemia', None, ''),
    (2019, 'TIG', '14-7 a Potros Salvajes', None, ''),
    (2018, 'TIG', '', 'FRA', '17-6 a Leones Negros UDG (Conferencia II B Roja)'),
    (2017, 'TIG', '', None, ''),
    (2016, 'TIG', '', None, ''),
    (2015, 'TIG', '', 'CHE', '42-21 a Centinelas CGP (Conferencia II)'),
    (2014, 'TIG', '', None, ''),
    (2013, 'TIG', '', None, ''),
    (2012, 'PUM', '', None, ''),
]
# Títulos de Intermedia por equipo (para su página y para la de su equipo de Liga Mayor)
TITULOS = {}
for _y, _a, _fa, _b, _fb in CAMPEONES:
    for _k, _c in ((_a, 'Jacinto Licea'), (_b, 'Mario Borges' if isinstance(_y, int) and _y >= 2024 else 'Mario Borges, entonces Conferencia II')):
        if _k:
            TITULOS.setdefault(_k, []).append((_y, _c))
# Página de Liga Mayor de la misma escuela (para el bloque «Categorías»)
MAYOR = {'TIG': '/equipos/autenticos-tigres/', 'PUM': '/equipos/pumas-cu/', 'AGU': '/equipos/aguilas-blancas/', 'LQR': '/nacional/equipos/leones-queretaro/',
         'LAM': '/equipos/leones-anahuac-norte/', 'PAC': '/nacional/equipos/pumas-acatlan/', 'FRA': '/nacional/equipos/frailes-ut/',
         'BUH': '/nacional/equipos/buhos-guinda/', 'PSA': '/nacional/equipos/potros-salvajes/'}


def anios(L):
    """[2013, 2014, …, 2019, 2023] → «2013 a 2019 y 2023»"""
    ys = sorted(y for y, _ in L if isinstance(y, int))
    tr, i = [], 0
    while i < len(ys):
        j = i
        while j + 1 < len(ys) and ys[j + 1] == ys[j] + 1:
            j += 1
        tr.append(str(ys[i]) if i == j else f'{ys[i]} a {ys[j]}' if j > i + 1 else f'{ys[i]} y {ys[j]}')
        i = j + 1
    return tr[0] if len(tr) == 1 else ', '.join(tr[:-1]) + ' y ' + tr[-1]


def titulos_txt(k):
    """«10 (Jacinto Licea: 2013 a 2019, 2023 a 2025)» o «2 (Jacinto Licea: 2022; Mario Borges: 2018)»."""
    t = TITULOS.get(k, [])
    if not t:
        return ''
    por = {}
    for y, c in t:
        por.setdefault(c, []).append((y, c))
    return f'{len(t)} · ' + '; '.join(f'{c}: {anios(L)}' for c, L in sorted(por.items()))


def categorias():
    """Una sola línea en la página de Liga Mayor de cada escuela que también juega Intermedia: «Intermedia: <equipo> →»."""
    n = 0
    for k, url in MAYOR.items():
        fp = os.path.join(G.SITE, url.strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        h0 = re.sub(r'<!--INT-CAT-->.*?<!--/INT-CAT-->', '', h, flags=re.S)
        sec = f'<!--INT-CAT--><p class="sub" style="margin:14px 0 0">Intermedia: <a href="{path_t(k)}">{e(TEAMS[k][0])} →</a></p><!--/INT-CAT-->'
        if '<!--HIST-->' in h0:
            h1 = h0.replace('<!--HIST-->', sec + '<!--HIST-->', 1)
        elif '<footer' in h0:
            h1 = h0.replace('<footer', sec + '<footer', 1)
        else:
            continue
        if h1 != h:
            open(fp, 'w', encoding='utf-8').write(h1)
            n += 1
    return n


def fav_home(J):
    """«Elige tu equipo» del inicio de la Intermedia: el mismo bloque que la LFA (lmu-fav-int, un favorito general)."""
    import json
    D = {}
    for k, v in TEAMS.items():
        mine = [g for g in J if k in (g['h'], g['a'])]
        nx = next((g for g in mine if not g['fin']), None)
        wl = [g for g in mine if g['fin']]
        gw = sum(1 for g in wl if (g['hs'] > g['as']) == (g['h'] == k))
        t = TITULOS.get(k, [])
        D[k] = {'n': v[0], 'u': path_t(k), 'i': v[4], 'r': f'{gw}-{len(wl) - gw} en {SEASON} · {CONF[v[2]]}',
                'nx': (f'{"vs" if nx["h"] == k else "en"} {TEAMS[nx["a"] if nx["h"] == k else nx["h"]][0]}' if nx else 'Temporada terminada'),
                'nxd': (' · '.join(x for x in (fecha(nx), nx['est']) if x) if nx else ''),
                'tt': (f'{len(t)} {"título registrado" if len(t) == 1 else "títulos registrados"}' if t else 'Sin títulos registrados'), 'ttl': titulos_txt(k).split(' · ', 1)[1] if t else 'Busca su primer título'}
    js = ('<script>(function(){const D=' + json.dumps(D, ensure_ascii=False) + ',K="lmu-fav-int",el=document.getElementById("ifav");'
          'const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",\'"\':"&quot;"}[c]));'
          'const get=()=>{try{return localStorage.getItem(K)}catch(e){return null}};'
          'const set=k=>{try{k?localStorage.setItem(K,k):localStorage.removeItem(K)}catch(e){}try{gtag("event",k?"equipo_favorito":"quitar_favorito",{liga:"Intermedia",equipo:k||""})}catch(e){}paint()};'
          'function paint(){const k=get(),t=k&&D[k];el.classList.toggle("on",!!t);'
          'if(!t){el.innerHTML=\'<div class="hfav-t">★ Elige tu equipo</div><p class="sub">Tócalo una vez y lo verás primero aquí y como «Mi equipo» arriba en toda la Intermedia.</p><div class="hfg">\''
          '+Object.entries(D).map(([c,x])=>`<button type="button" data-k="${c}" aria-label="${esc(x.n)}"><img src="${x.i}" alt="" width="36" height="36"><span>${esc(x.n)}</span></button>`).join("")+"</div>";'
          'el.querySelectorAll("[data-k]").forEach(b=>b.addEventListener("click",()=>set(b.dataset.k)));return}'
          'el.innerHTML=`<div class="hfav-h"><img src="${t.i}" alt="" width="48" height="48"><div><span class="hfav-t">★ Tu equipo</span><b>${esc(t.n)}</b><span class="sub" style="margin:0">${esc(t.r)}</span></div></div>'
          '<div class="hfav-gs"><a class="hfav-g" href="${t.u}#calendario"><span class="tvl">Próximo partido</span><b>${esc(t.nx)}</b><span>${esc(t.nxd)}</span></a>'
          '<a class="hfav-g" href="/intermedia/historia/#campeones"><span class="tvl">Títulos de Intermedia</span><b>${esc(t.tt)}</b><span>${esc(t.ttl)}</span></a></div>'
          '<div class="hfav-l"><a href="${t.u}">Página del equipo →</a><a href="${t.u}#calendario">Calendario →</a><button type="button" data-clear>Cambiar de equipo</button></div>`;'
          'el.querySelector("[data-clear]").addEventListener("click",()=>set(null))}paint()})()</script>')
    return L.HFAV_CSS + '<section class="hfav hfs" id="ifav"><div class="hfav-t">★ Elige tu equipo</div></section>' + js


POST = [('Semifinales', 'del 23 al 25 de abril de 2027'), ('Final', 'del 30 de abril al 2 de mayo de 2027')]
MESES = {'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'may': 5, 'jun': 6}


def escudos():
    from PIL import Image
    out = os.path.join(G.SITE, 'img', 'int')
    os.makedirs(out, exist_ok=True)
    nuevos = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'escudos_int')
    if all(os.path.exists(os.path.join(nuevos, k + '.png')) for k in ('UDG', 'CHE', 'LAG')):
        import shutil   # escudos nuevos (diseño propio en pixel art, 192 px, mismo marco que los demás)
        for k in ('UDG', 'CHE', 'LAG'):
            shutil.copyfile(os.path.join(nuevos, k + '.png'), os.path.join(out, k + '.png'))
        return
    src = Image.open(os.path.join(os.path.dirname(__file__), 'data', 'escudos_previos', 'LAN.png')).convert('RGBA').resize((24, 24), Image.NEAREST)  # el león de antes, recoloreado para Leones Negros UDG
    rec = {(227, 82, 5): (201, 162, 39), (26, 26, 26): (122, 14, 20), (139, 74, 28): (30, 26, 26)}
    udg = Image.new('RGBA', (24, 24))
    for y in range(24):
        for x in range(24):
            p = src.getpixel((x, y))
            udg.putpixel((x, y), rec.get(p[:3], p[:3]) + (p[3],))
    udg.resize((72, 72), Image.NEAREST).save(os.path.join(out, 'UDG.png'))
    # Cheyennes (ESIME): la pluma del escudo histórico, en sus colores verde y blanco
    che = Image.open(os.path.join(G.SITE, 'img', 'H_CHE.png')).convert('RGBA').resize((24, 24), Image.NEAREST)
    rc = {(122, 28, 28): (11, 122, 59), (200, 16, 46): (6, 81, 42)}
    for y in range(24):
        for x in range(24):
            q = che.getpixel((x, y))
            che.putpixel((x, y), rc.get(q[:3], q[:3]) + (q[3],))
    che.resize((72, 72), Image.NEAREST).save(os.path.join(out, 'CHE.png'))
    lfa_logos.LOGOS['LAG'] = NUEVOS['LAG']
    lfa_logos.render('LAG').resize((72, 72), Image.NEAREST).save(os.path.join(out, 'LAG.png'))
    del lfa_logos.LOGOS['LAG']


def load():
    J = []
    for ln in open(DATA, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        f = ln.split('|') + [''] * 8
        w, d, t, h, a, est, ph, pa = f[:8]
        fin = ph.strip().isdigit() and pa.strip().isdigit()
        J.append({'w': w, 'd': d, 't': t, 'h': h, 'a': a, 'est': est, 'hs': int(ph) if fin else None, 'as': int(pa) if fin else None, 'fin': fin})
    return J


def path_t(k):
    return f'/intermedia/equipos/{TEAMS[k][3]}/'


def img(k, s=26):
    return f'<img src="{TEAMS[k][4]}" alt="" width="{s}" height="{s}" style="image-rendering:pixelated">'


def chip(k):
    return f'<img class="lch" src="{TEAMS[k][4]}" width="32" height="32" alt="" style="image-rendering:pixelated">'


def fecha(g):
    d = g['d'][:1].upper() + g['d'][1:]
    return ' · '.join(x for x in (d, g['t'] and g['t'] + ' h') if x)


def card(g):
    fin = g['fin']
    meta = ('Final · ' if fin else '') + ' · '.join(x for x in (fecha(g) if not fin else g['d'], g['est']) if x)
    r = lambda k, sc, l: f'<div class="r{" l" if l else ""}">{img(k)}<a href="{path_t(k)}" style="color:inherit;text-decoration:none">{e(TEAMS[k][0])}</a></div><div class="s">{sc if fin else ""}</div>'
    # visita arriba y local abajo, como en Liga Mayor y la LFA
    return f'<div class="wg"><div class="m">{e(meta)}</div>{r(g["a"], g["as"], fin and g["as"] < g["hs"])}{r(g["h"], g["hs"], fin and g["hs"] < g["as"])}</div>'


def tabla(J, conf):
    T = {k: {'k': k, 'w': 0, 'l': 0, 'pf': 0, 'pa': 0} for k, v in TEAMS.items() if v[2] == conf}
    for g in J:
        if not g['fin']:
            continue
        for k, me, ot in ((g['h'], g['hs'], g['as']), (g['a'], g['as'], g['hs'])):
            if k in T:
                T[k]['pf'] += me
                T[k]['pa'] += ot
                T[k]['w' if me > ot else 'l'] += 1
    rows = sorted(T.values(), key=lambda r: (-r['w'], r['l'], -(r['pf'] - r['pa']), G.norm(TEAMS[r['k']][0])))
    trs = ''.join(f'<tr><td>{i + 1}</td><td class="tm"><div>{chip(r["k"])}<a href="{path_t(r["k"])}" style="color:inherit">{e(TEAMS[r["k"]][0])}</a></div></td><td>{r["w"]}-{r["l"]}</td>'
                  f'<td class="hm">{r["pf"]}</td><td class="hm">{r["pa"]}</td><td>{"+" if r["pf"] - r["pa"] > 0 else ""}{r["pf"] - r["pa"]}</td></tr>' for i, r in enumerate(rows))
    return (f'<h3 style="font-size:var(--fs-20);margin:16px 0 6px">{CONF[conf]}</h3><div class="tbl-box"><table class="lt"><thead><tr><th>#</th><th class="tm">Equipo</th><th>G-P</th>'
            f'<th class="hm">PF</th><th class="hm">PC</th><th>Dif</th></tr></thead><tbody>{trs}</tbody></table></div>')


def home_side(J):
    """Barra lateral del inicio (desde 1024 px): la tabla compacta (mismo componente que los 14 Grandes), por conferencia. Sin líderes hasta que haya datos."""
    body = ''
    for conf in ('JL', 'MB'):
        T = {k: {'k': k, 'w': 0, 'l': 0, 'pf': 0, 'pa': 0} for k, v in TEAMS.items() if v[2] == conf}
        for g in J:
            if g['fin']:
                for k, me, ot in ((g['h'], g['hs'], g['as']), (g['a'], g['as'], g['hs'])):
                    if k in T:
                        T[k]['pf'] += me; T[k]['pa'] += ot; T[k]['w' if me > ot else 'l'] += 1
        rows = sorted(T.values(), key=lambda r: (-r['w'], r['l'], -(r['pf'] - r['pa']), G.norm(TEAMS[r['k']][0])))
        body += f'<tbody><tr class="mt-g"><th colspan="4">{e(CONF[conf])}</th></tr>' + ''.join(
            f'<tr><td>{i + 1}</td><td class="tq"><img src="{TEAMS[r["k"]][4]}" alt="" width="20" height="20"><a href="{path_t(r["k"])}">{e(TEAMS[r["k"]][0])}</a></td><td>{r["w"]}-{r["l"]}</td>'
            f'<td class="{"pos" if r["pf"] - r["pa"] > 0 else "neg" if r["pf"] - r["pa"] < 0 else ""}">{"+" if r["pf"] - r["pa"] > 0 else ""}{r["pf"] - r["pa"]}</td></tr>' for i, r in enumerate(rows)) + '</tbody>'
    return (f'<section class="hb hb-t lside-t"><div class="hb-h"><h3>Tabla {SEASON}</h3><a href="/intermedia/tabla/">Completa →</a></div>'
            f'<table class="mt"><thead><tr><th>#</th><th>Equipo</th><th>G-P</th><th>Dif</th></tr></thead>{body}</table></section>')


def tablas(J):
    jugados = sum(1 for g in J if g['fin'])
    nota = (f'Temporada {SEASON}: {jugados} partidos jugados.' if jugados else f'La temporada {SEASON} arranca el viernes 5 de marzo; la tabla se llena con el primer resultado.')
    return f'<p class="gm-meta">{nota}</p>' + tabla(J, 'JL') + tabla(J, 'MB')


def team_cards(conf=None):
    out = ''
    for c in ([conf] if conf else ['JL', 'MB']):
        cards = ''
        for k, v in TEAMS.items():
            if v[2] != c:
                continue
            est = home_est(k)
            cards += (f'<a class="tc" href="{path_t(k)}">{chip(k)}<div><b>{e(v[0])}</b><div class="gm-meta" style="margin:0">{CONF[c]}</div></div>'
                      f'<dl><dt>Estadio</dt><dd>{e(est or "—")}</dd></dl></a>')
        out += f'<h3 style="font-size:var(--fs-20);margin:16px 0 6px">{CONF[c]}</h3><div class="tcs">{cards}</div>'
    return out


_J = []


def home_est(k, todos=False):
    """Estadio de local (el que más usa). todos=True: también los demás, con la semana («Santo Tomás · Zacatenco (S3)»)."""
    from collections import Counter
    c = Counter(g['est'] for g in _J if g['h'] == k and g['est'])
    if not c:
        return ''
    top = c.most_common(1)[0][0]
    if not todos:
        return top
    otros = [(x, [g['w'] for g in _J if g['h'] == k and g['est'] == x]) for x in c if x != top]
    return ' · '.join([top] + [f'{x} (S{", S".join(ws)})' for x, ws in otros])


INTRO = (f'La Intermedia es la categoría de la ONEFA entre la Juvenil y la Liga Mayor, para jugadores de 18 a 20 años. En {SEASON} juegan 12 equipos en dos conferencias de seis, '
         'que son dos divisiones con su propio campeón: la Jacinto Licea (primera) y la Mario Borges (segunda). La temporada regular dura seis semanas, del 5 de marzo al 17 de abril de 2027: en la semana 1 cada equipo '
         'juega contra uno de la otra conferencia y del 2 al 6 contra los otros cinco de la suya. Después vienen las semifinales, del 23 al 25 de abril, y la final, del 30 de abril al 2 de mayo.')
NOTA = (f'<p class="note">Sitio no oficial hecho por aficionados; no está afiliado a la ONEFA. Calendario: <a href="{FUENTE[1]}" rel="noopener">{FUENTE[0]}</a>. '
        'Los escudos son diseños propios del sitio, no los logos oficiales. Los partidos con dos fechas («vie 5 o sáb 6 mar») todavía no tienen día ni hora confirmados. '
        '¿Tienes un resultado, un roster o ves un dato equivocado? <a href="/contacto/">Avísanos</a>.</p>')


def page(title, desc, path, body, lds, og_img=None):
    h = G.page(title + ' | Intermedia Unofficial', desc, path, L.CSS + L.PCSS + body, lds, og_img=og_img)
    return h.replace('<meta property="og:site_name" content="Liga Mayor Unofficial">', '<meta property="og:site_name" content="Intermedia Unofficial">')


def weeks_nav(W, cur=None, anchors=False):
    return '<nav class="wnav" aria-label="Semanas">' + ''.join(
        f'<a{" class=\"on\"" if w == cur else ""} href="{"#s" + w if anchors else "/intermedia/juegos/#s" + w}">S{w}</a>' for w in W) + \
        f'<a href="{"#postemporada" if anchors else "/intermedia/juegos/#postemporada"}">Playoffs</a></nav>'


def build():
    global _J
    escudos()
    J = _J = load()
    W = []
    for g in J:
        if g['w'] not in W:
            W.append(g['w'])
    out, paths = [], []

    def w(p, h):
        out.append(G.write(p, h))
        paths.append(p)

    # semana actual: la primera con partidos sin resultado
    cur = next((g['w'] for g in J if not g['fin']), W[-1])
    # Inicio
    nav, ld = G.crumbs([('Inicio', '/'), ('Intermedia', None)])
    b = (f'<h1 class="gm-h1">Intermedia ONEFA {SEASON}</h1><p class="gm-meta">12 equipos, dos conferencias y seis semanas de temporada regular. Arranca el viernes 5 de marzo de 2027.</p>'
         '<p class="sub" style="margin:-6px 0 0"><a href="#info">Cómo funciona la Intermedia →</a></p>')
    _h0 = len(b)
    b += fav_home(J)
    b += f'<h2 id="juegos" style="font-size:var(--fs-28);margin-top:22px">Juegos · Semana {cur}</h2>' + weeks_nav(W, cur) + '<div class="wlist">' + ''.join(card(g) for g in J if g['w'] == cur) + '</div>'
    b += '<p class="sub" style="margin-top:8px"><a href="/intermedia/juegos/">Calendario completo →</a></p>'
    b += '<h2 id="tabla" style="font-size:var(--fs-28);margin-top:22px">Tabla de posiciones</h2>' + tablas(J)
    b += f'<h2 id="equipos" style="font-size:var(--fs-28);margin-top:22px">Equipos {SEASON}</h2>' + team_cards()
    b += (f'<h2 id="info" style="font-size:var(--fs-28);margin-top:22px">Cómo funciona</h2><div class="card"><p style="margin:0;line-height:1.6">{e(INTRO)}</p>'
          '<p class="sub" style="margin:8px 0 0"><a href="/intermedia/historia/">Las dos divisiones, el ascenso y los campeones →</a></p></div>'
          '<div class="cta2" style="margin-top:10px"><a href="/intermedia/historia/#campeones"><b>Campeones</b><span>Quién ha ganado cada conferencia</span></a>'
          '<a href="/intermedia/historia/#debate"><b>¿Debe seguir la Intermedia?</b><span>Vota a favor o en contra</span></a></div>')
    b += NOTA
    b = b[:_h0] + f'<div class="home ihome"><div class="hlay"><div class="hmain">{b[_h0:]}</div><aside class="hside">{home_side(J)}</aside></div></div>'
    w('/intermedia/', page(f'Intermedia ONEFA {SEASON}: calendario, tabla y equipos', f'Intermedia ONEFA {SEASON}: calendario completo, tabla por conferencia (Jacinto Licea y Mario Borges) y los 12 equipos. La temporada arranca el 5 de marzo de 2027.', '/intermedia/', b, [ld]))
    # Calendario
    nav, ld = G.crumbs([('Inicio', '/'), ('Intermedia', '/intermedia/'), ('Juegos', None)])
    b = nav + f'<h1 class="gm-h1">Calendario Intermedia {SEASON}</h1><p class="gm-meta">Los 36 partidos de la temporada regular, semana por semana, y las fechas de los playoffs.</p>' + weeks_nav(W, anchors=True)
    for wk in W:
        gs = [g for g in J if g['w'] == wk]
        ds = [g['d'] for g in gs]
        b += f'<h2 id="s{wk}" style="font-size:var(--fs-28);margin-top:20px">Semana {wk}</h2><div class="wlist">' + ''.join(card(g) for g in gs) + '</div>'
    b += '<h2 id="postemporada" style="font-size:var(--fs-28);margin-top:20px">Playoffs</h2><div class="card"><dl class="facts">' + ''.join(f'<div><dt>{a}</dt><dd>{e(v)}</dd></div>' for a, v in POST) + '</dl>'
    b += '<p class="sub" style="margin:8px 0 0">Los cruces se conocen al terminar la temporada regular.</p></div>' + NOTA
    import ogcards as O   # plantillas SECCIÓN
    jug = sum(1 for g in J if g['fin'])
    og_j = O.section('/intermedia/juegos/og.png', 'int', f'Temporada {SEASON}', 'Calendario, horarios y estadios',
                     feature=('/img/marca/intermedia/icono-256.png', 'Arranca el viernes 5 de marzo' if not jug else f'{jug} de {len(J)} partidos jugados', f'{len(TEAMS)} equipos',
                              f'{len(W)} semanas · dos conferencias', str(len(J)), 'partidos'))
    w('/intermedia/juegos/', page(f'Calendario Intermedia ONEFA {SEASON}', f'Calendario completo de la Intermedia ONEFA {SEASON}: los 36 partidos de las seis semanas, con fecha, hora y estadio, y las fechas de semifinales y final.', '/intermedia/juegos/', b, [ld], og_img=og_j))
    # Tabla
    nav, ld = G.crumbs([('Inicio', '/'), ('Intermedia', '/intermedia/'), ('Tabla', None)])
    b = nav + f'<h1 class="gm-h1">Tabla Intermedia {SEASON}</h1>' + tablas(J) + NOTA
    _tr = []
    for cf in ('JL', 'MB'):   # los dos primeros de cada conferencia
        for r in O.table_rows(tabla(J, cf), 2):
            r[0], r[3] = len(_tr) + 1, CONF[cf]
            _tr.append(r)
    og_t = O.section('/intermedia/tabla/og.png', 'int', f'Tabla de posiciones {SEASON}', 'Conferencias Jacinto Licea y Mario Borges', _tr)
    w('/intermedia/tabla/', page(f'Tabla de posiciones Intermedia ONEFA {SEASON}', f'Tabla de posiciones de la Intermedia ONEFA {SEASON} por conferencia: Jacinto Licea y Mario Borges.', '/intermedia/tabla/', b, [ld], og_img=og_t))
    # Equipos
    nav, ld = G.crumbs([('Inicio', '/'), ('Intermedia', '/intermedia/'), ('Equipos', None)])
    b = nav + f'<h1 class="gm-h1">Equipos Intermedia {SEASON}</h1><p class="gm-meta">Los 12 equipos por conferencia. Toca uno para ver su calendario.</p>' + team_cards() + NOTA
    w('/intermedia/equipos/', page(f'Equipos de la Intermedia ONEFA {SEASON}', f'Los 12 equipos de la Intermedia ONEFA {SEASON} en las conferencias Jacinto Licea y Mario Borges.', '/intermedia/equipos/', b, [ld]))
    # Estadísticas (todavía no hay fuente)
    nav, ld = G.crumbs([('Inicio', '/'), ('Intermedia', '/intermedia/'), ('Estadísticas', None)])
    b = nav + (f'<h1 class="gm-h1">Estadísticas Intermedia {SEASON}</h1><p class="gm-meta">Todavía no hay una fuente pública de estadísticas de la Intermedia. '
               'En cuanto haya resultados y números de los partidos los agregamos aquí, con los mismos líderes y tablas que la Liga Mayor.</p>'
               '<div class="cta2"><a href="/intermedia/tabla/"><b>Tabla de posiciones</b><span>Por conferencia</span></a><a href="/intermedia/juegos/"><b>Calendario</b><span>Las seis semanas y los playoffs</span></a></div>') + NOTA
    w('/intermedia/estadisticas/', page(f'Estadísticas Intermedia ONEFA {SEASON}', f'Estadísticas de la Intermedia ONEFA {SEASON}.', '/intermedia/estadisticas/', b, [ld]))
    # Historia y cómo funciona
    nav, ld = G.crumbs([('Inicio', '/'), ('Intermedia', '/intermedia/'), ('Historia', None)])
    def nm(k):
        return f'<a href="{path_t(k)}" style="color:inherit">{e(TEAMS[k][0])}</a>' if k else '—'
    trs = ''.join((f'<tr><td>{y}</td><td class="tm" colspan="2" style="color:var(--muted)">{e(fa)}</td></tr>' if not a and not b_ else
                   f'<tr><td>{y}</td><td class="tm"><div>{chip(a) if a else ""}{nm(a)}</div>{f"<div class=om style=display:block;font-weight:400>{e(fa)}</div>" if fa else ""}</td>'
                   f'<td class="tm"><div>{chip(b_) if b_ else ""}{nm(b_) if b_ else "<span style=color:var(--muted)>Sin dato</span>"}</div>{f"<div class=om style=display:block;font-weight:400>{e(fb)}</div>" if fb else ""}</td></tr>')
                  for y, a, fa, b_, fb in CAMPEONES)
    b = nav + f'<h1 class="gm-h1">La Intermedia de la ONEFA</h1><p class="gm-meta">Qué es, cómo funciona y quién la ha ganado.</p>'
    b += ('<h2 style="font-size:var(--fs-28);margin-top:18px">Qué es</h2><div class="card"><p style="margin:0;line-height:1.65">'
          'La Intermedia es la categoría de la ONEFA entre la Juvenil y la Liga Mayor: la antesala de la Liga Mayor, para jugadores de 18 a 20 años. '
          'Ahí juegan los que salen de la Juvenil y entran a la universidad mientras se ganan un lugar en el equipo grande; en la UNAM, por ejemplo, '
          'cuentan que de una generación campeona de Juvenil 40 jugadores subieron a Intermedia, que a su vez alimenta a Liga Mayor. '
          'Se juega en primavera (marzo a mayo), cuando la Liga Mayor está en receso. '
          'Existe por lo menos desde los años setenta: los Osos Blancos del IPN empezaron a jugar en 1974 dentro de la Categoría Intermedia.</p></div>')
    b += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Cómo funciona: dos divisiones</h2><div class="card"><p style="margin:0 0 8px;line-height:1.65">'
          'Son 12 equipos en dos conferencias de seis, que funcionan como dos divisiones: la <b>Conferencia Jacinto Licea</b> es la primera división y la '
          '<b>Conferencia Mario Borges</b> la segunda. Llevan los nombres del Dr. Jacinto Licea Mendoza, figura del futbol americano del Politécnico, y de Mario Ángel Borges Massa.</p>'
          '<ul style="margin:0;padding-left:20px;line-height:1.65">'
          '<li>En la semana 1 los equipos de una conferencia juegan contra los de la otra (intergrupos). Ese partido no cuenta en la tabla de la Mario Borges.</li>'
          '<li>De la semana 2 a la 6 cada equipo juega contra los otros cinco de su conferencia.</li>'
          '<li>Cada conferencia tiene sus propios playoffs y su propio campeón: pasan los tres primeros; el 2.º recibe al 3.º en semifinal y el 1.º espera en la final, en su casa.</li>'
          '<li>El campeón de la Mario Borges gana el derecho de subir a la Jacinto Licea. Pumas Acatlán, campeón de 2025, decidió no ejercerlo y siguió en la Mario Borges.</li>'
          '<li>La temporada se detiene en Semana Santa.</li></ul></div>')
    b += ('<h2 id="campeones" style="font-size:var(--fs-28);margin-top:22px">Campeones</h2><p class="gm-meta">Los títulos que pudimos confirmar en notas de prensa y de las universidades. '
          'Faltan años: si tienes los que no están, <a href="/contacto/">avísanos</a>.</p>'
          f'<div class="tbl-box"><table class="lt"><thead><tr><th>Año</th><th class="tm">Jacinto Licea (1.ª)</th><th class="tm">Segunda división</th></tr></thead><tbody>{trs}</tbody></table></div>'
          '<p class="sub" style="margin-top:6px">Auténticos Tigres ganó siete títulos seguidos, de 2013 a 2019 (el último, con el coach Rolando Piña); el campeón anterior a esa racha fue Pumas CU en 2012. '
          'El de 2023 fue su noveno título de Intermedia y con el tricampeonato de 2025 llegó a diez títulos entre 2013 y 2025. '
          'La segunda división se llamó Conferencia II (en 2018, con un grupo II B Roja) y la categoría, Liga Intermedia «Enrique Estañol Lira»; hoy la segunda división es la Conferencia Mario Borges. '
          'De 2013 a 2018 solo pudimos confirmar el campeón de la primera división, sin el marcador de la final.</p>'
          '<h2 style="font-size:var(--fs-28);margin-top:22px">Antes: las vocacionales del Politécnico</h2><div class="card"><p style="margin:0;line-height:1.65">'
          'En los años setenta y ochenta la Intermedia se jugaba entre conferencias de escuelas. Los Osos Blancos de la Vocacional 10 del IPN fueron una potencia: '
          'con el coach Pedro «Lacandón» Casas ganaron o compartieron el título de su conferencia en 1979, 1980, 1981, 1983 (compartido con la Voca-3 y Búhos de Medicina), '
          '1984, 1986, 1990 y 1991, las dos últimas ante Águilas Blancas, y formaron jugadores para los equipos del IPN en Liga Mayor.</p></div>')
    b += ('<h2 id="debate" style="font-size:var(--fs-28);margin-top:22px">¿Debe seguir la Intermedia?</h2><div class="card">'
          '<p style="margin:0 0 10px;line-height:1.65">Es una de las categorías más discutidas del futbol americano estudiantil. Quienes la quieren fuera dicen que sobra: '
          'que el camino debería ser Juvenil (prepa) y de ahí directo a Liga Mayor (universidad). Quienes la defienden dicen que es la única forma de que los jugadores de '
          '18 a 20 años jueguen partidos de verdad mientras esperan su turno en Liga Mayor. Mientras exista, hay que disfrutarla.</p>'
          '<div class="poll" data-poll="INT-debate" data-q="¿Estás a favor o en contra de la Intermedia?" data-a="SI" data-h="NO" data-na="A favor" data-nh="En contra"></div></div>' + G.POLL_JS)
    b += ('<p class="note">Fuentes: <a href="https://receptor.com.mx/2026/03/11/calendario-intermedia-onefa-2026-2/" rel="noopener">Receptor</a> (formato y edades), '
          '<a href="https://edomex.quadratin.com.mx/ponen-leones-anahuac-en-duda-inicio-de-temporada-en-intermedia-onefa/" rel="noopener">Quadratín Edomex</a> (derecho de ascenso), '
          '<a href="https://onefaoficial.org/noticia/dd45fea4-f14b-4b1c-bf91-2e9dc6e09e18/" rel="noopener">ONEFA</a> (Osos Blancos), '
          '<a href="https://receptor.com.mx/2019/05/10/autenticos-tigres-continua-con-la-hegemonia-logra-el-heptacampeonato-en-intermedia/" rel="noopener">Receptor</a> (racha de Tigres 2013 a 2019 y Pumas CU 2012), '
          '<a href="https://comsoc.udg.mx/noticia/obtienen-leones-negros-subcampeonato-en-onefa" rel="noopener">UdeG</a> (final de 2018), '
          '<a href="https://www.gaceta.unam.mx/tigres-cu-se-corono-invicto/" rel="noopener">Gaceta UNAM</a>, y las notas de cada final enlazadas en la página de cada equipo. '
          'El voto es anónimo: solo guardamos cuántos votos tiene cada opción.</p>' + NOTA)
    w('/intermedia/historia/', page('La Intermedia de la ONEFA: qué es, cómo funciona y campeones', 'Qué es la Intermedia de la ONEFA, cómo funcionan sus dos conferencias (Jacinto Licea y Mario Borges), el derecho de ascenso y la lista de campeones. ¿Estás a favor o en contra?', '/intermedia/historia/', b, [ld]))
    # Cada equipo
    for k, v in TEAMS.items():
        nav, ld = G.crumbs([('Inicio', '/'), ('Intermedia', '/intermedia/'), ('Equipos', '/intermedia/equipos/'), (v[0], None)])
        b = nav + (f'<div class="hero"><img class="badge" src="{v[4]}" alt="Escudo (diseño del sitio) de {e(v[0])}" width="72" height="72" style="width:72px;height:72px;image-rendering:pixelated"><div><h1>{e(v[0])}</h1>'
                   f'<div class="sub" style="margin:4px 0 0">{CONF[v[2]]} · Intermedia ONEFA {SEASON}</div></div></div>')
        import extras as EX
        b += EX.fav_blk(k, 'lmu-fav-int', 'Intermedia')
        mine = [g for g in J if k in (g['h'], g['a'])]
        wl = [g for g in mine if g['fin']]
        gw = sum(1 for g in wl if (g['hs'] > g['as']) == (g['h'] == k))
        b += (f'<div class="facts4 num"><div><b>{gw}-{len(wl) - gw}</b><span>Récord {SEASON}</span></div><div><b>{len(mine)}</b><span>Partidos</span></div>'
              f'<div><b>{sum(1 for g in mine if g["h"] == k)}</b><span>De local</span></div><div><b>{sum(1 for g in mine if g["a"] == k)}</b><span>De visita</span></div></div>')
        facts = [('Conferencia', CONF[v[2]].replace('Conferencia ', '')), ('Estadio', e(home_est(k, True) or '—'))]
        if TITULOS.get(k):
            facts.append(('Títulos registrados', e(titulos_txt(k))))
        if v[5]:
            facts.append(('En Liga Mayor', f'<a href="{v[5][0]}">{e(v[5][1])}</a>'))
        b += ('<h2 style="font-size:var(--fs-28);margin-top:22px">El equipo</h2><div class="card"><dl class="facts">' + ''.join(f'<div><dt>{a}</dt><dd>{x}</dd></div>' for a, x in facts) + '</dl></div>')
        cal = ''
        for g in mine:
            home = g['h'] == k
            o = g['a'] if home else g['h']
            if g['fin']:
                my, ot = (g['hs'], g['as']) if home else (g['as'], g['hs'])
                res = f'{"G" if my > ot else "P"} {my}-{ot}'
            else:
                res = f'<span style="color:var(--muted)">{e(fecha(g))}</span>'
            cal += (f'<tr><td class="pos">S{g["w"]}</td><td class="team"><a href="{path_t(o)}">{"vs" if home else "en"} {e(TEAMS[o][0])}</a>'
                    f'{" <small style=\"color:var(--muted)\">· " + e(g["est"]) + "</small>" if g["est"] else ""}</td><td class="r num">{res}</td></tr>')
        b += (f'<h2 id="calendario" style="font-size:var(--fs-28);margin-top:22px">Calendario y resultados {SEASON}</h2>'
              f'<div class="tbl-box"><table class="cal"><thead><tr><th>Sem</th><th>Rival</th><th>Resultado</th></tr></thead><tbody>{cal}</tbody></table></div>'
              f'<p class="sub" style="margin-top:6px">Después: semifinales {POST[0][1]} y final {POST[1][1]}.</p>')
        if k in HIST:
            tx, src = HIST[k]
            b += (f'<h2 id="historia" style="font-size:var(--fs-28);margin-top:22px">Historia en Intermedia</h2><div class="card"><p style="margin:0;line-height:1.65">{e(tx)}</p>'
                  f'<p class="sub" style="margin:8px 0 0">Fuente: ' + ' · '.join(f'<a href="{u}" rel="noopener">{e(n_)}</a>' for n_, u in src) + ' · <a href="/intermedia/historia/">Historia de la Intermedia →</a></p></div>')
        b += ('<h2 id="roster" style="font-size:var(--fs-28);margin-top:22px">Roster</h2><p class="gm-meta">La ONEFA no publica los rosters de la Intermedia. '
              'Si el equipo publica el suyo lo agregamos con nombre, número y posición.</p>')
        b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Tabla · {CONF[v[2]]}</h2>' + tabla(J, v[2]).split('</h3>', 1)[1]
        b += NOTA
        _og = G.team_og(path_t(k), v[4].split('?')[0], v[0], f'{CONF[v[2]]} · Intermedia {SEASON}', f'{gw}-{len(wl) - gw}', f'Récord {SEASON}',
                        'Arranca el viernes 5 de marzo' if not wl else f'{len(wl)} de {len(mine)} partidos jugados', '', color='#6FA0F2', brand='INTERMEDIA UNOFFICIAL', accent='#6FA0F2')
        w(path_t(k), page(f'{v[0]} · Intermedia ONEFA {SEASON}', f'{v[0]} en la Intermedia ONEFA {SEASON} ({CONF[v[2]]}): calendario, resultados y estadio.', path_t(k), b, [ld], og_img=_og))
    categorias()
    # sitemap
    sp = os.path.join(G.SITE, 'sitemap.xml')
    sm = open(sp, encoding='utf-8').read()
    sm = re.sub(r'<url><loc>' + re.escape(G.URL) + r'/intermedia/[^<]*</loc>.*?</url>\n?', '', sm, flags=re.S)
    today = datetime.date.today().isoformat()
    sm = sm.replace('</urlset>', ''.join(f'<url><loc>{G.URL}{u}</loc><lastmod>{today}</lastmod></url>\n' for u in paths) + '</urlset>')
    open(sp, 'w', encoding='utf-8').write(sm)
    print('Intermedia:', len(TEAMS), 'equipos,', len(J), 'juegos,', sum(1 for x in out if x), 'páginas cambiaron')


if __name__ == '__main__':
    build()
