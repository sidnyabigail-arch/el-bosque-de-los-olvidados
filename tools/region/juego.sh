#!/usr/bin/env bash
# Uso: juego.sh <prefijo> "x|z|yaw[|y]" ...      (variables: CAPW y CAPH, por defecto 1600×900)
# El cuarto campo es la altura a la que se deja al gato (por defecto 0,05: suelo a ras de y = 0); hace falta en
# regiones con pasarelas o terrazas a distintas alturas.
# Con REGION=<región> abre antes la escena de esa región (otro agente pudo dejar abierta la suya).
# Capturas con la cámara de juego, en Play, llevando al gato a cada punto. Deja <prefijo>_<n>.png en $TMP.
# Entra en Play si hace falta y sale al terminar SOLO si entró este guion: si Unity ya estaba en Play, es el
# usuario jugando y no se le saca. Al final imprime cuántos errores dejó la consola.
source "$(dirname "$0")/comun.sh"
W=${CAPW:-1600}; H=${CAPH:-900}
turno_unity
mio=0
if [ -n "$REGION" ]; then carga_region "$REGION"; unity_libre && { abre_escena || exit 1; }; fi
if [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();')" != "True" ]; then
  ( cd "$PROYECTO" && timeout 60 unity command editor set_auto_tick --enabled true >/dev/null 2>&1; timeout 120 unity command editor.playmode start >/dev/null 2>&1 ); mio=1
  for i in $(seq 1 40); do sleep 1; ev 'return UnityEditor.EditorApplication.isPlaying && UnityEngine.Time.frameCount > 30 ? "ready" : "wait";' 60 | grep -q ready && break; done
fi
prefijo=${1:?Uso: juego.sh <prefijo> \"x|z|yaw\" ...}; shift; i=0
for pos in "$@"; do
  IFS='|' read -r x z yaw y <<< "$pos"
  ev "UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>().Teleport(new UnityEngine.Vector3(${x}f, ${y:-0.05}f, ${z}f), UnityEngine.Quaternion.Euler(0f, ${yaw:-0}f, 0f)); return \"tp\";" 60 >/dev/null
  sleep 3
  ev "var cam = UnityEngine.Camera.main; var rt = new UnityEngine.RenderTexture($W, $H, 24); var old = cam.targetTexture; cam.targetTexture = rt; cam.Render(); cam.targetTexture = old; UnityEngine.RenderTexture.active = rt; var img = new UnityEngine.Texture2D($W, $H, UnityEngine.TextureFormat.RGB24, false); img.ReadPixels(new UnityEngine.Rect(0, 0, $W, $H), 0, 0); img.Apply(); UnityEngine.RenderTexture.active = null; System.IO.File.WriteAllBytes(\"$TMP/${prefijo}_$i.png\", UnityEngine.ImageConversion.EncodeToPNG(img)); rt.Release(); return \"ok\";" 60 >/dev/null
  i=$((i+1))
done
echo "capturas: $i en $TMP/${prefijo}_*.png"
( cd "$PROYECTO" && timeout 60 unity command console get --tail 30 --level error 2>&1 | grep -v claude-code-hint | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,200}' | sort | uniq -c | head -6 )
[ $mio = 1 ] && { ( cd "$PROYECTO" && timeout 120 unity command editor.playmode stop >/dev/null 2>&1 ); sleep 3; echo "play detenido"; }
