"""Pone el mismo encabezado y el layout compartido (site/layout.css) en todas las páginas del sitio.

Se corre al final, después de generate.py y jugadores.py: reemplaza el <header class="top"> de cada
página por el encabezado único (menú de compu + botones 14 Grandes / Nacional) y enlaza /layout.css.
La página de inicio (site/index.html) ya trae su propio encabezado; solo se le enlaza el CSS.
"""
import sys, os, json
import re

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
CSS_V = '44'
LINK = f'<link rel="stylesheet" href="/layout.css?v={CSS_V}" id="lay">'

# Fuentes servidas desde el sitio (/fonts/, de Fontsource, licencia OFL): mismas letras que Google Fonts, sin la conexión externa
# que bloqueaba el primer dibujo, y con caras de respaldo ajustadas a la medida para que el texto no brinque al cambiar de fuente.
FONT_FILES = [('Roboto', 'roboto', (400, 500, 700)), ('Barlow Condensed', 'barlow-condensed', (500, 600, 700, 800)), ('Silkscreen', 'silkscreen', (700,))]
_RANGES = {'latin': 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD',
           'latin-ext': 'U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF'}
FONTS = ('<link rel="preload" href="/fonts/roboto-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>'
         '<link rel="preload" href="/fonts/barlow-condensed-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>'
         '<link rel="preload" href="/fonts/barlow-condensed-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin>'
         '<style id="lmu-fonts">' + ''.join(f'@font-face{{font-family:"{fam}";font-style:normal;font-weight:{w};font-display:swap;src:url(/fonts/{slug}-{sub}-{w}-normal.woff2) format("woff2");unicode-range:{rng}}}'
                                            for fam, slug, ws in FONT_FILES for w in ws for sub, rng in _RANGES.items())
         + '@font-face{font-family:"Roboto Fallback";src:local("Arial"),local("ArialMT"),local("Liberation Sans"),local("Helvetica"),local("Roboto");size-adjust:99.1%;ascent-override:93.62%;descent-override:24.64%;line-gap-override:0%}'
         '@font-face{font-family:"BC Fallback";src:local("Arial Bold"),local("Arial-BoldMT"),local("Liberation Sans Bold"),local("Helvetica Bold"),local("Roboto Bold");font-weight:100 900;size-adjust:73.95%;ascent-override:135.23%;descent-override:27.05%;line-gap-override:0%}'
         '</style>')
_GF = re.compile(r'<link rel="preconnect" href="https://fonts\.googleapis\.com">|<link rel="preconnect" href="https://fonts\.gstatic\.com" crossorigin>|<link rel="stylesheet" href="https://fonts\.googleapis\.com/css2\?[^"]*">')

HOJA_JS = (r'<script id="lmu-hoja">(()=>{const M={1243915347:"juegos",1258472465:"anotaciones",777000001:"lesiones",485698180:"config",1908116186:"lideres",1868069815:"canales",910175980:"njuegos",1541467341:"ntabla"};'
           r'const F=window.fetch.bind(window);window.fetch=(u,o)=>{const s=typeof u==="string"?u:"";const m=s.match(/docs\.google\.com\/spreadsheets\/d\/e\/[^/]+\/pub\?gid=(\d+)/);const n=m&&M[m[1]];'
           r'if(!n||(o&&o.method&&o.method!=="GET"))return F(u,o);const loc=()=>F("/data/hoja/"+n+".csv?t="+Math.floor(Date.now()/6e5));'
           r'return new Promise((ok,ko)=>{let d=0;const fin=(f,x)=>{if(!d){d=1;f(x)}};const t=setTimeout(()=>loc().then(r=>{if(r.ok)fin(ok,r)}).catch(()=>{}),1500);'
           r'F(u,o).then(r=>{if(!r.ok)throw new Error("hoja");clearTimeout(t);fin(ok,r)}).catch(e=>{clearTimeout(t);loc().then(r=>r.ok?fin(ok,r):fin(ko,e)).catch(()=>fin(ko,e))})})}})();</script>')


def fonts_local(h):
    """Cambia Google Fonts por /fonts/ y agrega la cara de respaldo medida a cada pila de fuentes (idempotente)."""
    h = re.sub(r'<link rel="preload" href="/fonts/[^"]*" as="font" type="font/woff2" crossorigin>|<style id="lmu-fonts">.*?</style>', '', h, flags=re.S)
    if not _GF.search(h) and '/fonts/' not in h and 'Barlow Condensed' not in h:
        return h
    h = _GF.sub('', h)
    h = re.sub(r'(["\'])Barlow Condensed\1(?!,\s*"BC Fallback")', r'\1Barlow Condensed\1,"BC Fallback"', h)
    h = re.sub(r'(["\'])Roboto\1(?!,\s*"Roboto Fallback")', r'\1Roboto\1,"Roboto Fallback"', h)
    return h.replace('</head>', FONTS + '</head>', 1) if '</head>' in h else h

import datetime
from generate import sing   # singular cuando el número es 1

CARET = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>'
CHECK = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>'
SRCH = ('<a class="hsrch" href="/jugadores/?buscar" aria-label="Buscar jugador o sección" title="Buscar"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2.4" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/></svg></a>')

# Ligas del selector único. Para agregar Intermedia o Juvenil basta con sumar una línea aquí.
LIGAS = [('14', '/', '14 Grandes', 'Liga Mayor ONEFA'), ('nac', '/nacional/', 'Nacional', 'Liga Mayor ONEFA · Conferencia Nacional'), ('lfa', '/lfa/', 'LFA', 'Liga profesional'), ('int', '/intermedia/', 'Intermedia', 'ONEFA · categoría Intermedia')]
BRAND = {'14': ('/', 'Liga Mayor'), 'nac': ('/nacional/', 'Liga Mayor'), 'lfa': ('/lfa/', 'LFA'), 'int': ('/intermedia/', 'Intermedia')}


# Títulos en pixel art (build/marca/titulos.py → site/img/marca/<marca>/). Siempre a tamaño entero: 1x en pantallas normales, 2x en retina.
MARCA = {'14': ('liga-mayor', 'Liga Mayor Unofficial', 284), 'nac': ('liga-mayor', 'Liga Mayor Unofficial', 284), 'lfa': ('lfa', 'LFA Unofficial', 168), 'int': ('intermedia', 'Intermedia Unofficial', 290)}
# en celular va el apilado recortado (build/marca/movil.py): ancho y alto exactos para que no se escale
MOVIL = {'liga-mayor': (88, 36), 'lfa': (83, 36), 'intermedia': (91, 36)}
MARCA_V = '4'   # subir si se regeneran los títulos (el service worker guarda las imágenes)


