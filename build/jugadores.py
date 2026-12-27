#!/usr/bin/env python3
"""Perfil de cada jugador: /jugadores/<equipo>/<jugador>/ y el índice /jugadores/.

Fuentes:
  - Roster (nombre, número, posición): ROSTERS dentro de site/index.html (Guía ONEFA de Lucio Trucíos).
  - Edad, estatura y peso: build/data/fisico_2026.csv (rosters publicados por los equipos, cruzados con el roster).
  - Estadísticas de la temporada en curso: pestañas Lideres, Jugadores y Nacional_Lideres de la hoja.
  - Temporadas pasadas: build/data/historial_jugadores.csv (se llena al cerrar cada temporada con --guardar).

También agrega edad/estatura/peso y el link al perfil en la tabla de roster de cada página de equipo.

Uso: python3 build/jugadores.py [--local DIR] [--guardar]
"""
import csv, io, json, os, re, sys, html, unicodedata, datetime, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as G
import mexfba as MX
import avatar as AV
import extras as EX

e = html.escape
SITE, URL, YEAR = G.SITE, G.URL, G.YEAR
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
G.HEADER = G.HEADER.replace('<a class="on" href="/#tabla">', '<a href="/#tabla">').replace('<a href="/jugadores/">', '<a class="on" href="/jugadores/">')
G.GID.update({'lideres': 1908116186, 'estrellas': 1355832789, 'nlideres': 1049818250})

# Tono de piel indicado por Aidan para el muñequito (equipo, número)
SKIN_FIX = {('LAC', 3), ('MTY', 78), ('GDL', 2), ('CEM', 0)}
SKIN_LIGHT = {('MTY', 21), ('TIG', 31), ('GDL', 90)}   # Fernando Mayén, Ángel Gabriel Alvarado y Ander Wittman: tez clara (lo pidió Aidan)


def skin_of(p):
    k = (p['team'], p['n'])
    return AV.SKIN_DARK if k in SKIN_FIX else (AV.SKIN[0] if k in SKIN_LIGHT or p.get('skin') == 'light' else None)

POS = {'QB': 'Quarterback', 'RB': 'Corredor', 'FB': 'Fullback', 'WR': 'Receptor', 'TE': 'Ala cerrada', 'PB': 'H-back', 'HB': 'H-back',
       'OL': 'Línea ofensiva', 'DL': 'Línea defensiva', 'DE': 'Ala defensiva', 'DT': 'Tackle defensivo', 'NT': 'Nose tackle',
       'LB': 'Apoyador', 'CB': 'Esquinero', 'S': 'Profundo', 'FS': 'Profundo libre', 'SS': 'Profundo fuerte', 'DB': 'Back defensivo',
       'K': 'Pateador', 'P': 'Despejador'}
CAT = {'QB': ('Pase', [('YDS', 'yds de pase'), ('TD', 'TD')]), 'WR': ('Recepción', [('YDS', 'yds de recepción'), ('REC', 'recepciones'), ('TD', 'TD')]),
       'RB': ('Acarreo', [('YDS', 'yds por tierra'), ('TD', 'TD')]), 'YM': ('Yardas totales', [('YDS', 'yds totales')]),
       'PT': ('Puntos', [('PTS', 'puntos')]), 'TK': ('Tackles', [('TACK', 'tackles')]), 'IN': ('Intercepciones', [('INT', 'intercepciones')]),
       'SK': ('Sacks', [('SACK', 'sacks')]), 'FG': ('Goles de campo', [('FG', 'goles de campo'), ('PTS', 'puntos')])}
HIST_COLS = ['Temporada', 'Liga', 'Equipo', 'Numero', 'Jugador', 'Categoria', 'Lugar', 'YDS', 'REC', 'TD', 'TACK', 'INT', 'SACK', 'PTS', 'FG']


