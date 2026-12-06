"""Esculpe y exporta la cárcel del Conservador. Ejecutar con Blender en segundo plano."""
import math
import os
import random
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "Art/Personajes/conservador/vfx/cerco"
MODELOS = RAIZ / "ElBosque/Assets/_Project/Art/Models/ConservadorVfx"
FBX = MODELOS / "Resources/Conservador/CarcelDeRaices.fbx"
FUENTE.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
azar = random.Random(81)
TAU = 2 * math.pi
MATERIALES = ("MedulaUmbria", "CortezaOcre", "CrestaMarfil", "VenaDeSavia")
PUNTOS, CARAS, RANURAS, ANCHOS = [], [], [], []


def material(nombre, tono, rugosidad, luz=0.):
    rgb = [int(tono[i:i+2], 16) / 255 for i in (0, 2, 4)]
    color = tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb) + (1.,)
    mat = bpy.data.materials.new(nombre)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rugosidad
    bsdf.inputs["Emission Color"].default_value = color
    bsdf.inputs["Emission Strength"].default_value = luz
    return mat


def punto(p):
    PUNTOS.append(Vector(p))
    return len(PUNTOS)-1


def cara(ids, ranura, u=None):
    CARAS.append(ids)
    RANURAS.append(ranura)
    ANCHOS.append(u)


def bezier(p, t):
    a, b, c, d = p
    s = 1-t
    return s**3*a + 3*s*s*t*b + 3*s*t*t*c + t**3*d


def perfil(p, t):
    eje = bezier(p,t)
    v = (bezier(p,min(1.,t+.002)) - bezier(p,max(0.,t-.002))).normalized()
    circ = Vector((-eje.y, eje.x, 0.)).normalized()
    x = (circ-v*circ.dot(v)).normalized()
    return eje, x, v.cross(x).normalized()


def anillo_local(r, a, z):
    return Vector((r*math.cos(a), r*math.sin(a), z))


def fuste(p, calibre, semilla, tallado=True):
    """Núcleo, tres placas de albura y un hilo estrecho de savia pegado al labio."""
    etapas = [i/15 for i in range(15)] + [.976, .997]
    lados = 8 if tallado else 5
    giro = 1.52 if tallado else .72

    def radio(t):
        return calibre * (max(.0001,1-t)**.65) * (1+.28*(1-t)**5+.12*math.sin(t*8+semilla))

    anterior = []
    for t in etapas:
        eje, x, y = perfil(p,t)
        r = radio(t)
        actual = []
        for i in range(lados):
            a = TAU*i/lados + semilla+.53*t
            medida = r*(1+.09*math.sin(3*a+t*3))
            actual.append(punto(eje + x*(medida*math.cos(a)) + y*(medida*.82*math.sin(a))))
        if anterior:
            for i in range(lados):
                k = (i+1)%lados
                cara((anterior[i],anterior[k],actual[k],actual[i]), 1 if i%4==1 else 0)
        anterior = actual
    centro = punto(p[-1])
    for i in range(lados):
        cara((anterior[i],anterior[(i+1)%lados],centro),1)
    if not tallado:
        return

    for placa in range(3):
        # Los remates se escalonan para romper la simetría de un cuerno torneado.
        comienzo = (.015,.035,.12)[placa]
        fin = (.95,.994,.79)[placa]
        anterior = []
        for j in range(16):
            u = j/15
            t = comienzo+(fin-comienzo)*u
            eje,x,y = perfil(p,t)
            r = radio(t)
            a = semilla+2.0944*placa+giro*t+.21*math.sin(4.6*t+.9*placa)
            anchura = (.69+.13*math.sin(t*4+semilla))*max(.015,math.sin(math.pi*u)**.45)
            banda = []
            # Listón en bajorrelieve: surco, canto miel, cresta marfil, chaflán y borde umbrío.
            for ang, relieve in ((-1,.87),(-.68,1.035),(-.50,1.11),(.16,1.25),(.65,1.12),(1,.84)):
                q = a+ang*anchura
                banda.append(punto(eje + r*relieve*(x*math.cos(q) + y*(.82*math.sin(q)))))
            if anterior:
                materiales = (0,3 if placa==0 and .11<u<.87 else 1,2 if placa==1 else 1,1 if placa==1 else 0,0)
                for k,mat in enumerate(materiales):
                    cara((anterior[k],anterior[k+1],banda[k+1],banda[k]),mat,(0.,1.,1.,0.))
            anterior = banda


