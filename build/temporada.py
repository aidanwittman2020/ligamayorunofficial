"""Temporadas vigentes del sitio, leídas de build/data/temporada.json (una sola fuente; ver ese archivo)."""
import json, os

_T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'temporada.json'), encoding='utf-8'))
ONEFA = int(_T['onefa'])
LFA = int(_T['lfa'])
LFA_INICIO = _T['lfa_inicio']
INTERMEDIA = int(_T['intermedia'])

if __name__ == '__main__':   # para el flujo de publicación: `python3 build/temporada.py lfa`
    import sys
    print({'onefa': ONEFA, 'lfa': LFA, 'intermedia': INTERMEDIA}.get(sys.argv[1] if len(sys.argv) > 1 else 'lfa'))
