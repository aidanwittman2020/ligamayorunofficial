#!/usr/bin/env python3
"""Genera páginas estáticas de cada partido y de cada semana a partir del Google Sheet.

Uso:  python3 build/generate.py            (descarga la hoja publicada)
      python3 build/generate.py --local DIR (lee juegos.csv, anotaciones.csv, canales.csv de DIR)

Escribe en site/juegos/... y actualiza site/sitemap.xml. Si la hoja no se puede leer,
no toca nada (la página sigue como estaba).
"""
import csv, io, json, os, re, sys, html, unicodedata, urllib.request, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
URL = 'https://ligamayorunofficial.com'
import temporada as _TEMP
YEAR = _TEMP.ONEFA   # build/data/temporada.json
PUB = 'https://docs.google.com/spreadsheets/d/e/2PACX-1vQNVclYf7g5WHDSejO-E_1xVXBF-KC__RWAbeSLafpfFK-5fxjCE2JegKDDBVnqalEEV97cBnF1PMzU/pub?gid={}&single=true&output=csv'
GID = {'estadios': 1600000003, 'pdetalle': 1600000002, 'ncortos': 1600000001, 'juegos': 1243915347, 'anotaciones': 1258472465, 'canales': 1868069815, 'ntabla': 1541467341, 'njuegos': 910175980,
       'lideres': 1908116186, 'estrellas': 1355832789, 'tstats': 1066629721, 'lesiones': 777000001}
e = html.escape

# ---------------------------------------------------------------- datos base del sitio
MAIN = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
# Nombres completos de la Nacional (para no confundir Potros ITSON / Potros Salvajes, Lobos ULM / Lobos UAdeC, etc.)
NFULL = {'PAC': 'Pumas Acatlán', 'PSA': 'Potros Salvajes UAEMéx', 'FRA': 'Frailes Tepeyac', 'HAL': 'Halcones UV', 'BUH': 'Búhos Guinda IPN',
         'TSA': 'Toros Salvajes Chapingo', 'PAN': 'Panteras Siglo 21', 'LQR': 'Leones Anáhuac Querétaro', 'TEC': 'Tecos UAG', 'ULM': 'Lobos ULM',
         'UIW': 'Cardinals UIW', 'ASU': 'Red Wolves ASU', 'UAT': 'Correcaminos UAT', 'UCH': 'Águilas UACH', 'ITS': 'Potros ITSON', 'UAC': 'Lobos UAdeC',
         'UCJ': 'Indios UACJ', 'UBC': 'Cimarrones UABC'}
NSLUG = {'PAC': 'pumas-acatlan', 'PSA': 'potros-salvajes', 'FRA': 'frailes-ut', 'HAL': 'halcones-uv', 'BUH': 'buhos-guinda', 'TSA': 'toros-salvajes',
         'PAN': 'panteras-siglo-21', 'LQR': 'leones-queretaro', 'TEC': 'tecos-uag', 'ULM': 'lobos-ulm', 'UIW': 'cardinals-uiw', 'ASU': 'red-wolves-asu',
         'UAT': 'correcaminos-uat', 'UCH': 'aguilas-uach', 'ITS': 'potros-itson', 'UAC': 'lobos-uadec', 'UCJ': 'indios-uacj', 'UBC': 'cimarrones-uabc'}
nteam_path = lambda k: f'/nacional/equipos/{NSLUG[k]}/'
TEAMS = {k: {'n': n, 'f': f, 'g': g} for k, n, f, g in re.findall(r"(\w{3}):\{n:'([^']*)',f:'([^']*)',g:'([^']*)'\}", MAIN)}
NCOL = json.loads(re.search(r'const COL=(\{.*?\});', open(os.path.join(SITE, 'nacional', 'index.html'), encoding='utf-8').read()).group(1))
TCOL = json.loads(re.search(r'const TCOL=(\{.*?\});', MAIN).group(1))
SHORT = dict(re.findall(r"(\w{3}):'([^']*)'", re.search(r'const SHORT=\{(.*?)\};', MAIN).group(1)))
SLUG = json.loads(re.search(r'const SLUG=(\{.*?\});', MAIN).group(1))
INFO = json.loads(re.search(r'const INFO=(\{.*?\});\n', MAIN, re.S).group(1))
import draft_res as DR   # después del Draft LFA, el texto de cada equipo dice quién fue elegido (en vez de «se van al Draft…»)
INFO_TXT0 = {k: v[5] for k, v in INFO.items() if len(v) > 5 and isinstance(v[5], str)}
for _k, _t in INFO_TXT0.items():
    if _k in SLUG:
        INFO[_k][5] = DR.clean(_t, f'/equipos/{SLUG[_k]}/')
CAN = {k: {'tv': tv, 'lk': ''} for k, tv in re.findall(r"(\w{3}):\{tv:'([^']*)'\}", re.search(r'let CAN=\{(.*?)\};', MAIN).group(1))}
PO_NAME = {'CF': 'Cuartos de final', 'SF': 'Semifinal', 'F': 'Final', 'P': 'Juego pendiente'}
WSLUG = {'CF': 'cuartos-de-final', 'SF': 'semifinales', 'F': 'final', 'P': 'pendientes'}
MESES = {'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'ago': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12}
DIAS = {'lun': 'lunes', 'mar': 'martes', 'mie': 'miércoles', 'mié': 'miércoles', 'jue': 'jueves', 'vie': 'viernes', 'sab': 'sábado', 'sáb': 'sábado', 'dom': 'domingo'}

# Plantilla: estilos y encabezado de una página de equipo (ya trae el tema del sitio)
TPL = open(os.path.join(SITE, 'equipos', 'borregos-monterrey', 'index.html'), encoding='utf-8').read()
HEAD_COMMON = TPL[:TPL.find('<title>')]
FONTS = re.search(r'(<link rel="preconnect".*?)(?=<style>)', TPL, re.S)
FONTS = FONTS.group(1) if FONTS else ''
FONTS = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', '', FONTS, flags=re.S)  # los datos estructurados de la plantilla (Borregos Monterrey) no van en las demás páginas
STYLE = re.search(r'<style>.*?</style>', TPL, re.S).group(0)
HEADER = re.search(r'<header class="top">.*?</header>', TPL, re.S).group(0)
FOOT = re.search(r'<footer.*?</footer>', TPL, re.S)
FOOT = FOOT.group(0) if FOOT else ''
# Crédito del pie de página según la liga: una sola definición para todo el sitio (antes decía FBA Stats también en la LFA)
_CRED_ONEFA = 'Resultados y estadísticas: @statistics_football_mx y Uriel González (FBA Stats). <a href="/historia/">Historia y campeones de la Liga Mayor</a>.'
CREDITO = {
    'onefa': ('no está afiliado a la ONEFA ni a ninguna universidad', _CRED_ONEFA),
    'lfa': ('no está afiliado a la LFA ni a la ONEFA', 'Resultados y estadísticas: LFA (stats.lfa.mx). <a href="/lfa/historia/">Historia y campeones de la LFA</a>.'),
    'int': ('no está afiliado a la ONEFA ni a ninguna universidad', 'Fuentes: las que se indican en cada página de la Intermedia. <a href="/intermedia/historia/">Historia de la Intermedia</a>.'),
}


def foot_for(liga):
    """Pie de página con el crédito de la liga (onefa, lfa o int)."""
    a_, c_ = CREDITO.get(liga, CREDITO['onefa'])
    return FOOT.replace(CREDITO['onefa'][0], a_).replace(_CRED_ONEFA, c_)


def liga_of(path):
    return 'lfa' if path.startswith('/lfa/') else 'int' if path.startswith('/intermedia/') else 'onefa'

EXTRA_CSS = '''<style>
.gm-top{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);align-items:center;gap:10px;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:16px 12px;margin-top:6px}
.gm-t{display:grid;justify-items:center;gap:6px;text-align:center;text-decoration:none;color:inherit}
.gm-t img{width:64px;height:64px;image-rendering:pixelated}
.gm-t b{font-family:var(--display);font-weight:700;font-size:var(--fs-20);line-height:1.05;text-transform:uppercase;overflow-wrap:break-word;max-width:100%}@media (max-width:400px){.gm-t b{font-size:var(--fs-16)}.gm-sc{font-size:var(--fs-40)!important;gap:6px!important}.gm-top{gap:6px;padding:14px 8px}}
.gm-t small{font-size:var(--fs-12);color:var(--muted)}
.gm-t.lose{opacity:.55}
.gm-sc{font-family:var(--display);font-weight:800;font-size:var(--fs-40);line-height:1;display:flex;gap:10px;align-items:center;font-variant-numeric:tabular-nums}
.gm-sc span.d{font-size:var(--fs-28);color:var(--muted)}
.gm-st{grid-column:1/-1;text-align:center;font-family:var(--display);font-weight:700;letter-spacing:.06em;text-transform:uppercase;font-size:var(--fs-14);color:var(--muted)}
.gm-st.live{color:#E5383B}
.gm-h1{font-family:var(--display);font-weight:800;font-size:var(--fs-40);line-height:1.02;text-transform:uppercase;margin:4px 0 2px;text-wrap:balance}
.gm-meta{color:var(--muted);font-size:var(--fs-14);margin:0 0 12px}
.wlist{display:grid;gap:8px}
.wg{display:grid;grid-template-columns:1fr auto;gap:4px 10px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:10px 12px;text-decoration:none;color:inherit}
.wg:hover{border-color:var(--accent)}
.wg .r{display:flex;align-items:center;gap:8px;font-weight:600}
.wg .r img{width:26px;height:26px;image-rendering:pixelated}
.wg .r.l{opacity:.55}
.wg .s{font-family:var(--display);font-weight:800;font-size:var(--fs-20);text-align:right;font-variant-numeric:tabular-nums}
.wg .m{grid-column:1/-1;font-size:var(--fs-12);color:var(--muted);font-family:var(--display);letter-spacing:.05em;text-transform:uppercase}
.wnav{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0}
.wnav a{font-family:var(--display);font-weight:700;font-size:var(--fs-14);letter-spacing:.04em;text-transform:uppercase;text-decoration:none;padding:6px 10px;border:1px solid var(--line);border-radius:4px;color:var(--ink);background:var(--surface)}
.wnav a.on{background:var(--accent);border-color:var(--accent);color:#fff}
.qs{width:100%;border-collapse:collapse;background:var(--surface);border:1px solid var(--line);border-radius:4px;overflow:hidden;font-variant-numeric:tabular-nums}
.qs th,.qs td{padding:8px 6px;text-align:center;border-bottom:1px solid var(--line);font-size:var(--fs-14)}
.qs th{font-family:var(--display);font-size:var(--fs-12);letter-spacing:.05em;text-transform:uppercase;color:var(--muted);font-weight:700}
.qs td:first-child,.qs th:first-child{text-align:left;padding-left:12px}
.qs tr:last-child td{border-bottom:0}.qs .tot{font-weight:700}
.plays{display:grid;gap:6px}
.plays .qh{font-family:var(--display);font-weight:700;font-size:var(--fs-14);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-top:6px}
.plays .pl{display:grid;grid-template-columns:auto 1fr auto;gap:10px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:8px 10px;font-size:var(--fs-14)}
.plays .pl img{width:26px;height:26px;image-rendering:pixelated}
.plays .pl b{display:block;font-size:var(--fs-14)}
.plays .rs{font-family:var(--display);font-weight:800;font-size:var(--fs-20)}
.wb2{display:flex;justify-content:space-between;align-items:center;gap:10px;background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:4px;padding:12px;margin-top:12px}
.wb2 span{display:block;font-family:var(--display);font-size:var(--fs-12);letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.wb2 a{background:var(--accent);color:#fff;text-decoration:none;font-family:var(--display);font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:9px 14px;border-radius:4px;white-space:nowrap}
.more{display:grid;gap:6px;margin-top:8px}
.more a{color:var(--ink)}
</style>'''


def norm(x):
    return unicodedata.normalize('NFD', str(x or '').strip().lower()).encode('ascii', 'ignore').decode()


# Singular cuando el número es 1 («1 sack», «1 tackle», «1 recepción»…), en todo el texto del sitio y en las imágenes.
SING = {'sacks': 'sack', 'tackles': 'tackle', 'tackleadas': 'tackleada', 'recepciones': 'recepción', 'intercepciones': 'intercepción',
        'acarreos': 'acarreo', 'selecciones': 'selección', 'jugadores': 'jugador', 'elegidos': 'elegido', 'anotaciones': 'anotación',
        'touchdowns': 'touchdown', 'victorias': 'victoria', 'derrotas': 'derrota', 'partidos': 'partido', 'juegos': 'juego', 'yardas': 'yarda',
        'puntos': 'punto', 'goles': 'gol', 'regresos': 'regreso', 'fumbles': 'fumble', 'equipos': 'equipo', 'declarados': 'declarado'}
_SING_RE = re.compile(r'(?<![\d.,])\b1(\s|&nbsp;)(' + '|'.join(SING) + r')\b', re.I)


def sing(text):
    return _SING_RE.sub(lambda m: '1' + m.group(1) + (SING[m.group(2).lower()].capitalize() if m.group(2)[0].isupper() else SING[m.group(2).lower()]), text)


class SingDraw:
    """ImageDraw que escribe en singular cuando toca (para las imágenes de compartir)."""
    def __init__(self, d):
        self._d = d

    def __getattr__(self, k):
        return getattr(self._d, k)

    def text(self, xy, t, *a, **k):
        return self._d.text(xy, sing(t) if isinstance(t, str) else t, *a, **k)


# Catálogo único de posiciones para filtros, agrupaciones y «Otros … de …». En el perfil se sigue viendo la posición original.
POS_CAT = {'DE': 'DL', 'DT': 'DL', 'NT': 'DL', 'DL': 'DL', 'SS': 'S', 'FS': 'S', 'S': 'S', 'OT': 'OL', 'OG': 'OL', 'C': 'OL', 'G': 'OL', 'T': 'OL', 'OL': 'OL',
           'ILB': 'LB', 'OLB': 'LB', 'MLB': 'LB', 'LB': 'LB', 'HB': 'RB', 'TB': 'RB', 'RB': 'RB', 'PB': 'TE', 'H': 'TE', 'TE': 'TE', 'SE': 'WR', 'FL': 'WR', 'WR': 'WR',
           'CB': 'CB', 'DB': 'DB', 'QB': 'QB', 'FB': 'FB', 'K': 'K', 'PK': 'K', 'P': 'P', 'LS': 'LS'}


def pos_cat(pos):
    p_ = (pos or '').strip().upper()
    return POS_CAT.get(p_, p_)


PARTICULAS = {'de', 'del', 'la', 'las', 'los', 'san', 'mc', 'y', 'da', 'di', 'van', 'von', 'le'}


def unidades_nombre(name):
    """Palabras del nombre, con las partículas pegadas a la palabra siguiente: «Issac Zacarías De La Rosa» → [Issac, Zacarías, De La Rosa]."""
    out, buf = [], []
    for w in str(name).split():
        buf.append(w)
        if w.lower() not in PARTICULAS:
            out.append(' '.join(buf))
            buf = []
    if buf:
        out.append(' '.join(buf))
    return out


def nombre_corto(name, manual=None):
    """«J. Chaib»: inicial + primer apellido (la penúltima unidad del nombre). Con 2 unidades o menos, el nombre completo.
    manual: lo que diga la pestaña Nombres_cortos de la hoja para ese jugador (gana siempre)."""
    if manual:
        return manual
    u = unidades_nombre(name)
    return name if len(u) < 3 else u[0][0] + '. ' + u[-2]


def fetch(name, local):
    if local:
        p = os.path.join(local, name + '.csv')
        return open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    req = urllib.request.Request(PUB.format(GID[name]), headers={'User-Agent': 'ligamayorunofficial-build'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


_EST = None


def estadio(name):
    """Un solo nombre por estadio en todo el sitio: pestaña Estadios de la hoja (Estadio + alias)."""
    global _EST
    if _EST is None:
        _EST = {}
        try:
            for r in csv.DictReader(io.StringIO(fetch('estadios', LOCAL_DIR))):
                k = (r.get('Estadio') or '').strip()
                if k:
                    for a in [k] + [(x or '').strip() for x in (r.get('Alias (separados por ;)') or '').split(';')]:
                        if a:
                            _EST[_nz(a)] = k
        except Exception as ex:
            print('aviso estadios:', ex)
    n = (name or '').strip()
    return _EST.get(_nz(n), n) if n else n


def estadio_lugar(txt):
    """«Estadio Olímpico UACH, Chih.» -> «Estadio Olímpico Universitario UACH, Chih.» (la Nacional trae el estado al final)."""
    if not txt:
        return txt
    m = re.match(r'(.*?)(, [^,]{2,12})$', txt)
    return (estadio(m.group(1)) + m.group(2)) if m and estadio(m.group(1)) != m.group(1) else estadio(txt)


def es_video(u):
    """¿El enlace es el video de ese partido (y no la página o el canal)? Si no, el botón dice «Ir al canal»."""
    return bool(re.search(r'youtube\.com/(?:watch|live/|shorts/)|youtu\.be/|facebook\.com/(?:[^/]+/videos/|watch|reel/)|fb\.watch/|twitch\.tv/videos/|tiktok\.com/@[^/]+/video/', u or ''))


def lbl_tx(fin, u):
    return ('Ver repetición' if es_video(u) else 'Ir al canal') if fin else 'Ver partido'


def rows_of(text):
    R = [r for r in csv.reader(io.StringIO(text)) if any(x.strip() for x in r)]
    if not R:
        return [], {}
    H = [norm(h) for h in R[0]]
    return R[1:], {h: i for i, h in enumerate(H)}


def num(x):
    x = str(x or '').strip()
    try:
        return int(float(x))
    except ValueError:
        return None


def parse_date(d, t, home):
    m = re.search(r'(\d{1,2})\s+([a-záéíóú]{3})', norm(d))
    if not m or m.group(2) not in MESES:
        return None
    hh, mm = 12, 0
    tm = re.match(r'(\d{1,2}):(\d{2})', str(t).strip())
    if tm:
        hh, mm = int(tm.group(1)), int(tm.group(2))
    dt = datetime.datetime(YEAR, MESES[m.group(2)], int(m.group(1)), hh, mm)
    off = '-06:00'
    if home == 'CET':  # Baja California
        off = '-07:00' if dt < datetime.datetime(YEAR, 11, 1, 2) else '-08:00'
    return dt.strftime('%Y-%m-%dT%H:%M:00') + off


def long_date(d):
    m = re.match(r'\s*([a-záéíóú]{3})\w*\s+(\d{1,2})\s+([a-záéíóú]{3})', norm(d))
    if not m:
        return d
    mes = ['', 'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'][MESES.get(m.group(3), 0)]
    return f"{DIAS.get(m.group(1), m.group(1)).capitalize()} {int(m.group(2))} de {mes}"


def wk_label(w):
    return PO_NAME.get(w) or f'Semana {w}'


def crumb_wl(w):
    return {'P': 'Pendientes', 'CF': 'Cuartos', 'SF': 'Semifinales', 'F': 'Final'}.get(w, f'Semana {w}')


def more_wl(w):
    return {'P': 'Todos los juegos pendientes', 'CF': 'Todos los cuartos de final', 'SF': 'Todas las semifinales', 'F': 'La final'}.get(w, f'Todos los partidos de la semana {w}')


def wk_slug(w):
    return WSLUG.get(w) or f'semana-{w}'


def game_path(g):
    return f"/juegos/{YEAR}/{wk_slug(g['w'])}/{SLUG[g['a']]}-vs-{SLUG[g['h']]}/"


def badge(k, size=64):
    return f'<img src="/img/{k}.png" alt="Escudo de {e(TEAMS[k]["n"])}" width="{size}" height="{size}">'


def crumbs(items):
    """items: [(name, path or None)] — el último es la página actual."""
    parts = []
    for i, (n, p) in enumerate(items):
        if p and i < len(items) - 1:
            parts.append(f'<a href="{p}">{e(n)}</a>')
        else:
            parts.append(f'<span class="cur" aria-current="page">{e(n)}</span>')
    nav = '<nav class="crumbs" aria-label="Ruta">' + '<span class="sep" aria-hidden="true">/</span>'.join(parts) + '</nav>'
    ld = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, **({'item': URL + p} if p else {})} for i, (n, p) in enumerate(items)]}
    return nav, ld


