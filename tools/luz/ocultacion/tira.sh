#!/usr/bin/env bash
set -eu
cuadros=$1
salida=$2
fuente=$(fc-match -f "%{file}" "Noto Sans")
etiquetas=()
for f in 00 04 08 12 16 22 28 34 40 45; do
  cuadro="$cuadros/transicion-$f.png"
  magick "$cuadro" -quality 91 "$salida/fotograma-$f.jpg"
  titulo=$(awk -F '\t' -v n="$((10#$f))" 'NR>1 && $1==n {printf "%.2f s · opacidad %.2f",n/60,$3}' "$salida/transicion.tsv" | tr . ,)
  miniatura="$cuadros/mini-$f.jpg"
  magick "$cuadro" -crop 940x691+490+157 +repage -resize 358x200 -gravity center -background '#1b1e22' -extent 360x202 \
    -gravity south -splice 0x38 -fill white -font "$fuente" -pointsize 18 -annotate +0+7 "$titulo" "$miniatura"
  etiquetas+=("$miniatura")
done
magick montage "${etiquetas[@]}" -tile 5x2 -geometry +0+0 -background '#1b1e22' "$cuadros/cuadricula.jpg"
magick "$cuadros/cuadricula.jpg" -background '#1b1e22' -gravity north -splice 0x44 -fill white -font "$fuente" \
  -pointsize 19 -gravity northwest -annotate +12+8 'Copa del árbol · Sandbox · ISO · paso fijo de 1/60 s' -quality 94 "$salida/tira-copa.jpg"