def slug(x):
    x = unicodedata.normalize('NFD', x.lower())
    x = ''.join(c for c in x if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', x).strip('-')


def toks(x):
    return set(slug(x).split('-')) - {'de', 'la', 'del', 'y'}


def same(a, b):
    A, B = toks(a), toks(b)
    return len(A & B) >= min(2, len(A), len(B))


# ---------------------------------------------------------------- equipos
NAC_HTML = open(os.path.join(SITE, 'nacional', 'index.html'), encoding='utf-8').read()
NTEAMS = {t['k']: t for t in json.loads(re.search(r'let TEAMS=(\[.*?\]),CUT', NAC_HTML).group(1))}
NSLUG = G.NSLUG
NNAME = G.NFULL
ROSTERS = json.loads(re.search(r'const ROSTERS=(\{.*?\});', G.MAIN).group(1))


# Equipos de MexFBA que ya no tienen página en el sitio (sin escudo propio: se usa el genérico, sin link)
GONE = {'BQR': 'Borregos Querétaro'}
GEN_IMG = '/img/escudo-generico.png'


def team(liga, k):
    if not k:   # MexFBA no dice el equipo (o es uno que no reconocemos): sin escudo ni link
        return {'k': '', 'n': 'Equipo no identificado', 'slug': '', 'img': '', 'url': '', 'conf': '', 'roster': ''}
    if k in GONE:
        return {'k': k, 'n': GONE[k], 'slug': '', 'img': GEN_IMG, 'url': '', 'conf': 'Conferencia Nacional', 'roster': ''}
    if liga == 'NAC' and k not in NTEAMS and k not in G.NSLUG and k in G.TEAMS:
        # estuvo en la Nacional y hoy juega en los 14 Grandes (Leones Anáhuac Cancún 2024-2025, Zorros CETYS 2024):
        # su escudo y su página son los de 14 Grandes; la página de cada temporada vive ahí (/equipos/<slug>/<año>/)
        return {'k': k, 'n': G.TEAMS[k]['n'], 'slug': G.SLUG[k], 'img': f'/img/{k}.png', 'url': f'/equipos/{G.SLUG[k]}/', 'conf': 'Conferencia Nacional', 'roster': f'/equipos/{G.SLUG[k]}/roster/'}
    if liga == '14G':
        return {'k': k, 'n': G.TEAMS[k]['n'], 'slug': G.SLUG[k], 'img': f'/img/{k}.png', 'url': f'/equipos/{G.SLUG[k]}/', 'conf': '14 Grandes', 'roster': f'/equipos/{G.SLUG[k]}/roster/'}
    t = NTEAMS.get(k, {'n': k, 's': ''})
    sl = NSLUG.get(k) or slug(f"{t['n']} {t['s']}")
    url = G.nteam_path(k) if k in G.NSLUG else '/nacional/#equipos'
    # roster dentro de la página del equipo; si el equipo no tiene página, se queda en /jugadores/
    return {'k': k, 'n': NNAME.get(k, t['n']), 'slug': sl, 'img': f'/img/N_{k}.png', 'url': url, 'conf': 'Conferencia Nacional', 'school': t.get('s', ''),
            'roster': url + 'roster/' if k in G.NSLUG else f'/jugadores/{sl}/'}


# ---------------------------------------------------------------- jugadores
NACP_FILE = os.path.join(DATA, 'nacional_jugadores.csv')


# Nombres de la Nacional que llegan sin acentos: se corrigen palabra por palabra (solo palabras que en español siempre llevan acento).
ACENTOS = {w.lower().translate(str.maketrans('áéíóúÁÉÍÓÚ', 'aeiouAEIOU')): w for w in (
    'Adrián Andrés César Fabián Germán Héctor Iván Jesús José Rubén Sebastián Víctor Ramón Raúl Martín Joaquín Julián Damián Agustín Efraín Tomás Nicolás Saúl Benjamín Óscar Ángel René Gibrán Néstor '
    'Carreón Chávez Domínguez Durán Escárcega Gaytán González Gutiérrez Guillén Guzmán Hernández Jiménez Limón López Macías Marín Martínez Méndez Nájera Ordóñez Páez Pérez Ramírez Ríos Rodríguez '
    'Sáenz Saldívar Sánchez Vázquez Villagrán Fernández Díaz García Álvarez Juárez Márquez Suárez Velázquez Núñez Ibáñez Gálvez Alarcón Calderón León Rincón Mejía Rendón Padrón Farfán Villalón '
    'Muñiz Ordóñez Cortés Ruíz').split()}
ACENTOS.pop('ruiz', None)   # Ruiz se escribe sin acento


def acentos(name):
    out = []
    for w in name.split():
        k = w.lower()
        out.append(ACENTOS.get(k, w) if w[:1].isupper() or w.islower() else w)
    return ' '.join(out)


def build_players(fis):
    P = []
    for k, lst in ROSTERS.items():
        for n, name, pos in lst:
            P.append({'liga': '14G', 'team': k, 'n': n, 'name': name, 'pos': pos})
    for r in fis:
        if r['Liga'] == 'NAC':
            P.append({'liga': 'NAC', 'team': r['Equipo'], 'n': int(r['Numero']) if r['Numero'].isdigit() else None, 'name': acentos(r['Nombre']), 'pos': r['Posicion']})
    # jugadores de la Nacional que ya salieron en las estadísticas (se guardan para que su perfil no desaparezca)
    if os.path.exists(NACP_FILE):
        for r in csv.DictReader(open(NACP_FILE, encoding='utf-8')):
            n = int(r['Numero']) if r['Numero'].isdigit() else None
            if not any(q['liga'] == 'NAC' and q['team'] == r['Equipo'] and q['n'] == n and same(q['name'], r['Jugador']) for q in P):
                P.append({'liga': 'NAC', 'team': r['Equipo'], 'n': n, 'name': acentos(r['Jugador']), 'pos': r['Pos']})
    # prospectos al Draft que ya no están en un roster de la ONEFA (perfil propio; no salen en el roster de su equipo de origen)
    xp = os.path.join(DATA, 'prospectos_extra.json')
    if os.path.exists(xp):
        for x in json.load(open(xp, encoding='utf-8'))['jugadores']:
            if not any(q['liga'] == x['liga'] and q['team'] == x['team'] and same(q['name'], x['name']) for q in P):
                P.append(dict(x, ex=True))
    # datos físicos (mismo orden que el roster: equipo + número + nombre)
    idx = {}
    for r in fis:
        idx.setdefault((r['Equipo'], int(r['Numero']) if r['Numero'].isdigit() else None), []).append(r)
    for p in P:
        cand = [r for r in idx.get((p['team'], p['n']), []) if r['Nombre'] == p['name'] or (p['liga'] == 'NAC' and acentos(r['Nombre']) == p['name'])]
        p['fis'] = cand[0] if cand else (p.get('fis') if p.get('ex') else None)
    return P


def assign_urls(P):
    seen = {}
    for p in P:
        T = team(p['liga'], p['team'])
        base = f"/jugadores/{T['slug']}/{slug(p['name'])}/"
        dup = sum(1 for q in P if q['team'] == p['team'] and q['liga'] == p['liga'] and slug(q['name']) == slug(p['name']))
        p['old'] = base if dup == 1 else base[:-1] + f"-{p['n']}/"
        p['T'] = T
        if 'id' not in p:
            p['url'] = p['old']
        seen[p['old']] = p


IDS_FILE = os.path.join(DATA, 'ids_jugadores.json')


def short_id(key):
    """Código de 4 letras/números, siempre el mismo para el mismo jugador (sale de su ID en el registro)."""
    n, a, out = zlib.crc32(key.encode('utf-8')), '23456789abcdefghjkmnpqrstuvwxyz', ''
    for _ in range(4):
        out += a[n % len(a)]
        n //= len(a)
    return out


def RESERVED(P=()):
    """Nombres que no pueden ser URL de jugador porque ya son carpetas de /jugadores/ (rosters por equipo, comparador)."""
    return {'comparar', 'registro', 'stats', 'buscar'} | {q['T']['slug'] for q in P if q.get('T')} | {G.SLUG[k] for k in G.SLUG} | set(G.NSLUG.values())


def assign_ids(P):
    """ID fijo por jugador (EQUIPO-nombre). Se guarda en build/data/ids_jugadores.json y se reutiliza aunque después
    se corrija el nombre o cambie el número, siempre que sea el mismo equipo y se parezca el nombre o coincida el número."""
    reg = json.load(open(IDS_FILE, encoding='utf-8')) if os.path.exists(IDS_FILE) else {}
    used = set()
    by_team = {}
    for i, r in reg.items():
        by_team.setdefault((r['liga'], r['team']), []).append((i, r))
    nuevos = 0
    for p in P:
        cands = [(i, r) for i, r in by_team.get((p['liga'], p['team']), []) if i not in used]
        hit = next((i for i, r in cands if slug(r['name']) == slug(p['name']) and r.get('n') == p['n']), None)
        hit = hit or next((i for i, r in cands if r.get('n') == p['n'] and p['n'] is not None and same(r['name'], p['name'])), None)
        hit = hit or next((i for i, r in cands if slug(r['name']) == slug(p['name'])), None)
        if not hit:
            base = f"{p['team']}-{slug(p['name'])}"
            hit, k = base, 2
            while hit in reg or hit in used:
                hit = f'{base}-{p["n"] if p["n"] is not None and k == 2 else k}'
                k += 1
            nuevos += 1
        used.add(hit)
        prev = reg.get(hit, {})
        reg[hit] = {'liga': p['liga'], 'team': p['team'], 'n': p['n'], 'name': p['name'], 'pos': p.get('pos') or ''}
        for k_ in ('url', 'antes'):
            if k_ in prev:
                reg[hit][k_] = prev[k_]
        p['id'] = hit
    # URL estable: /jugadores/<nombre>/ para siempre, aunque cambie de equipo o llegue a la LFA.
    # Se asigna una sola vez y se guarda en el registro; si dos jugadores se llaman igual, se les agrega su equipo de origen.
    taken = {r['url'] for r in reg.values() if r.get('url')}
    lfp = os.path.join(DATA, 'ids_lfa.json')
    if os.path.exists(lfp):
        taken |= {r['url'] for r in json.load(open(lfp, encoding='utf-8')).values() if r.get('url')}
    names = {}
    for q in P:
        names[slug(q['name'])] = names.get(slug(q['name']), 0) + 1
    reserved = RESERVED(P)
    tslugs = set(G.SLUG.values()) | set(G.NSLUG.values())
    for q in P:
        r = reg[q['id']]
        # URLs viejas con equipo o número (de antes de esta regla): pasan al código corto y la anterior queda como redirección
        if r.get('url') and any(re.search(rf'-{t}(?:-\d+)?/$', r['url']) for t in tslugs):
            old = r['url']
            b = re.sub(rf'-(?:{"|".join(map(re.escape, tslugs))})(?:-\d+)?/$', '', old[len('/jugadores/'):])
            r['url'] = f'/jugadores/{b}-{short_id(q["id"])}/'
            taken.discard(old)
            if old not in r.setdefault('antes', []):
                r['antes'].append(old)
            taken.add(r['url'])
        if not r.get('url'):
            # URL fija: el nombre; si ya existe (o choca con una carpeta), el nombre + un código corto que nunca cambia
            # (no lleva equipo ni número, así sigue igual si el jugador cambia de equipo, de número o de liga)
            b = slug(q['name'])
            u = f'/jugadores/{b}/'
            if names[b] > 1 or b in reserved or u in taken:
                u = f'/jugadores/{b}-{short_id(q["id"])}/'
            k = 2
            while u in taken:
                u = f'/jugadores/{b}-{short_id(q["id"] + str(k))}/'
                k += 1
            r['url'] = u
            taken.add(u)
        # direcciones anteriores del jugador: se quedan como redirección
        if q.get('old') and q['old'] != r['url'] and q['old'] not in r.setdefault('antes', []):
            r['antes'].append(q['old'])
        q['url'] = r['url']
        q['antes'] = r.get('antes', [])
    json.dump(dict(sorted(reg.items())), open(IDS_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return nuevos


def lado(pos):
    """O = ofensiva, D = defensiva, E = equipos especiales. Sirve para separar a dos jugadores del mismo equipo con el mismo número (1O / 1D)."""
    pos = (pos or '').upper()
    return 'O' if pos in ('QB', 'RB', 'WR', 'TE', 'OL', 'FB') else 'D' if pos in ('DL', 'DE', 'DT', 'LB', 'CB', 'DB', 'FS', 'SS', 'S') else 'E' if pos in ('K', 'P', 'LS', 'PB') else ''


def anot_players(P, local):
    """Jugadores de la Nacional que solo aparecen en la pestaña Anotaciones (equipos sin roster): se les crea perfil e ID."""
    try:
        R, c = G.rows_of(G.fetch('anotaciones', local))
    except Exception as ex:
        print('aviso anotaciones:', ex)
        return []
    v = lambda r, n: (r[c[n]].strip() if n in c and c[n] < len(r) else '')
    nuevos = []
    for r in R:
        k = v(r, 'equipo').upper()
        if k not in NTEAMS:
            continue
        tipo = G.norm(v(r, 'tipo'))
        for name, pos in ((v(r, 'jugador'), 'K' if tipo == 'fg' else ''), (v(r, 'pase de'), 'QB')):
            name = ' '.join(name.split())
            if not name or '.' in name or (pos == 'QB' and 'pase' not in tipo):
                continue
            if find_player(P, 'NAC', k, None, name):
                continue
            p = {'liga': 'NAC', 'team': k, 'n': None, 'name': name, 'pos': pos, 'fis': None, 'seasons': {}, 'star': ''}
            P.append(p)
            nuevos.append(p)
    return nuevos


def write_registry(P):
    """/jugadores/registro.csv: ID, liga, equipo, número, nombre, posición y perfil. La hoja lo importa en la pestaña Registro."""
    rows = sorted(P, key=lambda p: (p['liga'] != '14G', p['team'], p['n'] if p['n'] is not None else 999, p['name']))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['ID', 'Liga', 'Equipo', 'Numero', 'Jugador', 'Posicion', 'Perfil', 'Lado'])
    for p in rows:
        w.writerow([p['id'], '14 Grandes' if p['liga'] == '14G' else 'Nacional', p['team'], '' if p['n'] is None else p['n'], p['name'], p.get('pos') or '', URL + p['url'], lado(p.get('pos'))])
    fp = os.path.join(SITE, 'jugadores', 'registro.csv')
    txt = buf.getvalue()
    if not os.path.exists(fp) or open(fp, encoding='utf-8').read() != txt:
        open(fp, 'w', encoding='utf-8', newline='').write(txt)


def stats(local, P):
    """Pega las estadísticas de la temporada actual (líderes y 'jugadores a seguir') a cada jugador."""
    rows = []
    for name, liga in (('lideres', '14G'), ('nlideres', 'NAC')):
        try:
            R = list(csv.reader(io.StringIO(G.fetch(name, local))))
        except Exception as ex:
            if name == 'lideres':
                print('No se pudo leer la hoja de líderes; no se cambia nada.', ex)
                sys.exit(0)
            R = []
        if not R:
            continue
        H = [h.strip().upper() for h in R[0]]
        for r in R[1:]:
            if not r or G.norm(r[0]) == 'corte' or len(r) < 5:
                continue
            d = {h: (r[i].strip() if i < len(r) else '') for i, h in enumerate(H)}
            rows.append({'ID': d.get('ID', ''), 'Temporada': str(YEAR), 'Liga': liga, 'Equipo': d.get('EQUIPO', '').upper(), 'Numero': d.get('NUMERO', ''),
                         'Jugador': d.get('JUGADOR', ''), 'Categoria': d.get('CATEGORIA', '').upper(), 'Lugar': d.get('LUGAR', ''),
                         **{c: d.get(c, '') for c in HIST_COLS[7:]}})
    stars = []
    try:
        R = list(csv.reader(io.StringIO(G.fetch('estrellas', local))))
        for r in R[1:]:
            if len(r) >= 5 and r[0].strip():
                stars.append({'Equipo': r[0].strip().upper(), 'Jugador': r[1].strip(), 'Pos': r[2].strip(), 'Numero': r[3].strip(), 'Linea': r[4].strip(), 'ID': r[5].strip() if len(r) > 5 else ''})
    except Exception:
        pass
    return rows, stars


def find_player(P, liga, k, n, name, pid=None):
    if pid:
        hit = next((p for p in P if p.get('id') == pid), None)
        if hit:
            return hit
    try:
        n = int(float(n))
    except (TypeError, ValueError):
        n = None
    c = [p for p in P if p['liga'] == liga and p['team'] == k and p['n'] == n]
    c2 = [p for p in c if same(p['name'], name)]
    if c2:
        return c2[0]
    if len(c) == 1 and liga == '14G':
        return c[0]
    c3 = [p for p in P if p['liga'] == liga and p['team'] == k and same(p['name'], name)]
    return c3[0] if len(c3) == 1 else None


# ---------------------------------------------------------------- Cover Cero (estadísticas completas 14 Grandes)
CC_TEAM = {'MTY': 'MTY', 'CETYS': 'CET', 'PUE': 'PUE', 'CU': 'PUM', 'CEM': 'CEM', 'UAMN': 'LAN', 'AT': 'TIG', 'ABS': 'AGU',
           'UDLA': 'UDL', 'CCM': 'CCM', 'BBS': 'BUR', 'UVM': 'UVM', 'GDL': 'GDL', 'UAC': 'LAC'}
CC_COLS = {'passing': ('Pase', ['JJ', 'COMP', 'INTENT.', '%', 'YDS', 'Y/I', 'TD', 'INT', 'RTG', 'Y/J']),
           'rushing': ('Acarreo', ['JJ', 'ACAR', 'YDS', 'PROM', 'TD', 'Y/J']),
           'receiving': ('Recepción', ['JJ', 'REC', 'YDS', 'PROM', 'TD', 'Y/J']),
           'defense': ('Defensiva', ['JJ', 'TACK', 'SOLO', 'AST', 'SACK', 'TFL', 'INT', 'FF'])}
CC_SHOW = {'passing': [0, 1, 2, 3, 4, 6, 7, 8], 'rushing': [0, 1, 2, 3, 4, 5], 'receiving': [0, 1, 2, 3, 4, 5], 'defense': [0, 1, 4, 5, 6, 7]}


def ccnum(x):
    x = x.strip()
    if x in ('—', '-', ''):
        return None
    return float(x.replace('.', '').replace(',', '.')) if re.match(r'^-?[\d.]+(,\d+)?$', x) else None


def load_cc():
    fp = os.path.join(DATA, 'covercero_2026.txt')
    out = []
    if not os.path.exists(fp):
        return out
    for ln in open(fp, encoding='utf-8'):
        if not ln.strip() or ln.startswith('#'):
            continue
        f = ln.rstrip('\n').split('|')
        m = re.match(r'^(.*?) #(\d+) · (\w+)$', f[1])
        if not m or f[2] not in CC_TEAM:
            continue
        out.append({'cat': f[0], 'name': m.group(1), 'n': int(m.group(2)), 'pos': m.group(3), 'team': CC_TEAM[f[2]], 'v': [ccnum(x) for x in f[3:]]})
    return out


# mismo jugador escrito distinto en Cover Cero y en el roster
CC_ALIAS = {('PUE', 8, 'Alonso Barrenchea'): 'Alonso Barrenechea Romay', ('LAN', 1, 'Hiram Palomino'): 'Iram Palomino',
            ('BUR', 13, 'Rodrigo Espinosa'): 'Rodrigo Daniel Espinoza Vite', ('UVM', 5, 'Emanuel Burgos'): 'Emmanuel Burgos Vargas',
            ('LAN', 18, 'Emmanuel Premio'): 'Tonathiu Premio', ('LAN', 2, 'Manuel Rivera'): 'Roberto Rivera',
            ('LAN', 3, 'Diego Vargas'): 'Diego Salvador', ('LAN', 6, 'Rafael Jaime'): 'Rafael Dupre'}


# correcciones confirmadas por el usuario: (equipo, número, categoría) -> {índice de columna: valor}
CC_FIX = {('GDL', 90, 'defense'): {0: 8},      # Ander Wittman jugó 8 de 9 partidos
          }


def attach_cc(P, cc):
    hit = 0
    for r in cc:
        r['name'] = CC_ALIAS.get((r['team'], r['n'], r['name']), r['name'])
    for p in P:
        p['cc'] = {}
    for r in cc:
        p = find_player(P, '14G', r['team'], r['n'], r['name'])
        if p:
            v = list(r['v'])
            for i, x in CC_FIX.get((p['team'], p['n'], r['cat']), {}).items():
                v[i] = x
            p['cc'][r['cat']] = v
            hit += 1
    return hit


def mx_cc(o):
    """Estadísticas 2026 de MexFBA con el mismo formato de columnas que Cover Cero (para llenar huecos)."""
    out = {}
    of, df = (o or {}).get('of') or {}, (o or {}).get('df') or {}
    r1 = lambda a, b: round(a / b, 1) if b else None
    if of.get('att'):
        out['passing'] = [None, of['comp'], of['att'], r1(100 * of['comp'], of['att']), of['yds'], r1(of['yds'], of['att']), of['tds'], of['int'], None, None]
    if of.get('attA'):
        out['rushing'] = [None, of['attA'], of['ydsA'], r1(of['ydsA'], of['attA']), of['tdsA'], None]
    if of.get('compR'):
        out['receiving'] = [None, of['compR'], of['ydsR'], r1(of['ydsR'], of['compR']), of['tdsR'], None]
    if any(df.get(k) for k in ('tackle', 'assT', 'sack', 'assS', 'int', 'fumbleF')):
        out['defense'] = [None, df['tackle'] + df['assT'], df['tackle'], df['assT'], df['sack'] + (df['assS'] / 2 if df['assS'] else 0), df['tfl'], df['int'], df['fumbleF']]
    return out


def fmtv(v, dec):
    if v is None:
        return '—'
    if dec or v != int(v):
        return f'{v:.1f}'
    return f'{int(v):,}'


def cc_tables(cc, hide=None):
    out = ''
    for cat in ('passing', 'rushing', 'receiving', 'defense'):
        if cat not in cc:
            continue
        lbl, cols = CC_COLS[cat]
        idx = [i for i in CC_SHOW[cat] if cols[i] not in (hide or {}).get(cat, ())]
        dec = {'%', 'Y/I', 'RTG', 'Y/J', 'PROM'}
        out += (f'<div class="c"><div class="ct">{lbl}</div><div class="tbl-box"><table class="cc"><thead><tr>' + ''.join(f'<th>{cols[i]}</th>' for i in idx) +
                '</tr></thead><tbody><tr>' + ''.join(f'<td>{fmtv(cc[cat][i], cols[i] in dec)}</td>' for i in idx) + '</tr></tbody></table></div></div>')
    return out


def main_line(pos, mb, cc):
    """Resumen de la temporada según la posición (QB pase; RB tierra + recepciones; WR/TE recepción; defensivos tackles, sacks e INT; K/P puntos).
    Usa FBA (estadísticas completas) y, si FBA no trae la categoría, Cover Cero."""
    mb, cc = mb or {}, cc or {}
    I = lambda x: int(round(float(x))) if x not in (None, '') else None
    st = {}
    if 'passing' in mb:
        v = mb['passing']; st['pass'] = (I(v.get('YDS')), I(v.get('TD')), I(v.get('INTC')))
    elif 'passing' in cc:
        v = cc['passing']; st['pass'] = (I(v[4]), I(v[6]), None)
    if 'rushing' in mb:
        v = mb['rushing']; st['rush'] = (I(v.get('YDS')), I(v.get('TD')))
    elif 'rushing' in cc:
        v = cc['rushing']; st['rush'] = (I(v[2]), I(v[4]))
    if 'receiving' in mb:
        v = mb['receiving']; st['rec'] = (I(v.get('REC')), I(v.get('YDS')), I(v.get('TD')))
    elif 'receiving' in cc:
        v = cc['receiving']; st['rec'] = (I(v[1]), I(v[2]), I(v[4]))
    tk = sk = it = None
    if 'tackles' in mb:
        tk, sk = I(mb['tackles'].get('TAC')), mb['tackles'].get('SACKS')
    if 'ints' in mb:
        it = I(mb['ints'].get('INT'))
    if 'defense' in cc:
        v = cc['defense']
        tk = tk if tk is not None else I(v[1]); sk = sk if sk is not None else v[4]; it = it if it is not None else I(v[6])
    if tk is not None or it:
        st['def'] = (tk, sk, it)
    if 'kickers' in mb:
        st['k'] = I(mb['kickers'].get('PTS'))
    td = lambda n: f'{n} TD' if n is not None else ''
    f = {'pass': lambda v: ' · '.join(x for x in (f'{v[0]:,} yds de pase' if v[0] is not None else '', td(v[1]), f'{v[2]} INT' if v[2] else '') if x),
         'rush': lambda v: ' · '.join(x for x in (f'{v[0]:,} yds por tierra' if v[0] is not None else '', td(v[1])) if x),
         'rec': lambda v: ' · '.join(x for x in (f'{v[0]} rec.' if v[0] is not None else '', f'{v[1]:,} yds' if v[1] is not None else '', td(v[2])) if x),
         'def': lambda v: ' · '.join(x for x in (f'{v[0]} tackles' if v[0] is not None else '', f'{v[1]:g} sacks' if v[1] else '', f'{v[2]} INT' if v[2] else '') if x),
         'k': lambda v: f'{v} pts'}
    P = (pos or '').upper()
    if P == 'QB':
        order = ['pass', 'rush']
    elif P in ('RB', 'FB', 'HB'):
        order = ['rush', 'rec']
    elif P in ('WR', 'TE', 'SB'):
        order = ['rec', 'rush']
    elif P in ('K', 'P', 'PK'):
        order = ['k']
    elif P in ('DL', 'DE', 'DT', 'NT', 'LB', 'ILB', 'OLB', 'MLB', 'DB', 'CB', 'S', 'FS', 'SS', 'LS'):
        order = ['def']
    else:
        order = []
    order += [k for k in ('pass', 'rush', 'rec', 'def', 'k') if k not in order]
    keys = [k for k in order if k in st]
    if not keys:
        return ''
    first = f[keys[0]](st[keys[0]])
    rest = []
    for k in keys[1:3]:
        v = st[k]
        if k == 'rec' and keys[0] == 'rush':
            rest.append(f'{v[0]} rec.' if v[0] else '')       # RB: «377 yds por tierra · 4 TD · 8 rec.»
        elif k == 'rush' and keys[0] in ('pass', 'rec') and v[0]:
            rest.append(f'{v[0]:,} yds por tierra')
        elif k == 'rec' and keys[0] == 'pass':
            continue
        elif k not in ('def', 'k') and keys[0] in ('def', 'k'):
            continue
    return ' · '.join(x for x in [first] + rest if x)


def cc_summary(cc):
    parts = []
    if 'passing' in cc:
        v = cc['passing']; parts.append(f'{int(v[4]):,} yds de pase, {int(v[6])} TD')
    if 'rushing' in cc:
        v = cc['rushing']; parts.append(f'{int(v[2]):,} yds por tierra, {int(v[4])} TD')
    if 'receiving' in cc:
        v = cc['receiving']; parts.append(f'{int(v[1])} rec., {int(v[2]):,} yds, {int(v[4])} TD')
    if 'defense' in cc:
        v = cc['defense']; d = [f'{int(v[1])} tackleadas'] + [f'{x:g} {t}' for x, t in ((v[4], 'sacks'), (v[6], 'INT')) if x]
        parts.append(', '.join(d))
    return ' · '.join(parts)


# ---------------------------------------------------------------- FBA Stats completo (publicado por Modo Blitz)
MB_TEAM = {'CETYS': 'CET', 'IPN AGS': 'AGU', 'IPN BURROS': 'BUR', 'CCM': 'CCM', 'CEM': 'CEM', 'GDL': 'GDL', 'MTY': 'MTY', 'PUE': 'PUE',
           'UAMN': 'LAN', 'UANC': 'LAC', 'UANL': 'TIG', 'UDLAP': 'UDL', 'UNAM': 'PUM', 'UVM': 'UVM'}
MB_SHOW = {'passing': ('Pase', [('JJ', 'JJ'), ('COMP', 'COMP'), ('INT', 'INTENT.'), ('PCT', '%'), ('YDS', 'YDS'), ('TD', 'TD'), ('INTC', 'INT'), ('YDS/J', 'Y/J'), ('SACS', 'CAPT.')]),
           'rushing': ('Acarreo', [('JJ', 'JJ'), ('ACA', 'ACAR'), ('YDS', 'YDS'), ('PROM', 'PROM'), ('TD', 'TD'), ('1y10', '1y10'), ('FUM', 'BS')]),
           'receiving': ('Recepción', [('JJ', 'JJ'), ('REC', 'REC'), ('YDS', 'YDS'), ('PROM', 'PROM'), ('TD', 'TD'), ('1y10', '1y10')]),
           'tackles': ('Defensiva', [('JJ', 'JJ'), ('TAC', 'TACK'), ('SACKS', 'SACK'), ('FR', 'BR')]),
           'ints': ('Intercepciones', [('JJ', 'JJ'), ('INT', 'INT'), ('YDS', 'YDS')]),
           'kickers': ('Pateo', [('JJ', 'JJ'), ('PAT', 'PAT'), ('FG 10-30', 'GC 10-30'), ('FG 31-45', 'GC 31-45'), ('FG 46+', 'GC 46+'), ('PTS', 'PTS')]),
           'kr': ('Regreso de patada', [('JJ', 'JJ'), ('REG', 'REG'), ('YDS', 'YDS'), ('PROM', 'PROM')]),
           'pr': ('Regreso de despeje', [('JJ', 'JJ'), ('REG', 'REG'), ('YDS', 'YDS'), ('PROM', 'PROM')]),
           'allpurpose': ('Yardas totales', [('RUSH', 'TIERRA'), ('REC', 'RECEP.'), ('KR', 'REG. PAT.'), ('PR', 'REG. DESP.'), ('INT RET', 'REG. INT.'), ('TOTAL', 'TOTAL')])}


# correcciones confirmadas por el usuario sobre los datos de FBA
MB_FIX = {('GDL', 1, 'tackles'): {'SACKS': 8.0},   # estadística oficial ONEFA: Maximiliano Baltazar, 8 sacks (FBA tenía 7)
          }


def load_mb():
    fp = os.path.join(DATA, 'modoblitz_2026.txt')
    out, cat, cols = [], None, []
    if not os.path.exists(fp):
        return out
    for ln in open(fp, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if ln.startswith('#') and '|' in ln:
            cat, *cols = ln[1:].split('|')
            continue
        if not ln.strip() or ln.startswith('#'):
            continue
        f = ln.split('|')
        if f[1] not in MB_TEAM:
            continue
        v = {c: (float(x) if x not in ('', 'None') else None) for c, x in zip(cols, f[3:])}
        if 'PCT' in v and v.get('COMP') is not None and v.get('INT'):
            v['PCT'] = v['COMP'] / v['INT']   # el archivo trae el % redondeado a dos decimales (0.59); se recalcula exacto
        out.append({'cat': 'tackles' if cat == 'sacks' else cat, 'n': int(f[0]), 'team': MB_TEAM[f[1]], 'name': f[2], 'v': v})
    return out


def attach_mb(P, mb):
    hit = 0
    for p in P:
        p['mb'] = {}
    for r in mb:
        name = CC_ALIAS.get((r['team'], r['n'], r['name']), r['name'])
        p = find_player(P, '14G', r['team'], r['n'], name or '-')
        if p and r['cat'] not in p['mb']:
            v = dict(r['v'])
            v.update(MB_FIX.get((p['team'], p['n'], r['cat']), {}))
            p['mb'][r['cat']] = v
            hit += 1
    # FBA repite el mismo TD en acarreo y recepción cuando el jugador sale en las dos tablas: es el total, sin desglose
    for p in P:
        m = p['mb']
        if 'rushing' in m and 'receiving' in m and m['rushing'].get('TD') is not None and m['rushing'].get('TD') == m['receiving'].get('TD'):
            m['tdt'] = {'TD': m['rushing']['TD']}
            m['rushing']['TD'] = None
            m['receiving']['TD'] = None
    return hit


CC_MERGE = {'passing': ('passing', [8]), 'tackles': ('defense', [5, 7])}


def mb_tables(mb, cc=None):
    """Tablas de FBA; las columnas que FBA no trae se completan con Cover Cero (marcadas con *)."""
    out = ''
    used_cc = False
    if mb.get('tdt'):
        out += (f'<div class="c"><div class="ct">Touchdowns</div><div class="tbl-box"><table class="cc"><thead><tr><th>TD totales</th></tr></thead><tbody><tr><td>{int(mb["tdt"]["TD"])}</td></tr></tbody></table></div>'
                '<p class="gm-meta" style="margin:4px 0 0">FBA no separa cuántos fueron por tierra y cuántos por recepción.</p></div>')
    for cat, (lbl, cols) in MB_SHOW.items():
        if cat not in mb:
            continue
        v = mb[cat]
        def f(k):
            x = v.get(k)
            if x is None:
                return '—'
            if k == 'PCT':
                return f'{x * 100:.1f}'
            return f'{x:.1f}' if k in ('PROM', 'YDS/J') else f'{int(x):,}'
        ex = []
        if cat in ('rushing', 'receiving') and v.get('JJ') and v.get('YDS') is not None:
            ex.append(('Y/J', f"{v['YDS'] / v['JJ'] + 1e-9:.1f}"))   # yardas por juego con los totales de FBA
        ccat, idx = CC_MERGE.get(cat, (None, []))
        if cc and ccat in cc:
            if cat == 'tackles' and 'ints' not in mb:
                idx = [6] + idx
            dec = {'%', 'Y/I', 'RTG', 'Y/J', 'PROM'}
            ex += [(CC_COLS[ccat][1][i] + '*', fmtv(cc[ccat][i], CC_COLS[ccat][1][i] in dec)) for i in idx if i < len(cc[ccat])]
            used_cc = used_cc or any(t.endswith('*') for t, _ in ex)
        out += (f'<div class="c"><div class="ct">{lbl}</div><div class="tbl-box"><table class="cc"><thead><tr>' + ''.join(f'<th>{t}</th>' for k, t in cols) + ''.join(f'<th>{t}</th>' for t, _ in ex) +
                '</tr></thead><tbody><tr>' + ''.join(f'<td>{f(k)}</td>' for k, t in cols) + ''.join(f'<td>{v}</td>' for _, v in ex) + '</tr></tbody></table></div></div>')
    if used_cc:
        out += '<p class="gm-meta" style="grid-column:1/-1;margin:0">* Dato de Cover Cero (FBA no lo publica).</p>'
    return out


def attach(P, rows, stars, hist):
    for p in P:
        p['seasons'] = {}
        p['star'] = ''
    extra = []
    for r in hist + rows:
        p = find_player(P, r['Liga'], r['Equipo'], r['Numero'], r['Jugador'], r.get('ID'))
        if not p and r['Liga'] == 'NAC' and r['Equipo'] in NTEAMS and r['Jugador']:
            # jugador de la Nacional sin roster: se crea su perfil con lo que dicen las estadísticas
            n = int(float(r['Numero'])) if re.match(r'^\d+(\.0)?$', r['Numero'] or '') else None
            p = {'liga': 'NAC', 'team': r['Equipo'], 'n': n, 'name': r['Jugador'], 'pos': {'QB': 'QB', 'RB': 'RB', 'WR': 'WR', 'TK': 'LB', 'SK': 'DL', 'IN': 'DB', 'FG': 'K'}.get(r['Categoria'], ''), 'fis': None, 'seasons': {}, 'star': ''}
            P.append(p)
            extra.append(p)
        if not p:
            continue
        p['seasons'].setdefault(r['Temporada'], {'team': r['Equipo'], 'liga': r['Liga'], 'cats': {}})['cats'][r['Categoria']] = r
    for s in stars:
        p = find_player(P, '14G', s['Equipo'], s['Numero'], s['Jugador'], s.get('ID'))
        if p:
            p['star'] = s['Linea']
            # FBA Stats es la base: la línea de "jugador a seguir" también cuenta como estadística FBA del perfil
            cats = p['seasons'].setdefault(str(YEAR), {'team': p['team'], 'liga': p['liga'], 'cats': {}})['cats']
            for cat, d in star_cats(s['Linea']).items():
                if cat not in cats:
                    cats[cat] = dict({'Liga': p['liga'], 'Equipo': p['team'], 'Numero': str(p['n']), 'Jugador': p['name'], 'Categoria': cat, 'Lugar': '', 'Temporada': str(YEAR)}, **d)
    return extra


def star_cats(line):
    """'810 yds de pase · 8 TD' -> {'QB': {'YDS': '810', 'TD': '8'}}; igual para tierra, recepción, tackles, sacks e INT."""
    n = lambda x: x.replace(',', '')
    out = {}
    m = re.search(r'([\d,]+) yds de pase · (\d+) TD', line)
    if m:
        out['QB'] = {'YDS': n(m.group(1)), 'TD': m.group(2)}
    m = re.search(r'([\d,]+) yds por tierra · (\d+) TD', line)
    if m:
        out['RB'] = {'YDS': n(m.group(1)), 'TD': m.group(2)}
    m = re.search(r'(\d+) recepciones · ([\d,]+) yds · (\d+) TD', line)
    if m:
        out['WR'] = {'REC': m.group(1), 'YDS': n(m.group(2)), 'TD': m.group(3)}
    m = re.search(r'([\d,]+) yds totales', line)
    if m:
        out['YM'] = {'YDS': n(m.group(1))}
    m = re.search(r'(\d+) tackles', line)
    if m:
        out['TK'] = {'TACK': m.group(1)}
    m = re.search(r'(\d+) sacks?', line)
    if m:
        out['SK'] = {'SACK': m.group(1)}
    m = re.search(r'(\d+) INT', line)
    if m:
        out['IN'] = {'INT': m.group(1)}
    return out


# ---------------------------------------------------------------- páginas
CSS = '''<style>
.ph{display:grid;grid-template-columns:auto minmax(0,1fr);gap:14px;align-items:center;background:var(--head);color:var(--head-ink);border-radius:4px;padding:16px;margin-top:6px}
.ph .av{background:linear-gradient(#DDE7DF,#C7D8CB);border-radius:4px;padding:10px 8px 6px;display:grid;place-items:end center}
.ph .sub2{display:flex;flex-direction:column;align-items:flex-start;gap:3px}.ph .sub2 span{padding-left:1px}.ph .tl{display:inline-flex;align-items:center;gap:5px;text-decoration:none}.ph .tl img{width:24px;height:24px;image-rendering:pixelated}
@media (max-width:420px){.ph .av svg{width:96px;height:auto}}
.ph .num{font-family:var(--display);font-size:var(--fs-40);line-height:1;color:#3DBE73}
.ph h1{font-family:var(--display);font-weight:800;font-size:var(--fs-40);line-height:1.02;text-transform:uppercase;margin:0;text-wrap:balance;overflow-wrap:normal;word-break:normal;hyphens:none;font-size:min(34px,12.5cqi)}
.ph>div:last-child{container-type:inline-size;min-width:0}.ph h1.lng{font-size:min(30px,10.5cqi)}
.ph .sub2{opacity:.75;font-size:var(--fs-14);margin-top:4px}
.ph a{color:inherit}
.pf{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:12px}
.pf div{background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:10px;text-align:center}
.pf b{display:block;font-family:var(--display);font-weight:800;font-size:var(--fs-28);line-height:1.05}
.pf span{font-size:var(--fs-11);letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.pf small{display:block;font-size:var(--fs-12);color:var(--muted)}
@media (max-width:480px){.pf{grid-template-columns:repeat(2,1fr)}}
.st{display:grid;gap:8px;margin-top:8px}
.st .c{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:4px;padding:10px 12px}
.st .c .ct{margin:0 0 6px;font-family:var(--display);font-weight:700;font-size:var(--fs-16);letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}
.st .v{display:flex;flex-wrap:wrap;gap:14px}
.st .v b{font-family:var(--display);font-weight:800;font-size:var(--fs-28);line-height:1}
.st .v span{font-size:var(--fs-12);color:var(--muted);display:block}
.st .rnk{font-size:var(--fs-14);margin-top:6px;font-weight:600}
.qs td{white-space:normal}
.st .c{min-width:0}.st .tbl-box{margin:0;overflow-x:auto}@media (max-width:520px){table.cc td{font-size:var(--fs-16)}table.cc th,table.cc td{padding-left:6px;padding-right:6px}}table.cc{width:100%}table.cc th,table.cc td{text-align:center;font-variant-numeric:tabular-nums}table.cc td{font-family:var(--display);font-weight:800;font-size:var(--fs-20)}
.pl2{display:grid;gap:6px}
.pl2 a{display:grid;grid-template-columns:42px 1fr auto;gap:10px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:8px 10px;text-decoration:none;color:inherit}
.pl2 a:hover{border-color:var(--accent)}
.pl2 .n{font-family:var(--display);font-weight:800;font-size:var(--fs-20);color:var(--accent);text-align:center}
.pl2 small{color:var(--muted);font-size:var(--fs-12);display:block}
.tg{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.tg a{display:flex;gap:8px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:8px;text-decoration:none;color:inherit;font-weight:600;font-size:var(--fs-14)}
.tg img{width:30px;height:30px;image-rendering:pixelated}
.srch{width:100%;font:inherit;font-size:var(--fs-16);padding:10px 12px;border:1px solid var(--line);border-radius:4px;background:var(--surface);color:var(--ink);margin:8px 0}
.note{font-size:var(--fs-12);color:var(--muted);margin-top:14px}
table.roster th:nth-child(n+3),table.roster td:nth-child(n+3){text-align:right}table.roster td.team a{color:inherit}table.roster td.num{color:var(--muted);font-variant-numeric:tabular-nums}
@media (max-width:420px){table.roster th,table.roster td{padding-left:5px;padding-right:5px}table.roster td.team{font-size:var(--fs-14)}}
</style>'''


def phys(p):
    f = p.get('fis')
    if not f or f['Estado'] in ('Pendiente', 'Discrepancia'):
        return None, None, None
    obs = f['Observaciones'].lower()
    sus = f['Estado'] == 'Dato sospechoso'
    age = f['Edad'] if f['Edad'].isdigit() and int(f['Edad']) >= 18 else None
    h = f['Estatura'] if f['Estatura'] and not (sus and 'estatura' in obs) else None
    w = f['Peso'] if f['Peso'] and not (sus and 'peso' in obs) else None
    return age, h, w


def ft(h):
    inch = float(h) * 100 / 2.54
    return f"{int(inch // 12)}'{round(inch % 12)}\""


def stat_cards(season, conf, tdt=False):
    out = []
    for c, r in sorted(season['cats'].items(), key=lambda x: list(CAT).index(x[0]) if x[0] in CAT else 99):
        if c not in CAT:
            continue
        lbl, cols = CAT[c]
        vals = ''.join(f'<div><b>{int(float(r[k])):,}</b><span>{"TD totales" if tdt and k == "TD" and c in ("RB", "WR") else t}</span></div>' for k, t in cols if re.match(r'^\d+(\.\d+)?$', r.get(k) or ''))
        lugar = r.get('Lugar', '')
        rk = f'<div class="rnk">{lugar}º lugar en {lbl.lower()} de {conf}</div>' if lugar.isdigit() else ''
        out.append(f'<div class="c"><div class="ct">{e(lbl)}</div><div class="v">{vals}</div>{rk}</div>')
    return ''.join(out)


def summary(season):
    parts = []
    for c, r in season['cats'].items():
        if c in CAT:
            for k, t in CAT[c][1]:
                if re.match(r'^\d+', r.get(k) or '') and not (k == 'TD' and any(t2 == 'TD' for t2 in [p.split(' ', 1)[1] for p in parts])):
                    parts.append(f'{int(float(r[k])):,} {t}')
    return ' · '.join(dict.fromkeys(parts))


def player_og(p, av_html, age, h, w):
    """Imagen para compartir del perfil (plantilla JUGADOR de build/ogcards.py): panel del color del equipo detrás del muñequito,
    #número, nombre, equipo y posición, su estadística de la temporada y edad / estatura / peso (la que falte no sale)."""
    import ogcards as O
    m = re.search(r'src="(/img/av/[0-9a-f]+\.png)"', av_html)
    T = p['T']
    u = AV.uniform(p['liga'], p['team'])
    st = EX.pstat(p) if p.get('xs') else ''
    return O.player(p['url'] + 'og.png', p['liga'], p['name'], m.group(1) if m else None, u.get('j', '#1F4FC1'), p['n'], T['img'], T['n'], p['pos'] or '',
                    f'{YEAR}: {st}' if st else '', [(age, 'Años'), (f'{h} m' if h else None, 'Estatura'), (f'{w} kg' if w else None, 'Peso')])



# Jugadores de la ONEFA que ya están en la LFA (selecciones del Draft y fichajes): ID del jugador -> temporadas en la LFA.
# Formato: {"TIG-jorge-pedro-pina-martinez": [{"year": 2027, "team_n": "Toros Edomex", "url": "/lfa/equipos/toros-edomex/", "img": "/img/lfa/TOR.png", "nota": "Draft 2027, 1.ª ronda, #1"}]}
LFAJ_FILE = os.path.join(DATA, 'lfa_jugadores.json')
LFAJ = json.load(open(LFAJ_FILE, encoding='utf-8')) if os.path.exists(LFAJ_FILE) else {}
# movimientos ONEFA (transferencias, salidas) por perfil: la trayectoria y el bloque de la próxima temporada salen de aquí
OMOV = {}
for _m in json.load(open(os.path.join(DATA, 'movimientos_onefa.json'), encoding='utf-8')).get('movs', []):
    if (_m.get('url') or '').startswith('/jugadores/') and G.norm(_m.get('tipo', '')) != 'compromiso':
        OMOV.setdefault(_m['url'], []).append(_m)
_MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
omov_fecha = lambda f: (lambda y, m, d: f'{int(d)} {_MES[int(m) - 1]} {y}')(*f[:10].split('-')) if re.match(r'\d{4}-\d{2}-\d{2}', f or '') else (f or '')
for _i, _L in (json.load(open(os.path.join(DATA, 'lfa_jugadores_auto.json'), encoding='utf-8')) if os.path.exists(os.path.join(DATA, 'lfa_jugadores_auto.json')) else {}).items():
    LFAJ.setdefault(_i, []).extend(x for x in _L if x not in LFAJ.get(_i, []))


def draft_pick(p):
    """Selección del Draft LFA de un jugador de la ONEFA (lfa_jugadores_auto.json, lo escribe lfa.py)."""
    for x in LFAJ.get(p['id'], []):
        m = re.search(r'ronda (\d+), (?:selección (\d+)|Fase (\d))', x.get('nota', ''))
        pk = x.get('pick') or (re.search(r'(?:Pick #|selección )(\d+)', x.get('nota', '')) or [None, None])[1]
        if pk and ('Draft' in x.get('nota', '') or 'Pick #' in x.get('nota', '')):
            r_ = int(x.get('ronda') or (m.group(1) if m else 0) or 0)
            return dict(x, pick=pk, ronda=r_, fase=x.get('fase') or (1 if r_ <= 3 else 2 if r_ <= 6 else 3))
    return None


def player_page(p, P):
    """El perfil toma la liga del equipo del jugador: si es de la Nacional, selector, menú y colores de la Nacional."""
    h = _player_page(p, P)
    return liga_meta(h, 'nac' if p.get('liga') == 'NAC' else None)


def liga_meta(h, lg):
    if lg and '<meta name="lmu-liga"' not in h:
        h = h.replace('</head>', f'<meta name="lmu-liga" content="{lg}"></head>', 1)
    return h


_PHYS = {}


def parecidos(p, P, h, w, n=6):
    """Hasta n jugadores de exactamente la misma posición en otros equipos, ordenados por cercanía de estatura y peso."""
    if not (h and w and p.get('pos')) or p.get('ex'):
        return []
    out = []
    for q in P:
        if q is p or q.get('ex') or q['team'] == p['team'] or not q.get('url') or q.get('pos') != p['pos']:   # exactamente la misma posición
            continue
        if id(q) not in _PHYS:
            _PHYS[id(q)] = phys(q)
        _, qh, qw = _PHYS[id(q)]
        if not (qh and qw):
            continue
        try:
            d = abs(float(qh) - float(h)) * 100 / 4 + abs(float(qw) - float(w)) / 5
        except ValueError:
            continue
        out.append((d, q['name'], q, qh, qw))
    out.sort(key=lambda x: (x[0], x[1]))
    return [(q, qh, qw) for _, _, q, qh, qw in out[:n]]


def _player_page(p, P):
    T = p['T']
    age, h, w = phys(p)
    pos = POS.get(p['pos'], p['pos'])
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Jugadores', '/jugadores/'), (f'Prospectos Draft', f'/prospectos-{YEAR}/') if p.get('ex') else (T['n'], T['roster']), (p['name'], None)])
    num = f'<div class="num">#{p["n"]}</div>' if p['n'] is not None else ''
    POSES = {'QB': ('ball_up', 'ball_r', 'two_hands'), 'WR': ('ball_up', 'ball_r', 'ball_l', 'tuck'), 'TE': ('tuck', 'ball_r', 'ball_up'),
             'RB': ('tuck', 'ball_r', 'ball_l', 'two_hands'), 'FB': ('tuck', 'two_hands'), 'PB': ('tuck', 'ball_r'), 'HB': ('tuck', 'ball_r')}
    ops = POSES.get(p['pos'])
    pose = ops[zlib.crc32(p['name'].encode('utf-8')) % len(ops)] if ops else None
    BIG = {'OL', 'DL', 'OT', 'OG', 'C', 'DT', 'DE', 'NT', 'G', 'T'}
    SKILL = {'QB', 'WR', 'CB', 'S', 'DB', 'FS', 'SS', 'K', 'P', 'LS', 'KR'}
    build = 'big' if p['pos'] in BIG else 'skill' if p['pos'] in SKILL else 'mid'
    av = AV.svg(p['n'], AV.uniform(p['liga'], p['team']), 112, seed=p['name'], pose=pose, build=build, skin=skin_of(p), pos=p['pos'] or '', title=f'Muñequito con el uniforme de {e(T["n"])}' + (f' y el número {p["n"]}' if p['n'] is not None else ''))
    av = av.replace(' loading="lazy"', ' fetchpriority="high"', 1)   # está en la primera pantalla: carga de inmediato
    head = (f'<div class="ph"><div class="av">{av}</div><div>{num}'
            f'<h1{" class=lng" if max(len(x) for x in p["name"].split()) >= 10 else ""}>{e(p["name"])}</h1>{EX.badge(p.get("les"))}<div class="sub2"><a class="tl" href="{T["url"]}"><img src="{T["img"]}" alt="" width="24" height="24">{"Viene de " if p.get("ex") else ""}{e(T["n"])}</a><span>{e(pos) if pos else "Jugador"} · {T["conf"]}</span></div></div></div>')
    tiles = [(age or '—', 'Edad', 'años' if age else ''), (h or '—', 'Estatura', ft(h) if h else ''), (w or '—', 'Peso', f'{round(int(w) * 2.2046)} lb' if w else ''), (e(p['pos'] or '—'), 'Posición', '')]
    body = nav + head + '<div class="pf">' + ''.join(f'<div><b>{v}</b>{f"<small>{s}</small>" if s else ""}<span>{l}</span></div>' for v, l, s in tiles) + '</div>'
    body += '' if p.get('ex') else f'<div class="cta2 one"><a href="/jugadores/comparar/?a={p["url"]}"><b>Comparar con otro jugador</b><span>Sus números {YEAR} lado a lado con los de cualquier jugador</span></a></div>'
    if p.get('les'):
        body += f'<div class="card injc" style="margin-top:10px"><b>{e(p["les"][0])}</b>{(" · " + e(p["les"][1])) if p["les"][1] else ""}</div>'
    dp = draft_pick(p)
    if dp:   # el Draft ya pasó: el bloque dice a qué equipo de la LFA llegó
        body += (f'<div class="card draftc" style="margin-top:10px"><b>Elegido en el {EX.DRAFT}</b>'
                 f'<p style="margin:8px 0 4px;display:flex;gap:10px;align-items:center"><a href="{dp["url"]}" style="display:inline-flex;gap:8px;align-items:center;font-weight:700">'
                 f'<img src="{dp["img"]}" alt="" width="32" height="32" style="image-rendering:pixelated">{e(dp["team_n"])}</a></p>'
                 f'<p class="sub" style="margin:0">Pick #{dp["pick"]} · ronda {dp["ronda"]} · Fase {dp["fase"]}{" (draft de expansión)" if dp["fase"] == 3 else ""}</p>'
                 + (('<p class="sub" style="margin:6px 0 0">Antes del Draft: ' + ' · '.join(e(x.strip()) for x in p['draft'] if not x.startswith('Declarado elegible')) + '</p>') if any(not x.startswith('Declarado elegible') for x in p.get('draft') or []) else '')
                 + f'<p class="sub" style="margin:6px 0 0"><a href="/lfa/draft/">Todas las selecciones del Draft →</a></p></div>')
    elif p.get('draft') and EX.DRAFT_DONE:
        p['draft'] = [('Declarado al ' + EX.DRAFT + ' · no fue seleccionado') if x.startswith('Declarado elegible') else x for x in p['draft']]
    if p.get('draft') and not dp:
        body += '<div class="card draftc" style="margin-top:10px"><b>' + EX.DRAFT + '</b><ul class="pv">' + ''.join(f'<li>{e(x.strip())}</li>' for x in p['draft']) + f'</ul><p class="sub" style="margin:6px 0 0"><a href="/prospectos-{YEAR}/">Ver todos los prospectos →</a>' + ('' if p['draft'][0].endswith(' ') else ' Fuente: ' + ('Liga Mayor Unofficial' if 'by Liga Mayor Unofficial' in p['draft'][0] else 'Cover Cero' if 'Cover Cero' in p['draft'][0] else 'LFA' if 'la LFA)' in p['draft'][0] else 'e-consulta' if '(e-consulta)' in p['draft'][0] else 'MEXFBA, con ajustes de Liga Mayor Unofficial') + '.') + '</p></div>'
    for x in LFAJ.get(p['id'], []):
        if x.get('perfil'):
            body += (f'<div class="card" style="margin-top:10px"><b>LFA {x["year"]} · <a href="{x["url"]}" style="color:inherit">{e(x["team_n"])}</a></b>'
                     f'<p class="sub" style="margin:6px 0 0">{e(x["perfil"])} <a href="/lfa/movimientos/">Todos los movimientos →</a></p></div>')
    for x in OMOV.get(p['url'], []):   # transferencia o salida anunciada para la próxima temporada
        try:
            ta = team(x.get('liga_a') or '14G', x['a']) if x.get('a') else None
        except Exception:
            ta = None
        dest = (f'<a href="{ta["url"]}" style="color:inherit">{e(ta["n"])}</a>' if ta and ta.get('url') else e(ta['n']) if ta else '')
        body += (f'<div class="card" style="margin-top:10px"><b>{YEAR + 1} · {e(x.get("tipo", "").capitalize())}' + (f' a {dest}' if dest else '') + '</b>'
                 f'<p class="sub" style="margin:6px 0 0">{e(x.get("detalle", ""))}{"" if (x.get("detalle") or "").endswith(".") else "."} {e(omov_fecha(x.get("fecha")))} · fuente: {e(x.get("fuente", ""))}. '
                 f'<a href="/movimientos/">Todos los movimientos →</a></p></div>')
    cur = p['seasons'].get(str(YEAR))
    body += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Temporada {YEAR}</h2>'
    if cur and cur['cats']:
        body += f'<p class="gm-meta">Temporada regular · FBA Stats (Uriel González). Si está entre los primeros lugares, se indica en cada categoría.</p><div class="st">{stat_cards(cur, "los 14 Grandes" if T["conf"] == "14 Grandes" else "la Conferencia Nacional", bool((p.get("mb") or {}).get("tdt")))}</div>'
    if p.get('star'):
        body += f'<div class="card" style="margin-top:8px"><b>Líder de {e(T["n"])}:</b> {e(p["star"])}</div>'
    mb = p.get('mb') or {}
    if mb:
        body += f'<h3 style="font-size:var(--fs-20);margin:18px 0 0">Estadísticas completas {YEAR}</h3><p class="gm-meta">Temporada regular · FBA Stats. JJ = juegos jugados.</p><div class="st">{mb_tables(mb, p.get("cc"))}</div>'
    # Cover Cero solo para lo que FBA Stats no trae
    fcats = set(cur['cats']) if cur else set()
    tapado = {'passing': 'QB' in fcats or 'passing' in mb, 'rushing': 'RB' in fcats or 'rushing' in mb, 'receiving': 'WR' in fcats or 'receiving' in mb,
              'defense': bool(fcats & {'TK', 'IN', 'SK'}) or 'tackles' in mb or 'ints' in mb}
    # columnas que ya muestra FBA; de Cover Cero solo se enseña lo demás. Si FBA trae la categoría completa, se omite la de Cover Cero.
    hide = {'passing': {'YDS', 'TD', 'Y/I', 'RTG', 'Y/J'} if 'QB' in fcats else set(), 'rushing': {'YDS', 'TD', 'PROM', 'Y/J'} if 'RB' in fcats else set(),
            'receiving': {'YDS', 'REC', 'TD', 'PROM', 'Y/J'} if 'WR' in fcats else set(),
            'defense': {c for f, c in (('TK', 'TACK'), ('SK', 'SACK'), ('IN', 'INT')) if f in fcats}}
    if mb:
        # juegos jugados: solo los de FBA, para no mostrar dos cifras distintas
        for k in hide:
            hide[k] = set(hide[k]) | {'JJ', 'Y/J'}   # Y/J de Cover Cero usa otros juegos jugados
    if 'tackles' in mb:
        hide['defense'] |= {'TACK', 'SACK', 'JJ'}
    if 'ints' in mb:
        hide['defense'] |= {'INT', 'JJ'}
    ccall = {k: v for k, v in (p.get('cc') or {}).items() if not (k in ('passing', 'rushing', 'receiving') and k in mb) and not (k == 'defense' and 'tackles' in mb)}
    # yardas: FBA (tabla de yardas totales) es la fuente principal; si Cover Cero da otra cifra, esa categoría de Cover Cero no se muestra
    ap_ = (mb.get('allpurpose') or {}) if isinstance(mb.get('allpurpose'), dict) else {}
    difs = []
    for c_, k_, t_ in (('rushing', 'RUSH', 'por tierra'), ('receiving', 'REC', 'por recepción')):
        if c_ in ccall and ap_.get(k_) is not None:
            cy = ccall[c_][CC_COLS[c_][1].index('YDS')]
            if cy is not None and cy != ap_[k_]:
                difs.append(f'yardas {t_}: FBA {int(ap_[k_]):,}, Cover Cero {int(cy):,}')
                ccall.pop(c_)
    if 'defense' in ccall and not [i for i in CC_SHOW['defense'] if CC_COLS['defense'][1][i] not in hide['defense'] and CC_COLS['defense'][1][i] != 'JJ']:
        ccall.pop('defense')
    ccx = {k: v for k, v in ccall.items() if not tapado[k]}
    if ccall:
        ttl = f'Más estadísticas {YEAR}' if (fcats or mb) else f'Estadísticas {YEAR}'
        body += f'<h3 style="font-size:var(--fs-20);margin:18px 0 0">{ttl}</h3><p class="gm-meta">Temporada regular · Cover Cero, solo lo que FBA no publica.</p><div class="st">{cc_tables(ccall, hide)}</div>'
    # MexFBA: categorías que ni FBA ni Cover Cero tienen para este jugador (en la Nacional, casi todo)
    cov = {'passing': 'passing' in mb or 'passing' in (p.get('cc') or {}) or 'QB' in fcats, 'rushing': 'rushing' in mb or 'rushing' in (p.get('cc') or {}) or 'RB' in fcats,
           'receiving': 'receiving' in mb or 'receiving' in (p.get('cc') or {}) or 'WR' in fcats,
           'defense': 'defense' in (p.get('cc') or {}) or 'tackles' in mb or 'ints' in mb}
    mxm = {k: v for k, v in (p.get('mx26') or {}).items() if not cov[k]}
    cce = dict(mxm)
    cce.update(p.get('cc') or {})
    if mxm:
        ttl = f'Más estadísticas {YEAR}' if (fcats or mb or ccall) else f'Estadísticas {YEAR}'
        body += (f'<h3 style="font-size:var(--fs-20);margin:18px 0 0">{ttl}</h3><p class="gm-meta">Temporada regular · {MX.FUENTE}, para lo que FBA Stats y Cover Cero no publican.'
                 + (' Los tackles de MexFBA suelen quedar por debajo de los de otras fuentes.' if 'defense' in mxm else '') + '</p>'
                 f'<div class="st">{cc_tables(mxm, {"passing": {"JJ", "RTG", "Y/J"}, "rushing": {"JJ", "Y/J"}, "receiving": {"JJ", "Y/J"}, "defense": {"JJ"}})}</div>')
    if difs:
        body += f'<p class="note">Las yardas salen de FBA Stats, la misma fuente de «Yardas totales», para que todo cuadre. Cover Cero da otra cifra ({"; ".join(difs)}), por eso aquí no se muestra su tabla.</p>'
    if not (cur and cur['cats']) and (mb or ccall or mxm) and main_line(p.get('pos'), mb, cce):
        # sin lugar entre los líderes: arriba va su estadística principal, para que la sección no empiece vacía
        body = body.replace(f'<h2 style="font-size:var(--fs-28);margin-top:22px">Temporada {YEAR}</h2>',
                            f'<h2 style="font-size:var(--fs-28);margin-top:22px">Temporada {YEAR}</h2><div class="card" style="margin-top:6px"><b>Resumen {YEAR}:</b> {e(main_line(p.get("pos"), mb, cce))}</div>', 1)
    if not (cur and cur['cats']) and not p.get('star') and not ccall and not mb and not mxm:
        body += f'<p class="gm-meta">Sin estadísticas individuales publicadas en {YEAR}.</p>'
    if mb or ccall or mxm or (cur and cur['cats']):
        P_ = (p.get('pos') or '').upper()
        cat_ = 'pase' if P_ == 'QB' else 'tierra' if P_ in ('RB', 'FB', 'HB') else 'recepcion' if P_ in ('WR', 'TE', 'SB') else 'pateo' if P_ in ('K', 'P') else 'defensa' if P_ in (
            'DL', 'DE', 'DT', 'NT', 'LB', 'ILB', 'OLB', 'MLB', 'DB', 'CB', 'S', 'FS', 'SS') else ''
        if cat_:
            q_ = ('liga=nac&amp;' if p['liga'] != '14G' else '') + f'cat={cat_}'
            body += f'<p class="sub" style="margin-top:8px"><a href="/estadisticas/jugadores/?{q_}">Ver la tabla de su categoría →</a></p>'
    hist = sorted(p['seasons'].items(), reverse=True)
    if (ccx or mxm) and str(YEAR) not in p['seasons']:
        hist = [(str(YEAR), {'liga': p['liga'], 'team': p['team'], 'cats': {}})] + hist
    ml = main_line(p.get('pos'), mb, cce)
    hs = lambda y, s: (ml or ' · '.join(x for x in [summary(s), cc_summary(ccx), cc_summary(mxm)] if x)) if y == str(YEAR) else summary(s)
    tray = [(y, team(s['liga'], s['team']), 'ONEFA' if s['liga'] == '14G' else 'ONEFA Nac.', hs(y, s) or (ml if y == str(YEAR) else '') or '—') for y, s in hist]
    if str(YEAR) not in [y for y, *_ in tray]:
        tray.insert(0, (str(YEAR), T, 'ONEFA' if T['conf'] == '14 Grandes' else 'ONEFA Nac.', ml or '—'))   # el mismo resumen de «Temporada» (FBA + Cover Cero)
    for x in LFAJ.get(p['id'], []):
        tray.insert(0, (str(x['year']), {'n': x['team_n'], 'url': x['url'], 'img': x['img']}, 'LFA', x.get('nota', '')))
    for x in OMOV.get(p['url'], []):
        if x.get('a'):
            try:
                ta = team(x.get('liga_a') or '14G', x['a'])
                tray.insert(0, (str(YEAR + 1), ta, 'ONEFA' if (x.get('liga_a') or '14G') == '14G' else 'ONEFA Nac.', f'{x.get("tipo", "").capitalize()} · {omov_fecha(x.get("fecha"))}'))
            except Exception:
                pass
    if p.get('draft') and not LFAJ.get(p['id']):
        tray.insert(0, (str(YEAR + 1), {'n': 'Draft LFA ' + str(YEAR + 1), 'url': '/lfa/draft/', 'img': ''}, 'LFA', ('Declarado · no fue seleccionado' if EX.DRAFT_DONE else 'Declarado al Draft') if any(x.startswith('Declarado') for x in p['draft']) else 'Prospecto al Draft'))
    if p.get('ex'):   # prospecto que ya no está en un roster: sin temporada actual; trayectoria solo con lo que se sabe
        body = body[:body.index(f'<h2 style="font-size:var(--fs-28);margin-top:22px">Temporada {YEAR}</h2>')]
        tray = tray[:1] + [(r_[0], team(r_[2], r_[1]), 'ONEFA', r_[3] if len(r_) > 3 else '—') for r_ in p.get('tray') or [('Último equipo', p['team'], p['liga'])]]
    ya = {y for y, *_ in tray}
    for yr_, lg_mx, k_mx, st_mx in sorted(p.get('mx') or [], reverse=True):
        if str(yr_) not in ya:
            try:
                tray.append((str(yr_), team(lg_mx, k_mx), 'ONEFA' if lg_mx == '14G' else 'ONEFA Nac.', MX.summary(st_mx) or '—'))
            except Exception:
                pass
    body += MX.section(p, team)
    body += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Trayectoria</h2><div class="tbl-box"><table class="qs tray"><thead><tr><th>Año</th><th class="team">Equipo</th><th>Liga</th><th>Estadísticas</th></tr></thead><tbody>' + ''.join(
        f'<tr><td>{y}</td><td class="team"><{"a href=\"" + t_["url"] + "\"" if t_.get("url") else "span"} style="display:inline-flex;gap:6px;align-items:center;color:inherit">'
        + (f'<img src="{t_["img"]}" alt="" width="22" height="22" style="image-rendering:pixelated">' if t_.get('img') else '') + f'{e(t_["n"])}</{"a" if t_.get("url") else "span"}></td><td>{lg_}</td><td>{e(st_)}</td></tr>'
        for y, t_, lg_, st_ in tray) + '</tbody></table></div>')
    mates = [q for q in P if q is not p and q['liga'] == p['liga'] and q['team'] == p['team'] and G.pos_cat(q['pos']) == G.pos_cat(p['pos']) and p['pos'] and not q.get('ex') and not p.get('ex')][:12]
    if mates:
        body += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Otros {e(G.pos_cat(p["pos"]))} de {e(T["n"])}</h2><div class="pl2">' + ''.join(
            f'<a href="{q["url"]}"><span class="n">{q["n"] if q["n"] is not None else ""}</span><span>{e(q["name"])}</span><small>{e(q["pos"])}</small></a>' for q in mates) + '</div>'
    sim = parecidos(p, P, h, w)
    if sim:   # misma posición en otros equipos, con estatura y peso más cercanos: para seguir navegando
        body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Jugadores parecidos</h2><div class="pl2">'
                 + ''.join(f'<a href="{q["url"]}">' + (f'<img src="{q["T"]["img"]}" alt="" width="32" height="32" style="image-rendering:pixelated;justify-self:center">' if q['T'].get('img') else '<span></span>')
                           + f'<span>{e(q["name"])}<small>{e(q["T"]["n"])}</small></span><small>{qh} m · {qw} kg</small></a>' for q, qh, qw in sim) + '</div>')
    if p.get('ex'):
        if p.get('bio'):
            body += f'<p class="gm-meta" style="margin-top:10px">{e(p["bio"])}</p>'
        body += f'<div class="more" style="margin-top:14px"><a href="/prospectos-{YEAR}/">Todos los prospectos al Draft →</a><a href="{T["url"]}">Página de {e(T["n"])} →</a><a href="/lfa/draft/">Draft LFA {YEAR + 1} →</a></div>'
        body += f'<p class="note">{e(p.get("src", ""))}. ¿Ves un dato equivocado? <a href="/contacto/">Avísanos</a>.</p>'
        title = f"{p['name']} · {pos}, prospecto al Draft LFA {YEAR + 1} | Liga Mayor Unofficial"
        desc = f"{p['name']}: {pos} que viene de {T['n']}, declarado elegible al Draft LFA {YEAR + 1}."
        return G.page(title, desc, p['url'], CSS + body, [ld_b, {'@context': 'https://schema.org', '@type': 'Person', 'name': p['name'], 'url': URL + p['url']}],
                      og_type='profile', og_img=player_og(p, av, age, h, w))
    body += f'<div class="more" style="margin-top:14px"><a href="{T["roster"]}">Roster completo de {e(T["n"])} →</a><a href="{T["url"]}">Página de {e(T["n"])} →</a><a href="/jugadores/">Todos los jugadores →</a></div>'
    src = []
    if p['liga'] == '14G':
        src.append('Nombre, número y posición: Guía ONEFA 2026 de Lucio Trucíos (@luciotrucios)')
    if age or h or w:
        src.append('nombre, número, posición, edad, estatura y peso: lista de elegibles de Cover Cero' if (p.get('fis') or {}).get('Fuente') == 'Cover Cero'
                   else 'edad, estatura y peso: rosters publicados por los equipos')
    if ccall:
        src.append('otras estadísticas: Cover Cero (<a href="https://covercero.com.mx/estadisticas-2026/" rel="noopener">covercero.com.mx</a>)')
    if p['seasons'] or p.get('mb'):
        src.append('estadísticas: Uriel González (FBA Stats), publicadas también por <a href="https://www.modoblitz.com/estadisticas-onefa" rel="noopener">Modo Blitz</a>')
    txt = "; ".join(src)
    body += f'<p class="note">{txt[:1].upper() + txt[1:]}. ¿Ves un dato equivocado? <a href="/contacto/">Avísanos</a>.</p>'
    # título para buscadores: lo que la gente busca de un jugador (estatura, edad, estadísticas), solo con los datos que sí hay
    q_ = [x for x, ok in (('estatura', h), ('edad', age), ('estadísticas', p['seasons'] or p.get('mb') or ccall)) if ok]
    q_ = (', '.join(q_[:-1]) + ' y ' + q_[-1]) if len(q_) > 1 else (q_[0] if q_ else 'perfil')
    title = f"{p['name']}: {q_} · {pos + ' de ' if pos else ''}{T['n']} | Liga Mayor Unofficial"
    bits = [x for x in [pos and f'{pos} de {T["n"]}', p['n'] is not None and f'#{p["n"]}'] if x]
    fis = [x for x in [h and f'mide {h} m', w and f'pesa {w} kg', age and f'tiene {age} años'] if x]
    fis = (', '.join(fis[:-1]) + ' y ' + fis[-1]) if len(fis) > 1 else (fis[0] if fis else '')
    desc = (f"{p['name']} {fis}. " if fis else f"{p['name']}. ") + (', '.join(bits) + '. ' if bits else '') + f"Perfil, estadísticas y temporadas en la Liga Mayor ONEFA {YEAR}."
    person = {'@context': 'https://schema.org', '@type': 'Person', 'name': p['name'], 'url': URL + p['url'],
              'memberOf': {'@type': 'SportsTeam', 'name': T['n'], 'sport': 'Fútbol americano'}}
    if h:
        person['height'] = {'@type': 'QuantitativeValue', 'value': float(h), 'unitCode': 'MTR'}
    if w:
        person['weight'] = {'@type': 'QuantitativeValue', 'value': int(w), 'unitCode': 'KGM'}
    return G.page(title, desc, p['url'], CSS + body, [ld_b, person], og_type='profile', og_img=player_og(p, av, age, h, w))


