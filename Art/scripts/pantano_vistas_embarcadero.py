"""Renderiza las dos vistas aisladas del kit abierto y las contrasta con el detalle a escala legible.

blender -b Art/PantanoOlvido/embarcadero_v1.blend -P Art/scripts/pantano_vistas_embarcadero.py
"""
from pathlib import Path
import os
import sys
import subprocess

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
BAJIOS = Path(bpy.data.filepath).name.startswith('bajios_')
OUT = ROOT/'Art/PantanoOlvido/vistas'/('bajios' if BAJIOS else 'embarcadero')
CROPS={
    'Tabla_Ponton_A':'67x24+531+791','Tabla_Ponton_B':'72x27+459+817','Tabla_Ponton_C':'75x26+774+681',
    'Pilote_Atado':'27x62+501+830','Durmiente':'80x27+428+868','Cordon_De_Canamo':'55x23+696+673',
    'Lintel_Del_Paso':'196x237+71+706','Candil_De_Orilla':'57x93+604+565','Bobina_De_Junco':'65x129+160+252',
    'Enea_A':'113x103+458+855','Enea_B':'100x95+1091+592','Loto_A':'87x38+280+710','Loto_B':'83x35+579+414',
    'Iris_De_Agua':'55x55+1118+385','Pena_A':'87x61+300+640','Pena_B':'112x76+960+890','Neumatoforo_A':'68x81+692+400',
    'Neumatoforo_B':'68x62+922+849','Saltito_Espuma':'140x70+1340+836',
}
if BAJIOS:
    CROPS = {
        'Risco_De_Entrada':'178x128+0+880','Banco_De_Pizarras':'156x111+1151+849',
        'Laja_Sumergida':'53x30+1405+901','Verdin_De_Travesano':'72x41+516+849',
        'Musgo_De_Amarre':'77x36+181+906','Espuma_De_Cantil':'158x53+995+937',
    }
if '--' in sys.argv:
    names = sys.argv[sys.argv.index('--')+1:]
    CROPS = {name: CROPS[name] for name in names}
OUT.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.view_settings.view_transform='Standard'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='MATERIAL'
scene.display.shading.show_cavity=True
scene.display.shading.show_shadows=True
scene.display.shading.background_type='WORLD'
if scene.world is None: scene.world=bpy.data.worlds.new('Fondo')
scene.world.color=(.11,.17,.20)
scene.render.resolution_x=560
scene.render.resolution_y=490
scene.render.resolution_percentage=100
camera=bpy.data.objects.new('Cámara de pieza',bpy.data.cameras.new('Cámara de pieza'))
scene.collection.objects.link(camera)
scene.camera=camera
camera.data.type='ORTHO'
pieces={o.name:o for o in scene.objects if o.type=='MESH'}
for o in pieces.values(): o.hide_render=True
for name,geo in CROPS.items():
    o=pieces[name]
    o.hide_render=False
    coords=[o.matrix_world @ Vector(c) for c in o.bound_box]
    center=sum(coords,Vector())/8
    paths=[]
    for label,offset in (('sur',(0,1,.5)),('iso',(.7,1,.68))):
        unit=Vector(offset).normalized()
        camera.location=center+unit*8
        camera.rotation_euler=(-unit).to_track_quat('-Z','Y').to_euler()
        rot=camera.rotation_euler.to_matrix().transposed()
        corners=[rot @ (v-center) for v in coords]
        camera.data.ortho_scale=1.09*max(max(v.x for v in corners)-min(v.x for v in corners),
            (max(v.y for v in corners)-min(v.y for v in corners))*560/490)
        path=OUT/f'{name}_{label}.png'
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        paths.append(str(path))
    subprocess.run([str(ROOT/'tools/region/cmp_pieza.sh'),'pantano',name,geo,*paths],check=True,env={
        **os.environ,'CMP_ALTO':'360'})
    o.hide_render=True
