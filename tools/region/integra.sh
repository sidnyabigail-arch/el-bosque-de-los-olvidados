#!/usr/bin/env bash
# Uso: integra.sh <región>
# Copia a Unity los FBX de los kits de Blender que hayan cambiado. Salta los que se están escribiendo en este
# momento (un agente puede estar exportando): se copian en la siguiente pasada.
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: integra.sh <región>}"
cd "$RAIZ"
mkdir -p "$REGION_FBX_DESTINO"
now=$(date +%s)
for f in $REGION_FBX_ORIGEN/$REGION_FBX_PATRON; do
  [ -f "$f" ] || continue
  age=$(( now - $(stat -c %Y "$f") ))
  if [ $age -lt 8 ]; then echo "$(basename "$f"): se está escribiendo, lo dejo para después"; continue; fi
  if ! cmp -s "$f" "$REGION_FBX_DESTINO/$(basename "$f")"; then cp "$f" "$REGION_FBX_DESTINO/"; echo "$(basename "$f"): copiado ($(stat -c %s "$f") bytes, hace ${age}s)"; fi
done
