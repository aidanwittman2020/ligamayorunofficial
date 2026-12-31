"""Cosas que se calculan con los perfiles ya armados (lo llama jugadores.py):

- Líderes de cada equipo sacados de FBA Stats (pase, tierra, recepción, defensa) → portada (INFO) y fichas de equipo.
- Estatus de lesión (pestaña Lesiones de la hoja) → perfil, ficha de equipo y portada.
- Páginas: Equipo ideal 2026, Prospectos 2026, Qué cambia en 2027 y el comparador de jugadores (+ stats.json).
"""
import csv, datetime, io, json, os, re, zlib

import generate as G
import avatar as AV
import avatar_motion as AM

SITE, URL, YEAR = G.SITE, G.URL, G.YEAR
e = G.e if hasattr(G, 'e') else (lambda x: str(x).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;'))

ROLES = [('pase', 'passing', 'YDS'), ('tierra', 'rushing', 'YDS'), ('aire', 'receiving', 'YDS'), ('total', None, None), ('defensa', 'tackles', 'TAC'), ('sacks', 'tackles', 'SACKS')]


def player_resolver(P, liga):
    """Enlace al perfil de un jugador de las tablas de líderes. Nunca solo por equipo + número: en un mismo equipo
    puede haber dos jugadores con el mismo número (Puebla #7: Patricio Hernández y Johan Heredia), así que el nombre decide."""
    tok = lambda x: [t for t in re.findall(r'[a-z]+', G.norm(x)) if len(t) > 1]
    idx = {}
    for p in P:
        if p['liga'] == liga:
            idx.setdefault(p['team'], []).append(p)

    def res(team, n, name):
        cands = idx.get(team, [])
        same = [p for p in cands if str(p['n']) == str(n)] if str(n or '').strip() not in ('', '0') else []
        nt = set(tok(name))
        score = lambda p: len(nt & set(tok(p['name'])))
        if len(same) == 1 and (not nt or score(same[0]) > 0):
            return same[0]['url']
        pool = same or cands
        best = sorted(((score(p), p) for p in pool), key=lambda x: -x[0])
        if best and best[0][0] > 0 and (len(best) == 1 or best[0][0] > best[1][0]):
            return best[0][1]['url']
        return None
    return res


def scrim(p):
    """Yardas totales: tierra + recepción + regresos (tabla 'allpurpose' de FBA; si no está, tierra + recepción)."""
    m = p.get('xs') or {}
    a = m.get('allpurpose')
    r = (m.get('rushing') or {}).get('YDS') or 0
    c = (m.get('receiving') or {}).get('YDS') or 0
    if a and a.get('TOTAL') is not None:
        ret = (a.get('KR') or 0) + (a.get('PR') or 0) + (a.get('INT RET') or 0)
        return a['TOTAL'], a.get('RUSH') or r, a.get('REC') or c, ret
    return r + c, r, c, 0


def nf(x):
    x = float(x or 0)
    return f'{x:.1f}' if x % 1 else f'{int(x):,}'


def n0(x):
    return f'{int(x or 0):,}'


def fnum(x):
    try:
        return float(str(x).replace(',', '')) if str(x).strip() not in ('', 'None') else None
    except ValueError:
        return None


def build_xs(P):
    """Estadísticas en un solo formato: 14 Grandes = tablas completas de FBA (p['mb']); Nacional = categorías de líderes FBA."""
    for p in P:
        if p['liga'] == '14G':
            x = dict(p.get('mb') or {})
            cc = p.get('cc') or {}                        # lo que FBA no trae, de Cover Cero (igual que el comparador)
            at = lambda v, i: fnum(v[i]) if v and i < len(v) else None
            if 'passing' not in x and cc.get('passing'):
                v = cc['passing']; x['passing'] = {'YDS': at(v, 4), 'TD': at(v, 6), 'INT': at(v, 7)}
            ap = x.get('allpurpose') or {}
            # yardas: FBA (yardas totales) es la fuente principal; Cover Cero solo completa si da la misma cifra
            for c_, k_, n_ in (('rushing', 'RUSH', 'ACA'), ('receiving', 'REC', 'REC')):
                if c_ in x:
                    continue
                fy = ap.get(k_)
                v = cc.get(c_)
                if v and (fy is None or at(v, 2) == fy):
                    x[c_] = {n_: at(v, 1), 'YDS': at(v, 2), 'TD': at(v, 4)}
                elif fy:
                    x[c_] = {n_: None, 'YDS': fy, 'TD': None, 'JJ': ap.get('JJ')}
            if 'tackles' not in x and cc.get('defense'):
                v = cc['defense']; x['tackles'] = {'TAC': at(v, 1), 'SACKS': at(v, 4)}
                if 'ints' not in x and at(v, 6): x['ints'] = {'INT': at(v, 6)}
            p['xs'] = {k: v for k, v in x.items() if not isinstance(v, dict) or any(y for y in v.values())}
            continue
        cats = (p.get('seasons', {}).get(str(YEAR)) or {}).get('cats', {})
        x = {}
        g = lambda c, k: fnum(cats[c].get(k)) if c in cats else None
        if 'QB' in cats:
            x['passing'] = {'YDS': g('QB', 'YDS'), 'TD': g('QB', 'TD')}
        if 'RB' in cats:
            x['rushing'] = {'YDS': g('RB', 'YDS'), 'TD': g('RB', 'TD')}
        if 'WR' in cats:
            x['receiving'] = {'YDS': g('WR', 'YDS'), 'REC': g('WR', 'REC'), 'TD': g('WR', 'TD')}
        if 'TK' in cats or 'SK' in cats:
            x['tackles'] = {'TAC': g('TK', 'TACK') or g('SK', 'TACK'), 'SACKS': g('SK', 'SACK') or g('TK', 'SACK')}
        if 'IN' in cats:
            x['ints'] = {'INT': g('IN', 'INT')}
        if 'PT' in cats or 'FG' in cats:
            x['kickers'] = {'PTS': g('PT', 'PTS') or g('FG', 'PTS'), 'FG': g('FG', 'FG') or g('PT', 'FG')}
        p['xs'] = {k: v for k, v in x.items() if any(y is not None for y in v.values())}


def line(p, role):
    m = p['xs']
    if role == 'total':
        t, r, c, ret = scrim(p)
        parts = [f"{n0(r)} por tierra" if r else '', f"{n0(c)} por recepción" if c else '', f"{n0(ret)} en regresos" if ret else '']
        return f"{n0(t)} yds totales (" + ' · '.join(x for x in parts if x) + ')'
    if role == 'sacks':
        v = m['tackles']
        return f"{nf(v.get('SACKS'))} sack" + ("" if v.get('SACKS') == 1 else "s") + (f" · {n0(v.get('TAC'))} tackles" if v.get('TAC') else '')
    if role == 'pase':
        v = m['passing']
        return f"{n0(v.get('YDS'))} yds de pase · {n0(v.get('TD'))} TD"
    tdt = f" · {n0(m['tdt']['TD'])} TD totales" if m.get('tdt') else ''
    if role == 'tierra':
        v = m['rushing']
        return f"{n0(v.get('YDS'))} yds por tierra" + (f" · {n0(v.get('TD'))} TD" if v.get('TD') is not None else tdt)
    if role == 'aire':
        v = m['receiving']
        return (f"{n0(v.get('REC'))} recepciones · " if v.get('REC') else '') + f"{n0(v.get('YDS'))} yds" + (f" · {n0(v.get('TD'))} TD" if v.get('TD') is not None else tdt)
    v = m.get('tackles') or {}
    s = f"{n0(v.get('TAC'))} tackles" if v.get('TAC') else ''
    if v.get('SACKS'):
        s += (' · ' if s else '') + f"{n0(v['SACKS'])} sack" + ("" if v['SACKS'] == 1 else "s")
    if m.get('ints', {}).get('INT'):
        s += (' · ' if s else '') + f"{n0(m['ints']['INT'])} INT"
    return s


def team_leaders(P):
    """Mejor pasador, corredor, receptor y tackleador de cada equipo según FBA Stats (temporada regular)."""
    L = {}
    for k in G.TEAMS:
        ps = [p for p in P if p['liga'] == '14G' and p['team'] == k and p.get('xs')]
        out = []
        for role, cat, col in ROLES:
            val = (lambda p: scrim(p)[0]) if role == 'total' else (lambda p, cat=cat, col=col: (p['xs'].get(cat) or {}).get(col) or 0)
            c = [p for p in ps if val(p) > 0]
            if not c:
                continue
            b = max(c, key=val)
            out.append({'p': b, 'role': role, 'line': line(b, role)})
        L[k] = out
    return L


def load_les(local):
    """Pestaña Lesiones: Equipo, Numero, Jugador, Estatus, Nota."""
    try:
        txt = G.fetch('lesiones', local)
    except Exception as ex:
        print('aviso lesiones:', ex)
        return {}
    out = {}
    R = list(csv.reader(io.StringIO(txt)))
    if not R:
        return out
    H = [G.norm(h) for h in R[0]]
    c = lambda n: H.index(n) if n in H else -1
    for r in R[1:]:
        v = lambda n: (r[c(n)].strip() if 0 <= c(n) < len(r) else '')
        k, num, st = v('equipo').upper(), v('numero').lstrip('#'), v('estatus')
        if v('id') and st:
            out[('ID', v('id'))] = (st, v('nota'), '')
        elif k and num.isdigit() and st:
            out[(k, int(num))] = (st, v('nota'), v('jugador'))
    return out


def apply_les(P, LES):
    for p in P:
        p['les'] = None
        x = LES.get(('ID', p.get('id'))) or LES.get((p['team'], p['n']))
        if x and (not x[2] or G.norm(x[2]).split()[0] == G.norm(p['name']).split()[0]):
            p['les'] = x[:2]


def badge(les):
    if not les:
        return ''
    return f'<span class="inj" title="{e(les[1])}">{e(les[0])}</span>'


# ---------------------------------------------------------------- portada y fichas de equipo
def lx_data(P):
    """Para Líderes: quién tiene solo TD totales y la lista completa de FBA para no dejar fuera a los empatados."""
    ps = [p for p in P if p['liga'] == '14G' and p.get('mb')]
    tdt = [f"{p['team']}|{p['n']}" for p in ps if p['mb'].get('tdt')]
    more = {}
    for cid, cat, col in (('in', 'ints', 'INT'), ('sk', 'tackles', 'SACKS'), ('tk', 'tackles', 'TAC')):
        r = sorted([p for p in ps if (p['mb'].get(cat) or {}).get(col)], key=lambda p: -p['mb'][cat][col])[:12]
        more[cid] = [[p['name'], p['team'], p['n'], int(p['mb'][cat][col])] for p in r]
    return {'tdt': tdt, 'more': more}


def patch_home(L, LES, P=None):
    fp = os.path.join(SITE, 'index.html')
    M = open(fp, encoding='utf-8').read()
    m = re.search(r'const INFO=(\{.*?\});\n', M, re.S)
    I = json.loads(m.group(1))
    for k, lst in L.items():
        if k in I and len(I[k]) > 4 and lst:
            I[k][4] = [[x['p']['name'], x['p']['pos'], x['p']['n'], x['line'], x['role']] for x in lst]
    M2 = M[:m.start(1)] + json.dumps(I, ensure_ascii=False) + M[m.end(1):]
    les = {f'{k}|{n}': [s, nt] for (k, n), (s, nt, _) in LES.items()}
    M2 = re.sub(r'let LES=\{.*?\};', lambda _: 'let LES=' + json.dumps(les, ensure_ascii=False) + ';', M2, count=1)
    if P is not None:
        M2 = re.sub(r'let LX=\{.*?\};\n', lambda _: 'let LX=' + json.dumps(lx_data(P), ensure_ascii=False, separators=(',', ':')) + ';\n', M2, count=1)
    if M2 != M:
        open(fp, 'w', encoding='utf-8').write(M2)
        return 1
    return 0


def patch_game_pages(L):
    """Jugadores clave (líderes FBA + estatus de lesión) en la página de los partidos por jugarse."""
    n = 0
    root = os.path.join(SITE, 'juegos', str(YEAR))
    for d, _, files in os.walk(root):
        if 'index.html' not in files:
            continue
        fp = os.path.join(d, 'index.html')
        h = open(fp, encoding='utf-8').read()
        m = re.search(r'<!--KP:([A-Z]+):([A-Z]+)-->', h)
        if not m:
            continue
        a, hm = m.group(1), m.group(2)
        by = lambda k, r: next((x for x in L.get(k, []) if x['role'] == r), None)
        cell = lambda x: (f'<a href="{x["p"]["url"]}">{e(x["p"]["name"])}</a>{badge(x["p"].get("les"))}<small>#{x["p"]["n"]} · {e(x["line"])}</small>' if x else '<small>—</small>')
        rows = ''.join(f'<div class="kpg-r"><div>{cell(by(a, r))}</div><span>{LBL_KP[r]}</span><div>{cell(by(hm, r))}</div></div>' for r in ('pase', 'tierra', 'aire', 'defensa'))
        les = [x['p'] for k in (a, hm) for x in L.get(k, []) if x['p'].get('les')]
        note = ''.join(f'<p class="sub" style="margin:8px 0 0"><span class="inj">{e(p["les"][0])}</span> {e(p["name"])}: {e(p["les"][1])}</p>' for p in les)
        blk = (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Jugadores clave</h2><div class="card kpg"><div class="kpg-r kpg-h"><b>{e(G.TEAMS[a]["n"])}</b><span></span><b>{e(G.TEAMS[hm]["n"])}</b></div>{rows}{note}</div>'
               '<p class="note">Líderes de cada equipo en temporada regular según FBA Stats.</p>')
        h2 = re.sub(r'<!--KP:[A-Z]+:[A-Z]+-->.*?<!--/KP-->', lambda _: m.group(0) + blk + '<!--/KP-->', h, count=1, flags=re.S)
        if h2 != h:
            open(fp, 'w', encoding='utf-8').write(h2)
            n += 1
    return n


STAR_RX = re.compile(r'(<div class="stars" id="stars" data-k="([A-Z]+)">)(?:<div class="star">.*?</div></div></div>)*', re.S)
LBL = {'pase': 'Líder en pase', 'tierra': 'Líder por tierra', 'aire': 'Líder en recepción', 'total': 'Líder en yardas totales', 'defensa': 'Líder en tackles', 'sacks': 'Líder en sacks'}
LBL_KP = {'pase': 'Pase', 'tierra': 'Tierra', 'aire': 'Recepción', 'defensa': 'Defensa'}


def patch_team_stars(L):
    n = 0
    for k, s in G.SLUG.items():
        fp = os.path.join(SITE, 'equipos', s, 'index.html')
        if not os.path.exists(fp) or not L.get(k):
            continue
        h = open(fp, encoding='utf-8').read()
        cards = ''.join(f'<div class="star"><span class="jn num">#{x["p"]["n"]}</span><div><b><a href="{x["p"]["url"]}" style="color:inherit">{e(x["p"]["name"])}</a>{badge(x["p"].get("les"))}</b>'
                        f'<div class="loc">{LBL[x["role"]]} · {e(x["p"]["pos"])}</div><div class="sl">{e(x["line"])}</div></div></div>' for x in L[k])
        h2 = STAR_RX.sub(lambda m: m.group(1) + cards, h, count=1)
        # ya no se leen de la pestaña Jugadores: se quita el script que los reemplazaba en vivo
        h2 = re.sub(r"<script>\(function\(\)\{const el=document\.getElementById\('stars'\).*?</script>", '', h2, count=1, flags=re.S)
        h2 = re.sub(r'<p class="sub" style="margin:-2px 0 8px">Los líderes del equipo[^<]*</p>',
                    '<p class="sub" style="margin:-2px 0 8px">Los mejores del equipo en la temporada regular 2026: pase, tierra, recepción, yardas totales, tackles y sacks. Estadísticas de FBA Stats (Uriel González) y Cover Cero.</p>', h2, count=1)
        h2 = h2.replace('>Jugadores a seguir</h2>', '>Líderes de la temporada</h2>', 1)
        if h2 != h:
            open(fp, 'w', encoding='utf-8').write(h2)
            n += 1
    return n


# ---------------------------------------------------------------- páginas nuevas
def avatar(p, J, size=84):
    BIG = {'OL', 'DL', 'OT', 'OG', 'C', 'DT', 'DE', 'NT', 'G', 'T'}
    SKILL = {'QB', 'WR', 'CB', 'S', 'DB', 'FS', 'SS', 'K', 'P', 'LS', 'KR'}
    build = 'big' if p['pos'] in BIG else 'skill' if p['pos'] in SKILL else 'mid'
    POSES = {'QB': ('ball_up', 'ball_r', 'two_hands'), 'WR': ('ball_up', 'ball_r', 'ball_l', 'tuck'), 'TE': ('tuck', 'ball_r', 'ball_up'), 'RB': ('tuck', 'ball_r', 'ball_l', 'two_hands')}
    ops = POSES.get(p['pos'])
    pose = ops[zlib.crc32(p['name'].encode('utf-8')) % len(ops)] if ops else None
    return AV.svg(p['n'], AV.uniform(p['liga'], p['team']), size, seed=p['name'], pose=pose, build=build,
                  skin=J.skin_of(p), title=f'Muñequito de {e(p["name"])}', pos=p['pos'] or '')


def val(p, cat, col):
    return (p.get('xs', {}).get(cat) or {}).get(col) or 0


def pick(P, pos, n, key, used):
    c = [p for p in P if p['pos'] in pos and p.get('xs') and key(p)[0] > 0 and id(p) not in used]
    c.sort(key=key, reverse=True)
    r = c[:n]
    used.update(id(p) for p in r)
    return r


CONF = {'14G': ('14 Grandes', 'los 14 Grandes', ''), 'NAC': ('Conferencia Nacional', 'la Conferencia Nacional', 'nacional/')}


def conf_switch(base, liga):
    on = lambda l: ' class="on"' if l == liga else ''
    return (f'<div class="cswitch" role="tablist"><a href="{base}"{on("14G")}>14 Grandes</a><a href="{base}nacional/"{on("NAC")}>Nacional</a></div>')


def ideal_page(P, J, liga='14G'):
    used = set()
    P = [p for p in P if p['liga'] == liga]
    OFF = [('QB', pick(P, {'QB'}, 1, lambda p: (val(p, 'passing', 'YDS'), val(p, 'passing', 'TD')), used), lambda p: line(p, 'pase')),
           ('RB', pick(P, {'RB', 'FB', 'HB'}, 2, lambda p: (val(p, 'rushing', 'YDS'), val(p, 'rushing', 'TD')), used), lambda p: line(p, 'tierra')),
           ('WR', pick(P, {'WR'}, 3, lambda p: (val(p, 'receiving', 'YDS'), val(p, 'receiving', 'TD')), used), lambda p: line(p, 'aire')),
           ('TE', pick(P, {'TE', 'PB', 'HB'}, 1, lambda p: (val(p, 'receiving', 'YDS'), val(p, 'receiving', 'TD')), used), lambda p: line(p, 'aire'))]
    dl = lambda p: f"{n0(val(p, 'tackles', 'SACKS'))} sacks" + (f" · {n0(val(p, 'tackles', 'TAC'))} tackles" if val(p, 'tackles', 'TAC') else '')
    db = lambda p: f"{n0(val(p, 'ints', 'INT'))} INT" + (f" · {n0(val(p, 'tackles', 'TAC'))} tackles" if val(p, 'tackles', 'TAC') else '')
    DEF = [('DL', pick(P, {'DL', 'DE', 'DT', 'NT'}, 4, lambda p: (val(p, 'tackles', 'SACKS'), val(p, 'tackles', 'TAC')), used), dl),
           ('LB', pick(P, {'LB'}, 3, lambda p: (val(p, 'tackles', 'TAC'), val(p, 'tackles', 'SACKS')), used), lambda p: line(p, 'defensa')),
           ('DB', pick(P, {'CB', 'S', 'DB', 'FS', 'SS'}, 4, lambda p: (val(p, 'ints', 'INT'), val(p, 'tackles', 'TAC')), used), db)]
    kl = lambda p: ' · '.join(x for x in [val(p, 'kickers', 'PTS') and f"{n0(val(p, 'kickers', 'PTS'))} puntos", val(p, 'kickers', 'PAT') and f"{n0(val(p, 'kickers', 'PAT'))} PAT",
                                           val(p, 'kickers', 'FG') and f"{n0(val(p, 'kickers', 'FG'))} goles de campo"] if x)
    ST = [('K', pick(P, {'K', 'P'}, 1, lambda p: (val(p, 'kickers', 'PTS') or val(p, 'kickers', 'FG'), val(p, 'kickers', 'FG')), used), kl)]

    def grid(title, groups):
        cards = ''
        for pos, ps, fn in groups:
            for p in ps:
                num = f' · #{p["n"]}' if p['n'] is not None else ''
                cards += (f'<a class="xi" href="{p["url"]}"><div class="xa">{avatar(p, J)}</div><div><span class="xp">{pos}</span><b>{e(p["name"])}</b>{badge(p.get("les"))}'
                          f'<small>{e(p["T"]["n"])}{num}</small><em>{e(fn(p))}</em></div></a>')
        return f'<h2 style="font-size:var(--fs-28);margin-top:22px">{title}</h2><div class="xig">{cards}</div>' if cards else ''

    name, of, sub = CONF[liga]
    path = f'/equipo-ideal-{YEAR}/{sub}'
    nav, ld_b = G.crumbs([('Inicio', '/' if liga == '14G' else '/nacional/'), (f'Equipo ideal {YEAR}' + ('' if liga == '14G' else ' · Nacional'), None)])
    body = nav + f'<h1 class="gm-h1">Equipo ideal {YEAR} de {of}</h1>' + conf_switch(f'/equipo-ideal-{YEAR}/', liga)
    body += ('<p class="gm-meta">Selección automática con los números de la temporada regular (FBA Stats). No es un premio oficial de la ONEFA: '
             'se escoge al líder de cada posición.</p>')
    body += grid('Ofensiva', OFF) + grid('Defensiva', DEF) + grid('Equipos especiales', ST)
    extra = ('<li>En la Nacional solo se publican los primeros lugares de cada categoría, así que algunas posiciones pueden quedar vacías. '
             'Los uniformes de los muñequitos de la Nacional son provisionales.</li>') if liga == 'NAC' else ''
    body += ('<div class="card" style="margin-top:14px"><b>¿Cómo se escoge?</b><ul class="pv"><li>QB, RB, WR y TE: más yardas en su categoría (desempate por TD).</li>'
             '<li>Línea defensiva: más sacks (desempate por tackles). Linebackers: más tackles. Secundaria: más intercepciones (desempate por tackles).</li>'
             f'<li>Pateador: más puntos.</li><li>No hay línea ofensiva porque no existen estadísticas públicas de linieros ofensivos.</li>{extra}</ul></div>')
    body += '<p class="note">Estadísticas: Uriel González (FBA Stats), publicadas también por <a href="https://www.modoblitz.com/estadisticas-onefa" rel="noopener">Modo Blitz</a>.' + (' Posiciones: Guía ONEFA 2026 de Lucio Trucíos.' if liga == '14G' else '') + '</p>'
    return path, G.page(f'Equipo ideal {YEAR} de la Liga Mayor ONEFA ({name}) | Liga Mayor Unofficial',
                        f'El equipo ideal de {of} {YEAR} según las estadísticas de la temporada regular: QB, corredores, receptores, línea defensiva, linebackers y secundaria.',
                        path, J.CSS + body, [ld_b])


AGE_MIN, AGE_MAX = 24, 25
DRAFT_YEAR = YEAR + 1
DRAFT = f'Draft LFA {DRAFT_YEAR}'
DRAFT_DONE = datetime.date.today() >= datetime.date(2026, 12, 10)   # el Draft LFA 2027 terminó el 9 de diciembre de 2026
POS_ORD = ['QB', 'RB', 'FB', 'WR', 'TE', 'OL', 'DL', 'DE', 'LB', 'CB', 'DB', 'S', 'SS', 'FS', 'K', 'P']


def load_draft(P):
    """build/data/draft_2027.json: declarados elegibles y top 5 por posición (MEXFBA). Liga los nombres con el roster."""
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', f'draft_{DRAFT_YEAR}.json')
    for p in P:
        p['draft'] = []
    if not os.path.exists(fp):
        return {'elegibles': [], 'rankings': [], 'elegibles_cc': [], 'fuente': ['', '']}
    D = json.load(open(fp, encoding='utf-8'))
    nz = lambda x: G.norm(x).replace('z', 's').split()

    def find(x, strict=False):
        c = [p for p in P if p['liga'] == x.get('liga') and p['team'] == x['equipo'] and (x.get('numero') is None or p['n'] == x['numero'])
             and all(w in nz(p['name']) for w in nz(x['jugador']))]
        if x.get('numero') is not None and not c and not strict:
            c = [p for p in P if p['liga'] == x.get('liga') and p['team'] == x['equipo'] and p['n'] == x['numero']]
        return c[0] if len(c) == 1 else None
    for x in D['elegibles']:
        x['p'] = find(x, x.get('fuente') == 'Cover Cero') or (find(x) if x.get('fuente') != 'Cover Cero' else None)
        if x['p']:
            x['p']['draft'].append(f'Declarado elegible al {DRAFT}' + {'LFA': ' (lo anunció la LFA)', 'e-consulta': ' (e-consulta)', 'sitio': ' '}.get(x.get('fuente'), ''))
            if x.get('nota'):
                x['p']['draft'].append(x['nota'])
    for r in D['rankings']:
        r['lista'] = r['lista'][:r.get('top', 5)]   # Top 5 por posición (o el tamaño que diga «top»)
        for i, x in enumerate(r['lista']):
            x['p'] = find(x)
            if x['p']:
                x['p']['draft'].append(f'Top {len(r["lista"])} clase {YEAR} · {r["titulo"]}: #{i + 1}')
    for i, x in enumerate(D.setdefault('top15_cc', [])):
        x['p'] = find(x)
        if x['p']:
            x['p']['draft'].insert(0, f'Top 15 rumbo al {DRAFT} by Liga Mayor Unofficial: #{i + 1}')
    for x in D.setdefault('elegibles_cc', []):
        x['p'] = find(x, True)
        if x['p'] and not x['p']['draft']:
            x['p']['draft'].append(f'En la lista de elegibles al {DRAFT} (Cover Cero)')
    return D


def tname(x):
    if x.get('p'):
        return x['p']['T']['n']
    if x.get('liga') == '14G' and x['equipo'] in G.TEAMS:
        return G.TEAMS[x['equipo']]['n']
    return G.NFULL.get(x['equipo'], x['equipo'])


def draft_card(x, J, pos='', rank=None):
    p = x.get('p')
    if p:
        st = next((line(p, r) for c, r in (('passing', 'pase'), ('rushing', 'tierra'), ('receiving', 'aire'), ('tackles', 'defensa'), ('ints', 'defensa')) if c in (p.get('xs') or {})), '')
        age = J.phys(p)[0]
        meta = ' · '.join(z for z in [p['pos'] or pos, p['n'] is not None and f'#{p["n"]}', age and f'{age} años'] if z)
        return (f'<a class="xi" href="{p["url"]}"><div class="xa">{avatar(p, J)}</div><div>{f"<span class=xp>{rank}</span>" if rank else ""}<b>{e(p["name"])}</b>{badge(p.get("les"))}'
                f'<small>{e(p["T"]["n"])} · {e(meta)}</small>{f"<em>{e(st)}</em>" if st else ""}</div></a>')
    fake = {'liga': x.get('liga') or 'NAC', 'team': x['equipo'], 'n': None, 'name': x['jugador'], 'pos': pos}
    return (f'<div class="xi"><div class="xa">{avatar(fake, J)}</div><div>{f"<span class=xp>{rank}</span>" if rank else ""}<b>{e(x["jugador"])}</b>'
            f'<small>{e(tname(x))}{" · " + pos if pos else ""}</small><em>Sin perfil en el sitio</em></div></div>')


def pstat(p):
    """La estadística que corresponde a su posición (QB pase, RB tierra, WR/TE recepción, defensa tackles)."""
    xs = p.get('xs') or {}
    pos = (p.get('pos') or '').upper()
    order = {'QB': ['passing', 'rushing'], 'RB': ['rushing', 'receiving'], 'FB': ['rushing', 'receiving'], 'WR': ['receiving', 'rushing'], 'TE': ['receiving'], 'PB': ['receiving']}
    for c in order.get(pos, ['tackles', 'ints']):
        if c in xs:
            return line(p, {'passing': 'pase', 'rushing': 'tierra', 'receiving': 'aire'}.get(c, 'defensa'))
    return ''


DR_CSS = ('<style>.drnav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 6px}.drnav a{padding:6px 12px;border:1px solid var(--line);border-radius:999px;font-size:var(--fs-14);font-weight:700;text-decoration:none;color:var(--ink);background:var(--surface,transparent)}.drnav a b{color:var(--accent)}'
          '.dr15{list-style:none;margin:8px 0 0;padding:0;display:grid;grid-template-columns:1fr 1fr;column-gap:18px;border-top:2px solid var(--ink)}@media (max-width:760px){.dr15{grid-template-columns:1fr}}'
          '.dr15 li{display:grid;grid-template-columns:34px 46px 1fr;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--line)}.dr15 .dn{font-family:var(--display);font-size:var(--fs-28);font-weight:800;text-align:center;color:var(--muted)}.dr15 li:nth-child(-n+3) .dn{color:var(--accent)}'
          '.dr15 .av{width:46px;height:46px;overflow:hidden;border-radius:4px;background:var(--chip)}.dr15 .av svg,.dr15 .av img{width:46px;height:46px}.dr15 b{display:block;font-size:var(--fs-16);line-height:1.2}.dr15 a{color:inherit}.dr15 small{display:block;font-size:var(--fs-12);color:var(--muted)}.dr15 em{font-style:normal;font-size:var(--fs-12);color:var(--ink)}'
          '.dtag{display:inline-block;margin-left:6px;padding:1px 6px;border-radius:3px;font-size:var(--fs-11);font-weight:800;letter-spacing:.04em;text-transform:uppercase;vertical-align:2px;background:var(--accent);color:var(--accent-ink,#fff)}.dtag.o{background:transparent;color:var(--muted);border:1px solid var(--line)}'
          '.dr5g{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;margin-top:8px}.dr5{border:1px solid var(--line);border-radius:6px;background:var(--surface,transparent);padding:10px 12px}.dr5 h3{margin:0 0 6px;font-size:var(--fs-16)}.dr5 ol{margin:0;padding:0;list-style:none}'
          '.dr5 li{display:grid;grid-template-columns:20px 1fr;gap:6px;padding:4px 0;border-top:1px solid var(--line);font-size:var(--fs-14)}.dr5 li>span{font-weight:800;color:var(--muted)}.dr5 li small{display:block;color:var(--muted);font-size:var(--fs-12)}.dr5 a{color:inherit}'
          '.drf{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.drf button{padding:5px 11px;border:1px solid var(--line);border-radius:999px;background:var(--surface,transparent);color:var(--ink);font-weight:700;font-size:var(--fs-14);cursor:pointer}.drf button[aria-pressed=true]{background:var(--ink);color:var(--bg)}'
          'table.drt td.team small{display:block;color:var(--muted)}.dtn{display:flex;align-items:center;gap:10px}.dav{flex:none;width:30px;height:30px;border-radius:4px;overflow:hidden;background:var(--chip)}.dav img,.dav svg{width:100%;height:100%;display:block}.dr5 .dav{width:28px;height:28px}table.drt td.team,table.drt th:first-child{text-align:left}</style>')


def _key(x):
    return ('p', id(x['p'])) if x.get('p') else ('n', x.get('equipo'), G.norm(x['jugador']))


def draft_html(D, J):
    """Página de prospectos ordenada: Top 15, Top 5 por posición, declarados y lista completa (una sola tabla filtrable)."""
    t15 = D.get('top15_cc') or []
    el = D.get('elegibles') or []
    rk = [r for r in D.get('rankings') or [] if r.get('lista')]
    cc = D.get('elegibles_cc') or []
    # un registro por jugador con todo lo que se sabe de él
    R = {}
    def reg(x, **kw):
        k = _key(x)
        r = R.setdefault(k, {'x': x, 'p': x.get('p'), 'decl': False, 't15': None, 't5': [], 'cc': False})
        for a, v in kw.items():
            if a == 't5': r['t5'].append(v + (len(r_cur[0]['lista']),))
            elif v: r[a] = v
        if x.get('nota'): r['nota'] = x['nota']
        return r
    for i, x in enumerate(t15): reg(x, t15=i + 1)
    for x in el: reg(x, decl=True)
    r_cur = [None]
    for r_ in rk:
        r_cur[0] = r_
        for i, x in enumerate(r_['lista']): reg(x, t5=(r_['titulo'], i + 1))
    for x in cc: reg(x, cc=True)
    def tname_(r):
        return r['p']['T']['n'] if r['p'] else tname(r['x'])
    def pos_(r):
        return (r['p'] or {}).get('pos') or r['x'].get('pos', '')
    def name_(r, link=True):
        p = r['p']
        return f'<a href="{p["url"]}">{e(p["name"])}</a>' if p and link else e(p['name'] if p else r['x']['jugador'])
    def av(r, size=30):
        p = r['p'] or {'liga': r['x'].get('liga') or 'NAC', 'team': r['x']['equipo'], 'n': r['x'].get('numero'), 'name': r['x']['jugador'], 'pos': r['x'].get('pos', '')}
        return f'<span class="dav">{avatar(p, J, size)}</span>'
    def tags(r, skip=()):
        t = ''
        if r['t15'] and 't15' not in skip: t += f'<span class="dtag">Top 15 #{r["t15"]}</span>'
        if r['decl'] and 'decl' not in skip: t += '<span class="dtag o">Declarado</span>'
        if r.get('nota'): t += '<span class="dtag">Aún con elegibilidad</span>'
        return t
    n_decl = sum(1 for r in R.values() if r['decl'])
    out = ('<nav class="drnav" aria-label="Secciones">' + (f'<a href="#top15">Top 15</a>' if t15 else '') + ('<a href="#top5">Top 5 por posición</a>' if rk else '')
           + f'<a href="#declarados">Declarados <b>{n_decl}</b></a><a href="#elegibles">Todos los elegibles <b>{len(R)}</b></a><a href="#veteranos">Veteranos a seguir</a></nav>')
    if t15:
        fc = D.get('fuente_top15') or ['Cover Cero', '']
        rows = ''
        for i, x in enumerate(t15):
            r = R[_key(x)]
            p = r['p']
            meta = ' · '.join(z for z in [tname_(r), pos_(r), p and p['n'] is not None and f'#{p["n"]}', p and J.phys(p)[0] and f'{J.phys(p)[0]} años'] if z)
            st = pstat(p) if p else ''
            rows += (f'<li><span class="dn">{i + 1}</span><span class="av">{avatar(p, J, 46) if p else ""}</span><div><b>{name_(r)}{tags(r, ("t15",))}</b><small>{e(meta)}</small>'
                     + (f'<em>{e(st)}</em>' if st else '') + '</div></li>')
        out += (f'<h2 id="top15" style="font-size:var(--fs-28);margin-top:18px">Top 15 rumbo al {DRAFT} <small style="font-size:var(--fs-16);color:var(--muted);font-weight:600">by Liga Mayor Unofficial</small></h2>'
                f'<ol class="dr15">{rows}</ol>')
    if rk:
        cards = ''
        for r_ in rk:
            li = ''
            for i, x in enumerate(r_['lista']):
                r = R[_key(x)]
                li += f'<li><span>{i + 1}</span><div class="dtn">{av(r, 28)}<div>{name_(r)}{tags(r)}<small>{e(tname_(r))}</small></div></div></li>'
            cards += f'<div class="dr5"><h3>{e(r_["titulo"])}{" · Top " + str(len(r_["lista"])) if len(r_["lista"]) != 5 else ""}</h3><ol>{li}</ol></div>'
        out += (f'<h2 id="top5" style="font-size:var(--fs-28);margin-top:24px">Top 5 clase {YEAR} por posición</h2>'
                f'<div class="dr5g">{cards}</div>')
    def sortk(r):
        ps = pos_(r)
        return (POS_ORD.index(ps) if ps in POS_ORD else 99, not r['p'], r['x'].get('liga') != '14G', G.norm(r['p']['name'] if r['p'] else r['x']['jugador']))
    def trow(r, status=True):
        p = r['p']
        age, h, w = J.phys(p) if p else (None, None, None)
        st = ''
        if status:
            st = '<td>' + ('Declarado' if r['decl'] else 'En la lista') + '</td>'
        t5 = ''.join(f'<span class="dtag o">Top {tn} {e(t)} #{n}</span>' for t, n, tn in r['t5'])
        num = p['n'] if p else r['x'].get('numero')
        return (f'<tr data-pos="{e(G.pos_cat(pos_(r)))}"><td class="team"><div class="dtn">{av(r)}<div>{name_(r)}{tags(r, ("decl",))}{t5}<small>{e(tname_(r))}{" · #" + str(num) if num is not None else ""}'
                f'{"" if p else " · sin perfil en el sitio"}</small></div></div></td><td><span class="abbr">{e(pos_(r))}</span></td><td class="num">{age or "—"}</td><td class="num">{h or "—"}</td><td class="num">{w or "—"}</td>{st}</tr>')
    decl = sorted([r for r in R.values() if r['decl']], key=sortk)
    out += (f'<h2 id="declarados" style="font-size:var(--fs-28);margin-top:24px">Declarados elegibles ({len(decl)})</h2>'
            f'<p class="gm-meta">Jugadores que ya anunciaron oficialmente que entran al {DRAFT}, ordenados por posición.</p>'
            '<div class="tbl-box"><table class="roster drt"><thead><tr><th>Jugador</th><th>Pos.</th><th>Edad</th><th>Est.</th><th>Peso</th></tr></thead><tbody>'
            + ''.join(trow(r, False) for r in decl) + '</tbody></table></div>')
    allr = sorted(R.values(), key=sortk)
    cats_ = {G.pos_cat(pos_(r)) for r in allr} - {''}
    poss = [ps for ps in POS_ORD if ps in cats_] + sorted(cats_ - set(POS_ORD))
    out += (f'<h2 id="elegibles" style="font-size:var(--fs-28);margin-top:24px">Todos los elegibles ({len(allr)})</h2>'
            f'<p class="gm-meta">Declarados más los jugadores de la Liga Mayor en la lista de elegibles. Filtra por posición.</p>'
            '<div class="drf" id="drf"><button type="button" data-p="" aria-pressed="true">Todos</button>' + ''.join(f'<button type="button" data-p="{e(ps)}" aria-pressed="false">{e(ps)}</button>' for ps in poss) + '</div>'
            '<div class="tbl-box"><table class="roster drt" id="drt"><thead><tr><th>Jugador</th><th>Pos.</th><th>Edad</th><th>Est.</th><th>Peso</th><th>Estatus</th></tr></thead><tbody>'
            + ''.join(trow(r) for r in allr) + '</tbody></table></div>'
            '<script>(function(){const f=document.getElementById("drf");f.addEventListener("click",ev=>{const b=ev.target.closest("button");if(!b)return;f.querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed",x===b));'
            'document.querySelectorAll("#drt tbody tr").forEach(tr=>tr.hidden=!!b.dataset.p&&tr.dataset.pos!==b.dataset.p)})})();</script>')
    fc = D.get('fuente_cc') or ['', '']
    out += (f'<p class="note">Top 15: Liga Mayor Unofficial. Lista de elegibles: <a href="{e(fc[1])}" rel="noopener">Cover Cero</a>. Declarados: {e(D["fuente"][0])} y Cover Cero. '
            f'Top 5 por posición: {e(D["fuente"][0])}, con ajustes de Liga Mayor Unofficial. Edad, estatura (m) y peso (kg): rosters de los equipos. Números: FBA Stats.</p>')
    return DR_CSS + out


def prospects_page(P, J, D=None):
    """Una sola página de prospectos (14 Grandes y Nacional juntos)."""
    CATS = [('passing', 'YDS', 'pase', 10), ('rushing', 'YDS', 'tierra', 15), ('receiving', 'YDS', 'aire', 15), ('tackles', 'TAC', 'defensa', 20),
            ('tackles', 'SACKS', 'defensa', 10), ('ints', 'INT', 'defensa', 10)]
    LBL = {('passing', 'YDS'): 'en yardas de pase', ('rushing', 'YDS'): 'en yardas por tierra', ('receiving', 'YDS'): 'en yardas por recepción',
           ('tackles', 'TAC'): 'en tackles', ('tackles', 'SACKS'): 'en sacks', ('ints', 'INT'): 'en intercepciones'}
    rows = []
    for liga, of in (('14G', 'de los 14 Grandes'), ('NAC', 'de la Nacional')):
        top = {}
        ps = [p for p in P if p['liga'] == liga and p.get('xs')]
        for cat, col, role, n in CATS:
            r = sorted([p for p in ps if val(p, cat, col) > 0], key=lambda p: val(p, cat, col), reverse=True)[:n]
            for i, p in enumerate(r):
                top.setdefault(id(p), (p, role, i + 1, cat, col))
        for p, role, rk, cat, col in top.values():
            age, h, w = J.phys(p)
            if not age or not AGE_MIN <= int(age) <= AGE_MAX or p.get('draft'):
                continue   # los que ya salen como elegibles o en el top 5 no se repiten aquí
            ln = line(p, role) if role != 'defensa' or col == 'TAC' else (f"{n0(val(p, cat, col))} " + ('sacks' if col == 'SACKS' else 'INT'))
            rows.append((rk, p, age, h, w, f'{rk}.º {of} {LBL[(cat, col)]}', ln))
    rows.sort(key=lambda x: (x[0], -int(x[2])))
    tr = ''.join(f'<tr><td class="team"><a href="{p["url"]}">{e(p["name"])}</a>{badge(p.get("les"))}<small style="display:block;color:var(--muted)">{e(p["T"]["n"])}{" · #" + str(p["n"]) if p["n"] is not None else ""}</small></td>'
                 f'<td><span class="abbr">{e(p["pos"])}</span></td><td class="num">{age}</td><td class="num">{h or ""}</td><td class="num">{w or ""}</td>'
                 f'<td>{e(rk_)}<small style="display:block;color:var(--muted)">{e(ln)}</small></td></tr>' for _, p, age, h, w, rk_, ln in rows)
    path = f'/prospectos-{YEAR}/'
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Draft LFA 2027' if DRAFT_DONE else 'Prospectos', None)])
    import draft_res as DR
    res = DR.onefa_total() if DRAFT_DONE else []
    if res:
        body = nav + f'<h1 class="gm-h1">Resultados del {DRAFT} para la ONEFA</h1>'
        by = {}
        for x in res:
            by.setdefault((x['onefa'], x.get('onefa_url') or ''), []).append(x)
        top = sorted(by.items(), key=lambda kv: -len(kv[1]))
        body += (f'<p class="gm-meta">El {DRAFT} se realizó del 7 al 9 de diciembre de 2026: la LFA eligió a <b>{len(res)} jugadores de la ONEFA</b> de {len(by)} equipos. '
                 f'{e(top[0][0][0])} fue el que más aportó ({len(top[0][1])}). <a href="/lfa/draft/">Todas las selecciones del Draft →</a></p>')
        trs = ''.join(f'<tr><td class="team" style="text-align:left"><b>{(chr(60) + "a href=" + chr(34) + u + chr(34) + chr(62) + e(n) + "</a>") if u else e(n)}</b></td><td class="num">{len(L)}</td><td class="team" style="text-align:left" style="white-space:normal">'
                      + ', '.join((f'<a href="{x["url"]}">{e(DR.short(x))}</a>' if x.get('url') else e(DR.short(x))) + f' <small style="color:var(--muted)">#{x["pick"]} · {e(x["lfa"])}</small>' for x in L) + '</td></tr>'
                      for (n, u), L in top)
        body += ('<h2 style="font-size:var(--fs-28);margin-top:18px">Por equipo de la ONEFA</h2><div class="tbl-box"><table class="qs"><thead><tr><th style="text-align:left">Equipo de la ONEFA</th><th>Elegidos</th><th style="text-align:left">Jugadores · pick · equipo de la LFA</th></tr></thead>'
                 f'<tbody>{trs}</tbody></table></div>')
        # qué pasó con cada prospecto de la lista de antes del Draft
        pr = [p for p in P if p.get('draft')]
        def res_of(p):
            dp = J.draft_pick(p)
            return (0, dp['pick'], f'Elegido en el #{dp["pick"]} por <a href="{dp["url"]}">{e(dp["team_n"])}</a>') if dp else (1, 999, 'No fue elegido')
        pr = sorted(pr, key=lambda p: res_of(p)[:2] + (p['name'],))
        trs = ''.join(f'<tr><td class="team" style="text-align:left"><a href="{p["url"]}">{e(p["name"])}</a><small style="display:block;color:var(--muted)">{e(p["T"]["n"])} · {e(p.get("pos") or "")}</small></td><td class="team" style="text-align:left" style="white-space:normal">{res_of(p)[2]}</td></tr>' for p in pr)
        body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Los prospectos de la lista: qué pasó</h2><p class="gm-meta">{sum(1 for p in pr if J.draft_pick(p))} de los {len(pr)} jugadores de nuestra lista de prospectos fueron elegidos.</p>'
                 f'<div class="tbl-box"><table class="qs"><thead><tr><th style="text-align:left">Jugador</th><th style="text-align:left">Resultado</th></tr></thead><tbody>{trs}</tbody></table></div>')
        body += f'<details class="fold" style="margin-top:22px"><summary><h2 style="font-size:var(--fs-20);margin:0">Archivo: prospectos rumbo al {DRAFT}</h2></summary><p class="gm-meta">La lista como estaba antes del Draft.</p>'
        body += draft_html(D or {'elegibles': [], 'rankings': []}, J) + '</details>'
    else:
        body = nav + f'<h1 class="gm-h1">Prospectos rumbo al {DRAFT}</h1>'
        body += '<p class="gm-meta">Los mejores prospectos de la Liga Mayor, de los 14 Grandes y de la Conferencia Nacional. La lista crece conforme más jugadores se declaren elegibles.</p>'
        body += draft_html(D or {'elegibles': [], 'rankings': []}, J)
    if tr:
        body += f'<details class="fold" id="veteranos" style="margin-top:22px"><summary><h2 style="font-size:var(--fs-20);margin:0">Otros veteranos a seguir ({AGE_MIN} y {AGE_MAX} años)</h2></summary>'
        body += ('<div class="card" style="margin:8px 0 12px"><b>Ojo:</b> esta parte no es una lista oficial: son jugadores de '
                 f'{AGE_MIN} y {AGE_MAX} años entre los líderes de FBA Stats. A esa edad la mayoría ya agotó su elegibilidad o terminó la maestría. '
                 'La edad sale de los rosters publicados por los equipos.</div>')
        body += '<div class="tbl-box"><table class="roster"><thead><tr><th>Jugador</th><th>Pos.</th><th>Edad</th><th>Est.</th><th>Peso</th><th>Por qué</th></tr></thead><tbody>' + tr + '</tbody></table></div></details>'
    body += '<p class="note">Estadísticas: Uriel González (FBA Stats). Edad, estatura (m) y peso (kg): rosters publicados por los equipos.</p>'
    if res:
        import ogcards as O   # plantilla SECCIÓN: el primer jugador de la ONEFA elegido y cuántos fueron
        f1 = min(res, key=lambda x: x['pick'])
        og = O.section(path + 'og.png', '14', f'La ONEFA en el {DRAFT}', f'{len(by)} equipos de la Liga Mayor con jugadores elegidos',
                       feature=((O.avatar_of(f1['url']) if f1.get('url') else None) or '/img/marca/lfa/icono-256.png', f'Primero de la ONEFA · pick #{f1["pick"]}',
                                f1.get('jugador', ''), f'{f1.get("onefa", "")}, elegido por {f1.get("lfa", "")}', str(len(res)), 'jugadores elegidos'))
        return path, G.page(f'Resultados del {DRAFT} para la ONEFA: quién fue elegido | Liga Mayor Unofficial',
                            f'{len(res)} jugadores de la ONEFA elegidos en el {DRAFT}: por equipo de la Liga Mayor, con el pick y el equipo de la LFA de cada uno, y qué pasó con cada prospecto.', path, J.CSS + body, [ld_b], og_img=og)
    return path, G.page(f'Prospectos al {DRAFT}: elegibles de la Liga Mayor ONEFA | Liga Mayor Unofficial',
                        f'Prospectos de la Liga Mayor ONEFA rumbo al {DRAFT}: declarados elegibles, top 5 por posición, lista completa de elegibles y veteranos líderes en estadísticas.', path, J.CSS + body, [ld_b])


