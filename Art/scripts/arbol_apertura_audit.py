"""Comprueba la copia reabierta: originales intactos y LOD solo en viewport."""
import bpy,hashlib,json
from array import array
from pathlib import Path

folder=Path('/home/usuario/Projects/Game/Art/CorazonBlanco/apertura-segura-v3')
is_asset=Path(bpy.data.filepath).name.startswith('arbol-central')
manifest=json.loads((folder/('asset-manifest.json' if is_asset else 'santuario-manifest.json')).read_text())

def mesh_hash(mesh):
    h=hashlib.sha256()
    for seq,attr,code,n in [(mesh.vertices,'co','f',3),(mesh.loops,'vertex_index','i',1),
                            (mesh.polygons,'loop_total','i',1),(mesh.polygons,'material_index','i',1)]:
        values=array(code,[0])*(len(seq)*n);seq.foreach_get(attr,values);h.update(values.tobytes())
    h.update(str([m.name if m else None for m in mesh.materials]).encode())
    return h.hexdigest()

observed={name:mesh_hash(bpy.data.objects[name].data) for name in manifest['original_mesh_hashes']}
assert observed==manifest['original_mesh_hashes'],str(['mesh mismatch',*[name for name in observed if observed[name]!=manifest['original_mesh_hashes'][name]]])
assert all(bpy.data.objects[name].hide_render==value for name,value in manifest['original_render_flags'].items()),'Changed render flag'
# Blender no evalúa matrix_world de objetos excluidos del visor al reabrir.
# Evaluarlos temporalmente comprueba la transformación efectiva de render.
full=bpy.data.collections[manifest['full_foliage_collection']]
full_visibility=full.hide_viewport
full.hide_viewport=False;bpy.context.view_layer.update()
matrix_mismatches=[name for name,value in manifest['original_matrices'].items() if [float(v) for row in bpy.data.objects[name].matrix_world for v in row]!=value]
full.hide_viewport=full_visibility;bpy.context.view_layer.update()
assert not matrix_mismatches,'Changed matrices: '+str(matrix_mismatches)
preview=bpy.data.collections[manifest['preview_foliage_collection']]
assert full.hide_viewport and not full.hide_render,'Full collection visibility'
assert preview.hide_render and not preview.hide_viewport,'Proxy collection visibility'
assert all(o.hide_render for o in preview.objects),'Proxy render flags'
full_leaves=sum(len(o.data.vertices)//14 for o in full.objects if o.name.startswith('AR_Hojas_Capa_'))
proxy_leaves=sum(len(o.data.vertices)//14 for o in preview.objects)
assert full_leaves==259340 and proxy_leaves==43224,'Leaf count'
assert all(not m.show_viewport and m.show_render for o in bpy.data.objects for m in o.modifiers if m.type=='SUBSURF'),'Subdivision flags'
assert all(sp.shading.type=='SOLID' for s in bpy.data.screens for a in s.areas for sp in a.spaces if sp.type=='VIEW_3D'),'Viewport shading'
source=Path(manifest['source'])
assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['source_sha256'],'Source file SHA256'
result={'file':bpy.data.filepath,'source_preserved':True,'original_meshes_verified':len(observed),
        'transforms_preserved':True,'render_flags_preserved':True,
        'full_render_leaves':full_leaves,'viewport_leaves':proxy_leaves,
        'preview_excluded_from_render':True,'solid_viewports':True,'render_subdivision_preserved':True}
