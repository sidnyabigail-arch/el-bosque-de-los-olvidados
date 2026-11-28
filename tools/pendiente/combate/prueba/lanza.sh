#!/usr/bin/env bash
# lanza.sh <prepara|raiz|corteza|p04|p06|p07> [segundos]: arranca una tanda desacoplada de la sesión (sigue aunque se corte al
# agente) y vuelve. Con segundos, espera antes de pedir el cerrojo.
AQUI=/home/usuario/Projects/Game/tools/pendiente/combate/prueba
setsid nohup bash -c "sleep ${2:-0}; exec bash '$AQUI/corre.sh' '$1'" >> "$AQUI/corre.log" 2>&1 < /dev/null &
echo "tanda $1 lanzada (pid $!, espera ${2:-0} s)"
