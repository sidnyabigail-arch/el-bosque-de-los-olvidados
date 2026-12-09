"""Carpintería, cantería y herrajes seleccionables de la galería del invernadero."""
from pathlib import Path
from math import pi, sin, cos, tau
import bpy
from mathutils import Vector

destino = Path(__file__).resolve().parent
if any((destino/n).exists() for n in ("GaleriaTallada.blend","GaleriaTallada.fbx")):
    raise FileExistsError("Guarda la siguiente versión en una carpeta nueva.")
bpy.ops.wm.read_factory_settings(use_empty=True)
trozos = []

def pieza(nombre):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in trozos:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = trozos[0]
    bpy.ops.object.join()
    ob = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.name = ob.data.name = nombre
    trozos.clear()

def tabla(centro, medidas, bisel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centro)
    ob = bpy.context.object
    ob.dimensions = medidas
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = ob.modifiers.new("Arista trabajada", 'BEVEL')
    mod.width = bisel
    mod.segments = 2
    bpy.ops.object.modifier_apply(modifier=mod.name)
    trozos.append(ob)
    return ob

def tramo(a, b, radio, otro=None, caras=8):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cone_add(vertices=caras, radius1=radio, radius2=radio if otro is None else otro,
        depth=(b-a).length, location=(a+b)/2)
    ob = bpy.context.object
    ob.rotation_euler = (b-a).to_track_quat('Z','Y').to_euler()
    trozos.append(ob)

def cadena(puntos, radio):
    for a,b in zip(puntos,puntos[1:]):
        tramo(a,b,radio)

# La coronación repite el arco ojival de los vidrios. Las hojas dejan ver el altar desde la entrada.
for i in range(-4,5):
    x = .245*i
    alto = 1.46 + .14*(1-abs(i)/4)
    tramo((x,0,.09),(x,0,alto),.017)
    tramo((x,0,alto),(x,0,alto+.052),.038,.008)
    if i in (-4,4):
        tramo((x,0,.04),(x,0,.16),.044,.035)
    if i==4:
        continue
    for lado in (-1,1):
        cx=x+.1225
        pts=[(cx+lado*.11*sin(pi*j/7),0,.72+.52*j/7) for j in range(8)]
        cadena(pts,.012)
for z in (.20,.27,.72,1.26):
    tabla((0,0,z),(2.12,.072,.042 if z==.20 or z==1.26 else .025),.009)
for y in (-.047,.047):
    for j in range(12):
        a=tau*j/12
        b=tau*(j+1)/12
        tramo((.083*cos(a),y,.72+.083*sin(a)),(.083*cos(b),y,.72+.083*sin(b)),.011)
pieza("RejaDeLaHoja")

# Pretiles de mampostería en dos hiladas; tapa acanalada y zócalo saliente.
tabla((0,0,.06),(2.74,.20,.12),.020)
for hilada in range(2):
    bordes = [-1.355,-.51,.35,1.355] if hilada==0 else [-1.355,-.9,-.02,.82,1.355]
    for l,r in zip(bordes,bordes[1:]):
        tabla(((l+r)/2,0,.255+.291*hilada),(r-l-.008,.164,.284),.015)
tabla((0,0,.735),(2.72,.20,.074),.018)
tabla((0,0,.785),(2.74,.205,.03),.008)
pieza("PretilMoldurado")

# Banco de ensayo. La tapa conserva la cota que alcanzan los ojos del gato durante la inspección.
for x in (-.541,.541):
    for y in (-.234,.234):
        tabla((x,y,.215),(.111,.108,.43),.020)
        tabla((x,y,.041),(.139,.14,.077),.015)
for y in (-.248,.248): tabla((0,y,.357),(1.16,.062,.131),.014)
for x in (-.552,.552): tabla((x,0,.349),(.066,.52,.144),.014)
tabla((0,0,.477),(1.30,.641,.082),.023)
tabla((0,0,.525),(1.35,.69,.030),.010)
pieza("BancoDeTopes")

# Atril de sobremesa con pupitre bajo y largueros moldurados.
for x in (-.32,.32):
    tabla((x,0,.181),(.085,.45,.36),.025)
    tabla((x,0,.047),(.13,.57,.072),.016)
tabla((0,0,.19),(.67,.081,.083),.014)
tabla((0,0,.34),(.75,.52,.082),.016)
tabla((0,0,.432),(.79,.56,.144),.025)
tabla((0,0,.528),(.83,.65,.065),.014)
pieza("AtrilDelArchivo")

# Losa encajada: hiladas desplazadas, borde biselado y juntas estrechas.
tabla((0,0,-.129),(7.8,9.2,.098),.008)
for fila in range(12):
    l=-3.9
    cortes=[-3.9] + [x for i in range(10) if -3.89<(x:=-3.9+i*.94+(.47 if fila%2 else .94))<3.89] + [3.9]
    for l,r in zip(cortes,cortes[1:]):
        tabla(((l+r)/2,-4.6+(fila+.5)*(9.2/12),-.041),(r-l-.009,9.2/12-.009,.082),.012)
pieza("SoleraDeLosas")

# Aguja y casquillo: la punta sobresale hacia el relieve elegido.
tramo((0,0,0),(0,0,.035),.052,.043,16)
tramo((0,0,.024),(0,.214,.024),.016,.012,8)
tramo((0,.186,.024),(0,.282,.024),.043,.002,4)
pieza("IndiceDeLaton")

# Las tres marcas terminan juntas hacia la hoja. Son surcos de anchura decreciente.
for i in range(3):
    x=.035*i
    cadena([(x-.016,-.08,.004),(x,-.015,.002),(x+.016,.035,.002),(x+.028,.103-i*.012,.004)],.007-i*.0007)
pieza("SurcosDelOtono")

bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(destino/"GaleriaTallada.blend"))
bpy.ops.export_scene.fbx(filepath=str(destino/"GaleriaTallada.fbx"),object_types={'MESH'},mesh_smooth_type='FACE',
    apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,bake_anim=False)
