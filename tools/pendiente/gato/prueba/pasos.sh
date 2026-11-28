#!/usr/bin/env bash
# Pasos de una tanda de la prueba del gato de Tripo (los lanza corre.sh con su tope y su cierre). Cada paso deja su resultado
# en registro.txt; al primero que falla, para. Tandas:
#   fps               Play en Valdara: fotogramas por segundo en el sendero y en la plaza, y fotos del gato.
#   instala           instalar.sh instalar (o actualiza) y recompilar (sin Play).
#   prueba_import     prueba_import.cs: importación de prueba aparte y comparación Humanoid/Generic (sin Play).
#   importa           instalar.sh modelo + CharacterImport.ImportCat() y comprobaciones (sin Play).
#   volver            instalar.sh volver + reimportar el gato antiguo (sin Play).
#   raiz, corteza, giros   Play en Valdara con el jugador de jugador.cs y el registrador (ráfagas y tiras).
#   p04, p06, p07     autopruebas.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/gato/prueba
source "$AQUI/gato.sh" >/dev/null 2>&1
TANDA=$1
RAIZJ=/home/usuario/Projects/Game
A=$RAIZJ/ElBosque/Assets/_Project
ORIGINAL_MD5=09ba0d2bc20564e50d29bd79ca35dadb
apunta(){ nota "[$TANDA] $*"; }
falla(){ apunta "FALLA: $*"; exit 1; }

