#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd -P)
exec bash "$base/ensayo_cumbres.sh" galeria_nara nara-firma-despedida "$@"
