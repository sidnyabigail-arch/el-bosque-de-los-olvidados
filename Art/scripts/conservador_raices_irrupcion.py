"""Genera las tres raíces del ataque lineal del Conservador en Blender.

Ejecutar con Blender en segundo plano y --python seguido de este archivo.
Las piezas se presentan separadas en el .blend y se exportan con pivote común.
"""
import math
import os
from tempfile import TemporaryDirectory
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

PROYECTO = Path(__file__).resolve().parents[2]
FUENTE = PROYECTO / "Art/Personajes/conservador/vfx/irrupcion"
FBX = PROYECTO / "ElBosque/Assets/_Project/Art/Models/ConservadorVfx/RaicesIrrupcionVivas.fbx"
FUENTE.mkdir(parents=True, exist_ok=True)
FBX.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0

def material(nombre, tono, rugosidad, emision=0):
    rgb = [int(tono[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgba = tuple(c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb) + (1,)
    mat = bpy.data.materials.new(nombre)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rugosidad
    bsdf.inputs["Emission Color"].default_value = rgba
    bsdf.inputs["Emission Strength"].default_value = emision
    return mat

MATERIALES = [material("MedulaUmbria", "583951", .87),
              material("CortezaOcre", "956851", .84),
              material("CrestaMarfil", "e9c7a7", .75),
              material("VenaDeSavia", "ffc45f", .44, .8)]

# Planta de la médula a cinco alturas: lanza, gancho y horquilla.
# Las costillas tienen distinto arranque y separación por pieza.
FORMAS = [
    ([(-.06,-.07),(-.10,.02),(.04,.04),(.13,.15),(.07,.33)], 1.52, .2, 1),
    ([(.08,-.06),(.12,-.07),(-.04,.01),(-.20,.18),(-.30,.40)], 1.42, 1.4, -1),
    ([(-.05,-.05),(.00,-.06),(.13,.04),(.12,.18),(.01,.34)], 1.53, 2.7, 1),
]
TAU = 2 * math.pi

def interpolar(puntos, t):
    # Catmull-Rom mantiene la continuidad del eje al pasar por las inflexiones.
    f = min(1., max(0., t)) * (len(puntos) - 1)
    k = min(int(f), len(puntos) - 2)
    s = f - k
    p, a, b, q = (Vector(puntos[min(len(puntos) - 1, max(0, n))]) for n in (k-1, k, k+1, k+2))
    return .5 * (2*a + (b-p)*s + (2*p - 5*a + 4*b-q)*s*s + (-p+3*a-3*b+q)*s*s*s)

class Tallado:
    def __init__(self):
        self.vertices = []
        self.caras = []
        self.materiales = []
        self.transversal = []

    def anillo(self, puntos):
        inicio = len(self.vertices)
        self.vertices.extend(puntos)
        return list(range(inicio, len(self.vertices)))

    def cara(self, indices, mat, u=None):
        self.caras.append(indices)
        self.materiales.append(mat)
        self.transversal.append(u)

    def coser(self, inferior, superior, superficies):
        for i, vert in enumerate(inferior):
            j = (i + 1) % len(inferior)
            self.cara([vert, inferior[j], superior[j], superior[i]], superficies[i], (0.,1.,1.,0.))

    def punta(self, anterior, punto, superficies):
        n = self.anillo([punto])[0]
        for i, vert in enumerate(anterior):
            self.cara([vert, anterior[(i+1) % len(anterior)], n], superficies[i], (0.,1.,.5))

    def objeto(self, nombre, altura):
        malla = bpy.data.meshes.new(nombre)
        malla.from_pydata(self.vertices, [], self.caras)
        for mat in MATERIALES:
            malla.materials.append(mat)
        for p, idx in zip(malla.polygons, self.materiales):
            p.material_index = idx
        malla.update()
        # La rama que se dobla conserva en UV su altura de reposo. Cada boca puede
        # animar una onda de savia independiente usando la misma malla de Blender.
        uv = malla.uv_layers.new(name="Savia")
        for poligono, traves in zip(malla.polygons, self.transversal):
            for j, loop in enumerate(poligono.loop_indices):
                v = malla.vertices[malla.loops[loop].vertex_index].co
                uv.data[loop].uv = (traves[j] if traves is not None else .5, v.z / altura)
        pieza = bpy.data.objects.new(nombre, malla)
        bpy.context.collection.objects.link(pieza)
        return pieza

def raiz(variante):
    puntos, altura, fase, signo = FORMAS[variante]
    talla = Tallado()
    def eje(t):
        x, y = interpolar(puntos, t)
        return Vector((x, y, altura*t))
    def radio(t):
        return .15*(1-t)**.8*(1+.11*math.sin(9*t + fase)) + .033*(1-t)**4

    anillo = []
    segmentos = 9
    for t in (0,.12,.26,.39,.53,.66,.78,.87,.95):
        vertices = []
        for i in range(segmentos):
            a = TAU*i/segmentos + signo*(.43*t + .44*t*t) + fase
            r = radio(t)*(1 + .10*math.sin(4*a + 3*t))
            vertices.append(eje(t) + Vector((math.cos(a)*r, math.sin(a)*r, 0)))
        sig = talla.anillo(vertices)
        surcos = [1 if i % 4 == 1 else 0 for i in range(segmentos)]
        if t <= .26:
            # Los labios de corteza dejan expuestas facetas de savia en el pie.
            # Al subir, estas aberturas se pierden bajo las láminas de albura.
            for i in (1 + variante, 4 + variante, (7 + variante) % segmentos):
                surcos[i] = 3
        elif t <= .39:
            surcos[4 + variante] = 3
        if anillo:
            talla.coser(anillo, sig, surcos)
        else:
            talla.cara(sig[::-1], 0)
        anillo = sig
    talla.punta(anillo, eje(1), surcos)

    # Cada tira es una pieza maciza con espina, bisel roto y dos cantos.
    # En la base se encuentran las tres. Al ascender, dos se despegan de la médula.
    seccion = [(0,-1),(.69,-.67),(.98,-.27),(1.07,-.12),(.75,.20),
               (.27,.72),(-.11,1),(-.79,.32),(-.67,-.69)]
    def lamina(punto, ancho, grosor, azimut, forro, luminoso, tramos, nervadura=False):
        anterior = []
        for i, u in enumerate(tramos):
            c = punto(u)
            a = azimut(u)
            normal = Vector((math.cos(a),math.sin(a),0))
            lado = Vector((-math.sin(a),math.cos(a),0))
            vertices = [c + normal*grosor(u)*s + lado*ancho(u)*w for s,w in seccion]
            mats = [0, forro, forro, forro, 2 if forro==2 or u>.68 else 1, 1, 0, 0, 0]
            if nervadura:
                # Tallamos dos canales EN la cara exterior. El secundario nace
                # contra el principal y se aparta en forma de Y; se afina hasta
                # cerrarse mientras la veta madre prosigue hacia la punta.
                cara = vertices[3:7]
                def sobre_cara(q):
                    tramo = min(2, int(q*3))
                    return cara[tramo].lerp(cara[tramo + 1], q*3 - tramo)
                def campana(a, b):
                    return math.sin(math.pi * max(0., min(1., (u-a)/(b-a))))
                madre = .320 + .052*math.sin(8*u+azimut(0))
                ancho_vena = .145 + .076*math.sin(math.pi*u) + .050*(1-u)**3
                brote = .14 + .07*(1 + math.sin(azimut(0)))
                ramal = max(0., min(1., (u-brote)/.47))
                ancho_ramal = .004 + .105*campana(brote,brote+.47)
                borde_izq = madre-ancho_vena
                borde_der = madre+ancho_vena
                rama_izq = borde_der + .006 + .32*ramal
                rama_der = min(.97, rama_izq + 2*ancho_ramal)
                surco = []
                for q, profundidad in ((borde_izq-.045,0.),(borde_izq,.19),
                        (borde_der,.19),(borde_der+.003,0.),(rama_izq,0.),
                        (rama_der,.04),(min(.99,rama_der+.018),0.)):
                    surco.append(sobre_cara(q) - normal*grosor(u)*profundidad)
                vertices[4:6] = surco
                # La veta abre una boca ancha de ámbar entre los labios de albura.
                mats[3:6] = [2, 0, 3, 2, forro, 3 if 0 < ramal < 1 else forro, 1, forro]
            elif luminoso:
                mats[2] = 3 if .04 < u < .91 else forro
            sig = talla.anillo(vertices)
            if i:
                talla.coser(anterior, sig, mats)
            else:
                talla.cara(sig[::-1], 0)
            anterior = sig
        talla.punta(anterior, punto(1), mats)

    for j in range(3):
        fin = ([1.,.86,.64], [1.,.77,.67], [1.,.91,.73])[variante][j]
        ang0 = fase + j*TAU/3
        def azimut(u):
            return ang0 + signo*(4.35*fin*u + .34*math.sin(4*u+.6*j) + .20*u*u)
        def separacion(u):
            amplitud = ([.008,.19,.24], [.011,.23,.17], [.01,.31,.20])[variante][j]
            return amplitud * u**3
        def sitio(u):
            t = fin*u
            a = azimut(u)
            r = .88*radio(t) + separacion(u)
            return eje(t) + Vector((r*math.cos(a), r*math.sin(a), 0))
        base = [.129, .124, .099][j]
        def ancho(u):
            return base*(1-u)**.56*(1+.15*math.sin(9*u+.9*j)) + .026*(1-u)**6
        def grueso(u):
            return (.073 - .006*j)*(1-u)**.8
        lamina(sitio, ancho, grueso, azimut, 1 if j==2 else 2, j!=1,
               (0,.09,.17,.25,.34,.43,.53,.63,.73,.82,.91,.975), nervadura=True)

    # Astillas cortas rasgan el contorno a distinta altura y exponen caras de albura.
    for j in range(3):
        ini = [.12,.31,.56][j]
        fin = ini + [.25,.26,.20][j]
        a_ini = fase + signo*(2.1*j + .85)
        def ang(u):
            return a_ini + signo*(.97*u - .41*u*u)
        def brote(u):
            t = ini + (fin - ini)*u
            r = radio(t)*.77 + (.13 + .012*j)*u**1.35
            a = ang(u)
            return eje(t) + Vector((r*math.cos(a),r*math.sin(a),0))
        lamina(brote, lambda u: .053*(1-u)**.70, lambda u: .034*(1-u)**.8,
               ang, 2 if j!=1 else 1, False, (0,.33,.63,.90))
    # Cuñas de raíz desgajadas. El borde exterior de cada una levanta una
    # escama; por el hueco de debajo asoma savia cerca de los adoquines.
    for j in range(3):
        origen = fase + j*TAU/3 + .79
        alto = (.31, .43, .28)[(j+variante)%3]
        def ang(u):
            return origen + signo*(.43*u - .19*u*u)
        def escama(u):
            z = alto*u
            a = ang(u)
            distancia = radio(z/altura)*.85 + .044*(1-u)**1.3 + .063*u*u
            return eje(z/altura) + Vector((math.cos(a)*distancia, math.sin(a)*distancia, 0))
        lamina(escama, lambda u: .082*(1-u)**.68, lambda u:.032*(1-u)**.8,
               ang, 1 if j==0 else 2, True, (0,.23,.5,.72,.9), nervadura=True)
    return talla.objeto("RaizIrrupcion_" + "ABC"[variante], altura)

def crear_oleaje(pieza, variante, escala_xy):
    # Integramos la tangente de la fibra doblada. Una traslación horizontal
    # directa estiraría la madera y no inclinaría los biseles ni las horquillas.
    puntos, altura, _, signo = FORMAS[variante]
    segmentos = 72
    matriz_base = []
    for n in range(segmentos + 1):
        t = n / segmentos
        x, y = interpolar(puntos, t)
        matriz_base.append(Vector((x * escala_xy[0], y * escala_xy[1], altura * t)))

    angulo = (.4, -.7, 1.2)[variante]
    lateral = Vector((math.cos(angulo), math.sin(angulo), 0.))
    transversal = Vector((-lateral.y, lateral.x, 0.))
    vertical = Vector((0., 0., 1.))
    pieza.shape_key_add(name="Basis")
    for fase in range(4):
        pose = pieza.shape_key_add(name=f"Oleaje{fase+1:02d}")
        orientaciones = []
        doblada = [matriz_base[0].copy()]
        for n in range(segmentos + 1):
            t = n / segmentos
            h = max(0., (t - .10) / .90)
            mezcla = min(1., h*7)
            envolvente = mezcla*mezcla*(3 - 2*mezcla) * h**.62
            paso = fase * math.pi/2 - 4.60*h
            arco = Quaternion(transversal, 1.0 * envolvente * math.cos(paso))
            torsion = Quaternion(vertical, signo * .23 * envolvente * math.sin(paso + .4))
            perfil = Quaternion(lateral, .42 * envolvente * math.sin(paso + .2))
            rotacion = arco @ perfil @ torsion
            if n > 0:
                media = orientaciones[-1].slerp(rotacion, .5)
                doblada.append(doblada[-1] + media @ (matriz_base[n] - matriz_base[n-1]))
            orientaciones.append(rotacion)
        for vertice in pieza.data.vertices:
            if vertice.co.z <= .105*altura:
                continue
            s = min(segmentos, max(0., vertice.co.z / altura * segmentos))
            n = min(segmentos-1, int(s))
            u = s-n
            centro = matriz_base[n].lerp(matriz_base[n+1], u)
            curvatura = orientaciones[n].slerp(orientaciones[n+1], u)
            pose.data[vertice.index].co = doblada[n].lerp(doblada[n+1],u) + curvatura @ (vertice.co-centro)

piezas = [raiz(i) for i in range(3)]
# Centrar el pivote sobre la perforación, manteniendo la altura y toda la malla local.
for variante, pieza in enumerate(piezas):
    escala_xy = [1.,1.]
    for eje_horizontal in (0, 1):
        extremos = [v.co[eje_horizontal] for v in pieza.data.vertices]
        ancho = max(extremos) - min(extremos)
        if ancho > .68:
            escala_xy[eje_horizontal] = .68 / ancho
            for v in pieza.data.vertices:
                v.co[eje_horizontal] *= .68 / ancho
    pieza.data.update()
    crear_oleaje(pieza, variante, escala_xy)
    pieza.data.calc_loop_triangles()
    print(f"{pieza.name}: {len(pieza.data.loop_triangles)} triángulos", flush=True)

bpy.ops.object.select_all(action="DESELECT")
for pieza in piezas:
    pieza.select_set(True)
bpy.context.view_layer.objects.active = piezas[0]
# Exportar fuera de Assets evita que Unity importe el archivo mientras se escribe.
with TemporaryDirectory(dir=FUENTE) as trabajo:
    temporal = Path(trabajo) / FBX.name
    bpy.ops.export_scene.fbx(filepath=str(temporal), use_selection=True, object_types={"MESH"},
                             mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True,
                             bake_anim=False, add_leaf_bones=False, path_mode="STRIP")
    os.replace(temporal, FBX)

# El taller permite previsualizar el frente de luz sin cargar Unity. El FBX
# ya exportado lleva los cuatro materiales y las UV, y el juego mueve el frente
# con el reloj de cada boca.
savia = MATERIALES[3]
nodos = savia.node_tree.nodes
enlazar = savia.node_tree.links.new
bsdf = nodos.get("Principled BSDF")
uv = nodos.new("ShaderNodeTexCoord")
separar = nodos.new("ShaderNodeSeparateXYZ")
enlazar(uv.outputs["UV"], separar.inputs[0])
frente = nodos.new("ShaderNodeValue")
frente.label = "La savia sube desde la grieta"
for frame, valor in ((1,-.23),(20,1.23),(41,1.23)):
    frente.outputs[0].default_value = valor
    frente.outputs[0].keyframe_insert(data_path="default_value", frame=frame)
delta = nodos.new("ShaderNodeMath"); delta.operation = "SUBTRACT"
enlazar(separar.outputs["Y"], delta.inputs[0]); enlazar(frente.outputs[0],delta.inputs[1])
distancia = nodos.new("ShaderNodeMath"); distancia.operation = "ABSOLUTE"
enlazar(delta.outputs[0],distancia.inputs[0])
rampa = nodos.new("ShaderNodeValToRGB"); rampa.color_ramp.interpolation = "EASE"
rampa.color_ramp.elements[0].color = (1.,.81,.33,1)
rampa.color_ramp.elements[1].position = .28
rampa.color_ramp.elements[1].color = (.73,.12,.012,1)
rampa.color_ramp.elements.new(.15).color = (1.,.36,.033,1)
enlazar(distancia.outputs[0],rampa.inputs[0])
enlazar(rampa.outputs[0],bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 2.5

# La escena de taller coloca los tres diseños en fila y conserva la cámara de revisión.
for i, pieza in enumerate(piezas):
    pieza.location.x = (i-1)*1.12
bpy.ops.mesh.primitive_plane_add(size=200)
suelo = bpy.context.object
suelo.name = "Suelo de revisión"
suelo.location.z = -.008
suelo.data.materials.append(material("Pizarra de taller","453d52",.96))

def mirar(obj, punto):
    obj.rotation_euler = (Vector(punto)-obj.location).to_track_quat("-Z","Y").to_euler()

bpy.ops.object.camera_add(location=(.9,-5.8,3.9))
cam = bpy.context.object
mirar(cam,(0,.07,.67))
cam.data.type = "ORTHO"
cam.data.ortho_scale = 3.95
escena = bpy.context.scene
escena.camera = cam
def luz(nombre, xyz, intensidad, tamano, color):
    bpy.ops.object.light_add(type="AREA", location=xyz)
    obj = bpy.context.object
    obj.name = nombre
    obj.data.energy = intensidad
    obj.data.shape = "DISK"
    obj.data.size = tamano
    obj.data.color = color
    mirar(obj,(0, 0, .7))

luz("Luz de talla",(-3,-4,5),490,4,(1,.86,.74))
luz("Rebote frío",(3,-1,2.7),240,3,(.70,.76,1))
luz("Perfil",(.3,3,4),470,3,(1,.87,.72))
escena.world = bpy.data.worlds.new("Taller")
escena.world.use_nodes = True
escena.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.23,.21,.25,1)
escena.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .40
escena.render.engine = "CYCLES"
escena.cycles.samples = 20
escena.cycles.use_denoising = True
escena.render.resolution_x = 990
escena.render.resolution_y = 515
escena.render.resolution_percentage = 100
escena.render.image_settings.file_format = "JPEG"
escena.render.image_settings.quality = 92
escena.render.filepath = "//raices-vivas-v3.jpg"
bpy.ops.object.select_all(action="DESELECT")
piezas[0].select_set(True)
bpy.context.view_layer.objects.active = piezas[0]
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_perspective = "CAMERA"
        area.spaces.active.shading.color_type = "MATERIAL"
        area.spaces.active.overlay.show_overlays = False
# Un ciclo editable en el taller permite revisar cómo se propaga la flexión hasta las puntas.
# El juego controla esas mismas cuatro poses con el reloj local de cada boca.
escena.frame_start = 1
escena.frame_end = 40
escena.render.fps = 30
for variante, pieza in enumerate(piezas):
    poses = list(pieza.data.shape_keys.key_blocks)[1:]
    for frame in range(1,42):
        angulo = (frame-1)/40 * TAU - variante*.75
        for indice, pose in enumerate(poses):
            pose.value = .90 * max(0., math.cos(angulo - indice*math.pi/2))
            pose.keyframe_insert(data_path="value", frame=frame)
escena.frame_set(9)
bpy.ops.wm.save_as_mainfile(filepath=str(FUENTE/"raices-vivas-v3.blend"), compress=True)
bpy.ops.render.render(write_still=True)
