import bpy
from pathlib import Path

scene=bpy.data.scenes['CorazonBlanco_Concepto_v1']
bpy.context.window.scene=scene
bpy.context.view_layer.update()
assert scene.camera is not None and scene.camera.data.type=='ORTHO'
assert (scene.render.resolution_x,scene.render.resolution_y)==(1536,1024)
assert scene.cycles.samples==48
anchors={str(i):[o.name for o in scene.objects if o.name.startswith('Arraigo_%d_'%i)] for i in [1,2,3]}
assert all(len(items)==5 for items in anchors.values())
cat=scene.objects['Gato_protagonista_PROVISIONAL']
assert .80<cat.dimensions.z<.90
references=[im.name for im in bpy.data.images if im.packed_file is not None]
assert references
result={'file':bpy.data.filepath,'scene':scene.name,'objects':len(scene.objects),'anchors':anchors,
        'cat_height':round(cat.dimensions.z,4),'packed_images':references,'camera':scene.camera.name,
        'resolution':[scene.render.resolution_x,scene.render.resolution_y], 'samples':scene.cycles.samples,
        'render_exists':Path(scene.render.filepath).is_file()}
