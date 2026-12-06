"""Sonidos originales de los tres discos. Genera PCM mono sin dependencias externas."""
from pathlib import Path
import math
import random
import struct
import wave

DESTINO = Path(__file__).resolve().parent / "sonidos"
FRECUENCIA = 44100
DOS_PI = math.tau

def sintetizar(nombre, golpes, timbre):
    ruido = random.Random(307)
    muestras = []
    for i in range(int(.85 * FRECUENCIA)):
        t = i / FRECUENCIA
        valor = 0.
        for inicio in golpes:
            s = t - inicio
            if s < 0:
                continue
            if timbre == "agua":
                fase = 620 * s + 30 * (1 - math.exp(-18 * s))
                onda = math.sin(DOS_PI * fase) + .22 * math.sin(2 * DOS_PI * fase)
                pulso = onda * math.exp(-16 * s)
            elif timbre == "metal":
                parciales = ((320, 1), (860, .46), (1370, .28))
                pulso = sum(a * math.sin(DOS_PI * hz * s) for hz, a in parciales) * math.exp(-32 * s)
            else:
                pulso = (math.sin(DOS_PI * 180 * s) + .55 * math.sin(DOS_PI * 390 * s)) * math.exp(-28 * s)
                pulso += .25 * ruido.uniform(-1, 1) * math.exp(-90 * s)
            valor += min(1, s / .003) * pulso
        muestras.append(valor)
    factor = 22000 / max(map(abs, muestras))
    with wave.open(str(DESTINO / (nombre + ".wav")), "wb") as out:
        out.setparams((1, 2, FRECUENCIA, 0, "NONE", "not compressed"))
        out.writeframes(b"".join(struct.pack("<h", round(v * factor)) for v in muestras))

if __name__ == "__main__":
    sintetizar("dial_gota", (.015,), "agua")
    sintetizar("dial_rueda", (.015, .145), "metal")
    sintetizar("dial_casa", (.015, .15, .32), "madera")
