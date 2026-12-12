#!/usr/bin/env bash
# R8b · Timo en el taller. Con el turno de Unity (cerrojo de tools/region/comun.sh): fuera de Play, refresca los assets nuevos,
# espera a que compile, abre Valdara.unity, aplica el menú incremental «El Bosque/Valdara/Pueblo vivo/Timo» (que guarda la escena
# en el mismo turno) y devuelve las escenas que había. Dice si Valdara queda con cambios sin guardar (no debe).
# Antes: tools/region/compila.sh tiene que dar 4.
set -o pipefail
raiz=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P)
export ELBOSQUE_TMP=${ELBOSQUE_TMP:-$raiz/.coord-visual/ronda2/r8b-timo/tmp}   # /tmp se borra al reiniciar
source "$raiz/tools/luz/lib.sh"
# Una sola espera larga: el toma_turno de lib.sh reintenta cada 60 s y pierde el puesto en la cola frente a esperas continuas.
toma_turno(){
  exec 9>"$PROYECTO/Library/region-unity.lock" || return 1
  flock -w "$LUZ_ESPERA" 9 || { luz_log "sigue ocupado: no hago nada"; exec 9>&-; return 1; }
}
toma_turno || exit 1
estado=$(estado_editor)
case "$estado" in LIBRE*) ;; *) luz_log "Editor no libre: $estado"; suelta_turno; exit 3 ;; esac
TOMA_PREVIA=$(echo "$estado" | cut -d'|' -f2)
trap 'devuelve_escenas; suelta_turno; exit 1' TERM INT HUP
# PREPARADOS=<carpeta>: instala aquí, ya con el turno y fuera de Play, los .cs escritos (y compilados) fuera de Assets, el FBX y
# las texturas del kit, y el giro autorizado de Timo (206° → 72°) en SandboxBuilder.ClaridadMundo.cs.
if [ -n "${PREPARADOS:-}" ]; then
  P="$raiz/ElBosque/Assets/_Project"; K="$raiz/Art/Valdara/pueblo-vivo/timo"
  cp "$PREPARADOS/PuebloVivoTimoAparato.cs" "$P/Scripts/Interaction/"
  cp "$PREPARADOS/PuebloVivoTimoTest.cs" "$P/Scripts/DevTools/"
  cp "$PREPARADOS/SandboxBuilder.PuebloVivoTimo.cs" "$P/Editor/"
  cp "$K/fbx/PuebloVivoTimo.fbx" "$P/Art/Models/"
  mkdir -p "$P/Art/Textures/PuebloVivo" && cp "$K"/texturas/Timo*.png "$P/Art/Textures/PuebloVivo/"
  sed -i 's/const float GiroDeTimoEnElTaller = 206f;/const float GiroDeTimoEnElTaller = 72f;/' "$P/Editor/SandboxBuilder.ClaridadMundo.cs"
  luz_log "instalados los preparados; giro: $(grep -o 'GiroDeTimoEnElTaller = [0-9]*f' "$P/Editor/SandboxBuilder.ClaridadMundo.cs")"
fi
evl 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 120 >/dev/null
r=""
for i in $(seq 1 90); do
  sleep 2
  r=$(evl 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo";' 30)
  [ "$r" = listo ] && break
done
luz_log "Unity: $r"
[ "$r" = listo ] || { suelta_turno; exit 1; }
luz_log "consola (errores): $(UCMD_T=60 ucmd console get --tail 40 --level error | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,160}' | sort | uniq -c | head -5 | tr '\n' ' ')"
abre_region Valdara.unity || { devuelve_escenas; suelta_turno; exit 3; }
res=$(evl 'ElBosque.EditorTools.SandboxBuilder.ApplyPuebloVivoTimo(); var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return "aplicado · " + s.path + (s.isDirty ? " (CON CAMBIOS)" : " (guardada)");' 300)
luz_log "$res"
luz_log "consola tras aplicar: $(UCMD_T=60 ucmd console get --tail 40 --level error | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,160}' | sort | uniq -c | head -5 | tr '\n' ' ')"
devuelve_escenas
trap - TERM INT HUP
suelta_turno
