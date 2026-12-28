#!/usr/bin/env bash
# Arma el sitio completo con la copia de la hoja (build/data/hoja), sin publicar nada, y corre todas las revisiones.
# Uso: bash build/probar.sh     → revisar site/ y build/data/validacion.txt
# Al terminar, para descartar lo generado:  git checkout -- site && git clean -fdq site
set -e
cd "$(dirname "$0")/.."
H=build/data/hoja
[ -d "$H" ] || { echo "Falta $H: se crea en la primera publicación (build/snapshot.py)."; exit 1; }
python3 build/staff.py --local "$H" || true
python3 build/movs_onefa.py --local "$H" || true
python3 build/validar.py --local "$H" || true
python3 build/generate.py --local "$H"
python3 build/jugadores.py --local "$H"
python3 build/coaches.py
python3 build/movimientos.py
python3 build/lfa_api_txt.py "$(python3 build/temporada.py lfa)" || true
python3 build/lfa.py --local "$H"
python3 build/intermedia.py
python3 build/archivo.py
python3 build/layout.py
python3 build/revisar_enlaces.py || true
echo "Listo. Avisos de datos: build/data/validacion.txt"