def brand_img(lg):
    d, alt, w = MARCA[lg]
    return (f'<picture class="brpic brpic-{d}"><source media="(max-width:768px)" srcset="/img/marca/{d}/apilado-movil.png?v={MARCA_V} 1x, /img/marca/{d}/apilado-movil-2x.png?v={MARCA_V} 2x">'
            f'<img class="brimg" src="/img/marca/{d}/horizontal.png?v={MARCA_V}" srcset="/img/marca/{d}/horizontal.png?v={MARCA_V} 1x, '
            f'/img/marca/{d}/horizontal-2x.png?v={MARCA_V} 2x" width="{w}" height="30" alt="{alt}"></picture>')


def icon_links(lg):
    d = MARCA[lg][0]
    return (f'<link rel="icon" type="image/png" sizes="32x32" href="/img/marca/{d}/favicon-32.png?v={MARCA_V}">'
            f'<link rel="icon" type="image/png" sizes="48x48" href="/img/marca/{d}/favicon-48.png?v={MARCA_V}">'
            f'<link rel="apple-touch-icon" sizes="180x180" href="/img/marca/{d}/apple-touch-180.png?v=1">')   # build/marca/apple_icon.py: a sangre completa para la máscara de iOS


def marca(h, lg):
    """Logo en imagen dentro del encabezado, íconos de la liga y, donde la página usa la imagen genérica, la imagen para compartir de la liga."""
    m = re.search(r'<header class="top".*?</header>', h, re.S)
    if m:
        hd = re.sub(r'(?:Liga Mayor|LFA) <span>Unofficial</span>|<picture class="brpic.*?</picture>|<img class="brimg"[^>]*>', lambda x: brand_img(lg), m.group(0), flags=re.S)
        h = h.replace(m.group(0), hd, 1)
    h = re.sub(r'<meta name="theme-color" content="[^"]*">', '<meta name="theme-color" content="#5A0F0B">' if lg == 'lfa' else '<meta name="theme-color" content="#0E2550">' if lg == 'int' else '<meta name="theme-color" content="#111412">', h, count=1)   # barra del navegador: LFA en rojo oscuro
    h = re.sub(r'<html lang="es-MX"[^>]*>', f'<html lang="es-MX" data-lg="{lg}">' if lg in ('lfa', 'int') else '<html lang="es-MX">', h, count=1)   # LFA: interfaz en rojo
    h = re.sub(r'<link rel="(?:icon|apple-touch-icon)"[^>]*>', '', h)
    h = re.sub(r'(<link rel="manifest"[^>]*>)', lambda x: x.group(1) + icon_links(lg), h, count=1)
    d = MARCA[lg][0]
    h = re.sub(r'(<meta (?:property="og:image(?::secure_url)?"|name="twitter:image") content=")https://ligamayorunofficial\.com/(?:og|og-lfa)\.png"',
               lambda x: x.group(1) + f'https://ligamayorunofficial.com/img/marca/{d}/compartir-1200x630.png?v={MARCA_V}"', h)
    return h


def lgrow(lg):
    """(Ya no se usa: en celular se quedó el selector con flechita junto al logo apilado.)"""
    return ''
    return '<nav class="cswitch lgrow" aria-label="Liga">' + ''.join(
        f'<a href="{u}"{" class=\"on\" aria-current=\"true\"" if k == lg else ""}>{t}</a>' for k, u, t, _ in LIGAS) + '</nav>'


LPRE = {'lfa': 'lfa/', 'nac': 'nacional/', 'int': 'intermedia/'}   # <meta name="lmu-liga">: la página toma la liga de su equipo (perfiles y coaches)


def liga(path):
    if path.startswith('lfa/'):
        return 'lfa'
    if path.startswith('intermedia/'):
        return 'int'
    if path.startswith('nacional/') or '/nacional/' in path:
        return 'nac'
    return '14'


def ctx_item(lg):
    """La opción del menú que cambia según el momento de la temporada."""
    hoy = datetime.date.today()
    if lg == 'int':
        return ('Playoffs', '/intermedia/juegos/#postemporada')
    if lg == 'lfa':
        return ('Draft', '/lfa/draft/') if hoy < datetime.date(2027, 2, 20) else ('Draft', '/lfa/draft/')
    if hoy.month in (11,) and hoy.day <= 30:
        return ('Playoffs', '/nacional/playoffs/' if lg == 'nac' else '/playoffs/')
    return ('2027', '/2027/')


def menu(lg):
    if lg == 'int':
        return [('Tabla', '/intermedia/tabla/'), ('Juegos', '/intermedia/juegos/'), ('Equipos', '/intermedia/equipos/'), ('Estadísticas', '/intermedia/estadisticas/')]
    if lg == 'lfa':
        return [('Tabla', '/lfa/tabla/'), ('Juegos', '/lfa/juegos/'), ('Equipos', '/lfa/equipos/'), ('Estadísticas', '/lfa/estadisticas/')]
    if lg == 'nac':
        return [('Tabla', '/nacional/tabla/'), ('Juegos', '/nacional/juegos/2026/'), ('Equipos', '/nacional/equipos/'), ('Estadísticas', '/estadisticas/#nacional')]
    return [('Tabla', '/tabla/'), ('Juegos', '/juegos/2026/'), ('Equipos', '/equipos/'), ('Estadísticas', '/estadisticas/')]


import social as _soc
SIGUENOS = [(f'Síguenos en {n}', _soc.DESC[n][0], u) for n, u in _soc.links()]


def mas_groups(lg):
    if lg == 'int':
        return [('Temporada', [('Calendario 2027', 'Las seis semanas y los playoffs', '/intermedia/juegos/'), ('Cómo funciona', 'Dos divisiones y el ascenso', '/intermedia/historia/')]),
                ('Historia', [('Campeones', 'Quién ha ganado cada conferencia', '/intermedia/historia/#campeones'), ('¿Debe seguir la Intermedia?', 'Vota a favor o en contra', '/intermedia/historia/#debate')]),
                ('Otras ligas', [('Liga Mayor', '14 Grandes y Conferencia Nacional', '/'), ('LFA', 'Liga profesional', '/lfa/')]),
                ('El sitio', [('Acerca de y fuentes', 'De dónde salen los datos', '/#info'), ('Reportar un dato', 'Avísanos si ves algo mal', '/contacto/')] + SIGUENOS)]
    if lg == 'lfa':
        return [('Temporada', [('Movimientos', 'Firmas, renovaciones, trades y bajas rumbo a 2027', '/lfa/movimientos/'), ('Draft 2027', 'Las selecciones de cada equipo', '/lfa/draft/'), ('Playoffs', 'Semifinales y Tazón México', '/lfa/playoffs/')]),
                ('Historia', [('Historia de la LFA', 'Récords y equipos que ya no están', '/lfa/historia/'), ('Tazón México', 'Todos los campeones', '/lfa/historia/#campeones')]),
                ('Jugadores', [('De la ONEFA', 'De qué equipo viene cada jugador', '/lfa/de-la-onefa/'), ('Draft y la ONEFA', 'Quién fue elegido y por qué equipo', '/prospectos-2026/')]),
                ('El sitio', [('Acerca de y fuentes', 'De dónde salen los datos', '/#info'), ('Reportar un dato', 'Avísanos si ves algo mal', '/contacto/')] + SIGUENOS)]
    b = '/nacional/' if lg == 'nac' else '/'
    return [('Temporada', [('Movimientos', 'Coaches y jugadores de la ONEFA rumbo a 2027', '/movimientos/'), ('Playoffs 2026', 'Cuartos, semifinales y final', b + 'playoffs/'), ('Qué cambia en 2027', 'Quién sube y quién baja', '/2027/')]),
            ('Equipos', [('Coaches', 'Head coaches y coordinadores de cada equipo', '/coaches/')]),
            ('Historia', [('Temporada 2026', 'Archivo: campeón, tabla final y equipos', '/2026/'), ('Temporada 2025', 'Campeón y tabla final', '/2025/'), ('Campeones desde 1978', 'Todas las finales', '/historia/'), ('Récords', 'Lo mejor desde 2021: jugadores y equipos', b + 'records/')]),
            ('LFA', [('Draft LFA 2027', 'Quién de la ONEFA fue elegido y por qué equipo', '/prospectos-2026/'), ('Movimientos LFA', 'Firmas, renovaciones y trades rumbo a 2027', '/lfa/movimientos/')]),
            ('El sitio', [('Acerca de y fuentes', 'De dónde salen los datos', b + '#info'), ('Reportar un dato', 'Avísanos si ves algo mal', '/contacto/')] + SIGUENOS)]


