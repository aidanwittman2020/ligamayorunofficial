# Cambio de temporada (lista de pasos)

1. `build/data/temporada.json`: año de la ONEFA, de la LFA, fecha de arranque de la LFA y de la Intermedia.
   Todo lo que dice «temporada» en el sitio sale de aquí.
2. LFA: el conector oficial (`lfa_api.py`) baja la temporada de `temporada.json` sola. Los archivos de estadísticas
   de la temporada que termina (`lfa_stats_AAAA.txt`, `lfa_partidos_AAAA.txt`) se quedan como archivo.
3. Draft: nueva pestaña `Draft_AAAA` en la hoja de la LFA y `DRAFT_YEAR` en `draft_res.py`.
4. ONEFA: nuevas pestañas de juegos y líderes en la hoja; `archivo.py` guarda la temporada anterior en /AAAA/.
5. Correr `bash build/probar.sh` con la copia de la hoja y revisar `build/data/validacion.txt` antes de publicar.
