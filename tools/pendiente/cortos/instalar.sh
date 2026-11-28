#!/usr/bin/env bash
# Cortos animados dentro del juego (Cutscene) y el piloto de Pip, «El carrete» (C01.04). No abre ni cierra Unity.
#   instalar.sh comprobar   comprueba que los personajes ya están instalados (NpcAnimator), aplica los parches sobre COPIAS de
#                           los archivos actuales del proyecto (así recoge cambios ajenos) y compila Runtime y Editor fuera
#                           de Unity con los archivos nuevos. No escribe en ElBosque/. Sale con error si un parche no aplica,
#                           si un archivo nuevo ya existe, si no compila o si hay avisos en los archivos de esta tarea.
#   instalar.sh instalar    hace «comprobar» y, si pasa, instala en este orden (cada paso deja el proyecto compilable):
#                           1. los archivos de Runtime con sus .meta;
#                           2. parches de Runtime 01–02 (ScriptedWalk, P07SelfTest);
#                           3. los de Editor con sus .meta;
#                           4. parche 03 (BuildPipEvening).
#                           Termina con tools/region/compila.sh (4 = todo compila).
# Va DESPUÉS de los personajes (tools/pendiente/personajes): usa NpcAnimator, NpcPart y ReelModel, y el parche 03 es sobre su
# BuildPipEvening; y la tercera tanda de personajes (NpcAnimator.ClearMoving y KeepHeldVisible, NpcImport.ClipSpeed). Si su
# segunda o su tercera tanda (personajes/parches2, parches3 y nuevos3) no están instaladas, «comprobar» las aplica antes en
# las copias, en orden, y compila encima; «instalar» no sigue hasta que esté instalada la tercera.
# Después, en Unity (fuera de Play), para verlo sin reconstruir Valdara: «El Bosque/Cortos/Montar los cortos de Pip en la
# escena abierta» (SandboxBuilder.ApplyPipCutscenes()). Este guion no toca escenas.
# Carpeta temporal: $ELBOSQUE_TMP (o ${TMPDIR:-/tmp}/elbosque, como compila.sh); cada ejecución usa una subcarpeta nueva.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/cortos_$(date +%s)_$$
MODO=${1:-comprobar}
case "$MODO" in comprobar|instalar) ;; *) echo "Uso: $0 comprobar|instalar"; exit 2 ;; esac

NUEVOS_RUNTIME=(Scripts/Mission/CutsceneStep.cs Scripts/Mission/CutsceneActors.cs Scripts/Mission/TalkShots.cs Scripts/Mission/Cutscene.cs
                Scripts/Mission/RollingProp.cs Scripts/Mission/MovedByStory.cs Scripts/Mission/DialogueStage.cs Scripts/Mission/DialogueStaging.cs Scripts/UI/CutsceneOverlay.cs)
NUEVOS_EDITOR=(Editor/CutsceneStepDrawer.cs Editor/SandboxBuilder.Cortos.cs Editor/SandboxBuilder.Cabana.cs Editor/SandboxBuilder.Puente.cs)
PARCHES_RUNTIME=(01-ScriptedWalk.patch 02-P07SelfTest.patch)
PARCHES_EDITOR=(03-SandboxBuilder.Capitulo1.patch 04-SandboxBuilder.Valdara.patch)

for f in Scripts/Mission/NpcAnimator.cs Editor/NpcImport.cs Editor/SandboxBuilder.Personajes.cs; do
  [ -f "$A/$f" ] || { echo "Falta Assets/_Project/$f: instala antes tools/pendiente/personajes"; exit 1; }
done
for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do
  [ ! -e "$A/$f" ] || { echo "Ya existe Assets/_Project/$f: no instalo encima"; exit 1; }
  [ -f "$AQUI/nuevos/Assets/_Project/$f.meta" ] || { echo "Falta el .meta de $f"; exit 1; }
done

mkdir -p "$TMP/parcheados"
# Tandas 2 y 3 de personajes pendientes: en las copias, en orden y antes que lo nuestro. Mismas marcas que su instalar.sh.
PERSONAJES=$RAIZ/tools/pendiente/personajes
TANDA2=0; grep -q "aimGesture" "$A/Scripts/Dialogue/DialogueAsset.cs" && TANDA2=1
TANDA3=0; [ -f "$A/Scripts/Combat/CortezaAnimator.cs" ] && TANDA3=1
if [ "$MODO" = instalar ] && [ $TANDA3 = 0 ]; then
  echo "Instala antes la tercera tanda de personajes (tools/pendiente/personajes/instalar.sh instalar3): estos parches van después"; exit 1