REDIRECT = '<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{u}"><meta http-equiv="refresh" content="0;url={u}"><a href="{u}">{u}</a>'


def y2027_page(J):
    path = '/2027/'
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Qué cambia en 2027', None)])
    body = nav + '<h1 class="gm-h1">Qué cambia en la Liga Mayor 2027</h1>'
    body += '<p class="gm-meta">Ascenso y descenso entre los 14 Grandes y la Conferencia Nacional al cerrar la temporada 2026.</p>'
    body += ('<div class="card" style="margin:10px 0 0;border-left:4px solid var(--accent)"><b>Temporada 2027 de la Liga Mayor: fecha por anunciar</b> en las dos conferencias. '
             'Como referencia, la temporada 2026 arrancó el sábado 29 de agosto en la Conferencia Nacional y el jueves 3 de septiembre en los 14 Grandes.</div>')
    body += ('<div class="card" style="margin:10px 0 14px"><b>Sin Tazón en diciembre de 2026.</b> Al terminar la Liga Mayor, la ONEFA no organizará el juego de estrellas que se jugaba en diciembre '
             '(en 2025 fue en el Estadio Wilfrido Massieu, Selección Norte contra Selección Centro). No se han dado los motivos; la ONEFA adelantó sorpresas para 2027. '
             '<span style="color:var(--muted)">Fuente: <a href="https://www.instagram.com/abcfoootball/" rel="noopener">ABC Football</a>.</span></div>')
    body += ('<div class="xig2"><div class="card"><span class="xp">Sube</span><h3 style="margin:4px 0">Leones Anáhuac Querétaro</h3>'
             '<p class="sub" style="margin:0">Campeones de la Conferencia Nacional 2026: vencieron 24-21 en tiempo extra a Águilas UACH en la final. '
             'El campeón de la Nacional gana el derecho de jugar en los 14 Grandes la siguiente temporada.</p></div>'
             '<div class="card"><span class="xp dn">Baja</span><h3 style="margin:4px 0">Zorros CETYS</h3>'
             '<p class="sub" style="margin:0">Terminaron últimos de los 14 Grandes con 0-9. El último lugar de la tabla desciende a la Conferencia Nacional.</p></div></div>')
    cards = []
    for k, v in sorted(((k, v) for k, v in G.TEAMS.items() if k != 'CET'), key=lambda kv: G.norm(kv[1]['n'])):
        bl = (G.INFO.get(k) or [''] * 6)[5]
        cards.append((v['n'], f'<a class="t27" href="/equipos/{G.SLUG[k]}/"><img src="/img/{k}.png" alt="" width="40" height="40"><div><b>{e(v["n"])}</b><p>{e(bl)}</p></div></a>'))
    cards.append(('Leones Anáhuac Querétaro', '<a class="t27 new" href="/nacional/equipos/leones-queretaro/"><img src="/img/N_LQR.png" alt="" width="40" height="40"><div><b>Leones Anáhuac Querétaro <span class="xp">Nuevo</span></b>'
                  '<p>Campeones invictos de la Conferencia Nacional 2026: 8-0 en la temporada regular y 24-21 en tiempo extra a Águilas UACH en la final. Debutan en los 14 Grandes en 2027. '
                  + e(G.DR.sentence('/nacional/equipos/leones-queretaro/', pos=True)) + '</p></div></a>'))
    cards.sort(key=lambda c: G.norm(c[0]))
    body += ('<style>.t27g{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}@media (max-width:640px){.t27g{grid-template-columns:1fr}}'
             '.t27{display:flex;gap:12px;align-items:flex-start;background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:4px;padding:12px;text-decoration:none;color:var(--ink)}'
             '.t27 img{image-rendering:pixelated;flex:none}.t27 b{font-family:var(--display);font-size:var(--fs-20);text-transform:uppercase;letter-spacing:.02em}.t27 p{margin:4px 0 0;font-size:var(--fs-14);color:var(--muted);line-height:1.4}'
             '.t27 .xp{font-size:var(--fs-11);vertical-align:middle;margin-left:4px}</style>')
    body += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Los 14 Grandes en 2027</h2><p class="sub" style="margin:-2px 0 6px">Cómo les fue en 2026 y quiénes fueron elegidos en el Draft LFA 2027.</p>'
             '<div class="t27g">' + ''.join(c for _, c in cards) + '</div>')
    try:
        NEQ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'nacional_equipos.json'), encoding='utf-8'))
    except Exception:
        NEQ = {}
    nc = []
    for k, n in G.NFULL.items():
        if k == 'LQR':
            continue
        nc.append((n, f'<a class="t27" href="{G.nteam_path(k)}"><img src="/img/N_{k}.png" alt="" width="40" height="40"><div><b>{e(n)}</b><p>{e(G.DR.clean((NEQ.get(k) or {}).get("txt", ""), G.nteam_path(k)))}</p></div></a>'))
    nc.append(('Zorros CETYS', f'<a class="t27 new" href="/equipos/{G.SLUG["CET"]}/"><img src="/img/CET.png" alt="" width="40" height="40"><div><b>Zorros CETYS <span class="xp dn">Baja</span></b><p>{e((G.INFO.get("CET") or [""] * 6)[5])}</p></div></a>'))
    nc.sort(key=lambda c: G.norm(c[0]))
    body += ('<h2 style="font-size:var(--fs-28);margin-top:22px">La Conferencia Nacional en 2027</h2><p class="sub" style="margin:-2px 0 6px">Cómo les fue en 2026. Leones Anáhuac Querétaro sube y Zorros CETYS llega desde los 14 Grandes.</p>'
             '<div class="t27g">' + ''.join(c for _, c in nc) + '</div>')
    body += ('<p class="sub" style="margin-top:12px">Zorros CETYS había subido para 2025 tras ganar la Conferencia Nacional 2024. '
             'Ver <a href="/nacional/#inicio">la final de la Nacional</a> y <a href="/#tabla">la tabla final de los 14 Grandes</a>.</p>')
    body += ('<p class="note">Fuentes: resultados capturados en este sitio; reglas de ascenso y descenso según '
             '<a href="https://www.clarosports.com/futbol-americano/calendario-completo-onefa-2026/" rel="noopener">Claro Sports</a> y '
             '<a href="https://www.publimetro.com.mx/queretaro/2026/09/01/leones-anahuac-queretaro-apunta-al-campeonato-de-la-conferencia-nacional-de-onefa/" rel="noopener">Publimetro</a>. '
             'Los grupos y el calendario 2027 los anuncia la ONEFA más adelante.</p>')
    return path, G.page('Liga Mayor ONEFA 2027: quién sube y quién baja | Liga Mayor Unofficial',
                        'Leones Anáhuac Querétaro sube a los 14 Grandes y Zorros CETYS baja a la Conferencia Nacional para la temporada 2027 de la Liga Mayor ONEFA.',
                        path, J.CSS + body, [ld_b])


