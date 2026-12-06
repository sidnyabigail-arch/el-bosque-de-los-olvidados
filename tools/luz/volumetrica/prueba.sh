#!/usr/bin/env bash
# Uso: tools/luz/volumetrica/prueba.sh <guion> [carpeta de salida]
# Pruebas de la luz volumétrica (frente V del plan «Luz viva») en Valdara, dentro de una toma de tools/luz/lib.sh:
# cerrojo de Unity, copia y restauración de partidas y preferencias, ventana Game a 1920×1080, Play y cierre.
# No guarda nada en la escena: el volumen de prueba es un objeto temporal creado en Play.
#
# El guion tiene una acción por línea, con los campos separados por tabuladores:
#   vol    <campo=valor;...>  <fase: Evening|Night|Dawn|->  <punto: x|z|giro o ->  <calidad: High|Medium|Low|Off o ->
#   espera <segundos>
#   foto   <archivo.png relativo a la salida>  [1 = prueba de imagen idéntica con intensidad 0]
#   mide   <fotogramas por lado>
#   cs     <archivo.cs de esta carpeta>   (se ejecuta tal cual y se anota lo que devuelve; p. ej. muro.cs)
# Las líneas vacías y las que empiezan por # no cuentan.
source "$(dirname "${BASH_SOURCE[0]}")/comun.sh"
VOL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
GUION=${1:?Uso: prueba.sh <guion> [salida]}
GUION=$(cd "$(dirname "$GUION")" && pwd)/$(basename "$GUION")
SALIDA=${2:-$RAIZ/Art/Luz/volumetrica}
mkdir -p "$SALIDA"

# Copia una plantilla de C# sustituyendo marcas (pares marca valor); imprime la ruta de la copia.
plantilla(){
  local f=$1; shift
  local out="$LUZ_TMP/vol_$$_$(basename "$f")"
  python3 - "$VOL_DIR/$f" "$out" "$@" <<'EOF'
import sys
src, dst, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
s = open(src, encoding='utf-8').read()
for k, v in zip(rest[0::2], rest[1::2]):
    s = s.replace(k, v)
open(dst, 'w', encoding='utf-8').write(s)
EOF
  echo "$out"
}

luz_pasos(){
  local inicio=$4 accion a b c d f r t
  while IFS=$'\t' read -r accion a b c d <&3; do
    [ -z "$accion" ] && continue
    [[ "$accion" == \#* ]] && continue
    if [ $(( $(date +%s) - inicio )) -gt $(( LUZ_TOPE - 45 )) ]; then
      luz_log "  sin tiempo en esta toma: paro en «$accion $a»"
      return 1
    fi
    [ "$b" = - ] && b=""; [ "$c" = - ] && c=""; [ "$d" = - ] && d=""
    case "$accion" in
      vol)
        f=$(plantilla volumen.cs @@VALORES@@ "$a" @@FASE@@ "$b" @@PUNTO@@ "$c" @@CALIDAD@@ "$d")
        luz_log "  $(evf "$f" 60)" ;;
      espera) sleep "$a" ;;
      foto)
        f=$(plantilla foto.cs @@W@@ "$LUZ_W" @@H@@ "$LUZ_H" @@ARCHIVO@@ "$SALIDA/$a" @@IDENTICO@@ "${b:-0}")
        luz_log "  $(evf "$f" 120)" ;;
      cs)
        r=$(evf "$VOL_DIR/$a" 120)
        luz_log "  $a: $r"
        echo "$(date +%F\ %T)	$a	$r" >> "$SALIDA/controles.txt" ;;
      mide)
        f=$(plantilla mide.cs @@N@@ "$a" @@W@@ "$LUZ_W" @@H@@ "$LUZ_H")
        luz_log "  $(evf "$f" 60)"
        for t in $(seq 1 60); do
          sleep 3
          r=$(evl 'return (string)System.AppDomain.CurrentDomain.GetData("volMide") ?? "-";' 30)
          case "$r" in fin*|error*) break ;; esac
        done
        luz_log "  medida: $r"
        echo "$(date +%F\ %T)	$r" >> "$SALIDA/tiempos.txt" ;;
      *) luz_log "  acción desconocida: $accion" ;;
    esac
  done 3< "$GUION"
  return 0
}

toma valdara /dev/null "$SALIDA" 0 0 0 0
