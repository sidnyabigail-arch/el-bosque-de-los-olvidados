"""Boceto low-poly del gato bípedo con rig humanoide (El bosque de los olvidados, P01).

Ejecutar sin interfaz:
    ~/blender/blender --background --factory-startup --python Art/scripts/gato_bloqueo.py -- <salida.blend> <salida.fbx>

Escala: 0,85 m hasta la parte superior de la cabeza (§10.3). El gato mira hacia -Y (frente de Blender).
Nombres de huesos estilo Mixamo para que el Avatar Humanoid de Unity los mapee solo y se puedan
retargetear animaciones. Pose A (brazos a ~40°) para que el modelo estático se lea bien en ISO.
Pesos: cada pieza solo se asigna a sus huesos permitidos, mezclando los dos segmentos más cercanos.
"""

import sys
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND_PATH = argv[0] if len(argv) > 0 else "gato_bloqueo.blend"
FBX_PATH = argv[1] if len(argv) > 1 else "Gato_Bloqueo.fbx"

# Escena vacía: sin el cubo, la cámara y la luz por defecto.
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------------------------------------------------------------- esqueleto

# nombre: (cabeza, cola, padre)
BONES = {
    "Hips": ((0, 0, 0.30), (0, 0, 0.36), None),
    "Spine": ((0, 0, 0.36), (0, 0, 0.45), "Hips"),
    "Spine1": ((0, 0, 0.45), (0, 0, 0.56), "Spine"),
    "Neck": ((0, 0, 0.56), (0, 0, 0.61), "Spine1"),
    "Head": ((0, 0, 0.61), (0, 0, 0.82), "Neck"),
    "Oreja.L": ((0.07, 0, 0.80), (0.095, 0, 0.90), "Head"),
    "Oreja.R": ((-0.07, 0, 0.80), (-0.095, 0, 0.90), "Head"),
    "Tail1": ((0, 0.07, 0.31), (0, 0.15, 0.35), "Hips"),
    "Tail2": ((0, 0.15, 0.35), (0, 0.21, 0.45), "Tail1"),
    "Tail3": ((0, 0.21, 0.45), (0, 0.22, 0.57), "Tail2"),
}
for side, sx in (("Left", 1.0), ("Right", -1.0)):
    BONES.update({
        f"{side}UpLeg": ((0.06 * sx, 0, 0.30), (0.065 * sx, -0.01, 0.17), "Hips"),
        f"{side}Leg": ((0.065 * sx, -0.01, 0.17), (0.065 * sx, 0.0, 0.05), f"{side}UpLeg"),
        f"{side}Foot": ((0.065 * sx, 0.0, 0.05), (0.065 * sx, -0.06, 0.02), f"{side}Leg"),
        f"{side}ToeBase": ((0.065 * sx, -0.06, 0.02), (0.065 * sx, -0.10, 0.02), f"{side}Foot"),
        f"{side}Shoulder": ((0.03 * sx, 0, 0.545), (0.10 * sx, 0, 0.54), "Spine1"),
        f"{side}Arm": ((0.10 * sx, 0, 0.54), (0.17 * sx, -0.005, 0.475), f"{side}Shoulder"),
        f"{side}ForeArm": ((0.17 * sx, -0.005, 0.475), (0.235 * sx, -0.015, 0.41), f"{side}Arm"),
        f"{side}Hand": ((0.235 * sx, -0.015, 0.41), (0.265 * sx, -0.02, 0.375), f"{side}ForeArm"),
    })

# ---------------------------------------------------------------- materiales

MATERIALS = {
    "Pelaje": (0.055, 0.05, 0.075),
    "PelajeClaro": (0.32, 0.29, 0.33),
    "Bufanda": (0.62, 0.08, 0.08),
    "Bolso": (0.36, 0.21, 0.1),
    "Ojos": (0.95, 0.75, 0.2),
    "Nariz": (0.75, 0.42, 0.45),
    "Campanilla": (0.85, 0.62, 0.2),
}
MAT_INDEX = {name: i for i, name in enumerate(MATERIALS)}

# ---------------------------------------------------------------- piezas

bm = bmesh.new()
deform = bm.verts.layers.deform.verify()
parts = []  # (vértices, material, huesos permitidos)


