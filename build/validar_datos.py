#!/usr/bin/env python3
"""Revisa que el mismo dato diga lo mismo en todas las páginas (corre al final de cada publicación, después de layout.py).

No detiene la publicación: escribe build/data/validacion.txt y lo resume en el registro, para corregir la fuente
(la hoja o el JSON) y no la página. Cada regla nació de un error real:

  1. movimiento LFA      el perfil refleja su último movimiento (equipo de destino, «Renovó», salida de la LFA)
  2. medidas             estatura y peso de Movimientos aparecen en el perfil
  3. movimiento ONEFA    transferencias y salidas aparecen en el perfil o en la ficha del coach
  4. líderes sin enlace  un nombre en tablas de líderes cuyo perfil sí existe
  5. texto vencido       frases que ya no aplican (p. ej. «rumbo al Draft» con el Draft hecho)
  6. formato             nacionalidad escrita distinto al estándar («mexico»)
  7. créditos            páginas de la LFA con el crédito de la ONEFA en el pie
  8. récord              el récord G-P de cada equipo es el mismo en la tabla y en su página
  9. roster              número y nombre del roster coinciden con el perfil del jugador
 10. dorsal/medidas      si el movimiento y el roster oficial no coinciden, el perfil muestra los dos con su fuente

Uso: python3 build/validar_datos.py
"""
import glob, html, json, os, re, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, '..', 'site')
DATA = os.path.join(HERE, 'data')
OUT = os.path.join(DATA, 'validacion.txt')

VENCIDAS = [r'rumbo al Draft', r'declarados al Draft LFA 2027', r'se celebrará el Draft', r'próximo Draft LFA 2027', r'Draft LFA 2027 será']


