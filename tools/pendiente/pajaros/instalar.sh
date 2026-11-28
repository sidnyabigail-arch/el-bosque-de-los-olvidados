#!/usr/bin/env bash
# Pájaros que huyen en Valdara (2026-11-27): bandadas repartidas por el sendero y la aldea en vez de 15 pájaros sobre el
# camino; cada bandada sale entera y suena una vez (reclamo de alarma de día y aleteo), con 2,5 s como mínimo entre dos
# huidas que suenan; las aves sueltas de ambiente callan 4 s después del susto. No abre ni cierra Unity, no toca escenas.
#   instalar.sh comprobar   aplica parches/ sobre COPIAS de los archivos actuales del proyecto (así recoge cambios ajenos) y
#                           compila Runtime y Editor fuera de Unity con los parcheados y los nuevos de nuevos/. No escribe en
#                           ElBosque/. Sale con error si un parche no aplica, si un archivo nuevo ya existe, si no compila o si
#                           hay avisos en los archivos de esta tarea.
#   instalar.sh instalar    «comprobar» y, si pasa y Unity no está en Play: copia los .cs nuevos con su .meta, aplica
#                           parches/ en orden, guarda las sumas de lo instalado (instalado.md5) y termina con
#                           tools/region/compila.sh (4 = todo compila).
#   instalar.sh actualiza   ya instalado: copia al proyecto lo que haya cambiado en fuente/ y nuevos/, solo si el archivo del
#                           proyecto sigue siendo el que se instaló (si otro lo tocó, para y lo dice).
# DESPUÉS, en Unity y fuera de Play (prueba/lanza.sh sonido y aplica lo hacen con el turno de tools/region/comun.sh):
#   1. recompilar (AssetDatabase.Refresh);
#   2. instalar ave_alarma (archivo de Art/Audio/juego/sonidos, importación y entrada del banco) y ajustar aves_aleteo en el
#      banco (prueba/sonido.cs);
#   3. con Valdara abierta: copia de la escena en respaldo/ y SandboxBuilder.ApplyValdaraBirds(), que rehace solo los pájaros
#      y guarda la escena.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/pajaros_$(date +%s)_$$
MODO=${1:-comprobar}
case "$MODO" in comprobar|instalar|actualiza) ;; *) echo "Uso: $0 comprobar|instalar|actualiza"; exit 2 ;; esac

