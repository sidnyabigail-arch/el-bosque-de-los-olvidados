"""Base común de los kits de Blender del Jardín del Último Atardecer (El bosque de los olvidados).

Los kits (jardin_arquitectura.py, jardin_monumentos.py, jardin_invernadero.py, jardin_estatuas.py,
jardin_arboles.py, jardin_flores.py) importan este módulo, definen piezas con `piece(nombre)` y terminan
con `finish()`. El plano y el catálogo de piezas están en Art/JardinUltimo/PLANO-JARDIN.md. Sin interfaz:

    ~/blender/blender --background --factory-startup --python Art/scripts/<kit>.py -- <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]

Convenciones (las mismas que Art/scripts/valdara_kit.py):
- Las piezas se escriben en coordenadas de Unity: x este, y arriba, z norte, en metros. `U` las pasa a
  Blender y el exportador FBX las devuelve a Unity.
- Cada pieza tiene su origen en su punto de apoyo (centro de la base, y = 0 en el suelo).
- Sin UV: el shader del juego (ElBosque/Dibujo) proyecta las texturas. Un material por superficie; los
  nombres de material son claves ASCII que Unity traduce a sus materiales (SandboxBuilder.Jardin.cs), así
  que los colores de MATERIALS solo sirven para la vista previa.
- El gato mide 0,85 m. La cámara del juego mira el jardín desde el sur (−z) con 35° de elevación: lo que
  más se ve de cada pieza es su cara sur y su parte de arriba.
"""

import math
import sys

import bmesh
import bpy
from mathutils import Vector, noise

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# Escena vacía: sin el cubo, la luz y la cámara de fábrica.
bpy.ops.wm.read_factory_settings(use_empty=True)

# Colores solo para la vista previa (los de juego salen de las texturas y de la tabla de Unity).
MATERIALS = {
    # Piedra y suelos.
    "PiedraJardin": (0.78, 0.60, 0.52), "PiedraClara": (0.90, 0.80, 0.70), "LosaJardin": (0.84, 0.62, 0.55),
    "Mosaico": (0.88, 0.62, 0.42),
    "Roca": (0.50, 0.42, 0.44), "Musgo": (0.52, 0.50, 0.20), "Tierra": (0.30, 0.20, 0.15),
    # Madera y metal.
    "MaderaBanco": (0.55, 0.27, 0.18), "MarcoInvernadero": (0.42, 0.22, 0.14), "PuertaInvernadero": (0.50, 0.27, 0.15),
    "Hierro": (0.20, 0.18, 0.20), "Laton": (0.75, 0.55, 0.25), "Oro": (0.95, 0.75, 0.30),
    "Barro": (0.72, 0.40, 0.25), "Cuerda": (0.62, 0.50, 0.34),
    # Luz y cristal.
    "LuzFarol": (1.0, 0.75, 0.35), "CristalLuz": (1.0, 0.86, 0.45), "CristalRosa": (1.0, 0.70, 0.62),
    "Ventana": (1.0, 0.78, 0.42), "Vidrio": (0.76, 0.86, 0.92),
    # Follaje de otoño.
    "HojaRoja": (0.78, 0.20, 0.15), "HojaNaranja": (0.93, 0.48, 0.12), "HojaAmarilla": (0.96, 0.72, 0.20),
    "HojaVerde": (0.40, 0.44, 0.20), "CortezaOtono": (0.36, 0.20, 0.16), "Tallo": (0.40, 0.50, 0.22),
    # Interior de las matas (lo que se ve entre las hojas).
    "FollajeRojoSombra": (0.36, 0.07, 0.08), "FollajeNaranjaSombra": (0.55, 0.20, 0.05), "FollajeDoradoSombra": (0.60, 0.36, 0.08),
    "FollajeVerdeSombra": (0.22, 0.25, 0.12),
    # Flores.
    "FlorRosa": (0.93, 0.35, 0.55), "FlorCrema": (0.98, 0.90, 0.72), "FlorNaranja": (0.97, 0.55, 0.15),
    "FlorAmarilla": (0.98, 0.80, 0.25), "FlorCoral": (0.95, 0.42, 0.35), "FlorLila": (0.82, 0.50, 0.80),
    "FlorMagenta": (0.80, 0.20, 0.45),
    # Estatuas, raíces y espíritus.
    "EstatuaCrema": (0.86, 0.76, 0.66), "CiervaBlanca": (0.95, 0.92, 0.88), "AstaLuz": (1.0, 0.90, 0.60),
    "EspirituDorado": (1.0, 0.85, 0.50), "RaizBlanca": (0.93, 0.88, 0.84),
    # Varios.
    "Estandarte": (0.55, 0.10, 0.14), "Agua": (0.22, 0.36, 0.40), "Nenufar": (0.35, 0.50, 0.25),
    "Loto": (0.95, 0.50, 0.65), "Naranja": (0.95, 0.55, 0.10),
}


