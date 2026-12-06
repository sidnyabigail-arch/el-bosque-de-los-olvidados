"""Escabel de biblioteca para leer de pie. Blender --background --factory-startup --python escabel.py."""
import math
from pathlib import Path
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
textures = {}
for slot in ('VetaMiel', 'VetaNogal', 'Laton'):
    mat = bpy.data.materials.new(slot)
    mat.use_nodes = True
    paint = mat.node_tree.nodes.new('ShaderNodeTexImage')
    paint.image = bpy.data.images.load(str(root / 'texturas' / (slot + '.png')))
    paint.image.filepath = '//texturas/' + slot + '.png'
    mat.node_tree.links.new(paint.outputs['Color'], mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    textures[slot] = mat

def tabla(name, center, dims, slot):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(center[0], -center[1], center[2]))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new('Cantos cepillados', 'BEVEL')
    bevel.width, bevel.segments = .012, 2
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    obj.data.materials.append(textures[slot])
    uv = obj.data.uv_layers.active
    for face in obj.data.polygons:
        axial = max(range(3), key=lambda i: abs(face.normal[i]))
        for loop in face.loop_indices:
            v = obj.data.vertices[obj.data.loops[loop].vertex_index].co
            uv.data[loop].uv = (v.x if axial != 0 else v.y, v.y if axial == 2 else v.z)

def oval(name, x, y, z, rx, ry, depth, slot, nail=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12 if nail else 40,radius=1,depth=1,location=(x,-y,z))
    obj=bpy.context.object
    obj.name=name
    obj.scale=(rx,ry,depth)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if not nail:
        edge = obj.modifiers.new('Canto de torno', 'BEVEL')
        edge.width, edge.segments = .012, 3
        bpy.ops.object.modifier_apply(modifier=edge.name)
    obj.data.materials.append(textures[slot])

def torno(start,end):
    vec=Vector(end)-Vector(start)
    bpy.ops.mesh.primitive_cone_add(vertices=10,radius1=.033,radius2=.048,depth=vec.length,location=(Vector(start)+Vector(end))/2)
    leg=bpy.context.object
    leg.rotation_euler=vec.to_track_quat('Z','Y').to_euler()
    leg.data.materials.append(textures['VetaNogal'])

for x in (-1,1):
    for y in (-1,1):
        torno((x*.272,y*.26,.014),(x*.212,y*.19,.453))
    tabla('Ensamble de los travesaños',(x*.216,-.185,.197),(.060,.75,.043),'VetaNogal')
    torno((x*.19,.585,.012),(x*.14,.54,.092))
    torno((x*.21,.402,.014),(x*.17,.38,.262))
oval('Banquito de lectura',0,0,.480,.357,.314,.060,'VetaMiel')
oval('Canto torneado',0,0,.444,.330,.298,.039,'VetaNogal')
oval('Reposapiés superior',0,-.353,.265,.312,.170,.043,'VetaMiel')
oval('Reposapiés inferior',0,-.587,.099,.266,.135,.043,'VetaMiel')
for x in (-.18,.18):
    for y in (-.13,.13):
        oval('Clavo de latón',x,y,.510,.009,.009,.003,'Laton',nail=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.join()
stool = bpy.context.object
bpy.context.scene.cursor.location = (0,0,0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
stool.name = 'Escabel'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Escabel_v3.blend'))
bpy.ops.export_scene.fbx(filepath=str(root/'Escabel.fbx'), object_types={'MESH'}, axis_forward='-Z', axis_up='Y',apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, bake_anim=False, path_mode='STRIP')
