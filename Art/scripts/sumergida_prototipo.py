"""Prototipo de estilo de la Aldea Sumergida: dos casas hechas con sumergida_base.py para fijar cómo son los
tejados de tejas sueltas, el entramado y la piedra antes de repartir los kits. No es un kit del juego.

    ~/blender/blender --background --factory-startup --python Art/scripts/sumergida_prototipo.py -- \
        <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sumergida_base import *  # noqa: E402,F401,F403


def casa_sur():
    """Casa baja de piedra del sur del lago: casi toda bajo el agua, con arcos a ras de agua y chimenea."""
    p = piece("Proto_Casa_Sur")
    m = casa(p, 5.2, 3.2, 1.0, 0.0, 2.05, 11, arcos=(2, 1), hastial_entramado=False,
             derecha={"ventana_alta": (0.42, 0.5, True)}, frente={"ventanas": [(4.4, 0.55, 0.4, 0.45, True)]})
    chimenea(p, 0.7, 0.25, 1.5, 2.75, 3)
    return p


def casa_central():
    """Casa grande de entramado: zócalo de piedra, planta de yeso y vigas, ventanas encendidas y chimenea."""
    p = piece("Proto_Casa_Central")
    m = casa(p, 5.4, 3.8, 0.55, 1.35, 3.35, 21, arcos=(1, 0),
             frente={"ventanas": [(1.3, 1.3, 0.5, 0.6, True), (4.2, 1.3, 0.5, 0.6, False)]},
             derecha={"ventanas": [(1.0, 1.3, 0.5, 0.6, True)], "puertas": [(2.7, 0.7, 1.1)], "ventana_alta": (0.4, 0.45, True)},
             izquierda={"ventana_alta": (0.4, 0.45, False)})
    chimenea(p, -1.7, 0.6, 2.3, 4.0, 8, lado=0.6)
    buhardilla(p, 1.2, m["z0"], 0.0, m["alero"], m["cumbre"], 31)
    return p


casa_sur()
casa_central()
termina_aldea(collection_name="SumergidaPrototipo")
