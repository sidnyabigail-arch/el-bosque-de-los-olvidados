#!/usr/bin/env bash
# Biblioteca de efectos de partículas (Scripts/Vfx, Shaders/VfxDibujo.shader). Todos los archivos de nuevos/ son de esta tarea:
# instalar copia encima de los instalados (sirve igual para la primera vez y para las rondas siguientes). No abre ni cierra Unity.
#   instalar.sh comprobar   compila Runtime y Editor fuera de Unity con los .cs de nuevos/ en lugar de los instalados, más
#                           prueba/llamada.cs (el API llamado desde un namespace ElBosque.*, como lo hará el juego). No escribe en
#                           ElBosque/. Sale con error si no compila o si hay avisos en los archivos de esta tarea.
#   instalar.sh instalar    «comprobar» y, si pasa y Unity no está en Play: copia nuevos/ en Assets/_Project y lo comprueba con
#                           tools/region/compila.sh (4 = todo compila). Dice qué archivos cambiaron.
#   instalar.sh refresca    con el turno de Unity (cerrojo de tools/region/comun.sh, tope de 4 min): fuera de Play,
#                           AssetDatabase.Refresh, espera a que compile y dice los errores de consola. No cambia de escena.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
export ELBOSQUE_TMP=${ELBOSQUE_TMP:-/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/vfx/tmp}
mkdir -p "$ELBOSQUE_TMP"
TMP=$ELBOSQUE_TMP/vfx_$(date +%s)_$$
MODO=${1:-comprobar}
NUEVOS=$AQUI/nuevos/Assets/_Project
case "$MODO" in comprobar|instalar|refresca) ;; *) echo "Uso: $0 comprobar|instalar|refresca"; exit 2 ;; esac

refresca(){
  source "$RAIZ/tools/region/comun.sh"
  exec 9>"$PROYECTO/Library/region-unity.lock"
  flock -w 600 9 || { echo "El cerrojo de Unity sigue ocupado: no refresco"; exit 1; }
  local jugando
  jugando=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)
  [ "$jugando" = "False" ] || { echo "Unity está en Play o no responde ($jugando): no refresco"; exit 1; }
  ev 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 120 >/dev/null || true
  local r=""
  for i in $(seq 1 80); do
    sleep 2
    r=$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo " + (System.Type.GetType("ElBosque.Vfx.Vfx, ElBosque.Runtime") != null) + " · sombreador " + (UnityEngine.Shader.Find("ElBosque/Vfx/Dibujo") != null);' 60)
    case "$r" in listo*) break;; esac
  done
  echo "Unity: $r"
  ( cd "$PROYECTO" && timeout 60 unity command console get --tail 40 --level error 2>&1 | grep -v claude-code-hint | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,200}' | sort | uniq -c | head -8 ) || true
}
if [ "$MODO" = refresca ]; then timeout -k 5 240 bash -c "$(declare -f refresca); RAIZ='$RAIZ' PROYECTO='$PROYECTO' refresca"; exit $?; fi

mapfile -t CS < <(cd "$NUEVOS" && find Scripts -name '*.cs' | sort)
cd "$PROYECTO"
V=$(awk '/m_EditorVersion:/{print $2}' ProjectSettings/ProjectVersion.txt)
U=${UNITY_DATA:-$HOME/Unity/Hub/Editor/$V/Editor/Data}
CSC=$(find "$U/DotNetSdk" -name csc.dll 2>/dev/null | head -1)
D=$(ls -d Library/Bee/artifacts/*.dag 2>/dev/null | head -1)
[ -n "$CSC" ] && [ -n "$D" ] || { echo "Falta el compilador de Unity $V o Library/Bee"; exit 2; }
C=$TMP/dll; mkdir -p "$C"
prune(){ local t; t=$(mktemp); while IFS= read -r l; do if [[ "$l" =~ ^\"(Assets/.*\.cs)\"$ ]] && [ ! -f "${BASH_REMATCH[1]}" ]; then continue; fi; printf "%s\n" "$l"; done < "$1" > "$t"; mv "$t" "$1"; }
sustituye(){ grep -vF "/$(basename "$2")\"" "$1" > "$1.tmp"; mv "$1.tmp" "$1"; printf '\n"%s"\n' "$2" >> "$1"; }
sed -e "s#-out:\"$D/ElBosque.Runtime.dll\"#-out:\"$C/ElBosque.Runtime.dll\"#" -e "s#-refout:\"$D/ElBosque.Runtime.ref.dll\"#-refout:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Runtime.rsp" > "$C/runtime.rsp"
prune "$C/runtime.rsp"
find Assets/_Project/Scripts -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/runtime.rsp" || printf '\n"%s"\n' "$f" >> "$C/runtime.rsp"; done
sed -e "s#-out:\"$D/ElBosque.Editor.dll\"#-out:\"$C/ElBosque.Editor.dll\"#" -e "s#-refout:\"$D/ElBosque.Editor.ref.dll\"#-refout:\"$C/ElBosque.Editor.ref.dll\"#" \
    -e "s#-r:\"$D/ElBosque.Runtime.ref.dll\"#-r:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Editor.rsp" > "$C/editor.rsp"
prune "$C/editor.rsp"
find Assets/_Project/Editor -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/editor.rsp" || printf '\n"%s"\n' "$f" >> "$C/editor.rsp"; done
for f in "${CS[@]}"; do sustituye "$C/runtime.rsp" "$NUEVOS/$f"; done
sustituye "$C/runtime.rsp" "$AQUI/prueba/llamada.cs"
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u > "$C/salida.txt" || true
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u >> "$C/salida.txt" || true
grep -E "/Vfx/|llamada\.cs|error CS" "$C/salida.txt" || true
n=$(ls "$C"/*.dll 2>/dev/null | wc -l)
echo "$n"
[ "$n" -eq 4 ] || { echo "No compila: no instalo nada"; exit 1; }
if grep -E "/Vfx/|llamada\.cs" "$C/salida.txt" | grep -q "warning CS"; then echo "Hay avisos en los archivos de esta tarea: no instalo nada"; exit 1; fi
echo "Comprobado: todo compila con la biblioteca de efectos de nuevos/."
[ "$MODO" = comprobar ] && exit 0

source "$RAIZ/tools/region/comun.sh"
if pgrep -f "Editor/Unity -projectpath $PROYECTO" >/dev/null 2>&1; then
  jugando=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)
  [ "$jugando" = "False" ] || { echo "Unity está en Play o no responde ($jugando): no instalo nada"; exit 1; }
fi
cambiados=0
while IFS= read -r f; do
  if ! cmp -s "$NUEVOS/$f" "$A/$f"; then mkdir -p "$(dirname "$A/$f")"; cp "$NUEVOS/$f" "$A/$f"; echo "  copiado $f"; cambiados=$((cambiados + 1)); fi
done < <(cd "$NUEVOS" && find . -type f | sed 's#^\./##' | sort)
echo "Instalado ($cambiados archivos cambiados). Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" vfx | tail -3
