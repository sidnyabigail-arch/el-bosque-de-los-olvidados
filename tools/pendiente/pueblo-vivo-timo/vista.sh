#!/usr/bin/env bash
# R8b · Timo en el taller. Una sesión corta en Play con las salvaguardas de partidas de tools/luz/lib.sh: pone banderas,
# lleva al gato y saca vistas con una cámara a medida (copia de la principal, con el mismo posprocesado) o con la cámara de juego.
# No guarda escenas ni toca las partidas del usuario (las copia antes y las restaura al salir).
#
# Uso: FLAGS="a b" QUITAR="c" [ESPERA=3] vista.sh <prefijo> "nombre|gx|gz|gyaw|cx,cy,cz|lx,ly,lz|fov|orto" ...
#   gx|gz|gyaw: dónde se deja al gato («-» = no moverlo).  cx,cy,cz y lx,ly,lz: cámara y punto que mira («juego» = la cámara
#   del juego tal cual). fov (grados) y orto (tamaño ortográfico, 0 = perspectiva).
#   Salida: JPG en $DESTINO (por defecto la carpeta de revisión de Timo).
set -o pipefail
raiz=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P)
export ELBOSQUE_TMP=${ELBOSQUE_TMP:-$raiz/.coord-visual/ronda2/r8b-timo/tmp}   # /tmp se borra al reiniciar
source "$raiz/tools/luz/lib.sh"
# Una sola espera larga: el toma_turno de lib.sh reintenta cada 60 s y pierde el puesto en la cola frente a esperas continuas.
toma_turno(){
  exec 9>"$PROYECTO/Library/region-unity.lock" || return 1
  flock -w "$LUZ_ESPERA" 9 || { luz_log "sigue ocupado: no hago nada"; exec 9>&-; return 1; }
}
prefijo=${1:?prefijo}; shift
destino=${DESTINO:-$raiz/Art/Valdara/jugabilidad/pueblo-vivo/revision-2026-12-09/timo}
mkdir -p "$destino"
W=${CAPW:-1600}; H=${CAPH:-900}
tmp=$(mktemp -d "$LUZ_TMP/timo_vista_XXXXXX")
toma_turno || exit 1
estado=$(estado_editor)
case "$estado" in LIBRE*) ;; *) luz_log "Editor no libre: $estado"; suelta_turno; exit 3 ;; esac
TOMA_PREVIA=$(echo "$estado" | cut -d'|' -f2)
trap 'cierra_toma; exit 1' TERM INT HUP
abre_region Valdara.unity || { cierra_toma; exit 3; }
copia_partidas; prepara_panel; fija_vista
entra_play || { cierra_toma; exit 1; }
codigo=""
for f in $FLAGS; do codigo="$codigo ElBosque.Core.GameState.SetFlag(\"$f\", true);"; done
for f in $QUITAR; do codigo="$codigo ElBosque.Core.GameState.SetFlag(\"$f\", false);"; done
[ -n "$codigo" ] && evl "$codigo return \"banderas\";" 30 >/dev/null
# Con las banderas puestas puede arrancar un corto de entrada: se espera a que termine antes de la primera vista.
sleep 2
for i in $(seq 1 45); do
  [ "$(evl 'return ElBosque.Mission.Cutscene.AnyPlaying ? "corto" : "libre";' 20)" = libre ] && break
  sleep 2
done
for v in "$@"; do
  IFS='|' read -r nombre gx gz gyaw cam mira fov orto pre <<< "$v"
  # Opcional (9.º campo): C# que se ejecuta antes de la vista, solo en Play (mover algo para probar un sitio).
  [ -n "$pre" ] && evl "$pre return \"pre\";" 30 >/dev/null
  if [ "$gx" != "-" ]; then
    evl "UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>().Teleport(new UnityEngine.Vector3(${gx}f, 0.05f, ${gz}f), UnityEngine.Quaternion.Euler(0f, ${gyaw}f, 0f)); return \"tp\";" 30 >/dev/null
  fi
  sleep "${ESPERA:-3}"
  if [ "$cam" = "juego" ]; then pos="cam.transform.position"; rot="cam.transform.rotation"; fv="cam.fieldOfView"; os="cam.orthographic"; osz="cam.orthographicSize"
  else
    IFS=',' read -r cx cy cz <<< "$cam"; IFS=',' read -r lx ly lz <<< "$mira"
    pos="new UnityEngine.Vector3(${cx}f,${cy}f,${cz}f)"; rot="UnityEngine.Quaternion.LookRotation(new UnityEngine.Vector3(${lx}f,${ly}f,${lz}f)-new UnityEngine.Vector3(${cx}f,${cy}f,${cz}f), UnityEngine.Vector3.up)"
    fv="${fov:-40}f"; if [ "${orto:-0}" != "0" ]; then os="true"; osz="${orto}f"; else os="false"; osz="cam.orthographicSize"; fi
  fi
  evl "var cam = UnityEngine.Camera.main; var p0 = cam.transform.position; var r0 = cam.transform.rotation; var f0 = cam.fieldOfView; var o0 = cam.orthographic; var s0 = cam.orthographicSize;
    var p1 = $pos; var r1 = $rot; var f1 = $fv; var o1 = $os; var s1 = $osz;
    cam.transform.SetPositionAndRotation(p1, r1); cam.orthographic = o1; if (o1) cam.orthographicSize = s1; else cam.fieldOfView = f1; cam.ResetProjectionMatrix();
    var rt = new UnityEngine.RenderTexture($W, $H, 24); var old = cam.targetTexture; cam.targetTexture = rt; cam.Render(); cam.targetTexture = old;
    UnityEngine.RenderTexture.active = rt; var img = new UnityEngine.Texture2D($W, $H, UnityEngine.TextureFormat.RGB24, false); img.ReadPixels(new UnityEngine.Rect(0, 0, $W, $H), 0, 0); img.Apply(); UnityEngine.RenderTexture.active = null;
    System.IO.File.WriteAllBytes(\"$tmp/${prefijo}-${nombre}.png\", UnityEngine.ImageConversion.EncodeToPNG(img)); rt.Release();
    cam.transform.SetPositionAndRotation(p0, r0); cam.orthographic = o0; cam.fieldOfView = f0; if (o0) cam.orthographicSize = s0; cam.ResetProjectionMatrix(); return \"ok\";" 60 >/dev/null
done
luz_log "consola: $(UCMD_T=60 ucmd console get --tail 40 --level error | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,140}' | sort | uniq -c | head -4 | tr '\n' ' ')"
cierra_toma
trap - TERM INT HUP
for png in "$tmp"/*.png; do [ -f "$png" ] && magick "$png" -quality 90 "$destino/$(basename "${png%.png}").jpg"; done
ls "$destino" | grep "^$prefijo-"