SKEYS = {'passing': ['JJ', 'COMP', 'INT', 'PCT', 'YDS', 'TD', 'INTC'], 'rushing': ['JJ', 'ACA', 'YDS', 'PROM', 'TD'], 'receiving': ['JJ', 'REC', 'YDS', 'PROM', 'TD'],
         'tackles': ['JJ', 'TAC', 'SACKS', 'FR'], 'ints': ['INT', 'YDS'], 'kickers': ['PAT', 'PTS', 'FG'], 'tdt': ['TD'], 'allpurpose': ['KR', 'PR', 'TOTAL']}


def stats_json(P, J):
    out = []
    for p in P:
        age, h, w = J.phys(p)
        mb = {c: [p['xs'][c].get(k) for k in ks] for c, ks in SKEYS.items() if c in (p.get('xs') or {}) and c != 'tdt'}
        # lo que FBA no trae se completa con Cover Cero (mismas columnas)
        cc = p.get('cc') or {}
        pick_ = lambda v, idx: [None if i is None or i >= len(v) else v[i] for i in idx]
        if 'passing' in cc and 'passing' not in mb:
            v = pick_(cc['passing'], [0, 1, 2, 3, 4, 6, 7])
            v[3] = v[3] / 100 if v[3] is not None else None
            mb['passing'] = v
        for c in ('rushing', 'receiving'):
            if c in cc and c not in mb and 'allpurpose' not in (p.get('xs') or {}):   # con yardas totales de FBA, Cover Cero ya se revisó en build_xs
                mb[c] = pick_(cc[c], [0, 1, 2, 3, 4])
        if 'defense' in cc:
            if 'tackles' not in mb:
                mb['tackles'] = pick_(cc['defense'], [0, 1, 4, None])
            if 'ints' not in mb and cc['defense'][6]:
                mb['ints'] = [cc['defense'][6], None]
        # lo que ni FBA ni Cover Cero traen (casi toda la Nacional): MexFBA 2026, mismas columnas que Cover Cero
        mx = p.get('mx26') or {}
        if 'passing' in mx and 'passing' not in mb:
            v = pick_(mx['passing'], [0, 1, 2, 3, 4, 6, 7])
            v[3] = v[3] / 100 if v[3] is not None else None
            mb['passing'] = v
        for c in ('rushing', 'receiving'):
            if c in mx and c not in mb and 'allpurpose' not in (p.get('xs') or {}):
                mb[c] = pick_(mx[c], [0, 1, 2, 3, 4])
        if 'defense' in mx:
            if 'tackles' not in mb:
                mb['tackles'] = pick_(mx['defense'], [0, 1, 4, None])
            if 'ints' not in mb and mx['defense'][6]:
                mb['ints'] = [mx['defense'][6], None]
        xk = (p.get('xs') or {}).get('kickers')
        if 'kickers' in mb and xk and mb['kickers'][2] is None:
            fg = [xk.get(k) for k in ('FG 10-30', 'FG 31-45', 'FG 46+') if xk.get(k) is not None]
            if fg:
                mb['kickers'][2] = sum(fg)
        # TD anotados (tierra + recepción); si FBA solo da el total, se usa ese
        xt = (p.get('xs') or {}).get('tdt')
        tr = (mb.get('rushing') or [None] * 5)[4]
        tc = (mb.get('receiving') or [None] * 5)[4]
        tot = xt['TD'] if xt else ((tr or 0) + (tc or 0) if (tr is not None or tc is not None) else None)
        if tot is not None:
            mb['tdt'] = [tot]
        sk = J.skin_of(p) or AV.SKIN[zlib.crc32(p['name'].encode('utf-8')) % len(AV.SKIN)]
        mv = AM.sprite_file(AV.uniform(p['liga'], p['team']), p['n'], sk, p['pos'], SITE)
        out.append([p['name'], p['team'], p['T']['n'], p['pos'], p['n'] if p['n'] is not None else '', int(age) if age else None, float(h) if h else None, int(w) if w else None, p['url'], mb, p['liga'], mv, p.get('antes') or [], p.get('short') or p['name']])
    AM.field_file(SITE)
    js = json.dumps({'keys': SKEYS, 'p': out}, ensure_ascii=False, separators=(',', ':'))
    fp = os.path.join(SITE, 'jugadores', 'stats.json')
    if not os.path.exists(fp) or open(fp, encoding='utf-8').read() != js:
        open(fp, 'w', encoding='utf-8').write(js)
    return out


