"""Página por temporada de cada equipo y página de historia completa (ONEFA: 14 Grandes y Nacional; LFA).

ONEFA (se llama desde jugadores.py, después de MX.attach, para que los nombres liguen a los perfiles):
  /equipos/<equipo>/<año>/            y /nacional/equipos/<equipo>/<año>/   (temporadas anteriores, datos de MexFBA)
  /equipos/<equipo>/historia/         y /nacional/equipos/<equipo>/historia/
LFA (se llama al final de lfa.py, con las fichas de equipo ya escritas):
  /lfa/equipos/<equipo>/<año>/   (la temporada anterior completa) y /lfa/equipos/<equipo>/historia/
Todo se arma con los componentes que ya existen (tablas .qs, tarjetas con barra .lead, .facts4, .more): no hay diseño nuevo.
"""
import collections, html, json, os, re

import mexfba as MX

e = html.escape
# nombres de MexFBA que no están en MX.TM (equipos de la Nacional en temporadas viejas)
TM2 = dict(MX.TM, **{'Correcaminos UAT': 'UAT', 'Correcaminos UATN': 'UAT', 'Cimarrones UABC': 'UBC', 'Indios UACJ': 'UCJ', 'Red Wolves ASQ': 'ASU',
                     'Zorros Cetys ': 'CET', 'Toros UACh': 'TSA'})
TMARK = ('<!--TMP-->', '<!--/TMP-->')



# escudos de equipos que ya no están (diseños propios; los demás esperan en build/assets/escudos_reserva/)
OTROS_IMG = {'Borregos Querétaro': '/img/otros/BQRO.png', 'Lobos BUAP': '/img/otros/LBUAP.png', 'Leones Negros UdeG': '/img/int/UDG.png',
             'Borregos Toluca': '/img/TOL.png', 'Centinela CGP': '/img/H_CEN.png'}
LFA_EPOCA = {'Fundidores': '/img/otros/FUN.png', 'Eagles': '/img/otros/EAG.png'}

def _css(SITE):
    M = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
    return '<style>' + ''.join(l.strip() for l in M.split('\n') if re.match(r'\s*(\.badge\{|\.loc\{|\.credit-top|\.lead|\.tag2|\.ranks|\.rk|\.rn|\.who|\.sbar|\.vals|@media \(max-width:420px\)\{\.rk)', l)) + '.rk{cursor:default}.rk .who a{color:inherit}</style>'


def _section(h, start, stops):
    """Corta de la página ya escrita la sección que empieza en `start` hasta el primer `stop`.
    `start` puede ser texto literal o ('re', patrón) para encabezados que todavía no tienen id."""
    if isinstance(start, tuple):
        m = re.search(start[1], h)
        if not m:
            return ''
        a, start = m.start(), m.group(0)
    else:
        a = h.find(start)
    if a < 0:
        return ''
    b = min([x for x in (h.find(s, a + len(start)) for s in stops) if x > 0] or [len(h)])
    return h[a:b]


def _strip_marks(h):
    return re.sub(re.escape(TMARK[0]) + '.*?' + re.escape(TMARK[1]), '', h, flags=re.S)


def _patch(fp, block, marks):
    """Mete el bloque de temporadas en la ficha del equipo, antes del primer marcador que exista."""
    if not os.path.exists(fp):
        return False
    h = _strip_marks(open(fp, encoding='utf-8').read())
    for m in marks:
        if m in h:
            h = h.replace(m, block + m, 1)
            open(fp, 'w', encoding='utf-8').write(h)
            return True
    return False


def _chips(base, years, cur_year, here=None, hist=True, nodata=()):
    """Selector de temporadas (mismo estilo de enlaces que «Líderes de otras temporadas»). Los años del historial sin datos salen sin enlace."""
    lk = [f'<a href="{base}">{cur_year}</a>' if here != cur_year else f'<b>{cur_year}</b>']
    allys = sorted(set(years) | set(nodata), reverse=True)
    lk += [(f'<b>{y}</b>' if y == here else (f'<a href="{base}{y}/">{y}</a>' if y in years else f'<span style="color:var(--muted)">{y} (sin datos)</span>')) for y in allys]
    out = '<p class="sub" style="margin-top:8px">Temporadas: ' + ' · '.join(lk)
    if hist:
        out += f' · <a href="{base}historia/">Historia completa →</a>'
    return out + '</p>'


