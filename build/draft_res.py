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


def picks():
    global _D
    if _D is None:
        _D = json.load(open(FP, encoding='utf-8'))['picks'] if os.path.exists(FP) else []
    return _D


def of_team(url):
    """Elegidos que vienen del equipo de la ONEFA con esa página (/equipos/<eq>/ o /nacional/equipos/<eq>/)."""
    return [p for p in picks() if p.get('onefa_url') == url]


def onefa_total():
    return [p for p in picks() if p.get('onefa_url') or 'ya no compite' in p.get('onefa', '')]


def short(p):
    """Nombre corto para los textos (el de la hoja, con los acentos del perfil)."""
    return p.get('corto') or p['jugador']


def sentence(url, links=False):
    """«Del Draft LFA 2027 salieron 2 jugadores: Azael Granados (#1, Osos) y …» para el texto del equipo."""
    L = of_team(url)
    if not picks():
        return ''
    if not L:
        return f'Ninguno de sus jugadores fue elegido en el Draft LFA {DRAFT_YEAR}.'
    nm = lambda p: (f'<a href="{p["url"]}">{e(short(p))}</a>' if links and p.get('url') else (e(short(p)) if links else short(p))) + f' (#{p["pick"]}, {p["lfa"]})'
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
