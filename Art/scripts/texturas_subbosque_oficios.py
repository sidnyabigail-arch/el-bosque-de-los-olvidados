"""Pinturas repetibles de los oficios de C11 para muebles, tejas y muros.

El color local procede del material de cada pieza. Estos mapas casi neutros
contienen las marcas del oficio: las pasadas de garlopa en el roble, el corte
de la pizarra, la llana del enlucido y los pequeños desconchados de la piedra.
"""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import math
import subprocess

from texturas_subbosque import OUT, SIZE, path, stroke


def valor(brillo, sesgo=(0, 0, 0)):
    return '#' + ''.join(f'{max(0, min(255, round(brillo + canal))):02x}' for canal in sesgo)


def fondo(brillo, sesgo=(0, 0, 0)):
    return f'<rect width="{SIZE}" height="{SIZE}" fill="{valor(brillo, sesgo)}"/>'


def calco(elemento, x0, y0, margen):
    """Repite las pinceladas que salen del borde en la orilla contigua."""
    dx, dy = [0], [0]
    if x0 < margen:
        dx.append(SIZE)
    if x0 > SIZE - margen:
        dx.append(-SIZE)
    if y0 < margen:
        dy.append(SIZE)
    if y0 > SIZE - margen:
        dy.append(-SIZE)
    return ''.join(f'<g transform="translate({x},{y})">{elemento}</g>' for x in dx for y in dy)


def roble():
    rng = Random(112901)
    trazos = [fondo(230, (4, 2, -1))]
    # Las fibras se abren al pasar por el nudo, y se cierran de nuevo río abajo.
    # Seno integral en los dos bordes. El mapa admite vigas más largas que la loseta.
    nudos = [(127, 186, 46, 12), (386, 353, 29, 8)]
    def hebra(x, y):
        onda = 3.3 * math.sin(math.tau * x / SIZE + y * .021)
        onda += 1.9 * math.sin(2 * math.tau * x / SIZE - y * .028)
        for cx, cy, ancho, alto in nudos:
            dx = (x - cx + SIZE / 2) % SIZE - SIZE / 2
            dy = (y - cy + SIZE / 2) % SIZE - SIZE / 2
            onda += math.copysign(alto, dy) * math.exp(-((dx / ancho) ** 2 + (dy / (alto * 2.3)) ** 2))
        return y + onda
    for i in range(67):
        y = i * SIZE / 67 + rng.uniform(-1.8, 1.8)
        a = rng.uniform(0, SIZE)
        largo = rng.uniform(30, 182)
        cnt = max(5, int(largo / 7))
        medio = [(a + largo * j / cnt, hebra(a + largo * j / cnt, y)) for j in range(cnt + 1)]
        ancho = rng.uniform(.6, 2.2)
        silueta = [(x, v - ancho * math.sin(math.pi * j / cnt)) for j, (x, v) in enumerate(medio)]
        silueta += list(reversed(medio))
        tinta = valor(rng.choice((180, 196, 211, 216, 245, 249)), (3, 0, -4))
        forma = path(silueta, tinta)
        trazos += [f'<g transform="translate({ox},{oy})">{forma}</g>'
                   for ox in (0, -SIZE) for oy in (0, SIZE, -SIZE)]
    for cx, cy, ancho, alto in nudos:
        for i, fuerza in enumerate((207, 239, 190, 228, 176)):
            escala = 1 - i * .18
            pts = []
            for j in range(33):
                ang = math.tau * j / 32
                x = ancho * escala * math.cos(ang)
                y = alto * escala * math.sin(ang) * (.78 + .18 * math.cos(ang))
                pts.append((cx + x, cy + y + 1.8 * math.sin(x / ancho * 1.6)))
            trazos.append(stroke(pts, valor(fuerza, (3, 0, -3)), 1.5 if i < 4 else 2.7))
    return ''.join(trazos)


def laja():
    rng = Random(112902)
    trazos = [fondo(230, (-1, 0, 4))]
    # Bandas cortadas por el eje de exfoliación. El filo superior recoge la luz.
    for i in range(158):
        x, y = rng.uniform(0, SIZE), rng.uniform(0, SIZE)
        ancho, alto = rng.uniform(8, 64), rng.uniform(1.5, 11)
        inclinacion = rng.uniform(-.32, -.13)
        figura = [(x, y), (x + ancho * .24, y - alto * .34),
                  (x + ancho * .73, y + ancho * inclinacion - alto * .20),
                  (x + ancho, y + ancho * inclinacion),
                  (x + ancho * .72, y + ancho * inclinacion + alto * .61),
                  (x + ancho * .26, y + alto * .5)]
        hojita = path(figura, valor(rng.choice((210, 217, 222, 235, 240)), (-2, 0, 4)))
        if i % 4 == 0:
            hojita += stroke(figura[1:4], valor(249, (-3, 0, 3)), 1.3)
        trazos.append(calco(hojita, x, y, 70))
    return ''.join(trazos)


def cal():
    rng = Random(112903)
    trazos = [fondo(243, (2, 0, -2))]
    for i in range(182):
        x, y = rng.uniform(0, SIZE), rng.uniform(0, SIZE)
        ancho, alto = rng.uniform(11, 62), rng.uniform(3.6, 15)
        ang = rng.uniform(-1.4, 1.4)
        punta = [(0, .45), (.20, -.09), (.69, -.34), (1, -.22), (.90, .20), (.36, .43)]
        pts = [(x + u * ancho * math.cos(ang) - v * alto * math.sin(ang),
                y + u * ancho * math.sin(ang) + v * alto * math.cos(ang)) for u, v in punta]
        trazos.append(calco(path(pts, valor(rng.choice((231, 236, 240, 247, 250)), (2, 0, -2))), x, y, 65))
    for x, y in [(121, 63), (375, 268), (45, 419)]:
        puntos = [(x, y)]
        for i in range(rng.randint(3, 5)):
            x += rng.uniform(-7, 7)
            y += rng.uniform(3.5, 9)
            puntos.append((x, y))
        trazos.append(stroke(puntos, valor(211), 1.1))
        trazos.append(stroke([puntos[1], (puntos[1][0] + 6, puntos[1][1] + 4)], valor(222), .85))
    return ''.join(trazos)


def piedra_labrada():
    rng = Random(112904)
    trazos = [fondo(229, (0, 0, 2))]
    for i in range(190):
        x, y = rng.uniform(0, SIZE), rng.uniform(0, SIZE)
        ancho = rng.uniform(6, 32)
        alto = rng.uniform(2, 9)
        pts = [(x, y), (x + ancho * .27, y - alto * .37),
               (x + ancho, y - alto * .12), (x + ancho * .65, y + alto * .35),
               (x + ancho * .13, y + alto * .63)]
        marca = path(pts, valor(rng.choice((206, 214, 221, 234, 239)), (-1, 0, 2)))
        if i % 7 == 0:
            marca += stroke(pts[:3], valor(246), .9)
        trazos.append(calco(marca, x, y, 33))
    return ''.join(trazos)


def main():
    dibujos = {'Roble cepillado': roble, 'Láminas de pizarra': laja,
               'Cal de las fachadas': cal, 'Talla de los sillares': piedra_labrada}
    destino = Path(OUT)
    destino.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as carpeta:
        for nombre, pintar in dibujos.items():
            svg = Path(carpeta) / 'pigmento.svg'
            svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}">{pintar()}</svg>')
            subprocess.run(['magick', str(svg), '-strip', 'PNG24:' + str(destino / (nombre + '.png'))], check=True)


if __name__ == '__main__':
    main()
