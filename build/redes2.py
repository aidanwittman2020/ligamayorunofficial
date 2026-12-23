"""Posts para Instagram y Facebook, versión 2 (1080x1350): una sola retícula para todas las plantillas.

Retícula (px):
  margen lateral 72 · encabezado 0-140 (logo de la liga a la izquierda, etiqueta a la derecha, regla en 140)
  título 176-290 · contenido 300-1150 · fuente 1176 · regla 1232 · cuenta y sitio 1256 · barra de color 1334-1350
Escudos: XL 280 (marcador) · L 200 (dato) · M 56 (filas y barras) · S 40 (en línea).
Usa los escudos y muñequitos que ya existen en site/img; no genera imágenes nuevas.
"""
import os, sys
import ogcards as O

W, H, M = 1080, 1350, 72
HANDLE, WEB = '@unofficial.football.mex', 'ligamayorunofficial.com'
XL, L, MD, S = 280, 200, 56, 40
LINE, BAR0, TRACK = '#26302A', '#5B6B62', '#1C2620'   # BAR0: gris con contraste suficiente sobre el fondo
IG = os.environ.get('REDES_IG') == '1'   # versión Instagram: sin encabezado (el nombre ya sale arriba en la app)
IG_CORTE = 104                            # se recorta la franja del encabezado; el título queda a 72 px del borde
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'redes')


# Las imágenes para redes ya no llevan la línea «Fuente: …» (pedido dic 2026); la fuente se sigue pasando por si se quiere volver a mostrar.
MOSTRAR_FUENTE = os.environ.get('REDES_FUENTE') == '1'