def page(title, desc, path, body, ld_list, og_type='website', og_img=None):
    if 'Unofficial' not in title:   # mismo formato de título en todo el sitio
        title = f'{title} | Liga Mayor Unofficial'
    lds = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in ld_list)
    return f'''{HEAD_COMMON}<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{URL}{path}">
<meta name="theme-color" content="#111412">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/icons/favicon-48.png">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<meta property="og:type" content="{og_type}"><meta property="og:locale" content="es_MX"><meta property="og:site_name" content="Liga Mayor Unofficial">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{URL}{path}"><meta property="og:image" content="{URL}{og_img or '/og.png'}"><meta property="og:image:secure_url" content="{URL}{og_img or '/og.png'}"><meta property="og:image:type" content="image/png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{URL}{og_img or '/og.png'}">
{lds}{FONTS}{STYLE}
{EXTRA_CSS}
<style>@view-transition{{navigation:auto}}::view-transition-old(root),::view-transition-new(root){{animation-duration:.14s}}header.top{{view-transition-name:top}}</style><script type="speculationrules">{{"prerender":[{{"where":{{"and":[{{"href_matches":"/*"}},{{"not":{{"href_matches":"/*.json"}}}}]}},"eagerness":"moderate"}}]}}</script>
</head>
<body>
{HEADER}
<main class="wrap">
{body}
</main>
{foot_for(liga_of(path))}
<script>if("serviceWorker" in navigator)addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{{}}));</script>
</body></html>
'''


# ---------------------------------------------------------------- lectura de la hoja
def load(local):
    jr, jc = rows_of(fetch('juegos', local))
    need = ['semana', 'fecha', 'hora', 'visitante', 'pts visitante', 'pts local', 'local', 'estado']
    if not jr or any(n not in jc for n in need):
        raise SystemExit('No se pudo leer la pestaña Juegos; no se cambia nada.')
    v = lambda r, n: (r[jc[n]] if n in jc and jc[n] < len(r) else '').strip()
    G = []
    for r in jr:
        a, h = v(r, 'visitante').upper(), v(r, 'local').upper()
        if a not in TEAMS or h not in TEAMS:
            continue
        st = norm(v(r, 'estado'))
        A, H = num(v(r, 'pts visitante')), num(v(r, 'pts local'))
        fin = st == 'final' and A is not None and H is not None
        G.append({'w': v(r, 'semana').upper(), 'd': v(r, 'fecha'), 't': v(r, 'hora')[:5], 'a': a, 'h': h,
                  'as': A if fin else None, 'hs': H if fin else None, 'fin': fin, 'live': st == 'en vivo',
                  'det': v(r, 'detalle'), 'tv': v(r, 'transmision'), 'lk': v(r, 'link'), 'ya': num(v(r, 'yds visitante')), 'yh': num(v(r, 'yds local')),
                  'st': {k: (num(v(r, c + ' visitante')), num(v(r, c + ' local'))) for k, c in GSTAT_COLS}})
    try:
        cr, cc = rows_of(fetch('canales', local))
        for r in cr:
            k = (r[cc.get('equipo', 0)] if cc.get('equipo', 0) < len(r) else '').strip().upper()
            if k in TEAMS and 'transmision' in cc:
                CAN[k] = {'tv': r[cc['transmision']].strip(), 'lk': r[cc['link']].strip() if 'link' in cc and cc['link'] < len(r) else ''}
    except Exception:
        pass
    PL = {}
    try:
        ar, ac = rows_of(fetch('anotaciones', local))
        av = lambda r, n: (r[ac[n]] if n in ac and ac[n] < len(r) else '').strip()
        for r in ar:
            t, k = av(r, 'equipo').upper(), norm(av(r, 'tipo'))
            if t not in TEAMS or not k:
                continue
            qs = av(r, 'cuarto').upper()
            q = 9 if qs in ('', '?') else 5 if qs in ('TE', 'OT') else num(qs)
            if not q or not (1 <= q <= 5 or q == 9):
                continue
            x = norm(av(r, 'extra'))
            pts = 6 if k.startswith('td') else 3 if k == 'fg' else 2 if k == 'safety' else 0
            pts += (1 if x == 'pat bueno' else 2 if x == '2 pts bueno' else 0) if k.startswith('td') else 0
            key = (av(r, 'semana').upper(), av(r, 'visitante').upper(), av(r, 'local').upper())
            PL.setdefault(key, []).append({'q': q, 't': t, 'k': k, 'j': ' '.join(av(r, 'jugador').split()) or 'Sin nombre en la crónica', 'p': ' '.join(av(r, 'pase de').split()), 'y': av(r, 'yardas'), 'x': x, 'pts': pts, 'id': av(r, 'id jugador')})
    except Exception:
        pass
    # Un partido reprogramado que ya se jugó vuelve al lugar de su semana original (S5) con la nota «reprogramado»;
    # w0 guarda la semana de la hoja ('P') para la portada, que lee la hoja en vivo.
    for g in G:
        if g['w'] == 'P' and g['fin']:
            g['w0'], g['w'], g['rep'] = 'P', PEND_FROM, True
            if ('P', g['a'], g['h']) in PL:
                PL[(PEND_FROM, g['a'], g['h'])] = PL.pop(('P', g['a'], g['h']))
    return G, PL


REC = {}   # (liga, clave) -> récord de la temporada regular; lo usan las imágenes para compartir de los coaches


def standings(G):
    S = {k: {'w': 0, 'l': 0} for k in TEAMS}
    for g in G:
        if g['fin'] and g['w'] not in ('CF', 'SF', 'F'):
            win, lose = (g['a'], g['h']) if g['as'] > g['hs'] else (g['h'], g['a'])
            S[win]['w'] += 1
            S[lose]['l'] += 1
    return S


def watch(g):
    d = CAN.get(g['h'], {})
    tv = g['tv'] or d.get('tv', '')
    lk = g['lk'] or ('' if g['tv'] else d.get('lk', ''))
    return tv, (lk if re.match(r'https?://', lk or '') else '')


_REG = None


def reg_url(pid):
    """ID de jugador (columna 'ID jugador' de Anotaciones) -> ruta de su perfil, según /jugadores/registro.csv."""
    global _REG
    if _REG is None:
        _REG = {}
        fp = os.path.join(SITE, 'jugadores', 'registro.csv')
        if os.path.exists(fp):
            for r in csv.DictReader(open(fp, encoding='utf-8')):
                _REG[r['ID']] = re.sub(r'^https?://[^/]+', '', r.get('Perfil') or '')
    return _REG.get(pid or '', '')


_ROST = None


def _nz(x):
    return unicodedata.normalize('NFD', str(x or '')).encode('ascii', 'ignore').decode().lower()


def find_player(team, name, pid=None):
    """Nombre como viene en la crónica («M.Martos», «Angel Alvarado») -> (nombre del sitio, perfil). Busca en el roster de ese equipo:
    cada palabra debe estar en el nombre del sitio (sin acentos) y una inicial («M.») vale por el primer nombre. Si no hay un solo candidato, se deja como viene."""
    global _ROST
    if _ROST is None:
        _ROST = {}
        fp = os.path.join(SITE, 'jugadores', 'registro.csv')
        if os.path.exists(fp):
            for r in csv.DictReader(open(fp, encoding='utf-8')):
                _ROST.setdefault(r.get('Equipo', ''), []).append((r.get('Jugador', ''), re.sub(r'^https?://[^/]+', '', r.get('Perfil') or ''), r['ID']))
    if pid:
        for L in _ROST.values():
            for n_, u_, i_ in L:
                if i_ == pid:
                    return n_, u_
    raw = re.sub(r'\.(?=\S)', '. ', str(name or '')).strip()
    toks = [t for t in re.split(r'\s+', _nz(raw)) if t]
    if not toks or raw.lower().startswith('sin nombre'):
        return raw, ''
    cand = []
    for n_, u_, i_ in _ROST.get(team, []):
        w = _nz(n_).split()
        ok = True
        for i, t in enumerate(toks):
            if t.endswith('.') and len(t) <= 3:
                if not (w and w[0].startswith(t[:-1])):
                    ok = False
            elif t not in w:
                ok = False
        if ok or (len(w) >= 2 and all(x in toks for x in w)):   # o al revés: la crónica trae el nombre más largo que el roster
            cand.append((n_, u_))
    return cand[0] if len(cand) == 1 else (raw, '')


def play_text(p):
    yd = f"{p['y']} yd" if p['y'] else ''
    nm_, u = find_player(p.get('t'), p['j'], p.get('id'))
    J = e(nm_)
    if u and J:
        J = f'<a href="{u}" style="color:inherit">{J}</a>'
    if p.get('p'):
        pn_, pu_ = find_player(p.get('t'), p['p'])
        p = dict(p, p=pn_, pu=pu_)
    k = p['k']
    if k == 'td pase':
        pas = f'<a href="{p["pu"]}" style="color:inherit">{e(p["p"])}</a>' if p.get('pu') else e(p['p'])
        return 'Touchdown · pase', (J or 'TD') + (f", pase{' de ' + yd if yd else ''} de {pas}" if p['p'] else (f', pase de {yd}' if yd else ''))
    if k == 'td carrera':
        return 'Touchdown · carrera', (J or 'TD') + (f', carrera de {yd}' if yd else '')
    if k == 'td defensivo':
        return 'Touchdown · defensa', (J or 'TD defensivo') + (f', {yd}' if yd else '')
    if k == 'td regreso':
        return 'Touchdown · regreso', (J or 'TD') + (f', regreso de {yd}' if yd else '')
    if k == 'fg':
        return 'Gol de campo', (J or 'FG') + (f', {yd}' if yd else '')
    if k == 'safety':
        return 'Safety', J or 'Safety'
    if k == 'td':
        return 'Touchdown', J or 'TD'
    return e(p['k']), J


QS_INCOMPLETO = '<p class="gm-meta">Marcador por cuarto incompleto en las fuentes.</p>'


def detail_html(g, P, bfn=None, nm=None, Qd=None):
    bfn = bfn or badge
    nm0 = nm
    nm = nm or (lambda k: SHORT.get(k, k))
    if not P:
        return ''
    nQ = max(4, max([p['q'] for p in P if p['q'] <= 5] or [4]))
    Q = {g['a']: [0] * (nQ + 1), g['h']: [0] * (nQ + 1)}
    for p in P:
        if p['t'] in Q and p['q'] <= 5:
            Q[p['t']][p['q']] += p['pts']
    tot = {k: (g['as'] if k == g['a'] else g['hs']) if g['fin'] else sum(Q[k]) for k in Q}
    cols = range(1, nQ + 1)
    full_ = nm if nm0 else (lambda k: TEAMS[k]['n'] if k in TEAMS else nm(k))
    row = lambda k: qs_row(g, k, [Q[k][q] for q in cols], tot[k], bfn, full_)
    if g['fin'] and any(sum(Q[k][q] for q in cols) != tot[k] for k in Q):   # la tabla solo sale si cada fila suma el marcador final
        h = '<h2 style="font-size:var(--fs-28);margin-top:22px">Marcador por cuarto</h2>' + QS_INCOMPLETO
    else:
        h = '<h2 style="font-size:var(--fs-28);margin-top:22px">Marcador por cuarto</h2><table class="qs"><thead><tr><th>Equipo</th>' + ''.join(f'<th>{"TE" if q == 5 else str(q) + "º"}</th>' for q in cols) + f'<th>Total</th></tr></thead><tbody>{row(g["a"])}{row(g["h"])}</tbody></table>'
    h += '<h2 style="font-size:var(--fs-28);margin-top:22px">Anotaciones</h2><div class="plays">'
    ra = rh = 0
    last = 0
    qn = {1: '1er cuarto', 2: '2º cuarto', 3: '3er cuarto', 4: '4º cuarto', 5: 'Tiempo extra', 9: 'Cuarto sin confirmar'}
    ex = {'pat bueno': 'Punto extra bueno', 'pat fallado': 'Punto extra fallado', '2 pts bueno': 'Conversión de 2 buena', '2 pts fallado': 'Conversión de 2 fallada'}
    for p in (list(P) if any(p['q'] == 9 for p in P) else sorted(P, key=lambda p: p['q'])):
        if p['q'] != last:
            h += f'<div class="qh">{qn[p["q"]]}</div>'
            last = p['q']
        if p['t'] == g['a']:
            ra += p['pts']
        else:
            rh += p['pts']
        tt, tx = play_text(p)
        xs = f' · {ex[p["x"]]}' if p['x'] in ex else ''
        h += f'<div class="pl">{bfn(p["t"], 26)}<div><b>{e(nm(p["t"]))} · {tt}</b>{tx}{xs}</div><div class="rs">{ra}-{rh}</div></div>'
    return h + '</div>'


LIVE_JS = '''<script>(function(){const U="__CSV__",A="__A__",H="__H__",W="__W__";
const csv=t=>{const R=[];let r=[],f="",q=false;for(let i=0;i<t.length;i++){const c=t[i];if(q){if(c=='"'){if(t[i+1]=='"'){f+='"';i++}else q=false}else f+=c}else if(c=='"')q=true;else if(c==","){r.push(f);f=""}else if(c=="\\n"||c=="\\r"){if(c=="\\r"&&t[i+1]=="\\n")i++;r.push(f);R.push(r);r=[];f=""}else f+=c}if(f!==""||r.length){r.push(f);R.push(r)}return R};
const nm=x=>String(x||"").trim().toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g,"");
function go(){fetch(U+"&t="+Date.now(),{cache:"no-store"}).then(r=>r.ok?r.text():"").then(t=>{if(!t)return;const R=csv(t).filter(r=>r.some(x=>x.trim()));const Hd=R.shift().map(nm),c=n=>Hd.indexOf(n);
const r=R.find(r=>(r[c("semana")]||"").trim().toUpperCase()===W&&(r[c("visitante")]||"").trim().toUpperCase()===A&&(r[c("local")]||"").trim().toUpperCase()===H);if(!r)return;
const st=nm(r[c("estado")]),a=r[c("pts visitante")].trim(),h=r[c("pts local")].trim(),el=document.getElementById("gm-sc"),s=document.getElementById("gm-st");if(!el||a===""||h==="")return;
if(st==="en vivo"||st==="final"){el.innerHTML=a+'<span class="d">-</span>'+h;s.textContent=st==="final"?"Final":"● En vivo"+((r[c("detalle")]||"").trim()?" · "+r[c("detalle")].trim():"");s.className="gm-st"+(st==="final"?"":" live")}}).catch(()=>{})}
go();setInterval(go,60000)})();</script>'''


POLL_JS = """<style>.poll{display:grid;gap:8px}.poll-q{font-weight:800;font-size:var(--fs-12);letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.poll-b{display:grid;grid-template-columns:1fr 1fr;gap:8px}.poll-b button{font:inherit;font-weight:700;font-size:var(--fs-14);border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:2px;min-height:44px;cursor:pointer}
.poll-r{display:flex;justify-content:space-between;font-size:var(--fs-14)}.poll-bar{display:flex;height:8px;border-radius:2px;overflow:hidden;background:var(--line)}.poll-bar i:first-child{background:#3DBE73}.poll-bar i:last-child{background:#8A939B}.poll-n{font-size:var(--fs-14);color:var(--muted)}</style>
<script>(function(){const POST='https://docs.google.com/forms/d/1kA7h-L9z0Lgt-Fkn5NOM3oef0m5Hq4NjxcTR78WUbmk/formResponse',E=['entry.276666447','entry.1627804977'],
CSV='https://docs.google.com/spreadsheets/d/e/2PACX-1vQNVclYf7g5WHDSejO-E_1xVXBF-KC__RWAbeSLafpfFK-5fxjCE2JegKDDBVnqalEEV97cBnF1PMzU/pub?gid=931332467&single=true&output=csv';
let V={},MY={},OK=null;try{MY=JSON.parse(localStorage.getItem('lmu-votes')||'{}')}catch(e){}
const esc=x=>String(x??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function draw(){document.querySelectorAll('[data-poll]').forEach(el=>{const id=el.dataset.poll,a=el.dataset.a,h=el.dataset.h,na=el.dataset.na,nh=el.dataset.nh,v=V[id]||{},my=MY[id];
 if(!my){el.innerHTML=`<span class="poll-q">${esc(el.dataset.q||'¿Quién crees que gana?')}</span><div class="poll-b"><button type="button" data-vote="${a}">${esc(na)}</button><button type="button" data-vote="${h}">${esc(nh)}</button></div><span class="poll-n">Vota para ver qué piensa la afición</span>`;return}
 if(OK!==true){el.innerHTML=`<span class="poll-q">Así va la afición</span><span class="poll-n">${OK===false?'Resultados no disponibles':'Cargando resultados…'}</span><span class="poll-n">Tu voto: ${esc(my===a?na:nh)}</span>`;return}
 const x=v[a]||0,y=v[h]||0,T=x+y||1,pa=Math.round(x/T*100);
 el.innerHTML=`<span class="poll-q">Así va la afición</span><div class="poll-r"><span>${esc(na)} <b>${pa}%</b></span><span><b>${100-pa}%</b> ${esc(nh)}</span></div><div class="poll-bar"><i style="width:${pa}%"></i><i style="width:${100-pa}%"></i></div><span class="poll-n">Tu voto: ${esc(my===a?na:nh)}</span>`})}
document.addEventListener('click',e=>{const b=e.target.closest('[data-vote]');if(!b)return;const p=b.closest('[data-poll]'),id=p.dataset.poll,k=b.dataset.vote;if(MY[id])return;MY[id]=k;
 try{localStorage.setItem('lmu-votes',JSON.stringify(MY))}catch(_){}if(OK)(V[id]=V[id]||{})[k]=(V[id][k]||0)+1;draw();
 try{fetch(POST,{method:'POST',mode:'no-cors',body:new URLSearchParams({[E[0]]:id,[E[1]]:k})})}catch(_){}});
fetch(CSV+'&t='+Date.now(),{cache:'no-store'}).then(r=>r.ok?r.text():'').then(t=>{const L=t.split(/\\r?\\n/);let ok=/partido/i.test(L[0]||'')&&!/#(REF|N\\/A|VALUE|ERROR|NAME)/i.test(t);const W={};
 L.slice(1).forEach(l=>{const c=l.split(',');const id=(c[0]||'').trim(),k=(c[1]||'').trim();if(id&&k){if(!/^\\d+$/.test((c[2]||'').trim()))ok=false;else(W[id]=W[id]||{})[k]=+c[2]}});
 OK=ok;V=ok?W:{};draw()}).catch(()=>{OK=false;V={};draw()});draw()})();</script>"""


def og_image(g, A, H, tv, nac=None):
    """Imagen para compartir del partido (plantilla PARTIDO de build/ogcards.py): escudo – marcador – escudo, nombres completos abajo y la fase o «Campeón» arriba."""
    import ogcards as O
    rel = (nac['path'] if nac else game_path(g)) + 'og.png'
    lbl = {'CF': 'Cuartos de final', 'SF': 'Semifinal', 'F': 'La final'}.get(g['w'], wk_label(g['w']))
    nm = (lambda k: NFULL.get(k, nac['ns'](k))) if nac else (lambda k: TEAMS[k]['n'])
    bd = lambda k: f"/img/{'N_' if nac else ''}{k}.png"
    fin = g['fin'] and g['as'] is not None and g['hs'] is not None
    champ = fin and g['w'] == 'F'
    wk_ = (g['a'] if g['as'] > g['hs'] else g['h']) if champ else None
    chip = (f'Campeón {"Nacional " if nac else ""}{YEAR}' + (f' · {nm(wk_)}' if len(nm(wk_)) <= 22 else '') if champ else lbl)   # dice quién; el perdedor va en gris
    status = ('Final' + (f" · {g['det']}" if g.get('det') else '')) if fin else ''
    when = (long_date(g['d']) + (f" · {g['t']} h" if g['t'] else '')) if g.get('d') else ''
    lines = [when, (f'TV: {tv}' if tv and not fin else '')]
    r = O.game(rel, 'nac' if nac else '14', (nm(g['a']), bd(g['a'])), (nm(g['h']), bd(g['h'])), g['as'] if fin else None, g['hs'] if fin else None,
               f"{'Nacional' if nac else '14 Grandes'} · {YEAR}", chip, champ, status, lines)
    return r if r or not os.path.exists(os.path.join(SITE, rel.strip('/'))) else rel


