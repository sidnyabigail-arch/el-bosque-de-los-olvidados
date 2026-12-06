#!/usr/bin/env bash
# Uso: resumen.sh <etiquetaA> [<etiquetaB>] [--salida Art/Luz/album/BASE.md]
# Tabla en Markdown con las cifras de los álbumes (tiempos.tsv de album.sh) de las siete regiones: por toma, mediana y
# p95 del tiempo de fotograma, llamadas de dibujo y triángulos; con B, también las de B y la diferencia de mediana. Más un
# resumen por región (medianas de las tomas). No usa Unity.
source "$(dirname "$0")/lib.sh"
a=${1:?Uso: resumen.sh <etiquetaA> [<etiquetaB>] [--salida ruta.md]}; shift
b=""; [ $# -gt 0 ] && [[ "$1" != --* ]] && { b=$1; shift; }
salida="$ALBUM/BASE.md"
while [ $# -gt 0 ]; do case "$1" in --salida) salida=$2; shift 2 ;; *) echo "No entiendo «$1»"; exit 2 ;; esac; done

col(){ awk -F'\t' -v k="$2" -v c="$3" 'NR > 1 && $1 == k { print $c; exit }' "$1" 2>/dev/null; }
mediana(){ sort -n | awk '{ v[NR] = $1 } END { if (NR == 0) print "-"; else if (NR % 2) print v[(NR + 1) / 2]; else printf "%.2f\n", (v[NR / 2] + v[NR / 2 + 1]) / 2 }'; }
{
  echo "# Cifras de partida del plan «Luz viva»"
  echo
  echo "Álbum \`$a\`${b:+ frente a \`$b\`}. Generado por \`tools/luz/resumen.sh\` el $(date '+%Y-%m-%d %H:%M') a partir de"
  echo "\`Art/Luz/album/<región>/<etiqueta>/tiempos.tsv\` (\`tools/luz/album.sh\`). Cómo se mide: cabecera de cada \`tiempos.txt\`."
  echo
  echo "## Resumen por región (mediana de las tomas)"
  echo
  if [ -n "$b" ]; then
    echo "| Región | Tomas | ms mediana $a | ms p95 $a | ms mediana $b | ms p95 $b | llamadas $a | llamadas $b | triángulos $a | triángulos $b | resolución |"
    echo "|---|---|---|---|---|---|---|---|---|---|---|"
  else
    echo "| Región | Tomas | ms mediana | ms p95 | llamadas | triángulos | resolución |"
    echo "|---|---|---|---|---|---|---|"
  fi
  for r in $REGIONES; do
    ta="$ALBUM/$r/$a/tiempos.tsv"; tb="$ALBUM/$r/$b/tiempos.tsv"
    [ -f "$ta" ] || { echo "| $r | sin álbum | | | | | |"; continue; }
    n=$(awk 'NR > 1' "$ta" | wc -l)
    res=$(awk -F'\t' 'NR > 1 { print $13 }' "$ta" | sort -u | tr '\n' ' ')
    m(){ [ -f "$1" ] && awk -F'\t' -v c="$2" 'NR > 1 && $c != "-" { print $c }' "$1" | mediana || echo "-"; }
    if [ -n "$b" ]; then
      echo "| $r | $n | $(m "$ta" 5) | $(m "$ta" 6) | $(m "$tb" 5) | $(m "$tb" 6) | $(m "$ta" 10) | $(m "$tb" 10) | $(m "$ta" 11) | $(m "$tb" 11) | $res |"
    else
      echo "| $r | $n | $(m "$ta" 5) | $(m "$ta" 6) | $(m "$ta" 10) | $(m "$ta" 11) | $res |"
    fi
  done
  echo
  echo "## Por toma"
  for r in $REGIONES; do
    ta="$ALBUM/$r/$a/tiempos.tsv"; tb="$ALBUM/$r/$b/tiempos.tsv"
    [ -f "$ta" ] || continue
    echo
    echo "### $r ($(escena_region "$r"))"
    echo
    if [ -n "$b" ]; then
      echo "| Toma | Modo | ms med. $a | p95 | ms med. $b | p95 | Δ med. | llamadas $a → $b | triángulos $a → $b | Nota |"
      echo "|---|---|---|---|---|---|---|---|---|---|"
    else
      echo "| Toma | Modo | ms mediana | ms p95 | llamadas | triángulos | Nota |"
      echo "|---|---|---|---|---|---|---|"
    fi
    for k in $(awk -F'\t' 'NR > 1 { print $1 }' "$ta"); do
      if [ -n "$b" ]; then
        ma=$(col "$ta" "$k" 5); mb=$(col "$tb" "$k" 5)
        d=$(awk -v x="$ma" -v y="$mb" 'BEGIN { if (x == "" || y == "" || x == "-" || y == "-") print "-"; else printf "%+.2f", y - x }')
        echo "| $k | $(col "$ta" "$k" 4) | $ma | $(col "$ta" "$k" 6) | ${mb:--} | $(col "$tb" "$k" 6) | $d | $(col "$ta" "$k" 10) → $(col "$tb" "$k" 10) | $(col "$ta" "$k" 11) → $(col "$tb" "$k" 11) | $(col "$ta" "$k" 16) $(col "$tb" "$k" 16) |"
      else
        echo "| $k | $(col "$ta" "$k" 4) | $(col "$ta" "$k" 5) | $(col "$ta" "$k" 6) | $(col "$ta" "$k" 10) | $(col "$ta" "$k" 11) | $(col "$ta" "$k" 16) |"
      fi
    done
  done
} > "$salida"
echo "Escrito ${salida#"$RAIZ"/}"
