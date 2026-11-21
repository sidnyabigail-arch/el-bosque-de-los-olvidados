"""Volumen de niebla del Pantano. Generar con python3 Art/scripts/pantano_vapor.py.

R da la densidad; G y B son dos campos continuos para deformar sus coordenadas.
El shader aporta el color. Unity lee las 64 rebanadas del PNG como Texture3D.
Sólo se necesita la biblioteca estándar. --comprobar mide el volumen cuantizado.
"""
import argparse
import math
import random
import statistics
import struct
import zlib
from array import array
from pathlib import Path

SIZE = 64
DEST = Path(__file__).resolve().parents[2] / 'ElBosque/Assets/_Project/Art/Textures/Pantano/Vapor.png'


def periodic_axis(cells, phase):
    axis = []
    for voxel in range(SIZE):
        t = (voxel + 0.5) * cells / SIZE + phase
        lower = math.floor(t)
        f = t - lower
        # Easing de Perlin, derivada y curvatura continuas al pasar la costura.
        fraction = f ** 3 * (f * (6 * f - 15) + 10)
        axis.append((lower % cells, (lower + 1) % cells, fraction))
    return axis


def fbm(octaves, seed):
    rng = random.Random(seed)
    field = array('f', [0.0]) * SIZE ** 3
    for cells, weight in octaves:
        # Estratificar los valores evita un sesgo global con sólo 3–4 celdas.
        lattice = [(i + 0.5) / cells ** 3 for i in range(cells ** 3)]
        rng.shuffle(lattice)
        xs, ys, zs = [periodic_axis(cells, rng.random() * cells) for _ in range(3)]
        planes = []
        for layer in range(cells):
            plane = []
            for y0, y1, fy in ys:
                row0 = (layer * cells + y0) * cells
                row1 = (layer * cells + y1) * cells
                for x0, x1, fx in xs:
                    a = lattice[row0 + x0] * (1 - fx) + lattice[row0 + x1] * fx
                    b = lattice[row1 + x0] * (1 - fx) + lattice[row1 + x1] * fx
                    plane.append(a + (b - a) * fy)
            planes.append(plane)
        for z, (z0, z1, fz) in enumerate(zs):
            offset = z * SIZE ** 2
            for i, (a, b) in enumerate(zip(planes[z0], planes[z1])):
                field[offset + i] += weight * (a + (b - a) * fz)
    return bytes(round(255 * v) for v in field)


def write_volume(path, channels):
    data = bytearray(3 * SIZE ** 3)
    for c, values in enumerate(channels):
        data[c::3] = values
    stride = SIZE * 3
    # Flipbook de una columna. Filtro Sub por fila para comprimir las rampas suaves.
    scanlines = bytearray()
    for offset in range(0, len(data), stride):
        row = data[offset:offset + stride]
        scanlines.append(1)
        scanlines.extend(row[:3])
        scanlines.extend((v - prev) & 255 for v, prev in zip(row[3:], row))

    def chunk(tag, content):
        return struct.pack('>I', len(content)) + tag + content + struct.pack('>I', zlib.crc32(tag + content))

    header = struct.pack('>IIBBBBB', SIZE, SIZE ** 2, 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(scanlines, 9)) + chunk(b'IEND', b'')
    if not path.exists() or path.read_bytes() != png:
        path.write_bytes(png)


def verify(channels):
    for name, data in zip('RGB', channels):
        print(f'{name}: min {min(data)}, max {max(data)}, media {statistics.mean(data)/255:.4f}.')
        assert abs(statistics.mean(data) / 255 - 0.5) < 0.005
        # El salto medio en la costura se compara con todas las diferencias
        # entre vecinos paralelos del mismo volumen. Repetir la última muestra
        # produciría una franja estancada de un vóxel al filtrar.
        for axis, stride in zip('XYZ', (1, SIZE, SIZE ** 2)):
            seams, rest = [], []
            for k, value in enumerate(data):
                a = (k // stride) % SIZE
                adjacent = k + stride if a < SIZE - 1 else k - (SIZE - 1) * stride
                (rest if a < SIZE - 1 else seams).append(abs(value - data[adjacent]))
            ratio = statistics.mean(seams) / statistics.mean(rest)
            print(f'  {axis}: paso costura / paso interior {ratio:.3f}')
            assert 0.3 < ratio < 2
    for pair, a, b in [('RG', 0, 1), ('RB', 0, 2), ('GB', 1, 2)]:
        rho = statistics.correlation(channels[a], channels[b])
        print(f'  {pair}: correlación {rho:+.4f}')
        assert abs(rho) < 0.15


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--comprobar', action='store_true')
    parser.add_argument('--salida', type=Path, default=DEST)
    args = parser.parse_args()
    fields = [
        fbm([(4, .70), (8, .23), (16, .07)], 61071),
        fbm([(3, .72), (7, .28)], 323),
        fbm([(4, .70), (9, .30)], 4724),
    ]
    if args.comprobar:
        verify(fields)
    write_volume(args.salida, fields)
