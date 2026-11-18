"""Kit de monumentos y maquinaria narrativa del Pantano del Olvido."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pantano_base import *  # noqa: F401,F403,E402


def coro_plataforma():
    p = piece("Coro_Plataforma")
    for r0, r1, y0, y1 in ((5.1, 6.3, 0.0, 0.28), (4.1, 5.1, 0.28, 0.50)):
        p.lathe([(r0, y0), (r1, y0), (r1, y1), (r0, y1)], "PiedraPantano", center=(0, 0, 0), segments=32, smooth=False)
    p.lathe([(3.85, 0.48), (3.70, 0.64), (0.0, 0.66)], "FangoPantano", center=(0, 0, 0), segments=40, smooth=True)
    for a in (25, 145, 265):
        p.push(dx=4.15 * math.cos(math.radians(a)), dz=4.15 * math.sin(math.radians(a)), yaw=a - 90)
        p.box(-0.22, 0.22, 0.45, 2.5, -0.20, 0.20, "PiedraPantano")
        p.box(-0.30, 0.30, 2.30, 2.72, -0.26, 0.26, "PiedraMusgo")
        p.pop()
    return p


def coro_mascaras():
    p = piece("Coro_Mascaras")
    # Three faces are placed as explicit silhouettes around the platform.
    for i, (x, z, yaw, s) in enumerate(((0, 3.0, 180, 1.10), (-2.7, -1.45, 60, 0.92), (2.7, -1.45, -60, 0.92))):
        p.push(dx=x, dz=z, yaw=yaw, scale=s)
        p.blob((0, 1.5, 0), 0.72, "MascaraPantano", scale=(0.78, 1.0, 0.30), seed=80 + i, jitter=0.08, subdivisions=2, smooth=True)
        p.frustum((-0.32, 1.42, -0.28), (0, 0, 1), 0.13, 0.06, 0.17, 8, "MascaraLuz", smooth=True)
        p.frustum((0.32, 1.42, -0.28), (0, 0, 1), 0.13, 0.06, 0.17, 8, "MascaraLuz", smooth=True)
        p.box(-0.18, 0.18, 1.08, 1.18, -0.36, -0.25, "MascaraLuz")
        p.pop()
    return p


def raices_maquina():
    p = piece("Coro_Raices_Maquina")
    for a in range(0, 360, 45):
        r = 2.7
        aa = math.radians(a)
        root(p, [(0, 0.55, 0), (r * 0.45 * math.cos(aa), 0.25, r * 0.45 * math.sin(aa)), (r * math.cos(aa), 0.08, r * math.sin(aa)), (r * 1.3 * math.cos(aa), 0.02, r * 1.3 * math.sin(aa))], [0.30, 0.25, 0.12, 0.0], "RaizVoz")
    for a in range(0, 360, 60):
        aa = math.radians(a)
        p.frustum((2.9 * math.cos(aa), 0.55, 2.9 * math.sin(aa)), (0, 1, 0), 0.13, 0.09, 0.8, 8, "MetalPantano")
        p.lathe([(0.16, 1.35), (0.24, 1.42), (0.0, 1.58)], "LuzFriaPantano", center=(2.9 * math.cos(aa), 0, 2.9 * math.sin(aa)), segments=8, smooth=True)
    return p


def tocon_detector():
    p = piece("Tocon_Detector")
    p.frustum((0, 0, 0), (0, 1, 0), 2.1, 1.55, 1.05, 18, "CortezaPantano", smooth=True)
    p.lathe([(1.45, 1.05), (1.25, 1.18), (0.0, 1.22)], "MusgoPantano", center=(0, 0, 0), segments=18, smooth=True)
    for a in range(0, 360, 60):
        aa = math.radians(a)
        root(p, [(0, 0.15, 0), (1.15 * math.cos(aa), 0.16, 1.15 * math.sin(aa)), (2.8 * math.cos(aa), 0.03, 2.8 * math.sin(aa))], [0.20, 0.13, 0.0], "RaizVoz")
    p.frustum((0, 1.22, 0), (0, 1, 0), 0.20, 0.13, 0.65, 10, "MetalPantano")
    p.lathe([(0.20, 1.87), (0.38, 2.04), (0.0, 2.30)], "LuzFriaPantano", center=(0, 0, 0), segments=12, smooth=True)
    return p


coro_plataforma(); coro_mascaras(); raices_maquina(); tocon_detector()
finish(collection_name="PantanoMonumentos", view="iso")
