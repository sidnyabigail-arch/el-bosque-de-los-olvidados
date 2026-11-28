"""Inventario de solo lectura del árbol del usuario (Art/CorazonBlanco/arbol-frondoso-v3/arbol-central-asset-v3.blend).

    ~/blender/blender --background --factory-startup <archivo.blend> --python Art/CorazonBlanco/region/arbol/inspecciona_arbol_usuario.py

No guarda nada: imprime por objeto la caja (ejes de Blender, Z arriba), las caras, los vértices y los materiales, y
la posición y la dirección de las cámaras de presentación. Lo usa el plano de la región (§ árbol).
"""
import bpy
from mathutils import Vector

dg = bpy.context.evaluated_depsgraph_get()
print("[arbol] archivo", bpy.data.filepath)
total = 0
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    if o.type == "MESH":
        me = o.data
        caras = len(me.polygons)
        total += caras
        mods = [m.type for m in o.modifiers]
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]
        hi = [max(v[i] for v in bb) for i in range(3)]
        mats = sorted({m.name for m in me.materials if m})
        print(f"[arbol] MALLA {o.name:<34} caras {caras:>8} verts {len(me.vertices):>8} "
              f"x {lo[0]:+6.2f}..{hi[0]:+6.2f} y {lo[1]:+6.2f}..{hi[1]:+6.2f} z {lo[2]:+6.2f}..{hi[2]:+6.2f} "
              f"mods {mods} render {not o.hide_render} mats {mats}")
    elif o.type in ("CAMERA", "LIGHT", "EMPTY"):
        d = o.matrix_world.to_3x3() @ Vector((0, 0, -1))
        print(f"[arbol] {o.type:<6} {o.name:<34} en {tuple(round(v, 2) for v in o.location)} mira {tuple(round(v, 2) for v in d)}")
print("[arbol] caras de malla (sin modificadores):", total)
for m in sorted(bpy.data.materials, key=lambda m: m.name):
    col = None
    if m.use_nodes:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b:
            col = tuple(round(v, 3) for v in b.inputs["Base Color"].default_value[:3])
            em = b.inputs.get("Emission Strength")
            col = (col, "emision", round(em.default_value, 2) if em else None)
    print("[arbol] MATERIAL", m.name, col)
