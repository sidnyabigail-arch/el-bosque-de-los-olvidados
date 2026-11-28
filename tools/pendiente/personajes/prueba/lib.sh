#!/usr/bin/env bash
# Prueba en Play de los personajes (tandas 2 y 3) con entrada real del Input System: un mando virtual («Pers2Pad»)
# al que se le encolan estados con QueueStateEvent, como las ayudas de cap1/prueba.sh de otro agente. Solo se
# teletransporta al gato CERCA de cada escena; el acercamiento, hablar, recoger y golpear van con stick y botones.
# Se carga con source. Las capturas van a la carpeta durable de abajo.
export ELBOSQUE_TMP=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/personajes/tmp
mkdir -p "$ELBOSQUE_TMP"
source /home/usuario/Projects/Game/tools/region/comun.sh
CAP=/home/usuario/tmp-rescatado-2026-11-21/personajes2-capturas
mkdir -p "$CAP"
PARTIDAS=~/.config/unity3d/DefaultCompany/ElBosque
COPIA=/home/usuario/tmp-rescatado-2026-11-21/personajes-partidas
LOG=/home/usuario/Projects/Game/tools/pendiente/personajes/prueba/registro.txt

U='UnityEngine'
IS='UnityEngine.InputSystem'
PAD="(($IS.Gamepad)System.Linq.Enumerable.First($IS.InputSystem.devices, d => d.name == \"Pers2Pad\"))"
CAT="$U.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>()"
INTER="$U.Object.FindAnyObjectByType<ElBosque.Interaction.Interactor>()"

nota(){ echo "$(date +%H:%M:%S) $*" | tee -a "$LOG"; }

