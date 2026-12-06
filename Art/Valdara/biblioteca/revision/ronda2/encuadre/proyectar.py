"""Render de visibilidad con las mallas y las poses de cámara de Valdara.

Desde la raíz: ~/blender/blender -b --factory-startup -t 2 -P Art/Valdara/biblioteca/revision/ronda2/encuadre/proyectar.py -- /tmp/camara-lira
"""
from math import cos, radians, sin, tan
from pathlib import Path
import sys

import bpy
from mathutils import Vector

here = Path(__file__).resolve().parent
library = here.parents[2]
art = library.parent
project = library.parents[2]
output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
output.mkdir(parents=True, exist_ok=True)

def unity(x, y, z):
    return Vector((-x, -z, y))

def library_coordinates(x, z):
    dx, dz = x + 38.5, z - 41.5
    return (dx - dz) / 2**.5, (dx + dz) / 2**.5

bpy.ops.wm.open_mainfile(filepath=str(library / 'exterior/acceso_biblioteca_v3.blend'))
scene = bpy.context.scene
names = ('Farol', 'Piedra_Runa', 'Banco', 'Mesa_Mapas')
with bpy.data.libraries.load(str(art / 'valdara_kit_v6.blend'), link=False) as (_, dst):
    dst.objects = list(names)
models = dict(zip(names, dst.objects))
# Los objetos de mobiliario son hermanos del árbol. Se proyectan con su posición real en Valdara.
for name, x, z, yaw in [
    ('Farol', -45.8, 35.6, -45.8 * 90), ('Farol', -40.4, 35.2, -40.4 * 90),
    ('Piedra_Runa', -47, 38.6, 60), ('Mesa_Mapas', -46.4, 34.2, 45),
    ('Banco', -45.7917, 38.5917, -45), ('Banco', -41.4083, 34.2083, -45),
]:
    obj = models[name].copy()
    scene.collection.objects.link(obj)
    u, v = library_coordinates(x, z)
    obj.location = unity(u, 0, v)
    obj.rotation_euler.z = radians(45 - yaw)
# Las teselas de Unity y la luz regional se juzgan en Play. Pigmentos mates en los objetos de contexto.
for name in names:
    for mat in models[name].data.materials:
        if not mat or not mat.node_tree:
            continue
        color = mat.diffuse_color
        base_color = tuple(max(0., (v + .055) / 1.055)**2.4 for v in color[:3])
        mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*base_color, 1)

assets = project / 'ElBosque/Assets/_Project/Art'
bpy.ops.import_scene.fbx(filepath=str(assets / 'Models/Gato.fbx'), use_anim=False)
body_parts = list(bpy.context.selected_objects)
cat = bpy.data.objects.new('Gato', None)
scene.collection.objects.link(cat)
coat = bpy.data.materials.new('Pelaje')
coat.use_nodes = True
photo = coat.node_tree.nodes.new('ShaderNodeTexImage')
photo.image = bpy.data.images.load(str(assets / 'Textures/Personajes/gato_tripo_color_neutro.png'))
bsdf = coat.node_tree.nodes['Principled BSDF']
bsdf.inputs['Roughness'].default_value = .87
coat.node_tree.links.new(photo.outputs['Color'], bsdf.inputs['Base Color'])
for obj in body_parts:
    if not obj.parent:
        obj.parent = cat
    if obj.type == 'MESH':
        obj.data.materials.clear()
        obj.data.materials.append(coat)

scene.render.engine = 'CYCLES'
scene.cycles.samples = 4
scene.cycles.use_denoising = True
scene.world = bpy.data.worlds.new('Luz de estudio')
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (.32, .35, .28, 1)
bg.inputs['Strength'].default_value = .65
sun = bpy.data.lights.new('Sol de estudio', 'SUN')
sun.energy, sun.angle, sun.color = 2.25, .2, (1, .90, .73)
obj = bpy.data.objects.new('Sol', sun)
scene.collection.objects.link(obj)
obj.rotation_euler = (-unity(-4, 9, -5)).to_track_quat('-Z', 'Y').to_euler()

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.022))
ground = bpy.data.materials.new('Firme')
ground.use_nodes = True
ground.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.15, .16, .09, 1)
bpy.context.object.data.materials.append(ground)
camera = bpy.data.cameras.new('Cámara del recorrido')
rig = bpy.data.objects.new('Cámara', camera)
scene.collection.objects.link(rig)
scene.camera = rig
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 92
scene.render.resolution_x, scene.render.resolution_y = 1120, 630
scene.render.resolution_percentage = 100
camera.sensor_fit = 'VERTICAL'
camera.sensor_height = 32
camera.lens = 32 / (2 * tan(radians(55 / 2)))

def shot(name, yaw, pitch, target, distance, orthographic=False):
    a, b = radians(yaw), radians(pitch)
    forward = unity(sin(a) * cos(b), -sin(b), cos(a) * cos(b))
    rig.location = unity(*target) - distance * forward
    rig.rotation_euler = forward.to_track_quat('-Z', 'Y').to_euler()
    camera.type = 'ORTHO' if orthographic else 'PERSP'
    camera.ortho_scale = 8.7
    bpy.context.view_layer.update()
    scene.render.filepath = str(output / (name + '.jpg'))
    bpy.ops.render.render(write_still=True)

for name, z in [('pie', -8.18), ('subida', -6.75), ('umbral', -4.02)]:
    h = max(0, min(.955, -.015 + .970 * (z + 8.18) / (8.18 - 4.85)))
    cat.location = unity(0, h, z)
    shot(name, -12, -8, (0, h + 1, z), 2)
cat.location = unity(0, 0, -8.18)
shot('iso-mundo', 0, 35, (0, 2.10, -4.60), 25, True)
shot('iso-este', -45, 35, (0, 2.10, -4.60), 25, True)
