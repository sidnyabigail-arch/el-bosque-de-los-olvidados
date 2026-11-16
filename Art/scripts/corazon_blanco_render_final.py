import bpy
import time
from pathlib import Path

scene=bpy.data.scenes['CorazonBlanco_Concepto_v1']
bpy.context.window.scene=scene
scene.render.resolution_x=1536
scene.render.resolution_y=1024
scene.render.resolution_percentage=100
scene.cycles.samples=48
scene.render.filepath='/home/usuario/Projects/Game/Art/CorazonBlanco/concepto-v1/corazon-blanco-render.png'
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
started=time.time()
bpy.ops.render.render(write_still=True,scene=scene.name)
result={'file':bpy.data.filepath,'render':scene.render.filepath,'exists':Path(scene.render.filepath).is_file(),
        'resolution':[scene.render.resolution_x,scene.render.resolution_y], 'samples':scene.cycles.samples,
        'seconds':round(time.time()-started,2)}
