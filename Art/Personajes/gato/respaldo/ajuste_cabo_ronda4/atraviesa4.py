"""Cuántos vértices de la bufanda y del cabo quedan dentro del cuerpo real (más de 1 mm), en reposo y con la pose de
la ilustración (acción PoseReferencia). Dos cuerpos: el de apoyo (sin mechones ni manos, el que usa el módulo) y el
entero sin los accesorios (con manos y mechones; los mechones son conos abiertos y dan falsos «dentro», se cuentan
aparte solo como referencia).
  blender -b --factory-startup --python atraviesa4.py -- [params_cabo.json]
"""
import json
import os
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, "/home/usuario/Projects/Game/Art/scripts")
import gato_accesorios as acc  # noqa: E402
import personaje_base as base  # noqa: E402

args = base.argumentos()
if args and args[0].endswith(".json"):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tramos4 as t4
    with open(args[0]) as fh:
        acc.CABO_LARGO = t4.a_cabo(t4.limitar(json.load(fh)))


def arbol(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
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
        n, hondo, peor = 0, 0.0, None
        for v in me.vertices:
            p = o.matrix_world @ v.co
            loc, nrm, _i, _d = t.find_nearest(p)
            if loc is None:
                continue
            d = -(p - loc).dot(nrm)
            if d > tol:
                n += 1
                if d > hondo:
                    hondo, peor = d, p.copy()
        out[o.name] = (n, len(me.vertices), round(hondo * 1000, 1), tuple(round(x, 3) for x in peor) if peor else None)
        ev.to_mesh_clear()
    return out


def islas_manos(malla):
    """Islas de la malla posada cuyo hueso dominante es de la mano (palma, dedos, pulgar): cada una cerrada, con su BVH."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = malla.evaluated_get(dg)
    me = ev.to_mesh()
    grupos = {g.index: g.name for g in malla.vertex_groups}
    orig = malla.data
    dom = [grupos[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else "" for v in orig.vertices]
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(malla.matrix_world)
    bm.verts.ensure_lookup_table()
    visto, out = set(), []
    for v in bm.verts:
        if v.index in visto:
            continue
        pila, isla = [v], []
        visto.add(v.index)
        while pila:
            x = pila.pop()
            isla.append(x)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o.index not in visto:
                    visto.add(o.index)
                    pila.append(o)
        cuenta = {}
        for x in isla:
            cuenta[dom[x.index]] = cuenta.get(dom[x.index], 0) + 1
        d = max(cuenta, key=cuenta.get)
        if len(isla) >= 60 and d.startswith(("LeftHand", "RightHand", "Dedos", "Pulgar")):
            ids = {x.index for x in isla}
            caras = [[l.vert.index for l in f.loops] for f in bm.faces if f.verts[0].index in ids]
            out.append(BVHTree.FromPolygons([x.co.copy() for x in bm.verts], caras))
    bm.free()
    ev.to_mesh_clear()
    return out


def dentro_paridad(arboles, p):
    from mathutils import Vector
    for t in arboles:
        votos = 0
        for d in (Vector((1, 0.13, 0.07)), Vector((-0.1, 1, 0.21)), Vector((0.17, -0.05, 1))):
            d.normalize()
            o, n = p.copy(), 0
            for _k in range(40):
                hit = t.ray_cast(o, d, 2.0)
                if hit[0] is None:
                    break
                n += 1
                o = hit[0] + d * 1e-5
            votos += n % 2
        if votos >= 2:
            return True
    return False


def contar_manos(objs, arboles):
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        n = sum(1 for v in me.vertices if dentro_paridad(arboles, o.matrix_world @ v.co))
        out[o.name] = (n, len(me.vertices))
        ev.to_mesh_clear()
    return out


base.escena_vacia()
m = acc.cargar_medidas()
blend = acc.blend_gato_mas_nuevo()
rig, malla = acc.cargar_gato_blend(blend)
base.reposo_rig(rig)
acc.quitar_accesorios(malla)
apoyo = acc.cuerpo_apoyo(malla)
manos = acc.cuerpo_apoyo(malla, sin=())          # sin mechones pero con manos
manos.name = "_cuerpo_con_manos"
objs = acc.accesorios(m, acc.Cuerpo([apoyo]))
sel = [objs["Gato_Bufanda"], objs["Gato_Bufanda_Cabo"]]
acc.montar(rig, list(objs.values()), acc.huesos_accesorios(m))
print(f"[atraviesa] cuerpo {os.path.basename(blend)}")
print("[atraviesa] reposo, apoyo:", contar(sel, arbol(apoyo)))
print("[atraviesa] reposo, dentro de las manos:", contar_manos(sel, islas_manos(malla)))
acc.poner_pose_ref(rig, m, m["referencia"]["camara"])
print("[atraviesa] pose, apoyo:", contar(sel, arbol(apoyo)))
print("[atraviesa] pose, dentro de las manos:", contar_manos(sel, islas_manos(malla)))
