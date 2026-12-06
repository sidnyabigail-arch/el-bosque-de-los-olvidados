"""Anima la copia articulada v1 del Conservador. Ejecutar Blender con el .blend v1 abierto;
los argumentos tras -- son la nueva escena .blend y el FBX de salida.
"""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector


escena = bpy.context.scene
rig = next(obj for obj in escena.objects if obj.type == "ARMATURE")
malla = next(obj for obj in escena.objects if obj.type == "MESH")
rig.animation_data.action = None
for accion in list(bpy.data.actions):
    bpy.data.actions.remove(accion)
for h in rig.pose.bones:
    h.rotation_quaternion = Quaternion()
bpy.context.view_layer.objects.active = rig
# El FBX anima la jerarquía existente, incluida la malla que ya está en el Sandbox.
# El faldón conserva los pesos de Base y la parte alta recibe el giro compuesto del torso.


def giro(eje, angulo):
    return Quaternion(eje, math.radians(angulo))


def torso(flexion, ladeo, rumbo):
    return giro((0,0,1),rumbo) @ giro((0,1,0),ladeo) @ giro((1,0,0),flexion)


ultimo = {}


def aplicar(nombre, rotacion, frame):
    h = rig.pose.bones[nombre]
    base = h.bone.matrix_local.to_quaternion()
    q = base.inverted() @ rotacion @ base
    if nombre in ultimo:
        q.make_compatible(ultimo[nombre])
    ultimo[nombre] = q
    h.rotation_quaternion = q
    h.keyframe_insert(data_path="rotation_quaternion",frame=frame,group=nombre)


def punteria(nombre, elevado, hacia_frente, signo):
    elev, frente = map(math.radians,(elevado,hacia_frente))
    vector = Vector((signo*math.cos(frente)*math.cos(elev),-math.sin(frente)*math.cos(elev),math.sin(elev)))
    hueso = rig.data.bones[nombre]
    reposo = (hueso.tail_local - hueso.head_local).normalized()
    return reposo.rotation_difference(vector), vector


def brazo(frame, lado, postura):
    # Altura y rumbo del brazo y el antebrazo en el espacio del pecho, y apertura de la muñeca.
    alto, rumbo, alto_codo, rumbo_codo, muneca = postura
    signo = -1 if lado=="D" else 1
    hombro, _ = punteria("Brazo_"+lado, alto, rumbo, signo)
    codo, eje = punteria("Antebrazo_"+lado, alto_codo, rumbo_codo, signo)
    aplicar("Brazo_"+lado,hombro,frame)
    aplicar("Antebrazo_"+lado,hombro.inverted()@codo,frame)
    aplicar("Mano_"+lado,codo.inverted()@giro(eje,signo*muneca)@codo,frame)


derecha = (-54,18,-64,48,-10)
izquierda = (-49,25,-50,66,6)


def pose(frame, d=derecha, i=izquierda, cintura=(0,0,0), pecho=(0,0,0), cara=(0,0,0), copa=(0,0)):
    aplicar("Torso", torso(*cintura) @ torso(*pecho), frame)
    # Las ramas de la corona acompañan a la máscara al abrir/cerrar la orden.
    cabeceo = 0.15 * (copa[0] + copa[1])
    ladeo = 0.14 * (copa[1] - copa[0])
    aplicar("Cabeza", torso(cara[0] - cabeceo, cara[1] + ladeo, cara[2]), frame)
    brazo(frame,"D",d)
    brazo(frame,"I",i)


def gesto(nombre):
    act=bpy.data.actions.new(nombre)
    rig.animation_data.action=act
    act.use_fake_user=True
    ultimo.clear()
    return act


reposo=gesto("Reposo")
pose(1)
pose(18, (-44,22,-54,65,-15),(-45,28,-47,70,9),(-1,-1,2),(-3,-1,2),(-3,0,-3),(4,3))
pose(36, (-41,26,-47,71,-21),(-46,25,-50,62,14),(-2,-1,1),(-3,0,4),(0,-2,5),(7,6))
pose(53, (-48,24,-55,62,-11),(-52,21,-57,54,5),(1,1,-2),(2,1,-3),(3,1,5),(1,2))
pose(73)

gesto("Irrupcion")
pose(1)
pose(5, (-11,18,31,37,-28),(-58,10,-54,38,8),(-2,3,-4),(-4,2,-7),(-8,-2,10),(1,4))
alzada=(43,14,72,57,-28)
pose(10, alzada,(-47,0,-53,15,18),(-4,6,-8),(-9,4,-11),(-9,-5,13),(10,4))
pose(12, (51,15,69,66,-32),(-43,0,-51,13,16),(-5,8,-10),(-10,4,-10),(-4,-3,14),(12,6))
# Cuatro fotogramas entre la máxima extensión y el sello de la orden en el suelo.
estampa=(-29,51,-68,75,31)
pose(14, estampa,(0,-9,-21,15,30),(11,-7,6),(16,-5,14),(7,3,-13),(-6,8))
pose(17,(-35,59,-75,77,24),(-5,-8,-22,14,26),(13,-7,7),(17,-5,15),(8,1,-12),(-8,7))
pose(21,(-26,51,-49,74,14),(-23,3,-39,20,12),(8,-4,4),(7,-3,7),(0,0,-6),(2,5))
pose(29)

