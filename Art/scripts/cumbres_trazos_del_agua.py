"""Pinceladas repetibles para las pozas, las cortinas y los remolinos de la v3.

R lleva los reflejos cortos transversales; G, las hebras de los cinco saltos;
B, las líneas partidas y los ojos de espuma que nacen al recibirlos.
La longitud de cada dibujo se proyecta en metros de corriente en RioCumbres.shader.
Requiere ImageMagick, igual que las demás texturas de la región.
"""
import math
import random
import subprocess
import tempfile
from pathlib import Path

SIZE = 512
DEST = Path(__file__).resolve().parents[1] / "CumbresEco" / "texturas" / "Pinceladas del deshielo.png"


def ribbon(x, y, angle, length, width, bow, level, rng, waves=1):
    """Una pincelada de dos bordes desiguales, punta fina y vientre curvo."""
    cos, sin = math.cos(angle), math.sin(angle)
    phase = rng.random() * math.tau
    points = []
    for side, indices in [(1, range(19)), (-1, range(18, -1, -1))]:
        for i in indices:
            t = i / 18
            taper = max(0, math.sin(math.pi * t)) ** .72
            along = (t - .5) * length
            mid = bow * (math.sin(t * math.pi) + .31 * math.sin(waves * t * math.tau + phase))
            v = mid + side * width * taper * (.8 + .2 * math.sin(3 * math.pi * t + phase))
            points.append((x + cos * along - sin * v, y + sin * along + cos * v))
    color = f"#{level:02x}{level:02x}{level:02x}"
    return f'<polygon fill="{color}" points="' + ' '.join(f'{a:.2f},{b:.2f}' for a, b in points) + '"/>'


def channel(which):
    rng = random.Random(2871 + which)
    strokes = []
    if which == 0:
        # Reflejos agrupados en una misma onda. Entre olas queda un buen espacio de agua limpia.
        for _ in range(32):
            x, y = rng.uniform(0, SIZE), rng.uniform(0, SIZE)
            length = rng.uniform(18, 79)
            inclination = rng.uniform(-.19, .19)
            for row in range(rng.randint(2, 5)):
                strokes.append(ribbon(x + rng.uniform(-16, 16), y + row * rng.uniform(3, 6),
                                      inclination, length * rng.uniform(.44, 1.12), rng.uniform(.65, 2),
                                      rng.uniform(-4, 7), rng.randint(110, 253), rng))
    elif which == 1:
        # Dos escalas de veta: ribetes largos en la cortina y mechas cortas donde el chorro se abre.
        for _ in range(61):
            x, y = rng.uniform(0, SIZE), rng.uniform(0, SIZE)
            for j in range(rng.randint(1, 4)):
                strokes.append(ribbon(x + j*rng.uniform(3.5, 7.5), y + rng.uniform(-23, 23),
                                      math.pi/2 + rng.uniform(-.027,.027), rng.uniform(30, 188),
                                      rng.uniform(1.1, 5.3), rng.uniform(-3.8, 3.8), rng.randint(114, 251), rng, 2))
    else:
        # Espirales abiertas. Cada brazo se afila y se puede juntar al de la célula contigua.
        for _ in range(37):
            x, y = rng.uniform(0, SIZE), rng.uniform(0, SIZE)
            rx, ry = rng.uniform(12, 47), rng.uniform(7, 25)
            start = rng.uniform(-math.pi, math.pi)
            for _ in range(rng.randint(1, 3)):
                extent = rng.uniform(1.6, 4.5)
                width = rng.uniform(1.7, 4.3)
                points = []
                for sign, inds in [(1, range(29)), (-1, range(28,-1,-1))]:
                    for i in inds:
                        t = i/28
                        a = start+extent*t
                        offset = sign*width*max(0,math.sin(t*math.pi))**.66
                        points.append((x+(rx*(1-.55*t)+offset)*math.cos(a),
                                       y+(ry*(1-.65*t)+offset)*math.sin(a)))
                level = rng.randint(165,252)
                color = f"#{level:02x}{level:02x}{level:02x}"
                strokes.append(f'<polygon fill="{color}" points="'+' '.join(f'{a:.2f},{b:.2f}' for a,b in points)+'"/>')
                start += extent + .45
    groups = ''.join(f'<use href="#tile" xlink:href="#tile" x="{i*SIZE}" y="{j*SIZE}"/>' for i in (-1,0,1) for j in (-1,0,1))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}"><rect width="100%" height="100%"/>'
            f'<defs><g id="tile">{"".join(strokes)}</g></defs>{groups}</svg>')


def main():
    with tempfile.TemporaryDirectory() as directory:
        paths = []
        for i in range(3):
            svg = Path(directory)/f'canal{i}.svg'
            png = svg.with_suffix('.png')
            svg.write_text(channel(i), encoding='utf8')
            subprocess.run(['magick', '-background', 'black', '-density', '192', str(svg), '-resize',
                            f'{SIZE}x{SIZE}!', '-alpha', 'off', '-colorspace', 'gray', '-depth', '8', str(png)], check=True)
            paths.append(str(png))
        subprocess.run(['magick', *paths, '-set', 'colorspace', 'sRGB', '-combine',
                        '-strip', '-depth', '8', 'PNG24:'+str(DEST)], check=True)


if __name__ == '__main__':
    main()
