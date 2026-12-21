"""Redes del sitio. Deja vacío lo que no exista; el pie de página y /contacto/ solo muestran las que tengan enlace.
Ejemplo: INSTAGRAM = 'https://www.instagram.com/ligamayorunofficial/'"""
INSTAGRAM = 'https://www.instagram.com/unofficial.football.mex/'
FACEBOOK = 'https://www.facebook.com/profile.php?id=61597551245859'


def links():
    return [(n, u) for n, u in (('Instagram', INSTAGRAM), ('Facebook', FACEBOOK)) if u]


# Tarjetas «Síguenos» (mismo componente .cta2 del sitio): al final de cada página y en el menú «Más»
DESC = {'Instagram': ('@unofficial.football.mex', 'Resultados, datos y gráficos del fútbol americano mexicano'),
        'Facebook': ('Unofficial Football', 'Las publicaciones del sitio y avisos de cada semana')}


def follow_html():
    L = links()
    if not L:
        return ''
    cards = ''.join(f'<a href="{u}" target="_blank" rel="noopener"><b>{n} · {DESC[n][0]}</b><span>{DESC[n][1]}</span></a>' for n, u in L)
    return (f'<section class="follow" aria-label="Redes sociales"><h2 class="follow-h">Síguenos en redes</h2><div class="cta2">{cards}</div></section>')
