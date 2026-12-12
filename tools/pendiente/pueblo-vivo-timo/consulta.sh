#!/usr/bin/env bash
# R8b · Timo en el taller. Consulta de solo lectura en Valdara (con el turno de Unity): ejecuta el C# del fichero dado, que
# escribe su resultado en la ruta que reemplaza a __SALIDA__. No guarda escenas.
# Uso: consulta.sh <fichero.cs> <salida.txt>
set -o pipefail
raiz=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P)
export ELBOSQUE_TMP=${ELBOSQUE_TMP:-$raiz/.coord-visual/ronda2/r8b-timo/tmp}
source "$raiz/tools/luz/lib.sh"
# Una sola espera larga: el toma_turno de lib.sh reintenta cada 60 s y pierde el puesto en la cola frente a esperas continuas.
toma_turno(){
  exec 9>"$PROYECTO/Library/region-unity.lock" || return 1
  flock -w "$LUZ_ESPERA" 9 || { luz_log "sigue ocupado: no hago nada"; exec 9>&-; return 1; }
}
codigo=${1:?fichero con C#}; salida=$(realpath -m "${2:?salida}")
toma_turno || exit 1
estado=$(estado_editor)
case "$estado" in LIBRE*) ;; *) luz_log "Editor no libre: $estado"; suelta_turno; exit 3 ;; esac
TOMA_PREVIA=$(echo "$estado" | cut -d'|' -f2)
trap 'devuelve_escenas; suelta_turno; exit 1' TERM INT HUP
abre_region Valdara.unity || { devuelve_escenas; suelta_turno; exit 3; }
luz_log "$(evl "$(sed "s|__SALIDA__|$salida|g" "$codigo")" 120)"
devuelve_escenas
trap - TERM INT HUP
suelta_turno
