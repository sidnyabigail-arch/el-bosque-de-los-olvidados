"""Abre las raíces de las estelas existentes y talla los tres signos. Ejecutar desde la raíz con Blender -b -P."""
import bpy
import math
from pathlib import Path
from mathutils import Vector

carpeta = Path(__file__).resolve().parent
origen = carpeta.parents[1] / 'fbx/Jardin_Estatuas.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(origen))
raices = bpy.data.objects['Estela_Raices']
for objeto in list(bpy.context.scene.objects):
    if objeto != raices:
        bpy.data.objects.remove(objeto, do_unlink=True)
raices.name = raices.data.name = 'RaicesApartables'
raices.location = (0, 0, 0)
raices.shape_key_add(name='Enredadas')
abiertas = raices.shape_key_add(name='Apartadas')
# Cada tallo gira como una sola hebra. La base tendida y las raicillas del suelo quedan ancladas.
vecinos = [[] for _ in raices.data.vertices]
for lado in raices.data.edges:
    a, b = lado.vertices
    vecinos[a].append(b)
    vecinos[b].append(a)
resto = set(range(len(vecinos)))
while resto:
    grupo = [resto.pop()]
    for i in grupo:
        for j in vecinos[i]:
            if j in resto:
                resto.remove(j)
                grupo.append(j)
    pie = min(grupo, key=lambda i: raices.data.vertices[i].co.z)
    sentido = 1 if raices.data.vertices[pie].co.x >= 0 else -1
    for i in grupo:
        x,y,z = raices.data.vertices[i].co
        if z > .06:
            continue
        t = min(1, max(0, (y - .08)/.80))
        peso = t*t*(3-2*t)
        abiertas.data[i].co = (x + sentido*.49*peso, y-.28*peso, z-.038*peso)

def xyz(x,y,z):
    return (-x,-z,y)

def emblema(nombre, figuras):
    vertices, caras = [], []
    for contorno in figuras:
        # Contracara de bronce y bisel: planos claramente distinguibles en luz rasante.
        base = len(vertices)
        cx = sum(p[0] for p in contorno)/len(contorno)
        cy = sum(p[1] for p in contorno)/len(contorno)
        for escala, profundidad in [(1,0),(.89,-.023)]:
            for x,y in contorno:
                vertices.append(xyz(cx+(x-cx)*escala,cy+(y-cy)*escala,profundidad))
        n=len(contorno)
        caras.append(tuple(base+n+i for i in reversed(range(n))))
        for i in range(n):
            j=(i+1)%n
            caras.append((base+i,base+j,base+n+j,base+n+i))
    mesh=bpy.data.meshes.new(nombre)
    mesh.from_pydata(vertices,[],caras)
    mesh.update()
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    objeto=bpy.data.objects.new(nombre,mesh)
    bpy.context.collection.objects.link(objeto)

def disco(cx,cy,radio,n=16):
    return [(cx+radio*math.cos(i*2*math.pi/n),cy+radio*math.sin(i*2*math.pi/n)) for i in range(n)]
def rotar(p,a):
    x,y=p
    return (x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a))
petalo=[(0,.038),(.048,.085),(.064,.148),(.031,.203),(0,.225),(-.034,.19),(-.059,.139),(-.043,.076)]
emblema('Corola', [disco(0,0,.047)] + [[rotar(p, i*2*math.pi/5) for p in petalo] for i in range(5)])
gota=[(0,.11),(.032,.041),(.056,-.012),(.042,-.058),(0,-.079),(-.04,-.061),(-.056,-.016),(-.036,.039)]
emblema('Gotas',[[(x+dx,y+dy) for x,y in gota] for dx,dy in [(-.135,-.030),(0,.064),(.135,-.030)]])
sol=[(.122*math.cos(i*math.pi/16),.122*math.sin(i*math.pi/16)-.047) for i in range(17)]
rayos=[(.114,-.016),(.194,-.016),(.194,.016),(.114,.016)]
emblema('Atardecer',[sol,[(-.211,-.080),(.211,-.080),(.211,-.107),(-.211,-.107)]] +
        [[(x,y-.022) for x,y in (rotar(p,t*math.pi/8) for p in rayos)] for t in (1,3,5,7)])

for i,nombre in enumerate(('Corola','Gotas','Atardecer')):
    bpy.data.objects[nombre].location=(2+i,0,1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(carpeta/'Soportes.blend'))
# El constructor de Unity reutiliza la malla sin la rotación del objeto FBX.
# Hornear la orientación heredada también en la forma apartada mantiene el eje de la estela original.
raices.data.transform(raices.rotation_euler.to_matrix().to_4x4(), shape_keys=True)
raices.rotation_euler = (0, 0, 0)
bpy.ops.export_scene.fbx(filepath=str(carpeta/'SignosYRaices.fbx'),object_types={'MESH'},mesh_smooth_type='FACE',
                         apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,
                         use_mesh_modifiers=False,bake_anim=False)
