#!/usr/bin/env bash
# rafaga.sh [escena.unity]: mide la biblioteca de efectos en Play (rafaga.cs) en un turno del Editor compartido que se cierra
# solo. Toma el cerrojo de tools/region/comun.sh (espera a quien lo tenga), tope de 5 min con vigilante. Antes de Play copia las
# partidas y prefs (~/.config/unity3d/DefaultCompany/ElBosque) y la lista de claves de PlayerPrefs; al acabar sale de Play, deja
# las partidas como estaban, borra desde el Editor las claves nuevas, reabre la escena que había y suelta el cerrojo.
# Escena por defecto: CorazonBlanco.unity (tiene gato y no empieza con una cinemática). Resultado: prueba/rafaga.txt.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/vfx/prueba
RAIZ=/home/usuario/Projects/Game
ESC=${1:-CorazonBlanco.unity}
TOPE=300
export ELBOSQUE_TMP=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/vfx/tmp
PARTIDAS=$HOME/.config/unity3d/DefaultCompany/ElBosque
COPIA=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/vfx/partidas
REG=$AQUI/registro.txt
OUT=$AQUI/rafaga.txt
mkdir -p "$ELBOSQUE_TMP" "$COPIA"
log(){ echo "$(date +%H:%M:%S) [ráfaga] $*" | tee -a "$REG"; }
claves(){ grep -o 'pref name="[^"]*"' "$PARTIDAS/prefs" 2>/dev/null | sed 's/pref name="//;s/"$//' | sort; }

exec 9>"$RAIZ/ElBosque/Library/region-unity.lock"
log "espero el cerrojo"
flock -w 1800 9 || { log "cerrojo ocupado 30 min: no hago nada"; exit 1; }
INICIO=$(date +%s)
PADRE=$$
( sleep $((TOPE + 30)); echo "$(date +%H:%M:%S) [ráfaga] vigilante: mato el turno" >> "$REG"; kill -9 "$PADRE" ) 9>&- >/dev/null 2>&1 &
VIG=$!
source "$RAIZ/tools/region/comun.sh" 9>&-
ANTES=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30 9>&-)
JUGANDO=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 9>&-)
log "escena al empezar: $ANTES · Play: $JUGANDO"
if [ "$JUGANDO" != False ] || [[ "$ANTES" != Assets/* ]]; then log "Unity en Play o sin responder: no toco nada"; kill "$VIG"; exit 1; fi

cierre(){
  trap - TERM INT HUP
  log "cierre"
  ev 'var cb = System.AppDomain.CurrentDomain.GetData("vfxRafagaCb") as UnityEngine.Events.UnityAction; if (cb != null) UnityEngine.Application.onBeforeRender -= cb; System.AppDomain.CurrentDomain.SetData("vfxRafagaCb", null); return "gancho quitado";' 30 9>&- >/dev/null
  if [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 9>&-)" = True ]; then
    ( cd "$RAIZ/ElBosque" && timeout 120 unity command editor.playmode stop >/dev/null 2>&1 ) 9>&-
    for i in 1 2 3 4 5 6 7 8; do sleep 2; [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 9>&-)" = False ] && break; done
  fi
  log "  Play: $(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 9>&-)"
  if [ -f "$COPIA/.copiadas" ]; then
    mkdir -p "$COPIA/nuevas"
    for f in "$PARTIDAS"/*.json; do [ -f "$f" ] || continue; [ -f "$COPIA/$(basename "$f")" ] || mv "$f" "$COPIA/nuevas/"; done
    cp -p "$COPIA"/*.json "$PARTIDAS"/ 2>/dev/null || true
    nuevas=$(comm -13 "$COPIA/claves_antes.txt" <(claves) | tr '\n' ' ')
    code=""; for k in $nuevas; do code="$code UnityEngine.PlayerPrefs.DeleteKey(\"$k\");"; done
    [ -n "$code" ] && ev "$code UnityEngine.PlayerPrefs.Save(); return \"borradas\";" 60 9>&- >/dev/null
    log "  partidas restauradas ($(ls "$COPIA"/*.json 2>/dev/null | wc -l) json); claves nuevas borradas: ${nuevas:-ninguna}"
    rm -f "$COPIA/.copiadas"
  fi
  actual=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30 9>&-)
  if [ "$actual" != "$ANTES" ]; then ev "UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"$ANTES\"); return \"reabierta\";" 120 9>&- >/dev/null; fi
  log "  al soltar: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " SIN GUARDAR" : "") + " · Play " + UnityEditor.EditorApplication.isPlaying;' 30 9>&-) ($(( $(date +%s) - INICIO )) s)"
  kill "$VIG" 2>/dev/null
  exit 0
}
trap cierre TERM INT HUP

(
  set -u
  # Partidas y claves antes de Play.
  rm -f "$COPIA"/*.json; cp -p "$PARTIDAS"/*.json "$COPIA"/ 2>/dev/null || true; claves > "$COPIA/claves_antes.txt"; touch "$COPIA/.copiadas"
  log "partidas copiadas: $(ls "$COPIA"/*.json 2>/dev/null | wc -l) json, $(wc -l < "$COPIA/claves_antes.txt") claves"
  REGION_ESCENA=$ESC abre_escena > "$ELBOSQUE_TMP/abre.txt" 2>&1 || { log "no abre $ESC: $(cat "$ELBOSQUE_TMP/abre.txt")"; exit 1; }
  ( cd "$RAIZ/ElBosque" && timeout 60 unity command editor set_auto_tick --enabled true >/dev/null 2>&1; timeout 120 unity command editor.playmode start >/dev/null 2>&1 )
  for i in $(seq 1 60); do sleep 1; ev 'return UnityEditor.EditorApplication.isPlaying && UnityEngine.Time.frameCount > 60 ? "ready" : "wait";' 30 | grep -q ready && break; done
  log "en Play: $(ev 'return UnityEditor.EditorApplication.isPlaying + " · " + UnityEngine.SceneManagement.SceneManager.GetActiveScene().name + " · efectos en reservas " + ElBosque.Vfx.VfxDebug.PooledEffects;' 30)"
  rm -f "$OUT"
  log "$(ev "$(sed -e "s#__OUT__#$OUT#" "$AQUI/rafaga.cs")" 60)"
  for i in $(seq 1 75); do sleep 2; e=$(ev 'return (string)System.AppDomain.CurrentDomain.GetData("vfxRafaga") ?? "-";' 30); case "$e" in fin*) break;; esac; done
  log "estado: $e"
  log "consola: $(cd "$RAIZ/ElBosque" && timeout 60 unity command console get --tail 30 --level error 2>&1 | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,160}' | sort | uniq -c | head -5 | tr '\n' ' ')"
) 9>&- &
PASOS=$!
( sleep $((TOPE - 70)); kill "$PASOS" 2>/dev/null ) 9>&- >/dev/null 2>&1 &
wait "$PASOS"
cierre
