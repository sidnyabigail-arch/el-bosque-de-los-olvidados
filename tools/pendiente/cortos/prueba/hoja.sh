#!/usr/bin/env bash
# hoja.sh <etiqueta> <cada N capturas> <salida.jpg>: hoja de contacto de una ráfaga del registrador, en orden, con el segundo
# del corto debajo de cada viñeta (las «finN» son las de después, ya jugando).
set -euo pipefail
CAP=/home/usuario/tmp-rescatado-2026-11-21/cortos-capturas
tag=$1; every=${2:-2}; out=$3
mapfile -t all < <(ls "$CAP"/"$tag"_[0-9]*.png 2>/dev/null | sort; ls "$CAP"/"$tag"_fin*.png 2>/dev/null | sort)
pick=(); i=0
for f in "${all[@]}"; do
  case "$f" in *_fin*|*d[0-9][0-9].png) pick+=("$f");; *) [ $((i % every)) -eq 0 ] && pick+=("$f"); i=$((i+1));; esac
done
args=()
for f in "${pick[@]}"; do
  b=$(basename "$f" .png); s=${b#"$tag"_}
  case "$s" in fin*) label="después ${s#fin}";; *d[0-9][0-9]) label="línea ${s##*d}";; *) label="$(echo "$s" | sed -E 's/^0*([0-9]+)([0-9]{2})$/\1,\2/;s/^,/0,/') s";; esac
  args+=(-label "$label" "$f")
done
magick montage "${args[@]}" -tile 5x -geometry 480x270+6+6 -pointsize 22 -background "#202020" -fill "#f0e8d8" "$out"
echo "$out (${#pick[@]} viñetas)"
