"""Convierte la descarga de stats.lfa.mx (data/lfa_api_<temporada>.json, ver lfa_api.py) a los mismos archivos de
texto que usa el sitio: data/lfa_stats_<t>.txt, data/lfa_stats_<t>_regular.txt y data/lfa_partidos_<t>.txt.

Uso: python3 build/lfa_api_txt.py <temporada> [carpeta_salida]
Semanas 92 = semifinal y 93 = Tazón México (así las numera la LFA); el resto es temporada regular.
"""
import json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PLAYOFF_WEEKS = {'91', '92', '93'}


def n(x):
    try:
        return float(x) if '.' in str(x) else int(x)
    except (TypeError, ValueError):
        return 0


def f(x):
    """Número como lo escribe la LFA (enteros sin decimales; medias capturas con .1)."""
    return str(int(x)) if float(x) == int(x) else str(round(x, 1))


CAT = [('game-passing', 'P'), ('game-rushing', 'R'), ('game-receiving', 'C'), ('game-defense', 'D'), ('game-kicking', 'K')]


def suma(box, gids, fecha=lambda gid: gid):
    P = defaultdict(lambda: {'g': set(), 'P': [0] * 7, 'R': [0] * 4, 'C': [0] * 5, 'D': [0] * 8, 'K': [0] * 5, 'has': set(), 'info': None, 'ord': None})
    for gid in sorted(gids, key=fecha):
        b = box.get(gid) or {}
        for ep, cat in CAT:
            for r in b.get(ep) or []:
                pid = str(r['player_id']); p = P[pid]; p['g'].add(gid); p['has'].add(cat)
                if p['ord'] is None:
                    p['ord'] = (r.get('team_abbr'), n(r.get('jersey')))
                if not p['info'] or (not p['info'][0] and r.get('display_name')):   # datos de su primer partido (los de 2026702-703 vienen revueltos)
                    p['info'] = (' '.join((r.get('display_name') or '').split()), r.get('team_abbr') or '', str(r.get('jersey') or ''), (r.get('position') or '').replace(', ', ','))
                v = p[cat]
                if cat == 'P':
                    for i, k in enumerate(['passing_comp', 'passing_att', 'passing_yards', 'passing_td', 'passing_int']):
                        v[i] += n(r.get(k))
                    v[5] = max(v[5], n(r.get('passing_long'))); v[6] += n(r.get('sacks_taken'))
                elif cat == 'R':
                    for i, k in enumerate(['rushing_att', 'rushing_yards', 'rushing_td']):
                        v[i] += n(r.get(k))
                    v[3] = max(v[3], n(r.get('rushing_long')))
                elif cat == 'C':
                    for i, k in enumerate(['receiving_targets', 'receptions', 'receiving_yards', 'receiving_td']):
                        v[i] += n(r.get(k))
                    v[4] = max(v[4], n(r.get('receiving_long')))
                elif cat == 'D':
                    for i, k in enumerate(['tackles', 'assisted_tackles', 'def_sacks', 'tackles_for_loss', 'interceptions', 'passes_defended', 'forced_fumbles', 'fumble_recoveries']):
                        v[i] += n(r.get(k))
                else:
                    for i, k in enumerate(['xp_made', 'xp_att', 'fg_made', 'fg_att']):
                        v[i] += n(r.get(k))
                    v[4] = max(v[4], n(r.get('fg_long')))
    return P


def cats_txt(p):
    out = []
    for c in 'PRCDK':
        if c in p['has'] and any(p[c]):
            out.append(c + ':' + ','.join(f(x) for x in p[c]))
    return out


