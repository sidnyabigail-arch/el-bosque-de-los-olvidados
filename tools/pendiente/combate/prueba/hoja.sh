#!/usr/bin/env bash
# hoja.sh <carpeta de ráfagas> <ráfaga> <cada N> <salida.jpg> [recorte WxH] [desde] [hasta] [columnas]: tira de fotogramas de
# una ráfaga del registrador, en orden, con el fotograma, el tiempo de juego, el timeScale, la fase del gato y el estado de la
# Corteza debajo de cada viñeta (de <ráfaga>_indice.txt). Recorta alrededor del centro (donde la cámara pone al gato); las de
# pantalla se reducen enteras.
set -uo pipefail
dir=$1; tag=$2; every=${3:-1}; out=$4; crop=${5:-560x420}; from=${6:-0}; to=${7:-9999}; cols=${8:-6}
tmp=$(mktemp -d)
cells=(); k=0
while IFS= read -r l; do
  name=${l%% |*}; n=${name##*_}; n=$((10#$n))
  if [ "$n" -lt "$from" ] || [ "$n" -gt "$to" ]; then continue; fi
  if [ $(( (n - from) % every )) -ne 0 ]; then continue; fi
  f=""; for e in jpg png; do [ -f "$dir/$name.$e" ] && f="$dir/$name.$e"; done
  [ -n "$f" ] || continue
  head=$(echo "$l" | awk -F' [|] ' '{print $2}')
  frame=$(echo "$head" | awk '{print $1}'); t=$(echo "$head" | awk '{print $2}'); ts=$(echo "$head" | awk '{print $4}')
  phase=$(echo "$l" | awk -F' [|] ' '{print $3}' | sed -E 's/^gato [^ ]+ [^ ]+ (y[0-9]+) (v[0-9.]+) /\1 \2 /; s/ paso-?[0-9]+ t/ t/; s/ vida[0-9]+$//')
  kk=$(echo "$l" | grep -oE 'corteza [A-Za-z]+ [0-9.]+ vida[0-9]' | sed 's/^corteza //' || true)
  extra=""; echo "$l" | grep -q PARADA && extra=" PARADA"
  c="$tmp/$(printf %04d $k).jpg"
  if [[ "$f" == *.png ]]; then magick "$f" -resize 560x "$c"; else magick "$f" -gravity center -crop "$crop+0+0" +repage "$c"; fi
  label="f$frame  t$t  ×$ts$extra"$'\n'"$phase"; [ -n "$kk" ] && label="$label"$'\n'"Corteza $kk"
  cells+=(-label "$label" "$c"); k=$((k + 1))
done < "$dir/${tag}_indice.txt"
[ "$k" -gt 0 ] || { echo "sin viñetas"; exit 1; }
magick montage "${cells[@]}" -tile "${cols}x" -geometry +4+4 -pointsize 15 -background "#1c1c1c" -fill "#f0e8d8" "$out"
echo "$out ($k viñetas)"
