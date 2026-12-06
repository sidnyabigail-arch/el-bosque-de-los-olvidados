#!/usr/bin/env bash
# Genera la biblioteca de sonidos del juego en Art/Audio/juego/sonidos/ (ver LEEME.md).
# Uso: generar.sh <carpeta_de_trabajo> [solo_sintesis|solo_ambiente|solo_alarma]
#   <carpeta_de_trabajo>: la de bajar.sh; las fuentes se leen de <carpeta_de_trabajo>/wav/<id>.wav (fuentes.tsv).
#   Con «solo_sintesis» solo rehace los sintetizados (campanilla, red e interfaz) y no necesita fuentes.
#   Con «solo_ambiente» solo rehace los fondos de día y de noche, los grillos, las aves sueltas, los cacareos y el
#   aleteo sin reclamo; necesita Birdsong_mild_sunny_day, Birds_singing_in_garden, Bird_singing, Country_night_noise,
#   Hens_leaving_coop y Hanging_laundry.
#   Con «solo_alarma» solo rehace los reclamos de alarma (ave_alarma_*) a partir de sonidos/ave_frase_08 y _09: no
#   necesita fuentes (la carpeta de trabajo solo guarda los intermedios).
# Mono, 44,1 kHz, 16 bits. Efectos en WAV; ambientes en WAV mientras no pasen de ~2 MB (si no, OGG Vorbis).
# Cada sonido se recorta de silencios, lleva fundidos de 5 y 10 ms y se lleva a su nivel con «nivel»:
#   efectos, por la sonoridad momentánea máxima (LUFS, ventana de 400 ms); ambientes, por la integrada.
#   El pico nunca pasa de −1 dBFS. Los objetivos están junto a cada sonido y resumidos en LEEME.md.
# Nadie ha escuchado el resultado: los cortes se eligieron midiendo (envolventes, ataques y espectrogramas).
set -euo pipefail
TRABAJO=${1:?carpeta de trabajo (la de bajar.sh)}
MODO=${2:-todo}
FU="$TRABAJO/wav"
DIR=$(cd "$(dirname "$0")" && pwd)
OUT="$DIR/sonidos"
# Archivos intermedios: dentro de la carpeta de trabajo (fuera del repositorio), la misma en cada ejecución.
TW="$TRABAJO/intermedios"
mkdir -p "$OUT" "$TW"
F="ffmpeg -hide_banner -loglevel error -y"
W="-ac 1 -ar 44100 -c:a pcm_s16le"

# ---------------------------------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------------------------------

# fin <entrada> <salida.wav>: quita silencios del principio y del final (por debajo de −55 dB), funde 5 ms al
# entrar y 10 ms al salir.
fin(){
  local d
  $F -i "$1" -af "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.004,areverse,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.01,areverse" $W "$TW/fin.wav"
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$TW/fin.wav")
  $F -i "$TW/fin.wav" -af "afade=t=in:d=0.005,afade=t=out:st=$(awk -v d="$d" 'BEGIN{printf "%.4f", (d>0.02?d-0.01:0)}'):d=0.01" $W "$2"
}

# capas <salida.wav> <capa> [<capa>...]: mezcla tramos de grabaciones. Cada capa es
#   «fuente|inicio_s|duración_s|retraso_s|ganancia_dB|filtros» (los dos últimos, opcionales).
# Después pasa por «fin».
capas(){
  local out=$1; shift
  local args=() fc="" mix="" i=0 spec src ss du de ga fi
  for spec in "$@"; do
    IFS='|' read -r src ss du de ga fi <<< "$spec"
    args+=(-ss "$ss" -t "$du" -i "$FU/$src.wav")
    fc+="[$i]${fi:-anull},volume=${ga:-0}dB,adelay=$(awk -v d="${de:-0}" 'BEGIN{printf "%d", d*1000}'):all=1[c$i];"
    mix+="[c$i]"; i=$((i+1))
  done
  $F "${args[@]}" -filter_complex "${fc}${mix}amix=inputs=$i:duration=longest:normalize=0" $W "$TW/capas.wav"
  fin "$TW/capas.wav" "$out"
}

# tono <factor>: filtro que sube (>1) o baja (<1) el tono acortando o alargando a la vez, como una cinta.
tono(){ awk -v r="$1" 'BEGIN{printf "asetrate=%d,aresample=44100", 44100*r}'; }

