"""Audita sin guardar escenas. Desde la raíz: blender -b -t 2 -P Art/Valdara/biblioteca/revision/comprobar_kit.py."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import re
import bpy
from mathutils import Vector, kdtree

repo = Path(__file__).resolve().parents[4]
art = repo/'Art/Valdara/biblioteca'
unity = repo/'ElBosque/Assets/_Project/Art'
models = unity/'Models'
interior = models/'Biblioteca/Interior'
furniture = models/'Biblioteca/Mobiliario'

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def scene_data(path):
    if path.suffix == '.blend':
        bpy.ops.wm.open_mainfile(filepath=str(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
    result={}
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH': continue
        mesh=ob.data; basis=ob.matrix_world.to_3x3()
        verts=[basis @ v.co for v in mesh.vertices]
        # Posiciones comparables aun cuando Blender o el FBX ordenen vértices e índices de otro modo.
        areas=defaultdict(float); tris=0; degenerate=0; uv=[]; missing=0
        for f in mesh.polygons:
            tris+=len(f.vertices)-2
            slot=mesh.materials[f.material_index] if f.material_index<len(mesh.materials) else None
            if slot is None: missing+=1; continue
            areas[slot.name]+=f.area
            if f.area<1.e-11: degenerate+=1
        if mesh.uv_layers.active:
            uv=[Vector((st.uv.x,st.uv.y,0)) for st in mesh.uv_layers.active.data]
        result[ob.name]=(tuple(ob.matrix_world.translation),verts,tris,areas,degenerate,missing,uv)
    return result

def max_error(a,b):
    if not a: return 0 if not b else float('inf')
    def direction(src,dst):
        tree=kdtree.KDTree(len(dst))
        for i,p in enumerate(dst): tree.insert(p,i)
        tree.balance()
        return max(tree.find(p)[2] for p in src)
    return max(direction(a,b),direction(b,a))

def verify(source,fbx,selected=None):
    a=scene_data(source); b=scene_data(fbx); names=selected or set(a)
    assert set(b)==set(names), (source, set(names)^set(b))
    tris=0; pos=0.; eps_uv=0.; max_area=0.; degenerates=0
    for name in names:
        _,v1,n1,ar1,d1,m1,uv1=a[name];_,v2,n2,ar2,d2,m2,uv2=b[name]
        assert n1 == n2 and not (m1 or m2), (name, n1, n2, m1, m2)
        assert not (d1 or d2), (name, 'caras con área nula', d1, d2)
        assert set(ar1) == set(ar2), (name, set(ar1) ^ set(ar2))
        # Al centrar la galería del .blend los tres muebles cambian de lugar para exportarse.
        if selected is None:
            assert (Vector(a[name][0])-Vector(b[name][0])).length<.001,(name,a[name][0],b[name][0])
        assert bool(uv1) == bool(uv2), f'Sin UV en {name}'
        e=max_error(v1,v2); tex=max_error(uv1,uv2) if uv1 else 0.
        area=max(abs(ar1[k]-ar2[k])/max(ar1[k],.00001) for k in ar1)
        assert e<.0006 and tex<.0004 and area<.006, (name,e,tex,area)
        pos=max(pos,e);eps_uv=max(eps_uv,tex);max_area=max(max_area,area);degenerates+=d2;tris+=n2
    print(f'KIT {fbx.name}: {len(names)} mallas, {tris} triángulos, diferencia geométrica máx. {pos:.8f} m; UV {eps_uv:.8f}; área por material {100*max_area:.6f} %; caras con área < 1e-11 m² {degenerates}.',flush=True)

def textures(source,destination):
    src=list(source.glob('*.png'))
    for p in src: assert digest(p)==digest(destination/p.name),str(p)
    return len(src)

verify(art/'exterior/acceso_biblioteca_v2.blend',models/'AccesoBiblioteca.fbx')
verify(art/'interior/TroncoHueco_v2.blend',interior/'TroncoHueco.fbx')
verify(art/'interior/Escabel_v3.blend',furniture/'Escabel.fbx')
verify(art/'interior/Ornamentos_v1.blend',interior/'Ornamentos.fbx')
for name in ('Armario','Archivo','MesaCotejo'):
    verify(art/'mobiliario-v1/MobiliarioBiblioteca-v2.blend',furniture/(name+'.fbx'),{name})
for a,b in ((art/'exterior/AccesoBiblioteca.fbx',models/'AccesoBiblioteca.fbx'),
            (art/'interior/TroncoHueco_v2.fbx',interior/'TroncoHueco.fbx'),
            (art/'interior/Escabel.fbx',furniture/'Escabel.fbx'),
            (art/'interior/Ornamentos.fbx',interior/'Ornamentos.fbx')):
    assert digest(a)==digest(b), str(a)
    print('BINARIO',b.name,digest(b),flush=True)
t=textures(art/'exterior',unity/'Textures/BibliotecaExterior')
t+=textures(art/'interior/texturas',interior)
atlas=art/'mobiliario-v1/texturas/BiblioMobiliario.png'
assert digest(atlas)==digest(furniture/atlas.name)
print('TEXTURAS',t+1,'PNG de uso en Unity idénticos a la fuente.',flush=True)

# La malla del tronco en Valdara lleva el vidrio en el slot que conserva el ciclo de día.
# Sus índices provienen del mismo FBX y se reordenan al hacer Apply.
scene=(repo/'ElBosque/Assets/_Project/Scenes/Valdara.unity').read_text()
clone=(repo/'ElBosque/Assets/_Project/Materials/BibliotecaExterior/Tronco con vidrio.asset').read_text()
counts=[int(n) for n in re.findall(r'^    indexCount: (\d+)$',clone,re.M)]
trunk=scene_data(models/'AccesoBiblioteca.fbx')['Biblioteca_Arbol_Tronco']
assert sum(counts)==trunk[2]*3 and counts[8]>0,(counts,trunk[2])
guid=lambda path: re.search(r'^guid: (\w+)$',Path(str(path)+'.meta').read_text(),re.M)[1]
mesh_path=repo/'ElBosque/Assets/_Project/Materials/BibliotecaExterior/Tronco con vidrio.asset'
assert 'guid: '+guid(mesh_path) in scene
used_fbx=[models/'AccesoBiblioteca.fbx',interior/'TroncoHueco.fbx',interior/'Ornamentos.fbx',*[furniture/(k+'.fbx') for k in ['Escabel','Armario','Archivo','MesaCotejo']]]
assert all('guid: '+guid(fbx) in scene for fbx in used_fbx)
names={};trs={};mf={};mesh_colliders={};colliders=set()
for block in re.split(r'^--- !u!',scene,flags=re.M)[1:]:
    first=block.split('\n',1)[0].split()
    tag,key=first[0],first[1][1:]
    if tag=='1':
        name=re.search(r'^  m_Name: (.*)$',block,re.M)
        if name: names[key]=name[1]
    elif tag=='4' and 'm_Father:' in block:
        trs[key]=tuple(re.search('m_'+field+r': \{fileID: (\d+)',block)[1] for field in ('GameObject','Father'))
    elif tag in ('64','65','135','136','143','146'):
        who=re.search(r'm_GameObject: \{fileID: (\d+)',block)
        if who:
            colliders.add(who[1])
            if tag=='64':
                mesh=re.search(r'm_Mesh: \{fileID: ([^}]+)\}', block)
                if mesh: mesh_colliders[who[1]]=mesh[1]
    elif tag=='33':
        who=re.search(r'm_GameObject: \{fileID: (\d+)',block)
        mesh=re.search(r'm_Mesh: \{fileID: ([^}]+)\}',block)
        if who and mesh: mf[who[1]]=mesh[1]
root=next(t for t,(go,_) in trs.items() if names.get(go)=='Biblioteca de Lira')
nodes={}; node_go={}
for trs_id,(go,pa) in trs.items():
    path=[];i=trs_id
    while i in trs and i!=root:
        g,i=trs[i];path.append(names.get(g,''))
    if i==root:
        address='/'.join(reversed(path))
        nodes[address]=mf.get(go,'')
        node_go[address]=go
a=scene_data(models/'AccesoBiblioteca.fbx')
for n in a:
    path={'Hoja_Izquierda':'Umbral de entrada/Puerta izquierda','Hoja_Derecha':'Umbral de entrada/Puerta derecha',
          'Biblioteca_Arbol_Tronco':'Tronco/Biblioteca_Arbol_Tronco'}.get(n,'Tronco/Acceso de lectura/'+n)
    assert nodes.get(path) and nodes[path]!='0', path
    expected=guid(mesh_path) if n=='Biblioteca_Arbol_Tronco' else guid(models/'AccesoBiblioteca.fbx')
    assert expected in nodes[path], (path,nodes[path])
shoulder='Tronco/Acceso de lectura/FaldaDelPuente'
assert mesh_colliders[node_go[shoulder]]==nodes[shoulder]
for address,go in node_go.items():
    if address.split('/')[-1].startswith(('FollajeAdherido_', 'ColaDeGlicina_')):
        assert go not in colliders, address
def primitive(line):
    return any(line.startswith(i+', guid: 0000000000000000e000000000000000') for i in ['10202','10206','10208'])
outside=sum(primitive(i) for i in mf.values()); subtree=sum(primitive(i) for i in nodes.values())
print(f'ESCENA {len(used_fbx)}/{len(used_fbx)} FBX de la intervención referenciados, {len(a)}/{len(a)} MeshFilter exteriores propios, '
      f'{trunk[2]} triángulos en la copia del fuste y el slot 8 con {counts[8]//3} triángulos de vidrio. '
      f'Primitivas de Unity con MeshFilter en la escena: {outside}, en la biblioteca y sala: {subtree}.',flush=True)