def active(path, lg):
    """Qué opción del menú se marca en cada página."""
    if lg == 'int':
        for pre, t in (('intermedia/tabla/', 'Tabla'), ('intermedia/juegos/', 'Juegos'), ('intermedia/equipos/', 'Equipos'), ('intermedia/estadisticas/', 'Estadísticas'), ('intermedia/historia/', 'Más')):
            if path.startswith(pre):
                return t
        return ''
    if lg == 'lfa':
        for pre, t in (('lfa/tabla/', 'Tabla'), ('lfa/juegos/', 'Juegos'), ('lfa/equipos/', 'Equipos'), ('lfa/jugadores/', 'Equipos'), ('lfa/estadisticas/', 'Estadísticas'), ('lfa/lideres/', 'Estadísticas'), ('lfa/de-la-onefa/', 'Estadísticas'), ('lfa/draft/', 'ctx'), ('lfa/historia/', 'Más'), ('lfa/mas/', 'Más'), ('lfa/playoffs/', 'Más'), ('lfa/movimientos/', 'Más')):
            if path.startswith(pre):
                return t
        return ''
    for pre, t in (('tabla/', 'Tabla'), ('nacional/tabla/', 'Tabla'), ('juegos/', 'Juegos'), ('nacional/juegos/', 'Juegos'), ('equipos/estadisticas/', 'Estadísticas'), ('equipos/comparar/', 'Estadísticas'),
                   ('nacional/estadisticas/', 'Estadísticas'), ('nacional/comparar/', 'Estadísticas'), ('equipos/', 'Equipos'), ('nacional/equipos/', 'Equipos'),
                   ('estadisticas/', 'Estadísticas'), ('lideres/', 'Estadísticas'), ('nacional/lideres/', 'Estadísticas'), ('playoffs/', 'Más'), ('nacional/playoffs/', 'Más'), ('jugadores/', 'Estadísticas'), ('equipo-ideal', 'Estadísticas'),
                   ('historia/', 'Más'), ('records/', 'Más'), ('nacional/records/', 'Más'), ('coaches/', 'Más'), ('nacional/jugadores/', 'Estadísticas'), ('nacional/coaches/', 'Más'), ('prospectos', 'Más'), ('2027/', 'ctx')):
        if path.startswith(pre):
            return t
    return ''


def selector(lg):
    """Selector único de liga (14 Grandes · Nacional · LFA): el mismo menú desplegable en compu y celular."""
    cur = next(x for x in LIGAS if x[0] == lg)
    items = ''.join(f'<a href="{u}"{" class=\"on\" aria-current=\"true\"" if k == lg else ""}><b>{t}</b><small>{d}</small>{CHECK if k == lg else ""}</a>' for k, u, t, d in LIGAS)
    return (f'<details class="lgdd lgsel"><summary aria-label="Cambiar de liga: {cur[2]}" title="Cambiar de liga"><span>{cur[2]}</span>{CARET}</summary>'
            f'<div class="lgmenu">{items}</div></details>')


def mas_dd(lg, on):
    g = ''.join(f'<p class="lgh">{t}</p>' + ''.join(f'<a href="{u}"{" target=\"_blank\" rel=\"noopener\"" if u.startswith("http") else ""}><b>{x}</b><small>{d}</small></a>' for x, d, u in L) for t, L in mas_groups(lg))
    return (f'<details class="lgdd mdd"><summary{" class=\"on\"" if on else ""}>Más{CARET}</summary><div class="lgmenu">{g}</div></details>')


def topnav(path, lg):
    on = active(path, lg)
    ct, cu = ctx_item(lg)
    ON = ' class="on"'
    links = ''.join(f'<a href="{u}"{ON if t == on else ""}>{t}</a>' for t, u in menu(lg))
    links += f'<a class="ctx{" on" if on == "ctx" else ""}" href="{cu}">{ct}</a>'
    return f'<nav class="topnav" id="topnav" aria-label="Secciones">{links}{mas_dd(lg, on == "Más")}</nav>'


def header(path):
    lg = liga(path)
    bu, bt = BRAND[lg]
    app = ' data-app="1"' if lg == 'nac' else ''
    dl = '' if lg == '14' else f' data-lg="{lg}"'
    return (f'<header class="top"{app}{dl}><div class="in"><a class="brand" href="{bu}">{brand_img(lg)}</a>{selector(lg)}'
            f'{topnav(path, lg)}<div class="confs">{SRCH}</div>{lgrow(lg)}</div></header>')


_CM = None


def color_map():
    """Color principal de cada equipo, por prefijo de su escudo: '' (14 Grandes), 'N_' (Nacional), 'lfa/' (LFA)."""
    global _CM
    if _CM is None:
        _CM = {}
        try:
            M = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
            _CM.update({('', k): v for k, v in json.loads(re.search(r'const TCOL=(\{.*?\});', M).group(1)).items()})
            N = open(os.path.join(SITE, 'nacional', 'index.html'), encoding='utf-8').read()
            _CM.update({('N_', k): v for k, v in json.loads(re.search(r'const COL=(\{.*?\});', N).group(1)).items()})
            L = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lfa.py'), encoding='utf-8').read()
            _CM.update({('lfa/', k): v for k, v in re.findall(r"'([A-Z]{3})': '(#[0-9A-Fa-f]{6})'", re.search(r'^COLOR = \{.*?\}', L, re.M).group(0))})
        except Exception as ex:
            print('aviso colores de equipo:', ex)
    return _CM


