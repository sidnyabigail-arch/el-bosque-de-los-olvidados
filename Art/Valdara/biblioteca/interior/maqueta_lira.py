"""Sección del montaje con los FBX de autoría, en Blender. Argumentos: kit.blend, destino, ronda [detalle]."""
from pathlib import Path
import math, sys
from math import sin, cos, pi, radians
import bpy
from mathutils import Vector

args=sys.argv[sys.argv.index('--')+1:]
root=Path(__file__).resolve().parent
kit,out,round_name=Path(args[0]),Path(args[1]),args[2]
detail=len(args)>3
out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
sources={}
def library(path,selected=None):
    with bpy.data.libraries.load(str(path)) as (src,dest):
        dest.objects=[n for n in src.objects if selected is None or n in selected]
    for ob in dest.objects:
        if ob and ob.type=='MESH': sources[ob.name]=ob
library(root/'TroncoHueco_v2.blend');library(root/'Ornamentos_v1.blend');library(root/'Escabel_v3.blend')
library(root.parent/'mobiliario-v1/MobiliarioBiblioteca-v2.blend',['Archivo','Armario','MesaCotejo'])
library(root.parent/'exterior/acceso_biblioteca_v2.blend',['Maceta_Izquierda','Maceta_Derecha','Hiedra_1','Hiedra_2'])
library(kit)
textures=[root/'texturas',root.parent/'mobiliario-v1/texturas',root.parent/'exterior']
# Las bibliotecas históricas guardan el origen de la imagen relativo a su propio .blend.
for im in bpy.data.images:
    if im.source!='FILE' or im.packed_file:continue
    name=Path(im.filepath).name
    f=next((d/name for d in textures if (d/name).exists()),None)
    if f:im.filepath=str(f)
def U(x,y,z):return Vector((-x,-z,y))
def place(mesh,pos,yaw=0,scale=(1,1,1),label=None):
    src=sources[mesh];ob=bpy.data.objects.new(label or mesh,src.data);scene.collection.objects.link(ob)
    ob.location=U(*pos);ob.rotation_euler.z=-radians(yaw);ob.scale=(scale[0],scale[2],scale[1])
    return ob
def aim(ob,location):ob.rotation_euler=(Vector(location)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,color,power,rad,kind='POINT',target=None):
    dat=bpy.data.lights.new(name,kind);dat.energy=power;dat.color=color
    if kind=='AREA':dat.shape='DISK';dat.size=rad
    else:dat.shadow_soft_size=rad
    ob=bpy.data.objects.new(name,dat);scene.collection.objects.link(ob);ob.location=U(*pos)
    if target:aim(ob,U(*target))
    return ob
def luminous(ob,slot,base,strength):
    for s in ob.material_slots:
        if s.material.name.split('.')[0]!=slot:continue
        mat=s.material.copy();s.link='OBJECT';s.material=mat
        p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(*base,1)
        p.inputs['Emission Strength'].default_value=strength
        if slot=='VidrieraDeHojas':
            tex=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
            mat.node_tree.links.new(tex.outputs['Color'],p.inputs['Emission Color'])
def mounted(mesh,label,pos,yaw,local,scale=1):
    a=radians(yaw);dx,dy,dz=local
    return place(mesh,(pos[0]+dx*cos(a)+dz*sin(a),pos[1]+dy,pos[2]-dx*sin(a)+dz*cos(a)),yaw,(scale,)*3,label)
def glow_lamp(ob):
    luminous(ob,'Vidrio',(1,.56,.17),3.6)
    xyz=(0,1.49 if 'ArqueriaPoniente' in sources else 1.24,-.18) if ob.data.name=='FarolDeUmbral' else (0,.12,-.19)
    p=ob.location+ob.rotation_euler.to_matrix()@U(*xyz)
    light('Mecha',(-p.x,p.z,-p.y),(1,.75,.49),62 if ob.data.name=='FarolDeUmbral' else 21,.15)
    if ob.data.name=='FarolDeUmbral':
        # El metal de la jaula está cerrado en Blender. Una fuente justo bajo
        # su base representa la luz que en URP escapa hacia libros y maceta.
        light('Luz en los lomos',(-p.x,p.z-.40,-p.y-.19),(1,.75,.49),29,.19)