guarda_partidas(){ mkdir -p "$COPIA"; cp -p "$PARTIDAS"/*.json "$PARTIDAS"/prefs "$COPIA"/; md5sum "$COPIA"/valdara_guardado.json; }
restaura_partidas(){
  mkdir -p "$COPIA/nuevas"
  for f in "$PARTIDAS"/*.json; do [ -f "$COPIA/$(basename "$f")" ] || mv "$f" "$COPIA/nuevas/"; done
  cp -p "$COPIA"/*.json "$COPIA"/prefs "$PARTIDAS"/
  md5sum "$PARTIDAS"/valdara_guardado.json; echo "claves de volumen en prefs: $(grep -ci volum "$PARTIDAS/prefs" || true)"
}

entra_play(){
  ( cd "$PROYECTO" && timeout 60 unity command editor set_auto_tick --enabled true >/dev/null 2>&1; timeout 120 unity command editor.playmode start >/dev/null 2>&1 )
  for i in $(seq 1 60); do sleep 1; ev 'return UnityEditor.EditorApplication.isPlaying && UnityEngine.Time.frameCount > 30 ? "ready" : "wait";' 60 | grep -q ready && return 0; done
  return 1
}
sal_play(){ ( cd "$PROYECTO" && timeout 120 unity command editor.playmode stop >/dev/null 2>&1 ); sleep 4; }

pad_crea(){ ev "if (System.Linq.Enumerable.Any($IS.InputSystem.devices, d => d.name == \"Pers2Pad\")) return \"ya\"; $IS.InputSystem.AddDevice<$IS.Gamepad>(\"Pers2Pad\"); return \"creado\";"; }
pad_quita(){ ev "foreach (var d in System.Linq.Enumerable.ToArray($IS.InputSystem.devices)) if (d.name == \"Pers2Pad\") $IS.InputSystem.RemoveDevice(d); return \"quitado\";"; }
# pulsa <South|West|East|North|Start> [segundos]
pulsa(){
  ev "$IS.InputSystem.QueueStateEvent($PAD, new $IS.LowLevel.GamepadState().WithButton($IS.LowLevel.GamepadButton.$1)); return \"abajo\";" >/dev/null
  sleep "${2:-0.25}"
  ev "$IS.InputSystem.QueueStateEvent($PAD, new $IS.LowLevel.GamepadState()); return \"arriba\";" >/dev/null
}
# stick <x> <y> <segundos>
stick(){
  ev "var s = new $IS.LowLevel.GamepadState(); s.leftStick = new $U.Vector2(${1}f, ${2}f); $IS.InputSystem.QueueStateEvent($PAD, s); return \"stick\";" >/dev/null
  sleep "$3"
  ev "$IS.InputSystem.QueueStateEvent($PAD, new $IS.LowLevel.GamepadState()); return \"suelto\";" >/dev/null
}
# acercate <x> <z> <distancia> [pasos]: el stick apunta hacia el sitio según la cámara (como un jugador) hasta llegar.
acercate(){ local i r
  for i in $(seq 1 "${4:-14}"); do
    r=$(ev "var cat = $CAT; var cam = $U.Camera.main.transform; var d = new $U.Vector3(${1}f - cat.transform.position.x, 0f, ${2}f - cat.transform.position.z);
      if (d.magnitude <= ${3}f) return \"llegado \" + d.magnitude.ToString(\"0.00\");
      var f = $U.Vector3.ProjectOnPlane(cam.forward, $U.Vector3.up).normalized; var rgt = $U.Vector3.ProjectOnPlane(cam.right, $U.Vector3.up).normalized; var n = d.normalized;
      var s = new $IS.LowLevel.GamepadState(); s.leftStick = new $U.Vector2($U.Vector3.Dot(n, rgt), $U.Vector3.Dot(n, f)).normalized * (d.magnitude < 1.2f ? 0.5f : 1f);
      $IS.InputSystem.QueueStateEvent($PAD, s); return \"va \" + d.magnitude.ToString(\"0.00\");" 60)
    case "$r" in llegado*) ev "$IS.InputSystem.QueueStateEvent($PAD, new $IS.LowLevel.GamepadState()); return \"\";" >/dev/null; echo "$r"; return 0;; esac
    sleep 0.35
  done
  ev "$IS.InputSystem.QueueStateEvent($PAD, new $IS.LowLevel.GamepadState()); return \"\";" >/dev/null; echo "no llegó: $r"; return 1
}
# lleva <x> <z> <giro> [y]: solo para dejar al gato cerca de una escena
lleva(){ ev "$CAT.Teleport(new $U.Vector3(${1}f, ${4:-0.05}f, ${2}f), $U.Quaternion.Euler(0f, ${3}f, 0f)); return \"tp\";" >/dev/null; }
# captura <nombre>: la pantalla de juego con la interfaz
captura(){ rm -f "$CAP/$1.png"; ev "$U.ScreenCapture.CaptureScreenshot(\"$CAP/$1.png\"); return \"pedida\";" >/dev/null; for i in $(seq 1 12); do [ -s "$CAP/$1.png" ] && break; sleep 0.5; done; [ -s "$CAP/$1.png" ] && echo "$CAP/$1.png" || echo "SIN CAPTURA $1"; }
# vista <nombre> [raíz]: la cámara de juego en grande, sin interfaz; dice dónde cae el personaje (para recortar)
vista(){ local W=2400 H=1350
  ev "var cam = $U.Camera.main; var rt = new $U.RenderTexture($W, $H, 24); var old = cam.targetTexture; cam.targetTexture = rt; string where = \"\";
    $U.Transform t = null; foreach (var x in $U.Object.FindObjectsByType<$U.Transform>($U.FindObjectsInactive.Exclude)) if (x.name == \"${2:-}\" && (x.GetComponent<ElBosque.Mission.NpcAnimator>() != null || x.GetComponent<ElBosque.Combat.Corteza>() != null)) t = x;
    if (t != null) { var p = cam.WorldToScreenPoint(t.position + $U.Vector3.up * 0.5f); where = ((int)p.x) + \" \" + ($H - (int)p.y); }
    cam.Render(); cam.targetTexture = old; $U.RenderTexture.active = rt; var img = new $U.Texture2D($W, $H, $U.TextureFormat.RGB24, false); img.ReadPixels(new $U.Rect(0, 0, $W, $H), 0, 0); img.Apply(); $U.RenderTexture.active = null;
    System.IO.File.WriteAllBytes(\"$CAP/$1.png\", $U.ImageConversion.EncodeToPNG(img)); rt.Release(); return where;" 60; }
recorta(){ magick "$CAP/$1.png" -crop $((2*${4:-220}))x$((2*${4:-220}))+$(($2-${4:-220}))+$(($3-${4:-220})) +repage -resize 200% "$CAP/$1_cerca.png"; echo "$CAP/$1_cerca.png"; }
reduce(){ magick "$CAP/$1.png" -resize "${2:-50}%" "$CAP/$1_m.png"; echo "$CAP/$1_m.png"; }

# Estado de los personajes animados activos (NpcAnimator y CortezaAnimator) y del Animator.
estado(){ ev 'string[] names = {"Reposo","Hablar","Caminar","Senalar","Martillar","Llevar","Sorpresa","Saludar","Sobresalto","Correr","CorrerCarrete","Tropezar","Recoger","Oreja","Latente","Emerger","Cargar","Golpe","Recuperar","Aturdida","Desarmada"};
  System.Func<UnityEngine.Animator, string> st = a => { if (a == null || !a.isActiveAndEnabled) return "apagado"; var i = a.GetCurrentAnimatorStateInfo(0); string s = "?"; foreach (var k in names) if (i.shortNameHash == UnityEngine.Animator.StringToHash(k)) s = k; if (a.IsInTransition(0)) { var n = a.GetNextAnimatorStateInfo(0); foreach (var k in names) if (n.shortNameHash == UnityEngine.Animator.StringToHash(k)) s += "->" + k; } return s + " t=" + i.normalizedTime.ToString("0.00"); };
  var sb = new System.Text.StringBuilder();
  foreach (var n in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.NpcAnimator>(UnityEngine.FindObjectsInactive.Exclude)) sb.Append(n.name + " y" + n.transform.eulerAngles.y.ToString("0") + " " + st(n.Animator) + " | ");
  foreach (var c in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.CortezaAnimator>(UnityEngine.FindObjectsInactive.Exclude)) { var k = c.GetComponent<ElBosque.Combat.Corteza>(); sb.Append("Corteza " + k.Current + (k.Emerging ? " saliendo" : "") + " vida " + k.Health.Current + " " + st(c.GetComponentInChildren<UnityEngine.Animator>()) + " | "); }
  return sb.ToString();' 60; }
dialogo(){ ev "var r = $U.Object.FindAnyObjectByType<ElBosque.Dialogue.DialogueRunner>(); if (!r.IsRunning) return \"sin diálogo\"; if (r.ShowingChoices) { var s = \"\"; for (int i = 0; i < r.Choices.Count; i++) s += \" | \" + (i == r.Selected ? \">\" : \"\") + r.Choices[i].text; return \"opciones:\" + s; } return r.Speaker + \": \" + r.CurrentLine.text;"; }
objetivo(){ ev "return \"[\" + (($INTER).Current == null ? \"nada\" : ($INTER).Current.Prompt + \" / \" + ($INTER).CurrentAvailability) + \"]\";"; }
hito(){ ev "return ElBosque.Core.GameState.Reached(\"$1\").ToString();"; }
pos(){ ev "var p = $CAT.transform.position; return p.x.ToString(\"0.00\") + \" \" + p.y.ToString(\"0.00\") + \" \" + p.z.ToString(\"0.00\") + \" vida \" + $CAT.GetComponent<ElBosque.Combat.Health>().Current + \" ctx \" + $CAT.GetComponent<ElBosque.Player.PlayerInputReader>().Context;"; }
# lento <escala>: solo el reloj, para que la latencia de cada llamada (≈1,3 s) no se coma las ventanas del combate
lento(){ ev "$U.Time.timeScale = ${1}f; return \"timeScale ${1}\";"; }
errores(){ ( cd "$PROYECTO" && timeout 60 unity command console get --tail 60 --level error 2>&1 | grep -v claude-code-hint | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,240}' | sort | uniq -c | head -10 ); }
# toque <x> <y>: un toque de stick que se suelta solo tres actualizaciones de entrada después (un paso de menú, sin repetir)
toque(){ ev "var pad = $PAD; var s = new $IS.LowLevel.GamepadState(); s.leftStick = new $U.Vector2(${1}f, ${2}f); $IS.InputSystem.QueueStateEvent(pad, s);
  int n = 0; System.Action cb = null; cb = () => { if (++n < 3) return; $IS.InputSystem.QueueStateEvent(pad, new $IS.LowLevel.GamepadState()); $IS.InputSystem.onBeforeUpdate -= cb; }; $IS.InputSystem.onBeforeUpdate += cb; return \"toque\";" >/dev/null; }
# esquiva <x> <y>: stick hacia un lado y B a la vez, y se suelta
esquiva(){ ev "var s = new $IS.LowLevel.GamepadState().WithButton($IS.LowLevel.GamepadButton.East); s.leftStick = new $U.Vector2(${1}f, ${2}f); $IS.InputSystem.QueueStateEvent($PAD, s); return \"esquiva\";" >/dev/null; sleep 0.3; ev "$IS.InputSystem.QueueStateEvent($PAD, new $IS.LowLevel.GamepadState()); return \"\";" >/dev/null; }
# corteza: estado, posición y frente de la Corteza activa más cercana al gato
corteza(){ ev "var cat = $CAT; ElBosque.Combat.Corteza best = null; foreach (var c in $U.Object.FindObjectsByType<ElBosque.Combat.Corteza>($U.FindObjectsInactive.Exclude)) if (best == null || (c.transform.position - cat.transform.position).sqrMagnitude < (best.transform.position - cat.transform.position).sqrMagnitude) best = c;
  var f = best.transform.position + best.transform.forward * 0.85f; var a = best.GetComponent<ElBosque.Combat.CortezaAnimator>();
  return best.Current + \" \" + f.x.ToString(\"0.00\", System.Globalization.CultureInfo.InvariantCulture) + \" \" + f.z.ToString(\"0.00\", System.Globalization.CultureInfo.InvariantCulture) + \" \" + best.Health.Current + \" \" + (a != null ? a.CurrentClip : \"-\") + \" gato \" + cat.GetComponent<ElBosque.Combat.Health>().Current;"; }
jugador_on(){ ev "$(cat /home/usuario/Projects/Game/tools/pendiente/personajes/prueba/jugador.cs)" 60; }
jugador_off(){ ev "var cb = System.AppDomain.CurrentDomain.GetData(\"jugadorCb\") as System.Action; if (cb != null) $IS.InputSystem.onBeforeUpdate -= cb; System.AppDomain.CurrentDomain.SetData(\"jugadorCb\", null); $IS.InputSystem.QueueStateEvent($PAD, new $IS.LowLevel.GamepadState()); return \"jugador quitado\";"; }
jugador(){ ev 'return (string)System.AppDomain.CurrentDomain.GetData("jugador") ?? "-";'; }
# camina <x> <z> <distancia> [segundos]: dirige el stick en cada actualización de entrada (como un jugador que corrige
# sobre la marcha) y lo suelta al llegar, mirando al sitio. Mucho más precisa que «acercate».
camina(){ ev "var pad = $PAD; var cat = $CAT; var goal = new $U.Vector3(${1}f, 0f, ${2}f); float until = $U.Time.realtimeSinceStartup + ${4:-25}f;
  System.AppDomain.CurrentDomain.SetData(\"camina\", \"va\"); System.Action cb = null;
  cb = () => { var d = goal - cat.transform.position; d.y = 0f; var s = new $IS.LowLevel.GamepadState();
    bool done = d.magnitude <= ${3}f || $U.Time.realtimeSinceStartup > until;
    if (!done) { var cam = $U.Camera.main.transform; var f = $U.Vector3.ProjectOnPlane(cam.forward, $U.Vector3.up).normalized; var r = $U.Vector3.ProjectOnPlane(cam.right, $U.Vector3.up).normalized; var n = d.normalized; s.leftStick = new $U.Vector2($U.Vector3.Dot(n, r), $U.Vector3.Dot(n, f)).normalized * (d.magnitude < 1.5f ? 0.35f : 0.8f); }
    $IS.InputSystem.QueueStateEvent(pad, s);
    if (done) { $IS.InputSystem.onBeforeUpdate -= cb; System.AppDomain.CurrentDomain.SetData(\"camina\", (d.magnitude <= ${3}f ? \"llegado \" : \"tiempo \") + d.magnitude.ToString(\"0.00\")); } };
  $IS.InputSystem.onBeforeUpdate += cb; return \"camina\";" >/dev/null
  local r; for i in $(seq 1 40); do sleep 0.7; r=$(ev 'return (string)System.AppDomain.CurrentDomain.GetData("camina");'); case "$r" in va) ;; *) echo "$r"; return 0;; esac; done; echo "sin respuesta: $r"; }
# gira_camara <rumbo>: mueve el stick derecho (como un jugador) hasta que la cámara mire hacia ese rumbo (grados, 0 = +Z)
gira_camara(){ ev "var pad = $PAD; float goal = ${1}f; float until = $U.Time.realtimeSinceStartup + 6f; System.AppDomain.CurrentDomain.SetData(\"gira\", \"va\"); System.Action cb = null;
  cb = () => { var f = $U.Camera.main.transform.forward; float h = $U.Mathf.Atan2(f.x, f.z) * $U.Mathf.Rad2Deg; float d = $U.Mathf.DeltaAngle(h, goal); var s = new $IS.LowLevel.GamepadState();
    bool done = $U.Mathf.Abs(d) < 6f || $U.Time.realtimeSinceStartup > until; if (!done) s.rightStick = new $U.Vector2($U.Mathf.Clamp(d / 40f, -1f, 1f), 0f);
    $IS.InputSystem.QueueStateEvent(pad, s); if (done) { $IS.InputSystem.onBeforeUpdate -= cb; System.AppDomain.CurrentDomain.SetData(\"gira\", \"rumbo \" + h.ToString(\"0\")); } };
  $IS.InputSystem.onBeforeUpdate += cb; return \"gira\";" >/dev/null; sleep 2.5; ev 'return (string)System.AppDomain.CurrentDomain.GetData("gira");'; }
