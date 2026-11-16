"""Verifica el modelo reabierto y hace una prueba reversible del rig."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Vector

folder=Path('/home/usuario/Projects/Game/Art/Gato/modelo-concepto-v1')
report=json.loads((folder/'model-report.json').read_text())
scene=bpy.data.scenes[report['scene']];bpy.context.window.scene=scene
collection=bpy.data.collections[report['collection']]
meshes=[o for o in collection.all_objects if o.type=='MESH']
assert len(meshes)==report['meshes'],'Mesh count'
assert sum(len(o.data.polygons) for o in meshes)==report['source_faces'],'Face count'
assert all(math.isfinite(value) for o in meshes for v in o.data.vertices for value in v.co),'Non-finite geometry'
assert all(len(o.data.materials)>0 for o in meshes),'Missing material'
rig=bpy.data.objects['Gato_Rig']
assert len(rig.data.bones)==report['bones'],'Rig bone count'
unweighted=[];bad_weights=[]
for obj in meshes:
    assert any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers),obj.name+' has no armature'
    for vertex in obj.data.vertices:
        weights=sum(g.weight for g in vertex.groups)
        if weights<.999:unweighted.append((obj.name,vertex.index))
        if abs(weights-1)>.0001:bad_weights.append((obj.name,vertex.index,weights))
assert not unweighted and not bad_weights,'Missing or invalid bone weights'
textures=[image for image in bpy.data.images if image.name in report['textures']]
assert len(textures)==5 and all(tuple(i.size)==(32,32) and i.packed_file for i in textures),'Packed 32px textures'
assert bpy.data.images.get('gato-protagonista-chibi-v3.png').packed_file,'Packed reference'
bell=bpy.data.objects['Campanita_Cuerpo_hueco']
assert bell.vertex_groups.get('Neck') is not None,'Bell not assigned to neck'
assert max(v.co.z for v in bell.data.vertices)<.54 and min(v.co.z for v in bell.data.vertices)>.46,'Bell not at neck'
assert all(sp.shading.type=='SOLID' for screen in bpy.data.screens for area in screen.areas for sp in area.spaces if sp.type=='VIEW_3D'),'Heavy startup shading'
assert all(not m.show_viewport for obj in meshes for m in obj.modifiers if m.type=='SUBSURF'),'Viewport subdivision'

# El movimiento de cabeza y oreja tiene que deformar las mallas correspondientes.
def evaluated_points(obj):
    obj=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [v.co.copy() for v in obj.data.vertices]
head=bpy.data.objects['Gato_Cabeza'];ear=bpy.data.objects['Gato_Oreja_-1']
bpy.context.view_layer.update();head_before=evaluated_points(head);ear_before=evaluated_points(ear)
for name in ['Head','Oreja.L']:
    rig.pose.bones[name].rotation_mode='XYZ'
rig.pose.bones['Head'].rotation_euler.z=.12
rig.pose.bones['Oreja.L'].rotation_euler.y=.16
bpy.context.view_layer.update();head_after=evaluated_points(head);ear_after=evaluated_points(ear)
head_movement=max((a-b).length for a,b in zip(head_before,head_after))
ear_movement=max((a-b).length for a,b in zip(ear_before,ear_after))
assert head_movement>.01 and ear_movement>.01,'Rig did not deform the model'
rig.pose.bones['Head'].rotation_euler=(0,0,0);rig.pose.bones['Oreja.L'].rotation_euler=(0,0,0)
bpy.context.view_layer.update()
assert max((a-b).length for a,b in zip(head_before,evaluated_points(head)))<.00001,'Pose did not restore'
for record in json.loads((folder/'fuentes-preservadas.json').read_text()):
    path=Path(record['file']);assert hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256'],'Source changed: '+str(path)
result={'file':bpy.data.filepath,'meshes':len(meshes),'source_faces':report['source_faces'],
        'bones':len(rig.data.bones),'weighted_vertices':sum(len(o.data.vertices) for o in meshes),
        'packed_32px_textures':len(textures),'packed_reference':True,'bell_at_neck':True,
        'head_pose_movement':head_movement,'ear_pose_movement':ear_movement,
        'pose_restored':True,'solid_startup':True,'previous_sources_preserved':True}