def _add(verts, material, bones):
    faces = {f for v in verts for f in v.link_faces}
    for f in faces:
        f.material_index = MAT_INDEX[material]
    parts.append((verts, material, bones))


def ellipsoid(center, radii, material, bones, segments=12, rings=8, rotation=None):
    m = Matrix.Translation(center)
    if rotation:
        m = m @ rotation
    m = m @ Matrix.Diagonal((*radii, 1.0))
    res = bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0, matrix=m)
    _add(res["verts"], material, bones)


def limb(a, b, r1, r2, material, bones, segments=8):
    a, b = Vector(a), Vector(b)
    axis = b - a
    rot = axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = Matrix.Translation((a + b) / 2) @ rot
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r1, radius2=r2,
                                depth=axis.length, matrix=m)
    _add(res["verts"], material, bones)
    # Rótulas redondeadas para que las articulaciones no se abran al doblar.
    ellipsoid(b, (r2, r2, r2), material, bones, segments=8, rings=6)


def box(center, size, material, bones, rotation=None):
    m = Matrix.Translation(center)
    if rotation:
        m = m @ rotation
    m = m @ Matrix.Diagonal((*size, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    _add(res["verts"], material, bones)


def torus(center, major, minor, material, bones, rotation=None, scale=(1, 1, 1), segments=16, sides=6):
    m = Matrix.Translation(center)
    if rotation:
        m = m @ rotation
    m = m @ Matrix.Diagonal((*scale, 1.0))
    verts = []
    ring = []
    for i in range(segments):
        u = 2 * math.pi * i / segments
        row = []
        for j in range(sides):
            v = 2 * math.pi * j / sides
            p = Vector(((major + minor * math.cos(v)) * math.cos(u),
                        (major + minor * math.cos(v)) * math.sin(u),
                        minor * math.sin(v)))
            vert = bm.verts.new(m @ p)
            row.append(vert)
            verts.append(vert)
        ring.append(row)
    for i in range(segments):
        for j in range(sides):
            a = ring[i][j]
            b = ring[(i + 1) % segments][j]
            c = ring[(i + 1) % segments][(j + 1) % sides]
            d = ring[i][(j + 1) % sides]
            bm.faces.new((a, b, c, d))
    _add(verts, material, bones)


rot = lambda axis, deg: Matrix.Rotation(math.radians(deg), 4, axis)

# Cabeza grande y legible desde ISO (§14.1): cabeza, orejas, cola, bufanda y bolso separados.
ellipsoid((0, 0, 0.715), (0.135, 0.125, 0.12), "Pelaje", ["Head"], segments=14, rings=10)
ellipsoid((0, -0.095, 0.685), (0.065, 0.045, 0.045), "PelajeClaro", ["Head"])
ellipsoid((0.048, -0.112, 0.735), (0.024, 0.014, 0.026), "Ojos", ["Head"], segments=8, rings=6)
ellipsoid((-0.048, -0.112, 0.735), (0.024, 0.014, 0.026), "Ojos", ["Head"], segments=8, rings=6)
ellipsoid((0, -0.138, 0.703), (0.014, 0.01, 0.01), "Nariz", ["Head"], segments=6, rings=4)
for sx, ear in ((1, "Oreja.L"), (-1, "Oreja.R")):
    m = rot("Y", 14 * sx) @ rot("X", -8)
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.05, radius2=0.0, depth=0.1,
                                matrix=Matrix.Translation((0.075 * sx, 0.005, 0.845)) @ m @ rot("Z", 45))
    _add(res["verts"], "Pelaje", [ear, "Head"])

# Tronco
limb((0, 0, 0.56), (0, 0, 0.63), 0.05, 0.05, "Pelaje", ["Neck", "Head"])
ellipsoid((0, 0, 0.46), (0.115, 0.095, 0.14), "Pelaje", ["Spine1", "Spine", "Hips"])
ellipsoid((0, -0.03, 0.44), (0.075, 0.07, 0.1), "PelajeClaro", ["Spine1", "Spine"])
ellipsoid((0, 0.005, 0.32), (0.105, 0.09, 0.075), "Pelaje", ["Hips", "LeftUpLeg", "RightUpLeg", "Spine"])

# Extremidades
for side, sx in (("Left", 1.0), ("Right", -1.0)):
    b = lambda name: Vector(BONES[f"{side}{name}"][0])
    t = lambda name: Vector(BONES[f"{side}{name}"][1])
    limb(b("UpLeg"), t("UpLeg"), 0.047, 0.04, "Pelaje", [f"{side}UpLeg", "Hips"])
    limb(b("Leg"), t("Leg"), 0.038, 0.032, "Pelaje", [f"{side}Leg", f"{side}UpLeg"])
    ellipsoid((0.065 * sx, -0.035, 0.026), (0.04, 0.072, 0.028), "Pelaje", [f"{side}Foot", f"{side}ToeBase"])
    limb(b("Shoulder") * 0.5 + t("Shoulder") * 0.5, t("Arm"), 0.036, 0.03, "Pelaje", [f"{side}Arm", f"{side}Shoulder"])
    limb(b("ForeArm"), t("ForeArm"), 0.03, 0.026, "Pelaje", [f"{side}ForeArm", f"{side}Arm"])
    ellipsoid(t("ForeArm") + Vector((0.012 * sx, -0.003, -0.022)), (0.03, 0.026, 0.034), "PelajeClaro", [f"{side}Hand"])

# Cola en tres tramos, curvada hacia arriba
limb(BONES["Tail1"][0], BONES["Tail1"][1], 0.03, 0.027, "Pelaje", ["Tail1", "Hips"])
limb(BONES["Tail2"][0], BONES["Tail2"][1], 0.027, 0.024, "Pelaje", ["Tail2", "Tail1"])
limb(BONES["Tail3"][0], BONES["Tail3"][1], 0.024, 0.02, "Pelaje", ["Tail3", "Tail2"])

# Bufanda: anillo al cuello y una punta que cae por delante
torus((0, 0, 0.585), 0.075, 0.03, "Bufanda", ["Neck", "Spine1"], scale=(1.05, 1.0, 0.85))
box((0.045, -0.085, 0.5), (0.05, 0.016, 0.12), "Bufanda", ["Spine1"], rotation=rot("Y", -12) @ rot("X", 10))

# Bolso cruzado (correa del hombro izquierdo a la cadera derecha) y funda de la campanilla
torus((0.0, 0.0, 0.46), 0.135, 0.008, "Bolso", ["Spine1", "Spine"], rotation=rot("Y", 38), scale=(1.0, 0.8, 1.0), sides=4)
box((-0.125, -0.01, 0.345), (0.035, 0.1, 0.09), "Bolso", ["Hips"])
limb((0.1, -0.06, 0.33), (0.1, -0.06, 0.38), 0.022, 0.016, "Campanilla", ["Hips"], segments=8)

# ---------------------------------------------------------------- malla y pesos

# bmesh.to_mesh conserva el orden de vértices: se anotan los huesos de cada índice antes de liberar.
bm.verts.index_update()
allowed_bones = {}
for verts, _material, bones in parts:
    for v in verts:
        allowed_bones[v.index] = bones

mesh = bpy.data.meshes.new("Gato_Bloqueo")
bm.to_mesh(mesh)
bm.free()

body = bpy.data.objects.new("Gato_Bloqueo", mesh)
bpy.context.scene.collection.objects.link(body)
for name, color in MATERIALS.items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    if name in ("Ojos",):
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.6
    mesh.materials.append(mat)
for poly in mesh.polygons:
    poly.use_smooth = False

groups = {name: body.vertex_groups.new(name=name) for name in BONES}


def segment_distance(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (a + ab * t - p).length


for index, vertex in enumerate(mesh.vertices):
    allowed = allowed_bones[index]
    p = vertex.co
    distances = sorted((segment_distance(p, Vector(BONES[n][0]), Vector(BONES[n][1])), n) for n in allowed)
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
modifier = body.modifiers.new("Armature", "ARMATURE")
modifier.object = rig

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

height = max(v.co.z for v in mesh.vertices)
print(f"[gato_bloqueo] vertices={len(mesh.vertices)} tris~={sum(len(p.vertices) - 2 for p in mesh.polygons)} "
      f"altura_max={height:.3f} huesos={len(BONES)}")
