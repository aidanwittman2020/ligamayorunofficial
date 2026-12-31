#!/usr/bin/env python3
"""Página de la LFA (/lfa/): tabla, juegos, equipos, draft desde la ONEFA e historia del Tazón México.

Lee las pestañas LFA_Equipos y LFA_Juegos de la hoja. Mientras no haya juegos de la temporada nueva,
muestra la tabla final de la temporada anterior. La página también se actualiza sola en el navegador
(marcadores en vivo) leyendo la misma hoja.

Uso: python3 build/lfa.py [--local DIR]

Es la sección "LFA Unofficial" del sitio (mismo dominio, su propio encabezado: ver layout.py). Además de /lfa/
genera una página por equipo (/lfa/equipos/<slug>/) y la del Draft (/lfa/draft/). Los escudos son diseño propio
(build/lfa_logos.py), no los logos oficiales.
"""
import csv, io, json, os, re, sys, html, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as G
import lfa_logos
import lfa_2026
import lfa_hist as H
import avatar as AV
import zlib, unicodedata

e = html.escape
import temporada as _TEMP
SEASON = _TEMP.LFA   # build/data/temporada.json
G.GID.update({'lfa_juegos': 702700001, 'lfa_equipos': 702700002})
G.HEADER = G.HEADER.replace('<a class="on" href="/#tabla">', '<a href="/#tabla">').replace('<a href="/lfa/">', '<a class="on" href="/lfa/">', 1)

COLOR = {'CAU': '#05263D', 'DIN': '#5B2C83', 'GAL': '#1F4FC1', 'MEX': '#B3202A', 'OSO': '#FF4000', 'RAP': '#2E7D32', 'REY': '#1565C0', 'TOR': '#A31F24', 'MAK': '#0E3B66', 'PAN': '#141416'}
SHORT = {'CAU': 'Caudillos', 'DIN': 'Dinos', 'GAL': 'Gallos Negros', 'MEX': 'Mexicas', 'OSO': 'Osos', 'RAP': 'Raptors', 'REY': 'Reyes', 'TOR': 'Toros', 'MAK': 'Makos', 'PAN': 'Panteras'}
TSLUG = {'CAU': 'caudillos-chihuahua', 'DIN': 'dinos-saltillo', 'GAL': 'gallos-negros-queretaro', 'MEX': 'mexicas-cdmx', 'OSO': 'osos-monterrey',
         'RAP': 'raptors-valle-de-mexico', 'REY': 'reyes-jalisco', 'TOR': 'toros-edomex', 'MAK': 'makos-cancun', 'PAN': 'panteras-cdmx'}
# primera temporada en la LFA (solo las que tenemos confirmadas)
DEBUT = {'CAU': 2023, 'RAP': 2016, 'MEX': 2016, 'DIN': 2017, 'REY': 2022, 'GAL': 2022, 'OSO': 2025, 'TOR': 2027, 'MAK': 2027, 'PAN': 2027}
# Tazón México: nombre con que aparece el equipo en TAZON
TZN = {'CAU': ('Caudillos',), 'MEX': ('Mexicas',), 'OSO': ('Osos', 'Fundidores'), 'RAP': ('Raptors',), 'DIN': ('Dinos',), 'GAL': ('Gallos Negros',), 'REY': ('Reyes',)}
NOTE = {'OSO': 'Antes se llamaban Fundidores de Monterrey (campeones del Tazón México V, 2022).',
        'GAL': 'Estrenan imagen para 2027 y su head coach es Marco Martos (presentado en noviembre de 2026), que viene de dirigir a los Arcángeles de Puebla. En 2026 los dirigió Raúl Herrera, tras la salida de Carlos Strevel en abril. Su primer refuerzo para 2027 es el liniero Abraham Chacón, exBurros Blancos y primera selección global del Draft 2025.',
        'TOR': 'Equipo de expansión presentado el 11 de noviembre de 2026. Sus dueños son Fernando Fonseca y Federico Arreola; su primer refuerzo es el liniero dominicano Bayron Matos, con experiencia en la NFL. Entrenará y jugará como local en el Estadio Borregos Santa Fe, del Tec de Monterrey, Campus Santa Fe (Ciudad de México), con capacidad para 3,000 personas.',
        'MAK': 'Equipo de expansión presentado el 27 de noviembre de 2026 en Cancún. Dueño: Rodrigo Chapur; gerente general: Rogelio Martínez. Jugará los sábados a las 19:00 en el Coliseo Maya de la Universidad Anáhuac Cancún. Su head coach, Jorge Jiménez Aréchiga, también dirige a los Leones Anáhuac Cancún de la ONEFA.'}
EXP = ['TOR', 'MAK', 'PAN']  # expansión 2027
NOTE['PAN'] = ('Décimo equipo de la LFA y tercero de expansión para 2027, con sede en la Ciudad de México. La LFA lo presentó oficialmente el 5 de diciembre de 2026; '
               'sus colores son negro, blanco y verde lima. Su head coach es Edmundo «Mundo» Reyes, exentrenador de Auténticos Tigres y con larga trayectoria en Borregos Monterrey, '
               'que en 2022 llevó a los Parrilleros de Monterrey (FAM) a un récord de 6-2 y al subcampeonato; será su primera temporada como head coach en la LFA. '
               'Su primer tryout fue el 4 de diciembre en el campo de los Redskins, en Lomas Verdes, con Raúl Rivera y Carlos Altamirano en el staff. Estadio: por anunciar.')
DRAFT_DATE = ('2026-12-07T18:00:00-06:00', '7 de diciembre de 2026, 18:00 h, hora del centro de México')
DRAFT_TV = ('YouTube de la LFA', 'https://www.youtube.com/@lfa_mex')
DRAFT_SEDE = 'Foro Total Play, Ciudad de México'
DRAFT_RANGO = 'del 7 al 9 de diciembre de 2026'   # fase 1 presencial (7), fase 2 virtual (8) y fase 3 de expansión (9)
DRAFT_OVER = datetime.datetime.now(datetime.timezone.utc) > datetime.datetime.fromisoformat('2026-12-10T00:00:00-06:00')
# Equipos con una selección extra por cambios (ronda en la que tienen dos)
EXTRA = {'MEX': 1, 'CAU': 2, 'RAP': 3}
# De dónde viene cada selección extra (número de selección → equipo que la cedió), según las publicaciones de la LFA
# del 12, 16 y 26 de noviembre de 2026. Los cambios de las rondas 4 a 9 de esas publicaciones ya no aplican: el Draft quedó en 3 rondas.
TRADE_POR = {1: 'Shelton Eppler (QB)', 2: 'Axel Montini (RB)', 14: 'Joseph Cortés (DL)', 23: 'su 3.ª ronda del próximo Draft (Osos la había recibido de Toros)', 31: 'Carlos Gómez (DE)', 65: 'Elías Montini (LB)'}
TRADE_TAG = '<b style="background:#C2342B;color:#fff;font-size:var(--fs-11);letter-spacing:.06em;padding:1px 5px;border-radius:3px;margin-right:4px">TRADE</b>'
VIA = {1: 'TOR', 2: 'MAK', 8: 'DIN', 14: 'MEX', 18: 'DIN', 22: 'PAN', 23: 'OSO', 26: 'GAL', 30: 'OSO', 31: 'CAU', 65: 'MAK'}
# Necesidades de cada equipo rumbo al Draft, publicadas por la LFA (12, 16 y 26 de noviembre de 2026).
# (urgente, poner atención, puede esperar): (área, posiciones). Toros, Makos y Panteras no las publicaron.
NEEDS = {'MEX': (('Ofensiva', '1 QB titular y 1 QB suplente'), ('Defensa contra la carrera', '1 LB'), ('Línea ofensiva', '1 OL y 1 RB')),
         'GAL': (('Ataque aéreo', 'WR'), ('Línea ofensiva', 'OT'), ('Ofensiva y equipos especiales', '1 QB y 1 K')),
         'REY': (('Cobertura', '1 CB y 1 S'), ('Ofensiva', '1 WR'), ('Equipos especiales', 'K')),
         'RAP': (('Línea defensiva', '1 ED y 1 DT'), ('Equipos especiales', 'K'), ('Línea ofensiva', '2 OL y 1 RB')),
         'DIN': (('Línea ofensiva', '2 a 3 OL'), ('Secundaria', 'CB y S'), ('Ofensiva', '1 QB')),
         'OSO': (('Línea defensiva', '3 DL'), ('Secundaria', '1 CB'), ('Protección al QB', '2 OL')),
         'CAU': (('Línea ofensiva', 'OT y OG'), ('Secundaria', 'CB'), ('Ofensiva y equipos especiales', '1 QB y 1 K'))}
NEED_T = ('Urgente', 'Poner atención', 'Puede esperar')
NEED_SRC = 'publicaciones de la LFA del 12, 16 y 26 de noviembre de 2026'


def needs_html(k, short=False):
    n = NEEDS.get(k)
    if not n:
        return ''
    return ''.join(f'<div style="margin:2px 0"><b>{t}:</b> {e(pos)} <span style="color:var(--muted)">({e(area[:1].lower() + area[1:])})</span></div>' for t, (area, pos) in zip(NEED_T, n))
SEASON_START = _TEMP.LFA_INICIO
COACH_NAMES = {'/coaches/jorge-arechiga/': ('Jorge Jiménez Aréchiga', 'Jorge Aréchiga'), '/coaches/jorge-valdez/': ('Jorge Valdez',), '/coaches/federico-landeros/': ('Federico Landeros',), '/coaches/horacio-garcia/': ('Horacio García',)}
COACH = {'MAK': '/coaches/jorge-arechiga/', 'OSO': '/coaches/jorge-valdez/', 'CAU': '/coaches/federico-landeros/', 'RAP': '/coaches/horacio-garcia/', 'TOR': '/coaches/simon-hernandez-palacios/'}
PREV = {'season': 2026, 'note': 'Temporada regular 2026 (7 equipos). Desempate: duelo directo.',
        'table': [['CAU', 5, 1, 187, 91], ['OSO', 5, 1, 169, 102], ['DIN', 4, 2, 159, 127], ['RAP', 3, 3, 145, 158],
                  ['REY', 2, 4, 117, 119], ['GAL', 1, 5, 89, 158], ['MEX', 1, 5, 76, 187]],
        'playoffs': [['Semifinal', '30 may 2026', 'RAP', 22, 25, 'CAU'], ['Semifinal', '30 may 2026', 'DIN', 5, 33, 'OSO'],
                     ['Tazón México IX', '7 jun 2026', 'OSO', 12, 24, 'CAU']]}
TAZON = [('I', 2016, 'Mayas', '29-13', 'Raptors', 'CDMX'), ('II', 2017, 'Mayas', '24-18', 'Dinos', 'CDMX'),
         ('III', 2018, 'Mexicas', '17-0', 'Raptors', 'CDMX'), ('IV', 2019, 'Condors', '20-16', 'Raptors', 'CDMX'),
         ('V', 2022, 'Fundidores', '18-14', 'Gallos Negros', 'Tijuana'), ('VI', 2023, 'Caudillos', '10-0', 'Dinos', 'Chihuahua'),
         ('VII', 2024, 'Caudillos', '34-14', 'Raptors', 'Querétaro'), ('VIII', 2025, 'Mexicas', '13-12', 'Osos', 'Puebla'),
         ('IX', 2026, 'Caudillos', '24-12', 'Osos', 'Chihuahua')]
DRAFT = [(1, 'REY', 'Joseph Cortés', 'DL', 'Borregos Puebla', 'borregos-puebla'), (2, 'GAL', 'Roberto Villalón', 'OL', 'Aztecas UDLAP', 'aztecas-udlap'),
         (3, 'RAP', 'Daniel Díaz', 'WR', 'Linces UVM', 'linces-uvm'), (4, 'DIN', 'Steven Zambrano', 'OL', 'Borregos Monterrey', 'borregos-monterrey'),
         (5, 'CAU', 'Alonso Meraz', 'DB', 'Borregos CEM', 'borregos-cem'), (6, 'OSO', 'Pablo Treviño', 'DE', 'Auténticos Tigres', 'autenticos-tigres'),
         (7, 'MEX', 'Jonathan Castañeda', 'WR', 'Borregos CEM', 'borregos-cem')]

CSS = '''<style>
.lch{display:inline-grid;place-items:center;width:32px;height:32px;border-radius:4px;color:#fff;font-family:var(--display);font-weight:800;font-size:var(--fs-14);letter-spacing:.02em;flex:none}
.lt{width:100%;border-collapse:collapse;background:var(--surface);border:1px solid var(--line);border-radius:4px;overflow:hidden;font-variant-numeric:tabular-nums}
.lt th,.lt td{padding:8px 6px;border-bottom:1px solid var(--line);font-size:var(--fs-14);text-align:right}
.lt th{font-family:var(--display);font-size:var(--fs-12);letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}
.lt td.tm,.lt th.tm{text-align:left}.lt td.tm div{display:flex;align-items:center;gap:8px;font-weight:600}
.lt tr.q td{background:color-mix(in srgb,var(--good) 7%,transparent)}
.lg{display:grid;gap:8px}
.lgm{display:grid;grid-template-columns:1fr auto;gap:4px 10px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:10px 12px}
.lgm .m{grid-column:1/-1;display:flex;justify-content:space-between;font-size:var(--fs-12);color:var(--muted);font-family:var(--display);letter-spacing:.05em;text-transform:uppercase}
.lgm .r{display:flex;align-items:center;gap:8px;font-weight:600}.lgm .r.l,.lgm .s.l{opacity:.55}
.lgm .s{font-family:var(--display);font-weight:800;font-size:var(--fs-28);text-align:right}
.lgm .live{color:var(--bad);font-weight:700}
.tcs{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:8px}
.tc{background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:12px;display:grid;grid-template-columns:auto 1fr;gap:4px 10px}
.tc b{font-size:var(--fs-16)}.tc dl{grid-column:1/-1;margin:6px 0 0;display:grid;grid-template-columns:auto 1fr;gap:2px 10px;font-size:var(--fs-14)}
.tc dt{color:var(--muted)}.tc dd{margin:0}
.tc.tbd{border-style:dashed;color:var(--muted)}
.note{font-size:var(--fs-12);color:var(--muted);margin-top:10px}
section.hero{display:block;margin:8px 0 22px}
.htabs{position:sticky;top:calc(env(safe-area-inset-top,0px) + 50px);z-index:3;display:flex;overflow-x:auto;scrollbar-width:none;background:var(--bg);border-bottom:1px solid var(--line);margin:14px 0 4px}.htabs::-webkit-scrollbar{display:none}
.htabs a{flex:none;font-family:var(--display);font-weight:700;font-size:var(--fs-16);letter-spacing:.04em;text-transform:uppercase;text-decoration:none;color:var(--muted);padding:10px 12px;border-bottom:3px solid transparent}.htabs a[aria-current="page"]{color:var(--ink);border-bottom-color:var(--accent)}
.hsec[hidden]{display:none}
.tl{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:10px}.tl li{display:grid;grid-template-columns:110px 1fr;gap:12px;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:12px}
.tl .y{font-family:var(--display);font-weight:800;font-size:var(--fs-20);color:var(--accent);line-height:1.1}.tl b{font-size:var(--fs-16)}.tl p{margin:4px 0 0;color:var(--muted);font-size:var(--fs-14);line-height:1.5}
.ficha{margin:8px 0 0;background:var(--surface);border:1px solid var(--line);border-radius:4px}.ficha div{display:grid;grid-template-columns:220px 1fr;gap:12px;padding:11px 14px;border-bottom:1px solid var(--line)}.ficha div:last-child{border-bottom:0}
.ficha dt{font-family:var(--display);font-weight:700;font-size:var(--fs-12);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);padding-top:2px}.ficha dd{margin:0;font-weight:600;line-height:1.45}
table.hist{width:100%;border-collapse:collapse;background:var(--surface);border:1px solid var(--line)}table.hist th{font-family:var(--display);font-size:var(--fs-12);letter-spacing:.05em;text-transform:uppercase;color:var(--muted);text-align:center;padding:9px 8px;border-bottom:1px solid var(--line)}
table.hist th.tl-l{text-align:left}table.hist td{padding:9px 8px;border-bottom:1px solid var(--line);vertical-align:middle;text-align:left}table.hist td.pos{font-family:var(--display);font-weight:700;font-size:var(--fs-16);color:var(--muted);text-align:center;width:56px}
table.hist td.r{text-align:center;font-family:var(--display);font-size:var(--fs-16);white-space:nowrap}table.hist .tname{display:flex;align-items:center;gap:8px;font-weight:600}table.hist .tname a{color:var(--ink);text-decoration:none}table.hist .tname a:hover{color:var(--accent)}
table.hist .nob{width:28px;height:28px;border-radius:4px;background:var(--line);flex:none}table.hist .nt{font-size:var(--fs-12);color:var(--muted);margin:2px 0 0 36px}table.hist td.ru{font-size:var(--fs-14);color:var(--muted)}
.hart{max-width:760px}.hart h2{font-size:var(--fs-28);margin:22px 0 6px}.hart p{font-size:var(--fs-16);line-height:1.65;margin:0 0 12px}.lh td{white-space:normal!important;vertical-align:top;padding:10px 12px}.lh td:first-child{width:34%}table.hist td.hm2{font-size:var(--fs-14);color:var(--muted);white-space:normal}
@media (max-width:760px){.tl{grid-template-columns:1fr}.tl li{grid-template-columns:1fr;gap:4px}.ficha div{grid-template-columns:1fr;gap:2px}}
@media (max-width:480px){table.hist .hm{display:none}}
@media (max-width:480px){.lt .hm{display:none}.lt th,.lt td{padding:8px 4px;font-size:var(--fs-14)}.lt .lch{width:28px;height:28px;font-size:var(--fs-12)}}
</style>'''


def chip(k, name=''):
    if k in lfa_logos.LOGOS:
        return f'<img class="lch" src="/img/lfa/{k}.png" width="32" height="32" alt="" title="{e(name)}" style="image-rendering:pixelated">'
    return f'<span class="lch" style="background:{G.ink_pair(COLOR.get(k, "#555"))[0]};color:{G.ink_pair(COLOR.get(k, "#555"))[1]}" title="{e(name)}">{e(k)}</span>'


# Hoja propia de la LFA (separada de la de Liga Mayor): «LFA Unofficial · Datos» en el Drive de Aidan.
LFA_SHEET = '1NbdADvPx9mehvk-lrPc8s0jgdBpNHnpQispG9oXSX7g'
GVIZ = 'https://docs.google.com/spreadsheets/d/' + LFA_SHEET + '/gviz/tq?tqx=out:csv&sheet='
TAB = {'lfa_equipos': 'Equipos', 'lfa_juegos': 'Juegos', 'lfa_draft': 'Draft_2027', 'lfa_movs': 'Movimientos'}


def fetch_lfa(n, local):
    """Lee una pestaña de la hoja de la LFA; si la hoja todavía no es pública, usa la de Liga Mayor (pestañas LFA_...)."""
    if local:
        fp = os.path.join(local, n + '.csv')
        if os.path.exists(fp):
            return open(fp, encoding='utf-8').read()
    else:
        try:
            import urllib.request, urllib.parse
            t = urllib.request.urlopen(GVIZ + urllib.parse.quote(TAB[n]) + '&headers=1', timeout=20).read().decode('utf-8')
            if t.lstrip().startswith('"') or ',' in t.split('\n')[0]:
                if '<html' not in t[:200].lower():
                    return t
        except Exception as ex:
            print('LFA: hoja propia no disponible (' + n + '):', ex)
    return G.fetch(n, local) if n in ('lfa_equipos', 'lfa_juegos') else ''


def load_movs(local):
    """Firmas, trades y bajas desde la pestaña Movimientos, del más reciente al más viejo."""
    try:
        R = [r for r in csv.reader(io.StringIO(fetch_lfa('lfa_movs', local))) if any(x.strip() for x in r)]
    except Exception as ex:
        print('LFA: no se pudo leer Movimientos', ex)
        return []
    if not R:
        return []
    H = [G.norm(h) for h in R[0]]
    out = [{h: (r[i].strip() if i < len(r) else '') for i, h in enumerate(H)} for r in R[1:]]
    out = [m for m in out if m.get('jugador')]
    return sorted(out, key=lambda m: m.get('fecha', ''), reverse=True)


MOVS = []
MOV_COLOR = {'trade': '#C2342B', 'firma': '#2563eb', 'baja': '#6B7280', 'renovacion': '#7a5af8', 'retiro': '#3F3F46'}   # LFA en rojo: el trade usa el acento; la baja va en gris (lo negativo no va en rojo)
MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']


def fuente_corta(f):
    """Nota de fuentes del perfil: la fuente principal y, si hay más, «rosters» en general."""
    seg = [x.strip() for x in (f or '').split(';') if x.strip()]
    if not seg:
        return 'Fuente: anuncio del equipo.'
    pri = re.sub(r'\s*\((?:Instagram|redes sociales)\)', '', seg[0]).strip()
    pri = pri if re.search(r'MexFBA|Draft|Presentación|comunicado', pri) else f'cuenta oficial de {pri} en Instagram'
    return 'Fuente: ' + e(pri) + ('; medidas y trayectoria: rosters universitarios y profesionales' if any(re.search(r'medidas|trayectoria|procedencia', x) for x in seg[1:]) else '') + '.'


def movs_cuenta(M):
    """«53 firmas, 16 renovaciones, 9 trades y 1 baja»: el recuento sale siempre de la hoja, solo con los tipos que hay."""
    from collections import Counter
    C = Counter(G.norm(m.get('tipo', '')) for m in M)
    T = [('firma', 'firma', 'firmas'), ('renovacion', 'renovación', 'renovaciones'), ('trade', 'trade', 'trades'), ('baja', 'baja', 'bajas'), ('retiro', 'retiro', 'retiros')]
    L = [f'{C[k]} {uno if C[k] == 1 else varios}' for k, uno, varios in T if C[k]]
    return (', '.join(L[:-1]) + ' y ' + L[-1]) if len(L) > 1 else (L[0] if L else 'Sin movimientos todavía')


def mov_fecha(f):
    m_ = re.match(r'(\d{4})-(\d{2})-(\d{2})', f or '')
    return f'{int(m_.group(3))} {MESES[int(m_.group(2)) - 1]} {m_.group(1)}' if m_ else e(f or '')


def mov_lado(x):
    k = (x or '').strip().upper()
    if k in SHORT:
        return f'<a href="{team_path(k)}" style="display:inline-flex;gap:6px;align-items:center;color:inherit;text-decoration:none">{chip(k, SHORT[k])}{e(SHORT[k])}</a>'
    return e(x or '—')


def movs_html(M, k=None, lado=None, colors=None, head='Jugador', fuente=False):
    """Tabla de movimientos (todos, o solo los de un equipo). La usan la LFA y /movimientos/ de la ONEFA:
    lado(clave) dibuja el equipo; colors, el color de cada tipo; fuente=True agrega «Fuente» con link debajo del nombre."""
    lado = lado or mov_lado
    colors = colors or MOV_COLOR
    M = [m for m in M if not k or k in (m.get('de', '').upper(), m.get('a', '').upper())]
    if not M:
        return ''
    rows = ''
    for m in M:
        t = m.get('tipo', '')
        tag = (f'<b style="background:{colors.get(G.norm(t), "#555")};color:#fff;font-size:var(--fs-11);letter-spacing:.06em;padding:1px 5px;border-radius:3px">{e(t.upper())}</b>' if t else '')
        med = ' · '.join(x for x in (m.get('estatura', ''), m.get('peso', '')) if x)
        sub = ' · '.join(e(x) for x in (m.get('procedencia', ''), m.get('detalle', '')) if x)
        src_ = (f'Fuente: <a href="{e(m["link"])}" rel="noopener" style="color:inherit">{e(m.get("fuente") or "link")}</a>' if m.get('link') else e(m.get('fuente', ''))) if fuente else ''
        sub2 = ' · '.join(x for x in (sub, e(med), src_) if x)
        rows += (f'<tr><td class="mvd">{mov_fecha(m.get("fecha"))}</td><td class="mvk">{tag}</td>'
                 f'<td class="mvj"><b>{f'<a href="{m["url"]}" style="color:inherit">{e(m["jugador"])}</a>' if m.get("url") else e(m["jugador"])}</b> <small style="color:var(--muted)">{e(m.get("posicion", ""))}</small>'
                 + (f'<div class="mvs">{sub2}</div>' if sub2 else '') + '</td>'
                 f'<td class="mvm"><span>{lado(m.get("de"))}</span><span class="mva" aria-label="a">→</span><span>{lado(m.get("a"))}</span></td></tr>')
    cards = ''
    for m in M:
        t = m.get('tipo', '')
        tag = (f'<b style="background:{colors.get(G.norm(t), "#555")};color:#fff;font-size:var(--fs-11);letter-spacing:.06em;padding:1px 5px;border-radius:3px">{e(t.upper())}</b>' if t else '')
        sub = ' · '.join(e(x) for x in (m.get('procedencia', ''), m.get('detalle', '')) if x)
        nm = f'<a href="{m["url"]}" style="color:inherit">{e(m["jugador"])}</a>' if m.get('url') else e(m['jugador'])
        cards += (f'<li><div class="mvc-1"><b>{nm}</b> <small>{e(m.get("posicion", ""))}</small> <span aria-hidden="true">→</span> {lado(m.get("a"))}</div>'
                  f'<div class="mvc-2">{tag} {mov_fecha(m.get("fecha"))}' + (f' · de {lado(m.get("de"))}' if (m.get('de') or '').strip() and (fuente or (m.get('de') or '').strip().upper() in SHORT) else '') + '</div>'
                  + (f'<div class="mvc-3">{sub}</div>' if sub else '')
                  + (f'<div class="mvc-3">Fuente: <a href="{e(m["link"])}" rel="noopener" style="color:inherit">{e(m.get("fuente") or "link")}</a></div>' if fuente and m.get('link') else '') + '</li>')
    css = ('<style>.mvc{display:none;list-style:none;margin:0;padding:0;border:1px solid var(--line);border-radius:4px;background:var(--surface)}'
           '.mvc li{padding:10px 12px;border-top:1px solid var(--line);display:grid;gap:4px}.mvc li:first-child{border-top:0}'
           '.mvc-1{display:flex;flex-wrap:wrap;gap:4px 6px;align-items:center;font-size:var(--fs-16)}.mvc-1 small{color:var(--muted)}.mvc-1 img{width:22px;height:22px}'
           '.mvc-2{display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center;font-size:var(--fs-12);color:var(--muted)}.mvc-2 img{width:18px;height:18px}.mvc-2 a{color:var(--muted)!important}'
           '.mvc-3{font-size:var(--fs-12);color:var(--muted)}@media (max-width:640px){.mvt{display:none}.mvc{display:block}}'
           # tabla compacta: 4 columnas que caben en el recuadro, sin barra horizontal
           '.mvt{overflow-x:visible}.mvt .lt{table-layout:auto}.mvt .lt td,.mvt .lt th{text-align:left;vertical-align:middle;padding:8px 10px}'
           '.mvt .mvd{white-space:nowrap;color:var(--muted);font-size:var(--fs-14)}.mvt .mvk{white-space:nowrap}'
           '.mvt .mvj{font-size:var(--fs-14)}.mvt .mvs{font-size:var(--fs-12);font-weight:400;color:var(--muted);white-space:normal;margin-top:2px}'
           '.mvt .mvm{white-space:nowrap}.mvt .mvm>span{display:inline-flex;align-items:center;vertical-align:middle}.mvt .mva{margin:0 8px;color:var(--muted)}'
           '.mvt .lch{width:24px;height:24px}</style>')
    return (css + f'<ul class="mvc">{cards}</ul><div class="tbl-box mvt"><table class="lt"><thead><tr><th>Fecha</th><th>Tipo</th><th>{head}</th><th>De → A</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')


def load_draft(local):
    """Selecciones del Draft desde la pestaña Draft_2027: [{pick, ronda, k, jugador, pos, onefa}] (solo los renglones con jugador)."""
    try:
        R = [r for r in csv.reader(io.StringIO(fetch_lfa('lfa_draft', local))) if any(x.strip() for x in r)]
    except Exception as ex:
        print('LFA: no se pudo leer el Draft', ex)
        return []
    if not R:
        return []
    H = [G.norm(h) for h in R[0]]
    out = []
    for r in R[1:]:
        d = {h: (r[i].strip() if i < len(r) else '') for i, h in enumerate(H)}
        if d.get('pick', '').isdigit():
            out.append({'pick': int(d['pick']), 'ronda': d.get('ronda', ''), 'k': d.get('clave equipo', '').upper(), 'jugador': d.get('jugador', ''),
                        'pos': d.get('posicion', ''), 'onefa': onefa_canon(d.get('equipo onefa', ''))[0], 'onefa_url': onefa_canon(d.get('equipo onefa', ''))[1], 'nota': d.get('notas', ''),
                        'h': d.get('estatura', '').replace('m', '').strip(), 'w': d.get('peso', '').lower().replace('kg', '').strip()})
    return out


def load(local):
    def rows(n):
        try:
            R = [r for r in csv.reader(io.StringIO(fetch_lfa(n, local))) if any(x.strip() for x in r)]
        except Exception as ex:
            print('No se pudo leer', n, ex)
            sys.exit(0)
        if not R:
            return []
        H = [G.norm(h) for h in R[0]]
        return [{h: (r[i].strip() if i < len(r) else '') for i, h in enumerate(H)} for r in R[1:]]
    teams = [t for t in rows('lfa_equipos') if t.get('clave')]
    games = []
    for r in rows('lfa_juegos'):
        a, h = r.get('visitante', '').upper(), r.get('local', '').upper()
        if not a or not h:
            continue
        games.append({'r': r.get('ronda', '').upper().replace('SEMANA', '').strip(), 'd': r.get('fecha', ''), 't': r.get('hora', ''), 'a': a, 'h': h,
                      'as': G.num(r.get('pts visitante')), 'hs': G.num(r.get('pts local')), 'e': G.norm(r.get('estado')), 'det': r.get('detalle', '')})
    api_fill(games)
    return teams, games


