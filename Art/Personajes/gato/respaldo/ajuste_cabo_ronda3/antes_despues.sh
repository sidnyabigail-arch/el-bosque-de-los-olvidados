#!/usr/bin/env bash
# Ronda 2 (arriba) y ronda 3 (abajo) de cada comparación, con rótulo, en vistas/accesorios/antes_despues/.
set -euo pipefail
V=/home/usuario/Projects/Game/Art/Personajes/gato/vistas/accesorios
mkdir -p "$V/antes_despues"
for n in cmp_cabo cmp_bufanda_cuello cmp_caida_hombro cmp_accesorios montado tamano_juego; do
  a="$V/ronda2/$n.jpg"; b="$V/$n.jpg"
  [ -f "$a" ] && [ -f "$b" ] || continue
  w=$(magick identify -format "%w" "$b")
  magick \( "$a" -resize "${w}x" -gravity northwest -background "#222" -splice 0x34 -fill white -pointsize 26 -annotate +10+4 "ronda 2" \) \
         \( "$b" -gravity northwest -background "#222" -splice 0x34 -fill white -pointsize 26 -annotate +10+4 "ronda 3" \) \
         -append -quality 88 "$V/antes_despues/$n.jpg"
done
ls "$V/antes_despues"
