#!/usr/bin/env bash
# Uso: cortezas_porche.sh fijo|continuo|angulos [combate], con una sesión de prueba en Inicio, en Play.
set -euo pipefail
tools_dir=$(cd -- "$(dirname -- "$0")" && pwd -P)
repo=$(realpath -- "$tools_dir/../..")
project=$(realpath -- "$repo/ElBosque")
usage() { echo 'Uso: cortezas_porche.sh fijo | continuo | angulos [combate]' >&2; }
[[ $# -ge 1 && $# -le 2 ]] || { usage; exit 2; }
mode=$1
entry=${2:-}
[[ -z "$entry" || ( "$mode" == angulos && "$entry" == combate ) ]] || { usage; exit 2; }
case "$mode" in
    fijo|continuo) seed="$repo/Art/Valdara/jugabilidad/defensa-porche/revision-2026-12-12/antes-del-combate.json" ;;
    angulos) seed="$repo/Art/Valdara/jugabilidad/cobertizo/revision-2026-12-12/despertar.json" ;;
    *) usage; exit 2 ;;
esac
if [[ "$entry" == combate ]]; then seed="$repo/Art/Valdara/jugabilidad/defensa-porche/revision-2026-12-12/antes-del-combate.json"; fi
lock="$project/Library/region-unity.lock"
if ! [[ /proc/$$/fd/9 -ef "$lock" ]]; then exec 9>>"$lock"; fi
flock -n 9 || { echo 'El Editor está reservado por otro turno.' >&2; exit 1; }
run=$(mktemp -d "${TMPDIR:-/tmp}/cortezas-porche-XXXXXXXX")
run=$(realpath -- "$run")
cp -- "$seed" "$run/semilla.json"
cmp -- "$seed" "$run/semilla.json"
template="$tools_dir/cortezas_porche.cs"
if [[ "$mode" == continuo ]]; then template="$tools_dir/combate_porche.cs"; fi
python3 - "$template" "$run" "$mode" "$entry" <<'PY'
import hashlib, json, sys
from pathlib import Path
template, run = map(Path, sys.argv[1:3])
mode = sys.argv[3]
data = (run / "semilla.json").read_bytes()
# «Antes del combate» archivado con el acta de la toma LIYjSG0x.
if mode == "continuo" and hashlib.sha256(data).hexdigest() != "27859dc9b5cb2afd22df93a8d19b8a1fc623f55456a3f4dc1aed1e3164df8cd6":
    raise SystemExit("La semilla continua difiere del guardado verificado del porche.")
seed = json.loads(data)
flags = set(seed["flags"])
stage = dict(zip(seed["valueKeys"],seed["values"])).get("noche/paso")
if seed["scene"] != "Valdara" or "amanecer" in flags or "valdara.encuentro_noche" in seed["consumed"]:
    raise SystemExit("Escena o encuentro incompatibles")
if mode in ("fijo","continuo") or sys.argv[4] == "combate":
    if stage != 3 or "noche_combate" not in flags:
        raise SystemExit("Falta el combate pendiente")
    if mode == "fijo":
        (run / "fijo").touch()
elif stage != 1 or "pip_urgente" not in flags or "pip_llamada_atendida" in flags:
    raise SystemExit("Falta el despertar anterior a la escolta")
source = template.read_text()
token = '"__TOMA_PRIVADA_CORTEZAS__"'
if source.count(token) != 1:
    raise SystemExit("Falta el destino de la toma en la plantilla")
(run / "arrancar.cs").write_text(source.replace(token,json.dumps(str(run),ensure_ascii=False)))
PY
printf 'Toma privada %s\n' "$run"
printf 'Modo %s · copia de %s\n' "$mode" "$seed" > "$run/recorrido.txt"
unity command script eval --project-path "$project" --caller plugin --skill unity-cli --file "$run/arrancar.cs" 9>&-
for ((i=0;i<300;i++)); do
    if rg -q '^FALLO ·' "$run/recorrido.txt"; then tail -8 "$run/recorrido.txt"; exit 1; fi
    if rg -q '^FIN ·' "$run/recorrido.txt"; then tail -8 "$run/recorrido.txt"; exit 0; fi
    sleep 1
done
echo "Tiempo agotado. Consulta $run/recorrido.txt." >&2
exit 1
