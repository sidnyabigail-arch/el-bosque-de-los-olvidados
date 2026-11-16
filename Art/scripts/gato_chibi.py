"""Gato protagonista en proporción chibi de 2 cabezas, con rig humanoide (El bosque de los olvidados, H8).

Ejecutar sin interfaz:
    ~/blender/blender --background --factory-startup --python Art/scripts/gato_chibi.py -- <salida.blend> <salida.fbx>

Proporción elegida en el estudio Art/Gato/estudio_chibi (2 cabezas). Escala de juego: 0,85 m hasta la
parte superior de la cabeza (§10.3); las orejas sobresalen. El gato mira hacia -Y (frente de Blender).
Huesos con nombres estilo Mixamo para el Avatar Humanoid de Unity: así las animaciones se pueden
compartir entre los personajes chibi. Pesos: cada pieza solo se asigna a sus huesos permitidos,
mezclando los dos segmentos más cercanos. Sombreado suave; los ojos quedan a ~0,60 m.
"""

import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND_PATH = argv[0] if len(argv) > 0 else "gato_chibi.blend"
FBX_PATH = argv[1] if len(argv) > 1 else "Gato.fbx"

bpy.ops.wm.read_factory_settings(use_empty=True)

H = 0.85
HEAD_H = H / 2
HEAD_C = Vector((0, 0, H - HEAD_H / 2))
HEAD_R = (0.215, 0.2, HEAD_H / 2)
EYE_Z = HEAD_C.z - HEAD_H * 0.08

# ---------------------------------------------------------------- esqueleto

# nombre: (cabeza, cola, padre)
BONES = {
    "Hips": ((0, 0, 0.17), (0, 0, 0.23), None),
    "Spine": ((0, 0, 0.23), (0, 0, 0.32), "Hips"),
    "Spine1": ((0, 0, 0.32), (0, 0, 0.41), "Spine"),
    "Neck": ((0, 0, 0.41), (0, 0, 0.45), "Spine1"),
    "Head": ((0, 0, 0.45), (0, 0, 0.85), "Neck"),
    "Oreja.L": ((0.12, 0, 0.78), (0.165, 0, 0.97), "Head"),
    "Oreja.R": ((-0.12, 0, 0.78), (-0.165, 0, 0.97), "Head"),
    "Tail1": ((0, 0.1, 0.2), (0, 0.19, 0.25), "Hips"),
    "Tail2": ((0, 0.19, 0.25), (0, 0.25, 0.37), "Tail1"),
    "Tail3": ((0, 0.25, 0.37), (0, 0.24, 0.5), "Tail2"),
}
for side, sx in (("Left", 1.0), ("Right", -1.0)):
    BONES.update({
        f"{side}UpLeg": ((0.065 * sx, 0, 0.17), (0.066 * sx, -0.005, 0.1), "Hips"),
        f"{side}Leg": ((0.066 * sx, -0.005, 0.1), (0.067 * sx, 0.0, 0.04), f"{side}UpLeg"),
        f"{side}Foot": ((0.067 * sx, 0.0, 0.04), (0.068 * sx, -0.06, 0.016), f"{side}Leg"),
        f"{side}ToeBase": ((0.068 * sx, -0.06, 0.016), (0.068 * sx, -0.1, 0.016), f"{side}Foot"),
        f"{side}Shoulder": ((0.03 * sx, 0, 0.395), (0.12 * sx, 0, 0.39), "Spine1"),
        f"{side}Arm": ((0.12 * sx, 0, 0.39), (0.15 * sx, -0.005, 0.315), f"{side}Shoulder"),
        f"{side}ForeArm": ((0.15 * sx, -0.005, 0.315), (0.168 * sx, -0.012, 0.245), f"{side}Arm"),
        f"{side}Hand": ((0.168 * sx, -0.012, 0.245), (0.176 * sx, -0.016, 0.205), f"{side}ForeArm"),
    })

# ---------------------------------------------------------------- materiales

