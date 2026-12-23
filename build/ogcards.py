"""Imágenes para compartir (og.png, 1200x630): una sola familia de plantillas para 14 Grandes, Nacional, LFA e Intermedia.

Plantillas: PARTIDO (escudo – marcador – escudo), EQUIPO, JUGADOR y SECCIÓN (tabla, líderes, draft, temporada).
Entre ligas solo cambian el color de acento y el logo horizontal. El color de la liga va solo en la etiqueta de arriba
y en la barra de abajo; el texto de apoyo va en gris claro y el dorado solo dice «Campeón».

Todo el texto pasa por Card.text()/Card.lines(): se mide antes de dibujarlo y la fuente se reduce hasta que cabe.
Si algo no cabe ni en el tamaño mínimo se anota en AVISOS (el build lo imprime) y se sigue reduciendo: nunca se corta
ni se sale del lienzo.
"""
import os, re, io

W, H = 1200, 630
M = 60                      # margen
BG, INK, GRAY, MUTED, GOLD, CHIP = '#0E1511', '#F1F3F2', '#C9D3CD', '#9FB3A7', '#F2C230', '#1E2621'
LIGAS = {'14': ('liga-mayor', '#3DBE73'), 'nac': ('liga-mayor', '#3DBE73'), 'lfa': ('lfa', '#F26A5F'), 'int': ('intermedia', '#6FA0F2')}
NOMBRE = {'14': '14 GRANDES', 'nac': 'CONFERENCIA NACIONAL', 'lfa': 'LFA', 'int': 'INTERMEDIA'}
SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site')
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'Roboto.ttf')
AVISOS = []
_F = {}


def sing(t):
    """«1 tackles» → «1 tackle»: la misma regla de singular que el texto del sitio (generate.SING)."""
    try:
        import generate as G
        return G.sing(t)
    except Exception:
        return t


def font(sz, wt=800, wd=75):
    k = (sz, wt, wd)
    if k not in _F:
        from PIL import ImageFont
        f = ImageFont.truetype(FONT, sz)
        try:
            f.set_variation_by_axes([wt, wd])
        except Exception:
            pass
        _F[k] = f
    return _F[k]


def liga_de(x):
    """'14G'/'NAC'/'LFA'/'INT' o '14'/'nac'/'lfa'/'int' → clave de LIGAS."""
    x = (x or '14').lower()
    return {'14g': '14', '14': '14', 'nac': 'nac', 'lfa': 'lfa', 'int': 'int'}.get(x, '14')


def lum(c):
    c = c.lstrip('#')
    return sum(int(c[i:i + 2], 16) for i in (0, 2, 4)) / 3


