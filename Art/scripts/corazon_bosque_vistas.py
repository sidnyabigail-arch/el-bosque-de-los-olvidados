"""Comparaciones de los árboles del bosque del Corazón Blanco con la pintura, vistos como los ve el juego.

Las vistas previas de los kits (Workbench, luz de estudio) no sirven para juzgar una copa: el juego la pinta con
`Dibujo.shader` (tinta en dos tonos según la normal y la luz del cielo, que viene del norte y de arriba) y la pintura la
enseña desde su cámara, que mira en horizontal desde 53 m de altura y 144 m al sur: unos 20° de picado sobre cada copa
(el «53» de REGION_CAMARA es la altura en metros, no un ángulo). Este guion pone las piezas del FBX en su sitio y las
saca:

- con la cámara de la pintura (la misma proyección que `vista_pintura.py`), con el encuadre de su recorte;
- con la cámara de juego (ortográfica, 35° de picado), de frente y por el dorso;
- con 53° de picado, como prueba de que la copa aguanta vista desde más arriba;
- y un grupo de siete árboles con la cámara de la pintura, para ponerlo junto a `det-bosque-fondo`.

El sombreado imita el del juego con EEVEE: paso suave de sombra a luz en la normal (centro 0,25, rampa 0,35), sombra
arrojada al 55 %, normales sin volver en las caras traseras (las hojas son de dos caras) y un color de luz y otro de
sombra por clave, MEDIDOS EN LA PINTURA (tabla TONOS). Encima va el contorno a tinta de `Bordes.shader`: un píxel se
perfila si algún vecino queda más de 12 cm detrás (en perspectiva el umbral crece con la distancia, así que con la
cámara de la pintura solo se perfilan siluetas enteras; con la de juego, cada hoja que vuela 12 cm sobre lo de atrás).
No es una captura de Unity: sirve para juzgar forma, grano y reparto de tonos; el color final se calibra en
`SandboxBuilder.CorazonKit.cs` contra esos mismos tonos.

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_bosque_vistas.py -- \\
        Art/CorazonBlanco/region/fbx/Corazon_Vegetacion.fbx Art/CorazonBlanco/region/vistas [cmp] [grupo] [Pieza ...]

Sin más argumentos hace las cinco comparaciones (`cmp_Arbol_*.jpg`) y el grupo (`bosque/cmp_grupo_bosque.jpg`). Las
imágenes sueltas quedan en `<vistas>/bosque/`. Necesita ImageMagick (`magick`) para montar.
"""

import math
import os
import random
import subprocess
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PINTURA = os.path.join(RAIZ, "Art/Regions/conceptos-v1/07-corazon-blanco-v2.png")
ANCHO, ALTO = 1536, 1024
# REGION_CAMARA de tools/region/regiones/corazon.env: focal (px), fila del horizonte, altura, x y z de la cámara (m).
F, H0, ALTURA, CAM_X, CAM_Z = 5899.0, -1666.0, 53.03, -0.17, -144.16
# La luz de la escena (BuildCorazonLighting): el cielo del anochecer, del norte y de arriba, a 65° de elevación.
LUZ = Vector((0.0, math.sin(math.radians(65.0)), math.cos(math.radians(65.0))))
UMBRAL, RAMPA, SOMBRA_ARROJADA = 0.25, 0.35, 0.55
# Bordes.shader con los valores de PixelArt.cs: color (sRGB) e intensidad del contorno, salto de profundidad (m) y grosor
# (píxeles a 1080 de alto). La cámara de juego enseña 9,5 m de alto (CameraRigISO.visibleHeight).
TINTA, TINTA_FUERZA, TINTA_SALTO, TINTA_PX = (41, 26, 18), 0.65, 0.12, 1.5
ALTO_JUEGO = 9.5
LEJOS = 400.0

# Clave → (color a la luz, color en sombra), sRGB 0–255, medidos en la pintura sobre las copas de los dos árboles
# grandes (k-medias de `270x120+0+440` y `235x85+1300+555`) y sus troncos. El núcleo es de una cara.
TONOS = {
    "HojaBosqueClara": ((142, 152, 122), (96, 116, 108)),
    "HojaBosqueMedia": ((80, 100, 98), (56, 78, 86)),
    "HojaBosque": ((46, 66, 76), (32, 46, 58)),
    "HojaBosqueSombra": ((27, 37, 46), (21, 29, 38)),
    "CortezaParda": ((92, 74, 75), (56, 45, 50)),
}
UNA_CARA = {"HojaBosqueSombra", "CortezaParda"}
FONDO = (24, 33, 42)          # lo que se ve entre los árboles pintados
SUELO = (40, 52, 58)

