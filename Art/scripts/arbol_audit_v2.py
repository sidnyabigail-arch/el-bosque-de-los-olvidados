"""Verifica la reapertura y el alcance del refinamiento del árbol, sin guardar."""
import bpy
import hashlib
import json
import struct
from array import array
from pathlib import Path

OUT=Path('/home/usuario/Projects/Game/Art/CorazonBlanco/arbol-detallado-v2')
report=json.loads((OUT/'tree-report.json').read_text())

def fingerprint(obj):
    h=hashlib.sha256()
    h.update(str((obj.name,obj.type,tuple(v for row in obj.matrix_world for v in row),obj.hide_render)).encode())
    if obj.type=='MESH':
        for items,attr,code,n in [(obj.data.vertices,'co','f',3),(obj.data.loops,'vertex_index','i',1),
                                 (obj.data.polygons,'loop_total','i',1),(obj.data.polygons,'material_index','i',1)]:
            values=array(code,[0])*(len(items)*n);items.foreach_get(attr,values);h.update(values.tobytes())
        h.update(str([m.name if m else None for m in obj.data.materials]).encode())
    elif obj.type=='CAMERA':
        h.update(str((obj.data.type,obj.data.lens,obj.data.ortho_scale,obj.data.clip_start,obj.data.clip_end)).encode())
    elif obj.type=='LIGHT':h.update(str((obj.data.type,obj.data.energy,tuple(obj.data.color))).encode())
    return h.hexdigest()

def geometry_signature(obj):
    h=hashlib.sha256()
    for p in obj.data.polygons:
        h.update(struct.pack('<ii?',len(p.vertices),p.material_index,p.use_smooth))
        for i in p.vertices:h.update(struct.pack('<fff',*obj.data.vertices[i].co))
    return h.hexdigest()

collection=bpy.data.collections[report['tree_collection']]
leaf_objects=[o for o in collection.objects if o.name.startswith('AR_Hojas_Capa_')]
assert len(leaf_objects)==3
leaf_count=sum(len(o.data.vertices) for o in leaf_objects)//14
assert leaf_count==report['leaves']==bpy.data.objects['AR_Origen_y_control']['Hojas_individuales']
assert sum(len(o.data.polygons) for o in leaf_objects)==leaf_count*10
assert all(o.data.materials for o in collection.objects if o.type=='MESH')
assert not any(o.name.startswith('AR_Cortador') for o in bpy.data.objects)
asset=bpy.data.scenes['Arbol_Central_Detalle_v2']
instance=asset.objects.get('Arbol_Central_Instancia')
if instance:
    assert instance.instance_collection==collection
    assert all(o.type in {'EMPTY','CAMERA','LIGHT'} for o in asset.objects)
else:
    assert collection.name in asset.collection.children
    assert bpy.data.objects['AR_Origen_y_control'].location.length<.0001
    assert collection.instance_offset.length<.0001
result={'file':bpy.data.filepath,'scenes':[s.name for s in bpy.data.scenes],
        'tree_objects':len(collection.objects),'leaves_verified':leaf_count,
        'tree_faces':sum(len(o.data.polygons) for o in collection.objects if o.type=='MESH'),
        'asset_scene_objects':len(asset.objects),'materials_present':True}
if 'CorazonBlanco_Concepto_v1' in bpy.data.scenes:
    main=bpy.data.scenes['CorazonBlanco_Concepto_v1']
    observed={name:fingerprint(main.objects[name]) for name in report['preserved_non_tree_hashes']}
    assert observed==report['preserved_non_tree_hashes'],'Cambió geometría, transformación, cámara o luz ajena al árbol'
    assert geometry_signature(main.objects['Arbol_y_raices'])==report['portal_hash']
    assert geometry_signature(main.objects['Faroles_cristales_y_runas'])==report['external_glow_hash']
    result.update({'non_tree_objects_verified':len(observed),'portal_preserved':True,'external_glow_preserved':True,
                   'main_camera':main.camera.name,'main_world':main.world.name})
else:
    assert len(bpy.data.scenes)==1
    assert not any(name in bpy.data.objects for name in ['Terreno','Arroyo','Muros_y_pilares','Gato_protagonista_PROVISIONAL'])
    result['independent_asset_verified']=True
    result['directly_editable']=instance is None
