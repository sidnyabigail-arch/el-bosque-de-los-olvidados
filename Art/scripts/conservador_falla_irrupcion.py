"""Blender -b -P Art/scripts/conservador_falla_irrupcion.py, desde cualquier directorio.

Las coordenadas de autoría están en metros de Unity. Cada boca usa el mismo
centro que HuellaRaicesConservador.Punto((i+.5)/7, 0). El FBX contiene sólo
la falla. La animación y el pavimento de estudio se guardan en el .blend.
"""
from bisect import bisect_right
from math import cos, pi, sin
from pathlib import Path
import random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
FUENTE = ROOT / "Art/Personajes/conservador/vfx/irrupcion/falla-irrupcion-v2.blend"
MODELO = ROOT / "ElBosque/Assets/_Project/Art/Models/ConservadorVfx/FallaIrrupcion.fbx"
AZAR = random.Random(310721)
NOMBRES = ("Fondo", "Pared", "Roca", "Quiebre", "Savia", "Lumbre")
LARGO = 5.8
base, extremo, anclas, caras, indices = [], [], [], [], []
uv_lumbre = {}


def blender(x, altura, z):
    return Vector((-x, -z, altura))


def vertice(cerrado, abierto, t):
    ident = len(base)
    base.append(blender(*cerrado))
    extremo.append(blender(*abierto))
    anclas.append(t)
    return ident


def cara(ids, material):
    caras.append(tuple(ids))
    indices.append(NOMBRES.index(material))


def arriba(ids, material):
    a, b, c = (extremo[i] for i in ids[:3])
    cara(ids if (b-a).cross(c-a).z > 0 else ids[::-1], material)


def mezclar(a, b, t):
    return a + (b-a)*t


def perfil(t):
    i = max(0, min(len(filas)-2, bisect_right(tiempos, t)-1))
    u = (t-tiempos[i])/(tiempos[i+1]-tiempos[i])
    return [mezclar(a, b, u) for a, b in zip(filas[i], filas[i+1])]


def crear_lecho():
    # El corte serpentea entre las bocas donde nacen las siete maderas. Cada
    # lado tiene sus propias mordidas y cantos. Las puntas terminan en aguja.
    for i, t in enumerate(tiempos):
        punta = min(1.0, .007 + t*13, .007 + (1-t)*13)
        centro = .12*sin(4*pi*t) + AZAR.uniform(-.08, .08)*abs(sin(7*pi*t - pi/2))
        # Cuellos de fractura entre las mordidas anchas de las raíces.
        boca = (.5-.5*cos(14*pi*t))**.8
        medio = (.080+.143*boca+.018*sin(9*pi*t)+AZAR.uniform(-.014,.014))*punta
        izquierda = medio * AZAR.uniform(.78, 1.17)
        derecha = medio * AZAR.uniform(.81, 1.16)
        filas.append((centro, izquierda, derecha))
        z = (t-.5)*LARGO
        paredes = []
        for signo, radio in ((-1, izquierda), (1, derecha)):
            cresta = punta * AZAR.uniform(.065, .122)
            pie = AZAR.uniform(.045, .1)*punta
            def v(x, alta, hundida, factor=.22):
                return vertice((centro + signo*x*factor, min(hundida, -.36*alta), z),
                               (centro + signo*x, alta, z), t)
            paredes.append([
                v(radio*.64, .008, -.0015),
                v(radio*.79, .018+cresta*.23, -.022),
                v(radio, .017+cresta, -.038),
                v(radio + .020*punta, .020+cresta*.91, -.040),
                v(radio + pie, .002, -.024),
            ])
        izq, der = paredes
        # Ámbar recortado e intermitente en el centro de un fondo mucho mayor.
        mitad = (.012 + .021*boca) * AZAR.uniform(.82, 1.18) * punta
        chispazo = (AZAR.uniform(-.24,.24) + .12*sin(t*19))*medio
        veta = [vertice((centro+chispazo*.6+s*mitad*.94, -.0011, z),
                        (centro+chispazo+s*mitad, .012, z),t) for s in (-1,1)]
        radio_luz = (.157 + .089*boca)*punta
        lumbre = [vertice((centro + chispazo*.6 + s*radio_luz,-.0009,z),
                          (centro + chispazo + s*radio_luz,.016,z),t) for s in (-1,1)]
        for lado,l in enumerate(lumbre):
            uv_lumbre[l] = (t*LARGO, float(lado))
        if i:
            arriba([ant_lumbre[0], lumbre[0], lumbre[1], ant_lumbre[1]], "Lumbre")
            arriba([ant_izq[0],izq[0],der[0],ant_der[0]], "Fondo")
            arriba([ant_veta[0],veta[0],veta[1],ant_veta[1]], "Savia")
            for previo, ahora in ((ant_izq,izq),(ant_der,der)):
                for n, material in enumerate(("Fondo","Pared","Quiebre","Roca")):
                    arriba([previo[n],ahora[n],ahora[n+1],previo[n+1]], material)
        ant_izq, ant_der, ant_veta, ant_lumbre = izq, der, veta, lumbre


