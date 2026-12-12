#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd -P)
repo=$(realpath -- "$base/../..")
project=$(realpath -- "$repo/ElBosque")
[[ $# -eq 0 ]] || { echo 'Uso: tools/campana/relojero.sh' >&2; exit 2; }
lock="$project/Library/region-unity.lock"
if ! [[ /proc/$$/fd/9 -ef "$lock" ]]; then exec 9>>"$lock"; fi
flock -n 9 || { echo 'Editor ocupado' >&2; exit 1; }
seed="$repo/Art/AldeaSumergida/expedicion/revision-2026-12-10/reloj-ssd-211017/reloj/ultima-partida.json"
run=$(mktemp -d "${TMPDIR:-/tmp}/aldea-relojero-XXXXXXXX")
run=$(realpath -- "$run")
cp -- "$seed" "$run/semilla.json"
cmp -- "$seed" "$run/semilla.json"
python3 - "$base/relojero.cs" "$run" <<'PY'
from pathlib import Path
import json,sys
src,run=map(Path,sys.argv[1:])
s=src.read_text()
token='"__TOMA_RELOJERO__"'
assert s.count(token)==1
(run/'arrancar.cs').write_text(s.replace(token,json.dumps(str(run),ensure_ascii=False)))
PY
echo "$run/recorrido.txt"
unity command script eval --project-path "$project" --caller plugin --skill unity-cli --file "$run/arrancar.cs" 9>&-
for ((i=0;i<200;i++)); do
    if [[ -f "$run/recorrido.txt" ]]; then
        if rg -q '^FALLO ·' "$run/recorrido.txt"; then tail -8 "$run/recorrido.txt"; exit 1; fi
        if rg -q '^FIN ·' "$run/recorrido.txt"; then tail -8 "$run/recorrido.txt"; exit 0; fi
    fi
    sleep 1
done
echo 'Tiempo agotado' >&2
exit 1
