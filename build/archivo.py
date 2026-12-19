"""Archivo de temporadas: congela una copia de la tabla, los líderes, los rankings y las páginas de equipo
en /<año>/... para que no se pierdan cuando arranque la temporada siguiente.

Se congela UNA sola vez por temporada (si /<año>/index.html ya existe no se vuelve a copiar), así que las
copias quedan como estaban al terminar el año. Lo único que se vuelve a tocar en cada corrida es el sitemap
(para que las páginas del archivo sigan listadas) y el selector de temporada de las páginas actuales.

    python3 build/archivo.py           # congela la temporada terminada si falta
"""
import datetime
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as G

SITE = G.SITE
URL = G.URL
e = html.escape

# Temporadas terminadas que se archivan, con su resumen. Se agrega una línea por año.
SEASONS = {
    2026: {
        'listo': datetime.date(2026, 11, 28),  # día siguiente a la final
        'campeon': ('Borregos Monterrey', 'MTY'), 'final': 'Venció 27-14 a Auténticos Tigres en el Estadio Gaspar Mass',
        'nac': ('Leones Anáhuac Querétaro', 'Venció 24-21 en tiempo extra a Águilas UACH; sube a los 14 Grandes en 2027'),
    },
}
CURRENT = G.YEAR if hasattr(G, 'YEAR') else 2026


def pages(y):
    """(página actual, página del archivo) que se congelan."""
    out = [('tabla/', f'{y}/tabla/'), ('lideres/', f'{y}/lideres/'), ('equipos/estadisticas/', f'{y}/equipos/estadisticas/'),
           ('nacional/estadisticas/', f'{y}/nacional/estadisticas/')]
    for base in ('equipos', 'nacional/equipos'):
        d = os.path.join(SITE, base)
        for s in sorted(os.listdir(d)):
            if s in ('comparar', 'estadisticas') or not os.path.exists(os.path.join(d, s, 'index.html')):
                continue
            out.append((f'{base}/{s}/', f'{y}/{base}/{s}/'))
    return out


WNAV_CSS = ('<style>.wnav{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0}.wnav a,.wnav span{font-family:var(--display);font-weight:700;font-size:var(--fs-14);letter-spacing:.04em;'
            'text-transform:uppercase;text-decoration:none;padding:6px 10px;border:1px solid var(--line);border-radius:4px;color:var(--ink);background:var(--surface)}'
            '.wnav .on{background:var(--accent);border-color:var(--accent);color:#fff}.wnav b{font-family:var(--display);font-size:var(--fs-14);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);align-self:center;margin-right:4px}</style>')


def season_nav(live, y, on_archive):
    """Selector de temporada (como el de ESPN): Actual · 2026 · ... con el mismo estilo de los botones de semana."""
    yrs = sorted(SEASONS, reverse=True)
    a = f'<a href="/{live}"{" class=\"on\" aria-current=\"page\"" if not on_archive else ""}>Actual</a>' if CURRENT > max(yrs) else ''
    a += ''.join(f'<a href="/{x}/{live}"{" class=\"on\" aria-current=\"page\"" if on_archive and x == y else ""}>{x}</a>' for x in yrs)
    return f'<nav class="wnav szn" aria-label="Temporadas"><b>Temporada</b>{a}</nav>'


