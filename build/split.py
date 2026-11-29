"""Solo al publicar (no se guarda en el repo): saca el código y los estilos grandes de la portada y de la Nacional a
archivos aparte en /assets/ con nombre por contenido, para que el navegador los guarde y la página pese menos.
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


if __name__ == '__main__':
    split('index.html', 'app')
    split(os.path.join('nacional', 'index.html'), 'nacional')
