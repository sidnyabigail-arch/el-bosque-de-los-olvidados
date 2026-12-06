"""Prepara el modelo de Nara con sus cuatro gestos de aldea y el bastón de Nara v1.

blender -b -P Art/scripts/nara_tripo.py -- Art/Personajes/nara/nara_tripo_v1.blend <carpeta-FBX>
En la carpeta de destino escribe Nara.fbx y su atlas de color NaraTripo.png.
El original en T y la escena anterior de Nara se conservan como fuentes.
"""
from pathlib import Path
import sys
from math import cos, pi, radians, sin, sqrt

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from personaje_base import argumentos, esqueleto_chibi, reposo_rig

RAIZ = Path(__file__).resolve().parents[2]
ORIGINAL = RAIZ / 'Art/Personajes/nara/tripo/nara_tripo.glb'
REFERENCIA = RAIZ / 'Art/Personajes/nara/nara_v1.blend'
ESCALA = .90
args = argumentos()
blend = Path(args[0]).resolve()
destino = Path(args[1]).resolve()
destino.mkdir(parents=True, exist_ok=True)
blend.parent.mkdir(parents=True, exist_ok=True)


def rampa(desde, hasta, valor):
    u = min(1., max(0., (valor - desde) / (hasta - desde)))
    return u * u * (3. - 2. * u)


def repartir(nombres, coordenadas, valor):
    """Interpola entre las dos articulaciones que rodean la coordenada."""
    for i, limite in enumerate(coordenadas[1:]):
        if valor <= limite:
            t = rampa(coordenadas[i], limite, valor)
            return {nombres[i]: 1-t, nombres[i+1]: t}
    return {nombres[-1]: 1.}


def mezclar(a, b, t):
    return {h: a.get(h, 0.)*(1-t) + b.get(h, 0.)*t for h in a.keys() | b.keys()}


def pesos(x, y, z):
    """Gafas y cara siguen el cráneo. La falda recibe una fracción del paso de ambos muslos."""
    lado = 'Left' if x > 0 else 'Right'
    ax = abs(x)
    pecho = repartir(('Hips', 'Spine', 'Spine1', 'Neck', 'Head'), (.24,.38,.535,.64,.71), z)
    if z > .67:
        oreja = 'Oreja.L' if x > 0 else 'Oreja.R'
        return mezclar(pecho, {oreja: 1.}, rampa(.955,1.034,z)*rampa(.056,.108,ax))
    if .22 < z < .47 and y > .115:
        cola = repartir(('Hips','Tail1','Tail2','Tail3'), (.125,.197,.309,.424), y)
        return mezclar(pecho, cola, rampa(.124,.19,y))
    if z < .295:
        pie = repartir((lado+'ToeBase', lado+'Foot'), (-.112,-.055), y)
        pierna = mezclar(pie, {lado+'Leg':1.}, rampa(.04,.08,z))
        pierna = mezclar(pierna, {lado+'UpLeg':1.}, rampa(.074,.155,z))
        pierna = mezclar(pierna, {'Hips':1.}, .65*rampa(.075,.13,z) + .35*rampa(.16,.29,z))
        # El centro del delantal acompaña la cadera sin abrir la costura al separar las patas.
        return mezclar(pierna, {'Hips':1.}, (1-rampa(.007,.083,ax))*rampa(.06,.10,z))
    brazo = repartir(('Spine1',lado+'Shoulder', lado+'Arm',lado+'ForeArm',lado+'Hand'),
                     (.055,.125,.207,.329,.425), ax)
    influencia = rampa(.415,.558,z)*rampa(.045,.145,ax)
    return mezclar(pecho, brazo, influencia)


def crear_rig():
    puntos = esqueleto_chibi(cadera=.227,columna=.335,pecho=.472,cuello=.621,base_cabeza=.689,craneo=.948,
        clavicula=(.047,.6),hombro=(.134,-.005,.608),codo=(.284,-.017,.61),muneca=(.412,-.039,.602),
        fin_mano=(.49,-.051,.605),pierna_x=.079,rodilla=(.079,-.015,.131),tobillo=(.08,.004,.051),
        dedos=(.08,-.082,.031),punta=(.08,-.122,.026),oreja=((.105,.018,.952),(.144,.026,1.066)),
        cola=((0,.125,.318),(.001,.235,.319),(-.006,.33,.339),(-.012,.457,.378)))
    datos = bpy.data.armatures.new('Nara_Rig')
    rig = bpy.data.objects.new('Nara', datos)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for nombre, (inicio, fin, padre) in puntos.items():
        h = datos.edit_bones.new(nombre)
        h.head, h.tail = Vector(inicio)*ESCALA, Vector(fin)*ESCALA
    for nombre, (_, _, padre) in puntos.items():
        if padre:
            datos.edit_bones[nombre].parent = datos.edit_bones[padre]
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def poner_modificador(cuerpo, rig):
    modificador = cuerpo.modifiers.new('Esqueleto de Nara', 'ARMATURE')
    modificador.object = rig
    modificador.use_deform_preserve_volume = True
    return modificador


