"""Gato protagonista a partir del modelo de Tripo: malla y textura tal cual, esqueleto y pesos nuevos.

    ~/blender/blender --background --factory-startup --python Art/scripts/gato_tripo.py -- \\
        Art/Personajes/gato/gato_tripo_v1.blend Art/Personajes/fbx/Gato.fbx Art/Personajes/gato/vistas/tripo [modo]

Sin argumentos hace eso mismo con `todo`. Modos: `todo` (vistas de reposo, poses de prueba, medición de aristas y vista
de juego), `reposo`, `poses`, `juego`, `pesos` (mapas de pesos por hueso) o `nada` (solo `.blend` y FBX). Al final
siempre reimporta el FBX y dice qué trae (`[fbx]`). Para iterar, saca a una carpeta temporal (los tres primeros
argumentos).

Parte SIEMPRE del FBX original (`Art/Personajes/gato/tripo/original/`, que no se toca) y lo rehace todo: nada de lo que
hay en el `.blend` está hecho a mano.

Qué hace, por orden:

1. Importa el FBX y se queda solo con la malla (una, de 9 406 vértices y una sola isla: cuerpo, bufanda, campanita,
   bolso, correa y cola están FUNDIDOS en una cáscara). Tira el esqueleto automático de Tripo (67 huesos) y sus pesos.
2. Limpia: el bigote suelto de la derecha del gato acababa en un gancho (los 8 vértices de la punta se funden en uno).
   No se toca nada más: ni la forma ni las UV.
3. Coloca: el centro del cuerpo (no el de la caja) en x = 0, el suelo en z = 0, mirando a −Y, y lo escala para que el
   centro de los ojos quede a 0,640 m (ESCALA).
4. Textura: copia del color a 2048² en `Art/Personajes/gato/texturas/gato_tripo_color.png`, con los huecos entre islas
   de UV rellenados con el color del borde (el atlas de Tripo son cientos de islas pequeñas: sin eso, los mipmaps
   meten negro en las costuras). Un material, `Textura`.
5. Parte la malla en piezas (pelo, bufanda, cabo, campanita, bolso, correa…) por el color de la textura y por dónde
   está cada vértice, porque no hay islas que separar.
6. Esqueleto: los 26 huesos del gato del juego con sus nombres y jerarquía, y además `Tail4`, `Tail5`,
   `Bufanda1..4` (hijos del pecho), `Campanita` (hija del cuello), `Bolso` (hijo de la columna) y `Dedos.L/R`: 36.
7. Pesos: cada hueso tiene unas semillas (vértices que son suyos sin duda) y el resto se reparte resolviendo la
   ecuación de Laplace sobre la malla entre esas semillas (interpolación armónica): en un tubo, todos los vértices de un
   anillo salen con el mismo peso. Cabeza, bolso y campanita son rígidos; cola y cabo llevan rampas rectas a lo largo
   de su eje; la cabeza se funde con el cuerpo solo dentro de la bufanda, que hace de cuello.
8. Guarda el `.blend`, exporta el FBX como los demás personajes (sin clips) y lo comprueba reimportándolo.
9. Pruebas: posa el esqueleto, saca cada pose con la textura y mide las aristas que se estiran o encogen.

Convenio de las poses: como `gato_animaciones.py` (giros en grados sobre los ejes del armature).

Variables: `GATO_TEXTURA` (otra ruta para la copia de la textura) y `GATO_TEXTURA_REHACER=0` (no rehacerla si existe).
Si el primer render se queda colgado (sesión de Wayland bloqueada o sin atender), lanza Blender sin pantalla:
`env -u WAYLAND_DISPLAY -u DISPLAY ~/blender/blender --background …`.
"""

import heapq
import math
import os
import subprocess
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORIGINAL = os.path.join(RAIZ, "Art/Personajes/gato/tripo/original/tripo_convert_da53790f-ad20-40fa-bd4a-4e479748a08f.fbx")
COLOR_ORIGINAL = os.path.join(ORIGINAL[:-4] + ".fbm", "tripo_node_3f074551-73f9-4663-ab8e-0a10e82b00dc_BaseColor.jpg")
TEXTURA = os.environ.get("GATO_TEXTURA") or os.path.join(RAIZ, "Art/Personajes/gato/texturas/gato_tripo_color.png")
TEXTURA_LADO = 2048

# ---------------------------------------------------------------- colocación
# Medido en el original (metros, Z arriba, mira a −Y): los pies ocupan x −0,099…+0,016 y +0,085…+0,202 y las puntas de
# las orejas caen en −0,120 y +0,225, así que el eje del cuerpo está en x = +0,052 (la caja está centrada en 0 porque
# el cabo de la bufanda sale hacia −x). En fondo, la huella de los pies va de y −0,112 a +0,009 y la cadera está en
# −0,052: el origen va en y = −0,050. El centro de los ojos (iris de z 0,706 a 0,784) está a z = 0,745.
CENTRO_X, CENTRO_Y = 0.052, -0.050
OJOS_ORIGINAL = 0.745
OJOS = 0.640                       # altura de los ojos en el juego (el tope que admite la cámara: 0,60–0,64)
ESCALA = OJOS / OJOS_ORIGINAL      # 0,859

# El gancho del bigote derecho: caja (x, y, z) en el espacio ORIGINAL que encierra los 8 vértices de la punta, y el
# punto donde se funden (el centro del último anillo sano del bigote).
GANCHO = ((-0.146, -0.127), (-0.132, -0.117), (0.686, 0.697))
GANCHO_FIN = (-0.121, -0.136, 0.700)


def a_juego(p):
    """Punto del espacio original de Tripo → espacio del juego."""
    return Vector(((p[0] - CENTRO_X) * ESCALA, (p[1] - CENTRO_Y) * ESCALA, p[2] * ESCALA))


# ---------------------------------------------------------------- 1–3. importar, limpiar, colocar


