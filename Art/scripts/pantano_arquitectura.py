"""Kit de arquitectura del Pantano del Olvido."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pantano_base import *  # noqa: F401,F403,E402


def pasarela_tramo():
    p = piece("Pasarela_Tramo")
    for i in range(5):
        x0, x1 = -1.20 + i * 0.48, -0.78 + i * 0.48
        p.box(x0, x1, 0.0, 0.16, -0.70, 0.70, "MaderaPantano")
    for x in (-1.1, 1.1):
        post(p, x, -0.58); post(p, x, 0.58)
    rope(p, [(-1.1, 0.62, -0.58), (0, 0.53, -0.72), (1.1, 0.62, -0.58)])
    rope(p, [(-1.1, 0.62, 0.58), (0, 0.53, 0.72), (1.1, 0.62, 0.58)])
    return p


def pasarela_curva():
    p = piece("Pasarela_Curva")
    pts = [(2.2 * math.cos(math.radians(-50 + i * 10)), 2.2 * math.sin(math.radians(-50 + i * 10))) for i in range(11)]
    for i in range(len(pts) - 1): plank(p, pts[i], pts[i + 1], 1.45, 0.16, "MaderaPantano")
    for i in range(0, len(pts), 2):
        post(p, pts[i][0] - 0.68 * math.cos(math.radians(-50 + i * 10)), pts[i][1] - 0.68 * math.sin(math.radians(-50 + i * 10)))
    rope(p, [(x - 0.68 * math.cos(math.radians(-50 + i * 10)), 0.62, z - 0.68 * math.sin(math.radians(-50 + i * 10))) for i, (x, z) in enumerate(pts)], [0.028] * len(pts))
    return p


def puente_roto():
    p = piece("Puente_Roto")
    plank(p, (-1.6, 0), (-0.25, 0), 1.6, 0.16, "MaderaPantano")
    plank(p, (0.55, 0), (1.35, 0), 1.6, 0.16, "MaderaHumeda")
    for x in (-1.4, 1.15): post(p, x, -0.62, 0.75)
    rope(p, [(-1.4, 0.58, -0.62), (-0.5, 0.40, -0.62)], [0.03, 0.03])
    rope(p, [(0.75, 0.40, 0.62), (1.15, 0.58, 0.62)], [0.03, 0.03])
    return p


def refugio():
    p = piece("Refugio_Tablas")
    p.box(-2.4, 2.4, 0, 2.5, -1.55, -1.35, "MaderaPantano")
    p.box(-2.4, -2.2, 0, 2.2, -1.4, 1.4, "MaderaHumeda")
    p.box(2.2, 2.4, 0, 2.2, -1.4, 1.4, "MaderaHumeda")
    p.box(-2.4, 2.4, 0, 2.2, 1.25, 1.45, "MaderaHumeda")
    p.box(-2.65, 2.65, 2.2, 2.45, -1.7, 1.7, "MaderaClara")
    p.box(-1.0, 1.0, 0.55, 1.45, -1.48, -1.30, "LuzPantano")
    lantern(p, 0, 2.25, -1.52, 1.0)
    return p


def laboratorio():
    p = piece("Laboratorio_Fachada")
    p.box(-3.2, 3.2, 0, 3.2, -2.3, -2.0, "PiedraPantano")
    p.box(-3.2, -2.9, 0, 2.4, -2.0, 1.8, "MaderaHumeda")
    p.box(2.9, 3.2, 0, 2.4, -2.0, 1.8, "MaderaHumeda")
    p.box(-2.9, 2.9, 0, 2.4, 1.55, 1.8, "MaderaHumeda")
    p.hull([(-3.4, 2.3, -2.2), (3.4, 2.3, -2.2), (3.4, 2.3, 1.9), (-3.4, 2.3, 1.9), (0, 4.15, -1.9), (0, 4.15, 1.6)], "MaderaHumeda")
    p.box(-0.52, 0.52, 0.65, 1.8, -2.15, -2.02, "MaderaClara")
    for x in (-2.15, 2.15):
        p.box(x - 0.33, x + 0.33, 0.8, 1.65, -2.18, -2.02, "VidrioPantano")
    # Anexo acristalado curvo. Las costillas quedan separadas para que la silueta lea desde lejos.
    for i in range(7):
        a = math.radians(-75 + i * 25)
        x, z = 4.2 + 1.8 * math.cos(a), -0.25 + 1.8 * math.sin(a)
        p.frustum((x, 0.0, z), (0, 1, 0), 0.07, 0.05, 3.0, 8, "MaderaClara")
    p.sweep([(2.7, 3.05, -1.95), (4.2, 3.05, -2.0), (5.5, 3.05, -1.1), (5.8, 3.05, 0.1), (5.4, 3.05, 1.1), (4.3, 3.05, 1.55), (2.7, 3.05, 1.55)], [0.10] * 7, "MaderaClara", segments=8)
    p.box(2.75, 5.55, 0.45, 2.75, -1.65, 1.55, "VidrioPantano")
    p.lathe([(0.10, 3.2), (0.32, 3.4), (0.0, 3.7)], "LuzFriaPantano", center=(1.0, 0, 0.2), segments=10, smooth=True)
    return p


def taller_embarcadero():
    p = piece("Taller_Embarcadero")
    p.box(-2.8, 2.8, 0, 0.16, -1.75, 1.75, "MaderaHumeda")
    p.box(-2.8, 2.8, 0.15, 2.2, 1.45, 1.75, "MaderaClara")
    p.box(-2.8, -2.55, 0.15, 2.0, -1.75, 1.45, "MaderaHumeda")
    p.box(2.55, 2.8, 0.15, 2.0, -1.75, 1.45, "MaderaHumeda")
    for x, z in [(-1.8, -1.5), (-0.8, -1.2), (0.3, -1.45), (1.4, -1.1)]:
        p.box(x - 0.35, x + 0.35, 0.16, 0.85, z - 0.35, z + 0.35, "CajaPantano")
    # Grúa articulada y gancho.
    p.frustum((1.8, 0, 0.85), (0, 1, 0), 0.12, 0.09, 3.2, 8, "MetalOxido")
    p.obox((1.8, 3.0), (4.7, 3.0), 0.16, 0.16, "MetalPantano", y0=2.6)
    p.sweep([(4.7, 2.6, 3.0), (4.7, 1.4, 3.0), (4.55, 0.9, 3.0)], [0.04, 0.03, 0.01], "CuerdaPantano", segments=6)
    lantern(p, 0.0, 2.2, 1.55, 0.9)
    return p


def caja_crate():
    p = piece("Caja_Crate")
    p.box(-0.45, 0.45, 0, 0.7, -0.45, 0.45, "CajaPantano")
    for x in (-0.4, 0.4):
        p.box(x - 0.035, x + 0.035, 0.02, 0.68, -0.47, 0.47, "MaderaClara")
    return p


pasarela_tramo(); pasarela_curva(); puente_roto(); refugio(); laboratorio(); taller_embarcadero(); caja_crate()
finish(collection_name="PantanoArquitectura", view="iso")
