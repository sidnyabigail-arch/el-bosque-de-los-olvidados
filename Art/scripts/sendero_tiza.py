#!/usr/bin/env python3
"""Marca de tiza del arco del sendero (C01.01): un círculo hecho a mano con una cruz dentro, en trazo de tiza.

Solo biblioteca estándar (sin PIL). Escribe un PNG RGBA de 256 × 256 con fondo transparente; el constructor de
Valdara lo pone sobre la cara lisa del tronco de Arbol_Arco_Este. Sin letras.

Uso: python3 Art/scripts/sendero_tiza.py <salida.png> [vista_sobre_corteza.png]
"""
import math
import random
import struct
import sys
import zlib

N = 256


def hash_noise(x, y, seed):
    """Ruido de valor en [0, 1] sobre una rejilla entera, interpolado suave."""
    def h(i, j):
        n = (i * 374761393 + j * 668265263 + seed * 982451653) & 0xFFFFFFFF
        n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = h(xi, yi) + (h(xi + 1, yi) - h(xi, yi)) * sx
    b = h(xi, yi + 1) + (h(xi + 1, yi + 1) - h(xi, yi + 1)) * sx
    return a + (b - a) * sy


def stroke(acc, points, width, rng, pressure=1.0):
    """Trazo de tiza: discos blandos a lo largo de la línea, con el ancho y la presión variando."""
    for k in range(1, len(points)):
        (x0, y0), (x1, y1) = points[k - 1], points[k]
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / 0.8))
        for s in range(steps):
            t = s / steps
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            r = width * (0.75 + 0.35 * rng.random())
            p = pressure * (0.7 + 0.3 * rng.random())
            ri = int(r) + 2
            for j in range(int(y) - ri, int(y) + ri + 1):
                if j < 0 or j >= N:
                    continue
                for i in range(int(x) - ri, int(x) + ri + 1):
                    if i < 0 or i >= N:
                        continue
                    d = math.hypot(i - x, j - y) / r
                    if d >= 1:
                        continue
                    v = p * (1 - d * d)
                    idx = j * N + i
                    if v > acc[idx]:
                        acc[idx] = v


def wobbly(points, rng, amount):
    """Une los puntos con una línea temblorosa, como hecha a pulso: desvío lento a lo largo del trazo."""
    out = []
    seed = rng.randrange(1 << 16)
    walked = 0.0
    for k in range(1, len(points)):
        (x0, y0), (x1, y1) = points[k - 1], points[k]
        seg = math.hypot(x1 - x0, y1 - y0)
        n = max(2, int(seg / 3))
        nx, ny = -(y1 - y0), x1 - x0
        nl = math.hypot(nx, ny) or 1
        nx, ny = nx / nl, ny / nl
        for s in range(n):
            t = s / n
            d = walked + seg * t
            w = (hash_noise(d * 0.035, 0.5, seed) - 0.5) * 2 * amount + (hash_noise(d * 0.2, 3.5, seed) - 0.5) * amount * 0.5
            out.append((x0 + (x1 - x0) * t + nx * w, y0 + (y1 - y0) * t + ny * w))
        walked += seg
    out.append(points[-1])
    return out


def build(seed=11):
    rng = random.Random(seed)
    acc = [0.0] * (N * N)
    cx, cy = 128, 132
    # Círculo de una sola pasada, algo achatado y torcido, que se pasa de largo al cerrar.
    circle = []
    start = math.radians(205)
    for k in range(0, 67):
        a = start - math.radians(k * 6.0)
        rx, ry = 90 + 3 * math.sin(a + 1.1), 82 + 3 * math.cos(a * 0.5)
        circle.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    stroke(acc, wobbly(circle, rng, 4.0), 6.5, rng, 0.95)
    # La cruz, de dos trazos algo torcidos.
    stroke(acc, wobbly([(cx - 50, cy - 47), (cx + 1, cy + 2), (cx + 46, cy + 50)], rng, 2.2), 6.0, rng, 1.0)
    stroke(acc, wobbly([(cx + 47, cy - 52), (cx - 3, cy - 1), (cx - 48, cy + 46)], rng, 2.2), 5.6, rng, 0.85)

    pixels = bytearray()
    for j in range(N - 1, -1, -1):   # PNG va de arriba abajo; la textura se lee con y hacia arriba
        pixels.append(0)
        for i in range(N):
            v = acc[j * N + i]
            # Grano de la tiza: la corteza asoma por los huecos del trazo.
            g = 0.6 * hash_noise(i * 0.9, j * 0.9, seed) + 0.4 * hash_noise(i * 0.27, j * 0.27, seed + 7)
            a = max(0.0, min(1.0, (v * 1.25 - 0.18) * (0.35 + 1.1 * g)))
            a = 0.0 if a < 0.08 else a
            shade = 236 + int(14 * hash_noise(i * 0.5, j * 0.5, seed + 3))
            pixels += bytes((shade, shade, min(255, shade - 6), int(a * 255)))
    return pixels


def write_png(path, pixels, width=N, height=N):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    raw += chunk(b"IDAT", zlib.compress(bytes(pixels), 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(raw)


def preview(path, pixels):
    """La marca sobre un tono de corteza del sendero, para mirarla."""
    out = bytearray()
    for j in range(N):
        out.append(0)
        for i in range(N):
            o = 1 + j * (1 + N * 4) + i * 4
            r, g, b, a = pixels[o], pixels[o + 1], pixels[o + 2], pixels[o + 3] / 255
            br, bg, bb = 92, 66, 46
            out += bytes((int(br + (r - br) * a), int(bg + (g - bg) * a), int(bb + (b - bb) * a), 255))
    write_png(path, out)


if __name__ == "__main__":
    px = build()
    write_png(sys.argv[1], px)
    if len(sys.argv) > 2:
        preview(sys.argv[2], px)
