"""Kit de «Timo en el taller del alambique» (El bosque de los olvidados, R8b; guion C01.04 y C06.01). Versión 2: pasada de
calidad pedida por la revisión del orquestador (lectura a 1:1 desde la cámara ISO).

    ~/blender/blender --background --factory-startup --python Art/Valdara/pueblo-vivo/timo/timo_taller.py -- \
        <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]

Coordenadas de Unity (metros reales, sin reducción), origen en el suelo y frente hacia −z. Piezas:

  Timo_Aparato        mesa de roble, alambique de cobre martillado sobre su hornillo, serpentín a la izquierda, cuello de cisne
                      y, a la derecha, el RECEPTOR: un tambor de esmalte inclinado hacia quien mira, con aro de latón y un
                      nicho negro de verdad (el «hueco del aparato» de C06.01): bornes con bolas de cobre, cerco vacío donde
                      iba la bobina y el hilo suelto. Manómetro encima y volante a un costado.
  Timo_Tenazas, Timo_Martillo, Timo_Llave, Timo_Aceitera, Timo_Rollo_Hilo, Timo_Planos   lo que hay sobre la mesa.
  Timo_Rueda_Carrito  la rueda recién arreglada del carrito de flores (Ø 0,72 m). Origen en el buje; mira a −z y gira sobre z.
  Timo_Rueda_Soporte  caballete con el perno (0, EJE_Y, −0.05), la cinta violeta atada arriba, el cubo de flores y pétalos.
  Timo_Etiqueta       etiqueta de equipaje en blanco. Origen: el ojal por el que cuelga.

Las texturas pintadas (claves Timo*) salen de texturas_timo.py; las maderas usan las del proyecto (MaderaCalida, MaderaNueva).
Escala: Timo mide 0,77 m y el gato 0,94 m. Las medidas de encaje salen en las líneas [encaje] y [medidas].
"""

import contextlib
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from kit_formas import *  # noqa: E402,F401,F403

# Claves que ya traduce SandboxBuilder.Kit.cs (KitMaterials) y las propias de Timo, que SandboxBuilder.PuebloVivoTimo.cs
# viste con sus texturas.
MATERIALS.update({
    "Viga": (0.30, 0.20, 0.13), "MaderaCalida": (0.55, 0.36, 0.22), "MaderaNueva": (0.72, 0.52, 0.32),
    "Caja": (0.60, 0.44, 0.27), "LuzMiel": (1.0, 0.78, 0.40), "Estandarte": (0.62, 0.12, 0.12), "Cuerda": (0.62, 0.52, 0.36),
    "TierraOscura": (0.16, 0.12, 0.10), "Hierro": (0.22, 0.21, 0.24), "Mata": (0.38, 0.52, 0.27),
    "FlorVioleta": (0.62, 0.38, 0.84), "FlorBlanca": (0.93, 0.91, 0.86), "FlorRosa": (0.93, 0.62, 0.72),
    "FlorAmarilla": (0.95, 0.80, 0.32),
    "TimoCobre": (0.66, 0.36, 0.20), "TimoLaton": (0.76, 0.58, 0.25), "TimoHierro": (0.23, 0.22, 0.25),
    "TimoEsmalte": (0.18, 0.39, 0.42), "TimoNicho": (0.055, 0.045, 0.055), "TimoMarfil": (0.84, 0.76, 0.58),
    "TimoCinta": (0.52, 0.28, 0.72),
})

tau = 2 * math.pi

MX0, MX1 = -0.90, 0.72          # mesa
MZ0, MZ1 = -0.32, 0.28
TABLERO = 0.40                  # cara de apoyo
CX, CZ = -0.36, 0.03            # eje de la caldera
HX, HY, ZF = 0.34, 0.84, -0.18  # centro del nicho en el frontal del tambor
R_NICHO, R_TAMBOR = 0.17, 0.30
INCLINA = 18.0                  # grados: el frontal mira un poco arriba, hacia la cámara
EJE_Y = 0.43                    # altura del buje de la rueda
R_RUEDA = 0.36


@contextlib.contextmanager
def inclinado(p, pivote, grados):
    """Inclina hacia atrás (lo de arriba se va a +z) lo que se añada, alrededor del eje x que pasa por `pivote`.
    Dentro no se usan `bloque` ni `push` (acumularían el giro dos veces): solo hull, frustum, ring, tubo y elipsoide."""
    base = p.T
    px, py, pz = pivote
    a = math.radians(grados)
    c, s = math.cos(a), math.sin(a)

    def T(punto):
        x, y, z = base(punto)
        dy, dz = y - py, z - pz
        return (x, py + dy * c - dz * s, pz + dy * s + dz * c)

    p.T = T
    try:
        yield
    finally:
        del p.T


def caja(p, x0, x1, y0, y1, z0, z1, mat, b=0.012):
    """Caja con todas las aristas matadas, sin tocar la pila de transformaciones."""
    b = min(b, (x1 - x0) * 0.45, (y1 - y0) * 0.45, (z1 - z0) * 0.45)
    pts = []
    for x, sx in ((x0, 1), (x1, -1)):
        for y, sy in ((y0, 1), (y1, -1)):
            for z, sz in ((z0, 1), (z1, -1)):
                pts += [(x, y + sy * b, z + sz * b), (x + sx * b, y, z + sz * b), (x + sx * b, y + sy * b, z)]
    p.hull(pts, mat)


