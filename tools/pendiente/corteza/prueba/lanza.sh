#!/usr/bin/env bash
# lanza.sh <prepara|combate|pierde|barrido> [segundos]: arranca una tanda desacoplada de la sesión (sigue aunque se corte al
# agente) y vuelve. Con segundos, espera antes de pedir el cerrojo (para dejar pasar a quien esté en cola).
AQUI=/home/usuario/Projects/Game/tools/pendiente/corteza/prueba
setsid nohup bash -c "sleep ${2:-0}; exec bash '$AQUI/corre.sh' '$1'" >> "$AQUI/corre.log" 2>&1 < /dev/null &
echo "tanda $1 lanzada (pid $!, espera ${2:-0} s)"
