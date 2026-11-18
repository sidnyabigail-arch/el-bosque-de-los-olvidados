#!/usr/bin/env bash
# Uso: version.sh <región> "<qué enseña esta versión>"
#      version.sh <región> lista
#
# Guarda una versión intermedia del mapa de una región, como prueba de cómo se fue construyendo (el usuario
# quiere poder enseñar el camino, no solo el mapa terminado). Como mucho DOS por mapa: lo normal es una al
# cerrar la escena base (agua o suelo, caminos y bultos de prueba) y otra con las piezas integradas, antes del
# color y los efectos. La escena vigente sigue siendo la de siempre; las versiones no se editan.
#
# Cada versión deja:
#   ElBosque/Assets/_Project/Scenes/Versiones/<Escena>_v<N>_<fecha>.unity   la escena, que se puede abrir
#   ElBosque/Assets/_Project/Scenes/Versiones/<Escena>_v<N>_<fecha>/        copia de sus modelos, mallas,
#                                                                           materiales, texturas y ambiente
#   Art/<Región>/versiones/v<N>_<fecha>/                                    capturas y una nota
#
# La escena guardada apunta a las copias, así que sigue viéndose como estaba aunque el mapa avance. Lo que no
# se copia (sombreadores, scripts, el gato, piezas prestadas de otra región) es lo vivo del proyecto.
# Qué se copia: REGION_VERSIONAR si la región lo define (rutas o patrones relativos a Assets/_Project); si no,
# las carpetas de la región por convenio (Art/Models/<X>, Materials/<X>, Art/Textures/<X>, Settings/<X>_Ambiente.asset
# y los materiales sueltos «Materials/Greybox/<X> *.mat»), con <X> = nombre de la carpeta de REGION_FBX_DESTINO.
#
# No hace nada si Unity está en Play, si la escena tiene cambios sin guardar o si el mapa ya tiene dos versiones
# (FORZAR=1 para guardar una tercera; mejor borrar antes una que ya no sirva).
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: version.sh <región> \"<qué enseña esta versión>\" | lista}"; shift
ESCENA=${REGION_ESCENA%.unity}
BASE="$PROYECTO/Assets/_Project"
VERSIONES="$BASE/Scenes/Versiones"
ARTE="$RAIZ/$(dirname "$REGION_VISTA")"

lista(){ ls "$VERSIONES" 2>/dev/null | grep -E "^${ESCENA}_v[0-9]+_.*\.unity$"; }

if [ "${1:-}" = "lista" ] || [ -z "${1:-}" ]; then
  n=$(lista | wc -l)
  echo "$ESCENA: $n de 2 versiones guardadas"
  lista | sed 's/^/  /'
  for nota in "$ARTE"/versiones/*/NOTA.md; do [ -f "$nota" ] && sed -n '1p;3p' "$nota" | sed 's/^/  /'; done
  [ -z "${1:-}" ] && echo "Para guardar otra: version.sh <región> \"<qué enseña esta versión>\""
  exit 0
fi
DESCRIPCION=$1

n=$(lista | wc -l)
if [ "$n" -ge 2 ] && [ -z "${FORZAR:-}" ]; then
  echo "$ESCENA ya tiene $n versiones (el máximo acordado es 2 por mapa):"; lista | sed 's/^/  /'
  echo "Borra una que ya no sirva (su .unity, su carpeta y sus .meta) o repite con FORZAR=1."
  exit 1
fi
N=$(( n + 1 ))
while [ -n "$(ls "$VERSIONES" 2>/dev/null | grep -E "^${ESCENA}_v${N}_")" ]; do N=$(( N + 1 )); done
NOMBRE="${ESCENA}_v${N}_$(date +%F)"

turno_unity
unity_libre || { echo "Unity no está libre (cerrado o en Play): no hago nada"; exit 1; }
abre_escena || exit 1
[ "$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().isDirty.ToString();')" = "False" ] \
  || { echo "La escena tiene cambios sin guardar: guárdala o reconstrúyela antes de versionarla"; exit 1; }

# 1. Capturas del estado que se guarda.
SALIDA="$ARTE/versiones/v${N}_$(date +%F)"
mkdir -p "$SALIDA"
r=$(ev "if (UnityEditor.EditorApplication.isPlaying) return \"PLAY\"; $REGION_CAPTURAR return \"capturado\";" 300)
[ "$r" = "capturado" ] || { echo "No pude capturar ($r): no guardo la versión"; rmdir "$SALIDA" 2>/dev/null; exit 1; }
cd "$RAIZ"
magick "$REGION_VISTA" -quality 90 "$SALIDA/vista-concepto.jpg"
iso="$(dirname "$REGION_VISTA")/unity-vista-iso.png"
[ -f "$iso" ] && magick "$iso" -resize '2400x2400>' -quality 90 "$SALIDA/vista-iso.jpg"
magick \( "$REGION_CONCEPTO" -resize 1100x \) \( "$REGION_VISTA" -resize 1100x \) +append -quality 90 "$SALIDA/pintura-y-unity.jpg"

# 2. La escena y los recursos de la región, con identificadores nuevos.
X=$(basename "$REGION_FBX_DESTINO")
if [ -n "${REGION_VERSIONAR:-}" ]; then
  # shellcheck disable=SC2206
  ORIGENES=($REGION_VERSIONAR)
else
  ORIGENES=("Art/Models/$X" "Materials/$X" "Art/Textures/$X" "Settings/${X}_Ambiente.asset" "Materials/Greybox/$X *.mat")
fi
python3 "$RAIZ/tools/region/congela.py" "$BASE" "$BASE/Scenes/$REGION_ESCENA" "$VERSIONES/$NOMBRE.unity" "$VERSIONES/$NOMBRE" "${ORIGENES[@]}" || exit 1

# 3. Unity importa las copias ahora, no cuando el usuario vuelva a la ventana.
ev 'UnityEditor.AssetDatabase.Refresh(); return "importado";' 900 >/dev/null

cat > "$SALIDA/NOTA.md" <<EOF
# $ESCENA, versión $N ($(date +%F))

$DESCRIPCION

- Escena: \`ElBosque/Assets/_Project/Scenes/Versiones/$NOMBRE.unity\`, con sus recursos en la carpeta del mismo nombre. Se abre en Unity y se ve como estaba ese día; no se edita ni entra en la compilación del juego.
- Capturas de ese día: \`vista-concepto.jpg\` (misma cámara que la pintura), \`vista-iso.jpg\` (cámara de juego) y \`pintura-y-unity.jpg\` (la pintura a la izquierda).
- Guardada con \`tools/region/version.sh\` a las $(date +%H:%M).
EOF
echo "Versión guardada: Scenes/Versiones/$NOMBRE.unity"
echo "Capturas y nota:  ${SALIDA#"$RAIZ"/}"
echo "Apúntala en docs/PROJECT-MEMORY.md (qué enseña y qué faltaba)."
