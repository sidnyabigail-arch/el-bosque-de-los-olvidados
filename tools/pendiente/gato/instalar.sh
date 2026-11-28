#!/usr/bin/env bash
# El gato protagonista de Tripo en el juego (2026-11-26): sombreador de personajes con textura sobre la UV
# (Shaders/DibujoPersonaje.shader), importación Humanoid con los brazos en cruz y todos los huesos en los clips
# (Editor/CharacterImport.cs), el material puesto al cargar en las escenas guardadas (Scripts/Player/CatLook.cs), la media
# vuelta hacia la derecha en espejo y los arreglos de juego que van con él (ver parches/). No abre ni cierra Unity.
#   instalar.sh comprobar   aplica parches/ sobre COPIAS de los archivos actuales (recoge cambios ajenos) y compila fuera de
#                           Unity con los nuevos de nuevos/. No escribe en ElBosque/.
#   instalar.sh instalar    «comprobar» y, si pasa y Unity no está en Play: copia los nuevos con su .meta, aplica parches/,
#                           guarda las sumas (instalado.md5) y compila con tools/region/compila.sh.
#   instalar.sh actualiza   ya instalado: copia lo cambiado en fuente/ y nuevos/, solo si el archivo del proyecto sigue siendo
#                           el instalado (si otro lo tocó, para); compila antes fuera de Unity.
#   instalar.sh modelo      copia Art/Personajes/fbx/Gato_Animado.fbx encima de Art/Models/Gato.fbx (su .meta, con el GUID,
#                           se queda) y las dos texturas a Art/Textures/Personajes/. Después, en Unity y fuera de Play:
#                           AssetDatabase.Refresh() y CharacterImport.ImportCat() (prueba/lanza.sh importa lo hace con turno).
#   instalar.sh volver      vuelve al gato antiguo: respaldo/ (Gato.fbx con su .meta y Gato.controller) encima de lo actual.
#                           Después, en Unity y fuera de Play: AssetDatabase.Refresh() (prueba/lanza.sh volver). El código
#                           nuevo no estorba al gato antiguo: CatLook solo actúa con una malla de un material.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/gato_$(date +%s)_$$
MODO=${1:-comprobar}
case "$MODO" in comprobar|instalar|actualiza|modelo|volver) ;; *) echo "Uso: $0 comprobar|instalar|actualiza|modelo|volver"; exit 2 ;; esac

en_play(){ # «False» si Unity está cerrado o fuera de Play
  pgrep -f "Editor/Unity -projectpath $PROYECTO" >/dev/null 2>&1 || { echo False; return; }
  ( source "$RAIZ/tools/region/comun.sh"; ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 )
}

if [ "$MODO" = modelo ]; then
  [ "$(en_play)" = "False" ] || { echo "Unity está en Play o no responde: no copio nada"; exit 1; }
  mkdir -p "$A/Art/Textures/Personajes"
  cp "$RAIZ/Art/Personajes/fbx/Gato_Animado.fbx" "$A/Art/Models/Gato.fbx"
  cp "$RAIZ/Art/Personajes/gato/texturas/gato_tripo_color_neutro.png" "$RAIZ/Art/Personajes/gato/texturas/gato_tripo_color.png" "$A/Art/Textures/Personajes/"
  echo "Copiados: Gato.fbx ($(md5sum < "$A/Art/Models/Gato.fbx" | cut -c1-8)…, .meta $(grep guid "$A/Art/Models/Gato.fbx.meta")) y las dos texturas."
  exit 0
