"""Esculpe el desprendimiento de la Irrupción en Blender y exporta sus cuatro poses a Unity.

Ejecutar con blender -b -P Art/scripts/conservador_desprendimiento.py.
"""
from math import cos, pi, radians, sin
from pathlib import Path
import random

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "Art/Personajes/conservador/vfx/irrupcion"
FBX = ROOT / "ElBosque/Assets/_Project/Art/Models/ConservadorVfx/DesprendimientoIrrupcion.fbx"
rng = random.Random(1138)
POSES = ("Basis", "Estallar", "Caer", "Rebote", "Asentar")
coords = {nombre: [] for nombre in POSES}
caras = []
materiales = []

def superficie(nombres, puntos):
    """Añade las caras de una pieza y aplica sus cinco transformaciones vértice a vértice."""
    inicio = len(coords["Basis"])
    for nombre, posiciones in zip(POSES, puntos):
        coords[nombre].extend(posiciones)
    for poligono, material in nombres:
        caras.append(tuple(inicio + idx for idx in poligono))
        materiales.append(material)

def rotar(z):
    return Matrix.Rotation(z, 3, "Z")

def placa(angulo, bisagra, largo, ancho, espesor, abrir, asentar):
    # El eje de giro está sobre el borde externo. La punta astillada encara la boca.
    contorno = [(0.03,-.63),(.19,-1),(.75,-.94),(.87,-.61),(1,-.50),
                (.90,-.12),(1.13,.13),(.86,.24),(.98,.65),(.78,.88),(.29,1),(0,.68)]
    # Cada pieza pierde esquinas distintas al abrirse. Conservamos una arista
    # exterior recta, que revela el adoquín original cuando vuelven a asentarse.
    if abrir < radians(55):
        contorno[3:9] = [(.84,-.72),(.79,-.36),(1.04,-.21),(.97,.22),
                          (.88,.41),(.72,.70)]
    if abrir < radians(45):
        contorno[3:9] = [(.94,-.77),(1.03,-.46),(.85,-.33),(.91,.08),
                          (.75,.28),(.70,.70)]
    # El contorno se recorre en sentido antihorario visto desde arriba.
    centro = Vector((.21 * largo,0,0))
    puntos = []
    for piso in range(4):
        for i,(x,y) in enumerate(contorno):
            xy = Vector((x*largo,y*ancho,0))
            if piso == 0:
                xy = centro.lerp(xy,.81)
                h = -espesor
            elif piso == 1:
                xy = centro.lerp(xy,rng.uniform(.95,1.04))
                h = -espesor*rng.uniform(.38,.53)
            elif piso == 2:
                h = -espesor*rng.uniform(.06,.16)
            else:
                xy = centro.lerp(xy,rng.uniform(.84,.91))
                h = .008*sin(i*1.62) + .01*x
            puntos.append(Vector((xy.x,xy.y,h)))
    n = len(contorno)
    lados = [(tuple(range(n-1,-1,-1)), "Pared")]
    for piso in range(3):
        for i in range(n):
            j=(i+1)%n
            a,b,c,d = piso*n+i,piso*n+j,(piso+1)*n+j,(piso+1)*n+i
            if piso == 0:
                lados.extend([((a,b,d),"Pared"),((b,c,d),"Quiebre" if i%3==1 else "Pared")])
            elif piso == 1:
                lados.extend([((a,b,c),"Quiebre"),((a,c,d),"Pared" if i%3==0 else "Quiebre")])
            else:
                lados.append(((a,b,c,d),"Roca" if i%4 else "Quiebre"))
    # Dos caras superiores se encuentran en una fractura de anchura irregular.
    # Su guía arranca en el borde arrancado y se extingue en el borde de bisagra.
    cabeza=3*n
    ini=cabeza+6
    fin=cabeza+11
    puntos_fisura=[]
    faceta_a=[]
    faceta_b=[]
    for k,t in enumerate((.21,.43,.67,.83)):
        v=puntos[ini].lerp(puntos[fin],t)
        v.y+=ancho*(.08,-.13,.09,.06)[k]
        ancho_junta=(.012,.009,.005,.002)[k]
        faceta_a.append(len(puntos))
        puntos.extend([v+Vector((0,-ancho_junta,.002)),v-Vector((0,0,.011)),
                       v+Vector((0,ancho_junta,.002))])
        puntos_fisura.append(len(puntos)-2)
        faceta_b.append(len(puntos)-1)
    # La cara que recorre el contorno bajo (Y-) comparte el labio negativo.
    lados.append((tuple(list(range(cabeza,ini+1))+faceta_a+[fin]),"Roca"))
    lados.append((tuple(list(range(ini,fin+1))+list(reversed(faceta_b))),"Roca"))
    a=[ini]+faceta_a+[fin]
    b=[ini]+puntos_fisura+[fin]
    c=[ini]+faceta_b+[fin]
    for i in range(len(a)-1):
        for lado,slot in ((a,"Quiebre"),(c,"Pared")):
            ids=tuple(dict.fromkeys((lado[i],lado[i+1],b[i+1],b[i])))
            if len(ids)>=3:
                normal=(puntos[ids[1]]-puntos[ids[0]]).cross(puntos[ids[2]]-puntos[ids[0]])
                lados.append((ids if normal.z>0 else ids[::-1],slot))

    # Una sola junta de savia queda atrapada en la fractura de la cara interior.
    # Discurre alrededor de dos esquirlas. La placa conserva su cara fría de piedra.
    anterior = None
    for i in range(3,9):
        a, b = puntos[n+i], puntos[2*n+i]
        bajo = a.lerp(b,.40+.10*sin(i*1.73))
        alto = bajo + Vector((0,0,espesor*.085))
        afuera = (Vector((a.x,a.y,0))-centro).normalized()*.0025
        j=len(puntos)
        puntos.extend((bajo+afuera,alto+afuera))
        if anterior is not None:
            lados.append(((anterior,j,j+1,anterior+1),"Savia"))
        anterior=j

    u=Vector((cos(angulo),sin(angulo),0))
    giro=rotar(angulo+pi)
    estados=[]
    # Posición enterrada, tope de palanca, golpe contra piedra, rebote y derrumbe apoyado.
    for giro_local, corrimiento, altura in ((0,-.10,-.035),(abrir,0,.025),
             (asentar-.17,.046,.012),(asentar+.16,.049,.034),(asentar,.061,.010)):
        base = (bisagra+corrimiento)*u + Vector((0,0,altura))
        bisel = Matrix.Rotation(-giro_local,3,"Y")
        estados.append([base+giro@bisel@p for p in puntos])
    superficie(lados, estados)