def hebra_basal():
    # Dos cordones que se entretejen a ras de suelo unen las raíces a través de los huecos.
    for n in range(2):
        aros = []
        for i in range(88):
            a = TAU*i/88
            s = math.sin(8*a+.59*n)
            eje = anillo_local(1.70+.08*math.sin(8*a+n*math.pi),a,.075+.045*math.cos(8*a+n*math.pi))
            rad = anillo_local(1,a,0)
            row = []
            for j in range(6):
                b = TAU*j/6 + .35*a
                row.append(punto(eje + .082*(1+.17*s)*(rad*math.cos(b)+Vector((0,0,math.sin(b))))))
            aros.append(row)
        for i,row in enumerate(aros):
            sig = aros[(i+1)%len(aros)]
            for j in range(6):
                k=(j+1)%6
                cara((row[j],sig[j],sig[k],row[k]), 1 if j in (0,2) else 0)


def petalo(centro, rumbo, normal, ancho, largo, indice):
    """Dos facetas opuestas dobladas en el nervio; volumen visible desde dentro y fuera del cerco."""
    rumbo.normalize()
    lado = normal.cross(rumbo).normalized()
    pie = punto(centro)
    izq = punto(centro+rumbo*.47*largo-lado*ancho)
    der = punto(centro+rumbo*.47*largo+lado*ancho)
    cresta = punto(centro+rumbo*.57*largo+normal*.35*ancho)
    punta = punto(centro+rumbo*largo+normal*.26*ancho)
    reverso = punto(centro+rumbo*.52*largo-normal*.3*ancho)
    for ids,mat in (((pie,izq,cresta), indice),((izq,punta,cresta),indice),
                    ((pie,cresta,der),indice),((cresta,punta,der),indice),
                    ((pie,der,reverso),1),((der,punta,reverso),1),
                    ((pie,reverso,izq),1),((reverso,punta,izq),1)):
        cara(ids,mat)


def flor(centro, a, escala):
    normal=Vector((.43*math.cos(a),.43*math.sin(a),1)).normalized()
    lado=Vector((-math.sin(a),math.cos(a),0))
    fondo=normal.cross(lado).normalized()
    for i in range(5):
        b = TAU*i/5+a
        r = lado*math.cos(b)+fondo*math.sin(b)+normal*.14
        petalo(centro,r,normal,.037*escala,.115*escala,2)
    # Gota de resina en el cáliz.
    r = .027*escala
    rubi = [punto(centro+(lado*math.cos(t*TAU/5)+fondo*math.sin(t*TAU/5))*r+normal*.009) for t in range(5)]
    punta=punto(centro+normal*r*1.5)
    for t,id0 in enumerate(rubi):
        cara((id0,rubi[(t+1)%5],punta),3,(0.,1.,.5))


hebra_basal()
for i in range(8):
    a=TAU*i/8+(.048,-.026,.02,-.018)[i%4]
    signo=1 if i in (0,1,4,5) else -1
    h=(1.43,1.25,1.42,1.22,1.53,1.32,1.48,1.24)[i]
    def local(r,desvio,z):
        return anillo_local(r,a+signo*desvio,z)
    # El garfio se abre primero hacia fuera y se curva hacia el centro en el tercio alto.
    principal=[local(1.70,-.07,-.085),local(2.10,-.035,h*.40),
               local(1.90,.15,h*1.08),local(1.23,.22,h*.86)]
    fuste(principal,.154+(i%3)*.012,.85*i)
    # Garra gemela en contracurva, más corta y de punta lateral.
    lateral=[local(1.69,-.08,-.055),local(1.69,-.16,.47),
             local(1.77,-.31,.95),local(1.47,-.39,.96+.12*(i%3))]
    fuste(lateral,.096,.44*i+1.1)
    # Ligamentos bajos ocupan el intervalo entre dedos, sin tapar el suelo bajo los pies del gato.
    trenza=[local(1.73,-.08,-.05),local(1.99,.02,.40),
            local(1.79,.23,.48),local(1.67,.43,.06)]
    fuste(trenza,.078,i*.8,False)
    # Bifurcación silvestre: ramita sobre la cara exterior y pequeñas flores pálidas asimétricas.
    p=bezier(principal,.28)
    q=local(1.96,-.13,.61+.07*(i%3))
    rama=[p,local(1.93,-.025,.43),local(1.97,-.09,.53),q]
    fuste(rama,.031,i,False)
    flor(q,a,.94 if i%2 else 1.18)
    p=bezier(rama,.65)
    q=local(2.01,-.04,.63+.05*(i%2))
    fuste([p,p+Vector((0,0,.023)),q-Vector((0,0,.026)),q],.018,i,False)
    flor(q,a-.3,.72)
    # Hojas secas en pares cortos intercaladas con las flores.
    for j in range(2):
        centro=bezier(rama,.46+j*.22)
        petalo(centro,local(1,(-1)**j*.9,.67),Vector((0,0,1)),.030,.135,1 if j else 2)


malla=bpy.data.meshes.new("CarcelDeRaices")
malla.from_pydata(PUNTOS,[],CARAS)
for nombre,tono,rug,luz in zip(MATERIALES,("583951","956851","e9c7a7","ffc45f"),(.87,.84,.75,.44),(0,0,0,.9)):
    malla.materials.append(material(nombre,tono,rug,luz))