def norm(s):
    s = unicodedata.normalize('NFD', (s or '').lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')


def toks(s):
    return {t for t in re.split(r'[^a-z]+', norm(s)) if len(t) > 2 and t not in ('jr', 'sr', 'iii', 'del', 'las', 'los')}


def text(h):
    h = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', h, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h)))


def page(url):
    fp = os.path.join(SITE, url.strip('/'), 'index.html')
    return open(fp, encoding='utf-8').read() if os.path.exists(fp) else None


def load(name, default):
    fp = os.path.join(DATA, name)
    try:
        return json.load(open(fp, encoding='utf-8'))
    except (OSError, ValueError):
        return default


def main():
    P = []   # (regla, página, detalle)
    teams = {}
    for fp in glob.glob(os.path.join(SITE, 'lfa', 'equipos', '*', 'index.html')):
        m = re.search(r'<h1[^>]*>([^<]+)</h1>', open(fp, encoding='utf-8').read())
        k = re.search(r'/img/lfa/([A-Z]{3})\.png', open(fp, encoding='utf-8').read())
        if m and k:
            teams[k.group(1)] = html.unescape(m.group(1)).strip()
    ids = load('ids_lfa.json', {})
    by_name = {}
    for v in ids.values():
        by_name.setdefault(frozenset(toks(v.get('name', ''))), set()).add(v['url'])

    # 1-2. movimientos LFA contra el perfil
    # roster oficial de la LFA (temporada pasada): número y estatura por perfil y por nombre
    ROSTER = {}
    _rp = os.path.join(DATA, 'lfa_rosters_%s.txt' % (json.load(open(os.path.join(DATA, 'temporada.json'))).get('lfa', 2027) - 1))
    if os.path.exists(_rp):
        for l in open(_rp, encoding='utf-8'):
            c = l.rstrip('\n').split('|')
            if len(c) >= 5 and c[1] and not c[0].startswith('#'):
                r = {'n': re.sub(r'\D', '', c[0]), 'h': c[3] if re.fullmatch(r'\d\.\d+', c[3] or '') else ''}
                ROSTER[frozenset(toks(c[1]))] = r
                for u in by_name.get(frozenset(toks(c[1]))) or ():
                    ROSTER[u] = r
    for mv in load('lfa_movs.json', []):
        url = mv.get('url')
        if not url:
            u = by_name.get(frozenset(toks(mv.get('jugador', ''))))
            url = next(iter(u)) if u and len(u) == 1 else None
        h = page(url) if url else None
        if not h:
            continue
        t, ti = text(h), re.search(r'<title>([^<]*)', h).group(1)
        a, de, tipo = (mv.get('a') or '').strip().upper(), (mv.get('de') or '').strip().upper(), norm(mv.get('tipo', ''))
        if a in teams and a != de and html.unescape(teams[a]) not in html.unescape(ti):
            P.append(('movimiento LFA', url, f'{mv.get("jugador")}: {mv.get("tipo")} a {teams[a]}, pero el título dice «{html.unescape(ti)}»'))
        if tipo.startswith('renov') and 'Firmó con' in t and 'Renovó' not in t:
            P.append(('movimiento LFA', url, f'{mv.get("jugador")}: es renovación y el perfil dice «Firmó con»'))
        if a and a not in teams and de in teams and 'ex ' not in html.unescape(ti):
            P.append(('movimiento LFA', url, f'{mv.get("jugador")}: salió de la LFA ({mv.get("a")}) y el título no lo dice'))
        if (mv.get('estatura') or '').strip() and re.search(r'— Estatura', t):
            P.append(('medidas', url, f'{mv.get("jugador")}: Movimientos tiene {mv.get("estatura")} y el perfil no'))
        # estatura o dorsal distinto entre el movimiento y el roster oficial: el perfil tiene que mostrar los dos con su fuente
        ro = ROSTER.get(url) or ROSTER.get(frozenset(toks(mv.get('jugador', ''))))
        if ro:
            hm = (mv.get('estatura') or '').replace('m', '').strip()
            if hm and ro['h'] and abs(float(hm) - float(ro['h'])) >= 0.01 and not (hm + ' m' in t and ro['h'] + ' m' in t):
                P.append(('medidas', url, f'{mv.get("jugador")}: Movimientos dice {hm} m y el roster oficial {ro["h"]} m; el perfil no muestra las dos'))
            nm = re.sub(r'\D', '', mv.get('numero') or '')
            if nm and ro['n'] and nm != ro['n'] and not ('#' + nm in t and '#' + ro['n'] in t):
                P.append(('dorsal', url, f'{mv.get("jugador")}: Movimientos dice #{nm} y el roster oficial #{ro["n"]}; el perfil no muestra los dos'))

    # 3. movimientos ONEFA
    for mv in load('movimientos_onefa.json', {}).get('movs', []):
        url, tipo = mv.get('url') or '', norm(mv.get('tipo', ''))
        h = page(url) if url else None
        if not h:
            continue
        if url.startswith('/coaches/') and tipo == 'salida' and 'ex head coach' not in h:
            P.append(('movimiento ONEFA', url, f'{mv.get("nombre")}: salida anunciada y su ficha no dice «ex head coach»'))
        if url.startswith('/jugadores/') and tipo in ('transferencia', 'salida') and mv.get('fecha', '')[:4] and not re.search(r'>\s*20\d\d · ' + tipo.capitalize(), h) and tipo.capitalize() not in text(h):
            P.append(('movimiento ONEFA', url, f'{mv.get("nombre")}: {mv.get("tipo")} sin reflejar en el perfil'))

    # 4. líderes sin enlace con perfil existente
    perfiles = {frozenset(toks(v.get('name', ''))): v['url'] for v in ids.values()}
    for v in load('ids_jugadores.json', {}).values() if isinstance(load('ids_jugadores.json', {}), dict) else []:
        if isinstance(v, dict) and v.get('url'):
            perfiles.setdefault(frozenset(toks(v.get('name', ''))), v['url'])
    for u in ('/lfa/lideres/', '/lfa/estadisticas/', '/lfa/', '/lideres/', '/nacional/lideres/', '/estadisticas/'):
        h = page(u)
        if not h:
            continue
        for nm in set(re.findall(r'(?:<span>|<b>)([A-ZÁÉÍÓÚÑ][^<>]{5,60}?)(?:<small|</b>)', h)):
            if f'>{nm}</a>' in h:
                continue
            hit = perfiles.get(frozenset(toks(nm)))
            if hit and len(toks(nm)) >= 2:
                P.append(('líder sin enlace', u, f'«{html.unescape(nm)}» tiene perfil en {hit} y aquí no lleva enlace'))

    # 5-7. textos vencidos, formato, créditos
    draft_hecho = bool(load('draft_2027_resultados.json', {}).get('picks'))
    for fp in glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True):
        rel = '/' + os.path.relpath(os.path.dirname(fp), SITE).replace(os.sep, '/').strip('.') + '/'
        rel = rel.replace('//', '/')
        h = open(fp, encoding='utf-8').read()
        if draft_hecho and not re.match(r'/(historia|20\d\d)/', rel):
            t_ = None
            for pat in VENCIDAS:
                if re.search(pat, h):
                    t_ = t_ or text(h)
                    for m in re.finditer(pat, t_):   # se vale como archivo: «Antes del Draft: …», «Archivo: …»
                        if not re.search(r'(Antes del Draft|Archivo|antes del Draft|como estaba)', t_[max(0, m.start() - 400):m.start()]):
                            P.append(('texto vencido', rel, f'dice «{pat}» y el Draft ya se hizo'))
                            break
        if re.search(r'<b>(mexico|usa|can|estados unidos)</b>\s*<span>Nacionalidad', h):
            P.append(('formato', rel, 'nacionalidad en minúsculas o abreviada'))
        if (rel.startswith('/lfa/') or 'content="lfa"' in h) and 'FBA Stats). <a href="/historia/">' in h:
            P.append(('créditos', rel, 'página de la LFA con el crédito de la ONEFA en el pie'))

    # 8. récord: tabla de posiciones contra la página de cada equipo (14 Grandes, Nacional y LFA)
    for tabla in ('/tabla/', '/nacional/tabla/', '/lfa/tabla/'):
        h = page(tabla)
        if not h:
            continue
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>', h, re.S):
            a_ = re.search(r'href="(/(?:nacional/|lfa/)?equipos/[^"/]+/)"', row)
            rec = re.search(r'class="rec">(\d+-\d+)', row)
            if not (a_ and rec):
                continue
            t = page(a_.group(1))
            got = re.search(r'<b>(\d+-\d+)</b><span>Récord', t or '')
            if t and got and got.group(1) != rec.group(1):
                P.append(('récord', a_.group(1), f'la tabla dice {rec.group(1)} y la página del equipo {got.group(1)}'))

    # 9. roster contra perfil (número y nombre)
    for fp in glob.glob(os.path.join(SITE, 'equipos', '*', 'roster', 'index.html')) + glob.glob(os.path.join(SITE, 'nacional', 'equipos', '*', 'roster', 'index.html')):
        h = open(fp, encoding='utf-8').read()
        rel = '/' + os.path.relpath(os.path.dirname(fp), SITE).replace(os.sep, '/') + '/'
        for num, u, name in re.findall(r'<tr><td class="pos num">([^<]*)</td><td class="team"><a href="([^"]+)">([^<]*)</a>', h):
            ph = page(u)
            if not ph:
                P.append(('roster', rel, f'{html.unescape(name)}: el enlace {u} no tiene perfil'))
                continue
            mn = re.search(r'<div class="num">#(\d+)</div>', ph)
            if num and (not mn or mn.group(1) != num):
                P.append(('roster', u, f'{html.unescape(name)}: el roster dice #{num} y el perfil {"#" + mn.group(1) if mn else "sin número"}'))
            if html.unescape(name) not in html.unescape(ph):
                P.append(('roster', u, f'el roster dice «{html.unescape(name)}» y el perfil usa otro nombre'))

    P.sort()
    por = {}
    for r, *_ in P:
        por[r] = por.get(r, 0) + 1
    lines = [f'# Validación de datos: {len(P)} avisos', '# ' + (' · '.join(f'{k}: {v}' for k, v in sorted(por.items())) or 'sin avisos')]
    lines += [f'{r} | {u} | {d}' for r, u, d in P]
    open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f'validar_datos: {len(P)} avisos' + (' (' + ', '.join(f'{k} {v}' for k, v in sorted(por.items())) + ')' if por else '') + ' → build/data/validacion.txt')
    for r in sorted(por):   # hasta 5 ejemplos por regla; la lista completa queda en el archivo
        for _, u, d in [x for x in P if x[0] == r][:5]:
            print(f'  [{r}] {u}: {d}')
    return P


if __name__ == '__main__':
    main()
