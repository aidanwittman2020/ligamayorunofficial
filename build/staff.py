#!/usr/bin/env python3
"""Cuerpos técnicos desde la hoja (pestaña Staff de «Liga Mayor Unofficial · Datos»): Liga · Equipo · Nombre · Cargo.

Antes vivían escritos a mano dentro de site/index.html (INFO de los 14 Grandes) y site/nacional/index.html (STAFF de la
Nacional). Este paso los reescribe desde la hoja antes de generar el sitio, así un cambio de coach se captura una vez
y llega a la página del equipo, a la ficha del coach, a los partidos y a la portada.
14 Grandes: todo el staff, en el orden de la hoja. Nacional: el head coach (la Nacional no publica coordinadores).
Si la hoja no responde o la pestaña viene vacía, no se toca nada.

Uso: python3 build/staff.py [--local CARPETA_CSV]   (antes de generate.py)
"""
import csv, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate as G   # noqa: E402

GID = 1700000002


def leer(local=None):
    G.GID['staff'] = GID
    R = [r for r in csv.reader(io.StringIO(G.fetch('staff', local))) if any(x.strip() for x in r)]
    if not R or [G.norm(x).strip() for x in R[0][:4]] != ['liga', 'equipo', 'nombre', 'cargo']:
        return None
    S = {}
    for r in R[1:]:
        r = (r + ['', '', '', ''])[:4]
        liga, k, nm, cargo = (x.strip() for x in r)
        if liga and k and nm:
            S.setdefault((liga.upper(), k.upper()), []).append([nm, cargo])
    return S


def main():
    local = sys.argv[sys.argv.index('--local') + 1] if '--local' in sys.argv else None
    try:
        S = leer(local)
    except Exception as ex:
        print('staff: no se pudo leer la pestaña Staff; no se cambia nada.', ex)
        return
    if not S:
        print('staff: la pestaña Staff vino vacía o sin encabezado; no se cambia nada.')
        return
    n = 0
    fp = os.path.join(G.SITE, 'index.html')
    s = open(fp, encoding='utf-8').read()
    I = json.loads(re.search(r'(?:const|let) INFO=(\{.*?\});', s, re.S).group(1))
    s2 = s
    for k, v in I.items():
        new = S.get(('14G', k))
        if new and new != v[3]:
            s2 = s2.replace(json.dumps(v[3], ensure_ascii=False), json.dumps(new, ensure_ascii=False), 1)
            n += 1
    if s2 != s:
        open(fp, 'w', encoding='utf-8').write(s2)
    fp = os.path.join(G.SITE, 'nacional', 'index.html')
    h = open(fp, encoding='utf-8').read()
    m = re.search(r'const STAFF=\{(.*?)\};', h, re.S)
    blk = m.group(1) if m else ''
    blk2 = blk
    for (liga, k), L in S.items():
        if liga != 'NAC':
            continue
        hc = next((nm for nm, c in L if G.norm(c).startswith('head coach')), L[0][0]).replace("'", '’')
        nb = re.sub(r"(\b" + k + r":\[')([^']*)(')", lambda x: x.group(1) + hc + x.group(3), blk2, count=1)
        if nb != blk2:
            blk2, n = nb, n + 1
    if m and blk2 != blk:
        open(fp, 'w', encoding='utf-8').write(h[:m.start(1)] + blk2 + h[m.end(1):])
    print(f'staff: {sum(len(v) for v in S.values())} renglones de la hoja; {n} equipos con cambios')


if __name__ == '__main__':
    main()
