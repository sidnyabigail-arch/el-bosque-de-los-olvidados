"""Cielorraso del taller. Blender --background --python techo_nara.py -- RUTA_REPO RUTA_SALIDA."""
import json
import sys
from pathlib import Path

import bpy

repo, salida = [Path(x).resolve() for x in sys.argv[sys.argv.index('--') + 1:]]
sys.path.insert(0, str(repo/'Art/scripts'))
from kit_formas import MATERIALS, piece

pal = {
    'NaraNogal': (.14,.067,.045), 'NaraAbedul': (.42,.23,.12),
    'NaraAvena': (.76,.63,.42), 'PactoCaliza': (.39,.418,.415),
    'PactoBronce': (.445,.244,.091), 'NaraPetroleo': (.055,.198,.208)
}
nogal, abedul, avena, piedra, bronce, esmalte = pal
MATERIALS.update(pal)
p=piece('TechoArtesonadoDeNara')
# Tres faldones interiores forman un único volumen cerrado; la cumbrera plana lleva casetones.
def altura(z):
    return 3.79-max(abs(z)-1.44,0)*.49

def prisma(perfil, avance, material):
    """Extrusión prismática de un polígono en coordenadas Unity."""
    n=len(perfil)
    verts=perfil+[(x+avance[0],y+avance[1],z+avance[2]) for x,y,z in perfil]
    caras=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    caras.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    p.mesh(verts,caras,material)

def banda(x0,x1,z0,z1,rebaje,grueso,mat):
    prisma([(x0,altura(z0)-rebaje,z0),(x1,altura(z0)-rebaje,z0),
            (x1,altura(z1)-rebaje,z1),(x0,altura(z1)-rebaje,z1)],(0,grueso,0),mat)

for a,b in ((-3.05,-1.44),(-1.44,1.44),(1.44,3.05)):
    banda(-4.03,4.03,a,b,0,.12,abedul)
# Tablazón en relieve muy bajo; los cantos de las bandas ocultan las uniones.
for z0,z1 in ((-3.05,-1.44),(-1.44,1.44),(1.44,3.05)):
    for j in range(1,6):
        z=z0+(z1-z0)*j/6
        banda(-4.02,4.02,z-.006,z+.006,.006,.008,nogal)
for x in (-3.93,-2,0,2,3.93):
    for a,b in ((-3.05,-1.44),(-1.44,1.44),(1.44,3.05)):
        banda(x-.084,x+.084,a,b,.126,.128,nogal)
        banda(x-.049,x+.049,a,b,.135,.012,abedul)
    for s in (-1,1):
        # Ménsula escalonada bajo la viga; la parte inferior queda sobre frisos y vitrales.
        perfil=[(x-.103,2.78,s*2.975),(x-.103,2.78,s*2.92),
                (x-.103,2.86,s*2.91),(x-.103,2.91,s*2.8),
                (x-.103,2.97,s*2.72),(x-.103,3.11,s*2.61),
                (x-.103,altura(2.61)-.12,s*2.61),(x-.103,altura(2.975)-.12,s*2.975)]
        prisma(perfil,(.206,0,0),piedra)
for z in (-2.93,-1.44,0,1.44,2.93):
    banda(-4.02,4.02,z-.055,z+.055,.076,.08,nogal)
for x in (-3,-1,1,3):
    for z in (-.72,.72):
        # Bisel del panel central y flor de cuatro husos tallada en dos tintas.
        for s in (-1,1):
            banda(x-.78,x+.78,z+s*.52-.014,z+s*.52+.014,.025,.03,avena)
            banda(x+s*.78-.014,x+s*.78+.014,z-.52,z+.52,.025,.03,avena)
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            y=altura(z)-.027
            pts=[(x+dx*t-dz*w,y,z+dz*t+dx*w) for t,w in ((.04,0),(.14,.038),(.27,0),(.14,-.038))]
            prisma(pts,(0,.03,0),esmalte)
        p.lathe([(.046,-.032),(.055,-.018),(.054,.002)],bronce,(x,altura(z),z),segments=8)
# Tímpanos sobre la cantería, incluidas las dos aperturas de entrada.
for x in (-4.01,3.95):
    for a,b in ((-3.05,-1.44),(-1.44,-1.05),(-1.05,1.05),(1.05,1.44),(1.44,3.05)):
        base=2.909 if x>0 and abs(a)<=1.05 and abs(b)<=1.05 else 3.005
        prisma([(x,base,a),(x,base,b),(x,altura(b)+.02,b),(x,altura(a)+.02,a)],(.06,0,0),abedul)
    for z in (-1.44,0,1.44):
        base=2.94 if x>0 and z==0 else 3.04
        xx=x+(.058 if x<0 else -.025)
        prisma([(xx,base,z-.035),(xx,base,z+.035),(xx,altura(z),z+.035),(xx,altura(z),z-.035)],(.04,0,0),nogal)
# Cierra el remate del arco sur de entrada en los cuatro metros libres de muro.
prisma([(-2.03,2.912,-3.035),(2.03,2.912,-3.035),(2.03,3.04,-3.035),(-2.03,3.04,-3.035)],(0,0,.065),piedra)

bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
mesh=bpy.data.meshes.new(p.name);p.bm.to_mesh(mesh);p.bm.free()
for nombre in p.mats:
    m=bpy.data.materials.new(nombre);m.diffuse_color=(*pal[nombre],1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*pal[nombre],1)
    bs.inputs['Roughness'].default_value=.78;mesh.materials.append(m)
mesh.update();mesh.calc_loop_triangles()
obj=bpy.data.objects.new(p.name,mesh);bpy.context.scene.collection.objects.link(obj)
obj.select_set(True);bpy.context.view_layer.objects.active=obj
salida.mkdir(exist_ok=True,parents=True)
bpy.ops.export_scene.fbx(filepath=str(salida/'TechoNara_v1.fbx'),use_selection=True,object_types={'MESH'},
    axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,bake_anim=False)
bpy.ops.wm.save_as_mainfile(filepath=str(salida/'TechoNara_v1.blend'))
(salida/'montaje.json').write_text(json.dumps(dict(malla=p.name,posicion=[0,0,0],giro=0,escala=[1,1,1],
    triangulos=len(mesh.loop_triangles),materiales=p.mats,paleta_lineal=pal),indent=2))