# ================================================================ ONEFA
def onefa(G, SITE, YEAR, JCSS):
    M = MX.load()
    if not M:
        return []
    import historia as HI
    HI.finals_og()   # imagen para compartir de cada final histórica
    css = _css(SITE)
    cols = {'of': M['O'], 'df': M['D'], 'kk': M['K']}

    def T(code):
        if code in G.SLUG:
            return {'n': G.TEAMS[code]['n'], 'base': f'/equipos/{G.SLUG[code]}/', 'img': f'/img/{code}.png', 'liga': '14G'}
        if code in G.NSLUG:
            return {'n': G.NFULL[code], 'base': f'/nacional/equipos/{G.NSLUG[code]}/', 'img': f'/img/N_{code}.png', 'liga': 'NAC'}
        return None

    # partidos y estadísticas por (equipo, año)
    S = collections.defaultdict(lambda: {'g': [], 'c': None, 'conf': ''})
    for c in sorted(M['comps'].values(), key=lambda c: c['info']['fechaI']):
        yr = int(c['info']['fechaI'][:4])
        if yr >= YEAR:
            continue
        conf = '14 Grandes' if '14 Grandes' in c['name'] else ('Conferencia Nacional' if 'Nacional' in c['name'] else 'Liga Mayor ONEFA')   # «ONEFA 2018»: toda la liga, antes de la división
        for g in c['games']:
            d, wk, _, hn, hs, an, as_, ven = (g + [''] * 8)[:8]
            hc, ac = TM2.get(hn), TM2.get(an)
            try:
                hs, as_ = int(hs), int(as_)
            except (TypeError, ValueError):
                continue
            for me, op, opn, ms, os_, loc in ((hc, ac, an, hs, as_, 'Local'), (ac, hc, hn, as_, hs, 'Visita')):
                if me and T(me):
                    s = S[(me, yr)]
                    s['g'].append({'d': d, 'wk': wk, 'op': op, 'opn': (opn or '').strip(), 'ms': ms, 'os': os_, 'loc': loc, 'ven': ven})
                    s['c'], s['conf'] = c, conf
    # títulos: final de los 14 Grandes (campeón ONEFA) y campeonato de la Conferencia Nacional, por separado
    finals = {}
    for f in HI.FINALS:
        for who, res in ((f['c'], 'Campeón 14 Grandes'), (f['r'], 'Subcampeón 14 Grandes')):
            finals[(HI.SLUGOF.get(who), f['y'])] = (res, f)
    nsec = HI.section('nacional')
    for m in re.finditer(r'href="/(?:nacional/)?equipos/([a-z0-9-]+)/">[^<]*</a></div><small[^>]*>([^<]*)</small>', nsec):
        for y in re.findall(r'\d{4}', m.group(2)):
            finals.setdefault((m.group(1), int(y)), ('Campeón Nacional', None))

    def tlabel(fin, yr):
        if not fin:
            return ''
        u = f'/historia/finales/{yr}/' if fin[1] else '/historia/#nacional'
        return f'<a href="{u}">{fin[0]}</a>'

    def tlink(code, fallback):
        t = T(code) if code else None
        if not t:
            img = OTROS_IMG.get(fallback or '')   # equipos que ya no están: su escudo, sin link
            return (f'<span style="display:inline-flex;gap:6px;align-items:center"><img src="{img}" alt="" width="22" height="22" style="image-rendering:pixelated">{e(fallback)}</span>'
                    if img else e(fallback or '—'))
        return f'<a href="{t["base"]}" style="display:inline-flex;gap:6px;align-items:center;color:inherit"><img src="{t["img"]}" alt="" width="22" height="22">{e(t["n"])}</a>'

    def rows_for(c, code, sec):
        out = []
        for r in c[sec]:
            if TM2.get(M['teams'].get(r[1], '')) != code:
                continue
            d = {k: MX._num(v) for k, v in zip(cols[sec], r[2:])}
            if sec == 'df':
                d['tkl'] = d['tackle'] + d['assT']
            out.append((r[0], d))
        return out

    def who(pid):
        nm, nu, _ = M['P'].get(pid, ['?', '', ''])
        p = MX.LINK.get(pid)
        return (f'<a href="{p["url"]}">{e(p["name"])}</a>' if p is not None and p.get('url') else f'<span data-mxp="{pid}">{e(nm)}</span>'), nu

    def cards(items, t, n_top=5):
        """items: [(cid, tag, título, [(pid, d, valor)], [(campo, etiqueta)])] -> tarjetas con barra (mismo componente que /lideres/)."""
        body = ''
        for cid, tag, title, rs, vcols in items:
            rs = sorted([x for x in rs if x[2] and x[2] > 0], key=lambda x: -x[2])[:n_top]
            if not rs:
                continue
            mx = rs[0][2] or 1
            lis = ''
            for pid, d, v in rs:
                n_ = 1 + sum(1 for y in rs if y[2] > v)
                rk = ('T-' if sum(1 for y in rs if y[2] == v) > 1 else '') + str(n_)
                w, nu = who(pid)
                vals = ''.join(f'<div class="{"v2" if j else "v1"}"><b class="num">{(f"{d[k]:,}" if isinstance(d[k], int) else d[k])}</b><span>{e(lab)}</span></div>' for j, (k, lab) in enumerate(vcols))
                lis += (f'<li class="rk{" top" if n_ == 1 else ""}"><span class="rn">{rk}</span><img class="badge" src="{t["img"]}" alt="" width="36" height="36">'
                        f'<div class="who"><b>{w}</b><span class="loc">{("#" + e(nu) + " · ") if nu and nu != "0" else ""}{e(t["n"])}</span><span class="sbar"><i style="width:{round(v / mx * 100)}%"></i></span></div>'
                        f'<div class="vals">{vals}</div></li>')
            body += f'<section class="lead" id="st-{cid}"><div class="lead-h"><h2 style="font-size:var(--fs-20);margin:0 0 8px">{e(title)}</h2><span class="tag2">{e(tag)}</span></div><ol class="ranks">{lis}</ol></section>'
        return body

    out = []
    years_of = collections.defaultdict(list)
    for (code, yr) in S:
        years_of[code].append(yr)
    for code in years_of:
        years_of[code].sort(reverse=True)

    # años del historial de cada equipo (desde 2018, cuando empiezan los datos de MexFBA) que no tienen página: salen como «sin datos»
    nod = {}
    for code in years_of:
        t = T(code)
        fp = os.path.join(SITE, t['base'].strip('/'), 'index.html')
        hy = set(int(y) for y in re.findall(r'<b>(20[12]\d):</b>', open(fp, encoding='utf-8').read())) if os.path.exists(fp) else set()
        gap = set(range(min(years_of[code]), YEAR)) if years_of[code] else set()   # huecos entre la primera temporada con datos y hoy (2019 incompleto en MexFBA)
        nod[code] = sorted(y for y in (hy | gap) if 2018 <= y < YEAR and y != 2020 and y not in years_of[code])

    # ---------- páginas por temporada
    for (code, yr), s in S.items():
        t = T(code)
        g = sorted(s['g'], key=lambda x: x['d'])
        w = sum(1 for x in g if x['ms'] > x['os'])
        l = sum(1 for x in g if x['ms'] < x['os'])
        ti = len(g) - w - l
        pf, pc = sum(x['ms'] for x in g), sum(x['os'] for x in g)
        rec = f'{w}-{l}' + (f'-{ti}' if ti else '')
        path = f'{t["base"]}{yr}/'
        crumbs = [('Inicio', '/')] + ([('Nacional', '/nacional/'), ('Equipos', '/nacional/equipos/')] if t['liga'] == 'NAC' else [('Equipos', '/equipos/')]) + [(t['n'], t['base']), (str(yr), None)]
        nav, ld = G.crumbs(crumbs)
        slug = t['base'].rstrip('/').split('/')[-1]
        fin = finals.get((slug, yr))
        b = nav + (f'<div class="champb"><span>{fin[0]} {yr} · Liga Mayor ONEFA</span><b>{e(t["n"])}</b></div>' if fin else '')
        b += (f'<div style="display:flex;gap:14px;align-items:center;margin:6px 0"><img src="{t["img"]}" alt="Escudo de {e(t["n"])}" width="64" height="64">'
              f'<div><h1 class="gm-h1" style="margin:0">{e(t["n"])} {yr}</h1><p class="gm-meta" style="margin:2px 0 0">Liga Mayor ONEFA · {e(s["conf"])} · temporada regular</p></div></div>')
        b += _chips(t['base'], years_of[code], YEAR, here=yr, nodata=nod.get(code, ()))
        b += ('<div class="facts4 num">' + ''.join(f'<div><b>{v}</b><span>{lb}</span></div>' for v, lb in
                                                  ((rec, 'Récord'), (pf, 'Puntos a favor'), (pc, 'Puntos en contra'), (f'{pf - pc:+d}', 'Diferencia'))) + '</div>')
        if fin and fin[1]:
            f = fin[1]
            b += (f'<p class="sub" style="margin-top:8px">Final de los 14 Grandes {yr}: <b>{e(f["c"])} {e(f["s"])} {e(f["r"])}</b>. '
                  f'<a href="/historia/finales/{yr}/">Ver la final →</a></p>')
        elif fin:
            b += f'<p class="sub" style="margin-top:8px">Campeón de la Conferencia Nacional {yr}. <a href="/historia/#nacional">Todos los campeones de la Nacional →</a></p>'
        trs = ''
        for x in g:
            res = 'G' if x['ms'] > x['os'] else ('P' if x['ms'] < x['os'] else 'E')
            fd = x['d'][8:10] + '/' + x['d'][5:7] if len(x['d']) >= 10 else e(x['d'])
            trs += (f'<tr><td>{e(x["wk"])}</td><td>{fd}</td><td class="team" style="text-align:left"><span style="display:inline-flex;gap:6px;align-items:center"><span style="color:var(--muted)">{"vs" if x["loc"] == "Local" else "@"}</span>{tlink(x["op"], x["opn"])}</span></td>'
                    f'<td><b>{res}</b> {x["ms"]}-{x["os"]}</td></tr>')
        b += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Resultados</h2><div class="tbl-box"><table class="qs"><thead><tr><th>Sem.</th><th>Fecha</th><th style="text-align:left">Rival</th><th>Resultado</th></tr></thead>'
              f'<tbody>{trs}</tbody></table></div><p class="sub" style="font-size:var(--fs-12)">vs = local · @ = visita. Temporada regular; las finales de los 14 Grandes y de la Nacional están en <a href="/historia/">Historia</a>.</p>')
        c = s['c']
        has_stats = bool(c['of'])
        if has_stats:
            items = []
            for cid, tag, title, sec, key, vcols in MX.LCATS:
                items.append((cid, tag, title, [(pid, d, key(d)) for pid, d in rows_for(c, code, sec)], vcols))
            lc = cards(items, t, 3)
            if lc:
                b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes del equipo</h2>{css}{lc}'
            tb = ''
            for title, sec, has, key, top, heads, vals in MX.TEAM_CATS:
                rs = [(pid, d) for pid, d in rows_for(c, code, sec) if has(d)]
                if not rs:
                    continue
                rs.sort(key=lambda x: key(x[1]))
                tr2 = ''.join(f'<tr><td class="tm" style="text-align:left;white-space:normal;min-width:120px">{MX._name(M, pid)}</td>' + ''.join(f'<td>{e(f"{v:,}" if isinstance(v, int) else v)}</td>' for v in vals(d)) + '</tr>' for pid, d in rs)
                tb += (f'<h3 style="font-size:var(--fs-20);margin:14px 0 4px">{title}</h3><div class="tbl-box"><table class="qs"><thead><tr><th style="text-align:left">Jugador</th>'
                       + ''.join(f'<th>{hh}</th>' for hh in heads) + f'</tr></thead><tbody>{tr2}</tbody></table></div>')
            if tb:
                b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Estadísticas de los jugadores</h2><p class="gm-meta">Todos los jugadores con estadísticas en {yr}. Los nombres con enlace tienen perfil en el sitio.</p>{tb}'
        b += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Más</h2><div class="more"><a href="{t["base"]}">{e(t["n"])} {YEAR} →</a><a href="{t["base"]}historia/">Historia de {e(t["n"])} →</a>'
              + (f'<a href="{"/lideres/" if s["conf"] == "14 Grandes" else "/nacional/lideres/"}{yr}/">Líderes {"de los 14 Grandes" if s["conf"] == "14 Grandes" else "de la Nacional"} {yr} →</a>' if has_stats and (s["conf"] == "14 Grandes" or yr >= 2024) else '') + '</div>')
        b += (f'<p class="note">Resultados{" y estadísticas" if has_stats else ""} {yr}: {MX.FUENTE}' + (', calculadas jugada por jugada; pueden no coincidir con las cifras oficiales de la ONEFA' if has_stats else '; de esta temporada MexFBA solo tiene resultados')
              + '. Finales: <a href="/historia/">Historia de la Liga Mayor</a>. Sitio no oficial.</p>')
        title = f'{t["n"]} {yr}: récord {rec}, resultados' + (' y estadísticas' if has_stats else '') + ' | Liga Mayor Unofficial'
        desc = f'{t["n"]} en la temporada {yr} de la Liga Mayor ONEFA ({s["conf"]}): récord {rec}, {pf} puntos a favor y {pc} en contra, todos los resultados' + (', líderes y estadísticas de cada jugador.' if has_stats else '.')
        import ogcards as O   # plantilla EQUIPO con el récord de ese año
        og = O.team(path + 'og.png', '14' if s['conf'] == '14 Grandes' else 'nac', t['img'], t['n'], f'Temporada {yr} · {s["conf"]}', rec,
                    f'Campeón {yr}' if fin else f'Temporada {yr}', f'{pf} puntos a favor · {pc} en contra · temporada regular')
        out.append((path, G.write(path, G.page(title, desc, path, JCSS + b, [ld], 'article', og_img=og))))

    # ---------- historia completa de cada equipo
    for code, yrs in years_of.items():
        t = T(code)
        fp = os.path.join(SITE, t['base'].strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        h = _strip_marks(open(fp, encoding='utf-8').read())
        hist = _section(h, ('re', r'(?:<!--HIST-->)?<h2 id="historia"|<!--HIST--><h2[^>]*>Historia</h2>'), ('<h2 style="font-size:var(--fs-28);margin-top:22px">Otros equipos', '<h2 id="', '</main>'))
        hist = re.sub(r'^<h2 id="historia"[^>]*>Historia</h2>', '', hist).replace('<!--HIST-->', '').replace('<!--/HIST-->', '')
        hist = re.sub(r'^<h2[^>]*>Historia</h2>', '', hist)
        path = f'{t["base"]}historia/'
        crumbs = [('Inicio', '/')] + ([('Nacional', '/nacional/'), ('Equipos', '/nacional/equipos/')] if t['liga'] == 'NAC' else [('Equipos', '/equipos/')]) + [(t['n'], t['base']), ('Historia', None)]
        nav, ld = G.crumbs(crumbs)
        slug = t['base'].rstrip('/').split('/')[-1]
        b = nav + (f'<div style="display:flex;gap:14px;align-items:center;margin:6px 0"><img src="{t["img"]}" alt="Escudo de {e(t["n"])}" width="64" height="64">'
                   f'<div><h1 class="gm-h1" style="margin:0">Historia de {e(t["n"])}</h1><p class="gm-meta" style="margin:2px 0 0">Liga Mayor ONEFA · campeonatos, temporada por temporada y líderes históricos</p></div></div>')
        b += _chips(t['base'], yrs, YEAR, hist=False, nodata=nod.get(code, ()))
        if not re.sub(r'<[^>]+>|\s', '', hist):   # la página del equipo no trae historia (Nacional): se arma con los títulos que hay en el registro
            _c1 = sorted(f['y'] for f in HI.FINALS if HI.SLUGOF.get(f['c']) == slug)
            _c2 = sorted(y_ for (sl_, y_), v_ in finals.items() if sl_ == slug and v_[0] == 'Campeón Nacional')
            lk = lambda ys, u: ', '.join(f'<a href="{u(y)}">{y}</a>' for y in ys)
            hist = ''.join(f'<div class="card" style="margin-top:6px"><b>{n_}:</b> {len(ys)} · {lk(ys, u_)}</div>' for n_, ys, u_ in (
                ('Títulos de Liga Mayor (ONEFA)', _c1, lambda y: f'/historia/finales/{y}/'), ('Títulos de la Conferencia Nacional', _c2, lambda y: '/historia/#nacional')) if ys)
        if re.sub(r'<[^>]+>|\s', '', hist):
            b += '<h2 style="font-size:var(--fs-28);margin-top:22px">Campeonatos y el programa</h2>' + hist
        # temporada por temporada
        fy = finals.get((slug, YEAR))
        trs = (f'<tr><td><a href="{t["base"]}">{YEAR}</a></td><td>{"14 Grandes" if t["liga"] == "14G" else "Conferencia Nacional"}</td><td colspan="2"><a href="{t["base"]}">Temporada actual →</a></td>'
               f'<td>{tlabel(fy, YEAR)}</td></tr>')
        tw = tl = tpf = tpc = 0
        for yr in yrs:
            g = S[(code, yr)]['g']
            w = sum(1 for x in g if x['ms'] > x['os'])
            l = sum(1 for x in g if x['ms'] < x['os'])
            pf, pc = sum(x['ms'] for x in g), sum(x['os'] for x in g)
            tw, tl, tpf, tpc = tw + w, tl + l, tpf + pf, tpc + pc
            fin = finals.get((slug, yr))
            trs += (f'<tr><td><a href="{t["base"]}{yr}/">{yr}</a></td><td>{e(S[(code, yr)]["conf"])}</td><td>{w}-{l}</td><td>{pf}-{pc}</td>'
                    f'<td>{tlabel(fin, yr)}</td></tr>')
        b += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Temporada por temporada</h2><div class="tbl-box"><table class="qs"><thead><tr><th>Año</th><th>Conferencia</th><th>G-P</th><th>PF-PC</th><th>Título</th></tr></thead>'
              f'<tbody>{trs}</tbody></table></div><p class="sub" style="font-size:var(--fs-12)">Récord de temporada regular {yrs[-1]}-{yrs[0]}: <b>{tw}-{tl}</b> ({tpf} puntos a favor, {tpc} en contra). Fuente: {MX.FUENTE}.</p>')
        # líderes históricos (suma de todas las temporadas con estadísticas)
        acc = {sec: collections.defaultdict(lambda: collections.Counter()) for sec in cols}
        st_years = []
        for yr in yrs:
            c = S[(code, yr)]['c']
            if not c['of']:
                continue
            st_years.append(yr)
            for sec in cols:
                for pid, d in rows_for(c, code, sec):
                    for k, v in d.items():
                        if isinstance(v, (int, float)) and k != 'lg':
                            acc[sec][pid][k] += v
        if st_years:
            items = []
            for cid, tag, title, sec, key, vcols in MX.LCATS:
                rs = []
                for pid, d in acc[sec].items():
                    d = dict(d)
                    for k, _ in vcols:
                        d.setdefault(k, 0)
                    d = {k: (int(v) if float(v) == int(v) else round(v, 1)) for k, v in d.items()}
                    for k in ('tackle', 'assT', 'sack', 'int', 'yds', 'ydsA', 'ydsR', 'tdsR', 'pts', 'ydsS'):
                        d.setdefault(k, 0)
                    rs.append((pid, d, key(d)))
                items.append((cid, tag, title, rs, vcols))
            lc = cards(items, t)
            if lc:
                rng = f'{min(st_years)}-{max(st_years)}'
                b += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes históricos {rng}</h2><p class="gm-meta">Suma de todas las temporadas con estadísticas jugada por jugada ({rng}, temporada regular).</p>{css}{lc}')
        b += (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Más</h2><div class="more"><a href="{t["base"]}">{e(t["n"])} {YEAR} →</a><a href="/jugadores/historicos/#h-{code.lower()}">Exjugadores con estadísticas desde 2021 →</a><a href="/historia/">Todos los campeones de la Liga Mayor →</a>'
              + '</div>')
        b += f'<p class="note">Campeonatos: <a href="/historia/">Historia de la Liga Mayor</a>. Temporadas {yrs[-1]}-{yrs[0]}: {MX.FUENTE}. Sitio no oficial; no está afiliado a la ONEFA.</p>'
        title = f'Historia de {t["n"]}: campeonatos, temporadas y líderes históricos | Liga Mayor Unofficial'
        desc = f'Historia de {t["n"]} en la Liga Mayor ONEFA: campeonatos, récord temporada por temporada desde {yrs[-1]} y líderes históricos del equipo.'
        import ogcards as O   # plantilla EQUIPO: récord acumulado y sus títulos
        _ch = sorted(f['y'] for f in HI.FINALS if HI.SLUGOF.get(f['c']) == slug)
        _nc = sorted(y_ for (sl_, y_), v_ in finals.items() if sl_ == slug and v_[0] == 'Campeón Nacional')
        _tx = ' · '.join(x for x in ((f'{len(_ch)} títulos de Liga Mayor (ONEFA), el último en {_ch[-1]}' if _ch else ''),
                                      (f'{len(_nc)} títulos de la Conferencia Nacional, el último en {_nc[-1]}' if _nc else '')) if x) or f'Récord de temporada regular {yrs[-1]}-{yrs[0]}'
        og = O.team(path + 'og.png', '14' if t['liga'] == '14G' else 'nac', t['img'], t['n'], 'Historia · Liga Mayor ONEFA', f'{tw}-{tl}',
                    f'{yrs[-1]}-{yrs[0]}', _tx)
        out.append((path, G.write(path, G.page(title, desc, path, JCSS + b, [ld], 'article', og_img=og))))
        # en la ficha del equipo: selector de temporadas + enlace a la historia completa
        blk = TMARK[0] + _chips(t['base'], yrs, YEAR, here=YEAR, nodata=nod.get(code, ())) + TMARK[1]
        _patch(fp, blk, ('<h2 id="historia"', '<h2 style="font-size:var(--fs-28);margin-top:22px">Otros equipos', '</main>'))
        # dentro de la sección Historia, enlace a la página completa
        h2 = open(fp, encoding='utf-8').read()
        if f'href="{path}"' not in _section(h2, '<h2 id="historia"', ('<h2 style="font-size:var(--fs-28);margin-top:22px">Otros equipos', '</main>')):
            seg = _section(h2, '<h2 id="historia"', ('<h2 style="font-size:var(--fs-28);margin-top:22px">Otros equipos', '</main>'))
            if seg:
                h2 = h2.replace(seg, seg + f'{TMARK[0]}<div class="more" style="margin-top:8px"><a href="{path}">Historia completa de {e(t["n"])} →</a></div>{TMARK[1]}', 1)
                open(fp, 'w', encoding='utf-8').write(h2)
    out += _records(G, YEAR, JCSS, M, T, cols, css, finals)
    return out