def team_list_page(T, ps):
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Equipos' if T['conf'] == '14 Grandes' else 'Nacional', '/equipos/' if T['conf'] == '14 Grandes' else '/nacional/'), (T['n'], T['url'] if T['url'].endswith('/') else None), ('Roster', None)])
    path = T['roster']
    rows = ''
    for p in sorted(ps, key=lambda q: (q['n'] if q['n'] is not None else 999)):
        age, h, w = phys(p)
        rows += f'<tr><td class="pos num">{p["n"] if p["n"] is not None else ""}</td><td class="team"><a href="{p["url"]}">{e(p["name"])}</a></td><td><span class="abbr">{e(p["pos"] or "—")}</span></td><td class="num">{age or ""}</td><td class="num">{h or ""}</td><td class="num">{w or ""}</td></tr>'
    p0_team = ps[0]['team'] if ps else ''
    body = nav + f'<h1 class="gm-h1">Jugadores de {e(T["n"])} {YEAR}</h1><p class="gm-meta">{len(ps)} jugadores · {T["conf"]}. Pica un nombre para ver su perfil. <a href="/estadisticas/jugadores/?{"liga=nac&amp;" if T["conf"] != "14 Grandes" else ""}equipo={p0_team}">Sus estadísticas, con filtros →</a></p>'
    body += f'<div class="tbl-box"><table class="roster"><thead><tr><th>#</th><th>Nombre</th><th>Pos.</th><th>Edad</th><th>Est.</th><th>Peso</th></tr></thead><tbody>{rows}</tbody></table></div><p class="note" style="margin-top:6px">Estatura en metros y peso en kilos.</p>'
    body += f'<div class="more" style="margin-top:14px"><a href="{T["url"]}">Página de {e(T["n"])} →</a><a href="/jugadores/">Todos los equipos →</a></div>'
    body += '<p class="note">Roster: Guía ONEFA 2026 de Lucio Trucíos. Edad, estatura y peso: rosters publicados por los equipos.</p>' if T['conf'] == '14 Grandes' else '<p class="note">Edad, estatura y peso: rosters publicados por los equipos. Estadísticas: Uriel González (FBA Stats).</p>'
    import ogcards as O   # plantilla SECCIÓN: escudo, equipo y cuántos jugadores
    og = O.section(path + 'og.png', '14' if T['conf'] == '14 Grandes' else 'nac', f'Roster {T["n"]} {YEAR}', 'Número, posición, edad, estatura y peso',
                   feature=(T['img'], T['conf'], T['n'], 'Plantel de la temporada', str(len(ps)), 'jugadores'))
    return path, G.page(f"Roster {T['n']} {YEAR}: jugadores, edad, estatura y peso | Liga Mayor Unofficial",
                        f"Los {len(ps)} jugadores de {T['n']} en la Liga Mayor ONEFA {YEAR} con número, posición, edad, estatura y peso.", path, CSS + body, [ld_b], og_img=og)


