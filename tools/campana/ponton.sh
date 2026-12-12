#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd -P)
repo=$(realpath -- "$base/../..")
project=$(realpath -- "$repo/ElBosque")
[[ $# -eq 0 ]] || { echo 'Uso: tools/campana/ponton.sh' >&2; exit 2; }
lock="$project/Library/region-unity.lock"
if ! [[ /proc/$$/fd/9 -ef "$lock" ]]; then exec 9>>"$lock"; fi
flock -n 9 || { echo 'Editor ocupado' >&2; exit 1; }
seed="$repo/Art/AldeaSumergida/expedicion/revision-2026-12-12/ponton/muelle-dos-cabos.json"
run=$(mktemp -d "${TMPDIR:-/tmp}/aldea-ponton-XXXXXXXX")
run=$(realpath -- "$run")
cp -- "$seed" "$run/entrada.json"
cmp -- "$seed" "$run/entrada.json"
python3 - "$base/ponton.cs" "$run" <<'PY'
from pathlib import Path
import json,sys
src,run=map(Path,sys.argv[1:])
s=src.read_text()
token='"__TOMA_PONTON__"'
assert s.count(token)==1
(run/'arrancar.cs').write_text(s.replace(token,json.dumps(str(run),ensure_ascii=False)))
PY
echo "Informe en $run"
unity command script eval --project-path "$project" --caller plugin --skill unity-cli --file "$run/arrancar.cs" 9>&-
for ((i=0;i<125;i++)); do
    if [[ -s "$run/resultado.txt" ]]; then
        cat "$run/resultado.txt"
        cmp "$seed" "$run/entrada.json"
        test "$(head -n 1 "$run/resultado.txt")" = OK
        exit
    fi
    sleep 1
done
echo "Sin resultado del Editor. Consultar $run." >&2
exit 1
