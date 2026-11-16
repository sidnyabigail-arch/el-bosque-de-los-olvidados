"""Copia de edición con follaje ligero solo en viewport; render original intacto.

Se ejecuta por MCP sobre uno de los .blend v3 existentes. No modifica la fuente.
"""
import bpy
import hashlib
import json
from array import array
from pathlib import Path
from mathutils import Vector

OUT=Path('/home/usuario/Projects/Game/Art/CorazonBlanco/apertura-segura-v3')
OUT.mkdir(parents=True,exist_ok=True)
source=Path(bpy.data.filepath)
assert source.name in {'arbol-central-asset-v3.blend','corazon-blanco-arbol-v3.blend'}
original_sha=hashlib.sha256(source.read_bytes()).hexdigest()
is_asset=source.name.startswith('arbol-central-asset')
tree=bpy.data.collections['AR_Arbol_Central_Detallado_v3']
root=bpy.data.objects['AR_Origen_y_control']

def mesh_hash(mesh):
    h=hashlib.sha256()
    for seq,attr,code,n in [(mesh.vertices,'co','f',3),(mesh.loops,'vertex_index','i',1),
                            (mesh.polygons,'loop_total','i',1),(mesh.polygons,'material_index','i',1)]:
        values=array(code,[0])*(len(seq)*n);seq.foreach_get(attr,values);h.update(values.tobytes())
    h.update(str([m.name if m else None for m in mesh.materials]).encode())
    return h.hexdigest()

original_hashes={o.name:mesh_hash(o.data) for o in bpy.data.objects if o.type=='MESH'}
original_render_flags={o.name:o.hide_render for o in bpy.data.objects}
original_matrices={o.name:[float(v) for row in o.matrix_world for v in row] for o in bpy.data.objects}

high=bpy.data.collections.new('AR_Follaje_COMPLETO_render_y_edicion_fina')
tree.children.link(high);high.hide_viewport=True;high.hide_render=False
preview=bpy.data.collections.new('AR_Follaje_LIGERO_solo_vista_no_render')
tree.children.link(preview);preview.hide_render=True
proxy_counts={}
for original in list(tree.objects):
    if not original.name.startswith('AR_Hojas_Capa_'):continue
    mesh=original.data
    assert len(mesh.vertices)%14==0 and len(mesh.polygons)%10==0
    vertices=[];faces=[];material_indices=[]
    # Una de cada seis hojas, ampliada ligeramente para representar el volumen.
    for leaf in range(0,len(mesh.vertices)//14,6):
        start=leaf*14;offset=len(vertices)
        coordinates=[mesh.vertices[start+i].co.copy() for i in range(14)]
        center=sum(coordinates,Vector())/14
        vertices.extend(tuple(center+(v-center)*1.55) for v in coordinates)
        for poly in list(mesh.polygons[leaf*10:leaf*10+10]):
            faces.append(tuple(offset+i-start for i in poly.vertices));material_indices.append(poly.material_index)
    new_mesh=bpy.data.meshes.new('VP_'+mesh.name)
    new_mesh.from_pydata(vertices,[],faces)
    for material in mesh.materials:new_mesh.materials.append(material)
    for poly,mi in zip(new_mesh.polygons,material_indices):poly.material_index=mi
    proxy=bpy.data.objects.new('VP_'+original.name,new_mesh);preview.objects.link(proxy)
    proxy.parent=root;proxy.matrix_parent_inverse=original.matrix_parent_inverse.copy()
    proxy.matrix_basis=original.matrix_basis.copy();proxy.hide_render=True
    proxy['Uso']='Representación ligera solo para el visor; el render usa todas las hojas originales.'
    tree.objects.unlink(original);high.objects.link(original)
    proxy_counts[original.name]=len(new_mesh.polygons)//10

flowers=bpy.data.objects.get('AR_Floracion_delicada')
if flowers and flowers.name in tree.objects:
    tree.objects.unlink(flowers);high.objects.link(flowers)

viewport_modifiers=[]
for obj in tree.all_objects:
    for modifier in obj.modifiers:
        if modifier.type=='SUBSURF':
            viewport_modifiers.append({'object':obj.name,'modifier':modifier.name,'render':modifier.show_render})
            modifier.show_viewport=False

for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type!='VIEW_3D':continue
            space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.light='STUDIO';space.shading.show_shadows=False
            space.shading.show_cavity=False;space.shading.show_specular_highlight=False
            space.overlay.show_extras=False
            space.clip_end=300

scene=bpy.data.scenes['Arbol_Central_Detalle_v3'] if is_asset else bpy.data.scenes['CorazonBlanco_Concepto_v1']
bpy.context.window.scene=scene
layout=bpy.data.workspaces.get('Layout')
if layout:bpy.context.window.workspace=layout
bpy.context.window.scene=scene
bpy.context.view_layer.update()
camera=bpy.data.objects['AR_Camara_arbol_completo'] if is_asset else scene.camera
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        region=area.spaces.active.region_3d
        if is_asset:
            region.view_perspective='ORTHO';region.view_location=(0,0,6.3)
            region.view_distance=27;region.view_rotation=camera.rotation_euler.to_quaternion()
        else:region.view_perspective='CAMERA'

after={name:mesh_hash(bpy.data.objects[name].data) for name in original_hashes}
assert after==original_hashes,'Se modificó una malla original'
assert all(bpy.data.objects[name].hide_render==value for name,value in original_render_flags.items())
assert all([float(v) for row in bpy.data.objects[name].matrix_world for v in row]==value for name,value in original_matrices.items())
name='arbol-central-v3-ABRIR.blend' if is_asset else 'santuario-v3-ABRIR.blend'
target=OUT/name
if target.exists():raise FileExistsError('La copia ya existe; usar una versión nueva para conservar ediciones manuales: '+str(target))
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=False)
assert hashlib.sha256(source.read_bytes()).hexdigest()==original_sha
result={'source':str(source),'source_sha256':original_sha,'file':str(target),'compressed':False,
        'original_mesh_hashes':original_hashes,'original_render_flags':original_render_flags,
        'original_matrices':original_matrices,'original_meshes_preserved':True,
        'proxy_leaves':sum(proxy_counts.values()),'proxy_counts':proxy_counts,
        'viewport_subdivision_disabled':viewport_modifiers,
        'full_foliage_collection':high.name,'preview_foliage_collection':preview.name}
(OUT/('asset-manifest.json' if is_asset else 'santuario-manifest.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2))
result={k:v for k,v in result.items() if k not in {'original_mesh_hashes','original_render_flags','original_matrices'}}