def bola(p, at, r, mat, subdiv=2):
    elipsoide(p, at, r, mat, subdiv=subdiv)


def madero(p, x0, x1, y0, y1, z0, z1, mat="Viga", bisel=0.012, semilla=0):
    bloque(p, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), mat,
           bisel=bisel, azar=0.003, semilla=semilla)


def remache(p, at, r=0.014, mat="TimoLaton"):
    elipsoide(p, at, (r, r, r * 0.7), mat, subdiv=1)


def helice(cx, cz, radio, y0, y1, vueltas, pasos=12):
    n = vueltas * pasos
    return [(cx + radio * math.cos(tau * i / pasos), y0 + (y1 - y0) * i / n, cz + radio * math.sin(tau * i / pasos)) for i in range(n + 1)]


# ------------------------------------------------------------------ 1. El aparato

def mesa(p):
    """Mesa baja de roble con escuadras de hierro, balda, caja de repuestos y un rollo de cable."""
    s = 0
    for lx in (MX0 + 0.08, MX1 - 0.08):
        for lz in (MZ0 + 0.07, MZ1 - 0.07):
            s += 1
            madero(p, lx - 0.05, lx + 0.05, 0.0, 0.34, lz - 0.05, lz + 0.05, "MaderaCalida", 0.016, s)
            caja(p, lx - 0.06, lx + 0.06, 0.0, 0.045, lz - 0.06, lz + 0.06, "TimoHierro")
            caja(p, lx - 0.065, lx + 0.065, 0.275, 0.31, lz - 0.065, lz + 0.065, "TimoHierro")
            remache(p, (lx, 0.292, lz - 0.068), 0.014, "TimoLaton")
    for lz in (MZ0 + 0.07, MZ1 - 0.07):
        madero(p, MX0 + 0.08, MX1 - 0.08, 0.25, 0.34, lz - 0.035, lz + 0.035, "Viga", 0.012, 10)
    paso = (MZ1 - MZ0) / 5
    for i in range(5):                                  # el tablero: cinco tablas con su junta
        madero(p, MX0, MX1, 0.34, TABLERO, MZ0 + i * paso + 0.004, MZ0 + (i + 1) * paso - 0.004, "MaderaCalida", 0.012, 20 + i)
    for x in (MX0 + 0.03, MX1 - 0.03):                  # cabeceros de hierro
        caja(p, x - 0.028, x + 0.028, 0.335, TABLERO + 0.006, MZ0 - 0.004, MZ1 + 0.004, "TimoHierro", 0.008)
        for k in range(3):
            remache(p, (x, TABLERO + 0.012, MZ0 + 0.10 + 0.2 * k), 0.015, "TimoLaton")
    madero(p, MX0 + 0.10, MX1 - 0.10, 0.09, 0.125, MZ0 + 0.09, MZ1 - 0.09, "Viga", 0.01, 30)
    bloque(p, (0.30, 0.205, -0.02), (0.42, 0.16, 0.30), "Caja", 0.025, 0.006, 31)
    for k in range(3):
        ring(p, (-0.35, 0.14 + 0.022 * k, -0.02), "y", 0.12 - 0.008 * k, 0.022, 0.011, 18, "TimoCobre")