MES_N = {'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'ago': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12}
API_RES = {}   # 'VIS-LOC-mes-día' -> [pts visita, pts local, estado] de stats.lfa.mx, para el JS del navegador


def api_key(a, h, fecha):
    m = re.search(r'(\d{1,2})\s+([a-z]{3})', G.norm(fecha or ''))
    return f'{a}-{h}-{MES_N.get(m.group(2), 0)}-{int(m.group(1))}' if m else f'{a}-{h}'


def api_fill(games):
    """Marcadores de stats.lfa.mx (data/lfa_api_<temporada>.json, lo baja lfa_api.py) para los juegos que la hoja
    todavía no tiene. Lo que esté escrito en la hoja manda: aquí solo se llenan juegos sin marcador."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', f'lfa_api_{SEASON}.json')
    if not os.path.exists(p):
        return
    try:
        d = json.load(open(p, encoding='utf-8'))
    except ValueError:
        return
    ab = lambda x: {'GAN': 'GAL'}.get((x or '').upper(), (x or '').upper())
    for x in d.get('games', []):
        st = (x.get('status') or '').upper()
        if not st or x.get('away_score') in (None, '') or x.get('home_score') in (None, ''):
            continue
        dt = (x.get('game_date') or '')[:10]
        k = f'{ab(x.get("away_team_abbr"))}-{ab(x.get("home_team_abbr"))}-{int(dt[5:7])}-{int(dt[8:10])}' if len(dt) == 10 else ''
        if k:
            API_RES[k] = [int(x['away_score']), int(x['home_score']), 'final' if st == 'FINAL' else 'en vivo']
    n = 0
    for g in games:
        k = api_key(g['a'], g['h'], g['d'])
        if k in API_RES and (g['as'] is None or g['hs'] is None) and g['e'] != 'final':
            g['as'], g['hs'], g['e'] = API_RES[k]
            n += 1
    if n:
        print(f'LFA: {n} marcadores tomados de stats.lfa.mx')


JS = r'''<script>
const LFA_B='https://docs.google.com/spreadsheets/d/e/2PACX-1vQNVclYf7g5WHDSejO-E_1xVXBF-KC__RWAbeSLafpfFK-5fxjCE2JegKDDBVnqalEEV97cBnF1PMzU/pub?single=true&output=csv&gid=';
const COLOR=__COLOR__,PREV=__PREV__,API_RES=__APIRES__;let TEAMS=__TEAMS__,GAMES=__GAMES__;
const MES={ene:1,feb:2,mar:3,abr:4,may:5,jun:6,jul:7,ago:8,sep:9,oct:10,nov:11,dic:12};
function apiFill(G){G.forEach(g=>{const m=(g.d||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().match(/(\d{1,2})\s+([a-z]{3})/);const v=m&&API_RES[g.a+'-'+g.h+'-'+(MES[m[2]]||0)+'-'+(+m[1])];
  if(v&&(g.as===null||g.hs===null)&&g.e!=='final'){g.as=v[0];g.hs=v[1];g.e=v[2]}});return G}
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const nm=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').trim().toLowerCase();
const tn=k=>(TEAMS.find(t=>t.clave===k)||{equipo:k}).equipo;
const LOGO=__LOGO__,chip=k=>LOGO.includes(k)?`<img class="lch" src="/img/lfa/${k}.png" width="32" height="32" alt="" style="image-rendering:pixelated">`:`<span class="lch" style="background:${COLOR[k]||'#555'}">${esc(k)}</span>`;
function csv(t){return t.split(/\r?\n/).filter(l=>l.trim()).map(l=>{const o=[];let f='',q=false;for(let i=0;i<l.length;i++){const c=l[i];if(q){if(c=='"'){if(l[i+1]=='"'){f+='"';i++}else q=false}else f+=c}else if(c=='"')q=true;else if(c==','){o.push(f);f=''}else f+=c}o.push(f);return o})}
const fin=g=>g.e==='final'&&g.as!==null&&g.hs!==null,live=g=>/vivo/.test(g.e);
const RN={SF:'Semifinal',F:'Tazón México'};
function table(){const reg=GAMES.filter(g=>/^\d+$/.test(g.r)&&fin(g));if(!reg.length)return null;
  const T={};TEAMS.forEach(t=>T[t.clave]={k:t.clave,w:0,l:0,pf:0,pa:0});
  reg.forEach(g=>{const A=T[g.a],H=T[g.h];if(!A||!H)return;A.pf+=g.as;A.pa+=g.hs;H.pf+=g.hs;H.pa+=g.as;if(g.as>g.hs){A.w++;H.l++}else if(g.hs>g.as){H.w++;A.l++}});
  const rows=Object.values(T);
  const h2h=(x,grp)=>reg.filter(g=>grp.includes(g.a)&&grp.includes(g.h)&&(g.a===x||g.h===x)).reduce((s,g)=>s+((g.a===x?g.as>g.hs:g.hs>g.as)?1:0),0);
  rows.sort((a,b)=>b.w-a.w||a.l-b.l);const out=[];for(let i=0;i<rows.length;){let j=i;while(j<rows.length&&rows[j].w===rows[i].w&&rows[j].l===rows[i].l)j++;const grp=rows.slice(i,j).map(r=>r.k);out.push(...rows.slice(i,j).sort((a,b)=>h2h(b.k,grp)-h2h(a.k,grp)||a.pa-b.pa));i=j}return out}
function renderTabla(){const el=document.getElementById('l-tabla');if(!el)return;const t=table();
  const rows=t?t.map(r=>[r.k,r.w,r.l,r.pf,r.pa]):PREV.table;
  el.innerHTML=`<p class="gm-meta">${t?'Temporada '+__SEASON__+' · playoffs: __PO_TXT__.':esc(PREV.note)+' La tabla '+__SEASON__+' aparece aquí con el primer resultado.'}</p><div class="tbl-box"><table class="lt"><thead><tr><th>#</th><th class="tm">Equipo</th><th>G-P</th><th class="hm">PF</th><th class="hm">PC</th><th>Dif</th></tr></thead><tbody>${rows.map((r,i)=>`<tr><td>${i+1}</td><td class="tm"><div>${chip(r[0])}${esc(tn(r[0]))}</div></td><td>${r[1]}-${r[2]}</td><td class="hm">${r[3]}</td><td class="hm">${r[4]}</td><td>${r[3]-r[4]>0?'+':''}${r[3]-r[4]}</td></tr>`).join('')}</tbody></table></div>`}
function gm(g){const f=fin(g),lv=live(g),p=f||lv,aw=f&&g.as>g.hs,hw=f&&g.hs>g.as;
  return`<div class="lgm"><div class="m"><span>${RN[g.r]||'Semana '+esc(g.r)}${g.d?' · '+esc(g.d):''}</span><span class="${lv?'live':''}">${lv?'● En vivo'+(g.det?' · '+esc(g.det):''):f?'Final':esc((g.t?g.t+' h':'')+(g.det?(g.t?' · ':'')+g.det:''))}</span></div>
  <div class="r ${f&&!aw?'l':''}">${chip(g.a)}${esc(tn(g.a))}</div><div class="s ${f&&!aw?'l':''}">${p?(g.as??0):''}</div><div class="r ${f&&!hw?'l':''}">${chip(g.h)}${esc(tn(g.h))}</div><div class="s ${f&&!hw?'l':''}">${p?(g.hs??0):''}</div></div>`}
function renderJuegos(){const el=document.getElementById('l-juegos');if(!el)return;
  if(!GAMES.length)return;
  const rs=[...new Set(GAMES.map(g=>g.r))],pend=rs.filter(r=>GAMES.some(g=>g.r===r&&!fin(g))),r=pend.length?pend[0]:rs[rs.length-1];
  el.innerHTML=`<h3 style="margin-top:12px">${RN[r]||'Semana '+esc(r)}</h3><div class="lg">${GAMES.filter(g=>g.r===r).map(gm).join('')}</div><p class="sub" style="margin-top:8px"><a href="/lfa/juegos/">Calendario completo de la temporada →</a></p>`}
async function loadLFA(){try{const [j,t]=await Promise.all([702700001,702700002].map(g=>fetch(LFA_B+g+'&t='+Date.now(),{cache:'no-store'}).then(r=>r.ok?r.text():'')));
  if(t){const R=csv(t),H=R.shift().map(nm);const ts=R.map(r=>Object.fromEntries(H.map((h,i)=>[h,(r[i]||'').trim()]))).filter(x=>x.clave);if(ts.length)TEAMS=ts}
  if(j){const R=csv(j),H=R.shift().map(nm),c=n=>H.indexOf(n),n2=x=>{x=String(x||'').trim();return x===''||isNaN(+x)?null:+x};
    GAMES=R.map(r=>({r:(r[c('ronda')]||'').trim().toUpperCase().replace(/^S(EMANA)?\s*(?=\d)/,''),d:(r[c('fecha')]||'').trim(),t:(r[c('hora')]||'').trim(),a:(r[c('visitante')]||'').trim().toUpperCase(),h:(r[c('local')]||'').trim().toUpperCase(),as:n2(r[c('pts visitante')]),hs:n2(r[c('pts local')]),e:nm(r[c('estado')]),det:(r[c('detalle')]||'').trim()})).filter(g=>g.a&&g.h);apiFill(GAMES)}
  }catch(e){}renderTabla();renderJuegos()}
renderTabla();renderJuegos();loadLFA();(function tick(){setTimeout(()=>loadLFA().finally(tick),GAMES.some(live)?20000:60000)})();
</script>'''


BRAND = ' | LFA Unofficial'
PCSS = """<style>
.lh{display:flex;gap:14px;align-items:center;margin:8px 0 6px}.lh img{width:96px;height:96px;image-rendering:pixelated;flex:none}
.lh h1{margin:0;font-size:var(--fs-40);line-height:1.05}.lh .sub{color:var(--muted);font-size:var(--fs-14);margin-top:4px}
img.lch{background:none!important;object-fit:contain}
.tc{color:var(--ink);text-decoration:none}a.tc:hover{border-color:var(--accent)}
.facts{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px;margin:12px 0 0}
.facts div{background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:10px}.facts dt{font-size:var(--fs-12);color:var(--muted);text-transform:uppercase;letter-spacing:.05em}.facts dd{margin:2px 0 0;font-weight:700}
.dcd{display:flex;gap:8px;margin:10px 0}.dcd div{background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:8px 12px;text-align:center;min-width:64px}
.dcd b{display:block;font-family:var(--display);font-size:var(--fs-28)}.dcd span{font-size:var(--fs-11);color:var(--muted);text-transform:uppercase;letter-spacing:.05em}
.org{display:inline-flex;align-items:center;gap:6px;color:var(--ink);text-decoration:none;font-weight:600}.org:hover{text-decoration:underline}.org img{width:20px;height:20px;object-fit:contain;flex:none}
.ox{color:var(--muted);font-size:var(--fs-12);font-weight:400}.lr td,.lr th,.ls td,.ls th{white-space:normal}.lr td.tm,.ls td.tm{min-width:0}.om,.lt td.tm div.om{display:none;margin-top:3px;font-size:var(--fs-14);font-weight:400}.hf div:last-child{grid-column:1/-1}.drf{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.drf button{padding:5px 11px;border:1px solid var(--line);border-radius:999px;background:var(--surface,transparent);color:var(--ink);font-weight:700;font-size:var(--fs-14);cursor:pointer}.drf button[aria-pressed=true]{background:var(--ink);color:var(--bg)}#rfq{display:block;width:100%;max-width:440px;margin:4px 0 8px;padding:9px 12px;border:1px solid var(--line);border-radius:8px;font:inherit;font-size:var(--fs-16);background:var(--surface,#fff);color:var(--ink)}
@media (max-width:600px){.lr .hp{display:none}.om,.lt td.tm div.om{display:block}.lr td:first-child{width:26px}.ls td,.ls th{font-size:var(--fs-14)}}.lr td{vertical-align:middle}.hc{margin-top:2px}.hf dd{font-weight:600;font-size:var(--fs-14)}
.t10{counter-reset:none;list-style:none;padding:0;margin:8px 0 0;display:grid;gap:6px}.t10 li{display:grid;grid-template-columns:30px 28px 1fr;align-items:center;gap:10px;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:8px 10px}.t10 .n{font-family:var(--display);font-weight:800;font-size:var(--fs-20);text-align:right}.t10 img{width:28px;height:28px;object-fit:contain}.t10 a{color:var(--ink);font-weight:700}.t10 small{display:block;color:var(--muted);font-size:var(--fs-12)}
.dord li{display:flex;align-items:center;gap:10px;padding:6px 0;border-bottom:1px solid var(--line)}.dord{list-style:none;padding:0;margin:8px 0 0}.dord .n{font-family:var(--display);font-weight:800;font-size:var(--fs-20);width:28px;text-align:right}
</style>"""


# Fechas de playoffs 2027: póster del calendario de Caudillos de Chihuahua (26 dic 2026); la LFA aún no publica cuántos equipos califican
PO_FECHAS = [('Comodines', '15 may'), ('Semifinales', '23 may'), ('Tazón México', '5 jun')]
PO_TXT = ', '.join(f'{r.lower() if r != "Tazón México" else r} el {d}' for r, d in PO_FECHAS)
PO_FUENTE = 'según el calendario que publicó Caudillos de Chihuahua'


# Cruces destacados mientras no hay calendario 2027 (motivo de cada uno, con datos ya publicados en el sitio)
DUELOS = [('CAU', 'OSO', 'Revancha del Tazón México IX (Caudillos ganó 24-12)'),
          ('MEX', 'PAN', 'Duelo de la Ciudad de México'),
          ('TOR', 'RAP', 'Duelo del Estado de México'),
          ('RAP', 'CAU', 'Revancha de la semifinal 2026 (Caudillos ganó 25-22)'),
          ('DIN', 'OSO', 'Revancha de la semifinal 2026 (Osos ganó 33-5)'),
          ('MEX', 'RAP', 'Revancha del Tazón México III (Mexicas ganó 17-0)')]


def duelo_card(TN, a, h, label):
    return (f'<div class="lgm"><div class="m"><span>{e(label)}</span><span>Por confirmar</span></div>'
            f'<div class="r">{chip(a)}{e(tname(TN, a))}</div><div class="s"></div><div class="r">{chip(h)}{e(tname(TN, h))}</div><div class="s"></div></div>')


def res_card(TN, g):
    r, d, a, sa, sh, h, st = g
    lab = lfa_2026.RONDA.get(r, 'Semana ' + r)
    side = lambda k, sc, lose: f'<div class="r{" l" if lose else ""}">{chip(k)}{e(tname(TN, k))}</div><div class="s{" l" if lose else ""}">{sc}</div>'
    return (f'<div class="lgm"><div class="m"><span>{e(lab)} · {e(d)}</span><span>Final</span></div>'
            + side(a, sa, sa < sh) + side(h, sh, sh < sa) + f'<div class="m" style="margin-top:2px"><span>{e(G.estadio(st))}</span></div></div>')


# ---------- Seguidores en Instagram (cortes con fecha en build/data/seguidores.json; el más reciente manda) ----------
def seguidores():
    try:
        d = json.load(open(os.path.join(os.path.dirname(__file__), 'data', 'seguidores.json'), encoding='utf-8'))
    except Exception:
        return None
    C = sorted(d.get('cortes', []), key=lambda c: c['fecha'])
    if not C:
        return None
    for c in C:  # la cuenta de la liga va aparte, no entra al ranking de equipos
        c['liga_n'] = c['v'].get('LFA')
        c['v'] = {k: n for k, n in c['v'].items() if k != 'LFA'}
    seguidores.extra = (d.get('liga'), d.get('sitio') or {})
    return (d.get('cuentas', {}), C)


def mil(n):
    return f'{n / 1000:.1f}'.replace('.0', '') + ' mil' if n >= 1000 else str(n)


def fecha_txt(f):
    y, m, dd = f.split('-')
    return f'{int(dd)} de {["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"][int(m) - 1]} de {y}'


def seguidores_html(TN, top=None):
    S = seguidores()
    if not S:
        return ''
    cu, C = S
    v, prev = C[-1]['v'], (C[-2]['v'] if len(C) > 1 else {})
    rk = sorted(v, key=lambda k: -v[k])[:top] if top else sorted(v, key=lambda k: -v[k])
    mx = max(v.values()) or 1
    rows = ''
    for i, k in enumerate(rk):
        dif = v[k] - prev[k] if k in prev else None
        ch = f'<small style="display:block;color:{"var(--accent)" if dif > 0 else "var(--muted)"}">{"+" if dif > 0 else ""}{dif:,}</small>' if dif not in (None, 0) else ''
        ig = f'<a href="https://www.instagram.com/{e(cu[k])}/" rel="noopener" target="_blank"><b style="color:var(--accent)">Seguir</b> @{e(cu[k])}</a>' if k in cu else ''
        rows += (f'<tr><td>{i + 1}</td><td class="tm"><div>{chip(k)}<span style="flex:1;min-width:0"><a href="{team_path(k)}">{e(tname(TN, k))}</a><small style="display:block;color:var(--muted);font-weight:500">{ig}</small>'
                 f'<span style="display:block;height:4px;margin-top:5px;border-radius:2px;background:var(--line)"><i style="display:block;height:100%;width:{round(v[k] / mx * 100)}%;border-radius:2px;background:{COLOR.get(k, "var(--accent)")}"></i></span></span></div></td>'
                 f'<td style="white-space:nowrap"><b>{mil(v[k])}</b>{ch}</td></tr>')
    h = f'<div class="tbl-box"><table class="lt"><thead><tr><th>#</th><th class="tm">Equipo · Instagram</th><th><span class="hm">Seguidores</span><span class="om">Seg.</span></th></tr></thead><tbody>{rows}</tbody></table></div>'
    desde = f' Cambio contra el corte del {fecha_txt(C[-2]["fecha"])}.' if len(C) > 1 else ''
    h += f'<p class="sub" style="margin-top:6px">Corte del {fecha_txt(C[-1]["fecha"])}. Fuente: {e(C[-1]["fuente"])}.{desde}</p>'
    if top:
        return h
    liga, sitio = seguidores.extra
    cards = ''
    if liga:
        ln = C[-1].get('liga_n')
        cards += (f'<a href="https://www.instagram.com/{e(liga)}/" rel="noopener" target="_blank"><b>Sigue a la LFA</b>'
                  f'<span>@{e(liga)}{f" · {mil(ln)} seguidores" if ln else ""}: la cuenta oficial de la liga, con resultados, Draft y Tazón México.</span></a>')
    for red, (u, url) in sitio.items():
        cards += f'<a href="{e(url)}" rel="noopener" target="_blank"><b>Sigue a Liga Mayor Unofficial en {e(red)}</b><span>{e(u)}: avisos de fichajes, resultados y lo nuevo del sitio.</span></a>'
    return h + (f'<div class="cta2{" one" if cards.count("<a ") == 1 else ""}" style="margin-top:14px">{cards}</div>' if cards else '')

def lideres_2026_html(TN):
    """Top 5 de la temporada 2026 por categoría, con la tabla de siempre (.lt)."""
    h = '<div class="lg" style="grid-template-columns:repeat(auto-fill,minmax(290px,1fr))">'
    for cat, un, L in lfa_2026.LIDERES:
        lk = lambda n, k: (lambda u: f'<a href="{u}">{e(n)}</a>' if u else e(n))(lfa_purl(k, n))
        rows = ''.join(f'<tr><td>{i + 1}</td><td class="tm"><div>{chip(k)}<span>{lk(n, k)}<small style="display:block;color:var(--muted);font-weight:500">{e(tname(TN, k))}</small></span></div></td><td><b>{v:,}</b></td></tr>'
                       for i, (n, k, v) in enumerate(L))
        h += f'<div class="tbl-box"><table class="lt"><thead><tr><th>#</th><th class="tm">{e(cat)}</th><th>{e(un)}</th></tr></thead><tbody>{rows}</tbody></table></div>'
    return h + '</div><p class="sub" style="margin-top:8px">Temporada 2026 completa, con playoffs. Fuente: estadísticas oficiales de la LFA (stats.lfa.mx).</p>'


def home_side(TN, games):
    """Barra lateral del inicio (desde 1024 px): tabla compacta y líderes, mismos componentes que los 14 Grandes.
    Hasta que haya resultados de la temporada nueva se usan la tabla y los líderes de la anterior."""
    S = {}
    for g in games:
        if not str(g['r']).isdigit() or g['e'] != 'final' or g['as'] is None or g['hs'] is None:
            continue
        for k, m, o in ((g['a'], g['as'], g['hs']), (g['h'], g['hs'], g['as'])):
            x = S.setdefault(k, [0, 0, 0, 0])
            x[2] += m; x[3] += o
            x[0 if m > o else 1] += 1
    if S:
        tab = sorted(([k] + v for k, v in S.items()), key=lambda r: (-(r[1] / max(1, r[1] + r[2])), -(r[3] - r[4])))
        ttl, yr = f'Tabla {SEASON}', SEASON
    else:
        tab, ttl, yr = PREV['table'], f'Tabla {PREV["season"]}', PREV['season']
    rows = ''.join(f'<tr><td>{i + 1}</td><td class="tq"><img src="/img/lfa/{k}.png" alt="" width="20" height="20"><a href="{team_path(k)}">{e(tname(TN, k))}</a></td><td>{w}-{l}</td>'
                   f'<td class="{"pos" if pf - pa > 0 else "neg" if pf - pa < 0 else ""}">{"+" if pf - pa > 0 else ""}{pf - pa}</td></tr>' for i, (k, w, l, pf, pa) in enumerate(tab))
    tbl = f'<table class="mt"><thead><tr><th>#</th><th>Equipo</th><th>G-P</th><th>Dif</th></tr></thead><tbody>{rows}</tbody></table>'
    ld = ''
    for tt, un, rr in lideres_top3(TN, 1):
        if not rr:
            continue
        nm_, img_, team_, v = rr[0]
        ld += f'<div class="ldr2"><img src="{img_}" alt="" width="28" height="28"><div><span>{e(tt)}</span><b>{nm_}</b><small>{e(team_)}</small></div><em>{v:,}</em></div>'
    return (f'<section class="hb hb-t lside-t"><div class="hb-h"><h3>{e(ttl)}</h3><a href="/lfa/tabla/">Completa →</a></div>{tbl}</section>'
            f'<section class="hb hb-d"><div class="hb-h"><h3>Líderes {PREV["season"]}</h3><a href="/lfa/lideres/">Todas →</a></div>{ld}</section>')


def draft_og(TN):
    """/lfa/draft/og.png (plantilla SECCIÓN, logo horizontal de la LFA y acento rojo): el pick #1 con su muñequito y el total de selecciones."""
    import ogcards as O
    P_ = [d for d in sorted(DPICKS, key=lambda d: d['pick']) if d.get('jugador') and not G.norm(d['jugador']).startswith('seleccion anulada')]
    if not P_:
        return O.section('/lfa/draft/og.png', 'lfa', f'Draft LFA {SEASON}', DRAFT_DATE[1])
    d1 = P_[0]
    return O.section('/lfa/draft/og.png', 'lfa', f'Draft LFA {SEASON}', 'Resultados · todas las selecciones',
                     feature=((O.avatar_of(d1['url']) if d1.get('url') else None) or f'/img/lfa/{d1["k"]}.png', f'Pick #1 · {SHORT.get(d1["k"], d1["k"])}', d1['jugador'],
                              ' · '.join(x for x in (d1.get('pos'), d1.get('onefa')) if x), str(len(P_)), 'selecciones'))


def lideres_og():
    """/lfa/lideres/og.png (plantilla SECCIÓN): el líder de pase, tierra y recepción, con su muñequito."""
    import ogcards as O
    by = {cat: L for cat, un, L in lfa_2026.LIDERES}
    rows = []
    for cat, tt in (('Yardas por pase', 'Yardas de pase'), ('Yardas por tierra', 'Yardas por tierra'), ('Yardas por recepción', 'Yardas por recepción')):
        if by.get(cat):
            nm_, k, v = by[cat][0]
            u = lfa_purl(k, nm_)
            rows.append(['', (O.avatar_of(u) if u else None) or f'/img/lfa/{k}.png', nm_, f'{tt} · {SHORT.get(k, k)}', f'{v:,}'])
    return O.section('/lfa/lideres/og.png', 'lfa', f'Líderes {PREV["season"]}', 'Pase, tierra y recepción · incluye playoffs', rows)


def lfa_purl(k, name):
    """Perfil de un jugador de la LFA por equipo y nombre (líderes, rankings): el nombre se compara sin acentos, puntos
    ni sufijos (Jr., Sr., III), primero en su equipo y luego en toda la liga si hay uno solo."""
    tk = _toks(name)
    if not tk:
        return None
    for pool in (R_ALL.get(k, []), [q for L in R_ALL.values() for q in L]):
        hit = [q['url'] for q in pool if q.get('url') and _toks(q.get('name', '')) == tk]
        if len(set(hit)) == 1:
            return hit[0]
    hit = [q['url'] for q in R_ALL.get(k, []) if q.get('url') and len(tk) >= 2 and tk <= _toks(q.get('name', ''))]   # «Keyon Lesane» dentro de «Keyon Jacobe Lesane»
    if len(set(hit)) == 1:
        return hit[0]
    # un apellido escrito distinto en el roster («Rubio» / «Ribio»): todos los demás tokens iguales, en el mismo equipo
    hit = [q['url'] for q in R_ALL.get(k, []) if q.get('url') and len(tk) >= 3 and len(tk & _toks(q.get('name', ''))) >= len(tk) - 1]
    return hit[0] if len(set(hit)) == 1 else None


def lideres_top3(TN, n=3):
    """Pase, tierra, recepción y tackles de 2026 para el bloque «Líderes · top 3» y la barra lateral del inicio."""
    by = {cat: (un, L) for cat, un, L in lfa_2026.LIDERES}
    out = []
    for cat, tt in (('Yardas por pase', 'Yardas de pase'), ('Yardas por tierra', 'Yardas por tierra'), ('Yardas por recepción', 'Yardas por recepción'), ('Tackles totales', 'Tackles')):
        if cat not in by:
            continue
        un, L = by[cat]
        rows = []
        for nm_, k, v in L[:n]:
            u = lfa_purl(k, nm_)
            rows.append(((f'<a href="{u}">{e(nm_)}</a>' if u else e(nm_)), f'/img/lfa/{k}.png', tname(TN, k), v))
        out.append((tt, un.upper() if un != 'tac' else 'TAC', rows))
    return out


def cur_round(games):
    """Semana que se muestra en el inicio: la primera con partidos sin terminar; si ya terminaron todos, la última."""
    rs = []
    for g in games:
        if g['r'] not in rs:
            rs.append(g['r'])
    pend = [r for r in rs if any(not (g['e'] == 'final' and g['as'] is not None and g['hs'] is not None) for g in games if g['r'] == r)]
    return pend[0] if pend else (rs[-1] if rs else None)


def gm_card(TN, g):
    """Mismo componente que gm() del JS del inicio: semana y fecha, hora y sede; marcador cuando ya se jugó."""
    fin = g['e'] == 'final' and g['as'] is not None and g['hs'] is not None
    aw, hw = fin and g['as'] > g['hs'], fin and g['hs'] > g['as']
    lab = {'SF': 'Semifinal', 'F': 'Tazón México'}.get(g['r'], 'Semana ' + g['r'])
    st = 'Final' if fin else ' · '.join(x for x in ((g['t'] + ' h') if g['t'] else '', g.get('det', '')) if x)
    side = lambda k, sc, l: f'<div class="r {"l" if l else ""}">{chip(k)}{e(tname(TN, k))}</div><div class="s {"l" if l else ""}">{sc if fin else ""}</div>'
    return (f'<div class="lgm"><div class="m"><span>{e(lab)}{" · " + e(g["d"]) if g["d"] else ""}</span><span>{e(st)}</span></div>'
            + side(g['a'], g['as'], fin and not aw) + side(g['h'], g['hs'], fin and not hw) + '</div>')


def semana_html(TN, games):
    """Juegos del inicio: solo la semana actual y el link al calendario completo."""
    r = cur_round(games)
    if r is None:
        return ''
    lab = {'SF': 'Semifinal', 'F': 'Tazón México'}.get(r, 'Semana ' + r)
    return (f'<h3 style="margin-top:12px">{e(lab)}</h3><div class="lg">' + ''.join(gm_card(TN, g) for g in games if g['r'] == r) + '</div>'
            '<p class="sub" style="margin-top:8px"><a href="/lfa/juegos/">Calendario completo de la temporada →</a></p>')


def duelos_html(TN, keys, full=True):
    """Juegos de la LFA mientras no hay calendario: aviso, cómo fue 2026 (resultados y líderes) y los cruces posibles."""
    n = len(keys) * (len(keys) - 1) // 2
    h = (f'<div class="card" style="padding:12px 14px;margin:8px 0 4px;border-left:4px solid var(--accent)"><b>{SEASON}: sin calendario confirmado.</b> '
         f'La LFA todavía no publica fechas, sedes ni el formato de la temporada {SEASON}, la primera con 10 equipos. En cuanto lo confirme, aquí aparecen los partidos. '
         f'La temporada arranca el {SEASON_START}.</div>')
    h += '<h3 style="margin-top:14px">Duelos a seguir en ' + str(SEASON) + '</h3><div class="lg" style="grid-template-columns:repeat(auto-fill,minmax(280px,1fr))">' + ''.join(duelo_card(TN, a, b, why) for a, b, why in DUELOS if a in keys and b in keys) + '</div>'
    if not full:
        return h + f'<p class="sub" style="margin-top:10px"><a href="/lfa/juegos/">Resultados de la temporada 2026 y los {n} cruces posibles →</a></p>'
    h += (f'<details style="margin-top:12px"><summary class="sub" style="cursor:pointer"><b>Ver los {n} cruces posibles</b> si cada equipo juega una vez contra los otros {len(keys) - 1} (solo referencia; la LFA puede definir otro formato)</summary>'
          '<div class="lg" style="grid-template-columns:repeat(auto-fill,minmax(280px,1fr));margin-top:8px">'
          + ''.join(duelo_card(TN, a, b, f'{tname(TN, a).split(" ")[0]} vs {tname(TN, b).split(" ")[0]}') for i, a in enumerate(keys) for b in keys[i + 1:]) + '</div></details>')
    h += ('<h2 style="font-size:var(--fs-28);margin-top:26px">Temporada 2026</h2>'
          '<p class="gm-meta">Así fue la última temporada: 7 equipos, 7 semanas (6 partidos por equipo), los 4 primeros a semifinales y Caudillos campeón del Tazón México IX, 24-12 a Osos. '
          '<a href="/lfa/tabla/">Tabla final →</a></p>')
    order = []
    for g in lfa_2026.RES:
        if g[0] not in order:
            order.append(g[0])
    # Pestañas por semana, igual que Juegos en la Liga Mayor (S1, S2… Semis, Final)
    lab = lambda r: {'SF': 'Semis', 'F': 'Final'}.get(r, 'S' + r)
    last = order[-1]
    h += ('<style>.weeks{gap:0;border-bottom:1px solid var(--line);padding-bottom:0}.weeks button{font-family:var(--display);font-weight:700;font-size:var(--fs-16);border:0;background:none;border-radius:0;'
          'padding:8px 12px;color:var(--muted);border-bottom:3px solid transparent}.weeks button[aria-pressed="true"]{background:none;color:var(--ink);border-bottom-color:var(--accent)}</style>'
          '<div class="weeks" role="tablist" id="lw26">' + ''.join(f'<button type="button" data-w26="{r}" aria-pressed="{str(r == last).lower()}">{lab(r)}</button>' for r in order) + '</div>')
    for r in order:
        h += (f'<div data-wk26="{r}"{"" if r == last else " hidden"}><p class="sub" style="margin:0 0 8px">{e(lfa_2026.RONDA.get(r, "Semana " + r))}</p>'
              '<div class="wlist">' + ''.join(lfa_week_card(TN, g, TV26.get((g[0], g[2], g[5]), '')) for g in lfa_2026.RES if g[0] == r) + '</div>'
              f'<p class="sub" style="margin:6px 0 0"><a href="/lfa/juegos/{PREV["season"]}/{wslug(r)}/">Ver {e(lfa_2026.RONDA.get(r, "la semana " + r).lower() if r in lfa_2026.RONDA else "la semana " + r)} →</a></p></div>')
    h += ('<script>document.getElementById("lw26").addEventListener("click",e=>{const b=e.target.closest("[data-w26]");if(!b)return;const w=b.dataset.w26;'
          'document.querySelectorAll("[data-w26]").forEach(x=>x.setAttribute("aria-pressed",x===b));document.querySelectorAll("[data-wk26]").forEach(x=>x.hidden=x.dataset.wk26!==w)})</script>')
    h += '<p class="sub" style="margin-top:14px"><a href="/lfa/lideres/">Líderes de la temporada 2026 →</a> · <a href="/lfa/estadisticas/">Estadísticas →</a></p>'
    return h


def short_id(key):
    """El mismo código corto que usa build/jugadores.py (4 letras/números, siempre igual para la misma clave)."""
    n, a, out = zlib.crc32(key.encode('utf-8')), '23456789abcdefghjkmnpqrstuvwxyz', ''
    for _ in range(4):
        out += a[n % len(a)]
        n //= len(a)
    return out


def tname(TN, k):
    return TN.get(k, SHORT.get(k, k))


def team_path(k):
    return f'/lfa/equipos/{TSLUG[k]}/'


_J = None


def top10_html(n=10, intro=True):
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'draft_2027.json')
    try:
        D = json.load(open(fp, encoding='utf-8'))
    except Exception:
        return ''
    reg = {}
    rp = os.path.join(G.SITE, 'jugadores', 'registro.csv')
    if os.path.exists(rp):
        for r in csv.DictReader(open(rp, encoding='utf-8')):
            reg.setdefault((r['Equipo'], r['Numero']), []).append(r)
    li = ''
    for i, x in enumerate(D.get('top15_cc', [])[:n]):
        T = jteam(x.get('liga', '14G'), x['equipo'])
        url = ''
        for r in reg.get((x['equipo'], str(x.get('numero', ''))), []):
            if all(w in G.norm(r['Jugador']) for w in G.norm(x['jugador']).split()[-1:]):
                url = r['Perfil'].replace(G.URL, '')
        nm = f'<a href="{url}">{e(x["jugador"])}</a>' if url else f'<b>{e(x["jugador"])}</b>'
        li += f'<li><span class="n">{i + 1}</span><img src="{T["img"]}" alt="" width="28" height="28"><span>{nm}<small>{e(x["pos"])} · {e(T["n"])}</small></span></li>'
    src = D.get('fuente_top15') or ['Cover Cero', '']
    if not intro:
        return f'<ol class="t10">{li}</ol>', src
    srcl = f'<a href="{e(src[1])}" rel="noopener">{e(src[0])}</a>' if src[1] else e(src[0])
    return (f'<p class="gm-meta">{"Así estaba el top 10 de la ONEFA antes del Draft" if DPICKS else "Top 10 rumbo al Draft"} {SEASON} según {srcl}. Toca a un jugador para ver su perfil y sus números en la Liga Mayor.</p>'
            f'<ol class="t10">{li}</ol>')




def jteam(liga, k):
    global _J
    if _J is None:
        import jugadores as J
        _J = J
    return _J.team(liga, k)


OLD_IMG = {'Borregos Toluca': '/img/TOL.png', 'Borregos Querétaro': '/img/otros/BQRO.png', 'Leones Negros UdeG': '/img/int/UDG.png', 'Fire GDL': '/img/otros/FIRE.png'}


def origin(u):
    """Procedencia del roster de la LFA -> (html, (liga, clave) o None)"""
    key = u.strip().lower()
    if key in H.ORIGIN:
        lg, k = H.ORIGIN[key]
        T = jteam(lg, k)
        return (f'<a class="org" href="{T["url"]}"><img src="{T["img"]}" alt="" width="20" height="20">{e(T["n"])}</a>', (lg, k))
    if key in H.OLD:
        img = OLD_IMG.get(H.OLD[key])   # equipos que ya no están: su escudo, sin link
        nm = f'<span class="org" style="font-weight:400"><img src="{img}" alt="" width="20" height="20">{e(H.OLD[key])}</span>' if img else e(H.OLD[key])
        return nm + ' <span class="ox">(ya no está en la Liga Mayor)</span>', None
    return (e(u) if u else '<span class="ox">—</span>'), None


def onefa_cell(u):
    """Equipo ONEFA de procedencia en la tabla del Draft: escudo + nombre (sin link, para no recargar la tabla)."""
    key = (u or '').strip().lower()
    img = nm = None
    if key in H.ORIGIN:
        T = jteam(*H.ORIGIN[key])
        img, nm = T['img'], T['n']
    elif key in H.OLD:
        img, nm = OLD_IMG.get(H.OLD[key]), H.OLD[key]
    if not img and re.sub(r'\s*\(.*\)$', '', u or '') in OLD_IMG:   # «Borregos Querétaro (ya no compite)»
        img, nm = OLD_IMG[re.sub(r'\s*\(.*\)$', '', u)], u
    if not img and key:   # por nombre: «Auténticos Tigres», «Águilas Blancas» (el comienzo del nombre completo, si es único)
        nk = G.norm(u)
        C = [(f'/img/{k}.png', v['n']) for k, v in G.TEAMS.items()] + [(f'/img/N_{k}.png', v) for k, v in G.NFULL.items()]
        hit = [c for c in C if G.norm(c[1]) == nk] or [c for c in C if G.norm(c[1]).startswith(nk + ' ')]
        if len({h[0] for h in hit}) == 1:
            img, nm = hit[0][0], u
    if not img:
        return e(u or '')
    return (f'<span style="display:inline-flex;gap:6px;align-items:center"><img src="{img}" alt="" width="22" height="22" style="image-rendering:pixelated;flex:none">'
            f'{e(nm)}</span>')


IDS_LFA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ids_lfa.json')
IDS_ONEFA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ids_jugadores.json')
AUTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lfa_jugadores_auto.json')


def pslug(x):
    x = re.sub(r'\s*\([^)]*\)', '', x)   # «José Antonio (apellidos por confirmar)» conserva la URL de «José Antonio»
    x = unicodedata.normalize('NFD', x.lower())
    x = ''.join(c for c in x if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', x).strip('-')


ONEFA_ALIAS = {'LAC': ['leones anahuac cancun', 'leones uac'], 'LQR': ['leones anahuac queretaro', 'leones uaq'], 'UCH': ['aguilas uach'], 'PAC': ['pumas acatlan'], 'HAL': ['halcones uv'],
               'CET': ['zorros cetys', 'cetys'], 'PSA': ['potros uaem', 'potros salvajes', 'potros uaemex'], 'FRA': ['frailes ut', 'frailes'], 'AGU': ['aguilas blancas', 'aguilas blancas ipn'],
               'BUR': ['burros blancos', 'burros blancos ipn'], 'PUM': ['pumas cu', 'pumas unam'], 'BUH': ['buhos guinda ipn', 'buhos ipn'], 'LAN': ['leones anahuac norte', 'leones anahuac mexico'],
               'MTY': ['borregos monterrey'], 'UDL': ['aztecas udlap'], 'TIG': ['autenticos tigres'], 'TEC': ['tecos uag', 'tecos'], 'ULM': ['lobos ulm']}


# selecciones del Draft cuyo nombre no coincide con el de la ONEFA (otra ortografía u otro nombre de pila); confirmadas por Aidan
DRAFT_ONEFA = {28: 'AGU-emiliano-bautista-leyva', 56: 'GDL-david-hernandez-prud-homme', 59: 'UVM-emmanuel-burgos-vargas', 60: 'UVM-erik-oswaldo-gonzalez-mendoza',
               86: 'LAN-fabricio-almaguer', 98: 'AGU-issac-zacarias-de-la-rosa'}


# «Equipo ONEFA» del Draft → equipo oficial del sitio. Lo que no es un equipo actual se muestra con su nombre y «(ya no compite)», sin página.
ONEFA_GONE = {'borregos queretaro': 'Borregos Querétaro', 'borregos toluca': 'Borregos Toluca'}


def onefa_canon(txt):
    """(nombre oficial, url de su página o None) para el texto de la hoja."""
    t = ' '.join(G.norm(txt or '').replace('.', ' ').split())
    if not t:
        return '', None
    for k, v in G.TEAMS.items():
        if t == ' '.join(G.norm(v['n']).split()) or t in ONEFA_ALIAS.get(k, []):
            return v['n'], f'/equipos/{G.SLUG[k]}/'
    for k, n in G.NFULL.items():
        if t == ' '.join(G.norm(n).split()) or t in ONEFA_ALIAS.get(k, []):
            return n, f'/nacional/equipos/{G.NSLUG[k]}/'
    import difflib
    best = max([(difflib.SequenceMatcher(None, t, ' '.join(G.norm(v['n']).split())).ratio(), v['n'], f'/equipos/{G.SLUG[k]}/') for k, v in G.TEAMS.items()]
               + [(difflib.SequenceMatcher(None, t, ' '.join(G.norm(n).split())).ratio(), n, f'/nacional/equipos/{G.NSLUG[k]}/') for k, n in G.NFULL.items()])
    if best[0] >= 0.9:
        return best[1], best[2]
    if t in ONEFA_GONE:
        return ONEFA_GONE[t] + ' (ya no compite)', None
    return txt.strip(), None


def onefa_team_ok(txt, r):
    """¿El «Equipo ONEFA» escrito en la hoja es el equipo de este perfil de la ONEFA?"""
    t = ' '.join(G.norm(txt).replace('.', ' ').split())
    try:
        n = ' '.join(G.norm(jteam(r.get('liga', ''), r.get('team', ''))['n']).split())
    except Exception:
        n = ''
    return t == n or t in ONEFA_ALIAS.get(r.get('team', ''), [])


def assign_lfa(R, TN, D=()):
    """Perfil por jugador de la LFA con la misma regla que la ONEFA: /jugadores/<nombre>/ para siempre.
    Si el jugador ya tiene perfil de la ONEFA (mismo nombre), se usa ese y se agrega la LFA a su trayectoria."""
    reg = json.load(open(IDS_LFA, encoding='utf-8')) if os.path.exists(IDS_LFA) else {}
    on = json.load(open(IDS_ONEFA, encoding='utf-8')) if os.path.exists(IDS_ONEFA) else {}
    on_by = {}
    for i, r in on.items():
        on_by.setdefault(pslug(r['name']), []).append((i, r))
    taken = {r['url'] for r in on.values() if r.get('url')} | {r['url'] for r in reg.values() if r.get('url')}
    reserved = {'comparar', 'registro', 'stats', 'buscar'} | set(G.SLUG.values()) | set(G.NSLUG.values())
    d = os.path.join(G.SITE, 'jugadores')
    reserved |= {x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x)) and os.path.isdir(os.path.join(d, x)) and any(os.path.isdir(os.path.join(d, x, y)) for y in os.listdir(os.path.join(d, x)))} if os.path.isdir(d) else set()
    names = {}
    for k, P in R.items():
        for p in P:
            names[pslug(p['name'])] = names.get(pslug(p['name']), 0) + 1
    auto = {}
    for k, P in R.items():
        for p in P:
            b = pslug(p['name'])
            m = on_by.get(b, [])
            if len(m) == 1 and m[0][1].get('url'):
                # ya tiene perfil de la ONEFA: la LFA se suma a su trayectoria
                p['url'], p['onefa'] = m[0][1]['url'], m[0][0]
                auto.setdefault(m[0][0], []).append({'year': PREV['season'], 'team_n': tname(TN, k), 'url': team_path(k), 'img': f'/img/lfa/{k}.png', 'nota': f'Roster {PREV["season"]}'})
                continue
            key = b if names[b] == 1 else f'{b}-{k.lower()}'
            r = reg.setdefault(key, {})
            if not r.get('url'):
                # misma regla que en la ONEFA: el nombre; si choca, el nombre + un código corto fijo (sin equipo ni número)
                u = f'/jugadores/{b}/'
                if b in reserved or u in taken:
                    u = f'/jugadores/{b}-{short_id("LFA-" + key)}/'
                i = 2
                while u in taken:
                    u = f'/jugadores/{b}-{short_id("LFA-" + key + str(i))}/'; i += 1
                r['url'] = u
                taken.add(u)
            r['name'] = p['name']
            r.setdefault('equipos', {})[str(PREV['season'])] = k
            p['url'] = r['url']
    for d in D:
        if not d['jugador'] or G.norm(d['jugador']).startswith('seleccion anulada'):
            continue
        m = on_by.get(pslug(d['jugador']), [])
        if len(m) == 1 and d.get('onefa') and not onefa_team_ok(d['onefa'], m[0][1]):
            m = []   # mismo nombre, otro equipo (Emilio Carrillo de Borregos Monterrey no es el de Leones Anáhuac Norte)
        if DRAFT_ONEFA.get(d['pick']) in on:
            m = [(DRAFT_ONEFA[d['pick']], on[DRAFT_ONEFA[d['pick']]])]
        if len(m) != 1 and d.get('onefa'):
            # nombre corto en el Draft (Patricio Macías) contra el nombre completo de la ONEFA: mismas palabras y el mismo equipo de procedencia
            t_ = _toks(d['jugador'])
            m = [(i, r) for i, r in on.items() if r.get('url') and t_ and t_ <= _toks(r['name']) and onefa_team_ok(d['onefa'], r)]
        if len(m) != 1 and d['k'] in TSLUG:
            # sin perfil de la ONEFA: perfil propio de la LFA, desde el Draft
            b = pslug(d['jugador'])
            key = f'{b}-draft{SEASON}'
            r = reg.setdefault(key, {})
            if not r.get('url'):
                u = f'/jugadores/{b}/'
                if b in reserved or u in taken:
                    u = f'/jugadores/{b}-{short_id("LFA-" + key)}/'
                i = 2
                while u in taken:
                    u = f'/jugadores/{b}-{short_id("LFA-" + key + str(i))}/'; i += 1
                r['url'] = u
                taken.add(u)
            r['name'] = d['jugador']
            r.setdefault('equipos', {})[str(SEASON)] = d['k']
            d['url'], d['propio'] = r['url'], True
            continue
        if len(m) == 1 and d['k'] in TSLUG:
            _r = int(d['ronda']) if str(d['ronda']).isdigit() else 0
            _f = 1 if _r <= 3 else 2 if _r <= 6 else 3
            auto.setdefault(m[0][0], []).append({'year': SEASON, 'team_n': tname(TN, d['k']), 'url': team_path(d['k']), 'img': f'/img/lfa/{d["k"]}.png',
                                                 'nota': f'Pick #{d["pick"]} · ronda {d["ronda"]}, Fase {_f}', 'pick': d['pick'], 'ronda': d['ronda'], 'fase': _f, 'k': d['k']})
            d['url'] = m[0][1].get('url')
            if m[0][1].get('name'):   # el nombre completo y con acentos del perfil de la ONEFA (la hoja a veces lo trae corto o sin acentos)
                d['hoja'], d['jugador'] = d['jugador'], m[0][1]['name']
    # Movimientos (firmas y trades): ligar al perfil que ya exista (roster LFA, ONEFA o Draft); si no hay, perfil propio
    import difflib
    def fz(a, b):
        return bool(a) and all(any(x == y or difflib.SequenceMatcher(None, x, y).ratio() >= 0.8 for y in b) for x in a)
    for mv in MOVS:
        k = mv.get('a', '').upper()
        nm = re.sub(r'«[^»]*»', ' ', mv['jugador'])
        t = _toks(nm)
        cand = [(kk, p) for kk, P in R.items() for p in P if p.get('url') and fz(t, _toks(p['name']))]
        if len(cand) > 1:
            cand = [c for c in cand if c[0] in (k, mv.get('de', '').upper())] or cand
        if len(cand) == 1:
            mv['url'] = cand[0][1]['url']
            cand[0][1].setdefault('movs', []).append(mv)
            continue
        oc = [(i, r) for i, r in on.items() if r.get('url') and fz(t, _toks(r['name']))]
        if len(oc) == 1:
            mv['url'] = oc[0][1]['url']
            if k in TSLUG:
                auto.setdefault(oc[0][0], []).append({'year': SEASON, 'team_n': tname(TN, k), 'url': team_path(k), 'img': f'/img/lfa/{k}.png',
                                                      'nota': f'{mv.get("tipo", "Firma")} · {mov_fecha(mv.get("fecha"))}',
                                                      'perfil': ' '.join(punto(x) for x in (mv.get('detalle', ''), mv.get('perfil', '')) if x)})
            continue
        dp = [d for d in D if d.get('url') and fz(t, _toks(d['jugador']))]
        if len(dp) == 1:
            mv['url'] = dp[0]['url']
            continue
        if k not in TSLUG:
            continue
        b = pslug(nm)
        r = reg.setdefault(f'{b}-mov{SEASON}', {})
        if not r.get('url'):
            u = f'/jugadores/{b}/'
            i = 2
            while b in reserved or u in taken:
                u = f'/jugadores/{b}-{short_id("LFA-mov-" + b + str(i))}/'; i += 1
                if u not in taken:
                    break
            r['url'] = u
            taken.add(u)
        r['name'] = mv['jugador']
        r.setdefault('equipos', {})[str(SEASON)] = k
        mv['url'], mv['propio'] = r['url'], True
    json.dump(dict(sorted(reg.items())), open(IDS_LFA, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(auto, open(AUTO, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return reg


# ---------- Estadísticas individuales 2026 (stats.lfa.mx, sumadas por partido) ----------
STATS_TXT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lfa_stats_2026.txt')
API_KEY = {'GAN': 'GAL'}


def _toks(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return {t for t in re.split(r'[^a-z]+', s) if len(t) > 2 and t not in ('jr', 'sr', 'iii', 'del', 'las', 'los')}


def nz_(x):
    return unicodedata.normalize('NFD', x.lower()).encode('ascii', 'ignore').decode()


def short_api(full, api):
    """Nombre corto con el apellido que usa la propia LFA (JEREMY JOHNSON -> J. Johnson), escrito como en el roster."""
    if full.startswith('#'):
        return full
    w = re.sub(r'\s*-\s*', '-', api).split()
    if len(w) >= 3 and len(full.split()) >= 3 and nz_(w[1]) == nz_(full.split()[1]):
        w = [w[0]] + w[2:]   # JOHN WESLEY KENNEDY -> J. Kennedy
    if len(w) < 2:
        return G.nombre_corto(full)
    nz = lambda x: unicodedata.normalize('NFD', x.lower()).encode('ascii', 'ignore').decode()
    fw = full.split()
    sur = []
    for t in w[1:]:
        m = next((x for x in fw if nz(x) == nz(t)), None) or next((x for x in fw if len(t) > 4 and '-' not in t and nz(x)[:5] == nz(t)[:5]), None)
        sur.append(m or '-'.join(x.capitalize() for x in t.split('-')))
    return re.sub(r'\b(Ii|Iii|Iv)$', lambda m: m.group(1).upper(), full.split()[0][0] + '. ' + ' '.join(sur))


def load_stats(R):
    """Lee data/lfa_stats_2026.txt y une a cada jugador con su perfil del roster (equipo + número, revisando el nombre)."""
    if not os.path.exists(STATS_TXT):
        return [], []
    P, GM, games = [], [], False
    for ln in open(STATS_TXT, encoding='utf-8'):
        ln = ln.strip()
        if ln.startswith('#GAMES'):
            games = True
            continue
        if not ln or ln.startswith('#'):
            continue
        f = ln.split('|')
        if games:
            GM.append({'id': f[0], 'w': f[1], 'd': f[2], 'a': API_KEY.get(f[3], f[3]), 'sa': int(f[4]), 'h': API_KEY.get(f[5], f[5]), 'sh': int(f[6]), 'venue': f[7], 'tv': f[8]})
            continue
        k = API_KEY.get(f[2], f[2])
        s = {x.split(':')[0]: [float(v) for v in x.split(':')[1].split(',')] for x in f[6:]}
        cand = [p for p in R.get(k, []) if p['n'] == f[3]]
        tk = _toks(f[1])
        m = next((p for p in cand if not tk or tk & _toks(p['name'])), None)
        if not m and tk:
            m = next((p for p in R.get(k, []) if len(tk & _toks(p['name'])) >= min(2, len(tk))), None)
        if not m and len(cand) == 1 and not tk:
            m = cand[0]
        name = m['name'] if m else ' '.join(w.capitalize() for w in f[1].lower().split()) or f'#{f[3]} (sin nombre en el roster)'
        P.append({'id': f[0], 'name': name, 'short': short_api(name, f[1]), 'k': k, 'n': f[3], 'pos': (m['pos'] if m and m.get('pos') else f[4].split(',')[0]), 'g': int(f[5]), 's': s,
                  'url': (m.get('url') if m else None) or lfa_purl(k, name)})   # sin perfil: sin enlace (antes caía a la página del equipo)
    return P, GM


STATS_REG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lfa_stats_2026_regular.txt')


def load_stats_regular(SP):
    """Las mismas filas de SP pero solo con la temporada regular (data/lfa_stats_2026_regular.txt, por id)."""
    by = {p['id']: p for p in SP}
    out = []
    if not os.path.exists(STATS_REG):
        return out
    for ln in open(STATS_REG, encoding='utf-8'):
        if ln.startswith('#') or not ln.strip():
            continue
        f = ln.strip().split('|')
        if f[0] not in by:
            continue
        s = {x.split(':')[0]: [float(v) for v in x.split(':')[1].split(',')] for x in f[2:]}
        out.append(dict(by[f[0]], g=int(f[1]), s=s))
    return out


def stats_rows(SP, TN):
    """Mismo formato de fila que /jugadores/stats.json de la ONEFA (columnas de SKEYS), para usar la misma tabla con filtros."""
    out = []
    for p in SP:
        s, g, mb = p['s'], p['g'], {}
        if 'P' in s and s['P'][1]:
            c, a, y, td, i, lg, sk = s['P']
            mb['passing'] = [g, int(c), int(a), c / a if a else None, int(y), int(td), int(i)]
        if 'R' in s and s['R'][0]:
            a, y, td, lg = s['R']
            mb['rushing'] = [g, int(a), int(y), round(y / a, 1) if a else None, int(td)]
        if 'C' in s and s['C'][1]:
            t, r, y, td, lg = s['C']
            mb['receiving'] = [g, int(r), int(y), round(y / r, 1) if r else None, int(td)]
        if 'D' in s and sum(s['D']):
            t, ast, sk, tfl, i, pd, ff, fr = s['D']
            mb['tackles'] = [g, int(t + ast), sk, int(fr)]
            if i:
                mb['ints'] = [int(i), None]
        if 'K' in s and (s['K'][1] or s['K'][3]):
            xm, xa, fm, fa, lg = s['K']
            mb['kickers'] = [int(xm), int(xm + 3 * fm), int(fm)]
        tr, tc = (mb.get('rushing') or [0] * 5)[4], (mb.get('receiving') or [0] * 5)[4]
        if tr or tc:
            mb['tdt'] = [tr + tc]
        if mb:
            out.append([p['name'], p['k'], tname(TN, p['k']), p['pos'], p['n'], None, None, None, p['url'], mb, 'LFA', None, [], p['short']])
    return out


def team_stats_lfa(SP, TN):
    """Cifras por equipo (temporada completa con playoffs) para las tarjetas de «Estadísticas del equipo» y los rankings de la LFA."""
    agg = {}
    for p in SP:
        a = agg.setdefault(p['k'], {'py': 0, 'ptd': 0, 'pi': 0, 'ry': 0, 'rtd': 0, 'sk': 0, 'int': 0, 'tac': 0})
        s = p['s']
        if 'P' in s:
            a['py'] += s['P'][2]; a['ptd'] += s['P'][3]; a['pi'] += s['P'][4]
        if 'R' in s:
            a['ry'] += s['R'][1]; a['rtd'] += s['R'][2]
        if 'D' in s:
            a['sk'] += s['D'][2]; a['int'] += s['D'][4]
    V = {}
    for k, a in agg.items():
        gs = [g for g in lfa_2026.RES if k in (g[2], g[5])]
        if not gs:
            continue
        n = len(gs)
        pf = sum(g[4] if g[5] == k else g[3] for g in gs)
        pa = sum(g[3] if g[5] == k else g[4] for g in gs)
        w = sum(1 for g in gs if (g[4] > g[3]) == (g[5] == k))
        V[k] = {'ppj': pf / n, 'ypj': (a['py'] + a['ry']) / n, 'pyj': a['py'] / n, 'ryj': a['ry'] / n, 'papj': pa / n, 'sk': a['sk'], 'int': a['int'],
                'difp': (pf - pa) / n, 'gan': w, 'pi': a['pi']}
    GR = [('Ofensiva', [('ppj', 'Puntos por juego', 1, 1), ('ypj', 'Yardas por juego', 1, 1), ('pyj', 'Por aire por juego', 1, 1), ('ryj', 'Por tierra por juego', 1, 1)]),
          ('Defensiva', [('papj', 'Puntos permitidos por juego', 0, 1), ('sk', 'Sacks', 1, 0), ('int', 'Intercepciones', 1, 0)]),
          ('Balance', [('difp', 'Diferencia de puntos por juego', 1, 1), ('gan', 'Victorias', 1, 0), ('pi', 'Intercepciones lanzadas', 0, 0)])]
    import extras as EX
    C = {'groups': GR, 'src': f'estadísticas oficiales de la LFA (stats.lfa.mx), temporada {PREV["season"]} completa con playoffs', 'name': lambda k: tname(TN, k), 'url': team_path,
         'img': lambda k: f'/img/lfa/{k}.png', 'scope': 'la LFA', 'rank': '/lfa/estadisticas/equipos/', 'cmp': '/lfa/tabla/', 'hub': ('LFA', '/lfa/'), 'pcmp': None,
         'conf': 'LFA', 'year': PREV['season']}
    return V, EX.rank_all(V, GR), C


def team_stars(SP, k):
    """Líderes del equipo con el mismo componente que los 14 Grandes (.stars)."""
    ps = [p for p in SP if p['k'] == k]
    num = lambda x: f'{int(x):,}' if float(x).is_integer() else f'{x:,.1f}'
    R_ = [('Líder en pase', lambda p: p['s'].get('P', [0] * 7)[2], lambda p: f'{num(p["s"]["P"][2])} yds de pase · {num(p["s"]["P"][3])} TD'),
          ('Líder por tierra', lambda p: p['s'].get('R', [0] * 4)[1], lambda p: f'{num(p["s"]["R"][1])} yds por tierra · {num(p["s"]["R"][2])} TD'),
          ('Líder en recepción', lambda p: p['s'].get('C', [0] * 5)[2], lambda p: f'{num(p["s"]["C"][2])} yds · {num(p["s"]["C"][1])} recepciones · {num(p["s"]["C"][3])} TD'),
          ('Líder en tackles', lambda p: sum(p['s'].get('D', [0] * 8)[:2]), lambda p: f'{num(sum(p["s"]["D"][:2]))} tackles · {num(p["s"]["D"][2])} sacks'),
          ('Líder en sacks', lambda p: p['s'].get('D', [0] * 8)[2], lambda p: f'{num(p["s"]["D"][2])} sacks · {num(sum(p["s"]["D"][:2]))} tackles'),
          ('Líder en intercepciones', lambda p: p['s'].get('D', [0] * 8)[4], lambda p: f'{num(p["s"]["D"][4])} intercepciones')]
    cards = ''
    for lbl, val, line in R_:
        c = [p for p in ps if val(p) > 0]
        if not c:
            continue
        b = max(c, key=val)
        nm = f'<a href="{b["url"]}" style="color:inherit">{e(b["name"])}</a>' if (b['url'] or '').startswith('/jugadores/') else e(b['name'])
        cards += (f'<div class="star"><span class="jn num">#{e(b["n"])}</span><div><b>{nm}</b><div class="loc">{lbl} · {e(b["pos"])}</div>'
                  f'<div class="sl">{line(b)}</div></div></div>')
    return f'<div class="stars">{cards}</div>' if cards else ''


# ---------- Juegos 2026: páginas de semana y de partido con la misma plantilla que la Liga Mayor ----------
PD_TXT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lfa_partidos_2026.txt')
TV26 = {}   # (ronda, visita, local) -> transmisión 2026, para las tarjetas de /lfa/juegos/
WSL = {'SF': 'semifinales', 'F': 'final'}
WLB = {'SF': 'Semifinales', 'F': 'Tazón México IX'}
WCR = {'SF': 'Semifinales', 'F': 'Final'}


def wslug(w):
    return WSL.get(w, f'semana-{w}')


def lfa_game_path(g):
    return f'/lfa/juegos/{PREV["season"]}/{wslug(g[0])}/{TSLUG[g[2]]}-vs-{TSLUG[g[5]]}/'


def load_partidos(GM):
    """Estadísticas y líderes por partido (data/lfa_partidos_2026.txt), con la llave (ronda, visita, local) de lfa_2026.RES."""
    wk = {g['id']: {'92': 'SF', '93': 'F'}.get(g['w'], g['w']) for g in GM}
    tv = {(wk[g['id']], g['a'], g['h']): g['tv'] for g in GM}
    out = {}
    if os.path.exists(PD_TXT):
        for ln in open(PD_TXT, encoding='utf-8'):
            if ln.startswith('#') or not ln.strip():
                continue
            f = ln.strip().split('|')
            h_, a_ = API_KEY.get(f[1], f[1]), API_KEY.get(f[3], f[3])
            st = {h_: [float(x) for x in f[2].split(',')], a_: [float(x) for x in f[4].split(',')]}
            L = {}
            for blk in f[5:]:
                k, rest = blk.split(':', 1)
                k = API_KEY.get(k, k)
                L[k] = {x.split(',')[0]: x.split(',')[1:] for x in rest.split(';') if x}
            out[(wk.get(f[0]), a_, h_)] = {'st': st if any(sum(v) for v in st.values()) else None, 'L': L}
    return out, tv


def lfa_week_card(TN, g, tv=''):
    r, d, a, sa, sh, h, st = g
    meta = ' · '.join(x for x in ('Final · ' + d, tv and 'TV: ' + tv) if x)
    row = lambda k, sc, l: f'<div class="r{" l" if l else ""}"><img src="/img/lfa/{k}.png" alt="" width="26" height="26" style="image-rendering:pixelated">{e(tname(TN, k))}</div><div class="s">{sc}</div>'
    return f'<a class="wg" href="{lfa_game_path(g)}"><div class="m">{e(meta)}</div>{row(a, sa, sa < sh)}{row(h, sh, sh < sa)}<span class="wg-r">Resumen →</span></a>'


def lfa_games_pages(TN, SP, GM, teams):
    """/lfa/juegos/2026/, una página por semana y una por partido: El partido · Marcador por cuarto · Estadísticas · Líderes · Anotaciones · Más."""
    out = []
    PD, TV = load_partidos(GM)
    byid = {p['id']: p for p in SP}
    HC = {k: x[2] for k, v in H.SEASONS.items() for x in v if x[0] == PREV['season'] and x[2]}   # head coach de esa temporada
    weeks = []
    for g in lfa_2026.RES:
        if g[0] not in weeks:
            weeks.append(g[0])
    yr = PREV['season']
    rec = {}
    for g in lfa_2026.RES:
        if g[0].isdigit():
            for k, w_ in ((g[2], g[3] > g[4]), (g[5], g[4] > g[3])):
                rec.setdefault(k, [0, 0])[0 if w_ else 1] += 1
    lab = lambda w: WLB.get(w, f'Semana {w}')
    wn = lambda cur: '<nav class="wnav" aria-label="Semanas">' + ''.join(f'<a{" class=\"on\"" if x == cur else ""} href="/lfa/juegos/{yr}/{wslug(x)}/">{"S" + x if x.isdigit() else {"SF": "Semis", "F": "Final"}[x]}</a>' for x in weeks) + '</nav>'
    # temporada
    nav, bld = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Juegos', '/lfa/juegos/'), (f'Calendario {yr}', None)])
    b = nav + f'<h1 class="gm-h1">Calendario y resultados {yr}</h1><p class="gm-meta">LFA · temporada regular y playoffs</p>'
    for w in weeks:
        b += (f'<h2 style="font-size:var(--fs-28);margin-top:20px"><a href="/lfa/juegos/{yr}/{wslug(w)}/" style="color:inherit;text-decoration:none">{e(lab(w))} →</a></h2><div class="wlist">'
              + ''.join(lfa_week_card(TN, g, TV.get((g[0], g[2], g[5]), '')) for g in lfa_2026.RES if g[0] == w) + '</div>')
    b += f'<p class="sub" style="margin-top:14px"><a href="/lfa/tabla/">Tabla de posiciones →</a> · <a href="/juegos/{G.YEAR}/">Calendario de los 14 Grandes →</a> · <a href="/nacional/juegos/{G.YEAR}/">Calendario de la Nacional →</a></p>'
    out.append(G.write(f'/lfa/juegos/{yr}/', page(f'Calendario y resultados LFA {yr}', f'Calendario completo y resultados de la temporada {yr} de la LFA, semana por semana, con semifinales y Tazón México.', f'/lfa/juegos/{yr}/', b, [bld], og_img=_season_og(TN, yr))))
    for w in weeks:
        gs = [g for g in lfa_2026.RES if g[0] == w]
        path = f'/lfa/juegos/{yr}/{wslug(w)}/'
        nav, bld = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Juegos', '/lfa/juegos/'), (WCR.get(w, f'Semana {w}'), None)])
        b = nav + f'<h1 class="gm-h1">LFA {yr} · {e(lab(w))}</h1><p class="gm-meta">Resultados y dónde se vieron los partidos de la LFA.</p>'
        b += wn(w) + '<div class="wlist">' + ''.join(lfa_week_card(TN, g, TV.get((g[0], g[2], g[5]), '')) for g in gs) + '</div>'
        b += '<p class="sub" style="margin-top:14px"><a href="/lfa/tabla/">Ver la tabla de posiciones →</a></p>'
        import ogcards as O
        og = O.section(path + 'og.png', 'lfa', f'{lab(w)} · {yr}', f'{len(gs)} partidos · resultados', O.week_rows([(tname(TN, g[2]), tname(TN, g[5]), f'/img/lfa/{g[2]}.png', f'/img/lfa/{g[5]}.png', g[3], g[4]) for g in gs]))
        out.append(G.write(path, page(f'Resultados LFA {yr} · {lab(w)}', f'Resultados de la {lab(w).lower()} de la LFA {yr}: ' + '; '.join(f'{SHORT[g[2]]} {g[3]}-{g[4]} {SHORT[g[5]]}' for g in gs) + '.', path, b, [bld], og_img=og)))
        for g in gs:
            out.append(G.write(lfa_game_path(g), lfa_game_page(TN, g, PD.get((g[0], g[2], g[5])), TV.get((g[0], g[2], g[5]), ''), byid, HC, rec)))
    return out


def _season_og(TN, yr):
    """/lfa/juegos/<año>/ (plantilla SECCIÓN): el campeón y el marcador del Tazón México."""
    import ogcards as O
    f = next((g for g in lfa_2026.RES if g[0] == 'F'), None)
    if not f:
        return None
    r, d, a, sa, sh, h, venue = f
    w_, l_ = (a, h) if sa > sh else (h, a)
    return O.section(f'/lfa/juegos/{yr}/og.png', 'lfa', f'Temporada {yr}', 'Calendario y resultados · temporada regular y playoffs',
                     feature=(f'/img/lfa/{w_}.png', f'Campeón {yr}', tname(TN, w_), f'Venció a {tname(TN, l_)} en el Tazón México', f'{max(sa, sh)}-{min(sa, sh)}', 'la final'))


def lfa_game_page(TN, g, D, tv, byid, HC, rec):
    r, d, a, sa, sh, h, venue = g
    venue = G.estadio(venue)
    yr = PREV['season']
    A, H = tname(TN, a), tname(TN, h)
    wl = WLB.get(r, f'Semana {r}')
    path = lfa_game_path(g)
    win = A if sa > sh else H
    nav, bld = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), (WCR.get(r, f'Semana {r}'), f'/lfa/juegos/{yr}/{wslug(r)}/'), (f'{SHORT[a]} vs {SHORT[h]}', None)])
    b = nav
    champ = f'<span class="gm-champ">Campeón {yr}</span>' if r == 'F' else ''
    b += f'<h1 class="gm-h1">{e(A)} vs {e(H)}</h1><p class="gm-meta">LFA {yr} · {e(wl)}</p>'
    rc = lambda k: f'{rec[k][0]}-{rec[k][1]}' if k in rec else ''
    team = lambda k, lose, lbl: (f'<a class="gm-t{" lose" if lose else ""}" href="{team_path(k)}"><img src="/img/lfa/{k}.png" alt="Escudo de {e(tname(TN, k))}" width="64" height="64" style="image-rendering:pixelated">'
                                 f'<b>{e(tname(TN, k))}</b><small>{lbl}{" · " + rc(k) if rc(k) else ""}</small></a>')
    b += f'<div class="gm-top">{champ}{team(a, sa < sh, "Visitante")}<div class="gm-sc">{sa}<span class="d">-</span>{sh}</div>{team(h, sh < sa, "Local")}<div class="gm-st">Final</div></div>'
    mes = {'abr': 'abril', 'may': 'mayo', 'jun': 'junio'}
    dd, mm = d.split()
    facts = (f'<div><dt>Fecha</dt><dd>{int(dd)} de {mes.get(mm, mm)} de {yr}</dd></div><div><dt>Estadio</dt><dd>{e(venue)}</dd></div>'
             f'<div><dt>Transmisión</dt><dd>{e(tv) if tv else "Sin información"}</dd></div>')
    for k, lbl in ((a, 'Head coach visita'), (h, 'Head coach local')):
        if HC.get(k):
            cu = COACH.get(k) if HC[k] in COACH_NAMES.get(COACH.get(k), ()) else None
            facts += f'<div><dt>{lbl}</dt><dd>' + (f'<a href="{cu}" style="color:inherit">{e(HC[k])}</a>' if cu else e(HC[k])) + '</dd></div>'
    b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">El partido</h2><div class="card"><dl class="facts">{facts}</dl></div>'
    b += '<h2 style="font-size:var(--fs-28);margin-top:22px">Marcador por cuarto</h2><p class="gm-meta">Sin información todavía: la LFA no publica el marcador por cuarto. ¿Lo tienes? <a href="/contacto/">Avísanos</a>.</p>'
    ca, ch = COLOR.get(a, '#333'), COLOR.get(h, '#333')
    lb_ = lambda k: f'<img src="/img/lfa/{k}.png" alt="" width="20" height="20">'
    head = (f'<style>.gst.gld{{table-layout:fixed;width:100%}}.gst.gld td,.gst.gld th{{white-space:normal;overflow-wrap:anywhere}}.gst.gld .m{{width:124px;overflow-wrap:normal}}</style><table class="gst gld"><thead><tr><th class="a" style="--tc:{ca}">{e(a)} {lb_(a)}</th><th class="m">{{m}}</th>'
            f'<th class="h" style="--tc:{ch}">{lb_(h)} {e(h)}</th></tr></thead><tbody>')
    st = (D or {}).get('st')
    if st:
        lbls = ['Yardas totales', 'Yardas por aire', 'Yardas por tierra', 'Jugadas', 'Primeros downs', 'Balones perdidos', 'Castigos', 'Yardas de castigo']
        rows = ''
        for i, lb in enumerate(lbls):
            x, y = st[a][i], st[h][i]
            better = (x < y) if i >= 5 else (x > y)
            worse = (y < x) if i >= 5 else (y > x)
            rows += f'<tr><td class="a{" w" if better else ""}">{int(x):,}</td><td class="m"><span>{lb}</span>{G.gbar(x, y, ca, ch)}</td><td class="h{" w" if worse else ""}">{int(y):,}</td></tr>'
        b += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Estadísticas del partido</h2>' + head.replace('{m}', 'Estadísticas') + rows
              + '</tbody></table><p class="note">Fuente: estadísticas oficiales de la LFA (stats.lfa.mx). Primeros downs = los conseguidos por pase y por tierra.</p>')
    else:
        b += '<h2 style="font-size:var(--fs-28);margin-top:22px">Estadísticas del partido</h2>' + G.SIN_DATO
    L = (D or {}).get('L') or {}
    if L.get(a) or L.get(h):
        def cell(k, cat):
            v = (L.get(k) or {}).get(cat)
            if not v:
                return '—'
            p = byid.get(v[0])
            nm = p['short'] if p else f'(id {v[0]}, sin nombre en el roster)'
            nm = f'<a href="{p["url"]}">{e(nm)}</a>' if p and (p['url'] or '').startswith('/jugadores/') else e(nm)
            n = lambda x: f'{int(float(x)):,}' if float(x).is_integer() else x
            line = {'P': lambda: f'{n(v[1])}/{n(v[2])}, {n(v[3])} yds' + (f', {n(v[4])} TD' if float(v[4]) else '') + (f', {n(v[5])} INT' if float(v[5]) else ''),
                    'R': lambda: f'{n(v[1])} acarreos, {n(v[2])} yds' + (f', {n(v[3])} TD' if float(v[3]) else ''),
                    'C': lambda: f'{n(v[1])} rec, {n(v[2])} yds' + (f', {n(v[3])} TD' if float(v[3]) else ''),
                    'D': lambda: f'{n(v[1])} tackles' + (f', {n(v[2])} sacks' if float(v[2]) else '') + (f', {n(v[3])} INT' if float(v[3]) else '')}[cat]()
            return f'{nm}<br><small style="color:var(--muted)">{e(line)}</small>'
        b += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes del partido</h2>' + head.replace('{m}', 'Líder')
              + ''.join(f'<tr><td class="a">{cell(a, c)}</td><td class="m">{lb}</td><td class="h">{cell(h, c)}</td></tr>' for c, lb in (('P', 'Pase'), ('R', 'Tierra'), ('C', 'Recepción'), ('D', 'Tackles')))
              + '</tbody></table><p class="note">Fuente: estadísticas oficiales de la LFA (stats.lfa.mx).</p>')
    else:
        b += '<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes del partido</h2>' + G.SIN_DATO
    b += '<h2 style="font-size:var(--fs-28);margin-top:22px">Anotaciones</h2>' + G.SIN_DATO
    b += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Más</h2><div class="more"><a href="/lfa/juegos/{yr}/{wslug(r)}/">{"Todos los partidos de la semana " + r if r.isdigit() else ("Las semifinales" if r == "SF" else "El Tazón México")} →</a>'
          f'<a href="{team_path(a)}">Calendario de {e(A)} →</a><a href="{team_path(h)}">Calendario de {e(H)} →</a><a href="/lfa/tabla/">Tabla de posiciones de la LFA →</a></div>')
    title = f'{A} {sa}-{sh} {H}: resultado {wl} · LFA {yr}'
    desc = f'Resultado final: {A} {sa}, {H} {sh}. Ganó {win}. {wl} de la LFA {yr}, en {venue}.' + (f' Transmisión: {tv}.' if tv else '')
    ev = {'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': f'{A} vs {H} · LFA {yr}', 'sport': 'Fútbol americano', 'description': desc, 'url': G.URL + path,
          'eventStatus': 'https://schema.org/EventScheduled', 'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
          'homeTeam': {'@type': 'SportsTeam', 'name': H}, 'awayTeam': {'@type': 'SportsTeam', 'name': A},
          'competitor': [{'@type': 'SportsTeam', 'name': A}, {'@type': 'SportsTeam', 'name': H}],
          'performer': [{'@type': 'SportsTeam', 'name': A}, {'@type': 'SportsTeam', 'name': H}],
          'organizer': {'@type': 'SportsOrganization', 'name': 'LFA'},
          'location': {'@type': 'Place', 'name': venue, 'address': {'@type': 'PostalAddress', 'addressLocality': tname(TN, h), 'addressCountry': 'MX'}},
          'image': [G.URL + '/og-lfa.png']}
    _mn = {'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'ago': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12}.get(mm[:3].lower())
    if _mn and dd.isdigit():   # Google exige startDate en los eventos
        ev['startDate'] = f'{yr}-{_mn:02d}-{int(dd):02d}'
        ev['endDate'] = ev['startDate']
        ev['eventStatus'] = 'https://schema.org/EventScheduled'
    import ogcards as O   # plantilla PARTIDO: también habilita Compartir y Descargar imagen en la página
    _og = O.game(path + 'og.png', 'lfa', (A, f'/img/lfa/{a}.png'), (H, f'/img/lfa/{h}.png'), sa, sh, f'LFA · {yr}',
                 f'Campeón {yr} · {SHORT.get(a if sa > sh else h, "")}' if r == 'F' else wl, r == 'F', 'Final', [f"{dd} de {dict(ene='enero', feb='febrero', mar='marzo', abr='abril', may='mayo', jun='junio', jul='julio', ago='agosto', sep='septiembre', oct='octubre', nov='noviembre', dic='diciembre').get(mm[:3].lower(), mm)} de {yr}", venue or ''])
    ev['image'] = [G.URL + _og] if _og else ev['image']
    return page(title, desc, path, b, [ev, bld], og_img=_og or '/og-lfa.png')


PBUILD = {'OL': 'big', 'DL': 'big', 'QB': 'skill', 'WR': 'skill', 'DB': 'skill', 'CB': 'skill', 'S': 'skill', 'K': 'skill', 'P': 'skill', 'LS': 'skill'}
POSN = {'QB': 'Quarterback', 'RB': 'Corredor', 'FB': 'Fullback', 'WR': 'Receptor', 'TE': 'Ala cerrada', 'OL': 'Línea ofensiva', 'DL': 'Línea defensiva',
        'LB': 'Linebacker', 'DB': 'Back defensivo', 'CB': 'Esquinero', 'S': 'Safety', 'K': 'Pateador', 'P': 'Despejador', 'LS': 'Long snapper', 'PB': 'H-back'}
NATN = {'usa': 'Estados Unidos', 'can': 'Canadá', 'mex': 'México', 'mexico': 'México', 'estados unidos': 'Estados Unidos', 'eua': 'Estados Unidos', 'eu': 'Estados Unidos', 'canada': 'Canadá'}


def nat_key(x):
    """Clave única de nacionalidad (usa/can/mex) sin importar cómo venga escrita en la hoja o en el roster."""
    k = G.norm(x or '').strip()
    return {'mexico': 'mex', 'estados unidos': 'usa', 'eua': 'usa', 'eu': 'usa', 'canada': 'can'}.get(k, k)


AGES = {}
_ap = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lfa_edades_2026.txt')
if os.path.exists(_ap):
    for _l in open(_ap, encoding='utf-8'):
        if '|' in _l and not _l.startswith('#'):
            _n, _a = _l.strip().rsplit('|', 1)
            AGES[re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', _n.lower()).encode('ascii', 'ignore').decode())] = _a


def age_of(p):
    return AGES.get(re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', p['name'].lower()).encode('ascii', 'ignore').decode()))


# ---------- Temporadas en la ONEFA (MexFBA) para jugadores de la LFA que ya no tienen perfil de la ONEFA ----------
_MXL = None
LFA_USED = set()   # ids de MexFBA que quedaron en un perfil de la LFA
LFA_PID_URL = {}   # id de MexFBA -> perfil de la LFA que se quedó con sus números
POSIBLE = {}   # id de MexFBA -> (perfil LFA, equipo LFA, nombre): mismo nombre exacto y sin procedencia en la hoja (no se unen)
LFA_OWN = []   # perfiles propios de la LFA que se escribieron (para unificar con la ONEFA)


def _team_codes(txt):
    """Equipo de procedencia escrito en la hoja o en el roster -> claves de equipo de la ONEFA."""
    out = set()
    parts = [x for x in re.split(r';|/', txt or '') if x.strip()]
    if len(parts) > 1:   # «Borregos CEM; Zaragoza Hurricanes»: cada parte por separado
        for x in parts:
            out |= _team_codes(x)
        return out
    txt = re.sub(r'\((?:onefa|ya no compite|liga mayor)[^)]*\)', '', txt or '', flags=re.I)
    txt = re.sub(r'^\s*(?:ex-?jugador(?:es)?\s+de(?:\s+los)?|ex)\s+', '', txt, flags=re.I).strip(' .')
    key = txt.strip().lower()
    if key in H.ORIGIN:
        out.add(H.ORIGIN[key][1])
    n, u = onefa_canon(txt or '')
    if u:
        sl = u.rstrip('/').split('/')[-1]
        out |= {k for k, v in G.SLUG.items() if v == sl} | {k for k, v in G.NSLUG.items() if v == sl}
    return out


def _mx_lfa():
    """MexFBA por jugador (id de MexFBA) que no quedó ligado a ningún perfil de la ONEFA."""
    global _MXL
    if _MXL is not None:
        return _MXL
    _MXL = {}
    import mexfba as MX, temporadas as TPS
    M = MX.load()
    if not M or not os.path.exists(IDS_ONEFA):
        return _MXL
    P0 = [dict(v) for v in json.load(open(IDS_ONEFA, encoding='utf-8')).values() if v.get('url')]
    MX.attach(P0, G.YEAR)
    used = set(MX.LINK)
    cols = {'of': M['O'], 'df': M['D'], 'kk': M['K']}
    for c in M['comps'].values():
        yr = int(c['info']['fechaI'][:4])
        if yr < 2021 or yr > G.YEAR:   # mismas temporadas que los récords: antes de 2021 MexFBA está incompleto
            continue
        liga = '14G' if '14 Grandes' in c['name'] else 'NAC'
        for sec in ('of', 'df', 'kk'):
            for r in c[sec]:
                if r[0] in used or r[0] not in M['P']:
                    continue
                code = TPS.TM2.get(M['teams'].get(r[1], ''), '')
                if not code:
                    continue
                q = _MXL.setdefault(r[0], {'pid': r[0], 'name': M['P'][r[0]][0], 'rows': {}})
                q['rows'].setdefault((yr, liga, code), {})[sec] = {k_: MX._num(v) for k_, v in zip(cols[sec], r[2:])}
    return _MXL


# Universidades en la ONEFA confirmadas a mano para jugadores del roster de la LFA (la procedencia del roster oficial no la controlamos):
# sin procedencia, o que se cambiaron de escuela (la LFA solo da la última). Nombre como viene en el roster -> equipos de la ONEFA.
PROC_EXTRA = {'Axel Ariel Montini': 'Auténticos Tigres', 'Marco Antonio Antillon Chico': 'Borregos Monterrey', 'Ricardo Moran Benita': 'Auténticos Tigres',
              'Jesús Adrián Juarez Dávila': 'Águilas UACH',
              'Andrik Ameth Villafán Fuentes': 'Leones Anáhuac Norte', 'Brandon Vicente Niebla Luna': 'Pumas Acatlán'}
PROC_EXTRA = {G.norm(k): v for k, v in PROC_EXTRA.items()}


def onefa_mx(name, procedencia, url=None):
    """[(año, liga, equipo, stats)] de MexFBA para este jugador, si su procedencia es un equipo de la ONEFA y el nombre coincide sin dudas."""
    import mexfba as MX
    codes = _team_codes(procedencia)
    if G.norm(name) in PROC_EXTRA:
        codes |= _team_codes(PROC_EXTRA[G.norm(name)])
    if not codes:
        if os.environ.get('LMU_MXLOG') and procedencia:
            open(os.environ['LMU_MXLOG'] + '.nocode', 'a', encoding='utf-8').write(f"{name}|{procedencia}\n")
        return []
    tn = MX.toks(name)
    hits = [q for q in _mx_lfa().values() if any(k[2] in codes for k in q['rows'])
            and (MX._fz(MX.toks(q['name']), tn) or MX._loose(MX.toks(q['name']), tn))]
    if not hits:   # mismo nombre de pila y apellido con otra ortografía («Cortes» = Cortéz), solo si hay uno
        import difflib
        hits = [q for q in _mx_lfa().values() if any(k[2] in codes for k in q['rows']) and len(MX.toks(q['name'])) > 1 and tn and MX.toks(q['name'])[0] == tn[0]
                and any(difflib.SequenceMatcher(None, a, b).ratio() >= 0.8 for a in MX.toks(q['name'])[1:] for b in tn[1:])]
        if len(hits) != 1:
            hits = []
    if not hits:
        if os.environ.get('LMU_MXLOG'):
            open(os.environ['LMU_MXLOG'] + '.miss', 'a', encoding='utf-8').write(f"{name}|{procedencia}|{','.join(sorted(codes))}\n")
        return []
    # el mismo jugador puede tener dos ids en MexFBA (temporadas distintas); dos jugadores distintos no se juntan
    yrs = [y[0] for q in hits for y in q['rows']]
    if len(yrs) != len(set(yrs)) or len({' '.join(MX.toks(q['name'])) for q in hits}) > 1:
        return []
    if os.environ.get('LMU_MXLOG'):
        open(os.environ['LMU_MXLOG'], 'a', encoding='utf-8').write(f"{name}|{procedencia}|{'; '.join(q['name'] + ' ' + ','.join(f'{y}{c}' for y, _, c in q['rows']) for q in hits)}\n")
    LFA_USED.update(q['pid'] for q in hits)
    if url:
        LFA_PID_URL.update({q['pid']: url for q in hits})
    return sorted([(yr, liga, code, st) for q in hits for (yr, liga, code), st in q['rows'].items()], reverse=True)


def punto(t):
    """Cierra la oración con punto sin duplicarlo («Monterrey, N.L.» no queda «N.L..»)."""
    t = (t or '').rstrip()
    return t if not t or t[-1] in '.!?…' else t + '.'


def posible_onefa(name):
    """Un solo histórico de MexFBA con exactamente el mismo nombre (sin acentos), que no quedó en ningún perfil."""
    import mexfba as MX
    tn = MX.toks(name)
    if len(tn) < 2:
        return None
    hits = [q for q in _mx_lfa().values() if q['pid'] not in LFA_USED and MX.toks(q['name']) == tn]
    return hits[0] if len(hits) == 1 else None


SPURL = {}   # perfil → estadísticas 2026 (load_stats), para la línea de la imagen para compartir


def sp_line(sp, pos):
    """Una línea con la estadística principal de la temporada según la posición (como EX.pstat de la ONEFA)."""
    s = sp.get('s', {})
    f = lambda x: f'{int(x):,}'
    out = {}
    if 'P' in s and s['P'][1]:
        out['P'] = f'{f(s["P"][2])} yds de pase · {int(s["P"][3])} TD'
    if 'R' in s and s['R'][0]:
        out['R'] = f'{f(s["R"][1])} yds por tierra · {int(s["R"][2])} TD'
    if 'C' in s and s['C'][1]:
        out['C'] = f'{f(s["C"][2])} yds de recepción · {int(s["C"][3])} TD'
    if 'D' in s and sum(s['D']):
        d = s['D']
        out['D'] = f'{int(d[0] + d[1])} tackles' + (f' · {d[2]:g} sacks' if d[2] else '') + (f' · {int(d[4])} INT' if d[4] else '')
    pref = {'QB': 'P', 'RB': 'R', 'FB': 'R', 'WR': 'C', 'TE': 'C'}.get((pos or '').upper(), 'D')
    return out.get(pref) or next(iter(out.values()), '')


def _ppos(m):
    """« (LB)» después del nombre; nada si el movimiento no trae posición (sin «()» vacío)."""
    return f' ({e(m["posicion"])})' if (m.get('posicion') or '').strip() else ''


SPREG = {}   # perfil → estadísticas 2026 solo de temporada regular


def lfa_stats_section(p, TN):
    """Estadísticas LFA de la temporada pasada en el perfil: las mismas tablas que el perfil de la ONEFA (jugadores.mb_tables),
    con los números de /lfa/estadisticas/jugadores/ (stats.lfa.mx). Con playoffs y, aparte, solo temporada regular."""
    sp = SPURL.get(p.get('url'))
    if not sp:
        return ''
    import extras as EX
    import jugadores as J
    def mb_of(x):
        rows = stats_rows([x], TN)
        if not rows:
            return {}
        mb = {}
        for c, v in rows[0][9].items():
            ks = EX.SKEYS.get(c) or (['TD'] if c == 'tdt' else [])
            mb[c] = dict(zip(ks, v))
        mb.pop('tdt', None)   # la LFA sí separa los TD por tierra y por recepción
        if 'passing' in mb:   # columnas que la LFA sí publica: yardas por juego y capturas
            P_ = x['s'].get('P') or []
            if mb['passing'].get('JJ'):
                mb['passing']['YDS/J'] = mb['passing']['YDS'] / mb['passing']['JJ']
            if len(P_) > 6:
                mb['passing']['SACS'] = P_[6]
        return mb
    full, reg = mb_of(sp), mb_of(SPREG[p['url']]) if p.get('url') in SPREG else {}
    if not full:
        return ''
    eq = tname(TN, sp['k'])
    out = (f'<h3 style="font-size:var(--fs-20);margin:18px 0 0">Estadísticas LFA {PREV["season"]}</h3>'
           f'<p class="gm-meta">Con {e(eq)} · temporada completa, con playoffs ({sp["g"]} {"juego" if sp["g"] == 1 else "juegos"}) · fuente: estadísticas oficiales de la LFA. JJ = juegos jugados.</p>'
           f'<div class="st">{J.mb_tables(full)}</div>')
    if reg and reg != full:
        out += (f'<h3 style="font-size:var(--fs-20);margin:18px 0 0">Solo temporada regular {PREV["season"]}</h3><p class="gm-meta">Sin playoffs.</p>'
                f'<div class="st">{J.mb_tables(reg)}</div>')
    return out


def lfa_player_page(p, k, TN, JCSS, draft=None, mov=None):
    """Perfil de jugador de la LFA: mismo diseño que el perfil de la ONEFA (muñequito, cifras y trayectoria)."""
    T = {'n': tname(TN, k), 'url': team_path(k), 'img': f'/img/lfa/{k}.png'}
    num = int(p['n']) if p['n'].isdigit() else None
    skin = AV.SKIN[zlib.crc32(p['name'].encode('utf-8')) % len(AV.SKIN)]
    av = AV.svg(num, AV.uniform('LFA', k), 112, seed=p['name'], build=PBUILD.get(p['pos'], 'mid'), skin=skin, pos=p['pos'] or '',
                title=f'Muñequito con el uniforme de {e(T["n"])}' + (f' y el número {num}' if num is not None else ''))
    pos = POSN.get(p['pos'], p['pos'])
    nav, ld_b = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Equipos', '/lfa/equipos/'), (T['n'], T['url']), (p['name'], None)])
    h_ = p['h'] if p['h'] not in ('', '-') else ''
    w_ = p['w'] if p['w'] not in ('', '-') else ''
    for m_ in ([mov] if mov else []) + list(p.get('movs', [])):   # el roster no las tiene: las de Movimientos
        h_ = h_ or (m_.get('estatura') or '').replace('m', '').strip()
        w_ = w_ or (m_.get('peso') or '').lower().replace('kg', '').strip()
        if not p.get('nat') and m_.get('nacionalidad'):
            p['nat'] = m_['nacionalidad']
    p['nat'] = nat_key(p.get('nat'))
    oh, og = origin(p['u'])
    _u = sorted(p.get('movs', []), key=lambda m_: m_.get('fecha') or '')[-1:] if not (mov or draft) else []
    _ua = (_u[0].get('a') or '').strip().upper() if _u else ''
    TH = {'n': tname(TN, _ua), 'url': team_path(_ua), 'img': f'/img/lfa/{_ua}.png'} if _ua in SHORT and _ua != k else T   # equipo de hoy en el encabezado
    head = (f'<div class="ph"><div class="av">{av}</div><div>' + (f'<div class="num">#{num}</div>' if num is not None and TH is T else '')
            + f'<h1{" class=lng" if max(len(x) for x in p["name"].split()) >= 10 else ""}>{e(p["name"])}</h1><div class="sub2"><a class="tl" href="{TH["url"]}"><img src="{TH["img"]}" alt="" width="24" height="24" style="image-rendering:pixelated">{e(TH["n"])}</a><span>{e(pos)}{" · " + e(NATN.get(p["nat"], "")) if p["nat"] in ("usa", "can") else ""}</span></div></div></div>')
    ftin = lambda h: (lambda i: f"{int(i // 12)}'{round(i % 12)}\"")(float(h) * 100 / 2.54)
    ag = age_of(p)
    tiles = [(ag or '—', 'Edad', 'años (2026)' if ag else ''), (h_ or '—', 'Estatura', ftin(h_) if h_ else ''), (w_ or '—', 'Peso', f'{round(float(w_) * 2.2046)} lb' if w_ else ''), (e(p['pos'] or '—'), 'Posición', ''),
             (e(NATN.get(p['nat'], p['nat'] or '—')), 'Nacionalidad', '')]
    tiles = tiles[:4] if ag else tiles[1:]
    body = nav + head + '<div class="pf">' + ''.join(f'<div><b>{v}</b>{f"<small>{s_}</small>" if s_ else ""}<span>{l}</span></div>' for v, l, s_ in tiles) + '</div>'
    if mov:
        cuando = mov_fecha(mov.get('fecha'))
        if G.norm(mov.get('tipo', '')) == 'trade':
            de_ = mov.get('de', '').upper()
            txt = f'Llegó a {e(T["n"])} en un trade' + (f' con {e(tname(TN, de_))}' if de_ in SHORT else '') + f' ({cuando}).'
        elif G.norm(mov.get('tipo', '')).startswith('renov'):
            txt = f'Renovó con {e(T["n"])} ({cuando}).'
        else:
            txt = f'Firmó con {e(T["n"])} ({cuando})' + (' como agente libre' if G.norm(mov.get('de', '')) == 'agente libre' else '') + '.'
        if mov.get('detalle'):
            txt += ' ' + punto(e(mov['detalle']))
        if mov.get('perfil'):   # notas largas: solo en el perfil, no en la lista de movimientos
            txt += ' ' + punto(e(mov['perfil']))
        body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Temporada {SEASON}</h2><p class="gm-meta">{txt} Sus estadísticas de la LFA aparecerán aquí cuando arranque la temporada. '
                 f'<a href="/lfa/movimientos/">Todos los movimientos →</a></p>')
    elif draft:
        body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Draft {SEASON}</h2><p class="gm-meta">{e(T["n"])} lo eligió en la {draft["ronda"]}.ª ronda, selección {draft["pick"]}, del '
                 f'<a href="/lfa/draft/">Draft LFA {SEASON}</a>{" (draft de expansión)" if str(draft["ronda"]).isdigit() and int(draft["ronda"]) >= 7 else ""}. Sus estadísticas de la LFA aparecerán aquí cuando arranque la temporada.</p>')
    else:
        def _mv_txt(m_):
            a_, de_ = m_.get('a', '').upper(), m_.get('de', '').upper()
            if a_ not in SHORT:
                if de_ not in SHORT:
                    return ''
                t_ = f'Sale de {e(tname(TN, de_))} ({mov_fecha(m_.get("fecha"))})' + (f' rumbo a {e(m_["a"].strip())}.' if (m_.get('a') or '').strip() else '.')
                return ' '.join([t_] + [punto(e(x)) for x in (m_.get('detalle', ''), m_.get('perfil', '')) if x])
            if G.norm(m_.get('tipo', '')) == 'trade':
                t_ = f'Llegó a {e(tname(TN, a_))} en un trade' + (f' con {e(tname(TN, de_))}' if de_ in SHORT else '') + f' ({mov_fecha(m_.get("fecha"))}).'
            elif a_ == de_ or G.norm(m_.get('tipo', '')).startswith('renov'):
                t_ = f'Renovó con {e(tname(TN, a_))} ({mov_fecha(m_.get("fecha"))}).'
            else:
                t_ = f'Firmó con {e(tname(TN, a_))} ({mov_fecha(m_.get("fecha"))}).'
            return ' '.join([t_] + [punto(e(x)) for x in (m_.get('detalle', ''), m_.get('perfil', '')) if x])
        mvt_ = ' '.join(x for x in (_mv_txt(m_) for m_ in p.get('movs', [])) if x)
        # dato distinto entre el roster oficial 2026 y el anuncio del movimiento: se muestran los dos, cada uno con su fuente y temporada
        _mu = sorted(p.get('movs', []), key=lambda m_: m_.get('fecha') or '')[-1:]
        if _mu:
            m_ = _mu[0]
            fu_ = re.sub(r'\s*\((?:Instagram|redes sociales)\)', '', (m_.get('fuente') or '').split(';')[0]).strip() or 'el anuncio del equipo'
            hm_ = (m_.get('estatura') or '').replace('m', '').strip()
            nm_ = re.sub(r'\D', '', m_.get('numero') or '')
            ph_ = p['h'] if p['h'] not in ('', '-') else ''
            dif = []
            if hm_ and ph_ and hm_ != ph_:
                dif.append(f'{e(fu_)} lo presenta con {e(hm_)} m; el roster oficial de la LFA {PREV["season"]} dice {e(ph_)} m.')
            if nm_ and p['n'].isdigit() and nm_ != p['n']:
                dif.append(f'Para {SEASON} aparece con el #{nm_} según {e(fu_)} (sin confirmar en el roster oficial); en {PREV["season"]} jugó con el #{e(p["n"])}.')
            if dif:
                mvt_ = (mvt_ + ' ' if mvt_ else '') + ' '.join(dif)
        if mvt_:
            body += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Temporada {SEASON}</h2><p class="gm-meta">{mvt_} <a href="/lfa/movimientos/">Todos los movimientos →</a></p>'
        body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Temporada {PREV["season"]}</h2><p class="gm-meta">Roster de {e(T["n"])} en la LFA {PREV["season"]}.'
                 + ('' if SPURL.get(p.get('url')) else ' Las estadísticas individuales de la LFA aparecerán aquí.') + '</p>')
    body += lfa_stats_section(p, TN)
    mxs = onefa_mx(p['name'], p.get('u', ''), p.get('url'))
    LFA_OWN.append({'name': p['name'], 'u': p.get('u', ''), 'url': p.get('url'), 'k': k, 'pos': p.get('pos', ''), 'n': p.get('n', ''), 'mx': bool(mxs),
                    'kind': 'draft' if draft else ('mov' if mov else 'roster')})
    if mxs:   # sus temporadas en la ONEFA (mismo bloque que el perfil de la ONEFA)
        import mexfba as MX
        body += MX.section({'mx': mxs}, jteam).replace('Temporadas anteriores en la Liga Mayor', 'Sus temporadas en la Liga Mayor ONEFA')
    tl = lambda k_: f'<a href="{team_path(k_)}" style="display:inline-flex;gap:6px;align-items:center;color:inherit"><img src="/img/lfa/{k_}.png" alt="" width="22" height="22" style="image-rendering:pixelated">{e(tname(TN, k_))}</a>'
    rows = [(str(SEASON if (draft or mov) else PREV['season']), tl(k), 'LFA (Draft)' if draft else 'LFA')]
    sub_ = lambda m_: f'<div style="font-size:var(--fs-12);color:var(--muted);margin-left:28px">{e(m_.get("tipo", ""))} · {mov_fecha(m_.get("fecha"))}</div>'
    for m_ in p.get('movs', []):
        a_ = (m_.get('a') or '').strip()
        if a_.upper() in SHORT and (a_.upper() != k or not (draft or mov)):
            if a_.upper() == k and rows and rows[0][0] == str(SEASON):
                continue
            rows.insert(0, (str(SEASON), tl(a_.upper()) + sub_(m_), 'LFA'))
        elif a_ and a_.upper() not in SHORT:   # sale de la LFA: a otra liga o a otro país
            lg = re.search(r'\(([^)]+)\)', a_)
            rows.insert(0, (str(SEASON), e(re.sub(r'\s*\([^)]*\)', '', a_)) + sub_(m_), e(lg.group(1)) if lg else 'Fuera de la LFA'))
    if mov and mov.get('trayectoria'):
        for it in [x.split('|') for x in mov['trayectoria'].split(';') if x.strip()][::-1]:
            it = [y.strip() for y in it] + ['', '', '']
            rows.append((e(it[0]), e(it[1]), e(it[2])))
    elif mxs:
        for yr_, lg_, k_, st_ in mxs:
            try:
                T_ = jteam(lg_, k_)
                t_ = f'<a href="{T_["url"]}" style="display:inline-flex;gap:6px;align-items:center;color:inherit"><img src="{T_["img"]}" alt="" width="22" height="22" style="image-rendering:pixelated">{e(T_["n"])}</a>'
            except Exception:
                t_ = e(k_)
            rows.append((str(yr_), t_ + (f'<div style="font-size:var(--fs-12);color:var(--muted);margin-left:28px">{e(MX.summary(st_))}</div>' if MX.summary(st_) else ''), 'ONEFA' if lg_ == '14G' else 'ONEFA Nac.'))
    elif mov:
        if p['u']:
            rows.append(('Antes', e(p['u']), ''))
    elif p['u']:
        rows.append(('Antes', oh, 'ONEFA' if og else 'Universidad'))
    if not mxs and not (p.get('u') or '').strip():   # sin procedencia: si hay un histórico con el mismo nombre, se sugiere (no se une)
        q_ = posible_onefa(p['name'])
        if q_:
            POSIBLE[q_['pid']] = (p.get('url'), T['n'], p['name'])
            rows.append(('¿Antes?', f'<!--POS:{q_["pid"]}-->', 'ONEFA'))
    body += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Trayectoria</h2><div class="tbl-box"><table class="qs tray"><thead><tr><th>Año</th><th class="team">Equipo</th><th>Liga</th></tr></thead><tbody>'
             + ''.join(f'<tr><td>{y}</td><td class="team" style="text-align:left">{t_}</td><td>{l_}</td></tr>' for y, t_, l_ in rows) + '</tbody></table></div>')
    mates = [q for q in R_ALL.get(k, []) if q is not p and q['pos'] == p['pos'] and q.get('url')][:12]
    if mates:
        body += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Otros {e(p["pos"])} de {e(T["n"])}</h2><div class="pl2">' + ''.join(
            f'<a href="{q["url"]}"><span class="n">{e(q["n"])}</span><span>{e(q["name"])}</span><small>{e(q["pos"])}</small></a>' for q in mates) + '</div>'
    body += f'<div class="more" style="margin-top:14px"><a href="{T["url"]}#roster">Roster completo de {e(T["n"])} →</a><a href="/lfa/de-la-onefa/">Jugadores de la ONEFA en la LFA →</a></div>'
    body += ('<p class="note">' + fuente_corta(mov.get('fuente')) if mov else '<p class="note">Selección, posición y procedencia: Draft LFA ' + str(SEASON) + '; estatura y peso, cuando los hay: publicación del equipo.' if draft else '<p class="note">Nombre, número, posición, estatura, peso y procedencia: roster oficial de la LFA (stats.lfa.mx).') + ' ¿Ves un dato equivocado? <a href="/contacto/">Avísanos</a>. Sitio no oficial; no está afiliado a la LFA.</p>'
    # equipo de hoy: el del último movimiento (si se fue de la LFA, el título lo dice)
    ult = sorted(p.get('movs', []), key=lambda m_: m_.get('fecha') or '')[-1:] if not (mov or draft) else []
    ua = (ult[0].get('a') or '').strip() if ult else ''
    if ua and ua.upper() in SHORT and ua.upper() != k:
        hoy, ld_team = f'{pos} de {tname(TN, ua.upper())}', tname(TN, ua.upper())
    elif ua and ua.upper() not in SHORT:
        hoy, ld_team = f'{pos}, ex {T["n"]}; {SEASON} en {re.sub(r"\s*\([^)]*\)", "", ua)}', None
    else:
        hoy, ld_team = f'{pos} de {T["n"]}', T['n']
    person = {'@context': 'https://schema.org', '@type': 'Person', 'name': p['name'], 'url': G.URL + p['url']}
    if ld_team:
        person['memberOf'] = {'@type': 'SportsTeam', 'name': ld_team, 'sport': 'Fútbol americano'}
    title = f"{p['name']} · {hoy}" + (' (LFA)' if ld_team else '') + ' | LFA Unofficial'
    desc = f"{p['name']}: {hoy}" + (f', #{num}' if num is not None else '') + (f', {h_} m' if h_ else '') + (f', {w_} kg' if w_ else '') + '. Perfil y trayectoria.'
    # imagen para compartir: plantilla JUGADOR (la misma de los 14 Grandes)
    import ogcards as O
    _av = re.search(r'src="(/img/av/[0-9a-f]+\.png)"', av)
    _sp = SPURL.get(p.get('url'))
    _st = sp_line(_sp, p.get('pos')) if _sp else ''
    _og = O.player(p['url'] + 'og.png', 'lfa', p['name'], _av.group(1) if _av else None, AV.uniform('LFA', k).get('j'), num, T['img'], T['n'], pos,
                   f'{PREV["season"]}: {_st}' if _st else '', [(ag, 'Años'), (f'{h_} m' if h_ else None, 'Estatura'), (f'{w_} kg' if w_ else None, 'Peso')])
    html_ = G.page(title, desc, p['url'], JCSS + body, [ld_b, person], og_type='profile', og_img=_og).replace(G.foot_for('onefa'), G.foot_for('lfa'), 1)
    return html_.replace('</head>', '<meta name="lmu-liga" content="lfa"></head>', 1)


