#!/usr/bin/env bash
# Pasos de una tanda de la prueba de los cortos (los lanza corre.sh con su tope; el cierre no es cosa de este guion).
# Cada paso deja su resultado en registro.txt; al primero que falla, para.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/cortos/prueba
source "$AQUI/corto.sh" >/dev/null 2>&1
TANDA=$1
apunta(){ nota "[$TANDA] $*"; }
falla(){ apunta "FALLA: $*"; exit 1; }
espera_registro(){ local r; for i in $(seq 1 "$1"); do r=$(registro); case "$r" in acabado*) apunta "registrador: $r"; return 0;; esac; sleep 1; done; apunta "registrador sin acabar: $r"; return 1; }
espera_corto_fuera(){ for i in $(seq 1 "$1"); do [ "$(ev 'return ElBosque.UI.Cinematics.Playing.ToString();' 20)" = "False" ] && return 0; sleep 1; done; return 1; }
# Estado de la cabaña (tanda 2): hitos, bolso, Pip, la caja, las cintas y el objetivo.
estado_cabana(){ ev 'var sb = new System.Text.StringBuilder();
  foreach (var k in new[] { "brumo_conocido", "pip_en_cabana", "valdara.gancho_farol", "valdara.corto_farol", "valdara.pip_farol", "prueba_cinta_preservada", "valdara.corto_caja_testigos", "pip_en_casa" })
    sb.Append(k + "=" + (ElBosque.Core.GameState.Reached(k) ? "sí" : "no") + " ");
  foreach (var d in UnityEngine.Resources.FindObjectsOfTypeAll<ElBosque.Core.ItemDefinition>()) if (d.Id == "cinta" || d.Id == "farol") sb.Append("| " + d.Id + " " + ElBosque.Core.Inventory.Count(d) + " ");
  System.Func<UnityEngine.Vector3, string> v = q => "(" + q.x.ToString("0.00") + ", " + q.z.ToString("0.00") + ")";
  var pip = UnityEngine.GameObject.Find("Mundo/Plaza/Pip (tarde)");
  if (pip != null) { var w = pip.GetComponent<ElBosque.Mission.ScriptedWalk>(); sb.Append("| Pip " + v(pip.transform.position) + " y" + pip.transform.eulerAngles.y.ToString("0") + " tramo " + w.CurrentLeg + (w.IsWalking ? " andando" : " quieto"));
    foreach (var t in pip.GetComponentsInChildren<UnityEngine.Transform>(true)) if (t.name == "Cinta_Violeta") sb.Append(" cinta muñeca " + (t.gameObject.activeInHierarchy ? "sí" : "no")); }
  var box = UnityEngine.GameObject.Find("Mundo/Cabaña de Brumo/Caja de testigos");
  if (box != null) sb.Append(" | caja " + v(box.transform.position) + " cinta " + (box.transform.Find("Cinta sobre la caja").gameObject.activeInHierarchy ? "sí" : "no") + " hilo " + (box.transform.Find("Hilo dorado").gameObject.activeInHierarchy && box.transform.Find("Hilo dorado").GetComponent<UnityEngine.LineRenderer>().enabled ? "sí" : "no"));
  var bow = UnityEngine.GameObject.Find("Mundo/Gancho del farol/Cinta del farol"); sb.Append(" | lazo del farol " + (bow != null ? "sí" : "no"));
  var brumo = UnityEngine.GameObject.Find("Mundo/Brumo"); if (brumo != null) sb.Append(" | Brumo " + v(brumo.transform.position) + " y" + brumo.transform.eulerAngles.y.ToString("0"));
  sb.Append(" | objetivo: " + ElBosque.Core.Notebook.Objective);
  return sb.ToString();' 30; }
# Lo de antes de la cabaña, hecho a mano: el carrete devuelto y Pip guiando (sus tramos corren solos hasta la cabaña).
antes_cabana(){ ev 'foreach (var k in new[] { "bienvenida_valdara", "valdara.corto_carrete", "valdara.carrete", "valdara.carrete_devuelto", "valdara.pip_gracias" }) ElBosque.Core.GameState.TryConsume(k);
  foreach (var k in new[] { "pip_carrete_caido", "pip_conocido", "llegada_plaza" }) ElBosque.Core.GameState.SetFlag(k);
  return "hecho";' 30; }
# pasa_dialogos <segundos>: avanza con A cada línea de las conversaciones del corto hasta que el registrador acaba.
pasa_dialogos(){ local d; for i in $(seq 1 "$1"); do case "$(registro)" in acabado*) return 0;; esac; d=$(dialogo); if [ "$d" != "sin diálogo" ]; then apunta "línea: $d"; pulsa South; sleep 0.9; else sleep 0.7; fi; done; }
# Estado del puente (tanda 3): hitos, tablas en el bolso, los tablones del puente y las del corto, Mora, el gato y la cámara.
estado_puente(){ ev 'var sb = new System.Text.StringBuilder();
  foreach (var k in new[] { "valdara.puente_arroyo", "valdara.corto_puente" }) sb.Append(k + "=" + (ElBosque.Core.GameState.Reached(k) ? "sí" : "no") + " ");
  foreach (var d in UnityEngine.Resources.FindObjectsOfTypeAll<ElBosque.Core.ItemDefinition>()) if (d.Id == "tabla") sb.Append("| tablas " + ElBosque.Core.Inventory.Count(d) + " ");
  System.Func<UnityEngine.Vector3, string> v = q => "(" + q.x.ToString("0.00") + ", " + q.y.ToString("0.00") + ", " + q.z.ToString("0.00") + ")";
  var bridge = UnityEngine.GameObject.Find("Mundo/Entrada/Puente");
  foreach (UnityEngine.Transform t in bridge.transform.Find("Tablones nuevos")) sb.Append("| tablón " + v(t.position) + (t.gameObject.activeInHierarchy ? " visible" : " oculto"));
  foreach (UnityEngine.Transform t in bridge.transform.Find("Tablas del corto")) sb.Append("| " + t.name + (t.gameObject.activeInHierarchy ? " visible" : " oculta"));
  var mora = UnityEngine.GameObject.Find("Mundo/Entrada/Mora (entrada)/Mora"); if (mora != null) sb.Append(" | Mora " + v(mora.transform.position));
  var cam = UnityEngine.Camera.main; sb.Append(" | cámara " + ElBosque.Cameras.CameraDirector.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>().Target + (cam.orthographic ? " orto" : " persp " + cam.fieldOfView.ToString("0")));
  return sb.ToString();' 30; }
dame_tablas(){ ev 'foreach (var d in UnityEngine.Resources.FindObjectsOfTypeAll<ElBosque.Core.ItemDefinition>()) if (d.Id == "tabla") { ElBosque.Core.Inventory.Add(d, 2); return "2 tablas"; } return "sin tabla";' 30; }
# vista_juego: que la ventana Game se vea (sin ella no se dibuja el juego: ni registrador ni capturas). No le da el foco.
vista_juego(){ ev 'var t = typeof(UnityEditor.EditorWindow).Assembly.GetType("UnityEditor.GameView"); var all = UnityEngine.Resources.FindObjectsOfTypeAll(t);
  UnityEditor.EditorWindow w; string how;
  if (all.Length == 0) { w = (UnityEditor.EditorWindow)UnityEngine.ScriptableObject.CreateInstance(t); w.Show(); how = "abierta ahora"; }
  else { w = (UnityEditor.EditorWindow)all[0]; how = "ya abierta"; }
  // La de las pruebas (si no había ninguna): flotante, 16:9, y se cierra al acabar (corre.sh, cierre).
  if (all.Length == 0 || w.titleContent.text == "Game (cortos)" || (all.Length == 1 && w.position.width < 700f)) { w.titleContent = new UnityEngine.GUIContent("Game (cortos)"); w.position = new UnityEngine.Rect(60f, 60f, 1600f, 940f); how += ", de las pruebas"; }
  w.Repaint();
  return how + " · " + w.position.width.ToString("0") + "×" + w.position.height.ToString("0");' 30; }
# espera_corto <id> <s>: hasta que ese corto se ha visto y ya no está en marcha (no depende de que se dibuje el juego).
espera_corto(){ for i in $(seq 1 "$2"); do [ "$(ev "foreach (var c in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.Cutscene>(UnityEngine.FindObjectsInactive.Include)) if (c.PersistentId == \"$1\") return (c.HasPlayed && !c.IsPlaying).ToString(); return \"-\";" 20)" = "True" ] && return 0; sleep 1; done; return 1; }
# Pip guiando (tras el corto de las gracias): posición, tramo, si anda o espera, y a qué distancia está el gato.
pip_guia(){ ev 'var pip = UnityEngine.GameObject.Find("Mundo/Plaza/Pip (tarde)"); var w = pip.GetComponent<ElBosque.Mission.ScriptedWalk>(); var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>().transform;
  var p = pip.transform.position; float d = UnityEngine.Vector3.ProjectOnPlane(cat.position - p, UnityEngine.Vector3.up).magnitude;
  return "Pip (" + p.x.ToString("0.0") + ", " + p.z.ToString("0.0") + ") tramo " + w.CurrentLeg + (w.IsWalking ? (w.IsMoving ? " corre" : " ESPERA") : " quieto") + " · gato a " + d.ToString("0.0") + " m";' 20; }
guia_ya(){ ev 'foreach (var k in new[] { "bienvenida_valdara", "valdara.corto_carrete", "valdara.carrete", "valdara.carrete_devuelto", "valdara.pip_gracias" }) ElBosque.Core.GameState.TryConsume(k);
  foreach (var k in new[] { "pip_carrete_caido", "pip_conocido", "pip_guia_cabana" }) ElBosque.Core.GameState.SetFlag(k); return "Pip guía";' 20; }
cap(){ captura "$1" >/dev/null; }
# charla: avanza con A la conversación en curso; en un menú, sale con B.
charla(){ local d; for i in $(seq 1 14); do d=$(dialogo); case "$d" in "sin diálogo") return 0;; opciones:*) apunta "menú: $d"; pulsa East; sleep 1;; *) apunta "línea: $d"; pulsa South; sleep 1.1;; esac; done; }
control(){ apunta "control antes: $(pos)"; stick 0.5 0.5 0.6; sleep 0.3; apunta "control después de 0,6 s de stick: $(pos)"; }

case "$TANDA" in
prepara)
  apunta "Editor al empezar: $(ev 'int n = 0; foreach (var d in UnityEngine.InputSystem.InputSystem.devices) if (d.name == "Pers2Pad") n++; return "mandos virtuales " + n + " · registrador " + (System.AppDomain.CurrentDomain.GetData("cortoCb") != null ? "puesto" : "no") + " · arranque del Editor hace " + (UnityEditor.EditorApplication.timeSinceStartup / 60.0).ToString("0") + " min";' 30)"
  apunta "consola al empezar: $(errores)"
  apunta "recompila: $(recompila)"
  e=$(errores); apunta "consola: $e"; echo "$e" | grep -q '"consoleErrors":0' || falla "errores en la consola"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  apunta "$(ev 'return ElBosque.EditorTools.SandboxBuilder.ApplyPipCutscenes();' 200)"
  apunta "consola: $(errores)"
  ;;
juega)
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  lleva -2 -15 8; sleep 2
  apunta "$(registra c1b 0.25)"
  apunta "bienvenida dada por vista: $(ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); return "sí";')"
  espera_registro 40 || falla "el corto del carrete no acabó"
  apunta "tras el corto 1: $(estado_corto)"
  control
  apunta "al carrete: $(camina 2.12 -11.25 0.75 20) · objetivo $(objetivo)"
  pulsa South; sleep 0.6
  apunta "recogido: $(estado_corto)"
  apunta "a Pip: $(camina -0.72 -12.02 0.85 20) · objetivo $(objetivo)"
  apunta "$(registra c2 0.25)"
  pulsa South
  espera_registro 40 || falla "el corto de las gracias no acabó"
  apunta "tras el corto 2: $(estado_corto)"
  for i in $(seq 1 16); do [ "$(ev 'foreach (var w in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.ScriptedWalk>(UnityEngine.FindObjectsInactive.Exclude)) if (w.name.StartsWith("Pip")) return w.IsWalking.ToString(); return "-";' 20)" = "False" ] && break; sleep 1; done
  apunta "Pip en la plaza: $(estado_corto | grep -oE 'Pip \(tarde\)[^|]*')"
  apunta "a hablar con Pip: $(camina -2.8 -4.7 0.9 20) · objetivo $(objetivo)"
  pulsa South; sleep 0.6; apunta "diálogo: $(dialogo)"
  for i in 1 2 3 4; do pulsa South; sleep 0.6; apunta "diálogo: $(dialogo)"; done
  apunta "hitos al final: $(estado_corto | cut -d'|' -f1)"
  apunta "consola: $(errores)"
  ;;
omite)
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  lleva -2 -15 8; sleep 2
  apunta "$(registra s1 0.25)"
  apunta "$(omite_en 4.0)"
  apunta "bienvenida dada por vista: $(ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); return "sí";')"
  espera_registro 30 || falla "el corto omitido no acabó"
  apunta "omitido $(ev 'return (string)System.AppDomain.CurrentDomain.GetData("omite") ?? "-";')"
  apunta "tras el corto 1 omitido: $(estado_corto)"
  control
  apunta "al carrete: $(camina 2.12 -11.25 0.75 20) · objetivo $(objetivo)"
  pulsa South; sleep 0.6
  apunta "a Pip: $(camina -0.72 -12.02 0.85 20) · objetivo $(objetivo)"
  apunta "$(registra s2 0.25)"
  apunta "$(omite_en 3.0)"
  pulsa South
  espera_registro 30 || falla "el corto de las gracias omitido no acabó"
  apunta "omitido $(ev 'return (string)System.AppDomain.CurrentDomain.GetData("omite") ?? "-";')"
  apunta "tras el corto 2 omitido: $(estado_corto)"
  for i in $(seq 1 16); do [ "$(ev 'foreach (var w in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.ScriptedWalk>(UnityEngine.FindObjectsInactive.Exclude)) if (w.name.StartsWith("Pip")) return w.IsWalking.ToString(); return "-";' 20)" = "False" ] && break; sleep 1; done
  apunta "Pip en la plaza: $(estado_corto | grep -oE 'Pip \(tarde\)[^|]*')"
  apunta "a hablar con Pip: $(camina -2.8 -4.55 0.3 20) · objetivo $(objetivo)"
  pulsa South; sleep 0.6; apunta "diálogo: $(dialogo)"
  for i in 1 2 3 4; do pulsa South; sleep 0.6; apunta "diálogo: $(dialogo)"; done
  apunta "hitos al final: $(estado_corto | cut -d'|' -f1)"
  apunta "consola: $(errores)"
  ;;
uno)
  # Tanda 1 de los cortos nuevos: el corto de las gracias con la conversación entera, Pip corre a la cabaña y el objetivo.
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  lleva -2 -15 8; sleep 2
  apunta "$(omite_en 1.0)"
  apunta "bienvenida dada por vista: $(ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); return "sí";')"
  espera_corto_fuera 20 || falla "el corto del carrete no acabó"
  sleep 1
  apunta "antes de devolverlo, charla con Pip: $(camina -0.95 -12.6 0.35 20) · objetivo $(objetivo)"
  pulsa South; sleep 0.8; apunta "diálogo: $(dialogo)"; pulsa South; sleep 0.6
  apunta "al carrete: $(camina 2.12 -11.25 0.75 20) · objetivo $(objetivo)"
  pulsa South; sleep 0.6
  apunta "a Pip: $(camina -0.72 -12.02 0.85 20) · objetivo $(objetivo)"
  apunta "$(registra g1 0.25)"
  pulsa South; sleep 2.2
  for i in $(seq 1 14); do d=$(dialogo); [ "$d" = "sin diálogo" ] && break; apunta "línea: $d"; pulsa South; sleep 1.1; done
  espera_registro 30 || falla "el corto de las gracias no acabó"
  apunta "tras el corto: $(estado_corto)"
  apunta "objetivo del cuaderno: $(ev 'return ElBosque.Core.Notebook.Objective;') · guía $(hito pip_guia_cabana)"
  for i in $(seq 1 30); do [ "$(hito pip_en_cabana)" = "True" ] && break; sleep 1; done
  apunta "Pip en la cabaña: $(hito pip_en_cabana) · $(estado_corto | grep -oE 'Pip \(tarde\)[^|]*')"
  lleva -26.6 0.4 300; sleep 1.5
  apunta "a hablar con Pip en la cabaña: $(camina -28.0 2.0 0.35 15) · objetivo $(objetivo)"
  pulsa South; sleep 0.8; apunta "diálogo: $(dialogo)"; pulsa South; sleep 0.6
  apunta "hitos al final: $(estado_corto | cut -d'|' -f1)"
  apunta "consola: $(errores)"
  ;;
