#!/usr/bin/env bash
# Rehace parches/ a partir de base/ (los archivos del proyecto tal como estaban al empezar esta tarea) y fuente/ (los mismos,
# editados). Cada parche lleva la ruta desde la raíz del repositorio, como los de tools/pendiente/corteza.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$AQUI/parches"
rm -f "$AQUI"/parches/*.patch
n=0
while IFS= read -r f; do
  rel=${f#"$AQUI/base/"}
  [ -f "$AQUI/fuente/$rel" ] || { echo "Falta fuente/$rel"; exit 1; }
  cmp -s "$AQUI/base/$rel" "$AQUI/fuente/$rel" && continue
  n=$((n + 1))
  out=$(printf '%s/parches/%02d-%s.patch' "$AQUI" "$n" "$(basename "$rel" .cs)")
  diff -u --label "a/ElBosque/Assets/_Project/$rel" --label "b/ElBosque/Assets/_Project/$rel" "$AQUI/base/$rel" "$AQUI/fuente/$rel" > "$out" || true
done < <(find "$AQUI/base" -type f -name '*.cs' | sort)
echo "$n parches"
