import bpy
from pathlib import Path

scene = bpy.data.scenes['CorazonBlanco_Concepto_v1']
bpy.context.window.scene = scene
scene.render.resolution_x = 960
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.cycles.samples = 20
scene.render.filepath = '/home/usuario/Projects/Game/Art/CorazonBlanco/concepto-v1/corazon-blanco-preview.png'
bpy.ops.render.render(write_still=True, scene=scene.name)
result = {'render': scene.render.filepath, 'exists': Path(scene.render.filepath).is_file(), 'samples': scene.cycles.samples}
