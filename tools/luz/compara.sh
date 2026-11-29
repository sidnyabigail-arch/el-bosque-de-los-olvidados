#!/usr/bin/env bash
# Uso: compara.sh <etiquetaA> <etiquetaB> [--region valdara] [--umbral 8]
#
# Parejas lado a lado de dos álbumes (album.sh) de la misma región: A a la izquierda, B a la derecha, con rótulo y el
# tiempo de fotograma de cada una. No usa Unity.
# Deja Art/Luz/album/<región>/comparaciones/<A>__<B>/<punto>_<fase>.jpg, una hoja de contacto por fase y resumen.txt:
#   - rmse_%:      diferencia media de color (RMSE normalizado, 0 = iguales)
#   - distintos_%: píxeles que cambian más del umbral (8 % por defecto; lo que se mueve —hojas, agua, pájaros— da algo)
#   - ms A, ms B:  mediana del tiempo de fotograma de cada toma
# Para dos álbumes seguidos sin cambios (aceptación del frente F0), lo que cuenta es que distintos_% quede bajo y que
# las diferencias, en la imagen de diferencias (dif/), estén solo en lo que se mueve.
#
# Ejemplo: tools/luz/compara.sh 00-base 01-haces
source "$(dirname "$0")/lib.sh"

a=${1:?Uso: compara.sh <etiquetaA> <etiquetaB> [--region valdara] [--umbral 8]}
b=${2:?Falta la etiqueta B}
shift 2
region=valdara; umbral=8
while [ $# -gt 0 ]; do
  case "$1" in
    --region) region=$2; shift 2 ;;
    --umbral) umbral=$2; shift 2 ;;
    *) echo "No entiendo «$1»"; exit 2 ;;
  esac
done
region_valida "$region" || exit 2
A="$ALBUM/$region/$a"; B="$ALBUM/$region/$b"
[ -d "$A" ] || { echo "No existe ${A#"$RAIZ"/}"; exit 2; }
[ -d "$B" ] || { echo "No existe ${B#"$RAIZ"/}"; exit 2; }
S="$ALBUM/$region/comparaciones/${a}__${b}"
mkdir -p "$S/dif"

ms(){ awk -F'\t' -v k="$2" 'NR > 1 && $1 == k { print $5; exit }' "$1/tiempos.tsv" 2>/dev/null; }

orden=$(puntos_region "$region" "" | cut -d'|' -f1)
resumen="$S/resumen.tsv"
echo "punto	fase	rmse_%	distintos_%	ms_A	ms_B" > "$resumen"
n=0
for p in $orden; do
  for f in tarde noche amanecer unica; do
    k="${p}_$f"
    [ -f "$A/$k.jpg" ] && [ -f "$B/$k.jpg" ] || continue
    # Mismo tamaño para comparar: B a la medida de A si hiciera falta.
    tam=$(magick identify -format '%wx%h' "$A/$k.jpg")
    rmse=$(magick compare -metric RMSE "$A/$k.jpg" \( "$B/$k.jpg" -resize "$tam!" \) null: 2>&1 | sed -n 's/.*(\([0-9.e-]*\)).*/\1/p')
    dist=$(magick compare -metric AE -fuzz "$umbral%" "$A/$k.jpg" \( "$B/$k.jpg" -resize "$tam!" \) "$S/dif/$k.jpg" 2>&1 | awk '{ print $1 }')
    total=$(magick identify -format '%[fx:w*h]' "$A/$k.jpg")
    rp=$(awk -v r="${rmse:-0}" 'BEGIN { printf "%.2f", r * 100 }')
    dp=$(awk -v d="${dist:-0}" -v t="$total" 'BEGIN { printf "%.2f", (t > 0 ? d / t * 100 : 0) }')
    ma=$(ms "$A" "$k"); mb=$(ms "$B" "$k")
    echo "$p	$f	$rp	$dp	${ma:--}	${mb:--}" >> "$resumen"
    magick \( "$A/$k.jpg" -resize 960x \) \( "$B/$k.jpg" -resize 960x \) +append \
      -gravity North -background '#1c1c22' -splice 0x34 -fill '#e8e8e8' -pointsize 22 \
      -annotate +0+5 "$k   ·   A: $a (${ma:-?} ms)   |   B: $b (${mb:-?} ms)   ·   distintos $dp %" \
      -quality 88 "$S/$k.jpg"
    n=$((n + 1))
  done
done
[ "$n" -gt 0 ] || { echo "No hay tomas comunes entre $a y $b"; exit 1; }
for f in tarde noche amanecer unica; do
  pares=()
  for p in $(awk -F'\t' -v f="$f" 'NR > 1 && $2 == f { print $1 }' "$resumen"); do pares+=("$S/${p}_$f.jpg"); done
  [ ${#pares[@]} -gt 0 ] || continue
  magick montage "${pares[@]}" -tile 2x -geometry '960x288+4+4' -background '#1c1c22' -quality 85 "$S/hoja_$f.jpg"
done
column -t -s $'\t' "$resumen" | tee "$S/resumen.txt"
echo "$n parejas en ${S#"$RAIZ"/}/ (diferencias en dif/, hojas hoja_<fase>.jpg)"