def importar():
    """Escena vacía con la malla de Tripo sola, limpia y colocada. Devuelve el objeto."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    bpy.ops.wm.fbx_import(filepath=ORIGINAL)
    malla = next(o for o in bpy.data.objects if o.type == "MESH")
    tripo = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    datos = malla.data
    print(f"[tripo] original: {len(datos.vertices)} vértices, {sum(len(p.vertices) - 2 for p in datos.polygons)} triángulos, "
          f"{len(datos.uv_layers)} UV, {len(datos.materials)} material, esqueleto de {sum(len(a.data.bones) for a in tripo)} huesos")
    mundo = malla.matrix_world.copy()
    malla.parent = None
    malla.matrix_world = mundo
    for mod in list(malla.modifiers):
        malla.modifiers.remove(mod)
    malla.vertex_groups.clear()
    for a in tripo:
        bpy.data.objects.remove(a, do_unlink=True)
    for a in list(bpy.data.armatures):
        bpy.data.armatures.remove(a)
    datos.transform(mundo)
    malla.matrix_world = Matrix.Identity(4)

    # Limpieza: el gancho del bigote.
    bm = bmesh.new()
    bm.from_mesh(datos)
    (x0, x1), (y0, y1), (z0, z1) = GANCHO
    gancho = [v for v in bm.verts if x0 < v.co.x < x1 and y0 < v.co.y < y1 and z0 < v.co.z < z1]
    antes = len(bm.verts)
    if gancho:
        bmesh.ops.pointmerge(bm, verts=gancho, merge_co=Vector(GANCHO_FIN))
    print(f"[tripo] limpieza: gancho del bigote, {len(gancho)} vértices fundidos en uno ({antes} → {len(bm.verts)} vértices)")
    bm.to_mesh(datos)
    bm.free()

    # Las normales personalizadas del FBX son las suaves de los vértices (comprobado: producto escalar 1,000 en las
    # 39 688 esquinas): se quitan para que sigan a la malla al deformarse.
    if "custom_normal" in datos.attributes:
        datos.attributes.remove(datos.attributes["custom_normal"])
    for p in datos.polygons:
        p.use_smooth = True

    datos.transform(Matrix.Diagonal((ESCALA, ESCALA, ESCALA, 1.0)) @ Matrix.Translation((-CENTRO_X, -CENTRO_Y, 0.0)))
    datos.update()
    malla.name = "Gato_Malla"
    datos.name = "Gato"
    datos.uv_layers[0].name = "UVMap"
    co = coordenadas(datos)
    print(f"[tripo] colocada: escala {ESCALA:.4f}; caja x {co[:, 0].min():+.3f}…{co[:, 0].max():+.3f}, "
          f"y {co[:, 1].min():+.3f}…{co[:, 1].max():+.3f}, z {co[:, 2].min():.3f}…{co[:, 2].max():.3f}")
    return malla


def coordenadas(datos):
    co = np.empty(len(datos.vertices) * 3, dtype=np.float64)
    datos.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


# ---------------------------------------------------------------- 4. textura


def _leer_imagen(ruta):
    img = bpy.data.images.load(ruta)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def _guardar_imagen(px, ruta):
    h, w = px.shape[:2]
    img = bpy.data.images.new("_salida", w, h, alpha=False)
    img.pixels.foreach_set(np.ascontiguousarray(px, dtype=np.float32).ravel())
    img.filepath_raw = ruta
    img.file_format = "PNG" if ruta.lower().endswith(".png") else "JPEG"
    img.save()
    bpy.data.images.remove(img)


def cobertura_uv(datos, lado):
    """Máscara (lado × lado, fila 0 abajo como en Blender) de los téxeles que pisa algún triángulo de la malla."""
    datos.calc_loop_triangles()
    uv = np.empty(len(datos.loops) * 2, dtype=np.float64)
    datos.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * lado
    tl = np.empty(len(datos.loop_triangles) * 3, dtype=np.int32)
    datos.loop_triangles.foreach_get("loops", tl)
    tri = uv[tl.reshape(-1, 3)]
    mascara = np.zeros((lado, lado), dtype=bool)
    for a, b, c in tri:
        x0, x1 = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(lado - 1, math.ceil(max(a[0], b[0], c[0]))))
        y0, y1 = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(lado - 1, math.ceil(max(a[1], b[1], c[1]))))
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue
        l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d
        l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
        l3 = 1.0 - l1 - l2
        # Medio téxel de margen: el borde del triángulo también cuenta.
        m = 0.5 / max(1e-9, math.sqrt(abs(d)))
        dentro = (l1 >= -m) & (l2 >= -m) & (l3 >= -m)
        mascara[y0:y1 + 1, x0:x1 + 1] |= dentro
    return mascara


def hacer_textura(datos, rehacer=True):
    """Copia del color para el juego: 2048², con los huecos entre islas rellenados desde el borde de las islas."""
    if not rehacer and os.path.exists(TEXTURA):
        return
    px = _leer_imagen(COLOR_ORIGINAL)[:, :, :3].astype(np.float64)
    h, w = px.shape[:2]
    f = w // TEXTURA_LADO
    # Media de cada bloque en luz lineal (los JPEG van en sRGB).
    lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
    lin = lin.reshape(TEXTURA_LADO, f, TEXTURA_LADO, f, 3).mean(axis=(1, 3))
    cub = cobertura_uv(datos, TEXTURA_LADO)
    cubierto = int(cub.sum())
    # Relleno: cada pasada, los téxeles vacíos con algún vecino lleno toman la media de sus vecinos llenos.
    lleno = cub.copy()
    img = lin * lleno[:, :, None]
    pasadas = 0
    while not lleno.all() and pasadas < 64:
        suma = np.zeros_like(img)
        n = np.zeros(lleno.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            suma += np.roll(np.roll(img, dy, 0), dx, 1) * np.roll(np.roll(lleno, dy, 0), dx, 1)[:, :, None]
            n += np.roll(np.roll(lleno, dy, 0), dx, 1)
        nuevo = (~lleno) & (n > 0)
        img[nuevo] = suma[nuevo] / n[nuevo][:, None]
        lleno |= nuevo
        pasadas += 1
    srgb = np.where(img <= 0.0031308, img * 12.92, 1.055 * np.power(np.clip(img, 0, None), 1 / 2.4) - 0.055)
    out = np.ones((TEXTURA_LADO, TEXTURA_LADO, 4), dtype=np.float32)
    out[:, :, :3] = np.clip(srgb, 0, 1)
    os.makedirs(os.path.dirname(TEXTURA), exist_ok=True)
    _guardar_imagen(out, TEXTURA)
    print(f"[tripo] textura: {TEXTURA} ({TEXTURA_LADO}², {100.0 * cubierto / cub.size:.1f} % cubierto por la malla, "
          f"{pasadas} pasadas de relleno)")


def material(malla):
    """Un material, `Textura`: el color de la copia para el juego, sin brillo. (Normales, rugosidad y metálico del
    original no se usan: el sombreador del juego no tiene brillo y pinta en dos tonos.)"""
    datos = malla.data
    datos.materials.clear()
    mat = bpy.data.materials.new("Textura")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(TEXTURA)
    tex.image.name = "gato_tripo_color"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    except KeyError:
        pass
    datos.materials.append(mat)
    for p in datos.polygons:
        p.material_index = 0
    # Fuera el material de Tripo y sus cuatro imágenes: el `.blend` solo enlaza la copia de la textura.
    for otro in list(bpy.data.materials):
        if otro is not mat:
            bpy.data.materials.remove(otro)
    for img in list(bpy.data.images):
        if img is not tex.image:
            bpy.data.images.remove(img)
    return mat


# ---------------------------------------------------------------- 5. la malla como grafo


class Grafo:
    """La malla como números: coordenadas, aristas, vecinos y color de la textura en cada vértice."""

    def __init__(self, datos):
        self.n = len(datos.vertices)
        self.co = coordenadas(datos)
        e = np.empty(len(datos.edges) * 2, dtype=np.int32)
        datos.edges.foreach_get("vertices", e)
        self.e = e.reshape(-1, 2)
        self.largo = np.linalg.norm(self.co[self.e[:, 0]] - self.co[self.e[:, 1]], axis=1)
        self.vecinos = [[] for _ in range(self.n)]
        for (a, b), l in zip(self.e, self.largo):
            self.vecinos[a].append((int(b), float(l)))
            self.vecinos[b].append((int(a), float(l)))
        self.color = self._color(datos)
        self.h, self.s, self.v = hsv(self.color)

    def _color(self, datos):
        """Color sRGB de la textura en cada vértice (media de sus esquinas, cada una sobre 9 × 9 téxeles del original)."""
        px = _leer_imagen(COLOR_ORIGINAL)[:, :, :3]
        h, w = px.shape[:2]
        # Tabla de sumas para la media de cada ventana.
        ac = np.zeros((h + 1, w + 1, 3), dtype=np.float64)
        ac[1:, 1:] = px.cumsum(0).cumsum(1)
        uv = np.empty(len(datos.loops) * 2, dtype=np.float64)
        datos.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        lv = np.empty(len(datos.loops), dtype=np.int32)
        datos.loops.foreach_get("vertex_index", lv)
        x = np.clip((uv[:, 0] * w).astype(int), 0, w - 1)
        y = np.clip((uv[:, 1] * h).astype(int), 0, h - 1)
        x0, x1 = np.clip(x - 4, 0, w), np.clip(x + 5, 0, w)
        y0, y1 = np.clip(y - 4, 0, h), np.clip(y + 5, 0, h)
        suma = ac[y1, x1] - ac[y0, x1] - ac[y1, x0] + ac[y0, x0]
        media = suma / ((x1 - x0) * (y1 - y0))[:, None]
        col = np.zeros((self.n, 3))
        cnt = np.zeros(self.n)
        np.add.at(col, lv, media)
        np.add.at(cnt, lv, 1.0)
        return col / np.maximum(cnt, 1.0)[:, None]

    def geodesica(self, fuentes, permitido=None, tope=1e9):
        """Distancia por las aristas desde `fuentes` (índices), andando solo por vértices `permitido` (máscara)."""
        d = np.full(self.n, np.inf)
        cola = []
        for f in fuentes:
            d[f] = 0.0
            cola.append((0.0, int(f)))
        heapq.heapify(cola)
        while cola:
            da, a = heapq.heappop(cola)
            if da > d[a] or da > tope:
                continue
            for b, l in self.vecinos[a]:
                if permitido is not None and not permitido[b]:
                    continue
                nd = da + l
                if nd < d[b]:
                    d[b] = nd
                    heapq.heappush(cola, (nd, b))
        return d

    def componentes(self, mascara):
        """Componentes conexas de los vértices de la máscara, de mayor a menor (listas de índices)."""
        visto = ~mascara.copy()
        out = []
        for i in np.where(mascara)[0]:
            if visto[i]:
                continue
            pila = [int(i)]
            visto[i] = True
            comp = []
            while pila:
                a = pila.pop()
                comp.append(a)
                for b, _l in self.vecinos[a]:
                    if not visto[b]:
                        visto[b] = True
                        pila.append(b)
            out.append(comp)
        out.sort(key=len, reverse=True)
        return out

    def crecer(self, mascara, pasos=1, dentro=None):
        """La máscara y sus vecinos, `pasos` veces (solo hacia vértices de `dentro`, si se da)."""
        m = mascara.copy()
        for _ in range(pasos):
            n = m.copy()
            n[self.e[:, 0]] |= m[self.e[:, 1]]
            n[self.e[:, 1]] |= m[self.e[:, 0]]
            if dentro is not None:
                n &= dentro | m
            m = n
        return m

    def encoger(self, mascara, pasos=1):
        return ~self.crecer(~mascara, pasos)

    def mayoria(self, mascara, pasos=1):
        """Cada vértice toma el valor de la mayoría de sus vecinos (quita motas y rellena poros)."""
        m = mascara.astype(np.float64)
        for _ in range(pasos):
            s = np.zeros(self.n)
            c = np.zeros(self.n)
            np.add.at(s, self.e[:, 0], m[self.e[:, 1]])
            np.add.at(s, self.e[:, 1], m[self.e[:, 0]])
            np.add.at(c, self.e[:, 0], 1.0)
            np.add.at(c, self.e[:, 1], 1.0)
            m = ((s + m) / (c + 1.0) > 0.5).astype(np.float64)
        return m > 0.5


def hsv(rgb):
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    mx = rgb.max(1)
    mn = rgb.min(1)
    d = mx - mn
    h = np.zeros(len(rgb))
    m = d > 1e-6
    i = m & (mx == r)
    h[i] = ((g[i] - b[i]) / d[i]) % 6
    i = m & (mx == g) & (mx != r)
    h[i] = (b[i] - r[i]) / d[i] + 2
    i = m & (mx == b) & (mx != r) & (mx != g)
    h[i] = (r[i] - g[i]) / d[i] + 4
    return h * 60.0, np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0.0), mx


def suave(a, b, x):
    """Paso suave de 0 (x ≤ a) a 1 (x ≥ b)."""
    t = np.clip((np.asarray(x, dtype=np.float64) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------- 5. piezas
# No hay islas: la malla es una sola cáscara. Las piezas salen del color de la textura (la bufanda es roja; bolso,
# correa y campanita son de tonos cálidos, como el contraluz pintado en el pelo, así que además se acotan por sitio).


class Piezas:
    """Máscaras por vértice: bufanda (vuelta y cabo), campanita, bolso, correa y pelo (lo demás)."""

    def __init__(self, g):
        co, h, s, v = g.co, g.h, g.s, g.v
        x, y, z = co[:, 0], co[:, 1], co[:, 2]

        def mayor(m):
            r = np.zeros(g.n, dtype=bool)
            comps = g.componentes(m)
            if comps:
                r[comps[0]] = True
            return r

        def tapar(m, tope=10 ** 9):
            r = m.copy()
            for c in g.componentes(~m)[1:]:
                if len(c) <= tope:
                    r[c] = True
            return r

        # Bufanda: rojo saturado entre z 0,30 y 0,58; la mayor componente y sus poros (el bordado claro del cabo).
        rojo = ((h < 16) | (h > 345)) & (s > 0.60) & (v > 0.33) & (z > 0.30) & (z < 0.58)
        self.bufanda = tapar(mayor(g.mayoria(rojo, 1)))
        calido = ((h < 55) | (h > 352)) & (s > 0.42) & ~self.bufanda
        # Bolso: lo cálido dentro de su caja (delante de la cadera derecha).
        caja = (x > -0.19) & (x < -0.03) & (z > 0.19) & (z < 0.37) & (y < 0.06)
        self.bolso = tapar(mayor(calido & caja), 40)
        # Campanita: delante de la bufanda; lo cálido y lo oscuro de su ranura.
        caja = (np.abs(x) < 0.07) & (y < -0.075) & (z > 0.44) & (z < 0.56) & ~self.bufanda
        self.campanita = tapar(mayor(caja & (calido | (v < 0.3))), 40)
        # La campanita queda rodeada por la bufanda: al tapar los poros de la bufanda no debe entrar en ella.
        self.bufanda &= ~self.campanita
        # Correa: banda cálida junto al plano que pasa por el pecho, el hombro izquierdo y la espalda.
        cand = calido & ~self.bolso & ~self.campanita & (z > 0.30) & (z < 0.47) & (np.abs(x) < 0.11) & ((y < -0.04) | (y > 0.03))
        centro = co[cand].mean(0)
        normal = np.linalg.svd(co[cand] - centro)[2][2]
        dist = (co - centro) @ normal
        suelto = ((h < 60) | (h > 345)) & (s > 0.30) & ~self.bufanda & ~self.bolso & ~self.campanita
        self.correa = np.zeros(g.n, dtype=bool)
        for c in g.componentes(suelto & (np.abs(dist) < 0.022) & (z > 0.28) & (z < 0.48) & (x > -0.16) & (x < 0.10)):
            if len(c) >= 6:
                self.correa[c] = True
        self.pelo = ~self.bufanda & ~self.bolso & ~self.campanita
        # Cabo: la bufanda más allá de la vuelta del cuello (que no pasa de x = −0,115 por la derecha del gato).
        vuelta = self.bufanda & (x > -0.085)
        self.d_vuelta = g.geodesica(np.where(vuelta)[0], permitido=self.bufanda)
        self.cabo = self.bufanda & (self.d_vuelta > 0.0)
        # Cabeza: el pelo por encima de la bufanda. Dentro del anillo de la bufanda hay un cuello de pelo (un tallo de
        # unos 5 cm de ancho entre z 0,49 y 0,52, que no se ve): la cabeza rígida empieza en z = 0,525 y lo que hay
        # entre 0,47 y 0,525 es cuello, donde se funden cabeza y cuerpo.
        self.cabeza = mayor(self.pelo & (z > 0.525))
        self.cuello = self.pelo & ~self.cabeza & (z >= 0.47)

    def informe(self, g):
        def linea(nombre, m):
            c = g.co[m]
            return (f"  {nombre}: {int(m.sum())} vértices, x {c[:, 0].min():+.3f}…{c[:, 0].max():+.3f}, "
                    f"y {c[:, 1].min():+.3f}…{c[:, 1].max():+.3f}, z {c[:, 2].min():.3f}…{c[:, 2].max():.3f}")
        print("[piezas] por color y sitio (la malla es una sola isla):")
        for nombre in ("bufanda", "cabo", "campanita", "bolso", "correa", "cabeza", "pelo"):
            print(linea(nombre, getattr(self, nombre)))
        for nombre in ("bufanda", "campanita", "bolso"):
            m = getattr(self, nombre)
            fr = m[g.e[:, 0]] != m[g.e[:, 1]]
            print(f"  costura de {nombre} con lo demás: {int(fr.sum())} aristas")


def eje_tubo(g, d, mascara, hasta, paso=0.02):
    """Línea media de un tubo: centroides de las bandas de distancia `d` (0 en la punta) cada `paso`, de la punta hacia
    la raíz. Devuelve los puntos y su distancia."""
    pts, ds = [], []
    a = 0.0
    while a < hasta - 1e-9:
        m = mascara & (d >= a) & (d < a + paso)
        if m.sum() >= 3:
            pts.append(g.co[m].mean(0))
            ds.append(a + paso / 2)
        a += paso
    return np.array(pts), np.array(ds)


def remuestrear(pts, n):
    """`n` + 1 puntos a distancias iguales a lo largo de la polilínea."""
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    acum = np.concatenate([[0.0], np.cumsum(seg)])
    out = []
    for s in np.linspace(0.0, acum[-1], n + 1):
        i = min(len(seg) - 1, int(np.searchsorted(acum, s, side="right") - 1))
        t = (s - acum[i]) / max(seg[i], 1e-9)
        out.append(pts[i] + (pts[i + 1] - pts[i]) * t)
    return np.array(out)


def sobre_polilinea(co, pts):
    """Para cada punto, la distancia a lo largo de la polilínea de su punto más cercano (y la distancia a ella)."""
    seg = np.diff(pts, axis=0)
    largo = np.linalg.norm(seg, axis=1)
    acum = np.concatenate([[0.0], np.cumsum(largo)])
    mejor = np.full(len(co), np.inf)
    u = np.zeros(len(co))
    for i in range(len(seg)):
        t = np.clip(((co - pts[i]) @ seg[i]) / max(largo[i] ** 2, 1e-12), 0.0, 1.0)
        dist = np.linalg.norm(co - (pts[i] + t[:, None] * seg[i]), axis=1)
        m = dist < mejor
        mejor[m] = dist[m]
        u[m] = acum[i] + t[m] * largo[i]
    return u, mejor


def pesos_cadena(u, juntas, mezcla=0.5):
    """Pesos de una cadena de huesos para vértices a distancia `u` de su raíz. `juntas` = distancias de las cabezas de
    los huesos y del final (K + 1 valores). En cada junta los dos huesos se funden en una rampa recta de ±`mezcla` veces
    el hueso más corto de los dos: con 0,5 las rampas se tocan y la cadena se curva entera, sin codos (una rampa suave
    concentra el giro en el centro y estira más el lado de fuera). Devuelve (n, K)."""
    k = len(juntas) - 1
    largo = np.diff(juntas)
    b = [np.ones(len(u))]
    for j in range(1, k):
        a = mezcla * min(largo[j - 1], largo[j])
        b.append(np.clip((u - (juntas[j] - a)) / (2 * a), 0.0, 1.0))
    b.append(np.zeros(len(u)))
    return np.stack([b[j] - b[j + 1] for j in range(k)], axis=1)


# ---------------------------------------------------------------- 6. esqueleto
# Nombres y jerarquía del gato del juego (gato_chibi.py): 26 huesos; Unity usa 21 como Humanoid (CharacterImport.Map).
# Añadidos: Tail4, Tail5, Bufanda1..4, Campanita, Bolso y Dedos.L/R. Posiciones medidas en la malla ya colocada:
# la línea media de brazos, piernas, orejas y cola son los centroides de las bandas de distancia a su punta
# (`eje_tubo`); los brazos se han promediado entre los dos lados (difieren menos de 6 mm).

COLA = [(-0.015, 0.070, 0.255), (-0.070, 0.138, 0.203), (-0.120, 0.159, 0.147), (-0.188, 0.179, 0.141),
        (-0.231, 0.174, 0.197), (-0.268, 0.197, 0.244)]
CABO = [(-0.095, 0.030, 0.490), (-0.150, 0.068, 0.480), (-0.215, 0.073, 0.464), (-0.262, 0.030, 0.425),
        (-0.275, 0.012, 0.335)]


def huesos():
    """nombre → (cabeza, cola, padre), en metros."""
    H = {
        "Hips": ((0.0, 0.004, 0.215), (0.0, 0.002, 0.275), None),
        "Spine": ((0.0, 0.002, 0.275), (0.0, -0.006, 0.350), "Hips"),
        "Spine1": ((0.0, -0.006, 0.350), (0.0, -0.008, 0.440), "Spine"),
        "Neck": ((0.0, -0.008, 0.440), (0.0, -0.004, 0.515), "Spine1"),
        "Head": ((0.0, -0.004, 0.515), (0.0, -0.004, 0.770), "Neck"),
    }
    for L, sx in (("L", 1.0), ("R", -1.0)):
        H[f"Oreja.{L}"] = ((0.122 * sx, 0.002, 0.735), (0.162 * sx, 0.0, 0.841), "Head")
    for i in range(5):
        H[f"Tail{i + 1}"] = (COLA[i], COLA[i + 1], "Hips" if i == 0 else f"Tail{i}")
    for lado, sx in (("Left", 1.0), ("Right", -1.0)):
        def s(p):
            return (p[0] * sx, p[1], p[2])
        H[f"{lado}UpLeg"] = (s((0.062, 0.010, 0.215)), s((0.062, 0.016, 0.115)), "Hips")
        H[f"{lado}Leg"] = (s((0.062, 0.016, 0.115)), s((0.065, 0.020, 0.045)), f"{lado}UpLeg")
        H[f"{lado}Foot"] = (s((0.065, 0.020, 0.045)), s((0.078, -0.022, 0.018)), f"{lado}Leg")
        H[f"{lado}ToeBase"] = (s((0.078, -0.022, 0.018)), s((0.078, -0.055, 0.018)), f"{lado}Foot")
        H[f"{lado}Shoulder"] = (s((0.030, -0.004, 0.445)), s((0.088, -0.004, 0.432)), "Spine1")
        H[f"{lado}Arm"] = (s((0.088, -0.004, 0.432)), s((0.140, -0.008, 0.385)), f"{lado}Shoulder")
        H[f"{lado}ForeArm"] = (s((0.140, -0.008, 0.385)), s((0.177, -0.038, 0.338)), f"{lado}Arm")
        H[f"{lado}Hand"] = (s((0.177, -0.038, 0.338)), s((0.203, -0.047, 0.316)), f"{lado}ForeArm")
        H[f"Dedos.{'L' if sx > 0 else 'R'}"] = (s((0.203, -0.047, 0.316)), s((0.229, -0.061, 0.296)), f"{lado}Hand")
    for i in range(4):
        H[f"Bufanda{i + 1}"] = (CABO[i], CABO[i + 1], "Spine1" if i == 0 else f"Bufanda{i}")
    H["Campanita"] = ((0.007, -0.095, 0.525), (0.007, -0.105, 0.465), "Neck")
    # El bolso cuelga de la correa: va con la columna (Spine), no con la cadera. Probado con los dos: colgado de la
    # cadera, 10° de giro del tronco (el contacto de Caminar) separan 2 cm la correa del bolso y se ve el hueco; con la
    # columna, correa y bolso van juntos y lo que resbala es el fondo del bolso sobre la cadera, que queda tapado.
    H["Bolso"] = ((-0.100, -0.055, 0.345), (-0.100, -0.065, 0.210), "Spine")
    return H


HUESOS_JUEGO = ["Hips", "Spine", "Spine1", "Neck", "Head", "Oreja.L", "Oreja.R", "Tail1", "Tail2", "Tail3"] + [
    f"{lado}{h}" for lado in ("Left", "Right") for h in ("UpLeg", "Leg", "Foot", "ToeBase", "Shoulder", "Arm", "ForeArm", "Hand")]


def crear_esqueleto(H):
    datos = bpy.data.armatures.new("Gato_Rig")
    rig = bpy.data.objects.new("Gato", datos)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for nombre, (cabeza, cola, _padre) in H.items():
        eb = datos.edit_bones.new(nombre)
        eb.head = cabeza
        eb.tail = cola
    for nombre, (_c, _t, padre) in H.items():
        if padre:
            datos.edit_bones[nombre].parent = datos.edit_bones[padre]
            datos.edit_bones[nombre].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return rig


# ---------------------------------------------------------------- 7. pesos


def resolver(g, fijo, valores, iteraciones=600, tol=1e-6):
    """Interpolación armónica: los vértices `fijo` (máscara) tienen `valores` (n × B) y los demás toman, hueso a hueso,
    la media de sus vecinos ponderada por 1 / longitud de la arista (ecuación de Laplace sobre la malla), resuelta por
    gradiente conjugado. Devuelve la matriz completa (n × B)."""
    n, B = valores.shape
    libre = np.where(~fijo)[0]
    pos = np.full(n, -1)
    pos[libre] = np.arange(len(libre))
    a, b = g.e[:, 0], g.e[:, 1]
    w = 1.0 / np.maximum(g.largo, 1e-5)
    diag = np.zeros(n)
    np.add.at(diag, a, w)
    np.add.at(diag, b, w)
    # Aristas libre–libre (matriz) y libre–fijo (término independiente).
    ll = (~fijo[a]) & (~fijo[b])
    ia, ib, wl = pos[a[ll]], pos[b[ll]], w[ll]
    rhs = np.zeros((len(libre), B))
    lf = (~fijo[a]) & fijo[b]
    np.add.at(rhs, pos[a[lf]], w[lf][:, None] * valores[b[lf]])
    lf = fijo[a] & (~fijo[b])
    np.add.at(rhs, pos[b[lf]], w[lf][:, None] * valores[a[lf]])
    d = diag[libre]
    # Para sumar por filas sin np.add.at (lento): cada arista dos veces, ordenadas por fila.
    filas = np.concatenate([ia, ib])
    cols = np.concatenate([ib, ia])
    vals = np.concatenate([wl, wl])
    orden = np.argsort(filas, kind="stable")
    filas, cols, vals = filas[orden], cols[orden], vals[orden]
    cortes = np.searchsorted(filas, np.arange(len(libre)))
    vacias = np.diff(np.concatenate([cortes, [len(filas)]])) == 0

    def A(x):
        if len(filas):
            s = np.add.reduceat(vals[:, None] * x[cols], np.minimum(cortes, len(filas) - 1), axis=0)
            s[vacias] = 0.0
        else:
            s = np.zeros_like(x)
        return d[:, None] * x - s

    x = np.zeros((len(libre), B))
    r = rhs - A(x)
    z = r / d[:, None]
    p = z.copy()
    rz = (r * z).sum(0)
    norma0 = np.sqrt((rhs * rhs).sum(0)) + 1e-30
    for it in range(iteraciones):
        Ap = A(p)
        alfa = rz / np.maximum((p * Ap).sum(0), 1e-30)
        x += alfa * p
        r -= alfa * Ap
        if (np.sqrt((r * r).sum(0)) / norma0).max() < tol:
            break
        z = r / d[:, None]
        rz2 = (r * z).sum(0)
        p = z + (rz2 / np.maximum(rz, 1e-30)) * p
        rz = rz2
    out = valores.copy()
    out[libre] = x
    return out, it + 1


def calcular_pesos(g, P, H, informe=True):
    """Matriz de pesos (n × huesos) y la lista de huesos. Ver la cabecera, punto 7."""
    nombres = list(H)
    idx = {n: i for i, n in enumerate(nombres)}
    co = g.co
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    F = P.pelo
    W = np.zeros((g.n, len(nombres)))
    fijo = np.zeros(g.n, dtype=bool)

    def extremo(m, direccion):
        i = np.where(m)[0]
        return int(i[np.argmax(co[i] @ np.array(direccion))])

    def fijar(m, hueso):
        m = m & ~fijo
        W[m] = 0.0
        W[m, idx[hueso]] = 1.0
        fijo[m] = True
        return int(m.sum())

    # --- Cabeza: rígida entera (cara, mofletes, flequillo y bigotes), con las orejas en degradado desde la base.
    cab = P.cabeza
    W[cab, idx["Head"]] = 1.0
    fijo |= cab
    P.d_oreja = {}
    for L, sx in (("L", 1.0), ("R", -1.0)):
        punta = extremo(cab & (x * sx > 0.05), (0, 0, 1))
        d = g.geodesica([punta], permitido=cab, tope=0.2)
        P.d_oreja[L] = d
        w = 1.0 - suave(0.060, 0.125, d)
        m = cab & (w > 0)
        W[m, idx[f"Oreja.{L}"]] = w[m]
        W[m, idx["Head"]] = 1.0 - w[m]

    # --- Cola: tubo de pelo hasta 0,43 m (por la superficie) de su punta; pesos por la distancia a lo largo de su eje.
    pecho = extremo(F & (np.abs(x) < 0.02) & (z > 0.30) & (z < 0.34), (0, -1, 0))
    dp = g.geodesica([pecho], permitido=F)
    cand = np.where(F & (y > 0.08) & (z < 0.40))[0]
    punta_cola = int(cand[np.argmax(dp[cand])])
    P.d_cola = g.geodesica([punta_cola], permitido=F, tope=0.6)
    P.cola = F & (P.d_cola < 0.43)
    eje = np.array(COLA)
    u, _ = sobre_polilinea(co, eje)
    juntas = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(eje, axis=0), axis=1))])
    m = P.cola & (u >= 0.055)
    W[m] = 0.0
    W[np.ix_(m, [idx[f"Tail{i + 1}"] for i in range(5)])] = pesos_cadena(u[m], juntas)
    fijo |= m
    P.u_cola = u

    # --- Cabo de la bufanda: igual, sobre su cadena. Los primeros 3,5 cm quedan libres para fundirse con la vuelta.
    eje = np.array(CABO)
    u, _ = sobre_polilinea(co, eje)
    juntas = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(eje, axis=0), axis=1))])
    m = P.cabo & (u >= 0.035) & (P.d_vuelta > 0.03)
    W[m] = 0.0
    W[np.ix_(m, [idx[f"Bufanda{i + 1}"] for i in range(4)])] = pesos_cadena(u[m], juntas)
    fijo |= m
    P.u_cabo = u
    cabo_lejos = m & (u >= 0.09)

    # --- Rígidos. El bolso, entero con su hueso: el pelo de alrededor sale del reparto con una parte de `Bolso` (un
    # halo); con el hueso quieto es como si fuera de la cadera, y si se balancea, el giro se reparte por el halo en vez
    # de quedarse en las aristas de la costura. La campanita es pequeña y cuelga del centro de la bufanda: con un halo
    # se llevaría un cuarto de la vuelta, así que mientras se reparte cuenta como cuello (la bufanda de alrededor queda
    # firme con el cuello) y después pasa a su hueso.
    fijar(P.bolso, "Bolso")
    fijar(P.campanita, "Neck")
    d_bolso = g.geodesica(np.where(P.bolso)[0], tope=0.2)

    # --- Semillas del cuerpo. Brazos: bandas de distancia a la punta de la mano.
    P.d_mano = {}
    P.brazo = {}
    for lado, L, sx in (("Left", "L", 1.0), ("Right", "R", -1.0)):
        punta = extremo(F & (x * sx > 0.12) & (z > 0.25) & (z < 0.42) & (y < 0.02), (0.7 * sx, -0.2, -0.7))
        d = g.geodesica([punta], permitido=F, tope=0.5)
        P.d_mano[L] = d
        P.brazo[L] = F & (d < 0.255) & (x * sx > 0.06)
        for hueso, (d0, d1) in SEMILLAS_BRAZO.items():
            fijar(F & (d >= d0) & (d < d1) & (x * sx > 0.06), hueso.format(lado=lado, L=L))
    brazos = P.brazo["L"] | P.brazo["R"]
    # Piernas: bandas de altura (van verticales).
    P.pierna = {}
    for lado, L, sx in (("Left", "L", 1.0), ("Right", "R", -1.0)):
        pierna = F & ~P.cola & ~brazos & (x * sx > 0.0) & (z < 0.185)
        P.pierna[L] = pierna
        for hueso, (z0, z1) in SEMILLAS_PIERNA.items():
            fijar(pierna & (z >= z0) & (z < z1), hueso.format(lado=lado))
        fijar(pierna & (z < 0.034) & (y > -0.012), f"{lado}Foot")
        fijar(pierna & (z < 0.045) & (y < -0.034), f"{lado}ToeBase")
    # Tronco (pelo y correa), sin cola ni brazos.
    tronco = F & ~P.cola & ~brazos & (z > 0.19) & (z < 0.47) & (d_bolso > LEJOS_DEL_BOLSO)
    for hueso, (z0, z1, ancho) in SEMILLAS_TRONCO.items():
        fijar(tronco & (z >= z0) & (z < z1) & (np.abs(x) < ancho), hueso)
    P.tronco = tronco

    semillas = fijo.copy()
    W, vueltas = resolver(g, fijo, W)
    W = np.clip(W, 0.0, 1.0)

    # --- Cabeza y cuello. La cabeza solo puede mezclarse en la vuelta de la bufanda, en el arranque del cabo (sus
    # primeros 9 cm) y en el cuello de pelo que va por dentro: su parte `t` se reparte aparte, de 1 en la cabeza a 0 en
    # el pelo del cuerpo (por debajo de z 0,47), en el resto del cabo y en la campanita. Así el giro de la cabeza se
    # reparte por toda la altura de la bufanda y no llega al pecho, a los hombros ni a la correa. El cuello (Neck) se
    # queda con una parte en la zona media (NECK de pico).
    # El cabo sale pegado a la nuca: también funde con la cabeza lo que queda a menos de CERCA_DE_LA_CABEZA de ella
    # por la superficie, esté donde esté de la cadena (si no, un vértice del cabo sin nada de cabeza toca a otro que
    # es todo cabeza y esa arista se lleva el giro entero).
    d_cab = g.geodesica(np.where(cab)[0], permitido=P.bufanda | cab | P.cuello, tope=0.3)
    vuelta_libre = (P.bufanda & (~cabo_lejos | (d_cab < CERCA_DE_LA_CABEZA))) | P.cuello
    t = np.zeros((g.n, 1))
    t[cab, 0] = 1.0
    t, _ = resolver(g, ~vuelta_libre, t)
    t = np.clip(t[:, 0], 0.0, 1.0)
    ih, inn = idx["Head"], idx["Neck"]
    for L in ("L", "R"):
        W[~cab, idx[f"Oreja.{L}"]] = 0.0
    resto = W.copy()
    resto[:, ih] = 0.0
    resto /= np.maximum(resto.sum(1), 1e-9)[:, None]
    m = ~cab
    cuello = NECK * 2.0 * np.minimum(t, 1.0 - t)
    W[m] = resto[m] * (1.0 - t[m] - cuello[m] / 2)[:, None]
    W[m, ih] = t[m] - cuello[m] / 2
    W[m, inn] += cuello[m]
    P.t_cabeza = t

    W[P.campanita] = 0.0
    W[P.campanita, idx["Campanita"]] = 1.0
    # Halo corto de la campanita: la bufanda a menos de 3,5 cm de ella toma una parte de su hueso, de 1 en la costura
    # a 0 en el borde, para que al balancearla no se estiren solo las aristas de la costura.
    d = g.geodesica(np.where(P.campanita)[0], permitido=P.bufanda | P.campanita, tope=HALO_CAMPANITA + 0.03)
    halo = P.bufanda & (d < HALO_CAMPANITA)
    c = np.zeros((g.n, 1))
    c[P.campanita, 0] = 1.0
    c, _ = resolver(g, ~halo, c)
    c = np.clip(c[:, 0], 0.0, 1.0)
    W[halo] *= (1.0 - c[halo])[:, None]
    W[halo, idx["Campanita"]] += c[halo]

    # --- Hombros: donde se funden el brazo y el pecho, la clavícula se queda con su parte (solo en el pelo: en la
    # bufanda ya se juntan cabeza, cuello, pecho y brazo, y un quinto hueso no cabe).
    libres = ~semillas & P.pelo
    for lado in ("Left", "Right"):
        ia, ib, idd = idx[f"{lado}Arm"], idx["Spine1"], idx[f"{lado}Shoulder"]
        parte = 0.8 * np.minimum(W[libres, ia], W[libres, ib])
        W[libres, ia] -= parte / 2
        W[libres, ib] -= parte / 2
        W[libres, idd] += parte

    # --- Como mucho cuatro huesos por vértice, sin migajas, y que sumen 1. Donde hay más de cuatro, el que sobra le
    # pasa su peso a su padre (primero las clavículas, que casi no se mueven; después el menor): quitarlo sin más y
    # repartir entre los otros deja un salto con el vértice de al lado, que sí lo conserva (en la bufanda, junto a los
    # hombros, ese salto estiraba aristas de 6 mm a casi cuatro veces al girar la cabeza).
    W[W < 0.015] = 0.0
    padre = [idx[H[n][2]] if H[n][2] else -1 for n in nombres]
    claviculas = [idx["LeftShoulder"], idx["RightShoulder"]]
    for i in np.where((W > 0).sum(1) > 4)[0]:
        while (W[i] > 0).sum() > 4:
            j = next((c for c in claviculas if W[i, c] > 0), None)
            if j is None:
                puestos = np.where(W[i] > 0)[0]
                j = int(puestos[np.argmin(W[i, puestos])])
            if padre[j] >= 0:
                W[i, padre[j]] += W[i, j]
            W[i, j] = 0.0
    suma = W.sum(1)
    sin = int((suma < 1e-6).sum())
    W /= np.maximum(suma, 1e-9)[:, None]
    if informe:
        n_inf = (W > 0).sum(1)
        print(f"[pesos] {int(semillas.sum())} vértices con peso fijado, {int((~semillas).sum())} repartidos ({vueltas} vueltas); "
              f"sin peso: {sin}; huesos por vértice: máx. {int(n_inf.max())}, media {n_inf.mean():.2f}")
        zonas = {
            "cola": P.cola, "cabo de la bufanda": P.cabo, "vuelta de la bufanda": P.bufanda & ~P.cabo,
            "bolso": P.bolso, "correa": P.correa, "campanita": P.campanita,
            "orejas (a menos de 6 cm de la punta)": cab & ((P.d_oreja["L"] < 0.06) | (P.d_oreja["R"] < 0.06)),
            "cabeza sin orejas": cab & (P.d_oreja["L"] > 0.125) & (P.d_oreja["R"] > 0.125),
            "brazo y mano derechos": P.brazo["R"], "brazo y mano izquierdos": P.brazo["L"],
            "pierna derecha": P.pierna["R"], "pierna izquierda": P.pierna["L"],
        }
        for nombre, m in zonas.items():
            tot = W[m].sum(0)
            top = np.argsort(-tot)[:6]
            print(f"  {nombre} ({int(m.sum())} v): " + ", ".join(f"{nombres[i]} {100 * tot[i] / tot.sum():.0f} %" for i in top if tot[i] / tot.sum() > 0.004))
    return W, nombres


# Bandas de las semillas. Brazos: distancia por la superficie a la punta de la mano (la muñeca está a 0,09, el codo a
# 0,16 y el hombro a 0,235). Piernas: altura (tobillo 0,045, rodilla 0,115, ingle 0,197). Tronco: altura y medio ancho.
SEMILLAS_BRAZO = {"Dedos.{L}": (0.0, 0.022), "{lado}Hand": (0.050, 0.072), "{lado}ForeArm": (0.112, 0.136),
                  "{lado}Arm": (0.180, 0.207)}
SEMILLAS_PIERNA = {"{lado}UpLeg": (0.135, 0.160), "{lado}Leg": (0.068, 0.092)}
SEMILLAS_TRONCO = {"Hips": (0.205, 0.240, 0.055), "Spine": (0.300, 0.325, 1.0), "Spine1": (0.385, 0.420, 0.07)}
LEJOS_DEL_BOLSO = 0.05     # las semillas del tronco no se acercan más que esto al bolso (m, por la superficie)
NECK = 0.5                 # parte del cuello donde cabeza y cuerpo van a medias
CERCA_DE_LA_CABEZA = 0.10      # el cabo funde con la cabeza hasta esta distancia de ella (m, por la superficie)
HALO_CAMPANITA = 0.035     # hasta dónde llega el halo de la campanita en la bufanda (m, por la superficie)


def poner_pesos(malla, rig, W, nombres):
    malla.vertex_groups.clear()
    for j, nombre in enumerate(nombres):
        grupo = malla.vertex_groups.new(name=nombre)
        for i in np.where(W[:, j] > 0)[0]:
            grupo.add([int(i)], float(W[i, j]), "REPLACE")
    malla.parent = rig
    for mod in list(malla.modifiers):
        malla.modifiers.remove(mod)
    malla.modifiers.new("Armature", "ARMATURE").object = rig


# ---------------------------------------------------------------- 9. poses de prueba
# Como en gato_animaciones.py: giros en grados sobre los ejes del armature. X (+) inclina hacia delante lo que apunta
# arriba y lleva hacia atrás lo que cuelga; Y (+) ladea a la izquierda del gato; Z (+) gira a su izquierda. "loc"
# mueve la cadera (x a la izquierda, y hacia atrás, z arriba).

EJES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


def espejo(pose):
    out = {}
    for hueso, valor in pose.items():
        if hueso == "loc":
            out[hueso] = (-valor[0], valor[1], valor[2])
            continue
        otro = hueso.replace("Left", "#").replace("Right", "Left").replace("#", "Right")
        otro = otro.replace(".L", "#").replace(".R", ".L").replace("#", ".R")
        out[otro] = {eje: (g if eje == "X" else -g) for eje, g in valor.items()}
    return out


def ambos(pose):
    out = dict(pose)
    out.update(espejo({h: v for h, v in pose.items() if "Left" in h or h.endswith(".L")}))
    return out


def poner_pose(rig, pose):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion()
        pb.location = Vector()
    for hueso, valor in pose.items():
        if hueso == "loc":
            pb = rig.pose.bones["Hips"]
            pb.location = pb.bone.matrix_local.to_quaternion().inverted() @ Vector(valor)
            continue
        pb = rig.pose.bones[hueso]
        reposo = pb.bone.matrix_local.to_quaternion()
        mundo = Quaternion()
        for eje in ("Z", "Y", "X"):
            if eje in valor:
                mundo = Quaternion(EJES[eje], math.radians(valor[eje])) @ mundo
        pb.rotation_quaternion = reposo.inverted() @ mundo @ reposo
    bpy.context.view_layer.update()


COLA_L = {"Tail1": {"Z": 14}, "Tail2": {"Z": 12}, "Tail3": {"Z": 10}}
PASO = {      # contacto de Caminar del juego, con la zancada más larga
    "loc": (0.008, 0, -0.004), "Spine": {"X": 6, "Y": 6, "Z": 6}, "Head": {"Y": -5, "Z": -4},
    "LeftUpLeg": {"X": -40}, "LeftLeg": {"X": 8}, "LeftFoot": {"X": 16},
    "RightUpLeg": {"X": 32}, "RightLeg": {"X": 34}, "RightFoot": {"X": -14},
    "LeftArm": {"X": 34}, "LeftForeArm": {"X": -12}, "RightArm": {"X": -34}, "RightForeArm": {"X": -28},
    "Oreja.L": {"X": 4}, "Oreja.R": {"X": 4}, **COLA_L}
CARRERA = {   # contacto de Correr del juego
    "Spine": {"X": 18, "Z": 8}, "Head": {"X": -12}, "Oreja.L": {"X": -28}, "Oreja.R": {"X": -28},
    "LeftUpLeg": {"X": -48}, "LeftLeg": {"X": 12}, "LeftFoot": {"X": 14},
    "RightUpLeg": {"X": 40}, "RightLeg": {"X": 62}, "RightFoot": {"X": -22},
    "LeftArm": {"X": 50}, "LeftForeArm": {"X": -60}, "RightArm": {"X": -50}, "RightForeArm": {"X": -75},
    "Tail1": {"X": -28, "Z": 10}, "Tail2": {"X": -10}}
OVILLO = {    # Dormir del juego
    "loc": (0, 0, -0.07), "Spine": {"X": 32}, "Spine1": {"X": 18}, "Head": {"X": 24},
    "LeftUpLeg": {"X": -70}, "LeftLeg": {"X": 100}, "RightUpLeg": {"X": -70}, "RightLeg": {"X": 100},
    "LeftArm": {"X": -30}, "LeftForeArm": {"X": -70}, "RightArm": {"X": -30}, "RightForeArm": {"X": -70},
    "Oreja.L": {"X": -25}, "Oreja.R": {"X": -25}, "Tail1": {"Z": 45}, "Tail2": {"Z": 35}, "Tail3": {"Z": 25}}

# nombre → (pose, vistas (giro, elevación)). El giro es el de la cámara alrededor del gato: 0 de frente, 180 de espaldas,
# negativo hacia la derecha del gato (donde van el bolso, el cabo y la cola).
POSES = {
    "brazos_arriba": (ambos({"LeftArm": {"Y": -112}, "LeftForeArm": {"Y": -12}}), ((-20, 8), (160, 8))),
    "brazos_frente": (ambos({"LeftArm": {"X": -88}, "LeftForeArm": {"X": -15}}), ((-35, 8), (-90, 0))),
    "brazo_der_pecho": ({"RightArm": {"X": -55, "Y": -25}, "RightForeArm": {"X": -40, "Z": 95}}, ((-20, 8), (-75, 5))),
    "paso": (PASO, ((-35, 8), (-90, 0))),
    "carrera": (CARRERA, ((-35, 8), (-90, 0))),
    "cabeza_60_30": ({"Head": {"Z": 60, "X": 30}}, ((-20, 8), (150, 8))),
    "cabeza_60_30_con_cuello": ({"Neck": {"Z": 25, "X": 12}, "Head": {"Z": 35, "X": 18}}, ((-20, 8), (150, 8))),
    "tronco_inclinado_40": ({"Spine": {"X": 40}}, ((-35, 8), (-90, 0))),
    "tronco_girado_40": ({"Spine": {"Z": 40}}, ((-20, 8), (160, 8))),
    "tronco_40_repartido": ({"Spine": {"X": 24, "Z": 24}, "Spine1": {"X": 16, "Z": 16}}, ((-35, 8), (150, 8))),
    "cola_enroscada": ({"Tail1": {"Z": 30}, "Tail2": {"Z": 55}, "Tail3": {"Z": 60}, "Tail4": {"Z": 60}, "Tail5": {"Z": 55}}, ((-150, 15), (180, 60))),
    "cola_levantada": ({"Tail1": {"X": 35, "Y": 25}, "Tail2": {"Y": 35}, "Tail3": {"Y": 30}, "Tail4": {"Y": 20}, "Tail5": {"Y": 10}}, ((-150, 10), (180, 0))),
    "cola_izquierda": ({"Tail1": {"Z": -45}, "Tail2": {"Z": -30}, "Tail3": {"Z": -25}, "Tail4": {"Z": -15}}, ((180, 15), (180, 70))),
    "cola_derecha": ({"Tail1": {"Z": 40}, "Tail2": {"Z": 25}, "Tail3": {"Z": 20}, "Tail4": {"Z": 15}}, ((180, 15), (180, 70))),
    "cabo_colgando": ({"Bufanda1": {"Y": -40}, "Bufanda2": {"Y": -35}, "Bufanda3": {"Y": -10}}, ((-20, 8), (-150, 8))),
    "cabo_volando": ({"Bufanda1": {"Z": -50}, "Bufanda2": {"Z": -30, "Y": -15}, "Bufanda3": {"X": -40}, "Bufanda4": {"X": -45}}, ((-60, 12), (-150, 8))),
    "orejas_agachadas": ({"Oreja.L": {"X": -40, "Y": -35}, "Oreja.R": {"X": -40, "Y": 35}}, ((-20, 8), (-90, 0))),
    "ovillo": (OVILLO, ((-35, 8), (-90, 0), (140, 20))),
    "punos": (ambos({"Dedos.L": {"X": -30, "Y": 70}, "LeftArm": {"Y": -25}}), ((-20, 8), (0, -40))),
    "bolso_balanceo": ({"Bolso": {"X": -15, "Y": 8}, "Campanita": {"X": -25, "Y": 15}}, ((-35, 8), (-90, 0))),
}


def deformada(malla):
    ev = malla.evaluated_get(bpy.context.evaluated_depsgraph_get())
    co = np.empty(len(ev.data.vertices) * 3, dtype=np.float64)
    ev.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def zona_de(P, W, nombres):
    """Etiqueta de cada vértice para decir dónde cae una arista: su pieza o, en el pelo, su hueso principal."""
    principal = np.array(nombres)[np.argmax(W, axis=1)]
    z = principal.astype(object)
    z[P.bufanda & ~P.cabo] = "vuelta de la bufanda"
    z[P.cabo] = "cabo"
    z[P.bolso] = "bolso"
    z[P.campanita] = "campanita"
    z[P.correa] = "correa"
    return z


def medir_pose(g, malla, zonas):
    """Aristas que miden más del doble o menos de la mitad que en reposo, y dónde. Devuelve (estiradas, encogidas,
    máximo, mínimo, {zona: (est, enc)})."""
    co = deformada(malla)
    largo = np.linalg.norm(co[g.e[:, 0]] - co[g.e[:, 1]], axis=1)
    r = largo / np.maximum(g.largo, 1e-9)
    est, enc = r > 2.0, r < 0.5
    donde = {}
    for mascara, k in ((est, 0), (enc, 1)):
        for a, b in g.e[mascara]:
            for nombre in {zonas[a], zonas[b]}:
                donde.setdefault(nombre, [0, 0])[k] += 1
    return int(est.sum()), int(enc.sum()), float(r.max()), float(r.min()), donde, r


# ---------------------------------------------------------------- vistas (Workbench, con la textura)


class Estudio:
    def __init__(self):
        sc = bpy.context.scene
        self.sc = sc
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = "TEXTURE"
        sh.show_shadows = False
        sh.show_cavity = False
        sh.show_specular_highlight = False
        sh.show_backface_culling = False
        sc.display.render_aa = "8"
        sc.view_settings.view_transform = "Standard"
        sc.render.film_transparent = False
        sc.world = bpy.data.worlds.new("Estudio")
        sc.world.color = (0.42, 0.42, 0.45)
        col = bpy.data.collections.new("Estudio")
        sc.collection.children.link(col)
        datos = bpy.data.cameras.new("Camara")
        datos.type = "ORTHO"
        datos.clip_end = 50.0
        self.cam = bpy.data.objects.new("Camara", datos)
        col.objects.link(self.cam)
        sc.camera = self.cam

    def vista(self, salida, giro, elevacion, px=(420, 520), alto_m=1.0, centro=(0.0, 0.0, 0.42), luz="STUDIO", color="TEXTURE"):
        sc = self.sc
        sc.display.shading.light = luz
        sc.display.shading.color_type = color
        sc.render.resolution_x, sc.render.resolution_y = px
        self.cam.data.sensor_fit = "VERTICAL"
        self.cam.data.ortho_scale = alto_m
        a, e = math.radians(giro), math.radians(elevacion)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        c = Vector(centro)
        self.cam.location = c + d * 6.0
        self.cam.rotation_euler = (c - self.cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = salida
        bpy.ops.render.render(write_still=True)
        return salida


def montar(rutas, salida, columnas=None, borrar=True, rotulos=None):
    """Tira (o rejilla) de imágenes con ImageMagick."""
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    if columnas is None or columnas >= len(rutas):
        subprocess.run(["magick"] + list(rutas) + ["+append", "-quality", "90", salida], check=True)
    else:
        filas = []
        for i in range(0, len(rutas), columnas):
            f = salida + f".fila{i}.png"
            subprocess.run(["magick"] + list(rutas[i:i + columnas]) + ["+append", f], check=True)
            filas.append(f)
        subprocess.run(["magick"] + filas + ["-background", "#6b6b73", "-append", "-quality", "90", salida], check=True)
        for f in filas:
            os.remove(f)
    if borrar:
        for r in rutas:
            if os.path.exists(r) and r != salida:
                os.remove(r)
    return salida


def vistas_reposo(estudio, rig, carpeta):
    poner_pose(rig, {})
    rutas = []
    for nombre, giro in (("frente", 0), ("tresc", -40), ("perfil_der", -90), ("espalda", 180), ("perfil_izq", 90), ("tresc_izq", 40)):
        rutas.append(estudio.vista(os.path.join(carpeta, f"reposo_{nombre}.png"), giro, 4.0 if "tresc" in nombre else 0.0,
                                   px=(560, 760), alto_m=0.95, centro=(-0.03, 0.02, 0.425), luz="FLAT"))
    montar(rutas[:4], os.path.join(carpeta, "reposo_gato_tripo.jpg"), borrar=False)
    return rutas


def pruebas_de_pose(estudio, g, P, rig, malla, W, nombres, carpeta, cuales=None):
    zonas = zona_de(P, W, nombres)
    resumen = []
    for nombre, (pose, vv) in POSES.items():
        if cuales and nombre not in cuales:
            continue
        poner_pose(rig, pose)
        est, enc, rmax, rmin, donde, _r = medir_pose(g, malla, zonas)
        loc = pose.get("loc", (0, 0, 0))
        centro = (-0.03, -0.10, 0.36) if nombre == "ovillo" else (-0.03, 0.02, 0.425 + loc[2] * 0.5)
        rutas = [estudio.vista(os.path.join(carpeta, f"_{nombre}_{i}.png"), giro, elev, centro=centro)
                 for i, (giro, elev) in enumerate(vv)]
        montar(rutas, os.path.join(carpeta, f"pose_{nombre}.jpg"))
        txt = "; ".join(f"{z} {a}/{b}" for z, (a, b) in sorted(donde.items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:7])
        print(f"[pose] {nombre}: {est} aristas a más del doble (máx. ×{rmax:.2f}), {enc} a menos de la mitad (mín. ×{rmin:.2f})"
              + (f" — estiradas/encogidas por zona: {txt}" if txt else ""))
        resumen.append((nombre, est, enc, rmax, rmin))
    poner_pose(rig, {})
    return resumen


def mapas_de_pesos(estudio, g, malla, rig, W, nombres, carpeta):
    """`pesos_mapa.jpg`: cada hueso con un color, mezclados por peso. `pesos_huesos.jpg`: un hueso por casilla."""
    datos = malla.data
    attr = datos.color_attributes.get("Pesos") or datos.color_attributes.new("Pesos", "FLOAT_COLOR", "POINT")

    def pintar(c):
        rgba = np.ones((g.n, 4), dtype=np.float32)
        rgba[:, :3] = c
        attr.data.foreach_set("color", rgba.ravel())
        datos.color_attributes.active_color = attr
        datos.update()

    rig.hide_render = True
    rng = np.random.default_rng(7)
    colores = rng.uniform(0.12, 1.0, size=(len(nombres), 3))
    pintar(W @ colores)
    rutas = [estudio.vista(os.path.join(carpeta, f"_mapa{i}.png"), giro, elev, px=(400, 520), luz="FLAT", color="VERTEX")
             for i, (giro, elev) in enumerate(((0, 0), (-90, 0), (180, 0), (90, 0), (-150, 30)))]
    montar(rutas, os.path.join(carpeta, "pesos_mapa.jpg"))
    lista = ["Head", "Neck", "Spine1", "Spine", "Hips", "Bolso", "Campanita", "Oreja.R", "RightShoulder", "RightArm",
             "RightForeArm", "RightHand", "Dedos.R", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase", "Tail1", "Tail3",
             "Tail5", "Bufanda1", "Bufanda2", "Bufanda3", "Bufanda4"]
    rutas = []
    for nombre in lista:
        w = W[:, nombres.index(nombre)]
        pintar(np.stack([0.10 + 0.90 * w, 0.10 + 0.75 * w * w, 0.16 - 0.10 * w], axis=1))
        giro = 180 if nombre.startswith("Tail") else (-150 if nombre.startswith("Bufanda") else -35)
        rutas.append(estudio.vista(os.path.join(carpeta, f"_peso_{nombre}.png"), giro, 12, px=(250, 320), luz="FLAT", color="VERTEX"))
    montar(rutas, os.path.join(carpeta, "pesos_huesos.jpg"), columnas=8)
    datos.color_attributes.remove(attr)
    print(f"[pesos] mapas: pesos_mapa.jpg y pesos_huesos.jpg ({', '.join(lista)})")


# ---------------------------------------------------------------- vista de juego
# Emulación del sombreador del juego, adaptada de corazon_bosque_vistas.py: la tinta de `Dibujo.shader` (el color por
# la luz en dos tonos: paso suave en la normal, centro 0,05 y rampa 0,465, sombra malva (0,55, 0,50, 0,68) y sombra
# arrojada) y el contorno de `Bordes.shader` (un píxel se perfila si algún vecino queda más de 12 cm detrás). Aquí el
# color sale de la textura por sus UV, que es lo que tendrá que hacer la variante para personajes. No es una captura de
# Unity: no lleva la luz ambiente ni los faroles.

LUZ_JUEGO = Vector((-0.45, -0.55, 0.70)).normalized()       # hacia el sol: arriba, delante y a la derecha del gato
SOMBRA_JUEGO, UMBRAL_JUEGO, RAMPA_JUEGO = (0.55, 0.50, 0.68), 0.05, 0.465
TINTA, TINTA_FUERZA, TINTA_SALTO, TINTA_PX = (41, 26, 18), 0.65, 0.12, 1.5
ALTO_JUEGO = 9.5            # metros que enseña la cámara de juego (CameraRigISO.visibleHeight) en 1080 píxeles
PX_POR_M_JUEGO = 143.0      # el gato (0,84 m) sale de unos 120 px
SUELO_JUEGO = (0.30, 0.36, 0.25)
LEJOS = 60.0


def _lineal(c):
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)


def _material_juego(nombre, imagen=None, color=(1.0, 1.0, 1.0), con_luz=True):
    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    if imagen is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = imagen
        base = tex.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*color, 1.0)
        base = rgb.outputs[0]
    salida = nt.nodes.new("ShaderNodeOutputMaterial")
    emision = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(emision.outputs[0], salida.inputs["Surface"])
    if not con_luz:
        nt.links.new(base, emision.inputs["Color"])
        return mat
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    punto = nt.nodes.new("ShaderNodeVectorMath")
    punto.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], punto.inputs[0])
    punto.inputs[1].default_value = LUZ_JUEGO
    rampa = nt.nodes.new("ShaderNodeMapRange")
    rampa.interpolation_type = "SMOOTHSTEP"
    rampa.inputs["From Min"].default_value = UMBRAL_JUEGO - RAMPA_JUEGO
    rampa.inputs["From Max"].default_value = UMBRAL_JUEGO + RAMPA_JUEGO
    nt.links.new(punto.outputs["Value"], rampa.inputs["Value"])
    difuso = nt.nodes.new("ShaderNodeBsdfDiffuse")
    difuso.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    difuso.inputs["Normal"].default_value = LUZ_JUEGO
    a_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(difuso.outputs[0], a_rgb.inputs[0])
    total = nt.nodes.new("ShaderNodeMath")
    total.operation = "MULTIPLY"
    nt.links.new(rampa.outputs["Result"], total.inputs[0])
    nt.links.new(a_rgb.outputs["Color"], total.inputs[1])
    luz = nt.nodes.new("ShaderNodeMix")
    luz.data_type = "RGBA"
    luz.inputs["A"].default_value = (*SOMBRA_JUEGO, 1.0)
    luz.inputs["B"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(total.outputs[0], luz.inputs["Factor"])
    por = nt.nodes.new("ShaderNodeMix")
    por.data_type = "RGBA"
    por.blend_type = "MULTIPLY"
    por.inputs["Factor"].default_value = 1.0
    nt.links.new(base, por.inputs["A"])
    nt.links.new(luz.outputs["Result"], por.inputs["B"])
    nt.links.new(por.outputs["Result"], emision.inputs["Color"])
    return mat


def _material_profundidad():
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
    return mat


def _contorno(escena, ruta, px_por_m, profundidad):
    """El contorno de Bordes.shader sobre la imagen ya sacada (segunda pasada con la profundidad)."""
    capa = bpy.context.view_layer
    muestras = escena.eevee.taa_render_samples
    capa.material_override = profundidad
    escena.eevee.taa_render_samples = 1
    escena.render.image_settings.file_format = "OPEN_EXR"
    escena.render.image_settings.color_depth = "32"
    exr = os.path.splitext(ruta)[0] + "_prof.exr"
    escena.render.filepath = exr
    bpy.ops.render.render(write_still=True)
    capa.material_override = None
    escena.eevee.taa_render_samples = muestras
    escena.render.image_settings.file_format = "PNG"
    escena.render.image_settings.color_depth = "8"
    prof = _leer_imagen(exr)[:, :, 0].astype(np.float64) * LEJOS
    os.remove(exr)
    h, w = prof.shape
    px = max(1.0, TINTA_PX * (ALTO_JUEGO * px_por_m) / 1080.0)
    d = 0.7071
    detras = np.zeros_like(prof)
    suma = np.zeros_like(prof)
    r = int(math.ceil(px)) + 1
    ancha = np.pad(prof, r, mode="edge")
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-d, -d), (d, d), (d, -d), (-d, d)):
        dx, dy = int(round(ox * px)), int(round(oy * px))
        salto = ancha[r + dy:r + dy + h, r + dx:r + dx + w] - prof
        detras = np.maximum(detras, salto)
        suma += salto
    tinta = ((detras > TINTA_SALTO) & (suma > TINTA_SALTO)).astype(np.float64)
    blanda = tinta.copy()
    borde = np.pad(tinta, 1, mode="edge")
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        blanda += borde[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] * 0.5
    blanda = np.clip(blanda / 2.0, 0.0, 1.0) * TINTA_FUERZA
    datos = _leer_imagen(ruta)
    c = datos[:, :, :3].astype(np.float64)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lin = lin * (1.0 - blanda[:, :, None]) + np.array(_lineal(tuple(v / 255.0 for v in TINTA)))[None, None, :] * blanda[:, :, None]
    datos[:, :, :3] = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.maximum(lin, 1e-9), 1 / 2.4) - 0.055)
    _guardar_imagen(datos, ruta)


def vista_juego(malla, rig, carpeta):
    """El gato como lo vería el juego (cámara ortográfica a 35° de picado), a su tamaño y a 4×, de frente, en tres
    cuartos, de espaldas y en tres cuartos de espaldas; y lo mismo sin luz (solo la textura), para ver cuánto pesa la
    luz que ya trae pintada."""
    escena = bpy.context.scene
    escena.render.engine = "BLENDER_EEVEE"
    escena.view_settings.view_transform = "Standard"
    escena.render.film_transparent = False
    escena.eevee.taa_render_samples = 32
    mundo = bpy.data.worlds.new("Juego")
    mundo.use_nodes = True
    mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (*SUELO_JUEGO, 1.0)
    escena.world = mundo
    col = bpy.data.collections.get("Estudio")
    sol = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
    sol.data.energy = math.pi
    sol.data.angle = math.radians(3.0)
    sol.rotation_euler = LUZ_JUEGO.to_track_quat("Z", "Y").to_euler()
    col.objects.link(sol)
    suelo_m = bpy.data.meshes.new("Suelo")
    suelo_m.from_pydata([(-8, -8, 0), (8, -8, 0), (8, 8, 0), (-8, 8, 0)], [], [(0, 1, 2, 3)])
    suelo = bpy.data.objects.new("Suelo", suelo_m)
    col.objects.link(suelo)
    suelo_m.materials.append(_material_juego("_suelo", color=SUELO_JUEGO))
    original = malla.data.materials[0]
    imagen = original.node_tree.nodes["Image Texture"].image
    con_luz = _material_juego("_gato_juego", imagen)
    sin_luz = _material_juego("_gato_textura", imagen, con_luz=False)
    profundidad = _material_profundidad()
    cam = escena.camera
    cam.data.type = "ORTHO"
    cam.data.sensor_fit = "VERTICAL"
    rig.hide_render = True
    poner_pose(rig, {})
    giros = (("frente", 0), ("tresc", -40), ("espalda", 180), ("tresc_espalda", 140))
    hechas = {}
    for veces, sufijo in ((1, ""), (4, "_x4")):
        px_m = PX_POR_M_JUEGO * veces
        ancho, alto = int(170 * veces), int(170 * veces)
        escena.render.resolution_x, escena.render.resolution_y = ancho, alto
        cam.data.ortho_scale = alto / px_m
        for variante, mat in (("juego", con_luz), ("textura", sin_luz)):
            malla.data.materials[0] = mat
            rutas = []
            for nombre, giro in giros:
                a, e = math.radians(giro), math.radians(35.0)
                d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
                c = Vector((-0.03, 0.02, 0.40))
                cam.location = c + d * 20.0
                cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
                # El sol sigue a la cámara: la luz del juego no gira con el gato, pero aquí se gira la cámara.
                luz = Matrix.Rotation(a, 3, "Z") @ LUZ_JUEGO
                sol.rotation_euler = luz.to_track_quat("Z", "Y").to_euler()
                for m in (con_luz, bpy.data.materials["_suelo"]):
                    for nodo in m.node_tree.nodes:
                        if nodo.type == "VECT_MATH":
                            nodo.inputs[1].default_value = luz
                        if nodo.type == "BSDF_DIFFUSE":
                            nodo.inputs["Normal"].default_value = luz
                ruta = os.path.join(carpeta, f"_{variante}_{nombre}{sufijo}.png")
                escena.render.image_settings.file_format = "PNG"
                escena.render.filepath = ruta
                bpy.ops.render.render(write_still=True)
                if variante == "juego":
                    _contorno(escena, ruta, px_m, profundidad)
                rutas.append(ruta)
            hechas[(variante, sufijo)] = montar(rutas, os.path.join(carpeta, f"{variante}_gato_tripo{sufijo}.png"))
    malla.data.materials[0] = original
    for o in (suelo, sol):
        bpy.data.objects.remove(o, do_unlink=True)
    rig.hide_render = False
    # El tamaño de juego, ampliado sin filtrar para verlo píxel a píxel, encima de la versión a 4×.
    subprocess.run(["magick", hechas[("juego", "")], "-filter", "point", "-resize", "400%", os.path.join(carpeta, "_a.png")], check=True)
    subprocess.run(["magick", os.path.join(carpeta, "_a.png"), hechas[("juego", "_x4")], "-append",
                    os.path.join(carpeta, "juego_gato_tripo_comparado.png")], check=True)
    os.remove(os.path.join(carpeta, "_a.png"))
    print(f"[juego] {', '.join(os.path.basename(v) for v in hechas.values())}, juego_gato_tripo_comparado.png")


def contraluz(estudio, g, P, malla, rig, carpeta):
    """Cuánto pelo lleva pintado el contraluz naranja, en superficie y visto desde la cámara de juego."""
    co = g.co
    calido = ((g.h < 55) | (g.h > 352)) & (g.s > 0.42) & P.pelo & (g.v > 0.30)
    # Superficie de cada vértice: un tercio de sus triángulos.
    datos = malla.data
    datos.calc_loop_triangles()
    tri = np.empty(len(datos.loop_triangles) * 3, dtype=np.int32)
    datos.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)
    area_t = 0.5 * np.linalg.norm(np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]), axis=1)
    area = np.zeros(g.n)
    for k in range(3):
        np.add.at(area, tri[:, k], area_t / 3.0)
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    zonas = {"todo el pelo": P.pelo, "cabeza por detrás (y > 0,03)": P.cabeza & (y > 0.03), "cara (y < −0,03)": P.cabeza & (y < -0.03),
             "orejas": P.cabeza & ((P.d_oreja["L"] < 0.11) | (P.d_oreja["R"] < 0.11)), "tronco": P.tronco,
             "brazos": P.brazo["L"] | P.brazo["R"], "piernas": P.pierna["L"] | P.pierna["R"], "cola": P.cola}
    print("[contraluz] pelo con el contraluz naranja pintado (tono cálido y saturado), en superficie:")
    for nombre, m in zonas.items():
        print(f"  {nombre}: {100.0 * area[m & calido].sum() / max(area[m].sum(), 1e-9):.0f} %")
    # Desde la cámara de juego: máscara por vértice (rojo = contraluz, verde = resto del pelo, negro = accesorios).
    attr = datos.color_attributes.new("Contraluz", "FLOAT_COLOR", "POINT")
    c = np.zeros((g.n, 4), dtype=np.float32)
    c[:, 3] = 1.0
    c[P.pelo, 1] = 1.0
    c[calido] = (1.0, 0.0, 0.0, 1.0)
    attr.data.foreach_set("color", c.ravel())
    datos.color_attributes.active_color = attr
    datos.update()
    rig.hide_render = True
    poner_pose(rig, {})
    for nombre, giro in (("de frente", 0), ("en tres cuartos", -40), ("de espaldas", 180), ("en tres cuartos de espaldas", 140)):
        ruta = estudio.vista(os.path.join(carpeta, "_contraluz.png"), giro, 35.0, px=(300, 380), luz="FLAT", color="VERTEX")
        px = _leer_imagen(ruta)
        rojo = (px[:, :, 0] > 0.6) & (px[:, :, 1] < 0.4)
        verde = (px[:, :, 1] > 0.6) & (px[:, :, 0] < 0.4)
        print(f"  desde la cámara de juego, {nombre}: {100.0 * rojo.sum() / max(1, rojo.sum() + verde.sum()):.0f} % del pelo visible")
        os.remove(ruta)
    datos.color_attributes.remove(attr)
    rig.hide_render = False


# ---------------------------------------------------------------- 8. guardar, exportar y comprobar


def exportar_fbx(rig, malla, ruta):
    """Como los demás personajes (personaje_base.exportar_fbx, sin clips): −Z adelante, Y arriba, escala aplicada, sin
    huesos hoja y solo huesos que deforman. La textura va por su nombre de archivo, sin ruta."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    poner_pose(rig, {})
    if rig.animation_data:
        rig.animation_data.action = None
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    malla.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(
        filepath=ruta, use_selection=True, object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        add_leaf_bones=False, use_armature_deform_only=True, bake_anim=False, path_mode="STRIP")
    print(f"[tripo] FBX: {ruta} ({os.path.getsize(ruta) / 1e6:.2f} MB)")


