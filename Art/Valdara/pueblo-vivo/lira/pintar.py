"""Pintura del atlas de la mesa de fichas de Lira (pueblo vivo, interacción 1).

Reutiliza las vetas ya pintadas del mobiliario de la biblioteca (nogal, hondura, canto, notas) para que la mesa nueva
sea del mismo taller que la mesa de cotejo, y pinta aparte las cartulinas: una ficha corriente y la ficha corregida
(un renglón tachado y reescrito con otra tinta). Atlas de 2048 × 2048 con celdas de 512, como BiblioMobiliario.png.

Uso (desde esta carpeta):  uv run --with pillow --with numpy python pintar.py
"""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent
FUENTE = BASE.parent.parent / 'biblioteca' / 'mobiliario-v1' / 'texturas'
TEX = BASE / 'texturas'
TEX.mkdir(exist_ok=True)
rng = random.Random(41107)
ruido = np.random.default_rng(41107)
N = 512


def lavado(base, size=(N, N), fuerza=1.0):
    w, h = size
    variacion = np.zeros((h, w))
    for escala, desv in [(6, 5), (20, 2), (90, 1.5)]:
        suave = Image.fromarray(ruido.integers(0, 255, (escala, escala), dtype=np.uint8)).resize(size, Image.Resampling.BICUBIC)
        variacion += (np.asarray(suave).astype(float) - 127) / 49 * desv
    variacion += ruido.normal(0, 1.5, (h, w))
    return Image.fromarray(np.uint8(np.clip(np.array(base)[None, None, :] + variacion[:, :, None] * fuerza, 0, 255)))


def renglon(d, x0, x1, y, tinta, grosor=2, trazo=(7, 20), alto=3):
    """Un renglón de letra cursiva simulada: trazos cortos que suben y bajan, no letras legibles."""
    x = x0
    while x < x1:
        largo = rng.randint(*trazo)
        fin = min(x + largo, x1)
        d.line([(x, y), (x + 3, y - alto), (x + 6, y + 1), (fin, y - 1)], fill=tinta, width=grosor)
        x = fin + rng.randint(3, 9)


def ficha(corregida):
    """Cartulina de 0,17 × 0,11 m dibujada en 512 × 331 y estirada a 512 × 512 (la malla la vuelve a encoger)."""
    w, h = 512, 331
    im = lavado((231, 215, 178), (w, h), 1.3)
    d = ImageDraw.Draw(im)
    # Filete de marco y esquinas gastadas.
    d.rectangle((9, 9, w - 10, h - 10), outline=(196, 166, 118), width=2)
    # Cabecera: nombre y una raya roja por debajo, como las etiquetas del fichero.
    tinta = (92, 66, 48)
    if corregida:
        # Un renglón tachado y, encima, el mismo reescrito con otra tinta (azul de pluma): la costumbre de Lira.
        renglon(d, 42, 250, 62, (118, 92, 68), 3, (8, 16), 4)
        d.line([(34, 55), (262, 69)], fill=(104, 60, 52), width=3)
        renglon(d, 42, 224, 36, (58, 68, 104), 3, (8, 15), 4)
        d.polygon([(w - 52, 12), (w - 12, 12), (w - 12, 52)], fill=(133, 86, 149))
    else:
        renglon(d, 42, 270, 56, tinta, 3, (8, 16), 4)
    d.line([(30, 82), (w - 30, 82)], fill=(164, 62, 54), width=2)
    for i, y in enumerate(range(116, h - 30, 33)):
        d.line([(30, y + 7), (w - 30, y + 7)], fill=(200, 178, 136), width=1)
        fin = w - 34 - rng.randint(0, 150) if i < 6 else 250
        renglon(d, 38, fin, y, (112, 88, 62), 2, (7, 22), 3)
    return im.resize((512, 512), Image.Resampling.BICUBIC)


tex_names = ['Nogal', 'Hondura', 'Canto', 'Notas', 'Cartulina', 'CartulinaCorregida']
for clave in ('Nogal', 'Hondura', 'Canto', 'Notas'):
    Image.open(FUENTE / ('Biblio' + clave + '.png')).convert('RGB').resize((N, N)).save(TEX / (clave + '.png'))
ficha(False).save(TEX / 'Cartulina.png')
ficha(True).save(TEX / 'CartulinaCorregida.png')

solidos = {'Laton': (186, 142, 79), 'SombraMetal': (111, 81, 52), 'Cuero': (126, 91, 61), 'Tinta': (46, 40, 52),
           'Violeta': (133, 86, 149), 'Lacre': (164, 62, 54), 'PlumaClara': (232, 222, 196),
           'PlumaOscura': (118, 98, 76), 'Marfil': (221, 204, 158), 'Vidrio': (94, 76, 62)}

atlas = Image.new('RGB', (2048, 2048), (121, 94, 75))
for i, clave in enumerate(tex_names):
    atlas.paste(Image.open(TEX / (clave + '.png')), ((i % 4) * 512, (i // 4) * 512))
for i, color in enumerate(solidos.values()):
    celda = len(tex_names) + i
    atlas.paste(lavado(color, (512, 512), .18), ((celda % 4) * 512, (celda // 4) * 512))
atlas.save(TEX / 'PuebloVivoLira.png', optimize=True)
print('atlas', atlas.size, 'texturas', tex_names, 'sólidos', list(solidos))