def team_og(path, badge, name, sub, rec, place, status, hc, color='#3DBE73', brand='LIGA MAYOR UNOFFICIAL', accent='#3DBE73', liga=None):
    """Imagen para compartir de la página de un equipo (plantilla EQUIPO de build/ogcards.py)."""
    import ogcards as O
    liga = liga or ('lfa' if 'LFA' in brand else 'int' if 'INTERMEDIA' in brand else '14')
    return O.team(path + 'og.png', liga, badge, name, sub, rec, place, status, hc)


def patch_og(fp, rel):
    """Cambia la imagen para compartir de una página ya escrita."""
    h = open(fp, encoding='utf-8').read()
    h2 = re.sub(r'(<meta property="og:image" content=")[^"]*(")', lambda m: m.group(1) + URL + rel + m.group(2), h, count=1)
    h2 = re.sub(r'(<meta name="twitter:image" content=")[^"]*(")', lambda m: m.group(1) + URL + rel + m.group(2), h2, count=1)
    h2 = re.sub(r'(<meta property="og:image:secure_url" content=")[^"]*(")', lambda m: m.group(1) + URL + rel + m.group(2), h2, count=1)
    if h2 != h:
        open(fp, 'w', encoding='utf-8').write(h2)
        return True
    return False


def cal_links(g, A, H, stadium, city, ld_date):
    """Botones para guardar el partido en el calendario (Google y archivo .ics para iPhone/Outlook)."""
    if not ld_date or not g['t']:
        return ''
    from urllib.parse import quote
    st = datetime.datetime.fromisoformat(ld_date).astimezone(datetime.timezone.utc)
    en = st + datetime.timedelta(hours=3)
    f = lambda d: d.strftime('%Y%m%dT%H%M%SZ')
    ttl = f"{A['n']} vs {H['n']} · {wk_label(g['w'])} Liga Mayor"
    loc = ', '.join(x for x in [stadium, city] if x)
    url = URL + game_path(g)
    tv, _ = watch(g)
    det = f"{url}" + (f"\nTransmisión: {tv}" if tv else '')
    gc = ('https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + quote(ttl) + f'&dates={f(st)}/{f(en)}'
          + '&details=' + quote(det) + '&location=' + quote(loc))
    esc = lambda x: x.replace('\\', '\\\\').replace(',', '\\,').replace(';', '\\;').replace('\n', '\\n')
    ics = '\r\n'.join(['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//ligamayorunofficial.com//ES', 'BEGIN:VEVENT',
                        f'UID:{g["w"]}-{g["a"]}-{g["h"]}-{YEAR}@ligamayorunofficial.com', f'DTSTAMP:{f(st)}', f'DTSTART:{f(st)}', f'DTEND:{f(en)}',
                        'SUMMARY:' + esc(ttl), 'LOCATION:' + esc(loc), 'DESCRIPTION:' + esc(det), 'URL:' + url, 'END:VEVENT', 'END:VCALENDAR'])
    # archivo .ics real (Safari de iPhone no abre bien los enlaces data:)
    fp = os.path.join(SITE, game_path(g).strip('/'), 'partido.ics')
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    if not os.path.exists(fp) or open(fp, encoding='utf-8', newline='').read() != ics + '\r\n':
        open(fp, 'w', encoding='utf-8', newline='').write(ics + '\r\n')
    return (f'<div class="calb"><span>Agregar al calendario:</span><a href="{e(gc)}" target="_blank" rel="noopener">Google Calendar</a>'
            f'<a href="{game_path(g)}partido.ics">iPhone / Outlook (.ics)</a></div>')


def preview_html(g, G, S, A, H):
    """Previa de partidos de playoffs: camino de cada equipo, cara a cara y datos de contexto (build/data/previas.json)."""
    if g['w'] not in ('CF', 'SF', 'F') or g['fin']:
        return ''
    out = ''
    PW = ['CF', 'SF', 'F']
    def path(k):
        r = []
        for x in G:
            if x is g or not x['fin'] or x['w'] not in PW or PW.index(x['w']) >= PW.index(g['w']) or k not in (x['a'], x['h']):
                continue
            me, op = (x['as'], x['hs']) if x['a'] == k else (x['hs'], x['as'])
            o = x['h'] if x['a'] == k else x['a']
            r.append(f"{'Ganó' if me > op else 'Perdió'} {me}-{op} a {TEAMS[o]['n']} ({ {'CF': 'cuartos', 'SF': 'semifinal'}.get(x['w'], x['w']) })")
        return r
    gp = lambda k: max(1, S[k]['w'] + S[k]['l'])
    pts = {k: [0, 0] for k in (g['a'], g['h'])}
    for x in G:
        if x['fin'] and x['w'] not in PW:
            for k, me, op in ((x['a'], x['as'], x['hs']), (x['h'], x['hs'], x['as'])):
                if k in pts:
                    pts[k][0] += me
                    pts[k][1] += op
    S = {k: dict(S[k], pf=pts[k][0], pa=pts[k][1]) for k in pts}
    rows = [('Récord temporada regular', f"{S[g['a']]['w']}-{S[g['a']]['l']}", f"{S[g['h']]['w']}-{S[g['h']]['l']}"),
            ('Puntos a favor por juego', f"{S[g['a']]['pf'] / gp(g['a']):.1f}", f"{S[g['h']]['pf'] / gp(g['h']):.1f}"),
            ('Puntos en contra por juego', f"{S[g['a']]['pa'] / gp(g['a']):.1f}", f"{S[g['h']]['pa'] / gp(g['h']):.1f}")]
    reg = [x for x in G if x['fin'] and x['w'] not in PW and {x['a'], x['h']} == {g['a'], g['h']}]
    out += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Previa</h2>'
    out += ('<div class="tbl-box"><table class="qs"><thead><tr><th></th><th>' + e(SHORT.get(g['a'], A['n'])) + '</th><th>' + e(SHORT.get(g['h'], H['n'])) + '</th></tr></thead><tbody>'
            + ''.join(f'<tr><td>{l}</td><td class="num">{a}</td><td class="num">{h}</td></tr>' for l, a, h in rows) + '</tbody></table></div>')
    pa, ph = path(g['a']), path(g['h'])
    if pa or ph:
        out += f'<div class="card" style="margin-top:10px"><b>Camino {"a la final" if g["w"] == "F" else "hasta aquí"}</b><p class="sub" style="margin:6px 0 0"><b>{e(A["n"])}:</b> {e("; ".join(pa) or "—")}</p><p class="sub" style="margin:4px 0 0"><b>{e(H["n"])}:</b> {e("; ".join(ph) or "—")}</p></div>'
    if reg:
        x = reg[-1]
        out += f'<div class="card" style="margin-top:10px"><b>En la temporada regular</b><p class="sub" style="margin:6px 0 0">{e(long_date(x["d"]) if x["w"] == "P" else wk_label(x["w"]))}: {e(TEAMS[x["a"]]["n"])} {x["as"]}, {e(TEAMS[x["h"]]["n"])} {x["hs"]}{(" (" + e(x["det"]) + ")") if x.get("det") else ""}.</p></div>'
    try:
        P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'previas.json'), encoding='utf-8'))
    except Exception:
        P = {}
    d = P.get(f"{g['w']}|{g['a']}|{g['h']}") or P.get(f"{g['w']}|{g['h']}|{g['a']}")
    if d:
        out += f'<div class="card" style="margin-top:10px"><b>{e(d.get("titulo", "Contexto"))}</b><ul class="pv">' + ''.join(f'<li>{e(x)}</li>' for x in d.get('puntos', [])) + '</ul>'
        if d.get('fuentes'):
            out += '<p class="sub" style="margin:6px 0 0">Fuentes: ' + ', '.join(f'<a href="{e(u)}" rel="noopener" target="_blank">{e(t)}</a>' for t, u in d['fuentes']) + '.</p>'
        out += '</div>'
    return out


def game_page(g, G, PL, S):
    A, H = TEAMS[g['a']], TEAMS[g['h']]
    path = game_path(g)
    wl = wk_label(g['w'])
    I = INFO.get(g['h'])
    stadium = estadio(I[1]) if I else ''
    city = I[0] if I else ''
    tv, lk = watch(g)
    ld_date = parse_date(g['d'], g['t'], g['h'])
    name = f"{A['n']} vs {H['n']}"
    rec = lambda k: f"{S[k]['w']}-{S[k]['l']}"
    if g['fin']:
        res = f"{g['as']}-{g['hs']}"
        title = f"{A['n']} {g['as']}-{g['hs']} {H['n']}: resultado {wl} · Liga Mayor ONEFA {YEAR}"
        win = A['n'] if g['as'] > g['hs'] else H['n']
        desc = f"Resultado final: {A['n']} {g['as']}, {H['n']} {g['hs']}. Ganó {win}. {wl} de la Liga Mayor ONEFA {YEAR} (14 Grandes), {long_date(g['d']).lower()} en {stadium or 'casa de ' + H['n']}."
        status = 'Final'
        if g['w'] == 'F':
            title = f"Final ONEFA {YEAR}: {A['n']} {g['as']}-{g['hs']} {H['n']} · {win} campeón de la Liga Mayor"
            desc = f"{win} es campeón de la Liga Mayor ONEFA {YEAR}. Final: {A['n']} {g['as']}, {H['n']} {g['hs']}" + (f" ({g['det'][:1].lower() + g['det'][1:]})" if g.get('det') else '') + '.'
    else:
        title = f"{A['n']} vs {H['n']}: horario y dónde ver · {wl} Liga Mayor ONEFA {YEAR}"
        desc = f"{A['n']} visita a {H['n']} el {long_date(g['d']).lower()}{' a las ' + g['t'] + ' h' if g['t'] else ''}{' en ' + stadium if stadium else ''}. {('Transmisión: ' + tv + '. ') if tv else ''}{wl} de la Liga Mayor ONEFA {YEAR}, 14 Grandes."
        status = '● En vivo' if g['live'] else (f"{long_date(g['d'])} · {g['t']} h" if g['t'] else long_date(g['d']))
    aL = g['fin'] and g['as'] < g['hs']
    hL = g['fin'] and g['hs'] < g['as']
    team = lambda k, T, lose, lbl: f'<a class="gm-t{" lose" if lose else ""}" href="/equipos/{SLUG[k]}/">{badge(k)}<b>{e(T["n"])}</b><small>{lbl} · {rec(k)}</small></a>'
    sc = f'<div class="gm-sc" id="gm-sc"{"" if g["fin"] else " hidden"}>{g["as"] if g["fin"] else ""}<span class="d">-</span>{g["hs"] if g["fin"] else ""}</div>'
    if not g['fin']:
        sc = '<div class="gm-sc" id="gm-sc"><span class="d">VS</span></div>'
    nav, bld = crumbs([('Inicio', '/'), ('14 Grandes', '/#tabla'), (crumb_wl(g['w']), f'/juegos/{YEAR}/{wk_slug(g["w"])}/'), (f"{SHORT.get(g['a'])} vs {SHORT.get(g['h'])}", path)])
    body = nav
    champ = f'<span class="gm-champ">Campeón {YEAR}</span>' if g['w'] == 'F' and g['fin'] else ''
    body += f'<h1 class="gm-h1">{e(A["n"])} vs {e(H["n"])}</h1>'
    body += f'<p class="gm-meta">Liga Mayor ONEFA {YEAR} · 14 Grandes · {e(wl)}{" · reprogramado" if g.get("rep") else ""}{(" · " + e(g["det"])) if g["det"] and not g["live"] else ""}</p>'
    body += f'<div class="gm-top">{champ}{team(g["a"], A, aL, "Visitante")}{sc}{team(g["h"], H, hL, "Local")}<div class="gm-st{" live" if g["live"] else ""}" id="gm-st">{e(status)}</div></div>'
    if tv:
        lbl = lbl_tx(g['fin'], lk)
        body += f'<div class="wb2"><div><span>{"Se transmitió por" if g["fin"] else "Dónde ver"}</span><b>{e(tv)}</b></div>{f"<a href=\"{e(lk)}\" target=\"_blank\" rel=\"noopener\">{lbl} ▶</a>" if lk else ""}</div>'
    facts = f'<div><dt>Fecha</dt><dd>{e(long_date(g["d"]))}{" · " + e(g["t"]) + " h" if g["t"] else ""}</dd></div>'
    if stadium:
        facts += f'<div><dt>Estadio</dt><dd>{e(stadium)}</dd></div><div><dt>Sede</dt><dd>{e(city)}</dd></div>'
    # misma ficha que la Nacional y la LFA: transmisión y head coaches
    facts += f'<div><dt>Transmisión</dt><dd>{e(tv) if tv else "Sin información"}</dd></div>'
    for k_, lbl_ in ((g['a'], 'Head coach visita'), (g['h'], 'Head coach local')):
        hc_ = next((n_ for n_, r_ in (INFO.get(k_) or [None, None, None, []])[3] if r_.lower().startswith('head coach')), None) if INFO.get(k_) and len(INFO[k_]) > 3 else None
        if hc_:
            facts += f'<div><dt>{lbl_}</dt><dd>{e(hc_)}</dd></div>'
    body += f'<h2 style="font-size:var(--fs-28);margin-top:22px">El partido</h2><div class="card"><dl class="facts">{facts}</dl>{cal_links(g, A, H, stadium, city, ld_date) if not g["fin"] and not g["live"] else ""}</div>'
    body += preview_html(g, G, S, A, H)
    if not g['fin']:
        # jugadores clave (los llena jugadores.py con FBA y la pestaña Lesiones) y la votación de la afición
        body += f'<!--KP:{g["a"]}:{g["h"]}--><!--/KP-->'
        body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">¿Quién gana?</h2><div class="card"><div class="poll" data-poll="G-{g["w"]}-{g["a"]}-{g["h"]}" data-a="{g["a"]}" data-h="{g["h"]}" data-open="1"'
                 f' data-na="{e(A["n"])}" data-nh="{e(H["n"])}"></div></div>' + POLL_JS)
    body += partido_html(g, PL.get((g['w'], g['a'], g['h']), []), detalle('14G', g['w'], g['a'], g['h']), SHORT.get(g['a'], g['a']), SHORT.get(g['h'], g['h']),
                         TCOL.get(g['a'], '#333'), TCOL.get(g['h'], '#333'), 'Fuente: boletín de prensa ONEFA y FBA Stats.')
    if g['fin']:
        body += f'<p class="sub" style="margin-top:14px">{e(A["n"])} ({rec(g["a"])}) y {e(H["n"])} ({rec(g["h"])}) en la temporada {YEAR} de la Conferencia de los 14 Grandes. <a href="/#tabla">Ver la tabla de posiciones</a> y <a href="/playoffs/">la carrera por los playoffs</a>.</p>'
    body += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Más</h2><div class="more"><a href="/juegos/{YEAR}/{wk_slug(g["w"])}/">{e(more_wl(g['w']))} →</a><a href="/equipos/{SLUG[g["a"]]}/">Calendario de {e(A["n"])} →</a><a href="/equipos/{SLUG[g["h"]]}/">Calendario de {e(H["n"])} →</a><a href="/#tabla">Tabla de posiciones de la Liga Mayor {YEAR} →</a></div>'
    body += LIVE_JS.replace('__CSV__', PUB.format(GID['juegos'])).replace('__A__', g['a']).replace('__H__', g['h']).replace('__W__', g['w']) if not g['fin'] else ''
    ev = {'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': f"{name} · Liga Mayor ONEFA {YEAR}", 'sport': 'Fútbol americano',
          'description': desc, 'url': URL + path,
          'eventStatus': 'https://schema.org/EventScheduled', 'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
          'homeTeam': {'@type': 'SportsTeam', 'name': H['n'], 'url': f"{URL}/equipos/{SLUG[g['h']]}/"},
          'awayTeam': {'@type': 'SportsTeam', 'name': A['n'], 'url': f"{URL}/equipos/{SLUG[g['a']]}/"},
          'competitor': [{'@type': 'SportsTeam', 'name': A['n']}, {'@type': 'SportsTeam', 'name': H['n']}],
          'organizer': {'@type': 'SportsOrganization', 'name': 'ONEFA', 'url': 'https://onefa.org'},
          'image': [f"{URL}/og.png"]}
    if ld_date:
        ev['startDate'] = ld_date
        ev['endDate'] = (datetime.datetime.fromisoformat(ld_date) + datetime.timedelta(hours=3)).isoformat()
    # Google pide siempre la sede: si no hay estadio registrado, se usa la casa del equipo local
    ev['location'] = {'@type': 'Place', 'name': stadium or f"Casa de {H['n']}", 'address': {'@type': 'PostalAddress', 'addressLocality': city or H['n'], 'addressCountry': 'MX'}}
    ev['performer'] = [{'@type': 'SportsTeam', 'name': A['n']}, {'@type': 'SportsTeam', 'name': H['n']}]
    og = og_image(g, A, H, tv)
    if og:
        ev['image'] = [URL + og]
    return path, page(title, desc, path, body, [ev, bld], 'article', og)


def week_card(g, S):
    A, H = g['a'], g['h']
    aL = g['fin'] and g['as'] < g['hs']
    hL = g['fin'] and g['hs'] < g['as']
    tv = watch(g)[0]
    when = f"{g['d']} · {g['t']} h" if g['t'] else g['d']
    meta = ' · '.join(x for x in (('Final · ' + g['d']) if g['fin'] else ('En vivo' if g['live'] else when), g.get('rep') and 'reprogramado', tv and 'TV: ' + tv) if x)
    r = lambda k, sc, l: f'<div class="r{" l" if l else ""}">{badge(k, 26)}{e(TEAMS[k]["n"])}</div><div class="s">{sc if g["fin"] else ""}</div>'
    return f'<a class="wg" href="{game_path(g)}"><div class="m">{e(meta)}</div>{r(A, g["as"], aL)}{r(H, g["hs"], hL)}<span class="wg-r">{"Resumen" if g["fin"] else "Previa"} →</span></a>'


PEND_FROM, PEND = '5', []   # el MTY-TIG de la semana 5 se suspendió por lluvia y pasó a 'Pendientes'


