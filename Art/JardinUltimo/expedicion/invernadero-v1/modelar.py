"""Instrumentos del invernadero. Blender --background --factory-startup --python modelar.py"""
from pathlib import Path
import math
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
output = Path(__file__).resolve().parent
parts = []

def cylinder(name, radius, depth, pos, direction=(0,0,1), top=None, vertices=32):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius if top is None else top,
                                    depth=depth, location=pos)
    obj=bpy.context.object
    obj.name=name
    obj.rotation_euler=Vector(direction).to_track_quat('Z','Y').to_euler()
    parts.append(obj)
    return obj

def rod(a, b, radius):
    a, b = Vector(a), Vector(b)
    return cylinder("Varilla",radius,(b-a).length,(a+b)/2,b-a,vertices=10)

def finish(name):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts: obj.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    obj=bpy.context.object
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    obj.name=name
    obj.data.name=name
    parts.clear()

# Zócalo torneado y horquilla. El conjunto que gira tiene su origen en el eje del espejo.
for low,high,r0,r1 in [(0,.07,.33,.34),(.07,.12,.34,.26),(.12,.18,.24,.20),
                       (.18,.44,.20,.105),(.44,.49,.13,.13),(.49,.62,.11,.16),(.62,.66,.19,.19)]:
    cylinder("Pie",r0,high-low,(0,0,(high+low)/2),top=r1)
for i in range(12):
    a=math.tau*i/12
    rod((.23*math.cos(a),.23*math.sin(a),.075),(.19*math.cos(a),.19*math.sin(a),.17),.009)
finish("Peana")
cylinder("Marco",.38,.070,(0,0,0),(0,1,0))
cylinder("Bisel",.388,.027,(0,.012,0),(0,1,0))
for s in (-1,1):
    rod((s*.385,0,0),(s*.373,0,-.22),.027)
    rod((s*.373,0,-.22),(s*.15,0,-.36),.025)
    rod((s*.15,0,-.36),(0,0,-.36),.024)
    cylinder("Tornillo",.047,.085,(s*.394,0,0),(1,0,0),vertices=12)
finish("Marco")
cylinder("Azogue",.345,.09,(0,0,0),(0,1,0),vertices=48)
finish("Azogue")
# Una hoja caída con nervio distingue el otoño en relieve, incluso sin color.
outline=[(0,-.16),(-.07,-.08),(-.115,.045),(-.072,.09),(-.035,.155),(.045,.12),(.101,.13),(.085,.045),(.095,-.02),(.044,-.09)]
verts=[(x,y,h) for h in (0,.012) for x,y in outline]
n=len(outline)
faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
mesh=bpy.data.meshes.new("Hoja")
mesh.from_pydata(verts,[],faces)
leaf=bpy.data.objects.new("Hoja",mesh);bpy.context.collection.objects.link(leaf);parts.append(leaf)
rod((0,-.135,.019),(0,.115,.019),.008)
for s in (-1,1):
    for y in (-.065,-.005,.05): rod((0,y,.020),(s*.053,y+.043,.020),.005)
finish("Hoja")
# Roseta y copo de los otros dos topes del selector.
for i in range(6):
    a=math.tau*i/6
    petal=cylinder("Pétalo",.059,.012,(.075*math.cos(a),.075*math.sin(a),.008),vertices=12)
cylinder("Disco",.03,.028,(0,0,.019),vertices=12)
finish("Flor")
for i in range(6):
    a=math.tau*i/6
    v=Vector((math.cos(a),math.sin(a),0))
    w=Vector((-math.sin(a),math.cos(a),0))
    root=Vector((0,0,.012))
    rod(root,root+v*.15,.009)
    for s in (-1,1): rod(root+v*.076,root+v*.102+w*(s*.034),.007)
finish("Copo")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output/"InstrumentosDeLuz.blend"))
bpy.ops.export_scene.fbx(filepath=str(output/"InstrumentosDeLuz.fbx"),object_types={'MESH'},mesh_smooth_type='FACE',
                         apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,bake_anim=False)