R_ALL = {}


def roster_html(k, R):
    P = R.get(k)
    if not P:
        return ''
    P = sorted(P, key=lambda p: (int(p['n']) if p['n'].isdigit() else 999, p['name']))
    rows, n_onefa = '', 0
    for p in P:
        oh, og = origin(p['u'])
        n_onefa += 1 if og else 0
        hw = ' · '.join(x for x in ((p['h'] + ' m') if p['h'] not in ('', '-') else '', (p['w'] + ' kg') if p['w'] not in ('', '-') else '') if x)
        rows += (f'<tr data-u="{ {g: l for g, _, l in GRUPOS}.get(grupo(p["pos"]), "x")}" data-q="{e(G.norm(p["name"] + " " + p["pos"] + " " + re.sub("<[^>]+>", " ", oh or "")))}"><td>{e(p["n"])}</td><td class="tm"><b>{f'<a href="{p["url"]}" style="color:inherit">{e(p["name"])}</a>' if p.get("url") else e(p["name"])}</b>{"<span class=ox> · extranjero</span>" if p["nat"] in ("usa", "can") else ""}<div class="om">{oh}</div></td>'
                 f'<td>{e(p["pos"])}</td><td class="tm hp">{oh}</td><td class="hm">{hw or "—"}</td></tr>')
    return (f'<h2 id="roster" style="font-size:var(--fs-28);margin-top:22px">Roster {PREV["season"]}</h2>'
            f'<p class="gm-meta">{len(P)} jugadores; {n_onefa} vienen de equipos que hoy juegan la Liga Mayor de la ONEFA (toca el equipo para ver su página). '
            + (f'Los que llegan para {SEASON} están en <a href="#nuevos">Nuevos para {SEASON}</a>.</p>' if DRAFT_OVER else f'El roster {SEASON} se arma en el Draft del {DRAFT_DATE[1].split(",")[0]} y en la pretemporada.</p>')
            + f'<div class="tbl-box"><table class="lt lr rf"><thead><tr><th>#</th><th class="tm">Jugador</th><th>Pos</th><th class="tm hp">Procedencia</th><th class="hm">Est. · peso</th></tr></thead><tbody>{rows}</tbody></table></div>'
            + '<p class="note">Roster oficial de la LFA (stats.lfa.mx). «Procedencia» es la universidad donde jugó antes de llegar a la liga.</p>')