def esquirla():
    n=rng.choice((4,5,6))
    silueta=[]
    for i in range(n):
        a=2*pi*(i+rng.uniform(-.11,.11))/n
        r=rng.uniform(.78,1.18)
        silueta.append(Vector((cos(a)*r,sin(a)*r*.73,0)))
    puntos=[]
    for r,h in ((.60,-.40),(1,.04),(.76,.39)):
        puntos.extend(Vector((p.x*r+.1*h,p.y*r,h-p.x*.13+rng.uniform(-.05,.05))) for p in silueta)
    lados=[(tuple(range(n-1,-1,-1)),"Pared"),(tuple(range(2*n,3*n)),"Quiebre")]
    for piso in range(2):
        for j in range(n):
            k=(j+1)%n
            a=piso*n
            lados.append(((a+j,a+k,a+n+k,a+n+j),"Pared" if piso==0 else "Quiebre"))
    return puntos,lados

def chispa():
    p=[Vector(v) for v in [(0,0,-1.5),(.22,0,-.2),(0,.26,-.1),(-.23,0,-.25),(0,-.22,-.2),(.13,-.13,1.1)]]
    caras=[]
    for j in range(1,5):
        k=j%4+1
        caras.extend([((0,k,j),"Savia"),((j,k,5),"Savia")])
    return p,caras