def losa(t, lado, largo, fondo, alto, salto=0, lasca=False):
    # Polígono irregular: frente rugoso, cara rota biselada y lomo que
    # vuelve al suelo. Los hombros no forman dos hileras de ladrillos.
    centro, izquierdo, derecho = perfil(t)
    radio = izquierdo if lado < 0 else derecho
    arranque = radio * AZAR.uniform(.91,1.09)
    if lasca:
        arranque += AZAR.uniform(.10,.19)
    limites = ((.04,-.41),(.29,-.57),(.79,-.43),(1.,-.16),
               (.83,.39),(.41,.52),(.06,.33),(0,.02))
    baja, canto, tapa = [], [], []
    for u, v in limites:
        u += AZAR.uniform(-.065,.065)
        v += AZAR.uniform(-.06,.06)
        z = (t-.5)*LARGO+v*largo
        distancia = arranque + u*fondo
        x = centro+lado*distancia
        altura = salto+max(.012, alto*(1.-u*.85)*AZAR.uniform(.82,1.15))
        interior_x = x-lado*distancia*.20
        def punto(dx, dz, h, hundida):
            oculto = min(hundida, -.43*h-.008)
            return vertice((interior_x+dx,oculto,z+dz),(x+dx,h,z+dz),t)
        baja.append(punto(0,0,salto+.001,-.042))
        canto.append(punto(0,0,altura-.010,-.033))
        tapa.append(punto(lado*(.45-u)*.025, -v*.032, altura, -.031))
    for j in range(len(tapa)):
        k = (j+1) % len(tapa)
        # La envolvente positiva en XY determina la cara externa en Blender.
        for inf, sup, mat in ((baja,canto,"Pared"),(canto,tapa,"Quiebre")):
            ids = [inf[j],inf[k],sup[k],sup[j]]
            cara(ids if lado==1 else ids[::-1],mat)
    arriba(tapa,"Roca")


def nervio(t, lado, longitud):
    # Una pestaña asimétrica del adoquín se parte hacia fuera; el hilo de
    # savia viaja por su interior. El escalón en Z evita conflicto entre caras.
    cx, _, _ = perfil(t)
    z = (t-.5)*LARGO
    sentido = AZAR.choice((-1,1))
    dientes = ((.008,.0,.033),(.12,.065,.031),(.24,.055,.023),
               (.32,.15,.021),(.44,.17,.014),(.54,.27,.001))
    def ramal(puntos):
        for material,altura,escala in (("Fondo",.007,1.),("Savia",.009,.52)):
            previo = None
            for distancia, avance, ancho in puntos:
                x = cx + lado*distancia
                zeta = z + sentido*avance*longitud
                ht = .5+zeta/LARGO
                actual = [vertice((x,-.0008,zeta+s*ancho*escala),
                                  (x,altura,zeta+s*ancho*escala),ht) for s in (-1,1)]
                if previo:
                    arriba([previo[0],actual[0],actual[1],previo[1]],material)
                previo = actual
    ramal(dientes)
    if lado<0:
        ramal(((.27,.085,.012),(.34,.05,.010),(.40,-.04,.005),(.465,-.055,.001)))