# Grupos de posición para armar el roster por unidad y medir lo que le falta a cada equipo
GRUPOS = [('QB', 'Quarterback', 'of'), ('RB', 'Corredor', 'of'), ('WR/TE', 'Receptor y ala cerrada', 'of'), ('OL', 'Línea ofensiva', 'of'),
          ('DL', 'Línea defensiva', 'de'), ('LB', 'Linebacker', 'de'), ('DB', 'Back defensivo', 'de'), ('K/P', 'Pateador', 'st')]
LADO = [('of', 'Ofensiva'), ('de', 'Defensiva'), ('st', 'Equipos especiales')]


def grupo(pos):
    """Grupo de una posición ('TE/WR' → WR/TE, 'OT' → OL, 'S' → DB). None si no hay posición clara (p. ej. «Defensa»)."""
    x = re.split(r'[/,\s]+', (pos or '').upper().strip())[0]
    return {'QB': 'QB', 'RB': 'RB', 'FB': 'RB', 'WR': 'WR/TE', 'TE': 'WR/TE', 'OL': 'OL', 'OT': 'OL', 'OG': 'OL', 'IOL': 'OL', 'C': 'OL', 'G': 'OL',
            'DL': 'DL', 'DE': 'DL', 'DT': 'DL', 'NT': 'DL', 'LB': 'LB', 'ILB': 'LB', 'OLB': 'LB', 'DB': 'DB', 'CB': 'DB', 'S': 'DB', 'FS': 'DB', 'SS': 'DB',
            'K': 'K/P', 'P': 'K/P', 'LS': 'K/P'}.get(x)


def ref_grupos(R):
    """Cuántos jugadores tuvo en promedio cada grupo en los rosters LFA de la temporada pasada (la referencia para «le faltan»)."""
    T = [P for P in R.values() if P]
    if not T:
        return {}, 0
    c = {g: 0 for g, _, _ in GRUPOS}
    for P in T:
        for x in P:
            g = grupo(x.get('pos'))
            if g:
                c[g] += 1
    return {g: round(v / len(T)) for g, v in c.items()}, round(sum(len(P) for P in T) / len(T))


def llegadas(k):
    """Quién llega a este equipo para la temporada que viene (Draft, trades, firmas, renovaciones)."""
    def hw(h, w):
        h, w = (h or '').replace('m', '').strip(), (w or '').lower().replace('kg', '').strip()
        return ' · '.join(x for x in ((h + ' m') if h not in ('', '-') else '', (w + ' kg') if w not in ('', '-') else '') if x) or '—'
    rows = []
    for d in DPICKS:
        if d.get('k') != k or not d.get('jugador') or G.norm(d['jugador']).startswith('seleccion anulada'):
            continue
        pr = (f'<a href="{d["onefa_url"]}">{e(d["onefa"])}</a>' if d.get('onefa') and d.get('onefa_url') else e(d.get('onefa') or '—'))
        rows.append(dict(o=0, pick=d['pick'], n='', name=d['jugador'], url=d.get('url'), pos=d.get('pos', ''), how=f'Draft · pick {d["pick"]} ({rnd(d["pick"] - 1)}.ª ronda)', pr=pr, hw=hw(d.get('h'), d.get('w')), tipo='draft'))
    for m in MOVS:
        if (m.get('a') or '').upper() != k:
            continue
        t = (m.get('tipo') or 'Firma').strip()
        de_ = (m.get('de') or '').upper()
        how = (f'Trade · de {e(SHORT[de_])}' if t.lower() == 'trade' and de_ in SHORT else 'Renovación' if t.lower().startswith('renov') else f'{e(t)} · {mov_fecha(m.get("fecha"))}')
        rows.append(dict(o=1 if t.lower() != 'trade' else 0, pick=999, n=re.sub(r'\D', '', m.get('numero', '')), name=m['jugador'], url=m.get('url'), pos=m.get('posicion', ''), how=how,
                         pr=e(m.get('procedencia') or '—'), hw=hw(m.get('estatura'), m.get('peso')), tipo='renov' if t.lower().startswith('renov') else 'trade' if t.lower() == 'trade' else 'firma'))
    for r in rows:
        r['g'] = grupo(r['pos'])
    return rows


