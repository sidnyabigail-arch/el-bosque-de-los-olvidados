#!/usr/bin/env bash
# R8b · Timo en el taller. Una toma de capturas de Valdara con el gato en el encuadre, usando el turno y las salvaguardas
# de las partidas de tools/luz/lib.sh (no toca las partidas del usuario ni guarda escenas).
# Uso: toma.sh <prefijo> <fase> "nombre|x|z|giro" ...      (fase: tarde, noche o amanecer; PNG → JPG en la carpeta de revisión)
set -o pipefail
raiz=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P)
export ELBOSQUE_TMP=${ELBOSQUE_TMP:-$raiz/.coord-visual/ronda2/r8b-timo/tmp}   # /tmp se borra al reiniciar
source "$raiz/tools/luz/lib.sh"
# Una sola espera larga: el toma_turno de lib.sh reintenta cada 60 s y pierde el puesto en la cola frente a esperas continuas.
toma_turno(){
  exec 9>"$PROYECTO/Library/region-unity.lock" || return 1
  flock -w "$LUZ_ESPERA" 9 || { luz_log "sigue ocupado: no hago nada"; exec 9>&-; return 1; }
}
prefijo=${1:?prefijo}; fase=${2:?fase}; shift 2
destino=${DESTINO:-$raiz/Art/Valdara/jugabilidad/pueblo-vivo/revision-2026-12-09/timo}
mkdir -p "$destino"
lista=$(mktemp "$LUZ_TMP/timo_lista_XXXXXX.txt")
for p in "$@"; do IFS='|' read -r n x z g <<< "$p"; echo "$prefijo-$n|$x|$z|$g|0|iso|$fase|$prefijo-$n" >> "$lista"; done
cap=$(mktemp -d "$LUZ_TMP/timo_toma_XXXXXX")
toma valdara "$lista" "$cap" 30 1 0 0; rc=$?
for png in "$cap"/*.png; do [ -f "$png" ] && magick "$png" -quality 90 "$destino/$(basename "${png%.png}").jpg"; done
ls "$destino" | grep "^$prefijo"
exit $rc