def alambique(p):
    """Caldera de cobre martillado sobre su hornillo de hierro, cabeza de cebolla, cuello de cisne y serpentín."""
    cx, cz = CX, CZ
    p.lathe([(0.255, TABLERO), (0.255, 0.43), (0.225, 0.45), (0.225, 0.56), (0.25, 0.575)], "TimoHierro", center=(cx, 0, cz), segments=16, smooth=False)
    caja(p, cx - 0.095, cx + 0.095, 0.425, 0.545, cz - 0.262, cz - 0.20, "TimoLaton")        # marco de la boca
    caja(p, cx - 0.070, cx + 0.070, 0.445, 0.525, cz - 0.268, cz - 0.255, "TierraOscura", 0.004)
    p.box(cx - 0.055, cx + 0.055, 0.450, 0.485, cz - 0.272, cz - 0.268, "LuzMiel")           # las brasas
    for k in range(3):
        caja(p, cx - 0.048 + k * 0.043, cx - 0.032 + k * 0.043, 0.445, 0.525, cz - 0.280, cz - 0.270, "TimoHierro", 0.003)
    p.lathe([(0.19, 0.57), (0.275, 0.63), (0.315, 0.74), (0.305, 0.86), (0.245, 0.96), (0.15, 1.03), (0.095, 1.07), (0.085, 1.10)],
            "TimoCobre", center=(cx, 0, cz), segments=22)
    for y, r in ((0.655, 0.292), (0.875, 0.300)):       # dos zunchos de latón con remaches
        p.frustum((cx, y, cz), (0, 1, 0), r + 0.016, r + 0.016, 0.045, 22, "TimoLaton")
        for k in range(18):
            a = tau * k / 18
            bola(p, (cx + (r + 0.019) * math.cos(a), y + 0.022, cz + (r + 0.019) * math.sin(a)), 0.014, "TimoLaton", 1)
    p.frustum((cx, 1.09, cz), (0, 1, 0), 0.115, 0.115, 0.035, 16, "TimoLaton")
    p.lathe([(0.09, 1.12), (0.15, 1.17), (0.165, 1.23), (0.13, 1.30), (0.07, 1.345), (0.055, 1.37)], "TimoCobre", center=(cx, 0, cz), segments=18)
    p.lathe([(0.07, 1.36), (0.08, 1.385), (0.045, 1.41)], "TimoLaton", center=(cx, 0, cz), segments=12)
    # Cuello de cisne: sube, se arquea y baja hasta el techo del tambor. Es la silueta que lo delata como alambique.
    tubo(p, [(cx, 1.40, cz), (cx + 0.01, 1.52, cz), (cx + 0.12, 1.60, cz), (cx + 0.30, 1.60, cz), (cx + 0.44, 1.48, cz + 0.02),
             (HX - 0.20, 1.28, 0.02), (HX - 0.165, 1.08, 0.03)], [0.062, 0.058, 0.055, 0.052, 0.050, 0.047, 0.045], "TimoCobre", 4, 12)
    for pt in ((cx + 0.005, 1.455, cz), (cx + 0.44, 1.48, cz + 0.02)):
        bola(p, pt, 0.070, "TimoLaton", 1)
    # Serpentín: a la izquierda, al descubierto, sobre su soporte, con el matraz que recoge la gota.
    tx, tz = -0.75, -0.02
    vueltas = helice(tx, tz, 0.105, 0.56, 0.98, 4)
    tubo(p, vueltas, [0.026] * len(vueltas), "TimoCobre", 1, 8)
    tubo(p, [(cx - 0.27, 0.92, cz), (cx - 0.36, 1.04, cz - 0.02), (tx + 0.105, 1.04, tz), (tx + 0.105, 0.98, tz)], [0.030] * 4, "TimoCobre", 3, 8)
    tubo(p, [(tx + 0.105, 0.56, tz), (tx + 0.09, 0.50, tz - 0.07), (tx + 0.02, 0.51, tz - 0.17), (tx + 0.0, 0.55, tz - 0.20)], [0.022] * 4, "TimoCobre", 3, 8)
    for y in (0.60, 0.95):
        ring(p, (tx, y, tz), "y", 0.135, 0.022, 0.012, 16, "TimoHierro")
    for k in range(3):
        a = tau * k / 3 + 0.5
        p.frustum((tx + 0.135 * math.cos(a), TABLERO, tz + 0.135 * math.sin(a)), (0, 1, 0), 0.018, 0.015, 0.57, 6, "TimoHierro")
    p.lathe([(0.0, TABLERO), (0.060, TABLERO), (0.075, 0.44), (0.06, 0.49), (0.022, 0.505), (0.022, 0.53), (0.03, 0.54)], "TimoLaton",
            center=(tx + 0.0, 0, tz - 0.21), segments=12)


def volante(p, c, r, ejez):
    """Volante de manivela con cuatro radios y pomo de madera, en un plano que mira a −z."""
    x, y, z = c
    p.frustum((x, y, ejez), (0, 0, -1), 0.026, 0.022, ejez - z, 8, "TimoHierro")
    ring(p, (x, y, z), "z", r, 0.034, 0.018, 20, "TimoHierro")
    for k in range(4):
        a = tau * k / 4 + 0.35
        tubo(p, [(x, y, z), (x + r * math.cos(a), y + r * math.sin(a), z)], [0.014, 0.012], "TimoLaton", 1, 6)
    bola(p, (x, y, z - 0.012), 0.034, "TimoLaton", 1)
    a = 0.35 + tau / 4
    hx, hy = x + r * math.cos(a), y + r * math.sin(a)
    p.frustum((hx, hy, z - 0.015), (0, 0, -1), 0.022, 0.027, 0.085, 8, "MaderaNueva")
    bola(p, (hx, hy, z - 0.105), 0.028, "MaderaNueva", 1)


