#!/usr/bin/env bash
# Parte común de registra.sh y prueba.sh (frente V): carga tools/luz/lib.sh (F0), que ya trae corregidas la detección
# del Editor, la espera del cerrojo y la ventana Game (aquí había sustitutas mientras tanto).
source "$(dirname "${BASH_SOURCE[0]}")/../lib.sh"