fi
SUYOS=(); NUEVOS_SUYOS=()
LISTA=()
[ $TANDA2 = 1 ] || [ $TANDA3 = 1 ] || LISTA+=("$PERSONAJES"/parches2/*.patch)
if [ $TANDA3 = 0 ]; then
  LISTA+=("$PERSONAJES"/parches3/*.patch)
  NUEVOS_SUYOS+=("$PERSONAJES/nuevos3/Assets/_Project/Scripts/Combat/CortezaAnimator.cs")
fi
for p in "${LISTA[@]}"; do
  [ -f "$p" ] || { echo "Falta $p"; exit 1; }
  destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
  base="$TMP/parcheados/$(basename "$destino")"
  [ -f "$base" ] || cp "$RAIZ/$destino" "$base"
  patch -s --no-backup-if-mismatch "$base" < "$p" || { echo "No aplica el parche pendiente de personajes $(basename "$(dirname "$p")")/$(basename "$p")"; exit 1; }
  SUYOS+=("$destino")
done
[ ${#LISTA[@]} -eq 0 ] || echo "Comprobando encima de las tandas de personajes todavía sin instalar ($([ $TANDA2 = 1 ] || echo "2 y ")3)"
for p in "${PARCHES_RUNTIME[@]}" "${PARCHES_EDITOR[@]}"; do
  destino=$(sed -n 's#^+++ b/##p' "$AQUI/parches/$p" | head -1)
  copia="$TMP/parcheados/$(basename "$destino")"
  [ -f "$copia" ] || cp "$RAIZ/$destino" "$copia"
  patch -s --no-backup-if-mismatch "$copia" < "$AQUI/parches/$p" || { echo "No aplica $p sobre $destino tal como está ahora"; exit 1; }
  SUYOS+=("$destino")
done

# Compilación fiel: cada archivo parcheado sustituye al original en su ensamblado y los nuevos se añaden al suyo.
cd "$PROYECTO"
V=$(awk '/m_EditorVersion:/{print $2}' ProjectSettings/ProjectVersion.txt)
U=${UNITY_DATA:-$HOME/Unity/Hub/Editor/$V/Editor/Data}
CSC=$(find "$U/DotNetSdk" -name csc.dll 2>/dev/null | head -1)
D=$(ls -d Library/Bee/artifacts/*.dag 2>/dev/null | head -1)
[ -n "$CSC" ] && [ -n "$D" ] || { echo "Falta el compilador de Unity $V o Library/Bee"; exit 2; }
C=$TMP/dll; mkdir -p "$C"
prune(){ local t; t=$(mktemp); while IFS= read -r l; do if [[ "$l" =~ ^\"(Assets/.*\.cs)\"$ ]] && [ ! -f "${BASH_REMATCH[1]}" ]; then continue; fi; printf "%s\n" "$l"; done < "$1" > "$t"; mv "$t" "$1"; }
sustituye(){ # sustituye <rsp> <archivo>: quita el original del mismo nombre y añade el archivo
  grep -vF "/$(basename "$2")\"" "$1" > "$1.tmp"; mv "$1.tmp" "$1"
  printf '\n"%s"\n' "$2" >> "$1"
}
sed -e "s#-out:\"$D/ElBosque.Runtime.dll\"#-out:\"$C/ElBosque.Runtime.dll\"#" -e "s#-refout:\"$D/ElBosque.Runtime.ref.dll\"#-refout:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Runtime.rsp" > "$C/runtime.rsp"
prune "$C/runtime.rsp"
find Assets/_Project/Scripts -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/runtime.rsp" || printf '\n"%s"\n' "$f" >> "$C/runtime.rsp"; done
sed -e "s#-out:\"$D/ElBosque.Editor.dll\"#-out:\"$C/ElBosque.Editor.dll\"#" -e "s#-refout:\"$D/ElBosque.Editor.ref.dll\"#-refout:\"$C/ElBosque.Editor.ref.dll\"#" \
    -e "s#-r:\"$D/ElBosque.Runtime.ref.dll\"#-r:\"$C/ElBosque.Runtime.ref.dll\"#" "$D/ElBosque.Editor.rsp" > "$C/editor.rsp"
prune "$C/editor.rsp"
find Assets/_Project/Editor -name '*.cs' | while IFS= read -r f; do grep -qF "\"$f\"" "$C/editor.rsp" || printf '\n"%s"\n' "$f" >> "$C/editor.rsp"; done
for destino in $(printf '%s\n' "${SUYOS[@]}" | sort -u); do
  case "$destino" in
    */Assets/_Project/Scripts/*) sustituye "$C/runtime.rsp" "$TMP/parcheados/$(basename "$destino")" ;;
    */Assets/_Project/Editor/*) sustituye "$C/editor.rsp" "$TMP/parcheados/$(basename "$destino")" ;;
    *) echo "Parche fuera de Scripts/ y Editor/: $destino"; exit 1 ;;
  esac
done
for f in "${NUEVOS_RUNTIME[@]}"; do sustituye "$C/runtime.rsp" "$AQUI/nuevos/Assets/_Project/$f"; done
for f in "${NUEVOS_SUYOS[@]}"; do sustituye "$C/runtime.rsp" "$f"; done
for f in "${NUEVOS_EDITOR[@]}"; do sustituye "$C/editor.rsp" "$AQUI/nuevos/Assets/_Project/$f"; done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u > "$C/salida.txt" || true
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u >> "$C/salida.txt" || true
cat "$C/salida.txt"
n=$(ls "$C"/*.dll 2>/dev/null | wc -l)
echo "$n"
[ "$n" -eq 4 ] || { echo "No compila: no instalo nada"; exit 1; }
# Avisos en lo que toca esta tarea (los ajenos ya estaban): se tratan como errores.
if grep -E "pendiente/cortos/|cortos_[0-9]" "$C/salida.txt" | grep -q "warning CS"; then
  echo "Hay avisos en los archivos de esta tarea: no instalo nada"; exit 1
fi
echo "Comprobado: los parches aplican sobre el proyecto actual y todo compila."
[ "$MODO" = instalar ] || exit 0

copia(){ cp "$AQUI/nuevos/Assets/_Project/$1" "$AQUI/nuevos/Assets/_Project/$1.meta" "$A/$(dirname "$1")/"; }
for f in "${NUEVOS_RUNTIME[@]}"; do copia "$f"; done
for p in "${PARCHES_RUNTIME[@]}"; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$AQUI/parches/$p"; done
for f in "${NUEVOS_EDITOR[@]}"; do copia "$f"; done
for p in "${PARCHES_EDITOR[@]}"; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$AQUI/parches/$p"; done
echo "Instalado. Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" cortos
