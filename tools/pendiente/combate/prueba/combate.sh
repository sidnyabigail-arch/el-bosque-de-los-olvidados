#!/usr/bin/env bash
# Prueba en Play del combate y del desplazamiento del gato. Se carga con source. Usa sin cambiarlas las ayudas de la prueba de
# personajes (tools/pendiente/personajes/prueba/lib.sh: mando virtual «Pers2Pad», entra_play, sal_play, lleva, errores…) y
# cambia solo adónde van las capturas, el registro y la copia de las partidas. El «jugador» (jugador.cs) y el registrador
# (registrador.cs) son propios: corren dentro de Unity, el jugador en las actualizaciones de entrada del juego y el
# registrador en cada fotograma, con el reloj a pasos fijos de 1/30 s (Time.captureFramerate) mientras dura la prueba.
AQUI_COMBATE=/home/usuario/Projects/Game/tools/pendiente/combate/prueba
source /home/usuario/Projects/Game/tools/pendiente/personajes/prueba/lib.sh
SCRATCH=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad
export ELBOSQUE_TMP=$SCRATCH/combate/tmp
mkdir -p "$ELBOSQUE_TMP"
# Las ráfagas, fuera del repositorio; las tiras (hojas), en capturas/ de esta carpeta.
CAP=$SCRATCH/combate/rafagas
HOJAS=$AQUI_COMBATE/capturas
COPIA=$SCRATCH/combate/partidas
LOG=$AQUI_COMBATE/registro.txt
LOCK=$PROYECTO/Library/region-unity.lock
mkdir -p "$CAP" "$COPIA" "$HOJAS"

libre(){
  flock -n "$LOCK" true && echo "cerrojo libre" || echo "cerrojo OCUPADO"
  ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return "play " + UnityEditor.EditorApplication.isPlaying + " · compila " + UnityEditor.EditorApplication.isCompiling + " · " + s.path + (s.isDirty ? " SIN GUARDAR" : "");' 30
}

# Recompila en Unity lo instalado y espera; dice si existe CatMoves.
recompila(){
  ev 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 120 >/dev/null
  for i in $(seq 1 90); do sleep 2; r=$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo " + (System.Type.GetType("ElBosque.Combat.CatMoves, ElBosque.Runtime") != null);' 60); case "$r" in listo*) echo "$r"; return 0;; esac; done
  echo "sigue compilando: $r"; return 1
}

# registra <carpeta>: pone el registrador; registra_off lo quita.
registra(){ ev "$(sed -e "s#__DIR__#$CAP/$1#" "$AQUI_COMBATE/registrador.cs")" 60; }
registra_off(){ ev 'var cb = System.AppDomain.CurrentDomain.GetData("combateRegCb") as UnityEngine.Events.UnityAction; if (cb != null) UnityEngine.Application.onBeforeRender -= cb; System.AppDomain.CurrentDomain.SetData("combateRegCb", null); System.AppDomain.CurrentDomain.SetData("combateCaptura", null); return "registrador quitado";'; }
# juega <modo>: el jugador propio (raiz | corteza). jugador_off y jugador vienen de lib.sh (mismas claves).
juega(){ ev "$(sed -e "s#__MODO__#$1#" "$AQUI_COMBATE/jugador.cs")" 60; }
# El registro del combate (CombatLog) a un archivo.
vuelca(){ ev "System.IO.File.WriteAllText(\"$CAP/$1/combate.txt\", ElBosque.Combat.CombatLog.Dump(false)); return \"volcado \" + ElBosque.Combat.CombatLog.Count;" 30; }
# Reloj a pasos fijos (1/30 s por fotograma) y cámara de juego algo más cerca, solo en esta partida de prueba.
pasos_fijos(){ ev 'UnityEngine.Time.captureFramerate = 30; return "captureFramerate " + UnityEngine.Time.captureFramerate;' 30; }
reloj_normal(){ ev 'UnityEngine.Time.captureFramerate = 0; if (UnityEngine.Time.timeScale != 0f) UnityEngine.Time.timeScale = 1f; return "reloj normal";' 30; }

claves(){ grep -o 'pref name="[^"]*"' "$PARTIDAS/prefs" | sed 's/pref name="//;s/"$//' | sort; }
claves_antes(){ claves > "$COPIA/claves_antes.txt"; wc -l < "$COPIA/claves_antes.txt"; }
claves_borra(){ local nuevas k
  nuevas=$(comm -13 "$COPIA/claves_antes.txt" <(claves))
  for k in opciones/volumen_general opciones/pantalla_completa opciones/volumen_efectos opciones/volumen_ambiente opciones/sacudida_camara; do
    grep -qxF "$k" "$COPIA/claves_antes.txt" && continue
    [ "$(ev "return UnityEngine.PlayerPrefs.HasKey(\"$k\").ToString();" 30)" = "True" ] && nuevas="$nuevas $k"
  done
  nuevas=$(echo $nuevas | tr ' ' '\n' | sort -u)
  [ -z "$nuevas" ] && { echo "ninguna clave nueva"; return 0; }
  local code=""; for k in $nuevas; do code="$code UnityEngine.PlayerPrefs.DeleteKey(\"$k\");"; done
  ev "$code UnityEngine.PlayerPrefs.Save(); return \"borradas\";" 60; sleep 1; echo "nuevas: $nuevas"; echo "quedan nuevas: $(comm -13 "$COPIA/claves_antes.txt" <(claves) | tr '\n' ' ')"; }

# vista_juego: que haya una ventana Game que se dibuje (sin ella no hay onBeforeRender ni capturas). La de las pruebas se cierra al acabar.
vista_juego(){ ev 'var t = typeof(UnityEditor.EditorWindow).Assembly.GetType("UnityEditor.GameView"); var all = UnityEngine.Resources.FindObjectsOfTypeAll(t);
  UnityEditor.EditorWindow w; string how;
  if (all.Length == 0) { w = (UnityEditor.EditorWindow)UnityEngine.ScriptableObject.CreateInstance(t); w.Show(); how = "abierta ahora"; }
  else { w = (UnityEditor.EditorWindow)all[0]; how = "ya abierta"; }
  if (all.Length == 0 || w.titleContent.text == "Game (combate)" || (all.Length == 1 && w.position.width < 700f)) { w.titleContent = new UnityEngine.GUIContent("Game (combate)"); w.position = new UnityEngine.Rect(60f, 60f, 1600f, 940f); how += ", de las pruebas"; }
  w.Repaint();
  return how + " · " + w.position.width.ToString("0") + "×" + w.position.height.ToString("0");' 30; }

# Al sendero, sin el vuelo de bienvenida. Con «corteza», además la marca de Mora (arma el encuentro del claro).
al_sendero(){
  if [ "${1:-}" = corteza ]; then
    ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); ElBosque.Core.GameState.SetFlag("mora_entrada"); return "marcas puestas";' 30 >/dev/null
  else
    ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); return "marca puesta";' 30 >/dev/null
  fi
  lleva 3.6 -46.6 125
}
# Sin zonas TER en esta partida de prueba (no se guarda): el combate solo existe en ISO y la raíz de práctica está dentro de
# una zona TER del sendero.
sin_zonas_ter(){ ev 'int n = 0; foreach (var z in UnityEngine.Object.FindObjectsByType<ElBosque.Cameras.CameraZone>(UnityEngine.FindObjectsInactive.Exclude)) { z.enabled = false; n++; } return n + " zonas TER apagadas";' 30; }
modo_camara(){ ev 'var d = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>(); var z = d.Zone; return d.Target + (d.IsTransitioning ? " en transición" : "") + (z != null ? " zona " + z.name : "");' 30; }
