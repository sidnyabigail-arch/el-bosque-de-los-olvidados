"""Deriva la malla jugable de Lira del original, conserva el esqueleto y las cuatro acciones."""
from pathlib import Path
import sys
import bpy

raiz = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(raiz / "Art/scripts"))
from personaje_base import exportar_fbx, reposo_rig

origen = raiz / "Art/Personajes/lira/lira_v1.blend"
destino = origen.with_name("lira_v2.blend")
fbx = raiz / "Art/Personajes/fbx/Lira.fbx"
bpy.ops.wm.open_mainfile(filepath=str(origen))
rig = bpy.data.objects["Lira"]
malla = bpy.data.objects["Lira_Malla"]
reposo_rig(rig)
bpy.context.view_layer.objects.active = malla
malla.select_set(True)
antes = len(malla.data.loop_triangles)
if not antes:
    malla.data.calc_loop_triangles()
    antes = len(malla.data.loop_triangles)

# Las piezas faciales, ojos y antenas siguen usando el material original y sus límites.
# El reductor concentra los colapsos en paños grandes y casi planos de la túnica y las alas.
proteccion = malla.vertex_groups.new(name="Densidad de la cara")
for vert in malla.data.vertices:
    x, y, z = vert.co
    if y < -.07 and .40 < z < .91:
        proteccion.add([vert.index], 1, 'REPLACE')
mod = malla.modifiers.new("Reducción de la malla de juego", "DECIMATE")
mod.ratio = .749
mod.vertex_group = proteccion.name
mod.invert_vertex_group = True
mod.vertex_group_factor = 2.5
bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
bpy.ops.object.modifier_apply(modifier=mod.name)
grupo = malla.vertex_groups.get("Densidad de la cara")
if grupo:
    malla.vertex_groups.remove(grupo)
malla.data.calc_loop_triangles()
despues = len(malla.data.loop_triangles)
assert 0 < despues < 30000, despues
assert all(malla.vertex_groups.get(n) for n in ("Head","LeftHand","Ala.L","Ala.R"))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(destino), compress=True)
exportar_fbx(rig, malla, str(fbx))
print("LIRA", antes, despues, len(rig.data.bones), sorted(a.name for a in bpy.data.actions))
