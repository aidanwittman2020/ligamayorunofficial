#!/usr/bin/env python3
"""Movimientos de la ONEFA desde la hoja (pestaña Movimientos_ONEFA de «Liga Mayor Unofficial · Datos»).

Escribe build/data/movimientos_onefa.json, que leen /movimientos/, los perfiles de jugadores, las fichas de coaches
y la portada. Así se capturan en la hoja igual que los de la LFA y todo lo relacionado se actualiza solo.
Si la hoja no responde o la pestaña viene vacía, se queda el JSON como estaba.

Uso: python3 build/movs_onefa.py [--local CARPETA_CSV]
"""
import csv, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate as G   # noqa: E402

GID = 1700000001
OUT = os.path.join(HERE, 'data', 'movimientos_onefa.json')
COLS = {'fecha': 'fecha', 'tipo': 'tipo', 'nombre': 'nombre', 'cargo o posicion': 'cargo', 'liga de': 'liga_de', 'de': 'de',
        'cargo de': 'de_cargo', 'liga a': 'liga_a', 'a': 'a', 'cargo a': 'a_cargo', 'detalle': 'detalle', 'fuente': 'fuente',
        'link': 'link', 'perfil': 'url', 'sin perfil': 'sin_perfil', 'imagen para compartir': 'og'}
SI = {'si', 'sí', 'x', 'true', '1'}


def fecha_iso(f):
    f = (f or '').strip()
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', f)
    return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}' if m else f[:10]


def leer(local=None):
    G.GID['omovs'] = GID
    txt = G.fetch('omovs', local)
    R = [r for r in csv.reader(io.StringIO(txt)) if any(x.strip() for x in r)]
    if not R or G.norm(R[0][0]).strip() != 'fecha':
        return None
    H = [COLS.get(G.norm(h).strip()) for h in R[0]]
    movs = []
    for r in R[1:]:
        m = {}
        for k, v in zip(H, r):
            v = v.strip()
            if not k or not v:
                continue
            if k in ('sin_perfil', 'og'):
                if G.norm(v) in SI:
                    m[k] = True
            else:
                m[k] = fecha_iso(v) if k == 'fecha' else v.upper() if k == 'tipo' else v
        if m.get('nombre') and m.get('tipo'):
            movs.append(m)
    return movs


def main():
    local = sys.argv[sys.argv.index('--local') + 1] if '--local' in sys.argv else None
    try:
        movs = leer(local)
    except Exception as ex:
        print('movs_onefa: no se pudo leer la pestaña Movimientos_ONEFA; se queda el JSON.', ex)
        return
    if not movs:
        print('movs_onefa: la pestaña Movimientos_ONEFA vino vacía o sin encabezado; se queda el JSON.')
        return
    d = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    nuevo = {'_nota': d.get('_nota', ''), 'movs': movs}
    if nuevo != d:
        json.dump(nuevo, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'movs_onefa: {len(movs)} movimientos desde la hoja' + ('' if nuevo != d else ' (sin cambios)'))


if __name__ == '__main__':
    main()
