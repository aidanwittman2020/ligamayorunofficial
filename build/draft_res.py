"""Resultado del Draft LFA para los equipos de la ONEFA (build/data/draft_<año>_resultados.json, lo escribe lfa.py).

Lo usan generate.py (textos de cada equipo), extras.py (/prospectos-2026/ y /2027/) y jugadores.py.
"""
import html
import json
import os
import re

DRAFT_YEAR = 2027
FP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', f'draft_{DRAFT_YEAR}_resultados.json')
e = html.escape
_D = None


SHEET_CSV = 'https://docs.google.com/spreadsheets/d/1NbdADvPx9mehvk-lrPc8s0jgdBpNHnpQispG9oXSX7g/gviz/tq?tqx=out:csv&sheet=Draft_' + str(DRAFT_YEAR)


def _sheet_names():
    """{pick: nombre} tal como está hoy en la pestaña Draft_<año> (así los textos no esperan a la siguiente corrida)."""
    if os.environ.get('LOCAL_DIR'):
        return {}
    try:
        import csv, io, urllib.request
        t = urllib.request.urlopen(SHEET_CSV, timeout=20).read().decode('utf-8')
        R = list(csv.reader(io.StringIO(t)))
        h = [x.strip().lower() for x in R[0]]
        ip, ij = h.index('pick'), h.index('jugador')
        return {int(r[ip]): r[ij].strip() for r in R[1:] if len(r) > ij and r[ip].strip().isdigit() and r[ij].strip()}
    except Exception as ex:
        print('draft_res: no se pudo leer Draft_%d (%s); uso el JSON' % (DRAFT_YEAR, ex))
        return {}


def _acentos(hoja, full):
    import unicodedata
    nz = lambda x: unicodedata.normalize('NFD', x.lower()).encode('ascii', 'ignore').decode()
    pw = full.split()
    return ' '.join(next((w for w in pw if nz(w) == nz(x)), x) for x in hoja.split())


def picks():
    global _D
    if _D is None:
        _D = json.load(open(FP, encoding='utf-8'))['picks'] if os.path.exists(FP) else []
        sh = _sheet_names()
        for p in _D:
            if p.get('pick') in sh:
                p['corto'] = _acentos(sh[p['pick']], p.get('jugador', ''))
    return _D


def of_team(url):
    """Elegidos que vienen del equipo de la ONEFA con esa página (/equipos/<eq>/ o /nacional/equipos/<eq>/)."""
    return [p for p in picks() if p.get('onefa_url') == url]


def onefa_total():
    return [p for p in picks() if p.get('onefa_url') or 'ya no compite' in p.get('onefa', '')]


def short(p):
    """Nombre corto para los textos (el de la hoja, con los acentos del perfil)."""
    return p.get('corto') or p['jugador']


def sentence(url, links=False, pos=False):
    """«Del Draft LFA 2027 salieron 2 jugadores: Azael Granados (#1, Osos) y …» para el texto del equipo."""
    L = of_team(url)
    if not picks():
        return ''
    if not L:
        return f'Ninguno de sus jugadores fue elegido en el Draft LFA {DRAFT_YEAR}.'
    nm = lambda p: (f'<a href="{p["url"]}">{e(short(p))}</a>' if links and p.get('url') else (e(short(p)) if links else short(p))) + ' (' + (f'{p["pos"]}, ' if pos and p.get('pos') else '') + f'#{p["pick"]}, {p["lfa"]})'
    xs = [nm(p) for p in L]
    lst = xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' y ' + xs[-1]
    return (f'Del Draft LFA {DRAFT_YEAR} salió {lst}.' if len(L) == 1 else f'Del Draft LFA {DRAFT_YEAR} salieron {len(L)} jugadores: {lst}.')


DRAFT_SENT = re.compile(r'\s*[^.]*(?:Para 2027 (?:se van|se va|se declar|pierden)|al Draft LFA 2027|elegibles al Draft LFA|[Ss]e van? al Draft LFA|Para el Draft LFA se declar)[^.]*\.(?:\s|$)')
# La frase del resultado que agrega sentence(): se quita antes de volver a ponerla, para que el texto guardado nunca la acumule
RES_SENT = re.compile(r'\s*(?:Del Draft LFA \d{4} sali(?:ó|eron) .*?\)\.|Ninguno de sus jugadores fue elegido en el Draft LFA \d{4}\.)')


def base(txt):
    """El resumen de temporada sin ninguna frase del Draft (ni la de antes ni la del resultado)."""
    return DRAFT_SENT.sub(' ', RES_SENT.sub('', txt or '')).strip()


def clean(txt, url):
    """Quita del texto la frase de antes del Draft («Para 2027 se van al Draft…») y agrega el resultado."""
    if not picks() or not txt:
        return txt
    t = base(txt)
    s = sentence(url)
    return (t + ' ' + s).strip() if s else t


def check_site(site):
    """Valida que cada «Nombre (#N, Equipo)» de las frases del Draft en el sitio coincida con el pick N de Draft_2027."""
    import glob
    by = {p['pick']: p for p in picks()}
    bad = []
    for fp in glob.glob(os.path.join(site, '**', 'index.html'), recursive=True):
        h = open(fp, encoding='utf-8').read()
        if 'Draft LFA %d sal' % DRAFT_YEAR not in h:
            continue
        t = html.unescape(re.sub(r'<[^>]+>', '', h))
        for fr in re.findall(r'Del Draft LFA %d sali(?:ó|eron) [^.]*?\)\.' % DRAFT_YEAR, t):
            for nm, pk, eq in re.findall(r'(?:: |, | y |salió )([^,:()]+?) \((?:[A-Z/]+, )?#(\d+), ([^)]+)\)', fr):
                p = by.get(int(pk))
                if not p or nm.strip() != short(p) or eq.strip() != p['lfa']:
                    bad.append((os.path.relpath(fp, site), nm.strip(), pk, eq, short(p) if p else '?'))
    for b in bad[:20]:
        print('ERROR Draft: %s: «%s (#%s, %s)»; en Draft_2027 el pick es %s' % b)
    return bad