def week_page(w, gs, weeks, S):
    wl = wk_label(w)
    path = f'/juegos/{YEAR}/{wk_slug(w)}/'
    done = [g for g in gs if g['fin']]
    if done and len(done) == len(gs):
        title = f"Resultados Liga Mayor ONEFA {YEAR} · {wl} (14 Grandes)"
        desc = f"Todos los resultados de la {wl.lower()} de la Liga Mayor ONEFA {YEAR}: " + '; '.join(f"{SHORT[g['a']]} {g['as']}-{g['hs']} {SHORT[g['h']]}" for g in gs) + '.'
    else:
        title = f"Liga Mayor ONEFA {YEAR} · {wl}: partidos, horarios, resultados y dónde ver"
        desc = f"Partidos de la {wl.lower()} de la Liga Mayor ONEFA {YEAR} (14 Grandes): " + '; '.join(f"{SHORT[g['a']]} vs {SHORT[g['h']]}" + (f" {g['as']}-{g['hs']}" if g['fin'] else f" ({g['d']} {g['t']})") for g in gs) + '.'
    nav, bld = crumbs([('Inicio', '/'), ('14 Grandes', '/#tabla'), (crumb_wl(w), path)])
    wn = '<nav class="wnav" aria-label="Semanas">' + ''.join(f'<a{" class=\"on\"" if x == w else ""} href="/juegos/{YEAR}/{wk_slug(x)}/">{"S" + x if x not in PO_NAME else {"P": "Pend.", "CF": "Cuartos", "SF": "Semis", "F": "Final"}[x]}</a>' for x in weeks) + '</nav>'
    body = nav + f'<h1 class="gm-h1">Liga Mayor {YEAR} · {e(wl)}</h1><p class="gm-meta">Resultados, horarios y dónde ver los partidos de la Conferencia de los 14 Grandes.</p>'
    body += wn + '<div class="wlist">' + ''.join(week_card(g, S) for g in gs) + '</div>'
    if w == PEND_FROM and PEND:
        body += ''.join(f'<p class="sub" style="margin-top:10px">{e(TEAMS[g["a"]]["n"])} vs {e(TEAMS[g["h"]]["n"])}, de esta semana, se suspendió por lluvia y se reprogramó al {e(long_date(g["d"]).lower())}. '
                        f'<a href="{game_path(g)}">Ver el partido →</a> · <a href="/juegos/{YEAR}/{wk_slug("P")}/">Juegos pendientes →</a></p>' for g in PEND)
    body += f'<p class="sub" style="margin-top:14px"><a href="/#tabla">Ver la tabla de posiciones →</a></p>'
    lst = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': title, 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'url': URL + game_path(g), 'name': f"{TEAMS[g['a']]['n']} vs {TEAMS[g['h']]['n']}"} for i, g in enumerate(gs)]}
    return path, page(title, desc, path, body, [lst, bld])


def season_og(path, liga, games, nm, bd, fw):
    """Página de temporada (plantilla SECCIÓN): el campeón y la final; si aún no hay final, cuántos partidos van."""
    import ogcards as O
    fin = [g for g in games if g['w'] == fw and g.get('fin') and g['as'] is not None]
    if fin:
        g = fin[0]
        w_, l_ = (g['a'], g['h']) if g['as'] > g['hs'] else (g['h'], g['a'])
        return O.section(path + 'og.png', liga, f'Temporada {YEAR}', 'Calendario y resultados',
                         feature=(bd(w_), f'Campeón {YEAR}', nm(w_), f'Venció a {nm(l_)} en la final', f"{max(g['as'], g['hs'])}-{min(g['as'], g['hs'])}", 'la final'))
    jug = sum(1 for g in games if g.get('fin'))
    return O.section(path + 'og.png', liga, f'Temporada {YEAR}', 'Calendario y resultados', feature=(None, 'Temporada en curso', f'{jug} partidos jugados', f'de {len(games)}', '', ''))


def season_page(weeks, byw):
    path = f'/juegos/{YEAR}/'
    title = f"Calendario y resultados Liga Mayor ONEFA {YEAR} · 14 Grandes"
    desc = f"Calendario completo y resultados de la temporada {YEAR} de la Liga Mayor ONEFA, Conferencia de los 14 Grandes, semana por semana."
    nav, bld = crumbs([('Inicio', '/'), ('14 Grandes', '/#tabla'), (f'Calendario {YEAR}', path)])
    body = nav + f'<h1 class="gm-h1">Calendario y resultados {YEAR}</h1><p class="gm-meta">Liga Mayor ONEFA · Conferencia de los 14 Grandes</p>'
    for w in weeks:
        body += f'<h2 style="font-size:var(--fs-28);margin-top:20px"><a href="/juegos/{YEAR}/{wk_slug(w)}/" style="color:inherit;text-decoration:none">{e(wk_label(w))} →</a></h2><div class="wlist">' + ''.join(week_card(g, None) for g in byw[w]) + '</div>'
    return path, page(title, desc, path, body, [bld], og_img=season_og(path, '14', [g for w in weeks for g in byw[w]], lambda k: TEAMS[k]['n'], lambda k: f'/img/{k}.png', 'F'))


def sort_g(T, games):
    """Orden de la tabla como en el sitio (sortG del inicio de la Nacional): % de victorias, victorias,
    luego enfrentamiento directo entre los empatados y menos puntos permitidos. T: lista de {k, w, l, pa}."""
    pct = lambda t: t['w'] / (t['w'] + t['l']) if t['w'] + t['l'] else 0
    s_ = sorted(T, key=lambda t: (-pct(t), -t['w']))
    out, i = [], 0
    while i < len(s_):
        j = i
        while j < len(s_) and pct(s_[j]) == pct(s_[i]) and s_[j]['w'] == s_[i]['w']:
            j += 1
        tie = s_[i:j]
        ks = {t['k'] for t in tie}
        h2h = lambda k: sum(1 for g in games if g['fin'] and {g['a'], g['h']} <= ks and k in (g['a'], g['h']) and (g['as'] > g['hs']) == (g['a'] == k))
        out += sorted(tie, key=lambda t: (-h2h(t['k']), t['pa']))
        i = j
    return out


def bracket_html(rounds, seed, name, img, champ=None, champ_lbl='', nota=''):
    """Llave de playoffs con el mismo componente del inicio (.br / .br-m / .br-t). rounds: [(título, [(título juego, g)])],
    g con a, h, as, hs, fin y opcionalmente d, t, url. seed(k) da la siembra; name(k) e img(k) el nombre y el escudo."""
    def row(k, sc, st):
        return (f'<div class="br-t{" win" if st == "w" else " lose" if st == "l" else ""}"><span class="br-s">{seed(k) or ""}</span>'
                f'<img class="badge" src="{img(k)}" alt="" width="28" height="28"><b>{e(name(k))}</b><span class="br-r">{"" if sc is None else sc}</span></div>')
    def match(title, g):
        if not g:
            return f'<div class="br-m tbd"><div class="br-h">{e(title)}<span>Por definir</span></div><div class="br-t"><span class="br-s"></span><b>Por definir</b></div><div class="br-t"><span class="br-s"></span><b>Por definir</b></div></div>'
        a, h = g['a'], g['h']
        hi, lo = (a, h) if (seed(a) or 99) <= (seed(h) or 99) else (h, a)
        W = (a if g['as'] > g['hs'] else h) if g['fin'] else None
        sc = lambda k: (g['as'] if k == a else g['hs']) if g['fin'] else None
        tag = 'Final' if g['fin'] else ' · '.join(x for x in (g.get('d'), (g.get('t') or '') and f"{g['t']} h") if x) or 'Por definir'
        inner = f'<div class="br-h">{e(title)}<span>{e(tag)}</span></div>' + row(hi, sc(hi), 'w' if W == hi else 'l' if W else '') + row(lo, sc(lo), 'w' if W == lo else 'l' if W else '')
        return f'<a class="br-m" href="{g["url"]}" style="display:block;color:inherit;text-decoration:none">{inner}</a>' if g.get('url') else f'<div class="br-m">{inner}</div>'
    cols = ''.join(f'<div class="br-col"><h4 class="br-round">{e(t)}</h4>' + ''.join(match(tt, g) for tt, g in ms)
                   + (f'<div class="champ"><img class="badge" src="{img(champ)}" alt="" width="36" height="36"><div><span>{e(champ_lbl)}</span><b>{e(name(champ))}</b></div></div>' if champ and i == len(rounds) - 1 else '')
                   + '</div>' for i, (t, ms) in enumerate(rounds))
    return (f'<h2 style="font-size:var(--fs-28);margin-top:20px">Llave</h2>' + (f'<p class="sub" style="margin-top:-2px">{nota}</p>' if nota else '')
            + f'<div class="br" style="grid-template-columns:repeat({len(rounds)},minmax(0,1fr))">{cols}</div>')


def playoffs_page(weeks, byw):
    """/playoffs/: cuartos, semifinales y final de los 14 Grandes con las tarjetas de siempre (antes solo existía como /#playoffs)."""
    path = '/playoffs/'
    rs = [w for w in ('CF', 'SF', 'F') if w in byw]
    fin = [g for g in byw.get('F', []) if g['fin']]
    nav, bld = crumbs([('Inicio', '/'), ('14 Grandes', '/tabla/'), (f'Playoffs {YEAR}', path)])
    body = nav
    if fin:
        g = fin[0]
        body += f'<div class="champb"><span>Campeón {YEAR} · Liga Mayor ONEFA</span><b>{e(TEAMS[g["a"] if g["as"] > g["hs"] else g["h"]]["n"])}</b></div>'
    body += f'<h1 class="gm-h1">Playoffs Liga Mayor ONEFA {YEAR}</h1><p class="gm-meta">Conferencia de los 14 Grandes · cuartos de final, semifinales y final. <a href="/tabla/">Tabla final →</a></p>'
    if rs:
        allg = [g for w in weeks for g in byw[w]]
        reg = [g for g in allg if g['w'] not in ('CF', 'SF', 'F', 'P')]
        St = standings(reg)
        T = [{'k': k, 'w': St[k]['w'], 'l': St[k]['l'], 'pa': sum((g['hs'] if g['a'] == k else g['as']) for g in reg if g['fin'] and k in (g['a'], g['h']))} for k in TEAMS]
        order = [t['k'] for t in sort_g(T, reg)]
        sd = {k: i + 1 for i, k in enumerate(order[:8])}
        cf = byw.get('CF', [])
        # la llave del inicio: 1 vs 8, 4 vs 5, 2 vs 7, 3 vs 6; si la tabla calculada no cuadra con los cruces reales, se ordenan por el mejor sembrado
        QF = [(1, 8), (4, 5), (2, 7), (3, 6)]
        ok = all(any({sd.get(g['a']), sd.get(g['h'])} == set(p_) for g in cf) for p_ in QF) if len(cf) == 4 else False
        if not ok and len(cf) == 4:
            # desempates de la ONEFA que la tabla calculada no replica: la siembra sale de los cruces reales
            # (el local de cada cuarto es del 1 al 4, en el orden de la tabla; su rival es 9 menos su siembra)
            hosts = sorted((g['h'] for g in cf), key=order.index)
            sd = {k: i + 1 for i, k in enumerate(hosts)}
            for g in cf:
                sd[g['a']] = 9 - sd[g['h']]
            ok = True
        if ok:
            cf = [next(g for g in cf if {sd.get(g['a']), sd.get(g['h'])} == set(p_)) for p_ in QF]
        else:
            sd = {}
        gu = lambda L: [dict(g, url=game_path(g)) for g in L]
        cf = gu(cf)
        sf = sorted(gu(byw.get('SF', [])), key=lambda g: min(sd.get(g['a'], 99), sd.get(g['h'], 99)))
        if ok and len(sf) == 2:   # semifinal 1 = ganadores de los juegos 1 y 2
            w12 = {(g['a'] if g['as'] > g['hs'] else g['h']) for g in cf[:2] if g['fin']}
            sf.sort(key=lambda g: 0 if {g['a'], g['h']} & w12 else 1)
        fi = gu(byw.get('F', [])[:1])
        champ = ((fi[0]['a'] if fi[0]['as'] > fi[0]['hs'] else fi[0]['h']) if fi and fi[0]['fin'] else None)
        body += bracket_html([('Cuartos de final', [(f'Juego {i + 1}', cf[i] if i < len(cf) else None) for i in range(4)]),
                              ('Semifinales', [(f'Semifinal {i + 1}', sf[i] if i < len(sf) else None) for i in range(2)]),
                              ('Final', [('Final', fi[0] if fi else None)])],
                             lambda k: sd.get(k), lambda k: TEAMS[k]['n'], lambda k: f'/img/{k}.png', champ, f'Campeón {YEAR}',
                             'El número es la siembra de la temporada regular: el 1 recibe al 8, el 4 al 5, el 2 al 7 y el 3 al 6.' if sd else '')
        body += '<h2 style="font-size:var(--fs-28);margin-top:22px">Resultados</h2>'
    if not rs:
        body += '<p class="sub">Los playoffs aún no empiezan.</p>'
    for w in rs:
        body += f'<h2 style="font-size:var(--fs-28);margin-top:20px"><a href="/juegos/{YEAR}/{wk_slug(w)}/" style="color:inherit;text-decoration:none">{e(wk_label(w))} →</a></h2><div class="wlist">' + ''.join(week_card(g, None) for g in byw[w]) + '</div>'
    body += f'<p class="sub" style="margin-top:14px"><a href="/juegos/{YEAR}/">Calendario completo →</a> · <a href="/nacional/playoffs/">Playoffs de la Nacional →</a> · <a href="/lfa/playoffs/">Playoffs de la LFA →</a> · <a href="/historia/">Campeones de todos los años →</a></p>'
    title = f"Playoffs Liga Mayor ONEFA {YEAR} (14 Grandes): resultados de cuartos, semifinales y final"
    desc = f"Resultados de los playoffs {YEAR} de la Liga Mayor ONEFA, Conferencia de los 14 Grandes: cuartos de final, semifinales y final" + (f", con el campeón {TEAMS[fin[0]['a'] if fin[0]['as'] > fin[0]['hs'] else fin[0]['h']]['n']}." if fin else '.')
    return path, page(title, desc, path, body, [bld])