def nuevos_html(k, TN, roster=False):
    """Roster 2027 en construcción: quién llega a este equipo. roster=True: el equipo no tiene roster de la temporada pasada,
    así que esta tabla ES su roster (sale en su lugar, con id=roster) y se arma por unidad: ofensiva, defensiva y equipos especiales."""
    rows = llegadas(k)
    if not rows:
        return ''
    gi = {g: i for i, (g, _, _) in enumerate(GRUPOS)}
    def tabla(rs):
        rs = sorted(rs, key=lambda r: (gi.get(r['g'], 99), r['o'], r['pick'], r['name']))
        side = {g: l for g, _, l in GRUPOS}
        trs = ''.join(f'<tr data-u="{side.get(r["g"], "x")}" data-q="{e(G.norm(r["name"] + " " + r["pos"] + " " + re.sub("<[^>]+>", " ", r["pr"] + " " + r["how"])))}"><td>{r["n"] or "—"}</td><td class="tm"><b>{f"<a href=\"{r["url"]}\" style=\"color:inherit\">{e(r["name"])}</a>" if r["url"] else e(r["name"])}</b>'
                      f'<div class="om">{r["how"]}{"" if r["pr"] == "—" else " · " + r["pr"]}</div></td><td>{e(r["pos"]) or "—"}</td>'
                      f'<td class="tm hp">{r["how"]}</td><td class="tm hp">{r["pr"]}</td><td class="hm">{r["hw"]}</td></tr>' for r in rs)
        return (f'<div class="tbl-box"><table class="lt lr rf"><thead><tr><th>#</th><th class="tm">Jugador</th><th>Pos</th><th class="tm hp">Cómo llega</th><th class="tm hp">Procedencia</th><th class="hm">Est. · peso</th></tr></thead><tbody>{trs}</tbody></table></div>')
    nd = sum(1 for r in rows if r['tipo'] == 'draft')
    if roster:
        side = {g: l for g, _, l in GRUPOS}
        body = ''
        for l, nm in LADO + [('x', 'Posición por confirmar')]:
            rs = [r for r in rows if side.get(r['g'], 'x') == l]
            if rs:
                body += f'<h3 class="rfh" style="font-size:var(--fs-20);margin:16px 0 6px">{nm} <span class="ox" style="font-size:var(--fs-14)">· {len(rs)}</span></h3>' + tabla(rs)
        return (f'<h2 id="roster" style="font-size:var(--fs-28);margin-top:22px">Roster {SEASON}</h2>'
                f'<p class="gm-meta">En construcción: {len(rows)} jugadores hasta ahora, {nd} del <a href="/lfa/draft/">Draft</a> y {len(rows) - nd} por firma o trade. '
                f'El roster oficial {SEASON} lo publica la LFA en la pretemporada.</p>' + body +
                '<p class="note">Fuentes: Draft y movimientos oficiales de la LFA y de los equipos. «Procedencia» es el equipo de la ONEFA o la universidad de donde viene.</p>')
    return (f'<h2 id="nuevos" style="font-size:var(--fs-28);margin-top:22px">Nuevos para {SEASON}</h2>'
            f'<p class="gm-meta">{len(rows)} jugadores llegan o renuevan para {SEASON}: {nd} del <a href="/lfa/draft/">Draft</a> y {len(rows) - nd} por firma, trade o renovación. '
            f'El roster oficial {SEASON} lo publica la LFA en la pretemporada.</p>' + tabla(rows) +
            '<p class="note">Fuentes: Draft y movimientos oficiales de la LFA y de los equipos. «Procedencia» es el equipo de la ONEFA o la universidad de donde viene.</p>')


RFILTRO = ('<div class="drf" id="rfu"><button type="button" data-v="" aria-pressed="true">Todos</button><button type="button" data-v="of" aria-pressed="false">Ofensiva</button>'
           '<button type="button" data-v="de" aria-pressed="false">Defensiva</button><button type="button" data-v="st" aria-pressed="false">Equipos especiales</button></div>'
           '<input id="rfq" class="srch" type="search" placeholder="Buscar jugador, posición o procedencia" aria-label="Buscar en el roster" autocomplete="off"><p class="sub" id="rfn" hidden>Nadie coincide con la búsqueda.</p>'
           r"""<script>(function(){const q=document.getElementById('rfq'),bs=[...document.querySelectorAll('#rfu button')];let u='';
const nm=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
function go(){const t=nm(q.value).split(/\s+/).filter(Boolean);let any=0;document.querySelectorAll('table.rf').forEach(tb=>{let n=0;tb.querySelectorAll('tbody tr').forEach(r=>{const ok=(!u||r.dataset.u===u)&&t.every(w=>(r.dataset.q||'').includes(w));r.hidden=!ok;if(ok)n++});
const box=tb.closest('.tbl-box');box.hidden=!n;const h=box.previousElementSibling;if(h&&h.classList.contains('rfh'))h.hidden=!n;any+=n});document.getElementById('rfn').hidden=!!any}
q.addEventListener('input',go);bs.forEach(b=>b.addEventListener('click',()=>{u=b.dataset.v;bs.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));go()}))})();</script>""")


LIDER = [('P', 2, 'líder del equipo en yardas por pase'), ('R', 1, 'líder del equipo en yardas por tierra'), ('C', 2, 'líder del equipo en yardas por recepción'),
         ('D', 0, 'líder del equipo en tackles'), ('D', 2, 'líder del equipo en sacks'), ('D', 4, 'líder del equipo en intercepciones')]


def faltan_html(k, R, SP):
    """Análisis de lo que tiene el equipo para la temporada que viene y lo que le falta en la agencia libre."""
    rows = llegadas(k)
    REF, tot = ref_grupos(R)
    if not REF:
        return ''
    nombre = {g: n for g, n, _ in GRUPOS}
    plur = {'QB': ('quarterback', 'quarterbacks'), 'RB': ('corredor', 'corredores'), 'WR/TE': ('receptor o ala cerrada', 'receptores o alas cerradas'),
            'OL': ('liniero ofensivo', 'linieros ofensivos'), 'DL': ('liniero defensivo', 'linieros defensivos'), 'LB': ('linebacker', 'linebackers'),
            'DB': ('back defensivo', 'backs defensivos'), 'K/P': ('pateador', 'pateadores')}
    pl = lambda g, n: f'{n} {plur[g][0] if n == 1 else plur[g][1]}'
    out = f'<h3 id="faltan" style="font-size:var(--fs-20);margin:18px 0 6px">Lo que tiene y lo que le falta</h3>'
    if not R.get(k):
        c = {g: sum(1 for r in rows if r['g'] == g) for g, _, _ in GRUPOS}
        sinpos = sum(1 for r in rows if not r['g'])
        falta = {g: max(REF[g] - c[g], 0) for g in c}
        trs = ''.join(f'<tr><td class="tm">{nombre[g]}</td><td>{c[g]}</td><td>{REF[g]}</td><td><b>{falta[g] or "—"}</b></td></tr>' for g, _, _ in GRUPOS)
        prio = sorted((g for g in falta if falta[g]), key=lambda g: (-falta[g], -(falta[g] / max(REF[g], 1))))
        crit = [g for g in prio if g != 'QB'][:3] + [g for g in prio if c[g] == 0 and g not in ('QB',) and g not in prio[:4]]
        txt = []
        if c['QB'] == 0:
            txt.append('<b>Todavía no tiene quarterback</b>: es la necesidad más urgente.')
        elif c['QB'] < REF['QB']:
            txt.append(f'Tiene {pl("QB", c["QB"])}; un equipo de la LFA suele llevar {REF["QB"]}.')
        if crit:
            txt.append('Lo que más le falta: ' + ', '.join((f'{nombre[g].lower()} ({pl(g, falta[g])} más)' if c[g] else f'{nombre[g].lower()} (todavía no tiene {plur[g][0]})') for g in crit) + '.')
        rest = [g for g in prio if g not in crit and g != 'QB']
        if rest:
            txt.append('También le faltan ' + ', '.join(pl(g, falta[g]) for g in rest) + '.')
        txt.append(f'En total tiene {len(rows)} de unos {tot} jugadores que llevó en promedio cada equipo en {PREV["season"]}; el resto llega por agencia libre y en la pretemporada.')
        if sinpos:
            txt.append(f'{sinpos} {"jugador" if sinpos == 1 else "jugadores"} sin posición confirmada no {"entra" if sinpos == 1 else "entran"} en la cuenta.')
        out += (f'<p style="line-height:1.6">{" ".join(txt)}</p>'
                f'<div class="tbl-box"><table class="lt"><thead><tr><th class="tm">Unidad</th><th>Tiene</th><th>Prom. {PREV["season"]}</th><th>Faltan</th></tr></thead><tbody>{trs}</tbody></table></div>')
    else:
        sal = [m for m in MOVS if (m.get('de') or '').upper() == k and (m.get('a') or '').upper() != k]
        items = []
        mine = [p for p in SP if p['k'] == k]
        for m in sal:
            g = grupo(m.get('posicion'))
            tk = set(G.norm(m['jugador']).split())
            sp = next((p for p in mine if len(tk & set(G.norm(p['name']).split())) >= 2), None)
            lid = []
            if sp:
                for cat, i, lbl in LIDER:
                    v = lambda p: (sum(p['s'].get(cat, [0] * 8)[:2]) if (cat, i) == ('D', 0) else p['s'].get(cat, [0] * 8)[i])
                    if v(sp) > 0 and sp is max(mine, key=v):
                        lid.append(lbl)
            a_ = (m.get('a') or '').upper()
            u = f'<a href="{m["url"]}">{e(m["jugador"])}</a>' if m.get('url') else e(m['jugador'])
            items.append((bool(lid), g, f'<li>Se fue {u}{_ppos(m)} a {e(SHORT.get(a_, a_))}{" en un trade" if (m.get("tipo") or "").lower() == "trade" else ""}'
                                        f'{"; en " + str(PREV["season"]) + " fue " + " y ".join(lid) if lid else ""}.</li>'))
        nec = []
        for lid, g, _ in items:
            if lid and g and g not in nec:
                nec.append(g)
        llega = {g: sum(1 for r in rows if r['g'] == g) for g, _, _ in GRUPOS}
        txt = ''
        if nec:
            txt += '<p style="line-height:1.6"><b>Necesita ' + ' y '.join(('un quarterback titular' if g == 'QB' else 'reemplazar a su ' + nombre[g].lower()) for g in nec) + '.</b> '
            for g in nec:
                if llega[g]:
                    txt += f'Ya llegó {pl(g, llega[g])}, pero ninguno fue titular en la LFA. ' if g == 'QB' else f'Ya llegaron {pl(g, llega[g])}. '
            txt += '</p>'
        if items:
            txt += '<ul style="line-height:1.6">' + ''.join(x for _, _, x in sorted(items, key=lambda z: not z[0])) + '</ul>'
        if rows:
            txt += ('<p style="line-height:1.6">Llegan: ' + ', '.join(pl(g, llega[g]) for g, _, _ in GRUPOS if llega[g]) + ' (<a href="#nuevos">ver la lista</a>).</p>')
        if k in NEEDS:
            txt += f'<p style="margin:10px 0 4px"><b>Lo que dijo la LFA que busca</b></p><div class="gm-meta" style="line-height:1.6">{needs_html(k)}</div><p class="note" style="margin-top:4px">Fuente: {NEED_SRC}.</p>'
        if not txt:
            return ''
        out += txt
    return out + ('<p class="note">Análisis de LFA Unofficial. «Faltan» compara con lo que llevó (Prom.) en promedio cada equipo en sus rosters oficiales de la LFA ' + str(PREV['season']) +
                  '; los líderes salen de las estadísticas oficiales de la LFA (stats.lfa.mx).</p>' if not R.get(k) else
                  '<p class="note">Análisis de LFA Unofficial con los movimientos oficiales y las estadísticas de la LFA ' + str(PREV['season']) + ' (stats.lfa.mx).</p>')


def history_html(k):
    T = H.TEAM.get(k)
    out = ''
    if T and (T.get('txt') or T.get('antes')):
        dl = [('Fundación', T['fundado']), ('Dueño', T['dueno'])] + ([('Antes', T['antes'])] if T.get('antes') else []) + [('Estadios', T['estadios'])]
        out += '<h2 style="font-size:var(--fs-28);margin-top:22px">Historia</h2><dl class="ficha">' + ''.join(f'<div><dt>{a}</dt><dd>{e(v)}</dd></div>' for a, v in dl) + '</dl>'
        out += ''.join(f'<p style="line-height:1.6">{e(x)}</p>' for x in T['txt'])
    S = H.SEASONS.get(k)
    if S and not out:
        out = '<h2 style="font-size:var(--fs-28);margin-top:22px">Historia</h2>'
    if S:
        rows = ''.join(f'<tr><td>{y}</td><td class="tm hm">{e(nm)}</td><td>{w}-{l}</td><td>{e(pl)}</td><td class="tm">{e(po) or "—"}<div class="ox hc">{e(hc) or ""}</div></td></tr>' for y, nm, hc, w, l, pl, po in reversed(S))
        tw, tl = sum(x[3] for x in S), sum(x[4] for x in S)
        out += (f'<h3 style="font-size:var(--fs-20);margin:16px 0 6px">Temporada por temporada</h3>'
                f'<div class="tbl-box"><table class="lt ls"><thead><tr><th>Año</th><th class="tm hm">Nombre</th><th>G-P</th><th>Lugar</th><th class="tm">Playoffs · head coach</th></tr></thead><tbody>{rows}</tbody></table></div>'
                f'<p class="note">Temporada regular en la LFA: {tw}-{tl}. En 2020 la temporada se suspendió tras cinco semanas por la pandemia y en 2021 no se jugó. «—» en lugar: sin dato confirmado.</p>')
    return out


def tazon_of(k):
    names = TZN.get(k, ())
    won = [(n, y, sc, r) for n, y, c, sc, r, ci in TAZON if c in names]
    lost = [(n, y, sc, c) for n, y, c, sc, r, ci in TAZON if r in names]
    return won, lost


OG_TEAMS = ['TOR', 'MAK', 'PAN', 'MEX', 'GAL', 'REY', 'RAP', 'OSO', 'CAU', 'DIN']


def make_og(rel, sub, tag=None):
    """Portada para compartir de la LFA: la misma de Liga Mayor Unofficial (og.png) con 'LFA' en el título y los escudos de la LFA."""
    from PIL import Image, ImageDraw, ImageFont
    src = Image.open(os.path.join(G.SITE, 'og.png')).convert('RGB')
    bg = src.getpixel((5, 5))
    im = src.copy()
    d = ImageDraw.Draw(im)
    d.rectangle([60, 140, 1199, 400], fill=bg)            # título y subtítulo
    d.rectangle([60, 418, 1199, 520], fill=bg)            # escudos
    L, A = src.crop((89, 150, 129, 210)), src.crop((255, 150, 305, 210))
    F = src.crop((304, 232, 344, 292)).convert('RGBA')
    px = F.load()
    for x in range(F.width):
        for y in range(F.height):
            r_, g_, b_, _ = px[x, y]
            if g_ > 120 and g_ > r_ + 40:
                px[x, y] = (242, 244, 243, 255)
            else:
                px[x, y] = bg + (255,)
    im.paste(L, (89, 150)); im.paste(F.convert('RGB'), (148, 150)); im.paste(A, (207, 150))
    im.paste(src.crop((60, 226, 720, 292)), (60, 226))     # UNOFFICIAL
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'Roboto.ttf')
    f = ImageFont.truetype(fp, 30)
    try:
        f.set_variation_by_axes([400, 100])
    except Exception:
        pass
    d.text((80, 322), sub, font=f, fill=(200, 203, 201))
    if tag:
        ft = ImageFont.truetype(fp, 34)
        try:
            ft.set_variation_by_axes([800, 100])
        except Exception:
            pass
        d.text((1120, 160), tag, font=ft, fill=(61, 190, 115), anchor='ra')
    for i, k in enumerate(OG_TEAMS):
        try:
            b_ = Image.open(os.path.join(G.SITE, 'img', 'lfa', f'{k}.png')).convert('RGBA').resize((64, 64), Image.LANCZOS)
            im.paste(b_, (84 + i * 90, 428), b_)
        except Exception:
            pass
    out = os.path.join(G.SITE, rel.strip('/'))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    import io as _io
    buf = _io.BytesIO()
    im.convert('P', palette=Image.ADAPTIVE, colors=192).save(buf, 'PNG', optimize=True)
    if not os.path.exists(out) or open(out, 'rb').read() != buf.getvalue():
        open(out, 'wb').write(buf.getvalue())
    return rel


def page(title, desc, path, body, lds, og_img='/og-lfa.png'):
    h = G.page(title + BRAND, desc, path, CSS + PCSS + body, lds, og_img=og_img)
    return h.replace('<meta property="og:site_name" content="Liga Mayor Unofficial">', '<meta property="og:site_name" content="LFA Unofficial">')


def team_cards(teams, TN):
    cards = ''
    for t in teams:
        k = t['clave']
        cap = f'{int(t["capacidad"]):,}' if (t.get('capacidad') or '').isdigit() else '—'
        tag = 'a' if k in TSLUG else 'div'
        href = f' href="{team_path(k)}"' if k in TSLUG else ''
        cards += (f'<{tag} class="tc"{href}>{chip(k, t["equipo"])}<div><b>{e(t["equipo"])}</b><div class="gm-meta" style="margin:0">{e(t.get("ciudad", ""))}{" · expansión 2027" if k in EXP else ""}</div></div>'
                  f'<dl><dt>Estadio</dt><dd>{e(G.estadio(t.get("estadio")) or "—")}</dd><dt>Capacidad</dt><dd>{cap}</dd><dt>Head coach</dt><dd>{e(t.get("head coach") or "—")}</dd></dl></{tag}>')
    if len(teams) < 10:
        cards += ('<div class="tc tbd"><img class="lch" src="/img/lfa/X10.png" width="32" height="32" alt="" style="image-rendering:pixelated"><div><b>Décimo equipo</b>'
                  '<div style="font-size:var(--fs-14)">La LFA tendrá 10 equipos en 2027. Ya presentó a Toros Edomex y Makos de Cancún; el comisionado Gonzalo Sevilla dijo que el décimo se anuncia la semana del 30 de noviembre.</div></div></div>')
    return cards


DPICKS = []


DRAFT_UNTIL = '2026-12-08T06:00:00-06:00'   # el bloque del Draft sale del inicio de Liga Mayor la mañana siguiente


def inject_home_draft(order, TN):
    """Inicio de Liga Mayor (14 Grandes y Nacional) en temporada baja: arriba va el mismo bloque del Draft de /lfa/draft/ (cuenta regresiva y, ese día, las selecciones en vivo).
    Se esconde solo después del Draft."""
    try:
        n = len(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'draft_2027.json'), encoding='utf-8')).get('elegibles', []))
    except Exception:
        n = 0
    blk = draft_hero(order, TN, onefa=n)
    try:
        D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'draft_2027.json'), encoding='utf-8'))
    except Exception:
        D = {}
    top = [x['jugador'] for x in D.get('top15_cc', [])]
    rank = lambda j: next((i + 1 for i, t in enumerate(top) if t.split()[:2] == j.split()[:2]), 0)
    DECL = {}
    for x in D.get('elegibles', []):          # declarados (14 Grandes)
        DECL.setdefault(x['equipo'], []).append([x['jugador'], x.get('pos', ''), rank(x['jugador']), 1])
    for x in D.get('elegibles_cc', []):       # de la Nacional solo hay la lista de elegibles
        if x.get('liga') == 'NAC':
            DECL.setdefault('N_' + x['equipo'], []).append([x['jugador'], x.get('pos', ''), 0, 0])
    blk += ('<script>window.DRAFT_DECL=' + json.dumps(DECL, ensure_ascii=False) + ';window.DRAFT_UNTIL="' + DRAFT_UNTIL + '";window.DRAFT_LFA='
            + json.dumps({k: SHORT[k] for k in SHORT}, ensure_ascii=False) + '</script>')
    hide = ('<script>(function(){var d=document.getElementById("lfa-dh");if(d&&Date.now()>new Date(d.dataset.until).getTime())d.hidden=true})()</script>')
    for f in ('index.html', 'nacional/index.html'):
        fp = os.path.join(G.SITE, f)
        h = open(fp, encoding='utf-8').read()
        cls = ' class="wrap" style="padding-bottom:0"' if f == 'index.html' else ' style="margin:6px 0 18px"'
        new = f'<!--LFADH--><div id="lfa-dh" data-until="{DRAFT_UNTIL}"{cls}>{blk}</div>{hide}<!--/LFADH-->'
        if '<!--LFADH-->' in h:
            h2 = re.sub(r'<!--LFADH-->.*?<!--/LFADH-->', lambda m: new, h, flags=re.S)
        elif f == 'index.html':
            h2 = h.replace('<main class="wrap" id="app">', new + '<main class="wrap" id="app">', 1)
        else:
            h2 = h.replace('<div id="nac"><!--PRE-->', new + '<div id="nac"><!--PRE-->', 1)
        if h2 != h:
            open(fp, 'w', encoding='utf-8').write(h2)


def live_js():
    """Draft en vivo: el navegador lee la pestaña Draft_2027 de la hoja de la LFA cada 30 s y llena las selecciones."""
    names = json.dumps({k: SHORT[k] for k in SHORT}, ensure_ascii=False)
    # ?prueba en la dirección: lee la pestaña Draft_prueba y consulta siempre (para ensayar sin tocar lo que ve el público)
    return ('<script>(function(){const PR=/[?&]prueba\\b/.test(location.search);window.DRAFT_PRUEBA=PR;const U="' + GVIZ + '"+(PR?"Draft_prueba":"Draft_2027"),N=' + names + ',T0=new Date("' + DRAFT_DATE[0] + '").getTime();'
            'const E=s=>String(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c]));'
            'function P(t){return t.split(/\\r?\\n/).filter(l=>l.trim()).map(l=>{const o=[];let f="",q=false;for(let i=0;i<l.length;i++){const c=l[i];if(q){if(c==\'"\'){if(l[i+1]==\'"\'){f+=\'"\';i++}else q=false}else f+=c}else if(c==\'"\')q=true;else if(c==","){o.push(f);f=""}else f+=c}o.push(f);return o})}'
            'function go(){fetch(U+"&t="+Date.now()).then(r=>r.ok?r.text():Promise.reject()).then(t=>{const R=P(t);if(!R.length)return;const h=R[0].map(x=>x.toLowerCase());'
            'const c=n=>h.findIndex(x=>x.indexOf(n)===0);const iP=c("pick"),iK=c("clave"),iJ=c("jugador"),iO=c("posic"),iU=c("equipo onefa");let last=null,n=0;const LV=[];'
            'R.slice(1).forEach(r=>{const p=r[iP],j=(r[iJ]||"").trim();if(!p)return;document.querySelectorAll(\'[data-pick="\'+p+\'"]\').forEach(tr=>{const k=(r[iK]||"").trim().toUpperCase();'
            'const dk=tr.querySelector(".dk");if(dk&&N[k]&&dk.dataset.k!==k){dk.dataset.k=k;dk.textContent=N[k]}let im=tr.querySelector("img.lch");if(!im&&N[k]){im=document.createElement("img");im.className="lch";im.width=32;im.height=32;im.alt="";const sp=tr.querySelector("td.tm>span");sp&&sp.prepend(im)}if(im&&N[k]&&!im.src.includes("/"+k+".png"))im.src="/img/lfa/"+k+".png";if(!j)return;const dj=tr.querySelector(".dj");if(dj)dj.textContent=j;'
            'const dp=tr.querySelector(".dp");if(dp)dp.textContent=r[iO]||"";const du=tr.querySelector(".du");if(du&&!du.querySelector("img"))du.textContent=r[iU]||"";tr.classList.add("q")});'
            'if(j){n++;last={p,k:(r[iK]||"").trim().toUpperCase(),j,o:r[iO]||"",u:r[iU]||""};LV.push({p:+p,k:last.k,j,o:last.o,u:last.u})}});window.DRAFT_LIVE=LV;try{dispatchEvent(new Event("draftlive"))}catch(_){}const L=document.getElementById("dlast");'
            'if(L&&last){L.textContent=(PR?"PRUEBA · ":"")+"Última selección · #"+last.p;const cd=L.closest(".cd"),cn=cd&&cd.querySelector(".cd-n");'
            'if(cn){cn.style.gridTemplateColumns="1fr";cn.innerHTML=\'<div><b style="font-size:clamp(22px,5vw,34px);line-height:1.1">\'+E(last.j)+\'</b><span>\'+E([N[last.k]||last.k,last.o,last.u].filter(Boolean).join(" · "))+\'</span></div>\'}}'
            'const C=document.getElementById("dcount");if(C)C.textContent=n}).catch(()=>{})}'
            'function st(){const now=Date.now();if(!PR&&now>T0+72*36e5)return;go();if(PR||(now>T0-36e5&&now<T0+12*36e5))setInterval(go,PR?15000:30000)}document.readyState==="loading"?document.addEventListener("DOMContentLoaded",st):st()})()</script>')


DRAFT_RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', f'draft_{SEASON}_resultados.json')


def _corto(d):
    """Nombre corto como lo escribió la hoja, pero con la ortografía del perfil (acentos): «Jabes Diaz» → «Jabes Díaz»."""
    h = d.get('hoja') or d['jugador']
    pw = d['jugador'].split()
    out = [next((w for w in pw if G.norm(w) == G.norm(x)), x) for x in h.split()]
    return ' '.join(out)


# «Elige tu equipo» del inicio de la LFA: mismo bloque .hfav que el inicio de la Nacional (guarda lmu-fav-lfa, igual que el botón de cada equipo)
HFAV_CSS = ('<style>.hfav{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:4px;padding:14px;margin:6px 0 14px;display:grid;gap:10px}'
            '.hfav-t{font-family:"Barlow Condensed","Arial Narrow",sans-serif;font-weight:800;font-size:var(--fs-16);letter-spacing:.06em;text-transform:uppercase;color:var(--accent)}.hfav .sub{margin:0}'
            '.hfg{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}@media (max-width:640px){.hfg{grid-template-columns:repeat(3,1fr)}}'
            '.hfg button{font:inherit;background:none;border:1px solid var(--line);border-radius:4px;padding:8px 4px 6px;display:grid;justify-items:center;gap:4px;cursor:pointer;color:var(--ink)}'
            '.hfg button:hover{border-color:var(--accent)}.hfg button span{font-size:var(--fs-11);line-height:1.15;text-align:center;color:var(--muted)}.hfg img{width:36px;height:36px;image-rendering:pixelated}'
            '.hfav-h{display:flex;gap:12px;align-items:center}.hfav-h>div{display:grid;gap:2px}.hfav-h b{font-family:"Barlow Condensed","Arial Narrow",sans-serif;font-weight:800;font-size:var(--fs-28);text-transform:uppercase;line-height:1}'
            '.hfav-h img{width:48px;height:48px;image-rendering:pixelated}.hfav-gs{display:grid;grid-template-columns:1fr 1fr;gap:8px}@media (max-width:480px){.hfav-gs{grid-template-columns:1fr}}'
            '.hfav-g{border:1px solid var(--line);border-radius:4px;padding:8px 10px;display:grid;gap:2px;color:var(--ink);text-decoration:none}.hfav-g b{font-size:var(--fs-16)}.hfav-g span:last-child{font-size:var(--fs-14);color:var(--muted)}'
            '.hfav-l{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;font-size:var(--fs-14)}.hfav-l a{color:var(--ink);font-weight:600}'
            '.hfav-l button{font:inherit;font-size:var(--fs-14);background:none;border:0;color:var(--muted);text-decoration:underline;cursor:pointer;padding:0;margin-left:auto}</style>')


def fav_home(teams, TN):
    rec = {k: (w, l, i + 1) for i, (k, w, l, pf, pa) in enumerate(PREV['table'])}
    D = {}
    for t in teams:
        k = t['clave']
        if k not in TSLUG:
            continue
        mv = [m for m in MOVS if k in (m.get('a', '').upper(), m.get('de', '').upper())]
        dp = [d for d in DPICKS if d['k'] == k and not G.norm(d['jugador']).startswith('seleccion anulada')]
        D[k] = {'n': tname(TN, k), 'u': team_path(k), 'i': f'/img/lfa/{k}.png',
                'r': (f'{rec[k][0]}-{rec[k][1]} en {PREV["season"]} · {rec[k][2]}.º lugar' if k in rec else f'Nuevo en {SEASON}'),
                'mv': len(mv), 'mvl': ', '.join(m['jugador'] for m in mv[:3]), 'dp': len(dp), 'dpl': ', '.join(d['jugador'] for d in dp[:3]),
                'b': t.get('boletos') if (t.get('boletos') or '').startswith('http') else ''}
    js = ('<script>(function(){const D=' + json.dumps(D, ensure_ascii=False) + ',K="lmu-fav-lfa",el=document.getElementById("lfav");'
          'const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",\'"\':"&quot;"}[c]));'
          'const get=()=>{try{return localStorage.getItem(K)}catch(e){return null}};'
          'const set=k=>{try{k?localStorage.setItem(K,k):localStorage.removeItem(K)}catch(e){}try{gtag("event",k?"equipo_favorito":"quitar_favorito",{liga:"LFA",equipo:k||""})}catch(e){}paint()};'
          'function paint(){const k=get(),t=k&&D[k];el.classList.toggle("on",!!t);'
          'if(!t){el.innerHTML=\'<div class="hfav-t">★ Elige tu equipo</div><p class="sub">Tócalo una vez y lo verás primero aquí y como «Mi equipo» arriba en toda la LFA.</p><div class="hfg">\''
          '+Object.entries(D).map(([c,x])=>`<button type="button" data-k="${c}" aria-label="${esc(x.n)}"><img src="${x.i}" alt="" width="36" height="36"><span>${esc(x.n)}</span></button>`).join("")+"</div>";'
          'el.querySelectorAll("[data-k]").forEach(b=>b.addEventListener("click",()=>set(b.dataset.k)));return}'
          'el.innerHTML=`<div class="hfav-h"><img src="${t.i}" alt="" width="48" height="48"><div><span class="hfav-t">★ Tu equipo</span><b>${esc(t.n)}</b><span class="sub" style="margin:0">${esc(t.r)}</span></div></div>'
          '<div class="hfav-gs"><a class="hfav-g" href="${t.u}"><span class="tvl">Movimientos rumbo a ' + str(SEASON) + '</span><b>${t.mv?t.mv+(t.mv>1?" movimientos":" movimiento"):"Sin movimientos todavía"}</b><span>${esc(t.mvl||"Firmas y trades del equipo")}</span></a>'
          '<a class="hfav-g" href="/lfa/draft/"><span class="tvl">Draft LFA ' + str(SEASON) + '</span><b>${t.dp} ${t.dp===1?"selección":"selecciones"}</b><span>${esc(t.dpl)}</span></a></div>'
          '<div class="hfav-l"><a href="${t.u}">Página del equipo →</a><a href="${t.u}#roster">Roster →</a>${t.b?`<a href="${t.b}" rel="noopener" target="_blank">Boletos →</a>`:""}<button type="button" data-clear>Cambiar de equipo</button></div>`;'
          'el.querySelector("[data-clear]").addEventListener("click",()=>set(null))}paint()})()</script>')
    return HFAV_CSS + '<section class="hfav hfs" id="lfav"><div class="hfav-t">★ Elige tu equipo</div></section>' + js


def draft_resultados(TN):
    """Resultado del Draft para la ONEFA (lo leen jugadores.py, extras.py y generate.py en la siguiente corrida) y el bloque de temporada baja de los inicios."""
    P_ = [d for d in sorted(DPICKS, key=lambda d: d['pick']) if d.get('jugador') and not G.norm(d['jugador']).startswith('seleccion anulada')]
    if not P_:
        return
    rows = [{'pick': d['pick'], 'ronda': d['ronda'], 'k': d['k'], 'lfa': SHORT.get(d['k'], d['k']), 'lfa_url': team_path(d['k']) if d['k'] in TSLUG else '',
             'jugador': d['jugador'], 'corto': _corto(d), 'pos': d.get('pos', ''), 'onefa': d.get('onefa', ''), 'onefa_url': d.get('onefa_url') or '', 'url': d.get('url') or ''} for d in P_]
    js = json.dumps({'_fuente': f'Pestaña Draft_{SEASON} de la hoja de la LFA (lo escribe build/lfa.py)', 'picks': rows}, ensure_ascii=False, indent=0)
    if not os.path.exists(DRAFT_RES) or open(DRAFT_RES, encoding='utf-8').read() != js:
        open(DRAFT_RES, 'w', encoding='utf-8').write(js)
    off_block(rows)


def onefa_movs_line(n=3):
    """Resumen de los últimos movimientos de la ONEFA (build/data/movimientos_onefa.json) para la tarjeta de «Temporada baja»."""
    try:
        M = sorted(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'movimientos_onefa.json'), encoding='utf-8')).get('movs', []),
                   key=lambda m: m.get('fecha', ''), reverse=True)[:n]
    except Exception:
        return ''
    def eq(m):
        k = m.get('a', '') or m.get('de', '')
        return G.TEAMS[k]['n'] if k in G.TEAMS else (G.NTEAMS[k]['n'] if hasattr(G, 'NTEAMS') and k in getattr(G, 'NTEAMS', {}) else k)
    return ', '.join(f'{m["nombre"]} ({eq(m)})' for m in M)


def off_block(rows):
    """Inicio de la Liga Mayor y de la Nacional en temporada baja: el Draft, los últimos movimientos y la temporada que viene (mismas tarjetas .cta2)."""
    on = [r for r in rows if r['onefa_url'] or 'ya no compite' in r['onefa']]
    by = {}
    for r in on:
        by.setdefault(r['onefa'], []).append(r)
    top = sorted(by.items(), key=lambda x: -len(x[1]))[:1]
    mv = MOVS[:3]
    mvs = ', '.join(m['jugador'] + ' (' + SHORT.get(m.get('a', '').upper(), m.get('a', '')) + ')' for m in mv)
    h = ('<section class="hb hb-off" style="margin-bottom:14px"><div class="hb-h"><h3>Temporada baja</h3><a href="/2027/">Qué cambia en 2027 →</a></div><div class="cta2" style="margin:8px 0 0">'
         f'<a href="/lfa/draft/"><b>{len(on)} jugadores de la ONEFA al Draft LFA {SEASON}</b><span>' + (f'{e(top[0][0])}, el que más aportó ({len(top[0][1])}) · ' if top else '') + 'quién se fue a qué equipo</span></a>'
         + (f'<a href="/movimientos/"><b>Movimientos ONEFA {SEASON}</b><span>{e(onefa_movs_line())}</span></a>' if onefa_movs_line() else '')
         + f'<a href="/lfa/movimientos/"><b>Últimos movimientos LFA</b><span>{e(mvs)}</span></a>'
         f'<a href="/2027/"><b>Temporada {SEASON} de la Liga Mayor</b><span>Fecha por anunciar · la LFA arranca el {SEASON_START}</span></a></div></section>')
    tag = '<script id="off-data">const OFF=' + json.dumps(h, ensure_ascii=False) + ',OFF_HASTA=' + str(int(datetime.datetime(SEASON, 8, 1).timestamp() * 1000)) + ';</script>'
    for f in ('index.html', os.path.join('nacional', 'index.html')):
        fp = os.path.join(G.SITE, f)
        x = open(fp, encoding='utf-8').read()
        y = re.sub(r'<script id="off-data">.*?</script>', '', x, flags=re.S).replace('</head>', tag + '</head>', 1)
        # la misma tarjeta, ya escrita en el HTML (antes de que corra el JavaScript, que la vuelve a pintar igual)
        y = re.sub(r'<!--OFF-->.*?<!--/OFF-->', '', y, flags=re.S).replace('<!--PRE--><div class="pre">', '<!--PRE--><div class="pre"><!--OFF-->' + h + '<!--/OFF-->', 1)
        if y != x:
            open(fp, 'w', encoding='utf-8').write(y)


