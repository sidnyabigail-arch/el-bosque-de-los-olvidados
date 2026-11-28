"""Vista de un juego de parámetros del cabo con el módulo entero sobre el cuerpo real: recorte 2× desde la cámara de la
ilustración (ilustración | render | contorno) y, debajo, el gato en reposo de frente, de perfil por su derecha, de espaldas
y desde arriba, y posado desde la cámara de la ilustración pero 60° más a su derecha.

  blender -b --factory-startup --python ver4.py -- <params.json> <salida.jpg>
"""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import escena4 as e4  # noqa: E402
import tramos4 as t4  # noqa: E402

acc, base = e4.acc, e4.base


def main():
    args = base.argumentos()
    ruta_p, salida = args[0], args[1]
    m = acc.cargar_medidas()
    if ruta_p != "-":
        with open(ruta_p) as fh:
            p = t4.limitar(json.load(fh))
        acc.CABO_LARGO = t4.a_cabo(p)
    acc.textura_punto(ruta=os.path.join(e4.DEV, "_punto.png"))
    acc.TEXTURA_PUNTO = os.path.join(e4.DEV, "_punto.png")
    esc = e4.Escena(m, profundidad=False)
    estudio = base.Estudio(luz=acc.LUZ_COMPARAR[0])
    bpy.data.worlds["Estudio"].node_tree.nodes["Background"].inputs["Strength"].default_value = acc.LUZ_COMPARAR[1]
    ev = bpy.context.scene.eevee
    ev.use_raytracing = True
    ev.use_fast_gi = True
    ev.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
    ev.fast_gi_distance = 0.12
    esc.apoyo.hide_render = True
    cam = m["referencia"]["camara"]
    acc.colgar_campanita(esc.rig)
    fondo = (120, 112, 128)
    x, y, w, h = 80, 480, 420, 400
    r = acc._render_zona(estudio, cam, e4.DEV, x, y, w, h, 2, fondo)
    ref = base._leer(acc.REF_PNG)[:, :, :3]
    a = np.repeat(np.repeat(ref[y:y + h, x:x + w], 2, axis=0), 2, axis=1)
    for o in [esc.malla] + [o for n, o in esc.objs.items() if n not in ("Gato_Bufanda", "Gato_Bufanda_Cabo")]:
        o.is_holdout = True
    rm = acc._render_zona(estudio, cam, e4.DEV, x, y, w, h, 2, (0, 0, 0))
    for o in [esc.malla] + list(esc.objs.values()):
        o.is_holdout = False
    mk = rm.sum(-1) > 0.02
    sup = a.copy()
    sup[acc._borde(mk)] = (0, 0.95, 1.0)
    sep = np.ones((2 * h, 6, 3), dtype=np.float32) * 0.1
    fila1 = np.concatenate([a, sep, r, sep, sup], axis=1)
    # vistas en reposo
    vistas = []
    bpy.context.scene.camera = estudio.cam
    base.reposo_rig(esc.rig)
    for i, (giro, elev) in enumerate(((0.0, 4.0), (-90.0, 4.0), (180.0, 4.0), (-30.0, 60.0))):
        ruta = os.path.join(e4.DEV, f"_v{i}.png")
        estudio.vista(ruta, 520, 560, 820, centro=(-0.10, 0.0), suelo_px=560 + int(0.05 * 820), giro=giro, elevacion=elev)
        vistas.append(base._sobre_fondo(base._leer(ruta), fondo))
        os.remove(ruta)
    fila2 = np.concatenate(vistas, axis=1)
    W2 = fila1.shape[1]
    if fila2.shape[1] < W2:
        fila2 = np.concatenate([fila2, np.ones((fila2.shape[0], W2 - fila2.shape[1], 3), dtype=np.float32) * 0.2], axis=1)
    else:
        fila2 = fila2[:, :W2]
    base._guardar(np.concatenate([fila1, fila2], axis=0), salida)


main()