# Sonoridad máxima momentánea (LUFS, ventanas de 400 ms), integrada (LUFS) y pico (dBFS) de un archivo.
mmax(){ ffmpeg -hide_banner -nostats -loglevel verbose -i "$1" -af apad=pad_dur=0.4,ebur128=framelog=verbose -f null - 2>&1 | awk 'match($0, /M: *-?[0-9.]+/){v=substr($0, RSTART+2, RLENGTH-2)+0; if (m=="" || v>m) m=v} END{print (m==""?-70:m)}'; }
ival(){ ffmpeg -hide_banner -nostats -i "$1" -af ebur128 -f null - 2>&1 | awk '/^ *I:/{v=$2} END{print v}'; }
pico(){ ffmpeg -hide_banner -i "$1" -af volumedetect -f null - 2>&1 | awk '/max_volume/{print $5}'; }

# nivel <archivo> <objetivo_LUFS> [m|i]: lleva la sonoridad máxima momentánea (m, efectos) o la integrada (i,
# ambientes) al objetivo, sin dejar que el pico pase de −1 dBFS. Reescribe el archivo.
# En los efectos, si el pico no deja llegar al objetivo (golpes y clics muy cortos), un limitador con anticipación
# recorta como mucho 8 dB de pico, sin ganancia automática; los ambientes solo se suben o bajan.
nivel(){
  local medida p g lim
  if [ "${3:-m}" = "i" ]; then medida=$(ival "$1"); else medida=$(mmax "$1"); fi
  p=$(pico "$1")
  lim=$([ "${3:-m}" = "i" ] && echo 0 || echo 8)
  g=$(awk -v m="$medida" -v t="$2" -v p="$p" -v l="$lim" 'BEGIN{g=t-m; if (p+g>-1+l) g=-1+l-p; printf "%.2f", g}')
  if awk -v p="$p" -v g="$g" 'BEGIN{exit !(p+g>-1)}'; then
    $F -i "$1" -af "volume=${g}dB,alimiter=limit=0.891:attack=1:release=40:level=false:latency=true,volume=-0.1dB" $W "$TW/nivel.wav"
  else
    $F -i "$1" -af "volume=${g}dB" $W "$TW/nivel.wav"
  fi
  mv "$TW/nivel.wav" "$1"
}

# efecto <nombre> <objetivo_LUFS_M> <capa> [<capa>...]: capas → fin → nivel, en sonidos/<nombre>.wav.
efecto(){ local n=$1 t=$2; shift 2; capas "$OUT/$n.wav" "$@"; nivel "$OUT/$n.wav" "$t"; }

# bucle <entrada> <salida> <segundos> [cruce=2]: deja <segundos> que enlazan el final con el principio: se toman
# segundos+cruce y el cruce final se funde (igual potencia) sobre el comienzo.
bucle(){
  local s=$3 c=${4:-2}
  $F -i "$1" -filter_complex "[0]atrim=0:$(awk -v s="$s" -v c="$c" 'BEGIN{print s+c}'),asetpts=PTS-STARTPTS,asplit[a][b];[a]atrim=0:$s,asetpts=PTS-STARTPTS,afade=t=in:d=$c:curve=qsin[cuerpo];[b]atrim=$s:$(awk -v s="$s" -v c="$c" 'BEGIN{print s+c}'),asetpts=PTS-STARTPTS,afade=t=out:d=$c:curve=qsin[cola];[cuerpo][cola]amix=inputs=2:duration=first:normalize=0" $W "$2"
}

# ambiente <nombre> <segundos> <objetivo_LUFS_I> <capa> [<capa>...]: mezcla segundos+2 de capas (sin recortar
# silencios), las enlaza en bucle y las lleva a su sonoridad integrada. Si pasa de ~2 MB, a OGG.
ambiente(){
  local n=$1 s=$2 t=$3 args=() fc="" mix="" i=0 spec src ss du de ga fi; shift 3
  for spec in "$@"; do
    IFS='|' read -r src ss du de ga fi <<< "$spec"
    args+=(-ss "$ss" -t "$du" -i "$FU/$src.wav")
    fc+="[$i]${fi:-anull},volume=${ga:-0}dB,adelay=$(awk -v d="${de:-0}" 'BEGIN{printf "%d", d*1000}'):all=1,apad[c$i];"
    mix+="[c$i]"; i=$((i+1))
  done
  $F "${args[@]}" -filter_complex "${fc}${mix}amix=inputs=$i:duration=longest:normalize=0,atrim=0:$(awk -v s="$s" 'BEGIN{print s+2}')" $W "$TW/amb.wav"
  bucle "$TW/amb.wav" "$OUT/$n.wav" "$s" 2
  nivel "$OUT/$n.wav" "$t" i
  if [ "$(stat -c %s "$OUT/$n.wav")" -gt 2000000 ]; then
    $F -i "$OUT/$n.wav" -c:a libvorbis -q:a 6 -ac 1 -ar 44100 "$OUT/$n.ogg" && rm -f "$OUT/$n.wav"
  fi
}

