#!/usr/bin/env bash
# Uso: compila.sh [nombre]
# Compila los ensamblados Runtime y Editor del juego FUERA de Unity, con las mismas opciones que usa el Editor
# (archivos .rsp de Library/Bee), quitando los .cs que ya no existen y añadiendo los nuevos.
# Imprime los errores y avisos de C# y, al final, cuántas DLL salieron: 4 = todo compila.
# Ejecutarlo después de escribir o editar cualquier .cs y ANTES de dejar que Unity lo vea: un error de
# compilación en disco deja el Editor del usuario en «Safe Mode» si lo abre en ese momento.
source "$(dirname "$0")/comun.sh"
V=$(awk '/m_EditorVersion:/{print $2}' "$PROYECTO/ProjectSettings/ProjectVersion.txt")
U=${UNITY_DATA:-$HOME/Unity/Hub/Editor/$V/Editor/Data}
CSC=$(find "$U/DotNetSdk" -name csc.dll 2>/dev/null | head -1)
[ -n "$CSC" ] || { echo "No encuentro el compilador de Unity $V en $U (define UNITY_DATA)"; exit 2; }
C="$TMP/compila_${1:-main}"; rm -rf "$C"; mkdir -p "$C"
cd "$PROYECTO"
D=$(ls -d Library/Bee/artifacts/*.dag 2>/dev/null | head -1)
[ -n "$D" ] || { echo "Falta Library/Bee: abre el proyecto en Unity una vez para que genere los .rsp"; exit 2; }
prune(){ local t; t=$(mktemp); while IFS= read -r l; do if [[ "$l" =~ ^\"(Assets/.*\.cs)\"$ ]] && [ ! -f "${BASH_REMATCH[1]}" ]; then continue; fi; printf "%s\n" "$l"; done < "$1" > "$t"; mv "$t" "$1"; }
sed -e "s#-out:\"$D/ElBosque.Runtime.dll\"#-out:\"$C/ElBosque.Runtime.dll\"#" -e "s#-refout:\"$D/ElBosque.Runtime.ref.dll\"#-refout:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Runtime.rsp" > "$C/runtime.rsp"
prune "$C/runtime.rsp"
find Assets/_Project/Scripts -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/runtime.rsp" || printf '\n"%s"\n' "$f" >> "$C/runtime.rsp"; done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | head -20
sed -e "s#-out:\"$D/ElBosque.Editor.dll\"#-out:\"$C/ElBosque.Editor.dll\"#" -e "s#-refout:\"$D/ElBosque.Editor.ref.dll\"#-refout:\"$C/ElBosque.Editor.ref.dll\"#" \
    -e "s#-r:\"$D/ElBosque.Runtime.ref.dll\"#-r:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Editor.rsp" > "$C/editor.rsp"
prune "$C/editor.rsp"
find Assets/_Project/Editor -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/editor.rsp" || printf '\n"%s"\n' "$f" >> "$C/editor.rsp"; done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | head -40
ls "$C"/*.dll 2>/dev/null | wc -l
