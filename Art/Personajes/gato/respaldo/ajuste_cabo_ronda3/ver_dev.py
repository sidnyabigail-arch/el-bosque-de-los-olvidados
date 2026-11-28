"""Vista del prototipo: la cinta posada desde la cámara de la ilustración (recorte 2× con contorno) y desde tres
lados, con el maniquí posado."""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cabo_dev as cd  # noqa: E402

acc, base = cd.acc, cd.base


def malla_cinta(fr, nombre="CintaDev", lados=12):
    import bmesh
    bm = bmesh.new()
    filas = []
    for (P, T, W, N, w, g, s) in fr:
        fila = []
        for k in range(lados):
            a = 2 * math.pi * k / lados
            c, s_ = math.cos(a), math.sin(a)
            su = math.copysign(abs(c) ** 0.45, c) * w / 2
            sn = math.copysign(abs(s_) ** 0.45, s_) * g / 2
            fila.append(bm.verts.new(P + W * su + N * sn))
        filas.append(fila)
    for f0, f1 in zip(filas, filas[1:]):
        for k in range(lados):
            k2 = (k + 1) % lados
            bm.faces.new((f0[k], f0[k2], f1[k2], f1[k]))
    bm.faces.new(list(reversed(filas[0])))
    bm.faces.new(filas[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("Rojo")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*base.color("#8a2f33"), 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    me.materials.append(mat)
    # cara del bordado (final): marca amarilla en la última fila, del lado que mira a la cámara
    return ob


def main():
    args = base.argumentos()
    salida = args[0] if args else os.path.join(cd.DEV, "ver.jpg")
    ruta_p = args[1] if len(args) > 1 else cd.PARAMS
    m = acc.cargar_medidas()
    esc = cd.Escena(m)
    with open(ruta_p) as fh:
        p = json.load(fh)
    if "l_raiz" in p:
        import tramos
        p = tramos.limitar(p)
        print(tramos.coste(p, esc, True))
        fr, _l = tramos.marcos(p, m, ds=0.004)
    else:
        print(cd.coste(p, esc, True))
        fr = cd.marcos(p, m, ds=0.006)
    ob = malla_cinta(fr)
    estudio = base.Estudio(luz=acc.LUZ_COMPARAR[0])
    bpy.data.worlds["Estudio"].node_tree.nodes["Background"].inputs["Strength"].default_value = acc.LUZ_COMPARAR[1]
    ev = bpy.context.scene.eevee
    ev.use_raytracing = True
    ev.use_fast_gi = True
    ev.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
    ev.fast_gi_distance = 0.12
    cam = m["referencia"]["camara"]
    fondo = (120, 112, 128)
    x, y, w, h = 60, 470, 460, 420
    r = acc._render_zona(estudio, cam, cd.DEV, x, y, w, h, 2, fondo)
    ref = base._leer(acc.REF_PNG)[:, :, :3]
    a = np.repeat(np.repeat(ref[y:y + h, x:x + w], 2, axis=0), 2, axis=1)
    # contorno del modelo sobre la ilustración
    ob.is_holdout = False
    esc.malla.is_holdout = True
    rm = acc._render_zona(estudio, cam, cd.DEV, x, y, w, h, 2, (0, 0, 0))
    esc.malla.is_holdout = False
    mk = rm.sum(-1) > 0.02
    sup = a.copy()
    sup[acc._borde(mk)] = (0, 0.95, 1.0)
    # líneas objetivo
    for (pa, pb), col in ((cd.PLIEGUE, (1, 1, 0)), (cd.FLECOS, (1, 0.3, 1))):
        for t in np.linspace(0, 1, 200):
            px = (pa[0] + (pb[0] - pa[0]) * t - x) * 2
            py = (pa[1] + (pb[1] - pa[1]) * t - y) * 2
            sup[int(py):int(py) + 2, int(px):int(px) + 2] = col
    sep = np.ones((2 * h, 6, 3), dtype=np.float32) * 0.1
    fila1 = np.concatenate([a, sep, r, sep, sup], axis=1)
    # otras vistas (posado): de frente, de espaldas, desde arriba-derecha y de lado
    bpy.context.scene.camera = estudio.cam
    vistas = []
    for i, (giro, elev) in enumerate(((0.0, 4.0), (180.0, 4.0), (-90.0, 4.0), (-40.0, 40.0))):
        ruta = os.path.join(cd.DEV, f"_v{i}.png")
        estudio.vista(ruta, 460, 420, 640, suelo_px=420 + int(0.06 * 640), giro=giro, elevacion=elev)
        vistas.append(base._sobre_fondo(base._leer(ruta), fondo))
        os.remove(ruta)
    fila2 = np.concatenate(vistas, axis=1)
    W2 = fila1.shape[1]
    if fila2.shape[1] < W2:
        pad = np.ones((fila2.shape[0], W2 - fila2.shape[1], 3), dtype=np.float32) * 0.2
        fila2 = np.concatenate([fila2, pad], axis=1)
    else:
        fila2 = fila2[:, :W2]
    base._guardar(np.concatenate([fila1, fila2], axis=0), salida)


main()
