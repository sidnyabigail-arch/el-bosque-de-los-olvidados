#!/usr/bin/env bash
# comprueba_cs.sh <dll> <guion.cs>...: compila FUERA de Unity los trozos de C# que la prueba manda a «unity command script eval»
# (registrador.cs y jugador.cs), envueltos en un método, contra las referencias del Editor y las DLL de la tanda (<dll>: la
# carpeta dll/ que deja «instalar.sh comprobar»). Así un error de tecleo no gasta un turno de Unity. Imprime los errores; 0 = bien.
set -u
DLL=$(realpath "$1"); shift
ARCHIVOS=(); for f in "$@"; do ARCHIVOS+=("$(realpath "$f")"); done
cd /home/usuario/Projects/Game/ElBosque
V=$(awk '/m_EditorVersion:/{print $2}' ProjectSettings/ProjectVersion.txt)
U=${UNITY_DATA:-$HOME/Unity/Hub/Editor/$V/Editor/Data}
CSC=$(find "$U/DotNetSdk" -name csc.dll 2>/dev/null | head -1)
D=$(ls -d Library/Bee/artifacts/*.dag | head -1)
T=$(mktemp -d -p "${ELBOSQUE_TMP:-/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/corteza/tmp}")
grep -E '^-r:' "$D/ElBosque.Editor.rsp" | grep -v 'ElBosque.Runtime' > "$T/refs.rsp"
echo "-r:\"$DLL/ElBosque.Runtime.dll\"" >> "$T/refs.rsp"
echo "-r:\"$DLL/ElBosque.Editor.dll\"" >> "$T/refs.rsp"
fallos=0
for f in "${ARCHIVOS[@]}"; do
  { echo "public static class Prueba { public static object Codigo() {"; sed -e 's/__DIR__/\/tmp/' -e 's/__TAG__/t/' -e 's/__MODO__/esquiva/' "$f"; echo "} }"; } > "$T/$(basename "$f")"
  out=$("$U/DotNetSdk/dotnet" "$CSC" -nologo -nowarn:CS0219,CS0168 -langversion:9 -target:library -out:"$T/p.dll" @"$T/refs.rsp" "$T/$(basename "$f")" 2>&1 | grep -E "error CS" | sort -u)
  if [ -n "$out" ]; then echo "$(basename "$f"):"; echo "$out"; fallos=1; else echo "$(basename "$f"): compila"; fi
done
rm -rf "$T"
exit $fallos
