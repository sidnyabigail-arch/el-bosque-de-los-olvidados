#!/usr/bin/env bash
# Uso: album.sh <etiqueta> [--region valdara] [--fases tarde,noche,amanecer] [--puntos a,b,c] [--tam 1920x1080]
#                [--sin-efectos | --con-efectos]
#
# Álbum de capturas del plan «Luz viva» (contrato 3): todas las comparaciones antes/después y todas las revisiones usan
# los mismos puntos de vista (tools/luz/puntos/<región>.tsv) y las mismas fases.
#   - En Play lleva al gato a cada punto, pone la fase, espera a que se asiente, mide el tiempo de fotograma y guarda lo
#     que enseña la ventana Game: lo que ve el jugador, con posprocesado, las features del renderer y la interfaz.
#   - Deja Art/Luz/album/<región>/<etiqueta>/<punto>_<fase>.jpg, una hoja de contacto por fase (hoja_<fase>.jpg) y
#     tiempos.txt (con tiempos.tsv al lado): mediana y percentil 95 del tiempo de fotograma, llamadas de dibujo y
#     triángulos de cada toma, y la resolución real a la que se midió.
#   - Solo Valdara tiene fases (tarde, noche, amanecer). En las demás regiones se captura la luz que tienen: fase «unica».
#   - Si no cabe en una toma de Play (menos de 5 min), lo parte en varias y suelta el cerrojo entre ellas.
#   - Volver a lanzarlo con la misma etiqueta rehace las tomas pedidas y conserva las demás.
#   - --sin-efectos apaga en Play los reflejos, la vida y el clima de la etapa 1 (ReflectionSurface.Quality = Off,
#     VidaAmbiental.Activada = false, ClimaRegional.Activo = false); --con-efectos los pone en alto. Al salir, como estaban.
# Reglas del Editor compartido, partidas y preferencias: lib.sh. Nunca guarda escenas.
#
# Ejemplos:
#   tools/luz/album.sh 00-base                                  # Valdara, las tres fases, todos los puntos
#   tools/luz/album.sh 00-base --region pantano                 # una región de Codex: solo abre y captura
#   tools/luz/album.sh v1-haces --fases tarde,amanecer --puntos claro_mojon,plaza
source "$(dirname "$0")/lib.sh"

etiqueta=${1:?Uso: album.sh <etiqueta> [--region valdara] [--fases tarde,noche,amanecer] [--puntos a,b,c] [--tam 1920x1080]}
shift
[[ "$etiqueta" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "La etiqueta solo lleva letras, cifras, punto, guion y guion bajo"; exit 2; }
region=valdara; fases=""; puntos=""
while [ $# -gt 0 ]; do
  case "$1" in
    --region) region=$2; shift 2 ;;
    --fases) fases=$2; shift 2 ;;
    --puntos) puntos=$2; shift 2 ;;
    --tam) LUZ_W=${2%x*}; LUZ_H=${2#*x}; shift 2 ;;
    --sin-efectos) LUZ_EFECTOS=off; shift ;;
    --con-efectos) LUZ_EFECTOS=on; shift ;;
    *) echo "No entiendo «$1»"; exit 2 ;;
  esac
done
region_valida "$region" || exit 2
[ -n "$fases" ] || fases=$(fases_region "$region")
if [ "$region" != valdara ] && [ "$fases" != unica ]; then
  echo "Aviso: $region no tiene fases del día; capturo la luz que tiene (fase «unica»)."
  fases=unica
fi
for f in ${fases//,/ }; do
  case "$f" in tarde|noche|amanecer|unica) ;; *) echo "Fase desconocida «$f» (tarde, noche, amanecer; unica fuera de Valdara)"; exit 2 ;; esac
done

