"""Bocanada de tierra. Ejecutar con Blender en segundo plano y --python seguido de este archivo.

Cada brazo de la nube tiene volutas tridimensionales y una trayectoria editable.
Se renderiza con la cámara del .blend y se agrupan los 16 PNG desde la fila superior.
"""
import math
import os
import random
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector, noise

ROOT = Path(__file__).resolve().parents[2]
ARTE = ROOT / "Art/Personajes/conservador/vfx/irrupcion"
ATLAS = ROOT / "ElBosque/Assets/_Project/Art/Models/ConservadorVfx/PolvoDeRaices.png"
CELL = 128
rng = random.Random(27839)


def color(hexadecimal):
    canales = [int(hexadecimal[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055)**2.4 for c in canales) + (1,)


def arco_suave(t):
    t = max(0, min(1, t))
    return t*t*(3-2*t)


def tierra():
    """El normal y la densidad pintan las caras iluminadas incluso con una partícula sin luz en Unity."""
    m = bpy.data.materials.new("Tierra en suspensión · luz de la savia")
    m.diffuse_color = color("c49487")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    def nodo(tipo, nombre, xy):
        n = nt.nodes.new(tipo)
        n.label = nombre
        n.location = xy
        return n

    def matematica(op, a, b, xy):
        n = nodo("ShaderNodeMath", op, xy)
        n.operation = op
        for i, x in enumerate((a,b)):
            if isinstance(x,(float,int)):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x,n.inputs[i])
        return n.outputs[0]

    def rampa(valor, datos, xy):
        n = nodo("ShaderNodeValToRGB", "Veladura", xy)
        cr = n.color_ramp
        cr.interpolation = "EASE"
        for i,(pos, rgb) in enumerate(datos):
            elem = cr.elements[i] if i < 2 else cr.elements.new(pos)
            elem.position = pos
            elem.color = color(rgb) if isinstance(rgb,str) else (rgb,rgb,rgb,1)
        nt.links.new(valor, n.inputs[0])
        return n.outputs[0]

    geom = nodo("ShaderNodeNewGeometry","Relieve",(-1000,180))
    tex = nodo("ShaderNodeTexNoise","Grumos",(-1000,-140))
    tex.inputs["Scale"].default_value = 3.5
    tex.inputs["Detail"].default_value = 2.2
    tex.inputs["Roughness"].default_value = .62
    tex.inputs["Distortion"].default_value = .32
    # Tonos de la piedra, contraluz frío y luz anaranjada rasante de la grieta.
    sol = nodo("ShaderNodeVectorMath","Luz lateral",(-790,270))
    sol.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], sol.inputs[0])
    sol.inputs[1].default_value = Vector((-.67,-.45,.50)).normalized()
    orient = matematica("MULTIPLY",sol.outputs["Value"],.37,(-580,280))
    grumo = matematica("MULTIPLY",tex.outputs["Fac"],.29,(-580,115))
    tono = matematica("ADD",matematica("ADD",orient,.47,(-380,290)),grumo,(-190,300))
    rgb = rampa(tono,[(.10,"60475b"),(.94,"f4c496"),(.38,"8d687a"),(.62,"bf9189"),(.80,"e1b088")],(0,280))
    emission = nodo("ShaderNodeEmission","Tierra pintada",(230,260))
    nt.links.new(rgb, emission.inputs["Color"])
    frente = nodo("ShaderNodeVectorMath","Distancia al borde",(-790,-110))
    frente.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"],frente.inputs[0])
    nt.links.new(geom.outputs["Incoming"],frente.inputs[1])
    # Caras posteriores transparentes, pliegue suave en la silueta y un borde con erosión.
    n = matematica("MAXIMUM",frente.outputs["Value"],0,(-610,-90))
    borde = rampa(n,[(0.,0.),(.48,.98),(.15,.36)],(-400,-80))
    grano = rampa(tex.outputs["Fac"],[(.23,.05),(.81,1.),(.45,.58)],(-400,-300))
    espuma = matematica("MULTIPLY",borde,grano,(-150,-140))
    info = nodo("ShaderNodeObjectInfo","Densidad animada",(-180,-380))
    alfa = matematica("MULTIPLY",espuma,info.outputs["Alpha"],(60,-110))
    trans = nodo("ShaderNodeBsdfTransparent","Aire",(240,-100))
    mezcla = nodo("ShaderNodeMixShader","Límite de la nube",(450,120))
    nt.links.new(alfa,mezcla.inputs[0])
    nt.links.new(trans.outputs[0],mezcla.inputs[1])
    nt.links.new(emission.outputs[0],mezcla.inputs[2])
    dest = nodo("ShaderNodeOutputMaterial","Salida",(680,120))
    nt.links.new(mezcla.outputs[0],dest.inputs["Surface"])
    return m