# fondo <nombre> <segundos> <LUFS_I> <semilla> <aire_dB> <hojas_dB>: aire y hojas, sin ningún suceso que se reconozca
# al repetirse. Aire: ruido marrón grave. Hojas: ruido rosa en banda media. Los dos suben y bajan despacio con ondas de
# periodos sin relación. No se usa la grabación de viento: filtrada deja dos tonos fijos (270 y 1800 Hz) que se oyen como
# un aullido. La semilla hace que cada fondo sea distinto y repetible.
fondo(){
  local n=$1 s=$2 t=$3 sem=$4 ad=$5 hd=$6 tot=$(( $2 + 2 ))
  $F -f lavfi -i "anoisesrc=d=$tot:c=brown:r=44100:a=0.7:seed=$sem" -f lavfi -i "anoisesrc=d=$tot:c=pink:r=44100:a=0.6:seed=$((sem+1))" -filter_complex \
    "[0]highpass=f=70,lowpass=f=420,aeval='val(0)*(0.72+0.18*sin(2*PI*t*0.07+$sem)+0.10*sin(2*PI*t*0.17+2*$sem))':c=same,volume=${ad}dB[v];[1]highpass=f=1000,lowpass=f=5200,aeval='val(0)*max(0.08,0.42+0.33*sin(2*PI*t*0.19+$sem)+0.25*sin(2*PI*t*0.41+2*$sem)-0.1*sin(2*PI*t*1.3+$sem))':c=same,volume=${hd}dB[h];[v][h]amix=inputs=2:duration=longest:normalize=0,atrim=0:$tot" $W "$TW/amb.wav"
  bucle "$TW/amb.wav" "$OUT/$n.wav" "$s" 2
  nivel "$OUT/$n.wav" "$t" i
}

# ave <nn> <fuente> <inicio_s> <duración_s>: una frase suelta de pájaro, sin el fondo de la grabación.
ave(){
  efecto "ave_frase_$1" -24 "$2|$3|$4|0|0|highpass=f=1700:p=2,highpass=f=1700:p=2,lowpass=f=11000,afade=t=in:d=0.02,afade=t=out:st=$(awk -v d="$4" 'BEGIN{printf "%.3f", d-0.05}'):d=0.05"
}

# Reclamo de alarma («tsip») de un pájaro que sale volando (ave_alarma, 2026-11-27): suena con el aleteo y solo de día.
# Sale de las frases ya hechas (sonidos/ave_frase_08 y _09), no de las grabaciones: así se rehace sin bajar nada.
#   08: notas cortas que bajan de 5,2 a 3,2 kHz en ~55 ms (empiezan a 0,115, 0,265, 0,405, 0,555, 0,705 y 0,855 s);
#       subidas ×1,5 quedan en 7,8 → 4,8 kHz y ~37 ms: un «tsip».
#   09: silbido fino que baja de 10,3 a 9,4 kHz en los primeros 0,08 s; bajado ×0,85: «tsii» de 8,8 → 8 kHz.
# Banda 2,4–7 kHz (antes del cambio de tono) para quitar el fondo que queda entre las notas.
alarmas(){
  local FU="$OUT" b="highpass=f=2400:p=2,highpass=f=2400:p=2,lowpass=f=7000:p=2"
  efecto ave_alarma_01 -26 "ave_frase_08|0.405|0.075|0|0|$b,afade=t=out:st=0.055:d=0.02,$(tono 1.5)" \
    "ave_frase_08|0.555|0.075|0.105|-2|$b,afade=t=out:st=0.055:d=0.02,$(tono 1.45)"
  efecto ave_alarma_02 -26 "ave_frase_09|0.004|0.075|0|0|highpass=f=6000:p=2,afade=t=out:st=0.05:d=0.025,$(tono 0.85)" \
    "ave_frase_08|0.705|0.075|0.12|-1|$b,afade=t=out:st=0.055:d=0.02,$(tono 1.55)"
  efecto ave_alarma_03 -26 "ave_frase_08|0.855|0.075|0|0|$b,afade=t=out:st=0.055:d=0.02,$(tono 1.5)"
}

# cacareo <nn> <inicio_s> <duración_s>: un cacareo de la grabación de gallinas (lo llaman las gallinas de la aldea).
cacareo(){
  efecto "gallina_cacareo_$1" -22 "Hens_leaving_coop|$2|$3|0|0|highpass=f=500:p=2,lowpass=f=4200:p=2,afftdn=nr=14:nf=-40,afade=t=in:d=0.012,afade=t=out:st=$(awk -v d="$3" 'BEGIN{printf "%.3f", d-0.04}'):d=0.04"
}

