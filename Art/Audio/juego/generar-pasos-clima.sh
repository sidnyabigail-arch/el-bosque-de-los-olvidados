#!/usr/bin/env bash
# Rehace los pasos del Pantano y de las Cumbres a partir de tres colecciones CC0.
# Uso: bash generar-pasos-clima.sh <carpeta de trabajo> [carpeta de salida]
set -euo pipefail
export LC_ALL=C
trabajo=${1:?Indicar una carpeta de trabajo fuera de Unity}
aqui=$(dirname "$0")
salida=${2:-"$aqui/sonidos"}
mkdir -p "$trabajo"
base=https://opengameart.org/sites/default/files
descargar() {
  local paquete="$trabajo/$1" url="$base/$2" suma="$3"
  if [[ ! -f "$paquete" ]]; then
    curl --fail --location --silent --show-error --retry 2 "$url" -o "$paquete.part"
    mv "$paquete.part" "$paquete"
  fi
  printf '%s  %s\n' "$suma" "$paquete" | sha256sum --check --status
}
while IFS=$'\t' read -r id origen paquete pagina autor licencia suma; do
  [[ "$origen" == opengameart ]] || continue
  descargar "$id" "$paquete" "$suma"
done < "$aqui/fuentes.tsv"
if [[ "$salida" == --solo-descarga ]]; then exit 0; fi
mkdir -p "$salida"

ff=(ffmpeg -nostdin -hide_banner -loglevel error -y)
# Recorta la pisada, aligera el peso y amortigua la cola. Los intermedios permanecen en coma flotante.
corte() {
  local paquete=$1 toma=$2 inicio=$3 fin=$4 tono=$5 bajo=$6 alto=$7 archivo=$8
  local fundido
  fundido=$(awk -v i="$inicio" -v f="$fin" -v t="$tono" 'BEGIN {printf "%.5f", (f-i)/t-.048}')
  bsdtar -xOf "$trabajo/$paquete" "$toma" > "$trabajo/toma"
  "${ff[@]}" -i "$trabajo/toma" -af "aformat=channel_layouts=mono,aresample=44100,atrim=start=$inicio:end=$fin,asetpts=PTS-STARTPTS,asetrate=44100*$tono,aresample=44100,highpass=f=$bajo,lowpass=f=$alto,afade=t=in:d=0.003,afade=t=out:st=$fundido:d=0.048" -c:a pcm_f32le "$archivo"
}
# Referencia del banco de pasos: sonoridad momentánea en una ventana de 400 ms, con margen de pico.
ganancia() {
  ffmpeg -nostdin -hide_banner -nostats -i "$1" -af 'apad=pad_dur=0.5,ebur128=peak=true' -f null - 2>&1 |
    awk -v objetivo="$2" '
      /TARGET:/ {
        for (i=1; i<=NF; i++) if ($i=="M:") {
          nivel=$(i+1)+0
          if (!medido || nivel>maximo) maximo=nivel
          medido=1
        }
      }
      /Peak:/ { pico=$(NF-1); hayPico=1 }
      END {
        if (!medido || !hayPico) exit 1
        g=objetivo-maximo
        if (g+pico>-2) g=-2-pico
        printf "%.2f",g
      }'
}
terminar() {
  local db
  db=$(ganancia "$1" "$2")
  "${ff[@]}" -i "$1" -af "volume=${db}dB" -c:a pcm_s16le -map_metadata -1 "$3"
}
# El golpe de agua lleva una segunda capa más grave de barro comprimido.
while read -r n agua ia fa ta barro ib fb tb fondo objetivo; do
  corte agua.zip "splash_${agua}.ogg" "$ia" "$fa" "$ta" 145 7800 "$trabajo/agua.wav"
  corte barro.zip "mud_${barro}.ogg" "$ib" "$fb" "$tb" 95 3200 "$trabajo/barro.wav"
  ga=$(ganancia "$trabajo/agua.wav" -24)
  gb=$(ganancia "$trabajo/barro.wav" "$fondo")
  "${ff[@]}" -i "$trabajo/agua.wav" -i "$trabajo/barro.wav" -filter_complex "[0:a]volume=${ga}dB[a];[1:a]volume=${gb}dB[b];[a][b]amix=inputs=2:duration=longest:normalize=0" -c:a pcm_f32le "$trabajo/mezcla.wav"
  terminar "$trabajo/mezcla.wav" "$objetivo" "$salida/paso_mojado_${n}.wav"
done <<'TOMAS'
01 02 0.020 0.302 1.13 07 0.016 0.194 1.16 -25.7 -24.3
02 06 0.032 0.357 1.23 06 0.012 0.152 1.12 -27.0 -24.0
03 08 0.040 0.334 1.18 10 0.015 0.160 1.15 -25.3 -23.8
04 13 0.045 0.354 1.12 22 0.007 0.155 1.21 -26.4 -24.5
05 15 0.026 0.342 1.21 12 0.045 0.224 1.17 -25.0 -24.2
TOMAS

while read -r n toma inicio fin tono techo objetivo; do
  corte nieve.7z "Corsica_S-Walking_in_Snow/Corsica_S-Walking_on_snow_covered_gravel_${toma}.flac" "$inicio" "$fin" "$tono" 100 "$techo" "$trabajo/nieve.wav"
  terminar "$trabajo/nieve.wav" "$objetivo" "$salida/paso_nieve_${n}.wav"
done <<'TOMAS'
01 01 0.031 0.366 1.12 5950 -24.9
02 03 0.016 0.394 1.15 6500 -24.5
03 07 0.022 0.346 1.08 6100 -25.1
04 08 0.021 0.333 1.19 6400 -24.7
05 16 0.010 0.351 1.16 5600 -24.4
TOMAS