def esfera(nombre, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3)
    obj = bpy.context.object
    obj.name = nombre
    semilla = Vector([rng.uniform(-6,6) for _ in range(3)])
    for vert in obj.data.vertices:
        v = vert.co.copy()
        forma = noise.noise_vector(v*1.55 + semilla)
        fino = noise.noise(v*3.45 + semilla)
        # Un lóbulo mayor, dos mordiscos y pequeñas crestas. No repetir el contorno por voluta.
        vert.co = v*(1 + .24*forma.x + .072*fino)
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    return obj


def pluma(nombre, grupo, mat, tramo, escala, deriva):
    o = esfera(nombre, mat)
    o.parent = grupo
    sesgo = rng.uniform(-1,1)
    nivel = rng.uniform(.88,1.08)
    ang = rng.uniform(-2,2)
    for f in range(1,17):
        t = (f - 1)/15
        u = max(0, (t-tramo*.10)/(1-tramo*.10))
        abrir = (1-math.exp(-5*u)) / (1-math.exp(-5))
        # Al principio se apretuja contra el suelo; después el polvo se enrolla y deja una ventana debajo.
        rodar = math.sin(u*math.pi)*(.15 + .13*tramo)
        o.location = (deriva*(tramo * (.18+abrir*.27) - rodar*tramo),
                      sesgo*(.03+.095*abrir),
                      (.055 + abrir*.10)*tramo + rodar*(.23+tramo*.25))
        tam = escala*(.19 + .93*abrir)*(1-.17*u)
        o.scale = (tam*(1.16+.17*tramo-.18*u),tam*(.68+.31*abrir),tam*(.35+.66*abrir))
        o.rotation_euler = (ang + u*.34, -.23*sesgo - deriva*u*.59, ang*.25+u*.19)
        # Disgregación diferenciada: se pierde primero el núcleo, más tarde las volutas de la punta.
        eros = arco_suave((t-.35-tramo*.16)/(.69-tramo*.10))
        densidad = .72 * nivel * (1-eros) * (.34+.66*min(1,.29+7*u))
        o.color = (1,1,1,max(0,min(.94,densidad)))
        for prop in ("location","scale","rotation_euler","color"):
            o.keyframe_insert(data_path=prop,frame=f)