def freeze(y):
    S = SEASONS[y]
    P = pages(y)
    arch = {src for src, _ in P}
    for src, dst in P:
        sp = os.path.join(SITE, src, 'index.html')
        if not os.path.exists(sp):
            continue
        h = open(sp, encoding='utf-8').read()
        # dirección propia
        h = h.replace(f'{URL}/{src}"', f'{URL}/{dst}"').replace(f'{URL}/{src}<', f'{URL}/{dst}<')
        h = re.sub(r'<title>', f'<title>Temporada {y} · ', h, count=1)
        h = re.sub(r'(<meta property="og:title" content=")', rf'\g<1>Temporada {y} · ', h, count=1)
        # dentro del archivo, los enlaces a otras páginas archivadas se quedan en el archivo
        h = re.sub(r'href="/((?:nacional/)?equipos/[a-z0-9-]+/|tabla/|lideres/|equipos/estadisticas/|nacional/estadisticas/)"',
                   lambda m: f'href="/{y}/{m.group(1)}"' if m.group(1) in arch else m.group(0), h)
        banner = (WNAV_CSS + f'<div class="cta2 one" style="margin:10px 0 4px"><a href="/{y}/"><b>Archivo · Temporada {y}</b><span>Así quedó al terminar la temporada. '
                  f'Campeón: {e(S["campeon"][0])}. Ver todo {y} →</span></a></div>' + season_nav(src, y, True))
        h = re.sub(r'(<nav class="crumbs"[^>]*><a href="/">Inicio</a>)', rf'\1<span class="sep" aria-hidden="true">/</span><a href="/{y}/">{y}</a>', h, count=1)
        h = re.sub(r'(<nav class="crumbs".*?</nav>)', lambda m: m.group(1) + banner, h, count=1, flags=re.S)
        os.makedirs(os.path.dirname(os.path.join(SITE, dst, 'index.html')), exist_ok=True)
        open(os.path.join(SITE, dst, 'index.html'), 'w', encoding='utf-8').write(h)
    hub(y, P)
    print(f'archivo: temporada {y} congelada ({len(P)} páginas)')


def hub(y, P):
    S = SEASONS[y]
    nav, ld = G.crumbs([('Inicio', '/'), (f'Temporada {y}', None)])
    mas = lambda L: '<div class="mas">' + ''.join(f'<a href="{u}"><b>{e(t)}</b><span>{e(d)}</span></a>' for t, d, u in L) + '</div>'
    b = nav + f'<h1 class="gm-h1">Temporada {y} de la Liga Mayor ONEFA</h1><p class="gm-meta">Así terminó la temporada {y}: campeones, tabla final, playoffs, líderes y la página de cada equipo.</p>'
    b += (f'<div class="facts4"><div><b style="font-size:var(--fs-20)">{e(S["campeon"][0])}</b><span>Campeón 14 Grandes</span></div><div><b style="font-size:var(--fs-20)">27-14</b><span>{e(S["final"])}</span></div>'
          f'<div><b style="font-size:var(--fs-20)">{e(S["nac"][0])}</b><span>Campeón Conferencia Nacional</span></div><div><b style="font-size:var(--fs-20)">{len([p for p in P if "equipos/" in p[0] and "estadisticas" not in p[0]])}</b><span>Equipos</span></div></div>')
    b += '<h2 style="font-size:var(--fs-28);margin-top:20px">Temporada</h2>' + mas([
        ('Tabla final', '14 Grandes y Conferencia Nacional', f'/{y}/tabla/'), ('Playoffs y final', 'Cuartos, semifinales y la final', f'/juegos/{y}/final/'),
        ('Calendario y resultados', 'Las 10 semanas, juego por juego', f'/juegos/{y}/'), ('Líderes', 'Pase, tierra, recepción y defensa', f'/{y}/lideres/'),
        ('Rankings de equipos', 'Mejor ofensiva, defensiva y disciplina', f'/{y}/equipos/estadisticas/'), (f'Equipo ideal {y}', 'Los mejores por posición', f'/equipo-ideal-{y}/')])
    def card(dst):
        h = open(os.path.join(SITE, dst, 'index.html'), encoding='utf-8').read()
        h = h[h.find('<main'):]
        n = re.search(r'<h1[^>]*>([^<]+)', h)
        im = re.search(r'<img[^>]+src="(/img/[^"?]+\.png)(?:\?v=[0-9a-f]+)?"', h)
        return f'<a href="/{dst}">' + (f'<img src="{im.group(1)}" alt="" width="30" height="30">' if im else '') + f'{e(n.group(1).strip() if n else dst)}</a>'
    tg = lambda base: '<div class="tg">' + ''.join(card(dst) for src, dst in P if src.startswith(base) and src.count('/') == base.count('/') + 1 and 'estadisticas' not in src) + '</div>'
    b += ('<style>.tg{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}.tg a{display:flex;gap:8px;align-items:center;background:var(--surface);border:1px solid var(--line);'
          'border-radius:4px;padding:8px;text-decoration:none;color:inherit;font-weight:600;font-size:var(--fs-14)}.tg img{width:30px;height:30px;image-rendering:pixelated}</style>')
    b += f'<h2 style="font-size:var(--fs-28);margin-top:20px">Equipos 14 Grandes</h2>' + tg('equipos/')
    b += f'<h2 style="font-size:var(--fs-28);margin-top:20px">Conferencia Nacional</h2>' + tg('nacional/equipos/')
    if (y - 1) in PAST:
        b += f'<p class="sub" style="margin-top:14px"><a href="/{y - 1}/">← Temporada {y - 1}</a></p>'
    b += f'<p class="note">Copia congelada al terminar la temporada {y}. Las páginas actuales se actualizan con la temporada en curso.</p>'
    G.write(f'/{y}/', G.page(f'Temporada {y} Liga Mayor ONEFA: campeón, tabla final, playoffs y líderes | Liga Mayor Unofficial',
                             f'Archivo de la temporada {y} de la Liga Mayor ONEFA: campeón, tabla final, playoffs, líderes y la página de cada equipo.', f'/{y}/', b, [ld]))


