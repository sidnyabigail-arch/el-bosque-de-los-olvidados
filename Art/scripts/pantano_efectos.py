"""Kit separado para faroles, marcadores de conexión y piezas de agua del Pantano."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pantano_base import *  # noqa: F401,F403,E402


def farol_pasarela():
    p = piece("Farol_Pasarela")
    lantern(p, 0, 0, 0, 1.0)
    return p


def marcador_conexion():
    p = piece("Marcador_Conexion")
    p.frustum((0, 0, 0), (0, 1, 0), 0.18, 0.12, 0.85, 10, "MetalPantano")
    p.lathe([(0.0, 0.85), (0.26, 0.98), (0.0, 1.25)], "LuzFriaPantano", center=(0, 0, 0), segments=10, smooth=True)
    return p


def agua_onda():
    p = piece("Agua_Onda")
    for i in range(3):
        p.lathe([(0.0, 0.0), (0.35 + i * 0.18, 0.01), (0.42 + i * 0.18, 0.015)], "AguaPantano", center=(0, 0, 0), segments=24, smooth=True)
    return p


farol_pasarela(); marcador_conexion(); agua_onda()
finish(collection_name="PantanoEfectos", view="iso")
