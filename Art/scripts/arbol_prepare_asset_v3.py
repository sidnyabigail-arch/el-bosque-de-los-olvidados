"""Hace directamente editable el .blend aislado, sin tocar el santuario."""
import bpy
from pathlib import Path

assert len(bpy.data.scenes)==1,'Ejecutar exclusivamente sobre el asset aislado'
assert Path(bpy.data.filepath).name=='arbol-central-asset-v3.blend'
scene=bpy.data.scenes['Arbol_Central_Detalle_v3']
collection=bpy.data.collections['AR_Arbol_Central_Detallado_v3']
instance=scene.objects.get('Arbol_Central_Instancia')
if instance:
    scene.collection.children.link(collection)
    bpy.data.objects.remove(instance,do_unlink=True)
collection.instance_offset=(0,0,0)
root=bpy.data.objects['AR_Origen_y_control'];root.location=(0,0,0)
bpy.context.window.scene=scene
bpy.context.view_layer.update()
for ob in scene.objects:ob.select_set(False)
body=bpy.data.objects['AR_Tronco_ramas_y_raices'];body.select_set(True)
bpy.context.view_layer.objects.active=body
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.color_type='MATERIAL'
            region=area.spaces.active.region_3d
            region.view_location=(0,0,6.3)
            region.view_distance=26
            region.view_rotation=bpy.data.objects['AR_Camara_arbol_completo'].rotation_euler.to_quaternion()
            region.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
result={'file':bpy.data.filepath,'directly_editable':True,'root_at_origin':list(root.location),
        'scene_objects':len(scene.objects),'tree_objects':len(collection.objects)}