def stats_ssr(out):
    """La vista inicial de /estadisticas/jugadores/ (Pase, 14 Grandes, por yardas) escrita en el HTML, igual a la que arma el JavaScript."""
    R = [p for p in out if p[10] == '14G' and p[9].get('passing')]
    g = lambda p, i: p[9]['passing'][i] if i < len(p[9]['passing']) else None
    R.sort(key=lambda p: (-(g(p, 4) if g(p, 4) is not None else -1e9), p[0]))
    fmt = lambda v, d=0: '—' if v is None else (f'{v:,.{d}f}')
    cols = [('G', 'Juegos', lambda p: g(p, 0), 0), ('Comp', 'Pases completos', lambda p: g(p, 1), 0), ('Intent.', 'Intentos', lambda p: g(p, 2), 0),
            ('%', 'Porcentaje de pases completos', lambda p: None if g(p, 3) is None else g(p, 3) * 100, 1), ('Yds', 'Yardas', lambda p: g(p, 4), 0),
            ('Yds/J', 'Yardas por juego', lambda p: g(p, 4) / g(p, 0) if g(p, 4) is not None and g(p, 0) else None, 1), ('TD', 'Touchdowns', lambda p: g(p, 5), 0),
            ('INT', 'Intercepciones lanzadas', lambda p: g(p, 6), 0)]
    keys = ['G', 'Comp', 'Int', '%', 'yds', 'ypj', 'TD', 'INT']
    th = ''.join(f'<th class="num{" on" if k == "yds" else ""}" aria-sort="{"descending" if k == "yds" else "none"}"><button type="button" data-c="{k}" title="{e(t)}">{lab}</button></th>'
                 for k, (lab, t, f, d) in zip(keys, cols))
    vals = [g(p, 4) for p in R]
    tr = ''
    for i, p in enumerate(R):
        v = vals[i]; k = vals.index(v)
        rk = '' if v is None else ('T-' if k + 1 < len(vals) and vals[k + 1] == v else '') + str(k + 1)
        tr += (f'<tr><td class="num rk">{rk}</td><td class="team"><div class="dtn"><img class="stb" src="/img/{e(p[1])}.png" alt="" width="28" height="28" loading="lazy"><div>'
               + (f'<a href="{e(p[8])}" title="{e(p[0])}">' if p[8] else f'<b title="{e(p[0])}" style="font-weight:inherit">') + f'<span class="fn">{e(p[0])}</span><span class="sn">{e(p[13] if len(p) > 13 else p[0])}</span>' + ('</a>' if p[8] else '</b>')
               + f'<small><span class="fn">{e(p[2])}</span><span class="sn">{e(p[1])}</span> · {e(p[3])}{" #" + str(p[4]) if p[4] != "" else ""}</small></div></div></td>'
               + ''.join(f'<td class="num{" on" if kk == "yds" else ""}">{fmt(f(p), d)}</td>' for kk, (lab, t, f, d) in zip(keys, cols)) + '</tr>')
    table = f'<thead><tr><th class="num">#</th><th>Jugador</th>{th}</tr></thead><tbody>{tr}</tbody>'
    note = f'{len(R)} jugadores · ordenados por yardas'
    return table, note


COMPARE_JS = r'''<script>
const nz=s=>String(s).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();const E=x=>String(x??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const ROWS=[['Físico',[['Edad',p=>p[5],0],['Estatura (m)',p=>p[6]==null?null:Number(p[6]).toFixed(2),0],['Peso (kg)',p=>p[7],0]]],
['Pase',[['Yardas','passing',4],['TD','passing',5],['Completos','passing',1],['Intentos','passing',2],['% completos','passing',3,v=>(v*100).toFixed(1)],['Intercepciones','passing',6,null,1]]],
['Tierra',[['Yardas','rushing',2],['Acarreos','rushing',1],['Promedio','rushing',3,v=>v.toFixed(1)],['TD','rushing',4]]],
['Recepción',[['Yardas','receiving',2],['Recepciones','receiving',1],['Promedio','receiving',3,v=>v.toFixed(1)],['TD','receiving',4]]],
['Defensa',[['Tackles','tackles',1],['Sacks','tackles',2],['Balones recuperados','tackles',3],['Intercepciones','ints',0]]],
['Yardas totales',[['Total (tierra + recepción + regresos)','allpurpose',2],['Regreso de patadas','allpurpose',0],['Regreso de despejes','allpurpose',1]]],
['Touchdowns',[['TD anotados (tierra + recepción)','tdt',0]]],
['Pateo',[['Puntos','kickers',1],['PAT','kickers',0],['Goles de campo','kickers',2]]]];
let D=null;const sel=[null,null];
function get(p,r){if(!p)return null;if(typeof r[1]==='function')return r[1](p);const c=p[9][r[1]];return c?c[r[2]]:null}
function draw(){const A=sel[0],B=sel[1],o=document.getElementById('cmp');if(!A&&!B){o.innerHTML='';return}
 let h=`<div class="cfield"><img class="cf" src="/img/campo.png" alt="" width="104" height="62">${A&&A[11]?`<img class="cp a" src="${A[11]}" alt="${E(A[0])}" width="44" height="46">`:''}${B&&B[11]?`<img class="cp b" src="${B[11]}" alt="${E(B[0])}" width="44" height="46">`:''}</div><table class="cmpx"><thead><tr><th>${A?`<a href="${A[8]}">${E(A[0])}</a><small>${E(A[2])} · ${E(A[3])} #${A[4]}</small>`:''}</th><th></th><th>${B?`<a href="${B[8]}">${E(B[0])}</a><small>${E(B[2])} · ${E(B[3])} #${B[4]}</small>`:''}</th></tr></thead><tbody>`;
 for(const[g,rs]of ROWS){const lines=rs.map(r=>{const a=get(A,r),b=get(B,r);if(a==null&&b==null)return'';
  const merged=p=>p&&p[9].tdt&&p[9][r[1]]&&p[9][r[1]][4]==null;if((r[1]==='rushing'||r[1]==='receiving')&&r[2]===4&&(merged(A)||merged(B)))return'';const f=v=>v==null?'—':r[3]?r[3](v):(typeof r[1]==='function'?v:Math.round(v).toLocaleString('es-MX'));
  const lowGood=r[4],win=a!=null&&b!=null&&a!==b&&r[1]!=='function'&&typeof r[1]!=='function'?((a>b)!==!!lowGood?0:1):-1;
  return`<tr><td class="${win===0?'w':''}">${f(a)}</td><th>${r[0]}</th><td class="${win===1?'w':''}">${f(b)}</td></tr>`}).join('');
  if(lines)h+=`<tr class="g"><td colspan="3">${g}</td></tr>`+lines}
 o.innerHTML=h+'</tbody></table><p class="note">Temporada regular · FBA Stats; lo que FBA no publica viene de Cover Cero y, si tampoco está ahí, de MexFBA (ftblscore.com). En verde, el mejor número de los dos. Si FBA no separa los TD por tierra y por recepción, solo aparece el total.</p>';
 try{history.replaceState(null,'','?a='+encodeURIComponent(A?A[8]:'')+'&b='+encodeURIComponent(B?B[8]:''))}catch(e){}}
// búsqueda tolerante a acentos y faltas de ortografía (v/b, s/z/c, ll/y, h muda, una o dos letras de más o de menos)
const ph=s=>nz(s).replace(/ll/g,'y').replace(/h/g,'').replace(/c([ei])/g,'s$1').replace(/z/g,'s').replace(/qu/g,'k').replace(/c/g,'k').replace(/v/g,'b').replace(/(.)\1/g,'$1');
function lev(a,b){if(Math.abs(a.length-b.length)>2)return 9;let p=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){const c=[i];for(let j=1;j<=b.length;j++)c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));p=c}return p[b.length]}
const KEYS=new Map();
function score(p,ws){let k=KEYS.get(p);if(!k){const raw=nz(p[0]+' '+p[2]+' '+p[1]+' '+p[3]+' #'+p[4]+(p[10]==='NAC'?' nacional':' 14 grandes'));k={raw,w:raw.split(/\s+/),f:raw.split(/\s+/).map(ph)};KEYS.set(p,k)}
 let tot=0;for(const w of ws){if(k.raw.includes(w)){tot+=k.w.some(x=>x.startsWith(w))?0:1;continue}
  const f=ph(w),tol=f.length>=7?2:f.length>=4?1:0;let best=9;
  for(const x of k.f){if(x.startsWith(f)){best=Math.min(best,1);continue}if(tol){best=Math.min(best,1+lev(f,x),1+lev(f,x.slice(0,f.length)))}}
  if(best>1+tol)return 1e9;tot+=best}
 return tot*10+(p[10]==='NAC'?1:0)}
function box(i){const q=document.getElementById('q'+i),r=document.getElementById('r'+i);
 q.addEventListener('input',()=>{const t=nz(q.value.trim());if(t.length<2||!D){r.innerHTML='';return}const ws=t.split(/\s+/);
  const m=D.map(p=>[p,score(p,ws)]).filter(x=>x[1]<1e9).sort((a,b)=>a[1]-b[1]).slice(0,8).map(x=>x[0]);
  r.innerHTML=m.map((p,j)=>`<button type="button" data-j="${D.indexOf(p)}"><b>${E(p[0])}</b><small>${E(p[2])}${p[10]==='NAC'?' (Nacional)':''} · ${E(p[3])} #${p[4]}</small></button>`).join('')||'<p class="gm-meta">Sin resultados.</p>'});
 r.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;sel[i]=D[+b.dataset.j];q.value=sel[i][0];r.innerHTML='';draw()})}
fetch('/jugadores/stats.json').then(r=>r.json()).then(j=>{D=j.p;[0,1].forEach(i=>{const q=document.getElementById('q'+i);if(q.value.trim().length>=2&&!new URLSearchParams(location.search).get(i?'b':'a'))q.dispatchEvent(new Event('input'))});const u=new URLSearchParams(location.search);[u.get('a'),u.get('b')].forEach((x,i)=>{const p=x&&D.find(p=>p[8]===x||(p[12]||[]).includes(x));if(p){sel[i]=p;document.getElementById('q'+i).value=p[0]}});draw()});
box(0);box(1);
</script>'''


def surname(n):
    t = n.split()
    return t[-2] if len(t) >= 3 else t[-1]


def suggestions(P, local):
    """Comparaciones de un clic: líderes de los dos equipos del próximo partido importante (o los dos mejores de la liga)."""
    try:
        Gm, _ = G.load(local)
    except Exception:
        Gm = []
    nxt = next((g for w in ('F', 'SF', 'CF') for g in Gm if g['w'] == w and not g['fin']), None)
    L = team_leaders(P)
    pairs = []
    for r, lbl in (('pase', 'QB'), ('tierra', 'Corredores'), ('aire', 'Receptores'), ('defensa', 'Defensa')):
        if nxt:
            a = next((x['p'] for x in L.get(nxt['a'], []) if x['role'] == r), None)
            b = next((x['p'] for x in L.get(nxt['h'], []) if x['role'] == r), None)
        else:
            a = b = None
        if a and b:
            pairs.append((lbl, a, b))
    if not pairs:
        return ''
    ttl = 'Rumbo a la final' if nxt and nxt['w'] == 'F' else 'Para el próximo partido'
    return ('<div class="sugg"><span>' + ttl + ':</span>' + ''.join(
        f'<a href="?a={a["url"]}&amp;b={b["url"]}">{e(surname(a["name"]))} vs {e(surname(b["name"]))} <small>{lbl}</small></a>' for lbl, a, b in pairs) + '</div>')


def compare_page(J, P=None, local=None):
    path = '/jugadores/comparar/'
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Jugadores', '/jugadores/'), ('Comparar', None)])
    body = nav + f'<h1 class="gm-h1">Compara a dos jugadores</h1><p class="gm-meta">Escribe dos nombres de los 14 Grandes o de la Conferencia Nacional y ve sus números {YEAR} lado a lado: temporada regular, sin playoffs. De la Nacional hay números de los líderes de cada categoría (FBA) y, para el resto, de MexFBA (ftblscore.com); no todos los jugadores tienen estadísticas.</p>'
    body += ('<div class="cmpp"><div><input id="q0" class="srch" type="search" placeholder="Jugador 1" aria-label="Jugador 1" autocomplete="off"><div id="r0" class="cres"></div></div>'
             '<div><input id="q1" class="srch" type="search" placeholder="Jugador 2" aria-label="Jugador 2" autocomplete="off"><div id="r1" class="cres"></div></div></div>' + suggestions(P or [], local) + '<div id="cmp"></div>')
    body += '<p class="note">Estadísticas: Uriel González (FBA Stats). Edad, estatura y peso: rosters publicados por los equipos.</p>' + COMPARE_JS
    return path, G.page(f'Compara jugadores de la Liga Mayor ONEFA {YEAR} | Liga Mayor Unofficial',
                        f'Compara lado a lado las estadísticas y el físico de dos jugadores de los 14 Grandes y la Conferencia Nacional {YEAR}.', path, J.CSS + body, [ld_b])


def _pre(fp):
    h = open(os.path.join(SITE, fp), encoding='utf-8').read()
    a, b = h.find('<!--PRE-->'), h.find('<!--/PRE-->')
    return h[a + 10:b] if a >= 0 and b > a else ''