# ================================================================ récords históricos (ONEFA, MexFBA 2021 en adelante)
REC_DESDE = 2021   # antes de 2021 MexFBA no tiene temporadas completas: no se usan para récords


def _rank_list(rs, n_top=5):
    """rs: [(valor, dict)] ya ordenados; top 5 con empates (máximo 8)."""
    if not rs:
        return []
    cut = rs[min(n_top, len(rs)) - 1][0]
    return [x for x in rs if x[0] >= cut][:8]


def _rank_lis(rr, fmt=lambda v: f'{v:,}'):
    """Mismo componente de tarjetas con barra que /lideres/. rr: [(valor, {'img','who','loc','vals':[(valor, etiqueta)]})]."""
    mx = rr[0][0] or 1
    lis = ''
    for v, d in rr:
        n_ = 1 + sum(1 for y in rr if y[0] > v)
        rk = ('T-' if sum(1 for y in rr if y[0] == v) > 1 else '') + str(n_)
        vals = ''.join(f'<div class="{"v2" if j else "v1"}"><b class="num">{e(x if isinstance(x, str) else fmt(x))}</b><span>{e(lab)}</span></div>' for j, (x, lab) in enumerate(d['vals']))
        lis += (f'<li class="rk{" top" if n_ == 1 else ""}"><span class="rn"{" style=\"font-size:var(--fs-20)\"" if rk.startswith("T") else ""}>{rk}</span><img class="badge" src="{d["img"]}" alt="" width="36" height="36">'
                f'<div class="who"><b>{d["who"]}</b><span class="loc">{d["loc"]}</span><span class="sbar"><i style="width:{max(4, round(v / mx * 100))}%"></i></span></div>'
                f'<div class="vals">{vals}</div></li>')
    return f'<ol class="ranks">{lis}</ol>'


