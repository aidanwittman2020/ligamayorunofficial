"""Estadísticas históricas de la Liga Mayor (14 Grandes y Nacional) calculadas por MexFBA (ftblscore.com) jugada por jugada.

El archivo data/mexfba_onefa.json se baja del sitio de MexFBA (sus propias tablas de jugadores, sin recortar). Aquí se liga a
cada jugador de MexFBA con su perfil de la ONEFA (mismo equipo, mismo nombre) y se arma la sección «Estadísticas por temporada».
La temporada en curso sigue saliendo de FBA Stats; de MexFBA solo se toman las temporadas anteriores.
"""
import collections, difflib, html, json, os, re, unicodedata

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'mexfba_onefa.json')
FUENTE = 'MexFBA (ftblscore.com)'
SITE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site')
# nombre del equipo en MexFBA -> clave del sitio
TM = {'Borregos México': 'CEM',   # así le decía MexFBA a Borregos CEM de 2021 a 2024
      'Auténticos Tigres': 'TIG', 'Aztecas UDLAP': 'UDL', 'Borregos Ciudad México': 'CCM', 'Borregos Estado México': 'CEM', 'Borregos Guadalajara': 'GDL',
      'Borregos Monterrey': 'MTY', 'Borregos Puebla': 'PUE', 'Burros Blancos IPN': 'BUR', 'Búhos IPN': 'BUH', 'Cardinals IWB': 'UIW', 'Frailes UT': 'FRA',
      'Halcones UV': 'HAL', 'Leones UAC': 'LAC', 'Leones UAMN': 'LAN', 'Leones UAQ': 'LQR', 'Linces UVM LV': 'UVM', 'Lobos UAdeC': 'UAC', 'Lobos ULM': 'ULM',
      'Panteras Siglo XXI': 'PAN', 'Potros ITSON': 'ITS', 'Potros Salvajes UAEM': 'PSA', 'Pumas Acatlán': 'PAC', 'Pumas CU': 'PUM', 'Tecos UAG': 'TEC',
      'Zorros CETYS': 'CET', 'Águilas Blancas IPN': 'AGU', 'Águilas UACH': 'UCH'}
# Equipos que ya no compiten: solo para nombrar la temporada en el perfil del jugador (no entran a líderes ni récords)
TM_GONE = {'Borregos Querétaro': 'BQR'}
e = lambda x: html.escape(str(x))