ST_JS = r"""<script>
(function(){
const E=x=>String(x??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const nz=s=>String(s).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const g=(p,c,i)=>{const b=p[9][c];return b&&b[i]!=null?b[i]:null};
const pg=(p,c,i)=>{const v=g(p,c,i),j=g(p,c,0);return v!=null&&j?v/j:null};
// [etiqueta, explicación, valor, decimales, mínimo para promedios]
const CATS={
 pase:{t:'Pase',has:p=>p[9].passing,d:'yds',cols:[['G','Juegos',p=>g(p,'passing',0)],['Comp','Pases completos',p=>g(p,'passing',1)],['Int','Intentos',p=>g(p,'passing',2),0,null,'Intent.'],
  ['%','Porcentaje de pases completos',p=>{const v=g(p,'passing',3);return v==null?null:v*100},1,[p=>g(p,'passing',2),30,'30 intentos']],['yds','Yardas',p=>g(p,'passing',4),0,null,'Yds'],
  ['ypj','Yardas por juego',p=>pg(p,'passing',4),1,null,'Yds/J'],['TD','Touchdowns',p=>g(p,'passing',5)],['INT','Intercepciones lanzadas',p=>g(p,'passing',6)]]},
 tierra:{t:'Tierra',has:p=>p[9].rushing,d:'yds',cols:[['G','Juegos',p=>g(p,'rushing',0)],['Aca','Acarreos',p=>g(p,'rushing',1)],['yds','Yardas',p=>g(p,'rushing',2),0,null,'Yds'],
  ['Prom','Yardas por acarreo',p=>g(p,'rushing',3),1,[p=>g(p,'rushing',1),25,'25 acarreos']],['ypj','Yardas por juego',p=>pg(p,'rushing',2),1,null,'Yds/J'],['TD','Touchdowns por tierra',p=>g(p,'rushing',4)]]},
 recepcion:{t:'Recepción',has:p=>p[9].receiving,d:'yds',cols:[['G','Juegos',p=>g(p,'receiving',0)],['Rec','Recepciones',p=>g(p,'receiving',1)],['yds','Yardas',p=>g(p,'receiving',2),0,null,'Yds'],
  ['Prom','Yardas por recepción',p=>g(p,'receiving',3),1,[p=>g(p,'receiving',1),10,'10 recepciones']],['ypj','Yardas por juego',p=>pg(p,'receiving',2),1,null,'Yds/J'],['TD','Touchdowns por recepción',p=>g(p,'receiving',4)]]},
 defensa:{t:'Defensa',has:p=>p[9].tackles||p[9].ints,d:'Tac',cols:[['G','Juegos',p=>g(p,'tackles',0)],['Tac','Tackles',p=>g(p,'tackles',1)],['tpj','Tackles por juego',p=>pg(p,'tackles',1),1,null,'Tac/J'],
  ['Sacks','Sacks',p=>g(p,'tackles',2),1],['BR','Balones recuperados',p=>g(p,'tackles',3)],['INT','Intercepciones',p=>g(p,'ints',0)],['yint','Yardas de regreso de intercepción',p=>g(p,'ints',1),0,null,'Yds INT']]},
 td:{t:'Anotaciones',has:p=>p[9].tdt&&p[9].tdt[0]>0,d:'TD',cols:[['TD','TD anotados (tierra + recepción)',p=>g(p,'tdt',0)],['tdt','TD por tierra',p=>g(p,'rushing',4),0,null,'TD tierra'],['tdr','TD por recepción',p=>g(p,'receiving',4),0,null,'TD rec.']]},
 total:{t:'Yardas totales',has:p=>p[9].allpurpose,d:'tot',cols:[['tot','Yardas totales (tierra + recepción + regresos)',p=>g(p,'allpurpose',2),0,null,'Total'],['kr','Yardas en regreso de patadas',p=>g(p,'allpurpose',0),0,null,'Reg. patadas'],['pr','Yardas en regreso de despejes',p=>g(p,'allpurpose',1),0,null,'Reg. despejes']]},
 pateo:{t:'Pateo',has:p=>p[9].kickers,d:'Pts',cols:[['Pts','Puntos',p=>g(p,'kickers',1)],['PAT','Puntos extra',p=>g(p,'kickers',0)],['GC','Goles de campo',p=>g(p,'kickers',2)]]}};
const U=new URLSearchParams(location.search);
const S={liga:U.get('liga')==='nac'?'NAC':'14G',cat:CATS[U.get('cat')]?U.get('cat'):'pase',col:U.get('orden')||'',dir:-1,team:U.get('equipo')||'',q:''};
const SHORT=p=>p[13]||p[0];
let D=null;const $=id=>document.getElementById(id);
function chips(el,val){el.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===val))}
function teams(){const m=new Map();D.filter(p=>p[10]===S.liga).forEach(p=>m.set(p[1],p[2]));const t=$('ste');
 t.innerHTML='<option value="">Todos los equipos</option>'+[...m].sort((a,b)=>a[1].localeCompare(b[1],'es')).map(([k,n])=>`<option value="${E(k)}">${E(n)}</option>`).join('');
 if(!m.has(S.team))S.team='';t.value=S.team}
function fmt(v,d){return v==null?'—':Number(v).toLocaleString('es-MX',{minimumFractionDigits:d||0,maximumFractionDigits:d||0})}
function draw(){
 // La Nacional no publica yardas totales y su «pateo» son puntos totales (incluye a quien anota TD)
 const tb=document.querySelector('#stc [data-v="total"]');if(tb)tb.hidden=S.liga==='NAC';if(S.liga==='NAC'&&S.cat==='total')S.cat='pase';
 const pb=document.querySelector('#stc [data-v="pateo"]');if(pb)pb.textContent=S.liga==='NAC'?'Puntos':'Pateo';
 const C=CATS[S.cat];const col=C.cols.find(c=>c[0]===S.col)||C.cols.find(c=>c[0]===C.d);S.col=col[0];
 const q=nz(S.q.trim());let R=D.filter(p=>p[10]===S.liga&&C.has(p)&&(!S.team||p[1]===S.team)&&(!q||nz(p[0]).includes(q)));
 const min=col[4];let out=0;if(min){const n=R.length;R=R.filter(p=>(min[0](p)||0)>=min[1]);out=n-R.length}
 const main=C.cols.find(c=>c[0]===C.d)[2];
 R.sort((a,b)=>{const x=col[2](a),y=col[2](b);if(x==null&&y==null)return (main(b)??-1)-(main(a)??-1)||a[0].localeCompare(b[0],'es');if(x==null)return 1;if(y==null)return -1;return (x-y)*S.dir||(main(b)??-1)-(main(a)??-1)||a[0].localeCompare(b[0],'es')});
 const vals=R.map(p=>col[2](p));
 const th=C.cols.map(c=>`<th class="num${c[0]===col[0]?' on':''}" aria-sort="${c[0]===col[0]?(S.dir<0?'descending':'ascending'):'none'}"><button type="button" data-c="${E(c[0])}" title="${E(c[1])}">${E(c[5]||c[0])}</button></th>`).join('');
 const tr=R.map((p,i)=>{const v=vals[i];let k=vals.indexOf(v);const tie=v!=null&&(vals[k+1]===v);const rk=v==null?'':(tie?'T-':'')+(k+1);
  const sep=v==null&&(i===0||vals[i-1]!=null)?`<tr class="stsep"><td colspan="${C.cols.length+2}">Sin ${E(col[1].toLowerCase())} registrados</td></tr>`:'';
  return sep+`<tr><td class="num rk">${rk}</td><td class="team"><div class="dtn"><img class="stb" src="/img/${p[10]==='NAC'?'N_':''}${E(p[1])}.png" alt="" width="28" height="28" loading="lazy"><div>${p[8]?`<a href="${E(p[8])}" title="${E(p[0])}">`:`<b title="${E(p[0])}" style="font-weight:inherit">`}<span class="fn">${E(p[0])}</span><span class="sn">${E(SHORT(p))}</span>${p[8]?`</a>`:`</b>`}<small><span class="fn">${E(p[2])}</span><span class="sn">${E(p[1])}</span> · ${E(p[3])}${p[4]!==''?' #'+E(p[4]):''}</small></div></div></td>`+
  C.cols.map(c=>`<td class="num${c[0]===col[0]?' on':''}">${fmt(c[2](p),c[3])}</td>`).join('')+'</tr>'}).join('');
 $('stt').innerHTML=`<thead><tr><th class="num">#</th><th>Jugador</th>${th}</tr></thead><tbody>${tr||`<tr><td colspan="${C.cols.length+2}" class="sub">Sin jugadores con ese filtro.</td></tr>`}</tbody>`;
 $('stn').textContent=`${R.length} jugador${R.length===1?'':'es'} · ordenados por ${col[1].toLowerCase()}`+(min?` · mínimo ${min[2]}${out?` (${out} con menos no aparecen)`:''}`:'')+(S.liga==='NAC'?' · de la Nacional: líderes de FBA y, para el resto, MexFBA'+(S.cat==='pateo'?'; «Puntos» son los puntos totales que publica la Nacional (pateo y touchdowns), sin desglose de goles de campo':''):'');
 chips($('stl'),S.liga);chips($('stc'),S.cat);
 const u=new URLSearchParams();if(S.liga==='NAC')u.set('liga','nac');if(S.cat!=='pase')u.set('cat',S.cat);if(S.col!==C.d)u.set('orden',S.col);if(S.team)u.set('equipo',S.team);
 {const nb=document.getElementById('stnac');if(nb)nb.hidden=S.liga!=='NAC';const L=S.liga==='NAC'?'Conferencia Nacional':'14 Grandes';if(!window.__t0)window.__t0=document.title;document.title=S.liga==='NAC'?window.__t0.replace(/14 Grandes/g,L).replace(/^([^|]*?)(\s*\|)/,(m,a,b)=>a.includes(L)?m:a+' · '+L+b):window.__t0;const md=document.querySelector('meta[name=description]');if(md){if(!md.dataset.t0)md.dataset.t0=md.content;md.content=S.liga==='NAC'?'Estadísticas de jugadores de la Conferencia Nacional de la Liga Mayor ONEFA: líderes de FBA y el resto de MexFBA (cobertura parcial).':md.dataset.t0}} history.replaceState(null,'',location.pathname+(u.toString()?'?'+u:''))}
$('stl').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;S.liga=b.dataset.v;S.team='';teams();draw()});
$('stc').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;S.cat=b.dataset.v;S.col='';S.dir=-1;draw()});
$('stt').addEventListener('click',e=>{const b=e.target.closest('th button');if(!b)return;if(S.col===b.dataset.c)S.dir=-S.dir;else{S.col=b.dataset.c;S.dir=-1}draw()});
$('ste').addEventListener('change',e=>{S.team=e.target.value;draw()});
$('stq').addEventListener('input',e=>{S.q=e.target.value;draw()});
fetch('/jugadores/stats.json').then(r=>r.json()).then(j=>{D=j.p;teams();draw()});
})();
</script>"""
ST_CSS = ('<style>.stf{display:grid;grid-template-columns:1fr 240px;gap:8px;margin:4px 0 6px}@media (max-width:640px){.stf{grid-template-columns:1fr}}.stf .srch{margin:0}'
          '.sttab th button{all:unset;cursor:pointer;white-space:nowrap}.sttab th.on button{color:var(--ink)}.sttab th.on button::after{content:" ▼";font-size:var(--fs-11)}.sttab th.on[aria-sort=ascending] button::after{content:" ▲"}'
          '.sttab td,.sttab th{display:table-cell!important;border:0!important;border-bottom:1px solid var(--line)!important;background:transparent;padding:8px 8px;vertical-align:middle}'
          '.sttab .sn{display:none}.sttab tr.stsep td{background:var(--surface);color:var(--muted);font-size:var(--fs-12);font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:10px 8px}'
          '@media (max-width:640px){.sttab td.team{min-width:0!important;max-width:150px;width:150px}.sttab td.team a,.sttab td.team small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:110px}'
          '.sttab .fn{display:none}.sttab .sn{display:inline}.sttab td,.sttab th{padding:7px 6px;white-space:nowrap}.sttab td.team a{font-size:var(--fs-14)}.sttab .stb{width:22px;height:22px}}'
          '.sttab td.on{font-weight:800;color:var(--ink)}.sttab td.rk{color:var(--muted);font-weight:700;width:32px}.sttab .stb{flex:none;image-rendering:pixelated}'
          '.sttab td.team{position:sticky;left:0;background:var(--surface,var(--bg))!important;min-width:180px;z-index:1}.sttab td.team a{color:inherit;font-weight:700}.sttab td.team small{display:block;color:var(--muted);font-size:var(--fs-12)}'
          '.sttab th:nth-child(2){text-align:left}#stn{margin:4px 0 8px}</style>')


def stats_table_page(ssr=None):
    """Estadísticas de jugadores con filtros (liga, categoría, equipo, nombre) y columnas que se ordenan, como las tablas de la NCAA."""
    path = '/estadisticas/jugadores/'
    nav, ld = G.crumbs([('Inicio', '/'), ('Estadísticas', '/estadisticas/'), ('Jugadores', None)])
    cats = [('pase', 'Pase'), ('tierra', 'Tierra'), ('recepcion', 'Recepción'), ('defensa', 'Defensa'), ('td', 'Anotaciones'), ('total', 'Yardas totales'), ('pateo', 'Pateo')]
    body = nav + f'<h1 class="gm-h1">Estadísticas de jugadores {YEAR}</h1><p class="gm-meta">Todos los jugadores de la temporada regular, no solo los líderes. Elige la categoría, filtra por equipo o busca un nombre, y toca cualquier columna para ordenar.</p>'
    body += ('<p class="note" id="stnac" hidden style="margin:0 0 10px">Conferencia Nacional: cobertura parcial. La Nacional solo publica a sus líderes (FBA); el resto viene de MexFBA (ftblscore.com) '
             'y no incluye a todos los jugadores ni todos los partidos.</p>')
    body += ('<div class="drf" id="stl"><button type="button" data-v="14G" aria-pressed="true">14 Grandes</button><button type="button" data-v="NAC" aria-pressed="false">Conferencia Nacional</button></div>'
             '<div class="drf" id="sts"><button type="button" aria-pressed="true" disabled>Temporada regular</button>'
             '<span class="sub" style="align-self:center;font-size:var(--fs-12)">Sin playoffs: FBA Stats publica solo la temporada regular.</span></div>'
             '<div class="drf" id="stc">' + ''.join(f'<button type="button" data-v="{k}" aria-pressed="{str(k == "pase").lower()}">{t}</button>' for k, t in cats) + '</div>'
             '<div class="stf"><input id="stq" class="srch" type="search" placeholder="Buscar jugador" aria-label="Buscar jugador" autocomplete="off">'
             '<select id="ste" class="srch" aria-label="Equipo"><option value="">Todos los equipos</option></select></div>'
             f'<p class="sub" id="stn">{ssr[1] if ssr else "Cargando…"}</p><div class="tbl-box"><table class="roster drt sttab" id="stt">{ssr[0] if ssr else ""}</table></div>')
    body += ('<p class="note">Estadísticas: Uriel González (FBA Stats); lo que FBA no publica viene de Cover Cero y, si tampoco está ahí, de MexFBA (ftblscore.com). Los promedios piden un mínimo de jugadas para que no gane alguien con un solo intento. '
             'Si FBA no separa los TD por tierra y por recepción de un jugador, solo aparece el total en Anotaciones.</p>')
    body += f'<p class="sub"><a href="/lideres/">Líderes →</a> · <a href="/jugadores/comparar/">Comparar jugadores →</a> · <a href="/equipos/estadisticas/">Rankings de equipos →</a></p>'
    return path, G.page(f'Estadísticas de jugadores Liga Mayor ONEFA {YEAR}: pase, tierra, recepción y defensa | Liga Mayor Unofficial',
                        f'Estadísticas individuales de todos los jugadores de la Liga Mayor ONEFA {YEAR}, con filtros por categoría y equipo: pase, tierra, recepción, defensa, anotaciones y pateo.',
                        path, J_CSS_HOLDER + DR_CSS + ST_CSS + body + ST_JS, [ld])