def _rec_card(cid, title, tag, rr, fmt=lambda v: f'{v:,}'):
    if not rr:
        return ''
    return f'<section class="lead" id="rc-{cid}"><div class="lead-h"><h2 style="font-size:var(--fs-20);margin:0 0 8px">{e(title)}</h2><span class="tag2">{e(tag)}</span></div>{_rank_lis(rr, fmt)}</section>'


def _records(G, YEAR, JCSS, M, T, cols, css, finals):
    out = []
    for liga, conf, base in (('14G', '14 Grandes', '/records/'), ('NAC', 'Conferencia Nacional', '/nacional/records/')):
        comps = [c for c in M['comps'].values() if REC_DESDE <= int(c['info']['fechaI'][:4]) <= YEAR
                 and (('14 Grandes' in c['name']) == (liga == '14G')) and ('Nacional' in c['name'] or liga == '14G')]
        if not comps:
            continue

        def tinfo(code):
            t = T(code)
            return t or {'n': code, 'img': f'/img/{code}.png' if liga == '14G' else f'/img/N_{code}.png', 'base': ''}

        def who(pid):
            nm, nu, _ = M['P'].get(pid, ['?', '', ''])
            p = MX.LINK.get(pid)
            return (f'<a href="{p["url"]}">{e(p["name"])}</a>' if p is not None and p.get('url') else f'<span data-mxp="{pid}">{e(nm)}</span>'), (nu if nu and nu != '0' else '')

        # ---- individuales: una temporada y suma 2021+ (mismas categorías que /lideres/)
        stat_years = sorted({int(c['info']['fechaI'][:4]) for c in comps if c['of']})
        one, car = '', ''
        if stat_years:
            for cid, tag, title, sec, key, vcols in MX.LCATS:
                season, tot = [], {}
                for c in comps:
                    yr = int(c['info']['fechaI'][:4])
                    for r in c[sec]:
                        code = TM2.get(M['teams'].get(r[1], ''))
                        if not code:
                            continue
                        d = {k: MX._num(v) for k, v in zip(cols[sec], r[2:])}
                        if sec == 'df':
                            d['tkl'] = d['tackle'] + d['assT']
                        v = key(d)
                        if not v or v <= 0:
                            continue
                        season.append((v, r[0], code, yr, d))
                        a = tot.setdefault(r[0], {'d': collections.Counter(), 'yrs': set(), 'teams': []})
                        for k_, x in d.items():
                            a['d'][k_] += x
                        a['yrs'].add(yr)
                        if code not in a['teams']:
                            a['teams'].append(code)
                season.sort(key=lambda x: (-x[0], x[3]))
                rr = []
                top = _rank_list([(x[0], x) for x in season])
                for v, (v_, pid, code, yr, d) in top:
                    w, nu = who(pid)
                    t = tinfo(code)
                    rr.append((v, {'img': t['img'], 'who': w, 'loc': (f'#{e(nu)} · ' if nu else '') + f'{e(t["n"])} · <b>{yr}</b>',
                                   'vals': [(d[k], lab) for k, lab in vcols]}))
                one += _rec_card('t-' + cid, title, tag, rr)
                ct = sorted(((key(a['d']), pid, a) for pid, a in tot.items()), key=lambda x: -x[0])
                rr = []
                for v, (v_, pid, a) in _rank_list([(x[0], x) for x in ct]):
                    w, nu = who(pid)
                    t = tinfo(a['teams'][-1])
                    ys = sorted(a['yrs'])
                    rng = str(ys[0]) if len(ys) == 1 else f'{ys[0]}-{ys[-1]}'
                    rr.append((v, {'img': t['img'], 'who': w, 'loc': ' / '.join(e(tinfo(k)['n']) for k in a['teams']) + f' · {rng} ({len(ys)} temp.)',
                                   'vals': [(a['d'][k], lab) for k, lab in vcols]}))
                car += _rec_card('c-' + cid, title, tag, rr)

        # ---- equipos: partidos de la conferencia (temporada regular y playoffs)
        games = []
        for c in comps:
            yr = int(c['info']['fechaI'][:4])
            for g in c['games']:
                d, wk, fase, hn, hs, an, as_, ven = (g + [''] * 8)[:8]
                hc, ac = TM2.get(hn), TM2.get(an)
                try:
                    hs, as_ = int(hs), int(as_)
                except (TypeError, ValueError):
                    continue
                if hc and ac:
                    games.append((d, yr, hc, hs, ac, as_))
        games.sort()
        team = ''
        if games:
            def tm_who(code):
                t = tinfo(code)
                return (f'<a href="{t["base"]}">{e(t["n"])}</a>' if t.get('base') else e(t['n'])), t['img']

            def vs(me, op, ms, os_, yr):
                return f'{ms}-{os_} vs {e(tinfo(op)["n"])} · <b>{yr}</b>'
            pts, mar = [], []
            for d, yr, hc, hs, ac, as_ in games:
                for me, ms, op, os_ in ((hc, hs, ac, as_), (ac, as_, hc, hs)):
                    pts.append((ms, (me, op, ms, os_, yr)))
                    if ms > os_:
                        mar.append((ms - os_, (me, op, ms, os_, yr)))
            for cid, title, lst, lab in (('pts', 'Más puntos en un partido', pts, 'PTS'), ('mar', 'Victoria más amplia', mar, 'DIF')):
                lst.sort(key=lambda x: -x[0])
                rr = []
                for v, (me, op, ms, os_, yr) in _rank_list(lst):
                    w, img = tm_who(me)
                    rr.append((v, {'img': img, 'who': w, 'loc': vs(me, op, ms, os_, yr), 'vals': [(v if lab == 'PTS' else f'+{v}', lab)]}))
                team += _rec_card('e-' + cid, title, 'Partido', rr)
            # por temporada
            ts = collections.defaultdict(lambda: {'w': 0, 'l': 0, 't': 0, 'pf': 0, 'pc': 0})
            for d, yr, hc, hs, ac, as_ in games:
                for me, ms, os_ in ((hc, hs, as_), (ac, as_, hs)):
                    x = ts[(me, yr)]
                    x['pf'] += ms
                    x['pc'] += os_
                    x['w' if ms > os_ else ('l' if ms < os_ else 't')] += 1
            rows = [(k, x) for k, x in ts.items() if x['w'] + x['l'] + x['t'] >= 5]
            rr = []
            for v, ((code, yr), x) in _rank_list(sorted(((x['pf'], (k, x)) for k, x in rows), key=lambda y: -y[0])):
                w, img = tm_who(code)
                n = x['w'] + x['l'] + x['t']
                rr.append((v, {'img': img, 'who': w, 'loc': f'{x["w"]}-{x["l"]}' + (f'-{x["t"]}' if x['t'] else '') + f' · <b>{yr}</b>', 'vals': [(v, 'PTS'), (f'{v / n:.1f}', 'POR PJ')]}))
            team += _rec_card('e-pf', 'Más puntos en una temporada', 'Temporada', rr)
            rr = []
            for v, ((code, yr), x) in _rank_list(sorted(((x['w'], (k, x)) for k, x in rows), key=lambda y: -y[0])):
                w, img = tm_who(code)
                fin = finals.get((tinfo(code)['base'].rstrip('/').split('/')[-1], yr))
                rr.append((v, {'img': img, 'who': w, 'loc': f'{x["w"]}-{x["l"]}' + (f'-{x["t"]}' if x['t'] else '') + f' · <b>{yr}</b>' + (f' · {e(fin[0])}' if fin else ''), 'vals': [(v, 'G'), (x['l'], 'P')]}))
            team += _rec_card('e-w', 'Más victorias en una temporada', 'Temporada', rr)
            # racha de victorias (partidos de la conferencia, en orden de fecha y entre temporadas)
            cur, best = {}, []
            for d, yr, hc, hs, ac, as_ in games:
                for me, ms, os_ in ((hc, hs, as_), (ac, as_, hs)):
                    if ms > os_:
                        c0 = cur.get(me) or {'n': 0, 'y0': yr}
                        cur[me] = {'n': c0['n'] + 1, 'y0': c0['y0'] if c0['n'] else yr, 'y1': yr}
                    else:
                        if cur.get(me, {}).get('n'):
                            best.append((cur[me]['n'], (me, cur[me]['y0'], cur[me]['y1'], False)))
                        cur[me] = {'n': 0}
            for me, c0 in cur.items():
                if c0.get('n'):
                    best.append((c0['n'], (me, c0['y0'], c0['y1'], True)))
            best.sort(key=lambda x: -x[0])
            rr = []
            seen = set()
            for v, (me, y0, y1, act) in _rank_list(best):
                w, img = tm_who(me)
                rr.append((v, {'img': img, 'who': w, 'loc': (str(y0) if y0 == y1 else f'{y0}-{y1}') + (' · sigue activa' if act else ''), 'vals': [(v, 'VICTORIAS')]}))
            team += _rec_card('e-racha', 'Racha de victorias más larga', 'Partidos', rr)

        if not (one or team):
            continue
        sy = f'{stat_years[0]}-{stat_years[-1]}' if stat_years else ''
        gy = f'{min(g[1] for g in games)}-{max(g[1] for g in games)}' if games else ''
        crumbs = [('Inicio', '/')] + ([('Nacional', '/nacional/')] if liga == 'NAC' else []) + [('Récords', None)]
        nav, ld = G.crumbs(crumbs)
        lid = '/lideres/' if liga == '14G' else '/nacional/lideres/'
        dl = 'de los 14 Grandes' if liga == '14G' else 'de la Conferencia Nacional'
        extra = (f' Las estadísticas individuales de esta conferencia empiezan en {stat_years[0]}; los récords de equipo, en {REC_DESDE}.' if stat_years and stat_years[0] > REC_DESDE else '')
        b = nav + (f'<h1 class="gm-h1">Récords {e(conf)}</h1><p class="gm-meta">Los mejores registros {dl} desde {REC_DESDE}, con los datos de {MX.FUENTE}. '
                   f'Antes de {REC_DESDE} MexFBA no tiene temporadas completas, así que no se usan.{extra}</p>')
        b += ('<p class="sub"><a href="#individual">Una temporada</a> · <a href="#carrera">Acumulado</a> · <a href="#equipos">Equipos</a> · '
              f'<a href="{lid}">Líderes {YEAR} →</a></p>')
        if one:
            b += (f'<h2 id="individual" style="font-size:var(--fs-28);margin-top:22px">Récords de una temporada</h2>'
                  f'<p class="gm-meta">Temporadas {sy}. Estadísticas de todos los partidos que MexFBA tiene capturados de cada temporada.</p>{css}{one}')
        if car:
            b += (f'<h2 id="carrera" style="font-size:var(--fs-28);margin-top:22px">Acumulado {sy}</h2>'
                  f'<p class="gm-meta">Suma de todas las temporadas de cada jugador {dl} con datos de MexFBA ({sy}). No son totales de carrera completos: no incluyen años anteriores ni otras conferencias.</p>{car}')
        if team:
            b += (f'<h2 id="equipos" style="font-size:var(--fs-28);margin-top:22px">Récords de equipo</h2>'
                  f'<p class="gm-meta">Partidos entre equipos {dl} de {gy}, temporada regular y playoffs. Las temporadas cuentan solo equipos con al menos 5 partidos.</p>{css if not one else ""}{team}')
        b += f'<p class="note">Datos: {MX.FUENTE}. Pueden no coincidir con las cifras oficiales de la ONEFA. Sitio no oficial; no está afiliado a la ONEFA.</p>'
        title = f'Récords {conf} de la Liga Mayor ONEFA desde {REC_DESDE}: temporada, acumulado y equipos'
        desc = f'Récords {"de los 14 Grandes" if liga == "14G" else "de la Conferencia Nacional"} de la Liga Mayor ONEFA desde {REC_DESDE}: más yardas, touchdowns, tackles y sacks en una temporada, acumulados y récords de equipo.'
        out.append((base, G.write(base, G.page(title, desc, base, JCSS + b, [ld], 'article'))))
    return out


