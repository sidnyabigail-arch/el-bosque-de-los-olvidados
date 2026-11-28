#!/usr/bin/env bash
# Una tanda de la prueba de los cortos de Pip en el Editor compartido, que se cierra sola aunque se corte al agente.
#   lanza.sh <tanda> [espera]   la arranca desacoplada (setsid) y devuelve enseguida; el registro va a registro.txt. Tandas en
#   pasos.sh: prepara, juega, omite (fase 2), uno (Pip en un solo corto), dos y dos_omite (cabaña), tres y tres_omite (puente),
#   cuatro (conversaciones en modo corto).
#   prepara  recompila lo instalado, abre Valdara, ApplyPipCutscenes() y vuelve a la escena que había. Sin Play.
#   juega    Play: el corto del carrete entero (ráfaga c1b), recoger el carrete, devolverlo con el segundo corto entero
#            (ráfaga c2), hablar con Pip en la plaza.
#   omite    Play: el corto del carrete omitido en el segundo 4 (ráfaga s1) y, si da tiempo, el segundo omitido en el 3 (s2).
# Reglas del Editor compartido: espera a que el cerrojo de tools/region/comun.sh esté libre (Codex va primero) y lo toma en
# un descriptor de este proceso, que nada más hereda, así que se suelta solo si el proceso muere. Lo tiene como mucho
# TOPE segundos: la prueba corre aparte con «timeout» y el cierre siempre se hace (salir de Play, quitar el mando y los
# ganchos, restaurar las partidas, borrar las claves de PlayerPrefs nuevas desde el Editor, reabrir la escena que había);
# un vigilante lo mata a los TOPE+30 s si el cierre se colgara.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/cortos/prueba
TANDA=${1:?prepara, juega u omite}
TOPE=300
ESPERA=1500
LOCKF=/home/usuario/Projects/Game/ElBosque/Library/region-unity.lock
REG=$AQUI/registro.txt
log(){ echo "$(date +%H:%M:%S) [$TANDA] $*" >> "$REG"; }

exec 9>"$LOCKF"
log "espero el cerrojo (Codex primero)"
flock -w "$ESPERA" 9 || { log "el cerrojo siguió ocupado $ESPERA s: no hago nada"; exit 1; }
INICIO=$(date +%s)
log "cerrojo tomado; tope $TOPE s"
PADRE=$$
( sleep $((TOPE + 30)); echo "$(date +%H:%M:%S) [$TANDA] vigilante: mato la tanda" >> "$REG"; kill -9 "$PADRE" ) 9>&- &
VIGILANTE=$!

# Lo que queda en el Editor antes de empezar: escena activa (se reabre al final).
source "$AQUI/corto.sh" 9>&- >/dev/null 2>&1
ESCENA=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30 9>&-)
JUGANDO=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 9>&-)
log "escena al empezar: $ESCENA · en Play: $JUGANDO"
if [ "$JUGANDO" != "False" ] || [[ "$ESCENA" != Assets/* ]]; then
  log "Unity en Play o sin responder: no es mío, no toco nada"; kill "$VIGILANTE" 2>/dev/null; exit 1
fi

cierre(){
  trap - TERM INT HUP
  log "cierre"
  (
    source "$AQUI/corto.sh" >/dev/null 2>&1
    if [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)" = "True" ]; then
      sal_play; for i in 1 2 3 4 5; do [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)" = "False" ] && break; sleep 2; done
    fi
    log "  Play: $(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)"
    log "  ganchos y mando: $(ev 'foreach (var k in new[] { "cortoCb" }) { var cb = System.AppDomain.CurrentDomain.GetData(k) as UnityEngine.Events.UnityAction; if (cb != null) UnityEngine.Application.onBeforeRender -= cb; System.AppDomain.CurrentDomain.SetData(k, null); }
      var om = System.AppDomain.CurrentDomain.GetData("omiteCb") as System.Action; if (om != null) UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= om; System.AppDomain.CurrentDomain.SetData("omiteCb", null);
      int n = 0; foreach (var d in System.Linq.Enumerable.ToArray(UnityEngine.InputSystem.InputSystem.devices)) if (d.name == "Pers2Pad") { UnityEngine.InputSystem.InputSystem.RemoveDevice(d); n++; }
      return "quitados (mandos " + n + ")";' 30)"
    log "  ventana Game de las pruebas: $(ev 'var t = typeof(UnityEditor.EditorWindow).Assembly.GetType("UnityEditor.GameView"); int n = 0; foreach (UnityEditor.EditorWindow w in UnityEngine.Resources.FindObjectsOfTypeAll(t)) if (w.titleContent.text == "Game (cortos)") { w.Close(); n++; } return n > 0 ? "cerrada" : "no había";' 30)"
    if [ -f "$COPIA/valdara_guardado.json" ] && [ "$TANDA" != prepara ]; then
      mkdir -p "$COPIA/nuevas"
      for f in "$PARTIDAS"/*.json; do [ -f "$COPIA/$(basename "$f")" ] || mv "$f" "$COPIA/nuevas/"; done
      cp -p "$COPIA"/*.json "$PARTIDAS"/
      log "  partidas: $(md5sum "$PARTIDAS/valdara_guardado.json" | cut -c1-8)…"
      log "  claves: $(claves_borra | tr '\n' ' ')"
    fi
    actual=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)
    if [ -n "$ESCENA" ] && [ "$actual" != "$ESCENA" ]; then
      ev "UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"$ESCENA\"); return \"abierta\";" 120 >/dev/null
    fi
    log "  escena: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " SIN GUARDAR" : "");' 30)"
  ) 9>&-
  kill "$VIGILANTE" 2>/dev/null
  log "cerrojo soltado ($(( $(date +%s) - INICIO )) s)"
  exit 0
}
trap cierre TERM INT HUP

# La prueba, aparte y con su tope: deja 70 s para el cierre.
timeout -k 5 $((TOPE - 70)) bash "$AQUI/pasos.sh" "$TANDA" 9>&-
log "pasos acabados (salida $?)"
cierre
