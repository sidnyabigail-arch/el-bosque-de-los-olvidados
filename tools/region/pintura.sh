#!/usr/bin/env bash
# Uso: pintura.sh <región> rejillas [paso=100]
#      pintura.sh <región> detalle <nombre> <ancho>x<alto>+<x>+<y> [escala=3] [rejilla_px=0]
#
# Prepara la pintura de concepto para medirla. Deja los archivos en la carpeta de referencia de la región
# (REGION_REFERENCIA, o «referencia» junto a la captura de Unity).
#   rejillas  La pintura entera con rejilla cada <paso> px y cinco cuadrantes ampliados ×2 con rejilla de 50 px.
#   detalle   Un recorte ampliado, det-<nombre>.jpg; con rejilla_px, lleva rejilla para medir tamaños.
# Los números de la rejilla son siempre píxeles de la pintura original, aunque el recorte esté ampliado.
# No pisa un archivo que ya exista, salvo con FORZAR=1.
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: pintura.sh <región> rejillas|detalle ...}"; shift
cd "$RAIZ"
REF=${REGION_REFERENCIA:-$(dirname "$REGION_VISTA")/referencia}
mkdir -p "$REF"
read -r W H < <(magick identify -format "%w %h\n" "$REGION_CONCEPTO")

# recorta <x> <y> <ancho> <alto> <escala> <paso de rejilla o 0> <salida>
recorta(){
  local x=$1 y=$2 w=$3 h=$4 e=$5 paso=$6 out=$7 d="" i extra=()
  if [ -e "$out" ] && [ -z "$FORZAR" ]; then echo "ya existe: $out (FORZAR=1 para rehacerlo)"; return; fi
  if [ "$paso" -gt 0 ]; then
    for (( i = (x + paso - 1) / paso * paso; i <= x + w; i += paso )); do
      d="$d stroke #00e5ffa0 fill none line $(( (i - x) * e )),0 $(( (i - x) * e )),$(( h * e )) stroke none fill #ffff66 text $(( (i - x) * e + 3 )),13 '$i'"
    done
    for (( i = (y + paso - 1) / paso * paso; i <= y + h; i += paso )); do
      d="$d stroke #00e5ffa0 fill none line 0,$(( (i - y) * e )) $(( w * e )),$(( (i - y) * e )) stroke none fill #ffff66 text 3,$(( (i - y) * e - 3 )) '$i'"
    done
    extra=(-pointsize 13 -draw "$d")
  fi
  magick "$REGION_CONCEPTO" -crop "${w}x${h}+${x}+${y}" +repage -filter Lanczos -resize "$(( e * 100 ))%" "${extra[@]}" -quality 88 "$out" && echo "$out"
}

case ${1:-} in
  rejillas)
    paso=${2:-100}
    recorta 0 0 "$W" "$H" 1 "$paso" "$REF/00-concepto-rejilla-${paso}px.jpg"
    cw=$(( W * 55 / 100 )); ch=$(( H * 55 / 100 ))
    recorta 0 0 $cw $ch 2 50 "$REF/01-cuadrante-NO-rejilla-50px.jpg"
    recorta $(( W - cw )) 0 $cw $ch 2 50 "$REF/01-cuadrante-NE-rejilla-50px.jpg"
    recorta 0 $(( H - ch )) $cw $ch 2 50 "$REF/01-cuadrante-SO-rejilla-50px.jpg"
    recorta $(( W - cw )) $(( H - ch )) $cw $ch 2 50 "$REF/01-cuadrante-SE-rejilla-50px.jpg"
    recorta $(( (W - cw) / 2 )) $(( (H - ch) / 2 )) $cw $ch 2 50 "$REF/01-cuadrante-C-rejilla-50px.jpg" ;;
  detalle)
    nombre=${2:?Falta el nombre del detalle}; geo=${3:?Falta el recorte <ancho>x<alto>+<x>+<y>}
    [[ "$geo" =~ ^([0-9]+)x([0-9]+)\+([0-9]+)\+([0-9]+)$ ]] || { echo "Recorte mal escrito: $geo (se espera 300x200+440+690)"; exit 2; }
    recorta "${BASH_REMATCH[3]}" "${BASH_REMATCH[4]}" "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${4:-3}" "${5:-0}" "$REF/det-$nombre.jpg" ;;
  *) echo "Uso: pintura.sh <región> rejillas [paso] | detalle <nombre> <ancho>x<alto>+<x>+<y> [escala] [rejilla_px]"; exit 2 ;;
esac