class Card:
    def __init__(self, liga, rel):
        from PIL import Image, ImageDraw
        self.Image = Image
        self.liga = liga_de(liga)
        self.rel = rel
        self.acc = LIGAS[self.liga][1]
        self.im = Image.new('RGB', (W, H), BG)
        self.d = ImageDraw.Draw(self.im)

    # --- texto que siempre cabe ---
    def _fit(self, s, size, wt, wd, max_w, min_size):
        sz = size
        while sz > min_size and self.d.textlength(s, font=font(sz, wt, wd)) > max_w:
            sz -= 2
        if self.d.textlength(s, font=font(sz, wt, wd)) > max_w:
            AVISOS.append(f'{self.rel}: «{s}» no cabe en {max_w}px ni a {min_size}px; se reduce más')
            while sz > 8 and self.d.textlength(s, font=font(sz, wt, wd)) > max_w:
                sz -= 1
        return sz

    def text(self, xy, s, size, wt=800, wd=75, fill=INK, anchor='la', max_w=None, min_size=None):
        """Una línea. max_w por defecto: lo que queda hasta el margen según el ancla."""
        s = sing(str(s or '').replace('→', '·'))   # Roboto no trae la flecha
        if not s:
            return 0
        x, y = xy
        if max_w is None:
            max_w = {'l': W - M - x, 'm': 2 * min(x - M, W - M - x), 'r': x - M}[anchor[0]]
        sz = self._fit(s, size, wt, wd, max_w, min_size or max(14, int(size * .55)))
        f = font(sz, wt, wd)
        self.d.text((x, y), s, font=f, fill=fill, anchor=anchor)
        self._check(self.d.textbbox((x, y), s, font=f, anchor=anchor), s)
        return sz

    def lines(self, xy, s, size, max_w, max_lines=2, wt=800, wd=75, fill=INK, anchor='la', gap=1.08, min_size=None):
        """Texto en varias líneas: busca el tamaño más grande en el que cabe en max_lines líneas sin cortar palabras. Devuelve la y siguiente."""
        s = sing(str(s or '').strip().replace('→', '·'))
        if not s:
            return xy[1]
        words = s.split()
        sz = size
        min_size = min_size or max(14, int(size * .45))
        while True:
            f = font(sz, wt, wd)
            ls, cur = [], ''
            for w_ in words:
                t = (cur + ' ' + w_).strip()
                if self.d.textlength(t, font=f) > max_w and cur:
                    ls.append(cur)
                    cur = w_
                else:
                    cur = t
            ls.append(cur)
            ok = len(ls) <= max_lines and all(self.d.textlength(l_, font=f) <= max_w for l_ in ls)
            if ok or sz <= 8:
                break
            sz -= 2
        if sz < min_size:
            AVISOS.append(f'{self.rel}: «{s}» bajó a {sz}px para caber en {max_lines} líneas')
        if len(ls) == 2:   # dos renglones parejos: que no quede una palabra sola abajo
            ws = ' '.join(ls).split()
            mejor = min(range(1, len(ws)), key=lambda i: max(self.d.textlength(' '.join(ws[:i]), font=f), self.d.textlength(' '.join(ws[i:]), font=f)))
            ls = [' '.join(ws[:mejor]), ' '.join(ws[mejor:])]
        x, y = xy
        for l_ in ls:
            self.d.text((x, y), l_, font=f, fill=fill, anchor=anchor)
            self._check(self.d.textbbox((x, y), l_, font=f, anchor=anchor), l_)
            y += int(sz * gap)
        return y

    def _check(self, bb, s):
        if bb[0] < 0 or bb[1] < 0 or bb[2] > W or bb[3] > H:
            AVISOS.append(f'{self.rel}: «{s}» se sale del lienzo {bb}')

    # --- piezas comunes ---
    def logo(self, x=M, y=44, h=36):
        try:
            lg = self.Image.open(os.path.join(SITE, 'img', 'marca', LIGAS[self.liga][0], 'horizontal-2x.png')).convert('RGBA')
            w = round(lg.width * h / lg.height)
            lg = lg.resize((w, h), self.Image.NEAREST if h % 30 == 0 else self.Image.LANCZOS)
            self.im.paste(lg, (x, y), lg)
            return x + w
        except Exception:
            return x + self.text((x, y), 'UNOFFICIAL', 30, fill=self.acc)

    def head(self, label=''):
        """Logo a la izquierda y etiqueta de la liga (en su color) a la derecha."""
        end = self.logo()
        if label:
            self.text((W - M, 50), label.upper(), 28, 800, 100, fill=self.acc, anchor='ra', max_w=W - M - end - 30)
        self.d.rectangle([0, H - 14, W, H], fill=self.acc)

    def chip(self, cx, y, s, gold=False, size=26):
        s = s.upper()
        sz = self._fit(s, size, 800, 100, 470, 16)
        f = font(sz, 800, 100)
        tw = self.d.textlength(s, font=f)
        x0, x1 = cx - tw / 2 - 16, cx + tw / 2 + 16
        self.d.rounded_rectangle([x0, y, x1, y + sz + 16], radius=4, fill=GOLD if gold else CHIP)
        self.d.text((cx, y + 8), s, font=f, fill='#1E1600' if gold else INK, anchor='ma')
        return y + sz + 16

    def img(self, path, box, alpha=True):
        """Escudo o muñequito dentro de box (x, y, lado), sin perder los pixeles."""
        if not path:
            return False
        try:
            p = os.path.join(SITE, path.split('?')[0].lstrip('/'))
            b = self.Image.open(p).convert('RGBA')
            if re.match(r'^/?img/(lfa/|int/|otros/)?[A-Z]+_?[A-Z0-9]*\.png$', path.split('?')[0]) and b.getbbox():
                x, y, s = box
                if b.size == (192, 192):
                    # pixel art de 64 px guardado a x3: recorte alineado a su retícula y escala entera (nítido);
                    # en tamaños chicos (< 1 pixel por pixel) se reduce con suavizado, que se ve mejor que vecino irregular
                    x0, y0, x1, y1 = b.getbbox()
                    x0, y0 = x0 // 3 * 3, y0 // 3 * 3
                    x1, y1 = -(-x1 // 3) * 3, -(-y1 // 3) * 3
                    g = b.crop((x0, y0, x1, y1))
                    g = g.resize((g.width // 3, g.height // 3), self.Image.NEAREST)
                    k = s // max(g.width, g.height)
                    if k >= 1:
                        b = g.resize((g.width * k, g.height * k), self.Image.NEAREST)
                    else:
                        f = s / max(g.width, g.height)
                        b = b.crop((x0, y0, x1, y1)).resize((max(1, round(g.width * f)), max(1, round(g.height * f))), self.Image.LANCZOS)
                else:
                    b = b.crop(b.getbbox())   # escudo: sin el margen transparente, para que todos se vean del mismo tamaño
                    k = s / max(b.width, b.height)
                    b = b.resize((max(1, round(b.width * k)), max(1, round(b.height * k))), self.Image.NEAREST)
                self.im.paste(b, (int(x + (s - b.width) // 2), int(y + (s - b.height) // 2)), b)
                return True
            x, y, s = box
            r = max(1, s // max(b.width, b.height))
            b = b.resize((b.width * r, b.height * r), self.Image.NEAREST) if r >= 1 and b.width * r <= s else b
            fits = b.width <= s and b.height <= s
            if b.width != s and b.height != s and not (fits and (r >= 2 or max(b.width, b.height) >= s * .6)):   # si ya cabe (múltiplo exacto ×2, ×3… o ya grande) se queda así, nítido; si no cabe, se ajusta a la caja
                k = s / max(b.width, b.height)
                b = b.resize((round(b.width * k), round(b.height * k)), self.Image.NEAREST)
            self.im.paste(b, (int(x + (s - b.width) // 2), int(y + (s - b.height) // 2)), b)
            return True
        except Exception as ex:
            AVISOS.append(f'{self.rel}: no se pudo dibujar {path} ({ex})')
            return False

    def save(self):
        out = os.path.join(SITE, self.rel.strip('/'))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        buf = io.BytesIO()
        self.im.convert('P', palette=self.Image.ADAPTIVE, colors=128).save(buf, 'PNG', optimize=True)
        data = buf.getvalue()
        if not os.path.exists(out) or open(out, 'rb').read() != data:
            open(out, 'wb').write(data)
        return self.rel


def _ok():
    try:
        import PIL  # noqa
        return True
    except Exception:
        return False


# ---------------- PARTIDO ----------------
def game(rel, liga, a, h, sa=None, sh=None, label='', chip='', gold=False, status='', lines=()):
    """Con marcador, el nombre del perdedor va en gris (el ganador en blanco)."""
    """a / h: (nombre completo, escudo). sa/sh: marcador (None si no se ha jugado).
    chip: etiqueta arriba del marcador (fase o «Campeón 2026», dorado con gold=True).
    status: «Final», «Final · tiempo extra»… debajo del marcador. lines: texto de apoyo abajo (gris)."""
    if not _ok():
        return None
    c = Card(liga, rel)
    c.head(label)
    lose = None
    if sa is not None and sh is not None and sa != sh:
        lose = 1 if sa > sh else 0
    for i, (nm, bd) in enumerate((a, h)):
        x = 230 if i == 0 else W - 230
        c.img(bd, (x - 105, 128, 210))
        c.lines((x, 362), nm.upper(), 44, 360, 2, anchor='ma', min_size=24, fill=MUTED if lose == i else INK)
    y = 140
    if chip:
        y = c.chip(W // 2, 132, chip, gold=gold) + 18
    else:
        y = 170
    if sa is not None and sh is not None:
        c.text((W // 2, y), f'{sa} - {sh}', 112, max_w=330, anchor='ma')
        if status:
            c.text((W // 2, y + 128), status.upper(), 28, 800, 100, fill=GRAY, anchor='ma', max_w=320)
    else:
        c.text((W // 2, y + 10), 'VS', 100, anchor='ma', max_w=300)
    yy = 500
    for i, s in enumerate([x for x in lines if x][:2]):
        c.text((W // 2, yy), s.upper(), 34 if i == 0 else 28, 800 if i == 0 else 600, fill=GRAY if i == 0 else MUTED, anchor='ma', max_w=W - 2 * M)
        yy += 50
    return c.save()


# ---------------- EQUIPO ----------------
def team(rel, liga, badge, name, sub, rec, place, status, hc=''):
    if not _ok():
        return None
    c = Card(liga, rel)
    c.head(NOMBRE[c.liga])
    c.img(badge, (70, 140, 340))
    x = 480
    y = c.lines((x, 118), name.upper(), 70, W - M - x, 2, min_size=40, gap=1.06)
    c.text((x, y + 4), sub, 28, 600, fill=GRAY)
    y += 64
    sz = c.text((x, y), rec, 96, max_w=330)
    rw = c.d.textlength(rec, font=font(sz))
    c.text((x + rw + 28, y + 18), (place or '').upper(), 30, 800, 100, fill=GOLD if (place or '').upper().startswith('CAMPE') else MUTED)
    y += 120
    if status:
        c.lines((x, y), status, 30, W - M - x, 2, 700, fill=GRAY, min_size=22)
        y += 84
    if hc:
        c.text((x, min(y, 560)), f'HEAD COACH: {hc.upper()}', 24, 700, 100, fill=MUTED)
    return c.save()


# ---------------- JUGADOR ----------------
def player(rel, liga, name, avatar=None, panel='#1F4FC1', num=None, team_badge=None, team_name='', pos='', stat='', facts=(), kicker='', note=''):
    """facts: [(valor, ETIQUETA)]; las que no tienen valor se omiten. Sin avatar: sin panel, el texto ocupa todo el ancho."""
    if not _ok():
        return None
    c = Card(liga, rel)
    x = M
    if avatar:
        pc = panel if panel and lum(panel) >= 70 else '#C9D3CD'
        c.d.rectangle([0, 0, 470, H], fill=pc)
        if lum(pc) < 200 and pc != '#C9D3CD':
            ov = c.Image.new('RGBA', (470, H), (0, 0, 0, 70))
            c.im.paste(c.Image.new('RGB', (470, H), '#000000'), (0, 0), ov)
        c.img(avatar, (15, 120, 440))
        x = 520
    c.logo(x, 44)
    c.d.rectangle([0, H - 14, W, H], fill=c.acc)
    y = 112
    if num not in (None, ''):
        c.text((x, y), f'#{num}', 44, fill=GRAY)
        y += 54
    if kicker:   # etiqueta arriba del nombre, en el color de la liga (p. ej. «NUEVO HEAD COACH»)
        c.text((x, y), kicker.upper(), 30, 800, 100, fill=c.acc)
        y += 44
    y = c.lines((x, y), name.upper(), 64, W - M - x, 2, min_size=34, gap=1.08) + 6
    if team_badge:
        c.img(team_badge, (x, y, 48))
    c.text((x + (60 if team_badge else 0), y + 8), ' · '.join(v for v in (team_name, pos) if v), 32, 600, fill=GRAY)
    y += 74
    if stat:
        c.lines((x, y), stat, 30, W - M - x, 2, 700, fill=INK, min_size=20)
    fx = [f for f in facts if f and f[0] not in (None, '', '—')]
    if fx:
        cw = (W - M - x) // max(2, len(fx))
        for i, (v, l_) in enumerate(fx):
            c.text((x + i * cw, 492), str(v), 48, max_w=cw - 34)
            c.text((x + i * cw, 552), l_.upper(), 20, 700, 100, fill=MUTED, max_w=cw - 16)
    if note:   # letra chica arriba de la barra (p. ej. la fuente)
        c.text((x, 586), note, 18, 600, fill=MUTED, max_w=W - M - x)
    return c.save()


# ---------------- SECCIÓN ----------------
def section(rel, liga, title, sub='', rows=(), feature=None):
    """rows: hasta 4 filas (orden, imagen, nombre, línea gris, valor) — tabla o líderes.
    feature: (imagen, etiqueta, nombre, línea gris, dato grande, texto del dato) — p. ej. el pick #1 del Draft."""
    if not _ok():
        return None
    c = Card(liga, rel)
    c.head(NOMBRE[c.liga])
    y = c.lines((M, 112), title.upper(), 58, W - 2 * M, 2, min_size=34, gap=1.05)
    if sub:
        c.text((M, y + 2), sub, 26, 600, fill=GRAY)
        y += 40
    y = max(y + 18, 250)
    if feature:
        im_, tag, nm, line, big, bigl = feature
        c.img(im_, (M, y, 290))
        x = M + 320
        c.text((x, y + 6), tag.upper(), 26, 800, 100, fill=GOLD if tag.upper().startswith('CAMPE') else GRAY)
        yy = c.lines((x, y + 44), nm.upper(), 56, W - M - x, 2, min_size=30)
        c.text((x, yy + 4), line, 26, 600, fill=GRAY)
        if big:
            sz = c.text((x, yy + 60), big, 84, max_w=300)
            c.text((x + c.d.textlength(big, font=font(sz)) + 20, yy + 92), bigl.upper(), 26, 800, 100, fill=MUTED)
        return c.save()
    rows = list(rows)[:4]
    if not rows:   # página sin top ni dato: el ícono de la liga para que no quede vacía
        c.img(f'/img/marca/{LIGAS[c.liga][0]}/icono-256.png', (W - M - 230, H - 14 - 260, 230))
        return c.save()
    rh = min(84, (H - 40 - y) // max(1, len(rows)))
    tagw = 0   # etiqueta a la izquierda de cada fila (p. ej. el grupo) en lugar del lugar
    if any(isinstance(r[0], str) and r[0] for r in rows):
        tagw = int(max(c.d.textlength(str(r[0]).upper(), font=font(24, 800, 100)) for r in rows)) + 24
    for i, (n, im_, nm, line, val) in enumerate(rows):
        yy = y + i * rh
        if i:
            c.d.line([M, yy - 6, W - M, yy - 6], fill='#26302A', width=1)
        if tagw:
            c.text((M, yy + 20), str(n).upper(), 24, 800, 100, fill=MUTED, max_w=tagw - 12)
            x0 = M + tagw
        else:
            c.text((M, yy + 8), str(n), 40, fill=MUTED, max_w=50)
            x0 = M + 60
        c.img(im_, (x0, yy, rh - 14))
        x = x0 + rh
        vw = 0
        if val not in (None, ''):
            sz = c.text((W - M, yy + 4), str(val), 44, anchor='ra', max_w=260)
            vw = c.d.textlength(str(val), font=font(sz)) + 24
        c.text((x, yy + 2), nm, 34, 700, max_w=W - M - x - vw)
        if line:
            c.text((x, yy + 42), line, 22, 600, fill=MUTED, max_w=W - M - x - vw)
    return c.save()


def avatar_of(url):
    """Muñequito ya dibujado en el perfil de un jugador (si existe)."""
    try:
        h = open(os.path.join(SITE, url.strip('/'), 'index.html'), encoding='utf-8').read()
        m = re.search(r'<div class="av"><img[^>]*src="(/img/av/[0-9a-f]+\.png)"', h)
        return m.group(1) if m else None
    except Exception:
        return None


def avisos():
    if AVISOS:
        print(f'og.png: {len(AVISOS)} avisos de texto')
        for a in AVISOS[:20]:
            print('  ', a)


def week_rows(games, n=4):
    """Partidos de una semana para la plantilla SECCIÓN: (visitante, local, escudo v, escudo l, marcador v, marcador l).
    Con resultado, la fila lleva el escudo del ganador y el marcador; sin resultado, «vs»."""
    out = []
    for a, h, ia, ih, sa, sh in games[:n]:
        if sa is not None and sh is not None and str(sa) != '' and str(sh) != '':
            sa, sh = int(sa), int(sh)
            win = ia if sa > sh else ih
            out.append(['', win, f'{a} – {h}', f'Ganó {a if sa > sh else h}' if sa != sh else 'Empate', f'{sa}-{sh}'])
        else:
            out.append(['', ih, f'{a} vs {h}', '', ''])
    return out


def table_rows(html_, n=4):
    """Filas de una tabla ya armada (escudo, nombre, G-P y diferencia) para la plantilla SECCIÓN."""
    out = []
    bd = ''.join(re.findall(r'<tbody>(.*?)</tbody>', html_, re.S)) or html_
    trs = [t for c_, t in re.findall(r'<tr([^>]*)>(.*?)</tr>', bd, re.S) if 'cut' not in c_ and '<th' not in t]
    for tr in trs[:n]:
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
        im = re.search(r'<img[^>]*src="([^"]+)"', tr)
        nm = re.sub(r'<[^>]+>', '', tds[1]).strip() if len(tds) > 1 else ''
        rec = re.sub(r'<[^>]+>', '', tds[2]).strip() if len(tds) > 2 else ''
        out.append([len(out) + 1, im.group(1).split('?')[0] if im else None, nm, '', rec])
    return out


import atexit
atexit.register(avisos)
