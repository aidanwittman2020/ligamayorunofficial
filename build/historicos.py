"""Perfiles de jugadores que solo conocemos por MexFBA (2021 en adelante): ya no están en ningún roster de la ONEFA
ni en la LFA, o juegan pero su equipo no tiene roster en la hoja. Así no se pierden sus temporadas.

Se llama desde lfa.py, cuando ya se sabe qué ids de MexFBA quedaron en perfiles de la ONEFA o de la LFA."""
import html
import os
import re
import zlib

e = html.escape


def _team(J, lg, k):
    """Equipo con su página actual, aunque ese año haya jugado en la otra conferencia (p. ej. Acatlán en 14 Grandes 2021-2023)."""
    for l_ in (lg, 'NAC' if lg == '14G' else '14G'):
        try:
            t = J.team(l_, k)
            if l_ == '14G' or k in J.G.NSLUG:
                return t
        except Exception:
            pass
    return J.team('NAC', k)


def _norm(x, J):
    return ' '.join(sorted(J.toks(x)))


PUB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'historicos.json')   # url -> ids de MexFBA de cada histórico publicado
REDIR_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'redirecciones.json')
# direcciones que ya no existen -> la página más cercana (se publicaron alguna vez o pudieron enlazarse)
REDIR_FIJAS = {'/nacional/lideres/2021/': '/nacional/lideres/', '/nacional/lideres/2022/': '/nacional/lideres/', '/nacional/lideres/2023/': '/nacional/lideres/',
               '/lfa/equipos/toros-edomex/2026/': '/lfa/equipos/toros-edomex/', '/lfa/equipos/makos-cancun/2026/': '/lfa/equipos/makos-cancun/',
               '/lfa/equipos/panteras-cdmx/2026/': '/lfa/equipos/panteras-cdmx/'}


def link_pass(G, where):
    """Líderes, récords e historias se escriben antes que los perfiles históricos: aquí cada nombre sin perfil
    (<span data-mxp="id">) se vuelve enlace al perfil donde quedaron sus números (histórico o de la LFA)."""
    rx = re.compile(r'<span data-mxp="([0-9a-f]+)">([^<]*)</span>')
    n = 0
    for d, _, fs in os.walk(G.SITE):
        for f in fs:
            if not f.endswith('.html'):
                continue
            fp = os.path.join(d, f)
            h = open(fp, encoding='utf-8').read()
            if 'data-mxp=' not in h:
                continue
            h2 = rx.sub(lambda m: f'<a href="{where[m.group(1)]}">{m.group(2)}</a>' if m.group(1) in where else m.group(2), h)
            if h2 != h:
                n += 1
                open(fp, 'w', encoding='utf-8').write(h2)
    return n


