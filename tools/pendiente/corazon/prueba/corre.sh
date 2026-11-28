#!/usr/bin/env bash
# Una tanda de la prueba en Play del Corazón Blanco en el Editor compartido, que se cierra sola aunque corten al agente.
#   setsid bash corre.sh <tanda> &      tandas en pasos.sh: vistas, recorrido1, recorrido2.
# Espera el cerrojo de tools/region/comun.sh (hasta 20 min) y lo toma en un descriptor de este proceso que nada más hereda:
# se suelta solo si el proceso muere. Lo tiene como mucho 5 min: los pasos corren aparte con «timeout» (TOPE − 80 s) y el cierre
# siempre se hace (salir de Play, quitar el mando y el gancho, restaurar las partidas, borrar desde el Editor las claves de
# PlayerPrefs que haya creado la prueba, reabrir la escena que había). Un vigilante, a los 290 s, hace el cierre de urgencia
# (salir de Play y quitar el mando) y mata la tanda.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/corazon/prueba
TANDA=${1:?vistas, recorrido1 o recorrido2}
export TANDA
TOPE=280
ESPERA=1200
LOCKF=/home/usuario/Projects/Game/ElBosque/Library/region-unity.lock
source "$AQUI/corazon.sh" 9>&- >/dev/null 2>&1

exec 9>"$LOCKF"
nota "espero el cerrojo"
flock -w "$ESPERA" 9 || { nota "el cerrojo siguió ocupado $ESPERA s: no hago nada"; exit 1; }
INICIO=$(date +%s)
nota "cerrojo tomado; tope $TOPE s"
PADRE=$$
(
  sleep $((TOPE + 10))
  echo "$(date +%H:%M:%S) [$TANDA] VIGILANTE: cierre de urgencia y fin de la tanda" >> "$REG"
  ( cd /home/usuario/Projects/Game/ElBosque && timeout 40 unity command editor.playmode stop >/dev/null 2>&1 )
  sleep 3
  source "$AQUI/corazon.sh" >/dev/null 2>&1; pad_quita >/dev/null 2>&1
  kill -9 "$PADRE"
) 9>&- &
VIGILANTE=$!

ESCENA=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30 9>&-)
JUGANDO=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 9>&-)
nota "escena al empezar: $ESCENA · en Play: $JUGANDO"
if [ "$JUGANDO" != "False" ] || [[ "$ESCENA" != Assets/* ]]; then
  nota "Unity en Play o sin responder: no es mío, no toco nada"; kill "$VIGILANTE" 2>/dev/null; exit 1
fi
SUCIA=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().isDirty.ToString();' 30 9>&-)
[ "$SUCIA" = "True" ] && { nota "la escena abierta tiene cambios sin guardar: no toco nada"; kill "$VIGILANTE" 2>/dev/null; exit 1; }

# Copia de las partidas y de las claves de antes.
mkdir -p "$COPIA"; rm -f "$COPIA"/*.json "$COPIA"/prefs; cp -p "$PARTIDAS"/*.json "$PARTIDAS"/prefs "$COPIA"/
claves > "$COPIA/claves_antes.txt"
nota "partidas copiadas: valdara $(md5sum "$COPIA/valdara_guardado.json" | cut -c1-8)…, $(wc -l < "$COPIA/claves_antes.txt") claves"

cierre(){
  trap - TERM INT HUP
  nota "cierre"
  (
    if [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)" = "True" ]; then
      ev 'var cb = System.AppDomain.CurrentDomain.GetData("corazonCb") as System.Action; if (cb != null) UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= cb; return "";' 20 >/dev/null
      sal_play; for i in 1 2 3 4 5 6; do [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)" = "False" ] && break; sleep 2; done
    fi
    nota "  Play: $(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)"
    nota "  $(pad_quita)"
    mkdir -p "$COPIA/nuevas"
    for f in "$PARTIDAS"/*.json; do [ -f "$COPIA/$(basename "$f")" ] || mv "$f" "$COPIA/nuevas/"; done
    cp -p "$COPIA"/*.json "$PARTIDAS"/
    nota "  partidas: valdara $(md5sum "$PARTIDAS/valdara_guardado.json" | cut -c1-8)…; nuevas apartadas: $(ls "$COPIA/nuevas" 2>/dev/null | tr '\n' ' ')"
    nota "  claves: $(claves_borra | tr '\n' ' ')"
    nota "  claves de volumen en prefs: $(grep -ci volum "$PARTIDAS/prefs" || true); claves de juego nuevas: $(comm -13 "$COPIA/claves_antes.txt" <(claves) | grep -v '^unity' | tr '\n' ' ')"
    actual=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)
    if [ -n "$ESCENA" ] && [ "$actual" != "$ESCENA" ]; then
      ev "UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"$ESCENA\"); return \"abierta\";" 60 >/dev/null
    fi
    nota "  escena: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " SIN GUARDAR" : " sin cambios");' 30)"
  ) 9>&-
  kill "$VIGILANTE" 2>/dev/null
  nota "cerrojo soltado ($(( $(date +%s) - INICIO )) s)"
  exit 0
}
trap cierre TERM INT HUP

timeout -k 5 $((TOPE - 80)) bash "$AQUI/pasos.sh" "$TANDA" 9>&-
nota "pasos acabados (salida $?)"
cierre
