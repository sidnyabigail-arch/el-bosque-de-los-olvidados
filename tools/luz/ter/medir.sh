#!/usr/bin/env bash
# Uso: tools/luz/ter/medir.sh valdara|pantano [on|off|sin-r|sin-a|sin-c] [fotogramas] [carpeta-de-resultados]
# Produce muestras.tsv y resumen.tsv en una subcarpeta nueva. Comprueba una sola cámara real por fotograma.
# R, A y C son reflejos, vida y clima. Los demás efectos conservan su perfil.
TER_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$TER_DIR/../lib.sh"
region=${1:-}
case "$region" in
  valdara) punto=puente_llegada ;;
  pantano) punto=pasarela ;;
  *) echo "Uso: $0 valdara|pantano [on|off|sin-r|sin-a|sin-c] [fotogramas] [carpeta-de-resultados]" >&2; exit 2 ;;
esac
LUZ_EFECTOS=${2:-on}
case "$LUZ_EFECTOS" in
  on)    efectos="High|True|True" ;;
  off)   efectos="Off|False|False" ;;
  sin-r) efectos="Off|True|True" ;;
  sin-a) efectos="High|False|True" ;;
  sin-c) efectos="High|True|False" ;;
  *) echo "Usa on, off, sin-r, sin-a o sin-c para los efectos" >&2; exit 2 ;;
esac
efectos_listos=0
n=${3:-180}
[[ $n =~ ^[1-9][0-9]{0,2}$ ]] && ((n<=600)) || { echo "Se admiten de 1 a 600 fotogramas" >&2; exit 2; }
punto_f0=$(puntos_region "$region" "$punto")
IFS='|' read -r nombre x z giro altura modo <<< "$punto_f0"
[[ $nombre == "$punto" && -n $altura ]] || { echo "Falta el punto en el catálogo de F0" >&2; exit 2; }
destino=${4:-$ALBUM/etapa2-ter/mediciones}
mkdir -p "$destino" || exit 1
destino=$(cd "$destino" && pwd)
salida=$(mktemp -d "$destino/$region-$LUZ_EFECTOS-XXXXXX") || exit 1
temporal=$(mktemp -d "$LUZ_TMP/ter-XXXXXX") || exit 1
sed 's/@@ACCION@@/preparar/g' "$TER_DIR/panel.cs" > "$temporal/preparar.cs"
sed 's/@@ACCION@@/restaurar/g' "$TER_DIR/panel.cs" > "$temporal/restaurar.cs"
argumento=$(printf '%s\n' "$salida" "$region" "$nombre" "$x" "$z" "$giro" "$altura" "$n" | base64 -w 0)
sed "s|@@PARAMETROS@@|$argumento|g" "$TER_DIR/medir.cs" > "$temporal/medir.cs"

# F0 conserva tamaño y vSync, además del cerrojo, las escenas y las partidas.
# Espera una sola vez en el mismo cerrojo para mantener el puesto entre los turnos de otros agentes.
toma_turno(){
  exec 9>"$PROYECTO/Library/region-unity.lock" || return 1
  flock -w "$LUZ_ESPERA" 9
}
eval "$(declare -f fija_vista | sed '1s/fija_vista/fija_tamano_f0/')"
eval "$(declare -f devuelve_vista | sed '1s/devuelve_vista/devuelve_tamano_f0/')"
fija_vista(){
  local estado
  # SubsystemRegistration puede reiniciar los estáticos al entrar en Play. Conserva los de edición.
  estado=$(evl "var q = \"-|-|-\".Split('|'); $_luz_efectos_codigo" 20)
  if [[ $estado != efectos\|* ]]; then luz_log "No se pudieron guardar los efectos: $estado"; return 1; fi
  TOMA_EFECTOS=${estado#efectos|}
  estado=$(evf "$temporal/preparar.cs" 20)
  luz_log "$estado"
  if [[ $estado == Juego* ]]; then fija_tamano_f0; else TOMA_VISTA=""; fi
}
pon_efectos(){
  local estado
  [[ -n $TOMA_EFECTOS ]] || return 1
  estado=$(evl "var q = \"$efectos\".Split('|'); $_luz_efectos_codigo" 20)
  [[ $estado == efectos\|* ]] && efectos_listos=1
  luz_log "  efectos R|A|C para esta toma: $efectos. Antes de Play: $TOMA_EFECTOS"
}
devuelve_vista(){
  devuelve_tamano_f0
  luz_log "$(evf "$temporal/restaurar.cs" 20)"
}
luz_pasos(){
  local respuesta
  (( efectos_listos )) || { echo "No se pudieron fijar los efectos" >&2; return 1; }
  [[ $TOMA_VISTA == *1920x1080 ]] || { echo "No se estableció la vista de 1920×1080" >&2; return 1; }
  respuesta=$(evf "$temporal/medir.cs" 30)
  [[ $respuesta == "Medición iniciada" ]] || { echo "$respuesta" >&2; return 1; }
  for ((i=0; i<85; i++)); do
    if [[ -s $salida/error.txt ]]; then cat "$salida/error.txt" >&2; return 1; fi
    if [[ -s $salida/resumen.tsv ]]; then
      cat "$salida/resumen.tsv"
      awk -F '\t' 'NR==2 { valido=($11=="True") } END {exit !valido}' "$salida/resumen.tsv"
      return
    fi
    sleep 1
  done
  echo "El Editor no entregó el recuento a tiempo" >&2
  return 1
}
LUZ_W=1920 LUZ_H=1080 LUZ_TOPE=180
echo "Resultados de la toma en $salida" >&2
toma "$region" /dev/null "$salida" 0 0 0 0
resultado=$?
rm -f "$temporal/preparar.cs" "$temporal/restaurar.cs" "$temporal/medir.cs"
rmdir "$temporal"
exit "$resultado"
