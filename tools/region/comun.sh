#!/usr/bin/env bash
# Parte común de los guiones de región: raíz del repositorio, carpeta temporal, configuración de la región y
# llamadas al Editor de Unity. No se ejecuta sola: los demás guiones la cargan con `source`.
RAIZ=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
PROYECTO="$RAIZ/ElBosque"
# Carpeta de trabajo para capturas y compilaciones de prueba (fuera del repositorio).
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}
mkdir -p "$TMP"

# Ejecuta C# en el Editor abierto y devuelve la última línea de la respuesta. Uso: ev 'código' [segundos]
ev(){ ( cd "$PROYECTO" && timeout "$(( ${2:-120} + 5 ))" unity command script eval --timeout "${2:-120}" --code "$1" 2>&1 | grep -v "claude-code-hint" | grep -vE "^\s+at " | tail -1 ); }

# «False» si el Editor está abierto y fuera de Play. Cualquier otra cosa significa que no se debe tocar:
# si está en Play y no lo arrancó este guion, es el usuario probando el juego.
unity_libre(){ [ "$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();')" = "False" ]; }

# Carga tools/region/regiones/<región>.env (ver jardin.env).
carga_region(){
  local f="$RAIZ/tools/region/regiones/$1.env"
  [ -f "$f" ] || { echo "No existe $f. Regiones: $(cd "$RAIZ/tools/region/regiones" && ls *.env 2>/dev/null | sed 's/\.env$//' | tr '\n' ' ')"; exit 2; }
  # shellcheck disable=SC1090
  source "$f"
}

# --- Un solo Editor para varios agentes ---
# Dos agentes pueden estar trabajando a la vez en regiones distintas con el mismo Editor de Unity. Cada guion
# que toca el Editor llama a `turno_unity` al empezar: espera a que termine el guion del otro (hasta 30 min) y
# se queda el turno hasta salir. El cerrojo está en Library/, que no va a git.
turno_unity(){
  exec 9>"$PROYECTO/Library/region-unity.lock" || return 0
  flock -n 9 && return 0
  echo "Otro guion está usando Unity: espero mi turno..." >&2
  flock -w 1800 9 || { echo "Sigue ocupado después de 30 min: no hago nada" >&2; exit 1; }
}

# Deja abierta la escena de la región cargada (el otro agente pudo dejar la suya). No cambia de escena si la
# abierta tiene cambios sin guardar. Devuelve 0 si la escena de la región queda abierta.
abre_escena(){
  local r
  r=$(ev "var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); if (s.path.EndsWith(\"/$REGION_ESCENA\")) return \"ok\"; if (s.isDirty) return \"ESCENA SIN GUARDAR: \" + s.path; UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"Assets/_Project/Scenes/$REGION_ESCENA\"); return \"ok\";" 180)
  [ "$r" = "ok" ] || { echo "No puedo abrir $REGION_ESCENA: $r"; return 1; }
}
