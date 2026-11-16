"""Animaciones mínimas del gato chibi (§14.1), por script sobre el rig de gato_chibi.py.

Ejecutar sin interfaz:
    ~/blender/blender --background Art/Gato/gato_chibi.blend --python Art/scripts/gato_animaciones.py -- <salida.blend> <salida.fbx>

No modifica gato_chibi.blend: guarda una versión nueva con las acciones y exporta el modelo completo
(malla, esqueleto y todas las acciones) en un solo FBX. Separar los clips en un FBX de solo esqueleto
con el avatar copiado hacía que Unity los interpretara con otra orientación. En Unity es Humanoid, así
los clips sirven también para los demás personajes bípedos.

Las poses se escriben como giros en ejes del armature (no del hueso), a 30 fotogramas por segundo:
  X  (+) inclina hacia delante lo que apunta arriba (columna, cabeza, orejas) y lleva hacia atrás lo
     que cuelga (piernas, brazos). Adelantar una pierna o un brazo es X negativo; doblar la rodilla, X
     positivo en Leg; doblar el codo hacia delante, X negativo en ForeArm.
  Y  (+) ladea hacia la izquierda del gato. Separar el brazo izquierdo del cuerpo es Y negativo; el
     derecho, Y positivo.
  Z  (+) gira hacia la izquierda del gato.
"loc" desplaza las caderas en metros (x a la izquierda, y hacia atrás, z arriba).
Cada hueso animado se fija al principio y al final: los ciclos cierran sobre su primera pose y las
acciones de un disparo vuelven al reposo.
"""

import math
import sys

import bpy
from mathutils import Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND_PATH = argv[0] if len(argv) > 0 else "gato_animaciones.blend"
FBX_PATH = argv[1] if len(argv) > 1 else "Gato.fbx"

scene = bpy.context.scene
scene.render.fps = 30
rig = bpy.data.objects["Gato"]
AXES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


def mirror(pose):
    """La misma pose con izquierda y derecha intercambiadas."""
    out = {}
    for bone, value in pose.items():
        if bone == "loc":
            out[bone] = (-value[0], value[1], value[2])
            continue
        other = bone.replace("Left", "#").replace("Right", "Left").replace("#", "Right")
        other = other.replace(".L", "#").replace(".R", ".L").replace("#", ".R")
        out[other] = {axis: (deg if axis == "X" else -deg) for axis, deg in value.items()}
    return out


def both(pose):
    """Copia la pose de los huesos izquierdos (y .L) a los derechos, en espejo."""
    out = dict(pose)
    out.update(mirror({b: v for b, v in pose.items() if "Left" in b or b.endswith(".L")}))
    return out


def local_rotation(bone, rotations):
    rest = bone.bone.matrix_local.to_quaternion()
    world = Quaternion()
    for axis in ("Z", "Y", "X"):
        if axis in rotations:
            world = Quaternion(AXES[axis], math.radians(rotations[axis])) @ world
    return rest.inverted() @ world @ rest


def make_action(name, length, keys, loop):
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = action
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = Quaternion()
        bone.location = Vector()

    animated = {b for pose in keys.values() for b in pose}
    frames = dict(keys)
    first = dict(frames.get(0, {}))
    last = dict(frames.get(length, {}))
    for bone in animated:
        if bone not in first:
            first[bone] = {} if bone != "loc" else (0, 0, 0)
        if bone not in last:
            last[bone] = first[bone] if loop else ({} if bone != "loc" else (0, 0, 0))
    frames[0], frames[length] = first, last

    hips = rig.pose.bones["Hips"]
    previous = {}
    for frame in sorted(frames):
        for bone_name, value in frames[frame].items():
            if bone_name == "loc":
                hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ Vector(value)
                hips.keyframe_insert("location", frame=frame, group="Hips")
                continue
            bone = rig.pose.bones[bone_name]
            q = local_rotation(bone, value)
            # Misma rotación con el signo de la clave anterior: si no, la interpolación da la vuelta
            # por el camino largo (la voltereta pasaría por la postura de pie).
            if bone_name in previous and previous[bone_name].dot(q) < 0:
                q.negate()
            previous[bone_name] = q
            bone.rotation_quaternion = q
            bone.keyframe_insert("rotation_quaternion", frame=frame, group=bone_name)
    action.frame_range = (0, length)
    return action


