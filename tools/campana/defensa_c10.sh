#!/usr/bin/env bash
# En una sesión de pruebas en Inicio, en Play, sin cargar una partida.
set -eu
tools_dir=$(cd -- "$(dirname -- "$0")" && pwd -P)
repo=$(realpath -- "$tools_dir/../..")
project=$(realpath -- "$repo/ElBosque")
lock="$project/Library/region-unity.lock"
if ! [[ /proc/$$/fd/9 -ef "$lock" ]]; then exec 9>>"$lock"; fi
flock -n 9 || { echo 'El Editor está reservado por otro turno.' >&2; exit 1; }
run=$(mktemp -d "${TMPDIR:-/tmp}/defensa-c10-XXXXXXXX")
run=$(realpath -- "$run")
seed="$repo/Art/Valdara/jugabilidad/regreso/revision-2026-12-11/campana-puentes-0013/puentes/ultima-partida.json"
cp -- "$seed" "$run/puentes.json"
cmp -- "$seed" "$run/puentes.json"
python3 - "$tools_dir/defensa_c10.cs.in" "$run" <<'PY'
import json, sys
from pathlib import Path
template, run = map(Path, sys.argv[1:])
(run / "arrancar.cs").write_text(template.read_text().replace("__TOMA_C10__",json.dumps(str(run),ensure_ascii=False)))
PY
echo "Toma privada: $run"
unity command script eval --project-path "$project" --caller plugin --skill unity-cli --file "$run/arrancar.cs" 9>&-
for ((i=0; i<240; i++)); do
    if [[ -s "$run/recorrido.txt" ]]; then
        if rg -q 'FALLO ·' "$run/recorrido.txt"; then tail -6 "$run/recorrido.txt"; exit 1; fi
        if rg -Fq 'OK · Pozo accesible y red persistente tras la carga' "$run/recorrido.txt"; then
            python3 - "$run/guardado.json" <<'PY'
import json, sys
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
flags={"valdara_brumo_pide_quedarse","valdara_red_sincronizada","valdara_pozo_estable"} | {
    f"valdara_casa_conducto_{i}" for i in range(2)} | {f"valdara_soporte_sector_{i}" for i in range(3)}
notes=dict(zip(d["placeNames"],d["placeNotes"]))
if d["scene"]!="Valdara" or flags-set(d["flags"]) or "el eco me pidió" not in notes.get("La petición del eco de Brumo",""):
    sys.exit("El guardado final no conserva el recorrido completo.")
PY
            echo 'C10 completado, incluido guardado y recarga en Valdara.'
            exit 0
        fi
    fi
    sleep 1
done
echo "Falta la confirmación tras la carga. Revisa $run y la consola del Editor." >&2
exit 1
