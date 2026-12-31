#!/usr/bin/env python3
"""/movimientos/: movimientos de la ONEFA rumbo a 2027 (head coaches, coordinadores y transferencias de jugadores de los 14 Grandes y la Nacional).

Datos: build/data/movimientos_onefa.json (cada renglón con su fuente). Usa la misma tabla que /lfa/movimientos/ (lfa.movs_html) y la plantilla
JUGADOR de las imágenes para compartir (ogcards.player) para la tarjeta del movimiento más reciente.
Uso: python3 build/movimientos.py   (después de coaches.py y antes de lfa.py, que pone la tarjeta en «Temporada baja» de la portada)
"""
import os, re, json, html, datetime

import generate as G
import jugadores as J
import lfa as L

e = html.escape
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
COLORS = {'head coach': '#1F7A4D', 'coordinador': '#2563eb', 'transferencia': '#7a5af8', 'compromiso': '#c2410c', 'salida': '#b91c1c'}   # Liga Mayor en verde


def load():
    d = json.load(open(os.path.join(DATA, 'movimientos_onefa.json'), encoding='utf-8'))
    return sorted(d.get('movs', []), key=lambda m: m.get('fecha', ''), reverse=True)


def team(liga, k):
    if liga not in ('14G', 'NAC'):
        return None   # texto libre (p. ej. «Prepa · clase 2027»): sin escudo
    try:
        return J.team(liga, k) if k else None
    except Exception:
        return None


def coach_urls():
    """Nombre → perfil: /coaches/<slug>/ o /jugadores/<slug>/ si la página existe (mismo slug que usan coaches.py y jugadores.py)."""
    class U(dict):
        def get(self, name, d=None):
            for base in ('coaches', 'jugadores'):
                s_ = J.slug(name or '')
                if s_ and os.path.exists(os.path.join(G.SITE, base, s_, 'index.html')):
                    return f'/{base}/{s_}/'
            return d
    return U()

def rows(M):
    """Renglones con el formato de lfa.movs_html (jugador, posicion, de, a, procedencia, detalle, fuente, link)."""
    U = coach_urls()
    R = []
    for m in M:
        R.append({'fecha': m['fecha'], 'tipo': m['tipo'].lower(), 'jugador': m['nombre'], 'url': None if m.get('sin_perfil') else (m.get('url') or U.get(m['nombre'])),
                  'posicion': m.get('cargo', ''), 'de': m.get('liga_de', '14G') + ':' + m.get('de', ''), 'a': m.get('liga_a', '14G') + ':' + m.get('a', ''),
                  'procedencia': ' → '.join(x for x in (m.get('de_cargo', '').capitalize(), m.get('a_cargo', '').capitalize()) if x),
                  'detalle': m.get('detalle', ''), 'fuente': m.get('fuente', ''), 'link': m.get('link', '')})
    return R


def lado(x):
    liga, _, k = (x or '').partition(':')
    T = team(liga, k)
    if T:
        return (f'<a href="{T["url"]}" style="display:inline-flex;gap:6px;align-items:center;color:inherit;text-decoration:none">'
                f'<img class="lch" src="{T["img"]}" alt="" width="24" height="24" style="image-rendering:pixelated">{e(T["n"])}</a>')
    return e(k or '—')


