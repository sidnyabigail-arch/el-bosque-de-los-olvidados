"""Kit del interior del molino de Valdara (El bosque de los olvidados, H8, C03.02–C03.05, guion §9.7).

    ~/blender/blender --background --factory-startup --python Art/Valdara/molino-interior/molino_interior.py -- \
        <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]

No hay concepto pintado del interior: el listón es el exterior del kit (Art/Estilo/kit_valdara_molino.png: piedra
de sillares, madera oscura, hierro, latón), la carpintería de la biblioteca (Art/Valdara/biblioteca/interior) y el
guion §9.7. Las piezas siguen las convenciones de kit_base: coordenadas de Unity, origen en el pie de la pieza
(en las de pared, en el punto de contacto con el muro), frente hacia −z, rectas en sus ejes, sin UV, azar con
semilla. El constructor de Unity (Editor/SandboxBuilder.MolinoInterior.cs) las coloca y las gira.

Escala: edificio humano (puerta 1,9 m, palanca a 1,55 m) con muebles de gato (mesa a DeskHeight = 0,32 m).
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from kit_formas import *  # noqa: E402,F401,F403

# Claves que ya traduce el constructor del kit de Valdara (SandboxBuilder.Kit.cs) y claves nuevas del molino.
MATERIALS.update({
    "Viga": (0.30, 0.20, 0.13), "MaderaCalida": (0.55, 0.36, 0.22), "MaderaNueva": (0.72, 0.52, 0.32),
    "Puerta": (0.36, 0.22, 0.13), "Caja": (0.60, 0.44, 0.27), "Hierro": (0.30, 0.30, 0.33),
    "Piedra": (0.55, 0.55, 0.58), "PiedraMolino": (0.62, 0.58, 0.50), "Zocalo": (0.55, 0.53, 0.50),
    "Bronce": (0.75, 0.58, 0.28), "Cobre": (0.72, 0.43, 0.27), "LuzMiel": (1.0, 0.78, 0.40),
    "Cuerda": (0.62, 0.52, 0.36), "Lona": (0.90, 0.84, 0.68), "Papel": (0.92, 0.86, 0.70),
    "TierraOscura": (0.25, 0.20, 0.15), "Barro": (0.68, 0.36, 0.22),
    # Nuevas (van a la tabla del constructor: ver LEEME.md).
    "MolinoPomo": (0.62, 0.50, 0.24), "SimboloGota": (0.30, 0.55, 0.85), "SimboloRueda": (0.85, 0.60, 0.30),
    "SimboloCasa": (0.90, 0.90, 0.85),
})

# ------------------------------------------------------------------ ayudas locales


def madero(p, x0, x1, y0, y1, z0, z1, mat="Viga", bisel=0.012, semilla=0):
    """Madero o sillar con las aristas matadas, dado por sus extremos (en cualquier orden). Con bisel 0, una caja simple."""
    if bisel <= 0:
        p.box(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), mat)
        return
    bloque(p, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), mat,
           bisel=bisel, azar=0.003, semilla=semilla)


def barra(p, a, b, ancho, z0, z1, mat="Viga"):
    """Barra inclinada en el plano XY, de a a b (x, y), con grosor en z entre z0 y z1: tirantes y jabalcones."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n * ancho / 2, dx / n * ancho / 2
    p.hull([(q[0] + s * nx, q[1] + s * ny, z) for q in (a, b) for s in (-1, 1) for z in (z0, z1)], mat)


def eje_x(p, x0, x1, y, z, radio, mat, seg=10):
    p.frustum((x0, y, z), (1, 0, 0), radio, radio, x1 - x0, seg, mat)


def banda(p, x0, x1, y0, y1, z0, z1, mat="Hierro"):
    p.box(min(x0, x1), max(x0, x1), y0, y1, min(z0, z1), max(z0, z1), mat)


# ------------------------------------------------------------------ 1. Rodapié y friso

def rodapie(variante):
    """Friso de pared de 2 m a lo largo de x, con el muro en z = 0 y el relieve hacia −z. Altura 1,1 m."""
    p = piece("Rodapie_Friso_" + "AB"[variante])
    rng = random.Random(41 + variante)
    madero(p, -1.0, 1.0, 0.0, 0.14, -0.075, 0.0, "Viga", semilla=1 + variante)            # zócalo
    if variante == 0:
        # Tablas verticales de distinto largo, con montantes y cornisa.
        for i in range(10):
            x = -0.9 + i * 0.2
            top = 1.0 + rng.uniform(-0.03, 0.0)
            madero(p, x - 0.092, x + 0.092, 0.14, top, -0.045, 0.0, "MaderaCalida", 0)
        for x in (-0.96, 0.0, 0.96):
            madero(p, x - 0.04, x + 0.04, 0.0, 1.08, -0.085, 0.0, "Viga", 0.01, 7)
        madero(p, -1.0, 1.0, 1.0, 1.1, -0.09, 0.0, "Viga", 0.012, 5)                      # cornisa
    else:
        # Entrepaños de tablas horizontales con un tirante en aspa en cada hueco.
        for k, hueco in enumerate((-0.5, 0.5)):
            for j in range(4):
                y = 0.15 + j * 0.2
                madero(p, hueco - 0.46, hueco + 0.46, y, y + 0.19, -0.04, 0.0, "MaderaCalida", 0)
            barra(p, (hueco - 0.42, 0.18), (hueco + 0.42, 0.96), 0.07, -0.07, -0.035, "Viga")
        for x in (-0.95, 0.0, 0.95):
            madero(p, x - 0.05, x + 0.05, 0.0, 1.04, -0.09, 0.0, "Viga", 0.012, 11)
        madero(p, -1.0, 1.0, 1.04, 1.12, -0.1, 0.0, "Viga", 0.012, 13)


# ------------------------------------------------------------------ 2. Postes, tirantes, cerchas