def hub_pages(P, J, local=None):
    """Páginas reales para lo que la gente escribe a mano (/tabla/, /lideres/, /equipos/) y un 404 propio."""
    out = []
    # /tabla/
    pre = _pre('index.html')
    tbl = re.search(r'<div class="tbl-box">.*?</table></div>', pre, re.S)
    npre = _pre('nacional/index.html')
    ntbl = re.findall(r'<h4 class="br-round">[^<]*</h4><div class="tbl-box"[^>]*>.*?</table></div>', npre, re.S)
    TIE = '<p class="sub" style="margin-top:6px">Desempate: entre dos equipos, el duelo directo; con tres o más, o sin duelo directo, menos puntos en contra.</p>'
    sub = re.search(r'<p class="sub">([^<]*)</p>', pre)
    nav, ld = G.crumbs([('Inicio', '/'), ('Tabla', None)])
    body = nav + f'<h1 class="gm-h1">Tabla de posiciones Liga Mayor ONEFA {YEAR}</h1>'
    body += f'<p class="gm-meta">{sub.group(1) if sub else ""}. <a href="/#tabla">Ver la tabla interactiva con racha y playoffs →</a></p>'
    body += '<h2 style="font-size:var(--fs-28);margin-top:14px">14 Grandes</h2>' + (tbl.group(0) if tbl else '') + TIE
    if ntbl:
        body += '<h2 id="nacional" style="font-size:var(--fs-28);margin-top:22px;scroll-margin-top:70px">Conferencia Nacional</h2>' + ''.join(ntbl) + '<p class="sub"><a href="/nacional/tabla/">Tabla y playoffs de la Nacional →</a></p>'
    body += f'<p class="sub" style="margin-top:14px"><a href="/playoffs/">Playoffs →</a> · <a href="/juegos/{YEAR}/">Calendario y resultados →</a> · <a href="/lideres/">Líderes →</a></p>'
    import ogcards as O   # plantilla SECCIÓN: top 4 con escudos
    og_t = O.section('/tabla/og.png', '14', f'Tabla de posiciones {YEAR}', sub.group(1) if sub else '14 Grandes', O.table_rows(tbl.group(0)) if tbl else [])
    out.append(('/tabla/', G.page(f'Tabla de posiciones Liga Mayor ONEFA {YEAR}: 14 Grandes y Conferencia Nacional | Liga Mayor Unofficial',
                                  f'Tabla de posiciones {YEAR} de la Liga Mayor ONEFA: 14 Grandes y Conferencia Nacional, con récord, puntos a favor y en contra.', '/tabla/', J.CSS + body, [ld], og_img=og_t)))
    # /nacional/tabla/: tabla de los grupos y llave de playoffs de la Nacional (antes solo existía como /nacional/#tabla)
    if ntbl:
        nsub = re.search(r'<p class="sub">([^<]*)</p>', npre)
        npo = re.search(r'<h3>Playoffs</h3><ul>.*?</ul>', npre, re.S)
        nav, ld = G.crumbs([('Inicio', '/'), ('Nacional', '/nacional/'), ('Tabla', None)])
        body = nav + f'<h1 class="gm-h1">Tabla de posiciones Conferencia Nacional {YEAR}</h1>'
        body += f'<p class="gm-meta">{nsub.group(1) if nsub else ""}. <a href="/nacional/#tabla">Ver la tabla interactiva →</a></p>' + ''.join(ntbl)
        if npo:
            body += '<h2 style="font-size:var(--fs-28);margin-top:22px">Playoffs</h2>' + npo.group(0).replace('<h3>Playoffs</h3>', '', 1)
        body += f'<p class="sub" style="margin-top:14px"><a href="/nacional/playoffs/">Playoffs →</a> · <a href="/nacional/juegos/{YEAR}/">Calendario y resultados →</a> · <a href="/nacional/lideres/">Líderes →</a></p>'
        _nr = []
        for t_ in ntbl:   # el líder de cada grupo
            r_ = O.table_rows(t_, 1)
            g_ = re.search(r'<h4 class="br-round">([^<]*)</h4>', t_)
            if r_:   # el grupo va como etiqueta a la izquierda (CENTRO, BAJÍO, NORTE), no como lugar
                r_[0][0] = re.sub(r'^Grupo\s+', '', g_.group(1).strip()) if g_ else ''
                _nr.append(r_[0])
        _wl = lambda r: tuple(int(x) for x in re.findall(r'\d+', r[4])[:2]) if re.match(r'\d+-\d+', r[4] or '') else (0, 99)
        _nr.sort(key=lambda r: (-_wl(r)[0], _wl(r)[1]))   # ordenadas por récord
        og_n = O.section('/nacional/tabla/og.png', 'nac', f'Tabla de posiciones {YEAR}', 'Líderes de los grupos Centro, Bajío y Norte, por récord', _nr)
        out.append(('/nacional/tabla/', G.page(f'Tabla de posiciones Conferencia Nacional ONEFA {YEAR}: grupos Centro, Bajío y Norte | Liga Mayor Unofficial',
                                              f'Tabla de posiciones {YEAR} de la Conferencia Nacional de la Liga Mayor ONEFA por grupo (Centro, Bajío y Norte) y la llave de playoffs.',
                                              '/nacional/tabla/', J.CSS + body, [ld], og_img=og_n)))
    # /lideres/
    M = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
    m = re.search(r'let STATS=(\[.*?\]);\n', M, re.S)
    cut = re.search(r"let STATS_CUTOFF='([^']*)'", M)
    st = json.loads(m.group(1)) if m else []
    purl = player_resolver(P, '14G')
    nav, ld = G.crumbs([('Inicio', '/'), ('Líderes', None)])
    body = nav + f'<h1 class="gm-h1">Líderes estadísticos Liga Mayor ONEFA {YEAR}</h1><p class="gm-meta">14 Grandes · {"temporada regular completa" if cut and re.search(r"(\d+)", cut.group(1)) and int(re.search(r"(\d+)", cut.group(1)).group(1)) >= 10 else "temporada regular" + (" · " + e(cut.group(1)) if cut else "")} · FBA Stats.</p>'
    LX = lx_data(P)
    # mismo componente que la pestaña Líderes de la portada (tarjetas con barra que se llena); el CSS se copia de la portada
    css = '<style>' + ''.join(l.strip() for l in M.split('\n') if re.match(r'\s*(\.badge\{|\.loc\{|\.credit-top|\.lead|\.tag2|\.ranks|\.rk|\.rn|\.who|\.sbar|\.vals|@media \(max-width:420px\)\{\.rk)', l)) + '.rk{cursor:default}.rk .who a{color:inherit}</style>'
    body += css + '<div class="credit-top">Estadísticas de Uriel González (FBA Stats), compartidas por @statistics_football_mx.</div>'
    for c in st:
        rr = list(c['rows'][:5])
        if rr:
            last = rr[-1][3]
            for x in LX['more'].get(c['id'], []):
                if x[3] == last and not any(y[1] == x[1] and str(y[2]) == str(x[2]) for y in rr):
                    rr.append(x)
        if not rr:
            continue
        mx = max(r[3] for r in rr) or 1
        star = False
        lis = ''
        for i, r in enumerate(rr):
            n_ = 1 + sum(1 for y in rr if y[3] > r[3])
            rk = ('T-' if sum(1 for y in rr if y[3] == r[3]) > 1 else '') + str(n_)
            T = G.TEAMS.get(r[1], {'n': r[1]})
            who = (lambda u: f'<a href="{u}">{e(r[0])}</a>' if u else e(r[0]))(purl(r[1], r[2], r[0]))
            vals = ''
            for j, col in enumerate(c['cols']):
                ast = col == 'TD' and c['id'] in ('rb', 'wr') and f"{r[1]}|{r[2]}" in LX['tdt']
                star = star or ast
                vals += f'<div class="{"v2" if j else "v1"}"><b class="num">{int(r[3 + j]):,}{"*" if ast else ""}</b><span>{e(col)}</span></div>'
            lis += (f'<li class="rk{" top" if n_ == 1 else ""}"><span class="rn">{rk}</span><img class="badge" src="/img/{r[1]}.png" alt="" width="36" height="36">'
                    f'<div class="who"><b>{who}</b><span class="loc">#{r[2]} · {e(T["n"])}</span><span class="sbar"><i style="width:{round(r[3] / mx * 100)}%"></i></span></div>'
                    f'<div class="vals">{vals}</div></li>')
        body += (f'<section class="lead" id="st-{c["id"]}"><div class="lead-h"><h2 style="font-size:var(--fs-20);margin:0 0 8px">{e(c["t"])}</h2><span class="tag2">{e(c.get("u", ""))}</span></div><ol class="ranks">{lis}</ol>'
                 + ('<p class="sub" style="margin:4px 0 0">* TD totales: FBA no separa los de tierra y los de recepción de este jugador.</p>' if star else '') + '</section>')
    body += '<p class="sub" style="margin-top:16px"><a href="/estadisticas/jugadores/">Todas las estadísticas de jugadores, con filtros →</a> · <a href="/#stats">Líderes completos y por equipo →</a> · <a href="/nacional/#stats">Líderes de la Conferencia Nacional →</a> · <a href="/equipo-ideal-' + str(YEAR) + '/">Equipo ideal →</a></p>'
    import mexfba as MX
    body += MX.past_links('14G', YEAR)
    _lr = []
    _by = {c['id']: c for c in st}
    for cid_, tt_ in (('qb', 'Yardas de pase'), ('rb', 'Yardas por tierra'), ('wr', 'Yardas por recepción')):
        c = _by.get(cid_)
        if c and c['rows']:
            r = c['rows'][0]
            u_ = purl(r[1], r[2], r[0])
            _lr.append(['', (O.avatar_of(u_) if u_ else None) or f'/img/{r[1]}.png', r[0], f'{tt_} · {G.TEAMS.get(r[1], {"n": r[1]})["n"]}', f'{int(r[3]):,}'])
    og_l = O.section('/lideres/og.png', '14', f'Líderes {YEAR}', 'Pase, tierra y recepción · FBA Stats', _lr)
    out.append(('/lideres/', G.page(f'Líderes estadísticos Liga Mayor ONEFA {YEAR}: pase, tierra, recepción y defensa | Liga Mayor Unofficial',
                                    f'Los líderes de la Liga Mayor ONEFA {YEAR} en yardas de pase, por tierra, recepción, tackles, sacks e intercepciones.', '/lideres/', J.CSS + body, [ld], og_img=og_l)))
    # /nacional/lideres/: mismo componente, con la pestaña nlideres de la hoja (la que usa /nacional/#stats)
    try:
        lr, lc = G.rows_of(G.fetch('nlideres', local))
    except Exception:
        lr, lc = [], {}
    if lr:
        lv = lambda r, n: (r[lc[n]] if n in lc and lc[n] < len(r) else '').strip()
        nu = lambda x: int(float(x.replace(',', ''))) if re.match(r'^-?[\d,]+(\.\d+)?$', x or '') else None
        NC = [('QB', 'Pase', 'Yardas de pase', [('yds', 'YDS'), ('td', 'TD')]), ('RB', 'Tierra', 'Yardas por tierra', [('yds', 'YDS'), ('td', 'TD')]),
              ('WR', 'Recepción', 'Yardas por recepción', [('yds', 'YDS'), ('rec', 'REC')]), ('YM', 'Total', 'Yardas totales', [('yds', 'YDS')]),
              ('TK', 'Defensa', 'Tackles', [('tack', 'TAC')]), ('SK', 'Defensa', 'Sacks', [('sack', 'SACKS')]), ('IN', 'Defensa', 'Intercepciones', [('int', 'INT')]),
              ('PT', 'Anotaciones', 'Puntos totales', [('pts', 'PTS')]), ('FG', 'Pateo', 'Goles de campo', [('fg', 'FG')])]
        nurl = player_resolver(P, 'NAC')
        ncut = next((lv(r, 'jugador') for r in lr if lv(r, 'categoria').lower() == 'corte'), '')
        try:   # si ya hay juegos de playoffs en la Nacional, la temporada regular terminó
            nfin = any(r and r[0].strip() in ('CF', 'SF', 'F') for r in G.rows_of(G.fetch('njuegos', local))[0])
        except Exception:
            nfin = False
        nav, ld = G.crumbs([('Inicio', '/'), ('Nacional', '/nacional/'), ('Líderes', None)])
        body = nav + f'<h1 class="gm-h1">Líderes estadísticos Conferencia Nacional {YEAR}</h1><p class="gm-meta">Liga Mayor ONEFA · Conferencia Nacional · temporada {YEAR} · {"temporada regular completa" if nfin else ("corte: " + e(ncut) if ncut else "temporada regular")} · FBA Stats.</p>' + css + '<div class="credit-top">Estadísticas de Uriel González (FBA Stats).</div>'
        for cid, tag, t, cols in NC:
            rr = [r for r in lr if lv(r, 'categoria').upper() == cid and lv(r, 'equipo').upper() in G.NFULL and nu(lv(r, cols[0][0])) is not None]
            rr.sort(key=lambda r: (nu(lv(r, 'lugar')) or 99, -nu(lv(r, cols[0][0]))))
            rr = rr[:5]
            if not rr:
                continue
            mx = max(nu(lv(r, cols[0][0])) for r in rr) or 1
            lis = ''
            for r in rr:
                k, v0 = lv(r, 'equipo').upper(), nu(lv(r, cols[0][0]))
                n_ = 1 + sum(1 for y in rr if nu(lv(y, cols[0][0])) > v0)
                rk = ('T-' if sum(1 for y in rr if nu(lv(y, cols[0][0])) == v0) > 1 else '') + str(n_)
                num_ = lv(r, 'numero')
                u = nurl(k, num_, lv(r, 'jugador'))
                who = f'<a href="{u}">{e(lv(r, "jugador"))}</a>' if u else e(lv(r, 'jugador'))
                vals = ''.join(f'<div class="{"v2" if j else "v1"}"><b class="num">{(nu(lv(r, c)) or 0):,}</b><span>{e(lab)}</span></div>' for j, (c, lab) in enumerate(cols))
                lis += (f'<li class="rk{" top" if n_ == 1 else ""}"><span class="rn">{rk}</span><img class="badge" src="/img/N_{k}.png" alt="" width="36" height="36">'
                        f'<div class="who"><b>{who}</b><span class="loc">{("#" + e(num_) + " · ") if num_ and num_ != "0" else ""}{e(G.NFULL[k])}</span><span class="sbar"><i style="width:{round(v0 / mx * 100)}%"></i></span></div>'
                        f'<div class="vals">{vals}</div></li>')
            body += f'<section class="lead" id="st-{cid.lower()}"><div class="lead-h"><h2 style="font-size:var(--fs-20);margin:0 0 8px">{e(t)}</h2><span class="tag2">{e(tag)}</span></div><ol class="ranks">{lis}</ol></section>'
        body += '<p class="sub" style="margin-top:16px"><a href="/estadisticas/jugadores/?liga=nac">Todas las estadísticas de la Nacional, con filtros →</a> · <a href="/nacional/#stats">Líderes en la portada de la Nacional →</a> · <a href="/lideres/">Líderes de los 14 Grandes →</a></p>'
        body += MX.past_links('NAC', YEAR)
        _lr = []
        for cid_, tt_ in (('QB', 'Yardas de pase'), ('RB', 'Yardas por tierra'), ('WR', 'Yardas por recepción')):
            rr = sorted([r for r in lr if lv(r, 'categoria').upper() == cid_ and lv(r, 'equipo').upper() in G.NFULL and nu(lv(r, 'yds')) is not None], key=lambda r: -nu(lv(r, 'yds')))
            if rr:
                r = rr[0]
                k_ = lv(r, 'equipo').upper()
                u_ = nurl(k_, lv(r, 'numero'), lv(r, 'jugador'))
                _lr.append(['', (O.avatar_of(u_) if u_ else None) or f'/img/N_{k_}.png', lv(r, 'jugador'), f'{tt_} · {G.NFULL[k_]}', f'{nu(lv(r, "yds")):,}'])
        og_nl = O.section('/nacional/lideres/og.png', 'nac', f'Líderes {YEAR}', 'Pase, tierra y recepción · FBA Stats', _lr)
        out.append(('/nacional/lideres/', G.page(f'Líderes estadísticos Conferencia Nacional ONEFA {YEAR}: pase, tierra, recepción y defensa | Liga Mayor Unofficial',
                                                 f'Los líderes de la Conferencia Nacional de la Liga Mayor ONEFA {YEAR} en yardas de pase, por tierra, recepción, tackles, sacks, intercepciones y puntos.',
                                                 '/nacional/lideres/', J.CSS + body, [ld], og_img=og_nl)))
    out += MX.leaders_pages(G, css, J.CSS, YEAR)
    # /equipos/
    nav, ld = G.crumbs([('Inicio', '/'), ('Equipos', None)])
    t14 = sorted(G.TEAMS.items(), key=lambda x: G.norm(x[1]['n']))
    body = nav + f'<h1 class="gm-h1">Equipos de la Liga Mayor ONEFA {YEAR}</h1><div class="cta2"><a href="/equipos/comparar/"><b>Comparar equipos</b><span>Ofensiva, defensiva y más</span></a><a href="/equipos/estadisticas/"><b>Rankings de equipos</b><span>Los 14 Grandes en cada categoría</span></a><a href="/jugadores/comparar/"><b>Comparar jugadores</b><span>Dos jugadores lado a lado</span></a></div><h2 style="font-size:var(--fs-28);margin-top:14px">14 Grandes</h2><div class="tg">'
    body += ''.join(f'<a href="/equipos/{G.SLUG[k]}/"><img src="/img/{k}.png" alt="" width="30" height="30">{e(v["n"])}</a>' for k, v in t14) + '</div>'
    body += '<h2 id="nacional" style="font-size:var(--fs-28);margin-top:18px;scroll-margin-top:70px">Conferencia Nacional</h2><div class="tg">' + ''.join(
        f'<a href="{G.nteam_path(k)}"><img src="/img/N_{k}.png" alt="" width="30" height="30">{e(n)}</a>' for k, n in sorted(G.NFULL.items(), key=lambda x: G.norm(x[1]))) + '</div>'
    out.append(('/equipos/', G.page(f'Equipos de la Liga Mayor ONEFA {YEAR}: 14 Grandes y Conferencia Nacional | Liga Mayor Unofficial',
                                    f'Todos los equipos de la Liga Mayor ONEFA {YEAR}: calendario, roster y estadísticas de los 14 Grandes y la Conferencia Nacional.', '/equipos/', J.CSS + body, [ld])))
    # /nacional/equipos/: la lista de equipos de la Nacional en su propia página (igual que /lfa/equipos/)
    nav, ld = G.crumbs([('Inicio', '/'), ('Nacional', '/nacional/'), ('Equipos', None)])
    body = nav + (f'<h1 class="gm-h1">Equipos de la Conferencia Nacional {YEAR}</h1><p class="gm-meta">{len(G.NFULL)} equipos en tres grupos. Toca uno para ver su calendario, estadísticas, cuerpo técnico, roster e historia.</p>'
                  '<div class="cta2"><a href="/nacional/estadisticas/"><b>Rankings de equipos</b><span>La Nacional en cada categoría</span></a><a href="/nacional/tabla/"><b>Tabla de posiciones</b><span>Grupos Centro, Bajío y Norte</span></a></div>'
                  '<div class="tg">' + ''.join(f'<a href="{G.nteam_path(k)}"><img src="/img/N_{k}.png" alt="" width="30" height="30">{e(n)}</a>' for k, n in sorted(G.NFULL.items(), key=lambda x: G.norm(x[1]))) + '</div>'
                  '<p class="sub" style="margin-top:14px"><a href="/equipos/">Equipos de los 14 Grandes →</a> · <a href="/lfa/equipos/">Equipos de la LFA →</a></p>')
    out.append(('/nacional/equipos/', G.page(f'Equipos de la Conferencia Nacional ONEFA {YEAR} | Liga Mayor Unofficial',
                                             f'Los equipos de la Conferencia Nacional de la Liga Mayor ONEFA {YEAR}: calendario, estadísticas, head coach, roster e historia de cada uno.', '/nacional/equipos/', J.CSS + body, [ld])))
    # /estadisticas/: todo lo de números en un solo lugar (mismo componente que «Más»)
    def mas(L):
        return '<div class="mas">' + ''.join(f'<a href="{u}"><b>{e(t)}</b><span>{e(d)}</span></a>' for t, d, u in L) + '</div>'
    nav, ld = G.crumbs([('Inicio', '/'), ('Estadísticas', None)])
    body = nav + f'<h1 class="gm-h1">Estadísticas Liga Mayor ONEFA {YEAR}</h1><p class="gm-meta">Estadísticas de cada jugador, líderes, rankings y comparadores de los 14 Grandes y la Conferencia Nacional.</p>'
    # arriba: top 3 de pase, tierra, recepción y tackles con el componente de Líderes (escudo, nombre, número, barra)
    by_ = {c['id']: c for c in st}
    B14 = []
    for cid_, tt_ in (('qb', 'Yardas de pase'), ('rb', 'Yardas por tierra'), ('wr', 'Yardas por recepción'), ('tk', 'Tackles')):
        c = by_.get(cid_)
        if c and c['rows']:
            B14.append((tt_, c['cols'][0] if c.get('cols') else '', [((lambda u: f'<a href="{u}">{e(r[0])}</a>' if u else e(r[0]))(purl(r[1], r[2], r[0])), f'/img/{r[1]}.png',
                                                                    f'#{r[2]} · {G.TEAMS.get(r[1], {"n": r[1]})["n"]}', r[3]) for r in c['rows'][:3]]))
    t3 = top3_html(B14)
    if t3:
        body += (css + f'<h2 style="margin-top:14px">Líderes {YEAR} · 14 Grandes</h2>{t3}'
                 '<p class="sub" style="margin:6px 0 0"><a href="/lideres/">Top 5 de todas las categorías →</a></p>')
    body += '<h2 style="font-size:var(--fs-28);margin-top:14px">14 Grandes</h2>' + mas([
        ('Estadísticas de jugadores', 'Todos los jugadores, con filtros por categoría y equipo', '/estadisticas/jugadores/'), ('Líderes', 'Pase, tierra, recepción y defensa', '/lideres/'),
        ('Rankings de equipos', 'Mejor ofensiva, defensiva y disciplina', '/equipos/estadisticas/'), ('Comparar jugadores', 'Dos jugadores lado a lado', '/jugadores/comparar/'),
        ('Comparar equipos', 'Dos equipos lado a lado', '/equipos/comparar/'), (f'Equipo ideal {YEAR}', 'Los mejores por posición', f'/equipo-ideal-{YEAR}/')])
    BN = []
    try:
        _nl, _nc = lr, lc
        _nv = lambda r, n: (r[_nc[n]] if n in _nc and _nc[n] < len(r) else '').strip()
        _nu = player_resolver(P, 'NAC')
        _num = lambda x: float(str(x).replace(',', '') or 0) if str(x).replace(',', '').replace('.', '', 1).isdigit() else None
        for cid_, tt_, col_, lab_ in (('QB', 'Yardas de pase', 'yds', 'YDS'), ('RB', 'Yardas por tierra', 'yds', 'YDS'), ('WR', 'Yardas por recepción', 'yds', 'YDS'), ('TK', 'Tackles', 'tack', 'TACK')):
            rr = [r for r in _nl if _nv(r, 'categoria').upper() == cid_ and _nv(r, 'equipo').upper() in G.NFULL and _num(_nv(r, col_)) is not None]
            rr.sort(key=lambda r: -_num(_nv(r, col_)))
            rows_ = []
            for r in rr[:3]:
                k_, n_ = _nv(r, 'equipo').upper(), _nv(r, 'numero')
                u_ = _nu(k_, n_, _nv(r, 'jugador'))
                rows_.append(((f'<a href="{u_}">{e(_nv(r, "jugador"))}</a>' if u_ else e(_nv(r, 'jugador'))), f'/img/N_{k_}.png', (f'#{n_} · ' if n_ and n_ != '0' else '') + G.NFULL[k_], _num(_nv(r, col_))))
            if rows_:
                BN.append((tt_, lab_, rows_))
    except Exception as ex:
        print('top 3 Nacional:', ex)
    tn3 = top3_html(BN)
    body += '<h2 id="nacional" style="font-size:var(--fs-28);margin-top:22px;scroll-margin-top:70px">Conferencia Nacional</h2>' + ((f'<h3 class="t3k">Líderes {YEAR} · Nacional</h3>{tn3}<p class="sub" style="margin:6px 0 12px"><a href="/nacional/lideres/">Top 5 de todas las categorías →</a></p>') if tn3 else '') + mas([
        ('Estadísticas de jugadores', 'Los líderes de cada categoría, con filtros', '/estadisticas/jugadores/?liga=nac'), ('Líderes', 'Pase, tierra, recepción y defensa', '/nacional/lideres/'), ('Rankings de equipos', 'Mejor ofensiva, defensiva y disciplina', '/nacional/estadisticas/'),
        ('Comparar equipos', 'Dos equipos lado a lado', '/nacional/comparar/'), (f'Equipo ideal {YEAR}', 'Los mejores de la Nacional', f'/equipo-ideal-{YEAR}/nacional/')])
    body += '<p class="note">Estadísticas individuales de Uriel González (FBA Stats). Tablas: @statistics_football_mx.</p>'
    out.append(('/estadisticas/', G.page(f'Estadísticas Liga Mayor ONEFA {YEAR}: líderes, jugadores, rankings y comparadores | Liga Mayor Unofficial',
                                         f'Todas las estadísticas de la Liga Mayor ONEFA {YEAR}: líderes, perfiles de jugadores, rankings de equipos, comparadores y equipo ideal.', '/estadisticas/', J.CSS + body, [ld])))
    # /privacidad/
    nav, ld = G.crumbs([('Inicio', '/'), ('Aviso de privacidad', None)])
    body = nav + ('<h1 class="gm-h1">Aviso de privacidad</h1><p class="gm-meta">Última actualización: diciembre de 2026.</p><div class="card" style="line-height:1.6">'
                  '<p><b>Quiénes somos.</b> Liga Mayor Unofficial (ligamayorunofficial.com) es un sitio no oficial hecho por aficionados. No está afiliado a la ONEFA, a la LFA ni a ninguna universidad.</p>'
                  '<p><b>Qué datos usamos.</b> No pedimos registro. Usamos Google Analytics para saber cuántas personas visitan el sitio y qué páginas ven; Google recibe datos técnicos como tu navegador, tu ciudad aproximada y las páginas que abres, y puede usar cookies. Tu equipo favorito y tus picks se guardan solo en tu propio navegador (no los recibimos). Si votas en una encuesta o nos escribes por el formulario de contacto, recibimos lo que escribas a través de Google Forms.</p>'
                  '<p><b>Para qué.</b> Para mejorar el sitio y contestar reportes de datos equivocados. No vendemos ni compartimos tus datos con nadie más.</p>'
                  '<p><b>Tus derechos.</b> Puedes pedir que borremos cualquier mensaje que nos hayas enviado escribiéndonos en <a href="/contacto/">el formulario de contacto</a>. Para no ser medido por Google Analytics puedes usar el <a href="https://tools.google.com/dlpage/gaoptout" rel="noopener">complemento de inhabilitación de Google</a> o bloquear cookies en tu navegador.</p>'
                  '<p><b>Cambios.</b> Si este aviso cambia, lo publicaremos en esta misma página.</p></div>')
    out.append(('/privacidad/', G.page('Aviso de privacidad | Liga Mayor Unofficial', 'Qué datos usa Liga Mayor Unofficial y para qué.', '/privacidad/', J.CSS + body, [ld])))
    # /contacto/: el formulario de comentarios en su propia página (el de la portada solo existía dentro de la pestaña Info)
    nav, ld = G.crumbs([('Inicio', '/'), ('Contacto', None)])
    FORM = 'https://docs.google.com/forms/d/e/1FAIpQLSd11nrsvIp35EkxxWk5X6vFYmnvsgFvLHU2iaB7ZTXnxWKbTA/'
    body = (nav + '<h1 class="gm-h1">Reportar un dato o escribirnos</h1><p class="gm-meta">¿Viste un error, tienes un dato o una sugerencia para el sitio? Escríbenos, lo leemos todo. '
            'Sirve para los 14 Grandes, la Conferencia Nacional, la LFA e Intermedia.</p>'
            '<style>.cform{display:grid;gap:10px;max-width:640px}.cform label{display:grid;gap:4px;font-size:var(--fs-14);font-weight:600}.cform small{font-weight:400;color:var(--muted)}'
            '.cform input,.cform select,.cform textarea{font:inherit;font-weight:400;font-size:var(--fs-16);border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:4px;padding:9px 10px;width:100%;box-sizing:border-box}'
            '.cform textarea{resize:vertical}.cf-send{width:100%;border:0;border-radius:4px;background:var(--accent);color:#fff;font-family:var(--display);font-weight:800;font-size:var(--fs-16);letter-spacing:.06em;text-transform:uppercase;padding:12px;cursor:pointer}'
            '.cf-send:disabled{opacity:.6}.cf-ok{color:var(--good,#1a7f37);font-weight:700;margin:4px 0 0}</style>'
            '<form class="cform card" id="cform"><label>Liga<select name="liga"><option>14 Grandes</option><option>Conferencia Nacional</option><option>LFA</option><option>Intermedia</option><option>Otra / el sitio</option></select></label>'
            '<label>Tipo<select name="tipo"><option>Dato o corrección</option><option>Comentario</option><option>Duda</option><option>Sugerencia</option></select></label>'
            '<label>Mensaje<textarea name="msg" required rows="5" maxlength="2000" placeholder="Por ejemplo: en la página de Borregos CEM el marcador de la semana 3 fue 27-24"></textarea></label>'
            '<label><span>Nombre <small>(opcional)</small></span><input name="nom" maxlength="80" autocomplete="name"></label>'
            '<label><span>Correo o Instagram para responderte <small>(opcional)</small></span><input name="con" maxlength="120"></label>'
            '<button class="cf-send" type="submit">Enviar</button><p class="cf-ok" hidden>¡Gracias! Lo recibimos.</p>'
            f'<p class="sub" style="margin:8px 0 0">¿No se envía? <a href="{FORM}viewform" target="_blank" rel="noopener">Abre el formulario de Google aquí</a>.</p></form>'
            + (('<p class="sub" style="margin-top:10px">También nos encuentras en ' + ' · '.join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in __import__('social').links()) + '.</p>') if __import__('social').links() else '') +
            '<p class="note">Lo que escribas llega a un formulario de Google que solo revisa quien hace el sitio. Más detalles en el <a href="/privacidad/">aviso de privacidad</a>.</p>'
            '<script>(function(){const f=document.getElementById("cform");const ref=document.referrer&&document.referrer.indexOf(location.origin)===0?new URL(document.referrer).pathname:"";'
            'if(/^\\/lfa\\//.test(ref))f.liga.value="LFA";else if(/^\\/nacional\\//.test(ref))f.liga.value="Conferencia Nacional";'
            'f.addEventListener("submit",e=>{e.preventDefault();const d=new FormData(f),msg=(d.get("msg")||"").trim();if(!msg)return;const btn=f.querySelector(".cf-send");btn.disabled=true;btn.textContent="Enviando…";'
            'const body=new URLSearchParams({"entry.645597009":d.get("nom")||"","entry.773639938":d.get("con")||"","entry.1850832842":d.get("tipo")||"Comentario","entry.22350162":msg+"\\n\\n[Liga: "+d.get("liga")+(ref?" · Página: "+ref:"")+"]"});'
            f'fetch("{FORM}formResponse",{{method:"POST",mode:"no-cors",body}}).then(()=>{{f.reset();f.querySelector(".cf-ok").hidden=false;btn.textContent="Enviar otro";btn.disabled=false;try{{gtag("event","comentario",{{tipo:d.get("tipo")}})}}catch(e){{}}}})'
            '.catch(()=>{btn.disabled=false;btn.textContent="Enviar";f.querySelector(".cf-ok").hidden=false;f.querySelector(".cf-ok").textContent="No se pudo enviar. Usa el enlace al formulario de Google."})})})();</script>')
    out.append(('/contacto/', G.page('Contacto y reportar un dato | Liga Mayor Unofficial', 'Reporta un dato equivocado o escríbenos sobre la Liga Mayor ONEFA, la Conferencia Nacional o la LFA.', '/contacto/', J.CSS + body, [ld])))
    # alias que la gente escribe
    for a, u in ((f'juegos/{YEAR}/semifinal', f'/juegos/{YEAR}/semifinales/'), (f'juegos/{YEAR}/cuartos', f'/juegos/{YEAR}/cuartos-de-final/'),
                 ('lideres-2026', '/lideres/'), ('juegos', f'/juegos/{YEAR}/'), ('nacional/juegos', f'/nacional/juegos/{YEAR}/')):
        fp = os.path.join(SITE, a, 'index.html')
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, 'w', encoding='utf-8').write(REDIRECT.format(u=u))
    # 404 propio
    body = ('<h1 class="gm-h1">No encontramos esa página</h1><p class="gm-meta">Puede que el enlace esté mal escrito o que la página ya no exista.</p>'
            '<form action="/jugadores/" method="get" style="margin:12px 0"><input class="srch" name="q" type="search" placeholder="Busca un jugador, equipo o sección" aria-label="Buscar"></form>'
            '<div class="more"><a href="/">Inicio →</a><a href="/tabla/">Tabla de posiciones →</a><a href="/juegos/' + str(YEAR) + '/">Juegos y resultados →</a>'
            '<a href="/lideres/">Líderes →</a><a href="/equipos/">Equipos →</a><a href="/nacional/">Conferencia Nacional →</a><a href="/jugadores/">Jugadores →</a></div>')
    h404 = G.page('Página no encontrada | Liga Mayor Unofficial', 'Página no encontrada.', '/404.html', J.CSS + body, []).replace('<head>', '<head><meta name="robots" content="noindex">', 1)
    h404 = re.sub(r'<link rel="canonical"[^>]*>\n?', '', h404)   # la 404 no tiene dirección propia
    open(os.path.join(SITE, '404.html'), 'w', encoding='utf-8').write(h404)
    return out


