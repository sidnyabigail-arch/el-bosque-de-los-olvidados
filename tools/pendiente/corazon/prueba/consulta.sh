#!/usr/bin/env bash
# Uso: consulta.sh <archivo.cs> [segundos]   (p. ej. ocultacion.cs, corteza.cs)
# Pide turno de Unity (cerrojo de region.sh), comprueba que no está en Play, abre la escena del Corazón si hace falta
# y ejecuta el C# del archivo con unity command script eval. Imprime la respuesta entera (no solo la última línea).
source /home/usuario/Projects/Game/tools/region/comun.sh
carga_region corazon
turno_unity
unity_libre || { echo "Unity no está libre (cerrado o en Play)"; exit 1; }
abre_escena || exit 1
code=$(cat "$1")
( cd "$PROYECTO" && timeout "${2:-240}" unity command script eval --timeout "${2:-240}" --code "$code" 2>&1 | grep -v "claude-code-hint" | grep -vE "^\s+at " )
