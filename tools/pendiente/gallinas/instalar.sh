#!/usr/bin/env bash
# Gallinas de Valdara, fase 2. No abre ni cierra Unity.
#   instalar.sh comprobar   aplica el parche sobre una COPIA de SandboxBuilder.Valdara.cs tal como esté ahora (así recoge
#                           cambios ajenos) y compila Runtime y Editor fuera de Unity con los archivos nuevos. No escribe
#                           en ElBosque/. Sale con error si el parche no aplica, si un archivo nuevo ya existe, si falta
#                           el FBX, si no compila o si hay avisos en los archivos de las gallinas.
#   instalar.sh instalar    hace «comprobar» y, si pasa, instala en este orden (cada paso deja el proyecto compilable):
#                           FBX con su .meta, Gallina.cs, SandboxBuilder.Gallinas.cs y el parche; termina con
#                           tools/region/compila.sh (4 = todo compila).
# Después hay que reconstruir Valdara desde Unity: este guion no toca la escena.
# Carpeta temporal: $ELBOSQUE_TMP (o ${TMPDIR:-/tmp}/elbosque, como compila.sh); cada ejecución usa una subcarpeta nueva.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/gallinas_$(date +%s)_$$
MODO=${1:-comprobar}
case "$MODO" in comprobar|instalar) ;; *) echo "Uso: $0 comprobar|instalar"; exit 2 ;; esac

FBX=$RAIZ/Art/Fauna/gallinas/fbx/Gallinas.fbx
PARCHE=$AQUI/parches/01-valdara-gallinas.patch
RUNTIME_CS=$AQUI/Scripts/Mission/Gallina.cs
EDITOR_CS=$AQUI/Editor/SandboxBuilder.Gallinas.cs

[ -f "$FBX" ] || { echo "Falta $FBX"; exit 1; }
for f in Art/Models/Fauna/Gallinas.fbx Scripts/Mission/Gallina.cs Editor/SandboxBuilder.Gallinas.cs; do
  [ ! -e "$A/$f" ] || { echo "Ya existe Assets/_Project/$f: no instalo encima"; exit 1; }
done

mkdir -p "$TMP/parcheados"
destino=$(sed -n 's#^+++ b/##p' "$PARCHE" | head -1)
patch -s --no-backup-if-mismatch "$RAIZ/$destino" -o "$TMP/parcheados/$(basename "$destino")" < "$PARCHE" \
  || { echo "No aplica $(basename "$PARCHE") sobre $destino tal como está ahora"; exit 1; }

# Compilación fiel: Gallina.cs en Runtime; el constructor y el Valdara parcheado en Editor, contra ese Runtime.
cd "$PROYECTO"
V=$(awk '/m_EditorVersion:/{print $2}' ProjectSettings/ProjectVersion.txt)
U=${UNITY_DATA:-$HOME/Unity/Hub/Editor/$V/Editor/Data}
CSC=$(find "$U/DotNetSdk" -name csc.dll 2>/dev/null | head -1)
D=$(ls -d Library/Bee/artifacts/*.dag 2>/dev/null | head -1)
[ -n "$CSC" ] && [ -n "$D" ] || { echo "Falta el compilador de Unity $V o Library/Bee"; exit 2; }
C=$TMP/dll; mkdir -p "$C"
prune(){ local t; t=$(mktemp); while IFS= read -r l; do if [[ "$l" =~ ^\"(Assets/.*\.cs)\"$ ]] && [ ! -f "${BASH_REMATCH[1]}" ]; then continue; fi; printf "%s\n" "$l"; done < "$1" > "$t"; mv "$t" "$1"; }
sed -e "s#-out:\"$D/ElBosque.Runtime.dll\"#-out:\"$C/ElBosque.Runtime.dll\"#" -e "s#-refout:\"$D/ElBosque.Runtime.ref.dll\"#-refout:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Runtime.rsp" > "$C/runtime.rsp"
prune "$C/runtime.rsp"
find Assets/_Project/Scripts -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/runtime.rsp" || printf '\n"%s"\n' "$f" >> "$C/runtime.rsp"; done
printf '\n"%s"\n' "$RUNTIME_CS" >> "$C/runtime.rsp"
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u > "$C/salida.txt" || true
sed -e "s#-out:\"$D/ElBosque.Editor.dll\"#-out:\"$C/ElBosque.Editor.dll\"#" -e "s#-refout:\"$D/ElBosque.Editor.ref.dll\"#-refout:\"$C/ElBosque.Editor.ref.dll\"#" \
    -e "s#-r:\"$D/ElBosque.Runtime.ref.dll\"#-r:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Editor.rsp" > "$C/editor.rsp"
prune "$C/editor.rsp"
find Assets/_Project/Editor -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/editor.rsp" || printf '\n"%s"\n' "$f" >> "$C/editor.rsp"; done
grep -vF "/$(basename "$destino")\"" "$C/editor.rsp" > "$C/e.tmp"; mv "$C/e.tmp" "$C/editor.rsp"
printf '\n"%s"\n"%s"\n' "$TMP/parcheados/$(basename "$destino")" "$EDITOR_CS" >> "$C/editor.rsp"
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u >> "$C/salida.txt" || true
cat "$C/salida.txt"
n=$(ls "$C"/*.dll 2>/dev/null | wc -l)
echo "$n"
[ "$n" -eq 4 ] || { echo "No compila: no instalo nada"; exit 1; }
if grep -qi "gallina" "$C/salida.txt"; then echo "Hay avisos en los archivos de las gallinas: no instalo nada"; exit 1; fi
echo "Comprobado: el parche aplica sobre el proyecto actual y todo compila."
[ "$MODO" = instalar ] || exit 0

mkdir -p "$A/Art/Models/Fauna"
[ -e "$A/Art/Models/Fauna.meta" ] || cp "$AQUI/meta/Fauna.meta" "$A/Art/Models/Fauna.meta"
cp "$AQUI/meta/Gallinas.fbx.meta" "$A/Art/Models/Fauna/Gallinas.fbx.meta"
cp "$FBX" "$A/Art/Models/Fauna/Gallinas.fbx"
cp "$RUNTIME_CS" "$RUNTIME_CS.meta" "$A/Scripts/Mission/"
cp "$EDITOR_CS" "$EDITOR_CS.meta" "$A/Editor/"
patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$PARCHE"
echo "Instalado. Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" gallinas
echo "Falta: dejar que Unity importe y reconstruir Valdara con una copia previa de la escena."
