"""Texturas pintadas por código del taller de Timo (R8b): cobre martillado, latón, hierro, esmalte desconchado, hollín del
nicho, marfil y la cinta violeta. Teselan (ruido espectral) y cubren 1 m cada una. Método de la viñeta de Valdara
(Art/Valdara/comparacion-palanca/A/lib_texturas.py), sin servicios externos ni IA.

    ~/blender/blender --background --factory-startup --python Art/Valdara/pueblo-vivo/timo/texturas_timo.py -- <carpeta> [hoja.png]
"""
import os
import sys

import bpy
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "comparacion-palanca", "A"))
from lib_texturas import _col, mezcla, rejilla, ruido, sm  # noqa: E402

N = 512


def celdas(rng, cuantas):
    """Distancia (en píxeles) al centro más cercano y al segundo, en el toro de la textura, y a qué centro pertenece."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    d1 = np.full((N, N), 1e9, np.float32)
    d2 = np.full((N, N), 1e9, np.float32)
    quien = np.zeros((N, N), np.int32)
    cx = np.zeros((N, N), np.float32)
    cy = np.zeros((N, N), np.float32)
    for i in range(cuantas):
        px, py = rng.random() * N, rng.random() * N
        dx = (x - px + N / 2) % N - N / 2
        dy = (y - py + N / 2) % N - N / 2
        d = np.sqrt(dx * dx + dy * dy)
        menor = d < d1
        d2 = np.where(menor, d1, np.minimum(d2, d))
        quien = np.where(menor, i, quien)
        cx = np.where(menor, dx, cx)
        cy = np.where(menor, dy, cy)
        d1 = np.where(menor, d, d1)
    return d1, d2, quien, cx, cy


def aranazos(rng, cuantos, largo=(14, 46)):
    """Rayas finas y cortas, como trazos de pincel claro."""
    out = np.zeros((N, N), np.float32)
    for _ in range(cuantos):
        x, y = rng.random() * N, rng.random() * N
        a = rng.uniform(-0.6, 0.6)
        n = int(rng.uniform(*largo))
        for k in range(n):
            t = k / max(n - 1, 1)
            peso = np.sin(np.pi * t)
            for off in (-1, 0, 1):
                px, py = int(x + np.cos(a) * k) % N, int(y + np.sin(a) * k + off) % N
                out[py, px] = max(out[py, px], peso * (1.0 if off == 0 else 0.45))
    return out


def tex_cobre():
    rng = np.random.default_rng(701)
    g1, g2, g3 = ruido(N, 2.3, rng), ruido(N, 1.5, rng), ruido(N, 0.7, rng)
    col = mezcla(_col((0.60, 0.30, 0.17)), _col((0.76, 0.43, 0.24)), sm(g1 * 0.5 + 0.5, 0.15, 0.85))
    # martillado: cada abolladura con su media luna clara arriba y oscura abajo
    d1, d2, quien, dx, dy = celdas(rng, 190)
    luz = np.clip(-(dy / (d1 + 1e-3)), -1, 1) * sm(d1, 3, 14)
    col = col * (1 + 0.20 * luz[..., None])
    junta = sm(3.2 - (d2 - d1), 0, 3.2)
    col = col * (1 - 0.16 * junta[..., None])
    patina = sm(ruido(N, 2.6, rng) + 0.45 * ruido(N, 1.1, rng), 0.85, 1.7)
    col = mezcla(col, _col((0.37, 0.19, 0.13)), sm(ruido(N, 2.4, rng), 0.3, 1.6) * 0.55)
    col = mezcla(col, _col((0.26, 0.47, 0.39)) * (1 + 0.15 * g3[..., None]), patina * 0.85)
    chorreo = sm(ruido(N, 1.8, rng, ax=1.0, ay=14), 1.1, 2.3)
    col = mezcla(col, _col((0.30, 0.40, 0.33)), chorreo * 0.45)
    col = col * (1 + 0.55 * aranazos(rng, 46)[..., None]) * (1 + 0.05 * g2[..., None] + 0.03 * g3[..., None])
    return col


def tex_laton():
    rng = np.random.default_rng(702)
    g1, g2, g3 = ruido(N, 2.2, rng), ruido(N, 1.3, rng), ruido(N, 0.6, rng)
    col = mezcla(_col((0.66, 0.48, 0.19)), _col((0.84, 0.66, 0.30)), sm(g1 * 0.5 + 0.5, 0.2, 0.8))
    col = mezcla(col, _col((0.40, 0.29, 0.13)), sm(g2, 0.7, 2.0) * 0.6)
    col = mezcla(col, _col((0.30, 0.38, 0.24)), sm(ruido(N, 2.8, rng), 1.2, 2.1) * 0.5)
    col = col * (1 + 0.6 * aranazos(rng, 70)[..., None]) * (1 + 0.05 * g3[..., None])
    return col


def tex_hierro():
    rng = np.random.default_rng(703)
    g1, g2, g3 = ruido(N, 2.3, rng), ruido(N, 1.2, rng), ruido(N, 0.5, rng)
    col = _col((0.23, 0.22, 0.25)) * (1 + 0.20 * g1[..., None] + 0.08 * g3[..., None])
    d1, d2, quien, dx, dy = celdas(rng, 150)
    col = col * (1 + 0.16 * (np.clip(-(dy / (d1 + 1e-3)), -1, 1) * sm(d1, 3, 14))[..., None])
    orin = sm(ruido(N, 2.7, rng) * 0.6 + ruido(N, 1.1, rng) * 0.4, 0.55, 1.5)
    col = mezcla(col, _col((0.45, 0.25, 0.13)) * (1 + 0.2 * g2[..., None]), orin * 0.8)
    col = col * (1 + 0.9 * aranazos(rng, 40)[..., None])
    return col


def tex_esmalte():
    """Esmalte verdeazulado a brochazos, con desconchones que enseñan el hierro y su cerco de óxido."""
    rng = np.random.default_rng(704)
    g1, g3 = ruido(N, 2.2, rng), ruido(N, 0.5, rng)
    pincel = ruido(N, 1.7, rng, ax=1.0, ay=7)
    col = mezcla(_col((0.13, 0.31, 0.36)), _col((0.22, 0.46, 0.47)), sm(g1 * 0.5 + 0.5, 0.2, 0.8))
    col = col * (1 + 0.07 * pincel[..., None] + 0.03 * g3[..., None])
    mancha = ruido(N, 2.1, rng) + 0.35 * ruido(N, 0.9, rng)
    cerco = sm(mancha, 1.55, 1.75)
    chip = sm(mancha, 1.85, 1.98)
    col = mezcla(col, _col((0.60, 0.40, 0.22)), cerco * 0.85)
    col = mezcla(col, _col((0.17, 0.15, 0.16)), chip)
    col = col * (1 + 0.45 * aranazos(rng, 55)[..., None])
    return col


def tex_nicho():
    rng = np.random.default_rng(705)
    g1, g2 = ruido(N, 2.0, rng), ruido(N, 0.8, rng)
    return _col((0.060, 0.047, 0.060)) * (1 + 0.35 * g1[..., None] + 0.18 * g2[..., None])


def tex_marfil():
    rng = np.random.default_rng(706)
    g1, g2, g3 = ruido(N, 2.4, rng), ruido(N, 1.2, rng), ruido(N, 0.4, rng)
    col = _col((0.84, 0.76, 0.58)) * (1 + 0.05 * g1[..., None] + 0.03 * g2[..., None] + 0.04 * g3[..., None])
    return mezcla(col, _col((0.62, 0.48, 0.30)), sm(ruido(N, 2.8, rng), 1.0, 2.2) * 0.4)


def tex_cinta():
    """Tela violeta de la cinta de Pip: trama visible y brillo de raso en bandas."""
    rng = np.random.default_rng(707)
    x, y = rejilla(N)
    g1, g2 = ruido(N, 2.2, rng), ruido(N, 0.6, rng)
    trama = 0.5 * np.sin(2 * np.pi * x * 90) + 0.5 * np.sin(2 * np.pi * y * 90)
    col = mezcla(_col((0.42, 0.20, 0.62)), _col((0.62, 0.37, 0.84)), sm(g1 * 0.5 + 0.5, 0.2, 0.8))
    banda = sm(np.sin(2 * np.pi * (x * 7 + y * 3 + 0.2 * g1)), 0.55, 1.0)
    col = mezcla(col, _col((0.78, 0.60, 0.95)), banda * 0.45)
    return col * (1 + 0.07 * trama[..., None] + 0.03 * g2[..., None])


TODAS = {"TimoCobre": tex_cobre, "TimoLaton": tex_laton, "TimoHierro": tex_hierro, "TimoEsmalte": tex_esmalte,
         "TimoNicho": tex_nicho, "TimoMarfil": tex_marfil, "TimoCinta": tex_cinta}


def guarda(ruta, rgb):
    alto, ancho = rgb.shape[:2]
    px = np.dstack([np.clip(rgb, 0, 1), np.ones((alto, ancho))]).astype(np.float32)[::-1]
    im = bpy.data.images.new(os.path.basename(ruta), ancho, alto, alpha=True)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = ruta
    im.file_format = "PNG"
    im.save()


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    carpeta = os.path.abspath(args[0])
    os.makedirs(carpeta, exist_ok=True)
    hechas = []
    for nombre, f in TODAS.items():
        rgb = np.broadcast_to(f(), (N, N, 3)).astype(np.float32)
        guarda(os.path.join(carpeta, nombre + ".png"), rgb)
        hechas.append(np.clip(rgb, 0, 1))
        print("[textura]", nombre, "media %.2f %.2f %.2f" % tuple(rgb.reshape(-1, 3).mean(0)))
    if len(args) > 1:   # hoja de contacto: cuatro por fila
        while len(hechas) % 4:
            hechas.append(np.zeros((N, N, 3), np.float32))
        filas = [np.concatenate(hechas[i:i + 4], axis=1) for i in range(0, len(hechas), 4)]
        guarda(os.path.abspath(args[1]), np.concatenate(filas, axis=0))


main()