def poste(variante):
    """Poste de soporte con zapata de piedra, abrazaderas de hierro y capitel con jabalcones.
    A: cuadrado, 2,55 m (sostiene la viga del golpe). B: octogonal, 4,7 m (casa alta)."""
    p = piece("Poste_Soporte_" + "AB"[variante])
    if variante == 0:
        alto = 2.55
        madero(p, -0.17, 0.17, 0.0, 0.22, -0.17, 0.17, "PiedraMolino", 0.03, 2)
        madero(p, -0.1, 0.1, 0.22, alto - 0.2, -0.1, 0.1, "MaderaCalida", 0.012, 3)
        for y in (0.7, 1.6):
            banda(p, -0.115, 0.115, y, y + 0.08, -0.115, 0.115)
        madero(p, -0.15, 0.15, alto - 0.2, alto, -0.15, 0.15, "Viga", 0.015, 4)         # capitel
        for s in (-1, 1):
            barra(p, (s * 0.1, alto - 0.65), (s * 0.5, alto - 0.2), 0.1, -0.06, 0.06, "Viga")
            madero(p, s * 0.1 - 0.02, s * 0.1 + 0.02, alto - 0.75, alto - 0.6, -0.06, 0.06, "MaderaNueva", 0.005, 5)  # cuñas
    else:
        alto = 4.7
        madero(p, -0.22, 0.22, 0.0, 0.28, -0.22, 0.22, "PiedraMolino", 0.04, 6)
        p.frustum((0, 0.28, 0), (0, 1, 0), 0.15, 0.135, alto - 0.55, 8, "MaderaCalida", phase=0.39)
        for y in (0.9, 2.1, 3.3):
            p.frustum((0, y, 0), (0, 1, 0), 0.17, 0.17, 0.09, 8, "Hierro", phase=0.39)
        madero(p, -0.2, 0.2, alto - 0.27, alto, -0.2, 0.2, "Viga", 0.02, 8)
        for s in (-1, 1):
            barra(p, (s * 0.14, alto - 0.9), (s * 0.7, alto - 0.27), 0.12, -0.07, 0.07, "Viga")


def tirante():
    """Tirante de 7,8 m a lo largo de x, con las dos cabezas en el muro, estribos de hierro y un zapato central
    para el pendolón. Origen en el centro de la cara de abajo."""
    p = piece("Tirante")
    madero(p, -3.9, 3.9, 0.0, 0.2, -0.09, 0.09, "Viga", 0.014, 21)
    for x in (-3.55, 3.55):
        banda(p, x - 0.05, x + 0.05, -0.02, 0.22, -0.105, 0.105)
    madero(p, -0.14, 0.14, 0.2, 0.26, -0.11, 0.11, "Viga", 0.012, 22)                   # zapato del pendolón
    for x in (-1.9, 1.9):
        madero(p, x - 0.05, x + 0.05, -0.12, 0.0, -0.06, 0.06, "MaderaNueva", 0.008, 23)  # cuñas de ajuste


def cercha(alto, nombre, doble):
    """Cercha de par e hilera sobre el muro (origen en el centro de la cara alta del muro): tirante, dos pares,
    pendolón, dos jabalcones y, en la casa alta, un collar con dos péndolas."""
    p = piece(nombre)
    mitad = 3.9
    madero(p, -mitad, mitad, 0.0, 0.2, -0.08, 0.08, "Viga", 0.014, 31)                   # tirante
    for s in (-1, 1):
        barra(p, (s * mitad, 0.12), (0.0, alto), 0.16, -0.075, 0.075, "Viga")             # par
    madero(p, -0.07, 0.07, 0.2, alto - 0.15, -0.07, 0.07, "Viga", 0.01, 32)               # pendolón
    for s in (-1, 1):
        barra(p, (s * 0.07, 0.9), (s * 2.1, alto * 0.5), 0.1, -0.06, 0.06, "Viga")        # jabalcón
    if doble:
        madero(p, -1.7, 1.7, alto * 0.52, alto * 0.52 + 0.14, -0.07, 0.07, "Viga", 0.012, 33)  # collar
        for s in (-1, 1):
            madero(p, s * 1.7 - 0.06, s * 1.7 + 0.06, 0.2, alto * 0.52, -0.06, 0.06, "Viga", 0.01, 34)
    banda(p, -0.1, 0.1, alto - 0.35, alto - 0.2, -0.095, 0.095)                          # abrazadera del vértice
    banda(p, -0.1, 0.1, 0.2, 0.3, -0.095, 0.095)
    for s in (-1, 1):
        banda(p, s * 3.6 - 0.04, s * 3.6 + 0.04, -0.01, 0.21, -0.09, 0.09)


# ------------------------------------------------------------------ 3. Viga del golpe

def viga_del_golpe():
    """Viga maestra que cruza el vestíbulo de pared a pared, a 2,55–2,80 m. Es lo que se ve en la silueta de C03.03 (el
    golpe): ancha, con cabezas en los muros, abrazaderas, un jabalcón a cada pared y un calce en el centro. Eje a lo
    largo de x; origen en el centro de su proyección en el suelo."""
    p = piece("Viga_del_golpe")
    madero(p, -3.85, 3.85, 2.55, 2.80, -0.11, 0.11, "Viga", 0.02, 51)
    for x in (-3.55, -1.2, 1.2, 3.55):
        banda(p, x - 0.04, x + 0.04, 2.52, 2.83, -0.125, 0.125)
    for s in (-1, 1):
        barra(p, (s * 3.8, 2.2), (s * 3.2, 2.55), 0.12, -0.07, 0.07, "Viga")           # jabalcón a la pared
        madero(p, s * 3.0 - 0.05, s * 3.0 + 0.05, 2.45, 2.55, -0.06, 0.06, "MaderaNueva", 0.006, 52)
    madero(p, -0.25, 0.25, 2.80, 2.86, -0.09, 0.09, "Viga", 0.01, 53)                  # calce central


# ------------------------------------------------------------------ 4. Puerta y umbral