DEST="$ALBUM/$region/$etiqueta"
TRAB="$LUZ_TMP/album_${region}_${etiqueta}_$$"
mkdir -p "$DEST" "$TRAB"
pend="$TRAB/pendientes.txt"
: > "$pend"
while IFS='|' read -r n x z g a m; do
  for f in ${fases//,/ }; do echo "$n|$x|$z|$g|$a|$m|$f|${n}_$f" >> "$pend"; done
done < <(puntos_region "$region" "$puntos")
total=$(wc -l < "$pend")
[ "$total" -gt 0 ] || { echo "No hay tomas que hacer"; exit 2; }
echo "Álbum «$etiqueta» de $region ($(escena_region "$region")): $total tomas, fases $fases, ventana ${LUZ_W}×${LUZ_H}, efectos ${LUZ_EFECTOS:-como estén}"

: > "$TRAB/hechas.tsv"
ronda=0; fallos=0; esperas=0
while [ -s "$pend" ]; do
  ronda=$((ronda + 1))
  cap="$TRAB/toma_$ronda"
  luz_log "Toma $ronda: $(wc -l < "$pend") tomas pendientes"
  toma "$region" "$pend" "$cap" "$LUZ_MUESTRAS" 1 0 0
  rc=$?
  hechas=0
  if [ -f "$cap/resultados.tsv" ]; then
    while IFS=$'\t' read -r archivo _; do
      [ -n "$archivo" ] || continue
      if [ -f "$cap/$archivo.png" ]; then
        magick "$cap/$archivo.png" -quality 90 "$DEST/$archivo.jpg" && rm -f "$cap/$archivo.png"
      fi
      hechas=$((hechas + 1))
    done < "$cap/resultados.tsv"
    cat "$cap/resultados.tsv" >> "$TRAB/hechas.tsv"
    awk -F'|' 'NR == FNR { h[$1] = 1; next } !($8 in h)' <(cut -f1 "$cap/resultados.tsv") "$pend" > "$pend.n" && mv "$pend.n" "$pend"
  fi
  if [ "$hechas" -eq 0 ]; then
    if [ "$rc" = 3 ]; then
      esperas=$((esperas + 1))
      [ $((esperas * 60)) -ge "$LUZ_ESPERA" ] && { echo "El Editor sigue ocupado (Play del usuario o escena sin guardar) tras $((esperas)) min: lo dejo."; break; }
      luz_log "Espero 60 s y lo vuelvo a pedir"; sleep 60; continue
    fi
    fallos=$((fallos + 1))
    [ "$fallos" -ge 2 ] && { echo "Dos tomas seguidas sin capturas: lo dejo. Mira el registro de arriba."; break; }
    sleep 20
  else
    fallos=0
  fi
  [ -s "$pend" ] && { luz_log "Quedan $(wc -l < "$pend") tomas: otra toma (el cerrojo queda libre entre medias)"; sleep 5; }
done

# tiempos.tsv: lo de esta vez más lo de antes que no se ha rehecho.
tsv="$DEST/tiempos.tsv"
{
  echo "$COLUMNAS"
  [ -f "$tsv" ] && awk -F'\t' 'NR == FNR { h[$1] = 1; next } FNR > 1 && !($1 in h)' "$TRAB/hechas.tsv" "$tsv"
  cat "$TRAB/hechas.tsv"
} > "$tsv.n" && mv "$tsv.n" "$tsv"

# Orden de los puntos y las fases para la tabla y las hojas.
orden=$(puntos_region "$region" "" | cut -d'|' -f1)
commit=$(git -C "$RAIZ" rev-parse --short HEAD 2>/dev/null)
sucio=$(git -C "$RAIZ" status --porcelain 2>/dev/null | wc -l)
resoluciones=$(awk -F'\t' 'NR > 1 { print $13 }' "$tsv" | sort -u | tr '\n' ' ')
{
  echo "Álbum «$etiqueta» · $region ($(escena_region "$region")) · $(date '+%Y-%m-%d %H:%M')"
  echo "Play dentro del Editor (Unity $(awk '/m_EditorVersion:/{print $2}' "$PROYECTO/ProjectSettings/ProjectVersion.txt"), OpenGLCore). Ventana Game pedida ${LUZ_W}×${LUZ_H}, sin VSync."
  echo "Resolución real de las tomas: ${resoluciones:-?}"
  [ "$(echo $resoluciones)" = "${LUZ_W}x${LUZ_H}" ] || echo "ATENCIÓN: alguna toma NO se midió a ${LUZ_W}×${LUZ_H} (columna resolucion)."
  echo "Código: commit $commit, $sucio archivos con cambios sin commit."
  case "$LUZ_EFECTOS" in off) echo "Efectos de la etapa 1 (reflejos, vida, clima): APAGADOS (--sin-efectos)." ;; on) echo "Efectos de la etapa 1 (reflejos, vida, clima): encendidos en alto (--con-efectos)." ;; *) echo "Efectos de la etapa 1: como estuvieran en el Editor." ;; esac
  echo "Fotograma: mediana y p95 de Time.unscaledDeltaTime en onBeforeRender, $LUZ_MUESTRAS fotogramas por toma, sin los"
  echo "fotogramas que se comen los script eval (validos / descartados). Llamadas y triángulos: mediana de UnityStats."
  echo
  {
    echo "punto	fase	modo	mediana_ms	p95_ms	max_ms	validos	desc.	llamadas	triangulos	setpass	resolucion	nota"
    for p in $orden; do
      for f in tarde noche amanecer unica; do
        awk -F'\t' -v a="${p}_$f" 'NR > 1 && $1 == a { n = $16; if (n == "") n = "-"; print $2"\t"$3"\t"$4"\t"$5"\t"$6"\t"$7"\t"$8"\t"$9"\t"$10"\t"$11"\t"$12"\t"$13"\t"n }' "$tsv"
      done
    done
  } | column -t -s $'\t'
} > "$DEST/tiempos.txt"

# Hojas de contacto: una por fase (también las de fases de otras veces), los puntos en el orden del archivo, con rótulo.
for f in tarde noche amanecer unica; do
  args=()
  for p in $orden; do
    img="$DEST/${p}_$f.jpg"
    [ -f "$img" ] || continue
    ms=$(awk -F'\t' -v a="${p}_$f" 'NR > 1 && $1 == a { print $4" · "$5" ms" }' "$tsv")
    args+=(-label "$p · ${ms:-sin medida}" "$img")
  done
  [ ${#args[@]} -gt 0 ] || continue
  magick montage "${args[@]}" -tile 3x -geometry '640x360+6+6' -background '#1c1c22' -fill '#e8e8e8' -pointsize 20 \
    -quality 88 "$DEST/hoja_$f.jpg"
done

faltan=$(wc -l < "$pend")
echo
cat "$DEST/tiempos.txt"
echo
echo "Capturas: ${DEST#"$RAIZ"/}/ ($(ls "$DEST"/*_*.jpg 2>/dev/null | grep -vc '/hoja_') imágenes; hojas: $(cd "$DEST" && ls hoja_*.jpg 2>/dev/null | tr '\n' ' '))"
[ "$faltan" -gt 0 ] && { echo "FALTAN $faltan tomas: $(cut -d'|' -f8 "$pend" | tr '\n' ' ')"; exit 1; }
exit 0
