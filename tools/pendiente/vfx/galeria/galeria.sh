#!/usr/bin/env bash
# galeria.sh <valdara|corazon> <clave,clave,...|todas> [ms,ms,...]
# Un turno del Editor compartido (cerrojo de tools/region/comun.sh, tope 5 min con vigilante) para fotografiar efectos fuera de
# Play con el reloj controlado (galeria.cs). Abre la escena del fondo si hace falta (solo si la abierta no tiene cambios sin
# guardar) y al acabar reabre la que había; no guarda nada. Después, fuera del turno, compone una tira por efecto y fondo en
# Art/Vfx/galeria/<fondo>/<clave>.jpg (filas: vista de juego a su tamaño real, primer plano, movimiento reducido).
# Fotogramas sueltos y registro: $ELBOSQUE_TMP/galeria/<fondo>/.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/vfx/galeria
RAIZ=/home/usuario/Projects/Game
FONDO=${1:?valdara o corazon}
CLAVES=${2:-todas}
TIEMPOS=${3:-0,30,60,120,200,350,600}
TOPE=300
export ELBOSQUE_TMP=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/vfx/tmp
RAW=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/vfx/galeria/$FONDO
SALIDA=$RAIZ/Art/Vfx/galeria/$FONDO
REG=$AQUI/registro.txt
mkdir -p "$ELBOSQUE_TMP" "$RAW" "$SALIDA"
case "$FONDO" in
  valdara) ESC=Valdara.unity; X=8.0; Z=-50.4; YAW=135 ;;
  corazon) ESC=CorazonBlanco.unity; X=${GX:--3.5}; Z=${GZ:--4.5}; YAW=135 ;;
  *) echo "fondo: valdara o corazon"; exit 2 ;;
esac
TODAS=GolpeLigero,GolpeRemate,EstelaGolpe1,EstelaGolpe2,EstelaRemate,PolvoPaso,PolvoCarrera,PolvoFrenada,PolvoEsquiva,PolvoAterrizaje,PulsoResonancia,PulsoInterrumpe,GatoHerido,Recoger,CortezaAviso,CortezaRaizSale,CortezaAstillas,CortezaDerrota,CortezaAvisoBarrido
[ "$CLAVES" = todas ] && CLAVES=$TODAS
log(){ echo "$(date +%H:%M:%S) [galería $FONDO] $*" | tee -a "$REG"; }

