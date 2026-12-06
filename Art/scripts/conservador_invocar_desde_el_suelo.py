"""Planta la palma derecha del Conservador para invocar la falla.
Abrir conservador_sandbox_v2.blend en Blender y pasar tras -- la copia .blend y el FBX.
"""
from math import pi, radians, sin, sqrt
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

escena = bpy.context.scene
rig = next(o for o in escena.objects if o.type == "ARMATURE")
malla = next(o for o in escena.objects if o.type == "MESH")
huesos = rig.pose.bones
fuente = bpy.data.actions["Irrupcion"]
reposo = bpy.data.actions["Reposo"]


def pose_de(accion, frame):
    rig.animation_data.action = accion
    escena.frame_set(frame)
    return {h.name: h.rotation_quaternion.copy() for h in huesos}


quieto = pose_de(reposo, 1)
inspiracion = pose_de(fuente, 8)
rig.animation_data.action = None
bpy.data.actions.remove(fuente)
accion = bpy.data.actions.new("Irrupcion")
accion.use_fake_user = True
rig.animation_data.action = accion
for h in huesos:
    h.matrix_basis = Matrix.Identity(4)


def eje(vector, grados):
    return Quaternion(vector, radians(grados))


def torso(flexion, lado, giro):
    return eje((0, 0, 1), giro) @ eje((0, 1, 0), lado) @ eje((1, 0, 0), flexion)


def orientar(nombre, rotacion_modelo, rotacion_padre):
    """Convierte la rotación desde la pose de reposo al espacio local de este hueso."""
    base = rig.data.bones[nombre].matrix_local.to_quaternion()
    return base.inverted() @ rotacion_padre.inverted() @ rotacion_modelo @ base


def direccion(nombre, hacia):
    hueso = rig.data.bones[nombre]
    return (hueso.tail_local - hueso.head_local).normalized().rotation_difference(hacia.normalized())


# El vacío está en la cara inferior de la palma, entre muñeca y nudillos.
palma_reposo = Vector((-1.184, -.023, 2.282))
mano = huesos["Mano_D"]
marca = bpy.data.objects.new("ContactoPalma", None)
escena.collection.objects.link(marca)
marca.empty_display_type = "SPHERE"
marca.empty_display_size = .032
marca.parent = rig
marca.parent_type = "BONE"
marca.parent_bone = mano.name
desde_punta = mano.bone.matrix_local.copy()
desde_punta.translation = mano.bone.tail_local
marca.matrix_basis = desde_punta.inverted() @ Matrix.Translation(palma_reposo)

# Cuerpo en cuclillas. El extremo del faldón se queda plantado.
agache = torso(38, -39, -9)
hombro_fijo = Vector((-.5809, -.8377, .66))
torso_bone = huesos["Torso"].bone
pivote = torso_bone.head_local
avance = hombro_fijo - pivote - agache @ (huesos["Brazo_D"].bone.head_local - pivote)
hombro = hombro_fijo
mano_plana = eje((0, 0, 1), 67)
centro = (huesos["Mano_D"].bone.head_local - palma_reposo)
# En el contacto, los dedos continúan hacia la rotura y el pulgar queda hacia fuera.
destino_palmar = Vector((hombro.x - .12, hombro.y - .38, .015))
muneca = destino_palmar + mano_plana @ centro
trayecto = muneca - hombro
brazo, antebrazo = [huesos[n].bone.length for n in ("Brazo_D", "Antebrazo_D")]
distancia = trayecto.length
if not abs(brazo - antebrazo) < distancia < brazo + antebrazo:
    raise ValueError(f"Palma fuera del alcance del brazo: {distancia:g} m")
eje_brazo = trayecto.normalized()
polo = Vector((-.85, .38, .08))
costado = (polo - eje_brazo * polo.dot(eje_brazo)).normalized()
hasta_codo = (brazo**2 - antebrazo**2 + distancia**2) / (2 * distancia)
codo = hombro + eje_brazo * hasta_codo + costado * sqrt(brazo**2 - hasta_codo**2)
r_brazo = direccion("Brazo_D", codo - hombro)
r_antebrazo = direccion("Antebrazo_D", muneca - codo)

suelo = dict(quieto)
suelo["Torso"] = orientar("Torso", agache, Quaternion())
suelo["Brazo_D"] = orientar("Brazo_D", r_brazo, agache)
suelo["Antebrazo_D"] = orientar("Antebrazo_D", r_antebrazo, r_brazo)
suelo["Mano_D"] = orientar("Mano_D", mano_plana, r_antebrazo)
suelo["Cabeza"] = orientar("Cabeza", torso(9, -12, 8), agache)
# El brazo libre se extiende hacia atrás para abrir la silueta y contrapesar el pecho.
r_izq = direccion("Brazo_I", Vector((.83, .37, .35)))
r_codo = direccion("Antebrazo_I", Vector((.68, .29, .56)))
suelo["Brazo_I"] = orientar("Brazo_I", r_izq, agache)
suelo["Antebrazo_I"] = orientar("Antebrazo_I", r_codo, r_izq)
suelo["Mano_I"] = orientar("Mano_I", r_codo @ eje((1,0,0), -16), r_codo)

