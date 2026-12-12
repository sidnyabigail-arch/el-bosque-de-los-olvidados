"""Foley original de los cortos del molino de Valdara (C03.03 y C03.04). Archivos NUEVOS; no toca los de generar-cortos-valdara.py.

Uso: python3 -I generar-cortos-molino.py [carpeta_de_salida]   (por defecto /tmp/e2-audio, NO la carpeta del juego)
     python3 -I generar-cortos-molino.py --biblioteca            (escribe golpe_viga_molino.wav y caida_canal_molino.wav en sonidos/,
                                                                   la biblioteca que instala «El Bosque/Sonido/Instalar biblioteca»)

- Golpe en viga alta: un solo disparo grave y hueco con rebote de sala alta; se distingue de la «Llamada» de Pip
  (154 Hz, seca, 0,55 s) por tono (~88 Hz), cola larga (~1,6 s) y ecos de techo.
- Caida del canal: agua que llega a la rueda, 8 s, sube en 2 s, sostiene y se puede cortar con fundido; sin pulso.
Ninguno se ha escuchado ni mezclado en el juego todavía: son borradores para revisar.
"""

import importlib.util
import math
from pathlib import Path
import sys

AQUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('base', AQUI / 'generar-cortos-valdara.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
SR = base.SAMPLE_RATE


def golpe_viga_alta(samples, rng):
    # Impacto principal sobre madera gruesa y larga, más grave y con más cuerpo que la llamada de puerta.
    base.tap(samples, rng, 0, 1.0, 88, 1.15)
    base.tap(samples, rng, .004, .45, 41, .9)
    # Rebotes en el techo alto: tres ecos amortiguados, cada uno más sordo.
    for at, gain, tono in [(.19, .30, 80), (.37, .17, 74), (.63, .09, 68)]:
        base.tap(samples, rng, at, gain, tono, .6)
    # Crujido corto de la madera al asentarse, después del golpe.
    for i in range(7):
        base.tap(samples, rng, .21 + i * .043 + rng.uniform(0, .02), rng.uniform(.04, .12), rng.uniform(220, 520), .16)


def caida_del_canal(samples, rng):
    # Ruido filtrado: dos paso-bajo para el cuerpo del agua y un brillo de salpicadura que se abre con el caudal.
    n = len(samples)
    lo = lo2 = hi = 0.0
    for i in range(n):
        t = i / SR
        subida = min(t / 2.0, 1.0) ** 1.6
        cola = min((n / SR - t) / .6, 1.0)
        x = rng.uniform(-1, 1)
        lo += .045 * (x - lo)
        lo2 += .16 * (x - lo2)
        hi += .55 * (x - hi)
        golpeteo = 1 + .16 * math.sin(2 * math.pi * 3.1 * t) * math.sin(2 * math.pi * .37 * t)
        brillo = (x - hi) * .35 * subida
        samples[i] = (1.7 * lo + .8 * lo2 * golpeteo + brillo) * subida * cola


def ajustar_rms(ruta, rms_dbfs):
    """Deja el clip con ese nivel eficaz (el agua es un fondo: va ~5 dB por encima de amb_rio, no a tope como los golpes)."""
    import array
    import wave
    with wave.open(str(ruta), 'rb') as entrada:
        parametros = entrada.getparams()
        datos = array.array('h', entrada.readframes(entrada.getnframes()))
    rms = math.sqrt(sum(x * x for x in datos) / len(datos))
    factor = (32768 * 10 ** (rms_dbfs / 20)) / rms
    pico = max(abs(x) for x in datos) * factor
    factor *= min(1.0, 29000 / pico)
    with wave.open(str(ruta), 'wb') as salida:
        salida.setparams(parametros)
        salida.writeframes(array.array('h', (round(x * factor) for x in datos)).tobytes())


if __name__ == '__main__':
    biblioteca = '--biblioteca' in sys.argv
    if biblioteca:
        carpeta = AQUI / 'sonidos'
        nombres = ('golpe_viga_molino', 'caida_canal_molino')
    else:
        carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/tmp/e2-audio')
        nombres = ('Golpe en viga alta', 'Caida del canal')
    carpeta.mkdir(parents=True, exist_ok=True)
    base.write_clip(carpeta, nombres[0], 2.0, golpe_viga_alta)
    base.write_clip(carpeta, nombres[1], 8.0, caida_del_canal)
    ajustar_rms(carpeta / (nombres[1] + '.wav'), -20)
    print('Generado en', carpeta)