# Temporadas anteriores al sitio: solo lo que hay con fuente (historial_equipos.json), sin copias congeladas.
PAST = {2025: {'final': '/historia/finales/2025/', 'sig': 2026,
               # equipos de ese año que ya no están en los 14 Grandes (no tienen historial propio): Pumas Acatlán bajó a la Nacional.
               # 1-8 sale de cuadrar la tabla (14 equipos × 9 juegos = 63-63) y Claro Sports confirma que ganó un juego y descendió.
               'extra': [(14, 'PAC', '1-8', 'descendió a la Conferencia Nacional')]}}


def past(y):
    import json
    H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'historial_equipos.json'), encoding='utf-8'))
    src = [x for x in H.get('_fuentes', []) if str(y) in x[0]]
    rows, nac = [], None
    for k, v in H.items():
        if k.startswith('_') or not isinstance(v, dict) or str(y) not in v:
            continue
        t = v[str(y)]
        m = re.match(r'(\d+)-(\d+) \((\d+)\.º\) · (.*)', t)
        if m:
            rows.append((int(m.group(3)), k, f'{m.group(1)}-{m.group(2)}', m.group(4)))
        elif 'Nacional' in t and 'campeón' in t:
            nac = k
    rows += PAST[y].get('extra', [])
    rows.sort()
    if not rows:
        return
    champ = next((r for r in rows if r[3].startswith('campeón')), None)
    fm = re.search(r'(\d+-\d+) a (.+)$', champ[3]) if champ else None
    nav, ld = G.crumbs([('Inicio', '/'), ('Historia', '/historia/'), (f'Temporada {y}', None)])
    tn = lambda k: G.TEAMS[k]['n'] if k in G.TEAMS else G.NFULL.get(k, k)
    b = nav + f'<h1 class="gm-h1">Temporada {y} de la Liga Mayor ONEFA</h1><p class="gm-meta">Así terminó la temporada {y} de los 14 Grandes: campeón, tabla final y hasta dónde llegó cada equipo. <a href="/{PAST[y]["sig"]}/">Temporada {PAST[y]["sig"]} →</a></p>'
    b += '<div class="facts4">'
    if champ:
        b += f'<div><b style="font-size:var(--fs-20)">{e(tn(champ[1]))}</b><span>Campeón 14 Grandes</span></div>'
    if fm:
        b += f'<div><b style="font-size:var(--fs-20)">{e(fm.group(1))}</b><span>Final contra {e(fm.group(2))}</span></div>'
    if nac:
        b += f'<div><b style="font-size:var(--fs-20)">{e(tn(nac))}</b><span>Campeón Conferencia Nacional (sube a los 14 Grandes)</span></div>'
    b += f'<div><b style="font-size:var(--fs-20)">{len(rows)}</b><span>Equipos en los 14 Grandes</span></div></div>'
    tr = ''.join(f'<tr><td class="pos num">{pos}</td><td class="team"><div class="tname"><img src="/img/{k}.png" alt="" width="28" height="28" style="width:28px;height:28px">'
                 f'<a href="/equipos/{G.SLUG[k]}/">{e(tn(k))}</a></div><small style="display:block;color:var(--muted);font-size:var(--fs-14);margin-top:2px">{e(res[:1].upper() + res[1:])}</small></td><td class="num">{rec}</td></tr>'
                 if k in G.SLUG else f'<tr><td class="pos num">{pos}</td><td class="team">{e(tn(k))}<small style="display:block;color:var(--muted);font-size:var(--fs-14);margin-top:2px">{e(res[:1].upper() + res[1:])}</small></td><td class="num">{rec}</td></tr>'
                 for pos, k, rec, res in rows)
    b += (f'<h2 style="font-size:var(--fs-28);margin-top:20px">Tabla final</h2><div class="tbl-box"><table><thead><tr><th>#</th><th>Equipo</th><th>G-P</th></tr></thead>'
          f'<tbody>{tr}</tbody></table></div>')
    b += f'<div class="more" style="margin-top:14px"><a href="{PAST[y]["final"]}">La final {y} →</a><a href="/historia/">Campeones desde 1978 →</a><a href="/{PAST[y]["sig"]}/">Temporada {PAST[y]["sig"]} →</a></div>'
    if PAST[y].get('extra'):
        src = src + [('Claro Sports (descenso de Pumas Acatlán)', 'https://www.clarosports.com/futbol-americano/inicio-temporada-onefa-2026/')]
    if src:
        b += '<p class="note">Fuente: ' + ' · '.join(f'<a href="{e(u)}" rel="noopener">{e(n)}</a>' for n, u in src) + '. Estadísticas individuales y páginas de equipo de ese año: no hay copia en el sitio.</p>'
    G.write(f'/{y}/', G.page(f'Temporada {y} Liga Mayor ONEFA: campeón, final y tabla final | Liga Mayor Unofficial',
                             f'Temporada {y} de la Liga Mayor ONEFA: ' + (f'{tn(champ[1])} campeón' + (f' ({fm.group(1)} a {fm.group(2)} en la final)' if fm else '') + ', ' if champ else '') + 'tabla final de los 14 Grandes y campeón de la Conferencia Nacional.',
                             f'/{y}/', b, [ld]))