fi
if [ "$MODO" = volver ]; then
  [ "$(en_play)" = "False" ] || { echo "Unity está en Play o no responde: no copio nada"; exit 1; }
  R=$AQUI/respaldo
  ( cd "$R" && md5sum -c --quiet ../respaldo.md5 ) || { echo "respaldo/ no coincide con respaldo.md5: no copio nada"; exit 1; }
  cp "$R/Art/Models/Gato.fbx" "$R/Art/Models/Gato.fbx.meta" "$A/Art/Models/"
  cp "$R/Art/Animations/Gato.controller" "$R/Art/Animations/Gato.controller.meta" "$A/Art/Animations/"
  echo "Gato antiguo de vuelta en disco (Gato.fbx, su .meta y Gato.controller). Falta AssetDatabase.Refresh() en Unity."
  exit 0
fi

NUEVOS=$AQUI/nuevos
NUEVOS_CS=(Scripts/Player/CatLook.cs)
NUEVOS_OTROS=(Shaders/DibujoPersonaje.shader)
LISTA=("$AQUI"/parches/*.patch)
MD5=$AQUI/instalado.md5
INSTALADO=0; [ -f "$MD5" ] && [ -f "$A/Scripts/Player/CatLook.cs" ] && INSTALADO=1

for f in "${NUEVOS_CS[@]}" "${NUEVOS_OTROS[@]}"; do
  [ -f "$NUEVOS/Assets/_Project/$f" ] && [ -f "$NUEVOS/Assets/_Project/$f.meta" ] || { echo "Falta nuevos/Assets/_Project/$f(.meta)"; exit 1; }
  if [ "$MODO" = instalar ] || { [ "$MODO" = comprobar ] && [ "$INSTALADO" = 0 ]; }; then [ ! -e "$A/$f" ] || { echo "Ya existe Assets/_Project/$f: ¿ya instalado? (usa actualiza)"; exit 1; }; fi
done
if [ "$MODO" = actualiza ]; then [ -f "$MD5" ] || { echo "No hay instalado.md5: instala primero"; exit 1; }; fi

# Ya instalado, un archivo que está en instalado.md5 se compila con su versión de fuente/ (lo que pondría «actualiza»); uno
# cuyo parche llegó después de instalar, con el parche aplicado a una copia del archivo actual del proyecto.
en_md5(){ [ -f "$MD5" ] && grep -qE " $1\$" "$MD5"; }
mkdir -p "$TMP/parcheados"
for p in "${LISTA[@]}"; do
  d=$(sed -n 's#^+++ b/##p' "$p" | head -1); r=${d#ElBosque/Assets/_Project/}; copia=$TMP/parcheados/$(basename "$d")
  if { [ "$MODO" = actualiza ] || [ "$INSTALADO" = 1 ]; } && en_md5 "$r"; then cp "$AQUI/fuente/$r" "$copia"; continue; fi
  cp "$RAIZ/$d" "$copia"
  patch -s --no-backup-if-mismatch "$copia" < "$p" || { echo "No aplica parches/$(basename "$p") sobre $d tal como está ahora"; exit 1; }
  cmp -s "$copia" "$AQUI/fuente/$r" || echo "  aviso: $r parcheado sobre el actual no es igual que fuente/ (traía cambios ajenos)"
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
for p in "${LISTA[@]}"; do
  d=$(sed -n 's#^+++ b/##p' "$p" | head -1)
  case "$d" in
    */Assets/_Project/Scripts/*) sustituye "$C/runtime.rsp" "$TMP/parcheados/$(basename "$d")" ;;
    */Assets/_Project/Editor/*) sustituye "$C/editor.rsp" "$TMP/parcheados/$(basename "$d")" ;;
    *) echo "Parche fuera de Scripts/ y Editor/: $d"; exit 1 ;;
  esac
done
for f in "${NUEVOS_CS[@]}"; do case "$f" in Scripts/*) sustituye "$C/runtime.rsp" "$NUEVOS/Assets/_Project/$f" ;; *) sustituye "$C/editor.rsp" "$NUEVOS/Assets/_Project/$f" ;; esac; done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u > "$C/salida.txt" || true
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u >> "$C/salida.txt" || true
cat "$C/salida.txt"
n=$(ls "$C"/*.dll 2>/dev/null | wc -l)
echo "$n"
[ "$n" -eq 4 ] || { echo "No compila: no instalo nada"; exit 1; }
PROPIOS=$(for p in "${LISTA[@]}"; do basename "$(sed -n 's#^+++ b/##p' "$p" | head -1)" .cs; done | tr '\n' '|')CatLook
# El aviso de FindObjectsSortMode de SandboxBuilder.Sendero.cs ya estaba antes de esta tarea (no es de estos cambios).
if grep -E "/($PROPIOS)\.cs\(" "$C/salida.txt" | grep -v "SandboxBuilder.Sendero.cs.*FindObjectsSortMode" | grep -q "warning CS"; then echo "Hay avisos en los archivos de esta tarea: no instalo nada"; exit 1; fi
echo "Comprobado: todo compila con los cambios del gato."
[ "$MODO" = comprobar ] && exit 0

[ "$(en_play)" = "False" ] || { echo "Unity está en Play o no responde: no instalo nada"; exit 1; }
instalados(){
  for f in "${NUEVOS_CS[@]}" "${NUEVOS_OTROS[@]}"; do echo "$f"; done
  for p in "${LISTA[@]}"; do d=$(sed -n 's#^+++ b/##p' "$p" | head -1); echo "${d#ElBosque/Assets/_Project/}"; done
}
if [ "$MODO" = actualiza ]; then
  while read -r suma ruta; do
    [ "$(md5sum < "$A/$ruta" | cut -d' ' -f1)" = "$suma" ] || { echo "Otro cambió $ruta desde que se instaló: no actualizo nada"; exit 1; }
  done < "$MD5"
  cambiados=0
  for f in "${NUEVOS_CS[@]}" "${NUEVOS_OTROS[@]}"; do
    [ -f "$A/$f.meta" ] || cp "$NUEVOS/Assets/_Project/$f.meta" "$A/$(dirname "$f")/"
    cmp -s "$NUEVOS/Assets/_Project/$f" "$A/$f" || { cp "$NUEVOS/Assets/_Project/$f" "$A/$f"; cambiados=$((cambiados + 1)); echo "  $f"; }
  done
  for p in "${LISTA[@]}"; do
    d=$(sed -n 's#^+++ b/##p' "$p" | head -1); r=${d#ElBosque/Assets/_Project/}
    # Parche nuevo (llegó después de instalar): se aplica sobre el archivo tal como está, que puede traer cambios ajenos.
    if ! en_md5 "$r"; then cp "$TMP/parcheados/$(basename "$d")" "$A/$r"; cp "$A/$r" "$AQUI/fuente/$r"; cambiados=$((cambiados + 1)); echo "  $r (parche nuevo)"; continue; fi
    cmp -s "$AQUI/fuente/$r" "$A/$r" || { cp "$AQUI/fuente/$r" "$A/$r"; cambiados=$((cambiados + 1)); echo "  $r"; }
  done
  echo "Actualizados: $cambiados"
else
  for f in "${NUEVOS_CS[@]}" "${NUEVOS_OTROS[@]}"; do cp "$NUEVOS/Assets/_Project/$f" "$NUEVOS/Assets/_Project/$f.meta" "$A/$(dirname "$f")/"; done
  for p in "${LISTA[@]}"; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
  for p in "${LISTA[@]}"; do
    d=$(sed -n 's#^+++ b/##p' "$p" | head -1); r=${d#ElBosque/Assets/_Project/}
    cmp -s "$AQUI/fuente/$r" "$A/$r" || { cp "$A/$r" "$AQUI/fuente/$r"; echo "  $r traía cambios ajenos: fuente/ al día"; }
  done
  echo "Instalado."
fi
: > "$MD5"
while read -r r; do echo "$(md5sum < "$A/$r" | cut -d' ' -f1) $r" >> "$MD5"; done < <(instalados)
echo "Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" gato