def receptor(p):
    """El tambor con el hueco de la bobina, sobre su pedestal y su horquilla."""
    caja(p, HX - 0.24, HX + 0.24, TABLERO, 0.50, -0.16, 0.17, "TimoHierro", 0.018)
    caja(p, HX - 0.20, HX + 0.20, 0.50, 0.545, -0.13, 0.14, "TimoLaton")
    caja(p, HX - 0.085, HX + 0.085, 0.420, 0.480, -0.172, -0.158, "TimoMarfil", 0.004)       # chapa de fábrica
    for sx in (-1, 1):
        remache(p, (HX + sx * 0.07, 0.45, -0.176), 0.010, "TimoLaton")
    for sx in (-1, 1):                                   # horquilla: dos brazos con su pasador
        x = HX + sx * (R_TAMBOR + 0.025)
        tubo(p, [(HX + sx * 0.16, 0.52, 0.03), (x - sx * 0.02, 0.58, 0.03), (x, 0.70, 0.02), (x, HY, 0.0)], [0.030, 0.028, 0.026, 0.026], "TimoLaton", 3, 8)
        p.frustum((x - sx * 0.03, HY, 0.0), (sx, 0, 0), 0.050, 0.044, 0.065, 10, "TimoLaton")
        bola(p, (x + sx * 0.045, HY, 0.0), 0.028, "TimoCobre", 1)
    zb = ZF + 0.30
    fondo = ZF + 0.15
    with inclinado(p, (HX, HY, ZF), INCLINA):
        # El cuerpo: una corona gruesa (hueca de verdad) y la tapa trasera.
        ring(p, (HX, HY, (ZF + zb) / 2), "z", (R_NICHO + R_TAMBOR) / 2, R_TAMBOR - R_NICHO, (zb - ZF) / 2, 28, "TimoEsmalte")
        p.frustum((HX, HY, zb - 0.03), (0, 0, 1), R_TAMBOR - 0.01, R_TAMBOR - 0.07, 0.07, 28, "TimoEsmalte")
        # El nicho, negro: manguito y fondo.
        ring(p, (HX, HY, (ZF + 0.004 + fondo) / 2), "z", R_NICHO - 0.006, 0.014, (fondo - ZF - 0.004) / 2, 28, "TimoNicho")
        p.frustum((HX, HY, fondo), (0, 0, 1), R_NICHO + 0.004, R_NICHO + 0.004, 0.03, 28, "TimoNicho")
        # El aro de latón que enmarca el hueco y el zuncho del borde, con sus remaches.
        ring(p, (HX, HY, ZF - 0.016), "z", R_NICHO + 0.030, 0.060, 0.022, 32, "TimoLaton")
        ring(p, (HX, HY, ZF + 0.025), "z", R_TAMBOR - 0.004, 0.036, 0.040, 32, "TimoLaton")
        for k in range(10):
            a = tau * k / 10 + 0.16
            bola(p, (HX + (R_NICHO + 0.030) * math.cos(a), HY + (R_NICHO + 0.030) * math.sin(a), ZF - 0.040), 0.017, "TimoCobre", 1)
        for k in range(8):
            a = tau * k / 8 + 0.39
            bola(p, (HX + 0.255 * math.cos(a), HY + 0.255 * math.sin(a), ZF - 0.004), 0.015, "TimoLaton", 1)
        # Dentro: el cerco vacío donde iba la bobina y los dos bornes sin nada que los una.
        ring(p, (HX, HY - 0.005, fondo - 0.008), "z", 0.062, 0.016, 0.008, 22, "TimoLaton")
        for sx in (-1, 1):
            bx, by = HX + sx * 0.100, HY - 0.012
            p.frustum((bx, by, fondo), (0, 0, -1), 0.044, 0.044, 0.016, 12, "TimoLaton")
            p.frustum((bx, by, fondo), (0, 0, -1), 0.018, 0.018, 0.105, 8, "TimoLaton")
            bola(p, (bx, by, ZF + 0.035), 0.034, "TimoCobre")
            tubo(p, [(bx, by + 0.030, ZF + 0.045), (bx - sx * 0.022, by + 0.074, ZF + 0.030)], [0.010, 0.006], "TimoCobre", 1, 6)
        for sx in (-1, 1):                               # las dos uñas que sujetaban la pieza que falta
            tubo(p, [(HX + sx * 0.030, HY - 0.150, fondo), (HX + sx * 0.034, HY - 0.120, ZF + 0.055), (HX + sx * 0.050, HY - 0.085, ZF + 0.050)],
                 [0.012, 0.011, 0.009], "TimoLaton", 3, 6)
        # El hilo suelto: sale del borne izquierdo, cruza el aro y cuelga.
        tubo(p, [(HX - 0.10, HY - 0.040, ZF + 0.050), (HX - 0.115, HY - 0.125, ZF + 0.000), (HX - 0.13, HY - 0.185, ZF - 0.062),
                 (HX - 0.17, HY - 0.26, ZF - 0.070), (HX - 0.145, HY - 0.33, ZF - 0.052), (HX - 0.17, HY - 0.37, ZF - 0.075)],
             [0.012] * 6, "TimoCobre", 4, 7)
        bola(p, (HX - 0.17, HY - 0.375, ZF - 0.076), 0.018, "TimoLaton", 1)
        # Manómetro grande sobre el tambor.
        my = HY + R_TAMBOR + 0.115
        p.frustum((HX + 0.07, HY + R_TAMBOR - 0.01, ZF + 0.07), (0, 1, 0), 0.030, 0.026, 0.07, 10, "TimoLaton")
        p.frustum((HX + 0.07, my, ZF + 0.115), (0, 0, -1), 0.112, 0.112, 0.07, 24, "TimoLaton")
        p.frustum((HX + 0.07, my, ZF + 0.043), (0, 0, -1), 0.090, 0.090, 0.006, 24, "TimoMarfil")
        ring(p, (HX + 0.07, my, ZF + 0.036), "z", 0.100, 0.022, 0.012, 24, "TimoLaton")
        for k in range(9):
            a = math.radians(-125 + 31.25 * k)
            tubo(p, [(HX + 0.07 + 0.062 * math.sin(a), my + 0.062 * math.cos(a), ZF + 0.034),
                     (HX + 0.07 + 0.085 * math.sin(a), my + 0.085 * math.cos(a), ZF + 0.034)], [0.006, 0.006], "TimoHierro", 1, 4)
        a = math.radians(52)
        tubo(p, [(HX + 0.07, my, ZF + 0.028), (HX + 0.07 + 0.072 * math.sin(a), my + 0.072 * math.cos(a), ZF + 0.028)], [0.010, 0.003], "Estandarte", 1, 6)
        bola(p, (HX + 0.07, my, ZF + 0.026), 0.016, "TimoLaton", 1)
    volante(p, (HX + 0.31, 0.545, -0.295), 0.115, -0.13)
    # Dos cables que bajan del costado derecho hasta la mesa, y rejilla trasera (nunca un tablero liso).
    tubo(p, [(HX + 0.22, 0.98, 0.14), (HX + 0.35, 0.92, 0.18), (HX + 0.37, 0.62, 0.20), (HX + 0.30, 0.42, 0.20)], [0.016] * 4, "TimoHierro", 3, 6)
    tubo(p, [(HX + 0.18, 0.72, 0.17), (HX + 0.28, 0.58, 0.21), (HX + 0.24, 0.41, 0.23)], [0.014] * 3, "TimoCobre", 3, 6)
    for i in range(4):
        caja(p, HX - 0.15, HX + 0.15, 0.70 + i * 0.07, 0.73 + i * 0.07, 0.175, 0.205, "TimoHierro", 0.006)


