#!/usr/bin/env bash
# Uso: auditoria.sh <región>
#
# Cifras de una región frente al listón de las que el usuario dio por buenas (Jardín Último y Aldea Sumergida).
# Es lo primero que se mira al revisar una región, y lo último antes de decirle al usuario que está hecha.
# Cada línea dice el valor, el mínimo y si pasa (✓) o no (✗). Sale con error si alguna no pasa.
#
# Lo que mide, y por qué:
#   referencias   recortes de detalle de la pintura (det-*/detalle-*) y rejilla fina numerada: sin ellos no se
#                 puede modelar ni medir nada; una pieza se modela mirando SU recorte, no un cuadrante.
#   plano         tamaño del plano y cuántas piezas de los FBX nombra: el plano es el contrato de cada pieza.
#   piezas        todas con su cmp_, ninguna variante repetida, y cuántas comparadas EN SU SITIO con la cámara
#                 de la pintura (pieza_en_pintura.sh): esa es la comparación que casa a píxel.
#   modelado      líneas de los guiones de Blender de la región: los kits buenos tienen miles.
#   escena        primitivas de Unity a la vista (cubos, cilindros, cápsulas): una región terminada no las usa.
#   captura       píxeles magenta (material sin traducir) en la captura con la cámara de la pintura.
#   tono          gris medio, contraste y color medio de la captura frente a la pintura.
#   zonas         comparaciones de zonas ampliadas guardadas en vistas/escena (zonas.sh).
#   estructura    si las piezas se pueden jugar por todos lados o solo valen para la vista de la pintura
#                 (estructura.py; `estructura.py <región> tabla` da las cifras de cada pieza). Mide los FBX que
#                 usa la escena (REGION_FBX_DESTINO), no los de Art:
#     sin integrar  FBX de Art más nuevos o distintos que los de Unity: la escena aún no los tiene. 0.
#     rectas        de las piezas a escuadra de los FBX (dos familias de pared a 90° ± 5°), cuántas tienen las
#                   paredes a más de 5° de los ejes de su propia pieza: el giro de la pintura metido en la malla.
#                   ≤ 20 %. La aldea y el jardín, 0 %; el subbosque que el usuario rechazó, 68 %.
#     a escuadra    edificios (huella ≥ 2 m, alto ≥ 1,8 m, pared a plomo cerrada y plana; rocas, árboles y raíces
#                   no llegan) con más del 15 % de la pared fuera de la escuadra: cizallados o trapecios hechos
#                   para imitar la perspectiva. 0.
#     fundidas      mallas generadas por código con ≥ 8000 vértices o ≥ 25 m de huella cuyo nombre no casa con
#                   REGION_TERRENO (terreno, fondo, agua, bóveda): barandas, pretiles o raíces de media ciudad en
#                   una sola malla, que no se pueden tocar en Unity. 0.
#     vuelta        las cuatro vistas a la altura del gato de cada pieza de FBX de 2,5 m o más, y sus hojas
#                   (vuelta.sh). Que existan no basta: hay que mirarlas.
#     avisos e info edificios de menos de 1,5 m de fondo (fachadas sin cuerpo, o arcos y portones de verdad: se
#                   mira en la vuelta), piezas de FBX frente a mallas generadas, mallas generadas con el pivote a
#                   más de 3 m de su geometría y objetos con colisión sin nada que se vea. No cuentan como fallo.
#                   Las medidas de Blender se guardan en ElBosque/Library/auditoria-estructura (por fecha y tamaño
#                   de cada FBX): solo la primera pasada tras cambiar un FBX abre Blender.
# No abre Unity: la escena se lee del archivo guardado y la captura es la última de `region.sh captura`. La
# comprobación del plano (`region.sh <región> comprueba`) y la vuelta a pie (`vuelta.sh <región>`) van aparte
# porque necesitan el Editor.
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: auditoria.sh <región>}"
cd "$RAIZ"
ARTE=$(dirname "$REGION_VISTA")
REF=${REGION_REFERENCIA:-$ARTE/referencia}
VISTAS=${REGION_VISTAS:-$ARTE/vistas}
ESCENA="$PROYECTO/Assets/_Project/Scenes/$REGION_ESCENA"
fallos=0
linea(){ # nombre valor mínimo pasa(0/1) [nota]
  local marca="✓"; [ "$4" = 1 ] || { marca="✗"; fallos=$((fallos + 1)); }
  printf "  %s %-34s %-22s (mínimo: %s)%s\n" "$marca" "$1" "$2" "$3" "${5:+  · $5}"
}
ge(){ awk -v a="$1" -v b="$2" 'BEGIN { exit !(a >= b) }' && echo 1 || echo 0; }
le(){ awk -v a="$1" -v b="$2" 'BEGIN { exit !(a <= b) }' && echo 1 || echo 0; }
echo "Auditoría de «$1» ($REGION_ESCENA)"