def marco_puerta():
    """Marco de la puerta de entrada: vano 1,1 × 1,9 m en un muro de 0,25 m. Origen en el centro del vano, en el suelo,
    en el plano medio del muro (z = 0). Jambas y dintel sobresalen 3 cm por cada cara."""
    p = piece("Marco_Puerta")
    for s in (-1, 1):
        madero(p, s * 0.55, s * 0.67, 0.0, 1.95, -0.16, 0.16, "Viga", 0.012, 61)
        banda(p, s * 0.61 - 0.07, s * 0.61 + 0.07, 0.35, 0.43, -0.165, 0.165)
        banda(p, s * 0.61 - 0.07, s * 0.61 + 0.07, 1.45, 1.53, -0.165, 0.165)
    madero(p, -0.67, 0.67, 1.9, 2.06, -0.16, 0.16, "Viga", 0.014, 63)                    # dintel
    barra(p, (-0.7, 2.06), (-0.5, 2.25), 0.1, -0.09, 0.09, "Viga")
    barra(p, (0.7, 2.06), (0.5, 2.25), 0.1, -0.09, 0.09, "Viga")                         # remate
    madero(p, -0.5, 0.5, 2.06, 2.14, -0.14, 0.14, "Viga", 0.01, 64)


def sillar_umbral():
    """Sillar de piedra del umbral, 1,3 × 0,05 × 0,64 m. Sube 5 cm sobre el suelo interior: ni escalón pisable (> 0,12 m)
    ni hueco. Con las aristas de entrada achaflanadas y dos juntas. Origen en el centro de su cara inferior (z = 0)."""
    p = piece("Sillar_Umbral")
    p.hull([(x, y, z) for x, y in ((-0.65, 0.0), (0.65, 0.0), (-0.64, 0.05), (0.64, 0.05)) for z in (-0.32, 0.32)]
           + [(x, 0.03, z) for x in (-0.65, 0.65) for z in (-0.35, 0.35)], "Piedra")
    for x in (-0.3, 0.3):
        madero(p, x - 0.01, x + 0.01, 0.045, 0.052, -0.3, 0.3, "Zocalo", 0.003, 65)   # juntas


# ------------------------------------------------------------------ 5. Compuerta

def marco_compuerta():
    """Marco de la compuerta del cuarto: vano de 1,4 m en el muro divisorio (0,25). Origen en el centro del vano, en el
    suelo, en el plano medio del muro. Jambas que cubren el canto del muro, dintel y cuatro abrazaderas."""
    p = piece("Marco_Compuerta")
    for s in (-1, 1):
        madero(p, s * 0.7, s * 0.84, 0.0, 2.2, -0.16, 0.16, "Viga", 0.012, 66)
        for y in (0.5, 1.5):
            banda(p, s * 0.77 - 0.075, s * 0.77 + 0.075, y, y + 0.08, -0.17, 0.17)
    madero(p, -0.84, 0.84, 2.05, 2.2, -0.16, 0.16, "Viga", 0.014, 68)


def guias_compuerta():
    """Guías de hierro (perfil en U) por las que baja la hoja, una a cada lado, de 2,05 m. Origen en el centro del vano, en
    el suelo. Entre ellas queda la ranura de 0,22 m de la hoja."""
    p = piece("Guias_Compuerta")
    for s in (-1, 1):
        x = s * 0.72
        banda(p, x - 0.03, x + 0.03, 0.0, 2.05, -0.12, -0.105)
        banda(p, x - 0.03, x + 0.03, 0.0, 2.05, 0.105, 0.12)
        for y in (0.2, 0.9, 1.6):
            banda(p, x - 0.035, x + 0.035, y, y + 0.05, -0.125, 0.125)


def hoja_compuerta():
    """Hoja de la compuerta (se parenta a la caja con colisión, que es la que baja): 1,4 × 2,0 × 0,2 m, de tablas
    verticales con dos cercos, un tirante en diagonal y un anillo de hierro. Origen en el centro de la base."""
    p = piece("Hoja_Compuerta")
    rng = random.Random(71)
    for i in range(7):
        x = -0.6 + i * 0.2
        madero(p, x - 0.098, x + 0.098, 0.0, 2.0 - rng.uniform(0.0, 0.025), -0.1, 0.1, "Puerta", 0.01, 70 + i)
    for y in (0.35, 1.5):
        madero(p, -0.68, 0.68, y, y + 0.16, -0.125, -0.1, "Viga", 0.01, 72)
        madero(p, -0.68, 0.68, y, y + 0.16, 0.1, 0.125, "Viga", 0.01, 73)
    barra(p, (-0.62, 0.45), (0.62, 1.55), 0.12, -0.14, -0.115, "Viga")
    for x in (-0.6, 0.6):
        banda(p, x - 0.03, x + 0.03, 0.3, 1.7, -0.13, -0.12)
    p.frustum((0.0, 1.15, -0.13), (0, 0, -1), 0.07, 0.07, 0.025, 12, "Hierro")           # anillo
    p.frustum((0.0, 1.15, -0.155), (0, 0, -1), 0.045, 0.045, 0.02, 12, "Puerta")


# ------------------------------------------------------------------ 6. Carril y caja

def carril():
    """Carril de la caja: dos raíles de hierro a z = ±0,2 de x = −1,45 a 1,5, durmientes cada 0,35 m y tope de piedra y
    hierro en x = 1,5–1,62. Origen en el centro del carril (z = 7 del molino), sobre el suelo (y = 0,04)."""
    p = piece("Carril_Durmientes")
    for z in (-0.2, 0.2):
        madero(p, -1.45, 1.5, 0.0, 0.035, z - 0.03, z + 0.03, "Hierro", 0.004, 81)
    for i in range(9):
        x = -1.25 + i * 0.35
        madero(p, x - 0.06, x + 0.06, 0.0, 0.025, -0.34, 0.34, "Viga", 0.006, 82 + i)
    madero(p, 1.50, 1.62, 0.0, 0.3, -0.35, 0.35, "PiedraMolino", 0.02, 83)               # tope
    banda(p, 1.44, 1.5, 0.05, 0.26, -0.3, 0.3)
    for z in (-0.3, 0.3):
        banda(p, 1.46, 1.64, 0.0, 0.05, z - 0.04, z + 0.04)


