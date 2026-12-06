#!/usr/bin/env bash
# Con el Editor compartido abierto y fuera de Play: prueba.sh [etiqueta]
# Compara la consulta en Sandbox contra sus triángulos, captura la transición y mide los dos pases.
source "$(dirname "$0")/../lib.sh"
source "$LUZ_DIR/ocultacion/vista.sh"
etiqueta=${1:-despues}
[[ $etiqueta =~ ^[[:alnum:]_-]+$ ]] || exit 2
destino="$ALBUM/etapa2-ocultacion"
mkdir -p "$destino"
cuadros=$(mktemp -d) || exit 1
escena_region(){ echo Sandbox.unity; }
luz_pasos(){
  evl "System.AppDomain.CurrentDomain.SetData(\"salidaOcultacion\", @\"$destino\"); System.AppDomain.CurrentDomain.SetData(\"cuadrosOcultacion\", @\"$cuadros\"); return \"ok\";" 15 >/dev/null
  local r
  r=$(evf "$LUZ_DIR/ocultacion/cobertura.cs" 90)
  [[ $r == "ok 3" ]] || { echo "$r"; return 1; }
  mv "$destino/cobertura.tmp" "$destino/$etiqueta.tsv" || return 1
  r=$(evf "$LUZ_DIR/ocultacion/contacto.cs" 60)
  [[ $r == "contacto comprobado" ]] || { echo "$r"; return 1; }
  r=$(evf "$LUZ_DIR/ocultacion/dos-caras.cs" 45)
  [[ $r == "dos caras medidas" ]] || { echo "$r"; return 1; }
  r=$(evf "$LUZ_DIR/ocultacion/desactivar.cs" 35)
  [[ $r == "desactivacion verificada" ]] || { echo "$r"; return 1; }
  r=$(evf "$LUZ_DIR/ocultacion/transicion.cs" 60)
  [[ $r == programada ]] || { echo "$r"; return 1; }
  espera_gancho 90
}
while true; do
  toma sandbox /dev/null "$destino" 0 0 0 0
  codigo=$?
  [[ $codigo == 3 ]] || break
  sleep 8
done
if [[ $codigo == 0 ]]; then
  bash "$LUZ_DIR/ocultacion/tira.sh" "$cuadros" "$destino" || codigo=1
fi
rm -rf "$cuadros"
exit "$codigo"
