"""Prepara el GLB del Conservador para las pruebas de combate. Blender en segundo plano.

Argumentos tras --: modelo.glb, copia.blend, salida.fbx y albedo.jpg.
La madera del faldón permanece plantada durante los tres gestos.
"""
from pathlib import Path
import json
import math
import struct
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector


origen, copia, destino, textura = map(lambda ruta: Path(ruta).resolve(), sys.argv[sys.argv.index("--") + 1:])
for ruta in (copia, destino, textura):
    ruta.parent.mkdir(parents=True, exist_ok=True)

# Extraer el JPEG original sin recomprimir ni cambiar el espacio de color.
with origen.open("rb") as archivo:
    archivo.seek(12)
    longitud, _ = struct.unpack("<II", archivo.read(8))
    gltf = json.loads(archivo.read(longitud))
    archivo.read(8)
    inicio = archivo.tell()
    vista = gltf["bufferViews"][gltf["images"][gltf["textures"][0]["source"]]["bufferView"]]
    archivo.seek(inicio + vista["byteOffset"])
    textura.write_bytes(archivo.read(vista["byteLength"]))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(origen))
malla = next(o for o in bpy.context.scene.objects if o.type == "MESH")
malla.name = "Madera_del_Conservador"
malla.data.transform(malla.matrix_world)
malla.matrix_world = Matrix.Identity(4)
escala = 3.4 / max(v.co.z for v in malla.data.vertices)
malla.data.transform(Matrix.Scale(escala, 4))

material = bpy.data.materials.new("Conservador_Color")
material.use_nodes = True
nodos = material.node_tree.nodes
imagen = nodos.new("ShaderNodeTexImage")
imagen.image = bpy.data.images.load(str(textura))
nodos.active = imagen
bsdf = nodos.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value = 0.83
material.node_tree.links.new(imagen.outputs["Color"], bsdf.inputs["Base Color"])
malla.data.materials.clear()
malla.data.materials.append(material)

esqueleto = bpy.data.armatures.new("Esqueleto_del_Conservador")
rig = bpy.data.objects.new("Conservador", esqueleto)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")


def hueso(nombre, base, punta, padre=None):
    h = esqueleto.edit_bones.new(nombre)
    h.head, h.tail = Vector(base) * escala, Vector(punta) * escala
    if padre:
        h.parent = esqueleto.edit_bones[padre]


hueso("Base", (0, 0, 0), (0, 0, .4))
hueso("Torso", (0, 0, .4), (0, 0, .71), "Base")
hueso("Cabeza", (0, 0, .765), (0, 0, .92), "Torso")
for sufijo, lado, longitud in (("D", -1, 1.04), ("I", 1, .96)):
    def punto(x, z):
        return (lado * x * longitud, 0, z)
    hueso("Brazo_" + sufijo, punto(.096, .704), punto(.208, .68), "Torso")
    hueso("Antebrazo_" + sufijo, punto(.208, .68), punto(.28, .673), "Brazo_" + sufijo)
    hueso("Mano_" + sufijo, punto(.28, .673), punto(.364, .668), "Antebrazo_" + sufijo)
bpy.ops.object.mode_set(mode="OBJECT")

grupos = {h.name: malla.vertex_groups.new(name=h.name) for h in esqueleto.bones}


def mezcla(x, a, b):
    t = max(0., min(1., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


for vertice in malla.data.vertices:
    x, y, z = vertice.co / escala
    lado = "I" if x >= 0 else "D"
    ancho = abs(x) / (.96 if x >= 0 else 1.04)
    hombro = mezcla(ancho, .084, .146) * mezcla(z, .56, .65) * (1 - mezcla(z, .74, .80))
    cabeza = mezcla(z, .765, .816)
    columna = mezcla(z, .34, .59)
    codo = mezcla(ancho, .177, .234)
    mano = mezcla(ancho, .263, .299)
    pesos = {
        "Base": (1-hombro)*(1-cabeza)*(1-columna),
        "Torso": (1-hombro)*(1-cabeza)*columna,
        "Cabeza": (1-hombro)*cabeza,
        "Brazo_" + lado: hombro*(1-codo),
        "Antebrazo_" + lado: hombro*codo*(1-mano),
        "Mano_" + lado: hombro*codo*mano,
    }
    for nombre, peso in pesos.items():
        if peso > 0:
            grupos[nombre].add([vertice.index], peso, "REPLACE")
malla.parent = rig
mod = malla.modifiers.new("Gestos", "ARMATURE")
mod.object = rig
escena = bpy.context.scene
escena.render.fps = 24
rig.animation_data_create()


def rotar(h, angulos, fotograma):
    """Describe los gestos en los ejes de la figura en reposo; conviértelos al eje del hueso."""
    basis = h.bone.matrix_local.to_quaternion()
    rot = Quaternion()
    for eje, angulo in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), angulos):
        rot = Quaternion(eje, math.radians(angulo)) @ rot
    h.rotation_quaternion = basis.inverted() @ rot @ basis
    h.keyframe_insert(data_path="rotation_quaternion", frame=fotograma, group=h.name)


# Los dos brazos tienen caída y flexión diferentes. La máscara dirige la mirada antes que la mano.
def pose(frame, giro=0, mirada=0, inclina=0, hombro_d=55, codo_d=26, avance_d=20,
         hombro_i=51, codo_i=32, avance_i=24, pulso=0, respira=0):
    rotar(rig.pose.bones["Torso"], (inclina + respira, 0, giro), frame)
    rotar(rig.pose.bones["Cabeza"], (mirada, 0, giro / 2), frame)
    for suf, signo, descenso, codo, avance in (
        ("D", -1, hombro_d, codo_d, avance_d), ("I", 1, hombro_i, codo_i, avance_i)
    ):
        rotar(rig.pose.bones["Brazo_" + suf], (0, signo*descenso, -signo*avance), frame)
        rotar(rig.pose.bones["Antebrazo_" + suf], (0, 0, -signo*codo), frame)
        rotar(rig.pose.bones["Mano_" + suf], (pulso if suf == "D" else 0, signo*6, 0), frame)


def accion(nombre):
    act = bpy.data.actions.new(nombre)
    act.use_fake_user = True
    rig.animation_data.action = act
    return act


reposo = accion("Reposo")
pose(1)
pose(36, respira=1.6, mirada=-1.8, hombro_d=54, avance_i=25)
pose(73)
accion("Orden")
pose(1)
pose(6, giro=4, mirada=12)
pose(15, giro=8, mirada=9, hombro_d=22, codo_d=48, avance_d=27, pulso=-14)
pose(22, giro=10, mirada=11, inclina=3, hombro_d=12, codo_d=9, avance_d=47, pulso=9)
pose(27, giro=10, mirada=11, inclina=3, hombro_d=12, codo_d=9, avance_d=47, pulso=9)
pose(37)
accion("Cesion")
pose(1)
pose(14, mirada=11, hombro_d=46, codo_d=50, avance_d=32)
pose(30, mirada=18, inclina=5, hombro_d=47, codo_d=38)
pose(49, mirada=13, inclina=4, hombro_d=65, codo_d=7, avance_d=10, hombro_i=63, codo_i=9, avance_i=13)
rig.animation_data.action = reposo
escena.frame_set(1)
escena.frame_end = 73
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
malla.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.outliner.orphans_purge(do_recursive=True)
imagen.image.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(copia), compress=True)
bpy.ops.export_scene.fbx(filepath=str(destino), use_selection=True, add_leaf_bones=False,
                         axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL",
                         bake_anim_use_nla_strips=False, bake_anim_use_all_actions=True,
                         bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                         path_mode="STRIP")
