#!/usr/bin/env bash
# Mora, Brumo y Pip modelados en Blender en lugar de las figuras de primitivas, con sus animaciones. No abre ni cierra Unity.
#   instalar.sh comprobar2  segunda tanda (parches2/, encima de la primera ya instalada): lo mismo que «comprobar», sin escribir.
#   instalar.sh instalar2   «comprobar2» y, si pasa, aplica parches2/ en orden y compila. Con Unity abierto, fuera de Play.
#                           Trae el esqueleto renombrado, los materiales propios, señalar hacia un sitio y Pip sin patinar.
#                           DESPUÉS hace falta, por este orden: recompilar en Unity; «instalar.sh modelos» (copia los FBX,
#                           copia los clips, los comprueba y rehace controladores); reconstruir Valdara (destinos de los
#                           gestos en los diálogos); y SandboxBuilder.CleanupOldNpcMaterials(). Entre «modelos» y la
#                           reconstrucción no hay que jugar Valdara.
#   instalar.sh comprobar3  tercera tanda (parches3/ y nuevos3/: la Corteza modelada, Elio si su FBX está, y ClearMoving,
#                           KeepHeldVisible y CorrerCarrete en NpcAnimator). Si la segunda no está instalada, la aplica antes
#                           en las copias. Sin escribir.
#   instalar.sh instalar3   «comprobar3» y, si pasa (y la segunda ya está instalada): CortezaAnimator.cs y parches3/ en orden;
#                           compila. DESPUÉS: recompilar en Unity, «instalar.sh modelos» (ya copia Corteza.fbx y Elio.fbx),
#                           reconstruir Valdara (y el Sandbox si se quiere ver allí).
#   instalar.sh comprobar4 / instalar4  cuarta tanda (parches4/, encima de la tercera instalada), por Pip v2: Llevar o
#                           CorrerCarrete y Caminar o Correr según la velocidad real, el carrete visible fuera de Llevar y
#                           Cesta.fbx importada. DESPUÉS: recompilar, «modelos» y reconstruir Valdara.
#   parches5/ (sin modo propio: un solo archivo de Editor): velocidades de Correr y CorrerCarrete de Pip dadas por el
#                           modelador. patch -p1 -d <raíz> < parches5/01-SandboxBuilder.Personajes.patch, recompilar y, con
#                           Valdara abierta, SandboxBuilder.RefreshNpcModels() (o reconstruir).
#   instalar.sh modelos     DESPUÉS de instalar, para traer otra vez los FBX tras rehacerlos en Blender (mismos huesos,
#                           clips, objetos y claves de material): los copia de Art/Personajes/fbx encima de los de
#                           Art/Models (conservan su .meta y sus ajustes de importación). Si Unity está abierto, fuera de
#                           Play y con la escena activa guardada, con el turno de tools/region/comun.sh: NpcImport.ImportAll
#                           (clips sacados de nuevo del FBX y controladores rehechos en el mismo archivo), abre Valdara,
#                           SandboxBuilder.RefreshNpcModels (materiales dibujados de nuevo, guarda la escena) y vuelve a la
#                           escena que había. Con Unity cerrado solo copia y dice qué ejecutar al abrirlo.
#   instalar.sh comprobar   aplica los parches sobre COPIAS de los archivos actuales del proyecto (así recoge cambios
#                           ajenos) y compila Runtime y Editor fuera de Unity con los archivos nuevos: los parcheados de
#                           Scripts/ y NpcAnimator.cs en Runtime; los de Editor/, NpcImport.cs y
#                           SandboxBuilder.Personajes.cs en Editor, contra ese Runtime. No escribe en ElBosque/. Sale con
#                           error si un parche no aplica, si un archivo nuevo ya existe, si falta un FBX, si no compila o si
#                           hay avisos en los archivos de esta tarea.
#   instalar.sh instalar    hace «comprobar» y, si pasa, instala en este orden (cada paso deja el proyecto compilable):
#                           1. los FBX de Art/Personajes/fbx (Mora, Brumo, Pip, Carrete) en Art/Models;
#                           2. parches de Runtime 01–02 (gesto de las líneas, DefaultSpeaker del DialogueRunner);
#                           3. NpcAnimator.cs (el control común de los tres) y el parche 03 (ScriptedWalk se lo dice);
#                           4. parche 04 (bucles de CharacterImport), NpcImport.cs y SandboxBuilder.Personajes.cs;
#                           5. parches de los constructores 05–08 (Mora, Brumo y su banco, Pip de la tarde y de la noche).
#                           Termina con tools/region/compila.sh (4 = todo compila).
# Después, en Unity (fuera de Play): «El Bosque/Importar personajes de la aldea» (NpcImport.ImportAll) y reconstruir
# Valdara (tools/region/region.sh sendero recompila construye). Este guion no toca escenas.
# Carpeta temporal: $ELBOSQUE_TMP (o ${TMPDIR:-/tmp}/elbosque, como compila.sh); cada ejecución usa una subcarpeta nueva.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../../.." && pwd)
PROYECTO=$RAIZ/ElBosque
A=$PROYECTO/Assets/_Project
TMP=${ELBOSQUE_TMP:-${TMPDIR:-/tmp}/elbosque}/personajes_$(date +%s)_$$
MODO=${1:-comprobar}
case "$MODO" in comprobar|instalar|comprobar2|instalar2|comprobar3|instalar3|comprobar4|instalar4|modelos) ;; *) echo "Uso: $0 comprobar|instalar|comprobar2|instalar2|comprobar3|instalar3|comprobar4|instalar4|modelos"; exit 2 ;; esac