def write(path, content):
    f = os.path.join(SITE, path.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    old = open(f, encoding='utf-8').read() if os.path.exists(f) else None
    if old != content:
        open(f, 'w', encoding='utf-8').write(content)
        return True
    return False


def sitemap(paths):
    p = os.path.join(SITE, 'sitemap.xml')
    s = open(p, encoding='utf-8').read()
    keep = re.findall(r'<url>.*?</url>', s, re.S)
    keep = [u for u in keep if '/juegos/' not in u]
    today = datetime.date.today().isoformat()
    old = {m.group(1): m.group(2) for m in re.finditer(r'<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>', s)}
    new = []
    for path, changed in paths:
        loc = URL + path
        lm = today if changed or loc not in old else old[loc]
        new.append(f'<url><loc>{loc}</loc><lastmod>{lm}</lastmod></url>')
    newlocs = {URL + path for path, _ in paths}
    seen, uniq = set(), []
    for u in keep:
        m = re.search(r'<loc>([^<]+)</loc>', u)
        loc = m.group(1) if m else u
        if loc in newlocs or loc in seen:
            continue
        seen.add(loc)
        uniq.append(u)
    out = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(uniq + new) + '\n</urlset>\n'
    if out != s:
        open(p, 'w', encoding='utf-8').write(out)


# ---------------------------------------------------------------- versión HTML (sin JavaScript) de la portada y la Nacional
PRE_A, PRE_B = '<!--PRE-->', '<!--/PRE-->'


def tie_sort(rows, games, key_w='w', key_pa='pa'):
    """Ordena por victorias; empate de dos = juego directo; con tres o más, menos puntos en contra."""
    rows = sorted(rows, key=lambda r: (-r[key_w], r[key_pa]))
    out, i = [], 0
    while i < len(rows):
        j = i
        while j < len(rows) and rows[j][key_w] == rows[i][key_w] and rows[j]['l'] == rows[i]['l']:
            j += 1
        tie = rows[i:j]
        ks = {r['k'] for r in tie}
        def h2h(k):
            n = 0
            for a, h, sa, sh in games:
                if k in (a, h) and (h if k == a else a) in ks and sa != sh:
                    my, ot = (sa, sh) if k == a else (sh, sa)
                    n += 1 if my > ot else -1
            return n
        # igual que la portada: con 2 empatados manda el juego directo; con 3 o más, menos puntos en contra
        out += sorted(tie, key=lambda r: (-h2h(r['k']), r[key_pa])) if len(tie) == 2 else sorted(tie, key=lambda r: r[key_pa])
        i = j
    return out


def inject(path, html_):
    f = os.path.join(SITE, path)
    s = open(f, encoding='utf-8').read()
    a, b = s.find(PRE_A), s.find(PRE_B)
    if a < 0 or b < 0:
        return False
    new = s[:a + len(PRE_A)] + html_ + s[b:]
    if new != s:
        open(f, 'w', encoding='utf-8').write(new)
        return True
    return False


RLBL = {'P': 'Pend.', 'CF': 'Cuartos', 'SF': 'Semis', 'F': 'Final'}


def patch_team_calendars(G):
    """Calendario de cada ficha desde la pestaña Juegos (temporada regular + playoffs), ligado por partido y no por fila."""
    n = 0
    for k, sl in SLUG.items():
        fp = os.path.join(SITE, 'equipos', sl, 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        rows = ''
        REGW = sorted({int(x['w']) for x in G if str(x['w']).isdigit()})
        mine_w = {int(PEND_FROM if x['w'] == 'P' else x['w']) for x in G if k in (x['a'], x['h']) and (str(x['w']).isdigit() or x['w'] == 'P')}
        byes = [w for w in REGW if w not in mine_w]
        PO_ORD = {'CF': 1, 'SF': 2, 'F': 3}
        for g in sorted((x for x in G if k in (x['a'], x['h'])), key=lambda x: (0, int(x['w'])) if str(x['w']).isdigit() else (0, int(PEND_FROM) + .5) if x['w'] == 'P' else (PO_ORD.get(x['w'], 9), 0)):
            while byes and (not str(g['w']).isdigit() or int(g['w']) > byes[0]):
                rows += f'<tr class="descanso"><td class="pos">S{byes.pop(0)}</td><td class="team" style="color:var(--muted)">Descanso</td><td class="r" style="color:var(--muted)">—</td></tr>'
            home = g['h'] == k
            o = g['a'] if home else g['h']
            lbl = RLBL.get(g['w'], 'S' + g['w'])
            if g['fin']:
                me, ot = (g['hs'], g['as']) if home else (g['as'], g['hs'])
                W = 'G' if me > ot else 'P'
                res = f'<span class="res {W}">{W} {me}-{ot}</span>'
            else:
                d = g['d'][:1].upper() + g['d'][1:]
                res = f'<span style="color:var(--muted)">{e(d)} · {e(g["t"])} h</span>'
            rows += (f'<tr data-m="{g["w"]}-{g["a"]}-{g["h"]}"><td class="pos">{lbl}</td><td class="team"><div class="tname"><img class="badge" src="/img/{o}.png" alt="Escudo de {e(TEAMS[o]["n"])}" width="28" height="28" style="width:28px;height:28px">'
                     f'<span>{"vs" if home else "en"} <a href="/equipos/{SLUG[o]}/">{e(TEAMS[o]["n"])}</a>{" <small style=\"color:var(--muted)\">· reprogramado</small>" if g.get("rep") else ""}</span></div></td><td class="r">{res}</td></tr>')
        rows += ''.join(f'<tr class="descanso"><td class="pos">S{w}</td><td class="team" style="color:var(--muted)">Descanso</td><td class="r" style="color:var(--muted)">—</td></tr>' for w in byes)
        new = re.sub(r'(<table class="sched">.*?<tbody>).*?(</tbody>)', lambda m: m.group(1) + rows + m.group(2), h, count=1, flags=re.S)
        new = new.replace("""document.querySelector('tr[data-gid="'+id+'"] td.r')""", """document.querySelector('tr[data-m="'+(r[SW]||'').trim().toUpperCase()+'-'+a+'-'+h+'"] td.r')""")
        if new != h:
            open(fp, 'w', encoding='utf-8').write(new)
            n += 1
    return n


def _fnum(x):
    x = str(x or '').replace(',', '').strip()
    try:
        return float(x) if '.' in x else int(x)
    except ValueError:
        return None


GSTAT_COLS = [('tierra', 'tierra'), ('aire', 'aire'), ('cast', 'castigos'), ('ycast', 'yds castigo'), ('bp', 'perdidos')]
GSTAT_ROWS = [('tierra', 'Yardas por tierra'), ('aire', 'Yardas por aire'), ('tot', 'Yardas totales'), ('cast', 'Castigos'), ('ycast', 'Yardas por castigo'), ('bp', 'Balones perdidos')]


def game_stats(g):
    st = dict(g.get('st') or {})
    st['tot'] = (g.get('ya'), g.get('yh'))
    return [(lbl, *st[k]) for k, lbl in GSTAT_ROWS if k in st and None not in st[k]]


def _lum(hexc):
    m = re.match(r'#?([0-9a-fA-F]{6})$', hexc or '')
    if not m:
        return None
    f = lambda c: (c / 12.92) if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g_, b = (f(int(m.group(1)[i:i + 2], 16) / 255) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g_ + 0.0722 * b


def ink_pair(hexc):
    """(fondo, texto) para escribir sobre el color de un equipo con contraste de 4.5:1 o más (WCAG AA).
    Texto negro o blanco, el que contraste más; si ninguno llega a 4.5, el fondo se oscurece un poco hasta que el blanco sí llegue."""
    L = _lum(hexc)
    if L is None:
        return hexc, '#fff'
    if (L + 0.05) / 0.0619 >= 4.5:   # #111 tiene luminancia ~0.0119
        return hexc, '#111'
    c = hexc.lstrip('#')
    k = 1.0
    while 1.05 / ((_lum('#' + c) or 0) + 0.05) < 4.5 and k > 0.3:
        k -= 0.04
        c = ''.join(f'{int(int(hexc.lstrip("#")[i:i + 2], 16) * k):02x}' for i in (0, 2, 4))
    return '#' + c, '#fff'


def ink(hexc):
    return ink_pair(hexc)[1]


LOCAL_DIR = None
_PD = None


def detalle(liga, w, a, h, local=None):
    """Renglón de la pestaña Partido_detalle (plantilla estándar de cada partido) o {}."""
    global _PD
    if _PD is None:
        _PD = {}
        try:
            rr, cc = rows_of(fetch('pdetalle', local or LOCAL_DIR))
            for r in rr:
                v = {k: (r[i].strip() if i < len(r) else '') for k, i in cc.items()}
                lg = 'NAC' if v.get('liga', '').lower().startswith('nac') else '14G'
                _PD[(lg, v.get('semana', '').upper(), v.get('visitante', '').upper(), v.get('local', '').upper())] = v
        except Exception as ex:
            print('aviso: Partido_detalle:', ex)
    return _PD.get((liga, str(w).upper(), a, h), {})


SIN_DATO = '<p class="gm-meta">Sin información todavía. ¿La tienes? <a href="/contacto/">Avísanos</a>.</p>'


def gst_head(g, ca, ch, mid, bfn=None):
    """Encabezado de las tablas del partido: abreviatura y escudo de 20 px, con una línea de 3 px del color de cada equipo."""
    bfn = bfn or badge
    return (f'<table class="gst"><thead><tr><th class="a" style="--tc:{ca}">{e(g["a"])} {bfn(g["a"], 20)}</th><th class="m">{mid}</th>'
            f'<th class="h" style="--tc:{ch}">{bfn(g["h"], 20)} {e(g["h"])}</th></tr></thead><tbody>')


def gbar(va, vh, ca, ch):
    """Barrita comparativa debajo de cada estadística (proporción de cada equipo)."""
    try:
        a, h = abs(float(va)), abs(float(vh))
    except (TypeError, ValueError):
        return ''
    if a + h <= 0:
        return ''
    p = round(a / (a + h) * 100)
    return f'<span class="gbar"><i style="width:{p}%;background:{ca}"></i><i style="width:{100 - p}%;background:{ch}"></i></span>'


def qs_row(g, k, cells, tot, bfn, full):
    """Fila del marcador por cuarto: escudo de 20 px, nombre completo (abreviatura en el celular) y el ganador en negritas."""
    win = g['fin'] and ((g['as'] > g['hs']) if k == g['a'] else (g['hs'] > g['as']))
    return (f'<tr{" class=\"win\"" if win else ""}><td class="tq">{bfn(k, 20)}<span class="qn">{e(full(k))}</span><span class="qa">{e(k)}</span></td>'
            + ''.join(f'<td>{c}</td>' for c in cells) + f'<td class="tot">{tot}</td></tr>')


def partido_html(g, P, D, na, nh, ca, ch, src, bfn=None, nm=None):
    """Los cuatro bloques de siempre en cada partido terminado, en el mismo orden en las dos conferencias:
    marcador por cuarto, estadísticas del partido, líderes del partido y anotaciones. Lo que no hay dice «Sin información todavía»."""
    if not g['fin']:
        return gstats_html(g, na, nh, ca, ch, src, bfn=bfn) + detail_html(g, P, bfn, nm)
    nm0 = nm
    nm = nm or (lambda k: SHORT.get(k, k))
    h = ''
    # 1) marcador por cuarto: Partido_detalle manda; si no, lo que se arma con las anotaciones
    qk = ['1c', '2c', '3c', '4c', 'te']
    qa = [num(D.get(f'{q} visitante', '')) for q in qk]
    qh = [num(D.get(f'{q} local', '')) for q in qk]
    if any(x is not None for x in qa[:4] + qh[:4]) and (sum(x or 0 for x in qa) != g['as'] or sum(x or 0 for x in qh) != g['hs']):
        h += '<h2 style="font-size:var(--fs-28);margin-top:22px">Marcador por cuarto</h2>' + QS_INCOMPLETO
    elif any(x is not None for x in qa[:4] + qh[:4]):
        nQ = 5 if (qa[4] is not None or qh[4] is not None) else 4
        full_ = nm0 or (lambda k: TEAMS[k]['n'])
        row = lambda k, L, tot: qs_row(g, k, ['' if L[i] is None else L[i] for i in range(nQ)], tot, bfn or badge, full_)
        h += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Marcador por cuarto</h2><table class="qs"><thead><tr><th>Equipo</th>' + ''.join(f'<th>{"TE" if i == 4 else str(i + 1) + "º"}</th>' for i in range(nQ))
              + f'<th>Total</th></tr></thead><tbody>{row(g["a"], qa, g["as"])}{row(g["h"], qh, g["hs"])}</tbody></table>')
    elif P:
        dh = detail_html(g, P, bfn, nm0)
        h += dh[:dh.index('<h2 style="font-size:var(--fs-28);margin-top:22px">Anotaciones</h2>')]
    else:
        h += '<h2 style="font-size:var(--fs-28);margin-top:22px">Marcador por cuarto</h2>' + SIN_DATO
    # 2) estadísticas del partido (las de siempre + primeros downs y posesión de Partido_detalle)
    gs = gstats_html(g, na, nh, ca, ch, src, bfn=bfn, extra=[(lbl, num(D.get(f'{k} visitante', '')), num(D.get(f'{k} local', ''))) for k, lbl in (('primeros downs', 'Primeros downs'),)],
                     extra_txt=[('Posesión', D.get('posesion visitante', ''), D.get('posesion local', ''))])
    h += gs or ('<h2 style="font-size:var(--fs-28);margin-top:22px">Estadísticas del partido</h2>' + SIN_DATO)
    # 3) líderes del partido
    def lid(lado):
        out = []
        for cat, lbl, f in (('pase', 'Pase', lambda: f"{D.get('pase yds ' + lado, '')} yds" + (f", {D.get('pase td ' + lado)} TD" if D.get('pase td ' + lado) else '')),
                            ('tierra', 'Tierra', lambda: f"{D.get('tierra yds ' + lado, '')} yds" + (f", {D.get('tierra td ' + lado)} TD" if D.get('tierra td ' + lado) else '')),
                            ('recepcion', 'Recepción', lambda: (f"{D.get('rec ' + lado)} rec, " if D.get('rec ' + lado) else '') + f"{D.get('recepcion yds ' + lado, '')} yds"),
                            ('tackles', 'Tackles', lambda: f"{D.get('tackles num ' + lado, '')} tackles")):
            out.append((lbl, D.get(f'{cat} {lado}', ''), f()))
        return out
    la, lh = lid('visitante'), lid('local')
    if any(x[1] for x in la + lh):
        tk = {'visitante': g['a'], 'local': g['h']}
        cell = lambda lado, x: (lambda n_, u_: (f'<a href="{u_}">{e(n_)}</a>' if u_ else e(n_)) + f'<br><small style="color:var(--muted)">{e(x[2])}</small>')(*find_player(tk[lado], x[1])) if x[1] else '—'
        h += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes del partido</h2>' + gst_head(g, ca, ch, 'Líder', bfn)
              + ''.join(f'<tr><td class="a">{cell("visitante", x)}</td><td class="m">{x[0]}</td><td class="h">{cell("local", y)}</td></tr>' for x, y in zip(la, lh))
              + '</tbody></table>' + (f'<p class="note">Fuente: {e(D["fuente"])}.</p>' if D.get('fuente') else ''))
    else:
        h += '<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes del partido</h2>' + SIN_DATO
    # 4) anotaciones
    if P:
        dh = detail_html(g, P, bfn, nm0)
        h += dh[dh.index('<h2 style="font-size:var(--fs-28);margin-top:22px">Anotaciones</h2>'):]
    else:
        h += '<h2 style="font-size:var(--fs-28);margin-top:22px">Anotaciones</h2>' + SIN_DATO
    return h


def gstats_html(g, na, nh, ca, ch, src='Fuente: boletín de prensa ONEFA y FBA Stats.', extra=(), extra_txt=(), bfn=None):
    gs = (game_stats(g) if g['fin'] else []) + [x for x in extra if x[1] is not None and x[2] is not None]
    xt = [x for x in extra_txt if x[1] and x[2]]
    if not gs and not xt:
        return ''
    lo = lambda l: 'astigo' in l or 'perdidos' in l   # en castigos y balones perdidos, el menor es el mejor
    wa = lambda l, x, y: (x < y) if lo(l) else (x > y)
    return ('<h2 style="font-size:var(--fs-28);margin-top:22px">Estadísticas del partido</h2>' + gst_head(g, ca, ch, 'Estadísticas', bfn)
            + ''.join(f'<tr><td class="a{" w" if wa(l, va, vh) else ""}">{va:g}</td><td class="m"><span>{l}</span>{gbar(va, vh, ca, ch)}</td><td class="h{" w" if wa(l, vh, va) else ""}">{vh:g}</td></tr>' for l, va, vh in gs)
            + ''.join(f'<tr><td class="a">{e(va)}</td><td class="m">{l}</td><td class="h">{e(vh)}</td></tr>' for l, va, vh in xt)
            + f'</tbody></table><p class="note">{src}</p>')


def refresh_raw(G):
    """Copia de los partidos (incluye playoffs) dentro de la portada, para dibujarla al instante sin esperar a la hoja."""
    fp = os.path.join(SITE, 'index.html')
    M = open(fp, encoding='utf-8').read()
    cl = lambda x: str(x if x is not None else '').replace("'", "").replace('|', ' ').replace('\\', '')
    raw = ','.join("'" + '|'.join(cl(x) for x in (g.get('w0', g['w']), g['d'], g['t'], g['a'], g['as'] if g['fin'] else '', g['hs'] if g['fin'] else '', g['h'], g.get('ya'), g.get('yh'),
        *[x for k, _ in GSTAT_COLS for x in (g.get('st') or {}).get(k, (None, None))])) + "'" for g in G)
    M2 = re.sub(r"const RAW=\[.*?\];", lambda _: f"const RAW=[\n{raw}];", M, count=1, flags=re.S)
    if M2 != M:
        open(fp, 'w', encoding='utf-8').write(M2)


def refresh_embedded(local):
    """Escribe en el HTML los datos y cortes vigentes de la hoja (lo que ve Google y quien abre sin conexión)."""
    main_p = os.path.join(SITE, 'index.html')
    M = open(main_p, encoding='utf-8').read()
    M0 = M
    # estadísticas por equipo
    try:
        # una sola fuente: FBA Stats vía Modo Blitz (build/data/equipos_stats_2026.json), la misma de rankings y comparador de equipos
        MBK = {'CETYS': 'CET', 'IPN AGS': 'AGU', 'IPN BURROS': 'BUR', 'CCM': 'CCM', 'CEM': 'CEM', 'GDL': 'GDL', 'MTY': 'MTY', 'PUE': 'PUE',
               'UAMN': 'LAN', 'UANC': 'LAC', 'UANL': 'TIG', 'UDLAP': 'UDL', 'UNAM': 'PUM', 'UVM': 'UVM'}
        TSJ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', f'equipos_stats_{YEAR}.json'), encoding='utf-8'))
        MAPF = {'J': 'J', 'rush': 'YDS TIER', 'pass': 'YDS AIRE', 'tot': 'YDS TOT', 'ypg': 'YDS/J', 'fd': '1y10 TOT', 'to': 'BP TOT', 'rushA': 'PERM TIER',
                'passA': 'PERM AIRE', 'totA': 'PERM TOT', 'yapg': 'PERM/J', 'pen': 'CAST', 'penY': 'YDS CAST'}
        T = {MBK[t['team']]: {a: t[b] for a, b in MAPF.items()} for t in TSJ['teams'] if t['team'] in MBK}
        cut = 'Semana 10'
        if len(T) >= 10:
            js = json.dumps(T, ensure_ascii=False)
            M = re.sub(r"let TSTATS=\{.*?\}\},TSTATS_CUT='[^']*'", lambda m: f"let TSTATS={js},TSTATS_CUT='{cut}'", M, count=1, flags=re.S)
        tr, tc = [], {}
        F = [('J', 'juegos'), ('rush', 'yds tierra'), ('pass', 'yds aire'), ('tot', 'yds totales'), ('ypg', 'yds por juego'), ('fd', 'primeros y diez'),
             ('to', 'perdidas de balon'), ('rushA', 'yds permitidas tierra'), ('passA', 'yds permitidas aire'), ('totA', 'yds permitidas'),
             ('yapg', 'yds permitidas por juego'), ('pen', 'castigos'), ('penY', 'yds de castigo')]
        T, cut = {}, ''
        for r in tr:
            k = r[0].strip().upper()
            if norm(k) == 'corte':
                cut = (r[1] if len(r) > 1 else '').strip()
            elif k in TEAMS:
                T[k] = {a: _fnum(r[tc[b]]) if b in tc and tc[b] < len(r) else None for a, b in F}
        if len(T) >= 10 and cut:
            js = json.dumps(T, ensure_ascii=False)
            M = re.sub(r"let TSTATS=\{.*?\}\},TSTATS_CUT='[^']*'", lambda m: f"let TSTATS={js},TSTATS_CUT='{cut}'", M, count=1, flags=re.S)
            for sl in SLUG.values():
                fp = os.path.join(SITE, 'equipos', sl, 'index.html')
                h = open(fp, encoding='utf-8').read()
                h2 = re.sub(r"let T=\{.*?\}\},CUT='[^']*'", lambda m: f"let T={js},CUT='{cut}'", h, count=1, flags=re.S)
                if h2 != h:
                    open(fp, 'w', encoding='utf-8').write(h2)
    except Exception as ex:
        print('aviso tstats:', ex)
    # líderes individuales (FBA Stats)
    try:
        lr, lc = rows_of(fetch('lideres', local))
        LCAT = json.loads(re.search(r'const LCAT=(\{.*?\});', M).group(1))
        cut, st = '', []
        for key, (cid, t, u, cols) in LCAT.items():
            rows = []
            for r in lr:
                g = lambda n: (r[lc[n]] if n in lc and lc[n] < len(r) else '').strip()
                if norm(g('categoria')) == 'corte':
                    cut = g('jugador') or cut
                if g('categoria').upper() != key or g('equipo').upper() not in TEAMS or not g('jugador'):
                    continue
                vals = [_fnum(g(c.lower())) for c in cols]
                if any(v is None for v in vals):
                    continue
                rows.append((_fnum(g('lugar')) or 99, [g('jugador'), g('equipo').upper(), _fnum(g('numero'))] + vals))
            if rows:
                st.append({'id': cid, 't': t, 'u': u, 'cols': cols, 'rows': [x for _, x in sorted(rows, key=lambda y: y[0])]})
        if len(st) >= 5 and cut:
            M = re.sub(r"let STATS_CUTOFF='[^']*';\nlet STATS=\[.*?\];\n", lambda m: f"let STATS_CUTOFF='{cut}';\nlet STATS={json.dumps(st, ensure_ascii=False)};\n", M, count=1, flags=re.S)
    except Exception as ex:
        print('aviso lideres:', ex)
    # jugadores a seguir: ahora los calcula jugadores.py con los datos de FBA (ya no la pestaña Jugadores)
    if M != M0:
        open(main_p, 'w', encoding='utf-8').write(M)
    # Nacional: tabla oficial y su corte
    try:
        np_ = os.path.join(SITE, 'nacional', 'index.html')
        N = open(np_, encoding='utf-8').read()
        tr, tc = rows_of(fetch('ntabla', local))
        cut, out = '', []
        for r in tr:
            g = lambda n: (r[tc[n]] if n in tc and tc[n] < len(r) else '').strip()
            if norm(r[0]) == 'corte':
                cut = (r[1] if len(r) > 1 else '').strip()
                continue
            if not g('clave'):
                continue
            out.append({'g': g('grupo'), 'k': g('clave').upper(), 'n': NFULL.get(g('clave').upper(), g('equipo')), 's': g('escuela'), 'w': _fnum(g('g')) or 0, 'l': _fnum(g('p')) or 0, 'pf': _fnum(g('pf')) or 0, 'pa': _fnum(g('pc')) or 0})
        if len(out) >= 15 and cut:
            N2 = re.sub(r"let TEAMS=\[.*?\],CUT='[^']*'", lambda m: f"let TEAMS={json.dumps(out, ensure_ascii=False)},CUT='{cut}'", N, count=1, flags=re.S)
            if N2 != N:
                open(np_, 'w', encoding='utf-8').write(N2)
    except Exception as ex:
        print('aviso nacional:', ex)


def po_status(k, G, last=None):
    """Estatus de playoffs para la página de equipo (cuando ya hay llave)."""
    po = [g for g in G if g['w'] in ('CF', 'SF', 'F')]
    if not po:
        return ''
    mine = [g for g in po if k in (g['a'], g['h'])]
    if not mine:
        if k == last:
            return f'<b>Desciende a la Conferencia Nacional para {YEAR + 1}</b>: terminó en último lugar de la temporada regular. <a href="/{YEAR + 1}/">Qué cambia en {YEAR + 1} →</a>'
        return f'No clasificó a playoffs en {YEAR}. <a href="/playoffs/">Ver la llave →</a>'
    lbl = {'CF': 'cuartos de final', 'SF': 'semifinales', 'F': 'la final'}
    for g in sorted(mine, key=lambda x: ['CF', 'SF', 'F'].index(x['w'])):
        if not g['fin']:
            o = g['h'] if g['a'] == k else g['a']
            return f'Juega {lbl[g["w"]]} contra {e(TEAMS[o]["n"])}. <a href="{game_path(g)}">Ver la previa del partido →</a>'
        won = (g['as'] > g['hs']) == (g['a'] == k)
        if not won:
            res = 'Finalista 2026' if g['w'] == 'F' else f'Eliminado en {lbl[g["w"]]}'
            o = g['h'] if g['a'] == k else g['a']
            my, ot = (g['as'], g['hs']) if g['a'] == k else (g['hs'], g['as'])
            return f'<b>{res}</b>: perdió {my}-{ot} contra {e(TEAMS[o]["n"])}. <a href="/playoffs/">Ver la llave →</a>'
        if g['w'] == 'F':
            return '<b>Campeón 2026 de los 14 Grandes.</b> <a href="/playoffs/">Ver la llave →</a>'
    return ''


try:
    HIST_EQ = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'historial_equipos.json'), encoding='utf-8')).items() if not k.startswith('_')}
except Exception:
    HIST_EQ = {}


