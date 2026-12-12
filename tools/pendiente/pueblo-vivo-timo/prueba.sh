#!/usr/bin/env bash
# R8b · Timo en el taller. UNA pasada dirigida en Play (ElBosque.DevTools.PuebloVivoTimoTest) con las salvaguardas de partidas y
# de escenas de tools/luz/lib.sh: copia las partidas del usuario y las restaura, no guarda escenas, devuelve el Editor como estaba.
# Antes hay que haber aplicado el menú (aplica.sh) y tools/region/compila.sh tiene que dar 4.
# Salida: informe en $DESTINO/informe-prueba.txt y las capturas (con el gato en cuadro) como JPG en $DESTINO.
set -o pipefail
raiz=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P)
export ELBOSQUE_TMP=${ELBOSQUE_TMP:-$raiz/.coord-visual/ronda2/r8b-timo/tmp}   # /tmp se borra al reiniciar
source "$raiz/tools/luz/lib.sh"
# Una sola espera larga: el toma_turno de lib.sh reintenta cada 60 s y pierde el puesto en la cola frente a esperas continuas.
toma_turno(){
  exec 9>"$PROYECTO/Library/region-unity.lock" || return 1
  flock -w "$LUZ_ESPERA" 9 || { luz_log "sigue ocupado: no hago nada"; exec 9>&-; return 1; }
}
destino=${DESTINO:-$raiz/Art/Valdara/jugabilidad/pueblo-vivo/revision-2026-12-09/timo}
mkdir -p "$destino"
cap=$(mktemp -d "$LUZ_TMP/timo_prueba_XXXXXX")
toma_turno || exit 1
estado=$(estado_editor)
case "$estado" in LIBRE*) ;; *) luz_log "Editor no libre: $estado"; suelta_turno; exit 3 ;; esac
TOMA_PREVIA=$(echo "$estado" | cut -d'|' -f2)
trap 'cierra_toma; exit 1' TERM INT HUP
abre_region Valdara.unity || { cierra_toma; exit 3; }
# El FBX o los scripts pueden haber cambiado en disco: refrescar y esperar a que compile antes de entrar en Play.
evl 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 180 >/dev/null
for i in $(seq 1 120); do
  [ "$(evl 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo";' 30)" = listo ] && break
  sleep 2
done
copia_partidas; prepara_panel; fija_vista
entra_play || { cierra_toma; exit 1; }
ruta=$(printf 'System.Text.Encoding.UTF8.GetString(System.Convert.FromBase64String("%s"))' "$(printf %s "$cap" | base64 -w0)")
informe=$(printf 'System.Text.Encoding.UTF8.GetString(System.Convert.FromBase64String("%s"))' "$(printf %s "$cap/informe.txt" | base64 -w0)")
rc=1
if [ "$(evl "ElBosque.DevTools.PuebloVivoTimoTest.Run($ruta); return \"en curso\";" 35)" = "en curso" ]; then
  limite=$((SECONDS+300))
  while ((SECONDS < limite)); do
    r=$(evl "if (!ElBosque.DevTools.SandboxSelfTest.Finished) return \"esperando\"; System.IO.File.WriteAllText($informe, ElBosque.DevTools.SandboxSelfTest.Report); return \"terminada\";" 12)
    [ "$r" = terminada ] && { rc=0; break; }
    sleep 2
  done
fi
luz_log "consola (errores): $(UCMD_T=60 ucmd console get --tail 60 --level error | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,160}' | sort | uniq -c | head -6 | tr '\n' ' ')"
cierra_toma
trap - TERM INT HUP
[ -f "$cap/informe.txt" ] && cp "$cap/informe.txt" "$destino/informe-prueba.txt"
for png in "$cap"/*.png; do [ -f "$png" ] && magick "$png" -quality 90 "$destino/$(basename "${png%.png}").jpg"; done
[ -f "$destino/informe-prueba.txt" ] && cat "$destino/informe-prueba.txt"
ls "$destino" | grep -E "^(antes|despues|c06)-"
exit $rc
