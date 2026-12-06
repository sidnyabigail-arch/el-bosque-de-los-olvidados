#!/usr/bin/env bash
# Uso: mide.sh <región> <punto> [fase] [--muestras 240] [--sin 'C#'] [--con 'C#'] [--rondas 2] [--nota texto]
#              [--sin-efectos | --con-efectos]   (reflejos, vida y clima de la etapa 1 apagados o en alto; ver album.sh)
#
# Coste de un punto en Play (sección 9 del plan «Luz viva»): tiempo de fotograma (mediana y percentil 95 de
# Time.unscaledDeltaTime, recogido en Application.onBeforeRender, sin los fotogramas que se comen los script eval),
# llamadas de dibujo, triángulos y SetPass (medianas de UnityEditor.UnityStats). Ventana Game a 1920×1080 sin VSync; la
# resolución real va en cada línea (columna «res»): si no es 1920x1080, la medida NO vale para el presupuesto.
#
# Puesto y quitado, en la misma toma y en el mismo punto: --sin y --con son C# que se ejecuta en Play (con `script eval`)
# para quitar y poner el efecto, p. ej. el componente de volumen a 0 y a su valor. Orden: base (como esté), y luego
# --rondas veces sin → con. Acaba siempre con «con». Si el código no lleva «return», se le añade.
# Cada medida se apunta también en Art/Luz/medidas.tsv.
#
# Ejemplos:
#   tools/luz/mide.sh valdara plaza tarde
#   tools/luz/mide.sh valdara claro_mojon tarde --nota "luz volumétrica alta" \
#     --sin 'UnityEngine.Object.FindAnyObjectByType<ElBosque.Rendering.VolumetricLight>().enabled = false;' \
#     --con 'UnityEngine.Object.FindAnyObjectByType<ElBosque.Rendering.VolumetricLight>().enabled = true;'
source "$(dirname "$0")/lib.sh"

region=${1:?Uso: mide.sh <región> <punto> [fase] [--muestras 240] [--sin 'C#'] [--con 'C#'] [--rondas 2] [--nota texto]}
punto=${2:?Falta el punto}
shift 2
fase=""
[ $# -gt 0 ] && [[ "$1" != --* ]] && { fase=$1; shift; }
muestras=240; sin=""; con=""; rondas=2; nota=""
while [ $# -gt 0 ]; do
  case "$1" in
    --muestras) muestras=$2; shift 2 ;;
    --sin) sin=$2; shift 2 ;;
    --con) con=$2; shift 2 ;;
    --rondas) rondas=$2; shift 2 ;;
    --nota) nota=$2; shift 2 ;;
    --sin-efectos) LUZ_EFECTOS=off; shift ;;
    --con-efectos) LUZ_EFECTOS=on; shift ;;
    *) echo "No entiendo «$1»"; exit 2 ;;
  esac
done
region_valida "$region" || exit 2
[ -n "$fase" ] || { [ "$region" = valdara ] && fase=tarde || fase=unica; }
[ -n "$LUZ_EFECTOS" ] && nota="${nota:+$nota; }efectos etapa 1 $LUZ_EFECTOS"
if [ "$region" != valdara ] && [ "$fase" != unica ]; then echo "Aviso: $region no tiene fases; fase «unica»."; fase=unica; fi
case "$fase" in tarde|noche|amanecer|unica) ;; *) echo "Fase desconocida «$fase»"; exit 2 ;; esac
[[ "$muestras" =~ ^[0-9]+$ ]] && [ "$muestras" -ge 120 ] || { echo "--muestras: 120 o más"; exit 2; }
{ [ -n "$sin" ] && [ -z "$con" ]; } || { [ -z "$sin" ] && [ -n "$con" ]; } && { echo "--sin y --con van juntos"; exit 2; }
linea=$(puntos_region "$region" "$punto")
[ -n "$linea" ] || exit 2
con_return(){ [[ "$1" == *return* ]] && echo "$1" || echo "$1 return \"ok\";"; }

TRAB="$LUZ_TMP/mide_${region}_$$"
mkdir -p "$TRAB"
echo "$linea|$fase|${punto}_$fase" > "$TRAB/tomas.txt"
IFS='|' read -r _ _ _ _ _ modo <<< "$linea"
echo "$punto|-|-|-|-|$modo|$fase|${punto}_$fase" > "$TRAB/quieto.txt"