def draft_resumen(TN):
    """Arriba de /lfa/draft/ cuando ya terminó: pick #1, total, cuántos de la ONEFA y el equipo de la ONEFA que más aportó (mismos .champb y .facts4)."""
    P_ = [d for d in sorted(DPICKS, key=lambda d: d['pick']) if d.get('jugador') and not G.norm(d['jugador']).startswith('seleccion anulada')]
    if not P_:
        return ''
    on = [d for d in P_ if d.get('onefa_url') or 'ya no compite' in (d.get('onefa') or '')]
    by = {}
    for d in on:
        by.setdefault(d['onefa'], []).append(d)
    top = max(by.items(), key=lambda x: len(x[1])) if by else None
    d1 = P_[0]
    nm = f'<a href="{d1["url"]}" style="color:inherit">{e(d1["jugador"])}</a>' if d1.get('url') else e(d1['jugador'])
    anul = sum(1 for d in DPICKS if G.norm(d.get('jugador') or '').startswith('seleccion anulada'))
    return (f'<div class="champb" style="grid-template-columns:1fr auto;align-items:center"><div style="display:grid;gap:2px"><span>Pick #1 · {e(SHORT.get(d1["k"], d1["k"]))}</span><b>{nm}</b><span style="margin-top:4px">{e(" · ".join(x for x in (d1.get("pos"), d1.get("onefa")) if x))}</span></div>'
            f'<img src="/img/lfa/{d1["k"]}.png" alt="" width="64" height="64" style="width:64px;height:64px;image-rendering:pixelated"></div>'
            '<div class="facts4 num" style="margin-top:10px">'
            f'<div><b>{len(P_)}</b><span>selecciones válidas (+{anul} anuladas)</span></div><div><b>{len(on)}</b><span>de la ONEFA</span></div>'
            f'<div><b>{len(by)}</b><span>equipos de la ONEFA</span></div>'
            + (f'<div><b>{len(top[1])}</b><span>{e(top[0])}, el que más aportó</span></div>' if top else '') + '</div>'
            '<p class="sub" style="margin-top:8px"><a href="#selecciones">Las selecciones</a> · <a href="#dl-esc">Por equipo de la ONEFA</a> · <a href="/prospectos-2026/">Qué pasó con los prospectos</a></p>')


def draft_sections(TN):
    """Bloques del Draft en vivo en /lfa/draft/: última selección, por equipo de la ONEFA y, al terminar, la clase de cada equipo.
    Se dibujan aquí con lo que ya trae la hoja (para que la página funcione sin JavaScript) y DRAFT_JS los rehace en vivo."""
    P_ = sorted([d for d in DPICKS if d.get('jugador')], key=lambda d: d['pick'])
    last = ''
    if P_:
        d = P_[-1]
        last = (f'<div class="champb"><span>Última selección · #{d["pick"]} · ronda {d["ronda"] or (d["pick"] - 1) // 10 + 1} · {e(SHORT.get(d["k"], d["k"]))}</span>'
                f'<b>{e(d["jugador"])}</b><span style="margin-top:4px">{e(" · ".join(x for x in (d.get("pos"), d.get("onefa")) if x))}</span></div>')
    esc, eurl = {}, {}
    for d in P_:
        if G.norm(d['jugador']).startswith('seleccion anulada'):
            continue   # las anuladas no son jugadores: solo van en la tabla de selecciones
        esc.setdefault(d.get('onefa') or 'Sin equipo', []).append(d)
        if d.get('onefa_url'):
            eurl[d['onefa']] = d['onefa_url']
    erows = ''.join(f'<tr><td class="tm"><b>{(chr(60) + "a href=" + chr(34) + eurl[u] + chr(34) + chr(62) + e(u) + "</a>") if u in eurl else e(u)}</b></td><td class="num">{len(L)}</td><td class="tm" style="white-space:normal">'
                    + ', '.join((f'<a href="{d["url"]}">{e(d["jugador"])}</a>' if d.get('url') else e(d['jugador'])) + f' <small style="color:var(--muted)">#{d["pick"]}</small>' for d in L) + '</td></tr>'
                    for u, L in sorted(esc.items(), key=lambda x: (-len(x[1]), x[0])))
    res = ''
    if P_ and len(P_) >= len(DRAFT_ORDER):
        by = {}
        for d in P_:
            by.setdefault(d['k'], []).append(d)
        res = ''.join(f'<tr><td class="tm"><span style="display:inline-flex;gap:6px;align-items:center">{chip(k)}<b>{e(SHORT.get(k, k))}</b></span></td><td class="tm" style="white-space:normal">'
                      + '<br>'.join(f'#{d["pick"]} ' + (f'<a href="{d["url"]}">{e(d["jugador"])}</a>' if d.get('url') else e(d['jugador'])) + f' <small style="color:var(--muted)">{e(" · ".join(x for x in (d.get("pos"), d.get("onefa")) if x))}</small>' for d in L) + '</td></tr>'
                      for k, L in sorted(by.items(), key=lambda x: DRAFT_ORDER.index(x[0]) if x[0] in DRAFT_ORDER else 99))
    return (f'<div id="dl-last">{last}</div><div id="dl-share" class="shbar"{"" if last else ' style="display:none"'}><button type="button" class="shb" data-img="last">Descargar imagen</button><button type="button" class="shb" data-sh="last">Compartir</button></div>',
            f'<section id="dl-esc"{"" if erows else " hidden"}><h2 style="font-size:var(--fs-28);margin-top:22px">Por equipo de la ONEFA</h2><p class="gm-meta">Cuántos jugadores eligió la LFA de cada universidad.</p>'
            f'<div class="tbl-box"><table class="lt"><thead><tr><th class="tm">Equipo de la ONEFA</th><th>Elegidos</th><th class="tm">Jugadores</th></tr></thead><tbody>{erows}</tbody></table></div></section>',
            f'<section id="dl-res"{"" if res else " hidden"}><h2 style="font-size:var(--fs-28);margin-top:22px">La clase de cada equipo</h2><p class="gm-meta">Resumen del Draft {SEASON}: a quién eligió cada equipo de la LFA.</p>'
            f'<div class="tbl-box"><table class="lt"><thead><tr><th class="tm">Equipo</th><th class="tm">Selecciones</th></tr></thead><tbody>{res}</tbody></table></div></section>')


def draft_js(TN):
    """En vivo en /lfa/draft/: escucha el evento draftlive (live_js) y rehace los bloques; la imagen de cada selección se dibuja en el navegador."""
    js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'draft_live.js'), encoding='utf-8').read()
    js = js.replace('__N__', json.dumps(SHORT, ensure_ascii=False)).replace('__F__', json.dumps({k: tname(TN, k) for k in SHORT}, ensure_ascii=False)).replace('__TOT__', str(len(DRAFT_ORDER)))
    return '<script>' + js + '</script>'


def extra_pick(i):
    """La segunda selección de un equipo dentro de la misma ronda (la que llegó por un cambio), si VIA no dice ya cuál fue."""
    k, r = DRAFT_ORDER[i], rnd(i) - 1
    ps = [p for p in range(1, len(DRAFT_ORDER) + 1) if rnd(p - 1) == r + 1]
    if any(VIA.get(p) and DRAFT_ORDER[p - 1] == k for p in ps):
        return False
    return EXTRA.get(k) == r + 1 and DRAFT_ORDER[ps[0] - 1:i].count(k) == 1


def draft_hero(order, TN, here=False, onefa=0):
    """Portada de /lfa/ antes del Draft. Usa las mismas piezas que el partido principal de Liga Mayor (hero, cd, ht, mt en layout.css)."""
    first = next(k for k in order if k in TSLUG)
    champ = order[-1]
    rec = {r[0]: f'{r[1]}-{r[2]}' for r in PREV['table']}
    def side(k, r, top, bot):
        return (f'<a class="ht{" r" if r else ""}" href="{team_path(k)}" style="text-decoration:none;color:inherit"><img class="badge" src="/img/lfa/{k}.png" alt="" width="96" height="96" style="image-rendering:pixelated">'
                f'<div><small>{top}</small><b>{e(SHORT.get(k, tname(TN, k)))}</b><small>{bot}</small></div></a>')
    PK = {d['pick']: d for d in (DPICKS or [])}
    def r1(i, k):
        d = PK.get(i + 1, {})
        k = d.get('k') or k
        tm_ = "Décimo equipo" if k == "X10" else f'<a href="{team_path(k)}" style="color:inherit;text-decoration:none">{e(SHORT.get(k, k))}</a>' if k in TSLUG else e(k)
        third = e(d['jugador']) if d.get('jugador') else ("Exp." if k in EXP or k == "X10" else rec.get(k, ""))
        if i + 1 in VIA:
            tm_ += f' <small style="color:var(--muted)">· {TRADE_TAG if i + 1 in TRADE_POR else ""}vía {e(SHORT[VIA[i + 1]])}{(" por " + e(TRADE_POR[i + 1])) if i + 1 in TRADE_POR else ""}</small>'
        elif extra_pick(i):
            tm_ += ' <small style="color:var(--muted)">· extra</small>'
        return f'<tr data-pick="{i + 1}"><td>{i + 1}</td><td class="dk">{tm_}</td><td class="dj">{third}</td></tr>'
    rows = ''.join(r1(i, k) for i, k in enumerate(order))
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'draft_2027.json')
    try:
        D = json.load(open(fp, encoding='utf-8'))
    except Exception:
        D = {}
    cand = ''
    for i, x in enumerate(D.get('top15_cc', [])[:10]):
        T = jteam(x.get('liga', '14G'), x['equipo'])
        cand += f'<tr><td>{i + 1}</td><td>{e(x["jugador"])}</td><td>{e(x["pos"])}</td><td><a href="{T["url"]}" style="color:inherit;text-decoration:none" title="{e(T["n"])}">{e(x["equipo"])}</a></td></tr>'
    src = D.get('fuente_top15') or ['Cover Cero', '']
    r1 = ''.join(f'<tr><td>{p_}</td><td>{e(SHORT[k_])}</td><td>{e(n_)}</td></tr>' for p_, k_, n_, *_ in DRAFT)
    return (f'<section class="hero" aria-label="Draft LFA {SEASON}"><div class="hero-h"><b>Draft LFA {SEASON}</b><span>Fase 2 (rondas 4 a 6) en curso · mar 8 dic · {f"{onefa} jugadores de la ONEFA declarados" if onefa else "10 equipos · jugadores que terminaron su elegibilidad en la ONEFA"} · Transmisión: YouTube de la LFA</span></div>'
            f'<div class="hero-m" style="--ca:{COLOR.get(first, "#333")};--ch:{COLOR.get(champ, "#333")}">'
            + side(first, False, 'Elige primero', 'Expansión 2027' if first in EXP else f'Vía Toros · {rec.get(first, "")}')
            + f'<div class="hero-c"><div class="cd" data-start="{DRAFT_DATE[0]}"><span class="cd-l" id="dlast">FALTAN</span><div class="cd-n">'
            + ''.join(f'<div><b data-cd="{k}">--</b><span>{t}</span></div>' for k, t in (('d', 'días'), ('h', 'horas'), ('m', 'min'), ('s', 'seg')))
            + f'</div></div><a class="h-tv" href="{"#selecciones" if here else "/lfa/draft/"}">{"Ver las selecciones" if here else "Todo sobre el Draft"}</a></div>'
            + side(champ, True, 'Elige al final', f'Campeón {PREV["season"]} · {rec.get(champ, "")}') + '</div>' + live_js() +
            f'<div class="hero-b"><section><h4>Orden de selección</h4><table class="mt"><thead><tr><th>#</th><th>Equipo</th><th>2026</th></tr></thead><tbody>{rows}</tbody></table>'
            f'<p class="hnote">Orden oficial de la LFA · {ROUNDS} rondas, ' + (f'{len(DRAFT_ORDER)} turnos ({len(DRAFT_ORDER) - sum(1 for d in DPICKS if G.norm(d.get("jugador") or "").startswith("seleccion anulada"))} selecciones válidas y {sum(1 for d in DPICKS if G.norm(d.get("jugador") or "").startswith("seleccion anulada"))} anuladas)' if DRAFT_OVER else f'{len(DRAFT_ORDER)} selecciones') + f'. No es lineal: Toros, Makos y Panteras rotan el primer lugar en cada ronda. Mexicas tiene dos en la 1.ª ronda: la 8 le llegó de Dinos.</p></section>'
            f'<section><h4>Los candidatos</h4><table class="mt"><thead><tr><th>#</th><th>Jugador</th><th>Pos</th><th>Equipo</th></tr></thead><tbody>{cand}</tbody></table>'
            f'<p class="hnote">Top 10 de {e(src[0])}.</p><a class="hlink2" href="/prospectos-2026/">Ver todos los prospectos →</a></section>'
            f'<section class="hk"><h4>Primera ronda {PREV["season"]}</h4><table class="mt"><thead><tr><th>#</th><th>Equipo</th><th>Jugador</th></tr></thead><tbody>{r1}</tbody></table>'
            f'<a class="hlink2" href="/lfa/de-la-onefa/">De qué equipo de la ONEFA viene cada jugador →</a></section></div></section>'
            '<script>(function(){function t(){document.querySelectorAll(".cd[data-start]").forEach(function(c){var T=new Date(c.dataset.start).getTime(),s=Math.floor((T-Date.now())/1e3);'
            'if(s<=0){c.removeAttribute("data-start");c.innerHTML=s>-5*3600?\'<span class="cd-l lv">● EL DRAFT ES HOY</span>\':\'<span class="cd-l">EL DRAFT YA PASÓ</span>\';return}'
            'var v={d:Math.floor(s/86400),h:Math.floor(s%86400/3600),m:Math.floor(s%3600/60),s:s%60};c.querySelectorAll("[data-cd]").forEach(function(b){b.textContent=String(v[b.dataset.cd]).padStart(2,"0")})})}t();setInterval(t,1000)})()</script>')


# Orden oficial del Draft 2027 (publicado por la LFA en Instagram, 4 de diciembre de 2026): 3 rondas, 30 selecciones, ya con los canjes.
DRAFT_ORDER = ['OSO', 'OSO', 'PAN', 'MEX', 'GAL', 'REY', 'RAP', 'MEX', 'OSO', 'CAU',
               'MAK', 'PAN', 'TOR', 'REY', 'GAL', 'REY', 'RAP', 'CAU', 'OSO', 'CAU', 'MEX',
               'TOR', 'GAL', 'MAK', 'MEX', 'RAP', 'REY', 'RAP', 'TOR', 'REY', 'GAL', 'CAU']
COMP = {21, 32, 33}  # selección compensatoria (anunciada en la transmisión del Draft)


RONDA = {}  # pick -> ronda, desde la hoja (Fase 2 y Fase 3 no tienen rondas de 10)