# ---------------------------------------------------------------- poses
# Poses claras y exageradas, como dibujos clave: en ISO se reproducen a pocos fotogramas (CatAnimation),
# así que cada pose tiene que leerse sola. Orejas y cola llegan un poco tarde (movimiento secundario).

TAIL_L = {"Tail1": {"Z": 14}, "Tail2": {"Z": 12}, "Tail3": {"Z": 10}}
TAIL_R = {"Tail1": {"Z": -14}, "Tail2": {"Z": -12}, "Tail3": {"Z": -10}}

# Caminar: pasitos rápidos con contoneo (la columna se ladea hacia la pierna de apoyo) y rebote.
walk_contact = {
    "loc": (0.008, 0, 0),
    "Spine": {"X": 6, "Y": 6, "Z": 6}, "Head": {"Y": -5, "Z": -4},
    "LeftUpLeg": {"X": -34}, "LeftLeg": {"X": 6}, "LeftFoot": {"X": 14},
    "RightUpLeg": {"X": 28}, "RightLeg": {"X": 30}, "RightFoot": {"X": -14},
    "LeftArm": {"X": 34}, "LeftForeArm": {"X": -12}, "RightArm": {"X": -34}, "RightForeArm": {"X": -28},
    "Oreja.L": {"X": 4}, "Oreja.R": {"X": 4},
    **TAIL_L,
}
walk_pass = {
    "loc": (0, 0, 0.03),
    "Spine": {"X": 4}, "Head": {"X": 3},
    "LeftUpLeg": {"X": -6}, "LeftLeg": {"X": 4},
    "RightUpLeg": {"X": -16}, "RightLeg": {"X": 52}, "RightFoot": {"X": -12},
    "LeftArm": {"X": 6}, "RightArm": {"X": -6},
    "Oreja.L": {"X": -10}, "Oreja.R": {"X": -10},
}

# Correr: muy inclinado, brazos que bombean y un vuelo claro entre zancadas.
run_contact = {
    "loc": (0, 0, 0.0),
    "Spine": {"X": 18, "Z": 8}, "Head": {"X": -12}, "Oreja.L": {"X": -28}, "Oreja.R": {"X": -28},
    "LeftUpLeg": {"X": -48}, "LeftLeg": {"X": 12}, "LeftFoot": {"X": 14},
    "RightUpLeg": {"X": 40}, "RightLeg": {"X": 62}, "RightFoot": {"X": -22},
    "LeftArm": {"X": 50}, "LeftForeArm": {"X": -60}, "RightArm": {"X": -50}, "RightForeArm": {"X": -75},
    "Tail1": {"X": -28, "Z": 10}, "Tail2": {"X": -10},
}
run_flight = {
    "loc": (0, 0, 0.055),
    "Spine": {"X": 18}, "Head": {"X": -12}, "Oreja.L": {"X": -34}, "Oreja.R": {"X": -34},
    "LeftUpLeg": {"X": -30}, "LeftLeg": {"X": 30},
    "RightUpLeg": {"X": 6}, "RightLeg": {"X": 80},
    "LeftArm": {"X": 20}, "LeftForeArm": {"X": -65}, "RightArm": {"X": -20}, "RightForeArm": {"X": -70},
    "Tail1": {"X": -32}, "Tail2": {"X": -12},
}

push_a = {
    "loc": (0, 0, -0.03),
    "Spine": {"X": 34}, "Head": {"X": -20}, "Oreja.L": {"X": -15}, "Oreja.R": {"X": -15},
    "LeftArm": {"X": -88}, "RightArm": {"X": -88}, "LeftForeArm": {"X": -15}, "RightForeArm": {"X": -15},
    "LeftUpLeg": {"X": -22}, "LeftLeg": {"X": 14}, "RightUpLeg": {"X": 32}, "RightLeg": {"X": 34},
    "Tail1": {"X": 10},
}