# Los frames 9–29 dejan la palma quieta. La máscara sigue la onda mientras brota la madera.
llaves = [
    (1, quieto, quieto, 0, 0, 0),
    (3, quieto, inspiracion, .74, -.045, 0),
    (4, quieto, inspiracion, 1, -.05, 0),
    (6, inspiracion, suelo, .40, .36, 0),
    (8, inspiracion, suelo, .90, .89, 0),
    *((f, suelo, suelo, 1, 1, -9 * (f - 9) / 20) for f in range(9, 30)),
    (31, suelo, quieto, .10, .88, -8),
    (35, suelo, quieto, .63, .35, -5),
    (38, suelo, quieto, .93, .05, -1),
    (40, quieto, quieto, 1, 0, 0),
]
anterior = {}
for frame, antes, despues, mezcla, hundimiento, mirada in llaves:
    traslado = avance
    if 9 <= frame <= 29:
        # Respira apoyado sobre el hombro. Compensar ese pivote fija muñeca y dedos al adoquín.
        pulso = sin(pi * (frame - 9) / 20) ** 2
        inclinado = torso(38 + 3.2 * pulso, -39 + 4 * pulso, -9 - 2 * pulso)
        traslado = hombro_fijo - pivote - inclinado @ (huesos["Brazo_D"].bone.head_local - pivote)
        sosten = dict(suelo)
        sosten["Torso"] = orientar("Torso", inclinado, Quaternion())
        sosten["Brazo_D"] = orientar("Brazo_D", r_brazo, inclinado)
        sosten["Cabeza"] = orientar("Cabeza", torso(9, -12, 8 + 4 * pulso), inclinado)
        libre = eje((0, 1, 0), 6 * pulso) @ r_izq
        sosten["Brazo_I"] = orientar("Brazo_I", libre, inclinado)
        antes = despues = sosten
    for h in huesos:
        rotacion = antes[h.name].slerp(despues[h.name], mezcla)
        if h.name == "Cabeza" and mirada:
            rotacion = rotacion @ eje((1, 0, 0), mirada)
        if h.name in anterior:
            rotacion.make_compatible(anterior[h.name])
        anterior[h.name] = rotacion.copy()
        h.rotation_quaternion = rotacion
        h.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=h.name)
    # La base recoge la falda hacia las raíces de los pies y libera el hombro de las capas traseras.
    escala_base = 1.0 - .29 * hundimiento
    huesos["Base"].scale = (escala_base,) * 3
    huesos["Base"].keyframe_insert(data_path="scale", frame=frame, group="Base")
    huesos["Torso"].scale = (1 / escala_base,) * 3
    huesos["Torso"].keyframe_insert(data_path="scale", frame=frame, group="Torso")
    desplazamiento = (pivote + traslado * hundimiento) / escala_base - pivote
    huesos["Torso"].location = torso_bone.matrix_local.to_quaternion().inverted() @ desplazamiento
    huesos["Torso"].keyframe_insert(data_path="location", frame=frame, group="Torso")

# Manos y muñecas no deben atravesar el firme por sobrepaso entre poses idénticas.
for canal in accion.layers[0].strips[0].channelbags[0].fcurves:
    for clave in canal.keyframe_points:
        clave.handle_left_type = clave.handle_right_type = "AUTO_CLAMPED"
for frame in (1, 4, 6, 8, 9, 13, 18, 25, 29, 31, 36, 40):
    escena.frame_set(frame)
    print(f"palma {frame}", tuple(round(v, 4) for v in marca.matrix_world.translation))
# Salir con la posición del torso restituida antes de bakear las seis acciones que sólo rotan.
escena.frame_set(1)
rig.animation_data.action = reposo
escena.frame_set(1)
bpy.ops.object.select_all(action="DESELECT")
for pieza in (rig, malla, marca):
    pieza.select_set(True)
bpy.context.view_layer.objects.active = rig
destino, fbx = (Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:])
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(destino), compress=True)
bpy.ops.export_scene.fbx(
    filepath=str(fbx), use_selection=True, add_leaf_bones=False, axis_forward="-Z", axis_up="Y",
    apply_scale_options="FBX_SCALE_ALL", bake_anim_use_nla_strips=False, bake_anim_use_all_actions=True,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0, path_mode="STRIP")