def live_nav():
    """En las páginas actuales: el selector de temporada solo aparece cuando ya hay una temporada nueva."""
    for y in SEASONS:
        if CURRENT <= y or not os.path.exists(os.path.join(SITE, str(y), 'index.html')):
            continue
        for src, _ in pages(y):
            sp = os.path.join(SITE, src, 'index.html')
            if not os.path.exists(sp):
                continue
            h = open(sp, encoding='utf-8').read()
            h2 = re.sub(r'<style>\.wnav\{[^<]*</style><nav class="wnav szn".*?</nav>', '', h, flags=re.S)
            h2 = re.sub(r'(<nav class="crumbs".*?</nav>)', lambda m: m.group(1) + WNAV_CSS + season_nav(src, y, False), h2, count=1, flags=re.S)
            if h2 != h:
                open(sp, 'w', encoding='utf-8').write(h2)


def sitemap():
    sp = os.path.join(SITE, 'sitemap.xml')
    sm = open(sp, encoding='utf-8').read()
    add = []
    for y in SEASONS:
        if CURRENT <= y:   # mientras sea la temporada actual, el archivo no va al sitemap (su principal es la versión sin año)
            sm = re.sub(rf'<url><loc>{re.escape(URL)}/{y}/(?:tabla|lideres|equipos|nacional)/[^<]*</loc>.*?</url>\n?', '', sm, flags=re.S)
            open(sp, 'w', encoding='utf-8').write(sm)
            continue
        if not os.path.exists(os.path.join(SITE, str(y), 'index.html')):
            continue
        for u in [f'/{y}/'] + [f'/{d}' for _, d in pages(y)]:
            if os.path.exists(os.path.join(SITE, u.strip('/'), 'index.html')) and f'<loc>{URL}{u}</loc>' not in sm:
                add.append(f'<url><loc>{URL}{u}</loc><lastmod>{datetime.date.today().isoformat()}</lastmod></url>\n')
    for y in PAST:
        if os.path.exists(os.path.join(SITE, str(y), 'index.html')) and f'<loc>{URL}/{y}/</loc>' not in sm:
            add.append(f'<url><loc>{URL}/{y}/</loc><lastmod>{datetime.date.today().isoformat()}</lastmod></url>\n')
    if add:
        open(sp, 'w', encoding='utf-8').write(sm.replace('</urlset>', ''.join(add) + '</urlset>'))