# Pieza → (píxel del origen, altura del suelo en ese sitio, giro, recorte de la pintura): los sitios del constructor
# (CSitios) para los árboles pintados; los de fondo no tienen sitio propio y se ponen dentro de `det-bosque-fondo`. Como
# el constructor, el pie va 0,10 m hundido en el suelo.
SITIOS = {
    "Arbol_Bosque_A": ((132, 690), -0.4, 0.0, (270, 400, 0, 320)),
    "Arbol_Bosque_B": ((1429, 881), -0.4, 90.0, (266, 500, 1270, 430)),
    "Arbol_Bosque_C": ((1300, 420), 0.0, 40.0, (300, 400, 1150, 60)),
    "Arbol_Fondo_A": ((1310, 300), 0.0, 0.0, (420, 320, 1100, 0)),
    "Arbol_Fondo_B": ((1310, 300), 0.0, 0.0, (420, 320, 1100, 0)),
}
HUNDIDO = 0.1
# El grupo: siete árboles juntos, como los planta el constructor (cada 4–6 m, giro al azar), donde la pintura enseña
# `det-bosque-fondo`: tres delante (su pie queda por debajo del encuadre), dos en medio (asoman sus troncos entre las
# copas) y dos detrás (el encuadre les corta la copa por arriba).
GRUPO_RECORTE = (420, 210, 1100, 0)
GRUPO = [("Arbol_Fondo_A", 15.0, 31.0, 40.0), ("Arbol_Fondo_B", 24.5, 29.5, 200.0),
         ("Arbol_Fondo_B", 11.0, 23.5, 75.0), ("Arbol_Bosque_C", 19.5, 23.0, 120.0),
         ("Arbol_Bosque_A", 9.5, 15.5, 250.0), ("Arbol_Fondo_A", 15.5, 17.0, 160.0), ("Arbol_Bosque_B", 21.5, 15.0, 300.0)]


def U(x, y, z):
    """Unity → Blender, como kit_base.U."""
    return Vector((-x, -z, y))