def voluta(nombre, mat, direccion, inicio, ancho, alto, desvio):
    """Una lámina de aire arrastra tierra al enrollarse. La punta deja un hueco limpio al disiparse."""
    perfil = [
        (.00,.00,.012),(.13,.04,.052),(.23,.10,.075),(.36,.17,.092),
        (.52,.21,.103),(.65,.26,.113),(.73,.34,.127),(.76,.44,.123),
        (.735,.56,.109),(.65,.64,.092),(.55,.665,.072),(.465,.62,.055),
        (.43,.55,.045),(.45,.49,.032),(.505,.47,.023),(.545,.50,.010)]
    coords,final,caras=[],[],[]
    lados=9
    base=Vector(inicio)
    for i,(x,z,r) in enumerate(perfil):
        anterior=perfil[max(0,i-1)]
        proximo=perfil[min(len(perfil)-1,i+1)]
        tangente=Vector((direccion*(proximo[0]-anterior[0])*ancho,0,(proximo[1]-anterior[1])*alto)).normalized()
        normal=Vector((-tangente.z,0,tangente.x))
        for j in range(lados):
            a=math.tau*j/lados
            radio=r*(1+.14*math.sin(i*1.7+a*2.7))
            seccion=normal*(math.cos(a)*radio) + Vector((0,math.sin(a)*radio*.72,0))
            final.append(base+Vector((direccion*x*ancho,desvio*x,z*alto))+seccion)
            coords.append(base+Vector((direccion*x*.09,desvio*x*.06,z*.017))+seccion*.03)
            if i:
                k=i*lados; m=(j+1)%lados
                caras.append((k+j-lados,k+m-lados,k+m,k+j))
    mesh=bpy.data.meshes.new(nombre)
    mesh.from_pydata(coords,[],caras)
    mesh.update()
    obj=bpy.data.objects.new(nombre,mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for pol in mesh.polygons: pol.use_smooth=True
    obj.shape_key_add(name="Nace bajo la piedra")
    clave=obj.shape_key_add(name="Se enrolla y trepa")
    for v,co in zip(clave.data,final): v.co=co
    for f in range(1,17):
        t=(f-1)/15
        k=1-math.exp(-5*t)
        clave.value=k
        clave.keyframe_insert(data_path="value",frame=f)
        # El remolino despega y se aparta del siguiente al abrirse.
        obj.location=(direccion*(.14*t+.07*t*t),desvio*t*.29,t*t*.25)
        obj.keyframe_insert(data_path="location",frame=f)
        alpha=.82*(.38+.62*arco_suave(t/.13))*(1-arco_suave((t-.22)/.77))
        obj.color=(1,1,1,alpha)
        obj.keyframe_insert(data_path="color",frame=f)


bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
mat = tierra()
# Bocas laterales opuestas, un giro detrás y dos chorros salientes más pequeños.
brazos = [
    ("Voluta de poniente",(-1.,.11),.69,.55,1.00),
    ("Voluta de levante",(.97,.14),.56,.45,.84),
    ("Voluta del fondo",(-.40,.87),.50,.77,.70),
    ("Voluta del frente",(.35,-.72),.51,.25,.64),
    ("Lengua rasante",(-.88,-.49),.83,.18,.47),
]
for nombre, (vx,vy), alcance, ascenso, factor in brazos:
    grupo = bpy.data.objects.new(nombre,None)
    esc.collection.objects.link(grupo)
    for f in range(1,17):
        t=(f-1)/15
        impulso = 1-math.exp(-4*t)
        avance = alcance*(.09+.69*impulso+.22*t)
        ox = vx*avance + math.sin(t*math.pi)*vy*.085
        oy = vy*avance + math.sin(t*math.pi)*vx*.085
        arco = ascenso*(t+.25*math.sin(t*math.pi))
        grupo.location=(ox,oy,.025+arco)
        grupo.keyframe_insert(data_path="location",frame=f)
    for j in range(4):
        pluma(nombre+" · "+str(j+1),grupo,mat,j/3,(.175+.08*math.sin(j*1.6+.43))*factor,
              1 if vx > 0 else -1)

voluta("Arremolinado hacia poniente",mat,-1,(-.06,-.05,.045),1.28,.63,.06)
voluta("Arremolinado hacia levante",mat,1,(.04,-.03,.04),.98,.94,.11)
voluta("Lengua de polvo detrás de la raíz",mat,-1,(.035,.05,.035),.57,1.20,.90)
voluta("Polvo barrido sobre las losas",mat,1,(-.08,-.13,.005),.54,.32,-.68)

bpy.ops.object.camera_add(location=(0,-5.5,2.9))
cam=bpy.context.object
cam.name="Cámara de la bocanada"
cam.data.type="ORTHO"
cam.data.ortho_scale=2.75
cam.rotation_euler=(Vector((-.045,.015,.32))-cam.location).to_track_quat("-Z","Y").to_euler()
esc.camera=cam
esc.render.engine="CYCLES"
esc.cycles.samples=16
esc.cycles.max_bounces=1
esc.cycles.transparent_max_bounces=24
esc.render.film_transparent=True
esc.render.image_settings.file_format="PNG"
esc.render.image_settings.color_mode="RGBA"
esc.render.image_settings.color_depth="8"
esc.render.resolution_x=esc.render.resolution_y=CELL
esc.render.resolution_percentage=100
esc.view_settings.view_transform="Standard"
esc.render.fps=24
esc.frame_start, esc.frame_end=1,16
esc.frame_set(6)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
ARTE.mkdir(exist_ok=True,parents=True)
ATLAS.parent.mkdir(exist_ok=True,parents=True)
esc.render.filepath="//cuadros/polvo-"
bpy.ops.wm.save_as_mainfile(filepath=str(ARTE/"polvo-de-raices-v1.blend"),compress=True)
with TemporaryDirectory(prefix=".polvo-",dir=ARTE) as temp:
    base=Path(temp)
    esc.render.filepath=str(base/"polvo-")
    bpy.ops.render.render(animation=True)
    cuadros=sorted(base.glob("polvo-*.png"))
    assert len(cuadros) == 16
    atlas=base/ATLAS.name
    subprocess.run(["magick","montage",*map(str,cuadros),"-background","none","-tile","4x4",
                    "-geometry","+0+0","-depth","8","PNG32:"+str(atlas)],check=True)
    os.replace(atlas,ATLAS)
