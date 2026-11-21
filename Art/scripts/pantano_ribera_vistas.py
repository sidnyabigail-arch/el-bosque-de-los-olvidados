"""Vistas aisladas de ribera y control con la proyección original.

blender -b <ribera.blend> -P Art/scripts/pantano_ribera_vistas.py -- <directorio>
sitios.tsv sirve también como entrada de pieza_en_pintura.sh.
"""
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

SITIOS = [
    ('Caseta_Herbolaria',456,555,0,0,(225,202,345,402)),
    ('Taller_Polea',1007,683,0,0,(217,171,898,586)),
    ('Grua_De_Marea',959,669,0,0,(98,134,894,548)),
    ('Pabellon_De_Carga',1440,496,0,0,(179,168,1346,385)),
    ('Islote_Raices',793,542,-.34,0,(278,108,642,474)),
    ('Sauce_Del_Islote',816,525,0,0,(224,168,661,372)),
    ('Cipres_Lejano_A',1001,115,-.34,18,(109,137,945,0)),
    ('Cipres_Lejano_B',888,97,-.34,278,(120,119,833,0)),
    ('Cipres_Ribera_Alta',108,364,-.34,0,(251,391,0,0)),
    ('Cipres_Ribera_Bifurcada',63,692,-.34,0,(254,355,0,361)),
    ('Cipres_Ribera_Inclinada',1492,756,-.34,0,(170,300,1366,520)),
]

def sitio(x,y,height):
    z=4461*(13.81-height)/(877+y)
    return Vector((-(-.32+(x-768)*z/4461),-(-44.12+z),height))

def capturar():
    out=Path(sys.argv[sys.argv.index('--')+1])
    out.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_WORKBENCH'
    scene.view_settings.view_transform='Standard'
    shading=scene.display.shading
    shading.color_type='MATERIAL'
    shading.light='STUDIO'
    shading.show_shadows=True
    shading.show_cavity=False
    scene.render.film_transparent=True
    scene.render.resolution_percentage=100
    scene.display.render_aa='FXAA'
    camera=bpy.data.objects.new('Prueba',bpy.data.cameras.new('Prueba'))
    scene.collection.objects.link(camera)
    scene.camera=camera
    pieces={o.name:o for o in scene.objects if o.type=='MESH'}
    for o in pieces.values(): o.hide_render=True
    with (out/'sitios.tsv').open('w') as listado:
        for name,x,y,h,yaw,(w,d,l,t) in SITIOS:
            o=pieces[name];o.hide_render=False
            old=o.matrix_world.copy()
            camera.data.type='ORTHO'
            camera.data.shift_y=0
            scene.render.use_border=False
            scene.render.resolution_x=450
            scene.render.resolution_y=450
            corners=[old@Vector(c) for c in o.bound_box]
            center=sum(corners,Vector())/8
            for label,offset in (('sur',(0,1,.51)),('iso',(.7,1,.58))):
                direction=Vector(offset).normalized()
                camera.location=center+direction*9
                camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
                rot=camera.rotation_euler.to_matrix().transposed()
                vs=[rot@(co-center) for co in corners]
                camera.data.ortho_scale=1.05*max(max(v[a] for v in vs)-min(v[a] for v in vs) for a in (0,1))
                scene.render.filepath=str(out/(name+'_'+label+'.png'))
                bpy.ops.render.render(write_still=True)
            o.matrix_world=Matrix.Translation(sitio(x,y,h)) @ Matrix.Rotation(-math.radians(yaw),4,'Z') @ old.to_3x3().to_4x4()
            camera.data.type='PERSP'
            camera.data.sensor_fit='HORIZONTAL'
            camera.data.sensor_width=36
            camera.data.lens=4461*36/1536
            camera.data.shift_y=-(512+877)/1536
            camera.location=(.32,44.12,13.81)
            camera.rotation_euler=(math.pi/2,0,math.pi)
            scene.render.resolution_x=3072
            scene.render.resolution_y=2048
            scene.render.use_border=True
            scene.render.use_crop_to_border=True
            scene.render.border_min_x=l/1536;scene.render.border_max_x=(l+w)/1536
            scene.render.border_min_y=1-(t+d)/1024;scene.render.border_max_y=1-t/1024
            scene.render.filepath=str(out/(name+'_sitio.png'))
            bpy.ops.render.render(write_still=True)
            o.matrix_world=old
            o.hide_render=True
            listado.write(f'{name}\t{x},{y},{h},{yaw}\t{w}x{d}+{l}+{t}\n')

if __name__=='__main__': capturar()