malla.update()
uv=malla.uv_layers.new(name="Savia")
altura=max(v.z for v in PUNTOS)
for pol,mat,anchos in zip(malla.polygons,RANURAS,ANCHOS):
    pol.material_index=mat
    for j,k in enumerate(pol.loop_indices):
        v=malla.vertices[malla.loops[k].vertex_index].co
        uv.data[k].uv=(anchos[j] if anchos else .5, max(0.,v.z/altura))
obj=bpy.data.objects.new("CarcelDeRaices",malla)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
obj.shape_key_add(name="Basis")
enterrar=obj.shape_key_add(name="Enterrar")
apretar=obj.shape_key_add(name="Apretar")
for i,p in enumerate(PUNTOS):
    angulo=math.atan2(p.y,p.x)
    radio=math.hypot(p.x,p.y)
    t=max(0.,p.z/altura)
    # Los dedos se repliegan sobre la perforación y resurgen con distintas inclinaciones.
    enterrar.data[i].co=anillo_local(1.72+(radio-1.72)*.91,angulo-.06*t,-.09-.27*t)
    # La raíz pivota desde el lecho; el estrechamiento actúa sobre todo en la punta.
    apretar.data[i].co=anillo_local(radio-(.31+.041*math.cos(5*angulo))*t**1.58,
                                    angulo+.075*t*t*math.sin(4*angulo+.6),p.z+.095*t-.095*t*t)

malla.calc_loop_triangles()
print(f"CÁRCEL · {len(malla.vertices)} vértices · {len(malla.loop_triangles)} triángulos · altura {altura:.3f} m",flush=True)
with TemporaryDirectory(dir=FUENTE) as trabajo:
    tmp=Path(trabajo)/FBX.name
    bpy.ops.export_scene.fbx(filepath=str(tmp),use_selection=True,object_types={"MESH"},mesh_smooth_type="FACE",
                             apply_scale_options="FBX_SCALE_ALL",axis_forward="-Z",axis_up="Y",
                             bake_space_transform=True,bake_anim=False,add_leaf_bones=False,path_mode="STRIP")
    os.replace(tmp,FBX)

# La cámara, los fotogramas de taller y el suelo quedan sólo en la fuente editable.
bpy.ops.mesh.primitive_plane_add(size=200)
suelo=bpy.context.object
suelo.name="Pizarra del taller"
suelo.location.z=-.012
suelo.data.materials.append(material("Pizarra del taller","544852",.95))
escena=bpy.context.scene
escena.world=bpy.data.worlds.new("Ambiente")
escena.world.use_nodes=True
escena.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.21,.20,.26,1)
escena.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.40


def mirar(o, objetivo):
    o.rotation_euler=(Vector(objetivo)-o.location).to_track_quat("-Z","Y").to_euler()


for nombre,xyz,fuerza,tam,color in (("Luz de talla",(-3,-4,6),570,4,(1,.84,.68)),
                                    ("Rebote", (4,-1,3.8),325,3.8,(.73,.79,1)),
                                    ("Recorte",(-1,4,4),620,3.2,(1,.85,.70))):
    bpy.ops.object.light_add(type="AREA",location=xyz)
    l=bpy.context.object
    l.name=nombre
    l.data.energy=fuerza
    l.data.shape="DISK"
    l.data.size=tam
    l.data.color=color
    mirar(l,(0,0,.45))
bpy.ops.object.camera_add(location=(4.5,-7.3,6.4))
cam=bpy.context.object
cam.name="Cerco en isometría"
cam.data.type="ORTHO"
cam.data.ortho_scale=5.35
mirar(cam,(0,0,.49))
escena.camera=cam
escena.render.engine="CYCLES"
escena.cycles.samples=16
escena.cycles.use_denoising=True
escena.render.resolution_x=1000
escena.render.resolution_y=775
escena.render.resolution_percentage=100
escena.render.image_settings.file_format="JPEG"
escena.render.image_settings.quality=93
escena.render.filepath="//carcel-de-raices-v1.jpg"
escena.frame_start=1
escena.frame_end=70
for f,oculta,pulso in ((1,1,0),(8,.68,0),(15,0,0),(27,0,.84),(38,0,.17),(47,0,.92),(55,0,.1),(68,1,0)):
    enterrar.value=oculta
    enterrar.keyframe_insert(data_path="value",frame=f)
    apretar.value=pulso
    apretar.keyframe_insert(data_path="value",frame=f)
escena.frame_set(17)
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
for area in bpy.context.screen.areas:
    if area.type=="VIEW_3D":
        area.spaces.active.region_3d.view_perspective="CAMERA"
        area.spaces.active.shading.color_type="MATERIAL"
        area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(FUENTE/"carcel-de-raices-v1.blend"),compress=True)
bpy.ops.render.render(write_still=True)