def season_line(k, G, rows, done):
    """Resumen 2026 que va arriba de la descripción del equipo (escrita en pretemporada)."""
    i = next(j for j, r in enumerate(rows) if r['k'] == k)
    r = rows[i]
    parts = [f"{r['w']}-{r['l']} en temporada regular ({i + 1}.º lugar)"]
    po = [g for g in G if g['w'] in ('CF', 'SF', 'F') and k in (g['a'], g['h'])]
    lbl = {'CF': 'cuartos de final', 'SF': 'semifinales', 'F': 'la final'}
    for g in sorted(po, key=lambda x: ['CF', 'SF', 'F'].index(x['w'])):
        o = TEAMS[g['h'] if g['a'] == k else g['a']]['n']
        if not g['fin']:
            parts.append(f"juega {lbl[g['w']]} contra {o}")
            break
        my, ot = (g['as'], g['hs']) if g['a'] == k else (g['hs'], g['as'])
        if my < ot:
            parts.append(('subcampeón: perdió la final ' if g['w'] == 'F' else f"eliminado en {lbl[g['w']]}: ") + f"{my}-{ot} ante {o}")
            break
        if g['w'] == 'F':
            parts.append(f"campeón: ganó la final {my}-{ot} a {o}")
    if done and not po:
        parts.append(f"desciende a la Conferencia Nacional para {YEAR + 1}" if i == len(rows) - 1 else 'no clasificó a playoffs')
    return f'<b>{YEAR}:</b> ' + ' · '.join(parts) + '.'


def patch_team_facts(G):
    """Récord, lugar y puntos de temporada regular en el HTML de cada página de equipo (lo que ve Google)."""
    S = {k: {'k': k, 'w': 0, 'l': 0, 'pf': 0, 'pa': 0} for k in TEAMS}
    reg = []
    for g in G:
        if g['fin'] and g['w'] not in ('CF', 'SF', 'F'):
            for k, my, ot in ((g['a'], g['as'], g['hs']), (g['h'], g['hs'], g['as'])):
                S[k]['pf'] += my; S[k]['pa'] += ot
                S[k]['w' if my > ot else 'l'] += 1
            reg.append((g['a'], g['h'], g['as'], g['hs']))
    rows = tie_sort(list(S.values()), reg)
    n = 0
    for i, r in enumerate(rows):
        fp = os.path.join(SITE, 'equipos', SLUG[r['k']], 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        new = re.sub(r'(<b id="f-rec">)[^<]*', lambda m: m.group(1) + f"{r['w']}-{r['l']}", h)
        new = re.sub(r'(<b id="f-pos">)[^<]*', lambda m: m.group(1) + f"{i + 1}°", new)
        new = re.sub(r'(<b id="f-pf">)[^<]*', lambda m: m.group(1) + str(r['pf']), new)
        new = re.sub(r'(<b id="f-pa">)[^<]*', lambda m: m.group(1) + str(r['pa']), new)
        done = all(g['fin'] for g in G if g['w'] not in ('P', 'CF', 'SF', 'F')) and any(g['w'] in ('CF', 'SF', 'F') for g in G)
        st = po_status(r['k'], G, rows[-1]['k'] if done else None)
        y = season_line(r['k'], G, rows, done)
        hy = HIST_EQ.get(r['k'], {})
        if hy:
            y += ('<span class="yhist">' + ''.join(f'<span><b>{yr}:</b> {e(t)}</span>' for yr, t in sorted(hy.items(), reverse=True))
                  + '<small>Años anteriores: <a href="https://www.clarosports.com/futbol-americano/calendario-completo-onefa-2025/" rel="noopener">Claro Sports</a> y <a href="https://receptor.com.mx/2023/09/17/standings-liga-mayor-onefa-2023/" rel="noopener">Receptor</a>.</small></span>')
        new = re.sub(r'<p class="y26">.*?</p>', '', new, count=1, flags=re.S)
        new = re.sub(r'(<h2 style="font-size:(?:var\(--fs-28\)|28px);margin-top:22px">El equipo</h2>\s*<div class="card">)', lambda m: m.group(1) + f'<p class="y26">{y}</p>', new, count=1)
        bl = (INFO.get(r['k']) or [None] * 6)[5]
        if bl:  # la descripción del equipo (rumbo a la siguiente temporada) sale de INFO en site/index.html
            new = re.sub(r'(<p class="y26">.*?</p>)\s*<p(?: class="tblurb")?>.*?</p>', lambda m: m.group(1) + f'<p class="tblurb">{e(bl)}</p>', new, count=1, flags=re.S)
        if st:
            new = re.sub(r'<p class="sub" style="margin-top:8px"(?: id="po-st")?>.*?</p>', lambda m: f'<p class="sub" style="margin-top:8px" id="po-st">{st}</p>', new, count=1, flags=re.S)
        if new != h:
            open(fp, 'w', encoding='utf-8').write(new)
            n += 1
    return n


def pre_main(G):
    S = {k: {'k': k, 'w': 0, 'l': 0, 'pf': 0, 'pa': 0} for k in TEAMS}
    reg = []
    for g in G:
        if g['fin'] and g['w'] not in ('CF', 'SF', 'F'):
            for k, my, ot in ((g['a'], g['as'], g['hs']), (g['h'], g['hs'], g['as'])):
                S[k]['pf'] += my; S[k]['pa'] += ot
                S[k]['w' if my > ot else 'l'] += 1
            reg.append((g['a'], g['h'], g['as'], g['hs']))
    rows = tie_sort(list(S.values()), reg)
    lw = max([int(g['w']) for g in G if g['fin'] and g['w'].isdigit()] or [0])
    regdone = all(g['fin'] for g in G if g['w'].isdigit() or g['w'] == 'P')
    when = f'tabla final de temporada regular {YEAR}' if regdone and lw else f'tras la semana {lw}'
    h = [f'<div class="pre"><h2>Tabla de posiciones</h2><p class="sub">Liga Mayor ONEFA {YEAR} · Conferencia de los 14 Grandes · {when}</p>',
         '<div class="tbl-box"><table><thead><tr><th>#</th><th>Equipo</th><th>G-P</th><th class="hm">PF</th><th class="hm">PC</th><th>Dif</th></tr></thead><tbody>']
    for i, r in enumerate(rows):
        d = r['pf'] - r['pa']
        h.append(f'<tr class="row"><td class="pos">{i + 1}</td><td class="team"><div class="tname">{badge(r["k"], 30)}<span><a href="/equipos/{SLUG[r["k"]]}/" style="color:inherit;text-decoration:none">{e(TEAMS[r["k"]]["n"])}</a></span></div></td><td class="rec">{r["w"]}-{r["l"]}</td><td class="hm">{r["pf"]}</td><td class="hm">{r["pa"]}</td><td>{"+" if d > 0 else ""}{d}</td></tr>')
        if i == 7:
            h.append('<tr class="cut"><td colspan="6"><div class="cutline"><b>Línea de corte · cuartos de final</b></div></td></tr>')
    h.append('</tbody></table></div>')
    po = [g for g in G if g['w'] in ('CF', 'SF', 'F')]
    def li(g):
        sc = f' {g["as"]}-{g["hs"]}' if g['fin'] else f' · {e(g["d"])} {e(g["t"])} h'
        return f'<li><a href="{game_path(g)}">{e(wk_label(g["w"]))}: {e(TEAMS[g["a"]]["n"])} en {e(TEAMS[g["h"]]["n"])}</a>{sc}</li>'
    if po:
        h.append('<h3>Playoffs</h3><ul>' + ''.join(li(g) for g in po) + '</ul>')
    else:
        cur = [g for g in G if g['w'] == str(lw + 1)] or [g for g in G if g['w'] == str(lw)]
        if cur:
            h.append(f'<h3>Semana {e(cur[0]["w"])}</h3><ul>' + ''.join(li(g) for g in cur) + '</ul>')
    h.append(f'<p class="sub"><a href="/juegos/{YEAR}/">Todos los resultados de la temporada {YEAR}</a> · <a href="/nacional/">Conferencia Nacional</a> · <a href="/historia/">Historia y campeones</a></p></div>')
    return ''.join(h)


def pre_nac(local):
    tr, tc = rows_of(fetch('ntabla', local))
    jr, jc = rows_of(fetch('njuegos', local))
    if not tr or 'clave' not in tc:
        return None
    v = lambda r, c, n: (r[c[n]] if n in c and c[n] < len(r) else '').strip()
    T, cut = [], ''
    for r in tr:
        if norm(r[0]) == 'corte':
            cut = (r[1] if len(r) > 1 else '').strip(); continue
        k = v(r, tc, 'clave').upper()
        if not k:
            continue
        n = lambda x: int(re.sub(r'[^0-9-]', '', x) or 0)
        T.append({'k': k, 'g': v(r, tc, 'grupo'), 'n': NFULL.get(k, v(r, tc, 'equipo') or k), 's': v(r, tc, 'escuela'),
                  'w': n(v(r, tc, 'g')), 'l': n(v(r, tc, 'p')), 'pf': n(v(r, tc, 'pf')), 'pa': n(v(r, tc, 'pc'))})
    if len(T) < 15:
        return None
    name = {t['k']: t['n'] for t in T}
    games, po = [], []
    for r in jr:
        rd = re.sub(r'^S(EMANA)?\s*(?=\d)', '', v(r, jc, 'ronda').upper())
        a, hh = v(r, jc, 'visitante').upper(), v(r, jc, 'local').upper()
        A, H = num(v(r, jc, 'pts visitante')), num(v(r, jc, 'pts local'))
        fin = norm(v(r, jc, 'estado')) == 'final' and A is not None and H is not None
        if rd.isdigit() and fin:
            games.append((a, hh, A, H))
        elif rd in ('CF', 'SF', 'F') and a in name and hh in name:
            po.append((rd, a, hh, A if fin else None, H if fin else None, v(r, jc, 'fecha'), v(r, jc, 'hora')))
    if any(x[0] == 'F' and x[3] is not None for x in po):
        cut = 'Tabla final de temporada regular'
    h = [f'<div class="pre"><h2>Tabla de posiciones</h2><p class="sub">Conferencia Nacional · Liga Mayor ONEFA {YEAR}{" · " + e(cut.lower()) if cut else ""}</p>']
    for grp in [x for x in dict.fromkeys(t['g'] for t in T) if x]:
        rows = tie_sort([t for t in T if t['g'] == grp], games)
        h.append(f'<h4 class="br-round">Grupo {e(grp)}</h4><div class="tbl-box" style="margin-bottom:12px"><table><thead><tr><th>#</th><th>Equipo</th><th>G-P</th><th class="hm">PF</th><th class="hm">PC</th><th>Dif</th></tr></thead><tbody>')
        for i, t in enumerate(rows):
            d_ = t['pf'] - t['pa']
            h.append(f'<tr class="row"><td class="pos">{i + 1}</td><td class="team"><div class="tname"><img src="/img/N_{t["k"]}.png" alt="{e(t["n"])}" width="30" height="30"><span>{e(t["n"])}</span></div></td><td class="rec">{t["w"]}-{t["l"]}</td><td class="hm">{t["pf"]}</td><td class="hm">{t["pa"]}</td><td>{"+" if d_ > 0 else ""}{d_}</td></tr>')
        h.append('</tbody></table></div>')
    if po:
        RN = {'CF': 'Cuartos de final', 'SF': 'Semifinal', 'F': 'Final'}
        h.append('<h3>Playoffs</h3><ul>' + ''.join(
            f'<li>{RN[rd]}: {e(name[a])} en {e(name[hh])}' + (f' {A}-{H}' if A is not None else f' · {e(d)} {e(re.sub(r"\s*hrs?$", "", t))}') + '</li>'
            for rd, a, hh, A, H, d, t in po) + '</ul>')
    h.append('<p class="sub"><a href="/">Conferencia de los 14 Grandes</a> · <a href="/historia/">Historia y campeones</a></p></div>')
    return ''.join(h)


NWK = {'CF': 'cuartos-de-final', 'SF': 'semifinales', 'F': 'final'}
NRN = {'CF': 'Cuartos de final', 'SF': 'Semifinal', 'F': 'Final'}


def nslug(x):
    x = unicodedata.normalize('NFD', x)
    x = ''.join(c for c in x if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'[^a-z0-9]+', '-', x).strip('-')


def nac_path(w, a, h):
    return f"/nacional/juegos/{YEAR}/{NWK.get(w, 'semana-' + w)}/{nslug(NFULL.get(a, a))}-vs-{nslug(NFULL.get(h, h))}/"


def nbadge(k, size=64):
    return f'<img src="/img/N_{k}.png" alt="Escudo de {e(NFULL.get(k, k))}" width="{size}" height="{size}">'


def nac_pages(local):
    """Páginas fijas de los partidos de la Conferencia Nacional, con el mismo formato que las de los 14 Grandes."""
    tr, tc = rows_of(fetch('ntabla', local))
    jr, jc = rows_of(fetch('njuegos', local))
    if not jr:
        return []
    v = lambda r, c, n: (r[c[n]] if n in c and c[n] < len(r) else '').strip()
    rec = {}
    for r in tr:
        k = v(r, tc, 'clave').upper()
        if k:
            rec[k] = (v(r, tc, 'g'), v(r, tc, 'p'))
    M = open(os.path.join(SITE, 'nacional', 'index.html'), encoding='utf-8').read()
    m = re.search(r'const STAFF=\{(.*?)\};', M, re.S)
    STAFF = {k: (a, b) for k, a, b in re.findall(r"(\w{3}):\['([^']*)','([^']*)'\]", m.group(1))} if m else {}
    rd = lambda x: re.sub(r'^S(EMANA)?\s*(?=\d)', '', x.upper())
    PL = {}
    try:
        ar, ac = rows_of(fetch('anotaciones', local))
        av = lambda r, n: (r[ac[n]] if n in ac and ac[n] < len(r) else '').strip()
        for r in ar:
            t, k = av(r, 'equipo').upper(), norm(av(r, 'tipo'))
            if t not in NFULL or not k:
                continue
            qs = av(r, 'cuarto').upper()
            q = 9 if qs in ('', '?') else 5 if qs in ('TE', 'OT') else num(qs)
            if not q or not (1 <= q <= 5 or q == 9):
                continue
            x = norm(av(r, 'extra'))
            pts = 6 if k.startswith('td') else 3 if k == 'fg' else 2 if k == 'safety' else 0
            pts += (1 if x == 'pat bueno' else 2 if x == '2 pts bueno' else 0) if k.startswith('td') else 0
            key = (rd(av(r, 'semana')), av(r, 'visitante').upper(), av(r, 'local').upper())
            PL.setdefault(key, []).append({'q': q, 't': t, 'k': k, 'j': ' '.join(av(r, 'jugador').split()) or 'Sin nombre en la crónica',
                                           'p': ' '.join(av(r, 'pase de').split()), 'y': av(r, 'yardas'), 'x': x, 'pts': pts, 'id': av(r, 'id jugador')})
    except Exception:
        pass
    out, paths = [], {}
    for r in jr:
        w, a, h = rd(v(r, jc, 'ronda')), v(r, jc, 'visitante').upper(), v(r, jc, 'local').upper()
        if a not in NFULL or h not in NFULL or not (w.isdigit() or w in NWK):
            continue
        A, H = num(v(r, jc, 'pts visitante')), num(v(r, jc, 'pts local'))
        st = norm(v(r, jc, 'estado'))
        fin = st == 'final' and A is not None and H is not None
        g = {'w': w, 'a': a, 'h': h, 'as': A if fin else None, 'hs': H if fin else None, 'fin': fin, 'live': st == 'en vivo',
             'd': v(r, jc, 'fecha'), 't': re.sub(r'\s*hrs?\.?$', '', v(r, jc, 'hora')), 'det': v(r, jc, 'detalle'),
             'tv': v(r, jc, 'transmision') or v(r, jc, 'tv'), 'lk': v(r, jc, 'link'),
             'ya': num(v(r, jc, 'yds visitante')), 'yh': num(v(r, jc, 'yds local')),
             'st': {k: (num(v(r, jc, c + ' visitante')), num(v(r, jc, c + ' local'))) for k, c in GSTAT_COLS}}
        p = nac_path(w, a, h)
        paths[f'{w}-{a}-{h}'] = p
        out.append((p, write(p, nac_game_page(g, PL.get((w, a, h), []), rec, STAFF, p))))
    GS = []
    for r in jr:
        w, a, h = rd(v(r, jc, 'ronda')), v(r, jc, 'visitante').upper(), v(r, jc, 'local').upper()
        if a in NFULL and h in NFULL and (w.isdigit() or w in NWK):
            A, H = num(v(r, jc, 'pts visitante')), num(v(r, jc, 'pts local'))
            fin = norm(v(r, jc, 'estado')) == 'final' and A is not None and H is not None
            GS.append({'w': w, 'a': a, 'h': h, 'as': A if fin else None, 'hs': H if fin else None, 'fin': fin, 'd': v(r, jc, 'fecha'), 'det': v(r, jc, 'detalle'), 'tv': v(r, jc, 'transmision') or v(r, jc, 'tv'),
                       't': re.sub(r'\s*hrs?\.?$', '', v(r, jc, 'hora'))})
    try:
        hub = nac_season_page(GS)
        out.append((hub[0], write(*hub)))
        out += nac_week_pages(GS)
        hub = nac_playoffs_page(GS, tr, tc)
        out.append((hub[0], write(*hub)))
    except Exception as ex:
        print('calendario de la Nacional: error', ex)
    try:
        out += nac_team_pages(GS, tr, tc, STAFF, paths, M, local)
    except Exception as ex:
        print('páginas de equipos de la Nacional: error', ex)
    js = 'const NPATHS=' + json.dumps(paths, separators=(',', ':')) + ';'
    js += 'const NSLUG=' + json.dumps(NSLUG, separators=(',', ':')) + ';'
    M = re.sub(r'const NSLUG=\{.*?\};', '', M, count=1)
    M2 = re.sub(r'const NPATHS=\{.*?\};', lambda _: js, M, count=1) if 'const NPATHS=' in M else M.replace('function openGame(', js + '\nfunction openGame(', 1)
    if M2 != M:
        open(os.path.join(SITE, 'nacional', 'index.html'), 'w', encoding='utf-8').write(M2)
    return out



def nac_card(g):
    aL = g['fin'] and g['as'] < g['hs']
    hL = g['fin'] and g['hs'] < g['as']
    when = f"{g['d']} · {g['t']} h" if g.get('t') else g['d']
    meta = (('Final · ' + g['d']) if g['d'] else 'Final') if g['fin'] else (when or 'Por definir')
    if g['fin'] and re.search(r'tiempo extra|\bOT\b|\bTE\b', g.get('det') or '', re.I):
        meta += ' · Tiempo extra'
    if g.get('tv'):
        meta += ' · TV: ' + g['tv']
    r = lambda k, sc, l: f'<div class="r{" l" if l else ""}"><img src="/img/N_{k}.png" alt="" width="26" height="26">{e(NFULL[k])}</div><div class="s">{sc if g["fin"] else ""}</div>'
    return f'<a class="wg" href="{nac_path(g["w"], g["a"], g["h"])}"><div class="m">{e(meta)}</div>{r(g["a"], g["as"], aL)}{r(g["h"], g["hs"], hL)}<span class="wg-r">{"Resumen" if g["fin"] else "Previa"} →</span></a>'


def nac_playoffs_page(GS, tr=(), tc=None):
    """/nacional/playoffs/: mismas tarjetas que el calendario de la Nacional, solo cuartos, semifinales y final."""
    path = '/nacional/playoffs/'
    rs = [w for w in ('CF', 'SF', 'F') if any(g['w'] == w for g in GS)]
    fin = [g for g in GS if g['w'] == 'F' and g['fin']]
    nav, bld = crumbs([('Inicio', '/'), ('Nacional', '/nacional/'), (f'Playoffs {YEAR}', path)])
    # siembra como en el inicio de la Nacional: 1.º de cada grupo, luego los 2.º, luego los 2 mejores 3.º
    tc = tc or {}
    vv = lambda r, n: (r[tc[n]] if n in tc and tc[n] < len(r) else '').strip()
    TT = [{'k': vv(r, 'clave').upper(), 'g': vv(r, 'grupo'), 'w': num(vv(r, 'g')) or 0, 'l': num(vv(r, 'p')) or 0, 'pa': num(vv(r, 'pc')) or 0} for r in tr if vv(r, 'clave').upper() in NFULL]
    regn = [g for g in GS if g['w'] not in ('CF', 'SF', 'F')]
    grupos = []
    for t in TT:
        if t['g'] not in grupos:
            grupos.append(t['g'])
    by = {g_: sort_g([t for t in TT if t['g'] == g_], regn) for g_ in grupos}
    alls = (sort_g([by[g_][0] for g_ in grupos if by[g_]], regn) + sort_g([by[g_][1] for g_ in grupos if len(by[g_]) > 1], regn)
            + sort_g([by[g_][2] for g_ in grupos if len(by[g_]) > 2], regn)[:2])
    seeds = [t['k'] for t in alls]
    cfk = {k for g in GS if g['w'] == 'CF' for k in (g['a'], g['h'])}
    if len(cfk) >= 8:
        seeds = [k for k in seeds if k in cfk] + [k for k in cfk if k not in seeds]
    sd = {k: i + 1 for i, k in enumerate(seeds)}
    cfg = [g for g in GS if g['w'] == 'CF']
    if len(cfg) == 4 and not all(sd.get(g['a'], 0) + sd.get(g['h'], 0) == 9 for g in cfg):
        # la ONEFA armó otros cruces: los locales de cuartos son la siembra 1 a 4 (en el orden de arriba) y su rival es 9 menos
        hosts = sorted((g['h'] for g in cfg), key=lambda k: sd.get(k, 99))
        sd = {k: i + 1 for i, k in enumerate(hosts)}
        for g in cfg:
            sd[g['a']] = 9 - sd[g['h']]
    body = nav
    champ = (NFULL[fin[0]['a']] if fin[0]['as'] > fin[0]['hs'] else NFULL[fin[0]['h']]) if fin else ''
    if champ:
        body += f'<div class="champb"><span>Campeón {YEAR} · Conferencia Nacional</span><b>{e(champ)}</b></div>'
    body += f'<h1 class="gm-h1">Playoffs Conferencia Nacional {YEAR}</h1><p class="gm-meta">Liga Mayor ONEFA · Conferencia Nacional · cuartos de final, semifinales y final. <a href="/nacional/tabla/">Tabla final →</a></p>'
    if rs:
        gu = lambda w: sorted([dict(g, url=nac_path(g['w'], g['a'], g['h'])) for g in GS if g['w'] == w], key=lambda g: min(sd.get(g['a'], 99), sd.get(g['h'], 99)))
        cf, sf, fi = gu('CF'), gu('SF'), gu('F')[:1]
        champk = ((fi[0]['a'] if fi[0]['as'] > fi[0]['hs'] else fi[0]['h']) if fi and fi[0]['fin'] else None)
        body += bracket_html([('Cuartos de final', [(f'Juego {i + 1}', cf[i] if i < len(cf) else None) for i in range(4)]),
                              ('Semifinales', [(f'Semifinal {i + 1}', sf[i] if i < len(sf) else None) for i in range(2)]),
                              ('Final', [('Final', fi[0] if fi else None)])],
                             lambda k: sd.get(k), lambda k: NFULL[k], lambda k: f'/img/N_{k}.png', champk, f'Campeón {YEAR} · Nacional',
                             'El número es la siembra: primero los líderes de grupo, luego los segundos y los dos mejores terceros. En semifinales se vuelve a sembrar.')
        body += '<h2 style="font-size:var(--fs-28);margin-top:22px">Resultados</h2>'
    if not rs:
        body += '<p class="sub">Los playoffs aún no empiezan.</p>'
    for w in rs:
        body += f'<h2 style="font-size:var(--fs-28);margin-top:20px">{e(NRN.get(w, w))}</h2><div class="wlist">' + ''.join(nac_card(g) for g in GS if g['w'] == w) + '</div>'
    body += f'<p class="sub" style="margin-top:14px"><a href="/nacional/juegos/{YEAR}/">Calendario completo →</a> · <a href="/playoffs/">Playoffs de los 14 Grandes →</a> · <a href="/lfa/playoffs/">Playoffs de la LFA →</a></p>'
    title = f'Playoffs Conferencia Nacional ONEFA {YEAR}: resultados de cuartos, semifinales y final'
    desc = f'Resultados de los playoffs {YEAR} de la Conferencia Nacional de la Liga Mayor ONEFA: cuartos de final, semifinales y final' + (f', con el campeón {champ}.' if champ else '.')
    return path, page(title, desc, path, body, [bld])


def nac_season_page(GS):
    """/nacional/juegos/2026/: calendario y resultados de la Conferencia Nacional, con las mismas tarjetas que el de los 14 Grandes."""
    path = f'/nacional/juegos/{YEAR}/'
    order = lambda w: (0, int(w)) if str(w).isdigit() else (1, ['CF', 'SF', 'F'].index(w) if w in ('CF', 'SF', 'F') else 9)
    weeks = sorted({g['w'] for g in GS}, key=order)
    card = nac_card
    title = f'Calendario y resultados Conferencia Nacional ONEFA {YEAR}'
    desc = f'Calendario completo y resultados de la temporada {YEAR} de la Conferencia Nacional de la Liga Mayor ONEFA: temporada regular y playoffs.'
    nav, bld = crumbs([('Inicio', '/'), ('Nacional', '/nacional/'), (f'Calendario {YEAR}', path)])
    body = nav + f'<h1 class="gm-h1">Calendario y resultados {YEAR}</h1><p class="gm-meta">Liga Mayor ONEFA · Conferencia Nacional · temporada regular y playoffs</p>'
    for w in weeks:
        body += (f'<h2 style="font-size:var(--fs-28);margin-top:20px"><a href="/nacional/juegos/{YEAR}/{NWK.get(w, "semana-" + str(w))}/" style="color:inherit;text-decoration:none">{e(NRN.get(w, "Semana " + str(w)))} →</a></h2>'
                 '<div class="wlist">' + ''.join(card(g) for g in GS if g['w'] == w) + '</div>')
    body += '<p class="sub" style="margin-top:14px"><a href="/nacional/tabla/">Tabla de posiciones de la Nacional →</a> · <a href="/juegos/' + str(YEAR) + '/">Calendario de los 14 Grandes →</a></p>'
    return path, page(title, desc, path, body, [bld], og_img=season_og(path, 'nac', GS, lambda k: NFULL.get(k, k), lambda k: f'/img/N_{k}.png', 'F'))


def nac_week_pages(GS):
    """/nacional/juegos/2026/semana-N/: una página por semana, igual que en los 14 Grandes (pestañas de semanas y tarjetas)."""
    order = lambda w: (0, int(w)) if str(w).isdigit() else (1, ['CF', 'SF', 'F'].index(w) if w in ('CF', 'SF', 'F') else 9)
    weeks = sorted({g['w'] for g in GS}, key=order)
    lab = lambda x: {'CF': 'Cuartos', 'SF': 'Semis', 'F': 'Final'}.get(x, 'S' + str(x))
    out = []
    for w in weeks:
        gs = [g for g in GS if g['w'] == w]
        wl = NRN.get(w, f'Semana {w}')
        path = f'/nacional/juegos/{YEAR}/{NWK.get(w, "semana-" + str(w))}/'
        done = [g for g in gs if g['fin']]
        if done and len(done) == len(gs):
            title = f'Resultados Conferencia Nacional ONEFA {YEAR} · {wl}'
            desc = f'Todos los resultados de la {wl.lower()} de la Conferencia Nacional {YEAR}: ' + '; '.join(f"{NFULL[g['a']]} {g['as']}-{g['hs']} {NFULL[g['h']]}" for g in gs) + '.'
        else:
            title = f'Conferencia Nacional ONEFA {YEAR} · {wl}: partidos, horarios y resultados'
            desc = f'Partidos de la {wl.lower()} de la Conferencia Nacional {YEAR}: ' + '; '.join(f"{NFULL[g['a']]} vs {NFULL[g['h']]}" for g in gs) + '.'
        nav, bld = crumbs([('Inicio', '/'), ('Nacional', '/nacional/'), (crumb_wl(w), path)])
        wn = '<nav class="wnav" aria-label="Semanas">' + ''.join(f'<a{" class=\"on\"" if x == w else ""} href="/nacional/juegos/{YEAR}/{NWK.get(x, "semana-" + str(x))}/">{lab(x)}</a>' for x in weeks) + '</nav>'
        body = nav + f'<h1 class="gm-h1">Conferencia Nacional {YEAR} · {e(wl)}</h1><p class="gm-meta">Resultados, horarios y dónde ver los partidos de la Conferencia Nacional.</p>'
        body += wn + '<div class="wlist">' + ''.join(nac_card(g) for g in gs) + '</div>'
        body += '<p class="sub" style="margin-top:14px"><a href="/nacional/tabla/">Ver la tabla de posiciones →</a></p>'
        lst = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': title, 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'url': URL + nac_path(g['w'], g['a'], g['h']), 'name': f"{NFULL[g['a']]} vs {NFULL[g['h']]}"} for i, g in enumerate(gs)]}
        import ogcards as O   # plantilla SECCIÓN: los partidos de la semana (ganador con su escudo)
        og = O.section(path + 'og.png', 'nac', f'{wl} · {YEAR}', f'{len(gs)} partidos · {len(done)} con resultado' if done else f'{len(gs)} partidos · horarios y dónde ver', O.week_rows(
            [(NFULL[g['a']], NFULL[g['h']], f"/img/N_{g['a']}.png", f"/img/N_{g['h']}.png", g['as'] if g['fin'] else None, g['hs'] if g['fin'] else None) for g in gs]))
        out.append((path, write(path, page(title, desc, path, body, [lst, bld], og_img=og))))
    return out


def prog_html(slug_):
    """Sección 'El programa' (fundación, ligas anteriores y momentos clave) desde build/data/programas.json."""
    try:
        P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'programas.json'), encoding='utf-8'))
    except Exception:
        return ''
    pg = P.get(slug_)
    if not pg:
        return ''
    return ('<h3 style="margin:16px 0 6px;font-size:var(--fs-20)">El programa</h3>' + ''.join(f'<p>{e(t)}</p>' for t in pg['txt'])
            + '<p class="sub" style="font-size:var(--fs-12);margin-top:4px">Fuentes: ' + ' · '.join((f'<a href="{e(u)}" rel="noopener">{e(n)}</a>' if u else e(n)) for n, u in pg['src']) + '</p>')

