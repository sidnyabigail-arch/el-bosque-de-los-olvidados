#!/usr/bin/env bash
# Uso: piezas.sh <región> [hoja]
#
# Lista todas las piezas de los FBX de la región (nombre y triángulos) y dice cuáles tienen su comparación con
# la pintura (cmp_<pieza>.jpg, hecha con cmp_pieza.sh). Sale con error si falta alguna: una pieza sin
# comparación no se ha mirado al lado de su referencia.
# Las piezas que no tienen nada que comparar (láminas de agua, colisiones) se apuntan, una por línea y con su
# motivo, en sin-comparacion.txt dentro de la carpeta de vistas:   Fuente_Agua: lámina plana
# Con «hoja» monta además todas las comparaciones en una sola imagen, hoja-de-comparaciones.jpg (o la ruta de
# la variable HOJA): que exista un cmp_ no dice que la pieza se parezca; la hoja deja verlas todas de una vez.
# Avisa también de las «variantes iguales»: piezas A/B/C de una misma familia (Cipres_A, Cipres_B...) con la misma
# malla. Una variante es otra forma, no la misma pieza con otro nombre; si salen iguales, la escena repite la
# misma silueta en cada sitio. Sale con error si las hay.
# Necesita Blender (variable BLENDER, por defecto ~/blender/blender).
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: piezas.sh <región> [hoja]}"
cd "$RAIZ"
BLENDER=${BLENDER:-$HOME/blender/blender}
VISTAS=${REGION_VISTAS:-$(dirname "$REGION_VISTA")/vistas}
cat > "$TMP/piezas.py" <<'PY'
import hashlib
import sys

import bpy

for ruta in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=ruta)
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type == "MESH":
            # Huella de la forma: todos los vértices redondeados al centímetro. Dos piezas con la misma huella son la
            # misma malla (una tabla alabeada o con otra punta ya da otra).
            huella = hashlib.md5(str(sorted((round(v.co.x, 2), round(v.co.y, 2), round(v.co.z, 2)) for v in o.data.vertices)).encode()).hexdigest()[:12]
            print("PIEZA\t%s\t%s\t%d\t%s" % (ruta.split("/")[-1], o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), huella))
PY
[ -x "$BLENDER" ] || { echo "No encuentro Blender en $BLENDER (define BLENDER)"; exit 2; }
fbx=()
for f in $REGION_FBX_ORIGEN/$REGION_FBX_PATRON; do [ -f "$f" ] && fbx+=("$f"); done
[ ${#fbx[@]} -gt 0 ] || { echo "No hay FBX en $REGION_FBX_ORIGEN/$REGION_FBX_PATRON"; exit 2; }
"$BLENDER" --background --factory-startup --python "$TMP/piezas.py" -- "${fbx[@]}" 2>/dev/null | grep "^PIEZA" > "$TMP/piezas.txt"
total=0; faltan=0; exentas=0
printf "%-26s %-30s %10s  %s\n" "kit" "pieza" "triángulos" "comparación"
while IFS=$'\t' read -r _ kit pieza tris _; do
  total=$((total + 1))
  if [ -f "$VISTAS/cmp_$pieza.jpg" ] || [ -f "$VISTAS/cmp_$pieza.png" ]; then estado="sí"
  elif [ -f "$VISTAS/sin-comparacion.txt" ] && grep -q "^$pieza:" "$VISTAS/sin-comparacion.txt"; then estado="exenta"; exentas=$((exentas + 1))
  else estado="FALTA"; faltan=$((faltan + 1)); fi
  printf "%-26s %-30s %10s  %s\n" "$kit" "$pieza" "$tris" "$estado"
done < "$TMP/piezas.txt"
[ $total -gt 0 ] || { echo "Blender no encontró ninguna pieza en ${fbx[*]}"; exit 2; }
echo "$total piezas: $((total - faltan - exentas)) comparadas, $exentas exentas, $faltan sin comparar (cmp_<pieza>.jpg en $VISTAS)"
# Variantes iguales: misma familia (el nombre sin _A, _B...) y misma huella.
iguales=$(awk -F'\t' '{ fam = $3; sub(/_[A-Z]$/, "", fam); if (fam == $3) next; k = fam "|" $4 "|" $5; n[k]++; m[k] = m[k] " " $3 }
  END { for (k in n) if (n[k] > 1) print m[k] }' "$TMP/piezas.txt")
if [ -n "$iguales" ]; then
  echo "VARIANTES IGUALES (la misma malla con otro nombre):"
  echo "$iguales" | sed 's/^ */  /'
fi
if [ "${2:-}" = "hoja" ]; then
  shopt -s nullglob
  cmps=( "$VISTAS"/cmp_*.jpg "$VISTAS"/cmp_*.png )
  if [ ${#cmps[@]} -gt 0 ]; then
    hoja=${HOJA:-$VISTAS/hoja-de-comparaciones.jpg}
    magick montage -label '%t' "${cmps[@]}" -tile 2x -geometry '1100x420>+8+8' -background '#1c1c22' -fill '#dddddd' -pointsize 22 -quality 84 "$hoja" && echo "hoja: $hoja"
  fi
fi
[ $faltan -eq 0 ] && [ -z "$iguales" ]
