#!/usr/bin/env bash
# Rehace parches/ como la diferencia entre base/ (los archivos del proyecto antes de esta tarea) y fuente/ (cómo quedan).
# Un parche por archivo, con rutas desde la raíz del repositorio (patch -p1 -d <raíz>).
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$AQUI/parches"
rm -f "$AQUI"/parches/*.patch
n=0
while IFS= read -r f; do
  r=${f#"$AQUI/fuente/"}
  [ -f "$AQUI/base/$r" ] || { echo "Falta base/$r"; exit 1; }
  cmp -s "$AQUI/base/$r" "$f" && continue
  n=$((n + 1))
  out=$(printf "%s/parches/%02d-%s.patch" "$AQUI" "$n" "$(basename "$r" .cs)")
  diff -u --label "a/ElBosque/Assets/_Project/$r" --label "b/ElBosque/Assets/_Project/$r" "$AQUI/base/$r" "$f" > "$out" || true
done < <(find "$AQUI/fuente" -type f -name '*.cs' | sort)
ls "$AQUI/parches"