_BC = {}


def badge_color(rel):
    """Equipos sin color registrado (Intermedia): el color más usado del escudo que no sea negro, blanco ni gris."""
    if rel not in _BC:
        _BC[rel] = None
        try:
            from PIL import Image
            im = Image.open(os.path.join(SITE, rel)).convert('RGBA').resize((48, 48), Image.NEAREST)
            cnt = {}
            for r, g, b, a in (im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()):
                if a < 200 or max(r, g, b) - min(r, g, b) < 40 or (r + g + b) / 3 < 50:
                    continue
                q = (r // 24 * 24, g // 24 * 24, b // 24 * 24)
                cnt[q] = cnt.get(q, 0) + 1
            if cnt:
                _BC[rel] = '#%02X%02X%02X' % max(cnt, key=cnt.get)
        except Exception:
            pass
    return _BC[rel]


def _lum(c):
    c = c.lstrip('#')
    return sum(int(c[i:i + 2], 16) for i in (0, 2, 4)) / 3


def visible_color(c, pre, k):
    """Color del degradado: si el principal es casi negro o azul marino (Panteras, Caudillos), no se ve sobre el encabezado oscuro;
    entonces se usa el color de acento del uniforme del equipo (verde de Panteras, dorado de Caudillos), para que todos tengan la misma intensidad."""
    if _lum(c) >= 70:
        return c
    try:
        import avatar as AV
        u = AV.uniform({'': '14G', 'N_': 'NAC', 'lfa/': 'LFA'}[pre], k)   # Intermedia (int/) no tiene uniforme: se queda su color
        for f in ('ss', 'n', 'hd', 'h', 'p', 'j'):
            x = u.get(f)
            if x and 70 <= _lum(x) <= 225:
                return x
    except Exception:
        pass
    return c


def team_color(h):
    """Encabezado de las páginas de equipo (.hero / .lh) y de jugador (.ph): degradado con el color del equipo (--tc)."""
    m = re.search(r'<div class="(hero|lh|ph)"(?: style="--tc:#[0-9A-Fa-f]{6}")?>', h)
    if not m:
        return h
    seg = h[m.end():m.end() + 1500]
    b = re.search(r'class="tl" href="[^"]*"><img src="/img/(N_|lfa/|int/)?([A-Z0-9]+)\.png' if m.group(1) == 'ph' else r'<img[^>]*src="/img/(N_|lfa/|int/)?([A-Z0-9]+)\.png', seg)
    if not b:
        return h
    c = color_map().get((b.group(1) or '', b.group(2))) or badge_color(f'img/{b.group(1) or ""}{b.group(2)}.png')
    if not c:
        return h
    c = visible_color(c, b.group(1) or '', b.group(2))
    return h[:m.start()] + f'<div class="{m.group(1)}" style="--tc:{c}">' + h[m.end():]


def team_map():
    """Código → (página, escudo, nombre) para el acceso «Mi equipo», leído de /equipos/."""
    fp = os.path.join(SITE, 'equipos', 'index.html')
    if not os.path.exists(fp):
        return {}, {}
    h = open(fp, encoding='utf-8').read()
    t14 = {k: [u, f'/img/{k}.png', n] for u, k, n in re.findall(r'<a href="(/equipos/[a-z0-9-]+/)"><img src="/img/([A-Z0-9]+)\.png(?:\?v=[0-9a-f]+)?"[^>]*>([^<]+)', h)}
    tn = {k: [u, f'/img/N_{k}.png', n] for u, k, n in re.findall(r'<a href="(/nacional/equipos/[a-z0-9-]+/)"><img src="/img/N_([A-Z0-9]+)\.png(?:\?v=[0-9a-f]+)?"[^>]*>([^<]+)', h)}
    return t14, tn


def fit_js():
    import json
    t14, tn = team_map()
    import lfa as _L
    tl = {k: [_L.team_path(k), f'/img/lfa/{k}.png', _L.SHORT.get(k, k)] for k in _L.TSLUG}
    import intermedia as _I
    ti = {k: [_I.path_t(k), v[4], v[1]] for k, v in _I.TEAMS.items()}
    return ('<script id="fit-nav">document.addEventListener(\'click\',e=>{document.querySelectorAll(\'details.lgdd[open]\').forEach(d=>{if(!d.contains(e.target))d.open=false})});'
            '(function(){const n=document.getElementById(\'topnav\');if(!n)return;const cx=n.querySelector(\'a.ctx\');'
            'function fit(){n.style.gap=\'\';if(cx)cx.style.display=\'\';if(innerWidth<769)return;let g=parseFloat(getComputedStyle(n).columnGap)||28;'
            'while(n.scrollWidth>n.clientWidth+1&&g>8){g-=1;n.style.gap=g+\'px\'}if(n.scrollWidth>n.clientWidth+1&&cx){cx.style.display=\'none\'}}'
            'fit();addEventListener(\'resize\',fit);document.fonts&&document.fonts.ready.then(fit)})();'
            '(function(){const T=' + json.dumps({'14': t14, 'nac': tn, 'lfa': tl, 'int': ti}, ensure_ascii=False) + ';const h=document.querySelector(\'header.top\');if(!h)return;const lg=h.dataset.lg||\'14\';'
            'let k14=null,kn=null,kl=null,ki=null;try{k14=localStorage.getItem(\'lmu-fav\');kn=localStorage.getItem(\'lmu-fav-nac\');kl=localStorage.getItem(\'lmu-fav-lfa\');ki=localStorage.getItem(\'lmu-fav-int\')}catch(e){}'
            'const t=lg===\'int\'?(ki&&T.int[ki]):lg===\'lfa\'?(kl&&T.lfa[kl]):lg===\'nac\'?(kn&&T.nac[kn])||(k14&&T[\'14\'][k14]):(k14&&T[\'14\'][k14])||(kn&&T.nac[kn]);if(!t)return;const c=h.querySelector(\'.confs\');if(!c||c.querySelector(\'.myt\'))return;'
            'const a=document.createElement(\'a\');a.className=\'hsrch myt\';a.href=t[0];a.title=\'Mi equipo: \'+t[2];a.setAttribute(\'aria-label\',\'Mi equipo: \'+t[2]);'
            'a.innerHTML=\'<img src="\'+t[1]+\'" alt="" width="24" height="24"><span>Mi equipo</span>\';c.insertBefore(a,c.firstChild)})();'
            '(function(){function up(b){const m=b.scrollWidth-b.clientWidth;b.classList.toggle(\'sx-r\',m>2&&b.scrollLeft<m-2)}'
            'function all(){document.querySelectorAll(\'.tbl-box,.mvt\').forEach(b=>{up(b);if(!b.dataset.sx){b.dataset.sx=1;b.addEventListener(\'scroll\',()=>up(b),{passive:true})}})}'
            'let q=0;const sch=()=>{if(!q){q=1;requestAnimationFrame(()=>{q=0;all()})}};addEventListener(\'load\',sch);addEventListener(\'resize\',sch);'
            'document.addEventListener(\'DOMContentLoaded\',()=>{sch();new MutationObserver(sch).observe(document.body,{childList:true,subtree:true})})})();'
            '[\'pageswap\',\'pagereveal\'].forEach(t=>addEventListener(t,e=>{const v=e.viewTransition;if(v){v.ready.catch(()=>{});v.finished.catch(()=>{});v.updateCallbackDone&&v.updateCallbackDone.catch(()=>{})}}));</script>')


NAC_JS = '''<script id="lay-nac">(function(){const ok=['inicio','mas','tabla','juegos','equipos','stats','playoffs','info'];
addEventListener('hashchange',()=>{const h=location.hash.slice(1);if(ok.includes(h)){tab=h;autoTab=false;document.getElementById('sheet')&&(document.getElementById('sheet').hidden=true);render();scrollTo(0,0)}})})();</script>'''


ICONS = {'inicio': '<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>', 'tabla': '<path d="M4 6h16M4 12h16M4 18h16"/>',
         'juegos': '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
         'equipos': '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/>', 'stats': '<path d="M5 20V11M12 20V5M19 20v-6"/>',
         'mas': '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>'}
STATS_LABEL = 'Estadísticas'


def bottom(path):
    """Barra inferior del celular: la misma en Liga Mayor, Nacional y LFA (solo cambian las direcciones)."""
    lg = liga(path)
    if lg == 'lfa':
        b, st, ms = '/lfa/', '/lfa/estadisticas/', '/lfa/mas/'
    elif lg == 'int':
        b, st, ms = '/intermedia/', '/intermedia/estadisticas/', '/intermedia/#info'
    else:
        b = '/nacional/' if lg == 'nac' else '/'
        st, ms = ('/estadisticas/#nacional' if lg == 'nac' else '/estadisticas/'), b + '#mas'
    a = active(path, lg)
    on = {'Equipos': 'equipos', 'Estadísticas': 'stats', 'Tabla': 'tabla', 'Juegos': 'juegos', 'Más': 'mas', 'ctx': 'mas'}.get(a, 'inicio' if path in ('lfa/index.html', 'intermedia/index.html') else 'mas')
    tb, jb, eb = (('/lfa/tabla/', '/lfa/juegos/', '/lfa/equipos/') if lg == 'lfa' else ('/intermedia/tabla/', '/intermedia/juegos/', '/intermedia/equipos/') if lg == 'int' else (b + '#tabla', b + '#juegos', b + '#equipos'))
    items = [('inicio', 'Inicio', b), ('tabla', 'Tabla', tb), ('juegos', 'Juegos', jb), ('equipos', 'Equipos', eb), ('stats', STATS_LABEL, st), ('mas', 'Más', ms)]
    return ('<nav class="btm" aria-label="Secciones">' + ''.join(
        f'<a href="{u}"{" aria-current=\"page\"" if k == on else ""}><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[k]}</svg>{t}</a>' for k, t, u in items) + '</nav>' + BTM_JS)


# En páginas con secciones (p. ej. el inicio de la LFA), la barra marca en verde la sección en la que estás
BTM_JS = ('<script id="btm-js">(function(){const n=document.querySelector("nav.btm");if(!n)return;const A=[...n.querySelectorAll("a")],'
          'S=A.map(a=>{const u=new URL(a.href,location.href);return u.pathname===location.pathname&&u.hash?document.getElementById(u.hash.slice(1)):null});'
          'if(!S.some(Boolean))return;const home=A.findIndex(a=>{const u=new URL(a.href,location.href);return u.pathname===location.pathname&&!u.hash});'
          'const set=i=>A.forEach((a,j)=>a.setAttribute("aria-current",j===i?"page":"false"));'
          'function f(){let k=home;S.forEach((s,i)=>{if(s&&s.getBoundingClientRect().top<innerHeight*.35)k=i});if(k>=0)set(k)}'
          'A.forEach((a,i)=>a.addEventListener("click",()=>{if(S[i]||i===home)setTimeout(()=>set(i),0)}));'
          'let t;addEventListener("scroll",()=>{clearTimeout(t);t=setTimeout(f,80)},{passive:true});addEventListener("hashchange",f);f()})()</script>')


import social   # redes del sitio: solo aparecen las que tengan enlace en build/social.py
FOOT_LINKS = ('<p class="sub flinks"><a href="/#info">Acerca de</a> · <a href="/#info">Fuentes y créditos</a> · <a href="/contacto/">Reportar un dato equivocado</a> · '
              '<a href="/privacidad/">Aviso de privacidad</a>' + ''.join(f' · <a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in social.links()) + '</p>')


TEAM_TABS = [('Estadísticas del equipo', 'estadisticas', 'Estadísticas'), ('Calendario', 'calendario', 'Calendario'), ('Cuerpo técnico', 'staff', 'Staff'),
             ('Roster', 'roster', 'Roster'), ('Historia', 'historia', 'Historia')]
TABS_CSS = ('<style id="ttabs-css">.ttabs{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;display:flex;gap:0;overflow-x:auto;scrollbar-width:none;background:var(--bg);'
            'border-bottom:1px solid var(--line);margin:16px 0 4px}.ttabs::-webkit-scrollbar{display:none}.ttabs a{flex:none;font-family:var(--display);font-weight:700;font-size:var(--fs-16);'
            'letter-spacing:.04em;text-transform:uppercase;text-decoration:none;color:var(--muted);padding:10px 12px;border-bottom:3px solid transparent}'
            '.ttabs a[aria-current="page"]{color:var(--ink);border-bottom-color:var(--accent)}main h2[id]{scroll-margin-top:120px}'
            '@media (min-width:769px){.ttabs{top:65px}}</style>')
TABS_JS = ('<script id="ttabs-js">(function(){const n=document.querySelector(".ttabs");if(!n)return;const L=[...n.querySelectorAll("a")],S=L.map(a=>a.hash==="#resumen"?null:document.getElementById(a.hash.slice(1)));'
           'function f(){let k=0;S.forEach((s,i)=>{if(s&&s.getBoundingClientRect().top<160)k=i});L.forEach((a,i)=>a.setAttribute("aria-current",i===k?"page":"false"));'
           'const a=L[k];if(a&&(a.offsetLeft<n.scrollLeft||a.offsetLeft+a.offsetWidth>n.scrollLeft+n.clientWidth))n.scrollTo({left:a.offsetLeft-20,behavior:"smooth"})}'
           'L[0].addEventListener("click",e=>{e.preventDefault();scrollTo({top:0,behavior:"smooth"})});L.forEach(a=>a.addEventListener("click",()=>{const t=document.getElementById(a.hash.slice(1)),d=t&&t.closest("details");if(d)d.open=true}));addEventListener("scroll",f,{passive:true});f()})()</script>')


def team_tabs(h):
    """Página de equipo: barra de pestañas fija que salta a cada sección (Resumen · Estadísticas · Calendario · Staff · Roster · Historia)."""
    h = re.sub(r'<nav class="htabs ttabs".*?</nav>', '', h, flags=re.S)
    h = re.sub(r'<style id="ttabs-css">.*?</style>|<script id="ttabs-js">.*?</script>', '', h, flags=re.S)
    tabs = []
    for pre, i, t in TEAM_TABS:
        m = re.search(r'<h2(?: id="[^"]*")?( style="[^"]*")?>' + re.escape(pre), h)
        if not m:
            continue
        h = h[:m.start()] + f'<h2 id="{i}"{m.group(1) or ""}>' + h[m.start() + len(m.group(0)) - len(pre):]
        tabs.append((m.start(), i, t))
    if len(tabs) < 2:
        return h
    tabs.sort()
    nav = TABS_CSS + '<nav class="htabs ttabs" aria-label="Secciones del equipo"><a href="#resumen" aria-current="page">Resumen</a>' + ''.join(f'<a href="#{i}">{t}</a>' for _, i, t in tabs) + '</nav>'
    first = re.search(r'<h2 id="' + tabs[0][1] + '"', h)
    # la barra va antes de la primera sección (después del encabezado y las cifras del equipo)
    cut = h.rfind('<div', 0, first.start()) if False else first.start()
    h = h[:cut] + nav + h[cut:]
    return h.replace('</body>', TABS_JS + '</body>', 1)


def home_header(h, rel):
    """Portadas (14 Grandes y Nacional): cambia el selector, el menú y los botones de la derecha sin tocar el resto."""
    lg = liga(rel) if rel != 'index.html' else '14'
    h = re.sub(r'<a class="lgsw".*?</a>', '', h, count=1, flags=re.S)
    h = re.sub(r'<details class="lgdd[^"]*">.*?</details>(?!</nav>)', '', h, count=1, flags=re.S)
    h = re.sub(r'<details class="lgdd lgsel">.*?</div></details>', '', h, flags=re.S)
    m = re.search(r'<header class="top"[^>]*>.*?</header>', h, re.S)
    if not m:
        return h
    hd = m.group(0)
    if lg != '14':
        hd = re.sub(r'<header class="top"([^>]*?)( data-lg="[^"]*")?>', lambda x: f'<header class="top"{x.group(1)} data-lg="{lg}">', hd, count=1)
    hd = re.sub(r'(</h1>|<a class="brand"[^>]*>.*?</a>)', lambda x: x.group(1) + selector(lg), hd, count=1, flags=re.S)
    hd = re.sub(r'<nav class="topnav" id="topnav"[^>]*>.*?</nav>(</details></nav>)?', lambda x: topnav(rel if rel != 'index.html' else '', lg), hd, count=1, flags=re.S)
    hd = re.sub(r'<nav class="cswitch lgrow".*?</nav>', '', hd, flags=re.S)
    hd = re.sub(r'<div class="confs">.*?</div>', f'<div class="confs">{SRCH}</div>{lgrow(lg)}', hd, count=1, flags=re.S)
    return h.replace(m.group(0), hd, 1)


SHARE_JS = ('<script id="share-bar">(function(){const m=document.querySelector(\'meta[property="og:image"]\');if(!m)return;const img=m.content;if(new URL(img).pathname==="/og.png"||new URL(img).pathname.startsWith("/img/marca/"))return;'
            'const h1=document.querySelector("h1.gm-h1"),anc=document.getElementById("tfav")||document.querySelector(".ph,.gm-top,.hero")||(h1&&(h1.nextElementSibling&&h1.nextElementSibling.matches(".gm-meta")?h1.nextElementSibling:h1));if(!anc)return;'
            'const SEL=/\\/comparar\\/|\\/estadisticas\\/(jugadores|equipos)\\/|\\/equipos\\/estadisticas\\//.test(location.pathname);'
            'const box=document.createElement("div");box.className="shbar";'
            'const t=document.title.split(" | ")[0],u=location.href.split("#")[0],f=(new URL(img).pathname.split("/").filter(Boolean).slice(-2,-1)[0]||"liga-mayor")+".png";'
            'box.innerHTML=\'<button type="button" class="shb" data-s="1"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>Compartir</button>\'+'
            '(SEL?\'\':\'<a class="shb" download="\'+f+\'" href="\'+new URL(img).pathname+new URL(img).search+\'"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>Descargar<span class="shw"> imagen</span></a>\')+\'<span class="shok" hidden>Link copiado</span>\';'
            'const fv=document.getElementById("tfav");if(fv){fv.parentNode.insertBefore(box,fv);box.insertBefore(fv,box.firstChild)}else anc.insertAdjacentElement("afterend",box);'
            'box.querySelector("[data-s]").addEventListener("click",async()=>{try{if(navigator.share){let d={title:t,url:u};'
            'try{const r=await fetch(new URL(img).pathname+new URL(img).search);const bl=await r.blob();const fl=new File([bl],f,{type:"image/png"});if(navigator.canShare&&navigator.canShare({files:[fl]}))d.files=[fl]}catch(e){}'
            'await navigator.share(d);return}await navigator.clipboard.writeText(u);const ok=box.querySelector(".shok");ok.hidden=false;setTimeout(()=>ok.hidden=true,2000)}catch(e){}})})()</script>'
            '<style id="share-css">.shbar{display:flex;flex-wrap:wrap;gap:8px;align-items:stretch;margin:12px 0 4px}.shbar .tfav{margin:0!important;display:inline-flex!important;align-items:center;gap:.3em}@media (max-width:480px){.shbar .shw{display:none}.shbar{gap:6px;flex-wrap:nowrap}.shb,.shbar .tfav{padding:8px 9px!important;font-size:var(--fs-12)!important;letter-spacing:.03em!important;white-space:nowrap}.shb svg{width:14px;height:14px}}@media (max-width:400px){.shb,.shbar .tfav{padding:8px 7px!important;font-size:11px!important;letter-spacing:.02em!important;gap:4px!important}.shb svg{width:13px;height:13px}}.shb{display:inline-flex;align-items:center;gap:6px;font:inherit;font-family:var(--display,"Barlow Condensed"),sans-serif;font-weight:700;font-size:var(--fs-14);letter-spacing:.05em;text-transform:uppercase;'
            'background:var(--surface,transparent);color:var(--ink);border:1px solid var(--line);border-radius:4px;padding:8px 12px;cursor:pointer;text-decoration:none}.shb:hover{border-color:var(--accent)}.shok{font-size:var(--fs-14);color:var(--accent);font-weight:700}</style>')


# Escudos y caché: cada /img/XXX.png (y /img/lfa/XXX.png) se pide con ?v=<huella de sus pixeles>.
# Si se rediseña un escudo, la huella cambia sola y el navegador (y el service worker) bajan el nuevo;
# si no cambia, la dirección queda igual. La huella sale de los pixeles, no del archivo, para que volver a
# guardar el mismo PNG no cambie nada.
_ESC = None


def escudos():
    global _ESC
    if _ESC is None:
        import hashlib
        _ESC = {}
        try:
            from PIL import Image
        except Exception:
            return _ESC
        for sub in ('', 'lfa'):
            d = os.path.join(SITE, 'img', sub)
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                if re.match(r'^[A-Za-z0-9_]+\.png$', f):
                    try:
                        im = Image.open(os.path.join(d, f)).convert('RGBA')
                        _ESC[f'/img/{sub + "/" if sub else ""}{f}'] = hashlib.sha1(im.tobytes() + str(im.size).encode()).hexdigest()[:8]
                    except Exception:
                        pass
    return _ESC


def version_escudos(h):
    E = escudos()
    if not E:
        return h
    return re.sub(r'(/img/(?:lfa/)?[A-Za-z0-9_]+\.png)(?:\?v=[0-9a-f]+)?(?=["\')\s,&])', lambda m: m.group(1) + ('?v=' + E[m.group(1)] if m.group(1) in E else ''), h)


def skip_link(h):
    """«Saltar al contenido»: primer elemento que se enfoca con el teclado; lleva al <main> de la página."""
    h = re.sub(r'<a class="skip" href="#[^"]*">Saltar al contenido</a>', '', h)
    m = re.search(r'<main\b[^>]*>', h)
    b = re.search(r'<body[^>]*>', h)
    if not m or not b:
        return h
    tag = m.group(0)
    idm = re.search(r'\bid="([^"]+)"', tag)
    if idm:
        mid = idm.group(1)
    else:
        mid = 'contenido'
        h = h.replace(tag, tag[:-1] + ' id="contenido">', 1)
    b = re.search(r'<body[^>]*>', h)
    return h[:b.end()] + f'<a class="skip" href="#{mid}">Saltar al contenido</a>' + h[b.end():]


def main():
    n = 0
    FJ = fit_js()
    for root, _, files in os.walk(SITE):
        for f in files:
            if not f.endswith('.html') or f.startswith('google'):
                continue
            fp = os.path.join(root, f)
            rel = os.path.relpath(fp, SITE).replace(os.sep, '/')
            h = open(fp, encoding='utf-8').read()
            new = re.sub(r'<link rel="stylesheet" href="/layout\.css[^"]*" id="lay">', '', h)
            # rendimiento: fuentes sin cursivas que no se usan, preconnect a fonts.gstatic.com y Analytics después de cargar
            new = new.replace('family=Barlow+Condensed:ital,wght@0,500;0,600;0,700;0,800;1,700;1,800', 'family=Barlow+Condensed:wght@500;600;700;800')
            if 'fonts.googleapis.com' in new and 'href="https://fonts.gstatic.com"' not in new:
                new = new.replace('<link rel="preconnect" href="https://fonts.googleapis.com">', '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>', 1)
            new = new.replace('<script async src="https://www.googletagmanager.com/gtag/js?id=G-VFD5Y2D5PC"></script>',
                              '<script>addEventListener(\'load\',()=>setTimeout(()=>{const s=document.createElement(\'script\');s.async=true;s.src=\'https://www.googletagmanager.com/gtag/js?id=G-VFD5Y2D5PC\';document.head.appendChild(s)},1200))</script>')
            new = new.replace('</head>', LINK + '</head>', 1)
            new = fonts_local(new)
            if re.match(r'(2026/)?(nacional/|lfa/)?equipos/[a-z0-9-]+/index\.html$', rel) and not re.match(r'(2026/)?(nacional/|lfa/)?equipos/(comparar|estadisticas)/', rel):
                new = team_tabs(new)
            if rel in ('index.html', 'nacional/index.html'):
                new = home_header(new, rel)
                new = re.sub(r'<script id="lmu-hoja">.*?</script>', '', new, flags=re.S)
                new = re.sub(r'(<head[^>]*>)', lambda m_: m_.group(1) + HOJA_JS, new, count=1)
            else:
                hp_ = LPRE.get((re.search(r'<meta name="lmu-liga" content="(\w+)">', new) or [None, ''])[1], '') + rel
                new = re.sub(r'<header class="top".*?</header>', lambda m: header(hp_), new, count=1, flags=re.S)
            new = re.sub(r'<script id="fit-nav">.*?</script>', '', new, flags=re.S)
            new = new.replace('</body>', FJ + '</body>', 1)
            new = re.sub(r'<p class="sub flinks">.*?</p>', '', new, flags=re.S)
            new = re.sub(r'<section class="follow".*?</section>', '', new, flags=re.S)
            if '</footer>' in new:
                new = new.replace('</footer>', social.follow_html() + FOOT_LINKS + '</footer>', 1)
            elif '</main>' in new and 'http-equiv="refresh"' not in new:   # páginas sin pie (inicio de la Nacional): al final del contenido
                new = new.replace('</main>', social.follow_html() + '</main>', 1)
            new = re.sub(r'<script id="share-bar">.*?</script><style id="share-css">.*?</style>', '', new, flags=re.S)
            if rel not in ('index.html', 'nacional/index.html'):
                new = new.replace('</body>', SHARE_JS + '</body>', 1)
            new = re.sub(r'<nav class="btm".*?</nav>(<script id="btm-js">.*?</script>)?', '', new, flags=re.S)
            if rel not in ('index.html', 'nacional/index.html') and '</body>' in new:
                new = new.replace('</body>', bottom(LPRE.get((re.search(r'<meta name="lmu-liga" content="(\w+)">', new) or [None, ''])[1], '') + rel) + '</body>', 1)
            if rel == 'nacional/index.html':
                new = re.sub(r'<script id="lay-nac">.*?</script>', '', new, flags=re.S)
                new = new.replace('</body>', NAC_JS + '</body>', 1)
            lg_ = liga(LPRE.get((re.search(r'<meta name="lmu-liga" content="(\w+)">', new) or [None, ''])[1], '') + rel) if rel != 'index.html' else '14'
            new = marca(new, lg_)
            if rel != 'index.html' and rel != 'nacional/index.html':
                new = team_color(new)
            new = skip_link(new)
            new = sing(new)
            new = version_escudos(new)
            new = auto_og(new, rel, lg_)
            new = version_og(new)
            if new != h:
                open(fp, 'w', encoding='utf-8').write(new)
                n += 1
    print(f'layout: {n} páginas actualizadas')
    revisa_escudos()
    revisa_repetidas()


_OGV = {}
SIN_OG = {'index.html', 'nacional/index.html', 'lfa/index.html', 'intermedia/index.html', 'contacto/index.html', '404.html'}


def auto_og(h, rel, lg):
    """Páginas que todavía no tienen imagen propia (récords, playoffs, comparar, movimientos, índices…): plantilla SECCIÓN
    con el título y la descripción de la página. Las portadas y contacto se quedan con la imagen de la marca."""
    m = re.search(r'<meta property="og:image" content="https://ligamayorunofficial\.com/img/marca/[^"]*"', h)
    if not m or rel in SIN_OG or not rel.endswith('index.html') or 'http-equiv="refresh"' in h:
        return h
    t = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    if not t:
        return h
    import html as H_
    import ogcards as O
    title = H_.unescape(re.sub(r'<[^>]+>', '', t.group(1))).strip()
    sm = re.search(r'</h1>\s*<p class="gm-meta"[^>]*>(.*?)</p>', h, re.S)
    sub = H_.unescape(re.sub(r'<[^>]+>', '', sm.group(1))).strip() if sm else ''
    sub = re.split(r'(?<=[.;:])\s', sub)[0].rstrip('.:')   # la primera frase
    if not sub or len(sub) > 90:   # si no, la primera frase de la descripción
        dm = re.search(r'<meta name="description" content="([^"]*)"', h)
        sub = re.split(r'(?<=[.;:])\s', H_.unescape(dm.group(1)))[0].rstrip('.:') if dm else ''
        if len(sub) > 90:
            sub = re.split(r',\s', sub)[0] if len(re.split(r',\s', sub)[0]) <= 90 else ''
    d = rel[:-len('index.html')]
    og = O.section('/' + d + 'og.png', lg, title, sub)
    if not og:
        return h
    url = 'https://ligamayorunofficial.com' + og
    h = re.sub(r'(<meta (?:property="og:image(?::secure_url)?"|name="twitter:image") content=")https://ligamayorunofficial\.com/img/marca/[^"]*"', lambda x: x.group(1) + url + '"', h)
    return h


def version_og(h):
    """og:image y twitter:image propios llevan ?v=<huella del archivo>: al cambiar la imagen cambia la dirección,
    y el navegador, WhatsApp, Facebook y X dejan de mostrar la versión vieja guardada."""
    import hashlib

    def rep(m):
        rel = m.group(2)
        fp = os.path.join(SITE, rel)
        if rel not in _OGV:
            _OGV[rel] = hashlib.md5(open(fp, 'rb').read()).hexdigest()[:8] if os.path.exists(fp) else None
        v = _OGV[rel]
        return m.group(1) + rel + (f'?v={v}' if v else '') + '"'
    return re.sub(r'(content="https://ligamayorunofficial\.com/)([^"?]+\.png)(?:\?v=[0-9a-f]+)?"', rep, h)


def revisa_escudos():
    """Validación: un escudo (<img src="/img/…">) que apunta a un archivo que no existe se cambia por el escudo genérico
    y el build avisa en el log qué códigos faltan, para corregir la tabla de equivalencias."""
    import collections
    GEN = '/img/escudo-generico.png'
    falta = collections.Counter()
    pat = re.compile(r'(<img\b[^>]*?\bsrc=")(/img/[^"?#${}]+\.(?:png|svg|jpg|webp))((?:\?[^"]*)?")')
    for dp, _, fs in os.walk(SITE):
        for f in fs:
            if not f.endswith('.html'):
                continue
            fp = os.path.join(dp, f)
            h = open(fp, encoding='utf-8').read()

            def fix(m):
                if os.path.exists(os.path.join(SITE, m.group(2).lstrip('/'))):
                    return m.group(0)
                falta[m.group(2)] += 1
                return m.group(1) + GEN + '"'
            h2 = pat.sub(fix, h)
            if h2 != h:
                open(fp, 'w', encoding='utf-8').write(h2)
    for src, k in falta.most_common():
        print(f'AVISO escudo que no existe: {src} ({k} veces) → se usa {GEN}')


def revisa_repetidas():
    """Validación: una misma oración dos o más veces en un párrafo (p. ej. la frase del Draft acumulada en el texto
    guardado de un equipo) hace fallar el build, para que nunca se publique."""
    import collections
    unesc = __import__('html').unescape
    def sents(t):
        t = re.sub(r'\s+', ' ', unesc(re.sub(r'<[^>]+>', '', t)))
        return [x.strip() for x in re.split(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])', t) if len(x.strip()) >= 30]
    malas = []
    for dp, _, fs in os.walk(SITE):
        for f in fs:
            if not f.endswith('.html'):
                continue
            fp = os.path.join(dp, f)
            for m in re.finditer(r'<p\b[^>]*>(.*?)</p>', open(fp, encoding='utf-8').read(), re.S):
                c = collections.Counter(sents(m.group(1)))
                malas += [(os.path.relpath(fp, SITE), x, k) for x, k in c.items() if k > 1]
    if malas:
        for fp, x, k in malas[:20]:
            print(f'ERROR texto repetido ({k} veces) en {fp}: {x[:120]}')
        sys.exit(f'layout: {len(malas)} oraciones repetidas dentro de un mismo párrafo; no se publica.')


def check_plantillas(site=SITE):
    """Falla si alguna página trae restos de plantilla sin interpolar: {e(, ${, {{ o T[ como texto visible, o un href/src que empiece con /{."""
    malas = []
    for dp, _, fs in os.walk(site):
        for f in fs:
            if not f.endswith('.html'):
                continue
            fp = os.path.join(dp, f)
            h = open(fp, encoding='utf-8').read()
            vis = re.sub(r'<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->', ' ', h, flags=re.S)
            for m in re.finditer(r'\s(?:href|src)="(/?\{[^"]*)"', vis):
                malas.append((fp, 'enlace ' + m.group(1)))
            txt = re.sub(r'<[^>]+>', ' ', vis)
            for pat in ('{e(', '${', '{{', 'T['):
                i = txt.find(pat)
                if i >= 0:
                    malas.append((fp, 'texto «' + re.sub(r'\s+', ' ', txt[max(0, i - 40):i + 40]).strip() + '»'))
    for fp, x in malas[:30]:
        print('ERROR plantilla en', os.path.relpath(fp, site) + ':', x)
    return malas


if __name__ == '__main__':
    main()
    import buscador   # índice del buscador desde el sitemap, con el sitio ya completo
    buscador.main()
    if check_plantillas():
        sys.exit('layout: hay restos de plantilla sin interpolar en páginas publicadas; no se publica.')
    import draft_res   # cada «Nombre (#N, Equipo)» del Draft debe coincidir con el pick N de Draft_2027
    if draft_res.check_site(SITE):
        sys.exit('layout: nombres del Draft que no coinciden con Draft_2027; no se publica.')
    try:   # que el mismo dato diga lo mismo en todas las páginas: avisa (build/data/validacion.txt), no detiene
        import validar_datos
        validar_datos.main()
    except Exception as ex:
        print('validar_datos: no se pudo correr', ex)