dos)
  # Tanda 2: el corto del farol y la cinta (C02.02) y el de la caja de testigos, con entrada real.
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  apunta "antes de la cabaña: $(antes_cabana)"
  lleva -27.0 1.2 38; sleep 1.5
  apunta "a Brumo: $(camina -26.55 1.7 0.3 10) · objetivo $(objetivo)"
  pulsa South; sleep 0.9; apunta "diálogo: $(dialogo)"; pulsa South; sleep 0.8; apunta "diálogo: $(dialogo)"; pulsa South; sleep 0.8; apunta "diálogo: $(dialogo)"
  pulsa East; sleep 0.8; apunta "tras Brumo: $(dialogo)"
  for i in $(seq 1 30); do [ "$(hito pip_en_cabana)" = "True" ] && break; sleep 1; done
  apunta "antes de colgar: $(estado_cabana)"
  camina -27.42 1.4 0.3 10 >/dev/null
  apunta "al gancho: $(camina -27.42 2.1 0.22 10) · objetivo $(objetivo)"
  apunta "$(registra k1 0.5)"
  pulsa South 0.7
  pasa_dialogos 90
  espera_registro 20 || falla "el corto del farol no acabó"
  apunta "tras el corto del farol: $(estado_cabana)"
  camina -26.85 1.5 0.3 10 >/dev/null
  apunta "a la caja: $(camina -26.85 2.3 0.22 10) · objetivo $(objetivo)"
  apunta "$(registra k2 0.35)"
  pulsa South
  espera_registro 40 || falla "el corto de la caja no acabó"
  apunta "tras el corto de la caja: $(estado_cabana)"
  control
  apunta "consola: $(errores)"
  ;;
