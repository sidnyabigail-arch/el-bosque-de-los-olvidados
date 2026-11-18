#!/usr/bin/env bash
# Uso: pieza_en_pintura.sh <región> <pieza> <px>,<py>,<h>,<giro> <ancho>x<alto>+<x>+<y> [vista_previa.png ...]
#      (con PIEZAS="Otra@px,py,h,giro Otra2@..." se ponen además otras piezas en la misma vista)
#
# La comprobación casi a píxel de una pieza: la pone en su sitio, la ve con la cámara de la pintura y monta
# cmp_<pieza>.jpg con tres paneles a la misma escala:
#   1. el recorte de la pintura;
#   2. la pieza en su sitio, con la misma cámara y el mismo encuadre (con agua si la región la tiene);
#   3. la pieza superpuesta al recorte (contorno claro): ahí se ve lo que sobra, lo que falta y lo que está movido.
# Detrás van las vistas previas que se le pasen (sur, iso...).
#
# El sitio es el del constructor: el píxel de la pintura en el que cae el origen de la pieza, la altura de ese
# origen y el giro (los números de SPx/SBlock o del `SITIO` del kit). Si no casa, se corrige la pieza o el sitio;
# no se da por buena con «se parece».
#
# Necesita REGION_CAMARA en el .env de la región: "focal horizonte altura cam_x cam_z" (los de su clase de revisión
# de Unity). REGION_AGUA=1 si la región tiene agua a y = 0. Usa los FBX de REGION_FBX_ORIGEN (exporta antes).
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: pieza_en_pintura.sh <región> <pieza> <px>,<py>,<h>,<giro> <WxH+X+Y> [vistas...]}"
pieza=${2:?Falta la pieza}; sitio=${3:?Falta el sitio px,py,h,giro}; geo=${4:?Falta el recorte WxH+X+Y}; shift 4
cd "$RAIZ"
[ -n "${REGION_CAMARA:-}" ] || { echo "Falta REGION_CAMARA=\"focal horizonte altura cam_x cam_z\" en tools/region/regiones/$1.env"; exit 2; }
BLENDER=${BLENDER:-$HOME/blender/blender}
VISTAS=${REGION_VISTAS:-$(dirname "$REGION_VISTA")/vistas}
mkdir -p "$VISTAS"
read -r ANCHO ALTO < <(magick identify -format "%w %h\n" "$REGION_CONCEPTO")
fbx=()
for f in $REGION_FBX_ORIGEN/$REGION_FBX_PATRON; do [ -f "$f" ] && fbx+=("$f"); done
[ ${#fbx[@]} -gt 0 ] || { echo "No hay FBX en $REGION_FBX_ORIGEN/$REGION_FBX_PATRON"; exit 2; }
escala=${ESCALA:-3}
agua=${REGION_AGUA:-0}
# shellcheck disable=SC2086
read -r f h0 altura cx cz <<< "$REGION_CAMARA"
salida="$TMP/pintura_$pieza.png"; alfa="$TMP/pintura_${pieza}_alfa.png"
run(){ "$BLENDER" --background --factory-startup --python "$RAIZ/Art/scripts/vista_pintura.py" -- \
  "$f" "$h0" "$altura" "$cx" "$cz" "$ANCHO" "$ALTO" "$geo" "$escala" "$1" "$2" "$pieza@$sitio" ${PIEZAS:-} -- "${fbx[@]}" 2>&1 | grep -E "^\[vista_pintura\]|Error|Traceback" ; }
run "$agua" "$salida" | grep -v "^\[vista_pintura\] /" ; run 0 "$alfa" | grep -v "^\[vista_pintura\] /"
[ -f "$salida" ] && [ -f "$alfa" ] || { echo "No salió la vista de la pieza"; exit 1; }
alto=${CMP_ALTO:-720}
IFS='x+' read -r w h x y <<< "$geo"
magick "$REGION_CONCEPTO" -crop "$geo" +repage -filter Lanczos -resize "$((w * escala))x$((h * escala))!" "$TMP/recorte_$pieza.png"
# Superpuesta: la pintura algo apagada, la pieza encima a medias y su contorno en claro.
magick "$TMP/recorte_$pieza.png" -modulate 85,80 \( "$alfa" -channel A -evaluate multiply 0.55 +channel \) -composite \
  \( "$alfa" -alpha extract -morphology EdgeOut Diamond:1 -background '#fff36b' -alpha shape \) -composite "$TMP/superpuesta_$pieza.png"
partes=( \( "$TMP/recorte_$pieza.png" -resize "x$alto" \) \( "$salida" -resize "x$alto" \) \( "$TMP/superpuesta_$pieza.png" -resize "x$alto" \) )
for v in "$@"; do
  [ -f "$v" ] || { echo "No existe la vista $v"; exit 2; }
  partes+=( \( "$v" -fuzz 4% -trim +repage -resize "x$alto" -bordercolor '#1c1c22' -border 14 \) )
done
magick "${partes[@]}" -bordercolor '#1c1c22' -border 6x0 -background '#1c1c22' -gravity center +append -quality 86 "$VISTAS/cmp_$pieza.jpg" || exit 1
# Registro de las piezas comparadas en su sitio (lo cuenta auditoria.sh): pieza|sitio|recorte|fecha.
touch "$VISTAS/en-su-sitio.txt"
grep -v "^$pieza|" "$VISTAS/en-su-sitio.txt" > "$TMP/en-su-sitio.txt"; echo "$pieza|$sitio|$geo|$(date +%F)" >> "$TMP/en-su-sitio.txt"
sort "$TMP/en-su-sitio.txt" > "$VISTAS/en-su-sitio.txt"
echo "$VISTAS/cmp_$pieza.jpg"
