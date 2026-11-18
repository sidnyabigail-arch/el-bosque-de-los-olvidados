#!/usr/bin/env bash
# Uso: cmp_pieza.sh <región> <pieza> <ancho>x<alto>+<x>+<y> <vista.png> [otra_vista.png ...]
#
# Monta el recorte de la pintura (a la izquierda) junto a las vistas previas de una pieza y lo guarda como
# cmp_<pieza>.jpg en la carpeta de vistas de la región (REGION_VISTAS, o «vistas» junto a la captura de Unity).
# Es la prueba de que la pieza se miró al lado de su referencia: piezas.sh avisa de las que no la tienen.
# El recorte va en píxeles de la pintura; las vistas, las que saca el kit de Blender con el prefijo de la pieza.
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: cmp_pieza.sh <región> <pieza> <ancho>x<alto>+<x>+<y> <vista.png> ...}"
pieza=${2:?Falta el nombre de la pieza}; geo=${3:?Falta el recorte de la pintura}; shift 3
[ $# -ge 1 ] || { echo "Falta al menos una vista previa de la pieza"; exit 2; }
cd "$RAIZ"
VISTAS=${REGION_VISTAS:-$(dirname "$REGION_VISTA")/vistas}
mkdir -p "$VISTAS"
alto=${CMP_ALTO:-720}
partes=( \( "$REGION_CONCEPTO" -crop "$geo" +repage -filter Lanczos -resize "x$alto" \) )
for v in "$@"; do
  [ -f "$v" ] || { echo "No existe la vista $v"; exit 2; }
  partes+=( \( "$v" -fuzz 4% -trim +repage -resize "x$alto" -bordercolor '#1c1c22' -border 14 \) )
done
magick "${partes[@]}" -background '#1c1c22' -gravity center +append -quality 86 "$VISTAS/cmp_$pieza.jpg" && echo "$VISTAS/cmp_$pieza.jpg"