def relink():
    """Las copias del archivo apuntan a la URL estable de cada jugador (la vieja, con equipo, solo redirige)."""
    import json
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ids_jugadores.json')
    if not os.path.exists(fp):
        return
    M = {a: r['url'] for r in json.load(open(fp, encoding='utf-8')).values() if r.get('url') for a in r.get('antes', [])}
    if not M:
        return
    rx = re.compile(r'href="(/jugadores/[a-z0-9-]+/[a-z0-9-]+/)"')
    for y in SEASONS:
        for d, _, fs in os.walk(os.path.join(SITE, str(y))):
            for f in fs:
                if f != 'index.html':
                    continue
                q = os.path.join(d, f)
                h = open(q, encoding='utf-8').read()
                h2 = rx.sub(lambda m: f'href="{M.get(m.group(1), m.group(1))}"', h)
                if h2 != h:
                    open(q, 'w', encoding='utf-8').write(h2)


def canon():
    """Mientras la temporada archivada siga siendo la actual, cada página /AAAA/... le dice a Google que la principal es la versión sin año
    (evita contenido duplicado). Cuando arranque la temporada siguiente, el archivo vuelve a ser su propia página principal.
    El título queda «Borregos CEM ONEFA · Temporada 2026 (archivo): …», sin el año repetido."""
    for y in SEASONS:
        if not os.path.exists(os.path.join(SITE, str(y), 'index.html')):
            continue
        for src, dst in pages(y):
            fp = os.path.join(SITE, dst, 'index.html')
            if not os.path.exists(fp):
                continue
            h = open(fp, encoding='utf-8').read()
            target = f'{URL}/{src}' if CURRENT <= y else f'{URL}/{dst}'
            h2 = re.sub(r'<link rel="canonical" href="[^"]*"', f'<link rel="canonical" href="{target}"', h, count=1)
            def tt(m, y=y):
                t = m.group(2)
                if '(archivo)' in t:
                    return m.group(0)
                t = re.sub(rf'^Temporada {y} · ', '', t)
                t = re.sub(rf' {y}(?=[:|·]| )', '', t, count=1)
                head, sep, rest = t.partition(':') if ':' in t.split('|')[0] else t.partition(' |')
                return f'{m.group(1)}{head.strip()} · Temporada {y} (archivo){sep}{rest}{m.group(3)}'
            h2 = re.sub(r'(<title>)([^<]*)(</title>)', tt, h2, count=1)
            h2 = re.sub(r'(<meta property="og:title" content=")([^"]*)(")', tt, h2, count=1)
            if h2 != h:
                open(fp, 'w', encoding='utf-8').write(h2)


def main():
    hoy = datetime.date.today()
    for y, S in SEASONS.items():
        if hoy >= S['listo'] and not os.path.exists(os.path.join(SITE, str(y), 'index.html')):
            freeze(y)
    for y in PAST:
        past(y)
        hp = os.path.join(SITE, str(PAST[y]['sig']), 'index.html')
        if os.path.exists(hp):   # el archivo siguiente ya congelado: se le agrega el enlace a esta temporada
            h = open(hp, encoding='utf-8').read()
            if f'href="/{y}/"' not in h:
                open(hp, 'w', encoding='utf-8').write(h.replace('<p class="note">Copia congelada', f'<p class="sub" style="margin-top:14px"><a href="/{y}/">← Temporada {y}</a></p><p class="note">Copia congelada', 1))
    live_nav()
    relink()
    canon()
    sitemap()


if __name__ == '__main__':
    main()