dos_omite)
  # Tanda 2, omitiendo: el del farol en el segundo 2 (antes de la charla) y el de la caja en el 2.
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  apunta "antes de la cabaña: $(antes_cabana)"
  lleva -27.0 1.2 38; sleep 1.5
  apunta "a Brumo: $(camina -26.55 1.7 0.3 10) · objetivo $(objetivo)"
  pulsa South; sleep 0.9; pulsa South; sleep 0.8; pulsa South; sleep 0.8; pulsa East; sleep 0.8
  for i in $(seq 1 30); do [ "$(hito pip_en_cabana)" = "True" ] && break; sleep 1; done
  camina -27.42 1.4 0.3 10 >/dev/null
  apunta "al gancho: $(camina -27.42 2.1 0.22 10) · objetivo $(objetivo)"
  apunta "$(registra o1 0.25)"
  apunta "$(omite_en 2.0)"
  pulsa South 0.9; sleep 0.5
  apunta "tras colgar: farol colgado $(hito valdara.gancho_farol) · objetivo $(objetivo) · cortos $(ev 'var s = ""; foreach (var c in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.Cutscene>(UnityEngine.FindObjectsInactive.Include)) if (c.IsPlaying) s += c.name + " "; return s == "" ? "ninguno" : s;') · ctx $(pos)"
  espera_corto valdara.corto_farol 40 || falla "el corto del farol omitido no acabó"
  espera_registro 8 || apunta "sin capturas"
  apunta "omitido $(ev 'return (string)System.AppDomain.CurrentDomain.GetData("omite") ?? "-";')"
  apunta "tras omitir el del farol: $(estado_cabana)"
  camina -26.85 1.5 0.3 10 >/dev/null
  apunta "a la caja: $(camina -26.85 2.3 0.22 10) · objetivo $(objetivo)"
  apunta "$(registra o2 0.25)"
  apunta "$(omite_en 2.0)"
  pulsa South
  espera_corto valdara.corto_caja_testigos 30 || falla "el corto de la caja omitido no acabó"
  espera_registro 8 || apunta "sin capturas"
  apunta "tras omitir el de la caja: $(estado_cabana)"
  control
  apunta "consola: $(errores)"
  ;;
