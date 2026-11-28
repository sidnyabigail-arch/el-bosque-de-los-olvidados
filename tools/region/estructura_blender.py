# Uso: blender --background --factory-startup --python estructura_blender.py -- <archivo.fbx> ...
#
# Datos crudos de la estructura de cada pieza de los FBX. Lo llama estructura.py (bloque «estructura» de
# auditoria.sh), que guarda el resultado en caché y calcula con él las cifras (eje, orto, forma de edificio,
# fondo...). Aquí solo se mide; los criterios están en estructura.py, para poder cambiarlos sin volver a Blender.
#
# Imprime una línea por pieza: «PIEZA\t<json>», con la pieza en coordenadas del mundo de Blender (z arriba, en
# metros) tal como la deja el importador de FBX:
#   dx dy dz       caja de la pieza (x, y en planta; z altura).
#   tris verts     triángulos y vértices.
#   islas          trozos de malla sin aristas en común.
#   area techo suelo muro   área total, y la que mira arriba, abajo o de lado (pared: normal a menos de 20° de la
#                  horizontal).
#   muro_area[360] área de pared por acimut de su normal, en grados enteros (0 = +x, 90 = +y).
#   muro_tris[360] triángulos de pared por acimut.
#   vert_area[360] área de pared a plomo (normal a menos de 5° de la horizontal) por acimut: los muros de lo
#                  construido están a plomo; una lona, un casco de barca o una roca, no.
#   envolvente     envolvente convexa de la planta (x, y), para medir ancho y fondo en cualquier dirección.
#   ejex           acimut del eje x propio de la pieza: con él se ve si el giro está metido en la malla.
#   pivote         distancia en planta del origen de la pieza al centro de su caja.
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector, geometry


def mide(o, fbx):
    me = o.data.copy()
    me.transform(o.matrix_world)  # todo en el mundo: normales y áreas ya con la escala y el giro del objeto
    if not me.vertices:
        bpy.data.meshes.remove(me)
        return None
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    h_area = [0.0] * 360
    h_tris = [0] * 360
    h_vert = [0.0] * 360
    total = techo = suelo = muro = 0.0
    tris = 0
    for p in me.polygons:
        t = len(p.vertices) - 2
        tris += t
        a = p.area
        total += a
        n = p.normal
        if n.z >= 0.342:
            techo += a
        elif n.z <= -0.342:
            suelo += a
        elif a > 0:
            az = int(math.degrees(math.atan2(n.y, n.x)) % 360.0) % 360
            h_area[az] += a
            h_tris[az] += t
            muro += a
            if abs(n.z) < 0.087:
                h_vert[az] += a
    planta = [Vector((v.co.x, v.co.y)) for v in me.vertices]
    env = [(round(planta[i].x, 3), round(planta[i].y, 3)) for i in geometry.convex_hull_2d(planta)]
    lx = o.matrix_world.to_3x3() @ Vector((1, 0, 0))
    bm = bmesh.new()
    bm.from_mesh(me)
    visto = set()
    islas = 0
    for v in bm.verts:
        if v.index in visto:
            continue
        islas += 1
        pila = [v]
        visto.add(v.index)
        while pila:
            x = pila.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in visto:
                    visto.add(y.index)
                    pila.append(y)
    bm.free()
    org = o.matrix_world.translation
    r = dict(fbx=os.path.basename(fbx), pieza=o.name, tris=tris, verts=len(me.vertices), islas=islas,
             dx=max(xs) - min(xs), dy=max(ys) - min(ys), dz=max(zs) - min(zs),
             area=total, techo=techo, suelo=suelo, muro=muro,
             muro_area=[round(a, 4) for a in h_area], muro_tris=h_tris, vert_area=[round(a, 4) for a in h_vert],
             envolvente=env,
             ejex=math.degrees(math.atan2(lx.y, lx.x)) % 360.0,
             pivote=math.hypot(org.x - (max(xs) + min(xs)) / 2, org.y - (max(ys) + min(ys)) / 2))
    bpy.data.meshes.remove(me)
    return r


for ruta in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=ruta)
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type == "MESH":
            r = mide(o, ruta)
            if r:
                print("PIEZA\t" + json.dumps(r, ensure_ascii=False))
