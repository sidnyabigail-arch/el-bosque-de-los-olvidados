"""Pórticos vivos, franja del tapiz y cristal pintado. Montaje en metros de Unity."""
from pathlib import Path
import math,random,sys
import bpy
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[2]/'scripts'))
import kit_base as k
r=random.Random(67)
k.MATERIALS.update({path.stem:(.54,.43,.23) for path in (root/'texturas').glob('*.png')})
p=k.piece('PorticoVivo')
for side in (-1,1):
    # Raíces asimétricas que salen de la base y se entrelazan sobre el vano.
    path=[(side*1.69,0,.08),(side*1.60,.30,0),(side*1.58,.85,.02),(side*1.61,1.46,.045),
        (side*1.55,2.02,.06),(side*1.43,2.40,.09),(side*1.14,2.70,.16),(side*.82,2.92,.23),
        (side*.39,3.09,.28),(-side*.06,3.19,.30)]
    widths=[.24,.21,.18,.165,.17,.18,.15,.127,.12,.039]
    p.sweep(path,widths,'CortezaTallada',13)
    for strand in range(6):
        phase=r.uniform(0,6.28)
        pp=[(x+.77*rad*math.cos(phase+j*.43),y+.035*math.sin(j+strand),z-rad*(.63+.19*math.sin(j+phase))) for j,((x,y,z),rad) in enumerate(zip(path,widths))]
        p.sweep(pp,[x*r.uniform(.15,.25) for x in widths],'VetaNogal' if strand%3==0 else 'VetaMiel',7)
    for i in range(65):
        j=r.uniform(5.1,8.65);k0=int(j);t=j-k0
        a,b=path[k0],path[k0+1];x=a[0]*(1-t)+b[0]*t+r.uniform(-.24,.24);y=a[1]*(1-t)+b[1]*t+r.uniform(-.24,.18);z=a[2]-.16-r.uniform(0,.10)
        ax=r.uniform(-1.4,1.4);dx=.115*math.sin(ax);dy=.115*math.cos(ax); ww=r.uniform(.035,.060)
        p.hull([(x+dx,y+dy,z),(x-dx,y-dy,z-.025),(x+dy*ww*6,y-dx*ww*6,z-.045),(x-dy*ww*6,y+dx*ww*6,z-.022),(x,y,z-.06)],'Hojas')
p=k.piece('LienzoCotejo')
p.box(-1.27,1.27,.009,.021,-.95,.95,'LinoDeCotejo')
for side in (-1,1):
    for i in range(78):
        x=(i-38.5)*.032
        p.sweep([(x,.017,side*.945),(x+.005,.019,side*.98),(x+r.uniform(-.01,.01),.012,side*r.uniform(.995,1.038))],[.006,.005,.003],'Pergamino',4)
p=k.piece('CristalDeHojas')
p.frustum((0,0,0),(0,0,1),.712,.712,.014,64,'VidrieraDeHojas')
bpy.context.preferences.filepaths.save_version=0
k.export(str(root/'Ornamentos_v1.blend'),str(root/'Ornamentos.fbx'),collection_name='Tejidos y arquería')
for ob in bpy.context.scene.objects:
    if ob.type!='MESH':continue
    uv=ob.data.uv_layers.new(name='Pintura')
    for face in ob.data.polygons:
        ax=max(range(3),key=lambda k:abs(face.normal[k]))
        for idx in face.loop_indices:
            v=ob.data.vertices[ob.data.loops[idx].vertex_index].co
            if ob.name=='LienzoCotejo': uv.data[idx].uv=(.5+v.x/2.54,.5+v.y/1.9)
            elif ob.name=='CristalDeHojas':uv.data[idx].uv=(.5+v.x/1.424,.5+v.z/1.424)
            else:uv.data[idx].uv=(v.z/.9 if ax!=2 else v.x/.7, v.x/.68 if ax==1 else v.y/.68)
for mat in bpy.data.materials:
    im=root/'texturas'/(mat.name+'.png')
    if im.is_file():
        n=mat.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(im),check_existing=True);n.image.filepath='//texturas/'+im.name
        mat.node_tree.links.new(n.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Ornamentos_v1.blend'))
bpy.ops.export_scene.fbx(filepath=str(root/'Ornamentos.fbx'),object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,add_leaf_bones=False,path_mode='STRIP',bake_anim=False)