def rim(a):return Vector((6.4*sin(a),0,4.3*cos(a)))
def fill():
    place('TarimaOval',(0,0,0))
    for i in range(28):
        a=(i-.5)*2*pi/28; b=(i+.5)*2*pi/28;p,q=rim(a),rim(b);center=(p+q)*.5
        if center.z<-.8:continue
        t=(q-p).normalized();outward=Vector((-t.z,0,t.x));yaw=math.degrees(math.atan2(outward.x,outward.z))
        place('PanoTronco',center,yaw,((q-p).length*1.012,1,1))
        place('CoronaDelTronco',center+Vector((0,4.10,0)),yaw,((q-p).length*1.024,1,1))
        if i%2 or i==0:continue
        place('CostillaViva',center-outward*.10,yaw)
        if i%4==2:
            place('Glicina',center-outward*.31+Vector((0,3.30,0)),yaw)
            glow_lamp(place('FarolLectura',center-outward*.32+Vector((0,1.96,0)),yaw))
    for i in range(-2,3):
        pos=rim(i*.251)*.91
        place('EstanteriaLibros',pos,math.degrees(math.atan2(pos.x*.45,pos.z)),(.93,1,1))
    place('Oculo',(0,2.95,3.92))
    luminous(place('CristalDeHojas',(0,2.95,3.91)),'VidrieraDeHojas',(1,.82,.53),2.4)
    place('LienzoCotejo',(-3.61,.002,-1.49),-17)
    for x,z,yaw,sc in [(-3.98,2.56,-24,(1,1,1)),(3.85,2.55,23,(1,1,1)),(0,3.60,0,(1.22,1.20,.95))]:
        name='ArqueriaPoniente' if x<0 else 'ArqueriaLevante' if x>0 else 'ArqueriaViva'
        place(name if name in sources else 'ArqueriaViva',(x,0,z),yaw,sc)
    for name,pos,yaw in [('Armario',(-3.92,.012,1.70),-18),('MesaCotejo',(-3.60,.012,-1.40),-17),('Archivo',(3.62,.012,1.85),22)]:
        place(name,pos,yaw)
    mounted('Maceta_Derecha','Ramo del cotejo',(-3.60,.012,-1.4),-17,(-1.10,.016,.05),.88)
    mounted('Maceta_Izquierda','Margaritas del archivo',(3.62,.012,1.85),22,(-1.04,.84,-.14),.62)
    place('Maceta_Derecha',(-4.75,.14,1.12),0,(.9,)*3);place('Maceta_Izquierda',(-.72,1.99,3.65),0,(.68,)*3)
    for s,label in [(-1,'Izquierdo'),(1,'Derecho')]:
        place('BarandaDeLibros',(s*1.7,0,-3.85),180+s*14)
        glow_lamp(place('FarolDeUmbral',(s*1.07,0,-4.27),0))
        place('RamoDeUmbral',(s*1.15,0,-4.48),180)
        for i,(x,z,yaw) in enumerate([(2.28587,-4.20445,166.01819),(4.68105,-3.16784,145.91233),(6.26121,-1.45485,116.90158)],1):
            place(f'Canto{label}{i}',(s*x,0,z),s*yaw)
    if 'SaviaEnCorteza' in sources:
        for side in (-1,1):
            place('Glicina',(side*5.10,.56 if side<0 else .43,-3.32),180+side*39,(1.25,)*3)
            place('Glicina',(side*5.68,.77 if side<0 else .69,-2.83),180+side*52,(1.18,)*3)
    place('Hiedra_1',(-2.38,2.22,3.25),-15,(.65,)*3);place('Hiedra_2',(2.52,2.55,3.12),18,(.72,)*3)
    roots=mounted('SaviaEnCorteza' if 'SaviaEnCorteza' in sources else 'RaicesArchivo','Savia',(3.62,.012,1.85),22,(0,2.10,.13))
    roots.scale=(1.45,1,.89)
    luminous(roots,'Vidrio',(1,.36,.026),2.55);luminous(roots,'CortezaLira',(1,.36,.025),.10)
    place('TaraceaCircular',(3.28,0,-1.32));place('AtrilRegistro',(3.28,.014,-1.32),14)
    mounted('Escabel','Escabel izquierdo',(-3.60,.012,-1.4),-17,(0,0,-1.04))
    mounted('Escabel','Escabel derecho',(3.28,.014,-1.32),14,(0,0,-.94))
    place('PuertaInterior',(0,.01,-4.03),180)
    if 'HerrajesTraseros' in sources:place('HerrajesTraseros',(0,.01,-4.03),180)
    light('Rebote mesa',(-2.3,3.55,-.6),(1,.79,.54),530,1.8)
    light('Rebote archivo',(2.6,3.4,.65),(1,.76,.50),395,1.9)
    light('Umbral',(.2,2.4,-2.6),(1,.79,.56),178,1.15)
    light('Óculo',(0,2.83,3.61),(1,.80,.47),195,.64)
    light('Luz sobre la rosa',(-.10,1.77,1.09),(1,.77,.42),58,.54)
    # Cookie proyectada por el óculo, que en URP usa RosetonLuz.png sobre la tarima.
    bpy.ops.mesh.primitive_plane_add(size=1,location=U(-.10,.011,1.05))
    rose=bpy.context.object;rose.name='Huella de los ocho radios';rose.scale=(1.90,1.42,1)
    mat=bpy.data.materials.new('Luz sobre madera');mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear()
    tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(root/'texturas/RosetonLuz.png' if round_name=='1' else root.parent/'revision/ronda2/interior/penumbra.png'),check_existing=True)
    mix=nt.nodes.new('ShaderNodeAddShader');trans=nt.nodes.new('ShaderNodeBsdfTransparent');em=nt.nodes.new('ShaderNodeEmission')
    multiply=nt.nodes.new('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1
    multiply.inputs[2].default_value=(1,.57,.20,1)
    nt.links.new(tex.outputs[0],multiply.inputs[1]);nt.links.new(multiply.outputs[0],em.inputs['Color']);em.inputs['Strength'].default_value=.54
    nt.links.new(em.outputs[0],mix.inputs[1]);nt.links.new(trans.outputs[0],mix.inputs[0])
    nt.links.new(mix.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface']);rose.data.materials.append(mat)
    # Volumen entre el vidrio y la huella del óculo en la tarima.
    head=U(0,2.95,3.80);foot=U(-.10,.012,1.05);delta=head-foot
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=.83,radius2=.60,depth=delta.length,location=(head+foot)*.5)
    cone=bpy.context.object;cone.rotation_euler=delta.to_track_quat('Z','Y').to_euler()
    mist=bpy.data.materials.new('Motas en el haz');mist.use_nodes=True;tree=mist.node_tree;tree.nodes.clear()
    vol=tree.nodes.new('ShaderNodeVolumePrincipled');vol.inputs['Density'].default_value=.008
    vol.inputs['Color'].default_value=(1,.75,.39,1);vol.inputs['Emission Color'].default_value=(1,.68,.27,1)
    vol.inputs['Emission Strength'].default_value=.030;tree.links.new(vol.outputs[0],tree.nodes.new('ShaderNodeOutputMaterial').inputs['Volume']);cone.data.materials.append(mist)

camdata=bpy.data.cameras.new('Cámara ortográfica');camdata.type='ORTHO'
camera=bpy.data.objects.new('Cámara ortográfica',camdata);scene.collection.objects.link(camera);scene.camera=camera
world=bpy.data.worlds.new('Luz de la maqueta');scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.34,.275,.215,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.6
scene.render.engine='CYCLES';scene.cycles.samples=6;scene.cycles.use_denoising=True
scene.cycles.max_bounces=4;scene.cycles.volume_bounces=0
scene.render.threads_mode='FIXED';scene.render.threads=2
scene.view_settings.view_transform='AgX';scene.view_settings.exposure=.29;scene.view_settings.look='AgX - Medium High Contrast'
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=94
def shot(name,target,azimuth,elevation,width,size):
    ar,el=radians(azimuth),radians(elevation)
    direction=U(-sin(ar)*cos(el),sin(el),-cos(ar)*cos(el))
    camera.location=U(*target)+direction*15
    aim(camera,U(*target));camdata.ortho_scale=width
    scene.render.resolution_x,scene.render.resolution_y=size;scene.render.resolution_percentage=100
    camera.data.clip_start=12.0 if detail else .03
    scene.render.filepath=str(out/(name+'-'+round_name+'.jpg'))
    bpy.ops.render.render(write_still=True)
# Una pequeña dispersión óptica alrededor del vidrio representa el halo local de URP.
comp=bpy.data.node_groups.new('Resplandor de los faroles','CompositorNodeTree')
comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
layers=comp.nodes.new('CompositorNodeRLayers');layers.scene=scene
glow=comp.nodes.new('CompositorNodeGlare');glow.inputs['Type'].default_value='Fog Glow'
glow.inputs['Threshold'].default_value=1.18;glow.inputs['Strength'].default_value=.23;glow.inputs['Size'].default_value=.28
output=comp.nodes.new('NodeGroupOutput');comp.links.new(layers.outputs['Image'],glow.inputs['Image'])
comp.links.new(glow.outputs['Image'],output.inputs['Image']);scene.compositing_node_group=comp
fill()
if detail:
    for name,target,yaw,elevation,width,size in [
        ('arqueria',(0,2.07,3.62),3,13,4.76,(880,720)),
        ('costilla',(-6.08,2.25,.961),-76,9,3.36,(530,740)),
        ('corona',(-2.10,4.11,4.0),0,19,2.76,(680,360)),
        ('canto',(-3.32,.39,-3.95),3,29,5.45,(870,530)),
        ('baranda',(-1.71,.48,-3.85),4,20,2.03,(640,400)),
        ('farol',(-1.07,1.49,-4.27),0,15,.79,(440,450)),
        ('ramo',(-1.15,.63,-4.48),-6,23,.84,(440,450)),
        ('savia',(3.65,2.50,1.98),10,18,3.10,(700,470)),
        ('rosa',(-.10,.04,1.05),0,38,3.22,(720,410))]:
        if len(args)<5 or name in args[4:]:shot(name,target,yaw,elevation,width,size)
else:
    shot('sala-frontal',(0,1.35,.15),0,35,14.75,(930,695))
    shot('sala-iso',(0,1.37,.15),45,35,15.65,(900,690))
