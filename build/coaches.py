#!/usr/bin/env python3
"""Perfiles de coaches (/coaches/): head coaches y coordinadores de los 14 Grandes y head coaches de la Conferencia Nacional.

Datos: build/data/coaches.json (bios con fuentes de los head coaches de los 14 Grandes; coordinadores en _coord, por nombre), el staff de cada equipo
(INFO de la portada) y el STAFF de /nacional/. Cada coach tiene su muñequito (build/coach_av.py) con los colores del equipo.
También pone el link al perfil en el cuerpo técnico de cada página de equipo.

Uso: python3 build/coaches.py   (después de jugadores.py y antes de layout.py)
"""
import os, re, json, html, datetime

import generate as G
import jugadores as J
import avatar as AV
import coach_av as CA

e = html.escape
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
BIO = json.load(open(os.path.join(DATA, 'coaches.json'), encoding='utf-8'))
INFO = json.loads(re.search(r'(?:const|let) INFO=(\{.*?\});', G.MAIN, re.S).group(1))
NAC_HTML = open(os.path.join(G.SITE, 'nacional', 'index.html'), encoding='utf-8').read()
m = re.search(r'const STAFF=\{(.*?)\};', NAC_HTML, re.S)
NSTAFF = {k: (a, b) for k, a, b in re.findall(r"(\w{3}):\['([^']*)','([^']*)'\]", m.group(1))} if m else {}
SALIDAS = [x for x in json.load(open(os.path.join(DATA, 'movimientos_onefa.json'), encoding='utf-8')).get('movs', [])
           if G.norm(x.get('tipo', '')) == 'salida' and G.norm(x.get('cargo', '')).startswith('head coach')]

CSS = '''<style>
.cgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:8px}
.cc{display:grid;grid-template-columns:56px 1fr;gap:10px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:8px 10px;color:var(--ink);text-decoration:none}
.cc:hover{border-color:var(--accent)}.cc img.pxp{width:56px;height:56px}.cc b{display:block;font-size:var(--fs-16)}.cc span{display:block;font-size:var(--fs-12);color:var(--muted)}
.cstaff{display:grid;gap:6px;margin-top:8px}
.bio p{margin:0 0 10px;line-height:1.55}
.src{font-size:var(--fs-12);color:var(--muted)}
.cnote{font-size:var(--fs-12);color:var(--muted);margin-top:10px}
.ct{width:100%;border-collapse:collapse;background:var(--surface);border:1px solid var(--line);font-size:var(--fs-14)}
.ct th,.ct td{padding:8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}.ct th{font-size:var(--fs-12);color:var(--muted);text-transform:uppercase;letter-spacing:.05em}
.ct td{white-space:normal!important}.ct .cr{display:block;color:var(--muted);font-size:var(--fs-14);margin-top:2px}.ct td:first-child{width:1%;white-space:nowrap!important;padding-right:18px;font-variant-numeric:tabular-nums}
.pal{margin:6px 0 0;padding-left:20px;line-height:1.55}.pal li{margin:3px 0}
</style>'''


_RF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'records.json')
REC = json.load(open(_RF, encoding='utf-8')) if os.path.exists(_RF) else {}   # lo escribe generate.py


def role_short(r):
    r = r.lower()
    if r.startswith('head coach'):
        return 'Head coach'
    if 'ofensivo' in r:
        return 'Coordinador ofensivo'
    if 'defensivo' in r:
        return 'Coordinador defensivo'
    return r.capitalize()


