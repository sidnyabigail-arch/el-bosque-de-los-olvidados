#!/usr/bin/env bash
# Uso: compara.sh <región>
# Monta la pintura y la captura de Unity lado a lado (pintura a la izquierda) e imprime el tono global de las
# dos: gris medio, desviación y color medio. Si esas cifras no casan, no tiene sentido afinar colores sueltos.
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: compara.sh <región>}"
cd "$RAIZ"
magick \( "$REGION_CONCEPTO" -resize 1100x \) \( "$REGION_VISTA" -resize 1100x \) +append "$REGION_COMPARACION"
for f in "$REGION_CONCEPTO" "$REGION_VISTA"; do
  magick "$f" -colorspace Gray -format "gris: media %[fx:int(255*mean)] desv %[fx:int(255*standard_deviation)]  " info:
  magick "$f" -resize 1x1\! -format "rgb %[fx:int(255*r)],%[fx:int(255*g)],%[fx:int(255*b)]  ($f)\n" info:
done
echo "comparación: $REGION_COMPARACION"
