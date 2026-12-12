#!/usr/bin/env bash
# Uso: DISPLAY=:154 PULSE_SINK=bosque_campana_sol bash grabar-partida.sh sesion.mkv [jugador.pid]
# Iniciar antes del jugador en su misma pantalla X. Terminar con q o Ctrl+C.
# El archivo opcional debe contener el PID del ejecutable que abre los flujos de FMOD.
set -euo pipefail

if (( $# < 1 || $# > 2 )) || [[ ${1##*.} != mkv ]]; then
    echo 'Uso: grabar-partida.sh destino.mkv [archivo-pid-del-jugador]' >&2
    exit 2
fi
: "${DISPLAY:?Indica la pantalla X privada del jugador}"
: "${PULSE_SINK:?Indica la salida de sonido dedicada al juego}"

grabador=(ffmpeg -n -hide_banner -loglevel warning
    -f x11grab -framerate 30 -draw_mouse 1 -i "$DISPLAY"
    -isync 0 -f pulse -sample_rate 48000 -channels 2 -i "$PULSE_SINK.monitor"
    -map 0:v -map 1:a -c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p
    -c:a aac -b:a 160k -cluster_time_limit 2000 "$1")
if (( $# == 1 )); then exec "${grabador[@]}"; fi

for herramienta in python3 pactl parec; do
    command -v "$herramienta" >/dev/null || { echo "Falta $herramienta para vigilar el audio del jugador." >&2; exit 1; }
done
# El Python recibe el PID por archivo y ffmpeg conserva el terminal original para q.
exec python3 - "$2" "$PULSE_SINK" "${grabador[@]}" 3<&0 <<'PY'
import array
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import time

pidfile, sink, *command = sys.argv[1:]
def pulse(*args):
    try:
        return subprocess.check_output(["pactl", *args], stderr=subprocess.STDOUT, text=True, timeout=3)
    except subprocess.CalledProcessError as exc:
        raise ValueError(f"pactl {args[0]}: {exc.output.strip()}") from exc
def destination():
    for row in json.loads(pulse("--format=json", "list", "sinks")):
        if row["name"] == sink:
            return row["index"]
    raise ValueError(f"No existe el sink privado {sink}. Comprueba PULSE_SINK y pactl list short sinks.")
def identity(pid):
    # El nombre entre paréntesis puede contener espacios. starttime distingue la reutilización del PID.
    path = Path("/proc") / str(pid)
    if path.stat().st_uid != os.getuid():
        raise ValueError("El PID indicado pertenece a otro usuario.")
    fields = (path / "stat").read_text().rsplit(")", 1)[1].split()
    return fields[19] if fields[0] not in ("Z", "X") else None

try:
    destination()
except (OSError, ValueError, subprocess.SubprocessError) as exc:
    sys.exit(f"Audio: {exc}")

last = {}
def warn(kind, message):
    now = time.monotonic()
    if now - last.get(kind, -1e9) >= 30:
        print(f"Audio: {message}", file=sys.stderr, flush=True)
        last[kind] = now

boot = int(next(line.split()[1] for line in Path("/proc/stat").read_text().splitlines() if line.startswith("btime ")))
ticks = os.sysconf("SC_CLK_TCK")
player = None
recorder = None
meter = None
events = None
stopping = False
def stop(signum, frame):
    global stopping
    stopping = True
    if recorder and recorder.poll() is None:
        recorder.terminate()
signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGHUP, stop)
try:
    recorder = subprocess.Popen(command, stdin=3)
    meter = subprocess.Popen(["parec", "--raw", "--device", sink + ".monitor", "--rate=8000",
                              "--channels=1", "--format=s16le", "--latency-msec=100"],
                             stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    os.set_blocking(meter.stdout.fileno(), False)
    events = subprocess.Popen(["pactl", "subscribe"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              env={**os.environ, "LC_ALL": "C"})
    os.set_blocking(events.stdout.fileno(), False)
    last_flow = last_sound = time.monotonic()
    while recorder.poll() is None and not stopping:
        now = time.monotonic()
        try:
            samples = os.read(meter.stdout.fileno(), 65536)
            if samples:
                pcm = array.array("h", samples[:len(samples) // 2 * 2])
                if sys.byteorder != "little":
                    pcm.byteswap()
                if any(abs(n) > 8 for n in pcm):
                    last_sound = now
            elif meter.poll() is not None:
                warn("monitor", f"parec se cerró. Comprueba el monitor {sink}.monitor.")
        except BlockingIOError:
            pass
        try:
            try:
                with open(pidfile) as source:
                    raw = source.read().strip()
                    published = os.fstat(source.fileno()).st_mtime
            except FileNotFoundError:
                raw = ""
            if raw.isascii() and raw.isdecimal() and int(raw) > 0:
                pid = int(raw)
                born = identity(pid)
                if born and published < boot + int(born) / ticks:
                    raise ValueError(f"{pidfile} es anterior al proceso {pid}; renueva el archivo PID.")
                if player is None and born:
                    player = (pid, born)
                    last_flow = last_sound = now
                if born and player == (pid, born):
                    target = destination()
                    streams = json.loads(pulse("--format=json", "list", "sink-inputs"))
                    owned = [s for s in streams if str(s["properties"].get("application.process.id", "")) == str(pid)]
                    for stream in owned:
                        if identity(pid) != born:
                            break
                        index = str(stream["index"])
                        if stream["sink"] != target:
                            pulse("move-sink-input", index, sink)
                        if stream["mute"] and identity(pid) == born:
                            pulse("set-sink-input-mute", index, "0")
                        volumes = stream["volume"].values()
                        if volumes and all(channel["value"] == 0 for channel in volumes):
                            warn("volume", f"El flujo {index} del PID {pid} tiene volumen cero. Revisa el volumen del jugador.")
                    if owned:
                        last_flow = now
                        if now - last_sound > 8:
                            warn("silence", f"Hay flujo del PID {pid} pero silencio en {sink}.monitor. Comprueba el volumen y el mute del juego.")
                    elif now - last_flow > 8:
                        warn("flow", f"Sin flujo Pulse del PID {pid}. Comprueba que {pidfile} apunta al jugador y que FMOD abrió audio.")
                else:
                    warn("stale", f"El proceso de {pidfile} terminó o cambió. Reinicia la captura con el PID del nuevo jugador.")
            elif now - last_flow > 8:
                warn("pid", f"Esperando un PID válido en {pidfile}.")
        except FileNotFoundError:
            warn("gone", f"El PID de {pidfile} no está en ejecución.")
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            warn("pulse", f"No se pudo verificar el enrutamiento en {sink}: {exc}")
        # Reaccionar al reabrirse FMOD; el sondeo también cubre eventos perdidos o suscripción cerrada.
        deadline = time.monotonic() + .3
        while events.poll() is None and time.monotonic() < deadline:
            if not select.select([events.stdout], [], [], max(0, deadline - time.monotonic()))[0]:
                break
            chunk = os.read(events.stdout.fileno(), 65536)
            if not chunk or b"on sink-input #" in chunk:
                break
        if events.poll() is not None:
            time.sleep(.3)
finally:
    for process in (events, meter, recorder):
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
sys.exit(recorder.returncode if recorder.returncode >= 0 else 128 - recorder.returncode)
PY
