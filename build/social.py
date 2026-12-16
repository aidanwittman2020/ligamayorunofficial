"""Redes del sitio. Deja vacío lo que no exista; el pie de página y /contacto/ solo muestran las que tengan enlace.
Ejemplo: INSTAGRAM = 'https://www.instagram.com/ligamayorunofficial/'"""
INSTAGRAM = 'https://www.instagram.com/unofficial.football.mex/'
FACEBOOK = ''


def links():
    return [(n, u) for n, u in (('Instagram', INSTAGRAM), ('Facebook', FACEBOOK)) if u]