FBX_ORIGEN=$RAIZ/Art/Personajes/fbx
FBX=(Mora Brumo Pip Carrete)
# Con la tercera tanda instalada, «modelos» trae también la Corteza y, si ya existe su FBX, a Elio.
TANDA2=0; grep -q "aimGesture" "$A/Scripts/Dialogue/DialogueAsset.cs" && TANDA2=1
TANDA3=0; [ -f "$A/Scripts/Combat/CortezaAnimator.cs" ] && TANDA3=1

if [ "$MODO" = modelos ]; then
  source "$RAIZ/tools/region/comun.sh"
  # La llamada de comun.sh corta a los 30 s; importar y guardar la escena tarda más.
  evl(){ ( cd "$PROYECTO" && timeout 960 unity command script eval --timeout 900 --code "$1" 2>&1 | grep -v "claude-code-hint" | grep -vE "^\s+at " | tail -1 ); }
  for f in "${FBX[@]}"; do
    [ -f "$FBX_ORIGEN/$f.fbx" ] || { echo "Falta $FBX_ORIGEN/$f.fbx"; exit 1; }
    [ -f "$A/Art/Models/$f.fbx.meta" ] || { echo "Falta Assets/_Project/Art/Models/$f.fbx.meta: primero instalar.sh instalar"; exit 1; }
  done
  if [ $TANDA3 = 1 ]; then
    [ -f "$FBX_ORIGEN/Corteza.fbx" ] || { echo "Falta $FBX_ORIGEN/Corteza.fbx"; exit 1; }
    FBX+=(Corteza)
    [ -f "$FBX_ORIGEN/Elio.fbx" ] && FBX+=(Elio)
    [ -f "$FBX_ORIGEN/Cesta.fbx" ] && FBX+=(Cesta)
  fi
  abierto=0
  # Por la línea de órdenes: el hilo principal del Editor se renombra («Unity Main Thre») y ps -C Unity no lo ve.
  if pgrep -f "Editor/Unity -projectpath $PROYECTO" >/dev/null 2>&1; then
    abierto=1
    turno_unity
    estado=$(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return UnityEditor.EditorApplication.isPlaying + "|" + s.path + "|" + s.isDirty;' 60)
    IFS='|' read -r jugando escena sucia <<< "$estado"
    [ "$jugando" = "False" ] || { echo "Unity está en Play o no responde ($estado): no copio nada"; exit 1; }
    [ "$sucia" = "False" ] || { echo "La escena activa ($escena) tiene cambios sin guardar: no copio nada"; exit 1; }
  fi
  for f in "${FBX[@]}"; do cp "$FBX_ORIGEN/$f.fbx" "$A/Art/Models/$f.fbx"; done
  echo "Copiados: ${FBX[*]}"
  if [ $abierto = 0 ]; then
    echo "Unity está cerrado. Al abrirlo, fuera de Play: El Bosque/Importar personajes de la aldea; después, con Valdara abierta,"
    echo "El Bosque/Personajes: actualizar los modelos en la escena abierta (o reconstruir Valdara)."
    exit 0
  fi
  informe=$(evl 'UnityEditor.AssetDatabase.Refresh(); return ElBosque.EditorTools.NpcImport.ImportAll();')
  echo "$informe"
  case "$informe" in OK*) ;; *) echo "La comprobación de los clips no pasa: controladores y escena se quedan como estaban."; exit 1 ;; esac
  evl 'UnityEditor.SceneManagement.EditorSceneManager.OpenScene("Assets/_Project/Scenes/Valdara.unity"); ElBosque.EditorTools.SandboxBuilder.RefreshNpcModels(); return "materiales puestos";'
  evl "UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"$escena\"); return \"abierta $escena\";"
  ( cd "$PROYECTO" && timeout 60 unity command console get --tail 30 2>&1 | grep -v claude-code-hint | grep -oE '"message":"\[El Bosque\][^"]{0,200}|"level":"error"' | sort | uniq -c )
  exit 0
