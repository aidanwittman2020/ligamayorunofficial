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


def build(G, J, MX, pool, used, reserved, YEAR):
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
    out = []
    for g in players:
        out.append((g['url'], G.write(g['url'], page(G, J, MX, g, YEAR))))
    # 3) índice por equipo
    out.append(('/jugadores/historicos/', G.write('/jugadores/historicos/', index(G, J, players, YEAR))))
    return out, players


def _teams_line(J, g):
    seen = []
    for (yr, lg, k) in sorted(g['rows']):
        if (lg, k) not in seen:
            seen.append((lg, k))
    return seen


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
    tiles = [(rng, 'Temporadas', f'{len(ys)} con datos'), (len(eq), 'Equipos' if len(eq) > 1 else 'Equipo', ''), (f'<span style="font-size:20px;line-height:1.15;display:block">{e(T["n"])}</span>', 'Último equipo', str(yr))]
    body = nav + head + '<div class="pf">' + ''.join(f'<div><b>{v}</b>{f"<small>{s}</small>" if s else ""}<span>{l}</span></div>' for v, l, s in tiles) + '</div>'
    body += (f'<p class="note">Perfil armado solo con las estadísticas de {MX.FUENTE} de 2021 en adelante'
             + (', porque su equipo no tiene roster en nuestra hoja' if actual else ', porque ya no aparece en ningún roster de la ONEFA ni de la LFA') +
             '. MexFBA da el nombre corto (un nombre y un apellido) y no tenemos su posición ni sus datos físicos. ¿Sabes su nombre completo o dónde juega ahora? <a href="/contacto/">Avísanos</a>.</p>')
    body += MX.section({'mx': sorted(((y, l, kk, st) for (y, l, kk), st in g['rows'].items()), reverse=True)}, lambda l_, k_: _team(J, l_, k_))
    trs = ''
    for (y, l, kk), st in sorted(g['rows'].items(), reverse=True):
        TT = _team(J, l, kk)
        su = f'{TT["url"]}{y}/' if y < YEAR and TT['url'].endswith('/') else TT['url']
        trs += (f'<tr><td>{y}</td><td class="team"><a href="{su}" style="display:inline-flex;gap:6px;align-items:center;color:inherit"><img src="{TT["img"]}" alt="" width="22" height="22">{e(TT["n"])}</a></td>'
                f'<td>{"ONEFA" if l == "14G" else "ONEFA Nac."}</td><td>{e(MX.summary(st) or "—")}</td></tr>')
    body += (f'<h2 style="font-size:26px;margin-top:22px">Trayectoria</h2><div class="tbl-box"><table class="qs"><thead><tr><th>Año</th><th>Equipo</th><th>Liga</th><th>Estadísticas</th></tr></thead>'
             f'<tbody>{trs}</tbody></table></div>')
    body += f'<p class="sub" style="margin-top:14px"><a href="{T["url"]}">{e(T["n"])} →</a> · <a href="/jugadores/historicos/">Todos los jugadores históricos →</a></p>'
    names = ', '.join(_team(J, l, kk)['n'] for l, kk in eq)
    title = f"{g['name']} · {names} ({rng}) | Liga Mayor Unofficial"
    desc = f"{g['name']}: {'jugó' if not actual else 'juega'} en {names} en la Liga Mayor ONEFA ({rng}). Estadísticas por temporada de MexFBA."
    person = {'@context': 'https://schema.org', '@type': 'Person', 'name': g['name'], 'url': G.URL + g['url'], 'memberOf': [{'@type': 'SportsTeam', 'name': _team(J, l, kk)['n']} for l, kk in eq]}
    h = G.page(title, desc, g['url'], J.CSS + body, [ld_b, person], og_type='profile')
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
        b += (f'<h2 id="h-{k.lower()}" style="font-size:22px;margin-top:20px;scroll-margin-top:70px"><a class="org" href="{T["url"]}" style="font-size:inherit"><img src="{T["img"]}" alt="" width="28" height="28">{e(T["n"])}</a> <span class="ox" style="font-size:15px">{len(L)}</span></h2>'
              f'<div class="card"><ul style="margin:0;padding-left:18px;line-height:1.7;columns:3 200px">{items}</ul></div>')
    b += '<p class="note">Datos: MexFBA (ftblscore.com). Pueden no coincidir con las cifras oficiales de la ONEFA. Sitio no oficial; no está afiliado a la ONEFA.</p>'
    return G.page('Jugadores históricos de la Liga Mayor ONEFA (2021 en adelante) | Liga Mayor Unofficial',
                  f'{len(players)} jugadores de la Liga Mayor ONEFA con estadísticas desde 2021 que ya no están en un roster: sus temporadas y equipos.',
                  '/jugadores/historicos/', J.CSS + b, [ld_b])