def caja_reforzada():
    """Caja con asas: el mismo volumen que la colisión (0,6 × 0,5 × 0,6), de tablas con postes de esquina, cercos de
    hierro y asas de cuerda en las dos caras de x. La tapa queda plana a 0,5 m: es el peldaño. Origen en el centro de la
    base."""
    p = piece("Caja_Reforzada")
    for lado in (-1, 1):
        for j in range(4):
            y = 0.02 + j * 0.12
            madero(p, lado * 0.288, lado * 0.312, y, y + 0.115, -0.26, 0.26, "Caja", 0)          # caras de x
            madero(p, -0.26, 0.26, y, y + 0.115, lado * 0.288, lado * 0.312, "Caja", 0)      # caras de z
    madero(p, -0.3, 0.3, 0.0, 0.02, -0.3, 0.3, "Viga", 0.004, 95)                        # fondo
    for sx in (-1, 1):
        for sz in (-1, 1):
            madero(p, sx * 0.275 - 0.025, sx * 0.275 + 0.025, 0.0, 0.5, sz * 0.275 - 0.025, sz * 0.275 + 0.025, "Viga", 0.006, 96)
    for y in (0.1, 0.38):
        for s in (-1, 1):
            banda(p, -0.3, 0.3, y, y + 0.04, s * 0.3 - 0.016, s * 0.3 + 0.016)
            banda(p, s * 0.3 - 0.016, s * 0.3 + 0.016, y, y + 0.04, -0.3, 0.3)
    for sx in (-1, 1):                                # asas de cuerda
        x = sx * 0.31
        tubo(p, [(x, 0.36, -0.12), (x + sx * 0.06, 0.32, -0.08), (x + sx * 0.07, 0.32, 0.08), (x, 0.36, 0.12)],
             [0.02, 0.02, 0.02, 0.02], "Cuerda", pasos=3, segmentos=6)
        for z in (-0.12, 0.12):
            banda(p, sx * 0.3 - 0.02, sx * 0.3 + 0.02, 0.35, 0.39, z - 0.02, z + 0.02)
    for i in range(3):                                # tapa: tablas sin sobresalir de 0,5
        z = -0.18 + i * 0.18
        madero(p, -0.27, 0.27, 0.485, 0.5, z - 0.085, z + 0.085, "Caja", 0)


# ------------------------------------------------------------------ 7. Palanca y mecanismo

def palanca_soporte():
    """Soporte de la palanca: placa de hierro al muro (el muro está a 0,145 m detrás, +z), zapata de piedra, dos mejillas
    con el eje de bronce en (0; 0,2) y un sector curvo con topes a ±35° al lado. Origen en el centro de la base de la
    palanca (el cuerpo actual de 0,3 × 0,2 × 0,16)."""
    p = piece("Palanca_Soporte")
    madero(p, -0.15, 0.15, 0.0, 0.2, 0.05, 0.145, "Hierro", 0.012, 111)                  # placa al muro
    madero(p, -0.1, 0.1, 0.0, 0.07, -0.08, 0.06, "PiedraMolino", 0.012, 112)           # zapata
    for s in (-1, 1):
        madero(p, s * 0.06 - 0.02, s * 0.06 + 0.02, 0.04, 0.3, -0.05, 0.05, "Hierro", 0.006, 113)  # mejillas
        p.frustum((s * 0.09, 0.2, 0.0), (s, 0, 0), 0.04, 0.04, 0.012, 10, "Bronce")
    eje_x(p, -0.09, 0.09, 0.2, 0.0, 0.025, "Bronce", 8)                                    # eje
    arco = [(0.13, 0.2 + 0.32 * math.cos(math.radians(a)), -0.32 * math.sin(math.radians(a))) for a in range(-35, 36, 10)]
    p.sweep(arco, [0.012] * len(arco), "Hierro", segments=6)
    for a in (-35.0, 35.0):                                                                # topes
        y, z = 0.2 + 0.32 * math.cos(math.radians(a)), -0.32 * math.sin(math.radians(a))
        madero(p, 0.105, 0.155, y - 0.03, y + 0.03, z - 0.03, z + 0.03, "Hierro", 0.005, 114)
    for z in (-0.18, 0.0, 0.18):                                                            # radios del sector
        p.hull([(0.13 + dx, y, zz) for dx in (-0.006, 0.006) for y, zz in ((0.2, 0.0), (0.2 + 0.32 * math.cos(math.asin(-z / 0.32)), z))],
               "Hierro")


def palanca_vara():
    """Vara de la palanca, de madera dura con un cerco de hierro abajo y un forro de cuerda, para colgar del eje (origen en
    el eje, sube a 0,4 m). El pomo es otra pieza."""
    p = piece("Palanca_Vara")
    p.frustum((0, 0.0, 0), (0, 1, 0), 0.032, 0.024, 0.4, 8, "Puerta", phase=0.39)
    p.frustum((0, 0.0, 0), (0, 1, 0), 0.043, 0.043, 0.06, 8, "Hierro", phase=0.39)
    p.frustum((0, 0.3, 0), (0, 1, 0), 0.03, 0.03, 0.07, 8, "Cuerda", phase=0.39)           # forro
    p.frustum((0, 0.37, 0), (0, 1, 0), 0.034, 0.034, 0.03, 8, "Hierro", phase=0.39)        # casquillo del pomo


def palanca_pomo():
    """Pomo de la palanca: malla separada, con su propio material mate (MolinoPomo) para que PalancaResalte pueda darle un
    brillo tenue sin tocar la vara. Origen en su centro; el constructor lo sube a 0,42 m del eje."""
    p = piece("Palanca_Pomo")
    perfil = [(0.0, -0.045)] + [(0.045 * math.sin(math.radians(t)), -0.045 * math.cos(math.radians(t))) for t in range(20, 181, 20)]
    p.lathe(perfil, "MolinoPomo", segments=12)
    p.frustum((0, -0.07, 0), (0, 1, 0), 0.03, 0.03, 0.03, 8, "Hierro", phase=0.39)