partidas_copia(){
  local m; m=$(md5sum "$PARTIDAS/valdara_guardado.json" | cut -d' ' -f1)
  [ "$m" = "$ORIGINAL_MD5" ] || { apunta "valdara_guardado.json no es el del usuario ($m)"; return 1; }
  guarda_partidas >/dev/null; touch "$COPIA/.tanda_$TANDA"
  apunta "partidas copiadas: ${m:0:8}… · claves antes: $(claves_antes)"
}
a_escena(){
  REGION_ESCENA=$1 abre_escena > "$ELBOSQUE_TMP/abre.txt" 2>&1 || { apunta "no abre $1: $(cat "$ELBOSQUE_TMP/abre.txt")"; return 1; }
  apunta "escena: $(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)"
}
espera_jugador(){ local r; for i in $(seq 1 $(( $1 / 3 ))); do sleep 3; r=$(jugador); case "$r" in *acabado*) echo "$r"; return 0;; esac; done; echo "SIN ACABAR: $r"; return 1; }
espera_fps(){ local r; for i in $(seq 1 30); do sleep 1; r=$(ev 'return (string)System.AppDomain.CurrentDomain.GetData("gatoFps") ?? "-";' 20); case "$r" in fps*) echo "$r"; return 0;; esac; done; echo "sin medida: $r"; }
recompila_gato(){
  ev 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 180 >/dev/null
  for i in $(seq 1 120); do sleep 2; r=$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo " + (System.Type.GetType("ElBosque.Player.CatLook, ElBosque.Runtime") != null);' 60); case "$r" in listo*) echo "$r"; return 0;; esac; done
  echo "sigue compilando: $r"; return 1
}
estado_gato(){ ev 'var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>(); var smr = cat.GetComponentInChildren<UnityEngine.SkinnedMeshRenderer>(); var an = cat.GetComponentInChildren<UnityEngine.Animator>(); var cc = cat.GetComponent<UnityEngine.CharacterController>();
  return "malla " + smr.sharedMesh.name + " " + smr.sharedMesh.subMeshCount + " submallas, material " + smr.sharedMaterials[0].name + " (" + smr.sharedMaterials[0].shader.name + ") ×" + smr.sharedMaterials.Length + " · avatar " + (an.avatar != null ? an.avatar.name + (an.isHuman ? " humano" : "") + (an.avatar.isValid ? " válido" : " NO válido") : "-") + " · controlador " + (an.runtimeAnimatorController != null ? an.runtimeAnimatorController.name : "-") + " · cápsula h" + cc.height + " r" + cc.radius + " · ojos " + cat.transform.Find("Ojos").localPosition.ToString("F3");' 30; }

prueba_play_inicio(){ # partidas, Valdara, Play, ventana y mando
  partidas_copia || falla "partidas"
  a_escena Valdara.unity || falla "Valdara"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
}

prueba_play(){ # prueba_play <modo> <segundos>: el jugador de jugador.cs con el registrador, en el sendero
  local modo=$1 run
  run=$modo-$(date +%H%M%S)
  prueba_play_inicio
  if [ "$modo" = corteza ] || [ "$modo" = barrido ]; then al_sendero corteza; else al_sendero; fi
  sleep 1.5
  apunta "gato: $(estado_gato)"
  apunta "cámara en el punto de control: $(modo_camara)"
  # Sin las zonas TER del sendero (combate y vistas en ISO), salvo con CON_ZONAS=1 (la prueba del arreglo de la raíz).
  if [ "$modo" != corteza ] && [ "$modo" != barrido ] && [ "${CON_ZONAS:-0}" = 0 ]; then apunta "$(sin_zonas_ter)"; sleep 1.5; apunta "cámara: $(modo_camara)"; fi
  # Una vez el juego se quedó en pausa (timeScale 0) nada más empezar: se dice y se cierra el menú con Start.
  r=$(ev 'return UnityEngine.Time.timeScale.ToString("0.00");' 30)
  if [ "$r" = "0.00" ]; then apunta "EN PAUSA al empezar (timeScale 0): cierro el menú con Start"; pulsa Start 0.2; sleep 1; apunta "timeScale $(ev 'return UnityEngine.Time.timeScale.ToString("0.00");' 30)"; fi
  mkdir -p "$CAP/$run"
  echo "$run" > "$AQUI/.ultima_$modo"
  apunta "$(pasos_fijos)"
  apunta "$(registra "$run")"
  apunta "$(juega "$modo")"
  apunta "jugador: $(espera_jugador "$2")"
  apunta "$(vuelca "$run")"
  apunta "$(jugador_off)"
  apunta "$(registra_off)"
  apunta "$(reloj_normal)"
  apunta "consola: $(errores | tr '\n' ' ')"
  apunta "imágenes en $CAP/$run: $(ls "$CAP/$run" | grep -cE '\.(jpg|png)$')"
}

autoprueba(){ # autoprueba <P04|P06|P07> <escena> <segundos> [argumento]
  partidas_copia || falla "partidas"
  a_escena "$2" || falla "$2"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  sleep 2
  apunta "lanza: $(ev "ElBosque.DevTools.$1SelfTest.Run(${4:-}); return \"lanzada\";" 30)"
  local r
  for i in $(seq 1 $(( $3 / 4 ))); do sleep 4; r=$(ev 'return ElBosque.DevTools.SandboxSelfTest.Finished.ToString();' 20); [ "$r" = "True" ] && break; done
  ev "System.IO.File.WriteAllText(\"$AQUI/$1_informe.txt\", ElBosque.DevTools.SandboxSelfTest.Report); return \"ok\";" 30 >/dev/null
  apunta "$1 terminada: $r · $(head -c 400 "$AQUI/$1_informe.txt" | tr '\n' ' ')"
  apunta "consola: $(errores | tr '\n' ' ')"
}

case "$TANDA" in
fps)
  prueba_play_inicio
  apunta "gato: $(estado_gato)"
  al_sendero; sleep 3
  apunta "cámara: $(modo_camara)"
  ev "$(sed -e 's/__N__/300/' "$AQUI/fps.cs")" 30 >/dev/null
  apunta "sendero (3,6, −46,6): $(espera_fps)"
  apunta "$(foto "fps_${ETIQUETA:-x}_sendero")"
  lleva -2 -15 8; sleep 3
  apunta "cámara: $(modo_camara)"
  ev "$(sed -e 's/__N__/300/' "$AQUI/fps.cs")" 30 >/dev/null
  apunta "plaza (−2, −15): $(espera_fps)"
  apunta "$(foto "fps_${ETIQUETA:-x}_plaza")"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