def main(season, outdir=None):
    season = str(season)
    outdir = outdir or os.path.join(HERE, 'data')
    d = json.load(open(os.path.join(HERE, 'data', f'lfa_api_{season}.json'), encoding='utf-8'))
    box = d.get('box', {})
    if not box:
        print(f'LFA {season}: todavía no hay partidos con estadísticas; no se escriben archivos')
        return
    games = {str(g['game_id']): g for g in d['games']}
    con = [gid for gid in box if gid in games]
    reg = [gid for gid in con if str(games[gid].get('week')) not in PLAYOFF_WEEKS]
    fe = lambda gid: (games[gid].get('game_date') or '', gid)
    A = suma(box, con, fe)
    R = suma(box, reg, fe)
    keys = sorted(A, key=lambda k: (A[k]['ord'][0] or '', A[k]['ord'][1], int(k) if k.isdigit() else 0))
    L = [f'# Estadísticas individuales LFA {season} (temporada regular + playoffs), sumadas de las estadísticas por partido de stats.lfa.mx (API /wp-json/lfa/v1/game-*).',
         '# id|nombre|equipo|número|posición|JJ|P:comp,int,yds,td,int,larga,capturas|R:acarreos,yds,td,larga|C:objetivos,rec,yds,td,larga|D:tackles,asistidas,sacks,tfl,int,pd,ff,fr|K:xpm,xpa,fgm,fga,larga']
    for k in keys:
        p = A[k]; nm, eq, num, pos = p['info']
        L.append('|'.join([k, nm, eq, num, pos, str(len(p['g']))] + cats_txt(p)))
    L += ['#GAMES', '# id|semana (92 semifinal, 93 Tazón México)|fecha|visita|pts|local|pts|estadio|transmisión']
    for g in sorted(d['games'], key=lambda g: (g.get('game_date') or '', g['game_id'])):
        if (g.get('status') or '').upper() != 'FINAL':
            continue
        tv = ' / '.join(s['name'] for s in (g.get('stream_logos') or []) if s.get('name'))
        L.append('|'.join([str(g['game_id']), str(g['week']), (g.get('game_date') or '')[:10], g['away_team_abbr'], str(g.get('away_score') or 0),
                           g['home_team_abbr'], str(g.get('home_score') or 0), g.get('venue') or '', tv]))
    open(os.path.join(outdir, f'lfa_stats_{season}.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    L = [f'# Estadísticas individuales LFA {season}, SOLO temporada regular (sin semifinales ni Tazón México), sumadas de stats.lfa.mx (API /wp-json/lfa/v1/game-*).',
         f'# id|JJ|P:...|R:...|C:...|D:...|K:...  (mismas columnas que lfa_stats_{season}.txt; nombre y equipo salen de ese archivo por id)']
    for k in sorted(R, key=lambda k: (R[k]['ord'][0] or '', R[k]['ord'][1], int(k) if k.isdigit() else 0)):
        L.append('|'.join([k, str(len(R[k]['g']))] + cats_txt(R[k])))
    open(os.path.join(outdir, f'lfa_stats_{season}_regular.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    # por partido
    L = [f'# Estadísticas por partido LFA {season} (stats.lfa.mx, API game-team-stats y game-passing/rushing/receiving/defense).',
         '# id|local|yds totales,pase,tierra,jugadas,primeros downs (por pase + por tierra; la columna «primeros y 10» de la LFA cuenta cada primera y 10, también al inicio de cada serie),balones perdidos,castigos,yds castigo|visita|(igual)|EQUIPO:P,id,comp,int,yds,td,int;R,id,acarreos,yds,td;C,id,rec,yds,td;D,id,tackles,sacks,int|EQUIPO:(igual)']
    sin = [gid for gid, g in sorted(games.items()) if (g.get('status') or '').upper() == 'FINAL' and not (box.get(gid) or {}).get('game-passing')]
    L.append('# La LFA no publica marcador por cuarto.' + (f' {" y ".join(sin)}: sin estadísticas publicadas.' if sin else ''))
    for gid in sorted(con, key=lambda x: (games[x].get('game_date') or '', x)):
        b = box[gid]; g = games[gid]
        S = {s['stat']: s for s in b['game-team-stats'].get('stats', [])}
        def tm(side, ab):
            fd = sum(n(r.get('passing_first_downs')) for r in b.get('game-passing') or [] if r.get('team_abbr') == ab) + \
                 sum(n(r.get('rush_first_downs')) for r in b.get('game-rushing') or [] if r.get('team_abbr') == ab)
            v = lambda k: n((S.get(k) or {}).get(side))
            return ','.join(f(x) for x in [v('total_yards'), v('passing_yards'), v('rushing_yards'), v('plays'), fd, v('turnovers'), v('penalties'), v('penalty_yards')])
        def lid(ab):
            o = ['', '', '', '']
            ps = [r for r in b.get('game-passing') or [] if r.get('team_abbr') == ab]
            if ps:
                r = max(ps, key=lambda r: n(r['passing_yards'])); o.__setitem__(0, 'P,' + ','.join([str(r['player_id'])] + [f(n(r[k])) for k in ['passing_comp', 'passing_att', 'passing_yards', 'passing_td', 'passing_int']]))
            rs = [r for r in b.get('game-rushing') or [] if r.get('team_abbr') == ab]
            if rs:
                r = max(rs, key=lambda r: n(r['rushing_yards'])); o.__setitem__(1, 'R,' + ','.join([str(r['player_id'])] + [f(n(r[k])) for k in ['rushing_att', 'rushing_yards', 'rushing_td']]))
            cs = [r for r in b.get('game-receiving') or [] if r.get('team_abbr') == ab]
            if cs:
                r = max(cs, key=lambda r: n(r['receiving_yards'])); o.__setitem__(2, 'C,' + ','.join([str(r['player_id'])] + [f(n(r[k])) for k in ['receptions', 'receiving_yards', 'receiving_td']]))
            ds = [r for r in b.get('game-defense') or [] if r.get('team_abbr') == ab]
            if ds:
                r = max(ds, key=lambda r: n(r['tackles']) + n(r['assisted_tackles']))
                o.__setitem__(3, 'D,' + ','.join([str(r['player_id']), f(n(r['tackles']) + n(r['assisted_tackles'])), str(float(n(r['def_sacks']))), f(n(r['interceptions']))]))
            return ab + ':' + ';'.join(o)
        h, a = g['home_team_abbr'], g['away_team_abbr']
        L.append('|'.join([gid, h, tm('home', h), a, tm('away', a), lid(a), lid(h)]))
    open(os.path.join(outdir, f'lfa_partidos_{season}.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(f'LFA {season}: {len(A)} jugadores, {len(con)} partidos con estadísticas')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '2027', sys.argv[2] if len(sys.argv) > 2 else None)