def mecanismo_engranaje():
    """Engranaje de pared (r = 0,285 m, 12 dientes, cuatro radios) con cubo de bronce. Eje a lo largo de z; origen en el centro,
    en la cara del muro; el relieve sale hacia −z (0,1 m)."""
    p = piece("Mecanismo_Engranaje")
    z0, z1 = -0.07, -0.01
    n = 16
    for i in range(n):                                   # aro
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p.hull([(r * math.cos(a), r * math.sin(a), z) for a in (a0, a1) for r in (0.17, 0.225) for z in (z0, z1)], "Hierro")
    for i in range(12):                                  # dientes
        a = 2 * math.pi * i / 12
        c, s = math.cos(a), math.sin(a)
        pts = []
        for rr, w in ((0.22, 0.045), (0.285, 0.03)):
            for k in (-1, 1):
                pts += [(rr * c - s * w * k, rr * s + c * w * k, z) for z in (z0, z1)]
        p.hull(pts, "Hierro")
    for i in range(4):                                   # radios
        a = math.pi / 2 * i + 0.4
        c, s = math.cos(a), math.sin(a)
        p.hull([(r * c - s * w, r * s + c * w, z) for r in (0.05, 0.2) for w in (-0.022, 0.022) for z in (z0 + 0.01, z1 - 0.01)], "Hierro")
    p.frustum((0, 0, z1), (0, 0, -1), 0.07, 0.07, 0.09, 12, "Bronce")                      # cubo
    p.frustum((0, 0, -0.1), (0, 0, -1), 0.03, 0.03, 0.05, 8, "Bronce")


def mecanismo_cadena():
    """Cadena de 1,3 m, eslabones planos alternos de 3,5 cm. Cuelga del eje (origen arriba, baja por −y)."""
    p = piece("Mecanismo_Cadena")
    for i in range(18):
        y = -i * 0.072
        if i % 2 == 0:
            madero(p, -0.018, 0.018, y - 0.085, y, -0.007, 0.007, "Hierro", 0)
        else:
            madero(p, -0.007, 0.007, y - 0.085, y, -0.018, 0.018, "Hierro", 0)


def mecanismo_contrapeso():
    """Contrapeso de piedra con argolla, para el final de la cadena. Origen en la argolla (arriba); el peso cuelga 0,5 m."""
    p = piece("Mecanismo_Contrapeso")
    p.frustum((0, 0, -0.01), (0, 0, 1), 0.035, 0.035, 0.02, 10, "Hierro")
    banda(p, -0.015, 0.015, -0.12, 0.03, -0.01, 0.01)
    p.hull([(-0.1, -0.12, -0.08), (0.1, -0.12, -0.08), (-0.1, -0.12, 0.08), (0.1, -0.12, 0.08),
            (-0.14, -0.22, -0.12), (0.14, -0.22, -0.12), (-0.14, -0.22, 0.12), (0.14, -0.22, 0.12),
            (-0.15, -0.5, -0.13), (0.15, -0.5, -0.13), (-0.15, -0.5, 0.13), (0.15, -0.5, 0.13)], "PiedraMolino")
    banda(p, -0.152, 0.152, -0.33, -0.28, -0.132, 0.132)


# ------------------------------------------------------------------ 8. Luz

def candil_pared():
    """Candil de pared: placa de hierro, brazo curvo, copela y fanal de cristal («Luz miel»). Origen en el punto de contacto con
    el muro (z = 0); sale hacia −z 0,24 m. El cristal es la malla que LucesLocales registra."""
    p = piece("Candil_Pared")
    madero(p, -0.05, 0.05, -0.14, 0.14, 0.0, 0.025, "Hierro", 0.006, 121)
    for y in (-0.1, 0.1):
        p.frustum((0, y, 0.0), (0, 0, -1), 0.014, 0.014, 0.03, 6, "Bronce")
    tubo(p, [(0, 0.0, -0.025), (0, 0.0, -0.1), (0, 0.04, -0.17), (0, 0.06, -0.22)], [0.016, 0.014, 0.014, 0.014], "Hierro",
         pasos=3, segmentos=6)
    p.lathe([(0.0, 0.055), (0.06, 0.06), (0.065, 0.075), (0.05, 0.095)], "Bronce", center=(0, 0, -0.24), segments=12)
    p.lathe([(0.048, 0.095), (0.056, 0.14), (0.05, 0.2), (0.044, 0.225)], "LuzMiel", center=(0, 0, -0.24), segments=12, cap=False)
    p.frustum((0, 0.225, -0.24), (0, 1, 0), 0.056, 0.012, 0.045, 12, "Hierro")


def farol_colgante():
    """Farol colgante de la familia Farol: cadena corta, tapa de pirámide, cuatro montantes, cristal («Luz miel») y peana. Origen
    en el punto de sujeción del techo; cuelga 0,95 m. Cristal y mecha a −0,62 m."""
    p = piece("Farol_Colgante")
    for i in range(6):
        y = -i * 0.07
        if i % 2 == 0:
            madero(p, -0.014, 0.014, y - 0.075, y, -0.006, 0.006, "Hierro", 0)
        else:
            madero(p, -0.006, 0.006, y - 0.075, y, -0.014, 0.014, "Hierro", 0)
    p.frustum((0, -0.5, 0), (0, 1, 0), 0.028, 0.028, 0.08, 8, "Hierro")
    p.hull([(x, -0.5, z) for x in (-0.14, 0.14) for z in (-0.14, 0.14)] + [(0.0, -0.42, 0.0)], "Hierro")      # tapa
    madero(p, -0.15, 0.15, -0.53, -0.5, -0.15, 0.15, "Hierro", 0.006, 3)
    for x in (-0.115, 0.115):
        for z in (-0.115, 0.115):
            madero(p, x - 0.014, x + 0.014, -0.8, -0.53, z - 0.014, z + 0.014, "Hierro", 0.003, 4)
    p.box(-0.1, 0.1, -0.79, -0.54, -0.1, 0.1, "LuzMiel")
    p.hull([(x, -0.8, z) for x in (-0.13, 0.13) for z in (-0.13, 0.13)] + [(x, -0.86, z) for x in (-0.08, 0.08) for z in (-0.08, 0.08)],
           "Bronce")
    p.frustum((0, -0.86, 0), (0, -1, 0), 0.02, 0.005, 0.09, 8, "Bronce")


