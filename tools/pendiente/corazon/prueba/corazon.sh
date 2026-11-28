#!/usr/bin/env bash
# Funciones de la prueba en Play del Corazón Blanco (se carga con source; no toma el cerrojo: lo tiene corre.sh).
# Mando virtual «CorazonPad» con el Input System (QueueStateEvent dentro de onBeforeUpdate, como un jugador), vistas con
# la cámara de juego y comprobaciones (posición, caídas, atascos, ocultación del arco y de la copa, fotogramas por segundo).
source /home/usuario/Projects/Game/tools/region/comun.sh
AQUI_PRUEBA=/home/usuario/Projects/Game/tools/pendiente/corazon/prueba
CAP=/home/usuario/Projects/Game/Art/CorazonBlanco/region/vistas/juego
mkdir -p "$CAP"
PARTIDAS=~/.config/unity3d/DefaultCompany/ElBosque
COPIA=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/partidas
REG=$AQUI_PRUEBA/registro.txt
U='UnityEngine'
IS='UnityEngine.InputSystem'
PAD="(($IS.Gamepad)System.Linq.Enumerable.First($IS.InputSystem.devices, d => d.name == \"CorazonPad\"))"
CAT="$U.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>()"

nota(){ echo "$(date +%H:%M:%S) [${TANDA:-?}] $*" >> "$REG"; }

entra_play(){
  ( cd "$PROYECTO" && timeout 60 unity command editor set_auto_tick --enabled true >/dev/null 2>&1; timeout 120 unity command editor.playmode start >/dev/null 2>&1 )
  for i in $(seq 1 60); do sleep 1; ev 'return UnityEditor.EditorApplication.isPlaying && UnityEngine.Time.frameCount > 30 ? "ready" : "wait";' 30 | grep -q ready && return 0; done
  return 1
}
sal_play(){ ( cd "$PROYECTO" && timeout 120 unity command editor.playmode stop >/dev/null 2>&1 ); sleep 3; }

