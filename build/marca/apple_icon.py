"""Ícono para la pantalla de inicio de iPhone (apple-touch-icon), a partir de icono-512.png.

iOS no respeta la transparencia ni las esquinas del archivo: rellena lo transparente y recorta con su propia
máscara (esquinas más redondas). Por eso aquí el ícono va a sangre completa: el color del marco cubre todo el
cuadro y el interior oscuro se recorta con una forma concéntrica a la de iOS, así el marco se ve parejo,
también en las esquinas. El diseño (letras, rayas, colores) es el mismo de icono-512.png."""
import os
import numpy as np
from PIL import Image

RAIZ = os.path.join(os.path.dirname(__file__), '..', '..', 'site', 'img', 'marca')
S = 180          # tamaño que pide iOS
K = 4            # se dibuja a 4x y se reduce para suavizar la curva


def squircle(n, inset, exp=5.0):
    """Máscara tipo iOS (superelipse) de n×n, encogida 'inset' px por lado."""
    c = (n - 1) / 2
    r = n / 2 - inset
    y, x = np.mgrid[0:n, 0:n]
    v = (np.abs(x - c) / r) ** exp + (np.abs(y - c) / r) ** exp
    return Image.fromarray(((v <= 1) * 255).astype('uint8'))


def hacer(d):
    src = Image.open(os.path.join(RAIZ, d, 'icono-512.png')).convert('RGBA')
    marco = src.getpixel((5, 256))[:3]
    fondo = src.getpixel((40, 256))[:3]
    borde = 12                                   # ancho del marco en icono-512
    interior = src.crop((borde, borde, 512 - borde, 512 - borde))
    n = S * K
    b = round(S * 0.032) * K                     # marco un poco más grueso que el original (2.3 %) para que la máscara no lo coma
    lienzo = Image.new('RGB', (n, n), marco)
    capa = Image.new('RGB', (n, n), fondo)
    m = n - 2 * b
    capa.paste(interior.resize((m, m), Image.LANCZOS).convert('RGB'), (b, b), interior.resize((m, m), Image.LANCZOS))
    lienzo.paste(capa, (0, 0), squircle(n, b))
    out = lienzo.resize((S, S), Image.LANCZOS)
    out.save(os.path.join(RAIZ, d, 'apple-touch-180.png'))
    return out


if __name__ == '__main__':
    for d in ('liga-mayor', 'lfa', 'intermedia'):
        if os.path.exists(os.path.join(RAIZ, d, 'icono-512.png')):
            hacer(d)
            print('ok', d)
