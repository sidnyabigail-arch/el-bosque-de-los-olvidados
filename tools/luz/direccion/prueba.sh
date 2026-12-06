#!/usr/bin/env bash
# Uso: prueba.sh <carpeta> "<punto>|<fase>|<ajuste>" ...   (ajuste: actual | luz | completo)
# Capturas en Play de Valdara con ajustes de luz provisionales (ajuste.cs). No guarda nada en la escena.
DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$DIR/../lib.sh"
salida=$1; shift; mkdir -p "$salida"; salida=$(cd "$salida" && pwd)
PLANOS=("$@")
luz_pasos(){
  local c punto fase ajuste x z g f
  for c in "${PLANOS[@]}"; do
    IFS='|' read -r punto fase ajuste <<< "$c"
    IFS='|' read -r _ x z g _ <<< "$(puntos_region valdara "$punto")"
    f=$(mktemp "$LUZ_TMP/dir-XXXXXX.cs")
    sed -e "s/@@FASE@@/$fase/g;s/@@AJUSTE@@/$ajuste/g;s/@@X@@/$x/g;s/@@Z@@/$z/g;s/@@G@@/$g/g" "$DIR/ajuste.cs" > "$f"
    luz_log "    $punto $fase $ajuste: $(evf "$f" 40 | cut -c1-160)"
    rm -f "$f"; sleep 3.5
    evl "UnityEngine.ScreenCapture.CaptureScreenshot(\"$salida/${punto}_${fase}_${ajuste}.png\"); return \"c\";" 20 >/dev/null
    sleep 1.2
  done
  return 0
}
LUZ_W=1920 LUZ_H=1080 LUZ_TOPE=285
toma valdara /dev/null "$salida" 0 0 0 0
