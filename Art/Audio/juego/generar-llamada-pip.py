"""Tres golpes para el porche a partir de la misma llamada del despertar."""
from pathlib import Path
from array import array
import wave

root = Path(__file__).resolve().parents[3]
source = root / 'ElBosque/Assets/_Project/Audio/CortosValdara/Llamada.wav'
target = Path(__file__).resolve().parent / 'sonidos/llamada_pip.wav'
with wave.open(str(source), 'rb') as inp:
    assert inp.getnchannels() == 1 and inp.getsampwidth() == 2
    rate = inp.getframerate()
    tap = array('h', inp.readframes(inp.getnframes()))
# Los tres contactos quedan dentro del clip y la llamada verbal conserva su demora de 1,55 s.
offsets = [0, round(.22 * rate), round(.44 * rate)]
mix = [0.0] * (offsets[-1] + len(tap))
for offset, gain in zip(offsets, (.68, .78, .90)):
    for i, sample in enumerate(tap):
        mix[offset + i] += gain * sample
peak = max(abs(v) for v in mix)
result = array('h', (round(v * min(1, 30000 / peak)) for v in mix))
with wave.open(str(target), 'wb') as out:
    out.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
    out.writeframes(result.tobytes())
