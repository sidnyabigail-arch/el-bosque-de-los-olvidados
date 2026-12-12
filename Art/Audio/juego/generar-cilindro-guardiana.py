"""El cilindro de la Guardiana (invernadero del Jardín): una sola vuelta de latón, breve (≈1,15 s).
Tres partes, todas sintetizadas aquí (sin muestras ni servicios externos):
  - el trinquete: una docena de clics secos que se espacian al frenar el cilindro;
  - el zumbido grave del latón girando, que sube un poco y se apaga;
  - tres púas de caja de música que caen, una por cada gota del motivo del Jardín (el «cilindro de las tres gotas»).
Uso: python3 -I Art/Audio/juego/generar-cilindro-guardiana.py  (escribe sonidos/cilindro_guardiana.wav; después
«El Bosque/Sonido/Instalar biblioteca» lo copia a Assets/_Project/Audio/Juego y lo mete en el banco)."""
from array import array
from pathlib import Path
import math
import random
import wave

RATE = 44100
LENGTH = 1.15
random.seed(2026_12_09)
n = int(RATE * LENGTH)
mix = [0.0] * n


def add(offset, samples, gain=1.0):
    for i, v in enumerate(samples):
        j = offset + i
        if 0 <= j < n:
            mix[j] += gain * v


def click(length=.006, tone=2300.0):
    """Clic de trinquete: ruido corto filtrado hacia un tono medio-agudo, con ataque inmediato y caída seca."""
    count = int(RATE * length)
    out, low = [], 0.0
    for i in range(count):
        t = i / count
        noise = random.uniform(-1, 1)
        low += .55 * (noise - low)                    # paso bajo: quita el siseo
        body = math.sin(2 * math.pi * tone * i / RATE) * math.exp(-t * 7)
        out.append((.7 * (noise - low) + .5 * body) * math.exp(-t * 5))
    return out


def tine(freq, length=.5):
    """Púa de caja de música: parciales poco armónicos (1, 2,76, 5,4) con caída propia."""
    count = int(RATE * length)
    out = []
    for i in range(count):
        t = i / RATE
        v = (math.sin(2 * math.pi * freq * t) * math.exp(-t * 9)
             + .32 * math.sin(2 * math.pi * freq * 2.76 * t) * math.exp(-t * 16)
             + .12 * math.sin(2 * math.pi * freq * 5.4 * t) * math.exp(-t * 30))
        out.append(v * min(1, i / (RATE * .002)))     # 2 ms de ataque para que no chasquee
    return out


# 1. Trinquete: doce clics; el espacio crece de 38 ms a 100 ms (el cilindro frena) y la fuerza baja.
t, gap = .02, .038
for k in range(12):
    add(int(t * RATE), click(tone=2100 + 260 * (k % 3)), gain=.55 * (1 - k * .045))
    t += gap
    gap *= 1.09

# 2. Zumbido del latón: grave, con un temblor lento, que entra rápido y se apaga a mitad de la vuelta.
for i in range(int(RATE * .8)):
    s = i / RATE
    env = min(1, s / .05) * math.exp(-s * 3.4)
    freq = 96 + 14 * math.sin(2 * math.pi * 3.1 * s) - 22 * s
    mix[i] += .22 * env * (math.sin(2 * math.pi * freq * s) + .35 * math.sin(2 * math.pi * freq * 2 * s))

# 3. Tres púas descendentes (re, si, sol agudos), la primera tras el primer cuarto de vuelta.
for start, freq, gain in ((.20, 1174.7, .36), (.50, 987.8, .32), (.80, 783.99, .30)):
    add(int(start * RATE), tine(freq), gain)

# Fundido final de 40 ms y normalización a -3 dB de pico.
fade = int(RATE * .04)
for i in range(fade):
    mix[n - 1 - i] *= i / fade
peak = max(abs(v) for v in mix)
scale = (0.708 * 32767) / peak
data = array('h', (max(-32768, min(32767, round(v * scale))) for v in mix))
target = Path(__file__).resolve().parent / 'sonidos' / 'cilindro_guardiana.wav'
with wave.open(str(target), 'wb') as out:
    out.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
    out.writeframes(data.tobytes())
print(f'{target.name}: {n / RATE:.2f} s, pico {max(abs(v) for v in data)}')
