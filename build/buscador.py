"""Índice del buscador (/jugadores/?buscar): se arma al final de cada build desde el sitemap.

Lee site/sitemap.xml, toma el <title> y el <h1> de cada página (menos los perfiles de jugador, que ya
van en el índice de jugadores) y escribe site/buscar.json: [[titulo, sección, palabras, url], ...].
Así entran solas la Intermedia, los coaches, Movimientos y cualquier sección nueva.
"""
import html, json, os, re

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site')


def seccion(u):
    for pre, s in (('/intermedia/', 'Intermedia'), ('/lfa/', 'LFA'), ('/nacional/', 'Conferencia Nacional'), ('/coaches/', 'Coach'),
                   ('/juegos/', 'Partido · 14 Grandes'), ('/equipos/', '14 Grandes'), ('/historia/', 'Historia'), ('/movimientos/', 'Liga Mayor')):
        if u.startswith(pre):
            return s
    return 'Sección'


def main():
    sm = open(os.path.join(SITE, 'sitemap.xml'), encoding='utf-8').read()
    urls = sorted({re.sub(r'^https?://[^/]+', '', u) for u in re.findall(r'<loc>([^<]+)</loc>', sm)})
    out = []
    for u in urls:
        if re.match(r'^/jugadores/(?!comparar/)[^/]+/', u):   # perfiles de jugador: ya están en el índice de jugadores
            continue
        fp = os.path.join(SITE, u.strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read(60000)
        t = re.search(r'<title>(.*?)</title>', h, re.S)
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
        cl = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()
        tt = cl(t.group(1)).split(' | ')[0] if t else ''
        hh = cl(h1.group(1)) if h1 else ''
        if not (tt or hh):
            continue
        name = hh if hh and len(hh) <= 70 else tt
        kw = ' '.join(dict.fromkeys((tt + ' ' + hh + ' ' + u.replace('/', ' ').replace('-', ' ')).split()))
        out.append([name, seccion(u), kw, u])
    json.dump(out, open(os.path.join(SITE, 'buscar.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'Buscador: {len(out)} páginas en /buscar.json')


if __name__ == '__main__':
    main()
