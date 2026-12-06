"""blender -b <fuente.blend> -t 3 -P fotografiar_v3.py -- <directorio> [final]"""
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--')+1:]
out = Path(args[0]).resolve()
out.mkdir(parents=True,exist_ok=True)
final = 'final' in args
sc = bpy.context.scene
def U(x,y,z): return Vector((-x,-z,y))

sc.render.engine='CYCLES'
sc.cycles.samples=6 if final else 3
sc.cycles.use_denoising=True
sc.world=bpy.data.worlds.new('Luz del claro')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.30,.34,.22,1)
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.73
sc.view_settings.view_transform='Khronos PBR Neutral'
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=94
for xyz,power,color,size in [((-4,9,-5),2.55,(1,.85,.69),.16),((6,7,5),1.05,(1,.87,.62),.28)]:
    light=bpy.data.lights.new('Luz del claro','SUN')
    light.energy=power
    light.color=color
    light.angle=size
    ob=bpy.data.objects.new('Luz del claro',light)
    sc.collection.objects.link(ob)
    ob.rotation_euler=(-U(*xyz)).to_track_quat('-Z','Y').to_euler()

# El vidrio de esta versión lleva sus tres puntos de luz local.
if bpy.data.objects.get('Oculo_Vitral'):
    for x,y,z,power,radius in [(-1.38,2.44,-3.88,22,.16),(1.38,2.44,-3.88,22,.16),(-.64,4.93,-3.47,18,.45)]:
        lamp=bpy.data.lights.new('Casa','POINT')
        lamp.energy=power;lamp.color=(1,.49,.15);lamp.shadow_soft_size=radius
        ob=bpy.data.objects.new('Casa',lamp);sc.collection.objects.link(ob);ob.location=U(x,y,z)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.02))
ground=bpy.context.object
ground.name='Suelo de estudio'
mat=bpy.data.materials.new('Fondo de estudio')
mat.use_nodes=True
mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.12,.14,.063,1)
ground.data.materials.append(mat)
camera=bpy.data.cameras.new('Isométrica 45 35')
ob=bpy.data.objects.new('Isométrica 45 35',camera)
sc.collection.objects.link(ob)
sc.camera=ob
camera.type='ORTHO'
def shot(name,az,el,center,width,res):
    a=math.radians(az);b=math.radians(el)
    d=U(-math.sin(a)*math.cos(b),math.sin(b),-math.cos(a)*math.cos(b))
    ob.location=U(*center)+d*35;ob.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    camera.ortho_scale=width
    sc.render.resolution_x,sc.render.resolution_y=res
    sc.render.resolution_percentage=100
    sc.render.filepath=str(out/(name+'.jpg'))
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    pixels={}
    for obj in sc.objects:
        if obj.type!='MESH' or obj==ground:continue
        ps=[world_to_camera_view(sc,ob,obj.matrix_world @ Vector(c)) for c in obj.bound_box]
        pixels[obj.name]=[int(min(p.x for p in ps)*res[0]),int((1-max(p.y for p in ps))*res[1]),
                          int(max(p.x for p in ps)*res[0]),int((1-min(p.y for p in ps))*res[1])]
    (out/(name+'.json')).write_text(json.dumps(pixels))
hero_only='detalle' not in args
if hero_only:
    shot('fachada',45,35,(-.45,2.39,-3.51),15.45,(1600,1056) if final else (1050,700))
if final:
    shot('portada',19,17,(-.20,3.83,-3.37),5.6,(1000,880))
    shot('bosque',37,15,(-3.35,2.48,-3.62),7.8,(1024,910))
    shot('gradas',29,35,(0,.70,-5.80),7.3,(1080,840))
    for label,az in [('oeste',80),('dorso',162),('este',-77)]:
        shot(label,az,14,(0,3.63,-.3),15.5,(680,562))

if 'piezas' in args:
    # Para comparar las variantes una por una se proyectan sus vértices a la misma
    # cámara 45/35. Solo cambia el tamaño del encuadre alrededor de cada pieza.
    from mathutils import Matrix
    source=[item for item in sc.objects if item.type=='MESH' and item!=ground]
    source.sort(key=lambda item:item.name)
    original={item.name:item.matrix_world.copy() for item in source}
    for item in source:item.hide_render=True
    ground.hide_render=True
    for item in sc.objects:
        if item.type=='LIGHT' and item.data.type=='POINT':item.hide_render=True
    sc.render.image_settings.file_format='PNG'
    sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    sc.cycles.samples=3
    d=U(-math.sin(math.pi/4)*math.cos(math.radians(35)),math.sin(math.radians(35)),-math.cos(math.pi/4)*math.cos(math.radians(35)))
    orient=(-d).to_track_quat('-Z','Y')
    inv=orient.inverted()
    specs={
        'raices':lambda n:n.startswith('Raiz_') and (n[-2:].isdigit() or n in ('Raiz_Librero','Raiz_Descansillo')),
        'sotobosque':lambda n:n.startswith('Sotobosque'),
        'glicinas':lambda n:n.startswith('GlicinasColgantes'),
        'vidrios':lambda n:n in ('Oculo_Vitral','CristalesFarol_Izquierdo','CristalesFarol_Derecho'),
        'huellas':lambda n:n.startswith('Peldano_') or n in ('LajasDelPuente','FaldaDelPuente'),
        'barandillas':lambda n: n.startswith('Baranda_Lectura_') or n.startswith('PasamanosDeLomos_') or n in ('Baranda_1_1','Baranda_3_1','Poste_1_1','Poste_3_1')}
    for name,predicate in specs.items():
        subset=[item for item in source if predicate(item.name)]
        cols=min(4,len(subset));rows=math.ceil(len(subset)/cols)
        cw=300;ch=245
        width=cols*cw/ch
        camera.ortho_scale=width
        ob.location=d*30;ob.rotation_euler=orient.to_euler()
        for idx,item in enumerate(subset):
            coords=[inv @ (original[item.name] @ v.co) for v in item.data.vertices]
            lo=Vector([min(v[i] for v in coords) for i in range(3)])
            hi=Vector([max(v[i] for v in coords) for i in range(3)])
            center=orient @ ((lo+hi)*.5)
            factor=min(cw/ch*.91/max(.01,hi.x-lo.x),.83/max(.01,hi.y-lo.y))
            x=(idx%cols+.5)*cw/ch-width*.5;y=rows*.5-(idx//cols+.5)
            target=orient @ Vector((x,y,0))
            item.matrix_world=Matrix.Translation(target) @ Matrix.Scale(factor,4) @ Matrix.Translation(-center) @ original[item.name]
            item.hide_render=False
        sc.render.resolution_x=cw*cols;sc.render.resolution_y=ch*rows
        sc.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)
        (out/(name+'.json')).write_text(json.dumps([item.name for item in subset]))
        for item in subset:
            item.matrix_world=original[item.name]
            item.hide_render=True
