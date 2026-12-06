"""Tres burbujas de radio creciente con el mismo ataque de agua en cada vuelta del archivo."""
import math
import random
import struct
import wave
from pathlib import Path

rate = 32000
randomizer = random.Random(251)
samples = []
previous = 0.0
for i in range(int(.74 * rate)):
    t = i / rate
    raw = randomizer.uniform(-1, 1)
    previous += .32 * (raw - previous)
    sample = .23 * (raw - previous) * math.exp(-48 * t) * min(1, t * 920)
    for onset, freq, gain, decay in [(0, 640, .54, 28), (.101, 1130, .33, 35), (.188, 1550, .24, 38), (.28, 875, .16, 30)]:
        a = t - onset
        if a > 0:
            pulse = math.exp(-decay * a) * (1 - math.exp(-430 * a))
            angle = 2 * math.pi * freq * (a + .028 * (1 - math.exp(-14 * a)))
            sample += gain * pulse * (math.sin(angle) + .18 * math.sin(1.98 * angle))
    samples.append(struct.pack('<h', int(max(-1, min(1, sample)) * 30000)))
path = Path(__file__).resolve().parents[3] / 'ElBosque/Assets/_Project/Audio/AmbienteJardin/GotaDelBucle.wav'
with wave.open(str(path),'wb') as audio:
    audio.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
    audio.writeframes(b''.join(samples))
