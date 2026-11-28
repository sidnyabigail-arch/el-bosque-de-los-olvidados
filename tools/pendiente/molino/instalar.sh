#!/usr/bin/env bash
# Capítulo 3, el molino (DISENO.md), fase 2. No abre ni cierra Unity, no construye escenas y no toca git.
#   instalar.sh comprobar   aplica los parches sobre COPIAS de los archivos actuales del proyecto (así recoge cambios
#                           ajenos) y compila Runtime y Editor fuera de Unity: los parcheados y los nuevos de Scripts/ en
#                           Runtime; los de Editor/, contra ese Runtime (compila.sh solo añade EXTRA_CS al Editor). No
#                           escribe en ElBosque/ ni en Art/. Sale con error si un parche no aplica, si un archivo nuevo o un
#                           sonido ya existe, si falta un sonido, si no compila o si hay avisos en los archivos de esta tarea.
#   instalar.sh instalar    hace «comprobar» y, si pasa, instala en este orden:
#                           1. sonidos nuevos en Art/Audio/juego/sonidos y parches de generar.sh y LEEME.md (13–14);
#                           2. parches de Runtime 01–08 (claves de sonido, hojas, interfaz, momentos, símbolos, ancla, P07)
#                              y los .cs nuevos de Scripts/ con su .meta;
#                           3. .cs nuevos de Editor/ y parches 09–12 (sonido, caja de testigos, molino, recorrido).
#                           Termina con tools/region/compila.sh (4 = todo compila).
# Después, en Unity (fuera de Play): «El Bosque/Sonido/Instalar biblioteca» y, con Valdara abierta, «El Bosque/Molino:
# rehacer en la escena abierta de Valdara» (no reconstruye la región: eso reescribe materiales de otras).
# Carpeta temporal: $ELBOSQUE_TMP (o ${TMPDIR:-/tmp}/elbosque, como compila.sh); cada ejecución usa una subcarpeta nueva.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
SONIDOS=$RAIZ/Art/Audio/juego/sonidos
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/molino_$(date +%s)_$$
MODO=${1:-comprobar}
case "$MODO" in comprobar|instalar) ;; *) echo "Uso: $0 comprobar|instalar"; exit 2 ;; esac

CLAVES=(simbolo_rueda simbolo_gota simbolo_casa simbolo_lazo simbolo_campana golpe_arriba golpe_rebota soporte_vibra memoria_ventana
  amb_molino_interior amb_mecanismo_seco amb_mecanismo_agua)
NUEVOS_RUNTIME=(); NUEVOS_EDITOR=()
while IFS= read -r f; do NUEVOS_RUNTIME+=("$f"); done < <(cd "$AQUI/nuevos/Assets/_Project" && find Scripts -name '*.cs' | sort)
while IFS= read -r f; do NUEVOS_EDITOR+=("$f"); done < <(cd "$AQUI/nuevos/Assets/_Project" && find Editor -name '*.cs' | sort)

for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do
  [ ! -e "$A/$f" ] || { echo "Ya existe Assets/_Project/$f: no instalo encima"; exit 1; }
  [ -f "$AQUI/nuevos/Assets/_Project/$f.meta" ] || { echo "Falta $f.meta (metas.py)"; exit 1; }
done
for k in "${CLAVES[@]}"; do
  ls "$AQUI/sonidos/$k".* >/dev/null 2>&1 || { echo "Falta el sonido $k en sonidos/"; exit 1; }
  if ls "$SONIDOS/$k".* >/dev/null 2>&1; then echo "Ya existe $k en Art/Audio/juego/sonidos: no instalo encima"; exit 1; fi
done

mkdir -p "$TMP/parcheados"
for p in "$AQUI"/parches/*.patch; do
  destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
  patch -s --no-backup-if-mismatch "$RAIZ/$destino" -o "$TMP/parcheados/$(basename "$destino")" < "$p" \
    || { echo "No aplica $(basename "$p") sobre $destino tal como está ahora"; exit 1; }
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
MIOS=()
for p in "$AQUI"/parches/*.patch; do
  destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
  case "$destino" in
    */Assets/_Project/Scripts/*) sustituye "$C/runtime.rsp" "$TMP/parcheados/$(basename "$destino")" ;;
    */Assets/_Project/Editor/*) sustituye "$C/editor.rsp" "$TMP/parcheados/$(basename "$destino")" ;;
    Art/Audio/juego/*) continue ;;
    *) echo "Parche en un sitio inesperado: $destino"; exit 1 ;;
  esac
  MIOS+=("$(basename "$destino")")
done
for f in "${NUEVOS_RUNTIME[@]}"; do sustituye "$C/runtime.rsp" "$AQUI/nuevos/Assets/_Project/$f"; MIOS+=("$(basename "$f")"); done
for f in "${NUEVOS_EDITOR[@]}"; do sustituye "$C/editor.rsp" "$AQUI/nuevos/Assets/_Project/$f"; MIOS+=("$(basename "$f")"); done
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/runtime.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u > "$C/salida.txt" || true
"$U/DotNetSdk/dotnet" "$CSC" -nologo @"$C/editor.rsp" 2>&1 | grep -E "error CS|warning CS" | sort -u >> "$C/salida.txt" || true
cat "$C/salida.txt"
n=$(ls "$C"/*.dll 2>/dev/null | wc -l)
echo "$n"
[ "$n" -eq 4 ] || { echo "No compila: no instalo nada"; exit 1; }
# Avisos en lo que toca esta tarea (los ajenos ya estaban): se tratan como errores.
for f in "${MIOS[@]}"; do
  if grep -F "$f(" "$C/salida.txt" | grep -q "warning CS"; then echo "Hay avisos en $f: no instalo nada"; exit 1; fi
done
echo "Comprobado: los parches aplican sobre el proyecto actual y todo compila sin avisos de esta tarea."
[ "$MODO" = instalar ] || exit 0

cp "$AQUI"/sonidos/* "$SONIDOS/"
for p in "$AQUI"/parches/1[3-4]-*.patch; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
for p in "$AQUI"/parches/0[1-8]-*.patch; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do
  mkdir -p "$A/$(dirname "$f")"
  cp "$AQUI/nuevos/Assets/_Project/$f" "$AQUI/nuevos/Assets/_Project/$f.meta" "$A/$(dirname "$f")/"
done
for p in "$AQUI"/parches/09-*.patch "$AQUI"/parches/1[0-2]-*.patch; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
echo "Instalado. Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" molino