class Post(O.Card):
    def __init__(self, liga, rel, label='', title='', sub='', fuente='', marca=None):
        O.W, O.H, O.M = W, H, M
        super().__init__(liga, rel)
        if IG:
            pass
        elif marca:
            lg = self.Image.open(os.path.join(O.SITE, 'img', 'marca', marca, 'horizontal-2x.png')).convert('RGBA')
            lg = lg.resize((round(lg.width * 48 / lg.height), 48), self.Image.LANCZOS); self.im.paste(lg, (M, 52), lg)
        else:
            self.logo(M, 52, 48)
        if label and not IG:
            self.text((W - M, 62), label.upper(), 28, 800, 100, fill=self.acc, anchor='ra', max_w=520)
        if not IG:
            self.d.line([M, 140, W - M, 140], fill=LINE, width=2)
        if title:
            self.text((M, 176), title.upper(), 64, 800, 75, max_w=W - 2 * M)
        if sub:
            self.text((M, 252), sub, 28, 600, 100, fill=O.MUTED, max_w=W - 2 * M)
        if fuente and MOSTRAR_FUENTE:
            self.text((M, 1176), 'Fuente: ' + fuente, 24, 600, 100, fill=O.MUTED, max_w=W - 2 * M, min_size=18)
        self.d.line([M, 1232, W - M, 1232], fill=LINE, width=2)
        self.text((M, 1256), HANDLE, 26, 800, 100, fill=O.GRAY, max_w=460)
        self.text((W - M, 1256), WEB, 26, 700, 100, fill=O.MUTED, anchor='ra', max_w=440)
        self.d.rectangle([0, H - 16, W, H], fill=self.acc)

    # ---- piezas comunes ----
    def bars(self, y, rows, title='', hi=None, row_h=None, fmt='{:,}', bottom=1140):
        """Barras horizontales: (escudo, etiqueta, valor[, sufijo]). hi = índice que va en el color de la liga."""
        if not MOSTRAR_FUENTE:
            bottom += 50
        if title:
            self.text((M, y), title.upper(), 26, 800, 100, fill=O.GRAY)
            y += 50
        row_h = row_h or min(104, (bottom - y) // len(rows))
        sz = 34 if row_h >= 88 else 30
        md = min(MD, row_h - 10)            # con muchos renglones el escudo se achica para no encimarse
        bh = min(16, row_h // 2 - 9)
        vmax = max(r[2] for r in rows) or 1
        x_lab, x_bar, x_end = M + MD + 18, M + MD + 18 + 300, W - M - 110
        for i, r in enumerate(rows):
            badge, lab, v = r[0], r[1], r[2]
            self.img(badge, (M + (MD - md) // 2, y + (row_h - md) // 2, md))
            self.text((x_lab, y + row_h // 2 - sz // 2 - 2), lab, sz, 800 if i == hi else 700, 75, fill=O.INK if i == hi else O.GRAY, max_w=290, min_size=20)
            w = round((x_end - x_bar) * v / vmax) if v else 0
            if w and w < 6: w = 6
            if w:
                self.d.rectangle([x_bar, y + row_h // 2 - bh, x_bar + w, y + row_h // 2 + bh], fill=self.acc if i == hi else BAR0)
            else:
                self.d.rectangle([x_bar, y + row_h // 2 - 20, x_bar + 4, y + row_h // 2 + 20], fill=O.MUTED)
            self.text((W - M, y + row_h // 2 - 17), fmt.format(v) + (r[3] if len(r) > 3 else ''), 32, 800, 75, fill=O.INK if i == hi else O.GRAY, anchor='ra')
            y += row_h
        return y

    def versus(self, y, rows, title='', row_h=None, bottom=1140):
        """Comparativa de dos equipos: (etiqueta, valor_a, valor_b, menor_es_mejor)."""
        if title:
            self.text((W // 2, y), title.upper(), 26, 800, 100, fill=O.GRAY, anchor='ma')
            self.text((W // 2, y + 36), 'En color, el mejor de cada renglón (en castigos y balones perdidos, menos es mejor)', 20, 600, 100, fill=O.MUTED, anchor='ma', max_w=W - 2 * M)
            y += 78
        if not MOSTRAR_FUENTE:
            bottom += 50          # sin la línea de fuente hay más espacio entre renglones
        row_h = row_h or min(104, (bottom - y) // len(rows))
        cx, half = W // 2, (W - 2 * M) // 2 - 90
        for lab, a, b, low in rows:
            tot = (a + b) or 1
            best_a = (a < b) if low else (a > b)
            best_b = (b < a) if low else (b > a)
            by = y + 48
            # el número va a la altura de su barra (centrado con ella), la etiqueta arriba
            self.text((M, by + 9), f'{a:,}', 36, 800, 75, fill=O.INK if best_a else O.MUTED, anchor='lm')
            self.text((W - M, by + 9), f'{b:,}', 36, 800, 75, fill=O.INK if best_b else O.MUTED, anchor='rm')
            self.text((cx, y + 4), lab.upper(), 24, 700, 100, fill=O.GRAY, anchor='ma')
            wa, wb = round(half * a / tot), round(half * b / tot)
            self.d.rectangle([cx - 4 - half, by, cx + 4 + half, by + 18], fill=TRACK)
            for side, w_, best in ((-1, wa, best_a), (1, wb, best_b)):
                if w_ <= 0:   # cero: una marca corta en el centro, para que se vea que es 0 y no un dato que falta
                    x0 = cx - 4 - 4 if side < 0 else cx + 4
                    self.d.rectangle([x0, by - 4, x0 + 4, by + 22], fill=self.acc if best else O.MUTED)
                    continue
                if side < 0:
                    self.d.rectangle([cx - 4 - w_, by, cx - 4, by + 18], fill=self.acc if best else BAR0)
                else:
                    self.d.rectangle([cx + 4, by, cx + 4 + w_, by + 18], fill=self.acc if best else BAR0)
            y += row_h
        return y

    def statgrid(self, y, cells, cols=4):
        """Números grandes en fila: (valor, etiqueta)."""
        cw = (W - 2 * M) // cols
        for i, (v, lab) in enumerate(cells):
            x = M + i * cw
            self.d.rectangle([x + 6, y, x + cw - 6, y + 150], fill='#151E19')
            self.text((x + cw // 2, y + 22), v, 64, 800, 75, anchor='ma', max_w=cw - 24, min_size=34)
            self.text((x + cw // 2, y + 104), lab.upper(), 22, 700, 100, fill=O.MUTED, anchor='ma', max_w=cw - 20, min_size=14)
        return y + 150

    def save(self):
        try:
            out = os.path.join(OUT, self.rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            im = self.im.crop((0, IG_CORTE, W, H)) if IG else self.im
            im.save(out, 'PNG')
            return out
        finally:
            O.W, O.H, O.M = 1200, 630, 60


# ---------------- plantillas ----------------
def resultado(rel, liga, a, h, sa, sh, label, chip, status, fecha, stats=(), fuente='', gold=True):
    """Marcador (escudos XL) + comparativa del partido."""
    p = Post(liga, rel, label, fuente=fuente)
    p.chip(W // 2, 172, chip, gold=gold, size=28)
    lose = (1 if sa > sh else 0) if sa != sh else None
    for i, (nm, bd) in enumerate((a, h)):
        x = M + 150 if i == 0 else W - M - 150
        p.img(bd, (x - 110, 250, 220))
        p.lines((x, 486), nm.upper(), 34, 250, 2, anchor='ma', min_size=22, fill=O.MUTED if lose == i else O.INK)
    p.text((W // 2, 300), f'{sa}-{sh}', 140, max_w=330, anchor='ma')
    p.text((W // 2, 470), status.upper(), 28, 800, 100, fill=O.GRAY, anchor='ma', max_w=300)
    for k, f_ in enumerate(fecha.split(' · ')[:2]):
        p.text((W // 2, 512 + 32 * k), f_.upper(), 22, 600, 100, fill=O.MUTED, anchor='ma', max_w=300)
    if stats:
        p.d.line([M, 610, W - M, 610], fill=LINE, width=2)
        p.versus(640, stats, 'Estadísticas del partido')
    return p.save()


def dato(rel, liga, label, tag, big, text, badge, bars=(), bars_title='', hi=0, fuente=''):
    """Número grande con escudo L y, abajo, la gráfica que le da contexto."""
    p = Post(liga, rel, label, fuente=fuente)
    p.chip(W // 2, 172, tag, size=28)
    if badge:
        # escudo + número como un bloque centrado; el texto, centrado debajo
        E, gap = 192, 44
        tw = p.d.textlength(str(big), font=O.font(200, 800, 75))
        x0 = round((W - (E + gap + tw)) / 2)
        p.img(badge, (x0, 236, E))
        p.text((x0 + E + gap, 236 + E // 2), big, 200, anchor='lm')
        p.lines((W // 2, 466), text, 38, W - 2 * M, 2, 800, anchor='ma', min_size=26)
        y0 = 600
    else:
        p.text((W // 2, 236), big, 220, anchor='ma')
        p.lines((W // 2, 480), text, 40, W - 2 * M, 2, 800, anchor='ma', min_size=26)
        y0 = 600
    if bars:
        p.d.line([M, y0, W - M, y0], fill=LINE, width=2)
        p.bars(y0 + 30, bars, bars_title, hi=hi)
    return p.save()


def jugador(rel, liga, name, num, pos, team, team_badge, avatar, panel, grid, bars, bars_title, hi, label, fuente):
    """Las estadísticas primero: nombre arriba, cuatro números grandes y su lugar entre los mejores."""
    p = Post(liga, rel, label, fuente=fuente)
    p.d.rectangle([M, 172, M + 200, 372], fill=panel)
    p.img(avatar, (M, 172, 200))
    p.text((M + 230, 176), f'#{num} · {pos}', 30, 800, 100, fill=p.acc)
    p.lines((M + 230, 218), name.upper(), 56, W - 2 * M - 230, 2, 800, min_size=36)
    p.img(team_badge, (M + 230, 340, S))
    p.text((M + 230 + S + 12, 346), team, 28, 700, 100, fill=O.GRAY, max_w=500)
    y = p.statgrid(420, grid)
    p.d.line([M, y + 36, W - M, y + 36], fill=LINE, width=2)
    p.bars(y + 64, bars, bars_title, hi=hi)
    return p.save()


def tabla(rel, liga, label, title, sub, rows, fuente, corte=None):
    """Tabla con barras de diferencia de puntos."""
    p = Post(liga, rel, label, title, sub, fuente)
    y, rh = 316, 60
    p.text((W - M - 330, y - 34), 'G-P', 22, 700, 100, fill=O.MUTED, anchor='ma')
    p.text((W - M, y - 34), 'DIF', 22, 700, 100, fill=O.MUTED, anchor='ra')
    dmax = max(abs(int(r[4].replace('+', ''))) for r in rows) or 1
    cx = W - M - 200
    rh = 58 if corte else rh
    for r in rows:
        rk, bd, nm, gp, dif = r
        dv = int(dif.replace('+', ''))
        if rk == 1:
            p.d.rectangle([M - 12, y - 6, W - M + 12, y + rh - 10], fill='#16261C')
        p.text((M, y + 8), str(rk), 28, 800, 75, fill=O.MUTED)
        p.img(bd, (M + 44, y + 2, S))
        p.text((M + 44 + S + 14, y + 8), nm, 30, 700, 75, max_w=440)
        p.text((W - M - 330, y + 8), gp, 30, 800, 75, anchor='ma')
        w = round(80 * abs(dv) / dmax)
        p.d.rectangle([cx if dv >= 0 else cx - w, y + 18, cx + w if dv >= 0 else cx, y + 34], fill=p.acc if dv >= 0 else '#7A3B36')
        p.text((W - M, y + 8), dif, 28, 800, 75, fill=O.GRAY, anchor='ra')
        y += rh
        if corte and rk == corte:   # línea punteada bajo el último lugar que entra a playoffs
            for x in range(M - 12, W - M + 12, 18):
                p.d.line([x, y - 9, x + 9, y - 9], fill=p.acc, width=3)
            p.text((W - M - 380, y - 34), f'PLAYOFFS · TOP {corte}', 18, 800, 100, fill=p.acc, anchor='ra')
    return p.save()