# ------------------------------------------------------------------ 9. Eje y cojinete

def eje_rueda():
    """Eje de la rueda: árbol de madera de 0,26 m de diámetro que sale del muro del río (origen en el eje, en la cara interior del
    muro) 1,9 m hacia −x, con tres cercos de hierro, un manguito de piedra en el muro y la punta con chaveta. Lo sostiene el
    cojinete."""
    p = piece("Eje_Rueda")
    p.frustum((0.0, 0, 0), (-1, 0, 0), 0.13, 0.12, 1.9, 12, "MaderaCalida")
    for x in (-0.25, -0.85, -1.55):
        p.frustum((x, 0, 0), (-1, 0, 0), 0.145, 0.145, 0.09, 12, "Hierro")
    p.frustum((0.05, 0, 0), (-1, 0, 0), 0.24, 0.24, 0.12, 12, "PiedraMolino")             # manguito
    p.frustum((-1.9, 0, 0), (-1, 0, 0), 0.07, 0.07, 0.1, 8, "Hierro")
    madero(p, -1.97, -1.93, -0.02, 0.02, -0.09, 0.09, "Bronce", 0.003, 3)


def cojinete():
    """Cojinete del eje: dos postes de roble con una silla y un casquillo de bronce a 1,6 m del suelo, sobre zapata de piedra. Origen
    en el centro de la zapata, en el suelo; el eje pasa a lo largo de x a y = 1,6."""
    p = piece("Cojinete")
    madero(p, -0.28, 0.28, 0.0, 0.14, -0.3, 0.3, "PiedraMolino", 0.025, 131)
    for z in (-0.2, 0.2):
        madero(p, -0.09, 0.09, 0.14, 1.5, z - 0.07, z + 0.07, "Viga", 0.012, 132)
        banda(p, -0.095, 0.095, 0.6, 0.67, z - 0.075, z + 0.075)
    madero(p, -0.14, 0.14, 1.42, 1.5, -0.3, 0.3, "Viga", 0.01, 133)
    p.frustum((-0.1, 1.6, 0), (1, 0, 0), 0.19, 0.19, 0.2, 12, "Bronce")                    # casquillo
    madero(p, -0.11, 0.11, 1.78, 1.84, -0.1, 0.1, "Hierro", 0.005, 134)


# ------------------------------------------------------------------ 10. Mobiliario de gato

def mesa_gato():
    """Mesa de trabajo de la molinera a escala del gato: tablero de 1 × 0,6 m con su superficie a 0,32 m (DeskHeight), cuatro patas
    torneadas con travesaño, faldón y un cajón. Origen en el centro del suelo."""
    p = piece("Mesa_Gato")
    for i in range(4):
        z = -0.225 + i * 0.15
        madero(p, -0.5, 0.5, 0.29, 0.32, z - 0.073, z + 0.073, "MaderaCalida", 0.004, i)
    for s in (-1, 1):
        madero(p, -0.46, 0.46, 0.24, 0.29, s * 0.25 - 0.01, s * 0.25 + 0.01, "Viga", 0.006, 5)    # faldones
        madero(p, s * 0.46 - 0.01, s * 0.46 + 0.01, 0.24, 0.29, -0.26, 0.26, "Viga", 0.006, 7)
        for sz in (-1, 1):
            p.lathe([(0.035, 0.0), (0.03, 0.04), (0.04, 0.09), (0.028, 0.14), (0.03, 0.2), (0.04, 0.24)], "Viga",
                    center=(s * 0.45, 0, sz * 0.25), segments=8)
    madero(p, -0.45, 0.45, 0.07, 0.1, -0.015, 0.015, "Viga", 0.004, 8)                    # travesaño
    madero(p, -0.12, 0.12, 0.2, 0.275, -0.265, -0.245, "MaderaNueva", 0.006, 9)           # frente del cajón
    p.frustum((0, 0.235, -0.265), (0, 0, -1), 0.014, 0.014, 0.02, 6, "Bronce")


def banco():
    """Banco bajo de gato: asiento de 0,8 × 0,25 m a 0,22 m, dos patas de tablón y un travesaño. Origen en el suelo."""
    p = piece("Banco")
    madero(p, -0.4, 0.4, 0.19, 0.22, -0.125, 0.125, "MaderaCalida", 0.006, 151)
    for s in (-1, 1):
        madero(p, s * 0.32 - 0.03, s * 0.32 + 0.03, 0.0, 0.19, -0.11, 0.11, "Viga", 0.006, 152)
        barra(p, (s * 0.32, 0.05), (s * 0.1, 0.17), 0.04, -0.01, 0.01, "Viga")
    madero(p, -0.35, 0.35, 0.07, 0.1, -0.012, 0.012, "Viga", 0.004, 153)


