#!/usr/bin/env bash
# Uso: clip.sh <etiqueta> <punto> <fase> <segundos> [--region valdara] [--n 8] [--sin-efectos | --con-efectos]
#
# Movimiento sin vídeo (contrato 3 del plan «Luz viva»): en Play lleva al gato al punto, pone la fase y graba una
# secuencia a paso fijo (Time.captureDeltaTime = 1/30 s, así el resultado no depende de lo rápido que vaya el Editor) de N
# fotogramas repartidos en <segundos> de juego. Captura lo que enseña la ventana Game (como album.sh).
# Deja en Art/Luz/album/<región>/<etiqueta>/clips/:
#   <punto>_<fase>_<s>s_fNN.jpg  cada fotograma
#   <punto>_<fase>_<s>s.jpg      la tira: los N fotogramas en una sola imagen, con el segundo de juego de cada uno
# Fuera de Valdara la fase es «unica». Una toma de Play, con las reglas de lib.sh.
#
# Ejemplos:
#   tools/luz/clip.sh 00-base claro_mojon tarde 4          # hojas y motas en el claro, 8 fotogramas en 4 s
#   tools/luz/clip.sh o1-ocultacion plaza tarde 1 --n 8    # transición de la ocultación
source "$(dirname "$0")/lib.sh"

etiqueta=${1:?Uso: clip.sh <etiqueta> <punto> <fase> <segundos> [--region valdara] [--n 8]}
punto=${2:?Falta el punto}; fase=${3:?Falta la fase}; segundos=${4:?Faltan los segundos}
shift 4
region=valdara; n=8
while [ $# -gt 0 ]; do
  case "$1" in
    --region) region=$2; shift 2 ;;
    --n) n=$2; shift 2 ;;
    --sin-efectos) LUZ_EFECTOS=off; shift ;;
    --con-efectos) LUZ_EFECTOS=on; shift ;;
    *) echo "No entiendo «$1»"; exit 2 ;;
  esac
done
region_valida "$region" || exit 2
[[ "$segundos" =~ ^[0-9]+([.][0-9]+)?$ ]] || { echo "Los segundos son un número (4, 1.5)"; exit 2; }
[[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -ge 2 ] && [ "$n" -le 32 ] || { echo "--n entre 2 y 32"; exit 2; }
if [ "$region" != valdara ] && [ "$fase" != unica ]; then echo "Aviso: $region no tiene fases; fase «unica»."; fase=unica; fi
case "$fase" in tarde|noche|amanecer|unica) ;; *) echo "Fase desconocida «$fase»"; exit 2 ;; esac
linea=$(puntos_region "$region" "$punto")
[ -n "$linea" ] || exit 2

DEST="$ALBUM/$region/$etiqueta/clips"
TRAB="$LUZ_TMP/clip_${region}_$$"
mkdir -p "$DEST" "$TRAB"
nombre="${punto}_${fase}_${segundos}s"
echo "$linea|$fase|$nombre" > "$TRAB/tomas.txt"
echo "Clip «$nombre» de $region: $n fotogramas en $segundos s de juego, paso fijo de 1/30 s"

for intento in 1 2 3 4 5 6; do
  toma "$region" "$TRAB/tomas.txt" "$TRAB/cap" 0 0 "$segundos" "$n"
  rc=$?
  [ "$rc" = 3 ] && { luz_log "Espero 60 s y lo vuelvo a pedir"; sleep 60; continue; }
  break
done
[ -f "$TRAB/cap/resultados.tsv" ] || { echo "El clip no se hizo"; exit 1; }

args=()
# El mismo redondeo que toma.cs: cada fotograma, K pasos de 1/30 s.
paso=$(awk -v s="$segundos" -v n="$n" 'BEGIN { k = int(s / (n - 1) * 30 + 0.5); if (k < 1) k = 1; printf "%.4f", k / 30 }')
for ((k = 0; k < n; k++)); do
  png=$(printf '%s/cap/%s_f%02d.png' "$TRAB" "$nombre" "$k")
  jpg=$(printf '%s/%s_f%02d.jpg' "$DEST" "$nombre" "$k")
  [ -f "$png" ] || continue
  magick "$png" -quality 90 "$jpg" && rm -f "$png"
  args+=(-label "$(awk -v k="$k" -v p="$paso" 'BEGIN { printf "%.2f s", k * p }')" "$jpg")
done
[ ${#args[@]} -gt 0 ] || { echo "No llegó ningún fotograma"; exit 1; }
columnas=$(( n > 4 ? (n + 1) / 2 : n ))
magick montage "${args[@]}" -tile "${columnas}x" -geometry '480x270+4+4' -background '#1c1c22' -fill '#e8e8e8' -pointsize 18 \
  -title "$nombre · $region · $etiqueta" -quality 88 "$DEST/$nombre.jpg"
cut -f2-4,13,16 "$TRAB/cap/resultados.tsv"
echo "Tira: ${DEST#"$RAIZ"/}/$nombre.jpg ($(( ${#args[@]} / 3 )) fotogramas)"
