"""Muro de sillares del vestíbulo (cara del muro divisorio hacia el vestíbulo), zócalo de tablas y solera.

Interior de 7,6 m (x −3,8…3,8), anexo bajo de 3,2 m; el muro divisorio ocupa z 7,475…7,725 y tiene el vano de la compuerta
(x −2,7…−1,3, y 0…2,0, dintel de roble hasta 2,2). Los sillares se apoyan sobre un fondo de mortero oscuro (juntas hundidas)
y sobresalen entre 3 y 6 cm de la cara del muro (cuelgan del grupo «Muro divisorio»: se ocultan con él).
"""
from base import *  # noqa: F401,F403
import random

X0, X1 = -3.8, 3.8
Y_ZOC = 0.40          # alto del zócalo de tablas
Y_TOP = 3.2           # altura del anexo
VANO = (-2.7, -1.3, 0.0, 2.2)   # x0, x1, y0, y1 (incluye el dintel de roble, que va delante)


def _tramos(y0, y1, huecos):
    """Intervalos libres de x entre X0 y X1 para la hilada y0..y1, quitando los huecos que la cruzan."""
    libres = [(X0, X1)]
    for (hx0, hx1, hy0, hy1) in huecos:
        if hy0 < y1 - 1e-6 and hy1 > y0 + 1e-6:
            nuevos = []
            for a, b in libres:
                if hx1 <= a or hx0 >= b:
                    nuevos.append((a, b))
                    continue
                if hx0 > a:
                    nuevos.append((a, hx0))
                if hx1 < b:
                    nuevos.append((hx1, b))
            libres = nuevos
    return libres


def muro_sillares(huecos=(VANO,), semilla=47, nombre="Muro_Sillares", zw=ZW, y_top=Y_TOP):
    """Sillares de mano en hiladas irregulares, con aparejo trabado. Origen 0,0,0 (marco del molino)."""
    rng = random.Random(semilla)
    pz = Pieza(nombre)
    # fondo de mortero por tramos (para que las juntas se vean oscuras y hundidas)
    y = Y_ZOC
    fila = 0
    while y < y_top - 0.05:
        h = min(rng.uniform(0.25, 0.33), y_top - y)
        if y_top - (y + h) < 0.18:
            h = y_top - y
        for (a, b) in _tramos(y, y + h, huecos):
            pz["MolMortero"].caja(((a + b) / 2, y + h / 2, zw - 0.012), (b - a, h, 0.024), bisel=0.0)
            # reparte el ancho en sillares de 0,36…0,78 m, con las juntas desplazadas de una hilada a la siguiente
            n = max(1, round((b - a) / rng.uniform(0.48, 0.60)))
            cortes = sorted(rng.uniform(0.3, 0.7) for _ in range(n - 1))
            pesos = [rng.uniform(0.75, 1.3) for _ in range(n)]
            tot = sum(pesos)
            xs = [a]
            for p in pesos:
                xs.append(xs[-1] + (b - a) * p / tot)
            for xa, xb in zip(xs[:-1], xs[1:]):
                w = xb - xa - 0.018
                hh = h - 0.016 - rng.uniform(0, 0.012)
                prof = rng.uniform(0.032, 0.062)
                pz["MolPiedra"].caja(((xa + xb) / 2, y + h / 2 + rng.uniform(-0.004, 0.004), zw - prof / 2 + 0.004),
                                     (w, hh, prof + 0.008), bisel=rng.uniform(0.012, 0.02), segs=1, jit=0.0035, rng=rng,
                                     rot=(rng.uniform(-0.01, 0.01), rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012)),
                                     off=(rng.random() * 4, rng.random() * 4),
                                     tinte=(rng.uniform(0.85, 1.1), rng.uniform(0.25, 0.75), rng.random() ** 2, 1))
        y += h
        fila += 1
    return pz


def zocalo_y_solera(huecos=(VANO,), nombre="Muro_Zocalo", zw=ZW, y_top=Y_TOP):
    """Zócalo de tablas verticales con moldura (hasta 0,40 m) y solera de madera bajo la cornisa (3,2 m). Origen 0,0,0."""
    rng = random.Random(48)
    pz = Pieza(nombre)
    for (a, b) in _tramos(0.0, Y_ZOC, huecos):
        x = a
        while x < b - 0.01:
            w = min(rng.uniform(0.14, 0.22), b - x)
            if b - (x + w) < 0.08:
                w = b - x
            pz["MolTablaV"].caja((x + w / 2, 0.02 + (Y_ZOC - 0.07) / 2, zw - 0.026),
                                 (w - 0.005, Y_ZOC - 0.07 - rng.uniform(0, 0.012), 0.044), bisel=0.005, grano="y",
                                 off=(rng.random() * 3, rng.random() * 3), tinte=(rng.uniform(0.85, 1.05), rng.random(), 0, 1))
            x += w
        pz["MolViga"].caja(((a + b) / 2, Y_ZOC - 0.03, zw - 0.036), (b - a, 0.06, 0.07), bisel=0.01, segs=2, grano="x")   # moldura
        pz["MolViga"].caja(((a + b) / 2, 0.025, zw - 0.034), (b - a, 0.05, 0.068), bisel=0.008, segs=1, grano="x")       # rodapié
    # solera: viga corrida bajo el techo, con los extremos empotrados en las paredes
    pz["MolViga"].caja((0, y_top - 0.07, zw - 0.04), (X1 - X0, 0.14, 0.08), bisel=0.012, segs=2, grano="x", rng=rng)
    return pz
