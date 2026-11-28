"""Pieza (o piezas) de un FBX puestas en su sitio y vistas con la cámara de la pintura de su región.

Es la vista con la que se comprueba una pieza casi a píxel: el mismo encuadre que su recorte de la pintura, con la
pieza donde la pondrá el constructor de Unity. Lo usa tools/region/pieza_en_pintura.sh, que además la monta junto
al recorte y superpuesta a él. A mano:

    ~/blender/blender --background --factory-startup --python Art/scripts/vista_pintura.py -- \\
        <f> <h0> <altura> <cam_x> <cam_z> <ancho> <alto> <WxH+X+Y> <escala> <agua 0|1> <salida.png> \\
        <pieza>@<px>,<py>,<h>,<giro> [<pieza>@...] -- <archivo.fbx> [<archivo.fbx> ...]

- f, h0, altura, cam_x, cam_z: la cámara de la pintura (focal en px, fila del horizonte, altura y posición de la
  cámara en metros), la de la clase de revisión de Unity de la región (REGION_CAMARA en su .env).
- ancho, alto: tamaño de la pintura en px. WxH+X+Y: el recorte, en px de la pintura. escala: aumento del recorte.
- agua 1: lámina a la cota ELBOSQUE_Y_AGUA (por defecto 0 m). Sin lámina, el fondo sale transparente.
- pieza@px,py,h,giro: el píxel de la pintura en el que cae el origen de la pieza, la altura de ese origen (m) y su
  giro en grados de Unity; igual que el SBlock/SPx o el `SITIO` del constructor.

Convenciones del proyecto: los kits escriben en coordenadas de Unity (x este, y arriba, z norte) con U() de kit_base,
y el FBX se reimporta en esas mismas coordenadas de Blender.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
corte = argv.index("--")
args, fbx = argv[:corte], argv[corte + 1:]
F, H0, ALTURA, CAM_X, CAM_Z, ANCHO, ALTO = (float(a) for a in args[:7])
recorte, escala, agua, salida = args[7], int(args[8]), args[9] == "1", args[10]
piezas = []
for a in args[11:]:
    nombre, sitio = a.split("@")
    px, py, h, giro = (float(v) for v in sitio.split(","))
    piezas.append((nombre, px, py, h, giro))


def U(x, y, z):
    """Unity → Blender, como kit_base.U."""
    return Vector((-x, -z, y))


def mundo(px, py, h):
    """Punto de Unity que la pintura dibuja en (px, py) a la altura h, con la cámara mirando al norte en horizontal."""
    d = F * (ALTURA - h) / (py - H0)
    return (CAM_X + (px - ANCHO / 2.0) * d / F, h, CAM_Z + d)


bpy.ops.wm.read_factory_settings(use_empty=True)
for ruta in fbx:
    bpy.ops.import_scene.fbx(filepath=ruta)
escena = bpy.context.scene
objetos = {o.name: o for o in escena.objects if o.type == "MESH"}
faltan = [n for (n, *_r) in piezas if n not in objetos]
if faltan:
    sys.exit(f"[vista_pintura] no están en los FBX: {', '.join(faltan)}")

# Solo las piezas pedidas, cada una en su sitio: se conserva su orientación de importación y se gira sobre la vertical.
for o in objetos.values():
    o.hide_render = True
for (nombre, px, py, h, giro) in piezas:
    o = objetos[nombre]
    o.hide_render = False
    giro_b = Matrix.Rotation(-math.radians(giro), 4, "Z")
    _t, rot, esc = o.matrix_world.decompose()
    o.matrix_world = Matrix.Translation(U(*mundo(px, py, h))) @ giro_b @ rot.to_matrix().to_4x4() @ Matrix.Diagonal(esc.to_4d())
    # El color de la vista es el de cada material (el del kit), no el gris por defecto del importador.
    for m in o.data.materials:
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                m.diffuse_color = tuple(bsdf.inputs["Base Color"].default_value)

escena.render.engine = "BLENDER_WORKBENCH"
escena.view_settings.view_transform = "Standard"
sombreado = escena.display.shading
sombreado.light = "STUDIO"
sombreado.color_type = "MATERIAL"
sombreado.show_object_outline = True
sombreado.show_cavity = True
sombreado.cavity_type = "WORLD"
sombreado.show_shadows = True
sombreado.shadow_intensity = 0.35
if agua:
    malla = bpy.data.meshes.new("_agua")
    malla.from_pydata([(-200.0, -200.0, 0.0), (200.0, -200.0, 0.0), (200.0, 200.0, 0.0), (-200.0, 200.0, 0.0)], [], [(0, 1, 2, 3)])
    material = bpy.data.materials.new("_agua")
    material.diffuse_color = (0.05, 0.42, 0.42, 0.72)
    malla.materials.append(material)
    lamina = bpy.data.objects.new("_agua", malla)
    lamina.location.z = float(os.environ.get("ELBOSQUE_Y_AGUA", "0"))
    escena.collection.objects.link(lamina)
mundo_b = bpy.data.worlds.new("Fondo")
mundo_b.color = (0.05, 0.3, 0.3)
escena.world = mundo_b
escena.render.film_transparent = not agua

# La cámara de la pintura: mira al norte en horizontal; el horizonte, en la fila h0 (fuera de la imagen, por arriba).
datos = bpy.data.cameras.new("Pintura")
datos.type = "PERSP"
datos.sensor_fit = "HORIZONTAL"
datos.sensor_width = 36.0
datos.lens = F * 36.0 / ANCHO
datos.shift_y = -(ALTO / 2.0 - H0) / ANCHO
datos.clip_start, datos.clip_end = 0.5, 600.0
camara = bpy.data.objects.new("Pintura", datos)
escena.collection.objects.link(camara)
camara.location = U(CAM_X, ALTURA, CAM_Z)
camara.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
escena.camera = camara

w, h, x, y = (int(v) for v in recorte.replace("x", "+").split("+"))
escena.render.resolution_x, escena.render.resolution_y = int(ANCHO) * escala, int(ALTO) * escala
escena.render.resolution_percentage = 100
escena.render.use_border = True
escena.render.use_crop_to_border = True
escena.render.border_min_x, escena.render.border_max_x = x / ANCHO, (x + w) / ANCHO
escena.render.border_min_y, escena.render.border_max_y = 1.0 - (y + h) / ALTO, 1.0 - y / ALTO
escena.render.image_settings.color_mode = "RGB" if agua else "RGBA"
escena.render.filepath = salida
bpy.ops.render.render(write_still=True)
print(f"[vista_pintura] {salida}")
