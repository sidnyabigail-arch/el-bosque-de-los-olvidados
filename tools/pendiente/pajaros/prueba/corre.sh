#!/usr/bin/env bash
# Una tanda de la prueba de los pájaros en el Editor compartido, que se cierra sola aunque se corte al agente (copia de
# tools/pendiente/gato/prueba/corre.sh; además quita el paseante y el oído de esta carpeta).
#   lanza.sh <tanda> [espera]   la arranca desacoplada (setsid) y vuelve enseguida; el registro va a registro.txt.
#   Tandas: las de pasos.sh. TOPE (270 s por defecto) deja el cerrojo por debajo de 5 minutos con el cierre.
# Reglas del Editor compartido (como tools/pendiente/corteza/prueba/corre.sh): espera a que el cerrojo de tools/region/comun.sh
# esté libre y lo toma en un descriptor de este proceso, que nada más hereda, así que se suelta solo si el proceso muere. Lo
# tiene como mucho TOPE segundos: los pasos corren aparte con «timeout» y el cierre siempre se hace (salir de Play, reloj
# normal, quitar el mando, el jugador y el registrador, cerrar la ventana Game de las pruebas, restaurar las partidas, borrar
# desde el Editor las claves de PlayerPrefs nuevas, reabrir la escena que había); un vigilante lo mata a los TOPE+30 s.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/pajaros/prueba
TANDA=${1:?tanda (ver pasos.sh)}
TOPE=${TOPE:-270}
ESPERA=${ESPERA:-3600}
LOCKF=/home/usuario/Projects/Game/ElBosque/Library/region-unity.lock
REG=$AQUI/registro.txt
log(){ echo "$(date +%H:%M:%S) [$TANDA] $*" >> "$REG"; }

exec 9>"$LOCKF"
log "espero el cerrojo"
flock -w "$ESPERA" 9 || { log "el cerrojo siguió ocupado $ESPERA s: no hago nada"; exit 1; }
INICIO=$(date +%s)
log "cerrojo tomado; tope $TOPE s"
PADRE=$$
( sleep $((TOPE + 30)); echo "$(date +%H:%M:%S) [$TANDA] vigilante: mato la tanda" >> "$REG"; kill -9 "$PADRE" ) 9>&- &
VIGILANTE=$!

source "$AQUI/pajaros.sh" 9>&- >/dev/null 2>&1
ESCENA=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30 9>&-)
JUGANDO=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 9>&-)
log "escena al empezar: $ESCENA · en Play: $JUGANDO"
if [ "$JUGANDO" != "False" ] || [[ "$ESCENA" != Assets/* ]]; then
  log "Unity en Play o sin responder: no es mío, no toco nada"; kill "$VIGILANTE" 2>/dev/null; exit 1
fi
echo "$ESCENA" > "$AQUI/.escena_$TANDA"

cierre(){
  trap - TERM INT HUP
  log "cierre"
  (
    source "$AQUI/pajaros.sh" >/dev/null 2>&1
    if [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)" = "True" ]; then
      ev 'UnityEngine.Time.captureFramerate = 0; return "reloj";' 30 >/dev/null
      sal_play; for i in 1 2 3 4 5; do [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)" = "False" ] && break; sleep 2; done
    fi
    log "  Play: $(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30) · $(ev 'UnityEngine.Time.captureFramerate = 0; UnityEngine.Time.timeScale = 1f; return "captureFramerate " + UnityEngine.Time.captureFramerate + ", timeScale " + UnityEngine.Time.timeScale;' 30)"
    log "  ganchos y mando: $(ev 'var rc = System.AppDomain.CurrentDomain.GetData("combateRegCb") as UnityEngine.Events.UnityAction; if (rc != null) UnityEngine.Application.onBeforeRender -= rc; System.AppDomain.CurrentDomain.SetData("combateRegCb", null); System.AppDomain.CurrentDomain.SetData("combateCaptura", null); System.AppDomain.CurrentDomain.SetData("combatePaso", null);
      var jc = System.AppDomain.CurrentDomain.GetData("jugadorCb") as System.Action; if (jc != null) UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= jc; System.AppDomain.CurrentDomain.SetData("jugadorCb", null);
      var pc = System.AppDomain.CurrentDomain.GetData("pajarosPaseoCb") as System.Action; if (pc != null) UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= pc; System.AppDomain.CurrentDomain.SetData("pajarosPaseoCb", null);
      var oc = System.AppDomain.CurrentDomain.GetData("pajarosOidoCb") as UnityEngine.Events.UnityAction; if (oc != null) UnityEngine.Application.onBeforeRender -= oc; System.AppDomain.CurrentDomain.SetData("pajarosOidoCb", null);
      int n = 0; foreach (var d in System.Linq.Enumerable.ToArray(UnityEngine.InputSystem.InputSystem.devices)) if (d.name == "Pers2Pad") { UnityEngine.InputSystem.InputSystem.RemoveDevice(d); n++; }
      return "quitados (mandos " + n + ")";' 30)"
    log "  ventana Game de las pruebas: $(ev 'var t = typeof(UnityEditor.EditorWindow).Assembly.GetType("UnityEditor.GameView"); int n = 0; foreach (UnityEditor.EditorWindow w in UnityEngine.Resources.FindObjectsOfTypeAll(t)) if (w.titleContent.text == "Game (combate)") { w.Close(); n++; } return n > 0 ? "cerrada" : "no había";' 30)"
    if [ -f "$COPIA/valdara_guardado.json" ] && [ -f "$COPIA/.tanda_$TANDA" ]; then
      mkdir -p "$COPIA/nuevas"
      for f in "$PARTIDAS"/*.json; do [ -f "$COPIA/$(basename "$f")" ] || mv "$f" "$COPIA/nuevas/"; done
      cp -p "$COPIA"/*.json "$PARTIDAS"/
      rm -f "$COPIA/.tanda_$TANDA"
      log "  partidas: $(md5sum "$PARTIDAS/valdara_guardado.json" | cut -c1-8)… sandbox $(md5sum "$PARTIDAS/sandbox_guardado.json" | cut -c1-8)…"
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

# Los pasos, aparte y con su tope: deja 70 s para el cierre.
timeout -k 5 $((TOPE - 70)) bash "$AQUI/pasos.sh" "$TANDA" 9>&-
log "pasos acabados (salida $?)"
cierre