# --- Referencias
det=$(find "$REF" -maxdepth 1 -type f \( -name 'det-*' -o -name 'detalle-*' \) 2>/dev/null | wc -l)
fina=$(find "$REF" -maxdepth 1 -type f \( -name '*rejilla-50px*' -o -name '*rejilla-100px*' \) 2>/dev/null | wc -l)
linea "recortes de detalle" "$det" 25 "$(ge "$det" 25)" "uno por pieza importante, ampliado ×3"
linea "rejillas numeradas (100 y 50 px)" "$fina" 2 "$(ge "$fina" 2)" "pintura.sh <región> rejillas"

# --- Piezas (lista de los FBX con su huella, como piezas.sh)
salida=$("$(dirname "$0")/piezas.sh" "$1" 2>&1); estado=$?
total=$(echo "$salida" | grep -oE '^[0-9]+ piezas' | grep -oE '[0-9]+'); total=${total:-0}
faltan=$(echo "$salida" | grep -oE '[0-9]+ sin comparar' | grep -oE '[0-9]+'); faltan=${faltan:-0}
iguales=$(echo "$salida" | sed -n '/VARIANTES IGUALES/,$p' | tail -n +2 | wc -l)
linea "piezas sin cmp_" "$faltan de $total" 0 "$(le "$faltan" 0)"
linea "familias de variantes iguales" "$iguales" 0 "$(le "$iguales" 0)" "una variante es otra forma"
ensitio=0
[ -f "$VISTAS/en-su-sitio.txt" ] && ensitio=$(cut -d'|' -f1 "$VISTAS/en-su-sitio.txt" | sort -u | wc -l)
minimo=$(( total < 10 ? total : 10 ))
linea "piezas grandes comparadas en su sitio" "$ensitio" "$minimo" "$(ge "$ensitio" "$minimo")" "pieza_en_pintura.sh: recorte | en su sitio | superpuesta"

# --- Plano
plano=$(ls "$ARTE"/PLANO-*.md 2>/dev/null | head -1)
if [ -n "$plano" ]; then
  kb=$(( $(wc -c < "$plano") / 1024 ))
  nombradas=0
  # Cuenta como nombrada si sale ella o su familia (`Tablon_A`, `_B`, `_C` nombra a las tres).
  # piezas.sh solo reescribe la lista si la región tiene FBX: sin ellos, la que queda en $TMP es de otra región.
  if [ "$total" -gt 0 ]; then
    while IFS=$'\t' read -r _ _ pieza _ _; do
      familia=$(echo "$pieza" | sed -E 's/_[A-Z]$//')
      grep -q -e "$pieza" -e "\`$familia" "$plano" && nombradas=$((nombradas + 1))
    done < "$TMP/piezas.txt"
  fi
  linea "plano" "${kb} KB" "12 KB" "$(ge "$kb" 12)" "${plano#"$RAIZ"/}"
  linea "piezas que el plano nombra" "$nombradas de $total" "80 %" "$(ge "$((nombradas * 100))" "$((total * 80))")" "catálogo: recorte, medidas, rasgos, tope"
else
  linea "plano" "no hay" "PLANO-<REGIÓN>.md" 0
fi

# --- Modelado: los guiones de Blender de la región (el prefijo de sus FBX).
prefijo=$(echo "${REGION_FBX_PATRON%%_*}" | tr '[:upper:]' '[:lower:]')
# REGION_KITS_EXCLUIR (patrón de nombre, opcional): guiones con ese mismo prefijo que no son kits de la región.
lineas=$(find Art/scripts -maxdepth 1 -type f \( -name "${prefijo}_*.py" -o -name "texturas_${prefijo}*.py" \) \
  ! -name "${REGION_KITS_EXCLUIR:-.ninguno.}" -exec cat {} + 2>/dev/null | wc -l)
linea "líneas de los kits de Blender" "$lineas" 3000 "$(ge "$lineas" 3000)" "Art/scripts/${prefijo}_*.py"

