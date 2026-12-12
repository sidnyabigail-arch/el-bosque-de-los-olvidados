#!/usr/bin/env bash
set -euo pipefail

if (( $# != 2 )); then
    echo "Uso: $0 <guardado.json> <ejecutable-linux>" >&2
    exit 2
fi
[[ -f "$1" && -r "$1" ]] || { echo "No se puede leer la partida: $1" >&2; exit 1; }
[[ -f "$2" && -x "$2" ]] || { echo "No se puede ejecutar la build: $2" >&2; exit 1; }
command -v bwrap >/dev/null || { echo "Se necesita bwrap para aislar el perfil de Unity." >&2; exit 1; }

jugador=$(realpath -- "$2")
base="${XDG_STATE_HOME:-$HOME/.local/state}/el-bosque/repeticiones"
mkdir -p -- "$base"
perfil=$(mktemp -d -- "$base/partida.XXXXXXXX")
export XDG_CONFIG_HOME="$perfil/config" XDG_DATA_HOME="$perfil/data"
export XDG_CACHE_HOME="$perfil/cache" XDG_STATE_HOME="$perfil/state"
carpeta_unity=unity3d/DefaultCompany/ElBosque
destino="$XDG_CONFIG_HOME/$carpeta_unity"
mkdir -p -- "$destino" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$XDG_STATE_HOME"
install -m 600 -- "$1" "$destino/valdara_guardado.json"

printf 'Perfil de esta sesión: %s\nEn Inicio, elige «Continuar».\n' "$perfil"
# El reproductor de Unity también puede resolver su perfil desde ~/.config.
exec bwrap --bind / / --bind "$destino" "$HOME/.config/$carpeta_unity" -- \
    "$jugador" -screen-fullscreen 0 -screen-width 1280 -screen-height 720 -logFile "$perfil/jugador.log"