cuatro)
  # Tanda 4: conversaciones puestas en escena solas (DialogueStaging): Mora en la entrada (zona TER), Brumo y Elio.
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  lleva -3.6 -36.0 40; sleep 2
  apunta "cámara junto a Mora: $(ev 'return ElBosque.Cameras.CameraDirector.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>().Target.ToString();')"
  apunta "a Mora: $(camina -3.0 -35.4 0.3 10) · objetivo $(objetivo)"
  apunta "$(registra e1 0.25)"
  pulsa South; sleep 1.2
  charla
  espera_registro 15 || apunta "el escenario de Mora no acabó"
  apunta "tras Mora: $(pos) · cámara $(ev 'var c = UnityEngine.Camera.main; return (c.orthographic ? "orto" : "persp fov " + c.fieldOfView.ToString("0")) + " en " + c.transform.position.ToString("F2");')"
  lleva -27.0 1.2 38; sleep 1.5
  apunta "a Brumo: $(camina -26.55 1.7 0.3 10) · objetivo $(objetivo)"
  apunta "$(registra e2 0.25)"
  pulsa South; sleep 1.2
  charla
  espera_registro 15 || apunta "el escenario de Brumo no acabó"
  lleva 26.2 -0.4 30; sleep 1.5
  apunta "a Elio: $(camina 26.6 0.3 0.3 10) · objetivo $(objetivo)"
  apunta "$(registra e3 0.25)"
  pulsa South; sleep 1.2
  charla
  espera_registro 15 || apunta "el escenario de Elio no acabó"
  control
  apunta "consola: $(errores)"
  ;;