instala)
  apunta "consola al empezar: $(errores | tr '\n' ' ')"
  if [ -f "$A/Scripts/Player/CatLook.cs" ]; then out=$(ELBOSQUE_TMP="$ELBOSQUE_TMP" "$RAIZJ/tools/pendiente/gato/instalar.sh" actualiza 2>&1 | grep -v "Sendero.cs" | tail -12 | tr '\n' ' ')
  else out=$(ELBOSQUE_TMP="$ELBOSQUE_TMP" "$RAIZJ/tools/pendiente/gato/instalar.sh" instalar 2>&1 | grep -v "Sendero.cs" | tail -12 | tr '\n' ' '); fi
  apunta "instalar: $out"
  [ -f "$A/Scripts/Player/CatLook.cs" ] || falla "no se instaló"
  apunta "recompila: $(recompila_gato)"
  e=$(errores); apunta "consola: $(echo "$e" | tr '\n' ' ')"; echo "$e" | grep -q '"consoleErrors":0' || falla "errores en la consola"
  apunta "sombreador: $(ev 'var s = UnityEngine.Shader.Find("ElBosque/DibujoPersonaje"); return s == null ? "NO está" : s.name + " compila " + UnityEditor.ShaderUtil.ShaderHasError(s).ToString().Replace("False", "sin errores").Replace("True", "CON ERRORES") + ", pases " + s.passCount;' 60)"
  ;;
prueba_import)
  apunta "consola al empezar: $(errores | tr '\n' ' ')"
  apunta "$(GUION_SEG=400 guion prueba_import.cs -e "s#__OUT__#$AQUI/prueba_import.txt#" -e "s#__BORRA__#${BORRA:-true}#")"
  apunta "$(head -c 1500 "$AQUI/prueba_import.txt" | tr '\n' ' ')"
  apunta "carpeta de prueba: $(ev 'return UnityEditor.AssetDatabase.IsValidFolder("Assets/_Project/Art/Models/_PruebaGato") ? "sigue" : "borrada";' 30)"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
importa)
  apunta "consola al empezar: $(errores | tr '\n' ' ')"
  apunta "carpeta de prueba: $(ev 'if (!UnityEditor.AssetDatabase.IsValidFolder("Assets/_Project/Art/Models/_PruebaGato")) return "no había"; UnityEditor.AssetDatabase.DeleteAsset("Assets/_Project/Art/Models/_PruebaGato"); return "borrada";' 120)"
  g1=$(grep -m1 '^guid:' "$A/Art/Models/Gato.fbx.meta"); g2=$(grep -m1 '^guid:' "$A/Art/Animations/Gato.controller.meta")
  apunta "modelo: $("$RAIZJ/tools/pendiente/gato/instalar.sh" modelo 2>&1 | tail -2 | tr '\n' ' ')"
  apunta "hora de la reimportación: $(date '+%Y-%m-%d %H:%M:%S')"
  apunta "refresh: $(ev 'UnityEditor.AssetDatabase.Refresh(); return "hecho";' 300)"
  apunta "importa: $(ev "ElBosque.EditorTools.CharacterImport.ImportCat(); System.IO.File.WriteAllText(\"$AQUI/importacion.txt\", ElBosque.EditorTools.CharacterImport.LastImportSummary); return \"hecho\";" 400)"
  apunta "$(tr '\n' ' ' < "$AQUI/importacion.txt" | head -c 2500)"
  [ "$g1" = "$(grep -m1 '^guid:' "$A/Art/Models/Gato.fbx.meta")" ] && apunta "Gato.fbx conserva su GUID" || falla "Gato.fbx cambió de GUID"
  [ "$g2" = "$(grep -m1 '^guid:' "$A/Art/Animations/Gato.controller.meta")" ] && apunta "Gato.controller conserva su GUID" || falla "Gato.controller cambió de GUID"
  apunta "ids: $(ev 'var go = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>("Assets/_Project/Art/Models/Gato.fbx"); var sb = new System.Text.StringBuilder(); foreach (var o in new UnityEngine.Object[] { go.transform, go.GetComponent<UnityEngine.Animator>(), go.GetComponentInChildren<UnityEngine.SkinnedMeshRenderer>(), go.GetComponent<UnityEngine.Animator>().avatar }) { string g; long id; UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o, out g, out id); sb.Append(o.GetType().Name + " " + id + "; "); } return sb.ToString();' 60)"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