def proyectil(i, es_luz):
    puntos,poligonos = chispa() if es_luz else esquirla()
    a=i*2.39996+rng.uniform(-.15,.15)
    u=Vector((cos(a),sin(a),0))
    radio=rng.uniform(.050,.076) if es_luz else rng.uniform(.050,.109)
    alcance=rng.uniform(.38,.53)
    alto=rng.uniform(.40,.61) if es_luz else rng.uniform(.21,.50)
    giro=Euler((rng.uniform(-1,1),rng.uniform(-.9,.9),a))
    estados=[]
    for etapa,(r,h,escala) in enumerate([(.10,-.035,.1),(.29,alto,1),(alcance,0,1),
              (alcance+.03,rng.uniform(.035,.098),.56 if es_luz else 1),
              (alcance+.04,0,.01 if es_luz else 1)]):
        matriz=Euler((giro.x+etapa*.64,giro.y-etapa*.31,a+etapa*.34)).to_matrix()
        local=[matriz@v*(radio*escala) for v in puntos]
        if etapa in (2,4):
            h=(-.021 if es_luz else -.008)-min(v.z for v in local)
        centro=u*r+Vector((0,0,h))
        estados.append([centro+v for v in local])
    superficie(poligonos,estados)

# Dos mitades arrancadas de una junta y una esquina más baja sobre la cara opuesta.
placa(radians(16),.42,.35,.151,.107,radians(62),radians(23))
placa(radians(178),.43,.305,.169,.111,radians(51),radians(16))
placa(radians(272),.36,.265,.106,.089,radians(42),radians(14))
for i in range(12):
    proyectil(i,i>=8)

bpy.ops.wm.read_factory_settings(use_empty=True)
malla=bpy.data.meshes.new("DesprendimientoIrrupcion")
malla.from_pydata(coords["Basis"],[],caras)
slots=("Quiebre","Savia","Roca","Pared")
for nombre,color in zip(slots,[(.34,.25,.25,1),(1,.38,.036,1),(.40,.36,.38,1),(.148,.106,.138,1)]):
    mat=bpy.data.materials.new(nombre)
    mat.diffuse_color=color
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=color
    bsdf.inputs["Roughness"].default_value=.88
    if nombre=="Savia":
        bsdf.inputs["Emission Color"].default_value=(1,.26,.028,1)
        bsdf.inputs["Emission Strength"].default_value=2.0
    malla.materials.append(mat)
for pol,mat in zip(malla.polygons,materiales):
    pol.material_index=slots.index(mat)
malla.update()
obj=bpy.data.objects.new("DesprendimientoIrrupcion",malla)
bpy.context.collection.objects.link(obj)
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
obj.shape_key_add(name="Basis")
for nombre in POSES[1:]:
    clave=obj.shape_key_add(name=nombre)
    for vert,co in zip(clave.data,coords[nombre]):
        vert.co=co
    clave.value=0.0
FBX.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.fbx(filepath=str(FBX),object_types={"MESH"},use_selection=True,
    use_mesh_modifiers=False,mesh_smooth_type="FACE",axis_forward="-Z",axis_up="Y",
    bake_space_transform=True,apply_scale_options="FBX_SCALE_ALL",bake_anim=False,path_mode="STRIP")
for i,nombre in enumerate(POSES[1:]):
    clave=malla.shape_keys.key_blocks[nombre]
    for cuadro,peso in ((1,0),(5,int(i==0)),(11,int(i==1)),(14,int(i==2)),
                         (18,int(i==3)),(60,int(i==3)),(75,0)):
        clave.value=peso
        clave.keyframe_insert(data_path="value",frame=cuadro)
esc=bpy.context.scene
esc.frame_end=75
esc.render.fps=30
esc.frame_set(5)
for pantalla in bpy.data.screens:
    for area in pantalla.areas:
        if area.type=="VIEW_3D":
            vista=area.spaces.active
            vista.region_3d.view_distance=1.75
            vista.region_3d.view_location=(0,0,.16)
            vista.shading.color_type="MATERIAL"
ART.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ART/"desprendimiento-irrupcion-v2.blend"),compress=True)
malla.calc_loop_triangles()
print(f"Desprendimiento esculpido: {len(malla.vertices)} vértices, {len(malla.loop_triangles)} triángulos.")
