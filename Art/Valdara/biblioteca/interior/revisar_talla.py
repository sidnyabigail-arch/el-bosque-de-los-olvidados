"""Vistas aisladas por pieza. Blender -b -P revisar_talla.py -- kit.blend salida [vuelta]."""
from pathlib import Path
from math import radians, sin, cos
import sys
import bpy
from mathutils import Vector

args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=str(Path(args[0]).resolve()))
out=Path(args[1]);out.mkdir(parents=True,exist_ok=True)
vuelta=len(args)>2 and args[2]=='vuelta'
scene=bpy.context.scene
pieces={ob.name:ob for ob in scene.objects if ob.type=='MESH'}
for ob in pieces.values():
    ob.location=(0,0,0);ob.hide_render=True
def area(pos,color,energy,size):
    l=bpy.data.lights.new('Luz de taller','AREA');l.energy=energy;l.color=color;l.shape='DISK';l.size=size
    ob=bpy.data.objects.new('Luz de taller',l);scene.collection.objects.link(ob);ob.location=pos
    ob.rotation_euler=(Vector((0,0,1))-ob.location).to_track_quat('-Z','Y').to_euler()
area((-3.4,4.1,5.7),(1,.82,.62),500,4.2)
area((3.3,-1.6,4.4),(.85,.89,1),365,3.4)
world=bpy.data.worlds.new('Taller');world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.33,.27,.20,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.68;scene.world=world
cd=bpy.data.cameras.new('Talla por sus cuatro caras');cd.type='ORTHO'
cam=bpy.data.objects.new('Cámara',cd);scene.collection.objects.link(cam);scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=4;scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED';scene.render.threads=2
scene.render.resolution_x=500;scene.render.resolution_y=430;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=92
for key,ob in pieces.items():
    if len(args)>3 and key not in args[3:]:continue
    ob.hide_render=False
    # El recorte enseña la pose real en la sala. La vuelta se mide desde los ejes de la pieza.
    pose={'ArqueriaPoniente':-24,'ArqueriaLevante':23,'FarolDeUmbral':0,'RamoDeUmbral':180,
          'BarandaDeLibros':166,'HerrajesTraseros':180}
    for side,sign in [('Derecho',1),('Izquierdo',-1)]:
        for i,yaw in enumerate([166.01819,145.91233,116.90158],1):pose['Canto'+side+str(i)]=sign*yaw
    ob.rotation_euler.z=-radians(pose.get(key,0))
    if key in ('FarolDeUmbral','SaviaEnCorteza'):
        for s in ob.material_slots:
            if s.material.name=='Vidrio':
                mat=s.material.copy();s.link='OBJECT';s.material=mat
                bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Emission Color'].default_value=(1,.45,.08,1)
                bs.inputs['Emission Strength'].default_value=1.4
    bpy.context.view_layer.update()
    vs=[ob.matrix_world@v.co for v in ob.data.vertices]
    views=[('iso',45,35),('frente',0,13),('lado',-89,11),('dorso',180,15)] if vuelta else [('iso',45,35)]
    for label,az,el in views:
        az,el=radians(az),radians(el)
        direction=Vector((sin(az)*cos(el),cos(az)*cos(el),sin(el)))
        rot=(-direction).to_track_quat('-Z','Y');cam.rotation_euler=rot.to_euler()
        u=rot@Vector((1,0,0)); v=rot@Vector((0,1,0))
        bounds=[(min(pt.dot(axis) for pt in vs),max(pt.dot(axis) for pt in vs)) for axis in (u,v,direction)]
        (a,b),(c,d),(e,f)=bounds
        target=u*((a+b)/2)+v*((c+d)/2)+direction*((e+f)/2)
        cam.location=target+15*direction;cd.ortho_scale=max(b-a,(d-c)*scene.render.resolution_x/scene.render.resolution_y)*1.14
        scene.render.filepath=str(out/(key+'-'+label+'.jpg'))
        bpy.ops.render.render(write_still=True)
    ob.hide_render=True