# Los pasos de la toma (lib.sh, toma, los llama ya en Play): base y rondas sin/con, cada uno con su gancho.
luz_pasos(){
  local salida=$3 r e
  pon_gancho "$TRAB/tomas.txt" "$salida/0_base" "$muestras" 0 0 0 60 && espera_gancho 100 || return 1
  [ -n "$sin" ] || return 0
  for ((r = 1; r <= rondas; r++)); do
    e=$(evl "$(con_return "$sin")" 60); luz_log "  sin ($r): $e"; sleep 1
    pon_gancho "$TRAB/quieto.txt" "$salida/${r}_1sin" "$muestras" 0 0 0 60 && espera_gancho 100 || return 1
    e=$(evl "$(con_return "$con")" 60); luz_log "  con ($r): $e"; sleep 1
    pon_gancho "$TRAB/quieto.txt" "$salida/${r}_2con" "$muestras" 0 0 0 60 && espera_gancho 100 || return 1
  done
}

for intento in 1 2 3 4 5 6; do
  toma "$region" "$TRAB/tomas.txt" "$TRAB/cap" "$muestras" 0 0 0
  rc=$?
  [ "$rc" = 3 ] && { luz_log "Espero 60 s y lo vuelvo a pedir"; sleep 60; continue; }
  break
done

registro="$RAIZ/Art/Luz/medidas.tsv"
mkdir -p "$(dirname "$registro")"
[ -f "$registro" ] || echo "fecha	region	punto	fase	estado	mediana_ms	p95_ms	max_ms	validos	descartados	llamadas	triangulos	setpass	resolucion	modo	nota" > "$registro"
fecha=$(date '+%Y-%m-%d %H:%M')
tabla="$TRAB/tabla.tsv"
echo "estado	mediana_ms	p95_ms	max_ms	válidos	desc.	llamadas	triángulos	setpass	res	modo	nota" > "$tabla"
n=0
for d in $(cd "$TRAB/cap" 2>/dev/null && ls -d [0-9]*_* 2>/dev/null | sort); do
  f="$TRAB/cap/$d/resultados.tsv"
  [ -s "$f" ] || continue
  estado=${d#*_}; estado=${estado#[12]}
  [ "$d" != 0_base ] && estado="$estado ${d%%_*}"
  awk -F'\t' -v e="$estado" 'NR == 1 { print e"\t"$5"\t"$6"\t"$7"\t"$8"\t"$9"\t"$10"\t"$11"\t"$12"\t"$13"\t"$4"\t"$16 }' "$f" >> "$tabla"
  awk -F'\t' -v fe="$fecha" -v r="$region" -v p="$punto" -v fa="$fase" -v e="$estado" -v no="$nota" \
    'NR == 1 { nn = $16; if (no != "") nn = no (nn != "" ? "; " nn : ""); print fe"\t"r"\t"p"\t"fa"\t"e"\t"$5"\t"$6"\t"$7"\t"$8"\t"$9"\t"$10"\t"$11"\t"$12"\t"$13"\t"$4"\t"nn }' "$f" >> "$registro"
  n=$((n + 1))
done
[ "$n" -gt 0 ] || { echo "No se midió nada"; exit 1; }
echo
echo "Medida de $region · $punto · $fase${nota:+ · $nota}"
column -t -s $'\t' "$tabla"
if [ -n "$sin" ]; then
  awk -F'\t' 'NR > 1 && $1 ~ /^sin/ { s += $2; ls += $7; ts += $8; ns++ } NR > 1 && $1 ~ /^con/ { c += $2; lc += $7; tc += $8; nc++ }
    END { if (ns && nc) printf "con − sin (media de %d rondas): %+.2f ms de mediana, %+d llamadas, %+d triángulos\n", nc, c / nc - s / ns, lc / nc - ls / ns, tc / nc - ts / ns }' "$tabla"
fi
res=$(awk -F'\t' 'NR > 1 { print $10 }' "$tabla" | sort -u | tr '\n' ' ')
[ "$(echo $res)" = "${LUZ_W}x${LUZ_H}" ] && echo "Resolución real: $res" || echo "ATENCIÓN: medido a $res, NO a ${LUZ_W}×${LUZ_H}: no vale para el presupuesto"
echo "Apuntado en ${registro#"$RAIZ"/}"
