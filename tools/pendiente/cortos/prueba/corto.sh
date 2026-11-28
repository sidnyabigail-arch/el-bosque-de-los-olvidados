#!/usr/bin/env bash
# Prueba en Play de los cortos de Pip (fase 2). Se carga con source. Usa sin cambiarlas las ayudas de la prueba de personajes
# (tools/pendiente/personajes/prueba/lib.sh: mando virtual «Pers2Pad», pulsa, stick, camina, entra_play…) y cambia solo a
# dónde van las capturas, el registro y la copia de las partidas.
AQUI_CORTO=/home/usuario/Projects/Game/tools/pendiente/cortos/prueba
source /home/usuario/Projects/Game/tools/pendiente/personajes/prueba/lib.sh
export ELBOSQUE_TMP=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/cortos/tmp
mkdir -p "$ELBOSQUE_TMP"
CAP=/home/usuario/tmp-rescatado-2026-11-21/cortos-capturas
COPIA=/home/usuario/tmp-rescatado-2026-11-21/cortos-partidas
LOG=$AQUI_CORTO/registro.txt
LOCK=$PROYECTO/Library/region-unity.lock
SIGUE=$AQUI_CORTO/turno.sigue
mkdir -p "$CAP" "$COPIA"

# ¿Se puede? Cerrojo libre y Unity fuera de Play (no toma nada).
libre(){
  if [ -f "$SIGUE" ]; then echo "turno: lo tengo yo"; else flock -n "$LOCK" true && echo "cerrojo libre" || echo "cerrojo OCUPADO"; fi
  ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return "play " + UnityEditor.EditorApplication.isPlaying + " · compila " + UnityEditor.EditorApplication.isCompiling + " · " + s.path + (s.isDirty ? " SIN GUARDAR" : "");' 30
}
# Toma el cerrojo de tools/region/comun.sh con un proceso aparte que lo guarda hasta que se borre turno.sigue (o 2 h).
toma_turno(){
  [ -f "$SIGUE" ] && { echo "ya tengo el turno"; return 0; }
  touch "$SIGUE"
  ( exec 9>"$LOCK"; flock -n 9 || { rm -f "$SIGUE"; exit 1; }; echo $BASHPID > "$AQUI_CORTO/turno.pid"
    for i in $(seq 1 3600); do [ -f "$SIGUE" ] || break; sleep 2; done ) &
  sleep 1
  [ -f "$SIGUE" ] && { nota "turno tomado"; return 0; } || { echo "cerrojo ocupado: no tomo el turno"; return 1; }
}
suelta_turno(){ rm -f "$SIGUE"; sleep 3; flock -n "$LOCK" true && nota "turno soltado" || echo "el cerrojo sigue ocupado"; }

# Recompila en Unity lo instalado y espera; dice si existe el tipo del corto.
recompila(){
  ev 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 120 >/dev/null
  for i in $(seq 1 90); do sleep 2; r=$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo " + (System.Type.GetType("ElBosque.Mission.Cutscene, ElBosque.Runtime") != null);' 60); case "$r" in listo*) echo "$r"; return 0;; esac; done
  echo "sigue compilando: $r"; return 1
}

