"""Kit de vegetación del Pantano del Olvido."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pantano_base import *  # noqa: F401,F403,E402


def bosque_perimetral():
    p = piece("Cipres_Perimetral")
    for i, (x, z, s, seed) in enumerate(((-14, 15, 1.25, 1), (-4, 19, 1.45, 2), (8, 18, 1.22, 3), (19, 15, 1.38, 4), (-20, 5, 1.32, 5), (20, 4, 1.34, 6), (-18, -10, 1.45, 7), (18, -13, 1.25, 8), (-6, -18, 1.25, 9), (10, -18, 1.15, 10))):
        cypress(p, x, z, s, seed)
    return p


def juncos_islas():
    p = piece("Juncos_Islas")
    for i, (x, z, r, n) in enumerate(((-9, 5, 1.7, 18), (-2, 8, 1.5, 16), (7, 7, 1.8, 19), (15, 4, 1.5, 17), (-13, -8, 1.8, 18), (2, -10, 2.1, 22), (16, -12, 1.4, 16), (-5, -15, 1.3, 14))):
        reeds(p, x, z, n, 20 + i, r)
    return p


def nenufares():
    p = piece("Nenufares")
    for i, (x, z, r) in enumerate(((-8, 1, .38), (-5, -3, .30), (-1, 5, .42), (4, -2, .34), (8, 5, .37), (12, -4, .28), (17, -7, .42), (-14, -4, .31), (-1, -14, .36), (7, -15, .32), (18, -1, .30))):
        lily(p, x, z, r, i * 23)
    return p


bosque_perimetral(); juncos_islas(); nenufares()
finish(collection_name="PantanoVegetacion", view="iso")