def aparato():
    p = piece("Timo_Aparato")
    mesa(p)
    alambique(p)
    receptor(p)


# ------------------------------------------------------------------ 2. Lo que hay sobre la mesa

def tenazas():
    p = piece("Timo_Tenazas")
    for s in (-1, 1):
        tubo(p, [(s * 0.012, 0.012, -0.135), (s * 0.016, 0.012, -0.05), (0.0, 0.012, 0.0), (-s * 0.026, 0.012, 0.07), (-s * 0.035, 0.012, 0.13)],
             [0.007, 0.0065, 0.0065, 0.0075, 0.0085], "TimoHierro", 3, 6)
        bloque(p, (-s * 0.034, 0.012, 0.14), (0.013, 0.012, 0.045), "TimoHierro", 0.003)
        madero(p, s * 0.012 - 0.0095, s * 0.012 + 0.0095, 0.004, 0.02, -0.19, -0.115, "MaderaCalida", 0.004, 3 + s)
    remache(p, (0, 0.021, 0.0), 0.012, "TimoLaton")


def martillo():
    p = piece("Timo_Martillo")
    tubo(p, [(-0.12, 0.016, 0), (0.0, 0.017, 0), (0.12, 0.018, 0)], [0.011, 0.0105, 0.012], "MaderaCalida", 2, 8)
    bloque(p, (0.115, 0.027, 0), (0.035, 0.036, 0.052), "TimoHierro", 0.006, 0.001, 2)
    p.hull([(0.115, 0.015, 0.026), (0.115, 0.039, 0.026), (0.115, 0.039, -0.026), (0.115, 0.015, -0.026), (0.062, 0.027, 0.0)], "TimoHierro")
    p.frustum((-0.135, 0.016, 0), (1, 0, 0), 0.014, 0.012, 0.02, 8, "Cuerda")
    p.frustum((0.10, 0.026, 0.0), (1, 0, 0), 0.024, 0.024, 0.006, 8, "TimoLaton")


def llave():
    p = piece("Timo_Llave")
    tubo(p, [(-0.11, 0.008, 0), (-0.02, 0.008, 0.002), (0.08, 0.008, 0.0)], [0.0105, 0.009, 0.010], "TimoHierro", 2, 6)
    bloque(p, (0.115, 0.009, 0.0), (0.055, 0.018, 0.06), "TimoHierro", 0.004, 0.0008, 5)
    bloque(p, (0.132, 0.009, 0.019), (0.034, 0.016, 0.018), "TimoHierro", 0.003)
    bloque(p, (0.132, 0.009, -0.019), (0.034, 0.016, 0.018), "TimoHierro", 0.003)
    ring(p, (-0.125, 0.009, 0.0), "y", 0.016, 0.014, 0.009, 10, "TimoHierro")


def aceitera():
    p = piece("Timo_Aceitera")
    p.lathe([(0.0, 0.0), (0.05, 0.0), (0.056, 0.012), (0.058, 0.06), (0.05, 0.085), (0.026, 0.098), (0.02, 0.112), (0.0, 0.112)], "TimoLaton", segments=14)
    tubo(p, [(0.045, 0.07, 0), (0.095, 0.105, 0), (0.135, 0.14, 0), (0.155, 0.152, 0)], [0.014, 0.011, 0.008, 0.0055], "TimoLaton", 3, 7)
    tubo(p, [(-0.045, 0.07, 0), (-0.092, 0.075, 0), (-0.088, 0.04, 0), (-0.05, 0.02, 0)], [0.007] * 4, "TimoLaton", 3, 6)
    p.frustum((0, 0.112, 0), (0, 1, 0), 0.018, 0.012, 0.022, 8, "TimoHierro")
    ring(p, (0, 0.134, 0), "y", 0.016, 0.006, 0.004, 8, "TimoHierro")