# Fondos sin sucesos reconocibles, aves sueltas (AmbientScatter), grillos a ratos (CricketLayer) y cacareos.
fondos_y_aves(){
  # Aleteo sin reclamo: se oye también de noche.
  efecto aves_aleteo_01 -22 "Hanging_laundry|4.10|0.75|0|0|highpass=f=200,$(tono 1.35)"
  # Día: aire y hojas. Los pájaros ya no van en el bucle, salen sueltos.
  fondo amb_bosque_dia 30 -31 3 0 -7
  fondo amb_aldea 30 -31 11 -2 -9
  # Noche: tres tramos limpios de la grabación de campo (sin el coche de 4–7,5 s ni los chasquidos de 14, 18,6 y 23,7 s).
  # El fondo se queda sin la banda de los grillos (2,7–3,5 kHz); los grillos, solo con ella: CricketLayer los hace ir y venir.
  local b="highpass=f=450:p=2,lowpass=f=2200:p=2,lowpass=f=2200:p=2,lowpass=f=2200:p=2,bandreject=f=3100:width_type=h:w=1200,bandreject=f=3100:width_type=h:w=1200"
  local g="highpass=f=2700:p=2,highpass=f=2700:p=2,highpass=f=2700:p=2,lowpass=f=3500:p=2,lowpass=f=3500:p=2,lowpass=f=3500:p=2"
  local f1="afade=t=out:st=5.1:d=0.5:curve=qsin" f2="afade=t=in:d=0.5:curve=qsin,afade=t=out:st=3.9:d=0.5:curve=qsin" f3="afade=t=in:d=0.5:curve=qsin"
  ambiente amb_bosque_noche 12 -32 "Country_night_noise|8.0|5.6|0|0|$b,$f1" "Country_night_noise|19.0|4.4|5.1|0|$b,$f2" "Country_night_noise|24.2|5.7|9.0|0|$b,$f3"
  ambiente amb_grillos 12 -31 "Country_night_noise|8.0|5.6|0|0|$g,$f1" "Country_night_noise|19.0|4.4|5.1|0|$g,$f2" "Country_night_noise|24.2|5.7|9.0|0|$g,$f3"
  # Diez frases de tres grabaciones: reclamos, trinos y silbidos. Tiempos medidos en sus envolventes.
  ave 01 Bird_singing 0.60 0.42
  ave 02 Bird_singing 1.40 1.35
  ave 03 Bird_singing 10.31 0.79
  ave 04 Bird_singing 25.18 1.45
  ave 05 Bird_singing 50.83 1.88
  ave 06 Birds_singing_in_garden 18.50 0.63
  ave 07 Birds_singing_in_garden 19.15 2.08
  ave 08 Birds_singing_in_garden 21.72 1.26
  ave 09 Birdsong_mild_sunny_day 8.56 0.60
  ave 10 Birdsong_mild_sunny_day 15.29 0.73
  # Reclamos de alarma de los pájaros que huyen, cortados de las frases que acaban de salir.
  alarmas
  # Seis cacareos de la grabación de gallinas.
  cacareo 01 2.57 0.27
  cacareo 02 4.58 0.26
  cacareo 03 5.82 0.28
  cacareo 04 7.72 0.36
  cacareo 05 1.27 0.29
  cacareo 06 1.72 0.24
}