volver)
  apunta "volver: $("$RAIZJ/tools/pendiente/gato/instalar.sh" volver 2>&1 | tail -2 | tr '\n' ' ')"
  apunta "reimporta: $(ev 'UnityEditor.AssetDatabase.Refresh(); UnityEditor.AssetDatabase.ImportAsset("Assets/_Project/Art/Models/Gato.fbx", UnityEditor.ImportAssetOptions.ForceUpdate); UnityEditor.AssetDatabase.ImportAsset("Assets/_Project/Art/Animations/Gato.controller", UnityEditor.ImportAssetOptions.ForceUpdate); return "hecho";' 400)"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
vistas)
  # Vistas del gato desde la cámara de juego: tercera persona en el sendero; en la plaza (ISO) de frente, de espaldas, de
  # lado y junto a Pip; de noche; e inspección. Fotos a capturas/ (vista_gato, 1920×1080, y recorte ×3).
  prueba_play_inicio
  apunta "gato: $(estado_gato)"
  apunta "$(ev 'return "CatLook: " + ElBosque.Player.CatLook.Apply() + " cambiadas ahora (ya hechas al cargar si 0)";' 30)"
  al_sendero; sleep 5
  apunta "cámara: $(modo_camara)"; apunta "$(foto ${PRE:-v}_tercera_sendero 260)"
  apunta "bienvenida: $(ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); return "dada";' 30)"
  lleva -2 -15 8; sleep 3; apunta "cámara: $(modo_camara)"
  for m in "frente 180" "espalda 0" "lado 90" "lado_izq -90"; do set -- $m; apunta "$(orienta "$2")"; sleep 1.5; apunta "$(foto "${PRE:-v}_iso_$1" 160)"; done
  apunta "$(junto_a Pip 0.85)"; sleep 1.5; apunta "$(foto ${PRE:-v}_junto_a_pip 260)"
  apunta "$(junto_a Mora 0.85)"; sleep 1.5; apunta "$(foto ${PRE:-v}_junto_a_mora 260)"
  lleva -2 -15 8; sleep 1; apunta "noche: $(ev 'UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>().Apply(ElBosque.Core.TimeOfDay.Phase.Night); return "noche";' 30)"
  apunta "$(orienta 150)"; sleep 1.5; apunta "$(foto ${PRE:-v}_noche_iso 160)"
  apunta "$(junto_a Pip 0.85)"; sleep 1.2; apunta "$(foto ${PRE:-v}_noche_junto_a_pip 260)"
  apunta "tarde: $(ev 'UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>().Apply(ElBosque.Core.TimeOfDay.Phase.Evening); return "tarde";' 30)"
  apunta "inspección: $(inspecciona)"; sleep 3; apunta "cámara: $(modo_camara)"
  apunta "$(ev 'var d = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>(); ElBosque.Interaction.InspectionPoint best = null; foreach (var p in UnityEngine.Object.FindObjectsByType<ElBosque.Interaction.InspectionPoint>(UnityEngine.FindObjectsInactive.Exclude)) if (best == null || p.InteractionPoint.magnitude < best.InteractionPoint.magnitude) best = p; d.RequestInspection(best); return "inspección pedida al director";' 30)"
  sleep 3; apunta "cámara: $(modo_camara)"; apunta "$(foto ${PRE:-v}_inspeccion 300)"
  apunta "$(ev 'UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>().CloseInspection(); return "cerrada";' 30)"; sleep 2; apunta "cámara: $(modo_camara)"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
material)
  # El sombreador del gato a tamaño de juego con distintos topes de mip, sesgos y tonos de sombra (fotos *_mat_*). Al
  # acabar, el material queda como estaba (material_vuelve).
  prueba_play_inicio
  apunta "gato: $(estado_gato)"
  apunta "$(material_guarda)"
  ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); return "";' 30 >/dev/null
  lleva -2 -15 8; sleep 3; apunta "$(junto_a Pip 0.85)"; sleep 1.5
  for v in "8 0" "3 0" "2 0" "2 -0.5" "1 0" "1 -1"; do set -- $v
    apunta "$(material _MaxMip "${1}f") $(material _MipBias "${2}f")"; sleep 0.6; apunta "$(foto "${PRE:-m}_mat_mip${1}_bias${2}" 160)"; done
  apunta "$(material _MaxMip 2f) $(material _MipBias -0.5f)"
  for v in "dibujo 0.55f,0.5f,0.68f" "media 0.72f,0.68f,0.8f" "clara 0.85f,0.82f,0.9f"; do set -- $v
    apunta "$(material _ShadeColor "new UnityEngine.Color($2,1f)" Color)"; sleep 0.6; apunta "$(foto "${PRE:-m}_mat_sombra_$1" 260)"; done
  apunta "$(material_vuelve)"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
