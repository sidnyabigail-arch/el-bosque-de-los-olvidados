#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd -P)
project=$(realpath -- "$base/../../ElBosque")
ensayo=retablo_nara
semilla=nara-firma-despedida
segunda="$base/semillas/nara-dos-tazas.json"
[[ $# -le 1 ]] || { echo "Uso: $ensayo.sh [antes|despues]" >&2; exit 2; }
seed="$base/semillas/$semilla.json"
mode=${1:-despues}
[[ $mode == antes || $mode == despues ]] || { echo 'Uso: ensayo.sh [antes|despues]' >&2; exit 2; }
lock="$project/Library/region-unity.lock"
if ! [[ /proc/$$/fd/9 -ef "$lock" ]]; then exec 9>>"$lock"; fi
flock -n 9 || { echo 'Editor ocupado' >&2; exit 1; }
run=$(mktemp -d "${TMPDIR:-/tmp}/$ensayo-$mode-XXXXXXXX")
run=$(realpath -- "$run")
cp "$seed" "$run/entrada.json"
cmp "$seed" "$run/entrada.json"
cp "$segunda" "$run/banco.json"
cmp "$segunda" "$run/banco.json"
python3 - "$base/$ensayo.cs" "$run" "$mode" <<'PY'
import sys,json,pathlib
p,out,mode=sys.argv[1:]
text=pathlib.Path(p).read_text()
for token,value in [('__TOMA_CUMBRES__',out),('__MODO_CUMBRES__',mode)]:
 assert text.count(token)==1
 text=text.replace('"'+token+'"',json.dumps(value))
(pathlib.Path(out)/'arrancar.cs').write_text(text)
PY
echo "$run/recorrido.txt"
unity command script eval --project-path "$project" --caller plugin --skill unity-cli --file "$run/arrancar.cs" 9>&-
for ((i=0;i<210;i++)); do
 if [[ -s $run/recorrido.txt ]]; then
  if rg -q '^FALLO ·' "$run/recorrido.txt"; then tail -8 "$run/recorrido.txt"; exit 1; fi
  if rg -q '^FIN ·' "$run/recorrido.txt"; then cmp "$run/entrada.json" "$seed"; cmp "$run/banco.json" "$segunda"; tail -7 "$run/recorrido.txt"; exit 0; fi
 fi
 sleep 1
done
echo "Tiempo agotado. Ver $run/recorrido.txt." >&2; exit 1
