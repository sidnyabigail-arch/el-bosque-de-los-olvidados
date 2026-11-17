"""Prueba de técnica (no es un kit definitivo): un arce de hojas sueltas y un tramo de muro con balaustres."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from kit_base import *  # noqa: E402,F401


def arce(name, seed, main, light, shade, height=6.4, spread=2.0):
    p = piece(name)
    bark = "CortezaOtono"
    fork = (0.05, height * 0.4, 0.0)
    p.sweep([(0, -0.05, 0), (0.08, height * 0.13, 0.05), (-0.1, height * 0.28, 0.1), fork],
            [0.46, 0.33, 0.28, 0.24], bark, segments=9)
    for i in range(5):
        a = seed + i * 2 * math.pi / 5
        c, s = math.cos(a), math.sin(a)
        p.sweep([(c * 0.18, 0.55, s * 0.18), (c * 0.5, 0.16, s * 0.5), (c * 1.0, -0.04, s * 1.0)], [0.17, 0.13, 0.04], bark, segments=6)
    clumps = [((0.2, height * 0.86, 0.0), 1.5)]
    for i in range(4):
        a = seed * 0.7 + i * 2 * math.pi / 4
        clumps.append(((math.cos(a) * spread * 0.85, height * (0.68 + 0.04 * math.sin(i * 2.1)), math.sin(a) * spread * 0.85), 1.3))
    for i in range(3):
        a = seed * 0.7 + 0.8 + i * 2 * math.pi / 3
        clumps.append(((math.cos(a) * spread * 1.2, height * 0.54, math.sin(a) * spread * 1.2), 1.05))
    for k, (c, r) in enumerate(clumps):
        if k:
            mid = ((fork[0] + c[0]) / 2 * 0.8, (fork[1] + c[1]) / 2 + 0.15, (fork[2] + c[2]) / 2 * 0.8)
            p.sweep([fork, mid, (c[0], c[1] - r * 0.3, c[2])], [0.2, 0.13, 0.06], bark, segments=6)
        leaf_clump(p, c, r, main, light, seed=seed * 13 + k, leaves=int(78 * r * r), leaf_size=0.5, core_mat=shade)
    return p


arce("Arce_Rojo", 1, "HojaRoja", "HojaNaranja", "FollajeRojoSombra")
arce("Arce_Naranja", 2, "HojaNaranja", "HojaAmarilla", "FollajeNaranjaSombra", height=5.6, spread=1.8)

# Tramo de muro: sillares, albardilla y balaustrada.
m = piece("Muro_Tramo")
L, T = 2.4, 0.5
m.box(-L / 2, L / 2, 0.0, 0.66, -T / 2, T / 2, "PiedraJardin")
m.box(-L / 2, L / 2, 0.66, 0.75, -T / 2 - 0.04, T / 2 + 0.04, "PiedraClara")
baluster = [(0.0, 0.0), (0.075, 0.0), (0.075, 0.04), (0.045, 0.06), (0.085, 0.14), (0.07, 0.2), (0.04, 0.27), (0.065, 0.3), (0.065, 0.34), (0.0, 0.34)]
for i in range(7):
    x = -L / 2 + (i + 0.5) * L / 7
    m.lathe(baluster, "PiedraClara", center=(x, 0.75, 0.0), segments=8)
m.box(-L / 2, L / 2, 1.09, 1.19, -0.13, 0.13, "PiedraClara")

f = piece("Farol")
f.box(-0.2, 0.2, 0.0, 0.05, -0.2, 0.2, "Hierro")
f.box(-0.13, 0.13, 0.05, 0.48, -0.13, 0.13, "LuzFarol")
for x in (-0.15, 0.15):
    for z in (-0.15, 0.15):
        f.box(x - 0.022, x + 0.022, 0.05, 0.48, z - 0.022, z + 0.022, "Hierro")
f.hull([(x, 0.48, z) for x in (-0.24, 0.24) for z in (-0.24, 0.24)] + [(0.0, 0.66, 0.0)], "Hierro")
f.lathe([(0.0, 0.64), (0.05, 0.66), (0.05, 0.72), (0.0, 0.74)], "Hierro", segments=8)

finish()