tres)
  # Tanda 3: las tablas del puente A (C01.02), con la acción del jugador.
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  apunta "$(dame_tablas)"
  lleva -5.0 -34.1 0; sleep 2
  apunta "al puente: $(camina -5.0 -33.3 0.15 10) · objetivo $(objetivo)"
  apunta "antes: $(estado_puente)"
  apunta "$(registra p1 0.25)"
  pulsa South 1.0
  espera_corto valdara.corto_puente 60 || falla "el corto del puente no acabó"
  espera_registro 8 || apunta "sin capturas"
  apunta "después: $(estado_puente)"
  control
  apunta "cruza: $(camina -5.1 -28.0 0.4 12) · $(pos)"
  apunta "consola: $(errores)"
  ;;
tres_omite)
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  apunta "$(dame_tablas)"
  lleva -5.0 -34.1 0; sleep 2
  apunta "al puente: $(camina -5.0 -33.3 0.15 10) · objetivo $(objetivo)"
  apunta "$(registra q1 0.25)"
  apunta "$(omite_en 3.0)"
  pulsa South 1.0
  espera_corto valdara.corto_puente 40 || falla "el corto del puente omitido no acabó"
  espera_registro 8 || apunta "sin capturas"
  apunta "omitido $(ev 'return (string)System.AppDomain.CurrentDomain.GetData("omite") ?? "-";')"
  apunta "después de omitir: $(estado_puente)"
  control
  apunta "cruza: $(camina -5.1 -28.0 0.4 12) · $(pos)"
  apunta "consola: $(errores)"
  ;;
