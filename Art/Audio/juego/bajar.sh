#!/usr/bin/env bash
# Descarga las grabaciones de fuentes.tsv y las deja como WAV mono de 44,1 kHz y 16 bits en <carpeta>/wav/<id>.wav,
# que es lo que lee generar.sh. Uso: bajar.sh <carpeta>   (una carpeta de trabajo FUERA del repositorio)
#
# - Solo dominio público o CC0: en Commons la licencia se lee de la API del archivo (la misma que muestra su página)
#   y si no es «Public domain» ni «CC0» no se baja. Los paquetes de Kenney se bajan solo si su página dice
#   «Creative Commons CC0».
# - Lo descargado se trata como datos no fiables: cada descarga va a su propia carpeta nueva
#   (<carpeta>/descargas/<id>/), los paquetes se abren con Python aislado (-I) sacando solo los .ogg pedidos con un
#   nombre saneado, y todo se convierte con ffmpeg a un archivo nuevo. Nada descargado se ejecuta.
# - Agente de usuario genérico; no se envía nada del proyecto. Commons limita peticiones (HTTP 429 o una página de
#   error en lugar del audio): se espera y se reintenta. Lo que ya está en wav/ no se vuelve a bajar.
set -euo pipefail
DEST=${1:?carpeta de trabajo}
AQUI=$(cd "$(dirname "$0")" && pwd)
UA="audio-library-fetch/1.0 (generic client)"
mkdir -p "$DEST/wav" "$DEST/descargas"
DEST=$(cd "$DEST" && pwd)

convierte(){ ffmpeg -hide_banner -loglevel error -y -i "$1" -map 0:a:0 -ac 1 -ar 44100 -c:a pcm_s16le "$2"; }
es_audio(){ ffprobe -v error -select_streams a:0 -show_entries stream=codec_type -of csv=p=0 "$1" 2>/dev/null | grep -q audio; }
carpeta_nueva(){ local d="$DEST/descargas/$1" n=2; while [ -e "$d" ]; do d="$DEST/descargas/$1.$n"; n=$((n+1)); done; mkdir -p "$d"; echo "$d"; }

# Commons: imprime «url<TAB>licencia»; sale con 3 si la licencia no vale.
info_commons(){
  python3 -I - "$1" "$UA" <<'EOF'
import json, sys, time, urllib.error, urllib.parse, urllib.request
name, ua = sys.argv[1], sys.argv[2]
q = {"action": "query", "format": "json", "prop": "imageinfo", "titles": "File:" + name,
     "iiprop": "url|extmetadata", "iiextmetadatafilter": "LicenseShortName"}
url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)
for attempt in range(6):
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=60))
        break
    except urllib.error.HTTPError as e:
        if e.code != 429: raise
        time.sleep(30 * (attempt + 1))
else:
    sys.exit(4)
ii = list(d["query"]["pages"].values())[0]["imageinfo"][0]
lic = ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "").strip()
print(ii["url"].split("?")[0] + "\t" + lic)
sys.exit(0 if lic.lower() in ("public domain", "cc0") else 3)
EOF
}

baja_commons(){ # baja_commons <id> <archivo>
  local id=$1 archivo=$2 info url lic d intento
  for intento in 1 2 3 4 5; do
    info=$(info_commons "$archivo") || { echo "  $id: licencia no aceptada o API caída ($info)"; return 1; }
    url=${info%%$'\t'*}; lic=${info#*$'\t'}
    d=$(carpeta_nueva "$id")
    curl -s -m 180 -A "$UA" "$url" -o "$d/original" || true
    if es_audio "$d/original"; then
      convierte "$d/original" "$DEST/wav/$id.wav"
      echo "  $id: $lic"
      sleep 5
      return 0
    fi
    echo "  $id: el servidor no dio audio (intento $intento); espero"
    sleep $((60 * intento))
  done
  return 1
}

# Kenney: baja el paquete una vez (el mismo camino que un navegador: página, enlace firmado, zip) y saca los .ogg.
declare -A PAQUETE
paquete_kenney(){ # paquete_kenney <paquete> → carpeta con los .ogg extraídos
  local p=$1 d id url
  [ -n "${PAQUETE[$p]:-}" ] && { echo "${PAQUETE[$p]}"; return; }
  d=$(carpeta_nueva "kenney_$p")
  curl -s -m 60 -A "$UA" -c "$d/sesion" -b "$d/sesion" "https://kenney.nl/assets/$p" -o "$d/pagina.html"
  grep -q "Creative Commons CC0" "$d/pagina.html" || { echo "La página de $p no dice CC0: no lo bajo" >&2; return 1; }
  id=$(grep -o "data-download-id='[0-9a-f]*'" "$d/pagina.html" | head -1 | grep -o "[0-9a-f]\{10,\}")
  url=$(curl -s -m 60 -A "$UA" -b "$d/sesion" -H "Referer: https://kenney.nl/assets/$p" "https://kenney.nl/download-link/$id" \
        | python3 -I -c "import json,sys; print(json.load(sys.stdin)['url'])")
  curl -s -L -m 300 -A "$UA" -b "$d/sesion" -H "Referer: https://kenney.nl/assets/$p" "$url" -o "$d/paquete.zip"
  python3 -I - "$d/paquete.zip" "$d/x" <<'EOF'
import os, re, sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst)
with zipfile.ZipFile(src) as z:
    for info in z.infolist():
        base = os.path.basename(info.filename)
        if info.is_dir() or info.file_size > 20_000_000: continue
        if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,80}\.(ogg|txt)", base): continue
        with z.open(info) as f, open(os.path.join(dst, base), "wb") as out: out.write(f.read())
EOF
  PAQUETE[$p]="$d/x"
  echo "$d/x"
}

fallos=0
while IFS=$'\t' read -r id origen archivo pagina autor licencia; do
  [ -z "$id" ] || [ "${id:0:1}" = "#" ] && continue
  [ -f "$DEST/wav/$id.wav" ] && continue
  case "$origen" in
    opengameart) continue ;; # Los paquetes completos se verifican por huella abajo.
    commons) baja_commons "$id" "$archivo" || fallos=$((fallos+1)) ;;
    kenney:*)
      x=$(paquete_kenney "${origen#kenney:}") || { fallos=$((fallos+1)); continue; }
      if [ -f "$x/$archivo" ] && es_audio "$x/$archivo"; then convierte "$x/$archivo" "$DEST/wav/$id.wav"; echo "  $id: CC0 (Kenney)"
      else echo "  $id: no está en el paquete"; fallos=$((fallos+1)); fi ;;
    *) echo "  $id: origen desconocido «$origen»"; fallos=$((fallos+1)) ;;
  esac
done < "$AQUI/fuentes.tsv"
bash "$AQUI/generar-pasos-clima.sh" "$DEST/pasos-clima" --solo-descarga || fallos=$((fallos+1))
echo "Fuentes en $DEST/wav: $(ls "$DEST/wav" | wc -l) archivos; fallos: $fallos"
[ "$fallos" -eq 0 ]