corazon)
  partidas_copia || falla "partidas"
  a_escena CorazonBlanco.unity || falla "CorazonBlanco"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"; apunta "mando: $(pad_crea)"
  sleep 3; apunta "gato: $(estado_gato)"; apunta "cámara: $(modo_camara)"
  apunta "$(foto ${PRE:-v}_corazon 260)"
  for m in "frente 180" "espalda 0" "lado 90"; do set -- $m; apunta "$(orienta "$2")"; sleep 1.5; apunta "$(foto "${PRE:-v}_corazon_$1" 200)"; done
  ev "$(sed -e 's/__N__/300/' "$AQUI/fps.cs")" 30 >/dev/null
  apunta "fps en el Corazón Blanco: $(espera_fps)"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
raiz_escena)
  # Arreglo 1 en la escena guardada: raíz de práctica y hueco isométrico del claro (SandboxBuilder.ApplySenderoPracticeRoot),
  # con copia previa de Valdara.unity en tools/pendiente/gato/respaldo/. Sin Play.
  E=$A/Scenes/Valdara.unity; R=$RAIZJ/tools/pendiente/gato/respaldo/Scenes
  mkdir -p "$R"; [ -f "$R/Valdara.unity" ] || cp -p "$E" "$E.meta" "$R/"
  apunta "copia: $(md5sum < "$R/Valdara.unity" | cut -c1-8)… (escena ahora $(md5sum < "$E" | cut -c1-8)…)"
  a_escena Valdara.unity || falla "Valdara"
  sucia=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().isDirty.ToString();' 30)
  [ "$sucia" = "False" ] || falla "Valdara tenía cambios sin guardar: no la toco"
  apunta "$(ev 'return ElBosque.EditorTools.SandboxBuilder.ApplySenderoPracticeRoot();' 60)"
  apunta "guarda: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return UnityEditor.SceneManagement.EditorSceneManager.SaveScene(s).ToString() + " " + s.path;' 120)"
  apunta "escena guardada: $(md5sum < "$E" | cut -c1-8)…; líneas cambiadas: $(diff "$R/Valdara.unity" "$E" | grep -c '^[<>]')"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
controlador)
  g2=$(grep -m1 '^guid:' "$A/Art/Animations/Gato.controller.meta")
  apunta "controlador: $(ev "ElBosque.EditorTools.CharacterImport.BuildCatController(); System.IO.File.WriteAllText(\"$AQUI/controlador.txt\", ElBosque.EditorTools.CharacterImport.LastSummary); return \"rehecho\";" 200)"
  apunta "$(tr '\n' ' ' < "$AQUI/controlador.txt")"
  [ "$g2" = "$(grep -m1 '^guid:' "$A/Art/Animations/Gato.controller.meta")" ] && apunta "Gato.controller conserva su GUID" || falla "Gato.controller cambió de GUID"
  apunta "estados: $(ev 'var c = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>("Assets/_Project/Art/Animations/Gato.controller"); var sb = new System.Text.StringBuilder(c.name + ": "); foreach (var s in c.layers[0].stateMachine.states) sb.Append(s.state.name + (s.state.motion != null ? " " + s.state.motion.name : " -") + " x" + s.state.speed.ToString("0.00") + (s.state.mirror ? " espejo" : "") + "; "); return sb.ToString();' 60)"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
raiz) prueba_play raiz 150 ;;
corteza) prueba_play corteza 170 ;;
giros) prueba_play giros 90 ;;
andar) prueba_play andar 90 ;;
barrido) prueba_play barrido 150 ;;
p04) autoprueba P04 Sandbox.unity 170 ;;
p06) autoprueba P06 Sandbox.unity 170 ;;
p07) autoprueba P07 Valdara.unity 200 '"atajo"' ;;
*) falla "tanda desconocida" ;;
esac
