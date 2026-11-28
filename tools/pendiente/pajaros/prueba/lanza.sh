#!/usr/bin/env bash
# lanza.sh <tanda de pasos.sh> [segundos]: arranca una tanda desacoplada de la sesión (sigue aunque se corte al
# agente) y vuelve. Con segundos, espera antes de pedir el cerrojo.
AQUI=/home/usuario/Projects/Game/tools/pendiente/pajaros/prueba
setsid nohup bash -c "sleep ${2:-0}; exec bash '$AQUI/corre.sh' '$1'" >> "$AQUI/corre.log" 2>&1 < /dev/null &
echo "tanda $1 lanzada (pid $!, espera ${2:-0} s)"