def preparar_reposo(cuerpo, rig):
    # Los destinos se expresan en el espacio del personaje. El brazo izquierdo descansa al lado
    # de la falda y el derecho se dobla para que la palma repose sobre el pomo.
    orientaciones = {
        'LeftArm':(.44,-.12,-.89), 'LeftForeArm':(.17,-.51,-.84), 'LeftHand':(.055,-.46,-.89),
        'RightArm':(-.52,-.17,-.84), 'RightForeArm':(.10,-.93,-.35), 'RightHand':(.33,-.88,-.30)
    }
    for nombre, objetivo in orientaciones.items():
        h = rig.pose.bones[nombre]
        actual = (h.tail-h.head).normalized()
        m = h.matrix.copy()
        q = actual.rotation_difference(Vector(objetivo).normalized())
        giro = q @ m.to_quaternion()
        h.matrix = Matrix.LocRotScale(h.head.copy(), giro, m.to_scale())
        bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = cuerpo
    bpy.ops.object.modifier_apply(modifier=cuerpo.modifiers[0].name)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    poner_modificador(cuerpo,rig)


def mantener_apoyo(rig, muneca, giro_mano):
    """Mantiene en tierra la contera durante los gestos de conversación y reposo."""
    brazo, antebrazo, mano = [rig.pose.bones[n] for n in ('RightArm','RightForeArm','RightHand')]
    hombro = brazo.head.copy()
    direccion = muneca - hombro
    longitud = direccion.length
    direccion.normalize()
    largo_a, largo_b = brazo.length, antebrazo.length
    distancia = min(longitud, largo_a+largo_b-.00001)
    proyeccion = (distancia*distancia + largo_a*largo_a - largo_b*largo_b) / (2*distancia)
    altura = sqrt(max(0., largo_a*largo_a - proyeccion*proyeccion))
    flexion = brazo.tail - hombro
    flexion -= direccion * flexion.dot(direccion)
    codo = hombro + direccion*proyeccion + flexion.normalized()*altura
    for hueso, hacia in ((brazo,codo), (antebrazo,muneca)):
        m = hueso.matrix.copy()
        arco = (hueso.tail-hueso.head).normalized().rotation_difference((hacia-hueso.head).normalized())
        hueso.matrix = Matrix.LocRotScale(hueso.head.copy(),arco@m.to_quaternion(),m.to_scale())
        bpy.context.view_layer.update()
    mano.matrix = Matrix.LocRotScale(mano.head.copy(),giro_mano,mano.matrix.to_scale())
    bpy.context.view_layer.update()