# ================================================================ LFA
def _po(txt):
    t = (txt or '').lower()
    if t.startswith('campeón'):
        return 'Campeón'
    if 'tazón' in t:
        return 'Final'
    if 'final del' in t:
        return 'Final de grupo'
    if 'semifinal' in t:
        return 'Semifinal'
    if 'comodín' in t:
        return 'Comodín'
    return '—'


LFA_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'mexfba_lfa.json')
# nombre en MexFBA -> (clave, nombre completo); los equipos que ya no existen usan su escudo de /img/lfa/
LFA_NAMES = {'Dinos': 'DIN', 'Raptors': 'RAP', 'Mexicas': 'MEX', 'Reyes': 'REY', 'Gallos Negros': 'GAL', 'Caudillos': 'CAU', 'Fundidores': 'OSO', 'Eagles': 'MEX'}
LFA_GONE = {'Mayas': ('MAY', 'Mayas CDMX'), 'Condors': ('CON', 'Condors CDMX'), 'Artilleros': ('ART', 'Artilleros de Puebla'), 'Pioneros': ('PIO', 'Pioneros de Querétaro'),
            'Galgos': ('GLG', 'Galgos de Tijuana'), 'Jefes': ('JEF', 'Jefes de Ciudad Juárez'), 'Reds': ('RED', 'Reds CDMX'), 'Arcangeles': ('ARC', 'Arcángeles de Puebla')}