def linear(hexadecimal):
    srgb = [int(hexadecimal[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4 for c in srgb)+(1,)


def material(nombre, hexcode):
    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    nodo = mat.node_tree.nodes.get("Principled BSDF")
    mat.diffuse_color = linear(hexcode)
    nodo.inputs["Base Color"].default_value = mat.diffuse_color
    nodo.inputs["Roughness"].default_value = .88
    if nombre=="Savia":
        nodo.inputs["Emission Color"].default_value = linear("ff871f")
        nodo.inputs["Emission Strength"].default_value = 1.8
    if nombre=="Lumbre":
        nodes = mat.node_tree.nodes
        enlazar = mat.node_tree.links.new
        salida = nodes.get("Material Output")
        uv = nodes.new("ShaderNodeTexCoord")
        separar = nodes.new("ShaderNodeSeparateXYZ")
        perfil = nodes.new("ShaderNodeValToRGB")
        perfil.color_ramp.elements.remove(perfil.color_ramp.elements[1])
        for i,(v,b) in enumerate(((0,0),(.2,.035),(.50,.22),(.80,.035),(1,0))):
            el = perfil.color_ramp.elements[0] if not i else perfil.color_ramp.elements.new(v)
            el.color=(b,b,b,1)
        transparencia=nodes.new("ShaderNodeBsdfTransparent")
        fuente=nodes.new("ShaderNodeEmission")
        fuente.inputs["Color"].default_value=linear("ff831b")
        mezcla=nodes.new("ShaderNodeMixShader")
        enlazar(uv.outputs["UV"],separar.inputs[0])
        enlazar(separar.outputs["Y"],perfil.inputs["Fac"])
        enlazar(perfil.outputs["Color"],mezcla.inputs[0])
        enlazar(transparencia.outputs[0],mezcla.inputs[1])
        enlazar(fuente.outputs[0],mezcla.inputs[2])
        enlazar(mezcla.outputs[0],salida.inputs["Surface"])
    return mat


def escenario():
    bpy.ops.mesh.primitive_plane_add(size=200)
    suelo = bpy.context.object
    suelo.name = "Muestra de pavimento · sólo estudio"
    mat = material("Adoquines de estudio","85746e")
    suelo.data.materials.append(mat)
    nodes = mat.node_tree.nodes
    conectar = mat.node_tree.links.new
    coords = nodes.new("ShaderNodeTexCoord")
    ruido = nodes.new("ShaderNodeTexVoronoi")
    ruido.voronoi_dimensions = "2D"
    ruido.feature = "DISTANCE_TO_EDGE"
    ruido.inputs["Scale"].default_value = 2.8
    ruido.inputs["Randomness"].default_value = .60
    conectar(coords.outputs["Object"],ruido.inputs["Vector"])
    rampa = nodes.new("ShaderNodeValToRGB")
    for i, (pos,color) in enumerate(((.011,"534949"),(.024,"71615e"),(.052,"8e7d78"),(.18,"9a8a83"))):
        e = rampa.color_ramp.elements[i] if i<2 else rampa.color_ramp.elements.new(pos)
        e.position = pos
        e.color = linear(color)
    conectar(ruido.outputs["Distance"], rampa.inputs["Fac"])
    conectar(rampa.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"])
    bpy.ops.object.camera_add(location=(6.,-4.9,5.6))
    cam = bpy.context.object
    cam.rotation_euler = (-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.1
    bpy.context.scene.camera = cam
    bpy.ops.object.light_add(type="AREA", location=(-3.,-2.,7.5))
    luz = bpy.context.object
    luz.rotation_euler = (-luz.location).to_track_quat("-Z","Y").to_euler()
    luz.data.energy = 1060
    luz.data.shape = "DISK"
    luz.data.size = 3.6
    scene = bpy.context.scene
    scene.world.color = (.21,.19,.23)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 6
    scene.render.resolution_x, scene.render.resolution_y = 840, 470
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.frame_start, scene.frame_end = 1, 50
    for pantalla in bpy.data.screens:
        for area in pantalla.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.color_type = "MATERIAL"


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.world = bpy.data.worlds.new("Estudio")
tiempos = [k/42 for k in range(43)]
filas = []
crear_lecho()
for lado in (-1,1):
    t = AZAR.uniform(.05,.09)
    while t < .96:
        losa(t,lado,AZAR.uniform(.18,.52),AZAR.uniform(.11,.27),AZAR.uniform(.105,.22))
        t += AZAR.uniform(.065,.125)
for t,lado in ((.10,1),(.29,-1),(.47,1),(.62,1),(.69,-1),(.91,-1)):
    losa(t,lado,AZAR.uniform(.08,.16),AZAR.uniform(.046,.10),AZAR.uniform(.05,.095),
         salto=AZAR.uniform(.065,.155),lasca=True)
for t,lado in ((.09,1),(.20,-1),(.33,1),(.50,-1),(.67,1),(.78,-1),(.89,1)):
    nervio(t,lado,AZAR.uniform(.78,1.48))

malla = bpy.data.meshes.new("FallaIrrupcion")
malla.from_pydata(base,[],caras)
malla.materials.clear()
for nombre, tono in zip(NOMBRES,("231925","514049","89756e","ac927d","ffb350","ff9324")):
    malla.materials.append(material(nombre,tono))
for i, pol in enumerate(malla.polygons):
    pol.material_index = indices[i]
uv = malla.uv_layers.new(name="Pavimento")
for loop in malla.loops:
    co = extremo[loop.vertex_index]
    uv.data[loop.index].uv = uv_lumbre.get(loop.vertex_index, (-co.x,-co.y))
color = malla.color_attributes.new(name="Color",type="BYTE_COLOR",domain="POINT")
for elemento in color.data:
    elemento.color = (1.,1.,1.,1.)
malla.update()
obj = bpy.data.objects.new("FallaIrrupcion", malla)
bpy.context.collection.objects.link(obj)
obj.shape_key_add(name="Basis")
claves = []
for j in range(7):
    clave = obj.shape_key_add(name=f"Abrir{j+1:02}")
    for k, (p, q, t) in enumerate(zip(base, extremo, anclas)):
        tramo = max(0., min(6., t*7.-.5))
        influencia = max(0., 1.-abs(tramo-j))
        clave.data[k].co = p.lerp(q,influencia)
    clave.value = 0
    claves.append(clave)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
MODELO.parent.mkdir(exist_ok=True,parents=True)
bpy.ops.export_scene.fbx(filepath=str(MODELO),object_types={"MESH"},use_selection=True,
                         use_mesh_modifiers=False,mesh_smooth_type="FACE",
                         axis_forward="-Z",axis_up="Y",bake_space_transform=True,
                         apply_scale_options="FBX_SCALE_ALL",bake_anim=False,path_mode="STRIP")

for j, clave in enumerate(claves):
    for frame, valor in ((1,0),(3+j,.26),(14+j,.26),(17+j,1),(31+j,1),(38+j,.23),(43+j,0)):
        clave.value = valor
        clave.keyframe_insert(data_path="value",frame=frame)
escenario()
bpy.context.scene.frame_set(26)
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
FUENTE.parent.mkdir(exist_ok=True,parents=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(FUENTE),compress=True)
malla.calc_loop_triangles()
print("Falla:",len(malla.vertices),"vértices,",len(malla.loop_triangles),"triángulos")
