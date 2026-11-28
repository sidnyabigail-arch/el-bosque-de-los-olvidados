#!/usr/bin/env bash
# La Corteza v4: ataca con raíces (todas) y barre (las de la noche), su derrota se desmonta pieza a pieza y los restos se hunden
# y desaparecen a los ~5,6 s; cargada ya vencida, no queda nada. No abre ni cierra Unity.
#   instalar.sh comprobar   aplica parches/ sobre COPIAS de los archivos actuales del proyecto (así recoge cambios ajenos) y
#                           compila Runtime y Editor fuera de Unity con los parcheados y los nuevos de nuevos/. No escribe en
#                           ElBosque/. Sale con error si un parche no aplica, si un archivo nuevo ya existe, si falta un FBX, si
#                           no compila o si hay avisos en los archivos de esta tarea.
#   instalar.sh instalar    «comprobar» y, si pasa y Unity no está en Play: copia Corteza.fbx (v4, encima del de Art/Models, que
#                           conserva su .meta) y CortezaRaices.fbx (nuevo) de Art/Personajes/fbx; los .cs nuevos con su .meta;
#                           aplica parches/ en orden; y termina con tools/region/compila.sh (4 = todo compila).
# DESPUÉS, en Unity y fuera de Play (prueba/lanza.sh prepara lo hace con el turno de tools/region/comun.sh y tope de tiempo):
#   1. recompilar (AssetDatabase.Refresh);
#   2. NpcImport.Configure("Corteza") (lee los clips nuevos del FBX) y NpcImport.EnsureImported("Corteza") (copia los clips y
#      rehace el controlador en el mismo archivo); NpcImport.Check() tiene que empezar por «OK»;
#   3. con Valdara abierta, SandboxBuilder.ApplyCortezaAttacks(): pone las piezas y el CortezaRoots a las Cortezas de la escena
#      (las de la noche, con barrido), quita la marca rectangular y guarda la escena. Sin reconstruir Valdara.
# El constructor (BuildCorteza en P04, con barrido en P06) ya lo hace igual cuando se reconstruya.
# Carpeta temporal: $ELBOSQUE_TMP (o ${TMPDIR:-/tmp}/elbosque, como compila.sh); cada ejecución usa una subcarpeta nueva.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/corteza_$(date +%s)_$$
MODO=${1:-comprobar}
case "$MODO" in comprobar|instalar) ;; *) echo "Uso: $0 comprobar|instalar"; exit 2 ;; esac

FBX_ORIGEN=$RAIZ/Art/Personajes/fbx
NUEVOS=$AQUI/nuevos
NUEVOS_RUNTIME=(Scripts/Combat/CortezaRoots.cs)
NUEVOS_EDITOR=(Editor/SandboxBuilder.Corteza.cs)
LISTA=("$AQUI"/parches/*.patch)

[ ! -e "$A/Scripts/Combat/CortezaRoots.cs" ] || { echo "Ya está instalada (existe Scripts/Combat/CortezaRoots.cs)"; exit 1; }
[ -f "$A/Scripts/Combat/CortezaAnimator.cs" ] || { echo "Falta la Corteza modelada (tanda 3 de tools/pendiente/personajes)"; exit 1; }
for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do
  [ -f "$NUEVOS/Assets/_Project/$f" ] && [ -f "$NUEVOS/Assets/_Project/$f.meta" ] || { echo "Falta nuevos/Assets/_Project/$f(.meta)"; exit 1; }
  [ ! -e "$A/$f" ] || { echo "Ya existe Assets/_Project/$f: no instalo encima"; exit 1; }
done
if [ "$MODO" = instalar ]; then
  for f in Corteza CortezaRaices; do [ -f "$FBX_ORIGEN/$f.fbx" ] || { echo "Falta $FBX_ORIGEN/$f.fbx"; exit 1; }; done
  [ -f "$RAIZ/Art/Personajes/corteza/Corteza_v3.fbx" ] || { echo "Falta la copia Art/Personajes/corteza/Corteza_v3.fbx"; exit 1; }
  [ -f "$A/Art/Models/Corteza.fbx.meta" ] || { echo "Falta Assets/_Project/Art/Models/Corteza.fbx.meta"; exit 1; }
  [ ! -e "$A/Art/Models/CortezaRaices.fbx" ] || { echo "Ya existe Assets/_Project/Art/Models/CortezaRaices.fbx"; exit 1; }
fi

mkdir -p "$TMP/parcheados"
for p in "${LISTA[@]}"; do
  destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
  copia=$TMP/parcheados/$(basename "$destino")
  [ -f "$copia" ] || cp "$RAIZ/$destino" "$copia"
  patch -s --no-backup-if-mismatch "$copia" < "$p" \
    || { echo "No aplica parches/$(basename "$p") sobre $destino tal como está ahora"; exit 1; }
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
for p in "${LISTA[@]}"; do
  destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
  case "$destino" in
    */Assets/_Project/Scripts/*) sustituye "$C/runtime.rsp" "$TMP/parcheados/$(basename "$destino")" ;;
    */Assets/_Project/Editor/*) sustituye "$C/editor.rsp" "$TMP/parcheados/$(basename "$destino")" ;;
    *) echo "Parche fuera de Scripts/ y Editor/: $destino"; exit 1 ;;
  esac
done
for f in "${NUEVOS_RUNTIME[@]}"; do sustituye "$C/runtime.rsp" "$NUEVOS/Assets/_Project/$f"; done
for f in "${NUEVOS_EDITOR[@]}"; do sustituye "$C/editor.rsp" "$NUEVOS/Assets/_Project/$f"; done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u > "$C/salida.txt" || true
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u >> "$C/salida.txt" || true
cat "$C/salida.txt"
n=$(ls "$C"/*.dll 2>/dev/null | wc -l)
echo "$n"
[ "$n" -eq 4 ] || { echo "No compila: no instalo nada"; exit 1; }
# Avisos en lo que toca esta tarea (los ajenos ya estaban): se tratan como errores.
if grep -E "Corteza|CortezaRoots|CortezaSounds|SoundKeys|SandboxBuilder\.(P04|P06|Corteza)|corteza_[0-9]" "$C/salida.txt" | grep -q "warning CS"; then
  echo "Hay avisos en los archivos de esta tarea: no instalo nada"; exit 1
fi
echo "Comprobado: los parches aplican sobre el proyecto actual y todo compila."
[ "$MODO" = comprobar ] && exit 0

# Con el Editor abierto, nunca en Play (los .cs entran al recompilar).
source "$RAIZ/tools/region/comun.sh"
if pgrep -f "Editor/Unity -projectpath $PROYECTO" >/dev/null 2>&1; then
  jugando=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)
  [ "$jugando" = "False" ] || { echo "Unity está en Play o no responde ($jugando): no instalo nada"; exit 1; }
fi
# Modelos: el FBX v4 encima del de Art/Models (su .meta se queda: mismos ajustes; los clips nuevos los lee NpcImport.Configure)
# y el de las raíces, nuevo.
cp "$FBX_ORIGEN/Corteza.fbx" "$A/Art/Models/Corteza.fbx"
cp "$FBX_ORIGEN/CortezaRaices.fbx" "$A/Art/Models/CortezaRaices.fbx"
# Runtime: CortezaRoots solo usa lo público de Corteza.cs, que llega en el mismo paso; después los de Editor.
for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do cp "$NUEVOS/Assets/_Project/$f" "$NUEVOS/Assets/_Project/$f.meta" "$A/$(dirname "$f")/"; done
for p in "${LISTA[@]}"; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
echo "Instalado. Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" corteza