NUEVOS=$AQUI/nuevos
NUEVOS_RUNTIME=()
NUEVOS_EDITOR=(Editor/SandboxBuilder.Pajaros.cs)
LISTA=("$AQUI"/parches/*.patch)
MD5=$AQUI/instalado.md5
# Ya instalado, «comprobar» compila las versiones de fuente/ y nuevos/ (lo que pondría «actualiza»).
INSTALADO=0; [ -f "$MD5" ] && [ -f "$A/Editor/SandboxBuilder.Pajaros.cs" ] && INSTALADO=1

for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do
  [ -f "$NUEVOS/Assets/_Project/$f" ] && [ -f "$NUEVOS/Assets/_Project/$f.meta" ] || { echo "Falta nuevos/Assets/_Project/$f(.meta)"; exit 1; }
  if [ "$MODO" = instalar ] || { [ "$MODO" = comprobar ] && [ "$INSTALADO" = 0 ]; }; then [ ! -e "$A/$f" ] || { echo "Ya existe Assets/_Project/$f: ¿ya instalado? (usa actualiza)"; exit 1; }; fi
done
if [ "$MODO" = actualiza ]; then [ -f "$MD5" ] || { echo "No hay instalado.md5: instala primero"; exit 1; }; fi

mkdir -p "$TMP/parcheados"
if [ "$MODO" = actualiza ] || [ "$INSTALADO" = 1 ]; then
  # Las versiones de fuente/ sustituyen a las instaladas.
  for p in "${LISTA[@]}"; do
    destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
    cp "$AQUI/fuente/${destino#ElBosque/Assets/_Project/}" "$TMP/parcheados/$(basename "$destino")"
  done
else
  for p in "${LISTA[@]}"; do
    destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
    copia=$TMP/parcheados/$(basename "$destino")
    [ -f "$copia" ] || cp "$RAIZ/$destino" "$copia"
    patch -s --no-backup-if-mismatch "$copia" < "$p" \
      || { echo "No aplica parches/$(basename "$p") sobre $destino tal como está ahora"; exit 1; }
  done
fi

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
# Avisos que ya da el proyecto tal como está (sin esta tarea), para no confundirlos con los nuevos: compilación aparte.
mkdir -p "$C/antes"
sed -e "s#$C/#$C/antes/#g" "$C/runtime.rsp" > "$C/antes/runtime.rsp"; sed -e "s#$C/#$C/antes/#g" "$C/editor.rsp" > "$C/antes/editor.rsp"
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/antes/runtime.rsp" 2>&1 | grep -E "warning CS" > "$C/antes/avisos.txt" || true
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/antes/editor.rsp" 2>&1 | grep -E "warning CS" >> "$C/antes/avisos.txt" || true
# Sin ruta ni línea: archivo, código y texto.
sin_linea(){ sed -E 's#^.*/([^/(]+)\([0-9]+,[0-9]+\): #\1: #' | sort -u; }
sin_linea < "$C/antes/avisos.txt" > "$C/antes/avisos_base.txt"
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
# Avisos nuevos en lo que toca esta tarea (los que el proyecto ya daba sin ella no cuentan): se tratan como errores.
PROPIOS="FleeOnApproach|AmbientScatter|SoundKeys|GameAudioInstaller|SandboxBuilder\.Pajaros|SandboxBuilder\.Sendero|SandboxBuilder\.Valdara"
grep "warning CS" "$C/salida.txt" | sin_linea | grep -E "$PROPIOS" | comm -23 - "$C/antes/avisos_base.txt" > "$C/avisos_nuevos.txt" || true
echo "Avisos que ya estaban en esos archivos: $(grep -cE "$PROPIOS" "$C/antes/avisos_base.txt" || true); nuevos: $(wc -l < "$C/avisos_nuevos.txt")"
if [ -s "$C/avisos_nuevos.txt" ]; then
  cat "$C/avisos_nuevos.txt"; echo "Hay avisos nuevos en los archivos de esta tarea: no instalo nada"; exit 1
fi
echo "Comprobado: todo compila con los cambios de los pájaros."
[ "$MODO" = comprobar ] && exit 0

# Con el Editor abierto, nunca en Play (los .cs entran al recompilar).
source "$RAIZ/tools/region/comun.sh"
if pgrep -f "Editor/Unity -projectpath $PROYECTO" >/dev/null 2>&1; then
  jugando=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)
  [ "$jugando" = "False" ] || { echo "Unity está en Play o no responde ($jugando): no instalo nada"; exit 1; }
fi

instalados(){ # rutas (desde Assets/_Project) de todo lo que pone esta tarea
  for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do echo "$f"; done
  for p in "${LISTA[@]}"; do d=$(sed -n 's#^+++ b/##p' "$p" | head -1); echo "${d#ElBosque/Assets/_Project/}"; done
}

if [ "$MODO" = actualiza ]; then
  # Solo si nadie más tocó lo instalado.
  while read -r suma ruta; do
    [ "$(md5sum < "$A/$ruta" | cut -d' ' -f1)" = "$suma" ] || { echo "Otro cambió $ruta desde que se instaló: no actualizo nada"; exit 1; }
  done < "$MD5"
  cambiados=0
  for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do
    cmp -s "$NUEVOS/Assets/_Project/$f" "$A/$f" || { cp "$NUEVOS/Assets/_Project/$f" "$A/$f"; cambiados=$((cambiados + 1)); echo "  $f"; }
  done
  for p in "${LISTA[@]}"; do
    d=$(sed -n 's#^+++ b/##p' "$p" | head -1); r=${d#ElBosque/Assets/_Project/}
    cmp -s "$AQUI/fuente/$r" "$A/$r" || { cp "$AQUI/fuente/$r" "$A/$r"; cambiados=$((cambiados + 1)); echo "  $r"; }
  done
  echo "Actualizados: $cambiados"
else
  for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do cp "$NUEVOS/Assets/_Project/$f" "$NUEVOS/Assets/_Project/$f.meta" "$A/$(dirname "$f")/"; done
  for p in "${LISTA[@]}"; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
  # Si el parche recogió cambios ajenos posteriores a base/, fuente/ pasa a ser lo instalado (actualiza no los pisará).
  for p in "${LISTA[@]}"; do
    d=$(sed -n 's#^+++ b/##p' "$p" | head -1); r=${d#ElBosque/Assets/_Project/}
    cmp -s "$AQUI/fuente/$r" "$A/$r" || { cp "$A/$r" "$AQUI/fuente/$r"; echo "  $r traía cambios ajenos: fuente/ al día"; }
  done
  echo "Instalado."
fi
: > "$MD5"
while read -r r; do echo "$(md5sum < "$A/$r" | cut -d' ' -f1) $r" >> "$MD5"; done < <(instalados)
echo "Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" pajaros