def collect():
    """Lista de coaches: dicts con liga, team, name, role, slug, bio."""
    C = []
    for k, v in INFO.items():
        if k not in G.TEAMS:
            continue
        for name, role in v[3]:
            if not name.strip():
                continue
            C.append({'liga': '14G', 'team': k, 'name': name, 'role': role, 'hc': role.lower().startswith('head coach'), 'bio': BIO.get(k) if role.lower().startswith('head coach') else BIO.get('_coord', {}).get(name)})
    # head coaches anteriores con perfil (p. ej. el interino de 2026): su página se queda, como ex head coach
    for k, L in BIO.get('_prev', {}).items():
        if k.startswith('_') or k not in G.TEAMS:
            continue
        for name, yrs, role, bio in L:
            if bio and not any(c['name'] == name for c in C):
                C.append({'liga': '14G', 'team': k, 'name': name, 'role': role, 'yrs': yrs, 'hc': False, 'prev': True, 'bio': bio})
    # ex head coaches de la Liga Mayor que hoy dirigen fuera de la ONEFA (p. ej. en la LFA): perfil propio, sin tocar el staff del equipo
    for x in BIO.get('_ext', []):
        if x['team'] in G.TEAMS and not any(c['name'] == x['name'] for c in C):
            C.append({'liga': '14G', 'team': x['team'], 'name': x['name'], 'role': x['role'], 'yrs': x['yrs'], 'hc': False, 'prev': True, 'ahora': x.get('ahora'), 'bio': x['bio']})
    for k in G.NSLUG:
        if k in NSTAFF and NSTAFF[k][0]:
            b_ = BIO.get('_nac', {}).get(k)
            tk_ = lambda x: set(re.findall(r'[a-z]{3,}', G.norm(x or '')))
            nb_ = [x for x in ((b_ or {}).get('corto'), (b_ or {}).get('nombre')) if x]
            if nb_ and not any(len(tk_(NSTAFF[k][0]) & tk_(x)) >= 2 for x in nb_):
                b_ = None   # la bio guardada es de otro coach (el anterior): no se le pega al nuevo
            C.append({'liga': 'NAC', 'team': k, 'name': NSTAFF[k][0], 'role': 'Head coach', 'hc': True, 'bio': b_})
    # salidas de head coach anunciadas (build/data/movimientos_onefa.json): el perfil pasa a «ex head coach» solo, sin editar a mano cada página
    for m_ in SALIDAS:
        hit = False
        for c in C:
            if c['team'] == m_.get('de') and c.get('hc') and (J.slug(c['name']) in m_.get('url', '') or G.norm(c['name']) in G.norm(m_.get('nombre', ''))):
                B_ = c.get('bio') or {}
                c.update({'hc': False, 'prev': True, 'role': 'Head coach', 'salida': m_,
                          'yrs': f'{B_["desde"]}–{m_["fecha"][:4]}' if B_.get('desde') else f'hasta {m_["fecha"][:4]}'})
                hit = True
        if not hit and (m_.get('url') or '').startswith('/coaches/'):
            # ya hay otro head coach en la pestaña Staff: la ficha del que salió se queda, como ex head coach
            lg = 'NAC' if (m_.get('liga_de') or '').upper() == 'NAC' else '14G'
            B_ = (BIO.get('_nac', {}) if lg == 'NAC' else {}).get(m_.get('de')) or {}
            nm = B_.get('corto') or m_.get('nombre', '')
            if J.slug(nm) in m_['url'] and not any(J.slug(c['name']) == J.slug(nm) for c in C):
                C.append({'liga': lg, 'team': m_.get('de'), 'name': nm, 'role': 'Head coach', 'hc': False, 'prev': True, 'salida': m_, 'bio': B_,
                          'yrs': f'{B_["desde"]}–{m_["fecha"][:4]}' if B_.get('desde') else f'hasta {m_["fecha"][:4]}'})
    seen = {}
    for c in C:
        s = J.slug(c['name'])
        if s in seen:
            s = f"{s}-{J.slug(J.team(c['liga'], c['team'])['n'])}"
        seen[s] = c
        c['slug'] = s
        c['url'] = f'/coaches/{s}/'
        c['T'] = J.team(c['liga'], c['team'])
    return C