gesto("Barrido")
pose(1)
pose(5, (-16,-18,-4,-7,-27),(-26,54,-20,92,26),(0,5,-16),(-3,5,-13),(1,0,17),(5,1))
# Se recoge a la derecha, deja la línea horizontal expuesta y cruza la frente de la plataforma.
pose(11, (2,-30,13,-15,-44),(-15,62,4,110,34),(-4,8,-24),(-2,6,-22),(0,-3,27),(10,-5))
pose(14,(2,-25,12,-16,-46),(-12,59,3,101,34),(-3,7,-21),(-1,4,-19),(1,-2,25),(9,-3))
pose(17,(3,62,6,97,29),(8,-18,-8,-25,-16),(4,-5,21),(5,-8,23),(-3,5,-28),(-4,10))
pose(20,(0,73,-3,114,36),(1,-29,-12,-30,-25),(4,-7,27),(5,-8,26),(-3,3,-29),(-6,11))
pose(25,(-16,56,-17,92,20),(-22,-4,-29,-7,-12),(2,-3,14),(1,-4,13),(1,2,-14),(2,6))
pose(33)

gesto("Cerco")
pose(1)
pose(6,(-10,18,5,43,-20),(-10,18,5,43,-20),(0,0,0),(-4,0,0),(-2,0,0),(5,5))
pose(13,(35,12,56,30,-32),(35,12,56,30,-32),(-3,0,0),(-5,0,0),(-12,0,0),(15,15))
pose(17,(53,10,70,55,-37),(53,10,70,55,-37),(-4,0,0),(-6,0,0),(-9,0,0),(17,17))
# Las manos se cierran hacia el centro del arco mientras baja la máscara.
pose(20,(23,35,35,123,40),(23,35,35,123,40),(4,0,0),(6,0,0),(9,0,0),(-9,-9))
pose(24,(21,40,26,130,49),(21,40,26,130,49),(5,0,0),(6,0,0),(12,0,0),(-11,-11))
pose(30,(0,32,-8,66,15),(0,32,-8,66,15),(2,0,0),(3,0,0),(4,0,0),(2,2))
pose(37)

gesto("Embate")
pose(1)
# La corona y el hombro derecho se adelantan. El antebrazo izquierdo protege el pecho.
pose(6,(-34,-10,-48,-19,25),(-19,64,10,128,-32),(3,5,-8),(7,7,-8),(4,-9,10),(0,-4))
pose(10,(-35,-30,-53,-22,43),(-8,72,11,148,-40),(5,10,-12),(8,5,-7),(8,-13,13),(-4,-9))
pose(12,(-38,-32,-57,-20,41),(-11,69,14,144,-40),(5,10,-12),(9,7,-9),(7,-15,16),(-4,-9))
pose(13,(-22,-52,-52,-38,16),(-7,67,-8,139,-30),(11,-7,9),(13,-8,9),(-9,14,-12),(-10,7))
pose(17,(-19,-57,-47,-44,8),(-4,69,-11,133,-29),(12,-8,11),(15,-9,10),(-13,14,-15),(-10,7))
pose(22,(-19,-53,-44,-44,7),(-4,65,-15,126,-22),(10,-8,10),(13,-8,12),(-14,13,-19),(-5,6))
pose(25,(-10,-9,2,26,34),(-18,26,-14,62,7),(-8,4,6),(-5,4,10),(2,-7,-9),(7,4))
pose(28,(-13,7,-17,33,19),(-22,21,-19,57,2),(-6,2,2),(-3,2,5),(0,-3,-5),(3,2))
pose(33)

gesto("Despertar")
pose(1)
pose(8,(-36,46,16,127,10),(-36,46,16,127,10),(4,0,0),(10,0,0),(14,0,0),(-9,-9))
pose(14,(-25,49,23,133,18),(-25,49,23,133,18),(6,0,0),(13,0,0),(17,0,0),(-12,-12))
pose(18,(18,-13,16,-21,-37),(18,-13,16,-21,-37),(-4,0,0),(-14,0,0),(-16,0,0),(19,19))
pose(24,(19,-9,23,-17,-39),(19,-9,23,-17,-39),(-5,0,0),(-12,0,0),(-15,0,0),(17,17))
pose(30,(-4,5,-13,12,-20),(-4,5,-13,12,-20),(-2,0,0),(-6,0,0),(-5,0,0),(9,9))
pose(37)

gesto("Cesion")
pose(1)
pose(12,(-19,43,20,116,15),(-53,10,-57,34,-8),(3,2,-7),(4,2,-7),(10,-3,-12),(-4,1))
pose(23,(-22,48,27,117,21),(-43,29,-32,68,-5),(5,2,-7),(5,3,-10),(14,-4,-11),(-5,1))
pose(33,(0,48,-10,72,-42),(-11,28,-12,49,-30),(3,-1,0),(1,0,1),(-1,1,2),(5,6))
pose(42,(-20,22,-34,31,-32),(-16,20,-34,35,-32),(7,0,0),(9,0,0),(8,0,0),(5,5))
pose(54,(-47,12,-70,19,-6),(-46,12,-71,25,4),(12,0,0),(12,0,0),(16,0,0),(-7,-7))
pose(61,(-48,12,-72,19,-5),(-47,12,-71,25,4),(12,0,0),(13,0,0),(16,0,0),(-8,-8))

rig.animation_data.action=reposo
escena.frame_set(1)
escena.frame_end=73
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
malla.select_set(True)
bpy.context.view_layer.objects.active=rig
salida,fbx=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(salida.resolve()),compress=True)
bpy.ops.export_scene.fbx(filepath=str(fbx.resolve()),use_selection=True,add_leaf_bones=False,axis_forward="-Z",axis_up="Y",
    apply_scale_options="FBX_SCALE_ALL",bake_anim_use_nla_strips=False,bake_anim_use_all_actions=True,
    bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0.0,path_mode="STRIP")