def rollo_hilo():
    p = piece("Timo_Rollo_Hilo")
    p.lathe([(0.0, 0.0), (0.072, 0.0), (0.072, 0.012), (0.036, 0.014), (0.036, 0.092), (0.072, 0.094), (0.072, 0.106), (0.0, 0.106)], "MaderaCalida", segments=14)
    p.lathe([(0.04, 0.014), (0.062, 0.016), (0.064, 0.05), (0.062, 0.092), (0.04, 0.092)], "TimoCobre", segments=16)
    for y in (0.03, 0.05, 0.07):
        p.frustum((0, y, 0), (0, 1, 0), 0.0645, 0.0645, 0.004, 16, "TimoCobre")
    tubo(p, [(0.06, 0.07, 0.02), (0.11, 0.045, 0.05), (0.15, 0.02, 0.03), (0.18, 0.012, 0.075), (0.2, 0.01, 0.06)], [0.0045] * 5, "TimoCobre", 3, 6)


def planos():
    p = piece("Timo_Planos")
    p.frustum((0.0, 0.030, -0.06), (0, 0, 1), 0.030, 0.030, 0.30, 12, "TimoMarfil")      # un rollo atado con cordel
    for z in (-0.02, 0.10):
        p.frustum((0.0, 0.030, z), (0, 0, 1), 0.0345, 0.0345, 0.012, 12, "Cuerda")
    madero(p, -0.17, 0.17, 0.0, 0.006, 0.11, 0.30, "TimoMarfil", 0.002, 4)                # y una hoja desenrollada con el trazo de un aparato
    p.hull([(0.17, 0.006, 0.11), (0.17, 0.006, 0.30), (0.12, 0.034, 0.30), (0.12, 0.034, 0.11)], "TimoMarfil")
    for (x0, x1, z) in ((-0.13, 0.09, 0.16), (-0.13, 0.04, 0.20), (-0.13, 0.10, 0.25)):
        madero(p, x0, x1, 0.006, 0.0085, z, z + 0.007, "TierraOscura", 0.001, 5)
    ring(p, (-0.04, 0.0072, 0.215), "y", 0.04, 0.007, 0.0016, 12, "TierraOscura")
    madero(p, 0.08, 0.15, 0.006, 0.0085, 0.13, 0.20, "TierraOscura", 0.001, 6)


# ------------------------------------------------------------------ 3. La rueda recién arreglada (después del pliegue)

def rueda():
    """Rueda del carrito de flores, Ø 0,72 m. Origen en el centro del buje; mira a −z y gira sobre z."""
    p = piece("Timo_Rueda_Carrito")
    R = R_RUEDA
    for i in range(8):                                       # ocho pinas de llanta; dos son de madera nueva
        a0, a1 = tau * i / 8 + 0.015, tau * (i + 1) / 8 - 0.015
        pts = [(r * math.cos(a), r * math.sin(a), z) for a in (a0, (a0 + a1) / 2, a1) for r in (R - 0.085, R - 0.028) for z in (-0.040, 0.040)]
        p.hull(pts, "MaderaNueva" if i in (1, 5) else "MaderaCalida")
    for i in range(32):                                      # la banda de hierro
        a0, a1 = tau * i / 32, tau * (i + 1) / 32
        p.hull([(r * math.cos(a), r * math.sin(a), z) for a in (a0, a1) for r in (R - 0.032, R) for z in (-0.046, 0.046)], "TimoHierro")
    for i in range(16):
        a = tau * i / 16 + 0.1
        bola(p, ((R - 0.014) * math.cos(a), (R - 0.014) * math.sin(a), -0.048), 0.011, "TimoLaton", 1)
    for i in range(10):                                      # radios: tres nuevos, claros
        a = tau * i / 10 + 0.12
        c, s = math.cos(a), math.sin(a)
        w0, w1 = 0.050, 0.036
        pts = [(r * c - k * s * w / 2, r * s + k * c * w / 2, z) for (r, w) in ((0.08, w0), (R - 0.075, w1)) for k in (-1, 1) for z in (-0.022, 0.022)]
        p.hull(pts, "MaderaNueva" if i in (2, 3, 7) else "MaderaCalida")
        if i == 3:                                           # el radio empalmado con dos grapas de latón
            for r in (0.14, 0.215):
                p.hull([(rr * c - k * s * 0.034, rr * s + k * c * 0.034, z) for rr in (r, r + 0.032) for k in (-1, 1) for z in (-0.030, 0.030)], "TimoLaton")
    p.frustum((0, 0, -0.058), (0, 0, 1), 0.092, 0.098, 0.116, 14, "MaderaCalida")                  # buje
    for z in (-0.050, 0.050):
        p.frustum((0, 0, z - 0.008), (0, 0, 1), 0.104, 0.104, 0.016, 14, "TimoHierro")
    ring(p, (0, 0, -0.062), "z", 0.062, 0.030, 0.008, 18, "TimoCinta")                             # pintado de violeta
    p.frustum((0, 0, -0.078), (0, 0, 1), 0.042, 0.038, 0.018, 12, "TimoLaton")                     # tapacubos recién engrasado