guia)
  # Pip guía hasta la cabaña: se para y llama si el gato se queda atrás, sigue si se acerca, y solo a los 12 s si no.
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  lleva 0.6 -12.6 330; sleep 1.5
  apunta "$(guia_ya)"
  sleep 2.5; apunta "t+3 s: $(pip_guia)"
  sleep 2.5; apunta "t+6 s: $(pip_guia)"; cap guia_0006
  sleep 1.5; apunta "t+8 s: $(pip_guia)"; cap guia_0008
  apunta "el gato se acerca: $(camina -2.4 -6.4 0.6 12) · $(pip_guia)"; cap guia_0012
  for i in 1 2 3 4 5 6 7; do sleep 2; apunta "  el gato se queda: $(pip_guia)"; [ $i = 3 ] && cap guia_0020; [ $i = 6 ] && cap guia_0030; done
  for i in $(seq 1 25); do [ "$(hito pip_en_cabana)" = "True" ] && break; sleep 2; done
  apunta "llega a la cabaña solo: $(hito pip_en_cabana) · $(pip_guia)"
  apunta "consola: $(errores)"
  ;;
guia2)
  # Pip guía con el gato detrás: se para a unos metros, se vuelve y lo llama; sigue cuando el gato llega. Para la hoja.
  apunta "partidas copiadas: $(guarda_partidas | cut -c1-8)… · claves antes: $(claves_antes)"
  REGION_ESCENA=Valdara.unity abre_escena > "$AQUI/../tmp_abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$AQUI/../tmp_abre.txt")"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  lleva 0.6 -12.6 330; sleep 1.5
  apunta "$(guia_ya)"; cap guia2_0001
  sleep 2; cap guia2_0003
  sleep 2.5; apunta "$(pip_guia)"
  apunta "el gato se queda a unos 4,5 m: $(camina -0.6 -7.6 0.4 10) · $(pip_guia)"; cap guia2_0010
  sleep 0.6; cap guia2_0011
  apunta "el gato llega: $(camina -1.8 -5.6 0.4 10) · $(pip_guia)"; sleep 0.3; cap guia2_0012
  sleep 1.5; cap guia2_0014
  sleep 2; apunta "$(pip_guia)"
  apunta "lo sigue: $(camina -5.6 -1.6 0.4 12) · $(pip_guia)"; cap guia2_0020
  sleep 0.6; cap guia2_0021
  apunta "llega: $(camina -8.0 0.0 0.4 10) · $(pip_guia)"; sleep 0.3; cap guia2_0022
  sleep 1.5; cap guia2_0024
  apunta "consola: $(errores)"
  ;;
esac