def traer_baston_y_gestos(rig):
    # Se conserva el objeto que modeló el proyecto, incluidos su puño, su contera y sus ranuras de material.
    with bpy.data.libraries.load(str(REFERENCIA), link=False) as (src, dst):
        dst.objects = ['Nara_Baston']
    baston = dst.objects[0]
    bpy.context.collection.objects.link(baston)
    anterior = baston.parent
    baston.parent = None
    baston.matrix_world = Matrix.Identity(4)
    reposo_rig(rig)
    mano = rig.data.bones['RightHand']
    apoyo = mano.head_local.lerp(mano.tail_local,.66)
    centro_original = Vector((-.073,-.185,.347))
    escala = (apoyo.z-.002) / centro_original.z
    ubicacion = Matrix.Translation(apoyo-centro_original*escala-Vector((0.,0.,.0011))) @ Matrix.Diagonal((escala,escala,escala,1.))
    baston.parent, baston.parent_type, baston.parent_bone = rig, 'BONE','RightHand'
    bpy.context.view_layer.update()
    baston.matrix_world = ubicacion
    bpy.context.view_layer.update()
    # Las curvas de la versión antigua usan los ejes locales de su pose de reposo. Reexpresarlas
    # mediante la orientación de los huesos de los dos rigs conserva el gesto en espacio del gato.
    if anterior is None:
        raise ValueError('El bastón dejó de estar vinculado al rig de referencia.')
    with bpy.data.libraries.load(str(REFERENCIA), link=False) as (src, dst):
        dst.actions = ['Caminar','Hablar','Reposo','Senalar']
    bpy.context.collection.objects.link(anterior)
    anteriores = list(dst.actions)
    rig.animation_data_create()
    anterior.animation_data_create()
    escena = bpy.context.scene
    for original in anteriores:
        nombre = original.name.split('.')[0]
        original.name = 'Referencia_'+nombre
        nueva = bpy.data.actions.new(nombre)
        nueva.use_fake_user = True
        rig.animation_data.action = nueva
        anterior.animation_data.action = original
        ultimo = round(original.frame_range[1])
        for frame in range(ultimo+1):
            escena.frame_set(frame)
            for h in rig.pose.bones:
                ref = anterior.pose.bones[h.name]
                base_ref = ref.bone.matrix_local.to_quaternion()
                base_nueva = h.bone.matrix_local.to_quaternion()
                cambio = base_nueva.inverted() @ base_ref
                h.rotation_mode = 'QUATERNION'
                h.rotation_quaternion = cambio @ ref.matrix_basis.to_quaternion() @ cambio.inverted()
                h.keyframe_insert('rotation_quaternion',frame=frame,group=h.name)
                if h.name == 'Hips':
                    h.location = cambio @ ref.location
                    h.keyframe_insert('location',frame=frame,group=h.name)
            bpy.context.view_layer.update()
            destino_mano = mano.head_local.copy()
            if nombre == 'Caminar':
                # La contera acompaña el paso de vuelta y se alza al adelantar el bastón.
                paso = sin(2*pi*frame/ultimo)
                destino_mano += Vector((0., .021*paso, .023*max(0.,-paso)**2))
            mantener_apoyo(rig,destino_mano,mano.matrix_local.to_quaternion())
            for hueso in ('RightArm','RightForeArm','RightHand'):
                rig.pose.bones[hueso].keyframe_insert('rotation_quaternion',frame=frame,group=hueso)
        anterior.animation_data.action=None
        bpy.data.actions.remove(original)
    bpy.data.objects.remove(anterior,do_unlink=True)
    return baston


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=str(ORIGINAL))
cuerpo = next(o for o in bpy.context.scene.objects if o.type=='MESH')
cuerpo.name = 'Nara_Malla'
cuerpo.data.transform(Matrix.Diagonal((ESCALA,ESCALA,ESCALA,1.)) @ cuerpo.matrix_world)
cuerpo.parent = None
cuerpo.matrix_world = Matrix.Identity(4)
for obj in list(bpy.context.scene.objects):
    if obj != cuerpo:
        bpy.data.objects.remove(obj,do_unlink=True)
# La mano abierta del original en T se cierra ligeramente alrededor del puño.
# Una curva continua conserva el grosor de las falanges y sus UV.
for v in cuerpo.data.vertices:
    x, y, z = v.co/ESCALA
    if x < -.436:
        radio = .08/radians(62.)
        angulo = (-x-.436)/radio
        espesor = z-.606
        v.co.x = (-.436 - sin(angulo)*(radio+espesor))*ESCALA
        v.co.z = (.606 + cos(angulo)*(radio+espesor)-radio)*ESCALA
material = cuerpo.data.materials[0]
material.name = 'NaraTripo'
mapa = next(n for n in material.node_tree.nodes if n.type=='TEX_IMAGE' and any(e.to_socket.name=='Base Color' for e in n.outputs['Color'].links))
atlas = mapa.image
atlas.name = 'NaraTripo'
atlas.scale(2048,2048)
atlas.filepath_raw = str(destino/'NaraTripo.png')
atlas.file_format='PNG'
atlas.save()
atlas.pack()
atlas.filepath = "//NaraTripo.png"
rig=crear_rig()
grupos={h.name:cuerpo.vertex_groups.new(name=h.name) for h in rig.data.bones}
for v in cuerpo.data.vertices:
    w = sorted(pesos(*(v.co/ESCALA)).items(), key=lambda p:p[1], reverse=True)
    w = [(h,p) for h,p in w[:4] if p>.001]
    suma = sum(p for h,p in w)
    for h,p in w: grupos[h].add([v.index],p/suma,'REPLACE')
cuerpo.parent = rig
poner_modificador(cuerpo,rig)
preparar_reposo(cuerpo,rig)
baston=traer_baston_y_gestos(rig)
reposo_rig(rig)
bpy.context.scene.frame_set(0)
bpy.ops.object.select_all(action='DESELECT')
for o in (rig,cuerpo,baston): o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True,relative_remap=False)
bpy.ops.export_scene.fbx(filepath=str(destino/'Nara.fbx'), use_selection=True,object_types={'MESH','ARMATURE'},
    mesh_smooth_type='FACE',apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,
    add_leaf_bones=False,use_armature_deform_only=True,bake_anim=True,bake_anim_use_all_actions=True,
    bake_anim_use_nla_strips=False,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0.,path_mode='STRIP')
print('EXPORTADO',blend, len(rig.data.bones), len(cuerpo.data.vertices),list(a.name for a in bpy.data.actions))
