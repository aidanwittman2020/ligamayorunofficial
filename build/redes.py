"""Posts para Instagram y Facebook (1080x1350, vertical 4:5): la misma familia de las imágenes para compartir (build/ogcards.py).

Plantillas: RESULTADO, JORNADA, TABLA, LÍDERES, JUGADOR y DATO. Cambian solo el logo y el color de cada liga.
Abajo de cada post va la cuenta (@unofficial.football.mex) y el sitio.

Uso: python3 build/redes.py [carpeta]   → arma los posts de muestra con los datos actuales (por defecto en redes/).
"""
import os, re, sys, csv
import ogcards as O

PW, PH, PM = 1080, 1350, 64
HANDLE, WEB = '@unofficial.football.mex', 'ligamayorunofficial.com'


class Post(O.Card):
    """Card vertical: ogcards trabaja con su ancho y alto globales; aquí se cambian mientras se dibuja el post."""
    def __init__(self, liga, rel, label=''):
        O.W, O.H, O.M = PW, PH, PM
        super().__init__(liga, rel)
        self.logo(PM, 58, 60)
        if label:
            self.text((PW - PM, 70), label.upper(), 30, 800, 100, fill=self.acc, anchor='ra', max_w=480)
        self.d.rectangle([0, PH - 16, PW, PH], fill=self.acc)
        self.d.line([PM, PH - 96, PW - PM, PH - 96], fill='#26302A', width=2)
        self.text((PM, PH - 72), HANDLE, 26, 800, 100, fill=O.GRAY, max_w=520)
        self.text((PW - PM, PH - 72), WEB, 26, 700, 100, fill=O.MUTED, anchor='ra', max_w=440)

    def save(self):
        try:
            out = os.path.join(OUT, self.rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            self.im.save(out, 'PNG')
            return out
        finally:
            O.W, O.H, O.M = 1200, 630, 60


OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'redes')