def flor(p, c, r, mat, semilla=0):
    """Una flor sencilla: cinco pétalos alrededor de un botón, mirando arriba y al frente."""
    x, y, z = c
    for k in range(5):
        a = tau * k / 5 + semilla
        elipsoide(p, (x + r * math.cos(a), y + r * 0.55 * math.sin(a), z + r * 0.30 * math.sin(a)), (r * 0.78, r * 0.55, r * 0.40), mat, subdiv=1)
    bola(p, (x, y + 0.004, z - r * 0.35), r * 0.45, "FlorAmarilla", 1)


def soporte():
    """Caballete de taller con el perno a (0, EJE_Y, −0.05); arriba, la cinta violeta; al lado, el cubo de flores."""
    p = piece("Timo_Rueda_Soporte")
    bloque(p, (0.06, 0.028, 0.02), (0.86, 0.056, 0.40), "Viga", 0.016, 0.003, 3)
    bloque(p, (0, 0.52, 0.115), (0.095, 0.96, 0.080), "MaderaCalida", 0.016, 0.002, 4)
    for s in (-1, 1):
        p.hull([(s * 0.05, 0.056, 0.08), (s * 0.05, 0.056, 0.15), (s * 0.05, 0.22, 0.15), (s * 0.05, 0.30, 0.10)], "Viga")           # tornapuntas
        p.hull([(s * x, y, z) for x, y in ((0.13, 0.056), (0.25, 0.056), (0.25, 0.115)) for z in (-0.07, 0.05)], "MaderaNueva")     # calzos
    p.frustum((0, EJE_Y, 0.08), (0, 0, -1), 0.024, 0.022, 0.15, 10, "TimoHierro")
    p.frustum((0, EJE_Y, 0.08), (0, 0, -1), 0.042, 0.042, 0.016, 12, "TimoHierro")
    # La cinta violeta, atada en lo alto del poste: lazada, dos orejas y dos cabos largos con la punta cortada en V.
    top = 0.955
    ring(p, (0, top, 0.115), "y", 0.062, 0.030, 0.026, 16, "TimoCinta")
    bola(p, (0, top, 0.045), (0.036, 0.034, 0.030), "TimoCinta", 1)
    for s in (-1, 1):
        for a, b in (((0, 0), (0.075, 0.055)), ((0.075, 0.055), (0.135, 0.030)), ((0.135, 0.030), (0.120, -0.030)), ((0.120, -0.030), (0.045, -0.030)), ((0.045, -0.030), (0, 0))):
            cinta(p, (s * a[0], top + a[1], 0.04), (s * b[0], top + b[1], 0.04), 0.048)
    for pts in ([(-0.015, top - 0.01, 0.035), (-0.09, top - 0.12, -0.04), (-0.16, top - 0.22, -0.085), (-0.18, top - 0.36, -0.09), (-0.23, top - 0.47, -0.095)],
                [(0.015, top - 0.01, 0.035), (0.07, top - 0.13, -0.05), (0.075, top - 0.26, -0.095), (0.14, top - 0.38, -0.10), (0.13, top - 0.52, -0.105)]):
        for i in range(len(pts) - 1):
            cinta(p, pts[i], pts[i + 1], 0.062, cola=(i == len(pts) - 2))
    # El cubo de flores del carrito, a la derecha.
    bx, bz = 0.40, -0.01
    p.lathe([(0.0, 0.056), (0.095, 0.056), (0.115, 0.24), (0.118, 0.255), (0.103, 0.255), (0.095, 0.20), (0.0, 0.20)], "MaderaNueva", center=(bx, 0, bz), segments=14, smooth=False)
    for y, r in ((0.09, 0.102), (0.215, 0.114)):
        ring(p, (bx, y, bz), "y", r, 0.016, 0.012, 14, "TimoHierro")
    rng = random.Random(77)
    colores = ["FlorVioleta", "FlorBlanca", "FlorVioleta", "FlorRosa", "FlorVioleta", "FlorBlanca", "FlorVioleta", "FlorVioleta", "FlorRosa"]
    for i, col in enumerate(colores):
        a = tau * i / len(colores) + 0.3
        rr = 0.035 + 0.075 * (i % 3) / 2
        fx, fz = bx + rr * math.cos(a), bz + rr * math.sin(a) * 0.8
        fy = 0.34 + 0.12 * rng.random() - rr * 0.4
        tubo(p, [(bx + (fx - bx) * 0.3, 0.20, bz + (fz - bz) * 0.3), (fx, fy - 0.02, fz)], [0.008, 0.006], "Mata", 1, 5)
        flor(p, (fx, fy, fz), 0.032, col, rng.random() * 3)
        elipsoide(p, (fx + 0.03, fy - 0.075, fz), (0.040, 0.012, 0.022), "Mata", subdiv=1)
    # Pétalos caídos sobre la tabla y por el suelo de delante.
    for i in range(34):
        x = rng.uniform(-0.36, 0.55)
        z = rng.uniform(-0.30, 0.16)
        y = 0.060 if (-0.37 < x < 0.49 and -0.18 < z < 0.22) else 0.006
        col = ("FlorVioleta", "FlorVioleta", "FlorRosa", "FlorBlanca")[i % 4]
        a = rng.random() * tau
        elipsoide(p, (x, y, z), (0.026 + 0.008 * math.cos(a), 0.004, 0.018 + 0.006 * math.sin(a)), col, subdiv=1)
    flor(p, (-0.27, 0.082, -0.13), 0.030, "FlorVioleta", 0.4)
    flor(p, (0.19, 0.082, -0.16), 0.026, "FlorBlanca", 1.4)


