#!/usr/bin/env python3
"""Copia de las pestañas de las hojas (Liga Mayor y LFA) en build/data/hoja/*.csv, al inicio de cada publicación.

Para qué sirve:
  - probar cambios sin publicar: `python3 build/lfa.py --local build/data/hoja` (y los demás scripts con --local)
    arma el sitio igual que en línea, aunque la hoja no se pueda consultar desde donde se prueba;
  - tener el historial de cada dato en git (qué cambió en la hoja y cuándo).
Si una pestaña no responde, se queda la copia anterior. La pestaña de votos no se copia.
"""
import os, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'data', 'hoja')
sys.path.insert(0, HERE)

import generate as G   # noqa: E402

PUB_TABS = dict(G.GID)
PUB_TABS.update({'lideres': 1908116186, 'estrellas': 1355832789, 'nlideres': 1049818250,   # jugadores.py
                 'lfa_juegos': 702700001, 'lfa_equipos': 702700002,
                 'staff': 1700000002, 'omovs': 1700000001, 'config': 485698180})                                         # staff.py, movs_onefa.py                       # lfa.py (respaldo)
LFA_SHEET = '1NbdADvPx9mehvk-lrPc8s0jgdBpNHnpQispG9oXSX7g'
LFA_TABS = {'lfa_equipos': 'Equipos', 'lfa_juegos': 'Juegos', 'lfa_draft': 'Draft_2027', 'lfa_movs': 'Movimientos'}


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'ligamayorunofficial-build'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


# copia pública para la portada (/data/hoja/): si Google Sheets tarda más de 1.5 s o falla, la portada usa esta copia
PUBLIC = {'juegos', 'anotaciones', 'lesiones', 'config', 'lideres', 'canales', 'njuegos', 'ntabla'}
SITE_OUT = os.path.join(HERE, '..', 'site', 'data', 'hoja')


def save(name, txt):
    if not txt or '<html' in txt[:300].lower():
        return False
    fps = [os.path.join(OUT, name + '.csv')] + ([os.path.join(SITE_OUT, name + '.csv')] if name in PUBLIC else [])
    for fp in fps:
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        old = open(fp, encoding='utf-8').read() if os.path.exists(fp) else None
        if old != txt:
            open(fp, 'w', encoding='utf-8', newline='').write(txt)
    return True


def main():
    os.makedirs(OUT, exist_ok=True)
    ok, fail = [], []
    for name, gid in sorted(PUB_TABS.items()):
        try:
            (ok if save(name, get(G.PUB.format(gid))) else fail).append(name)
        except Exception:
            fail.append(name)
    gviz = 'https://docs.google.com/spreadsheets/d/' + LFA_SHEET + '/gviz/tq?tqx=out:csv&headers=1&sheet='
    for name, tab in LFA_TABS.items():   # la hoja propia de la LFA manda sobre el respaldo
        try:
            (ok if save(name, get(gviz + urllib.parse.quote(tab))) else fail).append(name)
        except Exception:
            fail.append(name)
    print(f'snapshot: {len(ok)} pestañas copiadas en build/data/hoja/' + (f'; sin respuesta (se queda la copia anterior): {", ".join(sorted(set(fail)))}' if fail else ''))


if __name__ == '__main__':
    main()