def _lfa_code(name, yr):
    if name == 'Osos':
        return 'OSO' if yr >= 2025 else None   # antes de 2025, «Osos» eran los Osos de Toluca
    return LFA_NAMES.get(name)


def _lfa_games():
    if not os.path.exists(LFA_DATA):
        return {}
    d = json.load(open(LFA_DATA, encoding='utf-8'))
    return {int(k): v for k, v in d.items() if not k.startswith('_')}


def _ronda(fase, yr):
    return {'1': 'Tazón México', '3': 'Final de grupo' if yr <= 2020 else 'Semifinal', '5': 'Comodín'}.get(str(fase), 'Playoffs')


def lfa_records(G, SITE, L):
    """/lfa/records/: récords de equipo con todos los resultados de la LFA (MexFBA, 2017 en adelante). Mismas tarjetas que /records/."""
    GM = _lfa_games()
    if not GM:
        return []

    def team(name, yr):
        k = _lfa_code(name, yr)
        if k:
            return {'k': k, 'n': L.tname(L.TN, k) if hasattr(L, 'TN') else L.SHORT.get(k, k), 'img': f'/img/lfa/{k}.png', 'url': L.team_path(k)}
        if name in LFA_GONE:
            c, n = LFA_GONE[name]
            return {'k': c, 'n': n, 'img': f'/img/lfa/{c}.png', 'url': ''}
        if name == 'Osos':
            return {'k': 'OST', 'n': 'Osos de Toluca', 'img': '', 'url': ''}
        return {'k': name, 'n': name, 'img': '', 'url': ''}
    games = []
    for yr, gs in GM.items():
        for x in gs:
            try:
                hs, as_ = int(x[4]), int(x[6])
            except (TypeError, ValueError):
                continue
            games.append((str(x[0] or ''), yr, team(x[3], yr), hs, team(x[5], yr), as_))
    games.sort(key=lambda g: (g[1], g[0]))
    if not games:
        return []
    who = lambda t: f'<a href="{t["url"]}">{e(t["n"])}</a>' if t['url'] else e(t['n'])
    img = lambda t: t['img'] or '/img/lfa/LFA.png'
    pts, mar = [], []
    for d, yr, h, hs, a, as_ in games:
        for me, ms, op, os_ in ((h, hs, a, as_), (a, as_, h, hs)):
            pts.append((ms, (me, op, ms, os_, yr)))
            if ms > os_:
                mar.append((ms - os_, (me, op, ms, os_, yr)))
    team_ = ''
    for cid, title, lst, lab in (('pts', 'Más puntos en un partido', pts, 'PTS'), ('mar', 'Victoria más amplia', mar, 'DIF')):
        lst.sort(key=lambda x: -x[0])
        rr = [(v, {'img': img(me), 'who': who(me), 'loc': f'{ms}-{os_} vs {e(op["n"])} · <b>{yr}</b>', 'vals': [(v if lab == 'PTS' else f'+{v}', lab)]})
              for v, (me, op, ms, os_, yr) in _rank_list(lst)]
        team_ += _rec_card('e-' + cid, title, 'Partido', rr)
    ts = {}
    for d, yr, h, hs, a, as_ in games:
        for me, ms, os_ in ((h, hs, as_), (a, as_, hs)):
            x = ts.setdefault((me['k'], yr), {'t': me, 'w': 0, 'l': 0, 'pf': 0, 'pc': 0})
            x['pf'] += ms
            x['pc'] += os_
            x['w' if ms > os_ else 'l'] += 1
    rows = [(k_, x) for k_, x in ts.items() if x['w'] + x['l'] >= 5]
    rr = []
    for v, (k_, x) in _rank_list(sorted(((x['pf'], (k_, x)) for k_, x in rows), key=lambda y: -y[0])):
        n = x['w'] + x['l']
        rr.append((v, {'img': img(x['t']), 'who': who(x['t']), 'loc': f'{x["w"]}-{x["l"]} · <b>{k_[1]}</b>', 'vals': [(v, 'PTS'), (f'{v / n:.1f}', 'POR PJ')]}))
    team_ += _rec_card('e-pf', 'Más puntos en una temporada', 'Temporada', rr)
    rr = []
    for v, (k_, x) in _rank_list(sorted(((x['w'], (k_, x)) for k_, x in rows), key=lambda y: -y[0])):
        rr.append((v, {'img': img(x['t']), 'who': who(x['t']), 'loc': f'{x["w"]}-{x["l"]} · <b>{k_[1]}</b>', 'vals': [(v, 'G'), (x['l'], 'P')]}))
    team_ += _rec_card('e-w', 'Más victorias en una temporada', 'Temporada', rr)
    cur, best = {}, []
    for d, yr, h, hs, a, as_ in games:
        for me, ms, os_ in ((h, hs, as_), (a, as_, hs)):
            c0 = cur.get(me['k']) or {'n': 0}
            if ms > os_:
                cur[me['k']] = {'n': c0['n'] + 1, 'y0': c0['y0'] if c0['n'] else yr, 'y1': yr, 't': me}
            else:
                if c0['n']:
                    best.append((c0['n'], (c0['t'], c0['y0'], c0['y1'], False)))
                cur[me['k']] = {'n': 0}
    for c0 in cur.values():
        if c0.get('n'):
            best.append((c0['n'], (c0['t'], c0['y0'], c0['y1'], True)))
    best.sort(key=lambda x: -x[0])
    rr = [(v, {'img': img(t), 'who': who(t), 'loc': (str(y0) if y0 == y1 else f'{y0}-{y1}') + (' · sigue activa' if act else ''), 'vals': [(v, 'VICTORIAS')]})
          for v, (t, y0, y1, act) in _rank_list(best)]
    team_ += _rec_card('e-racha', 'Racha de victorias más larga', 'Partidos', rr)
    y0, y1 = min(g[1] for g in games), max(g[1] for g in games)
    nav, ld = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Historia', '/lfa/historia/'), ('Récords', None)])
    b = nav + (f'<h1 class="gm-h1">Récords de la LFA</h1><p class="gm-meta">Récords de equipo con todos los resultados de la LFA de {y0} a {y1} '
               f'({len(games)} partidos, temporada regular y playoffs), de {MX.FUENTE}. La LFA no tiene estadísticas individuales en MexFBA; '
               'los récords individuales están en <a href="/lfa/historia/">Historia de la LFA</a>.</p>')
    b += _css(SITE) + team_
    b += (f'<p class="note">Resultados: {MX.FUENTE}. Pueden no coincidir con las cifras oficiales de la LFA. Los equipos que ya no existen aparecen con su nombre de entonces. '
          'Sitio no oficial; no está afiliado a la LFA.</p>')
    path = '/lfa/records/'
    return [(path, G.write(path, L.page(f'Récords de equipo de la LFA ({y0}-{y1})', f'Récords de equipo de la LFA de {y0} a {y1}: más puntos en un partido, victoria más amplia, mejores temporadas y rachas de victorias.', path, b, [ld])))]


