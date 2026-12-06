#!/usr/bin/env bash
# Toma ISO en el Editor que esté abierto. Cada etiqueta tiene su propia carpeta.
set -o pipefail
carpeta=$(cd "$(dirname "$0")" && pwd)
source "$carpeta/../../luz/lib.sh"
source "$LUZ_DIR/ocultacion/vista.sh"

caso=${1:-arbol}
etiqueta=${2:-control}
case "$caso" in arbol|fachada|arbol-sinD|fachada-sinD|arbol-sinD-sinAO|fachada-sinD-sinAO) ;; *) exit 2 ;; esac
[[ $etiqueta =~ ^[[:alnum:]_-]+$ ]] || exit 2
salida="$ALBUM/direccion/oclusion/$etiqueta-$caso"
mkdir -p "$salida"
LUZ_TOPE=205
# Una sola espera conserva el puesto frente a las otras tomas que ya están en cola.
toma_turno(){ exec 9>"$PROYECTO/Library/region-unity.lock" && flock -w "$LUZ_ESPERA" 9; }
escena_region(){ if [[ $caso == arbol* ]]; then echo Valdara.unity; else echo Sandbox.unity; fi; }
eval "$(declare -f abre_region | sed '1s/abre_region/abre_region_base/')"
abre_region(){ [[ "$(estado_editor)" == LIBRE*limpia ]] && abre_region_base "$@"; }
luz_pasos(){
  local estado
  estado=$(evl "System.AppDomain.CurrentDomain.SetData(\"salidaOcultacion\", @\"$salida\"); System.AppDomain.CurrentDomain.SetData(\"casoO\", \"$caso\"); return \"preparado\";" 12)
  [[ $estado == preparado ]] || return 1
  estado=$(evf "$carpeta/transicion.cs" 25)
  [[ $estado == programada ]] || { echo "$estado"; return 1; }
  espera_gancho 55
}
toma "$caso" /dev/null "$salida" 0 0 0 0