def pages(P, J, local=None):
    build_xs(P)
    D = load_draft(P)
    out = []
    fp = os.path.join(SITE, 'prospectos-' + str(YEAR), 'nacional', 'index.html')
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w', encoding='utf-8').write(REDIRECT.format(u=f'/prospectos-{YEAR}/'))
    for path, h in (ideal_page(P, J), ideal_page(P, J, 'NAC'), prospects_page(P, J, D), y2027_page(J), compare_page(J, P, local)):
        out.append((path, G.write(path, h)))
    for path, h in hub_pages(P, J, local):
        out.append((path, G.write(path, h)))
    global J_CSS_HOLDER
    J_CSS_HOLDER = J.CSS
    path, h = stats_table_page()
    out.append((path, G.write(path, h)))
    V, R = team_stats(J, local)
    if V:
        for path, h in (team_rank_page(V, R), team_compare_page(V, R)):
            h = h.replace(TS_CSS, J.CSS + TS_CSS, 1) if J.CSS not in h else h
            out.append((path, G.write(path, h)))
        print('estadísticas de equipos: fichas', patch_team_stats(V, R))
        print('botón mi equipo', patch_team_fav())
        print('imágenes para compartir de equipos', patch_team_og())
    NV, NR = nac_team_stats()
    if NV:
        for path, h in (team_rank_page(NV, NR, confnac()), team_compare_page(NV, NR, confnac())):
            h = h.replace(TS_CSS, J.CSS + TS_CSS, 1) if J.CSS not in h else h
            out.append((path, G.write(path, h)))
        print('estadísticas de equipos de la Nacional: fichas', patch_nac_team_stats(NV, NR))
    rows = stats_json(P, J)
    try:
        path, h = stats_table_page(stats_ssr(rows))   # la tabla inicial ya va en el HTML (Google no depende del JavaScript)
        G.write(path, h)
    except Exception as ex:
        print('estadísticas de jugadores: sin tabla inicial', ex)
    return out


# ---------------------------------------------------------------- estadísticas de equipos (FBA Stats vía Modo Blitz)
TEAM_GROUPS = [
    ('Ofensiva', [('ppj', 'Puntos por juego', 1, 1), ('ydsj', 'Yardas por juego', 1, 1), ('tierj', 'Yardas por tierra por juego', 1, 1),
                  ('airej', 'Yardas por aire por juego', 1, 1), ('ypp', 'Yardas por jugada', 1, 1), ('fd', 'Primeros downs', 1, 0)]),
    ('Defensiva', [('papj', 'Puntos permitidos por juego', 0, 1), ('permj', 'Yardas permitidas por juego', 0, 1), ('ptierj', 'Yardas por tierra permitidas por juego', 0, 1),
                   ('pairej', 'Yardas por aire permitidas por juego', 0, 1), ('fdp', 'Primeros downs permitidos', 0, 0)]),
    ('Balón y disciplina', [('bp', 'Balones perdidos', 0, 0), ('castj', 'Castigos por juego', 0, 1), ('ycastj', 'Yardas de castigo por juego', 0, 1),
                            ('dif', 'Diferencia de yardas por juego', 1, 1)]),
]
TEAM_SRC = 'FBA Stats (Uriel González) vía Modo Blitz; puntos: resultados de la temporada regular'
NAC_GROUPS = [
    ('Ofensiva', [('ppj', 'Puntos por juego', 1, 1), ('ydsj', 'Yardas por juego', 1, 1), ('tierj', 'Yardas por tierra por juego', 1, 1),
                  ('airej', 'Yardas por aire por juego', 1, 1), ('fd', 'Primeros downs', 1, 0)]),
    ('Defensiva', [('papj', 'Puntos permitidos por juego', 0, 1), ('permj', 'Yardas permitidas por juego', 0, 1), ('ptierj', 'Yardas por tierra permitidas por juego', 0, 1),
                   ('pairej', 'Yardas por aire permitidas por juego', 0, 1)]),
    ('Balón', [('bp', 'Balones perdidos', 0, 0), ('dif', 'Diferencia de yardas por juego', 1, 1)]),
]
NAC_SRC = 'FBA Stats (Uriel González); puntos: tabla de posiciones de la temporada regular'


def conf14():
    return {'groups': TEAM_GROUPS, 'src': TEAM_SRC, 'name': lambda k: G.TEAMS[k]['n'], 'url': lambda k: f'/equipos/{G.SLUG[k]}/', 'img': lambda k: f'/img/{k}.png',
            'scope': 'los 14 Grandes', 'rank': '/equipos/estadisticas/', 'cmp': '/equipos/comparar/', 'hub': ('Equipos', '/equipos/'), 'pcmp': '/jugadores/comparar/',
            'conf': '14 Grandes', 'def': ('MTY', 'TIG')}


def confnac():
    return {'groups': NAC_GROUPS, 'src': NAC_SRC, 'name': lambda k: G.NFULL[k], 'url': G.nteam_path, 'img': lambda k: f'/img/N_{k}.png',
            'scope': 'la Conferencia Nacional', 'rank': '/nacional/estadisticas/', 'cmp': '/nacional/comparar/', 'hub': ('Nacional', '/nacional/'), 'pcmp': None,
            'conf': 'Conferencia Nacional', 'def': ('LQR', 'UCH')}


def rank_all(V, groups):
    R = {k: {} for k in V}
    for _, ms in groups:
        for m, _, hi, _ in ms:
            vals = [(V[k][m], k) for k in V if m in V[k]]
            for val, k in vals:
                R[k][m] = 1 + sum(1 for x, _ in vals if (x > val if hi else x < val) and abs(x - val) > 1e-9)
    return R


def nac_team_stats():
    """Estadísticas de equipo de la Nacional (las que hay: yardas, primeros downs, balones perdidos y puntos)."""
    M = open(os.path.join(SITE, 'nacional', 'index.html'), encoding='utf-8').read()
    m = re.search(r'let TSTATS=(\{.*?\}\})[,;]', M)
    mt = re.search(r'let TEAMS=(\[.*?\]),CUT', M)
    if not m or not mt:
        return {}, {}
    TS, TM = json.loads(m.group(1)), {t['k']: t for t in json.loads(mt.group(1))}
    V = {}
    for k, t in TS.items():
        if k not in G.NFULL or not t.get('J'):
            continue
        j = t['J']
        v = {'ydsj': t['tot'] / j, 'tierj': t['rush'] / j, 'airej': t['pass'] / j, 'fd': t['fd'], 'permj': t['totA'] / j, 'ptierj': t['rushA'] / j,
             'pairej': t['passA'] / j, 'bp': t['to'], 'dif': (t['tot'] - t['totA']) / j}
        tm = TM.get(k)
        gp = (tm or {}).get('w', 0) + (tm or {}).get('l', 0)
        if gp:
            v['ppj'] = tm['pf'] / gp; v['papj'] = tm['pa'] / gp
        V[k] = v
    return V, rank_all(V, NAC_GROUPS)


def team_stats(J, local=None):
    """{equipo: {métrica: valor}} y {equipo: {métrica: lugar}} de los 14 Grandes, temporada regular."""
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', f'equipos_stats_{YEAR}.json')
    if not os.path.exists(fp):
        return {}, {}
    D = json.load(open(fp, encoding='utf-8'))
    pf, pa, gp = {}, {}, {}
    try:
        games, _ = G.load(local)
        for g in games:
            if g['fin'] and g['w'] not in ('CF', 'SF', 'F'):
                for k, f, a in ((g['a'], g['as'], g['hs']), (g['h'], g['hs'], g['as'])):
                    pf[k] = pf.get(k, 0) + f; pa[k] = pa.get(k, 0) + a; gp[k] = gp.get(k, 0) + 1
    except BaseException as ex:
        print('aviso puntos por equipo:', ex)
    V = {}
    for t in D['teams']:
        k = J.MB_TEAM.get(t['team'])
        if not k:
            continue
        j = t['J'] or 1
        v = {'ydsj': t['YDS TOT'] / j, 'tierj': t['YDS TIER'] / j, 'airej': t['YDS AIRE'] / j, 'ypp': t['YDS TOT'] / max(1, t['JOF TOT']),
             'fd': t['1y10 TOT'], 'permj': t['PERM TOT'] / j, 'ptierj': t['PERM TIER'] / j, 'pairej': t['PERM AIRE'] / j, 'fdp': t['1y10 PERM'],
             'bp': t['BP TOT'], 'castj': t['CAST'] / j, 'ycastj': t['YDS CAST'] / j, 'dif': (t['YDS TOT'] - t['PERM TOT']) / j,
             'raw': {'J': t['J'], 'YDS': t['YDS TOT'], 'PERM': t['PERM TOT'], 'INT': t['BP INT'], 'FUM': t['BP FUM'], 'CAST': t['CAST'], 'YCAST': t['YDS CAST']}}
        if gp.get(k):
            v['ppj'] = pf[k] / gp[k]; v['papj'] = pa[k] / gp[k]
            v['raw'].update({'PF': pf[k], 'PA': pa[k], 'G': gp[k]})
        V[k] = v
    return V, rank_all(V, TEAM_GROUPS)


def tfmt(v, dec):
    return f'{v:,.1f}' if dec else f'{int(round(v)):,}'


def ordn(r):
    return f'{r}º'


def team_rank_page(V, R, C=None):
    C = C or conf14()
    path = C['rank']
    nm, url, img = C['name'], C['url'], C['img']
    nav, ld = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Estadísticas', '/lfa/estadisticas/'), ('Equipos', None)] if C['conf'] == 'LFA' else [('Inicio', '/'), C['hub'], ('Estadísticas de equipos', None)])
    ttl = 'los 14 Grandes' if C['conf'] == '14 Grandes' else 'la LFA' if C['conf'] == 'LFA' else 'la Conferencia Nacional'
    yr = C.get('year', YEAR)
    body = nav + f'<h1 class="gm-h1">Estadísticas de equipos {yr}: rankings de {ttl}</h1>'
    if C['conf'] == 'LFA':
        body += f'<p class="gm-meta">Temporada {yr} completa, con playoffs. Quién tuvo la mejor ofensiva, la mejor defensiva y quién cuidó más el balón. <a href="/lfa/tabla/">Tabla {yr} →</a> · <a href="/lfa/estadisticas/jugadores/">Estadísticas de cada jugador →</a></p>'
    else:
        body += f'<p class="gm-meta">Temporada regular {YEAR}. Quién tuvo la mejor ofensiva, la mejor defensiva y quién cuidó más el balón. <a href="{C["cmp"]}">Compara a dos equipos →</a> · <a href="/estadisticas/jugadores/{"?liga=nac" if C["conf"] != "14 Grandes" else ""}">Estadísticas de cada jugador →</a></p>'
    best = lambda m: min((k for k in V if m in R[k]), key=lambda k: R[k][m]) if any(m in R[k] for k in V) else None
    hl = [('Mejor ofensiva', 'ydsj', 'yds por juego', 1), ('Mejor defensiva', 'permj', 'yds permitidas por juego', 1), ('Más puntos', 'ppj', 'pts por juego', 1),
          ('Menos balones perdidos', 'bp', 'balones perdidos', 0), ('Más disciplinado', 'castj', 'castigos por juego', 1)]
    if C['conf'] == 'LFA':
        hl = [('Más puntos', 'ppj', 'pts por juego', 1), ('Mejor defensiva', 'papj', 'pts permitidos por juego', 1), ('Mejor diferencia', 'difp', 'pts por juego', 1)]
    cards = ''
    for t, m, u, dec in hl:
        k = best(m)
        if k:
            cards += f'<a class="tsh" href="{url(k)}"><span class="tsh-t">{t}</span><span class="tsh-r"><img src="{img(k)}" alt="" width="34" height="34"><span><b>{e(nm(k))}</b><span class="tsh-v num">{tfmt(V[k][m], dec)} {u}</span></span></span></a>'
    body += f'<div class="tshg">{cards}</div><div class="xig2">'
    for gname, ms in C['groups']:
        for m, lbl, hi, dec in ms:
            ks = sorted([k for k in V if m in V[k]], key=lambda k: (R[k][m], G.norm(nm(k))))
            rows = ''.join(f'<tr><td class="pos num">{R[k][m]}</td><td class="team"><a href="{url(k)}"><img src="{img(k)}" alt="" width="20" height="20" style="vertical-align:-4px;margin-right:6px">{e(nm(k))}</a></td><td class="num">{tfmt(V[k][m], dec)}</td></tr>' for k in ks)
            body += f'<div><h2 style="font-size:var(--fs-20);margin:10px 0 6px">{e(lbl)} <small style="font-size:var(--fs-12);color:var(--muted);font-weight:500">{gname}{" · menos es mejor" if not hi else ""}</small></h2><div class="tbl-box"><table class="qs tsr"><thead><tr><th>#</th><th>Equipo</th><th>{"Prom." if dec else "Total"}</th></tr></thead><tbody>{rows}</tbody></table></div></div>'
    extra = ' Yardas por jugada = yardas totales entre jugadas ofensivas.' if C['conf'] == '14 Grandes' else '' if C['conf'] == 'LFA' else ' Balones perdidos = intercepciones lanzadas + fumbles perdidos. La Nacional no publica castigos ni jugadas por equipo.'
    body += f'</div><p class="note">Fuente: {C["src"]}.{extra}' + (' Balones perdidos = intercepciones lanzadas + fumbles perdidos.' if C['conf'] == '14 Grandes' else '') + '</p>'
    scope = '14 Grandes' if C['conf'] == '14 Grandes' else 'Conferencia Nacional'
    if C['conf'] == 'LFA':
        return path, G.page(f'Estadísticas de equipos LFA {yr}: mejor ofensiva y defensiva | LFA Unofficial',
                            f'Rankings de equipos de la LFA {yr}: puntos a favor y en contra por juego y diferencia de puntos.', path, TS_CSS + body, [ld])
    return path, G.page(f'Estadísticas de equipos {scope} ONEFA {YEAR}: mejor ofensiva y defensiva | Liga Mayor Unofficial',
                        f'Rankings de equipos de {ttl} {YEAR}: yardas y puntos por juego, defensiva y balones perdidos.', path, TS_CSS + body, [ld])