pad_crea(){ ev "if (System.Linq.Enumerable.Any($IS.InputSystem.devices, d => d.name == \"CorazonPad\")) return \"ya\"; $IS.InputSystem.AddDevice<$IS.Gamepad>(\"CorazonPad\"); return \"creado\";" 30; }
# Quita el mando y los ganchos de la prueba (también fuera de Play).
pad_quita(){ ev "var cb = System.AppDomain.CurrentDomain.GetData(\"corazonCb\") as System.Action; if (cb != null) $IS.InputSystem.onBeforeUpdate -= cb; System.AppDomain.CurrentDomain.SetData(\"corazonCb\", null);
  int n = 0; foreach (var d in System.Linq.Enumerable.ToArray($IS.InputSystem.devices)) if (d.name == \"CorazonPad\") { $IS.InputSystem.RemoveDevice(d); n++; } return \"mandos quitados: \" + n;" 30; }

# lleva <x> <y> <z> <giro>: deja al gato en un sitio (solo para empezar un tramo o para una vista)
lleva(){ ev "$CAT.Teleport(new $U.Vector3(${1}f, ${2}f, ${3}f), $U.Quaternion.Euler(0f, ${4}f, 0f)); return \"tp\";" 30 >/dev/null; }
pos(){ ev "var c = $CAT; var p = c.transform.position; var cc = c.GetComponent<$U.CharacterController>(); return p.x.ToString(\"0.00\") + \" \" + p.y.ToString(\"0.00\") + \" \" + p.z.ToString(\"0.00\") + (cc.isGrounded ? \" en suelo\" : \" en el aire\") + \" · contexto \" + c.GetComponent<ElBosque.Player.PlayerInputReader>().Context + \" · motor \" + (c.enabled ? \"activo\" : \"APAGADO\") + \" · controlador \" + (cc.enabled ? \"activo\" : \"APAGADO\");" 30; }

# camina <x> <z> <distancia> [segundos]: el stick apunta al sitio en cada actualización de entrada (relativo a la cámara) y se
# suelta al llegar o al acabarse el tiempo. Anota la y más baja, el recorrido y si se quedó parado (atasco) más de 1,5 s.
camina(){ ev "var pad = $PAD; var cat = $CAT; var goal = new $U.Vector3(${1}f, 0f, ${2}f); float until = $U.Time.realtimeSinceStartup + ${4:-25}f;
  float minY = cat.transform.position.y; var last = cat.transform.position; float still = 0f, lastT = $U.Time.realtimeSinceStartup, worstStill = 0f;
  System.AppDomain.CurrentDomain.SetData(\"camina\", \"va\"); System.Action cb = null;
  cb = () => { if (!$U.Application.isPlaying) return; var p = cat.transform.position; var d = goal - p; d.y = 0f; var s = new $IS.LowLevel.GamepadState();
    float now = $U.Time.realtimeSinceStartup, dt = now - lastT; lastT = now; minY = $U.Mathf.Min(minY, p.y);
    if ((p - last).magnitude < 0.25f * dt) still += dt; else still = 0f; last = p; worstStill = $U.Mathf.Max(worstStill, still);
    bool done = d.magnitude <= ${3}f || now > until || still > 4f;
    if (!done) { var cam = $U.Camera.main.transform; var f = $U.Vector3.ProjectOnPlane(cam.forward, $U.Vector3.up).normalized; var r = $U.Vector3.ProjectOnPlane(cam.right, $U.Vector3.up).normalized; var n = d.normalized; s.leftStick = new $U.Vector2($U.Vector3.Dot(n, r), $U.Vector3.Dot(n, f)).normalized * (d.magnitude < 1.2f ? 0.45f : 0.9f); }
    $IS.InputSystem.QueueStateEvent(pad, s);
    if (done) { $IS.InputSystem.onBeforeUpdate -= cb; System.AppDomain.CurrentDomain.SetData(\"corazonCb\", null);
      System.AppDomain.CurrentDomain.SetData(\"camina\", (d.magnitude <= ${3}f ? \"llegado\" : still > 4f ? \"ATASCADO\" : \"TIEMPO\") + \" a \" + d.magnitude.ToString(\"0.00\") + \" m; y mínima \" + minY.ToString(\"0.00\") + \"; parado como mucho \" + worstStill.ToString(\"0.0\") + \" s; en (\" + p.x.ToString(\"0.0\") + \", \" + p.y.ToString(\"0.00\") + \", \" + p.z.ToString(\"0.0\") + \")\"); } };
  var prev = System.AppDomain.CurrentDomain.GetData(\"corazonCb\") as System.Action; if (prev != null) $IS.InputSystem.onBeforeUpdate -= prev;
  $IS.InputSystem.onBeforeUpdate += cb; System.AppDomain.CurrentDomain.SetData(\"corazonCb\", cb); return \"camina\";" 30 >/dev/null
  local r i; for i in $(seq 1 60); do sleep 0.6; r=$(ev 'return (string)System.AppDomain.CurrentDomain.GetData("camina");' 30); case "$r" in va) ;; *) echo "$r"; return 0;; esac; done; echo "sin respuesta: $r"; }

# ocultos: qué piezas con IsoOccluder están ocultas ahora (sus mallas solo dan sombra)
ocultos(){ ev "var sb = new System.Text.StringBuilder(); foreach (var o in $U.Object.FindObjectsByType<ElBosque.Cameras.IsoOccluder>()) { var r = o.GetComponentInChildren<$U.Renderer>(); if (r != null && r.shadowCastingMode == $U.Rendering.ShadowCastingMode.ShadowsOnly) sb.Append(o.name).Append(\"; \"); } return sb.Length == 0 ? \"ninguna\" : sb.ToString();" 30; }

# vista <nombre>: la cámara de juego a 1600×900, sin interfaz
vista(){ ev "var cam = $U.Camera.main; var rt = new $U.RenderTexture(1600, 900, 24); var old = cam.targetTexture; cam.targetTexture = rt; cam.Render(); cam.targetTexture = old; $U.RenderTexture.active = rt; var img = new $U.Texture2D(1600, 900, $U.TextureFormat.RGB24, false); img.ReadPixels(new $U.Rect(0, 0, 1600, 900), 0, 0); img.Apply(); $U.RenderTexture.active = null; System.IO.File.WriteAllBytes(\"$CAP/$1.png\", $U.ImageConversion.EncodeToPNG(img)); rt.Release(); $U.Object.Destroy(img); return \"ok\";" 60 >/dev/null; [ -s "$CAP/$1.png" ] && echo "$CAP/$1.png" || echo "SIN VISTA $1"; }

# fps: fotogramas por segundo del bucle del Editor en 4 s y lo que tarda la cámara de juego en pintar (media de 10)
fps(){ local a b; a=$(ev 'return UnityEngine.Time.frameCount + " " + UnityEngine.Time.realtimeSinceStartup.ToString(System.Globalization.CultureInfo.InvariantCulture);' 30); sleep 4
  b=$(ev 'return UnityEngine.Time.frameCount + " " + UnityEngine.Time.realtimeSinceStartup.ToString(System.Globalization.CultureInfo.InvariantCulture);' 30)
  local r; r=$(ev "var cam = $U.Camera.main; var rt = new $U.RenderTexture(1600, 900, 24); var old = cam.targetTexture; cam.targetTexture = rt; cam.Render(); var sw = System.Diagnostics.Stopwatch.StartNew(); for (int i = 0; i < 10; i++) cam.Render(); sw.Stop(); cam.targetTexture = old; rt.Release(); return (sw.Elapsed.TotalMilliseconds / 10).ToString(\"0.0\");" 60)
  echo "$a $b" | awk -v r="$r" '{printf "bucle del Editor %.0f fotogramas/s (%d en %.1f s); cámara de juego %s ms por imagen a 1600×900\n", ($3-$1)/($4-$2), $3-$1, $4-$2, r}'; }

errores(){ ( cd "$PROYECTO" && timeout 60 unity command console get --tail 80 --level error 2>&1 | grep -v claude-code-hint | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,240}' | sort | uniq -c | head -12 ); }
avisos(){ ( cd "$PROYECTO" && timeout 60 unity command console get --tail 80 --level warning 2>&1 | grep -v claude-code-hint | grep -oE '"message":"[^"]{0,160}' | sort | uniq -c | sort -rn | head -6 ); }

# Claves de PlayerPrefs: las de antes de la prueba; al acabar se borran desde el Editor las que haya creado.
claves(){ grep -o 'pref name="[^"]*"' "$PARTIDAS/prefs" | sed 's/pref name="//;s/"$//' | sort; }
claves_borra(){ local nuevas k
  nuevas=$(comm -13 "$COPIA/claves_antes.txt" <(claves))
  for k in opciones/volumen_general opciones/pantalla_completa opciones/volumen_efectos opciones/volumen_ambiente opciones/volumen_musica; do
    grep -qxF "$k" "$COPIA/claves_antes.txt" && continue
    [ "$(ev "return UnityEngine.PlayerPrefs.HasKey(\"$k\").ToString();" 30)" = "True" ] && nuevas="$nuevas $k"
  done
  nuevas=$(echo $nuevas | tr ' ' '\n' | sort -u)
  [ -z "$nuevas" ] && { echo "ninguna clave nueva"; return 0; }
  local code=""; for k in $nuevas; do code="$code UnityEngine.PlayerPrefs.DeleteKey(\"$k\");"; done
  ev "$code UnityEngine.PlayerPrefs.Save(); return \"borradas\";" 60 >/dev/null; sleep 1; echo "borradas: $(echo $nuevas)"; }