def comprobar_fbx(ruta, H, W, nombres, co, uv):
    """Vacía la escena, reimporta el FBX y lo compara con lo que se exportó: huesos y jerarquía, posiciones, pesos, UV
    y escala. Va al final, cuando ya se ha guardado todo."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=ruta)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    malla = next(o for o in bpy.data.objects if o.type == "MESH")
    huesos_fbx = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones}
    ok_nombres = set(huesos_fbx) == set(H)
    ok_padres = all(huesos_fbx.get(n) == H[n][2] for n in H)
    desvio = max((rig.matrix_world @ rig.data.bones[n].head_local - Vector(H[n][0])).length for n in H if n in huesos_fbx)
    print(f"[fbx] armature {rig.name}: {len(huesos_fbx)} huesos ({'los mismos' if ok_nombres else 'DISTINTOS'}), jerarquía "
          f"{'igual' if ok_padres else 'DISTINTA'}, cabezas a {desvio * 1000:.2f} mm como mucho de su sitio; "
          f"los 26 del juego: {'están' if all(n in huesos_fbx for n in HUESOS_JUEGO) else 'FALTAN'}")
    datos = malla.data
    co2 = np.array([(malla.matrix_world @ v.co)[:] for v in datos.vertices])
    tris = sum(len(p.vertices) - 2 for p in datos.polygons)
    mismo = len(co2) == len(co)
    print(f"[fbx] malla {malla.name}: {len(co2)} vértices, {tris} triángulos, alto {co2[:, 2].max() - co2[:, 2].min():.3f} m "
          f"(suelo {co2[:, 2].min():+.4f}), escala del objeto {tuple(round(s, 3) for s in malla.scale)}, "
          f"materiales {[m.name for m in datos.materials]}, texturas {[i.name for i in bpy.data.images if i.name != 'Render Result']}")
    if mismo:
        print(f"[fbx] posiciones: desvío máximo {np.abs(co2 - co).max() * 1000:.3f} mm")
        W2 = np.zeros_like(W)
        grupos = {gr.index: gr.name for gr in malla.vertex_groups}
        for v in datos.vertices:
            for ge in v.groups:
                n = grupos[ge.group]
                if n in nombres:
                    W2[v.index, nombres.index(n)] = ge.weight
        n_inf = (W2 > 0).sum(1)
        print(f"[fbx] pesos: desvío máximo {np.abs(W2 - W).max():.5f}; vértices sin peso {int((n_inf == 0).sum())}; "
              f"huesos por vértice máx. {int(n_inf.max())}; suma mín. {W2.sum(1).min():.4f}, máx. {W2.sum(1).max():.4f}")
        uv2 = np.empty(len(datos.loops) * 2)
        datos.uv_layers[0].data.foreach_get("uv", uv2)
        uv2 = uv2.reshape(-1, 2)
        if len(uv2) == len(uv):
            # El orden de las esquinas puede cambiar dentro de cada cara: se comparan ordenadas.
            a = uv[np.lexsort((uv[:, 1], uv[:, 0]))]
            b = uv2[np.lexsort((uv2[:, 1], uv2[:, 0]))]
            print(f"[fbx] UV: {len(datos.uv_layers)} capa ({datos.uv_layers[0].name}), {len(uv2)} esquinas, desvío máximo {np.abs(a - b).max():.6f}")
        else:
            print(f"[fbx] UV: {len(uv2)} esquinas, exportadas {len(uv)}: DISTINTO")
    else:
        print(f"[fbx] la malla reimportada tiene {len(co2)} vértices y se exportaron {len(co)}: no se comparan pesos ni UV")


def accion_de_poses(rig):
    """Las poses de prueba como una acción del `.blend` (una cada 10 fotogramas), para repasarlas a mano."""
    accion = bpy.data.actions.new("PosesDePrueba")
    accion.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = accion
    for k, (nombre, (pose, _v)) in enumerate(POSES.items()):
        poner_pose(rig, pose)
        for pb in rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=(k + 1) * 10, group=pb.name)
        rig.pose.bones["Hips"].keyframe_insert("location", frame=(k + 1) * 10, group="Hips")
        m = accion.pose_markers.new(nombre)
        m.frame = (k + 1) * 10
    poner_pose(rig, {})
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=0, group=pb.name)
    rig.pose.bones["Hips"].keyframe_insert("location", frame=0, group="Hips")
    rig.animation_data.action = None
    poner_pose(rig, {})


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    blend = os.path.abspath(argv[0]) if len(argv) > 0 else os.path.join(RAIZ, "Art/Personajes/gato/gato_tripo_v1.blend")
    fbx = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(RAIZ, "Art/Personajes/fbx/Gato.fbx")
    carpeta = os.path.abspath(argv[2]) if len(argv) > 2 else os.path.join(RAIZ, "Art/Personajes/gato/vistas/tripo")
    modo = argv[3] if len(argv) > 3 else "todo"
    os.makedirs(carpeta, exist_ok=True)

    malla = importar()
    hacer_textura(malla.data, rehacer=os.environ.get("GATO_TEXTURA_REHACER", "1") != "0")
    material(malla)
    g = Grafo(malla.data)
    P = Piezas(g)
    P.informe(g)
    H = huesos()
    W, nombres = calcular_pesos(g, P, H)
    rig = crear_esqueleto(H)
    poner_pesos(malla, rig, W, nombres)
    pieza = malla.data.attributes.new("pieza", "INT", "POINT")
    etiqueta = np.zeros(g.n, dtype=np.int32)
    for k, m in enumerate((P.bufanda & ~P.cabo, P.cabo, P.campanita, P.bolso, P.correa), start=1):
        etiqueta[m] = k
    pieza.data.foreach_set("value", etiqueta)

    x, z = g.co[:, 0], g.co[:, 2]
    print(f"[tripo] alturas: ojos {OJOS:.3f} m (centro del iris), coronilla {z[P.pelo & (np.abs(x) < 0.02) & (g.co[:, 1] > 0.02)].max():.3f}, "
          f"copete {z[P.pelo & (np.abs(x) < 0.05)].max():.3f}, punta de las orejas {z.max():.3f}; "
          f"{g.n} vértices, {sum(len(p.vertices) - 2 for p in malla.data.polygons)} triángulos, {len(H)} huesos")
    print("[huesos] nombre: cabeza → cola (padre)")
    for n, (a, b, padre) in H.items():
        print(f"  {n}: ({a[0]:+.3f}, {a[1]:+.3f}, {a[2]:.3f}) → ({b[0]:+.3f}, {b[1]:+.3f}, {b[2]:.3f}) ({padre or '—'})")

    estudio = Estudio()
    accion_de_poses(rig)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    try:
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_mainfile()
    except RuntimeError:
        pass
    print(f"[tripo] blend: {blend}")
    exportar_fbx(rig, malla, fbx)
    uv = np.empty(len(malla.data.loops) * 2)
    malla.data.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2).copy()

    if modo in ("todo", "reposo"):
        vistas_reposo(estudio, rig, carpeta)
    if modo in ("todo", "pesos"):
        mapas_de_pesos(estudio, g, malla, rig, W, nombres, carpeta)
        rig.hide_render = False
    if modo in ("todo", "poses"):
        resumen = pruebas_de_pose(estudio, g, P, rig, malla, W, nombres, carpeta)
        rutas = [os.path.join(carpeta, f"pose_{n}.jpg") for n, *_ in resumen]
        print(f"[pose] {len(resumen)} poses; sin ninguna arista a más del doble: {sum(1 for r in resumen if r[1] == 0)}")
    if modo in ("todo", "juego"):
        contraluz(estudio, g, P, malla, rig, carpeta)
        vista_juego(malla, rig, carpeta)
    comprobar_fbx(fbx, H, W, nombres, g.co, uv)


if __name__ == "__main__":
    main()
