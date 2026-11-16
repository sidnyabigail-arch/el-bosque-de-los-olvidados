"""Estudio de proporciones chibi del gato (El bosque de los olvidados, H8).

Tres variantes junto al boceto actual, con la misma paleta y la misma altura de juego (0,85 m hasta
la parte superior de la cabeza, §10.3): 2, 2,5 y 3 cabezas de alto. Solo sirve para elegir la
proporción antes de producir personajes; no tiene esqueleto.

Ejecutar sin interfaz:
    ~/blender/blender --background --factory-startup --python Art/scripts/gato_chibi_estudio.py -- <carpeta de salida>

Genera:
    estudio_proporciones.png  vista de presentación (3/4), con rótulos
    estudio_iso.png           a escala real del juego en ISO (113 px/m, ampliado ×3 sin suavizar)
    estudio_proporciones.blend
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "Art/Gato/estudio_chibi")
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

H = 0.85  # altura de juego hasta la parte superior de la cabeza (sin orejas)
SPACING = 0.75

PALETTE = {
    "Pelaje": ((0.045, 0.04, 0.06), 0.65, 0.0),
    "PelajeClaro": ((0.30, 0.28, 0.33), 0.7, 0.0),
    "Oreja": ((0.72, 0.42, 0.48), 0.7, 0.0),
    "Ojo": ((0.95, 0.70, 0.15), 0.3, 0.6),
    "Pupila": ((0.02, 0.02, 0.025), 0.2, 0.0),
    "Brillo": ((1.0, 1.0, 1.0), 0.2, 2.0),
    "Nariz": ((0.78, 0.42, 0.47), 0.5, 0.0),
    "Bufanda": ((0.66, 0.07, 0.07), 0.8, 0.0),
    "Bolso": ((0.40, 0.24, 0.12), 0.8, 0.0),
    "Campanilla": ((0.90, 0.65, 0.20), 0.25, 0.0),
    "Suelo": ((0.30, 0.42, 0.25), 0.9, 0.0),
    "Rotulo": ((0.95, 0.92, 0.85), 0.5, 0.0),
}
MATS = {}
for name, (color, roughness, emission) in PALETTE.items():
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if name == "Campanilla":
        bsdf.inputs["Metallic"].default_value = 1.0
    MATS[name] = mat


def finish(obj, mat, parent):
    obj.data.materials.append(MATS[mat])
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.parent = parent
    return obj


def ell(name, loc, radii, mat, parent, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = radii
    return finish(obj, mat, parent)


def cone(name, loc, radius, depth, mat, parent, rot):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=radius, radius2=radius * 0.12, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    return finish(obj, mat, parent)


def torus(name, loc, major, minor, mat, parent, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=40, minor_segments=12, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    return finish(obj, mat, parent)


def rounded_box(name, loc, size, mat, parent):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bevel = obj.modifiers.new("Bisel", "BEVEL")
    bevel.width = min(size) * 0.3
    bevel.segments = 4
    return finish(obj, mat, parent)


def tail(name, points, radii, parent):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 1.0
    curve.bevel_resolution = 6
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for bp, p, r in zip(spline.bezier_points, points, radii):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = r
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    obj.data.materials.append(MATS["Pelaje"])
    obj.parent = parent
    return obj


def on_head(center, radii, x, dz, inset=0.004):
    """Punto del frente de la cabeza (elipsoide) a la altura dz y desplazamiento x."""
    t = 1.0 - (x / radii[0]) ** 2 - (dz / radii[2]) ** 2
    y = -radii[1] * math.sqrt(max(t, 0.0)) + inset
    return Vector((center[0] + x, y, center[2] + dz))


def build_cat(heads, offset_x, label):
    root = bpy.data.objects.new(f"Gato {label}", None)
    scene.collection.objects.link(root)
    root.location = (offset_x, 0.0, 0.0)

    head_h = H / heads
    k = head_h / 0.34  # escala de los detalles respecto a la variante media
    head_r = (head_h * 0.56, head_h * 0.50, head_h * 0.50)
    head_c = (0.0, 0.0, H - head_h / 2)
    body_top = H - head_h * 0.9
    leg_h = body_top * 0.34

    # Cuerpo en forma de pera, más estrecho que la cabeza; barriga clara.
    torso_rz = (body_top - leg_h) / 2 * 1.1
    torso_rx = max(head_r[0] * 0.58, 0.075)
    torso_ry = torso_rx * 0.85
    torso_c = (0.0, 0.0, leg_h + (body_top - leg_h) / 2)
    ell("Torso", torso_c, (torso_rx, torso_ry, torso_rz), "Pelaje", root)
    ell("Barriga", (0.0, -torso_ry * 0.42, torso_c[2] - torso_rz * 0.1), (torso_rx * 0.68, torso_ry * 0.62, torso_rz * 0.72), "PelajeClaro", root)

    # Piernas cortas y pies grandes con contacto claro al suelo (§14.1).
    for sx in (1, -1):
        ell("Pierna", (sx * torso_rx * 0.46, 0.0, leg_h * 0.6), (0.042, 0.042, leg_h * 0.62), "Pelaje", root)
        ell("Pie", (sx * torso_rx * 0.5, -0.03, 0.032), (0.05, 0.075, 0.034), "Pelaje", root)
        # Brazos cortos y manos de manopla, legibles al usar mecanismos.
        arm_len = (body_top - leg_h) * 0.8
        arm_c = (sx * (torso_rx + 0.018), -0.005, body_top - arm_len / 2 - 0.015)
        ell("Brazo", arm_c, (0.03, 0.03, arm_len / 2), "Pelaje", root, rot=(0.0, math.radians(-14 * sx), 0.0))
        ell("Mano", (sx * (torso_rx + 0.018 + math.sin(math.radians(14)) * arm_len / 2), -0.01, arm_c[2] - arm_len / 2), (0.038, 0.036, 0.036), "PelajeClaro", root)

    # Cabeza grande, orejas grandes y ojos con brillo.
    ell("Cabeza", head_c, head_r, "Pelaje", root)
    for sx in (1, -1):
        # Orejas grandes, como en los chibis: se leen desde ISO aunque la cabeza tape el cuerpo.
        ear_loc = (sx * head_r[0] * 0.55, 0.0, head_c[2] + head_h * 0.38)
        tilt = (0.0, math.radians(22 * sx), 0.0)
        cone("Oreja", ear_loc, head_h * 0.27, head_h * 0.5, "Pelaje", root, tilt)
        inner = (ear_loc[0] - sx * head_h * 0.01, -head_h * 0.1, ear_loc[2] - head_h * 0.04)
        cone("Oreja interior", inner, head_h * 0.16, head_h * 0.34, "Oreja", root, (math.radians(-10), tilt[1], 0.0))

        # Ojos grandes en la mitad baja de la cabeza.
        eye_x, eye_dz = sx * head_r[0] * 0.38, -head_h * 0.08
        eye = on_head(head_c, head_r, eye_x, eye_dz)
        yaw = (0.0, 0.0, math.radians(-16 * sx))
        ell("Ojo", eye, (head_h * 0.11, 0.02, head_h * 0.14), "Ojo", root, rot=yaw)
        ell("Pupila", eye + Vector((0, -0.006, 0)), (head_h * 0.035, 0.016, head_h * 0.1), "Pupila", root, rot=yaw)
        ell("Brillo", eye + Vector((sx * head_h * 0.035, -0.016, head_h * 0.05)), (head_h * 0.025,) * 3, "Brillo", root)

    muzzle = on_head(head_c, head_r, 0.0, -head_h * 0.26, inset=0.012)
    ell("Hocico", muzzle, (head_h * 0.14, head_h * 0.07, head_h * 0.085), "PelajeClaro", root)
    ell("Nariz", muzzle + Vector((0, -head_h * 0.06, head_h * 0.04)), (head_h * 0.035, head_h * 0.02, head_h * 0.025), "Nariz", root)

    # Bufanda roja con la campanilla delante, y bolso con correa cruzada.
    scarf_z = body_top + 0.012
    torus("Bufanda", (0.0, 0.0, scarf_z), torso_rx * 0.92, 0.03 * k ** 0.5, "Bufanda", root, scale=(1.0, 0.92, 0.8))
    ell("Punta de la bufanda", (torso_rx * 0.45, -torso_ry * 0.95, scarf_z - 0.07), (0.035, 0.012, 0.07), "Bufanda", root, rot=(math.radians(10), 0.0, math.radians(-12)))
    ell("Campanilla", (0.0, -torso_ry * 1.05, scarf_z - 0.035), (0.022,) * 3, "Campanilla", root)
    torus("Correa", torso_c, torso_rz * 1.0, 0.008, "Bolso", root, rot=(0.0, math.radians(38), 0.0), scale=(torso_rx / torso_rz * 1.12, torso_ry / torso_rz * 1.15, 1.0))
    rounded_box("Bolso", (-(torso_rx + 0.022), 0.035, leg_h + 0.07), (0.05, 0.1, 0.08), "Bolso", root)

    # Cola gruesa en S.
    base_z = leg_h + 0.06
    tail("Cola", [Vector((0, torso_ry * 0.8, base_z)), Vector((0.03, torso_ry + 0.1, base_z + 0.05)),
                  Vector((0.0, torso_ry + 0.16, base_z + 0.2)), Vector((-0.03, torso_ry + 0.12, base_z + 0.34))],
         [0.032, 0.03, 0.028, 0.02], root)

    text_label(label, (offset_x, -0.45, 0.0))
    return root


def text_label(text, loc):
    curve = bpy.data.curves.new("Rótulo", "FONT")
    curve.body = text
    curve.size = 0.075
    curve.align_x = "CENTER"
    obj = bpy.data.objects.new(f"Rótulo {text}", curve)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (math.radians(60), 0.0, 0.0)
    obj.data.materials.append(MATS["Rotulo"])
    obj["rotulo"] = True


def append_blockout(offset_x):
    """El boceto actual (gato_bloqueo.blend), para comparar."""
    path = os.path.join(ROOT, "Gato", "gato_bloqueo.blend")
    with bpy.data.libraries.load(path) as (data_from, data_to):
        data_to.objects = list(data_from.objects)
    for obj in data_to.objects:
        if obj is None:
            continue
        scene.collection.objects.link(obj)
        if obj.parent is None:
            obj.location.x += offset_x
    text_label("Boceto actual", (offset_x, -0.45, 0.0))


append_blockout(0.0)
for i, (heads, label) in enumerate(((3.0, "3 cabezas"), (2.5, "2,5 cabezas"), (2.0, "2 cabezas"))):
    build_cat(heads, SPACING * (i + 1), label)

bpy.ops.mesh.primitive_plane_add(size=12.0, location=(SPACING * 1.5, 0.0, 0.0))
finish(bpy.context.object, "Suelo", None)

# Luz suave de tarde y cielo frío de relleno.
sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
scene.collection.objects.link(sun)
sun.data.energy = 3.2
sun.data.angle = math.radians(8)
sun.rotation_euler = (math.radians(50), 0.0, math.radians(35))
world = bpy.data.worlds.new("Mundo")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.75, 1.0)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
scene.world = world
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "AgX"

target = Vector((SPACING * 1.5, 0.0, 0.42))
cam = bpy.data.objects.new("Cámara", bpy.data.cameras.new("Cámara"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"


def aim(azimuth, elevation, distance=8.0):
    direction = Vector((math.sin(math.radians(azimuth)) * math.cos(math.radians(elevation)),
                        -math.cos(math.radians(azimuth)) * math.cos(math.radians(elevation)),
                        math.sin(math.radians(elevation))))
    cam.location = target + direction * distance
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()


# Vista de presentación.
aim(25.0, 12.0)
cam.data.ortho_scale = 3.4
scene.render.resolution_x, scene.render.resolution_y = 1600, 760
scene.render.filepath = os.path.join(OUT, "estudio_proporciones.png")
bpy.ops.render.render(write_still=True)

# A escala del juego: ISO a 45° de azimut y 35° de elevación, 113 px por metro (1080 px para 9,5 m).
for obj in scene.objects:
    if obj.get("rotulo"):
        obj.hide_render = True
aim(45.0, 35.0)
width_px, height_px = 400, 160
cam.data.ortho_scale = width_px / 113.0
scene.render.resolution_x, scene.render.resolution_y = width_px, height_px
small = os.path.join(OUT, "_iso_pequeno.png")
scene.render.filepath = small
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(small)
pixels = np.array(img.pixels[:], dtype=np.float32).reshape(height_px, width_px, 4)
big = np.repeat(np.repeat(pixels, 3, axis=0), 3, axis=1)
out = bpy.data.images.new("iso", width_px * 3, height_px * 3, alpha=True)
out.pixels = big.ravel()
out.filepath_raw = os.path.join(OUT, "estudio_iso.png")
out.file_format = "PNG"
out.save()
os.remove(small)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "estudio_proporciones.blend"))
print("[El Bosque] estudio guardado en", OUT)