reach = {"loc": (0, -0.01, 0), "Spine": {"X": 14}, "Head": {"X": 12}, "RightArm": {"X": -88, "Y": -8}, "RightForeArm": {"X": -12},
         "LeftArm": {"X": 12}, "Oreja.L": {"X": 8}, "Oreja.R": {"X": 8}}

curled = {
    "loc": (0, 0, -0.07),
    "Spine": {"X": 32}, "Spine1": {"X": 18}, "Head": {"X": 24},
    "LeftUpLeg": {"X": -70}, "LeftLeg": {"X": 100}, "RightUpLeg": {"X": -70}, "RightLeg": {"X": 100},
    "LeftArm": {"X": -30}, "LeftForeArm": {"X": -70}, "RightArm": {"X": -30}, "RightForeArm": {"X": -70},
    "Oreja.L": {"X": -25}, "Oreja.R": {"X": -25}, "Tail1": {"Z": 45}, "Tail2": {"Z": 35}, "Tail3": {"Z": 25},
}

# Voltereta: el cuerpo encogido gira 360° hacia delante. La cabeza pesa y está lejos de las caderas,
# así que en cada fotograma se calcula la altura de las caderas para que lo más bajo (la cabeza o el
# ovillo de piernas) roce el suelo, y su avance para que el giro parezca hacerse en el sitio: el
# desplazamiento real lo pone CatCombat.
TUCK = both({"Spine": {"X": 20}, "Spine1": {"X": 10}, "Head": {"X": 15}, "LeftUpLeg": {"X": -85}, "LeftLeg": {"X": 115},
             "LeftFoot": {"X": 20}, "LeftArm": {"X": -45, "Y": 10}, "LeftForeArm": {"X": -85}, "Oreja.L": {"X": -35},
             "Tail1": {"X": 35}})
TUCK_BEND = 45.0     # inclinación de la cabeza respecto a las caderas en el ovillo
HEAD_REACH = 0.47    # de las caderas al centro de la cabeza
HEAD_RADIUS = 0.21
LEGS_REACH = 0.15    # ovillo de piernas por debajo de las caderas
HIPS_REST = 0.17


def roll(angle, extra=None):
    """Pose encogida girada `angle` grados hacia delante, apoyada en el suelo."""
    phi = math.radians(angle + TUCK_BEND)
    lowest = min(HEAD_REACH * math.cos(phi) - HEAD_RADIUS, -LEGS_REACH)
    hips_z = 0.02 - lowest
    # +Y del armature es hacia atrás: la cabeza avanza HEAD_REACH·sen(phi); el punto medio queda quieto.
    forward = 0.5 * HEAD_REACH * (math.sin(phi) - math.sin(math.radians(TUCK_BEND)))
    pose = dict(TUCK)
    pose["Hips"] = {"X": angle}
    pose["loc"] = (0.0, forward, hips_z - HIPS_REST)
    pose.update(extra or {})
    return pose


