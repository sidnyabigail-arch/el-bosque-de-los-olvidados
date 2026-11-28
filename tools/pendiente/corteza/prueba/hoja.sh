#!/usr/bin/env bash
# hoja.sh <salida.jpg> <filtro> [columnas]: hoja de contacto, en orden de nombre, de las capturas del registrador cuyo nombre
# contiene <filtro> (p. ej. «c1_c_a1r» = el primer ataque de raíces de la tanda combate), con el momento debajo de cada viñeta.
# La salida va a capturas/ de esta carpeta (lo que dura); las ráfagas siguen en /home/usuario/tmp-rescatado-2026-11-21/corteza-capturas.
set -euo pipefail
CAP=/home/usuario/tmp-rescatado-2026-11-21/corteza-capturas
HOJAS=/home/usuario/Projects/Game/tools/pendiente/corteza/prueba/capturas
out=$1; filtro=$2; cols=${3:-4}
mapfile -t all < <(ls "$CAP"/*"$filtro"*.jpg "$CAP"/*"$filtro"*.png 2>/dev/null | grep -v _pantalla | sort)
[ ${#all[@]} -gt 0 ] || { echo "ninguna captura con «$filtro»"; exit 1; }
args=()
for f in "${all[@]}"; do
  b=$(basename "$f"); b=${b%.*}
  label=$(echo "$b" | sed -E -e 's/^[a-z]+[0-9]+_//' -e 's/_1aviso([0-9])/ aviso \1/' -e 's/_2golpe([0-9])/ golpe \1/' -e 's/_3recupera([0-9])/ recupera \1/' \
    -e 's/_derrota([0-9]+)/ derrota \1/' -e 's/^c_//' -e 's/a([0-9]+)r/ataque \1 raíces/' -e 's/a([0-9]+)b/ataque \1 barrido/')
  # Segundos de cada captura de la derrota (registrador.cs).
  if [[ "$label" =~ derrota\ ([0-9]+) ]]; then
    seg=(0,1 0,5 1,0 1,5 2,0 2,5 3,0 3,6 4,3 4,7 5,1 5,5 6,2); i=$((10#${BASH_REMATCH[1]}))
    label="${label/derrota ${BASH_REMATCH[1]}/derrota ${seg[$i]} s}"
  fi
  args+=(-label "$label" "$f")
done
magick montage "${args[@]}" -tile "${cols}x" -geometry 560x315+5+5 -pointsize 20 -background "#202020" -fill "#f0e8d8" "$HOJAS/$out"
echo "$HOJAS/$out (${#all[@]} viñetas)"
