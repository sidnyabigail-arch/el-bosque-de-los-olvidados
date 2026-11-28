"""Escena de ajuste del cabo largo contra el cuerpo real (ronda 4).

Carga el modelo fino más nuevo (gato_v<N>.blend), le quita los accesorios unidos, monta los del módulo, pone la pose de
la ilustración (acción PoseReferencia) y precalcula, desde la cámara de la ilustración, el mapa de profundidad de lo
que tapa al cabo (cuerpo con manos y vueltas de la bufanda) y qué píxeles son vueltas (rojo). Guarda todo en un .npz
para que el ajuste no tenga que volver a cargarlo."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, "/home/usuario/Projects/Game/Art/scripts")
import gato_accesorios as acc  # noqa: E402
import personaje_base as base  # noqa: E402

DEV = os.path.dirname(os.path.abspath(__file__))
VENT = (80, 490, 480, 870)   # x0, y0, x1, y1


def malla_mundo(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    vs = [ob.matrix_world @ v.co for v in me.vertices]
    cs = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return vs, cs


class Escena:
    def __init__(self, m, blend=None, profundidad=True):
        base.escena_vacia()
        self.m = m
        blend = blend or acc.blend_gato_mas_nuevo()
        self.blend = blend
        self.rig, self.malla = acc.cargar_gato_blend(blend)
        base.reposo_rig(self.rig)
        acc.quitar_accesorios(self.malla)
        self.apoyo = acc.cuerpo_apoyo(self.malla)
        self.reposo = acc.Cuerpo([self.apoyo])
        cam = m["referencia"]["camara"]
        self.cam = cam
        objs = acc.accesorios(m, self.reposo)
        self.objs = objs
        acc.montar(self.rig, list(objs.values()), acc.huesos_accesorios(m))
        acc.poner_pose_ref(self.rig, m, cam)
        self.d = acc.CAM_DESPLAZAMIENTO.copy()      # la cadera baja en la pose: la cámara (y el cabo) bajan con ella
        self.posado = acc.Cuerpo([self.apoyo])
        self.Mi = acc.deformacion_pose(m, acc._hueso(m, "pecho")).inverted()
        if profundidad:
            self.mapa()

    def mapa(self):
        cam = self.cam
        der, arr, hacia = acc.ejes_camara(cam)
        C = Vector(cam["objetivo"]) + hacia * cam["distancia"] + self.d
        v1, c1 = malla_mundo(self.malla)
        v2, c2 = malla_mundo(self.objs["Gato_Bufanda"])
        n1 = len(c1)
        vs, cs = v1 + v2, c1 + [[i + len(v1) for i in c] for c in c2]
        n2 = len(cs)
        for nombre in ("Gato_Bolso", "Gato_Correa", "Gato_Campanita"):     # tapan, pero no son rojo
            v3, c3 = malla_mundo(self.objs[nombre])
            cs += [[i + len(vs) for i in c] for c in c3]
            vs += v3
        arbol = BVHTree.FromPolygons(vs, cs)
        x0, y0, x1, y1 = VENT
        H, W = y1 - y0, x1 - x0
        prof = np.full((H, W), np.inf)
        vuelta = np.zeros((H, W), dtype=bool)
        f = cam["focal_px"]
        for j in range(H):
            for i in range(W):
                px, py = x0 + i + 0.5, y0 + j + 0.5
                d = (der * (px - acc.REF_W / 2) + arr * (acc.REF_H / 2 - py)) / f - hacia
                loc, _n, idx, _dd = arbol.ray_cast(C, d.normalized(), 10.0)
                if loc is not None:
                    prof[j, i] = (loc - C).dot(-hacia)
                    vuelta[j, i] = n1 <= idx < n2
        self.prof, self.vuelta = prof, vuelta


if __name__ == "__main__":
    args = base.argumentos()
    m = acc.cargar_medidas()
    esc = Escena(m)
    np.savez(os.path.join(DEV, "escena4.npz"), prof=esc.prof, vuelta=esc.vuelta)
    import json
    print("guardado", esc.blend, json.dumps(m["referencia"]["camara"]), "cadera", tuple(round(x, 4) for x in esc.d))
    img = np.zeros(esc.prof.shape + (3,), dtype=np.float32)
    fin = np.isfinite(esc.prof)
    img[fin] = 0.5
    img[esc.vuelta] = (0.8, 0.2, 0.2)
    base._guardar(img, os.path.join(DEV, "escena4.jpg"))