ACTIONS = [
    # nombre, fotogramas, poses por fotograma, ciclo
    ("Reposo", 60, {
        0: {"loc": (0, 0, 0), "Spine": {}, "Spine1": {}, "Head": {"Y": 3}, **TAIL_L},
        30: {"loc": (0.006, 0, -0.006), "Spine": {"X": 3, "Y": -2}, "Spine1": {"X": 3}, "Head": {"X": -3, "Y": -3},
             "LeftArm": {"Y": -4}, "RightArm": {"Y": 4}, **TAIL_R},
        42: {"Oreja.L": {}, "Oreja.R": {}},
        45: {"Oreja.L": {"X": -22}, "Oreja.R": {"X": 4}},
        49: {"Oreja.L": {"X": 4}, "Oreja.R": {}},
        52: {"Oreja.L": {}},
    }, True),
    ("Caminar", 12, {0: walk_contact, 3: walk_pass, 6: {**mirror(walk_contact), **TAIL_R}, 9: mirror(walk_pass)}, True),
    ("Correr", 10, {0: run_contact, 2: run_flight, 5: mirror(run_contact), 7: mirror(run_flight)}, True),
    # Ventana activa del golpe entre 0,08 y 0,14 s (fotogramas 2,4–4,2): el zarpazo llega en el 4.
    ("Ataque", 9, {
        1: {"loc": (0, 0.01, -0.03), "Spine": {"X": -4, "Z": -32}, "Head": {"Z": 10}, "RightArm": {"X": 30, "Y": 72},
            "RightForeArm": {"X": -40}, "LeftArm": {"X": -20}, "Oreja.L": {"X": -15}, "Oreja.R": {"X": -15}},
        4: {"loc": (0, -0.07, -0.01), "Spine": {"X": 14, "Z": 36}, "Head": {"X": 6, "Z": -12}, "RightArm": {"X": -96, "Y": -8},
            "RightForeArm": {"X": -4}, "LeftArm": {"X": 28}, "LeftUpLeg": {"X": -25}, "RightUpLeg": {"X": 20},
            "Oreja.L": {"X": -25}, "Oreja.R": {"X": -25}, "Tail1": {"Z": -25}},
        6: {"loc": (0, -0.05, -0.01), "Spine": {"X": 8, "Z": 42}, "RightArm": {"X": -60, "Y": -38}, "RightForeArm": {"X": -25},
            "LeftArm": {"X": 18}, "LeftUpLeg": {"X": -20}, "RightUpLeg": {"X": 15}, "Tail1": {"Z": -20}},
    }, False),
    ("Impacto", 9, {
        1: {"loc": (0, 0.06, 0.01), "Spine": {"X": -24}, "Head": {"X": -26, "Y": 8}, "Oreja.L": {"X": -45}, "Oreja.R": {"X": -45},
            "LeftArm": {"X": 25, "Y": -48}, "RightArm": {"X": 25, "Y": 48}, "LeftUpLeg": {"X": -15}, "Tail1": {"X": -25}},
        4: {"loc": (0, 0.04, 0), "Spine": {"X": -10}, "Head": {"X": -8}, "Oreja.L": {"X": -30}, "Oreja.R": {"X": -30},
            "LeftArm": {"Y": -20}, "RightArm": {"Y": 20}},
    }, False),
    # Esquiva (0,35 s): voltereta hacia delante. Termina girada 360°, que equivale al reposo.
    ("Esquiva", 11, {
        1: roll(10, {"loc": (0, 0, -0.05)}),
        3: roll(100),
        5: roll(190),
        7: roll(280),
        9: roll(350),
        11: {**both({"Spine": {"X": 8}, "Head": {"X": -6}, "LeftUpLeg": {"X": -10}, "LeftLeg": {"X": 15},
                     "LeftArm": {"X": 10, "Y": -15}, "LeftForeArm": {}, "LeftFoot": {}, "Spine1": {},
                     "Oreja.L": {"X": 6}, "Tail1": {}}), "Hips": {"X": 360}, "loc": (0, 0, 0)},
    }, False),
    ("Usar", 15, {
        2: {"loc": (0, 0.01, 0), "Spine": {"X": -6}, "Head": {"X": -6}, "RightArm": {"X": 10, "Y": 10}, "RightForeArm": {"X": -30}},
        6: reach, 10: reach,
    }, False),
    ("Alcanzar", 20, {0: reach, 10: {**reach, "RightForeArm": {"X": -22}, "Spine": {"X": 16}}}, True),
    # Resonar: las dos manos a la campanilla, la cabeza alta y una sacudida que hace sonar la campanilla.
    ("Resonar", 18, {
        3: both({"loc": (0, 0, -0.02), "Spine": {"X": 8}, "Head": {"X": 10}, "LeftArm": {"X": -55, "Y": 22},
                 "LeftForeArm": {"X": -88}, "Oreja.L": {"X": -10}}),
        6: both({"loc": (0, 0, 0.02), "Spine": {"X": -8}, "Spine1": {"Y": 9}, "Head": {"X": -16}, "LeftArm": {"X": -55, "Y": 22},
                 "LeftForeArm": {"X": -88}, "Oreja.L": {"X": 14}}),
        8: both({"loc": (0, 0, 0.02), "Spine": {"X": -8}, "Spine1": {"Y": -9}, "Head": {"X": -16}, "LeftArm": {"X": -55, "Y": 22},
                 "LeftForeArm": {"X": -88}, "Oreja.L": {"X": 14}}),
        10: both({"loc": (0, 0, 0.02), "Spine": {"X": -8}, "Spine1": {"Y": 6}, "Head": {"X": -16}, "LeftArm": {"X": -55, "Y": 22},
                  "LeftForeArm": {"X": -88}, "Oreja.L": {"X": 14}}),
        13: both({"loc": (0, 0, 0.01), "Spine": {"X": -6}, "Spine1": {}, "Head": {"X": -14}, "LeftArm": {"X": -50, "Y": 20},
                  "LeftForeArm": {"X": -80}, "Oreja.L": {"X": 10}}),
    }, False),
    ("Empujar", 16, {0: push_a, 8: mirror(push_a)}, True),
    # Paso contextual (0,45 s): agacharse, pierna al borde y brazos que se estiran hacia arriba.
    ("Subir", 14, {
        2: both({"loc": (0, 0, -0.05), "Spine": {"X": 30}, "Head": {"X": -10}, "LeftUpLeg": {"X": -50}, "LeftLeg": {"X": 80},
                 "LeftArm": {"X": 30}, "Oreja.L": {"X": -10}}),
        6: {"loc": (0, -0.02, 0.03), "Spine": {"X": 18}, "Head": {"X": -14}, "LeftUpLeg": {"X": -95}, "LeftLeg": {"X": 100},
            "RightUpLeg": {"X": 15}, "LeftArm": {"X": -120}, "RightArm": {"X": -120}, "Oreja.L": {"X": 10}, "Oreja.R": {"X": 10}},
        10: {"loc": (0, -0.01, 0.01), "Spine": {"X": 10}, "LeftUpLeg": {"X": -30}, "LeftLeg": {"X": 40}, "RightUpLeg": {"X": 10},
             "RightLeg": {"X": 40}, "LeftArm": {"X": -40}, "RightArm": {"X": -40}},
    }, False),
    ("Dormir", 60, {0: curled, 30: {**curled, "loc": (0, 0, -0.075), "Spine": {"X": 35}, "Spine1": {"X": 20}}}, True),
    # Despertar (1,5 s): hecho un ovillo, se incorpora, se despereza con los brazos arriba y se sacude.
    ("Despertar", 45, {
        0: curled, 10: curled,
        18: both({"loc": (0, 0, -0.02), "Spine": {"X": 10}, "Head": {"X": 4}, "LeftArm": {"X": -20}, "Oreja.L": {"X": -10}}),
        26: both({"loc": (0, 0, 0.02), "Spine": {"X": -14}, "Head": {"X": -22}, "LeftArm": {"Y": -140}, "LeftForeArm": {"X": -20},
                  "Oreja.L": {"X": 14}, "Tail1": {"X": -20}}),
        33: both({"loc": (0, 0, 0.025), "Spine": {"X": -12}, "Head": {"X": -24}, "LeftArm": {"Y": -130}, "LeftForeArm": {"X": -25},
                  "Oreja.L": {"X": 16}, "Tail1": {"X": -25}}),
        37: {"Spine1": {"Y": 10}, "Head": {"Y": 14}},
        40: {"Spine1": {"Y": -10}, "Head": {"Y": -14}},
    }, False),
]

for name, length, keys, loop in ACTIONS:
    make_action(name, length, keys, loop)

rig.animation_data.action = None
for bone in rig.pose.bones:
    bone.rotation_quaternion = Quaternion()
    bone.location = Vector()

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.data.objects["Gato_Malla"].select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(
    filepath=FBX_PATH,
    use_selection=True,
    object_types={"ARMATURE", "MESH"},
    mesh_smooth_type="FACE",
    apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z",
    axis_up="Y",
    bake_space_transform=True,
    add_leaf_bones=False,
    use_armature_deform_only=True,
    bake_anim=True,
    bake_anim_use_all_actions=True,
    bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True,
    bake_anim_simplify_factor=0.0,
)
print("[gato_animaciones] acciones:", ", ".join(f"{n} ({l + 1} f)" for n, l, _k, _c in ACTIONS))