def rnd(i):
    """Ronda de la selección i (base 0): la de la hoja si está; si no, la 1.ª tiene 10 y la 2.ª y la 3.ª, 11 con las compensatorias."""
    if i + 1 in RONDA:
        return RONDA[i + 1]
    return 1 if i < 10 else (2 if i < 21 else (3 if i < 32 else 4 + (i - 32) // 10))
# Cambios de jugadores por selecciones (publicados por Reyes de Jalisco en Instagram, 6 de diciembre de 2026)
TRADES_DIA = [('TOR', 'Shelton Eppler', 'QB', 'OSO', 'la selección #1 de Toros'), ('MAK', 'Axel Montini', 'RB', 'OSO', 'la selección #2 de Makos')]
TRADES = [('MEX', 'Joseph Cortés', 'DL', 'la selección de 2.ª ronda de Mexicas (la 14)'),
          ('MAK', 'Elías Montini', 'LB', 'la selección de 7.ª ronda de Makos, su primera en el draft de expansión del 9 de diciembre (la 65; Reyes eligió a Edson Rocha, OL)'),
          ('CAU', 'Carlos Gómez', 'DE', 'la selección de 3.ª ronda de Caudillos (la 31)')]
ROUNDS = 3


def draft_order():
    """Primera ronda del orden oficial (para el recuadro de la portada)."""
    return DRAFT_ORDER[:10]


def build(local):
    G.LOCAL_DIR = local
    lfa_logos.main()
    teams, games = load(local)
    R = H.rosters(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lfa_rosters_2026.txt'))
    TN = {t['clave']: t['equipo'] for t in teams}
    R_ALL.update(R)
    DP = load_draft(local)
    DPICKS[:] = DP
    MOVS[:] = load_movs(local)
    print('LFA: movimientos', len(MOVS))
    RONDA.update({d['pick']: int(d['ronda']) for d in DP if str(d.get('ronda', '')).isdigit()})
    # Fase 2 (rondas 4 a 6): el orden sale de la hoja conforme se anuncian las selecciones
    mx = max([d['pick'] for d in DP] + [len(DRAFT_ORDER)])
    while len(DRAFT_ORDER) < mx:
        DRAFT_ORDER.append('?')
    for d in DP:
        if d['pick'] > 32 and d.get('k') in SHORT:
            DRAFT_ORDER[d['pick'] - 1] = d['k']
    assign_lfa(R, TN, DP)
    draft_resultados(TN)
    _sp0, _gm0 = load_stats(R)
    SPURL.update({x['url']: x for x in _sp0 if x.get('url') and '/jugadores/' in x['url']})
    SPREG.update({x['url']: x for x in load_stats_regular(_sp0) if x.get('url') and '/jugadores/' in x['url']})
    TV26.update(load_partidos(_gm0)[1])
    nav, ld_b = G.crumbs([('Inicio', '/'), ('LFA', None)])
    body = f'<h1 style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap">LFA {SEASON}: Liga de Fútbol Americano Profesional</h1><div style="height:8px"></div>'
    body += (f'<p style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap">Tabla, juegos y marcadores en vivo de la liga profesional de México, los {max(10, len(teams))} equipos de {SEASON} y los jugadores que llegan desde la ONEFA. '
             f'La temporada {SEASON} arranca el {SEASON_START}; ' + (f'el Draft fue {DRAFT_RANGO}: <a href="/lfa/draft/">resumen del Draft {SEASON}</a>.</p>' if datetime.datetime.now(datetime.timezone.utc) > datetime.datetime.fromisoformat(DRAFT_DATE[0]) + datetime.timedelta(days=3) else f'el Draft es el {DRAFT_DATE[1]}.</p>'))
    _h0 = len(body)
    body += fav_home(teams, TN)
    order = draft_order()
    if datetime.datetime.now(datetime.timezone.utc) < datetime.datetime.fromisoformat(DRAFT_DATE[0]) + datetime.timedelta(days=1):
        body += draft_hero(order, TN)
        inject_home_draft(order, TN)
    else:
        for f in ('index.html', 'nacional/index.html'):   # pasado el Draft, el bloque sale del inicio de Liga Mayor
            fp = os.path.join(G.SITE, f)
            h = open(fp, encoding='utf-8').read()
            h2 = re.sub(r'<!--LFADH-->.*?<!--/LFADH-->', '', h, flags=re.S)
            if h2 != h:
                open(fp, 'w', encoding='utf-8').write(h2)
        body += (f'<div class="cta2" style="margin-top:10px"><a href="/lfa/movimientos/"><b>Movimientos rumbo a {SEASON}</b><span>{movs_cuenta(MOVS)}: quién llega a cada equipo y de dónde viene</span></a>'
                 f'<a href="/lfa/draft/"><b>Draft LFA {SEASON}</b><span>Las {len([d for d in DPICKS if d.get("jugador") and "anulad" not in G.norm(d.get("jugador",""))])} selecciones, equipo por equipo</span></a></div>')
        if MOVS:
            body += (f'<h2 id="movimientos" style="font-size:var(--fs-28);margin-top:18px">Últimos movimientos</h2>' + movs_html(MOVS[:5])
                     + '<p class="sub" style="margin-top:6px"><a href="/lfa/movimientos/">Todos los movimientos →</a></p>')
    CUT = ('<tr class="cut"><td colspan="6" style="padding:0;border-bottom:0"><div class="cutline"><b>Línea de corte · semifinales</b></div></td></tr>'
           '<style>.cutline{position:relative;height:22px;display:flex;align-items:center}.cutline::before{content:"";position:absolute;left:0;right:0;top:50%;height:3px;background:var(--cut);transform:translateY(-50%)}'
           '.cutline b{position:relative;margin-left:10px;background:var(--cut);color:#1B1600;font-family:var(--display);font-size:var(--fs-11);letter-spacing:.1em;text-transform:uppercase;padding:2px 7px;border-radius:2px;font-weight:700}</style>')
    rows = ''.join((CUT if i == 4 else '') + f'<tr class="{"q" if i < 4 else ""}"><td>{i + 1}</td><td class="tm"><div>{chip(k)}{e(tname(TN, k))}</div></td><td>{w}-{l}</td><td class="hm">{pf}</td><td class="hm">{pa}</td><td>{"+" if pf - pa > 0 else ""}{pf - pa}</td></tr>'
                   for i, (k, w, l, pf, pa) in enumerate(PREV['table']))
    body += f'<h2 id="tabla" style="font-size:var(--fs-28);margin-top:18px">Tabla de posiciones</h2><div id="l-tabla"><p class="gm-meta">{e(PREV["note"])}</p><div class="tbl-box"><table class="lt"><thead><tr><th>#</th><th class="tm">Equipo</th><th>G-P</th><th class="hm">PF</th><th class="hm">PC</th><th>Dif</th></tr></thead><tbody>{rows}</tbody></table></div></div>'
    body += f'<h2 id="juegos" style="font-size:var(--fs-28);margin-top:22px">Juegos</h2><div id="l-juegos">{semana_html(TN, games) if games else duelos_html(TN, [t["clave"] for t in teams], full=False)}</div>'
    body += f'<h2 id="equipos" style="font-size:var(--fs-28);margin-top:22px">Equipos {SEASON}</h2><div class="tcs">{team_cards(teams, TN)}</div><p class="note">Toca un equipo para ver su página. Estadios y head coaches de 2026 salvo los cambios ya anunciados para {SEASON}. Los escudos son diseños propios del sitio, no los logos oficiales.</p>'
    if seguidores():
        body += (f'<h2 id="seguidores" style="font-size:var(--fs-28);margin-top:22px">Los más seguidos en Instagram</h2>' + seguidores_html(TN, top=3)
                 + '<p class="sub" style="margin-top:4px"><a href="/lfa/seguidores/">Los 10 equipos y dónde seguirlos →</a></p>')
    dr = ''.join(f'<tr><td class="hm">{p}</td><td class="tm"><div>{chip(k, SHORT[k])}<span class="hm">{e(SHORT[k])}</span></div></td><td class="tm"><b>{e(n)}</b><div style="font-size:var(--fs-12);color:var(--muted)">{pos} · <a href="/equipos/{s}/">{e(sc)}</a></div></td></tr>' for p, k, n, pos, sc, s in DRAFT)
    body += (f'<h2 id="draft" style="font-size:var(--fs-28);margin-top:22px">De la ONEFA a la LFA</h2><p class="gm-meta">La LFA arma sus equipos con jugadores que terminaron su elegibilidad en la Liga Mayor.</p>'
             f'<div class="cta2 one"><a href="/lfa/de-la-onefa/"><b>Jugadores de la ONEFA en la LFA</b><span>De qué equipo de la Liga Mayor viene cada jugador de la LFA y quién llega en el Draft {SEASON}</span></a></div>')
    tz = ''.join(f'<tr><td class="hm">{n}</td><td>{y}</td><td class="tm"><b>{e(c)}</b></td><td>{s or "—"}</td><td class="tm">{e(r)}</td><td class="tm hm">{e(ci)}</td></tr>' for n, y, c, s, r, ci in reversed(TAZON))
    body += (f'<h2 id="historia" style="font-size:var(--fs-28);margin-top:22px">Campeones del Tazón México</h2><p class="gm-meta">Caudillos de Chihuahua es el equipo con más títulos (3). Fundidores es hoy Osos de Monterrey. No hubo temporada en 2020 ni 2021. <a href="/lfa/historia/">Historia de la LFA y récords</a>.</p>'
             f'<div class="tbl-box"><table class="lt"><thead><tr><th class="hm">Tazón</th><th>Año</th><th class="tm">Campeón</th><th>Final</th><th class="tm">Rival</th><th class="tm hm">Sede</th></tr></thead><tbody>{tz}</tbody></table></div>')
    body += '<p class="note">Sitio no oficial hecho por aficionados; no está afiliado a la LFA. Fuentes: LFA, Wikipedia, Récord, ESPN, ClaroSports, Infobae y Por Esto. ¿Ves un dato equivocado? <a href="/contacto/">Avísanos</a>.</p>'
    body = body[:_h0] + f'<div class="home lhome"><div class="hlay"><div class="hmain">{body[_h0:]}</div><aside class="hside">{home_side(TN, games)}</aside></div></div>'
    js = (JS.replace('__COLOR__', json.dumps(COLOR)).replace('__PREV__', json.dumps(PREV, ensure_ascii=False))
          .replace('__APIRES__', json.dumps(API_RES)).replace('__TEAMS__', json.dumps(teams, ensure_ascii=False)).replace('__GAMES__', json.dumps(games, ensure_ascii=False)).replace('__SEASON__', str(SEASON)).replace('__PO_TXT__', PO_TXT).replace('__LOGO__', json.dumps(list(lfa_logos.LOGOS))))
    desc = f'LFA {SEASON}: tabla, calendario, resultados y marcadores en vivo de la Liga de Fútbol Americano Profesional de México. Los 10 equipos, el Draft {SEASON} y los campeones del Tazón México.'
    ld = {'@context': 'https://schema.org', '@type': 'SportsOrganization', 'name': 'Liga de Fútbol Americano Profesional (LFA)', 'sport': 'Fútbol americano',
          'member': [{'@type': 'SportsTeam', 'name': t['equipo']} for t in teams]}
    make_og('/og-lfa.png', f'Tabla LFA {SEASON} · Draft · resultados · rosters · historia')
    out = [G.write('/lfa/', page(f'LFA {SEASON}: tabla, equipos, Draft y resultados', desc, '/lfa/', body + js, [ld_b, ld]))]
    # Tabla, Juegos y Equipos como páginas reales (igual que /tabla/, /juegos/ y /equipos/ de la Liga Mayor)
    nav, ldt = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Tabla', None)])
    b = (nav + f'<h1 class="gm-h1">Tabla de posiciones LFA {PREV["season"]}</h1><p class="gm-meta">{e(PREV["note"])} La tabla {SEASON} arranca con la temporada, el {SEASON_START}.</p>'
         f'<div class="tbl-box"><table class="lt"><thead><tr><th>#</th><th class="tm">Equipo</th><th>G-P</th><th class="hm">PF</th><th class="hm">PC</th><th>Dif</th></tr></thead><tbody>{rows}</tbody></table></div>'
         '<p class="sub" style="margin-top:8px">Los cuatro primeros pasaron a semifinales. <a href="/lfa/historia/">Campeones del Tazón México →</a></p>'
         f'<p class="sub" style="margin-top:14px"><a href="/lfa/playoffs/">Playoffs →</a> · <a href="/lfa/juegos/{PREV["season"]}/">Calendario y resultados →</a> · <a href="/lfa/lideres/">Líderes →</a></p>')
    import ogcards as O   # plantillas SECCIÓN de tabla, juegos, líderes y Draft
    out.append(G.write('/lfa/tabla/', page(f'Tabla de posiciones LFA {PREV["season"]}', f'Tabla de posiciones final de la LFA {PREV["season"]}: récord, puntos a favor y en contra de los 7 equipos. La temporada {SEASON} arranca el {SEASON_START}.', '/lfa/tabla/', b, [ldt], og_img=O.section('/lfa/tabla/og.png', 'lfa', f'Tabla de posiciones {PREV["season"]}', f'Temporada regular · la tabla {SEASON} arranca el {SEASON_START}', [[i + 1, f'/img/lfa/{k}.png', tname(TN, k), '', f'{w}-{l}'] for i, (k, w, l, pf, pa) in enumerate(PREV['table'][:4])]))))
    nav, ldt = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Juegos', None)])
    def lcard(g):
        fin = g['e'] == 'final' and g['as'] is not None and g['hs'] is not None
        meta = ('Final · ' + g['d']) if fin else ' · '.join(x for x in (g['d'], g['t'] and g['t'] + ' h', g.get('det')) if x) or 'Por definir'
        r = lambda k, sc, l: f'<div class="r{" l" if l else ""}"><img src="/img/lfa/{k}.png" alt="" width="26" height="26">{e(tname(TN, k))}</div><div class="s">{sc if fin else ""}</div>'
        return f'<div class="wg"><div class="m">{e(meta)}</div>{r(g["a"], g["as"], fin and g["as"] < g["hs"])}{r(g["h"], g["hs"], fin and g["hs"] < g["as"])}</div>'
    b = nav + f'<h1 class="gm-h1">Juegos LFA {SEASON}</h1>'
    if games:
        wk = []
        for g in games:
            if g['r'] not in wk:
                wk.append(g['r'])
        b += f'<p class="gm-meta">{len(games)} partidos en {len(wk)} semanas de temporada regular. Arranca el {SEASON_START}. Hora del centro de México. Playoffs: {PO_TXT} ({PO_FUENTE}).</p>'
        for w in wk:
            b += f'<h2 style="font-size:var(--fs-28);margin-top:20px">{e(w if not w.isdigit() else "Semana " + w)}</h2><div class="wlist">' + ''.join(lcard(g) for g in games if g['r'] == w) + '</div>'
        b += f'<p class="sub" style="margin-top:14px"><a href="/lfa/juegos/{PREV["season"]}/">Resultados de la temporada {PREV["season"]} →</a></p>'
    else:
        b += duelos_html(TN, [t['clave'] for t in teams])
    out.append(G.write('/lfa/juegos/', page(f'Calendario LFA {SEASON}: fechas, horarios, estadios y resultados', (f'Calendario de la LFA {SEASON}: fechas, horarios y estadios de los {len(games)} partidos de la temporada regular.' if games else f'Juegos de la LFA {SEASON}: el calendario aún no está confirmado; los duelos a seguir y los cruces posibles entre los 10 equipos.'), '/lfa/juegos/', b, [ldt], og_img=O.section('/lfa/juegos/og.png', 'lfa', f'Temporada {SEASON}', 'Calendario, horarios y estadios', feature=('/img/marca/lfa/icono-256.png', f'Arranca el {SEASON_START}', f'{len(TN)} equipos', f'{len({g['r'] for g in games})} semanas de temporada regular', str(len(games)), 'partidos') if games else None, rows=[]))))
    # /lfa/playoffs/: mismo patrón que /playoffs/ y /nacional/playoffs/; la LFA aún no publica el formato de {SEASON}, así que va la postemporada 2026
    nav, ldt = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Playoffs', None)])
    po = [g for g in lfa_2026.RES if g[0] in ('SF', 'F')]
    fin = [g for g in po if g[0] == 'F']
    b = nav
    if fin:
        g = fin[0]
        b += f'<div class="champb"><span>Campeón 2026 · {e(lfa_2026.RONDA["F"])}</span><b>{e(tname(TN, g[2] if g[3] > g[4] else g[5]))}</b></div>'
    b += (f'<h1 class="gm-h1">Playoffs LFA</h1><p class="gm-meta">Playoffs {SEASON}, la primera temporada con 10 equipos: {PO_TXT}, {PO_FUENTE}. '
          'La LFA todavía no publica cuántos equipos califican; en cuanto lo confirme, aquí aparece la llave.</p>'
          '<div class="lg" style="grid-template-columns:repeat(auto-fill,minmax(180px,1fr));margin:10px 0 18px">'
          + ''.join(f'<div class="lgm"><div class="m"><span>{e(r)} {SEASON}</span></div><div class="r" style="font-weight:700">{e(d)}</div></div>' for r, d in PO_FECHAS) + '</div>')
    # llave con el mismo componente que /playoffs/: los locales de semifinales son la siembra 1 y 2 (por la tabla 2026) y su rival, 5 menos
    St = lfa_2026.standings()
    regl = [{'a': g[2], 'h': g[5], 'as': g[3], 'hs': g[4], 'fin': True} for g in lfa_2026.RES if g[0].isdigit()]
    order_ = [t['k'] for t in G.sort_g([{'k': k, 'w': v[0], 'l': v[1], 'pa': v[3]} for k, v in St.items()], regl)]
    sfl = [g for g in po if g[0] == 'SF']
    hosts = sorted((g[5] for g in sfl), key=lambda k: order_.index(k) if k in order_ else 99)
    sdl = {k: i + 1 for i, k in enumerate(hosts)}
    for g in sfl:
        sdl[g[2]] = 5 - sdl[g[5]]
    asg = lambda g: {'a': g[2], 'h': g[5], 'as': g[3], 'hs': g[4], 'fin': True, 'd': g[1]}
    sfd = sorted([asg(g) for g in sfl], key=lambda g: sdl.get(g['h'], 9))
    fd = [asg(g) for g in po if g[0] == 'F'][:1]
    b += G.bracket_html([('Semifinales 2026', [(f'Semifinal {i + 1}', sfd[i] if i < len(sfd) else None) for i in range(2)]),
                         (lfa_2026.RONDA['F'], [('Final', fd[0] if fd else None)])],
                        lambda k: sdl.get(k), lambda k: tname(TN, k), lambda k: f'/img/lfa/{k}.png',
                        (fd[0]['a'] if fd[0]['as'] > fd[0]['hs'] else fd[0]['h']) if fd else None, 'Campeón 2026',
                        'El número es la siembra de la temporada regular 2026: el 1 recibió al 4 y el 2 al 3.')
    b += '<h2 style="font-size:var(--fs-28);margin-top:22px">Resultados</h2>'
    for r in ('SF', 'F'):
        gs = [g for g in po if g[0] == r]
        if gs:
            b += f'<h2 style="font-size:var(--fs-28);margin-top:20px">{e(lfa_2026.RONDA.get(r, r))} 2026</h2><div class="lg" style="grid-template-columns:repeat(auto-fill,minmax(280px,1fr))">' + ''.join(res_card(TN, g) for g in gs) + '</div>'
    b += '<p class="sub" style="margin-top:14px"><a href="/lfa/juegos/2026/">Juegos y resultados 2026 →</a> · <a href="/lfa/historia/">Campeones del Tazón México →</a> · <a href="/playoffs/">Playoffs de los 14 Grandes →</a> · <a href="/nacional/playoffs/">Playoffs de la Nacional →</a></p>'
    b += '<p class="note">Resultados: estadísticas oficiales de la LFA (stats.lfa.mx).</p>'
    out.append(G.write('/lfa/playoffs/', page(f'Playoffs LFA: semifinales y Tazón México', f'Playoffs de la LFA: resultados de las semifinales y el Tazón México IX de 2026 ({tname(TN, fin[0][2] if fin[0][3] > fin[0][4] else fin[0][5])} campeón) y las fechas de {SEASON}: comodines 15 may, semifinales 23 may y Tazón México 5 jun.', '/lfa/playoffs/', b, [ldt])))
    nav, ldt = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Equipos', None)])
    b = (nav + f'<h1 class="gm-h1">Equipos de la LFA {SEASON}</h1><p class="gm-meta">Los 10 equipos de la temporada {SEASON}, con los de expansión Toros Edomex, Makos de Cancún y Panteras CDMX.</p>'
         f'<div class="tcs">{team_cards(teams, TN)}</div><p class="note">Toca un equipo para ver su página. Estadios y head coaches de 2026 salvo los cambios ya anunciados para {SEASON}. Los escudos son diseños propios del sitio, no los logos oficiales.</p>')
    out.append(G.write('/lfa/equipos/', page(f'Equipos de la LFA {SEASON}', f'Los 10 equipos de la LFA {SEASON}: ciudad, estadio y head coach de cada uno, con Toros Edomex, Makos de Cancún y Panteras CDMX.', '/lfa/equipos/', b, [ldt])))
    # páginas de equipo (mismo orden que en la Liga Mayor: Estadísticas · El equipo · Calendario · Cuerpo técnico · Líderes · Roster · Historia · Otros)
    import extras as EX
    SP, GM = load_stats(R)
    TV, TR, CLT = team_stats_lfa(SP, TN)
    out += lfa_games_pages(TN, SP, GM, teams)
    tb = {r[0]: (i + 1, r) for i, r in enumerate(PREV['table'])}
    order = draft_order()
    for t in teams:
        k = t['clave']
        if k not in TSLUG:
            continue
        nav, ld_b = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Equipos', '/lfa/equipos/'), (t['equipo'], None)])
        # mismo encabezado que los 14 Grandes (.hero: escudo, nombre en mayúsculas, Compartir y Descargar imagen)
        b = nav + (f'<div class="hero"><img class="badge" src="/img/lfa/{k}.png" alt="Escudo (diseño del sitio) de {e(t["equipo"])}" width="72" height="72" style="width:72px;height:72px;image-rendering:pixelated"><div><h1>{e(t["equipo"])}</h1>'
                   f'<div class="sub" style="margin:4px 0 0">{e(t.get("ciudad", ""))} · LFA {SEASON}{" · equipo de expansión" if k in EXP else ""}</div></div></div>')
        _rk = next(((i + 1, w_, l_) for i, (k_, w_, l_, pf_, pa_) in enumerate(PREV['table']) if k_ == k), None)
        _og = G.team_og(team_path(k), f'/img/lfa/{k}.png', t['equipo'], f'{t.get("ciudad", "")} · LFA {SEASON}',
                        f'{_rk[1]}-{_rk[2]}' if _rk else 'NUEVO', f'{_rk[0]}.º en {PREV["season"]}' if _rk else f'Expansión {SEASON}',
                        f'Temporada {SEASON}: arranca el {SEASON_START}', t.get('head coach') or '', color='#F26A5F', brand='LFA UNOFFICIAL', accent='#F26A5F')
        cap = f'{int(t["capacidad"]):,}' if (t.get('capacidad') or '').isdigit() else '—'
        hc = e(t.get('head coach') or '—')
        if k in COACH:
            hc = f'<a href="{COACH[k]}">{hc}</a>'
        facts = [('Ciudad', e(t.get('ciudad') or '—')), ('Estadio', e(G.estadio(t.get('estadio')) or '—')), ('Capacidad', cap), ('Head coach', hc), ('Primera temporada', str(DEBUT.get(k, '—')))]
        _sg = seguidores()
        if _sg and k in _sg[0]:
            _v = _sg[1][-1]['v']
            _pos = sorted(_v, key=lambda x: -_v[x]).index(k) + 1 if k in _v else None
            facts.append(('Instagram', f'<a href="https://www.instagram.com/{e(_sg[0][k])}/" rel="noopener" target="_blank">@{e(_sg[0][k])}</a>'))
        po = [x for x in PREV['playoffs'] if k in (x[2], x[5])]
        b += EX.fav_blk(k, 'lmu-fav-lfa', 'LFA')
        if (t.get('boletos') or '').startswith('http'):
            bol = t.get('boletera') or 'la boletera oficial'
            b += (f'<div class="cta2 one" style="margin-top:10px"><a href="{e(t["boletos"])}" rel="noopener" target="_blank"><b>Compra tus boletos</b>'
                  f'<span>Los boletos de {e(SHORT.get(k, t["equipo"]))} se venden en {e(bol)}, su boletera oficial. El sitio no gana nada por la venta.</span></a></div>')
        if k in tb:
            pl, r = tb[k]
            b += (f'<div class="facts4 num"><div><b>{r[1]}-{r[2]}</b><span>Récord {PREV["season"]}</span></div><div><b>{pl}°</b><span>Lugar de 7</span></div>'
                  f'<div><b>{r[3]}</b><span>Pts a favor</span></div><div><b>{r[4]}</b><span>Pts en contra</span></div></div>')
        # Estadísticas del equipo
        b += EX.TS_CSS + '<!--TS--><h2 id="estadisticas" style="font-size:var(--fs-28);margin-top:22px">Estadísticas del equipo</h2>'
        if k in TV:
            b += (f'<p class="sub" style="margin:-2px 0 8px">Temporada {PREV["season"]} completa (con playoffs) y su lugar entre los {len(TV)} equipos. '
                  f'<a href="/lfa/estadisticas/equipos/">Rankings →</a> · <a href="/lfa/estadisticas/jugadores/?equipo={k}">Estadísticas de cada jugador →</a></p>'
                  f'<div class="tsk">{EX.team_cards_html(k, TV, TR, C=CLT)}</div><p class="note">Fuente: {CLT["src"]}.</p>')
        else:
            b += f'<p class="gm-meta">Sin estadísticas todavía: debuta en la temporada {SEASON}.</p>'
        b += '<!--/TS-->'
        mv = movs_html(MOVS, k)
        if mv:
            b += (f'<h2 id="movimientos" style="font-size:var(--fs-28);margin-top:22px">Movimientos</h2><p class="sub" style="margin:-2px 0 8px">Firmas, renovaciones, trades y bajas rumbo a {SEASON}. '
                  '<a href="/lfa/movimientos/">Todos los movimientos de la LFA →</a></p>' + mv)
        # El equipo
        if k in tb:
            res = []
            for x in po:
                won = (x[2] == k and x[3] > x[4]) or (x[5] == k and x[4] > x[3])
                riv = x[5] if x[2] == k else x[2]
                mine, his = (x[3], x[4]) if x[2] == k else (x[4], x[3])
                res.append(f'{x[0].lower() if x[0] == "Semifinal" else x[0]}: {"ganó" if won else "perdió"} {mine}-{his} ante {e(tname(TN, riv))}')
            y26 = f'<b>{PREV["season"]}:</b> {r[1]}-{r[2]} en temporada regular ({pl}.º de 7)' + (' · ' + '; '.join(res) if res else ' · no calificó a semifinales')
        else:
            y26 = f'<b>{SEASON}:</b> primera temporada en la LFA (equipo de expansión).'
        b += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">El equipo</h2><div class="card"><p class="y26">{y26}</p>'
              + (f'<p class="tblurb">{e(NOTE[k])}</p>' if NOTE.get(k) else '')
              + '<dl class="facts">' + ''.join(f'<div><dt>{a}</dt><dd>{v}</dd></div>' for a, v in facts) + '</dl></div>')
        # Calendario y resultados
        mine = [g for g in games if k in (g['a'], g['h'])]
        if mine:
            cal27 = ''
            for g in mine:
                home = g['h'] == k
                o = g['a'] if home else g['h']
                fin_ = g['e'] == 'final' and g['as'] is not None and g['hs'] is not None
                if fin_:
                    my, ot = (g['hs'], g['as']) if home else (g['as'], g['hs'])
                    res_ = f'{"G" if my > ot else "P" if my < ot else "E"} {my}-{ot}'
                else:
                    res_ = e(' · '.join(x for x in (g['d'], g['t'] and g['t'] + ' h') if x))
                lbl = {'SF': 'Semis', 'F': 'Final'}.get(g['r'], 'S' + g['r'])
                cal27 += (f'<tr><td class="pos">{lbl}</td><td class="team"><a href="{team_path(o)}">{"vs" if home else "en"} {e(tname(TN, o))}</a>'
                          f'<div style="font-size:var(--fs-12);color:var(--muted)">{e(g.get("det", ""))}</div></td><td class="r num">{res_}</td></tr>')
            b += (f'<h2 id="calendario" style="font-size:var(--fs-28);margin-top:22px">Calendario {SEASON}</h2>'
                  f'<div class="tbl-box"><table class="cal"><thead><tr><th>Sem</th><th>Rival</th><th>Fecha</th></tr></thead><tbody>{cal27}</tbody></table></div>'
                  '<p class="sub" style="margin-top:6px"><a href="/lfa/juegos/">Calendario de toda la liga →</a></p>')
        b += f'<h2 id="{"resultados" if mine else "calendario"}" style="font-size:var(--fs-28);margin-top:22px">{("Resultados " + str(PREV["season"])) if mine and k in tb else ("Calendario y resultados " + str(PREV["season"] if k in tb else SEASON))}</h2>' if (k in tb or not mine) else ''
        if k in tb:
            cal, played = '', {g[0] for g in lfa_2026.RES if k in (g[2], g[5])}
            for wk in [str(i) for i in range(1, 8)] + ['SF', 'F']:
                gs = [g for g in lfa_2026.RES if g[0] == wk and k in (g[2], g[5])]
                lbl = {'SF': 'Semis', 'F': 'Final'}.get(wk, 'S' + wk)
                if not gs:
                    if wk.isdigit():
                        cal += f'<tr class="descanso"><td class="pos">{lbl}</td><td class="team" style="color:var(--muted)">Descanso</td><td class="r num" style="color:var(--muted)">—</td></tr>'
                    continue
                g = gs[0]
                home = g[5] == k
                o = g[2] if home else g[5]
                my, ot = (g[4], g[3]) if home else (g[3], g[4])
                gp = lfa_game_path(g)
                res_ = f'{"G" if my > ot else "P"} {my}-{ot}'
                cal += (f'<tr><td class="pos">{lbl}</td><td class="team"><a href="{team_path(o)}">{"vs" if home else "en"} {e(tname(TN, o))}</a></td>'
                        f'<td class="r num"><a href="{gp}">{res_}</a></td></tr>')
            b += f'<div class="tbl-box"><table class="cal"><thead><tr><th>Sem</th><th>Rival</th><th>Resultado</th></tr></thead><tbody>{cal}</tbody></table></div>'
        elif not mine:
            b += f'<p class="gm-meta">La LFA todavía no publica el calendario {SEASON}. La temporada arranca el {SEASON_START}.</p>'
        # Cuerpo técnico
        b += '<h2 style="font-size:var(--fs-28);margin-top:22px">Cuerpo técnico</h2>'
        if t.get('head coach'):
            nm_ = f'<a href="{COACH[k]}" style="color:inherit">{e(t["head coach"])}</a>' if k in COACH else e(t['head coach'])
            b += (f'<div class="list"><div class="li"><b>{nm_}</b><span class="res" style="color:var(--muted);font-weight:500">Head coach</span></div></div>'
                  '<p class="sub" style="margin-top:6px">Los coordinadores se agregan en cuanto la LFA o el equipo los confirmen.</p>')
        else:
            b += '<p class="gm-meta">Sin información todavía.</p>'
        # Líderes de la temporada
        b += '<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes de la temporada</h2>'
        st_ = team_stars(SP, k)
        if st_:
            b += (f'<p class="sub" style="margin:-2px 0 8px">Los mejores del equipo en la temporada {PREV["season"]} (con playoffs): pase, tierra, recepción, tackles, sacks e intercepciones. '
                  'Estadísticas oficiales de la LFA (stats.lfa.mx).</p>' + st_)
        else:
            b += f'<p class="gm-meta">Sin estadísticas todavía: debuta en la temporada {SEASON}.</p>'
        # Nuevos para la temporada que viene (Draft, firmas, trades) y roster de la temporada pasada
        rh = roster_html(k, R)
        nh = nuevos_html(k, TN, roster=not rh)
        if nh:
            nh = nh.replace('</p>', '</p>' + RFILTRO, 1)
        elif rh:
            rh = rh.replace('</p>', '</p>' + RFILTRO, 1)
        b += nh
        if DRAFT_OVER:
            b += faltan_html(k, R, SP)
        b += rh or ((f'<h2 id="roster" style="font-size:var(--fs-28);margin-top:22px">Roster</h2><p class="gm-meta">Sin roster todavía: se arma en el <a href="/lfa/draft/">Draft</a> del '
                     f'{DRAFT_DATE[1].split(",")[0]} y en la pretemporada.</p>') if not DRAFT_OVER else '')
        # Historia (con Tazón México y Draft adentro)
        hh = history_html(k)
        if not hh:
            hh = f'<h2 style="font-size:var(--fs-28);margin-top:22px">Historia</h2><p class="gm-meta">Equipo de expansión: su primera temporada en la LFA es {SEASON}.</p>'
        b += hh
        won, lost = tazon_of(k)
        if won or lost:
            b += '<h3 style="font-size:var(--fs-20);margin:16px 0 6px">Tazón México</h3><ul>' + ''.join(f'<li><b>Campeón</b> del Tazón México {n} ({y}){" · " + sc if sc else ""} ante {e(r)}</li>' for n, y, sc, r in won) \
                 + ''.join(f'<li>Finalista del Tazón México {n} ({y}){" · " + sc if sc else ""} ante {e(c)}</li>' for n, y, sc, c in lost) + '</ul>'
        d26 = [x for x in DRAFT if x[1] == k]
        b += f'<h3 style="font-size:var(--fs-20);margin:16px 0 6px">Draft</h3>'
        if d26:
            p_, _, n_, pos_, sc_, s_ = d26[0]
            b += f'<p>En el Draft 2026 eligió en el turno {p_} de la primera ronda a <b>{e(n_)}</b> ({pos_}), de <a href="/equipos/{s_}/">{e(sc_)}</a>.</p>'
        picks = [i + 1 for i, x in enumerate(DRAFT_ORDER) if x == k]
        if picks:
            b += (f'<p>En el <a href="/lfa/draft/">Draft {SEASON}</a> ({DRAFT_RANGO if DRAFT_OVER else DRAFT_DATE[1]}) {"tuvo" if DRAFT_OVER else "tiene"} {len(picks)} {"selecciones" if len(picks) > 1 else "selección"}: '
                  + ', '.join(f'la {p} ({rnd(p - 1)}.ª ronda)' for p in picks) + '.'
                  + ''.join(f' La {p} le llegó de {SHORT[VIA[p]]} en un cambio.' for p in picks if p in VIA)
                  + ''.join(f' Cedió la {p} ({rnd(p - 1)}.ª ronda) a {SHORT[DRAFT_ORDER[p - 1]]}.' for p, v in sorted(VIA.items()) if v == k) + '</p>')
            if DRAFT_OVER and nuevos_html(k, TN):
                b += f'<p><a href="#{"nuevos" if R.get(k) else "roster"}">A quién eligió →</a></p>'
            elif k in NEEDS:
                b += f'<p style="margin:10px 0 4px"><b>Lo que busca en el Draft</b></p><div class="gm-meta" style="line-height:1.6">{needs_html(k)}</div><p class="note" style="margin-top:4px">Fuente: {NEED_SRC}.</p>'
        else:
            b += (f'<p>No tiene selecciones en el <a href="/lfa/draft/">Draft {SEASON}</a>: cedió sus turnos en cambios.'
                  + ''.join(f' La {p} ({rnd(p - 1)}.ª ronda) quedó en manos de {SHORT[DRAFT_ORDER[p - 1]]}.' for p, v in sorted(VIA.items()) if v == k) + '</p>')
            if k in NEEDS:
                b += f'<p style="margin:10px 0 4px"><b>Lo que buscaba antes de ceder sus turnos</b></p><div class="gm-meta" style="line-height:1.6">{needs_html(k)}</div><p class="note" style="margin-top:4px">Fuente: {NEED_SRC}.</p>'
        others = ''.join(f'<a class="tc" href="{team_path(x["clave"])}" style="display:flex;gap:8px;align-items:center">{chip(x["clave"])}<b>{e(x["equipo"])}</b></a>' for x in teams if x['clave'] != k and x['clave'] in TSLUG)
        b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Otros equipos de la LFA</h2><div class="tcs">{others}</div>'
        b += '<p class="note">El escudo es un diseño propio del sitio, no el logo oficial del equipo. Sitio no oficial; no está afiliado a la LFA.</p>'
        ldt = {'@context': 'https://schema.org', '@type': 'SportsTeam', 'name': t['equipo'], 'sport': 'Fútbol americano', 'memberOf': {'@type': 'SportsOrganization', 'name': 'LFA'}}
        out.append(G.write(team_path(k), page(f'{t["equipo"]}: equipo de la LFA {SEASON}', f'{t["equipo"]} en la LFA {SEASON}: roster, historia, temporada por temporada, estadio, head coach, Tazón México y Draft.', team_path(k), b, [ld_b, ldt], og_img=_og or '/og-lfa.png')))
    # Draft
    nav, ld_b = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), (f'Draft {SEASON}', None)])
    if DRAFT_OVER:
        b = nav + (f'<h1 class="gm-h1">Draft LFA {SEASON}: resultados</h1><p class="gm-meta">Se realizó {DRAFT_RANGO}: la fase 1 en el {DRAFT_SEDE} y las fases 2 y 3 en línea. '
                   f'Transmisión: <a href="{DRAFT_TV[1]}" rel="noopener">{DRAFT_TV[0]}</a>. Los equipos de la LFA eligieron a jugadores que terminaron su elegibilidad en la ONEFA.</p>')
    else:
        b = nav + f'<h1 class="gm-h1">Draft LFA {SEASON}</h1><p class="gm-meta">{DRAFT_DATE[1]}, en el {DRAFT_SEDE}. Transmisión: <a href="{DRAFT_TV[1]}" rel="noopener">{DRAFT_TV[0]}</a>. Los equipos de la LFA eligen a jugadores que terminaron su elegibilidad en la ONEFA.</p>'
    # nombres de la ONEFA para ligar en vivo cada selección con su perfil (se pide solo cuando ya hay selecciones)
    try:
        REG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ids_jugadores.json'), encoding='utf-8'))
        PLJ = [[v['name'], v['url'], (G.TEAMS.get(v['team'], {}).get('n') if v['liga'] == '14G' else G.NFULL.get(v['team'])) or v['team']] for v in REG.values()]
        fpj = os.path.join(G.SITE, 'lfa', 'draft', 'jugadores.json')
        os.makedirs(os.path.dirname(fpj), exist_ok=True)
        js_ = json.dumps(PLJ, ensure_ascii=False, separators=(',', ':'))
        if not os.path.exists(fpj) or open(fpj, encoding='utf-8').read() != js_:
            open(fpj, 'w', encoding='utf-8').write(js_)
    except Exception as ex:
        print('aviso: jugadores.json del Draft:', ex)
    s_last, s_esc, s_res = draft_sections(TN)
    b += draft_resumen(TN) if DRAFT_OVER else s_last
    hero_ = draft_hero(order, TN, here=True)
    PK = {d['pick']: d for d in DPICKS}
    trs = ''
    for i in range(len(DRAFT_ORDER)):
        k = DRAFT_ORDER[i]
        d = PK.get(i + 1, {})
        k = d.get('k') or k
        sub_ = f'vía {SHORT[VIA[i + 1]]}' if i + 1 in VIA else ('compensatoria' if i + 1 in COMP else ('extra por cambio' if extra_pick(i) else ''))
        tm_ = (f'<span style="display:inline-flex;gap:6px;align-items:center">{chip(k) if k in COLOR or k == "X10" else ""}<span style="display:flex;flex-direction:column;line-height:1.25">'
               f'<span class="dk">{e(SHORT.get(k, "Décimo equipo" if k == "X10" else ("Por confirmar" if k == "?" else k)))}</span>'
               + (f'<small style="color:var(--muted);font-size:var(--fs-12)">{TRADE_TAG if i + 1 in TRADE_POR else ""}{e(sub_)}{(" · por " + e(TRADE_POR[i + 1])) if i + 1 in TRADE_POR else ""}</small>' if sub_ else '') + '</span></span>')
        jg = d.get('jugador', '')
        jl = f'<a href="{d["url"]}">{e(jg)}</a>' if d.get('url') else e(jg)

        trs += (f'<tr data-pick="{i + 1}"{" class=q" if jg else ""}><td>{i + 1}</td><td class="hm">{rnd(i)}</td><td class="tm">{tm_}</td>'
                f'<td class="tm dj">{jl or "—"}</td><td class="dp">{e(d.get("pos", ""))}</td><td class="tm hp du">{onefa_cell(d.get("onefa", ""))}</td><td class="dimg"></td></tr>')
    b += (f'<h2 id="selecciones" style="font-size:var(--fs-28);margin-top:18px;scroll-margin-top:80px">Selecciones</h2><p class="gm-meta"><span id="dcount">{sum(1 for d in DPICKS if d["jugador"] and not G.norm(d["jugador"]).startswith("seleccion anulada"))}</span> selecciones válidas{(" y " + str(sum(1 for d in DPICKS if G.norm(d.get("jugador") or "").startswith("seleccion anulada"))) + " anuladas") if any(G.norm(d.get("jugador") or "").startswith("seleccion anulada") for d in DPICKS) else ""}. El Draft terminó: Fase 1 (rondas 1 a 3), Fase 2 (rondas 4 a 6) y Fase 3, el draft de expansión (rondas 7 a 21).</p>'
          f'<div class="tbl-box"><table class="lt lr"><thead><tr><th>#</th><th class="hm">Ronda</th><th class="tm">Equipo</th><th class="tm">Jugador</th><th>Pos</th><th class="tm hp">Equipo ONEFA</th><th aria-label="Imagen"></th></tr></thead><tbody>{trs}</tbody></table></div>'
          '<p class="note">Orden oficial de la LFA, ya con los cambios. Toros, Makos y Panteras rotan al frente de cada ronda. Las marcadas TRADE vinieron de un cambio (ver <a href="#cambios">Cambios</a>).</p>')
    if not DRAFT_OVER:   # cuenta regresiva, candidatos y orden en vivo: solo antes y durante el Draft (después se encimaban los nombres)
        b += hero_
    # Formato del Draft: 3 fases (cartel oficial del Draft y publicación de Toros Edomex, 7 dic 2026)
    b += ('<h2 id="formato" style="font-size:var(--fs-28);margin-top:18px;scroll-margin-top:80px">Formato</h2><div class="card"><ol style="margin:0;padding-left:20px;line-height:1.6">'
          f'<li><b>Fase 1, presencial:</b> lunes 7 de diciembre, 18:00 h, en el {DRAFT_SEDE}. 3 rondas, 32 selecciones: son las de arriba. La 21 (Mexicas) y la 32 (Gallos Negros) son compensatorias; la 8 y la 18 se anularon y la de Dinos en la 3.ª ronda (la 29) se retiró. Caudillos recibió la 33, al inicio de la 4.ª ronda, como compensación porque su selección 18, Jorge Piña, no era elegible en esa fase.</li>'
          '<li><b>Fase 2, virtual:</b> martes 8 de diciembre. 3 rondas (4.ª a 6.ª), 31 selecciones (de la 33 a la 63).</li>'
          '<li><b>Fase 3, draft de expansión:</b> miércoles 9 de diciembre. 15 rondas (7.ª a 21.ª), 43 selecciones (de la 64 a la 106). Participan solo los equipos de expansión: Toros, Makos y Panteras; Reyes eligió en la 65 por el cambio de Elías Montini con Makos.</li>'
          f'</ol><p class="note" style="margin-top:8px">Transmisión: <a href="{DRAFT_TV[1]}" rel="noopener">{DRAFT_TV[0]}</a>. Fuente: cartel oficial del Draft LFA 2027 y Toros Edomex.</p></div>')
    b += ('<h2 id="cambios" style="font-size:var(--fs-28);margin-top:18px;scroll-margin-top:80px">Cambios</h2><div class="card"><ul style="margin:0;padding-left:20px;line-height:1.6">'
          + ''.join(f'<li><b>{e(SHORT[k])}</b> recibe a <b>{e(j)}</b> ({pos}) de {e(SHORT[o])}; <b>{e(SHORT[o])}</b> recibe {txt}. <small>(Día del Draft)</small></li>' for k, j, pos, o, txt in TRADES_DIA)
          + ''.join(f'<li><b>{e(SHORT[k])}</b> recibe a <b>{e(j)}</b> ({pos}) de Reyes; <b>Reyes</b> recibe {txt}.</li>' for k, j, pos, txt in TRADES)
          + '</ul><p class="note" style="margin-top:8px">Fuentes: transmisión del Draft (7 de diciembre) y Reyes de Jalisco (Instagram, 6 de diciembre). Firmas y otros cambios: <a href="/lfa/movimientos/">Movimientos</a>.</p></div>')
    b += s_res + s_esc + draft_js(TN)
    nr = ''.join(f'<div style="padding:12px 14px;border-top:1px solid var(--line)"><a href="{team_path(k)}" style="display:inline-flex;gap:8px;align-items:center;color:inherit;text-decoration:none;margin-bottom:6px">{chip(k)}<b>{e(SHORT[k])}</b></a>'
                 f'<div class="gm-meta" style="line-height:1.6;margin:0">{needs_html(k)}</div></div>'
                 for k in sorted(NEEDS, key=lambda k: DRAFT_ORDER.index(k) if k in DRAFT_ORDER else 99))
    b += (f'<h2 id="necesidades" style="font-size:var(--fs-28);margin-top:22px;scroll-margin-top:80px">Qué busca cada equipo</h2><p class="gm-meta">Prioridades que publicó la LFA para cada equipo: urgente, poner atención y puede esperar. '
          'Toros, Makos y Panteras no las publicaron.</p>'
          f'<div class="tbl-box" style="padding:0">{nr}</div>'
          f'<p class="note">Fuente: {NEED_SRC}.</p>')
    b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Los prospectos de la ONEFA</h2>' + top10_html()
    b += (f'<p class="gm-meta" style="margin-top:12px">Los demás declarados, los mejores por posición y el top 15 completo están en la página de prospectos, con su perfil y estadísticas de la Liga Mayor.</p>'
          + (f'<div class="cta2 one"><a href="/prospectos-2026/"><b>Resultados del Draft para la ONEFA</b><span>Qué pasó con cada prospecto de los 14 Grandes y la Nacional</span></a></div>' if DRAFT_OVER else f'<div class="cta2 one"><a href="/prospectos-2026/"><b>Ver todos los prospectos al Draft {SEASON}</b><span>14 Grandes y Conferencia Nacional</span></a></div>'))
    b += f'<h2 style="font-size:var(--fs-20);margin-top:22px">Primera ronda del Draft {PREV["season"]}</h2><div class="tbl-box"><table class="lt"><thead><tr><th class="hm">#</th><th class="tm">Equipo</th><th class="tm">Jugador · posición · equipo ONEFA</th></tr></thead><tbody>{dr}</tbody></table></div>'
    b += '<p class="note">Fuentes: orden de selección publicado por la LFA en Facebook (4 de diciembre de 2026); Zócalo (fecha del Draft); Por Esto y Radio Davinci Cancún (equipos de expansión). Sitio no oficial; no está afiliado a la LFA.</p>'
    ld_ev = {'@context': 'https://schema.org', '@type': 'Event', 'name': f'Draft LFA {SEASON}', 'startDate': DRAFT_DATE[0], 'endDate': '2026-12-09T23:59:00-06:00', 'eventStatus': 'https://schema.org/EventScheduled', 'eventAttendanceMode': 'https://schema.org/MixedEventAttendanceMode', 'location': [{'@type': 'Place', 'name': 'Foro Total Play', 'address': {'@type': 'PostalAddress', 'addressLocality': 'Ciudad de México', 'addressCountry': 'MX'}}, {'@type': 'VirtualLocation', 'url': DRAFT_TV[1]}], 'organizer': {'@type': 'SportsOrganization', 'name': 'Liga de Fútbol Americano Profesional (LFA)', 'url': 'https://www.lfa.mx'}, 'description': f'Draft de la LFA {SEASON} en 3 fases: 7 de diciembre presencial en el Foro Total Play, 8 de diciembre virtual y 9 de diciembre draft de expansión. Selecciones en vivo y prospectos de la ONEFA.', 'image': 'https://ligamayorunofficial.com/og.png', 'url': 'https://ligamayorunofficial.com/lfa/draft/'}
    if DRAFT_OVER:
        out.append(G.write('/lfa/draft/', page(f'Draft LFA {SEASON}: resultados, las {len([d for d in DPICKS if d.get("jugador") and "anulad" not in G.norm(d.get("jugador",""))])} selecciones y de qué equipo de la ONEFA vino cada una',
                                               f'Resultados del Draft LFA {SEASON} ({DRAFT_RANGO}): pick por pick, la clase de cada equipo, cuántos jugadores aportó cada equipo de la ONEFA y los cambios.',
                                               '/lfa/draft/', b, [ld_b, ld_ev], og_img=draft_og(TN))))
    else:
      out.append(G.write('/lfa/draft/', page(f'Draft LFA {SEASON} en vivo: selecciones, orden y prospectos', f'Draft LFA {SEASON} en vivo: {DRAFT_DATE[1]}, Foro Total Play, transmisión en YouTube. Selecciones pick por pick, orden oficial con cambios, Top 15 de prospectos de la ONEFA y draft de expansión de Toros, Makos y Panteras.', '/lfa/draft/', b, [ld_b, ld_ev], og_img=make_og('/lfa/draft/og.png', f'Draft LFA {SEASON} · selecciones en vivo · Top 15 · prospectos', 'DRAFT 2027'))))
    # perfiles de jugadores de la LFA (los que ya tenían perfil de la ONEFA conservan ese)
    import jugadores as J
    for k, P_ in R.items():
        for p in P_:
            if p.get('url') and not p.get('onefa'):
                out.append(G.write(p['url'], lfa_player_page(p, k, TN, J.CSS)))
    json.dump([{k_: v_ for k_, v_ in m_.items() if isinstance(v_, (str, int, float, bool))} for m_ in MOVS], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lfa_movs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)   # copia para validar_datos.py
    for mv in MOVS:
        if mv.get('propio') and mv.get('url'):
            p_ = {'name': mv['jugador'], 'n': re.sub(r'\D', '', mv.get('numero', '')), 'pos': mv.get('posicion', ''), 'h': mv.get('estatura', '').replace('m', '').strip(), 'w': mv.get('peso', '').lower().replace('kg', '').strip(),
                  'nat': mv.get('nacionalidad', ''), 'u': mv.get('procedencia', ''), 'url': mv['url']}
            out.append(G.write(mv['url'], lfa_player_page(p_, mv['a'].upper(), TN, J.CSS, mov=mv)))
    for d in DPICKS:
        if d.get('propio') and d.get('url'):
            p_ = {'name': d['jugador'], 'n': '', 'pos': d.get('pos', ''), 'h': d.get('h', ''), 'w': d.get('w', ''), 'nat': '', 'u': d.get('onefa', ''), 'url': d['url']}
            out.append(G.write(d['url'], lfa_player_page(p_, d['k'], TN, J.CSS, draft=d)))
    # /lfa/estadisticas/jugadores/: la misma tabla con filtros de la Liga Mayor, con los números oficiales de la LFA 2026
    import extras as EX
    SP, _gm = load_stats(R)
    os.makedirs(os.path.join(G.SITE, 'lfa', 'jugadores'), exist_ok=True)
    # dos archivos: con playoffs (todo lo publicado) y solo temporada regular (el criterio de la Liga Mayor)
    for fn, rows in (('stats.json', stats_rows(SP, TN)), ('stats_regular.json', stats_rows(load_stats_regular(SP), TN))):
        js = json.dumps({'keys': EX.SKEYS, 'p': rows}, ensure_ascii=False, separators=(',', ':'))
        fp = os.path.join(G.SITE, 'lfa', 'jugadores', fn)
        if not os.path.exists(fp) or open(fp, encoding='utf-8').read() != js:
            open(fp, 'w', encoding='utf-8').write(js)
    sjs = (EX.ST_JS.replace("U.get('liga')==='nac'?'NAC':'14G'", "'LFA'").replace("/img/${p[10]==='NAC'?'N_':''}${E(p[1])}.png", "/img/lfa/${E(p[1])}.png")
           .replace("fetch('/jugadores/stats.json').then(r=>r.json()).then(j=>{D=j.p;teams();draw()});",
                    "const FZ={};const fz=()=>new URLSearchParams(location.search).get('fase')==='playoffs'?'stats':'stats_regular';"
                    "function load(f){chips($('sts'),f);const go=()=>{D=FZ[f];teams();draw();const u=new URL(location.href);if(f==='stats')u.searchParams.set('fase','playoffs');else u.searchParams.delete('fase');history.replaceState(null,'',u)};"
                    "if(FZ[f])go();else fetch('/lfa/jugadores/'+f+'.json').then(r=>r.json()).then(j=>{FZ[f]=j.p;go()})}"
                    "$('sts').addEventListener('click',e=>{const b=e.target.closest('button');if(b)load(b.dataset.v)});load(fz());")
           .replace("history.replaceState(null,'',location.pathname+(u.toString()?'?'+u:''))", "if(new URLSearchParams(location.search).get('fase'))u.set('fase','playoffs');history.replaceState(null,'',location.pathname+(u.toString()?'?'+u:''))"))
    assert "'LFA'" in sjs and '/img/lfa/' in sjs and "'/lfa/jugadores/'+f" in sjs
    navs, lds = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Estadísticas', '/lfa/estadisticas/'), ('Jugadores', None)])
    cats = [('pase', 'Pase'), ('tierra', 'Tierra'), ('recepcion', 'Recepción'), ('defensa', 'Defensa'), ('td', 'Anotaciones'), ('pateo', 'Pateo')]
    bs = navs + (f'<h1 class="gm-h1">Estadísticas de jugadores LFA {PREV["season"]}</h1><p class="gm-meta">Todos los jugadores de la temporada {PREV["season"]}, no solo los líderes. Elige solo temporada regular (como en la Liga Mayor) o con semifinales y Tazón México. '
                 'Elige la categoría, filtra por equipo o busca un nombre, y toca cualquier columna para ordenar.</p>')
    bs += ('<div id="stl" hidden><button type="button" data-v="LFA" aria-pressed="true">LFA</button></div>'
           '<div class="drf" id="sts"><button type="button" data-v="stats_regular" aria-pressed="true">Temporada regular</button><button type="button" data-v="stats" aria-pressed="false">Con playoffs</button></div>'
           '<div class="drf" id="stc">' + ''.join(f'<button type="button" data-v="{k_}" aria-pressed="{str(k_ == "pase").lower()}">{t_}</button>' for k_, t_ in cats) + '</div>'
           '<div class="stf"><input id="stq" class="srch" type="search" placeholder="Buscar jugador" aria-label="Buscar jugador" autocomplete="off">'
           '<select id="ste" class="srch" aria-label="Equipo"><option value="">Todos los equipos</option></select></div>'
           '<p class="sub" id="stn">Cargando…</p><div class="tbl-box"><table class="roster drt sttab" id="stt"></table></div>')
    bs += ('<p class="note">Estadísticas oficiales de la LFA (stats.lfa.mx), sumadas partido por partido. «Con playoffs» suma semifinales y Tazón México. Tackles = solos + asistidos. '
           'Los promedios piden un mínimo de jugadas para que no gane alguien con un solo intento.</p>'
           '<p class="sub"><a href="/lfa/lideres/">Líderes →</a> · <a href="/lfa/estadisticas/equipos/">Rankings de equipos →</a> · <a href="/estadisticas/jugadores/">Estadísticas de la Liga Mayor →</a></p>')
    out.append(G.write('/lfa/estadisticas/jugadores/', page(f'Estadísticas de jugadores LFA {PREV["season"]}: pase, tierra, recepción y defensa',
                                                            f'Estadísticas individuales de todos los jugadores de la LFA {PREV["season"]}, con filtros por categoría y equipo: pase, tierra, recepción, defensa, anotaciones y pateo.',
                                                            '/lfa/estadisticas/jugadores/', J.CSS + EX.DR_CSS + EX.ST_CSS + bs + sjs, [lds])))
    # Estadísticas de la LFA: mismo formato que /estadisticas/ de la Liga Mayor (tarjetas arriba, líderes abajo).
    # Rosters y jugadores de la ONEFA están en Más: no son estadísticas.
    import extras as EX
    pth_, h_ = EX.team_rank_page(TV, TR, CLT)
    out.append(G.write(pth_, h_))
    nav, ld_b = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Estadísticas', None)])
    b = nav + (f'<h1 class="gm-h1">Estadísticas LFA</h1><p class="gm-meta">Líderes, rankings de equipos y resultados de la temporada {PREV["season"]}. '
               f'Las estadísticas de {SEASON} aparecen aquí cuando arranque la temporada ({SEASON_START}).</p>')
    b += (EX.lead_css() + f'<h2 style="margin-top:14px">Líderes {PREV["season"]} · LFA</h2>' + EX.top3_html(lideres_top3(TN))
          + '<p class="sub" style="margin:6px 0 0"><a href="/lfa/lideres/">Top 5 de todas las categorías →</a></p>')
    b += f'<h2 style="font-size:var(--fs-28);margin-top:14px">Temporada {PREV["season"]}</h2><div class="mas">' + ''.join(f'<a href="{u}"><b>{e(t_)}</b><span>{e(d_)}</span></a>' for t_, d_, u in [
        ('Estadísticas de jugadores', 'Todos los jugadores, con filtros por categoría y equipo', '/lfa/estadisticas/jugadores/'),
        ('Líderes', 'Pase, tierra, recepción y defensa', '/lfa/lideres/'), ('Rankings de equipos', 'Mejor ofensiva, defensiva y balance', '/lfa/estadisticas/equipos/'),
        ('Tabla', f'Posiciones de la temporada {PREV["season"]}', '/lfa/tabla/'), ('Resultados', f'Todos los partidos de {PREV["season"]}, semana por semana', f'/lfa/juegos/{PREV["season"]}/'),
        ('Playoffs', 'Semifinales y Tazón México', '/lfa/playoffs/')]) + '</div>'
    # /lfa/lideres/: los líderes en su propia página (como /lideres/ y /nacional/lideres/)
    navl, ldl = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Estadísticas', '/lfa/estadisticas/'), ('Líderes', None)])
    bl = navl + f'<h1 class="gm-h1">Líderes estadísticos LFA {PREV["season"]}</h1><p class="gm-meta">Los mejores de la temporada {PREV["season"]} en pase, tierra, recepción y defensa (incluye playoffs).</p>'
    bl += lideres_2026_html(TN)
    bl += '<p class="sub" style="margin-top:16px"><a href="/lfa/estadisticas/equipos/">Rankings de equipos →</a> · <a href="/lideres/">Líderes de los 14 Grandes →</a> · <a href="/nacional/lideres/">Líderes de la Nacional →</a></p>'
    bl += '<p class="note">Estadísticas oficiales de la LFA (stats.lfa.mx).</p>'
    out.append(G.write('/lfa/lideres/', page(f'Líderes estadísticos LFA {PREV["season"]}: pase, tierra, recepción y defensa', f'Los líderes de la LFA {PREV["season"]} en yardas de pase, por tierra, recepción, tackles, sacks e intercepciones.', '/lfa/lideres/', bl, [ldl], og_img=lideres_og())))
    b += '<p class="note">Estadísticas oficiales de la LFA (stats.lfa.mx). Rosters y jugadores de la ONEFA en la LFA: <a href="/lfa/mas/">Más</a>. Sitio no oficial; no está afiliado a la LFA.</p>'
    out.append(G.write('/lfa/estadisticas/', page(f'Estadísticas LFA: líderes, rankings de equipos y resultados', f'Estadísticas de la LFA: líderes {PREV["season"]}, rankings de equipos por puntos y resultados.', '/lfa/estadisticas/', b, [ld_b])))
    # buscador: los jugadores de la LFA también salen en /jugadores/?buscar
    jp = os.path.join(G.SITE, 'jugadores', 'index.html')
    if os.path.exists(jp):
        jh = open(jp, encoding='utf-8').read()
        jh = re.sub(r'const LFAJ=.*?;const J=', 'const J=', jh, flags=re.S).replace('.concat(LFAJ);const PG=', ';const PG=').replace('.concat(LFAP);', ';', 1)
        LJ = [[p['name'], 'LFA · ' + SHORT[k], p['pos'], p['n'], p.get('url') or team_path(k)] for k, P_ in R.items() for p in P_]
        # movimientos: al perfil si existe; si el jugador ya está por su roster, esa entrada se actualiza en lugar de repetirse
        _by_url = {x[4]: x for x in LJ if x[4].startswith('/jugadores/')}
        _visto = set()   # MOVS va del más reciente al más viejo: manda el último movimiento
        for m in MOVS:
            u_ = m.get('url') or ''
            if u_ and u_ in _visto:
                continue
            _visto.add(u_)
            d_ = SHORT.get(m.get('a', '').upper(), m.get('a', ''))
            et = f'LFA {SEASON} · {m.get("tipo", "Movimiento")} con {d_}' if m.get('tipo') != 'Baja' else f'LFA {SEASON} · Baja de {SHORT.get(m.get("de", "").upper(), m.get("de", ""))}'
            if u_.startswith('/jugadores/') and u_ in _by_url:
                _by_url[u_][1] = et
                continue
            x = [m['jugador'], et, m.get('posicion', ''), '', u_ if u_.startswith('/jugadores/') else '/lfa/movimientos/']
            LJ.append(x)
            if x[4].startswith('/jugadores/'):
                _by_url[x[4]] = x
        LP = [['Draft LFA ' + str(SEASON), 'LFA', 'draft lfa seleccion', '/lfa/draft/'], ['De la ONEFA a la LFA', 'LFA', 'lfa onefa exjugadores profesional', '/lfa/de-la-onefa/'],
              ['Historia de la LFA', 'LFA', 'lfa historia tazon mexico campeones', '/lfa/historia/'],
              [f'Movimientos LFA {SEASON}', 'LFA', 'movimientos firmas fichajes trades intercambios cambios refuerzos agentes libres bajas', '/lfa/movimientos/']] + [[tname(TN, k), 'Equipo · LFA', 'lfa equipo roster ' + tname(TN, k), team_path(k)] for k in TSLUG]
        jh = jh.replace('<script>const J=', '<script>const LFAJ=' + json.dumps(LJ, ensure_ascii=False) + ',LFAP=' + json.dumps(LP, ensure_ascii=False) + ';const J=', 1)
        jh = re.sub(r'(const J=\[.*?\]);const PG=(\[.*?\]);', lambda m_: m_.group(1) + '.concat(LFAJ);const PG=' + m_.group(2) + '.concat(LFAP);', jh, count=1, flags=re.S)
        open(jp, 'w', encoding='utf-8').write(jh)
    # Más
    nav, ld_b = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Más', None)])
    M = [('/lfa/draft/', f'Draft {SEASON}', f'Resultados, selecciones y jugadores del Draft {SEASON}'), ('/lfa/movimientos/', 'Movimientos', 'Firmas, renovaciones, trades y bajas de cada equipo'), ('/lfa/seguidores/', 'Más seguidos en Instagram', 'Ranking de los equipos por seguidores y dónde seguirlos'), ('/lfa/playoffs/', 'Playoffs', 'Semifinales y Tazón México'), ('/lfa/de-la-onefa/', 'De la ONEFA', 'De qué equipo de la Liga Mayor viene cada jugador de la LFA'),
         ('/prospectos-2026/', 'La ONEFA en el Draft', f'Quién de la ONEFA fue elegido en el Draft {SEASON}'), ('/lfa/equipos/', f'Rosters {PREV["season"]}', 'El roster de cada equipo'), ('/lfa/historia/', 'Historia', 'Cómo nació la liga, récords y equipos que ya no existen'), ('/lfa/records/', 'Récords de equipo', 'Más puntos, victorias más amplias y rachas desde 2017'),
         ('/lfa/historia/#campeones', 'Tazón México', 'Todos los campeones, con su coach y el MVP'), ('/lfa/#equipos', 'Equipos', f'Los 10 equipos de {SEASON}: estadio, coach, roster e historia'),
         ('/coaches/', 'Coaches de la ONEFA', 'Head coaches y coordinadores de la Liga Mayor'), ('/', 'Liga Mayor Unofficial', 'La ONEFA: 14 Grandes y Conferencia Nacional'),
         ('/#info', 'Acerca de', 'Fuentes de los datos y créditos')]
    b = nav + '<h1 class="gm-h1">Más</h1><div class="mas">' + ''.join(f'<a href="{u}"><b>{e(t_)}</b><span>{e(d_)}</span></a>' for u, t_, d_ in M) + '</div>'
    b += '<p class="note">Sitio no oficial hecho por aficionados; no está afiliado a la LFA. ¿Ves un dato equivocado? <a href="/contacto/">Avísanos</a>.</p>'
    navm, ldm = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Más', '/lfa/mas/'), ('Movimientos', None)])
    bm = navm + (f'<h1 class="gm-h1">Movimientos LFA {SEASON}</h1><p class="gm-meta">Firmas de agentes libres, renovaciones, trades y bajas de los 10 equipos rumbo a la temporada {SEASON}, del más reciente al más viejo: {movs_cuenta(MOVS)}. '
                 'Las selecciones del Draft están en <a href="/lfa/draft/">Draft</a>.</p>')
    bm += movs_html(MOVS) or '<p class="gm-meta">Todavía no hay movimientos registrados.</p>'
    bm += ('<p class="note">Fuentes: las cuentas oficiales de Instagram de los equipos (están todas en <a href="/lfa/seguidores/">Más seguidos en Instagram</a>, para que las sigas), '
           'MexFBA y la transmisión del Draft; medidas y trayectoria, de los rosters universitarios y profesionales. '
           'El detalle completo de cada jugador está en su perfil. Sitio no oficial; no está afiliado a la LFA.</p>')
    out.append(G.write('/lfa/movimientos/', page(f'Fichajes LFA {SEASON}: firmas, renovaciones, trades y bajas', f'Todos los fichajes de la LFA rumbo a {SEASON}: firmas, renovaciones, trades y bajas de cada equipo, de qué equipo viene cada jugador, a dónde va, posición y medidas.', '/lfa/movimientos/', bm, [ldm])))
    if seguidores():
        navs_, lds_ = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Más', '/lfa/mas/'), ('Seguidores', None)])
        cu_, C_ = seguidores()
        lider = max(C_[-1]['v'], key=lambda k: C_[-1]['v'][k])
        bsg = navs_ + (f'<h1 class="gm-h1">Equipos de la LFA más seguidos en Instagram</h1><p class="gm-meta">Los 10 equipos de {SEASON} ordenados por seguidores en su cuenta oficial de Instagram. '
                       f'Hoy el más seguido es {e(tname(TN, lider))}. Toca la cuenta para seguir a tu equipo.</p>')
        bsg += seguidores_html(TN)
        bsg += ('<p class="note">' + ('Se actualiza solo una vez al día con la API oficial de Instagram, y cada equipo muestra cuánto subió o bajó desde el día anterior. '
                if C_[-1].get('auto') else 'Se actualiza por cortes: cada conteo nuevo aparece aquí, con lo que subió o bajó cada equipo desde el corte anterior. ')
                + 'Sitio no oficial; no está afiliado a la LFA ni a sus equipos.</p>')
        out.append(G.write('/lfa/seguidores/', page(f'Equipos de la LFA más seguidos en Instagram', f'Ranking de los 10 equipos de la LFA {SEASON} por seguidores en Instagram, con la cuenta oficial de cada uno.', '/lfa/seguidores/', bsg, [lds_])))
    out.append(G.write('/lfa/mas/', page('Más de la LFA', 'Draft, jugadores de la ONEFA en la LFA, prospectos, historia y campeones del Tazón México.', '/lfa/mas/', b, [ld_b])))
    # Historia de la liga: texto corrido y tablas (pestañas como /historia/ de Liga Mayor)
    TK = {'Caudillos': 'CAU', 'Mexicas': 'MEX', 'Fundidores': 'OSO', 'Osos': 'OSO', 'Raptors': 'RAP', 'Dinos': 'DIN', 'Gallos Negros': 'GAL', 'Reyes': 'REY',
          'Mayas': 'MAY', 'Condors': 'CON'}
    LOGO_SET = set(lfa_logos.LOGOS)
    def esc_img(k_, sz=28):
        return f'<img src="/img/lfa/{k_}.png" alt="" width="{sz}" height="{sz}" style="image-rendering:pixelated;flex:none">' if k_ in LOGO_SET else f'<span class="nob"></span>'
    def tm(n):
        k_ = TK.get(n)
        nm = f'<a href="{team_path(k_)}">{e(n)}</a>' if k_ in TSLUG else e(n)
        return f'<div class="tname">{esc_img(k_)}<span>{nm}</span></div>'
    wins = {}
    for _, _, c_, *_r in TAZON:
        wins[c_] = wins.get(c_, 0) + 1
    last = TAZON[-1]
    nav, ld_b = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Historia', None)])
    b = nav + '<h1 class="gm-h1">Historia de la LFA</h1><p class="gm-meta">Cómo nació la liga, todos los campeones del Tazón México, los récords y los equipos que ya no están.</p>'
    b += (f'<div class="facts4 num" style="margin:12px 0 4px"><div><b>{len(TAZON)}</b><span>Tazones México jugados</span></div>'
          f'<div><b>{max(wins.values())}</b><span>Títulos de Caudillos, el que más tiene</span></div><div><b>2016</b><span>Primera temporada</span></div>'
          f'<div><b>{last[1]}</b><span>Último campeón: {e(last[2])}</span></div></div>')
    b += ('<nav class="htabs" aria-label="Secciones de la historia"><a href="#resumen" data-t="resumen">La liga</a><a href="#campeones" data-t="campeones">Campeones</a>'
          '<a href="#records" data-t="records">Récords</a><a href="#equipos" data-t="equipos">Equipos</a></nav>')
    art = ''.join(f'<h2>{e(t_)}</h2>' + ''.join(f'<p>{e(x)}</p>' for x in P_) for t_, P_ in H.LEAGUE)
    art += (f'<h2>{SEASON}: diez equipos</h2><p>Para {SEASON} llegan tres equipos de expansión: Toros Edomex, Makos de Cancún y Panteras CDMX. Con ellos la LFA vuelve a tener diez equipos, '
            f'y los tres eligen primero en el <a href="/lfa/draft/">Draft {SEASON}</a>. La temporada arranca el {SEASON_START}.</p>')
    hoy = ''.join(f'<tr><td class="tm"><b>{a_}</b></td><td class="tm">{e(v)}</td></tr>' for a_, v in H.LEAGUE_FACTS)
    b += (f'<section class="hsec" id="h-resumen" aria-label="La liga"><div class="hart">{art}</div>'
          f'<h2 style="font-size:var(--fs-28);margin-top:24px">La liga hoy</h2><div class="tbl-box"><table class="lt lh"><tbody>{hoy}</tbody></table></div></section>')
    tz = ''.join(f'<tr><td class="pos num">{y}</td><td class="team">{tm(c)}<div class="nt">Tazón {n} · {e(H.TAZON_COACH.get(y, ""))}</div></td><td class="r num"><b>{s_ or "—"}</b></td>'
                 f'<td class="team hm">{tm(r)}</td><td class="ru hm">{e(H.MVP.get(y, "—"))}</td></tr>' for n, y, c, s_, r, ci in reversed(TAZON))
    # títulos por franquicia: Fundidores y Osos son el mismo equipo (cambió de nombre); Condors no es Gallos Negros (la LFA cuenta a Gallos como franquicia nueva desde 2022)
    fw = {}
    for k_, v in wins.items():
        fw['Osos' if k_ == 'Fundidores' else k_] = fw.get('Osos' if k_ == 'Fundidores' else k_, 0) + v
    rank = sorted(fw.items(), key=lambda kv: (-kv[1], kv[0]))
    rk = ''.join(f'<tr><td class="team">{tm(k_)}' + ('<div style="font-size:var(--fs-12);color:var(--muted)">Como Fundidores (2022)</div>' if k_ == 'Osos' and 'Fundidores' in wins else '')
                 + f'</td><td class="r num"><b>{v}</b></td></tr>' for k_, v in rank)
    b += ('<section class="hsec" id="h-campeones" aria-label="Campeones" hidden><h2 style="font-size:var(--fs-28);margin-top:18px">Campeones del Tazón México</h2>'
          f'<div class="tbl-box"><table class="hist"><thead><tr><th>Año</th><th class="tl-l">Campeón</th><th>Final</th><th class="tl-l hm">Rival</th><th class="tl-l hm">MVP del Tazón</th></tr></thead><tbody>{tz}</tbody></table></div>'
          '<p class="note">2020: temporada suspendida tras cinco semanas por la pandemia. 2021: no se jugó. Debajo del campeón: número de Tazón y head coach.</p>'
          f'<h2 style="font-size:var(--fs-28);margin-top:22px">Títulos por equipo</h2><div class="tbl-box"><table class="hist"><thead><tr><th class="tl-l">Equipo</th><th>Títulos</th></tr></thead><tbody>{rk}</tbody></table></div>'
          '<p class="note">Osos de Monterrey es la misma franquicia que Fundidores, solo cambió de nombre. Condors se mudó a Querétaro en 2022 como Gallos Negros, pero la LFA cuenta a Gallos Negros como un equipo nuevo, así que el título de 2019 sigue siendo de Condors.</p></section>')
    rec = ''.join(f'<tr><td class="tm"><b>{a_}</b></td><td class="tm">{e(v)}</td></tr>' for a_, v in H.RECORDS)
    b += (f'<section class="hsec" id="h-records" aria-label="Récords" hidden><h2 style="font-size:var(--fs-28);margin-top:18px">Récords de la LFA</h2>'
          f'<div class="tbl-box"><table class="lt lh"><tbody>{rec}</tbody></table></div><p class="sub" style="margin-top:8px"><a href="/lfa/records/">Récords de equipo con todos los resultados desde 2017 →</a></p></section>')
    gone = ''.join(f'<tr><td class="team"><div class="tname">{esc_img(H.GONE_LOGO.get(a_))}<span>{e(a_)}</span></div></td><td class="num">{e(y)}</td><td class="tm hm2">{e(c)}</td></tr>' for a_, y, c in H.GONE)
    b += ('<section class="hsec" id="h-equipos" aria-label="Equipos" hidden><h2 style="font-size:var(--fs-28);margin-top:18px">Los equipos de ' + str(SEASON) + '</h2><div class="tcs">'
          + ''.join(f'<a class="tc" href="{team_path(x["clave"])}" style="display:flex;gap:8px;align-items:center">{chip(x["clave"])}<b>{e(x["equipo"])}</b></a>' for x in teams if x['clave'] in TSLUG) + '</div>'
          f'<h2 style="font-size:var(--fs-28);margin-top:24px">Equipos que ya no están</h2><div class="tbl-box"><table class="hist"><thead><tr><th class="tl-l">Equipo</th><th>En la LFA</th><th class="tl-l">Qué pasó</th></tr></thead><tbody>{gone}</tbody></table></div>'
          '<p class="note">Los escudos son diseños propios del sitio, no los logos oficiales.</p></section>')
    b += '<p class="note">Fuentes: ' + ', '.join(f'<a href="{u}" rel="noopener">{e(t_)}</a>' for t_, u in H.SOURCES) + ' y los artículos de cada equipo en Wikipedia. Sitio no oficial; no está afiliado a la LFA.</p>'
    b += ("<script>(function(){var ids=['resumen','campeones','records','equipos'];function show(id,sc){if(ids.indexOf(id)<0)id='resumen';ids.forEach(function(k){var s=document.getElementById('h-'+k);if(s)s.hidden=(k!==id)});"
          "document.querySelectorAll('.htabs a').forEach(function(a){a.setAttribute('aria-current',a.getAttribute('data-t')===id?'page':'false')});if(sc){var n=document.querySelector('.htabs');if(n)window.scrollTo(0,Math.max(0,n.offsetTop-60))}}"
          "show((location.hash||'').slice(1),false);addEventListener('hashchange',function(){show((location.hash||'').slice(1),true)})})();</script>")
    out.append(G.write('/lfa/historia/', page('Historia de la LFA: campeones, récords y equipos', 'Historia de la Liga de Fútbol Americano Profesional de México: fundación en 2016, campeones del Tazón México, récords, equipos que desaparecieron, la inversión de GSCP y el patrocinio de Finsus.', '/lfa/historia/', b, [ld_b])))
    # exjugadores en la LFA dentro de las páginas de los equipos de la ONEFA
    alum = {}
    for k_, P in R.items():
        for p in P:
            oh, og = origin(p['u'])
            if og:
                alum.setdefault(og, []).append((k_, p))
    nal = 0
    for (lg, k_), L in alum.items():
        T = jteam(lg, k_)
        fp = os.path.join(G.SITE, T['url'].strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        h0 = re.sub(r'<!--LFA-ALUM-->.*?<!--/LFA-ALUM-->', '', h, flags=re.S)
        L = sorted(L, key=lambda x: (SHORT[x[0]], x[1]['name']))
        items = ''.join(f'<li><a href="{team_path(a)}"><img src="/img/lfa/{a}.png" alt="" width="22" height="22" style="image-rendering:pixelated;vertical-align:middle"> {e(SHORT[a])}</a> · <b>{e(p["name"])}</b> <span style="color:var(--muted)">{e(p["pos"])}</span></li>' for a, p in L)
        sec = (f'<!--LFA-ALUM--><h2 style="font-size:var(--fs-28);margin-top:22px">Exjugadores en la LFA</h2><div class="card"><p class="sub" style="margin:0 0 8px">{len(L)} jugadores que salieron de {e(T["n"])} estuvieron en un roster de la LFA {PREV["season"]}. '
               f'<a href="/lfa/de-la-onefa/">Todos los equipos</a></p><ul style="margin:0;padding-left:18px;line-height:1.7;columns:2 260px">{items}</ul>'
               '<p style="font-size:var(--fs-12);color:var(--muted);margin:8px 0 0">Rosters oficiales de la LFA (stats.lfa.mx).</p></div><!--/LFA-ALUM-->')
        if '<!--HIST-->' in h0:
            h1 = h0.replace('<!--HIST-->', sec + '<!--HIST-->', 1)
        elif '<footer' in h0:
            h1 = h0.replace('<footer', sec + '<footer', 1)
        else:
            continue
        if h1 != h:
            open(fp, 'w', encoding='utf-8').write(h1)
            nal += 1
    print('LFA: exjugadores en', nal, 'páginas de equipos de la ONEFA')
    # página: jugadores de la ONEFA en la LFA
    tot = sum(len(P) for P in R.values())
    n_on = sum(len(L) for L in alum.values())
    grp = sorted(alum.items(), key=lambda kv: (-len(kv[1]), jteam(*kv[0])['n']))
    nav, ld_b = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('De la ONEFA', None)])
    b = nav + (f'<h1 class="gm-h1">De la ONEFA a la LFA</h1><p class="gm-meta">De qué equipo de la Liga Mayor viene cada jugador de la LFA. Rosters oficiales {PREV["season"]} de '
               f'{len(R)} equipos' + ((lambda m_: f' ({m_[0]} todavía no publica el suyo)' if len(m_) == 1 else f' ({", ".join(m_[:-1])} y {m_[-1]} todavía no publican el suyo)')([SHORT[k] for k in TSLUG if not R.get(k)]) if [k for k in TSLUG if not R.get(k)] else '') + '. Toca un equipo de la ONEFA para ver su página.</p>')
    b += (f'<div class="facts4 num" style="margin:10px 0 4px"><div><b>{n_on}</b><span>Jugadores de la ONEFA</span></div><div><b>{round(100 * n_on / tot) if tot else 0}%</b><span>De los rosters</span></div>'
          f'<div><b>{len(alum)}</b><span>Equipos de la ONEFA</span></div><div><b style="font-size:var(--fs-20);line-height:1.15">{e(jteam(*grp[0][0])["n"]) if grp else "—"}</b><span>El que más aporta</span></div></div>')
    rk = ''.join(f'<tr><td>{i + 1}</td><td class="tm"><a class="org" href="#{lg_.lower()}-{k2.lower()}"><img src="{jteam(lg_, k2)["img"]}" alt="" width="20" height="20">{e(jteam(lg_, k2)["n"])}</a></td>'
                 f'<td class="hm">{"14 Grandes" if lg_ == "14G" else "Nacional"}</td><td><b>{len(L)}</b></td></tr>' for i, ((lg_, k2), L) in enumerate(grp))
    b += (f'<h2 style="font-size:var(--fs-28);margin-top:20px">¿Quién manda más jugadores?</h2><div class="tbl-box"><table class="lt"><thead><tr><th>#</th><th class="tm">Equipo ONEFA</th><th class="hm">Conferencia</th><th>En la LFA</th></tr></thead><tbody>{rk}</tbody></table></div>')
    for (lg_, k2), L in grp:
        T = jteam(lg_, k2)
        L = sorted(L, key=lambda x: (SHORT[x[0]], x[1]['name']))
        items = ''.join(f'<li><a href="{team_path(a)}"><img src="/img/lfa/{a}.png" alt="" width="22" height="22" style="image-rendering:pixelated;vertical-align:middle"> {e(SHORT[a])}</a> · <b>{e(p["name"])}</b> <span style="color:var(--muted)">{e(p["pos"])}</span></li>' for a, p in L)
        b += (f'<h2 id="{lg_.lower()}-{k2.lower()}" style="font-size:var(--fs-20);margin-top:20px;scroll-margin-top:70px"><a class="org" href="{T["url"]}" style="font-size:inherit"><img src="{T["img"]}" alt="" width="28" height="28">{e(T["n"])}</a> <span class="ox" style="font-size:var(--fs-16)">{len(L)}</span></h2>'
              f'<div class="card"><ul style="margin:0;padding-left:18px;line-height:1.7;columns:2 260px">{items}</ul></div>')
    # Draft del año: quién llega de la ONEFA (mismo formato que la tabla de la primera ronda)
    D7 = [d for d in sorted(DPICKS, key=lambda d: d['pick']) if d.get('jugador') and not G.norm(d['jugador']).startswith('seleccion anulada') and d.get('onefa_url')]
    if D7:
        by7 = {}
        for d in D7:
            by7.setdefault((d['onefa'], d['onefa_url']), []).append(d)
        g7 = sorted(by7.items(), key=lambda kv: (-len(kv[1]), G.norm(kv[0][0])))
        rk7 = ''.join(f'<tr><td>{i + 1}</td><td class="tm"><a href="{u_}">{e(n_)}</a></td><td><b>{len(L)}</b></td></tr>' for i, ((n_, u_), L) in enumerate(g7))
        dr7 = ''.join(f'<tr><td class="hm">{d["pick"]}</td><td class="tm"><div>{chip(d["k"], SHORT.get(d["k"], d["k"]))}<span class="hm">{e(SHORT.get(d["k"], d["k"]))}</span></div></td>'
                      f'<td class="tm"><b>' + (f'<a href="{d["url"]}">{e(d["jugador"])}</a>' if d.get('url') else e(d['jugador'])) + f'</b><div style="font-size:var(--fs-12);color:var(--muted)">{e(d.get("pos", ""))} · <a href="{d["onefa_url"]}">{e(d["onefa"])}</a></div></td></tr>' for d in D7)
        b += (f'<h2 id="draft-{SEASON}" style="font-size:var(--fs-28);margin-top:22px">Draft {SEASON}: los que llegan de la ONEFA</h2>'
              f'<p class="gm-meta">{len(D7)} jugadores de equipos de la Liga Mayor fueron elegidos en el <a href="/lfa/draft/">Draft LFA {SEASON}</a>. Llegan a los rosters de la temporada {SEASON}.</p>'
              f'<div class="tbl-box"><table class="lt"><thead><tr><th>#</th><th class="tm">Equipo ONEFA</th><th>Elegidos</th></tr></thead><tbody>{rk7}</tbody></table></div>'
              f'<div class="tbl-box" style="margin-top:12px"><table class="lt"><thead><tr><th class="hm">Pick</th><th class="tm">Equipo</th><th class="tm">Jugador · posición · equipo ONEFA</th></tr></thead><tbody>{dr7}</tbody></table></div>')
    dr = ''.join(f'<tr><td class="hm">{p_}</td><td class="tm"><div>{chip(k3, SHORT[k3])}<span class="hm">{e(SHORT[k3])}</span></div></td><td class="tm"><b>{e(n_)}</b><div style="font-size:var(--fs-12);color:var(--muted)">{pos} · <a href="/equipos/{s_}/">{e(sc)}</a></div></td></tr>' for p_, k3, n_, pos, sc, s_ in DRAFT)
    b += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Primera ronda del Draft 2026</h2><p class="gm-meta">Todos salieron de equipos de los 14 Grandes. El Draft {SEASON} completo está en <a href="/lfa/draft/">Draft {SEASON}</a>.</p>'
          f'<div class="tbl-box"><table class="lt"><thead><tr><th class="hm">#</th><th class="tm">Equipo</th><th class="tm">Jugador · posición · equipo ONEFA</th></tr></thead><tbody>{dr}</tbody></table></div>')
    b += '<p class="note">Rosters oficiales de la LFA (stats.lfa.mx). Solo cuentan los jugadores cuya universidad tiene hoy equipo en la Liga Mayor. Sitio no oficial; no está afiliado a la LFA.</p>'
    out.append(G.write('/lfa/de-la-onefa/', page('Jugadores de la ONEFA en la LFA', f'De qué equipo de la Liga Mayor de la ONEFA viene cada jugador de la LFA: {n_on} jugadores de {len(alum)} equipos, y los elegidos de la ONEFA en el Draft {SEASON}.', '/lfa/de-la-onefa/', b, [ld_b])))
    import temporadas as TPS   # temporada anterior e historia de cada equipo (con las secciones de la ficha ya escrita)
    tps = TPS.lfa(G, G.SITE, sys.modules[__name__])
    tps += TPS.lfa_records(G, G.SITE, sys.modules[__name__])
    print('LFA: páginas de temporada e historia', len(tps))
    import historicos as HIS, mexfba as MX_   # jugadores que solo conocemos por MexFBA (2021+): perfil histórico
    J_ = sys.modules.get('jugadores') or __import__('jugadores')
    reserved = {v['url'] for f_ in (IDS_ONEFA, IDS_LFA) if os.path.exists(f_)
                for v in json.load(open(f_, encoding='utf-8')).values() if v.get('url')}
    reserved |= {p['url'] for P_ in R.values() for p in P_ if p.get('url')} | {x['url'] for x in list(MOVS) + list(DPICKS) if x.get('url')}
    his, HP = HIS.build(G, J_, MX_, _mx_lfa(), set(MX_.LINK) | LFA_USED, reserved, G.YEAR, absorbed=LFA_PID_URL, posible=POSIBLE)
    print('Perfiles históricos (MexFBA 2021+):', len(HP))
    # sugerencias «¿es el mismo?»: el perfil de la LFA enlaza al histórico, y el histórico al de la LFA
    hurl = {pid: (g['url'], g) for g in HP for pid in g['pids']}
    for pid, (lurl, _, _) in POSIBLE.items():
        fp = os.path.join(G.SITE, lurl.strip('/'), 'index.html')
        if not lurl or not os.path.exists(fp):
            continue
        h_ = open(fp, encoding='utf-8').read()
        if pid in hurl:
            u_, g_ = hurl[pid]
            ys = sorted(g_['yrs'])
            T_ = HIS._team(J_, g_['last'][1], g_['last'][2])
            a_ = (f'<a href="{u_}">{e(g_["name"])}</a> <span style="color:var(--muted);font-size:var(--fs-14)">· {e(T_["n"])} {ys[0] if len(ys) == 1 else f"{ys[0]}-{ys[-1]}"}'
                  ' · hay un jugador con el mismo nombre en la ONEFA; no sabemos si es él</span>')
            h_ = h_.replace(f'<!--POS:{pid}-->', a_)
        else:
            h_ = re.sub(r'<tr><td>¿Antes\?</td><td[^>]*><!--POS:' + pid + r'--></td>.*?</tr>', '', h_)
        open(fp, 'w', encoding='utf-8').write(h_)
    where_ = {pid: g['url'] for g in HP for pid in g['pids']}
    where_.update(LFA_PID_URL)
    print('Nombres de MexFBA enlazados a perfiles históricos o de la LFA, en', HIS.link_pass(G, where_), 'páginas')
    import extras as EX_
    RD = HIS.redirects(G, EX_, getattr(HIS.build, 'moved', {}), reserved | {g['url'] for g in HP} | {u for u, _ in tps})
    print('Redirecciones (históricos unificados y direcciones viejas):', len(RD))
    if os.environ.get('LMU_DUP'):
        json.dump({'own': LFA_OWN, 'his': [{'name': g['name'], 'url': g['url'], 'teams': sorted(g['teams']), 'yrs': sorted(g['yrs'])} for g in HP]}, open(os.environ['LMU_DUP'], 'w', encoding='utf-8'), ensure_ascii=False)
    sp = os.path.join(G.SITE, 'sitemap.xml')
    sm = open(sp, encoding='utf-8').read()
    sm = re.sub(r'<url><loc>' + re.escape(G.URL) + r'/lfa/[^<]*</loc>.*?</url>\n?', '', sm, flags=re.S)
    urls = (['/lfa/seguidores/'] if os.path.exists(os.path.join(G.SITE, 'lfa', 'seguidores', 'index.html')) else []) + ['/lfa/', '/lfa/tabla/', '/lfa/juegos/', '/lfa/playoffs/', '/lfa/estadisticas/equipos/', '/lfa/lideres/', '/lfa/estadisticas/jugadores/', '/lfa/equipos/', '/lfa/draft/', '/lfa/movimientos/', '/lfa/de-la-onefa/', '/lfa/historia/', '/lfa/mas/', '/lfa/estadisticas/', f'/lfa/juegos/{PREV["season"]}/'] + [team_path(t['clave']) for t in teams if t['clave'] in TSLUG] + sorted({f'/lfa/juegos/{PREV["season"]}/{wslug(g[0])}/' for g in lfa_2026.RES}) + [lfa_game_path(g) for g in lfa_2026.RES]
    prof = sorted({p['url'] for P_ in R.values() for p in P_ if p.get('url') and not p.get('onefa')})
    sm = re.sub(r'<url><loc>' + re.escape(G.URL) + r'(' + '|'.join(re.escape(u) for u in prof) + r')</loc>.*?</url>\n?', '', sm, flags=re.S) if prof else sm
    prof2 = sorted({x['url'] for x in list(MOVS) + list(DPICKS) if x.get('propio') and x.get('url')} - set(prof))
    if prof2:
        sm = re.sub(r'<url><loc>' + re.escape(G.URL) + r'(' + '|'.join(re.escape(u) for u in prof2) + r')</loc>.*?</url>\n?', '', sm, flags=re.S)
    hu = [u for u, _ in his]
    sm = re.sub(r'<url><loc>' + re.escape(G.URL) + r'(' + '|'.join(re.escape(u) for u in RD) + r')</loc>.*?</url>\n?', '', sm, flags=re.S) if RD else sm
    sm = re.sub(r'<url><loc>' + re.escape(G.URL) + r'(' + '|'.join(re.escape(u) for u in hu) + r')</loc>.*?</url>\n?', '', sm, flags=re.S) if hu else sm
    urls += prof + prof2 + [u for u, _ in tps] + hu
    today = datetime.date.today().isoformat()
    sm = sm.replace('</urlset>', ''.join(f'<url><loc>{G.URL}{u}</loc><lastmod>{today}</lastmod></url>\n' for u in urls) + '</urlset>')
    open(sp, 'w', encoding='utf-8').write(sm)
    print('LFA:', len(teams), 'equipos,', len(games), 'juegos,', sum(1 for x in out if x), 'páginas cambiaron')


if __name__ == '__main__':
    local = sys.argv[sys.argv.index('--local') + 1] if '--local' in sys.argv else None
    build(local)