TS_CSS = '<style>.tsr th:nth-child(2),.tsr td.team{text-align:left!important}.tsr td.team a{display:inline-flex;align-items:center;gap:6px}.tsr td.team img{margin:0!important;flex:none}.tsr td:last-child,.tsr th:last-child{text-align:right!important}.tshg{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px;margin:12px 0 16px}.tsh{display:flex;flex-direction:column;gap:6px;padding:10px 12px;border:1px solid var(--line,#d9ddd9);border-radius:8px;background:var(--surface,#fff);color:inherit;text-decoration:none;text-align:left}.tsh-r{display:flex;align-items:center;gap:10px}.tsh-r>span{display:flex;flex-direction:column;align-items:flex-start}.tsh:hover{border-color:var(--good,#1f7a3e)}.tsh-t{font-size:var(--fs-11);letter-spacing:.06em;text-transform:uppercase;color:var(--muted,#667);font-weight:700}.tsh img{flex:none}.tsh b{font-size:var(--fs-16);line-height:1.15}.tsh-v{font-size:var(--fs-14);color:var(--good,#1f7a3e);font-weight:700}.tsk{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin:8px 0}.tsc{padding:9px 11px;border:1px solid var(--line,#d9ddd9);border-radius:8px;background:var(--surface,#fff)}.tsc span{display:block;font-size:var(--fs-11);color:var(--muted,#667);text-transform:uppercase;letter-spacing:.05em;font-weight:700}.tsc b{display:block;font-size:var(--fs-20);margin:2px 0}.tsc i{font-style:normal;font-size:var(--fs-12);font-weight:700;color:var(--muted,#667)}.tsc i.top{color:var(--good,#1f7a3e)}.tsc i.low{color:var(--bad,#b3261e)}.tsc.best{border-color:var(--good,#1f7a3e);box-shadow:inset 4px 0 0 var(--good,#1f7a3e);background:color-mix(in srgb,var(--good,#1f7a3e) 8%,var(--surface,#fff))}.tsc.worst{border-color:var(--bad,#b3261e);box-shadow:inset 4px 0 0 var(--bad,#b3261e);background:color-mix(in srgb,var(--bad,#b3261e) 7%,var(--surface,#fff))}.tsc em{display:block;font-style:normal;font-size:var(--fs-11);font-weight:800;text-transform:uppercase;letter-spacing:.05em;margin-top:2px}.tsc.best em{color:var(--good,#1f7a3e)}.tsc.worst em{color:var(--bad,#b3261e)}.tsel{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:10px 0 14px}.tsel select{width:100%;padding:12px;font-size:var(--fs-16);border:1px solid var(--line,#d9ddd9);border-radius:6px;background:var(--surface,#fff);color:var(--ink,#111)}.tvs{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:8px;text-align:center;margin:6px 0 10px}.tvs img{width:64px;height:64px}.tvs b{display:block;font-size:var(--fs-20)}.tvs .vs{font-weight:800;color:var(--muted,#667)}</style>'


def top3_html(blocks):
    """Bloque «Líderes · top 3» de /estadisticas/ (mismo componente en Liga Mayor, Nacional y LFA).
    blocks: [(título, unidad, [(nombre_html, escudo, línea_de_equipo, valor), ...])]"""
    t3 = ''
    for tt_, un_, rr in blocks:
        if not rr:
            continue
        mx = max(r[3] for r in rr) or 1
        lis = ''
        for nm_, img_, loc_, v_ in rr:
            n_ = 1 + sum(1 for y in rr if y[3] > v_)
            lis += (f'<li class="rk{" top" if n_ == 1 else ""}"><span class="rn">{n_}</span><img class="badge" src="{img_}" alt="" width="36" height="36">'
                    f'<div class="who"><b>{nm_}</b><span class="loc">{e(loc_)}</span><span class="sbar"><i style="width:{round(v_ / mx * 100)}%"></i></span></div>'
                    f'<div class="vals"><div class="v1"><b class="num">{int(v_):,}</b><span>{e(un_)}</span></div></div></li>')
        t3 += f'<section class="lead"><div class="lead-h"><h3 class="t3h">{e(tt_)}</h3><span class="tag2">Top 3</span></div><ol class="ranks">{lis}</ol></section>'
    return f'<div class="top3g">{t3}</div>' if t3 else ''


def lead_css():
    """CSS de las tarjetas de líderes, copiado de la portada (para páginas que no lo traen)."""
    M = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
    return '<style>' + ''.join(l.strip() for l in M.split('\n') if re.match(r'\s*(\.badge\{|\.loc\{|\.lead|\.tag2|\.ranks|\.rk|\.rn|\.who|\.sbar|\.vals|@media \(max-width:420px\)\{\.rk)', l)) + '.rk{cursor:default}.rk .who a{color:inherit}</style>'


def team_cards_html(k, V, R, spa=False, C=None):
    C = C or conf14()
    if k not in V:
        return ''
    cards = ''
    n = len(V)
    its = [(m, lbl, dec) for gname, ms in C['groups'] for m, lbl, hi, dec in ms if m in V[k]]
    # las 3 mejores y las 3 peores posiciones de este equipo, resaltadas para leerlas de un vistazo
    orden = sorted(range(len(its)), key=lambda i: (R[k][its[i][0]], i))
    best = set(orden[:3])
    worst = set(sorted(range(len(its)), key=lambda i: (-R[k][its[i][0]], i))[:3]) - best
    for i, (m, lbl, dec) in enumerate(its):
        r = R[k][m]
        cls = 'top' if r <= 3 else 'low' if r >= n - 2 else ''
        hl = ' best' if i in best else ' worst' if i in worst else ''
        tag = '<em>Lo mejor</em>' if i in best else '<em>Lo peor</em>' if i in worst else ''
        cards += f'<div class="tsc{hl}"><span>{e(lbl)}</span><b class="num">{tfmt(V[k][m], dec)}</b><i class="{cls}">{ordn(r)} de {len(V)}</i>{tag}</div>'
    return cards


def team_block(k, V, R, C=None):
    C = C or conf14()
    c = team_cards_html(k, V, R, C=C)
    if not c:
        return ''
    entre = 'entre los 14 Grandes' if C['conf'] == '14 Grandes' else 'entre los equipos de la Nacional'
    return (f'<!--TS--><h2 id="estadisticas" style="font-size:var(--fs-28);margin-top:22px">Estadísticas del equipo</h2><p class="sub" style="margin:-2px 0 8px">Temporada regular {YEAR} y su lugar {entre}. '
            f'<a href="{C["rank"]}">Rankings →</a> · <a href="{C["cmp"]}?a={k}">Compáralo con otro equipo →</a> · '
            f'<a href="/estadisticas/jugadores/?{"liga=nac&amp;" if C["conf"] != "14 Grandes" else ""}equipo={k}">Estadísticas de cada jugador →</a></p><div class="tsk">{c}</div>'
            f'<p class="note">Fuente: {C["src"]}.</p><!--/TS-->')


def patch_nac_team_stats(V, R):
    """Tarjetas con lugar en la Nacional en la página de cada equipo de la Nacional."""
    C, n = confnac(), 0
    for k in V:
        fp = os.path.join(SITE, G.nteam_path(k).strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        if '<!--TS-->' not in h:
            continue
        h2 = re.sub(r'<!--TS-->.*?<!--/TS-->', lambda _: team_block(k, V, R, C), h, count=1, flags=re.S)
        h2 = re.sub(r'<style>\.(?:tsr|tshg)[^<]*</style>', '', h2)
        h2 = h2.replace('</head>', TS_CSS + '</head>', 1)
        if h2 != h:
            open(fp, 'w', encoding='utf-8').write(h2)
            n += 1
    return n


def patch_team_stats(V, R):
    n = 0
    for k, s in G.SLUG.items():
        fp = os.path.join(SITE, 'equipos', s, 'index.html')
        if not os.path.exists(fp) or k not in V:
            continue
        h = open(fp, encoding='utf-8').read()
        h2 = re.sub(r'<!--TS-->.*?<!--/TS-->', '<div id="tstats"></div>', h, flags=re.S)
        # el bloque viejo (se armaba en el navegador con la pestaña de la hoja) se cambia por el nuevo, fijo y con lugares
        h2 = re.sub(r'<script>\s*\(function\(\)\{const K="[A-Z]+";let T=\{.*?</script>\n?', '', h2, count=1, flags=re.S)
        blk = team_block(k, V, R)
        if '<div id="tstats"></div>' in h2:
            h2 = h2.replace('<div id="tstats"></div>', blk, 1)
        else:
            i = h2.find('<details class="fold">')
            if i < 0:
                continue
            h2 = h2[:i] + blk + h2[i:]
        h2 = re.sub(r'<style>\.(?:tsr|tshg)[^<]*</style>', '', h2)
        h2 = h2.replace('</head>', TS_CSS + '</head>', 1)
        if h2 != h:
            open(fp, 'w', encoding='utf-8').write(h2)
            n += 1
    return n


FAV_BLK = ('<!--FAV--><style>.tfav{font:inherit;font-family:var(--display,"Barlow Condensed"),sans-serif;font-weight:700;font-size:var(--fs-14);letter-spacing:.05em;text-transform:uppercase;'
           'background:var(--surface,transparent);color:var(--ink);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:4px;padding:8px 12px;cursor:pointer;margin:12px 0 0;display:block}'
           '.tfav.on{color:var(--accent);border-color:var(--accent)}.hero>div{min-width:0}.hero h1{overflow-wrap:break-word}@media (max-width:480px){.hero h1{font-size:var(--fs-28)!important}}</style>'
           '<button type="button" class="tfav" id="tfav" data-k="{k}">☆ Marcar como mi equipo</button>'
           '<script>(function(){const b=document.getElementById("tfav"),k=b.dataset.k;const get=()=>{try{return localStorage.getItem("lmu-fav")}catch(e){return null}};'
           'const paint=()=>{const on=get()===k;b.classList.toggle("on",on);b.innerHTML=on?"★ Es mi equipo":"☆ <span class=shw>Marcar como </span>mi equipo"};'
           'b.addEventListener("click",()=>{const on=get()===k;try{on?localStorage.removeItem("lmu-fav"):localStorage.setItem("lmu-fav",k)}catch(e){}try{gtag("event",on?"quitar_favorito":"equipo_favorito",{liga:"{liga}",equipo:k})}catch(e){}paint()});paint()})()</script><!--/FAV-->')


def fav_blk(k, key='lmu-fav', liga='14G'):
    """Botón 'Mi equipo' con su clave de localStorage y el evento de Analytics (equipo_favorito / quitar_favorito)."""
    return FAV_BLK.replace('"lmu-fav"', '"' + key + '"').replace('{liga}', liga).replace('{k}', k)


def patch_team_fav():
    """Botón de 'Mi equipo' en la página de cada equipo (usa el mismo favorito que el inicio)."""
    n = 0
    for k, s in G.SLUG.items():
        fp = os.path.join(SITE, 'equipos', s, 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        h2 = re.sub(r'<!--FAV-->.*?<!--/FAV-->', '', h, flags=re.S)
        i = h2.find('<div class="facts4')
        if i < 0:
            continue
        h2 = h2[:i] + fav_blk(k) + h2[i:]
        if h2 != h:
            open(fp, 'w', encoding='utf-8').write(h2)
            n += 1
    return n


def patch_team_og():
    """Imagen para compartir de cada página de equipo de los 14 Grandes (récord, lugar, cómo terminó y head coach)."""
    n = 0
    for k, sl in G.SLUG.items():
        fp = os.path.join(SITE, 'equipos', sl, 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        g = lambda pat: (re.search(pat, h, re.S).group(1).strip() if re.search(pat, h, re.S) else '')
        rec, pos = g(r'<b id="f-rec">([^<]*)'), g(r'<b id="f-pos">([^<]*)')
        st = re.sub(r'<[^>]+>', '', g(r'id="po-st">(.*?)</p>')).replace('Ver la llave →', '').strip()
        I = G.INFO.get(k) or []
        hc = I[3][0][0] if len(I) > 3 and I[3] else ''
        rel = G.team_og(f'/equipos/{sl}/', f'/img/{k}.png', G.TEAMS[k]['n'], f'14 GRANDES · LIGA MAYOR ONEFA {YEAR}', rec, f'{pos.rstrip("°")}.º lugar' if pos else '', st, hc)
        if rel and G.patch_og(fp, rel):
            n += 1
    return n


TEAM_CMP_JS = r'''<script>
const E=x=>String(x??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function fm(v,d){return v==null?'—':d?v.toLocaleString('es-MX',{minimumFractionDigits:1,maximumFractionDigits:1}):Math.round(v).toLocaleString('es-MX')}
function draw(){const a=document.getElementById('ta').value,b=document.getElementById('tb').value,A=TD[a],B=TD[b];
 let h=`<div class="tvs"><a href="${A.u}"><img src="${A.i}" alt=""><b>${E(A.n)}</b></a><span class="vs">VS</span><a href="${B.u}"><img src="${B.i}" alt=""><b>${E(B.n)}</b></a></div><table class="cmpx"><tbody>`;
 for(const[g,ms]of TG){h+=`<tr class="g"><td colspan="3">${g}</td></tr>`;for(const[m,l,hi,d]of ms){const x=A.v[m],y=B.v[m];const w=x!=null&&y!=null&&Math.abs(x-y)>1e-9?((x>y)===!!hi?0:1):-1;
  h+=`<tr><td class="${w===0?'w':''}">${fm(x,d)} <small>${A.r[m]?A.r[m]+'º':''}</small></td><th>${E(l)}</th><td class="${w===1?'w':''}">${fm(y,d)} <small>${B.r[m]?B.r[m]+'º':''}</small></td></tr>`}}
 document.getElementById('tc').innerHTML=h+`</tbody></table><p class="note">En verde, el mejor de los dos; el número chico es su lugar entre ${SCOPE}. Fuente: ${SRC}.</p>`;
 try{history.replaceState(null,'','?a='+a+'&b='+b)}catch(e){}}
const u=new URLSearchParams(location.search),ks=Object.keys(TD);
['ta','tb'].forEach((id,i)=>{const s=document.getElementById(id);s.innerHTML=ks.map(k=>`<option value="${k}">${E(TD[k].n)}</option>`).join('');const q=u.get(i?'b':'a');s.value=TD[q]?q:(i?(u.get('a')===DEF[1]?DEF[0]:DEF[1]):DEF[0]);s.addEventListener('change',draw)});
if(document.getElementById('ta').value===document.getElementById('tb').value)document.getElementById('tb').value=ks.find(k=>k!==document.getElementById('ta').value);
draw();
</script>'''


def team_compare_page(V, R, C=None):
    C = C or conf14()
    path = C['cmp']
    nav, ld = G.crumbs([('Inicio', '/'), C['hub'], ('Comparar equipos', None)])
    td = {k: {'n': C['name'](k), 'u': C['url'](k), 'i': C['img'](k), 'v': {m: round(V[k][m], 2) for _, ms in C['groups'] for m, *_ in ms if m in V[k]}, 'r': R[k]} for k in sorted(V, key=lambda k: G.norm(C['name'](k)))}
    tg = [[g, [[m, l, hi, dec] for m, l, hi, dec in ms]] for g, ms in C['groups']]
    es14 = C['conf'] == '14 Grandes'
    sub = 'ofensiva, defensiva, balones perdidos y castigos' if es14 else 'ofensiva, defensiva y balones perdidos'
    body = nav + f'<h1 class="gm-h1">Compara a dos equipos</h1><p class="gm-meta">{"Los 14 Grandes" if es14 else "Conferencia Nacional"}, temporada regular {YEAR}: {sub} lado a lado. <a href="{C["rank"]}">Rankings de equipos →</a>' + (f' · <a href="{C["pcmp"]}">Comparar jugadores →</a>' if C['pcmp'] else '') + '</p>'
    body += '<div class="tsel"><select id="ta" aria-label="Equipo 1"></select><select id="tb" aria-label="Equipo 2"></select></div><div id="tc"></div>'
    body += (f'<script>const TD={json.dumps(td, ensure_ascii=False, separators=(",", ":"))},TG={json.dumps(tg, ensure_ascii=False, separators=(",", ":"))},SRC={json.dumps(C["src"], ensure_ascii=False)},'
             f'SCOPE={json.dumps(C["scope"], ensure_ascii=False)},DEF={json.dumps(list(C["def"]))};</script>' + TEAM_CMP_JS)
    scope = '14 Grandes' if es14 else 'Conferencia Nacional'
    return path, G.page(f'Compara equipos de la {scope} ONEFA {YEAR} | Liga Mayor Unofficial' if not es14 else f'Compara equipos de la Liga Mayor ONEFA {YEAR} | Liga Mayor Unofficial',
                        f'Compara lado a lado las estadísticas de dos equipos de {C["scope"]} {YEAR}: yardas, puntos, defensiva y balones perdidos.', path, J_CSS_HOLDER + TS_CSS + body, [ld])

J_CSS_HOLDER = ''