# ---------------- RESULTADO ----------------
def resultado(rel, liga, a, h, sa, sh, label, chip, gold=False, status='Final', lines=()):
    p = Post(liga, rel, label)
    if chip:
        p.chip(PW // 2, 190, chip, gold=gold, size=32)
    lose = (1 if sa > sh else 0) if sa != sh else None
    for i, (nm, bd) in enumerate((a, h)):
        x = 280 if i == 0 else PW - 280
        p.img(bd, (x - 190, 270, 380))
        p.lines((x, 672), nm.upper(), 52, 440, 2, anchor='ma', min_size=28, fill=O.MUTED if lose == i else O.INK)
    p.text((PW // 2, 820), f'{sa} - {sh}', 200, max_w=PW - 2 * PM, anchor='ma')
    p.text((PW // 2, 1040), status.upper(), 34, 800, 100, fill=O.GRAY, anchor='ma')
    y = 1110
    for i, s in enumerate([x for x in lines if x][:2]):
        p.text((PW // 2, y), s.upper(), 30 if i == 0 else 26, 700 if i == 0 else 600, fill=O.GRAY if i == 0 else O.MUTED, anchor='ma', max_w=PW - 2 * PM)
        y += 48
    return p.save()


# ---------------- JORNADA (previa de la semana) ----------------
def jornada(rel, liga, title, sub, games, label=''):
    """games: [(escudo v, escudo l, 'Visitante vs Local', 'Sáb 27 feb · 15:00 · Estadio')] — hasta 5."""
    p = Post(liga, rel, label)
    y = p.lines((PM, 170), title.upper(), 76, PW - 2 * PM, 2, min_size=44)
    p.text((PM, y + 4), sub, 32, 600, fill=O.GRAY)
    y = max(y + 80, 330)
    rh = min(170, (PH - 130 - y) // max(1, len(games[:5])))
    for i, (ia, ih, vs, info) in enumerate(games[:5]):
        yy = y + i * rh
        if i:
            p.d.line([PM, yy - 12, PW - PM, yy - 12], fill='#26302A', width=2)
        p.img(ia, (PM, yy, 100))
        p.img(ih, (PM + 112, yy, 100))
        x = PM + 240
        p.lines((x, yy + 6), vs, 38, PW - PM - x, 2, 800, min_size=26, gap=1.05)
        p.text((x, yy + 96), info, 26, 600, fill=O.MUTED, max_w=PW - PM - x)
    return p.save()


# ---------------- TABLA ----------------
def tabla(rel, liga, title, sub, rows, label=''):
    """rows: [(lugar, escudo, equipo, G-P, diferencia)] — hasta 14."""
    p = Post(liga, rel, label)
    y = p.lines((PM, 170), title.upper(), 72, PW - 2 * PM, 2, min_size=44)
    p.text((PM, y + 4), sub, 30, 600, fill=O.GRAY)
    y = max(y + 70, 300)
    p.text((PW - PM - 170, y), 'G-P', 24, 800, 100, fill=O.MUTED, anchor='ra')
    p.text((PW - PM, y), 'DIF', 24, 800, 100, fill=O.MUTED, anchor='ra')
    y += 44
    rh = min(92, (PH - 120 - y) // max(1, len(rows)))
    for i, (n, im, nm, rec, dif) in enumerate(rows):
        yy = y + i * rh
        if i:
            p.d.line([PM, yy - 6, PW - PM, yy - 6], fill='#26302A', width=1)
        p.text((PM, yy + rh // 2 - 26), str(n), 34, fill=O.MUTED, max_w=50)
        p.img(im, (PM + 60, yy + 2, rh - 16))
        p.text((PM + 60 + rh, yy + rh // 2 - 26), nm, 36, 700, max_w=PW - 2 * PM - 60 - rh - 260)
        p.text((PW - PM - 170, yy + rh // 2 - 26), rec, 36, anchor='ra', max_w=130)
        p.text((PW - PM, yy + rh // 2 - 24), dif, 32, 700, fill=O.GRAY, anchor='ra', max_w=110)
    return p.save()


# ---------------- LÍDERES ----------------
def lideres(rel, liga, title, sub, rows, label=''):
    """rows: [(categoría, muñequito o escudo, jugador, equipo, escudo del equipo, valor)] — hasta 4."""
    p = Post(liga, rel, label)
    y = p.lines((PM, 170), title.upper(), 76, PW - 2 * PM, 2, min_size=44)
    p.text((PM, y + 4), sub, 30, 600, fill=O.GRAY)
    y = max(y + 80, 330)
    rh = (PH - 130 - y) // max(1, len(rows[:4]))
    for i, (cat, av, nm, tm, tb, v) in enumerate(rows[:4]):
        yy = y + i * rh
        if i:
            p.d.line([PM, yy - 10, PW - PM, yy - 10], fill='#26302A', width=2)
        p.img(av, (PM, yy, rh - 30))
        x = PM + rh
        vw = p.d.textlength(v, font=O.font(p._fit(v, 84, 800, 75, 300, 40))) + 20
        p.text((PW - PM, yy + 40), v, 84, anchor='ra', max_w=300)
        p.text((x, yy + 6), cat.upper(), 26, 800, 100, fill=O.GRAY, max_w=PW - PM - x - vw)
        yb = p.lines((x, yy + 44), nm, 42, PW - PM - x - vw, 2, 800, min_size=28, gap=1.05)
        if tb:
            p.img(tb, (x, yb + 4, 36))
        p.text((x + (46 if tb else 0), yb + 8), tm, 26, 600, fill=O.MUTED, max_w=PW - PM - x - vw - 46)
    return p.save()


# ---------------- JUGADOR ----------------
def jugador(rel, liga, name, avatar, panel, num, tbadge, team, pos, stat, facts, label=''):
    p = Post(liga, rel, label)
    pc = panel if panel and O.lum(panel) >= 70 else '#C9D3CD'
    p.d.rectangle([0, 150, PW, 700], fill=pc)
    if O.lum(pc) < 200 and pc != '#C9D3CD':
        ov = p.Image.new('RGBA', (PW, 550), (0, 0, 0, 70))
        p.im.paste(p.Image.new('RGB', (PW, 550), '#000000'), (0, 150), ov)
    p.img(avatar, (PW // 2 - 265, 160, 530))
    y = 730
    if num not in (None, ''):
        p.text((PM, y), f'#{num}', 50, fill=O.GRAY)
        y += 60
    y = p.lines((PM, y), name.upper(), 80, PW - 2 * PM, 2, min_size=44, gap=1.04) + 8
    if tbadge:
        p.img(tbadge, (PM, y, 52))
    p.text((PM + (66 if tbadge else 0), y + 8), ' · '.join(x for x in (team, pos) if x), 34, 600, fill=O.GRAY)
    y += 80
    if stat:
        y = p.lines((PM, y), stat, 36, PW - 2 * PM, 2, 700, min_size=24) + 10
    fx = [f for f in facts if f and f[0] not in (None, '', '—')]
    if fx:
        cw = (PW - 2 * PM) // max(3, len(fx))
        yf = max(y + 10, 1110)
        for i, (v, l_) in enumerate(fx):
            p.text((PM + i * cw, yf), str(v), 56, max_w=cw - 30)
            p.text((PM + i * cw, yf + 68), l_.upper(), 22, 700, 100, fill=O.MUTED, max_w=cw - 30)
    return p.save()


# ---------------- DATO ----------------
def dato(rel, liga, tag, big, text, badge=None, foot='', label='', gold=False):
    """Un número grande y la frase que lo explica (récords, rachas, historia)."""
    p = Post(liga, rel, label)
    p.chip(PW // 2, 200, tag, gold=gold, size=32)
    if badge:
        p.img(badge, (PW // 2 - 150, 290, 300))
    p.text((PW // 2, 620 if badge else 420), big, 260, anchor='ma', max_w=PW - 2 * PM)
    p.lines((PW // 2, 920 if badge else 760), text, 50, PW - 2 * PM, 3, 800, anchor='ma', min_size=30)
    if foot:
        p.text((PW // 2, 1150), foot, 28, 600, fill=O.MUTED, anchor='ma', max_w=PW - 2 * PM)
    return p.save()


# ---------------- perfil y portada ----------------
def perfil(rel='perfil/foto-perfil-1080.png'):
    """Foto de perfil (Instagram y Facebook la recortan en círculo): el ícono de Unofficial Football, sin cortar letras."""
    from PIL import Image
    im = Image.new('RGB', (1080, 1080), O.BG)
    ic = Image.open(os.path.join(O.SITE, 'img', 'marca', 'unofficial-football', 'icono-512.png')).convert('RGBA').resize((1024, 1024), Image.NEAREST)
    im.paste(ic, (28, 28), ic)
    out = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out)
    return out


def portada(rel='perfil/portada-facebook-1640x624.png'):
    """Portada de la página de Facebook (1640x624; lo importante va al centro, que es lo que se ve en el celular)."""
    from PIL import Image, ImageDraw
    W_, H_ = 1640, 624
    im = Image.new('RGB', (W_, H_), O.BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W_, 96):   # líneas de cancha, como el fondo del ícono
        d.line([x, 0, x, H_], fill='#161F19', width=3)
    lg = Image.open(os.path.join(O.SITE, 'img', 'marca', 'unofficial-football', 'horizontal-2x.png')).convert('RGBA')
    lg = lg.resize((lg.width * 2, lg.height * 2), Image.NEAREST)
    im.paste(lg, ((W_ - lg.width) // 2, 150), lg)
    t = 'Resultados, estadísticas e historia del fútbol americano en México'
    f = O.font(40, 700, 75)
    d.text((W_ // 2, 330), t, font=f, fill=O.GRAY, anchor='ma')
    x = W_ // 2 - 4 * 150 // 2 - 50
    xs = []
    for dname in ('liga-mayor', 'lfa', 'intermedia'):   # Juvenil, cuando tenga sección
        h_ = Image.open(os.path.join(O.SITE, 'img', 'marca', dname, 'horizontal.png')).convert('RGBA')
        xs.append(h_)
    tot = sum(h_.width for h_ in xs) + 60 * (len(xs) - 1)
    x = (W_ - tot) // 2
    for h_ in xs:
        im.paste(h_, (x, 420), h_)
        x += h_.width + 60
    d.text((W_ // 2, 500), WEB, font=O.font(30, 800, 100), fill=O.MUTED, anchor='ma')
    d.rectangle([0, H_ - 12, W_, H_], fill='#3DBE73')
    out = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out)
    return out


# ---------------- muestras con los datos actuales ----------------
def _url(name):
    import unicodedata
    x = unicodedata.normalize('NFD', name.lower())
    x = ''.join(c for c in x if unicodedata.category(c) != 'Mn')
    return '/jugadores/' + re.sub(r'[^a-z0-9]+', '-', x).strip('-') + '/'


def muestras(fx=None):
    import lfa_2026 as L
    import generate as G
    TN = {}
    try:
        TN = {r['Clave']: r for r in csv.DictReader(open(os.path.join(fx, 'lfa_equipos.csv'), encoding='utf-8'))} if fx else {}
    except Exception:
        pass
    nm = lambda k: (TN.get(k) or {}).get('Equipo') or k
    out = []
    # 1) resultado: Tazón México 2026
    r, d, a, sa, sh, h, ven = next(g for g in L.RES if g[0] == 'F')
    w_ = a if sa > sh else h
    out.append(resultado('lfa/resultado-tazon-2026.png', 'lfa', (nm(a), f'/img/lfa/{a}.png'), (nm(h), f'/img/lfa/{h}.png'), sa, sh, 'Tazón México · 2026',
                         f'Campeón 2026 · {nm(w_).split(" de ")[0]}', True, 'Final', [f'{d} de 2026'.replace('jun', 'de junio'), ven]))
    # 2) resultado: final de los 14 Grandes 2026
    out.append(resultado('14g/resultado-final-2026.png', '14', ('Borregos Monterrey', '/img/MTY.png'), ('Auténticos Tigres', '/img/TIG.png'), 27, 14,
                         '14 Grandes · 2026', 'Campeón 2026 · Borregos Monterrey', True, 'Final', ['Viernes 27 de noviembre de 2026']))
    # 3) jornada: semana 1 de la LFA 2027
    if fx and os.path.exists(os.path.join(fx, 'lfa_juegos.csv')):
        J = [r_ for r_ in csv.DictReader(open(os.path.join(fx, 'lfa_juegos.csv'), encoding='utf-8')) if r_['Ronda'] == '1']
        sh_ = lambda k: nm(k).split(' de ')[0].split(' del ')[0]
        out.append(jornada('lfa/jornada-semana-1-2027.png', 'lfa', 'Semana 1', 'Arranca la LFA 2027 · 27 y 28 de febrero',
                           [(f'/img/lfa/{g["Visitante"]}.png', f'/img/lfa/{g["Local"]}.png', f'{sh_(g["Visitante"])} vs {sh_(g["Local"])}',
                             f'{g["Fecha"].capitalize()} · {g["Hora"]} h · {g["Detalle"]}') for g in J], 'LFA · 2027'))
    # 4) tabla: 14 Grandes 2026
    try:
        pre = open(os.path.join(O.SITE, 'tabla', 'index.html'), encoding='utf-8').read()
        tb = re.search(r'<div class="tbl-box">.*?</table></div>', pre, re.S).group(0)
        rows = []
        for tr in re.findall(r'<tr class="row">(.*?)</tr>', tb, re.S)[:14]:
            tds = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
            im = re.search(r'src="([^"?]+)', tr)
            rows.append((len(rows) + 1, im.group(1) if im else None, tds[1], tds[2], tds[-1]))
        out.append(tabla('14g/tabla-2026.png', '14', 'Tabla final 2026', '14 Grandes · temporada regular', rows, '14 Grandes · 2026'))
    except Exception as ex:
        print('tabla:', ex)
    # 5) líderes: LFA 2026
    by = {c: Lr for c, u, Lr in L.LIDERES}
    rows = []
    for c, t in (('Yardas por pase', 'Yardas de pase'), ('Yardas por tierra', 'Yardas por tierra'), ('Yardas por recepción', 'Yardas por recepción'), ('Tackles totales', 'Tackles')):
        if by.get(c):
            n_, k, v = by[c][0]
            rows.append((t, O.avatar_of(_url(n_)) or f'/img/lfa/{k}.png', n_, nm(k), f'/img/lfa/{k}.png', f'{v:,}'))
    out.append(lideres('lfa/lideres-2026.png', 'lfa', 'Líderes 2026', 'Temporada completa, incluye playoffs', rows, 'LFA · 2026'))
    # 6) jugador: Fernando Sarabia (14 Grandes)
    out.append(jugador('14g/jugador-fernando-sarabia.png', '14', 'Fernando Sarabia Rodríguez', O.avatar_of('/jugadores/fernando-sarabia-rodriguez/'), '#1F4FC1', 15,
                       '/img/MTY.png', 'Borregos Monterrey', 'QB', '2026: 2,436 yds de pase · 28 TD · campeón de los 14 Grandes',
                       [('23', 'Años'), ('1.86 m', 'Estatura'), ('95 kg', 'Peso')], 'Jugador · 14 Grandes'))
    # 7) dato: Caudillos
    out.append(dato('lfa/dato-caudillos.png', 'lfa', 'Dato', '3', 'Tazones México de Caudillos en las últimas cuatro temporadas: 2023, 2024 y 2026',
                    '/img/lfa/CAU.png', 'Récord de temporada regular desde 2023: 29-3', 'Historia · LFA', gold=False))
    return out


if __name__ == '__main__':
    if len(sys.argv) > 1 and not sys.argv[1].startswith('--'):
        OUT = sys.argv[1]
    fx = sys.argv[sys.argv.index('--local') + 1] if '--local' in sys.argv else None
    for f in muestras(fx) + [perfil(), portada()]:
        print(f)
