#!/usr/bin/env bash
# Uso: muestra.sh <imagen> <ancho>x<alto>+<x>+<y> [colores]
# Colores dominantes de un recorte (k-medias), de más a menos píxeles: «píxeles:(r,g,b)». Sirve para medir un
# material en la pintura y el mismo sitio en la captura de Unity, y corregir por la diferencia.
magick "$1" -crop "$2" +repage -kmeans "${3:-4}" -format "%c" histogram:info: 2>/dev/null | sort -rn |
  awk '{gsub(/[()]/,"",$2); split($2,c,","); printf "%d:(%d,%d,%d) ", $1, c[1], c[2], c[3]} END {print ""}'
