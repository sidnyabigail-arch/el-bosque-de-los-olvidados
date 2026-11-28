#!/usr/bin/env bash
# Sonido del juego, fase 2. No abre ni cierra Unity.
#   instalar.sh comprobar   aplica los parches sobre COPIAS de los archivos actuales del proyecto (así recoge cambios
#                           ajenos) y compila Runtime y Editor fuera de Unity con los archivos nuevos. No escribe en
#                           ElBosque/. Sale con error si un parche no aplica, si un archivo nuevo ya existe o si no compila.
#   instalar.sh instalar    hace «comprobar» y, si pasa: aplica los parches, copia los nuevos y termina con
#                           tools/region/compila.sh (4 = todo compila). Después, en el Editor:
#                           «El Bosque/Sonido/Instalar biblioteca» (copia Art/Audio/juego/sonidos y crea el banco).
# Igual que tools/pendiente/pausa/instalar.sh: compila.sh solo añade EXTRA_CS al ensamblado de Editor, y los scripts de
# Runtime parcheados saldrían allí duplicados (avisos CS0436) sin probar de verdad el Runtime.
# Carpeta temporal: $ELBOSQUE_TMP (o ${TMPDIR:-/tmp}/elbosque, como compila.sh); cada ejecución usa una subcarpeta nueva.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/sonido_$(date +%s)_$$
MODO=${1:-comprobar}
# Orden de instalación: los nuevos de Runtime (Scripts/Audio), el instalador del Editor y después los parches 01–08.
NUEVOS=()
for f in "$AQUI"/Scripts/Audio/*.cs; do NUEVOS+=("Scripts/Audio/$(basename "$f")"); done
NUEVOS+=(Editor/GameAudioInstaller.cs)

mkdir -p "$TMP/parcheados"
for f in "${NUEVOS[@]}"; do
  [ ! -e "$PROYECTO/Assets/_Project/$f" ] || { echo "Ya existe Assets/_Project/$f: no instalo encima"; exit 1; }
  # Un nombre repetido en otra carpeta sustituiría a ese archivo en la compilación de prueba sin avisar.
  otro=$(find "$PROYECTO/Assets/_Project/Scripts" "$PROYECTO/Assets/_Project/Editor" -name "$(basename "$f")" | head -1)
  [ -z "$otro" ] || { echo "Ya hay un $(basename "$f") en ${otro#$RAIZ/}: cambia el nombre"; exit 1; }
done
for p in "$AQUI"/parches/*.patch; do
  destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
  patch -s --no-backup-if-mismatch "$RAIZ/$destino" -o "$TMP/parcheados/$(basename "$destino")" < "$p" \
    || { echo "No aplica $(basename "$p") sobre $destino tal como está ahora"; exit 1; }
done

# Compilación fiel: Runtime con los parcheados en lugar de los originales y con los nuevos; Editor contra ese Runtime.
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
for f in "$TMP"/parcheados/*.cs "$AQUI"/Scripts/Audio/*.cs; do
  grep -vF "/$(basename "$f")\"" "$C/runtime.rsp" > "$C/r.tmp"; mv "$C/r.tmp" "$C/runtime.rsp"
  printf '\n"%s"\n' "$f" >> "$C/runtime.rsp"
done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u || true
sed -e "s#-out:\"$D/ElBosque.Editor.dll\"#-out:\"$C/ElBosque.Editor.dll\"#" -e "s#-refout:\"$D/ElBosque.Editor.ref.dll\"#-refout:\"$C/ElBosque.Editor.ref.dll\"#" \
    -e "s#-r:\"$D/ElBosque.Runtime.ref.dll\"#-r:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Editor.rsp" > "$C/editor.rsp"
prune "$C/editor.rsp"
find Assets/_Project/Editor -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/editor.rsp" || printf '\n"%s"\n' "$f" >> "$C/editor.rsp"; done
for f in "$AQUI"/Editor/*.cs; do
  grep -vF "/$(basename "$f")\"" "$C/editor.rsp" > "$C/e.tmp"; mv "$C/e.tmp" "$C/editor.rsp"
  printf '\n"%s"\n' "$f" >> "$C/editor.rsp"
done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u || true
n=$(ls "$C"/*.dll 2>/dev/null | wc -l)
echo "$n"
[ "$n" -eq 4 ] || { echo "No compila: no instalo nada"; exit 1; }
echo "Comprobado: los parches aplican sobre el proyecto actual y todo compila."
[ "$MODO" = instalar ] || exit 0

mkdir -p "$PROYECTO/Assets/_Project/Scripts/Audio"
for f in "${NUEVOS[@]}"; do cp "$AQUI/$f" "$PROYECTO/Assets/_Project/$f"; done
for p in "$AQUI"/parches/*.patch; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
echo "Instalado. Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" sonido