def index_page(P, teams):
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Jugadores', None)])
    idx = [[p['name'], p['T']['n'], p['pos'], p['n'] if p['n'] is not None else '', p['url']] for p in P]
    g = lambda conf: '<div class="tg">' + ''.join(f'<a href="{T["roster"]}"><img src="{T["img"]}" alt="" width="30" height="30">{e(T["n"])}</a>' for T in teams if T['conf'] == conf) + '</div>'
    body = nav + f'<h1 class="gm-h1">Jugadores de la Liga Mayor {YEAR}</h1><p class="gm-meta">Perfil de {len(P)} jugadores de los 14 Grandes y la Conferencia Nacional: número, posición, edad, estatura, peso y estadísticas. <a href="/estadisticas/jugadores/">Ver las estadísticas de todos, con filtros →</a></p>'
    body += '<div class="cta2"><a href="/jugadores/comparar/"><b>Comparar jugadores</b><span>Dos jugadores lado a lado</span></a><a href="/equipos/comparar/"><b>Comparar equipos</b><span>Ofensiva, defensiva y más</span></a><a href="/equipos/estadisticas/"><b>Rankings de equipos</b><span>Los 14 Grandes en cada categoría</span></a></div><input id="q" class="srch" type="search" placeholder="Busca un jugador, equipo o sección (ej. equipo ideal)" aria-label="Buscar jugador"><div id="res" class="pl2"></div>'
    body += '<h2 style="font-size:var(--fs-28);margin-top:18px">14 Grandes</h2>' + g('14 Grandes')
    body += '<h2 style="font-size:var(--fs-28);margin-top:18px">Conferencia Nacional</h2>' + g('Conferencia Nacional')
    body += '<p class="note">De la Conferencia Nacional solo hay perfil de los líderes estadísticos y de Águilas UACH, porque los demás equipos no publican roster.</p>'
    PAGES = [['Calendario y resultados 2026', '14 Grandes', 'calendario juegos resultados partidos marcadores semanas donde ver transmision tv canal', f'/juegos/{YEAR}/'],
             ['Calendario y resultados · Nacional', 'Conferencia Nacional', 'calendario juegos resultados partidos marcadores nacional donde ver transmision tv canal', f'/nacional/juegos/{YEAR}/'],
             ['Calendario LFA 2027', 'Fechas, horarios, estadios y resultados', 'calendario juegos resultados partidos marcadores lfa profesional donde ver transmision tv canal', '/lfa/juegos/'],
             ['Tabla de posiciones', '14 Grandes', 'tabla posiciones standings clasificacion', '/tabla/'],
             ['Tabla de posiciones · Nacional', 'Conferencia Nacional', 'tabla posiciones standings clasificacion nacional', '/nacional/tabla/'],
             ['Tabla de posiciones · LFA', 'Liga profesional', 'tabla posiciones standings clasificacion lfa', '/lfa/tabla/'],
             ['Estadísticas de jugadores', 'Todos los jugadores, con filtros', 'estadisticas stats yardas touchdowns tackles sacks lideres jugadores numeros', '/estadisticas/jugadores/'],
             ['Draft LFA 2027', 'Resultados: todas las selecciones', 'draft lfa seleccion selecciones picks resultados elegidos', '/lfa/draft/'],
             ['Resultados del Draft para la ONEFA', 'Quién de la Liga Mayor fue elegido en el Draft LFA 2027', 'prospectos draft lfa elegidos seleccionados onefa', f'/prospectos-{YEAR}/'],
             ['Historia y campeones', 'Liga Mayor desde 1978', 'historia campeones finales titulos', '/historia/'],
             ['Historia de la LFA', 'Campeones del Tazón México', 'historia campeones finales titulos tazon lfa', '/lfa/historia/'],
             ['Contacto', 'Reportar un dato o escribirnos', 'contacto error reportar dato correo comentario', '/contacto/'],
             ['Equipo ideal 2026', 'Los mejores de cada posición', 'equipo ideal mejores all star once titular seleccion todos estrellas', f'/equipo-ideal-{YEAR}/'],
             ['Equipo ideal 2026 · Nacional', 'Los mejores de la Conferencia Nacional', 'equipo ideal mejores all star once nacional', f'/equipo-ideal-{YEAR}/nacional/'],
             ['Comparar jugadores', 'Dos jugadores lado a lado', 'comparar comparador versus vs comparacion', '/jugadores/comparar/'],
             ['Qué cambia en 2027', 'Quién sube, quién baja y cuándo empieza', '2027 ascenso descenso sube baja proxima temporada cuando empieza inicia arranca fecha', '/2027/'],
             ['Líderes', 'Líderes estadísticos · 14 Grandes', 'lideres estadisticas stats yardas touchdowns tackles', '/lideres/'],
             ['Líderes · Nacional', 'Líderes estadísticos · Conferencia Nacional', 'lideres estadisticas stats yardas touchdowns tackles nacional', '/nacional/lideres/'],
             ['Playoffs', 'Cuartos, semifinales y final · 14 Grandes', 'playoffs llave final semifinal cuartos postemporada', '/playoffs/'],
             ['Playoffs · Nacional', 'Cuartos, semifinales y final · Conferencia Nacional', 'playoffs llave final semifinal cuartos postemporada nacional', '/nacional/playoffs/'],
             ['Playoffs · LFA', 'Semifinales y Tazón México', 'playoffs final semifinal tazon mexico postemporada lfa', '/lfa/playoffs/'],
             ['Conferencia Nacional', 'Tabla y juegos', 'nacional conferencia nacional ascenso', '/nacional/']]
    PAGES += [[T['n'], f"Equipo · {T['conf']}", 'equipo roster calendario ' + T['n'], T['url'] if T['url'].endswith('/') else T['roster']] for T in teams]
    PAGES += [[f"Roster {T['n']}", f"Jugadores · {T['conf']}", 'roster jugadores plantel ' + T['n'], T['roster']] for T in teams]
    body += ('<script>const J=' + json.dumps(idx, ensure_ascii=False) + ';const PG=' + json.dumps(PAGES, ensure_ascii=False) + ''';
const nz=s=>String(s).normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();
const q=document.getElementById('q'),res=document.getElementById('res');let SM=null;const ldSM=()=>SM||(SM=fetch('/buscar.json').then(r=>r.ok?r.json():[]).catch(()=>[]).then(d=>{PG.push(...d);q.dispatchEvent(new Event('input'))}));
const Q0=new URLSearchParams(location.search);if(Q0.has('q')||Q0.has('buscar'))ldSM();if(Q0.has('q')){q.value=Q0.get('q');setTimeout(()=>q.dispatchEvent(new Event('input')))}if(Q0.has('q')||Q0.has('buscar')){q.focus();q.scrollIntoView({block:'center'})}
q.addEventListener('input',()=>{const t=nz(q.value.trim());if(t.length<2){res.innerHTML='';return}ldSM();
const ws=t.split(/\\s+/);const m=J.filter(j=>{const s=nz(j[0]+' '+j[1]+' '+j[2]+' #'+j[3]);return ws.every(w=>s.includes(w))}).slice(0,30);
const rk=x=>(ws.every(w=>nz(x[0]).includes(w))?0:1)+(/\\/juegos\\/|\\/historia\\/\\d/.test(x[3])?2:0);
const seen=new Set(),pg=PG.filter(x=>{const s=nz(x[0]+' '+x[1]+' '+x[2]);if(!ws.every(w=>s.includes(w))||seen.has(x[3]))return false;seen.add(x[3]);return true}).map((x,i)=>[rk(x),i,x]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]).map(z=>z[2]).slice(0,8);
const soon=/juvenil/.test(t)?'<p class="gm-meta" style="margin:6px 0">Juvenil: próximamente en el sitio.</p>':'';
res.innerHTML=soon+pg.map(x=>`<a href="${x[3]}" class="pgr"><span class="n">→</span><span>${x[0]}<small>${x[1]}</small></span><small>Sección</small></a>`).join('')+m.map(j=>`<a href="${j[4]}"><span class="n">${j[3]}</span><span>${j[0].replace(/</g,'&lt;')}<small>${j[1]}</small></span><small>${j[2]}</small></a>`).join('')||'<p class="gm-meta">Sin resultados.</p>'});</script>''')
    return '/jugadores/', G.page(f'Jugadores de la Liga Mayor ONEFA {YEAR}: perfiles, estatura, peso y estadísticas | Liga Mayor Unofficial',
                                 f'Busca a cualquier jugador de los 14 Grandes y la Conferencia Nacional {YEAR}: número, posición, edad, estatura, peso y estadísticas.', '/jugadores/', CSS + body, [ld_b])


