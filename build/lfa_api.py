"""Conector con las estadísticas oficiales de la LFA (stats.lfa.mx, API pública /wp-json/lfa/v1).

Uso:  python3 build/lfa_api.py <temporada> [salida.json]
Guarda calendario, tabla y, por cada partido con estado (en juego o final), el marcador y las
estadísticas por jugador. Los partidos FINAL ya guardados no se vuelven a pedir (caché), así que
correrlo cada pocos minutos en día de partido es barato. Si la API no responde, deja la caché como estaba.
"""
import json, os, sys, time, urllib.request, urllib.error

BASE = 'https://stats.lfa.mx/wp-json/lfa/v1/'
BOX = ['game-team-stats', 'game-passing', 'game-rushing', 'game-receiving', 'game-defense', 'game-kicking']
OPC = ['game-returns']   # la LFA a veces responde error 500 aquí: si falla, se omite
HERE = os.path.dirname(os.path.abspath(__file__))


def get(path, tries=3):
    req = urllib.request.Request(BASE + path, headers={'User-Agent': 'LigaMayorUnofficial/1.0 (+https://ligamayorunofficial.com)', 'Accept': 'application/json'})
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except (urllib.error.URLError, TimeoutError, ValueError) as ex:
            last = ex
            time.sleep(2 * (i + 1))
    raise RuntimeError(f'{path}: {last}')


def main(season, out=None):
    season = str(season)
    out = out or os.path.join(HERE, 'data', f'lfa_api_{season}.json')
    old = {}
    if os.path.exists(out):
        try:
            old = json.load(open(out, encoding='utf-8'))
        except ValueError:
            old = {}
    try:
        games = [g for g in get('games') if str(g.get('season')) == season and g.get('home_team_abbr') and g.get('away_team_abbr')]
    except RuntimeError as ex:
        print('LFA API sin respuesta, se queda la caché:', ex)
        return 1
    try:
        standings = get(f'standings?season={season}')
    except RuntimeError:
        standings = old.get('standings')
    box = old.get('box', {})
    pedidos = 0
    for g in games:
        gid, st = str(g['game_id']), (g.get('status') or '').upper()
        if not st:                      # aún no empieza
            continue
        if st == 'FINAL' and box.get(gid, {}).get('_status') == 'FINAL':
            continue                    # ya guardado
        b = {'_status': st, '_t': int(time.time())}
        try:
            for ep in BOX:
                b[ep] = get(f'{ep}?game_id={gid}')
            for ep in OPC:
                try:
                    b[ep] = get(f'{ep}?game_id={gid}', tries=1)
                except RuntimeError:
                    pass
        except RuntimeError as ex:
            print('partido', gid, 'sin estadísticas:', ex)
            continue
        prev = box.get(gid)
        if prev and {k: v for k, v in prev.items() if k != '_t'} == {k: v for k, v in b.items() if k != '_t'}:
            continue
        box[gid] = b
        pedidos += 1
    data = {'season': season, 'fuente': 'stats.lfa.mx', 'actualizado': int(time.time()), 'games': games, 'standings': standings, 'box': box}
    sin_t = lambda x: {k: v for k, v in x.items() if k != 'actualizado'}
    if old and sin_t(old) == sin_t(data):
        print(f'LFA API {season}: sin cambios ({len(games)} partidos)')
        return 0
    if os.path.dirname(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + '.tmp'
    json.dump(data, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, out)
    print(f'LFA API {season}: {len(games)} partidos, {sum(1 for g in games if g.get("status"))} con estado, {pedidos} pedidos nuevos, {len(box)} en caché')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '2027', sys.argv[2] if len(sys.argv) > 2 else None))