def estante(variante):
    """A: poyo de 0,5 × 0,5 m con la tapa a 0,3 m (para la placa testigo). B: estantería de pared de 0,9 × 0,4 × 0,9 con dos balda y
    frascos (dorso hacia +z). Origen en el suelo."""
    p = piece("Estante_" + "AB"[variante])
    rng = random.Random(161 + variante)
    if variante == 0:
        for s in (-1, 1):
            madero(p, s * 0.235 - 0.02, s * 0.235 + 0.02, 0.0, 0.28, -0.25, 0.25, "MaderaCalida", 0.006, 1)
            madero(p, -0.25, 0.25, 0.0, 0.28, s * 0.235 - 0.015, s * 0.235 + 0.015, "MaderaCalida", 0.006, 2)
            for t in (-1, 1):
                madero(p, s * 0.235 - 0.025, s * 0.235 + 0.025, 0.0, 0.3, t * 0.235 - 0.025, t * 0.235 + 0.025, "Viga", 0.005, 8)
        for i in range(3):
            z = -0.17 + i * 0.17
            madero(p, -0.25, 0.25, 0.28, 0.3, z - 0.085, z + 0.085, "Viga", 0.004, 3 + i)
        madero(p, -0.15, 0.15, 0.1, 0.2, -0.254, -0.248, "Viga", 0.003, 9)               # panel con marco
    else:
        for s in (-1, 1):
            madero(p, s * 0.43 - 0.03, s * 0.43 + 0.03, 0.0, 0.9, -0.2, 0.2, "Viga", 0.008, 10)
        for y in (0.04, 0.34, 0.64, 0.87):
            madero(p, -0.46, 0.46, y, y + 0.035, -0.2, 0.2, "MaderaCalida", 0.006, 11)
        madero(p, -0.4, 0.4, 0.04, 0.87, 0.19, 0.2, "Viga", 0.004, 12)
        for k, x in enumerate((-0.3, -0.12, 0.08, 0.28)):
            for y in (0.075, 0.375):
                p.frustum((x, y, -0.05), (0, 1, 0), 0.04, 0.045, rng.uniform(0.1, 0.2), 8, "Barro" if k % 2 else "Cobre")
        madero(p, -0.38, -0.14, 0.675, 0.69, -0.17, 0.1, "Papel", 0.003, 13)


def soporte_pedestal():
    """Pedestal de piedra del soporte del molino: zócalo, fuste con acanaladuras y capitel con copa. La cara de arriba queda a
    0,8 m (donde se instala la pieza de reparación). Origen en el centro del suelo."""
    p = piece("Soporte_Pedestal")
    p.lathe([(0.0, 0.0), (0.26, 0.0), (0.26, 0.05), (0.22, 0.07), (0.15, 0.1), (0.13, 0.16), (0.12, 0.6), (0.14, 0.68), (0.2, 0.74),
             (0.2, 0.8), (0.0, 0.8)], "PiedraMolino", segments=12)
    for i in range(6):
        a = math.pi / 3 * i
        c, s = math.cos(a), math.sin(a)
        p.hull([(r * c - w * s, y, r * s + w * c) for r, w in ((0.115, -0.015), (0.115, 0.015), (0.135, -0.012), (0.135, 0.012))
                for y in (0.2, 0.56)], "Zocalo")
    p.lathe([(0.2, 0.8), (0.2, 0.805), (0.155, 0.805)], "Bronce", segments=12, cap=False)


def atril():
    """Atril de la ranura de la placa: 0,3 × 0,2 m, de 0,4 m en el frente a 0,5 en el dorso, con el tablero inclinado y un labio para
    que la placa no resbale. Origen en el centro del suelo; frente hacia −z."""
    p = piece("Atril")
    for s in (-1, 1):
        madero(p, s * 0.135 - 0.015, s * 0.135 + 0.015, 0.0, 0.5, -0.1, 0.1, "MaderaCalida", 0.005, 171)
    madero(p, -0.14, 0.14, 0.0, 0.28, 0.08, 0.1, "Viga", 0.004, 172)
    madero(p, -0.14, 0.14, 0.2, 0.22, -0.1, -0.08, "Viga", 0.004, 173)
    p.hull([(x, y, z) for x in (-0.15, 0.15) for y, z in ((0.405, -0.1), (0.425, -0.1), (0.5, 0.1), (0.52, 0.1))], "MaderaCalida")
    madero(p, -0.15, 0.15, 0.4, 0.45, -0.115, -0.1, "Viga", 0.004, 174)


def rueda_dial():
    """Rueda de símbolo: aro de piedra de 0,42 m de diámetro y 0,06 m de grueso con borde en relieve y cuatro muescas (eje a lo largo
    de z). Origen en el centro, en la cara trasera; el frente sale hacia −z."""
    p = piece("Rueda_Dial")
    p.frustum((0, 0, 0), (0, 0, -1), 0.21, 0.21, 0.06, 20, "Piedra")
    p.frustum((0, 0, -0.06), (0, 0, -1), 0.2, 0.2, 0.012, 20, "PiedraMolino")
    for i in range(4):
        a = math.pi / 2 * i + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        p.hull([(r * c - w * s, r * s + w * c, z) for r in (0.17, 0.2) for w in (-0.012, 0.012) for z in (-0.072, -0.082)], "Bronce")


def simbolo(nombre, mat):
    """Símbolo en relieve (z desde +0,01, embutido en la rueda, a −0,03 al frente)."""
    p = piece(nombre)
    if nombre.endswith("Gota"):
        perfil = [(0.0, -0.1), (0.06, -0.085), (0.09, -0.04), (0.08, 0.0), (0.05, 0.04), (0.02, 0.085), (0.0, 0.11)]
        pts = []
        for r, y in perfil:
            for k in range(14):
                a = 2 * math.pi * k / 14
                pts.append((r * math.cos(a), y, 0.01))
                pts.append((r * 0.7 * math.cos(a), y, -0.03 if r > 0.03 else -0.015))
        p.hull(pts, mat)
    elif nombre.endswith("Rueda"):
        for i in range(8):
            a0, a1 = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
            p.hull([(r * math.cos(a), r * math.sin(a), z) for a in (a0, a1) for r in (0.075, 0.11) for z in (0.01, -0.02)], mat)
        for i in range(4):
            a = math.pi / 4 * i
            p.hull([(r * math.cos(a) - w * math.sin(a), r * math.sin(a) + w * math.cos(a), z)
                    for r in (-0.09, 0.09) for w in (-0.012, 0.012) for z in (0.01, -0.016)], mat)
        p.frustum((0, 0, 0.01), (0, 0, -1), 0.028, 0.028, 0.04, 8, mat)
    else:
        p.hull([(x, y, z) for x in (-0.075, 0.075) for y in (-0.095, 0.0) for z in (0.01, -0.022)], mat)               # cuerpo
        p.hull([(x, y, z) for x, y in ((-0.1, 0.0), (0.1, 0.0), (0.0, 0.1)) for z in (0.01, -0.022)], mat)           # tejado
        p.hull([(x, y, z) for x in (-0.018, 0.018) for y in (-0.095, -0.03) for z in (-0.022, -0.03)], "Viga")      # puerta