def redirects(G, EX, new, live):
    """Escribe páginas de redirección (noindex + canonical + refresh). `new`: {vieja: nueva} de esta corrida; se guardan en
    build/data/redirecciones.json para que sigan aunque cambie el cálculo. Nunca se pisa una página que existe en esta corrida (`live`)."""
    import json
    R = dict(REDIR_FIJAS)
    if os.path.exists(REDIR_FILE):
        R.update(json.load(open(REDIR_FILE, encoding='utf-8')))
    R.update(new)
    R = {a: b for a, b in R.items() if a not in live and a != b}
    for a, b in list(R.items()):   # cadenas a -> b -> c: directo a c
        seen = {a}
        while b in R and b not in seen:
            seen.add(b)
            b = R[b]
        R[a] = b
    json.dump({a: b for a, b in sorted(R.items()) if a not in REDIR_FIJAS}, open(REDIR_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    for a, b in R.items():
        fp = os.path.join(G.SITE, a.strip('/'), 'index.html')
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, 'w', encoding='utf-8').write(EX.REDIRECT.format(u=G.URL + b))
    return R


def build(G, J, MX, pool, used, reserved, YEAR, absorbed=None, posible=None):
    """pool: {id MexFBA: {'pid','name','rows':{(año, liga, equipo): stats}}} de lfa._mx_lfa(); used: ids ya en un perfil;
    reserved: urls que ya existen (perfiles ONEFA y LFA). Devuelve [(url, cambió)]."""
    M = MX.load()
    # 1) jugadores: un id de MexFBA, o dos con el mismo nombre en el mismo equipo y años distintos (MexFBA a veces le da otro id)
    groups = {}
    for pid, q in pool.items():
        if pid in used or not q['rows'] or sum(1 for t in J.toks(q['name']) if len(t) > 1) < 2:   # sin nombre completo («?», una sola palabra): no se puede identificar
            continue
        key = _norm(q['name'], J)
        teams = {k[2] for k in q['rows']}
        yrs = {k[0] for k in q['rows']}
        for g in groups.get(key, []):
            if g['teams'] & teams and not (g['yrs'] & yrs):
                g['pids'].append(pid)
                g['rows'].update(q['rows'])
                g['teams'] |= teams
                g['yrs'] |= yrs
                break
        else:
            groups.setdefault(key, []).append({'name': q['name'], 'pids': [pid], 'rows': dict(q['rows']), 'teams': set(teams), 'yrs': set(yrs)})
    players = [g for L in groups.values() for g in L]
    # 2) url estable: nombre; si choca con otro perfil o con otro histórico, nombre + equipo (y si aún choca, + primer año)
    for g in players:
        last = max(g['rows'])
        g['last'] = last
        g['n'] = (M['P'].get(g['pids'][-1]) or ['', ''])[1]
    players.sort(key=lambda g: (J.slug(g['name']), min(g['yrs']), g['pids'][0]))
    taken = set(reserved)
    base_count = {}
    for g in players:
        base_count[J.slug(g['name'])] = base_count.get(J.slug(g['name']), 0) + 1
    for g in players:
        b = J.slug(g['name'])
        first = min(g['rows'])
        cands = [b] if base_count[b] == 1 else []
        cands += [f'{b}-{_team(J, first[1], first[2])["slug"]}', f'{b}-{_team(J, first[1], first[2])["slug"]}-{first[0]}', f'{b}-{g["pids"][0][-5:]}']
        for c in cands:
            u = f'/jugadores/{c}/'
            if u not in taken:
                g['url'] = u
                taken.add(u)
                break
    # 2b) históricos publicados antes que ya no existen (el jugador quedó en su perfil de la LFA o de la ONEFA, o cambió su dirección):
    #     la dirección vieja redirige al perfil donde quedaron sus números
    import json
    prev = json.load(open(PUB_FILE, encoding='utf-8')) if os.path.exists(PUB_FILE) else {}
    now = {g['url']: g['pids'] for g in players}
    where = {pid: g['url'] for g in players for pid in g['pids']}
    where.update(absorbed or {})
    where.update({pid: p['url'] for pid, p in MX.LINK.items() if p.get('url')})
    moved = {}
    for u, pids in prev.items():
        if u in now:
            continue
        dest = next((where[pid] for pid in pids if pid in where), '/jugadores/historicos/')   # sin perfil ya (p. ej. su equipo no tiene página): al índice
        if dest and dest != u:
            moved[u] = dest
    json.dump(now, open(PUB_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    out = []
    for g in players:
        g['lfa'] = next((posible[pid] for pid in g['pids'] if pid in (posible or {})), None)
        out.append((g['url'], G.write(g['url'], page(G, J, MX, g, YEAR))))
    build.moved = moved
    # 3) índice por equipo
    out.append(('/jugadores/historicos/', G.write('/jugadores/historicos/', index(G, J, players, YEAR))))
    return out, players


def _teams_line(J, g):
    seen = []   # un equipo una sola vez aunque haya jugado en las dos conferencias (p. ej. Leones Anáhuac Cancún)
    for (yr, lg, k) in sorted(g['rows']):
        if k not in [x[1] for x in seen]:
            seen.append((lg, k))
    return seen


def _best(MX, g, YEAR):
    """Línea de la imagen para compartir: la temporada actual si juega hoy; si no, su mejor temporada."""
    def score(st):
        of, df, kk = st.get('of') or {}, st.get('df') or {}, st.get('kk') or {}
        return (of.get('yds', 0) + of.get('ydsA', 0) + of.get('ydsR', 0) + 15 * (df.get('tackle', 0) + df.get('assT', 0))
                + 40 * df.get('sack', 0) + 50 * df.get('int', 0) + 3 * kk.get('pts', 0))
    rows = sorted(g['rows'].items())
    cur = [(k_, st) for k_, st in rows if k_[0] >= YEAR]
    if cur:
        sm = MX.summary(cur[-1][1])
        return f'{YEAR}: {sm}' if sm else ''
    if not rows:
        return ''
    (y, l, kk), st = max(rows, key=lambda x: score(x[1]))
    sm = MX.summary(st)
    return f'Mejor temporada: {y} · {sm}' if sm else ''


def page(G, J, MX, g, YEAR):
    yr, lg, k = g['last']
    T = _team(J, lg, k)
    ys = sorted(g['yrs'])
    rng = str(ys[0]) if len(ys) == 1 else f'{ys[0]}-{ys[-1]}'
    actual = ys[-1] >= YEAR
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Jugadores', '/jugadores/'), ('Históricos', '/jugadores/historicos/'), (g['name'], None)])
    n = g.get('n') or ''
    try:
        nn = int(n)
    except ValueError:
        nn = None
    try:
        uni = J.AV.uniform(lg, k)
    except Exception:
        uni = J.AV.uniform('NAC' if lg == '14G' else '14G', k)
    av = J.AV.svg(nn, uni, 112, seed=g['name'], pose=None, build='mid', skin=None, pos='',
                  title=f'Muñequito con el uniforme de {e(T["n"])}' + (f' y el número {nn}' if nn is not None else ''))
    av = av.replace(' loading="lazy"', ' fetchpriority="high"', 1)
    eq = _teams_line(J, g)
    head = (f'<div class="ph"><div class="av">{av}</div><div>' + (f'<div class="num">#{e(str(nn))}</div>' if nn is not None else '') +
            f'<h1{" class=lng" if max(len(x) for x in g["name"].split()) >= 10 else ""}>{e(g["name"])}</h1>'
            f'<div class="sub2"><a class="tl" href="{T["url"]}"><img src="{T["img"]}" alt="" width="24" height="24">{e(T["n"])}</a>'
            f'<span>{"Temporada " + str(YEAR) if actual else "Jugador histórico"} · {T["conf"]}</span></div></div></div>')
    tiles = [(rng, 'Temporadas', f'{len(ys)} con datos'), (len(eq), 'Equipos' if len(eq) > 1 else 'Equipo', ''), (f'<span style="font-size:var(--fs-20);line-height:1.15;display:block;color:var(--ink)">{e(T["n"])}</span>', 'Último equipo', str(yr))]
    body = nav + head + '<div class="pf">' + ''.join(f'<div><b>{v}</b>{f"<small>{s}</small>" if s else ""}<span>{l}</span></div>' for v, l, s in tiles) + '</div>'
    body += (f'<p class="note">Perfil armado solo con las estadísticas de {MX.FUENTE} de 2021 en adelante'
             + (', porque su equipo no tiene roster en nuestra hoja' if actual else ', porque ya no aparece en ningún roster de la ONEFA ni de la LFA') +
             '. MexFBA da el nombre corto (un nombre y un apellido) y no tenemos su posición ni sus datos físicos. ¿Sabes su nombre completo o dónde juega ahora? <a href="/contacto/">Avísanos</a>.</p>')
    if g.get('lfa') and g['lfa'][0]:
        lu, lt, ln = g['lfa']
        body += (f'<div class="cta2 one"><a href="{lu}"><b>¿Es el mismo {e(ln)} de {e(lt)} (LFA)?</b><span>Tiene el mismo nombre y no sabemos su universidad. Si es él, avísanos y unimos los perfiles →</span></a></div>')
    body += MX.section({'mx': sorted(((y, l, kk, st) for (y, l, kk), st in g['rows'].items()), reverse=True)}, lambda l_, k_: _team(J, l_, k_))
    trs = ''
    for (y, l, kk), st in sorted(g['rows'].items(), reverse=True):
        TT = _team(J, l, kk)
        su = f'{TT["url"]}{y}/' if y < YEAR and TT['url'].endswith('/') else TT['url']
        trs += (f'<tr><td>{y}</td><td class="team"><a href="{su}" style="display:inline-flex;gap:6px;align-items:center;color:inherit"><img src="{TT["img"]}" alt="" width="22" height="22">{e(TT["n"])}</a></td>'
                f'<td>{"ONEFA" if l == "14G" else "ONEFA Nac."}</td><td>{e(MX.summary(st) or "—")}</td></tr>')
    body += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Trayectoria</h2><div class="tbl-box"><table class="qs tray"><thead><tr><th>Año</th><th class="team">Equipo</th><th>Liga</th><th>Estadísticas</th></tr></thead>'
             f'<tbody>{trs}</tbody></table></div>')
    body += f'<p class="sub" style="margin-top:14px"><a href="{T["url"]}">{e(T["n"])} →</a> · <a href="/jugadores/historicos/">Todos los jugadores históricos →</a></p>'
    names = ', '.join(_team(J, l, kk)['n'] for l, kk in eq)
    title = f"{g['name']} · {names} ({rng}) | Liga Mayor Unofficial"
    desc = f"{g['name']}: {'jugó' if not actual else 'juega'} en {names} en la Liga Mayor ONEFA ({rng}). Estadísticas por temporada de MexFBA."
    person = {'@context': 'https://schema.org', '@type': 'Person', 'name': g['name'], 'url': G.URL + g['url'], 'memberOf': [{'@type': 'SportsTeam', 'name': _team(J, l, kk)['n']} for l, kk in eq]}
    import ogcards as O   # plantilla JUGADOR (versión simple: nombre, equipo(s), años y su mejor temporada)
    _av = re.search(r'src="(/img/av/[0-9a-f]+\.png)"', av)
    og = O.player(g['url'] + 'og.png', lg, g['name'], _av.group(1) if _av else None, uni.get('j'), nn, T['img'], names, '',
                  _best(MX, g, YEAR), [(rng, 'Temporadas' if len(ys) > 1 else 'Temporada'), (len(eq), 'Equipos' if len(eq) > 1 else 'Equipo')])
    h = G.page(title, desc, g['url'], J.CSS + body, [ld_b, person], og_type='profile', og_img=og)
    return J.liga_meta(h, 'nac' if lg == 'NAC' else None)


def index(G, J, players, YEAR):
    by, lgk = {}, {}
    for g in players:
        for (yr, lg, k) in sorted(g['rows']):
            by.setdefault(k, {})[g['url']] = g
            lgk[k] = lg   # la conferencia más reciente del equipo
    nav, ld_b = G.crumbs([('Inicio', '/'), ('Jugadores', '/jugadores/'), ('Históricos', None)])
    b = nav + (f'<h1 class="gm-h1">Jugadores históricos</h1><p class="gm-meta">{len(players)} jugadores que tienen estadísticas en MexFBA (ftblscore.com) de 2021 en adelante '
               'pero ya no están en ningún roster de la ONEFA ni de la LFA, o su equipo no tiene roster en nuestra hoja. Ordenados por equipo.</p>')
    order = sorted(by, key=lambda k: (_team(J, lgk[k], k)['conf'] != '14 Grandes', J.slug(_team(J, lgk[k], k)['n'])))
    b += '<p class="sub">' + ' · '.join(f'<a href="#h-{k.lower()}">{e(_team(J, lgk[k], k)["n"])}</a>' for k in order) + '</p>'
    for k in order:
        lg = lgk[k]
        T = _team(J, lg, k)
        L = sorted(by[k].values(), key=lambda g: J.slug(g['name']))
        items = ''
        for g in L:
            ys = sorted(y for (y, l, kk) in g['rows'] if kk == k)
            items += f'<li><a href="{g["url"]}">{e(g["name"])}</a> <span style="color:var(--muted)">{ys[0] if len(ys) == 1 else f"{ys[0]}-{ys[-1]}"}</span></li>'
        b += (f'<h2 id="h-{k.lower()}" style="font-size:var(--fs-20);margin-top:20px;scroll-margin-top:70px"><a class="org" href="{T["url"]}" style="font-size:inherit"><img src="{T["img"]}" alt="" width="28" height="28">{e(T["n"])}</a> <span class="ox" style="font-size:var(--fs-16)">{len(L)}</span></h2>'
              f'<div class="card"><ul style="margin:0;padding-left:18px;line-height:1.7;columns:3 200px">{items}</ul></div>')
    b += '<p class="note">Datos: MexFBA (ftblscore.com). Pueden no coincidir con las cifras oficiales de la ONEFA. Sitio no oficial; no está afiliado a la ONEFA.</p>'
    return G.page('Jugadores históricos de la Liga Mayor ONEFA (2021 en adelante) | Liga Mayor Unofficial',
                  f'{len(players)} jugadores de la Liga Mayor ONEFA con estadísticas desde 2021 que ya no están en un roster: sus temporadas y equipos.',
                  '/jugadores/historicos/', J.CSS + b, [ld_b])