(
  exec 9>"$RAIZ/ElBosque/Library/region-unity.lock"
  log "espero el cerrojo"
  flock -w 1800 9 || { log "cerrojo ocupado 30 min: no hago nada"; exit 1; }
  INICIO=$(date +%s)
  PADRE=$BASHPID
  ( sleep $((TOPE + 20)); echo "$(date +%H:%M:%S) vigilante: mato el turno" >> "$REG"; kill -9 "$PADRE" ) 9>&- >/dev/null 2>&1 &
  VIG=$!
  source "$RAIZ/tools/region/comun.sh" 9>&-
  ANTES=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30 9>&-)
  JUGANDO=$(ev 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30 9>&-)
  log "escena al empezar: $ANTES · Play: $JUGANDO"
  if [ "$JUGANDO" != False ] || [[ "$ANTES" != Assets/* ]]; then log "Unity en Play o sin responder: no toco nada"; kill "$VIG"; exit 1; fi
  # Con REFRESCA=1, primero recompila lo instalado (instalar.sh instalar) y espera.
  if [ "${REFRESCA:-0}" = 1 ]; then
    ev 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 120 9>&- >/dev/null
    for i in $(seq 1 60); do sleep 2; r=$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo";' 30 9>&-); [ "$r" = listo ] && break; done
    log "recompilado: $r · consola: $(cd "$RAIZ/ElBosque" && timeout 60 unity command console get --tail 30 --level error 2>&1 | grep -oE '"consoleErrors":[0-9]*' | head -1)"
  fi
  if REGION_ESCENA=$ESC abre_escena > "$ELBOSQUE_TMP/abre.txt" 2>&1 9>&-; then
    code=$(sed -e "s#__OUT__#$RAW#" -e "s#__KEYS__#$CLAVES#" -e "s#__X__#$X#" -e "s#__Z__#$Z#" -e "s#__YAW__#$YAW#" -e "s#__TIMES__#$TIEMPOS#" "$AQUI/galeria.cs")
    r=$(ev "$code" $((TOPE - 90)) 9>&-)
    log "galería: ${r:0:900}"
  else
    log "no abre $ESC: $(cat "$ELBOSQUE_TMP/abre.txt")"
  fi
  ACTUAL=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30 9>&-)
  if [ "$ACTUAL" != "$ANTES" ]; then
    ev "var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); if (s.isDirty) return \"SUCIA, no cambio\"; UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"$ANTES\"); return \"reabierta\";" 120 9>&- > /dev/null
  fi
  log "al soltar: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " SIN GUARDAR" : "") + " · Play " + UnityEditor.EditorApplication.isPlaying;' 30 9>&-) ($(( $(date +%s) - INICIO )) s)"
  kill "$VIG" 2>/dev/null   # el sleep huérfano sigue hasta su fin con la salida en /dev/null: inofensivo
)

# Tiras (fuera del turno): <clave>.jpg = vista de juego a tamaño real y, debajo, con movimiento reducido; <clave>_cerca.jpg =
# primer plano en rejilla de 4 columnas. Cada cuadro lleva su instante.
FUENTE=$(fc-match -f '%{file}' 'DejaVu Sans' 2>/dev/null || true)
etiqueta(){ magick "$1" -bordercolor '#202020' -border 2 -gravity NorthWest -font "$FUENTE" -pointsize 15 -fill white -undercolor '#000000a0' -annotate +6+5 " $2 ms " "$3"; }
IFS=, read -ra KS <<< "$CLAVES"
compone(){
  k=$1
  d=$RAW/$k
  [ -d "$d" ] || return 0
  rm -f "$d"/et_*.png "$d"/fila_*.png
  filas=()
  for vista in juego reducido; do
    ls "$d"/${vista}_*.png >/dev/null 2>&1 || continue
    cuadros=()
    for f in "$d"/${vista}_*.png; do
      ms=$(basename "$f" .png); ms=${ms#${vista}_}; ms=$((10#$ms))
      etiqueta "$f" "$ms" "$d/et_$(basename "$f")"; cuadros+=("$d/et_$(basename "$f")")
    done
    magick "${cuadros[@]}" +append "$d/fila_$vista.png"
    magick "$d/fila_$vista.png" -gravity West -background '#202020' -font "$FUENTE" -pointsize 15 -fill '#dddddd' -splice 80x0 -annotate +6+0 "$vista" "$d/fila_$vista.png"
    filas+=("$d/fila_$vista.png")
  done
  titulo="$k · $FONDO · $(head -1 "$d/datos.txt" 2>/dev/null | sed 's/^clave [A-Za-z0-9]* //')"
  magick "${filas[@]}" -background '#202020' -append -gravity NorthWest -font "$FUENTE" -pointsize 17 -fill white -splice 0x28 -annotate +8+5 "$titulo" -quality 90 "$SALIDA/$k.jpg"
  cuadros=()
  for f in "$d"/cerca_*.png; do
    [ -f "$f" ] || continue
    ms=$(basename "$f" .png); ms=${ms#cerca_}; ms=$((10#$ms))
    etiqueta "$f" "$ms" "$d/et_$(basename "$f")"; cuadros+=("$d/et_$(basename "$f")")
  done
  if [ ${#cuadros[@]} -gt 0 ]; then
    filasc=(); i=0
    while [ $i -lt ${#cuadros[@]} ]; do magick "${cuadros[@]:$i:4}" -background '#202020' +append "$d/fila_cerca_$i.png"; filasc+=("$d/fila_cerca_$i.png"); i=$((i + 4)); done
    magick "${filasc[@]}" -background '#202020' -append -gravity NorthWest -font "$FUENTE" -pointsize 17 -fill white -splice 0x28 -annotate +8+5 "$k · $FONDO · primer plano" -quality 90 "$SALIDA/${k}_cerca.jpg"
  fi
  cp "$d/datos.txt" "$SALIDA/$k.txt" 2>/dev/null || true
}
for k in "${KS[@]}"; do compone "$k" & while [ "$(jobs -rp | wc -l)" -ge 8 ]; do sleep 0.2; done; done
wait
cp "$RAW/atlas.png" "$RAIZ/Art/Vfx/galeria/atlas.png" 2>/dev/null || true
echo "tiras en $SALIDA"