def lineal(c):
    def canal(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(canal(v) for v in c)


def mundo(px, py, h):
    """Punto de Unity que la pintura dibuja en (px, py) a la altura h."""
    d = F * (ALTURA - h) / (py - H0)
    return (CAM_X + (px - ANCHO / 2.0) * d / F, h, CAM_Z + d)


def material_juego(mat, luz, sombra, una_cara):
    """Sustituye los nodos del material por la tinta del juego: mezcla del color de sombra y el de luz según la normal
    (sin volverla en las caras traseras) y la sombra arrojada."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    # Normal sin volver: Blender la invierte en las caras traseras; el juego no.
    signo = nt.nodes.new("ShaderNodeMath")
    signo.operation = "MULTIPLY_ADD"
    signo.inputs[1].default_value, signo.inputs[2].default_value = -2.0, 1.0
    nt.links.new(geo.outputs["Backfacing"], signo.inputs[0])
    normal = nt.nodes.new("ShaderNodeVectorMath")
    normal.operation = "SCALE"
    nt.links.new(geo.outputs["Normal"], normal.inputs[0])
    nt.links.new(signo.outputs[0], normal.inputs["Scale"])
    punto = nt.nodes.new("ShaderNodeVectorMath")
    punto.operation = "DOT_PRODUCT"
    nt.links.new(normal.outputs["Vector"], punto.inputs[0])
    punto.inputs[1].default_value = U(*LUZ)
    rampa = nt.nodes.new("ShaderNodeMapRange")
    rampa.interpolation_type = "SMOOTHSTEP"
    rampa.inputs["From Min"].default_value, rampa.inputs["From Max"].default_value = UMBRAL - RAMPA, UMBRAL + RAMPA
    nt.links.new(punto.outputs["Value"], rampa.inputs["Value"])
    # Sombra arrojada: una superficie blanca que mira a la luz vale 1 al sol y 0 a la sombra.
    difuso = nt.nodes.new("ShaderNodeBsdfDiffuse")
    difuso.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    difuso.inputs["Normal"].default_value = U(*LUZ)
    a_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(difuso.outputs[0], a_rgb.inputs[0])
    arrojada = nt.nodes.new("ShaderNodeMapRange")
    arrojada.inputs["To Min"].default_value, arrojada.inputs["To Max"].default_value = 1.0 - SOMBRA_ARROJADA, 1.0
    nt.links.new(a_rgb.outputs["Color"], arrojada.inputs["Value"])
    total = nt.nodes.new("ShaderNodeMath")
    total.operation = "MULTIPLY"
    nt.links.new(rampa.outputs["Result"], total.inputs[0])
    nt.links.new(arrojada.outputs["Result"], total.inputs[1])
    mezcla = nt.nodes.new("ShaderNodeMix")
    mezcla.data_type = "RGBA"
    mezcla.inputs["A"].default_value = (*lineal(sombra), 1.0)
    mezcla.inputs["B"].default_value = (*lineal(luz), 1.0)
    nt.links.new(total.outputs[0], mezcla.inputs["Factor"])
    emision = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mezcla.outputs["Result"], emision.inputs["Color"])
    salida = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emision.outputs[0], salida.inputs["Surface"])
    mat.use_backface_culling = una_cara


def plano(nombre, color, y):
    malla = bpy.data.meshes.new(nombre)
    malla.from_pydata([tuple(U(x, y, z)) for (x, z) in ((-300, -300), (300, -300), (300, 300), (-300, 300))], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new(nombre)
    material_juego(mat, color, tuple(int(v * 0.72) for v in color), False)
    malla.materials.append(mat)
    o = bpy.data.objects.new(nombre, malla)
    bpy.context.scene.collection.objects.link(o)
    return o


def prepara(fbx):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
    escena = bpy.context.scene
    escena.render.engine = "BLENDER_EEVEE"
    escena.view_settings.view_transform = "Standard"
    escena.view_settings.look = "None"
    escena.render.film_transparent = False
    escena.render.image_settings.file_format = "PNG"
    escena.render.resolution_percentage = 100
    try:
        escena.eevee.taa_render_samples = 32
    except AttributeError:
        pass
    mundo_b = bpy.data.worlds.new("Fondo")
    mundo_b.use_nodes = True
    fondo = mundo_b.node_tree.nodes.get("Background")
    fondo.inputs["Color"].default_value = (*lineal(FONDO), 1.0)
    fondo.inputs["Strength"].default_value = 1.0
    escena.world = mundo_b
    sol = bpy.data.objects.new("Cielo", bpy.data.lights.new("Cielo", "SUN"))
    sol.data.energy = math.pi
    sol.data.angle = math.radians(3.0)
    sol.rotation_euler = U(*LUZ).to_track_quat("Z", "Y").to_euler()
    escena.collection.objects.link(sol)
    for mat in bpy.data.materials:
        if mat.name in TONOS:
            material_juego(mat, *TONOS[mat.name], mat.name in UNA_CARA)
        else:
            c = tuple(int(255 * max(0.0, v) ** (1 / 2.2)) for v in mat.diffuse_color[:3])
            material_juego(mat, c, tuple(int(v * 0.72) for v in c), False)
    piezas = {o.name: o for o in escena.objects if o.type == "MESH"}
    for o in piezas.values():
        o.hide_render = True
    return escena, piezas


def poner(piezas, puestos, nombre, x, y, z, giro):
    """Copia enlazada de la pieza en (x, y, z) de Unity con ese giro (grados de Unity)."""
    base = piezas[nombre]
    o = base.copy()
    bpy.context.scene.collection.objects.link(o)
    _t, rot, esc = base.matrix_world.decompose()
    o.matrix_world = Matrix.Translation(U(x, y, z)) @ Matrix.Rotation(-math.radians(giro), 4, "Z") @ rot.to_matrix().to_4x4() @ Matrix.Diagonal(esc.to_4d())
    o.hide_render = False
    puestos.append(o)
    return o


def quitar(puestos):
    for o in puestos:
        bpy.data.objects.remove(o, do_unlink=True)
    puestos.clear()


def camara_pintura(escena, recorte, escala):
    datos = bpy.data.cameras.new("Pintura")
    datos.type = "PERSP"
    datos.sensor_fit = "HORIZONTAL"
    datos.sensor_width = 36.0
    datos.lens = F * 36.0 / ANCHO
    datos.shift_y = -(ALTO / 2.0 - H0) / ANCHO
    datos.clip_start, datos.clip_end = 0.5, 600.0
    cam = bpy.data.objects.new("Pintura", datos)
    escena.collection.objects.link(cam)
    cam.location = U(CAM_X, ALTURA, CAM_Z)
    cam.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
    escena.camera = cam
    w, h, x, y = recorte
    escena.render.resolution_x, escena.render.resolution_y = ANCHO * escala, ALTO * escala
    escena.render.use_border = True
    escena.render.use_crop_to_border = True
    escena.render.border_min_x, escena.render.border_max_x = x / ANCHO, (x + w) / ANCHO
    escena.render.border_min_y, escena.render.border_max_y = 1.0 - (y + h) / ALTO, 1.0 - y / ALTO
    return cam


def camara_orto(escena, centro, ancho, picado, desde_norte=False, resolucion=(900, 900)):
    """Cámara ortográfica que mira al `centro` (Unity) con ese picado, desde el sur (o desde el norte)."""
    datos = bpy.data.cameras.new("Orto")
    datos.type = "ORTHO"
    datos.ortho_scale = ancho
    datos.clip_start, datos.clip_end = 0.5, 400.0
    cam = bpy.data.objects.new("Orto", datos)
    escena.collection.objects.link(cam)
    e = math.radians(picado)
    hacia = Vector((0.0, -math.sin(e), math.cos(e) * (-1.0 if desde_norte else 1.0)))      # Unity: hacia dónde mira
    cam.location = U(*(Vector(centro) - hacia * 120.0))
    cam.rotation_euler = (-U(*hacia)).to_track_quat("Z", "Y").to_euler()
    escena.camera = cam
    escena.render.use_border = False
    escena.render.resolution_x, escena.render.resolution_y = resolucion
    return cam


def _material_fondo():
    """Material que pinta la profundidad (distancia a lo largo del eje de la cámara, entre LEJOS)."""
    mat = bpy.data.materials.get("_profundidad")
    if mat:
        return mat
    mat = bpy.data.materials.new("_profundidad")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    cam = nt.nodes.new("ShaderNodeCameraData")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = LEJOS
    nt.links.new(cam.outputs["View Z Depth"], div.inputs[0])
    emision = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(div.outputs[0], emision.inputs["Color"])
    salida = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emision.outputs[0], salida.inputs["Surface"])
    mat.use_backface_culling = False
    return mat


def _pixeles(ruta):
    img = bpy.data.images.load(ruta)
    w, h = img.size
    datos = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(datos)
    bpy.data.images.remove(img)
    return datos.reshape(h, w, 4)


def contorno(escena, ruta, alto_imagen):
    """El contorno a tinta de Bordes.shader sobre la imagen ya sacada: segunda pasada con la profundidad y la misma regla
    (ocho vecinos a la distancia del grosor; se perfila el píxel de delante si alguno queda más de un salto detrás y él
    está delante de la media). `alto_imagen` es el alto en píxeles del cuadro entero, que fija el grosor."""
    capa = bpy.context.view_layer
    fondo = escena.world.node_tree.nodes.get("Background")
    color_fondo = tuple(fondo.inputs["Color"].default_value)
    muestras = escena.eevee.taa_render_samples
    formato = escena.render.image_settings.file_format
    capa.material_override = _material_fondo()
    fondo.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    escena.eevee.taa_render_samples = 1
    escena.render.image_settings.file_format = "OPEN_EXR"
    escena.render.image_settings.color_depth = "32"
    exr = os.path.splitext(ruta)[0] + "_prof.exr"
    escena.render.filepath = exr
    bpy.ops.render.render(write_still=True)
    capa.material_override = None
    fondo.inputs["Color"].default_value = color_fondo
    escena.eevee.taa_render_samples = muestras
    escena.render.image_settings.file_format = formato
    escena.render.image_settings.color_depth = "8"
    prof = _pixeles(exr)[:, :, 0].astype(np.float64) * LEJOS
    os.remove(exr)
    orto = escena.camera.data.type == "ORTHO"
    umbral = np.full_like(prof, TINTA_SALTO) if orto else TINTA_SALTO * np.maximum(1.0, prof * 0.25)
    px = max(1.0, TINTA_PX * alto_imagen / 1080.0)
    d = 0.7071
    detras = np.zeros_like(prof)
    suma = np.zeros_like(prof)
    h, w = prof.shape
    relleno = int(math.ceil(px)) + 1
    ancha = np.pad(prof, relleno, mode="edge")
    for (ox, oy) in ((-1, 0), (1, 0), (0, -1), (0, 1), (-d, -d), (d, d), (d, -d), (-d, d)):
        dx, dy = int(round(ox * px)), int(round(oy * px))
        vecino = ancha[relleno + dy:relleno + dy + h, relleno + dx:relleno + dx + w]
        salto = vecino - prof
        detras = np.maximum(detras, salto)
        suma += salto
    tinta = (detras > umbral) & (suma > umbral)
    # La imagen sale con antialias y la tinta no: se suaviza un píxel para que no quede dentada.
    f = tinta.astype(np.float64)
    suave = f.copy()
    borde = np.pad(f, 1, mode="edge")
    for (dx, dy) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        suave += borde[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] * 0.5
    suave = np.clip(suave / 2.0, 0.0, 1.0) * TINTA_FUERZA
    img = bpy.data.images.load(ruta)
    datos = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(datos)
    datos = datos.reshape(h, w, 4)
    # Los píxeles del PNG cargado están en sRGB: la mezcla se hace en lineal, como el juego.
    lin = np.where(datos[:, :, :3] <= 0.04045, datos[:, :, :3] / 12.92, ((datos[:, :, :3] + 0.055) / 1.055) ** 2.4)
    lin = lin * (1.0 - suave[:, :, None]) + np.array(lineal(TINTA))[None, None, :] * suave[:, :, None]
    datos[:, :, :3] = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.maximum(lin, 1e-9), 1 / 2.4) - 0.055)
    img.pixels.foreach_set(datos.ravel())
    img.filepath_raw = ruta
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def saca(escena, ruta, alto_imagen=None):
    escena.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    contorno(escena, ruta, alto_imagen or escena.render.resolution_y)
    cam = escena.camera
    escena.camera = None
    bpy.data.objects.remove(cam, do_unlink=True)
    print(f"[vista] {ruta}")


def magick(*args):
    subprocess.run(["magick", *[str(a) for a in args]], check=True)


def rotulo(ruta, texto, alto):
    """Entrada de montaje: la imagen a `alto` px con un rótulo debajo."""
    return ["(", ruta, "-resize", f"x{alto}", "-background", "#1c1c22", "-fill", "#d8d8e0", "-pointsize", "22",
            "-gravity", "south", "-splice", "0x40", "-annotate", "+0+8", texto, ")"]


def comparacion(escena, piezas, nombre, carpeta, salida):
    """cmp_<Pieza>.jpg: recorte | en su sitio con la cámara de la pintura | juego 35° | dorso 35° | 53°."""
    (px, py), h, giro, recorte = SITIOS[nombre]
    w, hh, x, y = recorte
    escala = 3
    puestos = []
    sx, _sy, sz = mundo(px, py, h)
    poner(piezas, puestos, nombre, sx, h - HUNDIDO, sz, giro)
    suelo = plano("_suelo", SUELO, h)
    camara_pintura(escena, recorte, escala)
    en_sitio = os.path.join(carpeta, f"{nombre}_pintura.png")
    saca(escena, en_sitio, alto_imagen=ALTO * escala)
    quitar(puestos)
    bpy.data.objects.remove(suelo, do_unlink=True)
    # Sola, en el origen: cámara de juego (35°), su dorso y 53°.
    poner(piezas, puestos, nombre, 0.0, -HUNDIDO, 0.0, 0.0)
    suelo = plano("_suelo", SUELO, 0.0)
    caja = [puestos[0].matrix_world @ Vector(c) for c in puestos[0].bound_box]
    alto_p = max(c.z for c in caja)
    ancho_p = max(max(abs(c.x), abs(c.y)) for c in caja) * 2.0
    # A la escala del juego a 1080p (9,5 m de alto en 1080 px): la imagen cuadrada que hace falta para que quepa la pieza.
    lado = max(ancho_p, alto_p) * 1.12
    px = int(round(lado * 1080.0 / ALTO_JUEGO))
    vistas = []
    for (clave, picado, norte) in (("juego", 35.0, False), ("dorso", 35.0, True), ("picado53", 53.0, False)):
        camara_orto(escena, (0.0, alto_p * 0.52, 0.0), lado, picado, norte, resolucion=(px, px))
        ruta = os.path.join(carpeta, f"{nombre}_{clave}.png")
        saca(escena, ruta, alto_imagen=1080)
        vistas.append(ruta)
    quitar(puestos)
    bpy.data.objects.remove(suelo, do_unlink=True)
    alto = 780
    crop = os.path.join(carpeta, f"{nombre}_recorte.png")
    magick(PINTURA, "-crop", f"{w}x{hh}+{x}+{y}", "+repage", "-filter", "Lanczos", "-resize", f"{w * escala}x{hh * escala}!", crop)
    partes = rotulo(crop, "pintura", alto) + rotulo(en_sitio, "en su sitio, cámara de la pintura (20° de picado)", alto)
    partes += rotulo(vistas[0], "cámara de juego (35°), con su contorno", alto) + rotulo(vistas[1], "dorso (35°, desde el norte)", alto)
    partes += rotulo(vistas[2], "53° de picado", alto)
    magick(*partes, "-bordercolor", "#1c1c22", "-border", "8x8", "-background", "#1c1c22", "+append", "-quality", "88", salida)
    print(f"[cmp] {salida}")


def grupo(escena, piezas, carpeta, salida):
    """Siete árboles juntos con la cámara de la pintura, al lado de det-bosque-fondo."""
    puestos = []
    for (nombre, x, z, giro) in GRUPO:
        poner(piezas, puestos, nombre, x, -HUNDIDO, z, giro)
    suelo = plano("_suelo", SUELO, 0.0)
    w, h, x, y = GRUPO_RECORTE
    escala = 4
    camara_pintura(escena, GRUPO_RECORTE, escala)
    ruta = os.path.join(carpeta, "grupo_pintura.png")
    saca(escena, ruta, alto_imagen=ALTO * escala)
    quitar(puestos)
    bpy.data.objects.remove(suelo, do_unlink=True)
    crop = os.path.join(carpeta, "grupo_recorte.png")
    magick(PINTURA, "-crop", f"{w}x{h}+{x}+{y}", "+repage", "-filter", "Lanczos", "-resize", f"{w * escala}x{h * escala}!", crop)
    alto = 840
    magick(*rotulo(crop, "pintura: det-bosque-fondo (420x210+1100+0)", alto),
           *rotulo(ruta, "grupo de siete árboles del kit (2 Fondo_A, 2 Fondo_B, Bosque_A, B y C), misma cámara y encuadre", alto),
           "-bordercolor", "#1c1c22", "-border", "8x8", "-background", "#1c1c22", "-append", "-quality", "88", salida)
    print(f"[cmp] {salida}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    fbx, vistas = argv[0], argv[1]
    resto = argv[2:]
    carpeta = os.path.join(vistas, "bosque")
    os.makedirs(carpeta, exist_ok=True)
    escena, piezas = prepara(fbx)
    nombres = [a for a in resto if a in SITIOS] or list(SITIOS)
    hacer_cmp = "cmp" in resto or not [a for a in resto if a in ("cmp", "grupo")]
    hacer_grupo = "grupo" in resto or not [a for a in resto if a in ("cmp", "grupo")]
    if hacer_cmp:
        for nombre in nombres:
            if nombre not in piezas:
                print(f"[aviso] {nombre} no está en {fbx}")
                continue
            comparacion(escena, piezas, nombre, carpeta, os.path.join(vistas, f"cmp_{nombre}.jpg"))
    if hacer_grupo:
        grupo(escena, piezas, carpeta, os.path.join(carpeta, "cmp_grupo_bosque.jpg"))


main()
