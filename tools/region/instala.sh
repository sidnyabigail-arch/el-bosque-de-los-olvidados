#!/usr/bin/env bash
# Uso: instala.sh <región> <archivo.cs>...          (DESTINO=<carpeta bajo ElBosque/Assets>, por defecto _Project/Editor)
# Pasa al proyecto de Unity los .cs que se han escrito fuera de él, con dos condiciones:
#   1. Unity está abierto y fuera de Play. Si está en Play y no lo arrancó este guion, es alguien jugando: un .cs
#      que cambia bajo Assets le recompila el juego al salir, o en mitad de la prueba según sus preferencias.
#   2. Compilan junto con el resto del proyecto (prueba fuera de Unity con EXTRA_CS; un archivo con el mismo nombre
#      que otro ya instalado lo sustituye en la prueba).
# Si falla cualquiera de las dos, no copia nada y sale con error. Después de copiar vuelve a compilar lo instalado.
# Lo normal después: tools/region/region.sh <región> recompila construye comprueba
source "$(dirname "$0")/comun.sh"
region=${1:?Uso: instala.sh <región> <archivo.cs>...}; shift
[ $# -gt 0 ] || { echo "No hay archivos que instalar"; exit 2; }
carga_region "$region"
destino="$PROYECTO/Assets/${DESTINO:-_Project/Editor}"
[ -d "$destino" ] || { echo "No existe $destino"; exit 2; }
for f in "$@"; do [ -f "$f" ] || { echo "No existe $f"; exit 2; }; done
turno_unity
unity_libre || { echo "Unity no está libre (cerrado o en Play): no instalo nada. Quedan sin instalar: $*"; exit 1; }
EXTRA_CS="$*" "$(dirname "$0")/compila.sh" "$region" >/dev/null || { echo "No compilan: no instalo nada"; EXTRA_CS="$*" "$(dirname "$0")/compila.sh" "$region" | tail -12; exit 1; }
cp "$@" "$destino/" && echo "instalados en ${destino#"$RAIZ"/}: $(for f in "$@"; do basename "$f"; done | tr '\n' ' ')"
"$(dirname "$0")/compila.sh" "$region" >/dev/null || { echo "AVISO: lo instalado no compila"; exit 1; }
