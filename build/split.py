"""Solo al publicar (no se guarda en el repo): saca el código y los estilos grandes de la portada y de la Nacional
(y los estilos que se repiten en las demás páginas) a archivos aparte en /assets/ con nombre por contenido, para que el navegador los guarde y la página pese menos.
Las fuentes siguen siendo site/index.html y site/nacional/index.html con todo adentro (así las editan los scripts)."""
import hashlib, os, re

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
MIN = 20000


def asset(kind, name, body):
    h = hashlib.sha1(body.encode('utf-8')).hexdigest()[:10]
    rel = f'/assets/{name}-{h}.{kind}'
    fp = os.path.join(SITE, rel.lstrip('/'))
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w', encoding='utf-8').write(body)
    return rel


def split(path, name):
    fp = os.path.join(SITE, path)
    if not os.path.exists(fp):
        return
    h = open(fp, encoding='utf-8').read()
    n0 = len(h)
    for m in sorted(re.finditer(r'<script>(.*?)</script>', h, re.S), key=lambda m: -len(m.group(1))):
        if len(m.group(1)) >= MIN:
            rel = asset('js', name, m.group(1))
            h = h.replace(m.group(0), f'<script src="{rel}"></script>', 1)
    for m in sorted(re.finditer(r'<style>(.*?)</style>', h, re.S), key=lambda m: -len(m.group(1))):
        if len(m.group(1)) >= MIN:
            rel = asset('css', name, m.group(1))
            h = h.replace(m.group(0), f'<link rel="stylesheet" href="{rel}">', 1)
    open(fp, 'w', encoding='utf-8').write(h)
    print(f'{path}: {n0:,} -> {len(h):,} bytes')


def shared_css(min_len=1500, min_pages=3):
    """Los estilos que se repiten igual en muchas páginas (equipos, partidos, jugadores...) se sacan a un archivo
    en /assets/ que el navegador descarga una sola vez, en lugar de venir dentro de cada página."""
    files = []
    for root, _, fs in os.walk(SITE):
        if os.sep + 'assets' in root:
            continue
        for f in fs:
            if f.endswith('.html'):
                files.append(os.path.join(root, f))
    count = {}
    for fp in files:
        for m in re.finditer(r'<style>(.*?)</style>', open(fp, encoding='utf-8').read(), re.S):
            if len(m.group(1)) >= min_len:
                count[m.group(1)] = count.get(m.group(1), 0) + 1
    common = {body: asset('css', 'p', body) for body, n in count.items() if n >= min_pages}
    before = after = 0
    for fp in files:
        h = open(fp, encoding='utf-8').read()
        before += len(h)
        h2 = re.sub(r'<style>(.*?)</style>', lambda m: f'<link rel="stylesheet" href="{common[m.group(1)]}">' if m.group(1) in common else m.group(0), h, flags=re.S)
        after += len(h2)
        if h2 != h:
            open(fp, 'w', encoding='utf-8').write(h2)
    print(f'estilos compartidos: {len(common)} archivos; páginas {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB')


if __name__ == '__main__':
    split('index.html', 'app')
    split(os.path.join('nacional', 'index.html'), 'nacional')
    shared_css()
