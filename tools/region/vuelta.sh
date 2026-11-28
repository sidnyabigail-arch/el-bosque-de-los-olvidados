#!/usr/bin/env bash
# Uso: vuelta.sh <región> [Pieza ...]
#
# La vuelta a pie: mirar cada pieza a la altura del gato desde los cuatro lados, no solo desde la cámara de la
# pintura. Ahí se ven las fachadas sin dorso, los arcos sueltos sin nada detrás, las láminas vistas de canto y las
# cosas que se atraviesan (raíces por una baranda, un toldo dentro de un muro). La captura de la pintura no lo
# enseña nunca: todo eso queda detrás o de canto.
#
# Sin piezas, da la vuelta a todas las piezas de FBX de la escena con 2,5 m o más de huella (una instancia de cada,
# la mayor) y borra antes las vistas viejas. Con piezas (nombre de la malla o del objeto), solo a esas.
#   - Por pieza, cuatro vistas: <Pieza>_n.jpg, _e, _s y _o, con la cámara al norte (+z), este (+x), sur (−z) y oeste
#     (−x) de la pieza, a 1,1 m sobre su base, a una distancia según su tamaño y mirándola. El lado de la pintura
#     suele ser el sur: las otras tres vistas son las que nadie ha mirado.
#   - Prueba varias distancias por lado y descarta las que quedan tapadas (la cámara dentro de algo, o algo a menos
#     de 0,5 m). Si no hay ninguna limpia, la vista se llama <Pieza>_<lado>_tapada.jpg: mira por qué.
#   - Cuatro vistas generales a 8 m de altura desde los cuatro lados: general_n.jpg...
#   - indice.tsv con todas las piezas de FBX de la escena, su huella y las vistas hechas (lo lee auditoria.sh).
#   - Hojas de contacto con rótulos, 12 vistas por hoja (una pieza por fila): hoja_01.jpg...
# Todo en <carpeta de arte de la región>/vistas/vuelta/ (la carpeta de REGION_COMPARACION o REGION_VISTA).
# Después hay que ABRIR LAS HOJAS y mirarlas una a una: la herramienta solo hace las fotos.
#
# Unity: toma el turno, se niega si el Editor está en Play o si hay una escena abierta con cambios sin guardar,
# abre la escena de la región y al acabar vuelve a dejar abiertas las que había. No guarda nada.
# Variables: HUELLA (2.5 por defecto), ELBOSQUE_Y_AGUA (altura del agua si la región tiene REGION_AGUA=1).
source "$(dirname "$0")/comun.sh"
region=${1:?Uso: vuelta.sh <región> [Pieza ...]}; shift
carga_region "$region"
ARTE=$(dirname "${REGION_COMPARACION:-$REGION_VISTA}")
SALIDA="$RAIZ/${REGION_VISTAS:-$ARTE/vistas}/vuelta"
piezas=$(printf '%s|' "$@")
turno_unity
estado=$(ev 'if (UnityEditor.EditorApplication.isPlaying) return "PLAY"; for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++) { var s = UnityEngine.SceneManagement.SceneManager.GetSceneAt(i); if (s.isDirty) return "SUCIA " + s.path; } return "LIBRE " + UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)
case "$estado" in
  LIBRE*) previa=${estado#LIBRE } ;;
  PLAY*) echo "Unity está en Play: es alguien probando el juego. No toco nada; vuelve a intentarlo luego."; exit 1 ;;
  SUCIA*) echo "Hay una escena abierta con cambios sin guardar (${estado#SUCIA }): no la cierro. Vuelve a intentarlo luego."; exit 1 ;;
  *) echo "Unity no responde o está cerrado: $estado"; exit 1 ;;
esac
mkdir -p "$SALIDA"
agua=false; [ "${REGION_AGUA:-0}" = 1 ] && agua=true
codigo="$TMP/vuelta_$region.cs"
sed -e "s|@@ESCENA@@|Assets/_Project/Scenes/$REGION_ESCENA|" -e "s|@@SALIDA@@|$SALIDA|" -e "s/@@PIEZAS@@/$piezas/" \
    -e "s/@@HUELLA@@/${HUELLA:-2.5}/" -e "s/@@AGUA@@/$agua/" -e "s/@@YAGUA@@/${ELBOSQUE_Y_AGUA:-0}/" "$(dirname "$0")/vuelta.cs" > "$codigo"
echo "Vuelta a pie de «$region» ($REGION_ESCENA); escena abierta ahora: $previa"
( cd "$PROYECTO" && timeout 1830 unity command script eval --timeout 1800 --file "$codigo" 2>&1 | grep -v "claude-code-hint" | grep -vE "^\s+at " | tail -4 )
# Comprobación: Unity fuera de Play y la misma escena activa, sin cambios.
despues=$(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return (UnityEditor.EditorApplication.isPlaying ? "PLAY " : "") + s.path + (s.isDirty ? " (CON CAMBIOS)" : "");' 30)
[ "$despues" = "$previa" ] && echo "Escena activa devuelta: $despues" || echo "AVISO: la escena activa era $previa y ahora es $despues"

# Hojas de contacto: las generales y luego cada pieza en una fila (n, e, s, o), en el orden del índice.
[ -f "$SALIDA/indice.tsv" ] || { echo "No hay $SALIDA/indice.tsv: la vuelta no terminó"; exit 1; }
find "$SALIDA" -maxdepth 1 -name 'hoja_*.jpg' -delete
lista=()
for nombre in general $(awk -F'\t' 'NR > 2 && $7 != "-" { print $1 }' "$SALIDA/indice.tsv"); do
  for l in n e s o; do
    for f in "$SALIDA/${nombre}_$l.jpg" "$SALIDA/${nombre}_${l}_tapada.jpg"; do [ -f "$f" ] && lista+=("$f"); done
  done
done
n=0
for ((i = 0; i < ${#lista[@]}; i += 12)); do
  n=$((n + 1))
  magick montage -label '%t' "${lista[@]:i:12}" -tile 4x3 -geometry '480x270+6+6' -background '#1c1c22' -fill '#e0e0e0' \
    -pointsize 17 -quality 85 "$SALIDA/hoja_$(printf %02d $n).jpg"
done
echo "${#lista[@]} vistas en $n hojas: ${SALIDA#"$RAIZ"/}/hoja_*.jpg"
tapadas=$(find "$SALIDA" -maxdepth 1 -name '*_tapada.jpg' | wc -l)
[ "$tapadas" -gt 0 ] && echo "$tapadas vistas sin sitio limpio (*_tapada.jpg): mira qué tapa la cámara"
echo "Ahora abre las hojas y mira cada pieza: dorsos lisos, piezas planas, cosas que se atraviesan, láminas de canto."