resumen(){
  echo "Archivo | s | pico dBFS | LUFS M máx | LUFS I"
  for f in "$OUT"/*.wav "$OUT"/*.ogg; do
    [ -f "$f" ] || continue
    printf "%s | %.2f | %s | %s | %s\n" "$(basename "$f")" "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")" "$(pico "$f")" "$(mmax "$f")" "$(ival "$f")"
  done
  du -sh "$OUT"
}

# Campana pequeña de latón (parciales inarmónicos 1 : 2,76 : 5,40, los mismos que la campanilla del cómic).
# nota <t0> <frecuencia> <amplitud> [amortiguación=1] → término de aevalsrc.
nota(){
  awk -v t0="$1" -v f="$2" -v a="$3" -v k="${4:-1}" 'BEGIN{
    u=sprintf("(t-%s)", t0);
    printf "%s*gte(t,%s)*(1-exp(-700*%s))*(0.30*sin(2*PI*%s*%s)*exp(-%g*%s)+0.16*sin(2*PI*%s*%s)*exp(-%g*%s)+0.08*sin(2*PI*%s*%s)*exp(-%g*%s)+0.04*sin(2*PI*%s*%s)*exp(-%g*%s))",
      a, t0, u, f, u, 2.2*k, u, f*2.76, u, 3.8*k, u, f*5.40, u, 6.5*k, u, f*0.5, u, 1.5*k, u }'
}

# Voz cálida de la red (madera y vidrio: armónicos 1, 2 y 4, ataque lento).
# voz <t0> <frecuencia> <amplitud> <ataque_s> <caída_por_s> → término de aevalsrc.
voz(){
  awk -v t0="$1" -v f="$2" -v a="$3" -v at="$4" -v k="$5" 'BEGIN{
    u=sprintf("(t-%s)", t0);
    printf "%s*gte(t,%s)*(1-exp(-%s/%s))*exp(-%s*%s)*(sin(2*PI*%s*%s)+0.35*sin(2*PI*%s*%s)+0.12*sin(2*PI*%s*%s))",
      a, t0, u, at, k, u, f, u, f*2, u, f*4, u }'
}

# ---------------------------------------------------------------------------------------------------------------
# Sintetizados: campanilla, respuesta de la red e interfaz (lo abstracto, §14.4)
# ---------------------------------------------------------------------------------------------------------------
sintesis(){
  # Motivo de la campanilla: sol–re–si (sube una quinta y baja una tercera), tres toques en 0,32 s. Siempre igual:
  # el banco no le varía el tono.
  local e
  e="$(nota 0 1568 1.0)+$(nota 0.15 2349.3 0.8)+$(nota 0.30 1975.5 0.9)"
  $F -f lavfi -i "aevalsrc='$e':s=44100:d=2.2" -af "aecho=0.6:0.5:70|130:0.18|0.1,afade=t=out:st=1.7:d=0.5" $W "$TW/c.wav"
  fin "$TW/c.wav" "$OUT/campanilla_toque.wav"; nivel "$OUT/campanilla_toque.wav" -16

  # Respuesta de la red: otra voz, más grave y cálida, que contesta el motivo bajando (si–sol) y abre un acorde de
  # sol mayor desde una raíz muy grave que crece despacio. Ataques lentos: no es un golpe, es algo que responde.
  e="$(voz 0 987.8 0.10 0.03 2.6)+$(voz 0.16 784 0.11 0.03 2.2)"
  e="$e+$(voz 0.30 196 0.10 0.25 0.9)+$(voz 0.34 293.7 0.08 0.22 1.0)+$(voz 0.38 493.9 0.06 0.2 1.1)+$(voz 0.42 784 0.035 0.2 1.3)"
  e="$e+0.05*gte(t,0.25)*(1-exp(-(t-0.25)/0.4))*exp(-0.8*(t-0.25))*sin(2*PI*98*(t-0.25))"
  $F -f lavfi -i "aevalsrc='$e':s=44100:d=2.8" -af "aecho=0.7:0.6:110|190:0.25|0.15,afade=t=out:st=2.1:d=0.7" $W "$TW/r.wav"
  fin "$TW/r.wav" "$OUT/campanilla_respuesta.wav"; nivel "$OUT/campanilla_respuesta.wav" -17

  # Sin respuesta: un toque ahogado (la campana tocada con la mano encima) y un golpe sordo. Seco, sin eco.
  e="$(nota 0 1568 0.9 12)+0.35*exp(-30*t)*sin(2*PI*(150*t-60*t*t))"
  $F -f lavfi -i "aevalsrc='$e':s=44100:d=0.45" -af "lowpass=f=3500" $W "$TW/s.wav"
  fin "$TW/s.wav" "$OUT/campanilla_sin_respuesta.wav"; nivel "$OUT/campanilla_sin_respuesta.wav" -20

  # Interfaz: suave y corta, de madera (marimba: parciales 1 y 4) para no confundirse con la campanilla.
  marimba(){ awk -v t0="$1" -v f="$2" -v a="$3" 'BEGIN{u=sprintf("(t-%s)",t0); printf "%s*gte(t,%s)*(1-exp(-900*%s))*(sin(2*PI*%s*%s)*exp(-22*%s)+0.25*sin(2*PI*%s*%s)*exp(-60*%s))", a,t0,u,f,u,u,f*4,u,u}'; }
  $F -f lavfi -i "aevalsrc='$(marimba 0 1318.5 0.5)':s=44100:d=0.18" $W "$TW/u.wav"
  fin "$TW/u.wav" "$OUT/ui_mover.wav"; nivel "$OUT/ui_mover.wav" -27
  $F -f lavfi -i "aevalsrc='$(marimba 0 880 0.6)+0.15*exp(-120*t)*(random(0)*2-1)':s=44100:d=0.22" -af "lowpass=f=6000" $W "$TW/u.wav"
  fin "$TW/u.wav" "$OUT/ui_avanzar.wav"; nivel "$OUT/ui_avanzar.wav" -25
  $F -f lavfi -i "aevalsrc='$(marimba 0 784 0.55)+$(marimba 0.075 1174.7 0.5)':s=44100:d=0.35" $W "$TW/u.wav"
  fin "$TW/u.wav" "$OUT/ui_confirmar.wav"; nivel "$OUT/ui_confirmar.wav" -23
  $F -f lavfi -i "aevalsrc='$(marimba 0 784 0.5)+$(marimba 0.075 523.3 0.45)':s=44100:d=0.35" -af "lowpass=f=3000" $W "$TW/u.wav"
  fin "$TW/u.wav" "$OUT/ui_cancelar.wav"; nivel "$OUT/ui_cancelar.wav" -25
  # Bloqueado: «tup» grave que cae, como tocar una puerta atrancada con la pata.
  $F -f lavfi -i "aevalsrc='0.7*exp(-28*t)*sin(2*PI*(210*t-180*t*t))+0.2*exp(-60*t)*(random(0)*2-1)':s=44100:d=0.22" -af "lowpass=f=1200" $W "$TW/u.wav"
  fin "$TW/u.wav" "$OUT/ui_bloqueado.wav"; nivel "$OUT/ui_bloqueado.wav" -25
}

if [ "$MODO" = "solo_ambiente" ]; then fondos_y_aves; resumen; exit 0; fi
# Solo los reclamos de alarma: no necesita grabaciones (salen de sonidos/ave_frase_08 y _09).
if [ "$MODO" = "solo_alarma" ]; then alarmas; for f in "$OUT"/ave_alarma_*.wav; do printf "%s | %.3f s | pico %s | M máx %s\n" "$(basename "$f")" "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")" "$(pico "$f")" "$(mmax "$f")"; done; exit 0; fi
sintesis
[ "$MODO" = "solo_sintesis" ] && { ls -la "$OUT"; exit 0; }

# ---------------------------------------------------------------------------------------------------------------
# Grabaciones (fuentes.tsv). Las de Kenney (k_*) ya vienen sueltas; las de Commons se cortan por tiempos medidos.
# ---------------------------------------------------------------------------------------------------------------

# --- Pasos del gato: un golpe corto por apoyo. El gato pesa poco: se suben un poco de tono y se quita el grave. ---
for i in 0 1 2 3 4; do
  n=$(printf "%02d" $((i+1)))
  efecto paso_tierra_$n -26 "k_footstep_grass_00$i|0|0.35|0|0|highpass=f=110,$(tono 1.12)"
  efecto paso_madera_$n -25 "k_footstep_wood_00$i|0|0.3|0|0|highpass=f=90,$(tono 1.1)"
  # La pisada de hormigón es de zapato: se le quita el chasquido agudo para que suene a almohadilla sobre losa.
  efecto paso_piedra_$n -27 "k_footstep_concrete_00$i|0|0.2|0|0|highpass=f=120,lowpass=f=5200,$(tono 1.06)"
done

# --- Gato: zarpazo (tela que corta el aire, aguda y corta), esquiva, impulso y daño. ---
efecto gato_zarpazo_01 -24 "k_cloth1|0.08|0.3|0|0|highpass=f=400,$(tono 1.3)"
efecto gato_zarpazo_02 -24 "k_cloth3|0.03|0.3|0|0|highpass=f=400,$(tono 1.35)"
efecto gato_zarpazo_03 -24 "k_cloth4|0|0.4|0|0|highpass=f=400,$(tono 1.3)"
efecto gato_esquiva -24 "k_cloth2|0|0.5|0|0|highpass=f=250,$(tono 1.15)" "k_footstep_grass_001|0|0.2|0.22|-6|highpass=f=110,$(tono 1.12)"
efecto gato_impulso -26 "k_cloth4|0|0.35|0|-4|highpass=f=300,$(tono 1.2)" "k_footstep_grass_002|0|0.2|0|0|highpass=f=110,$(tono 1.12)"
efecto gato_dano_01 -19 "k_impactSoft_medium_000|0|0.2|0|0|highpass=f=120" "k_cloth1|0.1|0.2|0.01|-8|highpass=f=500,$(tono 1.4)"
efecto gato_dano_02 -19 "k_impactSoft_medium_001|0|0.2|0|0|highpass=f=120" "k_cloth3|0.05|0.2|0.01|-8|highpass=f=500,$(tono 1.4)"

# --- Combate ---
# El zarpazo alcanza la raíz de práctica: golpe de tabla.
for i in 0 1 2; do efecto golpe_acierta_0$((i+1)) -19 "k_impactPlank_medium_00$i|0|0.5|0|0|highpass=f=70"; done
# La Corteza sale de su mojón: retumbo grave, tierra que cae y un crujido de madera que se desencaja.
efecto corteza_emerge -18 "Earthquake|10|1.5|0|-6|lowpass=f=260,afade=t=in:d=0.25,afade=t=out:st=0.9:d=0.6" \
  "Pouring_particles_like_grain|3.0|1.2|0.15|-4|highpass=f=700,afade=t=in:d=0.1,afade=t=out:st=0.8:d=0.4" \
  "k_creak2|0|0.85|0.3|0|$(tono 0.8)"
# Aviso (0,8 s echándose atrás): crujido de madera en tensión, más lento y grave.
efecto corteza_aviso -21 "k_creak1|0.1|0.6|0|0|$(tono 0.75)"
# Golpe: bajo que barre el aire y el tronco que da en el suelo.
efecto corteza_golpe -16 "Whoom_bass|0.15|0.6|0|0|afade=t=out:st=0.4:d=0.2" "k_impactWood_heavy_001|0|0.4|0.16|0|"
# Recibe un zarpazo: madera hueca.
for i in 0 1 2; do efecto corteza_recibe_0$((i+1)) -18 "k_impactWood_medium_00$i|0|0.45|0|0|$(tono 0.92)"; done
# Aturdida por el pulso: la sujeción cede, traqueteo corto.
efecto corteza_aturdida -21 "k_creak3|0|0.34|0|0|$(tono 0.85)" "k_impactWood_light_000|0|0.15|0.05|-4|" "k_impactWood_light_001|0|0.15|0.14|-7|"
# Se desarma: golpe de tronco, piezas que caen y astillas.
efecto corteza_cae -18 "k_impactWood_heavy_002|0|0.4|0|0|$(tono 0.9)" "Clonk_debris_falling_off_table|0.5|1.4|0.08|-3|highpass=f=80" \
  "Splinter_of_wood_falls_on_ground|0.35|0.6|0.55|0|"
# Objeto que se rompe (la raíz de práctica): rama que se parte y astillas.
efecto objeto_rompe -18 "Snapping_twig|1.8|0.4|0|0|highpass=f=100" "Splinter_of_wood_falls_on_ground|0.35|0.7|0.12|-2|"

# --- Interacción ---
efecto puerta_abrir_01 -21 "k_doorOpen_1|0|1|0|0|"
efecto puerta_abrir_02 -21 "k_doorOpen_2|0|1|0|0|"
efecto puerta_cerrar_01 -20 "k_doorClose_1|0|0.8|0|0|"
efecto puerta_cerrar_02 -20 "k_doorClose_4|0|0.8|0|0|"
# Palanca: chirrido de hierro oxidado y el tope de madera.
efecto palanca -21 "Rusty_metal_door_clasp_02|5.6|0.55|0|0|highpass=f=150" "k_impactWood_light_002|0|0.2|0.3|-3|"
# Verja o compuerta que se hunde: roce de madera, retumbo y el golpe al llegar abajo (las compuertas tardan 0,5–0,8 s).
efecto verja_baja -19 "Sliding_door_of_veranda_opening|0.4|0.9|0|0|highpass=f=120" "Earthquake|20|0.8|0|-14|lowpass=f=200,afade=t=in:d=0.2,afade=t=out:st=0.5:d=0.3" \
  "k_impactWood_heavy_000|0|0.4|0.68|-2|lowpass=f=2500"
efecto recoger -23 "Picking_something_up|0.98|0.5|0|0|highpass=f=150"
# Colocar, colgar o devolver algo (las reparaciones que no son de martillo).
efecto colocar -22 "k_bookPlace1|0|0.5|0|0|"
# Reparar: tres golpes de taco de madera.
efecto reparar -20 "k_impactWood_light_000|0|0.2|0|0|" "k_impactWood_light_001|0|0.2|0.17|-2|" "k_impactWood_light_002|0|0.25|0.34|0|$(tono 0.9)"
efecto dial_clic_01 -22 "Mechanical_tack|0|0.16|0|0|"
efecto dial_clic_02 -22 "Clickick_switch|0.04|0.13|0|0|"
efecto dial_clic_03 -22 "Clickick_switch|0.19|0.14|0|0|"
# Cerradura de símbolos que encaja: pestillo y un golpe sordo del mecanismo.
efecto cerradura_abre -19 "k_metalLatch|0|0.3|0|0|" "Springlocked_cellar_door|4.20|0.4|0.1|-3|highpass=f=80" "k_creak3|0|0.34|0.3|-8|$(tono 0.9)"
# Empujar la caja por su carril: bucle de 2 s de madera que roza. Se encadenan granos del roce de un cajón
# (2,02–2,44 s del original, antes del tope) con algo de tono distinto cada uno, sobre un retumbo leve de peso.
empuje=("Earthquake|40|2.6|0|-16|lowpass=f=140")
for k in 0 1 2 3 4 5 6; do
  empuje+=("Wooden_desk_drawer|2.02|0.42|$(awk -v k=$k 'BEGIN{print k*0.36}')|0|highpass=f=90,$(tono "$(awk -v k=$k 'BEGIN{split("1 0.94 1.05 0.97 1.03 0.95 1.01",r," "); print r[k+1]}')"),afade=t=in:d=0.06,afade=t=out:st=0.3:d=0.1")
done
capas "$TW/empujar.wav" "${empuje[@]}"
bucle "$TW/empujar.wav" "$OUT/empujar.wav" 2 0.4; nivel "$OUT/empujar.wav" -25
efecto empujar_tope -19 "Dull_thud|0|0.4|0|0|" "k_impactWood_heavy_000|0|0.4|0|-6|lowpass=f=1800"
# Golpes en una puerta (la noche, C02.04; el golpe al cerrar el diario del molino): tres llamadas.
efecto golpes_puerta_01 -16 "Knocking_on_wood_or_door|2.40|0.85|0|0|highpass=f=60"
efecto golpes_puerta_02 -16 "Knocking_on_wood_or_door|4.38|0.85|0|0|highpass=f=60"
# La casa que se pliega (C02.04): crujido largo y grave sobre un retumbo; sin golpe final.
efecto casa_se_pliega -17 "Creaky_wooden_casket|0|1.4|0|0|$(tono 0.6)" "Earthquake|60|2.6|0|-10|lowpass=f=220,afade=t=in:d=0.6,afade=t=out:st=1.6:d=1" \
  "k_creak2|0|0.85|1.3|-3|$(tono 0.6)"

# --- Evidencia y cuaderno ---
efecto evidencia_anotada -24 "Pencil_scratchings|20.0|0.75|0|0|highpass=f=250,afade=t=in:d=0.03,afade=t=out:st=0.6:d=0.15"
efecto cuaderno_abrir -24 "k_bookOpen|0|0.2|0|0|" "k_bookFlip2|0.5|0.25|0.08|-6|"
efecto cuaderno_cerrar -23 "k_bookClose|0|0.3|0|0|"
for i in 1 2 3; do efecto cuaderno_hoja_0$i -26 "k_bookFlip$i|0|0.8|0|0|highpass=f=200"; done

# --- Mundo: aves que huyen. Aleteo hecho con tela sacudida (golpes cada ~60 ms), más agudo y corto. La 01, en fondos_y_aves. ---
efecto aves_aleteo_02 -22 "Hanging_laundry|3.08|0.35|0|0|highpass=f=200,$(tono 1.4)" "Hanging_laundry|4.93|0.4|0.22|-2|highpass=f=200,$(tono 1.45)"

# --- Ambientes en bucle (s + 2 s de cruce). Sonoridad integrada: fondos −28/−30 LUFS; río y molino −24. ---
# Los fondos de día y de noche, los grillos, las aves sueltas y los cacareos están en fondos_y_aves.
fondos_y_aves
# Río: arroyo poco hondo sobre piedras.
ambiente amb_rio 15 -24 "Shallow_small_river_with_stony_riverbed|0.3|17|0|0|highpass=f=60"
# Rueda del molino: agua que cae y salpica, y la madera de la rueda que cruje a cada vuelta (cada 2,75 s).
molino=("Water_flowing_pouring_trickling|36.5|22|0|0|highpass=f=80")
for k in 0 1 2 3 4 5 6 7; do
  c=$((k % 2 + 1)); molino+=("k_creak$c|0|0.85|$(awk -v k=$k 'BEGIN{print 0.6+k*2.75}')|-9|$(tono 0.7),lowpass=f=3000")
done
ambiente amb_molino 20 -24 "${molino[@]}"
# Viento suave: el tramo más parejo de un viento que aúlla, sin agudos ni grave y más bajo que los demás fondos.
ambiente amb_viento 20 -31 "Howling_wind|40|22|0|0|lowpass=f=900,highpass=f=100"
bash "$DIR/generar-pasos-clima.sh" "$TRABAJO/pasos-clima" "$OUT"

# ---------------------------------------------------------------------------------------------------------------
resumen