# (color, rugosidad, emisión)
MATERIALS = {
    "Pelaje": ((0.045, 0.04, 0.06), 0.65, 0.0),
    "PelajeClaro": ((0.30, 0.28, 0.33), 0.7, 0.0),
    "Oreja": ((0.72, 0.42, 0.48), 0.7, 0.0),
    "Ojos": ((0.95, 0.70, 0.15), 0.3, 0.6),
    "Pupila": ((0.02, 0.02, 0.025), 0.2, 0.0),
    "Brillo": ((1.0, 1.0, 1.0), 0.2, 2.0),
    "Nariz": ((0.78, 0.42, 0.47), 0.5, 0.0),
    "Bufanda": ((0.66, 0.07, 0.07), 0.8, 0.0),
    "Bolso": ((0.40, 0.24, 0.12), 0.8, 0.0),
    "Campanilla": ((0.90, 0.65, 0.20), 0.25, 0.0),
}
MAT_INDEX = {name: i for i, name in enumerate(MATERIALS)}

# ---------------------------------------------------------------- piezas

bm = bmesh.new()
parts = []  # (vértices, huesos permitidos)


def _add(verts, material, bones):
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = MAT_INDEX[material]
    parts.append((verts, bones))


def ellipsoid(center, radii, material, bones, segments=24, rings=14, rotation=None):
    m = Matrix.Translation(center)
    if rotation:
        m = m @ rotation
    m = m @ Matrix.Diagonal((*radii, 1.0))
    res = bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0, matrix=m)
    _add(res["verts"], material, bones)


def limb(a, b, r1, r2, material, bones, segments=14):
    a, b = Vector(a), Vector(b)
    axis = b - a
    m = Matrix.Translation((a + b) / 2) @ axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r1, radius2=r2, depth=axis.length, matrix=m)
    _add(res["verts"], material, bones)
    # Articulaciones redondeadas para que no se abran al doblar.
    ellipsoid(a, (r1, r1, r1), material, bones, segments=12, rings=8)
    ellipsoid(b, (r2, r2, r2), material, bones, segments=12, rings=8)


def cone(center, radius, depth, material, bones, rotation, segments=16):
    m = Matrix.Translation(center) @ rotation
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius * 0.12, depth=depth, matrix=m)
    _add(res["verts"], material, bones)


