"""Cuántos vértices de la bufanda y del cabo quedan dentro del cuerpo, en reposo y con la pose de la ilustración.
Cuerpos: el maniquí (el de las vistas del módulo) y el modelo fino de gato_v1.blend sin las caras de sus accesorios."""
import os
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, "/home/usuario/Projects/Game/Art/scripts")
import gato_accesorios as acc  # noqa: E402
import personaje_base as base  # noqa: E402

MATS_ACC = set(acc.MATERIALES)


def arbol(ob, quitar_acc=False):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    if quitar_acc:
        nombres = [m.name.split(".")[0] if m else "" for m in ob.data.materials]
        malas = [f for f in bm.faces if nombres[f.material_index] in MATS_ACC]
        bmesh.ops.delete(bm, geom=malas, context="FACES")
    bm.transform(ob.matrix_world)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    ev.to_mesh_clear()
    return t


def contar(objs, t, tol=0.001):
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        n, hondo = 0, 0.0
        for v in me.vertices:
            p = o.matrix_world @ v.co
            loc, nrm, _i, _d = t.find_nearest(p)
            if loc is None:
                continue
            d = -(p - loc).dot(nrm)
            if d > tol:
                n += 1
                hondo = max(hondo, d)
                if d > 0.004:
                    co = v.co
                    print(f"   dentro {o.name} reposo=({co.x:+.3f},{co.y:+.3f},{co.z:+.3f}) {d*1000:.1f} mm")
        out[o.name] = (n, len(me.vertices), round(hondo * 1000, 1))
        ev.to_mesh_clear()
    return out


for nombre_blend, quitar in (("gato_maniqui.blend", False), ("gato_v1.blend", True)):
    base.escena_vacia()
    m = acc.cargar_medidas()
    rig, malla = acc.cargar_gato_blend(os.path.join(acc.RAIZ, "Art/Personajes/gato", nombre_blend))
    base.reposo_rig(rig)
    t_reposo = arbol(malla, quitar)
    apoyo = malla
    if quitar:
        dg = bpy.context.evaluated_depsgraph_get()
        me = malla.evaluated_get(dg).to_mesh().copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        nombres = [mt.name.split(".")[0] if mt else "" for mt in malla.data.materials]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if nombres[f.material_index] in MATS_ACC], context="FACES")
        bm.to_mesh(me)
        bm.free()
        apoyo = bpy.data.objects.new("CuerpoSolo", me)
        apoyo.matrix_world = malla.matrix_world
        bpy.context.scene.collection.objects.link(apoyo)
    objs = acc.accesorios(m, acc.Cuerpo([apoyo]))
    sel = [objs["Gato_Bufanda"], objs["Gato_Bufanda_Cabo"]]
    acc.montar(rig, list(objs.values()), acc.huesos_accesorios(m))
    print(f"[atraviesa] {nombre_blend} reposo:", contar(sel, t_reposo))
    acc.poner_pose(rig, m["referencia"].get("pose", []), m["referencia"]["camara"])
    t_pose = arbol(malla, quitar)
    print(f"[atraviesa] {nombre_blend} pose:", contar(sel, t_pose))
