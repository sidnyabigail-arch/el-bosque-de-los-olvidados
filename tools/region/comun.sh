#!/usr/bin/env bash
# Parte común de los guiones de región: raíz del repositorio, carpeta temporal, configuración de la región y
# llamadas al Editor de Unity. No se ejecuta sola: los demás guiones la cargan con `source`.
RAIZ=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
PROYECTO="$RAIZ/ElBosque"
# Carpeta de trabajo para capturas y compilaciones de prueba (fuera del repositorio).
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}
mkdir -p "$TMP"

# Ejecuta C# en el Editor abierto y devuelve la última línea de la respuesta. Uso: ev 'código' [segundos]
ev(){ ( cd "$PROYECTO" && timeout "${2:-120}" unity command script eval --code "$1" 2>&1 | grep -v "claude-code-hint" | grep -vE "^\s+at " | tail -1 ); }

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