# --- Escena: primitivas de Unity (malla interna de Unity) en el archivo guardado.
if [ -f "$ESCENA" ]; then
  cuenta(){ grep -c "m_Mesh: {fileID: $1, guid: 0000000000000000e000000000000000" "$ESCENA"; }
  cubos=$(cuenta 10202); cilindros=$(cuenta 10206); capsulas=$(cuenta 10208)
  prim=$((cubos + cilindros + capsulas))
  linea "cubos, cilindros y cápsulas" "$prim" "≤ 8" "$(le "$prim" 8)" "$cubos cubos, $cilindros cilindros, $capsulas cápsulas"
else
  linea "escena" "no existe" "$REGION_ESCENA" 0
fi

# --- Captura con la cámara de la pintura
if [ -f "$REGION_VISTA" ]; then
  magenta=$(magick "$REGION_VISTA" -fx 'r>0.75 && g<0.3 && b>0.75 ? 1 : 0' -colorspace Gray -format "%[fx:mean*100]" info: 2>/dev/null)
  linea "píxeles magenta" "$(printf '%.3f' "$magenta") %" "≤ 0,02 %" "$(le "$magenta" 0.02)" "material sin traducir"
  read -r gp dp rp gp2 bp < <(magick "$REGION_CONCEPTO" -colorspace Gray -format "%[fx:255*mean] %[fx:255*standard_deviation] " info: && magick "$REGION_CONCEPTO" -resize 1x1\! -format "%[fx:255*r] %[fx:255*g] %[fx:255*b]\n" info:)
  read -r gu du ru gu2 bu < <(magick "$REGION_VISTA" -colorspace Gray -format "%[fx:255*mean] %[fx:255*standard_deviation] " info: && magick "$REGION_VISTA" -resize 1x1\! -format "%[fx:255*r] %[fx:255*g] %[fx:255*b]\n" info:)
  dg=$(awk -v a="$gu" -v b="$gp" 'BEGIN { printf "%.1f", (a - b) / b * 100 }')
  dd=$(awk -v a="$du" -v b="$dp" 'BEGIN { printf "%.1f", (a - b) / b * 100 }')
  dc=$(awk -v a="$ru" -v b="$gu2" -v c="$bu" -v d="$rp" -v e="$gp2" -v f="$bp" 'BEGIN { printf "%.1f", sqrt((a-d)^2 + (b-e)^2 + (c-f)^2) }')
  linea "gris medio frente a la pintura" "${dg} %" "± 5 %" "$(awk -v x="$dg" 'BEGIN { exit !(x >= -5 && x <= 5) }' && echo 1 || echo 0)"
  linea "contraste frente a la pintura" "${dd} %" "± 15 %" "$(awk -v x="$dd" 'BEGIN { exit !(x >= -15 && x <= 15) }' && echo 1 || echo 0)"
  linea "distancia del color medio" "$dc" "≤ 12" "$(le "$dc" 12)" "en 0–255"
else
  linea "captura" "no hay" "region.sh <región> captura" 0
fi

# --- Revisión por zonas
zonas=$(find "$VISTAS/escena" -maxdepth 1 -type f -name 'zona_*' 2>/dev/null | wc -l)
linea "zonas comparadas guardadas" "$zonas" 4 "$(ge "$zonas" 4)" "zonas.sh y copia en vistas/escena/zona_<nombre>.jpg"

# --- Estructura: piezas a escuadra y sin el giro metido, mallas fundidas, vuelta a pie (estructura.py).
echo "  estructura:"
while IFS=$'\t' read -r tipo a b c d e; do
  case $tipo in
    LINEA) linea "$a" "$b" "$c" "$d" "$e" ;;
    DETALLE) printf "        %s\n" "$a" ;;
    AVISO) printf "    ! %s\n" "$a" ;;
    INFO) printf "    · %s\n" "$a" ;;
  esac
done < <(python3 "$(dirname "$0")/estructura.py" "$1" 2>&1 | sed '/^\(LINEA\|DETALLE\|AVISO\|INFO\)\t/!s/^/INFO\t/')

echo
if [ "$fallos" -eq 0 ]; then echo "Todo en verde. Falta la comprobación del plano en Unity: tools/region/region.sh $1 construye comprueba"
else echo "$fallos cifras por debajo del listón."; fi
[ "$fallos" -eq 0 ]