def coach_avatar(m):
    """El muñequito del perfil (/coaches/… o /jugadores/…) y el color del panel (el uniforme del equipo nuevo), para la tarjeta."""
    u = m.get('url') or coach_urls().get(m['nombre'])
    if not u:
        return None, None
    fp = os.path.join(G.SITE, u.strip('/'), 'index.html')
    if not os.path.exists(fp):
        return None, None
    import avatar as AV
    import coach_av as CA
    panel = AV.uniform(m.get('liga_a', '14G'), m.get('a')).get('j')
    if u.startswith('/coaches/'):
        # mismo muñequito que el perfil (coaches.avatar), pero dibujado al tamaño de la tarjeta para que se vea nítido
        h_ = sum(map(ord, m['nombre']))
        return CA.big(AV.uniform(m.get('liga_a', '14G'), m.get('a')), AV.SKIN[h_ % len(AV.SKIN)], (h_ // 7) % len(CA.POSES), 320), panel
    a = re.search(r'<div class="av">.*?src="([^"]+\.png)"', open(fp, encoding='utf-8').read(), re.S)
    return (a.group(1) if a else None), panel


def og(m):
    """Tarjeta para compartir del movimiento (plantilla JUGADOR): escudo del equipo nuevo, NUEVO HEAD COACH, nombre, antes y fuente."""
    import ogcards as O
    T = team(m.get('liga_a', '14G'), m.get('a'))
    Td = team(m.get('liga_de', '14G'), m.get('de'))
    antes = f'Antes: {m.get("de_cargo", "")} de {Td["n"] if Td else m.get("de", "")}'.replace(': ', ': ', 1)
    av, panel = coach_avatar(m)
    return O.player('/movimientos/og.png', m.get('liga_a', '14G'), m['nombre'], av, panel, None, T['img'] if T else None,
                    T['n'] if T else '', '', antes, [(L.mov_fecha(m['fecha']), 'Anuncio')],
                    kicker=f'Nuevo {m["tipo"].lower()}', note=f'Fuente: {m.get("fuente", "")}' + (f' ({re.sub(r"^https?://(www\\.)?", "", m["link"]).split("/")[0]})' if m.get('link') else ''))


def page(M):
    nav, ld = G.crumbs([('Inicio', '/'), ('Movimientos', None)])
    body = nav + (f'<h1>Movimientos Liga Mayor {G.YEAR + 1}</h1>'
                  '<p class="gm-meta">Cambios de head coaches, coordinadores, transferencias y compromisos de prospectos de los 14 Grandes y la Conferencia Nacional rumbo a la temporada '
                  f'{G.YEAR + 1}, del más reciente al más viejo. Cada movimiento lleva su fuente; usamos el anuncio oficial cuando existe.</p>')
    body += L.movs_html(rows(M), lado=lado, colors=COLORS, head='Nombre', fuente=True) if M else '<p class="gm-meta">Todavía no hay movimientos.</p>'
    body += ('<div class="cta2" style="margin-top:14px"><a href="/coaches/"><b>Coaches de la Liga Mayor</b><span>Head coaches y coordinadores de cada equipo</span></a>'
             '<a href="/lfa/movimientos/"><b>Movimientos LFA</b><span>Firmas, renovaciones, trades y bajas de la liga profesional</span></a></div>'
             '<p class="cnote" style="font-size:var(--fs-12);color:var(--muted);margin-top:10px">¿Falta un movimiento o ves un dato equivocado? <a href="/contacto/">Avísanos</a>.</p>')
    ogi = og(M[0]) if M and M[0].get('og') else None
    desc = (f'Movimientos de la Liga Mayor ONEFA rumbo a {G.YEAR + 1}: head coaches, coordinadores, transferencias y compromisos de prospectos de los 14 Grandes y la Conferencia Nacional, con fuente.'
            + (f' Último: {M[0]["nombre"]}, {M[0]["tipo"].lower()} de {(team(M[0].get("liga_a", "14G"), M[0].get("a")) or {}).get("n", M[0].get("a", ""))}.' if M else ''))
    return J.liga_meta(G.page(f'Movimientos y fichajes Liga Mayor ONEFA {G.YEAR + 1}: head coaches, transferencias y compromisos | Liga Mayor Unofficial',
                              desc.replace(', ).', ').'), '/movimientos/', body, [ld], og_img=ogi), None)


def sitemap():
    sp = os.path.join(G.SITE, 'sitemap.xml')
    sm = open(sp, encoding='utf-8').read()
    sm = re.sub(r'<url><loc>' + re.escape(G.URL) + r'/movimientos/</loc>.*?</url>\n?', '', sm, flags=re.S)
    sm = sm.replace('</urlset>', f'<url><loc>{G.URL}/movimientos/</loc><lastmod>{datetime.date.today().isoformat()}</lastmod></url>\n</urlset>')
    open(sp, 'w', encoding='utf-8').write(sm)


def main():
    M = load()
    ch = G.write('/movimientos/', page(M))
    sitemap()
    print(f'movimientos ONEFA: {len(M)} registros, página {"cambió" if ch else "sin cambios"}')


if __name__ == '__main__':
    main()