fi
NUEVOS_RUNTIME=(Scripts/Mission/NpcAnimator.cs)
NUEVOS_EDITOR=(Editor/NpcImport.cs Editor/SandboxBuilder.Personajes.cs)
NUEVOS=$AQUI/nuevos
LISTA=("$AQUI"/parches/*.patch)
if [[ "$MODO" == *2 ]]; then
  # Segunda tanda: solo parches, encima de lo instalado.
  LISTA=("$AQUI"/parches2/*.patch); NUEVOS_RUNTIME=(); NUEVOS_EDITOR=()
  [ -f "$A/Scripts/Mission/NpcAnimator.cs" ] || { echo "Falta la primera tanda: instalar.sh instalar"; exit 1; }
  [ $TANDA2 = 0 ] || { echo "La segunda tanda ya está instalada"; exit 1; }
elif [[ "$MODO" == *3 ]]; then
  # Tercera tanda: CortezaAnimator.cs y parches3/, encima de la segunda (si aún no está, se prueba aplicándola antes).
  NUEVOS=$AQUI/nuevos3; NUEVOS_RUNTIME=(Scripts/Combat/CortezaAnimator.cs); NUEVOS_EDITOR=()
  [ -f "$A/Scripts/Mission/NpcAnimator.cs" ] || { echo "Falta la primera tanda: instalar.sh instalar"; exit 1; }
  [ $TANDA3 = 0 ] || { echo "La tercera tanda ya está instalada"; exit 1; }
  if [ $TANDA2 = 1 ]; then LISTA=("$AQUI"/parches3/*.patch)
  elif [ "$MODO" = instalar3 ]; then echo "Primero la segunda tanda: instalar.sh instalar2"; exit 1
  else LISTA=("$AQUI"/parches2/*.patch "$AQUI"/parches3/*.patch); fi
elif [[ "$MODO" == *4 ]]; then
  # Cuarta tanda: solo parches, encima de la tercera instalada.
  LISTA=("$AQUI"/parches4/*.patch); NUEVOS_RUNTIME=(); NUEVOS_EDITOR=()
  [ $TANDA3 = 1 ] || { echo "Primero la tercera tanda: instalar.sh instalar3"; exit 1; }
  ! grep -q "heldAlwaysVisible" "$A/Scripts/Mission/NpcAnimator.cs" || { echo "La cuarta tanda ya está instalada"; exit 1; }
else
  for f in "${FBX[@]}"; do
    [ -f "$FBX_ORIGEN/$f.fbx" ] || { echo "Falta $FBX_ORIGEN/$f.fbx"; exit 1; }
    [ ! -e "$A/Art/Models/$f.fbx" ] || { echo "Ya existe Assets/_Project/Art/Models/$f.fbx: no instalo encima"; exit 1; }
  done
  for f in "${NUEVOS_RUNTIME[@]}" "${NUEVOS_EDITOR[@]}"; do
    [ ! -e "$A/$f" ] || { echo "Ya existe Assets/_Project/$f: no instalo encima"; exit 1; }
  done
fi

mkdir -p "$TMP/parcheados"
# En orden y encadenados: un archivo con parches en dos tandas recibe el segundo encima del primero.
for p in "${LISTA[@]}"; do
  destino=$(sed -n 's#^+++ b/##p' "$p" | head -1)
  copia=$TMP/parcheados/$(basename "$destino")
  [ -f "$copia" ] || cp "$RAIZ/$destino" "$copia"
  patch -s --no-backup-if-mismatch "$copia" < "$p" \
    || { echo "No aplica $(basename "$(dirname "$p")")/$(basename "$p") sobre $destino tal como está ahora"; exit 1; }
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
if grep -E "NpcAnimator|NpcImport|CortezaAnimator|SandboxBuilder\.Personajes|personajes_[0-9]" "$C/salida.txt" | grep -q "warning CS"; then
  echo "Hay avisos en los archivos de esta tarea: no instalo nada"; exit 1
fi
echo "Comprobado: los parches aplican sobre el proyecto actual y todo compila."
case "$MODO" in comprobar|comprobar2|comprobar3|comprobar4) exit 0 ;; esac
if [ "$MODO" = instalar4 ]; then
  for p in "${LISTA[@]}"; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
  echo "Instalada la cuarta tanda. Compilación de comprobación dentro del proyecto:"
  "$RAIZ/tools/region/compila.sh" personajes4
  exit
fi
if [ "$MODO" = instalar2 ]; then
  # Cada archivo entra entero y en un orden que siempre compila: datos del diálogo, NpcAnimator, ScriptedWalk y los de Editor.
  for p in "${LISTA[@]}"; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
  echo "Instalada la segunda tanda. Compilación de comprobación dentro del proyecto:"
  "$RAIZ/tools/region/compila.sh" personajes2
  exit
fi
if [ "$MODO" = instalar3 ]; then
  # CortezaAnimator.cs solo usa lo público de Corteza.cs: compila solo. Después, NpcAnimator, CharacterImport, NpcImport,
  # SandboxBuilder.Personajes (usa CortezaAnimator), P04 (usa Personajes) y Valdara.
  for f in "${NUEVOS_RUNTIME[@]}"; do cp "$NUEVOS/Assets/_Project/$f" "$NUEVOS/Assets/_Project/$f.meta" "$A/$(dirname "$f")/"; done
  for p in "${LISTA[@]}"; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
  echo "Instalada la tercera tanda. Compilación de comprobación dentro del proyecto:"
  "$RAIZ/tools/region/compila.sh" personajes3
  exit
fi

for f in "${FBX[@]}"; do cp "$FBX_ORIGEN/$f.fbx" "$A/Art/Models/$f.fbx"; done
for p in "$AQUI"/parches/0[1-2]-*.patch; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
for f in "${NUEVOS_RUNTIME[@]}"; do cp "$AQUI/nuevos/Assets/_Project/$f" "$AQUI/nuevos/Assets/_Project/$f.meta" "$A/$(dirname "$f")/"; done
patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$AQUI"/parches/03-*.patch
patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$AQUI"/parches/04-*.patch
for f in "${NUEVOS_EDITOR[@]}"; do cp "$AQUI/nuevos/Assets/_Project/$f" "$AQUI/nuevos/Assets/_Project/$f.meta" "$A/$(dirname "$f")/"; done
for p in "$AQUI"/parches/0[5-9]-*.patch; do patch -p1 -s --no-backup-if-mismatch -d "$RAIZ" < "$p"; done
echo "Instalado. Compilación de comprobación dentro del proyecto:"
"$RAIZ/tools/region/compila.sh" personajes