def U(x, y, z):
    """Unity (x este, y arriba, z norte) → Blender; el exportador FBX lo devuelve a Unity."""
    return Vector((-x, -z, y))


class Piece:
    """Una malla del kit. Todo se da en coordenadas de Unity relativas al origen de la pieza."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        # Normales «de bola» del follaje (ver `mesh(normal_center=...)`): se aplican al exportar.
        self.nrm = self.bm.verts.layers.float_vector.new("nrm")
        self.has_nrm = self.bm.verts.layers.int.new("has_nrm")
        # Pila de transformaciones: (x, y, z, yaw en radianes, escala).
        self.stack = [(0.0, 0.0, 0.0, 0.0, 1.0)]

    # ---- transformaciones ----

    def push(self, dx=0.0, dy=0.0, dz=0.0, yaw=0.0, quarter=0, scale=1.0):
        """Desplaza, gira (yaw en grados como en Unity: +90 lleva +z a +x) y escala lo que se añada hasta `pop`."""
        x, y, z = self.T((dx, dy, dz))
        self.stack.append((x, y, z, self.stack[-1][3] + math.radians(yaw + 90.0 * quarter), self.stack[-1][4] * scale))

    def pop(self):
        self.stack.pop()

    def T(self, point):
        ox, oy, oz, yaw, scale = self.stack[-1]
        x, y, z = point
        c, s = math.cos(yaw), math.sin(yaw)
        return (ox + scale * (x * c + z * s), oy + scale * y, oz + scale * (-x * s + z * c))

    def S(self, length):
        """Longitud (radio, grosor) con la escala de la pila."""
        return length * self.stack[-1][4]

    def slot(self, mat):
        if mat not in MATERIALS:
            raise KeyError(f"Material sin declarar en MATERIALS: {mat}")
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _finish(self, faces, mat, smooth, recalc=True):
        faces = [f for f in faces if f.is_valid]
        if recalc and faces:
            bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        index = self.slot(mat)
        for f in faces:
            f.material_index = index
            f.smooth = smooth
        return faces

    # ---- formas convexas (como valdara_kit) ----

    def hull(self, points, mat, smooth=False):
        """Pieza convexa a partir de sus puntos: cajas, prismas, pirámides, troncos de cono."""
        verts = [self.bm.verts.new(U(*self.T(p))) for p in points]
        result = bmesh.ops.convex_hull(self.bm, input=verts, use_existing_faces=False)
        junk = list({g for g in result["geom_interior"] + result["geom_unused"] if isinstance(g, bmesh.types.BMVert)})
        if junk:
            bmesh.ops.delete(self.bm, geom=junk, context="VERTS")
        index = self.slot(mat)
        for g in result["geom"]:
            if isinstance(g, bmesh.types.BMFace):
                g.material_index = index
                g.smooth = smooth

    def box(self, x0, x1, y0, y1, z0, z1, mat):
        self.hull([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], mat)

    def obox(self, a, b, width, height, mat, y0=0.0):
        """Caja a lo largo del segmento a→b (x, z), de ancho `width`, entre y0 e y0 + height."""
        ax, az = a
        bx, bz = b
        dx, dz = bx - ax, bz - az
        n = math.hypot(dx, dz) or 1.0
        px, pz = -dz / n * width / 2, dx / n * width / 2
        self.hull([(x + s * px, y, z + s * pz) for (x, z) in ((ax, az), (bx, bz)) for s in (-1, 1) for y in (y0, y0 + height)], mat)

    def frustum(self, base, axis, r0, r1, length, segments, mat, phase=0.0, smooth=False):
        axis = Vector(axis).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        base = Vector(base)
        points = []
        for i in range(segments):
            a = phase + 2 * math.pi * i / segments
            d = u * math.cos(a) + v * math.sin(a)
            if r0 > 1e-5:
                points.append(base + d * r0)
            if r1 > 1e-5:
                points.append(base + axis * length + d * r1)
        if r0 <= 1e-5:
            points.append(base)
        if r1 <= 1e-5:
            points.append(base + axis * length)
        self.hull([tuple(p) for p in points], mat, smooth=smooth)

    def blob(self, center, radius, mat, scale=(1, 1, 1), seed=0, jitter=0.1, subdivisions=2, smooth=True, freq=1.6):
        """Bola irregular (copas, matorrales, rocas). subdivisions: 1 = 80 caras, 2 = 320."""
        result = bmesh.ops.create_icosphere(self.bm, subdivisions=subdivisions, radius=1.0)
        verts = result["verts"]
        offset = Vector((seed * 7.13, seed * 3.71, seed * 1.93))
        for vert in verts:
            d = vert.co.normalized()
            k = 1.0 + jitter * noise.noise(d * freq + offset)
            p = Vector((d.x * scale[0], d.y * scale[1], d.z * scale[2])) * radius * k + Vector(center)
            vert.co = U(*self.T(tuple(p)))
        faces = list({f for vert in verts for f in vert.link_faces})
        self._finish(faces, mat, smooth)

    # ---- mallas libres ----

    def mesh(self, verts, faces, mat, smooth=False, double=False, recalc=True, normal_center=None, normal_up=0.0):
        """Malla cualquiera: vértices (x, y, z) y caras como listas de índices. `double` la hace de dos caras
        (láminas finas: telas, banderines), porque el juego no dibuja las caras traseras salvo en los
        materiales de hoja y flor. Con `normal_center` cada vértice lleva la normal que sale de ese punto
        (más `normal_up` hacia arriba): las hojas sueltas se iluminan como una sola bola, sin facetas."""
        made = []
        vs = [self.bm.verts.new(U(*self.T(v))) for v in verts]
        if normal_center is not None:
            c = U(*self.T(normal_center))
            for v in vs:
                n = v.co - c
                n = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
                n = (n + Vector((0.0, 0.0, normal_up))).normalized()
                v[self.nrm] = n
                v[self.has_nrm] = 1
        for face in faces:
            try:
                made.append(self.bm.faces.new([vs[i] for i in face]))
            except ValueError:
                pass
        made = self._finish(made, mat, smooth, recalc=recalc and not double)
        if double:
            back = [self.bm.verts.new(v.co) for v in vs]
            more = []
            for face in faces:
                try:
                    more.append(self.bm.faces.new([back[i] for i in reversed(face)]))
                except ValueError:
                    pass
            self._finish(more, mat, smooth, recalc=False)
        return made

    def card(self, points, mat, double=True, smooth=False, normal_center=None, normal_up=0.0):
        """Polígono plano convexo (pétalo, banderín, tabla fina) a partir de su contorno."""
        self.mesh(points, [list(range(len(points)))], mat, smooth=smooth, double=double, normal_center=normal_center,
                  normal_up=normal_up)

    def lathe(self, profile, mat, center=(0.0, 0.0, 0.0), segments=16, smooth=True, start=0.0, sweep=2 * math.pi,
              cap=True, phase=0.0):
        """Sólido de revolución alrededor del eje vertical que pasa por `center`.
        `profile` es una lista de (radio, altura) de abajo arriba: balaustres, columnas, tazas, cúpulas, macetas.
        Con `sweep` menor que una vuelta deja el arco abierto (sin tapas laterales)."""
        full = abs(sweep - 2 * math.pi) < 1e-6
        steps = segments if full else segments + 1
        rings = []
        for (r, y) in profile:
            ring = []
            for i in range(steps):
                a = start + phase + sweep * i / segments
                ring.append(self.bm.verts.new(U(*self.T((center[0] + r * math.cos(a), center[1] + y, center[2] + r * math.sin(a))))))
            rings.append(ring)
        faces = []
        count = segments if full else segments
        for k in range(len(rings) - 1):
            for i in range(count):
                j = (i + 1) % steps
                quad = [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]
                # Radio cero en un extremo: el cuadrado degenera en triángulo.
                quad = [v for n, v in enumerate(quad) if all((v.co - w.co).length > 1e-7 for w in quad[:n])]
                if len(quad) >= 3:
                    try:
                        faces.append(self.bm.faces.new(quad))
                    except ValueError:
                        pass
        if cap and full:
            for ring, (r, _) in ((rings[0], profile[0]), (rings[-1], profile[-1])):
                if r > 1e-5:
                    try:
                        faces.append(self.bm.faces.new(ring))
                    except ValueError:
                        pass
        bmesh.ops.remove_doubles(self.bm, verts=[v for ring in rings for v in ring], dist=1e-6)
        self._finish(faces, mat, smooth)

    def sweep(self, points, radii, mat, segments=8, smooth=True, caps=True, squash=1.0):
        """Tubo liso a lo largo de unos puntos, con un radio por punto (raíces, ramas, arcos, cuerdas, astas).
        Un radio 0 al final cierra en punta. `squash` aplana la sección en vertical (cintas)."""
        pts = [Vector(self.T(p)) for p in points]
        rs = [self.S(r) for r in radii]
        n = len(pts)
        tangents = []
        for i in range(n):
            a = pts[max(i - 1, 0)]
            b = pts[min(i + 1, n - 1)]
            t = (b - a)
            tangents.append(t.normalized() if t.length > 1e-9 else Vector((0, 1, 0)))
        # Marco de transporte paralelo: la sección no se retuerce.
        normal = tangents[0].orthogonal().normalized()
        rings = []
        for i in range(n):
            t = tangents[i]
            normal = (normal - t * normal.dot(t))
            normal = normal.normalized() if normal.length > 1e-9 else t.orthogonal().normalized()
            binormal = t.cross(normal)
            if rs[i] <= 1e-6:
                rings.append([self.bm.verts.new(U(*pts[i]))])
                continue
            ring = []
            for k in range(segments):
                a = 2 * math.pi * k / segments
                d = normal * math.cos(a) + binormal * math.sin(a)
                d.y *= squash
                ring.append(self.bm.verts.new(U(*(pts[i] + d * rs[i]))))
            rings.append(ring)
        faces = []
        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segments):
                j = (k + 1) % segments
                a0, a1 = r0[k % len(r0)], r0[j % len(r0)]
                b0, b1 = r1[k % len(r1)], r1[j % len(r1)]
                quad = []
                for v in (a0, a1, b1, b0):
                    if v not in quad:
                        quad.append(v)
                if len(quad) >= 3:
                    try:
                        faces.append(self.bm.faces.new(quad))
                    except ValueError:
                        pass
        if caps:
            for ring in (rings[0], rings[-1]):
                if len(ring) >= 3:
                    try:
                        faces.append(self.bm.faces.new(ring))
                    except ValueError:
                        pass
        self._finish(faces, mat, smooth)

    def skin(self, verts, edges, radii, mat, levels=1, smooth=True, root=0):
        """Forma orgánica con el modificador Skin de Blender: un esqueleto de vértices y aristas con un radio
        por vértice (número o par (rx, ry)) que se funde en una sola malla lisa. Para animales, estatuas,
        raíces que se bifurcan y ramas gruesas. `levels` = subdivisiones (0–2); ojo con los triángulos."""
        mesh = bpy.data.meshes.new("_skin")
        mesh.from_pydata([tuple(U(*self.T(v))) for v in verts], [tuple(e) for e in edges], [])
        mesh.update()
        obj = bpy.data.objects.new("_skin", mesh)
        bpy.context.scene.collection.objects.link(obj)
        modifier = obj.modifiers.new("Skin", "SKIN")
        modifier.use_smooth_shade = smooth
        layer = mesh.skin_vertices[0].data
        for i, r in enumerate(radii):
            rx, ry = (r if isinstance(r, (tuple, list)) else (r, r))
            layer[i].radius = (self.S(rx), self.S(ry))
            layer[i].use_root = (i == root)
        if levels > 0:
            sub = obj.modifiers.new("Subdivision", "SUBSURF")
            sub.levels = levels
            sub.render_levels = levels
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(depsgraph)
        result = bpy.data.meshes.new_from_object(evaluated, depsgraph=depsgraph)
        vs = [self.bm.verts.new(v.co) for v in result.vertices]
        faces = []
        for poly in result.polygons:
            try:
                faces.append(self.bm.faces.new([vs[i] for i in poly.vertices]))
            except ValueError:
                pass
        self._finish(faces, mat, smooth)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(result)
        bpy.data.meshes.remove(mesh)

    def triangles(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)


pieces = []


def piece(name):
    p = Piece(name)
    pieces.append(p)
    return p


# ---------------------------------------------------------------- ayudas comunes


def ring(p, center, axis, radius, width, depth, segments, mat):
    """Aro en el plano perpendicular a `axis` ("x", "y" o "z"): marcos redondos, brocales, rosetones."""
    cx, cy, cz = center

    def m(a, b, w):
        if axis == "x":
            return (cx + w, cy + b, cz + a)
        if axis == "y":
            return (cx + a, cy + w, cz + b)
        return (cx + a, cy + b, cz + w)

    for i in range(segments):
        a0, a1 = 2 * math.pi * i / segments, 2 * math.pi * (i + 1) / segments
        p.hull([m(r * math.cos(a), r * math.sin(a), w) for a in (a0, a1) for r in (radius - width / 2, radius + width / 2)
                for w in (-depth, depth)], mat)


def arc_points(center, radius, a0, a1, steps, y=0.0):
    """Puntos (x, y, z) de un arco horizontal; ángulos en grados desde +x hacia +z."""
    return [(center[0] + radius * math.cos(math.radians(a0 + (a1 - a0) * i / steps)), y,
             center[1] + radius * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def rand(seed, i=0):
    """Número fijo en [0, 1) a partir de una semilla: las piezas salen iguales en cada ejecución."""
    x = math.sin(seed * 127.1 + i * 311.7 + 0.5) * 43758.5453
    return x - math.floor(x)


# ---------------------------------------------------------------- follaje de otoño
#
# Los árboles del concepto son matas de hojas de arce grandes y sueltas. Cada mata es una bola del color
# de la hoja (para que no se vea a través) cubierta de hojas planas que sobresalen y dan la silueta. Las
# hojas llevan la normal de la bola: se iluminan como un volumen, claras arriba y oscuras abajo.

# Contorno de la hoja de arce (u a lo ancho, v a lo largo; base en 0, punta en 1): cinco puntas.
MAPLE = [(0.0, 0.0), (0.42, 0.2), (0.2, 0.36), (0.52, 0.62), (0.17, 0.64), (0.0, 1.0),
         (-0.17, 0.64), (-0.52, 0.62), (-0.2, 0.36), (-0.42, 0.2)]
# Hoja sencilla de tres puntas, para matas vistas de lejos.
TREFOIL = [(0.0, 0.0), (0.45, 0.3), (0.2, 0.5), (0.0, 1.0), (-0.2, 0.5), (-0.45, 0.3)]


def leaf(p, at, normal, tip, size, mat, outline=MAPLE, normal_center=None, normal_up=0.0, cup=0.0):
    """Una hoja plana: `at` es su centro, `normal` hacia dónde mira y `tip` hacia dónde apunta la punta.
    Una sola cara: los materiales de hoja se dibujan por los dos lados."""
    normal = Vector(normal).normalized()
    tip = Vector(tip)
    tip = tip - normal * tip.dot(normal)
    tip = tip.normalized() if tip.length > 1e-6 else normal.orthogonal().normalized()
    side = normal.cross(tip)
    at = Vector(at)
    points = [tuple(at + side * (u * size) + tip * ((v - 0.45) * size) + normal * (cup * size * (abs(u) + abs(v - 0.45))))
              for (u, v) in outline]
    points.append(tuple(at + tip * (0.0 * size)))
    n = len(outline)
    p.mesh(points, [[n, i, (i + 1) % n] for i in range(n)], mat, normal_center=normal_center, normal_up=normal_up,
           recalc=False)


def leaf_clump(p, center, radius, main, light=None, seed=0, leaves=60, leaf_size=0.4, squash=0.72, low=-0.5,
               core=True, core_mat=None, outline=MAPLE, light_share=0.55, normal_up=0.3):
    """Mata de hojas: bola achatada (`squash` = alto/ancho) del color `core_mat` (por defecto `main`) cubierta de
    `leaves` hojas del material `main`; las de arriba, a veces del material `light` (más claro).
    `low` (−1…1) es hasta dónde bajan las hojas por debajo del ecuador."""
    c = Vector(center)
    if core:
        p.blob(center, radius * 0.8, core_mat or main, scale=(1.0, squash, 1.0), seed=seed, jitter=0.2,
               subdivisions=1, freq=2.0)
    down = Vector((0.0, -1.0, 0.0))
    for i in range(leaves):
        t = (i + 0.5) / leaves
        y = 1.0 - t * (1.0 - low)
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + seed * 1.7
        n = Vector((r * math.cos(a), y, r * math.sin(a)))
        k = 0.86 + 0.24 * rand(seed, i)
        at = c + Vector((n.x * radius, n.y * radius * squash, n.z * radius)) * k
        # La hoja mira hacia fuera y su punta cae por la superficie, con un giro al azar.
        tip = down - n * down.dot(n)
        tip = tip.normalized() if tip.length > 0.15 else Vector((math.cos(a), 0.0, math.sin(a)))
        turn = math.radians((rand(seed + 3, i) - 0.5) * 170.0)
        side = n.cross(tip)
        tip = tip * math.cos(turn) + side * math.sin(turn)
        lift = math.radians(8.0 + 26.0 * rand(seed + 5, i))
        facing = (n * math.cos(lift) - tip * math.sin(lift)).normalized()
        size = leaf_size * (0.8 + 0.45 * rand(seed + 7, i))
        mat = light if (light and n.y > 0.15 and rand(seed + 11, i) < light_share) else main
        leaf(p, at, facing, tip, size, mat, outline=outline, normal_center=center, normal_up=normal_up)


# ---------------------------------------------------------------- exportación y vista previa


def _apply_soft_normals(mesh):
    """Pasa las normales «de bola» guardadas por vértice a normales personalizadas de la malla."""
    has = mesh.attributes.get("has_nrm")
    nrm = mesh.attributes.get("nrm")
    if has is not None and nrm is not None and any(d.value for d in has.data):
        flags = [d.value for d in has.data]
        soft = [tuple(d.vector) for d in nrm.data]
        corner = [tuple(c.vector) for c in mesh.corner_normals]
        mesh.normals_split_custom_set([soft[l.vertex_index] if flags[l.vertex_index] else corner[l.index] for l in mesh.loops])
    for name in ("nrm", "has_nrm"):
        layer = mesh.attributes.get(name)
        if layer is not None:
            mesh.attributes.remove(layer)


# Vistas previas: giro de la cámara desde el sur hacia el oeste y elevación, en grados.
VIEWS = {"sur": (0, 35), "iso": (45, 35), "bajo": (20, 12), "este": (-45, 30), "cenital": (0, 80), "norte": (180, 30)}


def export(blend_path, fbx_path, preview_path=None, only=None, collection_name="Kit", view="sur", background=(0.33, 0.27, 0.2),
           resolution=(1800, 1100)):
    """Guarda el .blend, exporta el FBX (un objeto por pieza) y, si se pide, renderiza una vista previa.

    view: "sur" = la cámara del juego en el jardín (desde −z, 35° de elevación); "iso" = desde el suroeste;
    "bajo" = casi a ras de suelo; "este" = desde el sureste; "cenital" = desde arriba; "norte" = por detrás.
    `only` = nombres o prefijos de las piezas que salen en la vista, en fila; un prefijo acabado en «=»
    monta juntas todas las piezas que empiezan así (un edificio con sus vidrios)."""
    materials = {}
    for name, color in MATERIALS.items():
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color[:3], 1.0)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.9
        materials[name] = mat

    collection = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(collection)
    stats = []
    column, row_depth, cursor_x, cursor_y = 0, 0.0, 0.0, 0.0
    for p in pieces:
        mesh = bpy.data.meshes.new(p.name)
        p.bm.to_mesh(mesh)
        p.bm.free()
        for name in p.mats:
            mesh.materials.append(materials[name])
        _apply_soft_normals(mesh)
        obj = bpy.data.objects.new(p.name, mesh)
        collection.objects.link(obj)
        # Rejilla solo para ver el kit en Blender; Unity usa las mallas y no estas posiciones.
        xs = [v.co.x for v in mesh.vertices] or [0.0]
        ys = [v.co.y for v in mesh.vertices] or [0.0]
        size, depth = max(xs) - min(xs), max(ys) - min(ys)
        obj.location = (cursor_x + size / 2, cursor_y, 0)
        cursor_x += size + 1.5
        row_depth = max(row_depth, depth)
        column += 1
        if column == 6:
            column, cursor_x, cursor_y = 0, 0.0, cursor_y - row_depth - 2.5
            row_depth = 0.0
        stats.append((p.name, sum(len(f.vertices) - 2 for f in mesh.polygons)))

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=False,
        object_types={"MESH"},
        mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        bake_anim=False,
    )
    for name, tris in stats:
        print(f"[kit] {name}: {tris} triángulos")
    print(f"[kit] total: {sum(s[1] for s in stats)} triángulos en {len(stats)} piezas")

    if not preview_path:
        return
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    # Colores tal cual, sin la curva de película.
    scene.view_settings.view_transform = "Standard"
    shading = scene.display.shading
    shading.light = "STUDIO"
    try:
        shading.studio_light = "paint.sl"
    except TypeError:
        pass
    shading.color_type = "MATERIAL"
    shading.show_object_outline = True
    shading.show_cavity = True
    shading.cavity_type = "WORLD"
    shading.show_shadows = True
    shading.shadow_intensity = 0.35
    scene.render.resolution_x, scene.render.resolution_y = resolution
    cam_data = bpy.data.cameras.new("Vista")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("Vista", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    assembled = [n[:-1] for n in (only or []) if n.endswith("=")]
    prefixes = tuple(n.rstrip("=") for n in (only or []))
    shown = [o for o in collection.objects if only is None or o.name.startswith(prefixes)]
    for o in collection.objects:
        o.hide_render = o not in shown
    world = bpy.data.worlds.new("Fondo")
    world.color = background
    scene.world = world
    azimuth, elevation = VIEWS[view]
    azimuth, elevation = math.radians(azimuth), math.radians(elevation)
    cam.rotation_euler = (math.radians(90) - elevation, 0, math.radians(180) - azimuth)
    bpy.context.view_layer.update()
    rotation = cam.matrix_world.to_3x3()
    right, up, back = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0)), rotation @ Vector((0, 0, 1))
    if only:
        # Las piezas pedidas, en fila de lado a lado de la imagen; las de un prefijo acabado en «=» van montadas
        # en el mismo sitio (un edificio con sus vidrios). El .blend y el FBX ya están guardados.
        flat = Vector((right.x, right.y, 0.0)).normalized()
        cursor, groups = 0.0, {}
        for o in shown:
            base = next((n for n in assembled if o.name.startswith(n)), o.name)
            if base not in groups:
                members = [m for m in shown if m.name.startswith(base)] if base in assembled else [o]
                radius = max((max(abs(v.co.x), abs(v.co.y)) for m in members for v in m.data.vertices), default=0.5)
                cursor += radius
                groups[base] = flat * cursor
                cursor += radius + 0.5
            o.location = groups[base]
        bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in shown for c in o.bound_box]
    center = sum(corners, Vector()) / max(len(corners), 1)
    us = [(c - center).dot(right) for c in corners]
    vs = [(c - center).dot(up) for c in corners]
    cam.location = center + right * ((min(us) + max(us)) / 2) + up * ((min(vs) + max(vs)) / 2) + back * 150
    aspect = resolution[0] / resolution[1]
    cam_data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * aspect, 0.5) * 1.08
    cam_data.clip_end = 500
    scene.render.filepath = preview_path
    bpy.ops.render.render(write_still=True)


def finish(collection_name="Kit", view="sur"):
    """Final de un kit: lee la línea de órdenes y exporta.
    blender --background --factory-startup --python <kit>.py -- <salida.blend> <salida.fbx> [vista.png [prefijos [vista]]]
    `prefijos`: nombres o prefijos de pieza separados por comas (solo esas salen en la vista, en fila);
    `vista`: "sur" (cámara del juego en el jardín) o "iso" (desde el suroeste)."""
    if len(argv) < 2:
        raise SystemExit("Uso: ... -- <salida.blend> <salida.fbx> [vista.png [prefijos [sur|iso]]]")
    preview = argv[2] if len(argv) > 2 and argv[2] not in ("", "-") else None
    only = [n for n in argv[3].split(",") if n] if len(argv) > 3 and argv[3] not in ("", "-") else None
    export(argv[0], argv[1], preview, only=only, collection_name=collection_name, view=argv[4] if len(argv) > 4 else view)
