"""Kit C06 detallado. Importa las formas compartidas desde kit_formas y la biblioteca de piezas del pantano."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_formas import *  # noqa: F401,F403
from pantano_piece_library import *  # noqa: F401,F403

MATERIALS.update({
    "PiedraMusgo": (0.42, 0.47, 0.38), "FangoPantano": (0.16, 0.24, 0.24), "VidrioPantano": (0.30, 0.58, 0.66),
    "PinturaRoja": (0.47, 0.17, 0.20), "CajaPantano": (0.44, 0.27, 0.16), "LuzFriaPantano": (0.38, 0.78, 0.92),
})

# ================================================================ Piezas detalladas de C06




def rueda_coro(p):
    """Rueda de bronce incrustada en la plataforma, ocho radios y borde irregular."""
    ring(p, (0.0, 1.08, 0.0), "y", 2.55, 0.18, 0.12, 24, "MetalPantano")
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0
        p.obox((0.0, 0.0), (2.35 * math.cos(a), 2.35 * math.sin(a)), 0.13, 0.13, "MetalPantano", y0=0.98)
    p.lathe([(0.32, 1.0), (0.24, 1.20), (0.0, 1.36)], "LuzPantano", center=(0, 0, 0), segments=12, smooth=True)


def coro_detallado():
    p = piece("Coro_Detallado")
    # Anillo de losas, sillares rotos y escalera de acceso.
    for i in range(24):
        a = 2.0 * math.pi * i / 24.0
        r = 5.2 + 0.08 * math.sin(i * 2.7)
        bloque(p, (r * math.cos(a), 0.18, r * math.sin(a)), (1.35, 0.34, 0.68), "PiedraPantano", bisel=0.08, azar=0.10, semilla=200 + i, giro=math.degrees(a))
    for i in range(14):
        a = 2.0 * math.pi * i / 14.0 + 0.18
        r = 3.9
        bloque(p, (r * math.cos(a), 0.48, r * math.sin(a)), (0.95, 0.26, 0.72), "PiedraMusgo", bisel=0.06, azar=0.08, semilla=240 + i, giro=math.degrees(a))
    p.lathe([(3.6, 0.48), (3.4, 0.64), (0.0, 0.66)], "FangoPantano", center=(0, 0, 0), segments=36, smooth=True)
    rueda_coro(p)
    # Arquería rota al fondo, con dovelas sustituidas por bloques biselados y musgo colgante.
    for x in (-3.8, 0.0, 3.8):
        bloque(p, (x, 1.45, 3.65), (0.55, 2.9, 0.55), "PiedraPantano", bisel=0.06, azar=0.06, semilla=280 + int(x * 10))
    for x in (-1.9, 1.9):
        tubo(p, [(x, 2.45, 3.65), (x * 0.55, 3.6, 3.65), (0.0, 3.8, 3.65)], [0.30, 0.25, 0.08], "PiedraPantano", pasos=4, segmentos=8)
    musgo(p, (-2.8, 2.9, 3.55), (0.75, 0.16, 0.26), 301, fleco=12, largo=0.62)
    musgo(p, (2.7, 2.8, 3.58), (0.75, 0.15, 0.25), 302, fleco=12, largo=0.62)
    # Escalera frontal.
    for i in range(4):
        bloque(p, (0.0, 0.08 + i * 0.12, -5.0 + i * 0.34), (2.2 - i * 0.18, 0.16, 0.42), "PiedraPantano", bisel=0.035, azar=0.03, semilla=330 + i)
    for x in (-4.65, 4.65):
        bloque(p, (x, 1.1, 0.0), (0.34, 2.0, 0.34), "PiedraMusgo", bisel=0.04, azar=0.04, semilla=350 + int(x))
    return p


def laboratorio_detallado():
    p = piece("Laboratorio_Detallado")
    # Zócalo irregular y esquinas de sillar.
    for i in range(12):
        a = 2.0 * math.pi * i / 12.0
        bloque(p, (4.1 * math.cos(a), 0.18, 2.8 * math.sin(a)), (1.2, 0.36, 0.75), "PiedraPantano", bisel=0.06, azar=0.08, semilla=400 + i, giro=math.degrees(a))
    for x in (-3.0, 3.0):
        for z in (-1.9, 1.8):
            bloque(p, (x, 1.25, z), (0.38, 2.5, 0.38), "PiedraMusgo", bisel=0.04, azar=0.05, semilla=430 + int(x * z * 10))
    # Casa de tablas con tejado de pizarra en hiladas, buhardilla y chimenea.
    p.box(-3.0, 3.0, 0.55, 2.85, -2.05, 1.75, "MaderaHumeda")
    for z in (-2.13, 1.83):
        for i in range(12):
            x0 = -3.1 + i * 0.52
            tabla(p, (x0, z), (x0 + 0.62, z), 0.30, 0.07, "PiedraPantano", y=2.82, semilla=450 + i)
    p.hull([(-3.2, 2.8, -2.1), (3.2, 2.8, -2.1), (3.2, 2.8, 1.8), (-3.2, 2.8, 1.8), (0, 4.35, -1.9), (0, 4.35, 1.6)], "MaderaHumeda")
    bloque(p, (0, 4.15, 0.0), (0.7, 0.9, 0.65), "MetalPantano", bisel=0.05, azar=0.04, semilla=470)
    # Ventana circular con cruz y puerta arqueada sugerida por nervios.
    ring(p, (0.0, 1.85, -2.20), "z", 0.46, 0.10, 0.06, 16, "MaderaClara")
    p.obox((-0.36, 1.85), (0.36, 1.85), 0.06, 0.05, "VidrioPantano", y0=1.83)
    p.obox((0.0, 1.50), (0.0, 2.20), 0.06, 0.05, "MaderaClara", y0=1.83)
    p.box(-0.50, 0.50, 0.55, 1.65, -2.22, -2.10, "MaderaClara")
    # Anexo de vidrio con costillas curvas.
    for i in range(9):
        a = math.radians(-80 + i * 20)
        x, z = 3.7 + 1.8 * math.cos(a), -0.15 + 1.8 * math.sin(a)
        tubo(p, [(x, 0.55, z), (x, 1.8, z), (x, 3.05, z)], [0.09, 0.07, 0.05], "MaderaClara", pasos=3, segmentos=6)
    for x in (3.1, 4.2, 5.2):
        p.box(x - 0.05, x + 0.05, 0.6, 2.9, -1.85, 1.45, "MaderaClara")
    return p


def caseta_te_detallada():
    p = piece("Caseta_Te_Detallada")
    for x, z in ((-2.0, -1.3), (2.0, -1.3), (-2.0, 1.3), (2.0, 1.3)):
        bloque(p, (x, 1.35, z), (0.28, 2.7, 0.28), "MaderaHumeda", bisel=0.03, azar=0.03, semilla=500 + int(x * z))
    for x in (-2.0, 2.0):
        maroma(p, (x, 2.3, -1.3), (x, 2.3, 1.3), comba=0.10, grosor=0.035)
    p.hull([(-2.4, 2.4, -1.7), (2.4, 2.4, -1.7), (2.4, 2.4, 1.7), (-2.4, 2.4, 1.7), (0, 3.7, 0)], "PinturaRoja")
    p.box(-1.2, 1.2, 0.65, 0.76, -0.55, 0.55, "MaderaClara")
    p.lathe([(0.12, 0.76), (0.18, 0.86), (0.0, 0.97)], "MetalPantano", center=(0.0, 0.0, 0.0), segments=10, smooth=True)
    farol_colgante(p, (0.0, 2.7, -1.4))
    return p


def taller_grua_detallado():
    p = piece("Taller_Grua_Detallado")
    for x in (-3.0, 3.0):
        for z in (-1.7, 1.7):
            bloque(p, (x, 0.25, z), (0.35, 0.5, 0.35), "MaderaHumeda", bisel=0.04, azar=0.04, semilla=540 + int(x * z))
    for i in range(18):
        x0 = -3.0 + i * 0.34
        tabla(p, (x0, -1.75), (x0 + 0.30, 1.75), 0.27, 0.06, "MaderaPantano", y=0.48, semilla=560 + i)
    # Grúa en A, polea, gancho y toldo.
    tubo(p, [(-1.8, 0.5, 0.8), (0.0, 3.5, 0.8), (1.8, 0.5, 0.8)], [0.18, 0.22, 0.18], "MaderaHumeda", pasos=4, segmentos=7)
    p.sweep([(0, 3.2, 0.8), (0, 1.2, 0.8)], [0.04, 0.025], "CuerdaPantano", segments=6)
    p.lathe([(0.20, 0.9), (0.25, 1.05), (0.20, 1.2)], "MetalPantano", center=(0, 0, 0.8), segments=10, smooth=True)
    p.hull([(-2.6, 2.3, -1.9), (2.6, 2.3, -1.9), (2.6, 2.3, 1.9), (-2.6, 2.3, 1.9), (0, 3.3, 0)], "PinturaRoja")
    for x, z in ((-1.9, -1.2), (-1.1, -1.1), (1.3, -1.2)):
        bloque(p, (x, 0.85, z), (0.75, 0.7, 0.75), "CajaPantano", bisel=0.05, azar=0.08, semilla=600 + int(x * 10))
    farol_colgante(p, (2.0, 2.1, -1.5))
    return p


def tocon_detallado():
    p = piece("Tocon_Detallado")
    elipsoide(p, (0, 0.35, 0), (2.3, 0.7, 1.9), "CortezaPantano", semilla=620, relieve=0.22, subdiv=2)
    for i in range(7):
        a = 2.0 * math.pi * i / 7.0
        tubo(p, [(0.0, 0.3, 0.0), (1.1 * math.cos(a), 0.18, 1.1 * math.sin(a)), (2.8 * math.cos(a), -0.1, 2.8 * math.sin(a))], [0.24, 0.15, 0.02], "RaizVoz", pasos=4, segmentos=7)
    musgo(p, (0, 0.95, 0), (1.6, 0.18, 1.2), 630, fleco=18, largo=0.36)
    ring(p, (0, 1.18, 0), "y", 0.42, 0.08, 0.06, 16, "MetalPantano")
    p.lathe([(0.15, 1.16), (0.20, 1.35), (0.0, 1.55)], "LuzFriaPantano", center=(0, 0, 0), segments=10, smooth=True)
    return p


def portal_entrada_detallado():
    p = piece("Portal_Entrada_Detallado")
    for x in (-1.9, 1.9):
        tubo(p, [(x, -0.45, 0), (x * 0.96, 1.6, 0), (x * 0.8, 3.2, 0)], [0.38, 0.34, 0.24], "CortezaPantano", pasos=4, segmentos=8)
    tubo(p, [(-1.55, 2.9, 0), (0, 3.55, 0), (1.55, 2.9, 0)], [0.24, 0.30, 0.24], "CortezaPantano", pasos=4, segmentos=8)
    musgo(p, (0, 3.0, 0), (1.9, 0.18, 0.3), 650, fleco=16, largo=0.45)
    farol_colgante(p, (0, 2.95, -0.2))
    return p


# Piezas individuales: cada una sale como una malla independiente con origen en su apoyo.
pasarela("Pasarela_Detallada", [(-5.0, -1.1), (-2.5, -0.1), (0.0, 0.9), (2.5, 0.5), (5.0, -1.0)], semilla=11, farol_en=2)
tablon_suelto("Tablon_A", 1.75, 0.25, 21)
tablon_suelto("Tablon_B", 1.62, 0.24, 22, "MaderaClara")
tablon_suelto("Tablon_C", 1.88, 0.27, 23, "MaderaHumeda")
for name, seed in (("Cipres_A", 31), ("Cipres_B", 32), ("Cipres_C", 33)):
    cipres(name, seed)
for name, seed in (("Rodilla_A", 41), ("Rodilla_B", 42)):
    rodillas(name, seed)
for name, seed in (("Juncos_A", 51), ("Juncos_B", 52)):
    juncos(name, seed, tallos=14, radio=0.72)
for name, seed in (("Nenufares_A", 61), ("Nenufares_B", 62)):
    nenufares(name, seed)
for name, seed in (("Roca_Musgo_A", 71), ("Roca_Musgo_B", 72)):
    roca_musgo(name, seed)
for name in ("Mascara_A", "Mascara_B", "Mascara_C"):
    mascara(name)
coro_detallado(); laboratorio_detallado(); caseta_te_detallada(); taller_grua_detallado(); tocon_detallado(); portal_entrada_detallado()

if len(argv) < 2:
    raise SystemExit("Uso: ... -- <salida.blend> <salida.fbx> [vista.png [prefijos [sur|iso]]]")
export(argv[0], argv[1], argv[2] if len(argv) > 2 and argv[2] not in ("", "-") else None,
       only=[n for n in argv[3].split(",") if n] if len(argv) > 3 and argv[3] not in ("", "-") else None,
       collection_name="PantanoDetallado", view=argv[4] if len(argv) > 4 else "sur", background=(0.16, 0.27, 0.30))
