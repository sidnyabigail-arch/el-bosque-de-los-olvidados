"""Sonidos del aparato de Timo (R8b): la chispa que salta en el hueco y el chisporroteo suave de fondo.
Sintetizados con numpy, sin muestras externas:  ~/blender/blender --background --factory-startup --python generar_audio.py -- <carpeta de salida>  (el Python de Blender trae numpy)
  timo_chispa.wav        0,45 s: chasquido seco + zumbido eléctrico que decae + dos chasquidos pequeños de cola.
  timo_chisporroteo.wav  0,30 s: tres chasquidos finos y un siseo corto (la chispa ambiente de antes del pliegue).
"""
import sys
import wave
import numpy as np

SR = 22050
rng = np.random.default_rng(81)


def guarda(ruta, x):
    x = x / max(1e-6, np.max(np.abs(x))) * 0.8
    with wave.open(ruta, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def chasquido(n, inicio, dur, fuerza, tono):
    t = np.arange(n) / SR
    env = np.where(t >= inicio, np.exp(-(t - inicio) / dur), 0.0)
    ruido = rng.standard_normal(n)
    # Paso alto simple: el chasquido es agudo.
    alto = ruido - np.convolve(ruido, np.ones(6) / 6, mode="same")
    tonal = np.sin(2 * np.pi * tono * (t - inicio)) * env
    return fuerza * (alto * env + 0.35 * tonal)


def chispa():
    n = int(SR * 0.45)
    t = np.arange(n) / SR
    x = chasquido(n, 0.0, 0.012, 1.0, 2900)
    zumbido = np.sin(2 * np.pi * 118 * t) + 0.5 * np.sin(2 * np.pi * 236 * t) + 0.25 * np.sin(2 * np.pi * 354 * t)
    x += 0.30 * zumbido * np.exp(-t / 0.09) * (1 - np.exp(-t / 0.002))
    x += chasquido(n, 0.075, 0.008, 0.5, 3600) + chasquido(n, 0.16, 0.007, 0.32, 2400)
    x += 0.12 * rng.standard_normal(n) * np.exp(-t / 0.05)
    # Un cierre suave para que no corte seco.
    x *= np.minimum(1.0, (n - np.arange(n)) / (SR * 0.03))
    return x


def chisporroteo():
    n = int(SR * 0.30)
    t = np.arange(n) / SR
    x = chasquido(n, 0.0, 0.006, 0.8, 3300) + chasquido(n, 0.07, 0.005, 0.55, 2700) + chasquido(n, 0.14, 0.006, 0.4, 3900)
    x += 0.07 * rng.standard_normal(n) * np.exp(-t / 0.12)
    x *= np.minimum(1.0, (n - np.arange(n)) / (SR * 0.04))
    return x


if __name__ == "__main__":
    salida = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else (sys.argv[1] if len(sys.argv) > 1 else ".")
    guarda(f"{salida}/timo_chispa.wav", chispa())
    guarda(f"{salida}/timo_chisporroteo.wav", chisporroteo())
    print("ok", salida)