def rounded_box(center, size, material, bones):
    m = Matrix.Translation(center) @ Matrix.Diagonal((*size, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    _add(res["verts"], material, bones)


def torus(center, major, minor, material, bones, rotation=None, scale=(1, 1, 1), segments=32, sides=10):
    m = Matrix.Translation(center)
    if rotation:
        m = m @ rotation
    m = m @ Matrix.Diagonal((*scale, 1.0))
    ring = []
    verts = []
    for i in range(segments):
        u = 2 * math.pi * i / segments
        row = []
        for j in range(sides):
            v = 2 * math.pi * j / sides
            p = Vector(((major + minor * math.cos(v)) * math.cos(u), (major + minor * math.cos(v)) * math.sin(u), minor * math.sin(v)))
            vert = bm.verts.new(m @ p)
            row.append(vert)
            verts.append(vert)
        ring.append(row)
    for i in range(segments):
        for j in range(sides):
            bm.faces.new((ring[i][j], ring[(i + 1) % segments][j], ring[(i + 1) % segments][(j + 1) % sides], ring[i][(j + 1) % sides]))
    _add(verts, material, bones)


def on_head(x, dz, inset=0.004):
    """Punto del frente de la cabeza (elipsoide) desplazado x a los lados y dz en altura."""
    t = 1.0 - (x / HEAD_R[0]) ** 2 - (dz / HEAD_R[2]) ** 2
    return Vector((x, -HEAD_R[1] * math.sqrt(max(t, 0.0)) + inset, HEAD_C.z + dz))


rot = lambda axis, deg: Matrix.Rotation(math.radians(deg), 4, axis)

# Cabeza grande y redonda; orejas grandes que se leen desde ISO (§14.1).
ellipsoid(HEAD_C, HEAD_R, "Pelaje", ["Head"], segments=32, rings=20)
for sx, ear in ((1, "Oreja.L"), (-1, "Oreja.R")):
    base = Vector((sx * HEAD_R[0] * 0.55, 0.0, HEAD_C.z + HEAD_H * 0.38))
    tilt = rot("Y", 22 * sx)
    cone(base, HEAD_H * 0.27, HEAD_H * 0.5, "Pelaje", [ear, "Head"], tilt)
    cone(base + Vector((-sx * 0.004, -HEAD_H * 0.1, -HEAD_H * 0.04)), HEAD_H * 0.16, HEAD_H * 0.34, "Oreja", [ear, "Head"], tilt @ rot("X", -10))

    # Ojos grandes en la mitad baja de la cara, con pupila vertical y brillo.
    eye = on_head(sx * HEAD_R[0] * 0.38, EYE_Z - HEAD_C.z)
    yaw = rot("Z", -16 * sx)
    ellipsoid(eye, (HEAD_H * 0.11, 0.02, HEAD_H * 0.14), "Ojos", ["Head"], rotation=yaw)
    ellipsoid(eye + Vector((0, -0.006, 0)), (HEAD_H * 0.035, 0.016, HEAD_H * 0.1), "Pupila", ["Head"], rotation=yaw)
    ellipsoid(eye + Vector((sx * HEAD_H * 0.035, -0.016, HEAD_H * 0.05)), (HEAD_H * 0.025,) * 3, "Brillo", ["Head"], segments=10, rings=6)

muzzle = on_head(0.0, -HEAD_H * 0.26, inset=0.012)
ellipsoid(muzzle, (HEAD_H * 0.14, HEAD_H * 0.07, HEAD_H * 0.085), "PelajeClaro", ["Head"])
ellipsoid(muzzle + Vector((0, -HEAD_H * 0.06, HEAD_H * 0.04)), (HEAD_H * 0.035, HEAD_H * 0.02, HEAD_H * 0.025), "Nariz", ["Head"], segments=12, rings=8)

# Cuerpo en forma de pera y barriga clara.
ellipsoid((0, 0, 0.313), (0.138, 0.117, 0.17), "Pelaje", ["Spine1", "Spine", "Hips"])
ellipsoid((0, -0.05, 0.295), (0.094, 0.073, 0.122), "PelajeClaro", ["Spine1", "Spine"])

# Piernas cortas y pies grandes con contacto claro al suelo.
for side, sx in (("Left", 1.0), ("Right", -1.0)):
    b = lambda name: Vector(BONES[f"{side}{name}"][0])
    t = lambda name: Vector(BONES[f"{side}{name}"][1])
    limb(b("UpLeg"), t("UpLeg"), 0.045, 0.042, "Pelaje", [f"{side}UpLeg", "Hips"])
    limb(b("Leg"), t("Leg"), 0.042, 0.038, "Pelaje", [f"{side}Leg", f"{side}UpLeg"])
    ellipsoid((0.069 * sx, -0.03, 0.032), (0.05, 0.075, 0.034), "Pelaje", [f"{side}Foot", f"{side}ToeBase"])
    # Brazos cortos y manos de manopla, legibles al usar mecanismos.
    limb(t("Shoulder"), t("Arm"), 0.034, 0.031, "Pelaje", [f"{side}Arm", f"{side}Shoulder"])
    limb(b("ForeArm"), t("ForeArm"), 0.031, 0.029, "Pelaje", [f"{side}ForeArm", f"{side}Arm"])
    ellipsoid(t("ForeArm") + Vector((0.006 * sx, -0.004, -0.028)), (0.04, 0.038, 0.038), "PelajeClaro", [f"{side}Hand"])

# Cola gruesa en tres tramos, curvada hacia arriba.
limb(BONES["Tail1"][0], BONES["Tail1"][1], 0.032, 0.03, "Pelaje", ["Tail1", "Hips"])
limb(BONES["Tail2"][0], BONES["Tail2"][1], 0.03, 0.027, "Pelaje", ["Tail2", "Tail1"])
limb(BONES["Tail3"][0], BONES["Tail3"][1], 0.027, 0.02, "Pelaje", ["Tail3", "Tail2"])

# Bufanda roja con la campanilla delante (R07), y bolso con correa cruzada.
torus((0, 0, 0.47), 0.127, 0.03, "Bufanda", ["Neck", "Spine1"], scale=(1.0, 0.92, 0.8))
ellipsoid((0.062, -0.111, 0.40), (0.035, 0.012, 0.07), "Bufanda", ["Spine1"], rotation=rot("Z", -12) @ rot("X", 10))
ellipsoid((0.0, -0.123, 0.435), (0.022,) * 3, "Campanilla", ["Spine1"], segments=14, rings=10)
torus((0, 0, 0.313), 0.17, 0.008, "Bolso", ["Spine1", "Spine"], rotation=rot("Y", 38), scale=(0.91, 0.79, 1.0), sides=6)
rounded_box((-0.16, 0.035, 0.23), (0.05, 0.1, 0.08), "Bolso", ["Hips"])

# ---------------------------------------------------------------- malla y pesos

bm.verts.index_update()
allowed_bones = {}
for verts, bones in parts:
    for v in verts:
        allowed_bones[v.index] = bones

mesh = bpy.data.meshes.new("Gato")
bm.to_mesh(mesh)
bm.free()

body = bpy.data.objects.new("Gato_Malla", mesh)
bpy.context.scene.collection.objects.link(body)
for name, (color, roughness, emission) in MATERIALS.items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    mesh.materials.append(mat)
for poly in mesh.polygons:
    poly.use_smooth = True

groups = {name: body.vertex_groups.new(name=name) for name in BONES}


def segment_distance(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (a + ab * t - p).length


for index, vertex in enumerate(mesh.vertices):
    p = vertex.co
    distances = sorted((segment_distance(p, Vector(BONES[n][0]), Vector(BONES[n][1])), n) for n in allowed_bones[index])
    nearest = distances[:2]
    if len(nearest) == 1 or nearest[0][0] < 1e-5:
        groups[nearest[0][1]].add([index], 1.0, "REPLACE")
        continue
    inv = [(1.0 / (d ** 4), n) for d, n in nearest]
    total = sum(w for w, _ in inv)
    for w, n in inv:
        groups[n].add([index], w / total, "REPLACE")

# ---------------------------------------------------------------- armature

arm_data = bpy.data.armatures.new("Gato_Rig")
rig = bpy.data.objects.new("Gato", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for name, (head, tail, _parent) in BONES.items():
    eb = arm_data.edit_bones.new(name)
    eb.head = head
    eb.tail = tail
for name, (_head, _tail, parent) in BONES.items():
    if parent:
        arm_data.edit_bones[name].parent = arm_data.edit_bones[parent]
        arm_data.edit_bones[name].use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")

body.parent = rig
body.modifiers.new("Armature", "ARMATURE").object = rig

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
body.select_set(True)
bpy.ops.export_scene.fbx(
    filepath=FBX_PATH,
    use_selection=True,
    object_types={"ARMATURE", "MESH"},
    apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z",
    axis_up="Y",
    bake_space_transform=True,
    mesh_smooth_type="FACE",
    add_leaf_bones=False,
    use_armature_deform_only=True,
    bake_anim=False,
)

print(f"[gato_chibi] vertices={len(mesh.vertices)} tris~={sum(len(p.vertices) - 2 for p in mesh.polygons)} "
      f"altura_cabeza={HEAD_C.z + HEAD_R[2]:.3f} ojos_z={EYE_Z:.3f} ojos_y={on_head(0.0, EYE_Z - HEAD_C.z).y:.3f} huesos={len(BONES)}")