# Estado comparable tras el corto: hitos, carrete, Pip, flores, gato.
estado_corto(){ ev 'var sb = new System.Text.StringBuilder();
  foreach (var k in new[] { "bienvenida_valdara", "valdara.corto_carrete", "pip_carrete_caido", "valdara.carrete", "valdara.carrete_devuelto", "valdara.pip_gracias", "pip_conocido", "plaza_cruzada" })
    sb.Append(k + "=" + (ElBosque.Core.GameState.Reached(k) ? "sí" : "no") + " ");
  int n = 0; foreach (var d in UnityEngine.Resources.FindObjectsOfTypeAll<ElBosque.Core.ItemDefinition>()) if (d.Id == "carrete") n = ElBosque.Core.Inventory.Count(d);
  sb.Append("| en el bolso " + n + " ");
  foreach (var p in UnityEngine.Object.FindObjectsByType<ElBosque.Interaction.Pickup>(UnityEngine.FindObjectsInactive.Include)) if (p.name == "Carrete (suelo)") sb.Append("| carrete " + (p.gameObject.activeInHierarchy ? p.transform.position.ToString("F2") + " esc " + p.transform.localScale.x.ToString("0.00") : "oculto") + " ");
  foreach (var r in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.RollingProp>(UnityEngine.FindObjectsInactive.Include)) sb.Append(r.IsCreeping ? "rodando " : "quieto ");
  foreach (var n2 in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.NpcAnimator>(UnityEngine.FindObjectsInactive.Exclude)) if (n2.name.StartsWith("Pip")) { var w = n2.GetComponent<ElBosque.Mission.ScriptedWalk>(); sb.Append("| " + n2.name + " " + n2.transform.position.ToString("F2") + " y" + n2.transform.eulerAngles.y.ToString("0") + " tramo " + (w != null ? w.CurrentLeg + (w.enabled ? "" : " APAGADO") : "-") + (n2.IsHolding ? " lleva el carrete" : " sin carrete") + " clip " + (n2.CurrentClip ?? n2.CurrentLoop) + " "); }
  int f = 0; var g = UnityEngine.GameObject.Find("Mundo/Plaza/Flores que se caen"); if (g != null) foreach (UnityEngine.Transform t in g.transform) if (t.gameObject.activeSelf) f++;
  sb.Append("| flores en el suelo " + f + " ");
  var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
  sb.Append("| gato " + cat.transform.position.ToString("F2") + " " + cat.GetComponent<ElBosque.Player.PlayerInputReader>().Context + (cat.IsLocked ? " BLOQUEADO" : "") + " cine " + ElBosque.UI.Cinematics.Playing);
  return sb.ToString();' 60; }

registra(){ ev "$(sed -e "s#__DIR__#$CAP#" -e "s#__TAG__#$1#" -e "s#__PASO__#${2:-0.25}#" "$AQUI_CORTO/registrador.cs")" 60; }
registro(){ ev 'return (string)System.AppDomain.CurrentDomain.GetData("corto") ?? "-";'; }
# omite_en <segundo>: pulsa A en el mando virtual cuando el corto llega a ese segundo (desde dentro, sin la latencia de ev)
omite_en(){ ev "var pad = $PAD; float at = ${1}f; int held = -1; System.Action cb = null;
  cb = () => { if (held >= 0) { if (++held >= 3) { $IS.InputSystem.QueueStateEvent(pad, new $IS.LowLevel.GamepadState()); $IS.InputSystem.onBeforeUpdate -= cb; System.AppDomain.CurrentDomain.SetData(\"omite\", \"pulsado\"); } return; }
    foreach (var c in $U.Object.FindObjectsByType<ElBosque.Mission.Cutscene>($U.FindObjectsInactive.Exclude))
      if (c.IsPlaying && c.CurrentTime >= at) { $IS.InputSystem.QueueStateEvent(pad, new $IS.LowLevel.GamepadState().WithButton($IS.LowLevel.GamepadButton.South)); held = 0; System.AppDomain.CurrentDomain.SetData(\"omite\", \"en \" + c.CurrentTime.ToString(\"0.00\")); } };
  var prev = System.AppDomain.CurrentDomain.GetData(\"omiteCb\") as System.Action; if (prev != null) $IS.InputSystem.onBeforeUpdate -= prev;
  $IS.InputSystem.onBeforeUpdate += cb; System.AppDomain.CurrentDomain.SetData(\"omiteCb\", cb); System.AppDomain.CurrentDomain.SetData(\"omite\", \"esperando\"); return \"omitirá en ${1} s\";"; }

# Claves de PlayerPrefs: las que hay antes de la prueba, y borrar desde el Editor las que haya creado.
claves(){ grep -o 'pref name="[^"]*"' "$PARTIDAS/prefs" | sed 's/pref name="//;s/"$//' | sort; }
claves_antes(){ claves > "$COPIA/claves_antes.txt"; wc -l < "$COPIA/claves_antes.txt"; }
claves_borra(){ local nuevas k
  nuevas=$(comm -13 "$COPIA/claves_antes.txt" <(claves))
  # Las del juego también por HasKey: puede que el Editor no las haya escrito aún en el archivo.
  for k in opciones/volumen_general opciones/pantalla_completa opciones/volumen_efectos opciones/volumen_ambiente; do
    grep -qxF "$k" "$COPIA/claves_antes.txt" && continue
    [ "$(ev "return UnityEngine.PlayerPrefs.HasKey(\"$k\").ToString();" 30)" = "True" ] && nuevas="$nuevas $k"
  done
  nuevas=$(echo $nuevas | tr ' ' '\n' | sort -u)
  [ -z "$nuevas" ] && { echo "ninguna clave nueva"; return 0; }
  local code=""; for k in $nuevas; do code="$code UnityEngine.PlayerPrefs.DeleteKey(\"$k\");"; done
  ev "$code UnityEngine.PlayerPrefs.Save(); return \"borradas\";" 60; sleep 1; echo "nuevas: $nuevas"; echo "quedan nuevas: $(comm -13 "$COPIA/claves_antes.txt" <(claves) | tr '\n' ' ')"; }
