#!/usr/bin/env bash
# Cambios de los cortos DESPUÉS de instalarlos (tandas 2–4 y arreglos). No abre ni cierra Unity.
#   actualiza.sh base <ruta…>   copia a siguiente/ los archivos del proyecto (rutas desde Assets/_Project/) que se van a
#                                cambiar y apunta su md5 en siguiente/base.md5. Los nuevos se crean a mano en siguiente/.
#   actualiza.sh comprobar       compila Runtime y Editor fuera de Unity con los de siguiente/ en su ensamblado (sustituyen al
#                                del proyecto o se añaden). Sale con error si alguien cambió en el proyecto un archivo desde que
#                                se tomó su base (no se pisa su trabajo), si falta el .meta de uno nuevo, si no compila o si hay
#                                avisos en estos archivos.
#   actualiza.sh instalar        «comprobar» y, si pasa, los copia al proyecto (los nuevos con su .meta), deja un parche de
#                                cada uno en siguiente/parches/ (lo que cambió) y termina con tools/region/compila.sh.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
SIG=$AQUI/siguiente/Assets/_Project
BASE=$AQUI/siguiente/base.md5
MODO=${1:-comprobar}
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/actualiza_$(date +%s)_$$
mkdir -p "$SIG" "$TMP"
touch "$BASE"

if [ "$MODO" = base ]; then
  shift
  for f in "$@"; do
    mkdir -p "$SIG/$(dirname "$f")"
    cp "$A/$f" "$SIG/$f"
    grep -vF "  $f" "$BASE" > "$BASE.tmp" || true; mv "$BASE.tmp" "$BASE"
    echo "$(md5sum < "$A/$f" | cut -c1-32)  $f" >> "$BASE"
    echo "base de $f"
  done
  exit 0
fi
case "$MODO" in comprobar|instalar) ;; *) echo "Uso: $0 base <rutas>|comprobar|instalar"; exit 2 ;; esac

mapfile -t FILES < <(cd "$SIG" && find . -name '*.cs' | sed 's#^\./##' | sort)
[ ${#FILES[@]} -gt 0 ] || { echo "No hay nada en siguiente/"; exit 1; }
for f in "${FILES[@]}"; do
  if [ -f "$A/$f" ]; then
    want=$(grep -F "  $f" "$BASE" | cut -c1-32 || true)
    [ -n "$want" ] || { echo "$f existe en el proyecto pero no tiene base: actualiza.sh base $f"; exit 1; }
    now=$(md5sum < "$A/$f" | cut -c1-32)
    [ "$now" = "$want" ] || [ "$(md5sum < "$SIG/$f" | cut -c1-32)" = "$now" ] || { echo "Alguien cambió $f en el proyecto desde la base: rehaz el cambio sobre lo de hoy"; exit 1; }
  else
    [ -f "$SIG/$f.meta" ] || { echo "Falta el .meta de $f (nuevo)"; exit 1; }
  fi
done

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
for f in "${FILES[@]}"; do
  case "$f" in Scripts/*) sustituye "$C/runtime.rsp" "$SIG/$f" ;; Editor/*) sustituye "$C/editor.rsp" "$SIG/$f" ;; *) echo "Fuera de Scripts/ y Editor/: $f"; exit 1 ;; esac
done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u > "$C/salida.txt" || true
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u >> "$C/salida.txt" || true
cat "$C/salida.txt"
n=$(ls "$C"/*.dll 2>/dev/null | wc -l)
echo "$n"
[ "$n" -eq 4 ] || { echo "No compila: no instalo nada"; exit 1; }
if grep -F "pendiente/cortos/siguiente/" "$C/salida.txt" | grep -q "warning CS"; then echo "Hay avisos en estos archivos: no instalo nada"; exit 1; fi
echo "Comprobado: compila con los ${#FILES[@]} archivos de siguiente/."
[ "$MODO" = instalar ] || exit 0

mkdir -p "$AQUI/siguiente/parches"
for f in "${FILES[@]}"; do
  if [ -f "$A/$f" ]; then
    diff -u --label "a/ElBosque/Assets/_Project/$f" --label "b/ElBosque/Assets/_Project/$f" "$A/$f" "$SIG/$f" > "$AQUI/siguiente/parches/$(basename "$f").patch" || true
    cp "$SIG/$f" "$A/$f"
  else
    mkdir -p "$A/$(dirname "$f")"; cp "$SIG/$f" "$SIG/$f.meta" "$A/$(dirname "$f")/"
  fi
  grep -vF "  $f" "$BASE" > "$BASE.tmp" || true; mv "$BASE.tmp" "$BASE"
  echo "$(md5sum < "$A/$f" | cut -c1-32)  $f" >> "$BASE"
done
echo "Instalado. Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" cortos
