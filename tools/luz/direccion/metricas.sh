#!/usr/bin/env bash
# Uso: metricas.sh "nombre=img1.jpg,img2.jpg" "otro=carpeta/*_noche.png" ...
# Mide cómo se reparte la luz en las capturas (luminancia p5/p50/p95, % oscuro, % en luz, contraste entre bloques,
# centro frente a bordes, saturación y temperatura R−B de luces y sombras). Objetivos: docs/PLAN-LUZ-VIVA.md, sección 13.
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
exec uv run -q --with numpy --with pillow python "$D/metricas.py" "$@"
