#!/usr/bin/env bash
# Pasos de una tanda de la prueba del combate (los lanza corre.sh con su tope; el cierre no es cosa de este guion). Cada paso
# deja su resultado en registro.txt; al primero que falla, para. El gato solo se lleva por código al punto de control del
# claro (fuera del encuentro); lo demás va con el mando virtual. Cada partida guarda sus ráfagas en una carpeta nueva
# (<modo>-<hora>, en la carpeta de ráfagas de combate.sh); no se borra nada.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/combate/prueba
source "$AQUI/combate.sh" >/dev/null 2>&1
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
# espera_jugador <segundos>: hasta que el jugador diga «acabado».
espera_jugador(){ local r; for i in $(seq 1 $(( $1 / 3 ))); do sleep 3; r=$(jugador); case "$r" in *acabado*) echo "$r"; return 0;; esac; done; echo "SIN ACABAR: $r"; return 1; }

prueba_play(){ # prueba_play <modo> <segundos>
  local modo=$1 run
  run=$modo-$(date +%H%M%S)
  partidas_copia || falla "partidas"
  a_escena Valdara.unity || falla "Valdara"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  if [ "$modo" = corteza ]; then al_sendero corteza; else al_sendero; fi
  sleep 1.5
  apunta "cámara en el punto de control: $(modo_camara)"
  if [ "$modo" = raiz ]; then apunta "$(sin_zonas_ter)"; sleep 1.5; apunta "cámara: $(modo_camara)"; fi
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

autoprueba(){ # autoprueba <P04|P06|P07> <escena> <segundos>
  partidas_copia || falla "partidas"
  a_escena "$2" || falla "$2"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  sleep 2
  apunta "lanza: $(ev "ElBosque.DevTools.$1SelfTest.Run(${4:-}); return \"lanzada\";" 30)"
  local r
  for i in $(seq 1 $(( $3 / 4 ))); do sleep 4; r=$(ev 'return ElBosque.DevTools.SandboxSelfTest.Finished.ToString();' 20); [ "$r" = "True" ] && break; done
  ev "System.IO.File.WriteAllText(\"$AQUI/$1_informe.txt\", ElBosque.DevTools.SandboxSelfTest.Report); return \"ok\";" 30 >/dev/null
  apunta "$1 terminada: $r · $(head -c 300 "$AQUI/$1_informe.txt" | tr '\n' ' ')"
  ev "System.IO.File.WriteAllText(\"$AQUI/$1_combate.txt\", ElBosque.Combat.CombatLog.Dump(false)); return \"ok\";" 30 >/dev/null
  apunta "consola: $(errores | tr '\n' ' ')"
}

case "$TANDA" in
prepara)
  apunta "consola al empezar: $(errores | tr '\n' ' ')"
  guid_antes=$(grep guid "$A/Art/Animations/Gato.controller.meta")
  if [ ! -f "$A/Scripts/Combat/CatMoves.cs" ]; then
    out=$(ELBOSQUE_TMP="$ELBOSQUE_TMP" "$RAIZJ/tools/pendiente/combate/instalar.sh" instalar 2>&1 | grep -v "Sendero.cs" | tail -6 | tr '\n' ' ')
    apunta "instalar: $out"
    [ -f "$A/Scripts/Combat/CatMoves.cs" ] || falla "no se instaló"
  else
    out=$(ELBOSQUE_TMP="$ELBOSQUE_TMP" "$RAIZJ/tools/pendiente/combate/instalar.sh" actualiza 2>&1 | grep -v "Sendero.cs" | tail -12 | tr '\n' ' ')
    apunta "actualiza: $out"
  fi
  apunta "recompila: $(recompila)"
  e=$(errores); apunta "consola: $(echo "$e" | tr '\n' ' ')"; echo "$e" | grep -q '"consoleErrors":0' || falla "errores en la consola"
  apunta "controlador: $(ev "ElBosque.EditorTools.CharacterImport.BuildCatController(); System.IO.File.WriteAllText(\"$AQUI/controlador.txt\", ElBosque.EditorTools.CharacterImport.LastSummary); return \"rehecho\";" 200)"
  apunta "$(tr '\n' ' ' < "$AQUI/controlador.txt")"
  guid_despues=$(grep guid "$A/Art/Animations/Gato.controller.meta")
  if [ "$guid_antes" = "$guid_despues" ]; then apunta "Gato.controller conserva su GUID"; else falla "Gato.controller cambió de GUID ($guid_antes → $guid_despues)"; fi
  apunta "estados: $(ev 'var c = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>("Assets/_Project/Art/Animations/Gato.controller"); var sb = new System.Text.StringBuilder(); foreach (var s in c.layers[0].stateMachine.states) sb.Append(s.state.name + (s.state.motion != null ? " " + s.state.motion.name : " -") + " x" + s.state.speed.ToString("0.00") + (s.state.mirror ? " espejo" : "") + "; "); return sb.ToString();' 60)"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
raiz) prueba_play raiz 150 ;;
corteza) prueba_play corteza 170 ;;
p04) autoprueba P04 Sandbox.unity 170 ;;
p06) autoprueba P06 Sandbox.unity 170 ;;
p07) autoprueba P07 Valdara.unity 200 '"atajo"' ;;
*) falla "tanda desconocida" ;;
esac