def avatar(c, size=112):
    u = AV.uniform(c['liga'], c['team'])
    h = sum(map(ord, c['name']))
    skin = AV.SKIN[h % len(AV.SKIN)]
    return CA.img(u, skin, size, f'Muñequito de coach con los colores de {c["T"]["n"]}', hair=CA.HAIR[(h // 5) % len(CA.HAIR)], pose=(h // 7) % len(CA.POSES))


def card(c):
    return f'<a class="cc" href="{c["url"]}">{avatar(c, 56)}<div><b>{e(c["name"])}</b><span>{e(role_short(c["role"]))} · {e(c["T"]["n"])}</span></div></a>'


def coach_page(c, C):
    T = c['T']
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Coaches', '/coaches/'), (c['name'], None)])
    B = c.get('bio') or {}
    full = B.get('corto') or B.get('nombre') or c['name']   # nombre visible: el corto (el de Movimientos y la página del equipo); el completo va de subtítulo
    largo = B.get('nombre') if B.get('corto') and B.get('nombre') and B['nombre'] != full else ''
    head = (f'<div class="ph"><div class="av">{avatar(c)}</div><div>'
            f'<h1{" class=lng" if max(len(x) for x in full.split()) >= 9 else ""}>{e(full)}</h1>'
            + (f'<p class="sub" style="margin:2px 0 4px">{e(largo)}</p>' if largo else '') + '<div class="sub2">'
            + (f'<a class="tl" href="{T["url"]}"><img src="{T["img"]}" alt="" width="24" height="24">{e(T["n"])}</a>' if T and T.get('url') and T.get('n') else '')
            + f'<span>{e(c["role"] + (" · " + c["yrs"] if c.get("yrs") else ""))}{"" if c.get("ahora") else " · " + T["conf"]}</span></div></div></div>')
    if c.get('prev'):
        tiles = [(e('Ex head coach'), e(c['role'])), (e(c['yrs']), 'Periodo'), (e(c['ahora'][0]), e(c['ahora'][1])) if c.get('ahora') else (e(T['conf']), 'Conferencia')]
    else:
        tiles = [(e(role_short(c['role'])), f'Cargo {B.get("cargo_anio") or 2026}')] 
        tiles += ([(e(B['desde']), 'En el puesto desde')] if B.get('desde') else []) + [(e(T['conf']), 'Conferencia')]
    body = nav + head + '<div class="pf">' + ''.join(f'<div><b style="font-size:var(--fs-16)">{v}</b><span>{l}</span></div>' for v, l in tiles) + '</div>'
    if B.get('nac') or B.get('origen'):
        t_ = ("Nació " + B["nac"]) if B.get("nac") else "Originario de " + B["origen"]
        body += f'<p class="gm-meta" style="margin-top:10px">{e(t_ if t_.endswith(".") else t_ + ".")}</p>'
    if B.get('bio'):
        body += '<div class="bio" style="margin-top:14px">' + ''.join(f'<p>{e(x)}</p>' for x in B['bio']) + '</div>'
    if B.get('carrera'):
        rows = ''.join(f'<tr><td style="white-space:nowrap">{e("—" if a.strip() in ("?", "") else a.replace("?", "—"))}</td><td class="tm"><b>{e(t)}</b><span class="cr">{e(r)}</span></td></tr>' for a, t, r in B['carrera'])
        body += ('<h2 style="font-size:var(--fs-28);margin-top:20px">Como coach</h2><div class="tbl-box"><table class="ct"><thead><tr><th>Años</th><th class="tm">Equipo y cargo</th></tr></thead>'
                 f'<tbody>{rows}</tbody></table></div><p class="src">«—» = año sin confirmar en las fuentes.</p>')
    if B.get('palmares'):
        body += '<h2 style="font-size:var(--fs-28);margin-top:20px">Palmarés</h2><ul class="pal">' + ''.join(f'<li>{e(x)}</li>' for x in B['palmares']) + '</ul>'
    if B.get('jugador'):
        body += '<h2 style="font-size:var(--fs-20);margin-top:20px">Como jugador</h2><ul class="pal">' + ''.join(f'<li>{e(x)}</li>' for x in B['jugador']) + '</ul>'
    if B.get('src'):
        body += '<p class="src">Fuentes: ' + ', '.join((f'<a href="{e(u)}" rel="noopener">{e(t)}</a>' if u else e(t)) for t, u in B.get('src', [])) + '.</p>'
    if B.get('bio'):
        pass
    elif c['hc'] and c['liga'] == 'NAC':
        body += f'<p class="gm-meta" style="margin-top:14px">Head coach de {e(T["n"])} en la Conferencia Nacional {G.YEAR}. Su trayectoria se agrega aquí en cuanto la tengamos.</p>'
    else:
        hc = next((x for x in C if x['team'] == c['team'] and x['liga'] == c['liga'] and x['hc']), None)
        body += (f'<p class="gm-meta" style="margin-top:14px">{e(c["role"])} de {e(T["n"])} en la temporada 2026'
                 + (f', en el staff del head coach <a href="{hc["url"]}">{e(hc["name"])}</a>' if hc and hc is not c else '') + '. Su trayectoria se agrega aquí en cuanto la tengamos.</p>')
    staff = [x for x in C if x['team'] == c['team'] and x['liga'] == c['liga'] and x is not c and not x.get('prev')]
    if staff:
        body += f'<h2 style="font-size:var(--fs-20);margin-top:20px">Cuerpo técnico de {e(T["n"])}</h2><div class="cstaff cgrid">' + ''.join(card(x) for x in staff) + '</div>'
    body += f'<div class="cta2 one" style="margin-top:14px"><a href="{T["url"]}"><b>Página de {e(T["n"])}</b><span>Calendario, roster, estadísticas e historia</span></a></div>'
    body += '<p class="cnote">El muñequito es un diseño provisional del sitio, no una foto. ¿Ves un dato equivocado? <a href="/contacto/">Avísanos</a>.</p>'
    desc = f'{full}, {c["role"].lower()} de {T["n"]} ({T["conf"]}): trayectoria, cuerpo técnico y equipo en la Liga Mayor ONEFA 2026.'
    if c.get('ahora'):
        desc = f'{full}: ex head coach de {T["n"]} ({c["yrs"]}) y {c["ahora"][1].lower()} de {c["ahora"][0]}. Trayectoria y campeonatos.'
    ld = {'@context': 'https://schema.org', '@type': 'Person', 'name': full, **({'alternateName': largo} if largo else {}), 'jobTitle': c['role'], 'worksFor': {'@type': 'SportsTeam', 'name': T['n']}}
    # imagen para compartir: plantilla JUGADOR simple (nombre, equipo, cargo y récord del equipo si es head coach)
    import ogcards as O
    _av = re.search(r'src="([^"]+\.png)"', avatar(c))
    _rec = REC.get(f'{c["liga"]}:{c["team"]}') if c['hc'] else None
    og = O.player(c['url'] + 'og.png', c['liga'], full, _av.group(1) if _av else None, AV.uniform(c['liga'], c['team']).get('j'), None, T['img'], T['n'], c['role'],
                  (B.get('palmares') or [''])[0], [(_rec, f'Récord {G.YEAR}'), (B.get('desde'), 'En el puesto desde')])
    if c.get('prev'):
        desc = f'{full}, ex head coach de {T["n"]} ({c["role"].lower()}, {c["yrs"]}): trayectoria en la Liga Mayor ONEFA.'
    return J.liga_meta(G.page(f'{full}, {"ex head coach" if c.get("prev") else role_short(c["role"]).lower()} de {T["n"]} | Liga Mayor Unofficial', desc, c['url'], J.CSS + CSS + body, [ld_b, ld], og_img=og),
                       'nac' if c['liga'] == 'NAC' else None)


def index_page(C):
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Coaches', None)])
    body = nav + '<h1 class="gm-h1">Coaches de la Liga Mayor rumbo a 2027</h1>'
    body += '<p class="gm-meta">Head coaches y coordinadores de los 14 Grandes, y head coaches de la Conferencia Nacional. Toca a cualquiera para ver su perfil.</p>'
    body += '<h2 style="font-size:var(--fs-28);margin-top:18px">14 Grandes · head coaches</h2><div class="cgrid">' + ''.join(card(c) for c in C if c['liga'] == '14G' and c['hc']) + '</div>'
    body += '<h2 style="font-size:var(--fs-28);margin-top:22px">14 Grandes · coordinadores</h2><div class="cgrid">' + ''.join(card(c) for c in C if c['liga'] == '14G' and not c['hc'] and not c.get('prev')) + '</div>'
    body += '<h2 style="font-size:var(--fs-28);margin-top:22px">Conferencia Nacional · head coaches</h2><div class="cgrid">' + ''.join(card(c) for c in C if c['liga'] == 'NAC') + '</div>'
    body += '<p class="cnote">Los muñequitos son un diseño provisional del sitio. Cuerpos técnicos de la temporada 2026 con los cambios ya anunciados para 2027 (por ejemplo, nuevos head coaches); lo que no se ha anunciado sigue como en 2026.</p>'
    return G.page('Coaches de la Liga Mayor rumbo a 2027: head coaches y coordinadores | Liga Mayor Unofficial',
                  'Head coaches y coordinadores ofensivos y defensivos de los 14 Grandes y la Conferencia Nacional de la Liga Mayor ONEFA: los de 2026 y los cambios anunciados para 2027, con su trayectoria.',
                  '/coaches/', J.CSS + CSS + body, [ld_b])


def link_game_pages(C):
    """Ficha «El partido» (14 Grandes, Nacional y LFA): el head coach de cada equipo liga a su perfil."""
    by = {}
    for c in C:
        by.setdefault(c['name'], c['url'])
    n = 0
    for base in ('juegos', os.path.join('nacional', 'juegos'), os.path.join('lfa', 'juegos')):
        for d, _, fs in os.walk(os.path.join(G.SITE, base)):
            if 'index.html' not in fs:
                continue
            fp = os.path.join(d, 'index.html')
            h = open(fp, encoding='utf-8').read()
            new = re.sub(r'<dt>(Head coach (?:visita|local))</dt><dd>([^<]+)</dd>',
                         lambda m: f'<dt>{m.group(1)}</dt><dd><a href="{by[html.unescape(m.group(2))]}" style="color:inherit">{m.group(2)}</a></dd>' if html.unescape(m.group(2)) in by else m.group(0), h)
            if new != h:
                open(fp, 'w', encoding='utf-8').write(new)
                n += 1
    return n


def sync_staff_blocks(C):
    """Equipos con cambios de staff (coaches.json _prev / _vacante): el «Cuerpo técnico» de su página se rehace desde INFO,
    con la vacante marcada y la lista de head coaches anteriores. Los demás equipos se quedan como están."""
    by = {c['name']: c['url'] for c in C}
    lk = lambda n: f'<a href="{by[n]}" style="color:inherit">{e(n)}</a>' if n in by else e(n)
    keys = {k for k in list(BIO.get('_prev', {})) + list(BIO.get('_vacante', {})) if not k.startswith('_')}
    n = 0
    for k in keys:
        if k not in G.TEAMS or k not in INFO:
            continue
        T = J.team('14G', k)
        fp = os.path.join(G.SITE, T['url'].strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        li = ''.join(f'<div class="li"><b>{lk(nm)}</b><span class="res" style="color:var(--muted);font-weight:500">{e(r)}</span></div>' for nm, r in INFO[k][3] if nm.strip())
        for role, who, why in BIO.get('_vacante', {}).get(k, []):
            li += (f'<div class="li vac"><b>Vacante</b><span class="res" style="color:var(--muted);font-weight:500">{e(role)} · '
                   f'{lk(who)} {e(why)}</span></div>')
        blk = f'<div class="list">{li}</div>'
        prev = BIO.get('_prev', {}).get(k)
        if prev:
            src = BIO['_prev'].get('_src', {}).get(k, [])
            blk += ('<h3 id="hc-anteriores" style="font-size:var(--fs-20);margin-top:16px">Head coaches anteriores</h3><div class="list">'
                    + ''.join(f'<div class="li"><b>{lk(nm)}</b><span class="res" style="color:var(--muted);font-weight:500">{e(role)} · {e(yrs)}</span></div>' for nm, yrs, role, _ in prev)
                    + '</div>' + ('<p class="src" style="font-size:var(--fs-12);color:var(--muted);margin-top:6px">Fuentes: ' + ', '.join(f'<a href="{e(u)}" rel="noopener">{e(t)}</a>' for t, u in src) + '.</p>' if src else ''))
        h = open(fp, encoding='utf-8').read()
        new = re.sub(r'(<h2 id="staff"[^>]*>Cuerpo técnico</h2>\s*)<div class="list">.*?</div></div>(?:<h3 id="hc-anteriores".*?</div></div>(?:<p class="src"[^>]*>.*?</p>)?)?',
                     lambda m: m.group(1) + blk, h, count=1, flags=re.S)
        if new != h:
            open(fp, 'w', encoding='utf-8').write(new)
            n += 1
    return n


def link_team_pages(C):
    """Pone el link al perfil en el cuerpo técnico de las páginas de equipo."""
    n = 0
    for c in C:
        T = c['T']
        fp = os.path.join(G.SITE, T['url'].strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        h = open(fp, encoding='utf-8').read()
        a = f'<a href="{c["url"]}" style="color:inherit">{e(c["name"])}</a>'
        new = h.replace(f'<b>{e(c["name"])}</b><span class="res"', f'<b>{a}</b><span class="res"')
        if c.get('salida'):   # head coach que ya salió: se marca en la ficha y en el cuerpo técnico
            y_, m_, d_ = c['salida']['fecha'][:10].split('-')
            cuando = f'{int(d_)} {["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"][int(m_) - 1]} {y_}'
            new = new.replace(f'<b>{a}</b><span class="res" style="color:var(--muted);font-weight:500">Head coach</span>',
                              f'<b>{a}</b><span class="res" style="color:var(--muted);font-weight:500">Head coach 2026 · salió el {cuando}</span>')
            nota = f' <small style="color:var(--muted)">(salió el {cuando})</small>'
            if nota not in new:
                new = new.replace(f'<dt>Head coach</dt><dd>{a}</dd>', f'<dt>Head coach</dt><dd>{a}{nota}</dd>')
            a += nota
        new = new.replace(f'<dt>Head coach</dt><dd>{e(c["name"])}</dd>', f'<dt>Head coach</dt><dd>{a}</dd>')
        if new != h:
            open(fp, 'w', encoding='utf-8').write(new)
            n += 1
    return n


def sitemap(urls):
    sp = os.path.join(G.SITE, 'sitemap.xml')
    sm = open(sp, encoding='utf-8').read()
    sm = re.sub(r'<url><loc>' + re.escape(G.URL) + r'/coaches/[^<]*</loc>.*?</url>\n?', '', sm, flags=re.S)
    today = datetime.date.today().isoformat()
    sm = sm.replace('</urlset>', ''.join(f'<url><loc>{G.URL}{u}</loc><lastmod>{today}</lastmod></url>\n' for u in urls) + '</urlset>')
    open(sp, 'w', encoding='utf-8').write(sm)


def main():
    C = collect()
    out = [G.write('/coaches/', index_page(C))]
    for c in C:
        out.append(G.write(c['url'], coach_page(c, C)))
    keep = {c['slug'] for c in C}
    d = os.path.join(G.SITE, 'coaches')
    for s in os.listdir(d):
        if os.path.isdir(os.path.join(d, s)) and s not in keep:
            for f in os.listdir(os.path.join(d, s)):
                os.remove(os.path.join(d, s, f))
            os.rmdir(os.path.join(d, s))
    sitemap(['/coaches/'] + [c['url'] for c in C])
    print(f'coaches: {len(C)} perfiles ({sum(1 for c in C if c.get("bio"))} con trayectoria), {sum(1 for x in out if x)} páginas cambiaron, {sync_staff_blocks(C)} cuerpos técnicos rehechos, {link_team_pages(C)} páginas de equipo con link, {link_game_pages(C)} partidos con link al head coach')


if __name__ == '__main__':
    main()