NHIST_ALIAS = {'Búhos IPN': 'BUH', 'Frailes UT': 'FRA', 'Potros Salvajes UAEMéx': 'PSA', 'Águilas UACH': 'UCH', 'Lobos UAdeC': 'UAC',
               'Pumas Acatlán': 'PAC', 'Leones Anáhuac Querétaro': 'LQR'}


def nac_titles():
    """Años en que cada equipo de la Nacional fue campeón de la conferencia (de la página de Historia)."""
    out = {}
    try:
        h = open(os.path.join(SITE, 'historia', 'index.html'), encoding='utf-8').read()
        j = h.find('Campeones de la Conferencia Nacional</h3>')
        seg = h[j:h.find('</table>', j)]
        for y, n in re.findall(r'<td class="pos num">(\d{4})</td><td class="team">.*?(?:<a [^>]*>|<span>)([^<]+)<', seg):
            k = NHIST_ALIAS.get(re.sub(r'\s*\(.*?\)', '', n).strip())
            if k:
                out.setdefault(k, []).append(int(y))
    except Exception:
        pass
    return out


def nac_team_pages(GS, tr, tc, STAFF, paths, M, local):
    """Página completa de cada equipo de la Conferencia Nacional (/nacional/equipos/<equipo>/)."""
    v = lambda r, n: (r[tc[n]] if n in tc and tc[n] < len(r) else '').strip()
    T, order = {}, {}
    for r in tr:
        k = v(r, 'clave').upper()
        if k not in NFULL:
            continue
        g = v(r, 'grupo')
        order.setdefault(g, []).append(k)
        T[k] = {'g': g, 'w': num(v(r, 'g')) or 0, 'l': num(v(r, 'p')) or 0, 'pf': num(v(r, 'pf')) or 0, 'pa': num(v(r, 'pc')) or 0, 's': v(r, 'escuela'),
                'gd': num(v(r, 'g por default')) or 0}   # victorias por default: ya vienen dentro de G (récord oficial)
    m = re.search(r'let TSTATS=(\{.*?\}\})[,;]', M)
    TS = json.loads(m.group(1)) if m else {}
    L = {}
    try:
        lr, lc = rows_of(fetch('nlideres', local))
        lv = lambda r, n: (r[lc[n]] if n in lc and lc[n] < len(r) else '').strip()
        CAT = {'QB': ('Pase', lambda r: f"{lv(r, 'yds')} yds · {lv(r, 'td') or 0} TD"), 'RB': ('Tierra', lambda r: f"{lv(r, 'yds')} yds · {lv(r, 'td') or 0} TD"),
               'WR': ('Recepción', lambda r: f"{lv(r, 'rec')} rec · {lv(r, 'yds')} yds"), 'YM': ('Yardas totales', lambda r: f"{lv(r, 'yds')} yds"),
               'TK': ('Tackles', lambda r: f"{lv(r, 'tack')} tackles"), 'SK': ('Sacks', lambda r: f"{lv(r, 'sack')} sacks"), 'IN': ('Intercepciones', lambda r: f"{lv(r, 'int')} INT"),
               'PT': ('Puntos', lambda r: f"{lv(r, 'pts')} pts"), 'FG': ('Goles de campo', lambda r: f"{lv(r, 'fg')} FG")}
        for r in lr:
            c, k = lv(r, 'categoria').upper(), lv(r, 'equipo').upper()
            if c in CAT and k in NFULL:
                L.setdefault(k, []).append((CAT[c][0], lv(r, 'lugar'), lv(r, 'jugador'), lv(r, 'numero'), CAT[c][1](r)))
    except Exception:
        pass
    TT = nac_titles()
    try:
        NEQ = {kk: vv for kk, vv in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'nacional_equipos.json'), encoding='utf-8')).items() if not kk.startswith('_')}
    except Exception:
        NEQ = {}
    mt = re.search(r'const TIT=\{(.*?)\};', M, re.S)
    TIT = {kk: re.findall(r"\['([^']*)','([^']*)'\]", body_) for kk, body_ in re.findall(r"(\w{3}):\[(.*?\])\](?=,\w{3}:|$)", mt.group(1))} if mt else {}
    PO = {'CF': 'cuartos de final', 'SF': 'semifinales', 'F': 'la final'}
    out = []
    keys = sorted(NFULL, key=lambda k: norm(NFULL[k]))
    for k in keys:
        if k not in T:
            continue
        t, n, path = T[k], NFULL[k], nteam_path(k)
        pos = order[t['g']].index(k) + 1
        mine = [g for g in GS if k in (g['a'], g['h'])]
        mine.sort(key=lambda g: int(g['w']) if g['w'].isdigit() else {'CF': 20, 'SF': 21, 'F': 22}[g['w']])
        st = ''
        po = [g for g in mine if g['w'] in PO]
        for g in po:
            o = NFULL[g['h'] if g['a'] == k else g['a']]
            if not g['fin']:
                st = f'Juega {PO[g["w"]]} contra {o}.'
                break
            my, ot = (g['as'], g['hs']) if g['a'] == k else (g['hs'], g['as'])
            if my < ot:
                st = (f'<b>Subcampeón {YEAR}</b>: perdió la final {my}-{ot} ante {e(o)}.' if g['w'] == 'F' else f'<b>Eliminado en {PO[g["w"]]}</b>: perdió {my}-{ot} contra {e(o)}.')
                break
            if g['w'] == 'F':
                st = f'<b>Campeón de la Conferencia Nacional {YEAR}</b>: ganó la final {my}-{ot} a {e(o)}' + (f' ({e(g["det"][:1].lower() + g["det"][1:])})' if g.get('det') else '') + '. Sube a los 14 Grandes.'
        if not po and any(g['w'] in PO for g in GS):
            st = 'No clasificó a playoffs.'
        nav, ld_b = crumbs([('Inicio', '/'), ('Nacional', '/nacional/'), ('Equipos', '/nacional/#equipos'), (n, None)])
        S = STAFF.get(k)
        body = nav + (f'<div class="hero"><img class="badge" src="/img/N_{k}.png" alt="Escudo de {e(n)}" width="72" height="72" style="width:72px;height:72px;image-rendering:pixelated">'
                      f'<div><h1>{e(n)}</h1><div class="sub" style="margin:4px 0 0">{e(t["s"])} · Grupo {e(t["g"])} · Conferencia Nacional {YEAR}</div></div></div>')
        body += ('<style>.tfav{font:inherit;font-family:var(--display,"Barlow Condensed"),sans-serif;font-weight:700;font-size:var(--fs-14);letter-spacing:.05em;text-transform:uppercase;background:var(--surface,transparent);color:var(--ink);'
                 'border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:4px;padding:8px 12px;cursor:pointer;margin:12px 0 0;display:block}.tfav.on{color:var(--accent);border-color:var(--accent)}'
                 '.hero>div{min-width:0}.hero h1{overflow-wrap:break-word}@media (max-width:480px){.hero h1{font-size:var(--fs-28)!important}}'
                 '.nld{display:grid;grid-template-columns:1fr 1fr;gap:8px}@media (max-width:560px){.nld{grid-template-columns:1fr}}.nld div{background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:10px 12px}'
                 '.nld span{display:block;font-size:var(--fs-12);letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}.nld b{display:block;font-size:var(--fs-16)}.nld small{color:var(--muted)}</style>'
                 f'<button type="button" class="tfav" id="tfav" data-k="{k}">☆ Marcar como mi equipo</button>'
                 '<script>(function(){const b=document.getElementById("tfav"),k=b.dataset.k,K="lmu-fav-nac";const get=()=>{try{return localStorage.getItem(K)}catch(e){return null}};'
                 'const paint=()=>{const on=get()===k;b.classList.toggle("on",on);b.innerHTML=on?"★ Es mi equipo":"☆ <span class=shw>Marcar como </span>mi equipo"};'
                 'b.addEventListener("click",()=>{const on=get()===k;try{on?localStorage.removeItem(K):localStorage.setItem(K,k)}catch(e){}try{gtag("event",on?"quitar_favorito":"equipo_favorito",{liga:"NAC",equipo:k})}catch(e){}paint()});paint()})()</script>')
        body += (f'<div class="facts4 num"><div><b>{t["w"]}-{t["l"]}</b><span>Récord</span></div><div><b>{pos}°</b><span>Grupo {e(t["g"])}</span></div>'
                 f'<div><b>{t["pf"]}</b><span>Pts a favor</span></div><div><b>{t["pa"]}</b><span>Pts en contra</span></div></div>')
        if st:
            body += f'<p class="sub" style="margin-top:8px">{st} <a href="/nacional/playoffs/">Ver la llave →</a></p>'
        x = TS.get(k)
        if x and x.get('J'):
            J = x['J']
            f1 = lambda a: f'{a / J:.1f}'
            rows = [('Yardas por juego', f1(x['tot'])), ('Por tierra por juego', f1(x['rush'])), ('Por aire por juego', f1(x['pass'])), ('Primeros downs', x['fd']),
                    ('Yardas permitidas por juego', f1(x['totA'])), ('Por tierra permitidas', f1(x['rushA'])), ('Por aire permitidas', f1(x['passA'])), ('Balones perdidos', x['to'])]
            body += ('<!--TS--><h2 style="font-size:var(--fs-28);margin-top:22px">Estadísticas del equipo</h2><p class="sub" style="margin:-2px 0 8px">Temporada regular ' + str(YEAR) + f' ({J} juegos). Fuente: FBA Stats (Uriel González).</p>'
                     '<div class="facts4 num">' + ''.join(f'<div><b>{val}</b><span>{lb}</span></div>' for lb, val in rows) + '</div><!--/TS-->')
        cal = ''
        NREGW = sorted({int(x['w']) for x in GS if str(x['w']).isdigit()})
        nbyes = [w for w in NREGW if w not in {int(x['w']) for x in mine if str(x['w']).isdigit()}]
        bye_row = lambda w: f'<tr class="descanso"><td class="pos">S{w}</td><td class="team" style="color:var(--muted)">Descanso</td><td class="r num" style="color:var(--muted)">—</td></tr>'
        for g in mine:
            while nbyes and (not str(g['w']).isdigit() or int(g['w']) > nbyes[0]):
                cal += bye_row(nbyes.pop(0))
            home = g['h'] == k
            o = g['a'] if home else g['h']
            lbl = NRN.get(g['w'], f"S{g['w']}")
            gp = paths.get(f"{g['w']}-{g['a']}-{g['h']}")
            if g['fin']:
                my, ot = (g['hs'], g['as']) if home else (g['as'], g['hs'])
                res = f'{"G" if my > ot else "P"} {my}-{ot}'
            else:
                res = e(g['d'] or 'Por definir')
            res = f'<a href="{gp}">{res}</a>' if gp else res
            cal += f'<tr><td class="pos">{e(lbl)}</td><td class="team"><a href="{nteam_path(o)}">{"vs" if home else "en"} {e(NFULL[o])}</a></td><td class="r num">{res}</td></tr>'
        cal += ''.join(bye_row(w) for w in nbyes)
        gd = T.get(k, {}).get('gd', 0)
        if gd:   # el récord oficial cuenta victorias que no aparecen como partido (el rival no se presentó)
            cal += (f'<tr class="descanso"><td class="pos">—</td><td class="team">Victoria por default (no se jugó)</td>'
                    f'<td class="r num">G por default{" ×" + str(gd) if gd > 1 else ""}</td></tr>')
        cal_html = (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Calendario y resultados {YEAR}</h2><div class="tbl-box"><table class="cal"><thead><tr><th>Sem</th><th>Rival</th><th>Resultado</th></tr></thead><tbody>{cal}</tbody></table></div>')
        NE = dict(NEQ.get(k, {}))
        if NE.get('txt'):
            NE['txt'] = DR.clean(NE['txt'], nteam_path(k))
        y26 = f'<b>{YEAR}:</b> {t["w"]}-{t["l"]} en temporada regular ({pos}.º grupo {e(t["g"])})' + (' · ' + (lambda x: x[:1].lower() + x[1:])(re.sub(r'<[^>]+>', '', st).replace(f' {YEAR}', '').replace('. Sube a los 14 Grandes.', ' y sube a los 14 Grandes').rstrip('.')) if st else '') + '.'
        hist = ''.join(f'<span><b>{yr}:</b> {e(tx)}</span>' for yr, tx in sorted(NE.get('hist', {}).items(), reverse=True))
        if hist:
            hist = ('<span class="yhist">' + hist + '<small>Años anteriores: <a href="https://receptor.com.mx/2025/09/08/standings-liga-mayor-onefa-2025/" rel="noopener">Receptor</a> y '
                    '<a href="https://www.clarosports.com/futbol-americano/calendario-completo-onefa-2025/" rel="noopener">Claro Sports</a>.</small></span>')
        body += ('<h2 style="font-size:var(--fs-28);margin-top:22px">El equipo</h2><div class="card"><p class="y26">' + y26 + hist + '</p>'
                 + (f'<p class="tblurb">{e(NE["txt"])}</p>' if NE.get('txt') else '')
                 + ('<dl class="facts">' + (f'<div><dt>Head coach</dt><dd>{e(S[0])}</dd></div>' + (f'<div><dt>Estadio</dt><dd>{e(estadio_lugar(S[1]))}</dd></div>' if S[1] else '') if S else '')
                    + f'<div><dt>Institución</dt><dd>{e(t["s"])}</dd></div></dl>') + '</div>')
        # mismo orden que los 14 Grandes y la LFA: El equipo · Calendario · Cuerpo técnico · Líderes · Roster · Historia
        body += cal_html
        body += '<h2 style="font-size:var(--fs-28);margin-top:22px">Cuerpo técnico</h2>'
        body += (f'<div class="list"><div class="li"><b>{e(S[0])}</b><span class="res" style="color:var(--muted);font-weight:500">Head coach</span></div></div>'
                 '<p class="sub" style="margin-top:6px">La Nacional no publica a sus coordinadores; se agregan en cuanto los tengamos.</p>' if S and S[0] else '<p class="gm-meta">Sin información todavía.</p>')
        body += '<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes de la temporada</h2>'
        if L.get(k):
            def _lk(j, nu):
                n_, u_ = find_player(k, j)
                return f'<a href="{u_}" style="color:inherit">{e(j)}</a>' if u_ else e(j)
            _by = {}
            for c, pl, j, nu, val in L[k]:   # un jugador que sale en varias categorías va en una sola tarjeta
                x = _by.setdefault(j, {'nu': nu, 'loc': [], 'sl': []})
                x['loc'].append(f'{c} · {pl}º'); x['sl'].append(val)
                if nu and nu != '0' and not (x['nu'] and x['nu'] != '0'):
                    x['nu'] = nu
            body += ('<p class="sub" style="margin:-2px 0 8px">Sus jugadores entre los cinco mejores de la Nacional en cada categoría (la Nacional solo publica a los líderes).</p><div class="stars">'
                     + ''.join(f'<div class="star"><span class="jn num">{("#" + e(x["nu"])) if x["nu"] and x["nu"] != "0" else ""}</span><div><b>{_lk(j, x["nu"])}</b>'
                               f'<div class="loc">{e(" · ".join(x["loc"]))} de la Nacional</div><div class="sl">{e(" · ".join(x["sl"]))}</div></div></div>'
                               for j, x in _by.items()) + '</div>')
        else:
            body += '<p class="gm-meta">Ninguno de sus jugadores quedó entre los cinco mejores de la Nacional en una categoría (la Nacional solo publica a los líderes).</p>'
        if os.path.isdir(os.path.join(SITE, 'jugadores', NSLUG[k])) or os.path.isdir(os.path.join(SITE, 'nacional', 'equipos', NSLUG[k], 'roster')):
            body += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Roster</h2><p><a href="{path}roster/">Jugadores de {e(n)} →</a></p>'
        else:
            body += '<h2 style="font-size:var(--fs-28);margin-top:22px">Roster</h2><p class="gm-meta">Este equipo no ha publicado su roster.</p>'
        tl = list(TIT.get(k, []))
        ys = sorted(TT.get(k, []), reverse=True)
        if ys and not any(c == 'Conferencia Nacional' for c, _ in tl):
            tl.insert(0, ('Conferencia Nacional', ', '.join(map(str, ys))))
        elif ys:
            tl = [(c, ', '.join(sorted(set(re.findall(r'\d{4}[^,]*', y)) | {str(x) for x in ys if str(x) not in y}, key=lambda z: z[:4])) if c == 'Conferencia Nacional' else y) for c, y in tl]
        body += ('<!--HIST--><h2 style="font-size:var(--fs-28);margin-top:22px">Historia</h2><div class="card">'
                 + (''.join(f'<p><b>{e(c)}:</b> {e(y)}</p>' for c, y in tl) if tl else '<p>Todavía no gana un campeonato de conferencia.</p>')
                 + prog_html(NSLUG[k])
                 + '<p><a href="/historia/#nacional">Todos los campeones de la Nacional →</a></p></div>')
        body += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Otros equipos de la Nacional</h2><div class="more">'
                 + ''.join(f'<a href="{nteam_path(o)}"><img src="/img/N_{o}.png" alt="" width="24" height="24" style="image-rendering:pixelated;vertical-align:middle;margin-right:6px">{e(NFULL[o])}</a>' for o in keys if o != k and o in T) + '</div>')
        rec = f"{t['w']}-{t['l']}"
        REC['NAC', k] = rec
        title = f'{n} {YEAR}: calendario, resultados y estadísticas · Conferencia Nacional ONEFA | Liga Mayor Unofficial'
        desc = f'{n} ({t["s"]}) en la Conferencia Nacional de la Liga Mayor ONEFA {YEAR}: récord {rec}, {pos}° del grupo {t["g"]}, calendario, resultados, estadísticas, head coach e historia.'
        team = {'@context': 'https://schema.org', '@type': 'SportsTeam', 'name': n, 'sport': 'Fútbol americano', 'url': URL + path,
                'memberOf': {'@type': 'SportsOrganization', 'name': 'ONEFA', 'url': 'https://onefa.org'}}
        if S:
            team['coach'] = {'@type': 'Person', 'name': S[0]}
        sub = f'CONFERENCIA NACIONAL {YEAR} · GRUPO {t["g"].upper()}'
        og = team_og(path, f'/img/N_{k}.png', n, sub, rec, f'{pos}.º del grupo', re.sub(r'<[^>]+>', '', st).replace(' Ver la llave →', '').strip(), S[0] if S else '', liga='nac')
        out.append((path, write(path, page(title, desc, path, body, [team, ld_b], 'website', og_img=og))))
    return out