def cinta(p, a, b, ancho, cola=False):
    """Tramo plano de cinta entre a y b (en el plano que mira a −z). Con `cola`, la punta se recorta en V."""
    ax, ay, az = a
    bx, by, bz = b
    dx, dy = bx - ax, by - ay
    n = math.hypot(dx, dy) or 1.0
    px, py = -dy / n * ancho / 2, dx / n * ancho / 2
    g = 0.006
    if not cola:
        p.hull([(x + s * px, y + s * py, z + w) for (x, y, z) in (a, b) for s in (-1, 1) for w in (-g, g)], "TimoCinta")
        return
    mx, my, mz = ax + dx * 0.55, ay + dy * 0.55, az + (bz - az) * 0.55
    p.hull([(x + s * px, y + s * py, z + w) for (x, y, z) in (a, (mx, my, mz)) for s in (-1, 1) for w in (-g, g)], "TimoCinta")
    for s in (-1, 1):
        p.hull([(x, y, z + w) for (x, y, z) in ((mx, my, mz), (mx + s * px, my + s * py, mz), (bx + s * px, by + s * py, bz)) for w in (-g, g)], "TimoCinta")


def etiqueta():
    """Etiqueta de equipaje, en blanco, atada con un cordel. Origen: el ojal por el que cuelga (arriba)."""
    p = piece("Timo_Etiqueta")
    contorno = [(-0.030, 0.012), (0.030, 0.012), (0.080, -0.045), (0.080, -0.235), (-0.080, -0.235), (-0.080, -0.045)]
    p.hull([(x, y, z) for (x, y) in contorno for z in (-0.007, 0.005)], "TimoMarfil")
    for x0, x1, y0, y1 in ((-0.083, 0.083, -0.243, -0.232), (-0.083, -0.074, -0.235, -0.045), (0.074, 0.083, -0.235, -0.045)):
        caja(p, x0, x1, y0, y1, -0.010, 0.007, "TierraOscura", 0.002)                       # el canto, para que se recorte
    ring(p, (0, -0.030, -0.010), "z", 0.020, 0.012, 0.004, 14, "TimoLaton")
    for y, x1 in ((-0.105, 0.048), (-0.140, 0.026), (-0.175, 0.054)):                       # el rastro borrado de un nombre
        caja(p, -0.052, x1, y - 0.007, y + 0.007, -0.011, -0.006, "TierraOscura", 0.002)
    bola(p, (0.045, -0.205, -0.010), (0.022, 0.022, 0.006), "TimoCinta", 1)                 # una gota de tinta violeta
    tubo(p, [(0.0, -0.030, -0.012), (0.026, 0.016, -0.014), (0.012, 0.060, -0.012), (-0.020, 0.052, 0.020), (-0.012, 0.004, 0.020)],
         [0.006] * 5, "Cuerda", 3, 6)


# ------------------------------------------------------------------ montaje y datos de encaje

aparato()
tenazas()
martillo()
llave()
aceitera()
rollo_hilo()
planos()
rueda()
soporte()
etiqueta()

def incl(x, y, z):
    a = math.radians(INCLINA)
    dy, dz = y - HY, z - ZF
    return (x, HY + dy * math.cos(a) - dz * math.sin(a), ZF + dy * math.sin(a) + dz * math.cos(a))


print("[encaje] tablero y=%.3f; mesa x %.2f…%.2f z %.2f…%.2f" % (TABLERO, MX0, MX1, MZ0, MZ1))
print("[encaje] hueco (boca del nicho): (%.3f, %.3f, %.3f) radio %.3f" % (*incl(HX, HY, ZF - 0.02), R_NICHO))
print("[encaje] chispa (entre los bornes): (%.3f, %.3f, %.3f)" % incl(HX, HY + 0.03, ZF + 0.02))
print("[encaje] brasas: (%.3f, %.3f, %.3f); eje de la rueda y=%.3f" % (CX, 0.47, CZ - 0.27, EJE_Y))
termina("Timo en el taller", view="sur", fondo=(0.28, 0.33, 0.14))