def toks(s):
    s = unicodedata.normalize('NFD', (s or '').lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return [t for t in re.split(r'[^a-z]+', s) if len(t) > 1 and t not in ('jr', 'sr', 'iii', 'de', 'del', 'la', 'las', 'los')]


def _fz(a, b):
    return bool(a) and all(any(x == y or difflib.SequenceMatcher(None, x, y).ratio() >= 0.84 for y in b) for x in a)


# MexFBA con otro nombre de pila (confirmados en Cover Cero): (equipo, número, nombre en MexFBA) -> nombre del perfil
MX_ALIAS = {('LAN', '18', 'Emmanuel Premio'): 'Tonathiu Premio', ('LAN', '2', 'Manuel Rivera'): 'Roberto Rivera',
            ('AGU', '7', 'Andrés Bautista'): 'Emiliano Bautista Leyva'}   # Andrés Emiliano Bautista Leyva: un solo perfil


def _loose(a, b):
    """Nombre de MexFBA escrito distinto: apellidos juntos («Garzapeña» = Garza Peña), cortados («Urtu» = Urtusuástegui)
    o con guion. El primer nombre debe coincidir y cada apellido debe aparecer dentro de los del perfil."""
    if not a or not b:
        return False
    if not any(a[0] == y or difflib.SequenceMatcher(None, a[0], y).ratio() >= 0.84 for y in b):
        return False
    joined = ''.join(b)
    return all(len(t) >= 4 and (t in joined or any(y.startswith(t) for y in b)) for t in a[1:]) and len(a) > 1


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return 0
    return int(f) if f == int(f) else round(f, 1)


_M = []


def load():
    """MexFBA ya corregido: si un jugador aparece con dos equipos en la misma temporada (MexFBA a veces anota un tackle
    tras un balón perdido con el equipo rival), todo se queda con el equipo donde tiene más números."""
    if _M:
        return _M[0]
    if not os.path.exists(DATA):
        return None
    M = json.load(open(DATA, encoding='utf-8'))
    fixed = 0
    for c in M['comps'].values():
        vol = {}
        for sec in ('of', 'df', 'kk'):
            for r in c[sec]:
                v = sum(abs(_num(x)) for x in r[2:])
                vol.setdefault(r[0], {}).setdefault(r[1], 0)
                vol[r[0]][r[1]] += v
        main = {pid: max(t, key=lambda k: (t[k], k)) for pid, t in vol.items() if len(t) > 1}
        if not main:
            continue
        for sec in ('of', 'df', 'kk'):
            rows = {}
            for r in c[sec]:
                if r[0] in main and r[1] != main[r[0]]:
                    r[1] = main[r[0]]
                    fixed += 1
                key = (r[0], r[1])
                if key in rows:   # dos renglones del mismo jugador y equipo: se suman
                    a = rows[key]
                    a[2:] = [(_num(x) + _num(y)) if (isinstance(x, (int, float)) or str(x).replace('.', '', 1).lstrip('-').isdigit()) else x for x, y in zip(a[2:], r[2:])]
                else:
                    rows[key] = r
            c[sec] = list(rows.values())
    M['_fixed'] = fixed
    _M.append(M)
    return M


AMB = []
LINK = {}
CUR = [9999]   # temporada actual (la pone attach): esa todavía no tiene página por temporada


def attach(P, current_year):
    """Liga cada jugador de MexFBA a un perfil de P y deja en p['mx'] sus temporadas anteriores. Devuelve cuántos perfiles recibieron datos."""
    M = load()
    if not M:
        return 0
    CUR[0] = current_year
    O, D, K = M['O'], M['D'], M['K']
    byteam = collections.defaultdict(list)
    for p in P:
        if p.get('url'):
            byteam[p['team']].append((p, set(toks(p['name']))))
    comps = sorted(M['comps'].values(), key=lambda c: c['info']['fechaI'], reverse=True)
    link = {}
    for c in comps:
        for sec in ('of', 'df', 'kk'):
            for r in c[sec]:
                pid = r[0]
                if pid in link:
                    continue
                code = TM.get(M['teams'].get(r[1], ''))
                if not code or pid not in M['P']:
                    continue
                t = set(toks(M['P'][pid][0]))
                cand = [x for x in byteam.get(code, []) if _fz(t, x[1])]
                if not cand:   # apellidos juntos, cortados o con guion
                    tl = toks(M['P'][pid][0])
                    cand = [x for x in byteam.get(code, []) if _loose(tl, toks(x[0]['name']))]
                    nu = str(M['P'][pid][1] or '').strip()
                    if len(cand) > 1:
                        cand = [x for x in cand if nu and str(x[0].get('n')) == nu]
                if not cand:   # mismo equipo y mismo número, apellido con otra ortografía («Goico» = Goyco, «Rois» = Roiz) y el mismo nombre o inicial
                    tl = toks(M['P'][pid][0])
                    nu = str(M['P'][pid][1] or '').strip()
                    al = MX_ALIAS.get((code, nu, M['P'][pid][0]))
                    if al:
                        cand = [x for x in byteam.get(code, []) if x[0]['name'] == al]
                    elif len(tl) >= 2 and nu:
                        def _same(x):
                            tp = toks(x[0]['name'])
                            if str(x[0].get('n')) != nu or not tp:
                                return False
                            f_ok = tl[0][0] == tp[0][0] or difflib.SequenceMatcher(None, tl[0], tp[0]).ratio() >= 0.6
                            return f_ok and any(difflib.SequenceMatcher(None, a, b).ratio() >= 0.75 for a in tl[1:] for b in tp[1:])
                        cand = [x for x in byteam.get(code, []) if _same(x)]
                if len(cand) > 1:
                    cand = [x for x in cand if t <= x[1]] or cand
                if len(cand) > 1:   # mismo primer nombre
                    f0 = toks(M['P'][pid][0])[:1]
                    cand = [x for x in cand if toks(x[0]['name'])[:1] == f0] or cand
                if len(cand) > 1:   # nombres repetidos en el equipo: el número decide
                    nu = str(M['P'][pid][1] or '').strip()
                    cand = [x for x in cand if nu and str(x[0].get('n')) == nu] or cand
                if len(cand) > 1:
                    AMB.append((M['P'][pid][0], M['P'][pid][1], code, [(x[0]['name'], x[0].get('n')) for x in cand]))
                if len(cand) == 1:
                    link[pid] = cand[0][0]
    LINK.clear()
    LINK.update(link)
    n = 0
    for c in comps:
        yr = int(c['info']['fechaI'][:4])
        if yr >= current_year:
            continue
        liga = '14G' if '14 Grandes' in c['name'] else 'NAC'
        rows = collections.defaultdict(dict)
        for sec, cols in (('of', O), ('df', D), ('kk', K)):
            for r in c[sec]:
                p = link.get(r[0])
                if p is None:
                    continue
                rows[id(p)]['p'] = p
                _tn = M['teams'].get(r[1], '')
                rows[id(p)]['team'] = TM.get(_tn) or TM_GONE.get(_tn, '')
                rows[id(p)][sec] = {k: _num(v) for k, v in zip(cols, r[2:])}
        for v in rows.values():
            p = v.pop('p')
            if not p.get('mx'):
                n += 1
            p.setdefault('mx', []).append((yr, liga, v.pop('team'), v))
    return n


def _pct(a, b):
    return f'{100 * a / b:.1f}' if b else '—'


def _avg(a, b):
    return f'{a / b:.1f}' if b else '—'


CATS = [
    ('Pase', 'of', lambda s: s.get('att', 0) > 0, ['CMP', 'ATT', 'CMP%', 'YDS', 'TD', 'INT'],
     lambda s: [s['comp'], s['att'], _pct(s['comp'], s['att']), s['yds'], s['tds'], s['int']]),
    ('Tierra', 'of', lambda s: s.get('attA', 0) > 0, ['ATT', 'YDS', 'PROM', 'TD'],
     lambda s: [s['attA'], s['ydsA'], _avg(s['ydsA'], s['attA']), s['tdsA']]),
    ('Recepción', 'of', lambda s: s.get('compR', 0) > 0, ['REC', 'OBJ', 'YDS', 'PROM', 'TD'],
     lambda s: [s['compR'], s['attR'], s['ydsR'], _avg(s['ydsR'], s['compR']), s['tdsR']]),
    ('Defensa', 'df', lambda s: any(s.get(k, 0) for k in ('tackle', 'assT', 'sack', 'int', 'pd', 'fumbleF', 'fumbleR')), ['TKL', 'SOLO', 'SACK', 'TFL', 'INT', 'PD', 'FF', 'FR'],
     lambda s: [s['tackle'] + s['assT'], s['tackle'], s['sack'] + s['assS'] / 2 if s['assS'] else s['sack'], s['tfl'], s['int'], s['pd'], s['fumbleF'], s['fumbleR']]),
    ('Regresos', 'of', lambda s: s.get('attS', 0) > 0, ['RET', 'YDS', 'PROM', 'TD'],
     lambda s: [s['attS'], s['ydsS'], _avg(s['ydsS'], s['attS']), s['tdS']]),
    ('Pateo', 'kk', lambda s: s.get('fg', 0) or s.get('pt', 0), ['FG', 'LARGO', 'PAT', 'PTS'],
     lambda s: [s['fg'], s['lg'], s['pt'], s['pts']]),
    ('Despejes', 'kk', lambda s: s.get('punt', 0) > 0, ['DESP', 'YDS', 'PROM', 'DENTRO 20'],
     lambda s: [s['punt'], s['yds'], _avg(s['yds'], s['punt']), s['inn']]),
]


def summary(st):
    """Una línea por temporada para la trayectoria."""
    of, df, kk = st.get('of') or {}, st.get('df') or {}, st.get('kk') or {}
    out = []
    if of.get('att'):
        out.append(f"{of['yds']:,} yds de pase, {of['tds']} TD")
    if of.get('attA', 0) >= 10 or (of.get('attA') and not out):
        out.append(f"{of['ydsA']:,} yds por tierra, {of['tdsA']} TD")
    if of.get('compR'):
        out.append(f"{of['compR']} rec., {of['ydsR']:,} yds, {of['tdsR']} TD")
    if df.get('tackle') or df.get('assT'):
        d = f"{df['tackle'] + df['assT']} tackles"
        sk = df.get('sack', 0) + (df.get('assS', 0) or 0) / 2   # igual que la tabla: los sacks compartidos cuentan medio
        if sk:
            d += f", {sk:g} sacks"
        if df.get('int'):
            d += f", {df['int']} INT"
        out.append(d)
    if kk.get('fg') or kk.get('pt'):
        out.append(f"{kk['fg']} FG, {kk['pts']} pts")
    elif kk.get('punt'):
        out.append(f"{kk['punt']} despejes")
    return ' · '.join(out[:2]).replace(',', ',') if out else ''


def current_rows(year):
    """Estadísticas MexFBA de la temporada `year` por perfil ligado (id(p) -> {liga, team, of/df/kk}). Solo para auditoría."""
    M = load()
    out = {}
    if not M:
        return out
    for c in M['comps'].values():
        if int(c['info']['fechaI'][:4]) != year:
            continue
        for sec, cols in (('of', M['O']), ('df', M['D']), ('kk', M['K'])):
            for r in c[sec]:
                p = LINK.get(r[0])
                if p is None:
                    out.setdefault('_sin', []).append([c['name'], M['teams'].get(r[1], ''), M['P'].get(r[0], ['?', ''])[:2], sec, {k: _num(v) for k, v in zip(cols, r[2:])}])
                    continue
                o = out.setdefault(id(p), {'liga': '14G' if '14 Grandes' in c['name'] else 'NAC', 'team': TM.get(M['teams'].get(r[1], ''), '')})
                o[sec] = {k: _num(v) for k, v in zip(cols, r[2:])}
    return out


def section(p, team_fn):
    """Tablas por categoría (una fila por temporada). team_fn(liga, clave) -> {'n','url','img'}."""
    mx = sorted(p.get('mx') or [], key=lambda x: x[0], reverse=True)
    if not mx:
        return ''
    out = ''
    for title, sec, has, heads, vals in CATS:
        rows = [(yr, liga, k, st[sec]) for yr, liga, k, st in mx if st.get(sec) and has(st[sec])]
        if not rows:
            continue
        trs = ''
        for yr, liga, k, s in rows:
            try:
                T = team_fn(liga, k)
                tm = (f'<img src="{T["img"]}" alt="{e(T["n"])}" title="{e(T["n"])}" width="22" height="22" style="vertical-align:-5px">' if T.get('img')
                      else f'<span style="font-size:var(--fs-12);color:var(--muted)">{e(T["n"])}</span>')
                su = (f'{T["url"]}{yr}/' if yr < CUR[0] else T['url']) if T.get('url', '').endswith('/') else ''
                if su and su != T['url'] and not os.path.exists(os.path.join(SITE_DIR, su.strip('/'), 'index.html')):
                    su = T['url']   # esa temporada no tiene página: a la del equipo
                if su:   # el escudo lleva a la página de esa temporada del equipo
                    tm = f'<a href="{su}" title="{e(T["n"])} {yr}">{tm}</a>'
                yl = f'<a href="{su}">{yr}</a>' if su else str(yr)
            except Exception:
                tm, yl = e(k), str(yr)
            trs += f'<tr><td>{yl}</td><td style="text-align:center">{tm}</td>' + ''.join(f'<td>{e(f"{v:,}" if isinstance(v, int) else (f"{v:g}" if isinstance(v, float) else v))}</td>' for v in vals(s)) + '</tr>'
        if len(rows) > 1:   # totales de carrera (con los datos de MexFBA): se suman las temporadas; el más largo es el máximo
            tot = {}
            for _, _, _, s in rows:
                for kk_, v in s.items():
                    if isinstance(v, (int, float)):
                        tot[kk_] = max(tot.get(kk_, 0), v) if kk_ == 'lg' else tot.get(kk_, 0) + v
            try:
                trs += '<tr style="font-weight:700;border-top:2px solid var(--line)"><td>Total</td><td></td>' + ''.join(f'<td>{e(f"{v:,}" if isinstance(v, int) else (f"{v:g}" if isinstance(v, float) else v))}</td>' for v in vals(tot)) + '</tr>'
            except Exception:
                pass
        out += (f'<h3 style="font-size:var(--fs-20);margin:14px 0 4px">{title}</h3><div class="tbl-box"><table class="qs"><thead><tr><th>Año</th><th>Eq.</th>'
                + ''.join(f'<th>{h}</th>' for h in heads) + f'</tr></thead><tbody>{trs}</tbody></table></div>')
    if not out:
        return ''
    yrs = sorted({x[0] for x in mx})
    rng = f'{yrs[0]}' if len(yrs) == 1 else f'{yrs[0]} a {yrs[-1]}'
    return (f'<h2 style="font-size:var(--fs-28);margin-top:22px">Estadísticas por temporada</h2><p class="gm-meta">Temporadas anteriores en la Liga Mayor ({rng}), '
            f'calculadas jugada por jugada por {FUENTE}. Incluyen todos los partidos que MexFBA tiene capturados.</p>' + out
            + f'<p class="note">Estadísticas {rng}: {FUENTE}. Pueden no coincidir con las cifras oficiales de la ONEFA.</p>')


def _name(M, pid):
    nm, nu, _ = M['P'].get(pid, ['?', '', ''])
    p = LINK.get(pid)
    if p is not None and p.get('url'):
        return f'<a href="{p["url"]}" style="color:inherit">{e(p["name"])}</a>'
    return f'<span data-mxp="{pid}">{e(nm)}</span>' + (f' <small style="color:var(--muted)">#{e(nu)}</small>' if nu else '')


TEAM_CATS = [
    ('Pase', 'of', lambda d: d['att'] > 0, lambda d: -d['yds'], 99, ['CMP', 'ATT', 'YDS', 'TD', 'INT'], lambda d: [d['comp'], d['att'], d['yds'], d['tds'], d['int']]),
    ('Tierra', 'of', lambda d: d['attA'] > 0, lambda d: -d['ydsA'], 6, ['ATT', 'YDS', 'PROM', 'TD'], lambda d: [d['attA'], d['ydsA'], _avg(d['ydsA'], d['attA']), d['tdsA']]),
    ('Recepción', 'of', lambda d: d['compR'] > 0, lambda d: -d['ydsR'], 6, ['REC', 'YDS', 'PROM', 'TD'], lambda d: [d['compR'], d['ydsR'], _avg(d['ydsR'], d['compR']), d['tdsR']]),
    ('Defensa', 'df', lambda d: d['tackle'] + d['assT'] > 0, lambda d: -(d['tackle'] + d['assT']), 8, ['TKL', 'SACK', 'TFL', 'INT', 'PD'],
     lambda d: [d['tackle'] + d['assT'], d['sack'], d['tfl'], d['int'], d['pd']]),
    ('Pateo', 'kk', lambda d: d['fg'] or d['pt'], lambda d: -d['pts'], 3, ['FG', 'LARGO', 'PAT', 'PTS'], lambda d: [d['fg'], d['lg'], d['pt'], d['pts']]),
]


def team_html(code, current_year):
    """Líderes del equipo por temporada (todas las de MexFBA anteriores a la actual), incluidos los que ya no tienen perfil."""
    M = load()
    if not M:
        return ''
    cols = {'of': M['O'], 'df': M['D'], 'kk': M['K']}
    blocks = []
    for c in sorted(M['comps'].values(), key=lambda c: c['info']['fechaI'], reverse=True):
        yr = int(c['info']['fechaI'][:4])
        if yr >= current_year:
            continue
        body = ''
        for title, sec, has, key, top, heads, vals in TEAM_CATS:
            rs = []
            for r in c[sec]:
                if TM.get(M['teams'].get(r[1], '')) != code:
                    continue
                d = {k: _num(v) for k, v in zip(cols[sec], r[2:])}
                if has(d):
                    rs.append((r[0], d))
            if not rs:
                continue
            rs.sort(key=lambda x: key(x[1]))
            trs = ''.join(f'<tr><td class="tm" style="text-align:left;white-space:normal;min-width:120px">{_name(M, pid)}</td>' + ''.join(f'<td>{e(f"{v:,}" if isinstance(v, int) else (f"{v:g}" if isinstance(v, float) else v))}</td>' for v in vals(d)) + '</tr>'
                          for pid, d in rs[:top])
            body += (f'<h3 style="font-size:var(--fs-16);margin:12px 0 4px">{title}</h3><div class="tbl-box"><table class="qs"><thead><tr><th style="text-align:left">Jugador</th>'
                     + ''.join(f'<th>{h}</th>' for h in heads) + f'</tr></thead><tbody>{trs}</tbody></table></div>')
        if body:
            blocks.append((yr, body))
    if not blocks:
        return ''
    out = ''.join(f'<details class="card" style="margin:8px 0"{" open" if i == 0 else ""}><summary style="cursor:pointer;font-weight:700;font-size:var(--fs-20)">Temporada {yr}</summary>{b}</details>'
                  for i, (yr, b) in enumerate(blocks))
    yrs = sorted(y for y, _ in blocks)
    rng = f'{yrs[0]}' if len(yrs) == 1 else f'{yrs[0]} a {yrs[-1]}'
    return (f'<!--MXH--><h2 id="historicas" style="font-size:var(--fs-28);margin-top:22px">Estadísticas por temporada</h2><p class="gm-meta">Líderes del equipo en cada temporada anterior ({rng}). '
            f'Los nombres con enlace tienen perfil en el sitio.</p>{out}<p class="note">Estadísticas {rng}: {FUENTE}, calculadas jugada por jugada. Pueden no coincidir con las cifras oficiales de la ONEFA.</p><!--/MXH-->')


def patch_teams(site, slugs, nslugs, current_year):
    n = 0
    for base, sl in (('equipos', slugs), ('nacional/equipos', nslugs)):
        for code, s in sl.items():
            fp = os.path.join(site, base, s, 'index.html')
            if not os.path.exists(fp):
                continue
            blk = team_html(code, current_year)
            if not blk:
                continue
            h = re.sub(r'<!--MXH-->.*?<!--/MXH-->', '', open(fp, encoding='utf-8').read(), flags=re.S)
            for mark in ('<h2 id="historia"', '<h2 style="font-size:var(--fs-28);margin-top:22px">Otros equipos', '</main>'):
                if mark in h:
                    h = h.replace(mark, blk + mark, 1)
                    n += 1
                    break
            open(fp, 'w', encoding='utf-8').write(h)
    return n


# ---------- Líderes por temporada (mismo componente de tarjetas con barra que /lideres/) ----------
LCATS = [('pase', 'Pase', 'Yardas de pase', 'of', lambda d: d['yds'], [('yds', 'YDS'), ('tds', 'TD')]),
         ('tierra', 'Tierra', 'Yardas por tierra', 'of', lambda d: d['ydsA'], [('ydsA', 'YDS'), ('tdsA', 'TD')]),
         ('recepcion', 'Recepción', 'Yardas por recepción', 'of', lambda d: d['ydsR'], [('ydsR', 'YDS'), ('compR', 'REC')]),
         ('tdrec', 'Recepción', 'Touchdowns por recepción', 'of', lambda d: d['tdsR'], [('tdsR', 'TD'), ('ydsR', 'YDS')]),
         ('tackles', 'Defensa', 'Tackles', 'df', lambda d: d['tackle'] + d['assT'], [('tkl', 'TAC'), ('tackle', 'SOLO')]),
         ('sacks', 'Defensa', 'Sacks', 'df', lambda d: d['sack'], [('sack', 'SACKS')]),
         ('int', 'Defensa', 'Intercepciones', 'df', lambda d: d['int'], [('int', 'INT'), ('pd', 'PD')]),
         ('puntos', 'Pateo', 'Puntos', 'kk', lambda d: d['pts'], [('pts', 'PTS'), ('fg', 'FG')]),
         ('regresos', 'Equipos especiales', 'Yardas de regreso', 'of', lambda d: d['ydsS'], [('ydsS', 'YDS'), ('tdS', 'TD')])]


def seasons(liga, current_year):
    M = load()
    if not M:
        return []
    return sorted({int(c['info']['fechaI'][:4]) for c in M['comps'].values() if (('14 Grandes' in c['name']) == (liga == '14G')) and c['of'] and int(c['info']['fechaI'][:4]) < current_year}, reverse=True)


def past_links(liga, current_year, here=None):
    base = '/lideres/' if liga == '14G' else '/nacional/lideres/'
    ys = seasons(liga, current_year)
    if not ys:
        return ''
    lk = [f'<a href="{base}">{current_year}</a>' if here else ''] + [(f'<b>{y}</b>' if y == here else f'<a href="{base}{y}/">{y}</a>') for y in ys]
    return '<p class="sub" style="margin-top:10px">Líderes de otras temporadas: ' + ' · '.join(x for x in lk if x) + f' · <a href="{base.replace("lideres", "records")}">Récords desde 2021 →</a> <span style="color:var(--muted)">(temporadas anteriores: {FUENTE})</span></p>'


def leaders_pages(G, css, JCSS, current_year):
    M = load()
    if not M:
        return []
    cols = {'of': M['O'], 'df': M['D'], 'kk': M['K']}
    out = []
    for c in M['comps'].values():
        yr = int(c['info']['fechaI'][:4])
        if yr >= current_year or not c['of']:
            continue
        liga = '14G' if '14 Grandes' in c['name'] else 'NAC'
        conf = '14 Grandes' if liga == '14G' else 'Conferencia Nacional'
        base = '/lideres/' if liga == '14G' else '/nacional/lideres/'
        body = ''
        OGR = []   # líder de pase, tierra y recepción para la imagen para compartir
        for cid, tag, t, sec, key, vcols in LCATS:
            rs = []
            for r in c[sec]:
                code = TM.get(M['teams'].get(r[1], ''))
                if not code:
                    continue
                d = {k: _num(v) for k, v in zip(cols[sec], r[2:])}
                if sec == 'df':
                    d['tkl'] = d['tackle'] + d['assT']
                v = key(d)
                if v and v > 0:
                    rs.append((r[0], code, d, v))
            rs.sort(key=lambda x: -x[3])
            if not rs:
                continue
            cut = rs[min(4, len(rs) - 1)][3]
            rr = [x for x in rs if x[3] >= cut][:8]
            mx = rr[0][3] or 1
            lis = ''
            for pid, code, d, v in rr:
                n_ = 1 + sum(1 for y in rr if y[3] > v)
                rk = ('T-' if sum(1 for y in rr if y[3] == v) > 1 else '') + str(n_)
                nm, nu, _ = M['P'].get(pid, ['?', '', ''])
                p = LINK.get(pid)
                who = f'<a href="{p["url"]}">{e(p["name"])}</a>' if p is not None and p.get('url') else f'<span data-mxp="{pid}">{e(nm)}</span>'
                tname = G.TEAMS.get(code, {}).get('n') if liga == '14G' and code in G.TEAMS else G.NFULL.get(code) or G.TEAMS.get(code, {}).get('n') or code
                img = f'/img/{code}.png' if code in G.TEAMS else f'/img/N_{code}.png'
                vals = ''.join(f'<div class="{"v2" if j else "v1"}"><b class="num">{(f"{d[k]:,}" if isinstance(d[k], int) else d[k])}</b><span>{e(lab)}</span></div>' for j, (k, lab) in enumerate(vcols))
                lis += (f'<li class="rk{" top" if n_ == 1 else ""}"><span class="rn">{rk}</span><img class="badge" src="{img}" alt="" width="36" height="36">'
                        f'<div class="who"><b>{who}</b><span class="loc">{("#" + e(nu) + " · ") if nu and nu != "0" else ""}{e(tname)}</span><span class="sbar"><i style="width:{round(v / mx * 100)}%"></i></span></div>'
                        f'<div class="vals">{vals}</div></li>')
            if cid in ('pase', 'tierra', 'recepcion') and rr:
                pid0, code0, d0, v0 = rr[0]
                p0 = LINK.get(pid0)
                OGR.append((t, p0, M['P'].get(pid0, ['?'])[0], code0, v0))
            body += f'<section class="lead" id="st-{cid}"><div class="lead-h"><h2 style="font-size:var(--fs-20);margin:0 0 8px">{e(t)}</h2><span class="tag2">{e(tag)}</span></div><ol class="ranks">{lis}</ol></section>'
        if not body:
            continue
        path = f'{base}{yr}/'
        crumbs = [('Inicio', '/')] + ([('Nacional', '/nacional/')] if liga == 'NAC' else []) + [('Líderes', base), (str(yr), None)]
        nav, ld = G.crumbs(crumbs)
        head = (nav + f'<h1 class="gm-h1">Líderes estadísticos {conf} {yr}</h1><p class="gm-meta">Liga Mayor ONEFA · {conf} · temporada {yr} · todos los partidos capturados por {FUENTE}, '
                f'que calcula las estadísticas jugada por jugada. Pueden no coincidir con las cifras oficiales de la ONEFA.</p>' + css
                + f'<div class="credit-top">Estadísticas {yr}: {FUENTE}.</div>')
        body = head + body + past_links(liga, current_year, here=yr)
        import ogcards as O
        rows = []
        for t, p0, nm0, code0, v0 in OGR:
            tn0 = G.TEAMS.get(code0, {}).get('n') if liga == '14G' and code0 in G.TEAMS else G.NFULL.get(code0) or G.TEAMS.get(code0, {}).get('n') or code0
            img0 = f'/img/{code0}.png' if code0 in G.TEAMS else f'/img/N_{code0}.png'
            rows.append(['', (O.avatar_of(p0['url']) if p0 and p0.get('url') else None) or img0, (p0 or {}).get('name') or nm0, f'{t} · {tn0}', f'{int(v0):,}'])
        og = O.section(path + 'og.png', '14' if liga == '14G' else 'nac', f'Líderes {yr}', f'{conf} · pase, tierra y recepción · MexFBA', rows)
        out.append((path, G.page(f'Líderes estadísticos {conf} ONEFA {yr}: pase, tierra, recepción y defensa | Liga Mayor Unofficial',
                                 f'Los líderes de la Liga Mayor ONEFA {yr} ({conf}) en yardas de pase, por tierra, recepción, tackles, sacks, intercepciones y puntos. Datos de MexFBA.', path, JCSS + body, [ld], og_img=og)))
    return out
