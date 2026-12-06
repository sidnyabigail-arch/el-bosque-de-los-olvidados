"""Genera el foley original de los cortos de Valdara. Se puede indicar la carpeta de salida."""

import math
from pathlib import Path
import random
import struct
import sys
import wave


SAMPLE_RATE = 44100
WOOD_MODES = [(1, .57, 10), (1.63, .35, 16), (2.91, .18, 24), (5.14, .14, 30), (8.27, .085, 47)]


def write_clip(directory, name, seconds, render):
    samples = [0.0] * int(SAMPLE_RATE * seconds)
    render(samples, random.Random(name))
    peak = max(abs(value) for value in samples)
    with wave.open(str(directory / (name + '.wav')), 'wb') as output:
        output.setparams((1, 2, SAMPLE_RATE, 0, 'NONE', 'not compressed'))
        output.writeframes(b''.join(struct.pack('<h', int(value / peak * 25100)) for value in samples))


def tap(samples, rng, at, gain, base, decay):
    # Modos inarmónicos de una tabla hueca y el ruido corto del contacto contra la madera.
    noise = 0
    start = round(at * SAMPLE_RATE)
    for offset in range(min(len(samples) - start, int(SAMPLE_RATE * decay * 1.3))):
        t = offset / SAMPLE_RATE
        noise += .38 * (rng.uniform(-1, 1) - noise)
        ring = sum(weight * math.sin(2 * math.pi * base * frequency * t) * math.exp(-damping * t / decay)
                   for frequency, weight, damping in WOOD_MODES)
        samples[start + offset] += gain * min(t * 2200, 1) * (ring + .65 * noise * math.exp(-t * 190 / decay))


def knock(samples, rng):
    tap(samples, rng, 0, 1, 154, .75)


def strain(samples, rng):
    time = 0.
    while time < 1.24:
        progress = time / 1.24
        gain = (.16 + .83 * math.sin(math.pi * progress)) * rng.uniform(.5, 1)
        tap(samples, rng, time, gain, 160 + 155 * progress + 19 * math.sin(9 * progress), .23)
        time += rng.uniform(.005, .012) + .024 * (1 - progress) ** 2


def timber(samples, rng):
    tap(samples, rng, 0, .9, 69, .98)
    tap(samples, rng, .055, .40, 146, .48)
    for i in range(11):
        tap(samples, rng, .075 + i * .017, .40 * (1 - i / 12) * rng.uniform(.55, 1), rng.uniform(150, 620), .24)


def splinters(samples, rng):
    for _ in range(32):
        tap(samples, rng, rng.uniform(.001, .41), rng.uniform(.06, .4), rng.uniform(285, 1100), rng.uniform(.11, .45))


if __name__ == '__main__':
    default = Path(__file__).resolve().parents[3] / 'ElBosque/Assets/_Project/Audio/CortosValdara'
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    directory.mkdir(parents=True, exist_ok=True)
    write_clip(directory, 'Llamada', .55, knock)
    write_clip(directory, 'Viga en tension', 1.59, strain)
    write_clip(directory, 'Marco de madera', 1.30, timber)
    write_clip(directory, 'Fibras sueltas', .90, splinters)
