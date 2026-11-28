#!/usr/bin/env bash
# Vistas a la altura del gato de una escena del Subbosque, sin guardarla. Uso: captura.sh <escena bajo Assets> <carpeta de salida>
D=$(dirname "$(readlink -f "$0")"); source /home/usuario/Projects/Game/tools/region/comun.sh
turno_unity
unity_libre || { echo "Unity en Play: no toco nada"; exit 1; }
code=$(sed -e "s|@@SCENE@@|$1|" -e "s|@@DIR@@|$2|" "$D/captura.cs")
ev "$code" 400
