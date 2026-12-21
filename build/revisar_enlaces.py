"""Revisión después de generar el sitio (solo reporta, no detiene la publicación):
- enlaces a /jugadores/ cuyo texto no coincide con el perfil (p. ej. dos jugadores con el mismo número en el mismo equipo)
- enlaces internos rotos e imágenes que no existen
- botones «Ver repetición» que no llevan a un video"""
import collections, glob, html, json, os, re, unicodedata

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site')
nz = lambda s: unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()
POS = {'qb', 'rb', 'wr', 'te', 'ol', 'dl', 'lb', 'db', 'cb', 'fs', 'ss', 'de', 'dt', 'fb', 'ls', 'olb', 'ilb', 'mlb', 'og', 'ot', 'kr', 'pr', 'iol', 'edge', 'idl', 'ath'}


def main():
    os.chdir(SITE)
    red = set()
    rf = os.path.join(SITE, '..', 'build', 'data', 'redirecciones.json')
    if os.path.exists(rf):
        red |= set(json.load(open(rf, encoding='utf-8')))
    nombre, rotos, imgs, rep = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for f in glob.glob('**/*.html', recursive=True):
        s = re.sub(r'<script.*?</script>', '', open(f, encoding='utf-8').read(), flags=re.S)
        for slug, inner in re.findall(r'<a[^>]+href="/jugadores/([^"/#?]+)/"[^>]*>(.*?)</a>', s, flags=re.S):
            if slug in ('historicos', 'comparar'):
                continue
            toks = [t for t in re.findall(r'[a-z]+', nz(html.unescape(re.sub(r'<[^>]+>', ' ', inner)))) if t not in POS and len(t) > 1]
            if toks and not set(toks) & set(slug.split('-')):
                nombre[(re.sub(r'<[^>]+>', '', inner).strip()[:40], slug)] += 1
        for u in re.findall(r'href="(/[^"#?]*)"', s):
            p = u if u.endswith('/') or '.' in u.rsplit('/', 1)[-1] else u + '/'
            if not os.path.exists('.' + p + ('index.html' if p.endswith('/') else '')) and u not in red and p not in red:
                rotos[u] += 1
        for u in re.findall(r'<img[^>]+src="(/[^"?]+)', s):
            if not os.path.exists('.' + u):
                imgs[u] += 1
        for u in re.findall(r'href="([^"]+)"[^>]*>Ver repetición', s):
            if not re.search(r'youtube\.com/(?:watch|live/|shorts/)|youtu\.be/|/videos/|fb\.watch/|facebook\.com/(?:watch|reel/)', u):
                rep[u] += 1
    for tit, C in (('Enlace a un perfil que no coincide con el nombre', nombre), ('Enlace interno roto', rotos), ('Imagen que no existe', imgs), ('«Ver repetición» que no es un video', rep)):
        print(f'{tit}: {len(C)}')
        for k, n in C.most_common(15):
            print('  ', n, k)


if __name__ == '__main__':
    main()
