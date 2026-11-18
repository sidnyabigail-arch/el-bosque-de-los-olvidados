#!/usr/bin/env bash
# Uso: zonas.sh <región> "nombre|x|y|ancho|alto" ...
# Para cada zona (rectángulo en píxeles de la pintura) saca la misma zona en Unity al doble de resolución, con
# la cámara de la pintura, y la monta al lado del recorte de la pintura (pintura a la izquierda).
# Deja u_<nombre>.png y cmp_<nombre>.png en $TMP/zonas. Es la revisión de detalle: en la imagen entera no se
# ven los fallos de una pieza.
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: zonas.sh <región> \"nombre|x|y|ancho|alto\" ...}"; shift
turno_unity
unity_libre || { echo "Unity no está libre (cerrado o en Play): no capturo"; exit 1; }
abre_escena || exit 1
Z="$TMP/zonas"; mkdir -p "$Z"
for z in "$@"; do
  IFS='|' read -r nombre x y w h <<< "$z"
  ev "$REGION_REVISION.Capture(\"$Z/u_$nombre.png\", $((w*2)), $((h*2)), true, new UnityEngine.Rect(${x}f, ${y}f, ${w}f, ${h}f)); return \"ok\";" 200 >/dev/null
  magick \( "$RAIZ/$REGION_CONCEPTO" -crop "${w}x${h}+${x}+${y}" +repage -filter Lanczos -resize 1000x \) \( "$Z/u_$nombre.png" -resize 1000x \) +append "$Z/cmp_$nombre.png" && echo "$Z/cmp_$nombre.png"
done