# ------------------------------------------------------------------ 11. Almacén

def saco(variante):
    """Saco de lona atado con cuerda; B con tarima plana. Origen en el centro del suelo."""
    p = piece("Saco_" + "AB"[variante])
    r, h = (0.17, 0.4) if variante == 0 else (0.15, 0.34)
    elipsoide(p, (0, h * 0.42, 0), (r, h * 0.45, r * 0.85), "Lona", semilla=variante + 1, relieve=0.02)
    tubo(p, [(0, h * 0.84, 0), (0.0, h * 0.97, 0.0), (0.02 * (-1) ** variante, h * 1.08, 0.01)], [0.06, 0.035, 0.05], "Lona",
         pasos=3, segmentos=8)
    p.frustum((0, h * 0.9, 0), (0, 1, 0), 0.045, 0.045, 0.02, 8, "Cuerda")                # atadura
    if variante == 1:
        madero(p, -r, r, 0.0, 0.012, -r * 0.8, r * 0.8, "Viga", 0.003, 1)                 # tarima plana


def barril(variante):
    """Barril de duelas con cuatro aros de hierro; A tapado (0,7 m), B abierto con contenido (0,5 m). Origen en el centro del suelo."""
    p = piece("Barril_" + "AB"[variante])
    alto, rm = (0.7, 0.3) if variante == 0 else (0.5, 0.24)
    perfil = [(rm * 0.82, 0.0), (rm * 0.95, alto * 0.18), (rm, alto * 0.5), (rm * 0.95, alto * 0.82), (rm * 0.82, alto)]
    cierre = [(0.0, alto)] if variante == 0 else [(rm * 0.76, alto), (rm * 0.76, alto - 0.04), (0.0, alto - 0.05)]
    p.lathe([(0.0, 0.0)] + perfil + cierre, "MaderaCalida", segments=14, smooth=False)
    for y, rr in ((0.06, rm * 0.9), (alto * 0.33, rm * 0.99), (alto * 0.67, rm * 0.99), (alto - 0.1, rm * 0.9)):
        p.frustum((0, y - 0.02, 0), (0, 1, 0), rr * 1.02, rr * 1.02, 0.04, 14, "Hierro")
    if variante == 1:
        p.frustum((0, alto - 0.05, 0), (0, 1, 0), rm * 0.7, rm * 0.7, 0.012, 14, "TierraOscura")   # contenido


def herramientas(variante):
    """A: pala y rastrillo apoyados contra el muro (+z). B: tabla de pared con martillo, sierra y tenazas. Origen en el suelo (A) o en la
    base de la tabla (B)."""
    p = piece("Herramientas_" + "AB"[variante])
    if variante == 0:
        for x, largo, cabeza in ((-0.08, 1.35, "pala"), (0.12, 1.3, "rastrillo")):
            tubo(p, [(x, 0.0, -0.17), (x, largo * 0.5, -0.04), (x, largo, 0.1)], [0.018, 0.018, 0.02], "MaderaNueva", pasos=3, segmentos=6)
            if cabeza == "pala":
                p.hull([(x + sx * 0.1, 0.02, z) for sx in (-1, 1) for z in (-0.2, -0.17)]
                       + [(x + sx * 0.06, 0.26, -0.185) for sx in (-1, 1)] + [(x, 0.3, -0.175)], "Hierro")
            else:
                madero(p, x - 0.13, x + 0.13, 0.05, 0.08, -0.2, -0.17, "Hierro", 0.004, 1)
                for i in range(5):
                    xx = x - 0.12 + i * 0.06
                    madero(p, xx - 0.008, xx + 0.008, 0.0, 0.06, -0.2, -0.18, "Hierro", 0.002, i)
    else:
        madero(p, -0.45, 0.45, 0.0, 0.5, 0.0, 0.03, "Viga", 0.008, 191)
        madero(p, -0.4, -0.12, 0.06, 0.1, -0.03, 0.0, "MaderaCalida", 0.004, 1)
        p.hull([(x, y, z) for x in (-0.3, -0.18) for y in (0.38, 0.46) for z in (-0.03, -0.08)], "Hierro")     # martillo
        madero(p, -0.26, -0.22, 0.14, 0.38, -0.06, -0.03, "MaderaNueva", 0.004, 2)
        barra(p, (0.05, 0.12), (0.2, 0.42), 0.06, -0.05, -0.03, "Hierro")                                        # sierra
        madero(p, 0.2, 0.3, 0.38, 0.46, -0.05, -0.03, "Viga", 0.004, 3)
        for s in (-1, 1):
            barra(p, (0.34 + s * 0.015, 0.2), (0.34 + s * 0.05, 0.46), 0.022, -0.06, -0.035, "Hierro")           # tenazas


# ------------------------------------------------------------------ montaje

rodapie(0)
rodapie(1)
poste(0)
poste(1)
tirante()
cercha(2.1, "Cercha_Anexo", False)
cercha(2.8, "Cercha_Casa", True)
viga_del_golpe()
marco_puerta()
sillar_umbral()
marco_compuerta()
guias_compuerta()
hoja_compuerta()
carril()
caja_reforzada()
palanca_soporte()
palanca_vara()
palanca_pomo()
mecanismo_engranaje()
mecanismo_cadena()
mecanismo_contrapeso()
candil_pared()
farol_colgante()
eje_rueda()
cojinete()
mesa_gato()
banco()
estante(0)
estante(1)
soporte_pedestal()
atril()
rueda_dial()
simbolo("Rueda_Simbolo_Gota", "SimboloGota")
simbolo("Rueda_Simbolo_Rueda", "SimboloRueda")
simbolo("Rueda_Simbolo_Casa", "SimboloCasa")
saco(0)
saco(1)
barril(0)
barril(1)
herramientas(0)
herramientas(1)

termina(collection_name="MolinoInterior", fondo=(0.22, 0.16, 0.11))