# ---------------------------------------------------------------- tablas de roster en las páginas de equipo
def patch_team_pages(P):
    n = 0
    for k, s in G.SLUG.items():
        fp = os.path.join(SITE, 'equipos', s, 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        ps = [p for p in P if p['liga'] == '14G' and p['team'] == k and not p.get('ex')]
        rows = ''
        for p in ps:
            age, ht, w = phys(p)
            rows += f'<tr><td class="pos num">{p["n"]}</td><td class="team"><a href="{p["url"]}">{e(p["name"])}</a></td><td><span class="abbr">{e(p["pos"] or "—")}</span></td><td class="num">{age or ""}</td><td class="num">{ht or ""}</td><td class="num">{w or ""}</td></tr>'
        tbl = f'<table class="roster"><thead><tr><th>#</th><th>Nombre</th><th>Pos.</th><th>Edad</th><th>Est.</th><th>Peso</th></tr></thead><tbody>{rows}</tbody></table>'
        new = re.sub(r'<table class="roster">.*?</table>', lambda m: tbl, h, count=1, flags=re.S)
        new = new.replace('table.roster th:nth-child(3),table.roster td:nth-child(3){text-align:right}',
                          'table.roster th:nth-child(n+3),table.roster td:nth-child(n+3){text-align:right}table.roster td.team a{color:inherit}')
        new = new.replace('href="/jugadores/' + s + '/"', 'href="/equipos/' + s + '/roster/"')
        if '/equipos/' + s + '/roster/' not in new.split('<table class="roster">')[1]:
            new = new.replace('</table></div></details>', '</table></div><p class="credit" style="margin-top:6px"><a href="/equipos/' + s + '/roster/">Ver perfiles de los jugadores →</a> Edad, estatura y peso: rosters publicados por los equipos.</p></details>', 1)
        if new != h:
            open(fp, 'w', encoding='utf-8').write(new)
            n += 1
    return n


def main():
    local = None
    if '--local' in sys.argv:
        local = sys.argv[sys.argv.index('--local') + 1]
    fis = list(csv.DictReader(open(os.path.join(DATA, 'fisico_2026.csv'), encoding='utf-8')))
    hp = os.path.join(DATA, 'historial_jugadores.csv')
    hist = list(csv.DictReader(open(hp, encoding='utf-8'))) if os.path.exists(hp) else []
    hist = [r for r in hist if r['Temporada'] != str(YEAR)]
    P = build_players(fis)
    rows, stars = stats(local, P)
    if '--guardar' in sys.argv and rows:
        with open(hp, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, HIST_COLS)
            w.writeheader()
            w.writerows(hist + rows)
        print(f'Temporada {YEAR} guardada en el historial ({len(rows)} renglones).')
    assign_urls(P)
    assign_ids(P)
    import mexfba as MX
    print('MexFBA: temporadas anteriores en', MX.attach(P, YEAR), 'perfiles')
    extra = attach(P, rows, stars, hist)
    extra += anot_players(P, local)
    print(f"FBA (Modo Blitz): {attach_mb(P, load_mb())} renglones ligados a un perfil")
    cc = load_cc()
    print(f"Cover Cero: {attach_cc(P, cc)}/{len(cc)} renglones ligados a un perfil")
    mx26 = MX.current_rows(YEAR)   # MexFBA 2026: solo llena lo que FBA y Cover Cero no tienen (y es la fuente de la Nacional)
    for p in P:
        p['mx26'] = mx_cc(mx26.get(id(p)))
    print('MexFBA 2026: perfiles con datos', sum(1 for p in P if p['mx26']))
    if os.environ.get('LMU_AUDIT'):   # auditoría de fuentes 2026 (no cambia el sitio)
        import json as _j
        mx26 = MX.current_rows(YEAR)
        json.dump([{'liga': p['liga'], 'team': p['team'], 'n': p['n'], 'name': p['name'], 'pos': p.get('pos'), 'url': p.get('url'),
                    'mb': p.get('mb') or {}, 'cc': p.get('cc') or {}, 'fba': (p['seasons'].get(str(YEAR)) or {}).get('cats', {}),
                    'mx': mx26.get(id(p), {})} for p in P] + [{'_sin': mx26.get('_sin', [])}], open(os.environ['LMU_AUDIT'], 'w', encoding='utf-8'), ensure_ascii=False, default=str)
    assign_urls(P)
    print(f'IDs de jugadores: {assign_ids(P)} nuevos')
    # nombre corto (tabla de estadísticas en celular): regla automática + correcciones a mano de la pestaña Nombres_cortos
    try:
        nr, nc = G.rows_of(G.fetch('ncortos', local))
    except Exception:
        nr, nc = [], {}
    man = {r[nc['id']].strip(): r[nc['nombre corto']].strip() for r in nr if 'id' in nc and 'nombre corto' in nc and len(r) > max(nc['id'], nc['nombre corto']) and r[nc['nombre corto']].strip()}
    for p in P:
        p['short'] = G.nombre_corto(p['name'], man.get(p.get('id', '')))
    write_registry(P)
    pu = {f"{p['team']}|{p['n']}|{slug(p['name'])}": p['url'] for p in P if p['liga'] == '14G' and p['n'] is not None}
    for hp_ in ('index.html',):
        fp_ = os.path.join(SITE, hp_)
        h_ = open(fp_, encoding='utf-8').read()
        h2_ = re.sub(r'const PU=\{.*?\};\n', '', h_, flags=re.S).replace('const pSlug=', 'const PU=' + json.dumps(pu, ensure_ascii=False, separators=(',', ':')) + ';\nconst pSlug=', 1)
        if h2_ != h_:
            open(fp_, 'w', encoding='utf-8').write(h2_)
    LES = EX.load_les(local)
    EX.apply_les(P, LES)
    EX.build_xs(P)
    EX.load_draft(P)
    L = EX.team_leaders(P)
    # "jugador a seguir" = líder del equipo en FBA Stats (ya no se escribe a mano en la pestaña Jugadores)
    for p in P:
        if p['liga'] == '14G':
            p['star'] = ''
    for lst in L.values():
        for x in lst:
            x['p']['star'] = (x['p']['star'] + ' · ' if x['p']['star'] else '') + x['line']
    out = []
    redir = []
    for p in P:
        out.append((p['url'], G.write(p['url'], player_page(p, P))))
        for a in p.get('antes', []):
            fp_ = os.path.join(SITE, a.strip('/'), 'index.html')
            os.makedirs(os.path.dirname(fp_), exist_ok=True)
            txt = EX.REDIRECT.format(u=URL + p['url'])
            if not os.path.exists(fp_) or open(fp_, encoding='utf-8').read() != txt:
                open(fp_, 'w', encoding='utf-8').write(txt)
            redir.append(a)
    teams = []
    for key in dict.fromkeys((p['liga'], p['team']) for p in P):
        T = team(*key)
        teams.append(T)
        path, h = team_list_page(T, [p for p in P if (p['liga'], p['team']) == key and not p.get('ex')])
        out.append((path, G.write(path, h)))
        old_r = f"/jugadores/{T['slug']}/"
        if path != old_r:  # el roster se mudó a la página del equipo: la dirección vieja redirige
            fp_ = os.path.join(SITE, old_r.strip('/'), 'index.html')
            os.makedirs(os.path.dirname(fp_), exist_ok=True)
            txt = EX.REDIRECT.format(u=URL + path)
            if not os.path.exists(fp_) or open(fp_, encoding='utf-8').read() != txt:
                open(fp_, 'w', encoding='utf-8').write(txt)
            redir.append(old_r)
    teams.sort(key=lambda T: (T['conf'] != '14 Grandes', slug(T['n'])))
    path, h = index_page(P, teams)
    out.append((path, G.write(path, h)))
    out += EX.pages(P, sys.modules[__name__], local)
    # limpiar perfiles que ya no existen
    keep = {u for u, _ in out} | set(redir)
    root = os.path.join(SITE, 'jugadores')
    for d, _, files in os.walk(root, topdown=False):
        rel = '/' + os.path.relpath(d, SITE).replace(os.sep, '/') + '/'
        if 'index.html' in files and rel not in keep:
            os.remove(os.path.join(d, 'index.html'))
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
    nac = sorted({(p['team'], '' if p['n'] is None else str(p['n']), p['name'], p['pos']) for p in P if p['liga'] == 'NAC' and not p.get('fis') and not p.get('ex')})
    with open(NACP_FILE, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Equipo', 'Numero', 'Jugador', 'Pos'])
        w.writerows(nac)
    # datos físicos para el roster desplegable de la portada
    dj = {}
    for p in P:
        if p['liga'] != '14G':
            continue
        age, h, w = phys(p)
        if age or h or w:
            dj.setdefault(p['team'], {})[f"{p['n']}|{slug(p['name'])}"] = [int(age) if age else None, h, int(w) if w else None]
    jp = os.path.join(SITE, 'jugadores', 'datos.json')
    js = json.dumps(dj, ensure_ascii=False, separators=(',', ':'))
    if not os.path.exists(jp) or open(jp, encoding='utf-8').read() != js:
        open(jp, 'w', encoding='utf-8').write(js)
    nt = patch_team_pages(P)
    import mexfba as MX
    print('MexFBA: equipos con estadísticas por temporada', MX.patch_teams(SITE, G.SLUG, G.NSLUG, YEAR))
    import temporadas as TPS   # página de cada temporada anterior e historia completa de cada equipo
    tps = TPS.onefa(G, SITE, YEAR, CSS)
    out += tps
    print('Temporadas e historia de equipos ONEFA:', len(tps), 'páginas')
    print('líderes por equipo (FBA):', sum(len(v) for v in L.values()), '· portada:', EX.patch_home(L, LES, P), '· fichas:', EX.patch_team_stars(L), '· partidos:', EX.patch_game_pages(L), '· lesiones:', len(LES))
    # sitemap
    sp = os.path.join(SITE, 'sitemap.xml')
    sm = open(sp, encoding='utf-8').read()
    mine = {URL + u for u, _ in out}
    urls = [u for u in re.findall(r'<url>.*?</url>', sm, re.S) if '/jugadores/' not in u and re.search(r'<loc>([^<]+)</loc>', u).group(1) not in mine and '/prospectos-' + str(YEAR) + '/nacional/' not in u]
    old = {m.group(1): m.group(2) for m in re.finditer(r'<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>', sm)}
    today = datetime.date.today().isoformat()
    for u, ch in out:
        loc = URL + u
        urls.append(f'<url><loc>{loc}</loc><lastmod>{today if ch or loc not in old else old[loc]}</lastmod></url>')
    new = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(urls) + '\n</urlset>\n'
    if new != sm:
        open(sp, 'w', encoding='utf-8').write(new)
    print(f'{len(P)} jugadores ({len(extra)} de la Nacional sin roster), {sum(c for _, c in out)} páginas cambiaron, {nt} páginas de equipo actualizadas')
    # avatares que ya no usa ninguna página: se borran (la copia de las versiones viejas está guardada fuera del sitio)
    used = set()
    for d, _, files in os.walk(SITE):
        for f in files:
            if f.endswith(('.html', '.json')):
                used.update(re.findall(r'/img/(?:av|mv)/[0-9a-f]+\.png', open(os.path.join(d, f), encoding='utf-8', errors='ignore').read()))
    gone = 0
    for sub in ('av', 'mv'):
        dd = os.path.join(SITE, 'img', sub)
        for f in os.listdir(dd) if os.path.isdir(dd) else []:
            if f'/img/{sub}/{f}' not in used:
                os.remove(os.path.join(dd, f)); gone += 1
    print('avatares sin uso borrados:', gone)


if __name__ == '__main__':
    main()