def nac_game_page(g, P, rec, STAFF, path):
    A, H = NFULL[g['a']], NFULL[g['h']]
    wl = NRN.get(g['w'], f"Semana {g['w']}")
    rc = lambda k: '-'.join(rec[k]) if k in rec and all(rec[k]) else ''
    stadium = estadio_lugar((STAFF.get(g['h']) or ('', ''))[1])
    if g['fin']:
        win = A if g['as'] > g['hs'] else H
        title = f"{A} {g['as']}-{g['hs']} {H}: resultado {wl} · Conferencia Nacional ONEFA {YEAR}"
        desc = f"Resultado final: {A} {g['as']}, {H} {g['hs']}. Ganó {win}. {wl} de la Conferencia Nacional de la Liga Mayor ONEFA {YEAR}."
        if g['w'] == 'F':
            title = f"{win} campeón de la Conferencia Nacional {YEAR}: {A} {g['as']}-{g['hs']} {H}"
            desc = f"{win} es campeón de la Conferencia Nacional ONEFA {YEAR}. Final: {A} {g['as']}, {H} {g['hs']}" + (f" ({g['det'][:1].lower() + g['det'][1:]})" if g['det'] else '') + '.'
        status = 'Final'
    else:
        title = f"{A} vs {H}: horario · {wl} Conferencia Nacional ONEFA {YEAR}"
        desc = f"{A} visita a {H}{' el ' + long_date(g['d']).lower() if g['d'] else ''}{' a las ' + g['t'] + ' h' if g['t'] else ''}. {wl} de la Conferencia Nacional, Liga Mayor ONEFA {YEAR}."
        status = '● En vivo' if g['live'] else (f"{long_date(g['d'])}{' · ' + g['t'] + ' h' if g['t'] else ''}" if g['d'] else 'Por definir')
    aL, hL = g['fin'] and g['as'] < g['hs'], g['fin'] and g['hs'] < g['as']
    team = lambda k, n, lose, lbl: f'<div class="gm-t{" lose" if lose else ""}">{nbadge(k)}<b>{e(n)}</b><small>{lbl}{" · " + rc(k) if rc(k) else ""}</small></div>'
    sc = f'<div class="gm-sc">{g["as"]}<span class="d">-</span>{g["hs"]}</div>' if g['fin'] else '<div class="gm-sc"><span class="d">VS</span></div>'
    nav, bld = crumbs([('Inicio', '/'), ('Nacional', '/nacional/'), (crumb_wl(g['w']), f"/nacional/juegos/{YEAR}/{NWK.get(g['w'], 'semana-' + str(g['w']))}/"), (f"{g['a']} vs {g['h']}", path)])
    body = nav
    champ = f'<span class="gm-champ">Campeón {YEAR}</span>' if g['w'] == 'F' and g['fin'] else ''
    body += f'<h1 class="gm-h1">{e(A)} vs {e(H)}</h1>'
    body += f'<p class="gm-meta">Liga Mayor ONEFA {YEAR} · Conferencia Nacional · {e(wl)}{(" · " + e(g["det"])) if g["det"] and not g["live"] else ""}</p>'
    ns = lambda k: NFULL[k]
    body += f'<div class="gm-top">{champ}{team(g["a"], ns(g["a"]), aL, "Visitante")}{sc}{team(g["h"], ns(g["h"]), hL, "Local")}<div class="gm-st{" live" if g["live"] else ""}">{e(status)}</div></div>'
    facts = f'<div><dt>Fecha</dt><dd>{e(long_date(g["d"])) if g["d"] else ("Fecha no registrada" if g["fin"] else "Por definir")}{" · " + e(g["t"]) + " h" if g["t"] else ""}</dd></div>'
    if stadium:
        facts += f'<div><dt>Estadio</dt><dd>{e(stadium)}</dd></div>'
    lk_ = g.get('lk') if re.match(r'https?://', g.get('lk') or '') else ''
    facts += (f'<div><dt>Transmisión</dt><dd>{e(g["tv"]) if g.get("tv") else "Sin información"}'
              + (f' · <a href="{e(lk_)}" target="_blank" rel="noopener">{lbl_tx(g["fin"], lk_)} ▶</a>' if lk_ else '') + '</dd></div>')
    for k, lbl in ((g['a'], 'Head coach visita'), (g['h'], 'Head coach local')):
        if STAFF.get(k):
            facts += f'<div><dt>{lbl}</dt><dd>{e(STAFF[k][0])}</dd></div>'
    body += f'<h2 style="font-size:var(--fs-28);margin-top:22px">El partido</h2><div class="card"><dl class="facts">{facts}</dl></div>'
    if not g['fin']:
        body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">¿Quién gana?</h2><div class="card"><div class="poll" data-poll="N-{g["w"]}-{g["a"]}-{g["h"]}" data-a="{g["a"]}" data-h="{g["h"]}"'
                 f' data-na="{e(A)}" data-nh="{e(H)}"></div></div>' + POLL_JS)
    body += partido_html(g, P, detalle('NAC', g['w'], g['a'], g['h']), g['a'], g['h'], NCOL.get(g['a'], '#333'), NCOL.get(g['h'], '#333'),
                         'Fuente: Uriel González (FBA Stats).', nbadge, lambda k: NFULL.get(k, k))
    body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Más</h2><div class="more"><a href="/nacional/juegos/{YEAR}/{NWK.get(g["w"], "semana-" + str(g["w"]))}/">{e(more_wl(g["w"]))} →</a>'
             f'<a href="{nteam_path(g["a"])}">Calendario de {e(A)} →</a><a href="{nteam_path(g["h"])}">Calendario de {e(H)} →</a>'
             f'<a href="/nacional/tabla/">Tabla de posiciones de la Nacional →</a></div>')
    ev = {'@context': 'https://schema.org', '@type': 'SportsEvent', 'name': f"{A} vs {H} · Conferencia Nacional ONEFA {YEAR}", 'sport': 'Fútbol americano',
          'description': desc, 'url': URL + path, 'eventStatus': 'https://schema.org/EventScheduled',
          'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
          'homeTeam': {'@type': 'SportsTeam', 'name': H}, 'awayTeam': {'@type': 'SportsTeam', 'name': A},
          'competitor': [{'@type': 'SportsTeam', 'name': A}, {'@type': 'SportsTeam', 'name': H}],
          'performer': [{'@type': 'SportsTeam', 'name': A}, {'@type': 'SportsTeam', 'name': H}],
          'organizer': {'@type': 'SportsOrganization', 'name': 'ONEFA', 'url': 'https://onefa.org'}, 'image': [f"{URL}/og.png"],
          'location': {'@type': 'Place', 'name': stadium or f'Casa de {H}', 'address': {'@type': 'PostalAddress', 'addressLocality': H, 'addressCountry': 'MX'}}}
    ld_date = parse_date(g['d'], g['t'], g['h']) if g['d'] else None
    if ld_date:
        ev['startDate'] = ld_date
        ev['endDate'] = (datetime.datetime.fromisoformat(ld_date) + datetime.timedelta(hours=3)).isoformat()
    og = og_image(g, A, H, None, nac={'path': path, 'ns': ns})
    if og:
        ev['image'] = [URL + og]
    return page(title, desc, path, body, [ev, bld], 'article', og_img=og)


def main():
    global LOCAL_DIR
    local = sys.argv[sys.argv.index('--local') + 1] if '--local' in sys.argv else None
    LOCAL_DIR = local
    G, PL = load(local)
    S = standings(G)
    order = []
    for g in G:
        if g['w'] not in order:
            order.append(g['w'])
    reg = sorted([w for w in order if w.isdigit()], key=int)
    # los pendientes van donde caen por fecha (como en la portada: S9, Pend., S10)
    first = lambda w: min((parse_date(g['d'], g['t'], g['h']) or '9999') for g in G if g['w'] == w)
    if 'P' in order:
        pd_ = first('P')
        i = next((j for j, w in enumerate(reg) if first(w) > pd_), len(reg))
        reg = reg[:i] + ['P'] + reg[i:]
    weeks = reg + [w for w in ('CF', 'SF', 'F') if w in order]
    byw = {w: [g for g in G if g['w'] == w] for w in weeks}
    PEND[:] = [g for g in G if g['w'] == 'P']
    out = []
    for g in G:
        p, html_ = game_page(g, G, PL, S)
        out.append((p, write(p, html_)))
    # partidos reprogramados que ya se jugaron: sus direcciones de «Pendientes» llevan a la semana original
    RD = '<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{u}"><meta http-equiv="refresh" content="0;url={u}"><a href="{u}">{u}</a>'
    for g in G:
        if g.get('rep'):
            for old_, new_ in ((game_path(dict(g, w=g['w0'])), game_path(g)), (f'/juegos/{YEAR}/{wk_slug(g["w0"])}/', f'/juegos/{YEAR}/{wk_slug(g["w"])}/')):
                if not any(x['w'] == g['w0'] for x in G) or old_ != f'/juegos/{YEAR}/{wk_slug(g["w0"])}/':
                    fp_ = os.path.join(SITE, old_.strip('/'), 'index.html')
                    os.makedirs(os.path.dirname(fp_), exist_ok=True)
                    open(fp_, 'w', encoding='utf-8').write(RD.format(u=new_))
    for w in weeks:
        p, html_ = week_page(w, byw[w], weeks, S)
        out.append((p, write(p, html_)))
    p, html_ = season_page(weeks, byw)
    out.append((p, write(p, html_)))
    p, html_ = playoffs_page(weeks, byw)
    out.append((p, write(p, html_)))
    try:
        out += nac_pages(local)
    except Exception as ex:
        print('aviso: páginas de la Nacional:', ex)
    sitemap(out)
    try:
        print('equipos (récord en HTML):', patch_team_facts(G), '· calendarios:', patch_team_calendars(G))
        refresh_raw(G); refresh_embedded(local)
        M = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
        M2 = re.sub(r'let HISTY=\{.*?\};\n', lambda _: 'let HISTY=' + json.dumps(HIST_EQ, ensure_ascii=False, separators=(',', ':')) + ';\n', M, count=1)
        for _k, _t in INFO_TXT0.items():   # el texto del equipo en la portada, igual que en su página
            if INFO[_k][5] != _t:
                M2 = M2.replace(json.dumps(_t, ensure_ascii=False), json.dumps(INFO[_k][5], ensure_ascii=False), 1)
        if M2 != M:
            open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8').write(M2)
        changed = inject('index.html', pre_main(G))
        nh = pre_nac(local)
        if nh:
            changed = inject(os.path.join('nacional', 'index.html'), nh) or changed
        print('portada/nacional en HTML:', 'actualizadas' if changed else 'sin cambios')
    except Exception as ex:
        print('aviso: no se pudo generar el HTML de portada/nacional:', ex)
    print(f'{len(out)} páginas, {sum(c for _, c in out)} cambiaron')
    REC.update({('14G', k): f"{v['w']}-{v['l']}" for k, v in S.items()})
    try:
        fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'records.json')
        new = json.dumps({f'{a}:{b}': v for (a, b), v in sorted(REC.items())}, ensure_ascii=False, indent=0)
        if not os.path.exists(fp) or open(fp, encoding='utf-8').read() != new:
            open(fp, 'w', encoding='utf-8').write(new)
    except Exception as ex:
        print('records.json:', ex)


if __name__ == '__main__':
    main()
