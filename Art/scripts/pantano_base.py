"""Formas comunes de los kits del Pantano del Olvido.

Las piezas siguen la convención de `kit_base.py`: coordenadas Unity locales, sin UV y con claves de
material ASCII. Cada familia importa este módulo y exporta su propio FBX para que Unity pueda sustituir o
recolocar piezas sin rehacer la región completa.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_base import *  # noqa: F401,F403,E402

MATERIALS.update({
    "MaderaPantano": (0.34, 0.18, 0.12), "MaderaHumeda": (0.23, 0.13, 0.11), "MaderaClara": (0.52, 0.31, 0.19),
    "CuerdaPantano": (0.45, 0.32, 0.20), "MetalPantano": (0.20, 0.24, 0.27), "PiedraPantano": (0.30, 0.34, 0.40),
    "PiedraMusgo": (0.32, 0.40, 0.31), "MusgoPantano": (0.30, 0.42, 0.29), "RaizVoz": (0.75, 0.73, 0.68),
    "CortezaPantano": (0.18, 0.13, 0.13), "HojaVioleta": (0.29, 0.25, 0.43), "HojaVioletaLuz": (0.48, 0.38, 0.62),
    "HojaAzul": (0.24, 0.37, 0.46), "JuncoPantano": (0.31, 0.43, 0.44), "NenufarPantano": (0.27, 0.48, 0.39),
    "LotoPantano": (0.78, 0.52, 0.78), "AguaPantano": (0.08, 0.35, 0.43), "FangoPantano": (0.16, 0.22, 0.23),
    "VidrioPantano": (0.30, 0.58, 0.66), "LuzPantano": (1.0, 0.47, 0.11), "LuzFriaPantano": (0.38, 0.78, 0.92),
    "MascaraPantano": (0.49, 0.47, 0.55), "MascaraLuz": (0.72, 0.63, 0.66), "TierraIsla": (0.22, 0.25, 0.22),
    "CajaPantano": (0.44, 0.27, 0.16), "MetalOxido": (0.43, 0.23, 0.15), "PinturaRoja": (0.47, 0.17, 0.20),
})


def plank(p, a, b, width=1.4, height=0.15, mat="MaderaPantano", y=0.0):
    p.obox(a, b, width, height, mat, y0=y)


def post(p, x, z, height=0.85, mat="MaderaHumeda"):
    p.frustum((x, 0.0, z), (0, 1, 0), 0.105, 0.075, height, 8, mat, smooth=True)
    p.lathe([(0.10, height - 0.08), (0.15, height), (0.10, height + 0.08)], mat, center=(x, 0, z), segments=8, smooth=True)


def rope(p, points, radii=None, mat="CuerdaPantano"):
    radii = radii or [0.025] * len(points)
    p.sweep(points, radii, mat, segments=6, smooth=True)


def lantern(p, x=0.0, y=0.9, z=0.0, scale=1.0):
    p.push(dx=x, dy=0.0, dz=z, scale=scale)
    p.frustum((0, 0.0, 0), (0, 1, 0), 0.08, 0.06, 0.50, 8, "MetalPantano")
    p.box(-0.15, 0.15, 0.48, 0.62, -0.15, 0.15, "MetalPantano")
    p.box(-0.105, 0.105, 0.50, 0.60, -0.11, 0.11, "LuzPantano")
    p.lathe([(0.15, 0.62), (0.11, 0.70), (0.0, 0.76)], "MetalPantano", segments=8, smooth=True)
    p.pop()


def root(p, points, radii=None, mat="RaizVoz"):
    radii = radii or [0.30, 0.23, 0.12, 0.0]
    p.sweep(points, radii, mat, segments=8, smooth=True)


def mask_face(p, name, y=0.0, z=0.0, scale=1.0, yaw=0.0):
    p.push(dx=0.0, dy=y, dz=z, yaw=yaw, scale=scale)
    p.blob((0, 1.4, 0), 0.72, "MascaraPantano", scale=(0.78, 1.0, 0.30), seed=31, jitter=0.08, subdivisions=2, smooth=True)
    p.frustum((-0.32, 1.33, -0.26), (0, 0, 1), 0.12, 0.06, 0.15, 8, "MascaraLuz", smooth=True)
    p.frustum((0.32, 1.33, -0.26), (0, 0, 1), 0.12, 0.06, 0.15, 8, "MascaraLuz", smooth=True)
    p.box(-0.18, 0.18, 1.05, 1.16, -0.35, -0.25, "MascaraLuz")
    p.pop()


def cypress(p, x=0.0, z=0.0, scale=1.0, seed=1):
    p.push(dx=x, dz=z, scale=scale)
    p.frustum((0, 0, 0), (0, 1, 0), 0.48, 0.28, 3.6, 10, "CortezaPantano", smooth=True)
    for dx, dz, h, r, s in ((-0.35, 0.1, 2.2, 1.8, seed + 1), (0.4, -0.1, 2.8, 1.65, seed + 2), (0, 0.0, 4.0, 1.9, seed + 3), (0.65, 0.15, 4.1, 1.35, seed + 4)):
        leaf_clump(p, (dx, h, dz), r, "HojaVioleta", light="HojaVioletaLuz", seed=s, leaves=38, leaf_size=0.48, squash=0.58, low=-0.35, core=True, core_mat="HojaAzul", light_share=0.42)
    p.pop()


def reeds(p, x, z, count=10, seed=1, radius=1.2):
    for i in range(count):
        a = 2.39996 * (i + seed)
        r = radius * (0.25 + 0.75 * rand(seed, i))
        xx, zz = x + math.cos(a) * r, z + math.sin(a) * r
        h = 0.8 + 1.0 * rand(seed + 7, i)
        p.sweep([(xx, 0.0, zz), (xx + math.cos(a) * 0.08, h * 0.55, zz + math.sin(a) * 0.08),
                 (xx + math.cos(a + 0.3) * 0.14, h, zz + math.sin(a + 0.3) * 0.14)], [0.022, 0.018, 0.006], "JuncoPantano", segments=5, smooth=True)


def lily(p, x, z, r=0.35, yaw=0.0):
    pts = []
    for i in range(10):
        a = 2 * math.pi * i / 10 + math.radians(yaw)
        rr = r * (0.9 + 0.1 * rand(91, i))
        pts.append((x + rr * math.cos(a), -0.08, z + rr * math.sin(a)))
    p.card(pts, "NenufarPantano", double=True)
    p.lathe([(0.0, -0.04), (0.08, 0.01), (0.0, 0.10)], "LotoPantano", center=(x + 0.10, 0.0, z), segments=8, smooth=True)