def _lfa_og(path, img, name, yr, row, rec_all):
    """Temporada pasada de un equipo de la LFA (plantilla EQUIPO): récord de temporada regular, lugar y cómo le fue en playoffs."""
    import ogcards as O
    if row:
        _l = re.match(r'\s*(\d+)', str(row[5] or ''))
        rec, place = f'{row[3]}-{row[4]}', (f'{_l.group(1)}.º lugar' if _l else str(row[5] or ''))
        po = str(row[6] or '')
        if re.search(r'campe[oó]n', po, re.I) and not re.search(r'subcampe', po, re.I):
            place = f'Campeón {yr}'
        status = f'Playoffs: {po}' if po else 'Temporada regular'
    else:
        rec, place, status = rec_all or '', f'Temporada {yr}', 'Todos los partidos (incluye playoffs)'
    return O.team(path + 'og.png', 'lfa', img, name, f'Temporada {yr} · LFA', rec, place, status, (row[2] if row and len(row) > 2 else '') or '')


def lfa(G, SITE, L):
    """L: módulo lfa (SHORT, TSLUG, PREV, SEASON). Arma la temporada anterior y la historia con las secciones de la ficha."""
    import lfa_hist as LH
    out = []
    yr = L.PREV['season']
    GM = _lfa_games()
    for k, sl in L.TSLUG.items():
        base = f'/lfa/equipos/{sl}/'
        fp = os.path.join(SITE, base.strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        h = _strip_marks(open(fp, encoding='utf-8').read())
        tn = re.search(r'<h1[^>]*>([^<]+)</h1>', h)
        name = html.unescape(tn.group(1)).strip() if tn else L.SHORT.get(k, k)
        img = f'/img/lfa/{k}.png'
        past = [s for s in LH.SEASONS.get(k, [])]
        yrs = sorted({s[0] for s in past}, reverse=True)
        mx_years = sorted([y0 for y0, gs in GM.items() if y0 != yr and any(k in (_lfa_code(x[3], y0), _lfa_code(x[5], y0)) for x in gs)], reverse=True)
        linked = set(mx_years) | ({yr} if (any(s_[0] == yr for s_ in past) or k in [x[0] for x in L.PREV['table']]) else set())
        stops = ('<h2 id="', '<h2 style="font-size:var(--fs-28);margin-top:22px">', '</main>')
        hist = _section(h, ('re', r'<h2[^>]*>Historia</h2>'), ('<h2 style="font-size:var(--fs-28);margin-top:22px">Otros equipos', '</main>'))
        hist = re.sub(r'^<h2[^>]*>Historia</h2>', '', hist)
        # en «Temporada por temporada», cada año con página propia lleva enlace
        hist = re.sub(r'<tr><td>(\d{4})</td>', lambda m: f'<tr><td><a href="{base}{m.group(1)}/">{m.group(1)}</a></td>' if int(m.group(1)) in linked else m.group(0), hist)
        head = lambda t2, sub: (f'<div style="display:flex;gap:14px;align-items:center;margin:6px 0"><img src="{img}" alt="Escudo de {e(name)}" width="64" height="64" style="image-rendering:pixelated">'
                                f'<div><h1 class="gm-h1" style="margin:0">{e(t2)}</h1><p class="gm-meta" style="margin:2px 0 0">{sub}</p></div></div>')
        chips = lambda here, hist_=True: ('<p class="sub" style="margin-top:8px">Temporadas: ' + ' · '.join(
            [f'<a href="{base}">{L.SEASON}</a>' if here != L.SEASON else f'<b>{L.SEASON}</b>']
            + [(f'<b>{y}</b>' if y == here else (f'<a href="{base}{y}/">{y}</a>' if y in linked else str(y))) for y in yrs if y != L.SEASON])
            + (f' · <a href="{base}historia/">Historia completa →</a>' if hist_ else '') + '</p>')
        # ---- temporada anterior (la que ya se jugó completa): calendario, líderes y roster tal como están en la ficha
        cal = _section(h, ('re', r'<h2[^>]*>Calendario y resultados'), stops)
        lid = _section(h, '<h2 style="font-size:var(--fs-28);margin-top:22px">Líderes de la temporada', stops)
        ros = _section(h, ('re', r'<h2[^>]*>Roster ' + str(yr)), stops)
        row = next((s for s in past if s[0] == yr), None)
        played = row or k in [x[0] for x in L.PREV['table']]
        if not played:   # quita la página si ya existía de antes
            import shutil
            shutil.rmtree(os.path.join(SITE, base.strip('/'), str(yr)), ignore_errors=True)
        if played:   # solo si el equipo jugó esa temporada (los de expansión no tienen 2026)
            path = f'{base}{yr}/'
            nav, ld = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Equipos', '/lfa/equipos/'), (name, base), (str(yr), None)])
            b = nav + head(f'{name} {yr}', f'LFA {yr}' + (f' · {e(row[2])}, head coach' if row else ''))
            b += chips(yr)
            if row:
                b += ('<div class="facts4 num">' + ''.join(f'<div><b>{e(str(v))}</b><span>{lb}</span></div>' for v, lb in
                                                          ((f'{row[3]}-{row[4]}', 'Temporada regular'), (row[5], 'Lugar'), (_po(row[6]), 'Playoffs'), (yr, 'Temporada'))) + '</div>')
                if row[6]:
                    b += f'<p class="sub" style="margin-top:8px"><b>Playoffs:</b> {e(row[6])}</p>'
            b += cal + lid + ros
            b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Más</h2><div class="more"><a href="{base}">{e(name)} {L.SEASON} →</a><a href="{base}historia/">Historia de {e(name)} →</a><a href="/lfa/historia/">Historia de la LFA →</a></div>'
            b += f'<p class="note">Resultados, líderes y roster {yr}: estadísticas oficiales de la LFA (stats.lfa.mx) y anuncios de la liga. Sitio no oficial; no está afiliado a la LFA.</p>'
            rec = f' (récord {row[3]}-{row[4]})' if row else ''
            og = _lfa_og(path, img, name, yr, row, None)
            out.append((path, G.write(path, L.page(f'{name} {yr}: resultados, líderes y roster · LFA',
                                                   f'{name} en la temporada {yr} de la LFA{rec}: calendario y resultados, líderes del equipo y roster completo.', path, b, [ld], og_img=og or '/og-lfa.png'))))
        # ---- temporadas anteriores con los resultados de MexFBA
        for y0 in mx_years:
            gs = [x for x in GM[y0] if k in (_lfa_code(x[3], y0), _lfa_code(x[5], y0)) and str(x[4]).strip() != '' and str(x[6]).strip() != '']
            if not gs:
                continue
            row0 = next((s_ for s_ in past if s_[0] == y0), None)
            nm0 = (row0[1] if row0 else name)
            path = f'{base}{y0}/'
            nav, ld = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Equipos', '/lfa/equipos/'), (name, base), (str(y0), None)])
            b = nav + head(f'{nm0} {y0}' if nm0 != name else f'{name} {y0}', f'LFA {y0}' + (f' · {e(row0[2])}, head coach' if row0 and row0[2] else '') + (f' · hoy {e(name)}' if nm0 != name else ''))
            b += chips(y0)
            if row0:
                b += ('<div class="facts4 num">' + ''.join(f'<div><b>{e(str(v))}</b><span>{lb}</span></div>' for v, lb in
                                                          ((f'{row0[3]}-{row0[4]}', 'Temporada regular'), (row0[5], 'Lugar'), (_po(row0[6]), 'Playoffs'), (y0, 'Temporada'))) + '</div>')
                if row0[6]:
                    b += f'<p class="sub" style="margin-top:8px"><b>Playoffs:</b> {e(row0[6])}</p>'
            trs = ''
            for x in gs:
                home = _lfa_code(x[3], y0) == k
                op = x[5] if home else x[3]
                ms, os_ = (int(x[4]), int(x[6])) if home else (int(x[6]), int(x[4]))
                oc = _lfa_code(op, y0)
                if oc and oc in L.TSLUG:
                    opl = f'<a href="{L.team_path(oc)}" style="display:inline-flex;gap:6px;align-items:center;color:inherit"><img src="/img/lfa/{oc}.png" alt="" width="22" height="22" style="image-rendering:pixelated">{e(L.SHORT.get(oc, op))}</a>'
                if oc and oc in L.TSLUG and op != L.SHORT.get(oc):   # nombre de esa temporada (p. ej. Fundidores), con enlace al equipo de hoy
                    opl = opl.replace(f'>{e(L.SHORT.get(oc, op))}</a>', f'>{e(op)}</a>')
                    if op in LFA_EPOCA:   # y con el escudo de esa época
                        opl = opl.replace(f'/img/lfa/{oc}.png', LFA_EPOCA[op])
                if not (oc and oc in L.TSLUG):
                    gc, gn = LFA_GONE.get(op, (None, op)) if op != 'Osos' else ('OST', 'Osos de Toluca')
                    opl = (f'<span style="display:inline-flex;gap:6px;align-items:center"><img src="/img/lfa/{gc}.png" alt="" width="22" height="22" style="image-rendering:pixelated">{e(gn)}</span>' if gc else e(gn))
                res = 'G' if ms > os_ else ('P' if ms < os_ else 'E')
                sem = _ronda(x[2], y0) if x[8] else f'S{e(x[1])}'
                fd = (x[0][8:10] + '/' + x[0][5:7]) if len(x[0]) >= 10 else '—'
                trs += (f'<tr><td>{sem}</td><td>{fd}</td><td class="team" style="text-align:left"><span style="display:inline-flex;gap:6px;align-items:center"><span style="color:var(--muted)">{"vs" if home else "@"}</span>{opl}</span></td>'
                        f'<td><b>{res}</b> {ms}-{os_}</td></tr>')

            b += ('<h2 style="font-size:var(--fs-28);margin-top:22px">Calendario y resultados ' + str(y0) + '</h2><div class="tbl-box"><table class="qs"><thead><tr><th>Sem.</th><th>Fecha</th><th style="text-align:left">Rival</th><th>Resultado</th></tr></thead>'
                  f'<tbody>{trs}</tbody></table></div><p class="sub" style="font-size:var(--fs-12)">vs = local · @ = visita.</p>')
            b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Más</h2><div class="more"><a href="{base}">{e(name)} {L.SEASON} →</a><a href="{base}historia/">Historia de {e(name)} →</a><a href="/lfa/historia/">Historia de la LFA →</a></div>'
            b += f'<p class="note">Resultados {y0}: {MX.FUENTE}. Récord, lugar, head coach y playoffs: historia de la LFA del sitio. Sitio no oficial; no está afiliado a la LFA.</p>'
            rec = f' (récord {row0[3]}-{row0[4]})' if row0 else ''
            _w = sum(1 for x in gs if (int(x[4]) > int(x[6])) == (_lfa_code(x[3], y0) == k) and int(x[4]) != int(x[6]))
            og = _lfa_og(path, LFA_EPOCA.get(nm0, img), name if nm0 in (name, L.SHORT.get(k)) else nm0, y0, row0, f'{_w}-{len(gs) - _w}')
            out.append((path, G.write(path, L.page(f'{nm0} {y0}: resultados de la temporada · LFA',
                                                   f'{nm0} en la temporada {y0} de la LFA{rec}: todos los resultados, playoffs y head coach.', path, b, [ld], og_img=og or '/og-lfa.png'))))
        # ---- historia completa
        if hist:
            path = f'{base}historia/'
            nav, ld = G.crumbs([('Inicio', '/'), ('LFA', '/lfa/'), ('Equipos', '/lfa/equipos/'), (name, base), ('Historia', None)])
            b = nav + head(f'Historia de {name}', 'LFA · fundación, temporada por temporada, Tazón México y draft') + chips(None, False) + hist
            b += f'<h2 style="font-size:var(--fs-28);margin-top:22px">Más</h2><div class="more"><a href="{base}">{e(name)} {L.SEASON} →</a><a href="/lfa/historia/">Historia de la LFA →</a></div>'
            import ogcards as O
            _rows = [x for x in past if str(x[3]).isdigit() and str(x[4]).isdigit()]
            _tw, _tl = sum(int(x[3]) for x in _rows), sum(int(x[4]) for x in _rows)
            _tz = sorted(x[0] for x in past if re.search(r'campe[oó]n', str(x[6] or ''), re.I) and not re.search(r'subcampe', str(x[6] or ''), re.I))
            og = O.team(path + 'og.png', 'lfa', img, name, 'Historia · LFA', f'{_tw}-{_tl}' if _rows else '—', f'{min(yrs)}-{max(yrs)}' if yrs else '',
                        (f'Campeón del Tazón México: {", ".join(map(str, _tz))}' if _tz else 'Récord de temporada regular en la LFA'))
            out.append((path, G.write(path, L.page(f'Historia de {name}: temporadas, títulos y draft · LFA',
                                                   f'Historia de {name} en la LFA: fundación, dueños, estadios, récord temporada por temporada, Tazón México y draft.', path, b, [ld], og_img=og or '/og-lfa.png'))))
        # ficha: selector + enlace
        blk = TMARK[0] + chips(L.SEASON) + TMARK[1]
        mh = re.search(r'<h2[^>]*>Historia</h2>', h)
        _patch(fp, blk, ((mh.group(0),) if mh else ()) + ('</main>',))
    return out
