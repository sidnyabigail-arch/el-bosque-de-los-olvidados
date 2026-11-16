"""Kit de piezas de Valdara (El bosque de los olvidados, H8).

Ejecutar sin interfaz:
    ~/blender/blender --background --factory-startup --python Art/scripts/valdara_kit.py -- <salida.blend> <salida.fbx> [vista.png [prefijos]]

Con «prefijos» (separados por comas) la vista previa solo muestra las piezas cuyo nombre empieza así.

Assets 3D normales para el estilo pixel art por render: formas simples y legibles a escala del gato
(§14.1), sin UV (el shader ElBosque/Dibujo proyecta las texturas de 32×32) y con un material por
superficie. Los nombres de material son claves ASCII; Unity las traduce a sus materiales y colores
(Editor/SandboxBuilder.Kit.cs), así que los colores de aquí solo sirven para la vista previa.

Las piezas se escriben en coordenadas de Unity (x este, y arriba, z norte) y se convierten al
exportar. Cada pieza tiene su origen en su punto de apoyo; las casas se parten en «Fachada» (muros
sur y oeste, tejado y chimenea) y «Trasera» (muros norte y este) para la ocultación por grupos de ISO.
Los conceptos de Art/Regions son guía de línea gráfica, no algo a copiar.
"""

import math
import sys

import bmesh
import bpy
from mathutils import Vector, noise

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND_PATH = argv[0] if len(argv) > 0 else "valdara_kit.blend"
FBX_PATH = argv[1] if len(argv) > 1 else "Valdara_Kit.fbx"
PREVIEW_PATH = argv[2] if len(argv) > 2 else None
PREVIEW_ONLY = tuple(argv[3].split(",")) if len(argv) > 3 else None

bpy.ops.wm.read_factory_settings(use_empty=True)

# Colores solo para la vista previa (los de juego están en SandboxBuilder.Kit.cs).
MATERIALS = {
    "Enlucido": (0.86, 0.79, 0.64), "Viga": (0.30, 0.20, 0.13), "Zocalo": (0.55, 0.53, 0.50),
    "Tejado": (0.42, 0.20, 0.18), "TejadoPip": (0.30, 0.35, 0.42), "MaderaPip": (0.62, 0.45, 0.30),
    "Ventana": (0.62, 0.46, 0.26), "Piedra": (0.55, 0.55, 0.58), "PiedraBlanca": (0.86, 0.85, 0.80),
    "PiedraMolino": (0.62, 0.58, 0.50), "MaderaCalida": (0.55, 0.36, 0.22), "Puerta": (0.36, 0.22, 0.13),
    "Hierro": (0.30, 0.30, 0.33), "LuzMiel": (1.0, 0.78, 0.40), "Corteza": (0.35, 0.25, 0.18),
    "Copa": (0.29, 0.44, 0.24), "CopaClara": (0.40, 0.52, 0.25), "Seto": (0.22, 0.36, 0.20),
    "Roca": (0.52, 0.51, 0.48), "FlorVioleta": (0.62, 0.38, 0.84), "FlorBlanca": (0.93, 0.91, 0.86),
    "Mata": (0.38, 0.52, 0.27), "Valla": (0.50, 0.37, 0.24), "Agua": (0.24, 0.45, 0.60),
    "Barro": (0.68, 0.36, 0.22), "Cuerda": (0.62, 0.52, 0.36), "TierraOscura": (0.25, 0.20, 0.15),
    # Aldea (kit v2).
    "Estandarte": (0.47, 0.14, 0.20), "Bronce": (0.75, 0.58, 0.28), "Cobre": (0.72, 0.43, 0.27),
    "Musgo": (0.38, 0.48, 0.22), "Calabaza": (0.88, 0.50, 0.16), "FlorRosa": (0.93, 0.62, 0.72),
    "FlorAmarilla": (0.95, 0.80, 0.32), "ToldoVioleta": (0.55, 0.38, 0.70), "Lona": (0.90, 0.84, 0.68),
    "PinturaVerde": (0.33, 0.44, 0.33), "Nenufar": (0.33, 0.52, 0.30), "Junco": (0.50, 0.52, 0.27),
    "Caja": (0.60, 0.44, 0.27), "MaderaNueva": (0.72, 0.52, 0.32), "RaizBlanca": (0.92, 0.92, 0.88),
    "Losas": (0.62, 0.60, 0.55), "Papel": (0.92, 0.86, 0.70), "CortezaArbol": (0.42, 0.28, 0.17), "CortezaBlanca": (0.88, 0.87, 0.90), "CopaBlanca": (0.95, 0.94, 0.97),
}


def U(x, y, z):
    """Unity (x este, y arriba, z norte) → Blender; el exportador FBX lo devuelve a Unity."""
    return Vector((-x, -z, y))


class Piece:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.stack = [(0.0, 0.0, 0.0, 0)]

    def push(self, dx=0.0, dy=0.0, dz=0.0, quarter=0):
        """Desplaza (y gira en cuartos de vuelta, como el yaw de Unity) lo que se añada hasta `pop`."""
        x, y, z = self.T((dx, dy, dz))
        self.stack.append((x, y, z, (self.stack[-1][3] + quarter) % 4))

    def pop(self):
        self.stack.pop()

    def T(self, point):
        ox, oy, oz, quarter = self.stack[-1]
        x, y, z = point
        for _ in range(quarter):
            x, z = z, -x
        return (x + ox, y + oy, z + oz)

    def slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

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

    def frustum(self, base, axis, r0, r1, length, segments, mat, phase=0.0):
        axis = Vector(axis).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        base = Vector(base)
        points = []
        for i in range(segments):
            a = phase + 2 * math.pi * i / segments
            d = u * math.cos(a) + v * math.sin(a)
            points.append(base + d * r0)
            points.append(base + axis * length + d * r1)
        self.hull([tuple(p) for p in points], mat)

    def blob(self, center, radius, mat, scale=(1, 1, 1), seed=0, jitter=0.1, subdivisions=2, smooth=True, freq=1.6):
        """Bola irregular (copas, matorrales, rocas)."""
        result = bmesh.ops.create_icosphere(self.bm, subdivisions=subdivisions, radius=1.0)
        verts = result["verts"]
        offset = Vector((seed * 7.13, seed * 3.71, seed * 1.93))
        for vert in verts:
            d = vert.co.normalized()
            k = 1.0 + jitter * noise.noise(d * freq + offset)
            p = Vector((d.x * scale[0], d.y * scale[1], d.z * scale[2])) * radius * k + Vector(center)
            vert.co = U(*self.T(tuple(p)))
        faces = list({f for vert in verts for f in vert.link_faces})
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        index = self.slot(mat)
        for f in faces:
            f.material_index = index
            f.smooth = smooth


class Face:
    """Cara exterior de un muro: u recorre el muro, y es la altura y d sale hacia fuera."""

    def __init__(self, piece, axis, sign, plane):
        self.p, self.axis, self.sign, self.plane = piece, axis, sign, plane

    def at(self, u, y, d):
        w = self.plane + self.sign * d
        return (u, y, w) if self.axis == "z" else (w, y, u)

    def block(self, u0, u1, y0, y1, d0, d1, mat):
        self.p.hull([self.at(u, y, d) for u in (u0, u1) for y in (y0, y1) for d in (d0, d1)], mat)

    def beam(self, u0, u1, y0, y1, mat="Viga"):
        self.block(u0, u1, y0, y1, -0.01, 0.035, mat)

    def strut(self, a, b, width, mat="Viga", d0=-0.01, d1=0.035):
        du, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(du, dy)
        pu, py = -dy / n * width / 2, du / n * width / 2
        pts = []
        for (u, y) in (a, b):
            for s in (-1, 1):
                for d in (d0, d1):
                    pts.append(self.at(u + s * pu, y + s * py, d))
        self.p.hull(pts, mat)

    def window(self, u, y, w, h, glass="Ventana", frame="Viga", sill=True, mullion=True):
        f = 0.06
        self.block(u - w / 2, u + w / 2, y - h / 2, y + h / 2, -0.01, 0.015, glass)
        self.block(u - w / 2 - f, u - w / 2, y - h / 2 - f, y + h / 2 + f, -0.01, 0.05, frame)
        self.block(u + w / 2, u + w / 2 + f, y - h / 2 - f, y + h / 2 + f, -0.01, 0.05, frame)
        self.block(u - w / 2, u + w / 2, y + h / 2, y + h / 2 + f, -0.01, 0.05, frame)
        self.block(u - w / 2, u + w / 2, y - h / 2 - f, y - h / 2, -0.01, 0.05, frame)
        if mullion:
            self.block(u - 0.022, u + 0.022, y - h / 2, y + h / 2, -0.01, 0.03, frame)
            self.block(u - w / 2, u + w / 2, y - 0.022, y + 0.022, -0.01, 0.03, frame)
        if sill:
            self.block(u - w / 2 - 0.1, u + w / 2 + 0.1, y - h / 2 - f - 0.05, y - h / 2 - f, -0.01, 0.1, frame)


pieces = []


def piece(name):
    p = Piece(name)
    pieces.append(p)
    return p


# ---------------------------------------------------------------- tejados

def gable_roof(p, axis, a0, a1, half, h, rise, eave, overhang, thick, mat, trim):
    """Tejado a dos aguas con la cumbrera a lo largo de `axis` (de a0 a a1) y los aleros a ±half."""
    def m(a, y, c):
        return (a, y, c) if axis == "x" else (c, y, a)

    slope = math.atan2(rise, half)
    ye = h - eave * rise / half
    yr = h + rise
    ends = (a0 - overhang, a1 + overhang)
    for s in (-1, 1):
        n = (math.cos(slope), s * math.sin(slope))
        bottom = [(a, ye, s * (half + eave)) for a in ends] + [(a, yr, 0.0) for a in ends]
        top = [(a, y + n[0] * thick, c + n[1] * thick) for (a, y, c) in bottom]
        p.hull([m(*q) for q in bottom + top], mat)
        # Tablas de remate en los extremos (el borde oscuro de los conceptos).
        for a, out in ((ends[0], -1), (ends[1], 1)):
            line = [(ye + n[0] * thick / 2, s * (half + eave) + n[1] * thick / 2), (yr + n[0] * thick / 2, n[1] * thick / 2)]
            pts = []
            for (y, c) in line:
                for k in (-0.11, 0.11):
                    for aa in (a, a + out * 0.05):
                        pts.append(m(aa, y + n[0] * k, c + n[1] * k))
            p.hull(pts, trim)
    yt = yr + thick / math.cos(slope)
    p.hull([m(a, y, c) for a in (ends[0] - 0.03, ends[1] + 0.03) for y in (yt - 0.12, yt + 0.05) for c in (-0.13, 0.13)], mat)


def gable_end(p, axis, a_out, a_in, half, h, rise, mat):
    def m(a, y, c):
        return (a, y, c) if axis == "x" else (c, y, a)
    p.hull([m(a, y, c) for a in (a_out, a_in) for (y, c) in ((h, -half), (h, half), (h + rise, 0.0))], mat)


def chimney(p, x, z, y0, y1, size=0.44):
    p.box(x - size / 2, x + size / 2, y0, y1, z - size / 2, z + size / 2, "Piedra")
    p.box(x - size / 2 - 0.06, x + size / 2 + 0.06, y1, y1 + 0.08, z - size / 2 - 0.06, z + size / 2 + 0.06, "Zocalo")


# ---------------------------------------------------------------- casas

def house(prefix, w, d, h, t, rise, wall, roof, timbered, chimney_at, flower_boxes=False):
    """Casa de entramado con la huella de BuildHouse: muros de grosor t centrados en ±w/2 y ±d/2,
    puerta de 0,8 × 1,25 m en el muro sur (−z), tejado a dos aguas con la cumbrera de este a oeste."""
    front, back = piece(prefix + "_Fachada"), piece(prefix + "_Trasera")
    xw, xe, zs, zn = -w / 2 - t / 2, w / 2 + t / 2, -d / 2 - t / 2, d / 2 + t / 2
    dw, dh = 0.4, 1.25
    plinth, bw = 0.3, 0.13
    low = (plinth + 0.1, dh)            # franja baja (ventanas a la altura del gato)
    win_y, win_w, win_h = (low[0] + low[1]) / 2 + 0.02, 0.6, 0.48

    # Muros.
    front.box(xw, -dw, 0, h, zs, zs + t, wall)
    front.box(dw, xe, 0, h, zs, zs + t, wall)
    front.box(-dw, dw, dh, h, zs, zs + t, wall)
    front.box(xw, xw + t, 0, h, zs + t, zn - t, wall)
    back.box(xw, xe, 0, h, zn - t, zn, wall)
    back.box(xe - t, xe, 0, h, zs + t, zn - t, wall)
    gable_end(front, "x", xw, xw + t, zn, h, rise, wall)
    gable_end(back, "x", xe, xe - t, zn, h, rise, wall)

    # Zócalo de piedra y umbral.
    front.box(xw - 0.04, -dw, 0, plinth, zs - 0.04, zs + t, "Zocalo")
    front.box(dw, xe + 0.04, 0, plinth, zs - 0.04, zs + t, "Zocalo")
    front.box(xw - 0.04, xw + t, 0, plinth, zs + t, zn, "Zocalo")
    front.box(-dw, dw, 0, 0.03, zs - 0.08, zs + t, "Zocalo")
    back.box(xw - 0.04, xe + 0.04, 0, plinth, zn - t, zn + 0.04, "Zocalo")
    back.box(xe - t, xe + 0.04, 0, plinth, zs + t, zn - t, "Zocalo")

    S, W = Face(front, "z", -1, zs), Face(front, "x", -1, xw)
    N, E = Face(back, "z", 1, zn), Face(back, "x", 1, xe)

    def frame(face, u0, u1, door, windows, braces, studs):
        """Entramado de una cara: esquinas, solera, carrera y, con entramado completo, riostras."""
        face.beam(u0 - 0.035, u0 + bw, plinth, h)
        face.beam(u1 - bw, u1 + 0.035, plinth, h)
        face.beam(u0 - 0.035, u1 + 0.035, h - bw, h)
        if door:
            face.beam(-dw - bw, -dw, 0, h)
            face.beam(dw, dw + bw, 0, h)
            face.beam(-dw - bw, dw + bw, dh, dh + bw)
        if timbered:
            face.beam(u0 + bw, u1 - bw, plinth, plinth + 0.1)
            face.beam(u0 + bw, u1 - bw, dh, dh + bw)
            for (a, b) in braces:
                face.strut(a, b, 0.11)
            for u in studs:
                face.beam(u - bw / 2, u + bw / 2, dh + bw, h - bw)
        for u in windows:
            face.window(u, win_y, win_w, win_h)

    left_c, right_c = (xw + bw - dw - bw) / 2, (dw + bw + xe - bw) / 2
    frame(S, xw, xe, True, [left_c] + ([right_c] if not timbered else []),
          [((dw + bw, low[0]), (xe - bw, dh))], [left_c, right_c])
    frame(W, zs, zn, False, [0.0], [((zs + bw, low[0]), (-0.45, dh)), ((zn - bw, low[0]), (0.45, dh))], [-d / 4, d / 4])
    frame(N, xw, xe, False, [-w / 4, w / 4], [], [-w / 4, w / 4])
    frame(E, zs, zn, False, [0.0], [((zs + bw, low[0]), (-0.45, dh)), ((zn - bw, low[0]), (0.45, dh))], [-d / 4, d / 4])

    # Hastiales: ventanuco y pendolón.
    for face in (W, E):
        gy = h + rise * 0.36
        face.window(0.0, gy, 0.3, 0.3, sill=False)
        face.beam(-bw / 2, bw / 2, gy + 0.21, h + rise - 0.12)
        face.beam(-zn + 0.05, zn - 0.05, h - 0.02, h + 0.1)

    if flower_boxes:
        for u in [left_c, right_c]:
            S.block(u - 0.36, u + 0.36, win_y - win_h / 2 - 0.3, win_y - win_h / 2 - 0.12, -0.01, 0.2, wall)
            for i in range(6):
                fu = u - 0.28 + i * 0.112
                S.p.blob(S.at(fu, win_y - win_h / 2 - 0.08, 0.1 + (i % 2) * 0.04), 0.06, "Seto", seed=i, subdivisions=1)
                S.p.blob(S.at(fu + 0.03, win_y - win_h / 2 - 0.02 + (i % 3) * 0.03, 0.12), 0.045,
                         "FlorVioleta" if i % 3 else "FlorBlanca", seed=i + 9, subdivisions=1, smooth=False)

    gable_roof(front, "x", xw, xe, zn, h, rise, 0.3, 0.25, 0.14, roof, "Viga")
    cx, cz = chimney_at
    chimney(front, cx, cz, h + rise * 0.3, h + rise + 0.5)


# Cabaña de Brumo (y la casa del sandbox): 4,5 × 3,5 m, muros de 2,2 m.
house("Casa", 4.5, 3.5, 2.2, 0.2, 1.55, "Enlucido", "Tejado", True, (1.2, 0.75))
# Casa de Pip: 3,2 × 2,8 m, muros de 1,8 m, tablas claras y tejado de pizarra.
house("CasaPip", 3.2, 2.8, 1.8, 0.18, 1.3, "MaderaPip", "TejadoPip", False, (0.85, 0.6), flower_boxes=True)


# ---------------------------------------------------------------- molino

def mill_roof():
    """Tejado, hastiales entramados y torre del molino (el grupo «Tejado y torre»).
    Muros de piedra (en Unity): x ±4,05, z −0,125 … 14,125, 3,2 m de alto."""
    p = piece("Molino_Tejado")
    h, rise, half = 3.2, 3.0, 4.05
    z0, z1 = -0.125, 14.125
    gable_roof(p, "z", z0, z1, half, h, rise, 0.35, 0.3, 0.18, "Tejado", "Viga")
    gable_end(p, "z", z0, z0 + 0.25, half, h, rise, "Enlucido")
    gable_end(p, "z", z1, z1 - 0.25, half, h, rise, "Enlucido")
    for face in (Face(p, "z", -1, z0), Face(p, "z", 1, z1)):
        face.beam(-half, half, h - 0.02, h + 0.16)
        face.window(0.0, h + 1.05, 0.55, 0.7)
        face.beam(-0.07, 0.07, h + 1.48, h + rise - 0.15)
        face.strut((-half + 0.4, h + 0.16), (-0.6, h + 1.3), 0.12)
        face.strut((half - 0.4, h + 0.16), (0.6, h + 1.3), 0.12)

    # Torre: referencia alta hacia el norte (§9.5).
    tx0, tx1, tz0, tz1 = -1.6, 1.6, 8.9, 12.1
    top = h + rise + 1.5
    p.box(tx0, tx1, h + 0.8, top, tz0, tz1, "PiedraMolino")
    p.box(tx0 - 0.08, tx1 + 0.08, top - 0.12, top + 0.06, tz0 - 0.08, tz1 + 0.08, "Viga")
    for face, u in ((Face(p, "z", -1, tz0), 0.0), (Face(p, "x", -1, tx0), 10.5), (Face(p, "z", 1, tz1), 0.0), (Face(p, "x", 1, tx1), 10.5)):
        face.window(u, top - 0.75, 0.42, 0.6, sill=False)
    apex = top + 2.1
    p.hull([(x, top + 0.06, z) for x in (tx0 - 0.3, tx1 + 0.3) for z in (tz0 - 0.3, tz1 + 0.3)] + [(0.0, apex, 10.5)], "Tejado")
    p.box(-0.04, 0.04, apex - 0.2, apex + 0.4, 10.46, 10.54, "Hierro")


def mill_wheel():
    """Rueda de 3,2 m de diámetro con el eje en x (Spinner la gira en x). El muro queda en +x."""
    p = piece("Molino_Rueda")
    R, r_in = 1.58, 1.42
    for xr in (-0.22, 0.22):
        n = 16
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            pts = []
            for a in (a0, a1):
                for r in (r_in, R):
                    for x in (xr - 0.045, xr + 0.045):
                        pts.append((x, r * math.sin(a), r * math.cos(a)))
            p.hull(pts, "Puerta")
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            d, t = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
            pts = []
            for r in (0.16, r_in + 0.02):
                for s in (-0.045, 0.045):
                    for x in (xr - 0.035, xr + 0.035):
                        pts.append((x, d[0] * r + t[0] * s, d[1] * r + t[1] * s))
            p.hull(pts, "MaderaCalida")
    for i in range(12):
        a = 2 * math.pi * i / 12
        d, t = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        pts = []
        for r in (1.3, 1.84):
            for s in (-0.035, 0.035):
                for x in (-0.27, 0.27):
                    pts.append((x, d[0] * r + t[0] * s, d[1] * r + t[1] * s))
        p.hull(pts, "MaderaCalida")
    p.frustum((-0.3, 0, 0), (1, 0, 0), 0.2, 0.2, 0.6, 10, "Hierro")
    p.frustum((0.3, 0, 0), (1, 0, 0), 0.08, 0.08, 0.3, 8, "Hierro")


mill_wheel()


# ---------------------------------------------------------------- plaza y aldea

def well():
    """Pozo de la plaza: soporte de la aldea. La piedra del ancla (Unity) flota a 1,15 m bajo el tejadillo."""
    p = piece("Pozo")
    n, r0, r1, hh = 14, 0.6, 0.82, 0.62
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p.hull([(r * math.cos(a), y, r * math.sin(a)) for a in (a0, a1) for r in (r0, r1) for y in (0.0, hh)], "Piedra")
        p.hull([(r * math.cos(a), y, r * math.sin(a)) for a in (a0, a1) for r in (r0 - 0.04, r1 + 0.04) for y in (hh, hh + 0.08)], "PiedraBlanca")
    p.frustum((0, 0.05, 0), (0, 1, 0), r0 + 0.01, r0 + 0.01, 0.3, n, "Agua", phase=math.pi / n)
    for x in (-0.71, 0.71):
        p.box(x - 0.06, x + 0.06, hh, 2.05, -0.06, 0.06, "MaderaCalida")
    p.box(-0.86, 0.86, 1.92, 2.04, -0.07, 0.07, "MaderaCalida")
    p.box(-0.015, 0.015, 1.34, 1.92, -0.015, 0.015, "Cuerda")
    gable_roof(p, "x", -0.8, 0.8, 0.5, 2.06, 0.38, 0.12, 0.12, 0.07, "Tejado", "Viga")


def lamppost():
    """Farol de la aldea: la luz de Unity está a 1,7 m, dentro del cristal."""
    p = piece("Farol")
    p.box(-0.14, 0.14, 0, 0.12, -0.14, 0.14, "Piedra")
    p.box(-0.045, 0.045, 0.12, 1.55, -0.045, 0.045, "Hierro")
    p.box(-0.12, 0.12, 1.52, 1.56, -0.12, 0.12, "Hierro")
    p.box(-0.085, 0.085, 1.56, 1.8, -0.085, 0.085, "LuzMiel")
    for x in (-0.095, 0.095):
        for z in (-0.095, 0.095):
            p.box(x - 0.018, x + 0.018, 1.56, 1.8, z - 0.018, z + 0.018, "Hierro")
    p.hull([(x, 1.8, z) for x in (-0.15, 0.15) for z in (-0.15, 0.15)] + [(0.0, 1.95, 0.0)], "Hierro")
    p.box(-0.025, 0.025, 1.93, 2.0, -0.025, 0.025, "Hierro")


def fence():
    """Tramo de valla de 2 m a lo largo de x, como la de la referencia: postes con remate y dos travesaños."""
    p = piece("Valla")
    for x in (-0.95, 0.95):
        p.frustum((x, 0.0, -0.02), (0, 1, 0), 0.07, 0.065, 0.74, 8, "Valla", phase=0.4)
        p.blob((x, 0.76, -0.02), 0.08, "Valla", scale=(1, 0.8, 1), seed=int(x * 10), subdivisions=1, jitter=0.0)
    for y in (0.3, 0.58):
        p.hull([(xx, y + dy, z) for xx in (-1.05, 1.05) for dy in (0.0, 0.1) for z in (-0.11, -0.05)], "Valla")


def barrel():
    p = piece("Barril")
    p.frustum((0, 0, 0), (0, 1, 0), 0.22, 0.27, 0.33, 12, "MaderaCalida")
    p.frustum((0, 0.33, 0), (0, 1, 0), 0.27, 0.22, 0.33, 12, "MaderaCalida")
    for y, r in ((0.08, 0.247), (0.53, 0.25)):
        p.frustum((0, y, 0), (0, 1, 0), r, r, 0.05, 12, "Hierro")


def bench():
    p = piece("Banco")
    p.box(-0.55, 0.55, 0.36, 0.42, -0.16, 0.16, "MaderaCalida")
    for x in (-0.42, 0.42):
        p.box(x - 0.04, x + 0.04, 0.0, 0.36, -0.13, 0.13, "MaderaCalida")


def pot():
    p = piece("Maceta")
    p.frustum((0, 0, 0), (0, 1, 0), 0.12, 0.16, 0.22, 10, "Barro")
    p.frustum((0, 0.2, 0), (0, 1, 0), 0.14, 0.14, 0.01, 10, "TierraOscura")
    for i in range(4):
        a = i * 1.7
        p.blob((0.07 * math.cos(a), 0.27, 0.07 * math.sin(a)), 0.08, "Seto", seed=i, subdivisions=1)
    for i in range(5):
        a = i * 1.26 + 0.4
        p.blob((0.08 * math.cos(a), 0.34 + (i % 2) * 0.04, 0.08 * math.sin(a)), 0.05, "FlorVioleta", seed=i + 4, subdivisions=1, smooth=False)


well()
lamppost()
fence()
barrel()
bench()
pot()


# ---------------------------------------------------------------- vegetación y rocas

def tree(name, trunk_h, trunk_r, branches, crowns, seed):
    """Árbol de copa redonda hecha de bolas que se solapan (los bordes dibujan cada mata)."""
    p = piece(name)
    p.frustum((0, 0, 0), (0, 1, 0), trunk_r, trunk_r * 0.62, trunk_h, 8, "Corteza", phase=0.2)
    for i in range(5):
        a = seed + i * 2 * math.pi / 5
        c, s = math.cos(a), math.sin(a)
        tc, ts = -s, c
        p.hull([(c * trunk_r * 0.8 + tc * 0.09, 0.0, s * trunk_r * 0.8 + ts * 0.09),
                (c * trunk_r * 0.8 - tc * 0.09, 0.0, s * trunk_r * 0.8 - ts * 0.09),
                (c * trunk_r * 0.7, 0.42, s * trunk_r * 0.7),
                (c * (trunk_r + 0.36), -0.04, s * (trunk_r + 0.36)),
                (c * (trunk_r + 0.3) + tc * 0.05, 0.03, s * (trunk_r + 0.3) + ts * 0.05)], "Corteza")
    for (y, a, length, tilt) in branches:
        d = Vector((math.cos(a) * math.sin(tilt), math.cos(tilt), math.sin(a) * math.sin(tilt)))
        p.frustum((0, y, 0), d, trunk_r * 0.45, trunk_r * 0.22, length, 6, "Corteza")
    for i, (c, r, sy, mat) in enumerate(crowns):
        p.blob(c, r, mat, scale=(1, sy, 1), seed=seed * 10 + i, jitter=0.12, subdivisions=3)


def puffy_tree(name, trunk_h, trunk_r, center, rx, ry, puffs, puff_r, seed):
    """Árbol como los de la referencia (v5): tronco con raíces y ramas, y una copa de muchas matas redondas.
    Las de arriba son doradas (CopaClara) y las de abajo verdes (Copa); el sombreado en bandas las separa."""
    p = piece(name)
    p.frustum((0, 0, 0), (0, 1, 0), trunk_r, trunk_r * 0.6, trunk_h, 8, "Corteza", phase=0.2)
    for i in range(5):
        a = seed + i * 2 * math.pi / 5
        c, s_ = math.cos(a), math.sin(a)
        tc, ts = -s_, c
        p.hull([(c * trunk_r * 0.8 + tc * 0.1, 0.0, s_ * trunk_r * 0.8 + ts * 0.1),
                (c * trunk_r * 0.8 - tc * 0.1, 0.0, s_ * trunk_r * 0.8 - ts * 0.1),
                (c * trunk_r * 0.7, 0.45, s_ * trunk_r * 0.7),
                (c * (trunk_r + 0.42), -0.04, s_ * (trunk_r + 0.42)),
                (c * (trunk_r + 0.34) + tc * 0.05, 0.03, s_ * (trunk_r + 0.34) + ts * 0.05)], "Corteza")
    for i in range(3):
        a = seed * 1.7 + i * 2.1
        start = Vector((0.0, trunk_h * 0.75, 0.0))
        tip = Vector((math.cos(a) * rx * 0.45, center[1] - ry * 0.35, math.sin(a) * rx * 0.45))
        p.frustum(tuple(start), tuple(tip - start), trunk_r * 0.5, trunk_r * 0.25, (tip - start).length, 6, "Corteza")
    cx, cy, cz = center
    p.blob((cx, cy - ry * 0.1, cz), min(rx, ry) * 0.92, "Copa", scale=(rx / min(rx, ry), ry / min(rx, ry) * 0.9, rx / min(rx, ry)),
           seed=seed * 10, jitter=0.1, subdivisions=2)
    for i in range(puffs):
        t = (i + 0.5) / puffs
        y = 1.0 - 1.55 * t
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + seed
        wob = 0.85 + 0.3 * (0.5 + 0.5 * math.sin(i * 12.9898 + seed * 78.233))
        pos = (cx + math.cos(a) * r * rx, cy + y * ry, cz + math.sin(a) * r * rx)
        p.blob(pos, puff_r * wob, "CopaClara" if y > 0.12 else "Copa", scale=(1, 0.88, 1), seed=seed * 100 + i,
               jitter=0.1, subdivisions=2)


def leaf_cluster(p, c, size, seed, lobes=3):
    """Mata de hojas lobulada, como las de la referencia: lóbulos aplanados verde oscuro y el de arriba amarillo."""
    for k in range(lobes):
        a = seed * 1.3 + k * 2 * math.pi / lobes
        off = (math.cos(a) * size * 0.32, -0.08 * size, math.sin(a) * size * 0.32)
        p.blob((c[0] + off[0], c[1] + off[1], c[2] + off[2]), size * 0.5, "Copa", scale=(1, 0.58, 1), seed=seed * 7 + k,
               jitter=0.24, subdivisions=2, freq=2.2)
    p.blob((c[0], c[1] + size * 0.2, c[2]), size * 0.42, "CopaClara", scale=(1, 0.5, 1), seed=seed * 7 + 9, jitter=0.26,
           subdivisions=2, freq=2.4)


def branching_tree(name, trunk_h, trunk_r, spread, height, mains, seed):
    """Árbol de la referencia (v6): tronco grueso con raíces que se abre en ramas visibles; en cada punta, una mata
    lobulada (verde oscuro abajo, amarilla arriba). Entre las matas se ven las ramas, como en la imagen."""
    p = piece(name)
    p.frustum((0, 0, 0), (0, 1, 0), trunk_r, trunk_r * 0.72, trunk_h, 9, "CortezaArbol", phase=0.2)
    for i in range(5):
        a = seed + i * 2 * math.pi / 5
        c, s_ = math.cos(a), math.sin(a)
        tc, ts = -s_, c
        p.hull([(c * trunk_r * 0.8 + tc * 0.12, 0.0, s_ * trunk_r * 0.8 + ts * 0.12),
                (c * trunk_r * 0.8 - tc * 0.12, 0.0, s_ * trunk_r * 0.8 - ts * 0.12),
                (c * trunk_r * 0.7, 0.55, s_ * trunk_r * 0.7),
                (c * (trunk_r + 0.5), -0.04, s_ * (trunk_r + 0.5)),
                (c * (trunk_r + 0.4) + tc * 0.06, 0.03, s_ * (trunk_r + 0.4) + ts * 0.06)], "CortezaArbol")
    fork = Vector((0.0, trunk_h, 0.0))
    top_y = trunk_h + height
    for i in range(mains):
        a = seed * 0.9 + i * 2 * math.pi / mains
        lean = 0.55 + 0.1 * math.sin(i * 2.1 + seed)
        mid = Vector((math.cos(a) * spread * 0.45, trunk_h + height * lean, math.sin(a) * spread * 0.45))
        p.frustum(tuple(fork), tuple(mid - fork), trunk_r * 0.62, trunk_r * 0.38, (mid - fork).length, 7, "CortezaArbol")
        for j, (da, reach, rise) in enumerate(((-0.45, 1.0, 0.86), (0.4, 0.92, 0.95), (0.0, 0.62, 1.0))):
            if j == 2 and i % 2:
                continue
            tip = Vector((math.cos(a + da) * spread * reach, trunk_h + height * rise * (0.92 + 0.06 * math.sin(i + j)),
                          math.sin(a + da) * spread * reach))
            p.frustum(tuple(mid), tuple(tip - mid), trunk_r * 0.34, trunk_r * 0.14, (tip - mid).length, 5, "CortezaArbol")
            leaf_cluster(p, (tip.x, tip.y + 0.1, tip.z), spread * 0.62, seed * 31 + i * 5 + j)
    leaf_cluster(p, (0.0, top_y + 0.15, 0.0), spread * 0.7, seed * 31 + 99, lobes=4)


branching_tree("Arbol_A", 1.7, 0.3, 1.9, 2.3, 3, 1)
branching_tree("Arbol_B", 2.1, 0.26, 1.55, 2.6, 3, 2)
branching_tree("Arbol_C", 1.5, 0.34, 2.3, 2.0, 4, 3)


def bush():
    """Matorral de la referencia (v6): matas lobuladas verde oscuro con la parte de arriba amarilla y unas flores."""
    p = piece("Arbusto")
    for k in range(4):
        a = k * 2 * math.pi / 4 + 0.5
        p.blob((0.3 * math.cos(a), 0.24, 0.26 * math.sin(a)), 0.3, "Seto", scale=(1, 0.75, 1), seed=40 + k, jitter=0.24,
               subdivisions=2, freq=2.2)
    p.blob((0.0, 0.42, 0.0), 0.32, "Seto", scale=(1.1, 0.7, 1.1), seed=45, jitter=0.24, subdivisions=2, freq=2.2)
    p.blob((-0.05, 0.62, 0.04), 0.26, "CopaClara", scale=(1, 0.5, 1), seed=47, jitter=0.26, subdivisions=2, freq=2.4)
    p.blob((0.28, 0.52, -0.12), 0.16, "CopaClara", scale=(1, 0.5, 1), seed=48, jitter=0.26, subdivisions=2, freq=2.4)
    for i in range(5):
        a = i * 2.4 + 0.7
        p.blob((0.32 * math.cos(a), 0.4 + 0.05 * (i % 2), 0.3 * math.sin(a)), 0.05, "FlorVioleta" if i % 2 else "FlorBlanca",
               seed=50 + i, subdivisions=1, smooth=False, jitter=0.0)


def flowers(name, mat, seed):
    p = piece(name)
    for i in range(4):
        a = seed + i * 1.6
        p.blob((0.12 * math.cos(a), 0.05, 0.12 * math.sin(a)), 0.13, "Seto", scale=(1, 0.45, 1), seed=seed + i, subdivisions=1)
    for i in range(8):
        a = seed * 0.7 + i * 2.4
        r = 0.06 + (i % 3) * 0.08
        x, z = r * math.cos(a), r * math.sin(a)
        top = 0.2 + (i % 4) * 0.06
        p.box(x - 0.012, x + 0.012, 0.0, top, z - 0.012, z + 0.012, "Mata")
        p.blob((x, top + 0.03, z), 0.055, mat, seed=seed * 3 + i, subdivisions=1, smooth=False, jitter=0.0)


def tuft():
    """Mata de hierba: hojas anchas en abanico (a 32 px/m una hoja fina desaparecería)."""
    p = piece("Mata")
    for i in range(6):
        a = i * 2 * math.pi / 6 + 0.3
        c, s = math.cos(a), math.sin(a)
        tc, ts = -s, c
        height = 0.2 + (i % 3) * 0.06
        p.hull([(c * 0.04 + tc * 0.04, 0.0, s * 0.04 + ts * 0.04), (c * 0.04 - tc * 0.04, 0.0, s * 0.04 - ts * 0.04),
                (c * 0.02, 0.0, s * 0.02), (c * 0.16, height, s * 0.16)], "Mata")


def rocks():
    """Cantos redondeados y claros, como los de la orilla de la referencia, con musgo encima."""
    p = piece("Roca_A")
    p.blob((0.0, 0.2, 0.0), 0.55, "Roca", scale=(1.25, 0.78, 1.0), seed=60, jitter=0.07, subdivisions=2, freq=1.0)
    p.blob((0.72, 0.08, 0.32), 0.25, "Roca", scale=(1.1, 0.75, 1.0), seed=61, jitter=0.07, subdivisions=2, freq=1.0)
    p.blob((-0.6, 0.06, -0.35), 0.2, "Roca", scale=(1.1, 0.7, 1.0), seed=64, jitter=0.07, subdivisions=1, freq=1.0)
    p.blob((-0.12, 0.6, 0.05), 0.3, "Musgo", scale=(1.3, 0.3, 1.0), seed=65, jitter=0.1, subdivisions=1)
    q = piece("Roca_B")
    for i, (c, r) in enumerate((((0.0, 0.08, 0.0), 0.28), ((0.36, 0.05, -0.12), 0.19), ((-0.24, 0.04, 0.26), 0.17))):
        q.blob(c, r, "Roca", scale=(1.15, 0.78, 1.0), seed=62 + i, jitter=0.07, subdivisions=2 if i == 0 else 1, freq=1.0)


bush()
flowers("Flores_Violetas", "FlorVioleta", 5)
flowers("Flores_Blancas", "FlorBlanca", 11)
tuft()
rocks()


# ---------------------------------------------------------------- aldea: casas cerradas y oficios
#
# Edificios de la aldea que no se visitan por dentro: una sola pieza cada uno, con la puerta cerrada.
# La cámara ISO ve las caras sur y oeste, así que las fachadas y los detalles van a esos lados.

FACES = {"S": ("z", -1), "N": ("z", 1), "W": ("x", -1), "E": ("x", 1)}
WINDOW = (0.845, 0.6, 0.48)      # altura del centro, ancho y alto: a la vista del gato (§14.1)


def roof_patch(p, half, h, rise, s, x, t, r, mat, seed=0):
    """Mancha irregular pegada a un faldón (musgo): s es el lado, t la posición del alero a la cumbrera."""
    span = math.hypot(half, rise)
    dy, dz = rise / span, -s * half / span
    ny, nz = half / span, s * rise / span
    pts = []
    for i in range(7):
        a = 2 * math.pi * i / 7
        k = r * (0.75 + 0.3 * noise.noise(Vector((seed * 3.1, i * 1.7, 0.4))))
        da, db = math.cos(a) * k * 1.3, math.sin(a) * k + t * span
        for lift in (0.1, 0.19):
            pts.append((x + da, h + dy * db + ny * lift, s * half + dz * db + nz * lift))
    p.hull(pts, mat)


def door(face, u, dw=0.4, dh=1.25, mat="Puerta", step=True):
    face.block(u - dw, u + dw, 0.0, dh, -0.01, 0.03, mat)
    face.beam(u - dw - 0.11, u - dw, 0.0, dh + 0.11)
    face.beam(u + dw, u + dw + 0.11, 0.0, dh + 0.11)
    face.beam(u - dw - 0.11, u + dw + 0.11, dh, dh + 0.12)
    for y in (dh * 0.25, dh * 0.72):
        face.block(u - dw, u + dw, y, y + 0.05, 0.03, 0.045, "Hierro")
    face.block(u + dw - 0.15, u + dw - 0.08, dh * 0.47, dh * 0.47 + 0.07, 0.03, 0.075, "Bronce")
    if step:
        face.block(u - dw - 0.18, u + dw + 0.18, 0.0, 0.07, 0.0, 0.38, "Zocalo")


def shutters(face, u, y, w, h, mat):
    for s in (-1, 1):
        a, b = u + s * (w / 2 + 0.07), u + s * (w / 2 + 0.27)
        face.block(min(a, b), max(a, b), y - h / 2 - 0.04, y + h / 2 + 0.04, -0.01, 0.045, mat)
        face.block(min(a, b), max(a, b), y - 0.02, y + 0.02, 0.045, 0.055, "Viga")


def flower_box(face, u, y, w, wall="MaderaCalida", flowers=("FlorVioleta", "FlorBlanca"), seed=0):
    """Jardinera bajo una ventana (y es el borde inferior de la ventana)."""
    face.block(u - w / 2, u + w / 2, y - 0.3, y - 0.12, -0.01, 0.2, wall)
    n = max(3, int(w / 0.12))
    for i in range(n):
        fu = u - w / 2 + 0.07 + i * (w - 0.14) / (n - 1)
        face.p.blob(face.at(fu, y - 0.08, 0.1 + (i % 2) * 0.04), 0.06, "Seto", seed=seed + i, subdivisions=1)
        face.p.blob(face.at(fu + 0.02, y - 0.02 + (i % 3) * 0.03, 0.12), 0.047, flowers[i % len(flowers)],
                    seed=seed + i + 9, subdivisions=1, smooth=False)


def emblem_tree(face, u, y, d, size=1.0, mat="FlorBlanca"):
    """El árbol blanco del pacto, a tres trazos."""
    face.block(u - 0.022 * size, u + 0.022 * size, y, y + 0.2 * size, d, d + 0.012, mat)
    face.p.hull([face.at(u + du * size, y + dy * size, dd) for (du, dy) in ((0, 0.46), (-0.15, 0.27), (0.15, 0.27), (0, 0.13))
                 for dd in (d, d + 0.012)], mat)
    for s in (-1, 1):
        face.strut((u, y + 0.02 * size), (u + s * 0.09 * size, y - 0.03 * size), 0.03 * size, mat, d, d + 0.012)


def banner(face, u, top, w=0.42, length=0.8, d=0.06, emblem="tree", cloth="Estandarte"):
    """Estandarte colgado de una vara: paño con la punta en pico y un emblema blanco."""
    face.block(u - w / 2 - 0.06, u + w / 2 + 0.06, top, top + 0.04, d - 0.02, d + 0.03, "Viga")
    pts = [(u - w / 2, top), (u + w / 2, top), (u - w / 2, top - length + 0.14), (u + w / 2, top - length + 0.14), (u, top - length)]
    face.p.hull([face.at(a, b, dd) for (a, b) in pts for dd in (d, d + 0.02)], cloth)
    if emblem == "tree":
        emblem_tree(face, u, top - length * 0.72, d + 0.02, size=length * 0.95)
    elif emblem == "book":
        for s in (-1, 1):
            face.p.hull([face.at(u + s * a, top - length * 0.5 + b, dd) for (a, b) in ((0.01, -0.1), (0.15, -0.07), (0.15, 0.12), (0.01, 0.09))
                         for dd in (d + 0.02, d + 0.032)], "FlorBlanca")
    elif emblem == "hammer":
        face.block(u - 0.02, u + 0.02, top - length * 0.72, top - length * 0.3, d + 0.02, d + 0.032, "FlorBlanca")
        face.block(u - 0.11, u + 0.11, top - length * 0.36, top - length * 0.24, d + 0.02, d + 0.032, "FlorBlanca")


def ring(p, center, axis, radius, width, depth, segments, mat, teeth=False):
    """Aro (rueda dentada, marco redondo) en el plano perpendicular a `axis` (x o z)."""
    cx, cy, cz = center

    def m(a, b, w):
        return (cx + w, cy + b, cz + a) if axis == "x" else (cx + a, cy + b, cz + w)

    for i in range(segments):
        a0, a1 = 2 * math.pi * i / segments, 2 * math.pi * (i + 1) / segments
        p.hull([m(r * math.cos(a), r * math.sin(a), w) for a in (a0, a1) for r in (radius - width / 2, radius + width / 2)
                for w in (-depth, depth)], mat)
        if teeth:
            am = (a0 + a1) / 2
            c, s = math.cos(am), math.sin(am)
            p.hull([m((radius + rr) * c - tt * s, (radius + rr) * s + tt * c, w) for rr in (width / 2 - 0.01, width / 2 + 0.07)
                    for tt in (-0.05, 0.05) for w in (-depth, depth)], mat)


def disc(p, center, axis, radius, depth, segments, mat):
    cx, cy, cz = center
    pts = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        for w in (-depth, depth):
            pts.append((cx + w, cy + radius * math.sin(a), cz + radius * math.cos(a)) if axis == "x"
                       else (cx + radius * math.cos(a), cy + radius * math.sin(a), cz + w))
    p.hull(pts, mat)


def tube(p, points, radii, mat, segments=7):
    """Cadena de troncos de cono a lo largo de unos puntos (raíces, ramas, tuberías)."""
    for i in range(1, len(points)):
        a, b = Vector(points[i - 1]), Vector(points[i])
        p.frustum(tuple(a), tuple(b - a), radii[i - 1], radii[i], (b - a).length, segments, mat)


def dormer(p, x, half, h, rise, roof, wall):
    """Buhardilla en el faldón sur."""
    zf = -half * 0.62
    yf = h + rise * 0.38
    top = yf + 0.5
    z_end = min(-0.08, -half * (0.62 - 0.82 / rise))
    p.push(x, 0.0, 0.0)
    p.box(-0.4, 0.4, yf - 0.1, top, zf, zf + 0.7, wall)
    p.hull([(sx, y, z) for z in (zf, zf + 0.12) for (sx, y) in ((-0.4, top), (0.4, top), (0.0, top + 0.3))], wall)
    face = Face(p, "z", -1, zf)
    face.window(0.0, yf + 0.24, 0.38, 0.34, sill=False)
    face.beam(-0.44, -0.36, yf - 0.1, top)
    face.beam(0.36, 0.44, yf - 0.1, top)
    gable_roof(p, "z", zf, z_end, 0.44, top, 0.32, 0.08, 0.1, 0.07, roof, "Viga")
    p.pop()


def closed_house(p, w, d, h, rise, wall="Enlucido", roof="Tejado", timber=True, plinth=0.3, doors=(), windows=None,
                 rail=1.25, shutter=None, boxes=(), chimney_at=None, moss=(), dormers=(), eave=0.3, overhang=0.25,
                 upper_rail=None, zocalo="Zocalo"):
    """Casa cerrada centrada en el origen: cumbrera en x y fachada al sur (−z).
    doors: [(cara, u, medio ancho, alto)]; windows: {cara: [(u, y, ancho, alto)]}; boxes: [(cara, u)]."""
    hw, hd = w / 2, d / 2
    bw = 0.13
    p.box(-hw, hw, 0, h, -hd, hd, wall)
    p.hull([(x, y, z) for x in (-hw, hw) for (y, z) in ((h, -hd), (h, hd), (h + rise, 0.0))], wall)
    p.box(-hw - 0.04, hw + 0.04, 0, plinth, -hd - 0.04, hd + 0.04, zocalo)
    faces = {k: Face(p, a, s, s * (hd if a == "z" else hw)) for k, (a, s) in FACES.items()}
    windows = windows or {}
    for key, face in faces.items():
        half = hw if key in "SN" else hd
        u0, u1 = -half, half
        holes = [(u - ww / 2 - 0.14, u + ww / 2 + 0.14, y - wh / 2, y + wh / 2) for (u, y, ww, wh) in windows.get(key, ())]
        holes += [(u - dw - 0.12, u + dw + 0.12, 0.0, dh) for (k, u, dw, dh) in doors if k == key]

        def clear(a, b, y0, y1):
            return all(b < ha or a > hb or y1 < hy0 or y0 > hy1 for (ha, hb, hy0, hy1) in holes)

        face.beam(u0 - 0.035, u0 + bw, plinth, h)
        face.beam(u1 - bw, u1 + 0.035, plinth, h)
        face.beam(u0 - 0.035, u1 + 0.035, h - bw, h)
        if timber:
            # Solera y carrera intermedia, cortadas en los vanos.
            cuts = sorted([(ha, hb) for (ha, hb, hy0, hy1) in holes if hy0 <= 0.01])
            a = u0 + bw
            for (ha, hb) in cuts + [(u1 - bw, u1)]:
                if ha - a > 0.05:
                    face.beam(a, ha, plinth, plinth + 0.1)
                a = max(a, hb)
            for y in [rail] + ([upper_rail] if upper_rail else []):
                cuts = sorted([(ha, hb) for (ha, hb, hy0, hy1) in holes if hy0 < y + bw and hy1 > y])
                a = u0 + bw
                for (ha, hb) in cuts + [(u1 - bw, u1)]:
                    if ha - a > 0.05:
                        face.beam(a, ha, y, y + bw * 0.85)
                    a = max(a, hb)
            # Montantes repartidos y riostras en los paños libres de los extremos.
            n = max(1, round((u1 - u0) / 1.15))
            for i in range(1, n):
                u = u0 + (u1 - u0) * i / n
                bands = [(plinth + 0.1, rail), (rail + bw, (upper_rail or h - bw))] + ([(upper_rail + bw, h - bw)] if upper_rail else [])
                for (y0, y1) in bands:
                    if clear(u - bw / 2, u + bw / 2, y0, y1):
                        face.beam(u - bw / 2, u + bw / 2, y0, y1)
            for s, end in ((1, u0 + bw), (-1, u1 - bw)):
                reach = (u1 - u0) / n - bw
                a, b = (end, plinth + 0.1), (end + s * min(0.8, reach), rail)
                if clear(min(a[0], b[0]), max(a[0], b[0]), a[1], b[1]):
                    face.strut(a, b, 0.11)
        for (u, y, ww, wh) in windows.get(key, ()):
            face.window(u, y, ww, wh)
            if shutter:
                shutters(face, u, y, ww, wh, shutter)
        for (k, u, dw, dh) in doors:
            if k == key:
                door(face, u, dw, dh)
        for i, (k, u) in enumerate(boxes):
            if k == key:
                wy = next((y - wh / 2 for (wu, y, ww, wh) in windows.get(key, ()) if abs(wu - u) < 0.01), WINDOW[0] - WINDOW[2] / 2)
                flower_box(face, u, wy, 0.72, seed=i * 5)

    # Hastiales: ventanuco, pendolón y tirante.
    for key in ("W", "E"):
        face = faces[key]
        gy = h + rise * 0.36
        face.window(0.0, gy, 0.3, 0.3, sill=False)
        face.beam(-bw / 2, bw / 2, gy + 0.21, h + rise - 0.12)
        face.beam(-hd + 0.05, hd - 0.05, h - 0.02, h + 0.1)
        if timber and rise > 1.2:
            for s in (-1, 1):
                face.strut((s * hd * 0.72, h + 0.1), (s * 0.24, gy - 0.05), 0.1)

    gable_roof(p, "x", -hw, hw, hd, h, rise, eave, overhang, 0.14, roof, "Viga")
    for i, (s, x, t, r) in enumerate(moss):
        roof_patch(p, hd, h, rise, s, x, t, r, "Musgo", seed=i + int(w * 10))
    for x in dormers:
        dormer(p, x, hd, h, rise, roof, wall)
    if chimney_at:
        cx, cz = chimney_at
        chimney(p, cx, cz, h + rise * 0.3, h + rise + 0.5)
    return faces


def win(*us, y=WINDOW[0], w=WINDOW[1], h=WINDOW[2]):
    return [(u, y, w, h) for u in us]


def crate(p, x, z, size=0.42, y=0.0, mat="Caja", yaw=0.0):
    c, s = math.cos(yaw), math.sin(yaw)
    h = size / 2
    p.hull([(x + dx * c - dz * s, y + dy, z + dx * s + dz * c) for dx in (-h, h) for dz in (-h, h) for dy in (0.0, size)], mat)
    for dy in (0.04, size - 0.08):
        p.hull([(x + dx * c - dz * s, y + dy + k, z + dx * s + dz * c) for dx in (-h - 0.012, h + 0.012) for dz in (-h - 0.012, h + 0.012)
                for k in (0.0, 0.04)], "Viga")


def flower_heap(p, x, y, z, r, colors, seed=0, count=7):
    """Flores apretadas sobre una caja o un parterre."""
    p.blob((x, y, z), r, "Seto", scale=(1, 0.45, 1), seed=seed, subdivisions=1)
    for i in range(count):
        a = seed + i * 2.4
        k = r * (0.25 + 0.6 * ((i * 37) % 10) / 10)
        p.blob((x + k * math.cos(a), y + r * 0.42 + (i % 3) * 0.025, z + k * math.sin(a)), 0.06 + r * 0.08, colors[i % len(colors)],
               seed=seed + i, subdivisions=1, smooth=False, jitter=0.0)


def wisteria(p, points, seed=0, drop=0.45):
    """Glicina: un tallo que sigue los puntos y racimos violetas que cuelgan."""
    tube(p, points, [0.035] * len(points), "Corteza", segments=5)
    for i in range(1, len(points)):
        a, b = Vector(points[i - 1]), Vector(points[i])
        n = max(1, int((b - a).length / 0.28))
        for j in range(n):
            c = a.lerp(b, (j + 0.5) / n)
            p.blob((c.x, c.y + 0.05, c.z), 0.13, "Seto", seed=seed + i * 7 + j, subdivisions=1)
            length = drop * (0.6 + 0.4 * ((i * 5 + j * 3) % 4) / 3)
            p.blob((c.x, c.y - length / 2, c.z), 0.085, "FlorVioleta", scale=(1, length / 0.17, 1), seed=seed + i * 11 + j,
                   subdivisions=1, smooth=False, jitter=0.05)


def bow(face, u, y, d, size=0.3, mat="FlorVioleta"):
    for s in (-1, 1):
        face.p.hull([face.at(u + s * a * size, y + b * size, dd) for (a, b) in ((0.08, 0.0), (0.9, 0.42), (0.9, -0.42)) for dd in (d, d + 0.05)], mat)
        face.p.hull([face.at(u + s * a * size, y + b * size, dd) for (a, b) in ((0.05, -0.1), (0.4, -1.1), (0.12, -1.0)) for dd in (d, d + 0.03)], mat)
    face.block(u - 0.1 * size, u + 0.1 * size, y - 0.14 * size, y + 0.14 * size, d, d + 0.07, mat)


def awning(face, u0, u1, y_wall, y_edge, depth, colors, stripe=0.3, posts=True):
    """Toldo a rayas apoyado en la fachada."""
    n = max(2, round((u1 - u0) / stripe))
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        mat = colors[i % len(colors)]
        face.p.hull([face.at(u, y + k, dd) for u in (a, b) for (y, dd) in ((y_wall, 0.0), (y_edge, depth)) for k in (0.0, 0.035)], mat)
        face.p.hull([face.at(u, y, dd) for u in (a, b) for (y, dd) in ((y_edge + 0.035, depth), (y_edge - 0.1, depth), (y_edge + 0.035, depth + 0.02),
                                                                    (y_edge - 0.1, depth + 0.02))], mat)
    if posts:
        for u in (u0 + 0.05, u1 - 0.05):
            face.block(u - 0.03, u + 0.03, 0.0, y_edge, depth - 0.06, depth, "Viga")


# ---- Casitas

def cottage_a():
    """Casita de entramado con contraventanas verdes, jardineras y musgo en el tejado."""
    p = piece("Casita_A")
    closed_house(p, 4.2, 3.3, 2.0, 1.5, doors=[("S", -0.9, 0.4, 1.25)],
                 windows={"S": win(0.95), "W": win(0.0), "E": win(0.0), "N": win(-1.0, 1.0)},
                 shutter="PinturaVerde", boxes=[("S", 0.95), ("W", 0.0)], chimney_at=(1.25, 0.6),
                 moss=[(-1, -1.2, 0.3, 0.42), (-1, 0.9, 0.62, 0.3), (1, 0.2, 0.4, 0.45)])
    lantern = Face(p, "z", -1, -1.65)
    lantern.block(-0.42, -0.3, 1.42, 1.48, 0.0, 0.2, "Hierro")
    lantern.block(-0.42, -0.3, 1.22, 1.4, 0.1, 0.22, "LuzMiel")


def cottage_b():
    """Casa más larga con buhardilla y contraventanas granates."""
    p = piece("Casita_B")
    closed_house(p, 4.9, 3.4, 2.1, 1.6, doors=[("S", 0.0, 0.4, 1.25)],
                 windows={"S": win(-1.55, 1.55), "W": win(0.0), "E": win(0.0), "N": win(-1.3, 1.3)},
                 shutter="Estandarte", boxes=[("S", -1.55), ("S", 1.55)], chimney_at=(-1.5, 0.7), dormers=[0.0],
                 moss=[(-1, 1.6, 0.25, 0.4), (1, -0.8, 0.5, 0.5)])


def cottage_c():
    """Casita de piedra, pequeña, con tejado de pizarra."""
    p = piece("Casita_C")
    closed_house(p, 3.5, 3.0, 1.85, 1.35, wall="PiedraMolino", roof="TejadoPip", timber=False, doors=[("S", 0.7, 0.4, 1.25)],
                 windows={"S": win(-0.75), "W": win(0.0), "E": win(0.0), "N": win(0.0)}, shutter="PinturaVerde",
                 boxes=[("S", -0.75)], chimney_at=(-0.9, 0.5), moss=[(-1, 0.6, 0.35, 0.36), (-1, -1.0, 0.7, 0.26)])
    wisteria(p, [(-1.72, 0.3, -1.6), (-1.7, 1.3, -1.62), (-0.9, 1.5, -1.64), (0.1, 1.46, -1.64)], seed=3, drop=0.34)


# ---- Carpintería

def carpentry():
    """Taller de carpintería: casa y cobertizo abierto con banco, tablones y leña."""
    p = piece("Carpinteria")
    p.push(-1.6, 0.0, 0.0)
    faces = closed_house(p, 4.4, 3.5, 2.1, 1.5, doors=[("S", -1.0, 0.4, 1.25)],
                         windows={"S": win(0.85), "W": win(0.0), "N": win(-1.0, 1.0)},
                         shutter="MaderaPip", chimney_at=(-1.2, 0.6), moss=[(-1, 0.6, 0.5, 0.38)])
    banner(faces["S"], -0.1, 2.0, emblem="hammer", length=0.62, w=0.36)
    p.pop()
    # Cobertizo al este: x de 0,6 a 3,8.
    x0, x1, z0, z1 = 0.6, 3.8, -1.95, 1.45
    for x in (x1 - 0.1,):
        for z in (z0 + 0.1, z1 - 0.1):
            p.box(x - 0.07, x + 0.07, 0.0, 1.62, z - 0.07, z + 0.07, "Viga")
    p.box(x0, x1, 1.6, 1.72, z0 + 0.03, z0 + 0.17, "Viga")
    p.box(x0, x1, 1.6, 1.72, z1 - 0.17, z1 - 0.03, "Viga")
    p.hull([(x, y + k, z) for (x, y) in ((x0, 2.02), (x1 + 0.3, 1.66)) for z in (z0 - 0.2, z1 + 0.15) for k in (0.0, 0.1)], "Tejado")
    p.hull([(x, y + k, z) for (x, y) in ((x1 + 0.3, 1.63), (x1 + 0.36, 1.63)) for z in (z0 - 0.2, z1 + 0.15) for k in (0.0, 0.16)], "Viga")
    # Banco de carpintero con un tablón y herramientas.
    p.box(1.0, 2.6, 0.5, 0.58, 0.55, 1.15, "MaderaPip")
    for x in (1.1, 2.5):
        for z in (0.62, 1.08):
            p.box(x - 0.04, x + 0.04, 0.0, 0.5, z - 0.04, z + 0.04, "MaderaCalida")
    p.box(1.2, 2.4, 0.58, 0.62, 0.7, 0.86, "MaderaNueva")
    p.box(2.2, 2.26, 0.58, 0.64, 0.92, 1.1, "Hierro")
    p.box(2.14, 2.32, 0.64, 0.7, 0.96, 1.04, "Hierro")
    # Tablones apoyados en la pared de la casa.
    for i in range(4):
        z = -0.9 + i * 0.22
        p.hull([(0.62 + dx, y, z + dz) for (dx, y) in ((0.0, 1.5), (0.06, 1.5), (0.5, 0.0), (0.56, 0.0)) for dz in (0.0, 0.17)],
               "MaderaNueva" if i % 2 else "MaderaPip")
    # Caballete con un tronco a medio serrar.
    for x in (1.5, 2.5):
        for s in (-1, 1):
            p.hull([(x + dx, y, -1.2 + s * (dz + k)) for (y, dz) in ((0.0, 0.3), (0.52, 0.04)) for dx in (-0.03, 0.03) for k in (0.0, 0.06)],
                   "MaderaCalida")
    p.frustum((1.25, 0.6, -1.2), (1, 0, 0), 0.1, 0.1, 1.5, 8, "Corteza")
    disc(p, (2.76, 0.6, -1.2), "x", 0.085, 0.012, 8, "MaderaNueva")
    # Leña apilada junto al poste.
    for row, count in enumerate((4, 3, 2)):
        for i in range(count):
            z = 0.2 + row * 0.1 + i * 0.2
            p.frustum((3.05, 0.1 + row * 0.17, z - 1.0), (1, 0, 0), 0.095, 0.095, 0.62, 7, "Corteza")
            disc(p, (3.05, 0.1 + row * 0.17, z - 1.0), "x", 0.075, 0.01, 7, "MaderaNueva")


# ---- Floristería

def florist():
    """Floristería: toldo a rayas, cajas de flores, glicina en el alero y lazos violetas."""
    p = piece("Floristeria")
    faces = closed_house(p, 4.4, 3.4, 2.0, 1.55, doors=[("S", 1.2, 0.4, 1.25)],
                         windows={"S": [(-0.75, 0.9, 1.3, 0.62)], "W": win(0.0), "E": win(0.0), "N": win(-1.0, 1.0)},
                         shutter=None, boxes=[("W", 0.0)], chimney_at=(1.3, 0.6), moss=[(1, -0.5, 0.45, 0.4)])
    S, W = faces["S"], faces["W"]
    awning(S, -1.75, 1.9, 1.78, 1.42, 0.95, ("ToldoVioleta", "Lona"))
    bow(W, 0.0, 1.66, 0.04, size=0.3)
    bow(S, -1.75, 1.36, 0.98, size=0.2)
    bow(S, 1.9, 1.36, 0.98, size=0.2)
    wisteria(p, [(-2.4, 1.9, -1.98), (-1.2, 1.95, -2.02), (0.0, 1.92, -2.02), (1.2, 1.95, -2.02), (2.4, 1.9, -1.98)], seed=1, drop=0.26)
    # Género delante del escaparate: cajas y macetas.
    crate(p, -1.55, -2.3, 0.4)
    flower_heap(p, -1.55, 0.42, -2.3, 0.24, ("FlorVioleta", "FlorBlanca"), seed=1)
    crate(p, -0.95, -2.42, 0.34, yaw=0.3)
    flower_heap(p, -0.95, 0.36, -2.42, 0.2, ("FlorRosa", "FlorBlanca"), seed=2)
    crate(p, -0.25, -2.3, 0.4)
    flower_heap(p, -0.25, 0.42, -2.3, 0.24, ("FlorAmarilla", "FlorRosa"), seed=3)
    for i, (x, z, c) in enumerate(((0.45, -2.25, "FlorVioleta"), (-2.1, -2.5, "FlorRosa"), (2.0, -2.1, "FlorBlanca"))):
        p.frustum((x, 0, z), (0, 1, 0), 0.12, 0.16, 0.22, 8, "Barro")
        flower_heap(p, x, 0.24, z, 0.16, (c, "FlorBlanca"), seed=10 + i, count=5)


# ---- Taller de mecanismos

def tinkerer():
    """Taller de mecanismos: caldera y tuberías de cobre, rueda dentada de muestra y una esfera armilar."""
    p = piece("Taller_Mecanismos")
    faces = closed_house(p, 4.6, 3.6, 2.2, 1.5, doors=[("S", 0.9, 0.4, 1.25)],
                         windows={"S": win(-0.9), "E": win(0.0), "N": win(-1.1, 1.1)},
                         shutter="MaderaPip", moss=[(-1, 1.4, 0.3, 0.36)])
    S, W = faces["S"], faces["W"]
    # Caldera en el lado oeste, sobre una base de piedra.
    bx, bz = -3.0, 0.2
    p.frustum((bx, 0, bz), (0, 1, 0), 0.72, 0.72, 0.22, 10, "PiedraMolino")
    p.frustum((bx, 0.22, bz), (0, 1, 0), 0.55, 0.55, 1.25, 12, "Cobre")
    p.frustum((bx, 1.47, bz), (0, 1, 0), 0.55, 0.2, 0.36, 12, "Cobre")
    for y in (0.5, 1.2):
        p.frustum((bx, y, bz), (0, 1, 0), 0.575, 0.575, 0.07, 12, "Bronce")
    p.frustum((bx, 1.83, bz), (0, 1, 0), 0.1, 0.1, 0.5, 8, "Cobre")
    tube(p, [(bx, 2.3, bz), (bx + 0.35, 2.55, bz), (-2.2, 2.55, bz)], [0.1, 0.1, 0.1], "Cobre", segments=8)
    tube(p, [(bx + 0.5, 0.75, bz - 0.25), (-2.38, 0.75, bz - 0.25), (-2.38, 0.75, -1.5), (-2.38, 1.95, -1.5), (-2.38, 1.95, -1.86)],
         [0.06] * 5, "Cobre", segments=6)
    tube(p, [(-2.3, 1.95, -1.88), (0.2, 1.95, -1.88)], [0.06, 0.06], "Cobre", segments=6)
    ring(p, (-1.9, 1.95, -1.97), "z", 0.1, 0.035, 0.015, 8, "Bronce")
    ring(p, (bx - 0.58, 1.0, bz), "x", 0.11, 0.04, 0.015, 8, "Bronce")
    # Chimenea de cobre con sombrerete.
    p.frustum((-1.3, 2.9, 0.5), (0, 1, 0), 0.16, 0.14, 1.5, 8, "Cobre")
    p.frustum((-1.3, 4.46, 0.5), (0, 1, 0), 0.3, 0.05, 0.2, 8, "Bronce")
    # Rueda dentada colgada de un brazo sobre la puerta.
    S.block(1.55, 1.61, 1.86, 1.92, 0.0, 0.75, "Hierro")
    ring(p, (1.58, 1.52, -1.8 - 0.55), "x", 0.2, 0.09, 0.02, 8, "Bronce", teeth=True)
    disc(p, (1.58, 1.52, -1.8 - 0.55), "x", 0.06, 0.03, 8, "Hierro")
    p.box(1.57, 1.59, 1.72, 1.88, -2.36, -2.34, "Hierro")
    # Esfera armilar en la cumbrera.
    p.box(1.2, 1.26, 3.7, 4.1, -0.03, 0.03, "Hierro")
    ring(p, (1.23, 4.38, 0.0), "z", 0.28, 0.035, 0.018, 10, "Bronce")
    ring(p, (1.23, 4.38, 0.0), "x", 0.28, 0.035, 0.018, 10, "Bronce")
    p.blob((1.23, 4.38, 0.0), 0.1, "Cobre", subdivisions=1, jitter=0.0)
    # Banco de trabajo bajo una lona, al sur.
    awning(S, -2.1, -0.1, 1.8, 1.45, 1.0, ("Lona",), stripe=1.0)
    p.box(-1.9, -0.5, 0.48, 0.55, -2.55, -2.05, "MaderaPip")
    for x in (-1.8, -0.6):
        p.box(x - 0.04, x + 0.04, 0.0, 0.48, -2.5, -2.42, "MaderaCalida")
        p.box(x - 0.04, x + 0.04, 0.0, 0.48, -2.18, -2.1, "MaderaCalida")
    ring(p, (-1.5, 0.6, -2.3), "x", 0.09, 0.05, 0.02, 8, "Bronce", teeth=True)
    p.frustum((-1.0, 0.55, -2.3), (0, 1, 0), 0.07, 0.05, 0.16, 6, "Cobre")
    crate(p, 0.15, -2.2, 0.36, mat="Caja")
    crate(p, -2.75, -1.55, 0.4, mat="Caja", yaw=0.4)


# ---- Casa comunal

def village_hall():
    """Casa comunal sobre una terraza de piedra: nave larga, cuerpo de entrada con hastial, estandartes y linterna."""
    p = piece("Casa_Comunal")
    ty = 0.45
    # Terraza y escalinata.
    p.box(-5.4, 5.4, 0.0, ty, -4.7, 3.3, "PiedraMolino")
    p.box(-5.46, 5.46, ty - 0.07, ty + 0.02, -4.76, 3.36, "Zocalo")
    for i in range(2):
        p.box(-1.5, 1.5, 0.0, ty - (i + 1) * 0.15, -4.7 - (i + 1) * 0.32, -4.7 - i * 0.32, "Zocalo")
    for s in (-1, 1):
        p.box(min(s * 1.5, s * 1.82), max(s * 1.5, s * 1.82), 0.0, ty + 0.2, -5.4, -4.7, "PiedraMolino")
        p.box(min(s * 1.46, s * 1.86), max(s * 1.46, s * 1.86), ty + 0.2, ty + 0.27, -5.44, -4.66, "Zocalo")
        # Faroles de la escalinata.
        p.box(s * 1.66 - 0.04, s * 1.66 + 0.04, ty + 0.27, ty + 1.15, -5.24, -5.16, "Hierro")
        p.box(s * 1.66 - 0.09, s * 1.66 + 0.09, ty + 1.15, ty + 1.37, -5.29, -5.11, "LuzMiel")
        p.hull([(s * 1.66 + dx, ty + 1.37, -5.2 + dz) for dx in (-0.13, 0.13) for dz in (-0.13, 0.13)] + [(s * 1.66, ty + 1.52, -5.2)], "Hierro")
        # Parterres en las esquinas de la terraza.
        cx = s * 4.3
        p.box(cx - 0.9, cx + 0.9, ty, ty + 0.24, -4.5, -3.9, "Zocalo")
        p.box(cx - 0.8, cx + 0.8, ty + 0.2, ty + 0.26, -4.42, -3.98, "TierraOscura")
        for i in range(3):
            flower_heap(p, cx - 0.5 + i * 0.5, ty + 0.3, -4.2, 0.22, ("FlorBlanca", "FlorVioleta") if i % 2 else ("FlorBlanca", "FlorRosa"), seed=20 + i + int(s) * 3)

    p.push(0.0, ty, 0.0)
    h, rise = 2.9, 2.2
    low, high = 0.9, 2.12
    rows = lambda *us: [(u, low, 0.62, 0.52) for u in us] + [(u, high, 0.62, 0.5) for u in us]
    faces = closed_house(p, 8.6, 5.0, h, rise, doors=(), rail=1.42, upper_rail=None,
                         windows={"S": rows(-3.2, 3.2), "N": rows(-3.0, -1.0, 1.0, 3.0), "W": rows(-1.2, 1.2), "E": rows(-1.2, 1.2)},
                         shutter="Estandarte", boxes=[("S", -3.2), ("S", 3.2)], chimney_at=(-3.2, 0.9),
                         moss=[(-1, -3.0, 0.35, 0.55), (-1, 3.4, 0.6, 0.4), (1, 1.0, 0.4, 0.6)], eave=0.35, overhang=0.3)
    chimney(p, 3.2, 0.9, h + rise * 0.3, h + rise + 0.5)
    # Linterna en la cumbrera.
    yb = h + rise + 0.05
    p.box(-0.4, 0.4, yb, yb + 0.16, -0.4, 0.4, "Viga")
    p.box(-0.3, 0.3, yb + 0.16, yb + 0.7, -0.3, 0.3, "LuzMiel")
    for x in (-0.3, 0.3):
        for z in (-0.3, 0.3):
            p.box(x - 0.05, x + 0.05, yb + 0.16, yb + 0.7, z - 0.05, z + 0.05, "Viga")
    p.hull([(x, yb + 0.7, z) for x in (-0.52, 0.52) for z in (-0.52, 0.52)] + [(0.0, yb + 1.35, 0.0)], "Tejado")
    p.box(-0.025, 0.025, yb + 1.3, yb + 1.6, -0.025, 0.025, "Hierro")

    # Cuerpo de entrada: hastial al sur, puerta doble y ventana redonda.
    p.push(0.0, 0.0, -2.9, quarter=3)
    wing = closed_house(p, 2.4, 3.6, h, 1.55, doors=[("W", 0.0, 0.72, 1.62)], rail=1.74, windows={"S": [(0.2, low, 0.5, 0.5)], "N": [(0.2, low, 0.5, 0.5)]},
                        eave=0.3, overhang=0.3, moss=[(-1, 0.3, 0.4, 0.4)])
    front = wing["W"]
    ring(p, (-1.2 - 0.03, 2.28, 0.0), "x", 0.3, 0.09, 0.04, 10, "Viga")
    disc(p, (-1.2 - 0.02, 2.28, 0.0), "x", 0.27, 0.02, 10, "LuzMiel")
    front.block(-0.01, 0.01, 0.0, 1.62, 0.03, 0.045, "Viga")
    banner(front, -1.3, 2.3, w=0.46, length=1.05)
    banner(front, 1.3, 2.3, w=0.46, length=1.05)
    p.pop()
    p.pop()


# ---- Biblioteca de Lira

def library():
    """Árbol biblioteca: tronco hueco con puerta, ventana redonda, estantería a la vista, porche y glicina.
    La copa va en otra pieza para ocultarla por separado."""
    p = piece("Biblioteca_Tronco")
    # Raíces: todas salvo las que estorbarían al porche (sur).
    for i in range(9):
        a = math.radians(-90 + 36 + i * 36)
        if i in (0, 8):
            continue
        c, s = math.cos(a), math.sin(a)
        tc, ts = -s, c
        length = 3.6 + 0.5 * math.sin(i * 2.3)
        wide = 0.52
        p.hull([(c * 1.7 + tc * wide, 0.0, s * 1.7 + ts * wide), (c * 1.7 - tc * wide, 0.0, s * 1.7 - ts * wide),
                (c * 1.75, 1.9, s * 1.75), (c * 2.3 + tc * 0.25, 0.95, s * 2.3 + ts * 0.25), (c * 2.3 - tc * 0.25, 0.95, s * 2.3 - ts * 0.25),
                (c * length + tc * 0.12, -0.05, s * length + ts * 0.12), (c * length - tc * 0.12, -0.05, s * length - ts * 0.12),
                (c * (length - 0.5), 0.3, s * (length - 0.5))], "Corteza")
    p.frustum((0, 0, 0), (0, 1, 0), 2.3, 1.85, 3.6, 12, "Corteza", phase=0.26)
    p.frustum((0, 3.6, 0), (0, 1, 0), 1.85, 1.45, 3.4, 12, "Corteza", phase=0.26)
    # Ramas hacia la copa.
    for i in range(6):
        a = i * 2 * math.pi / 6 + 0.4
        tube(p, [(0.9 * math.cos(a), 6.0, 0.9 * math.sin(a)), (2.2 * math.cos(a), 7.4, 2.2 * math.sin(a)),
                 (3.3 * math.cos(a + 0.2), 8.4, 3.3 * math.sin(a + 0.2))], [0.6, 0.42, 0.25], "Corteza", segments=7)

    # Portada al sur: un cuerpo plano adosado al tronco, sobre el porche.
    deck = 0.45
    S = Face(p, "z", -1, -2.32)
    S.block(-0.95, 0.95, 0.0, 2.6, -0.7, 0.0, "Corteza")
    S.p.hull([S.at(u, deck + y, dd) for (u, y) in ((-0.45, 0.0), (0.45, 0.0), (-0.45, 1.0), (0.45, 1.0), (-0.3, 1.3), (0.3, 1.3), (0.0, 1.4))
              for dd in (0.0, 0.04)], "Puerta")
    S.beam(-0.58, -0.45, deck, deck + 1.05)
    S.beam(0.45, 0.58, deck, deck + 1.05)
    S.strut((-0.52, deck + 1.0), (-0.3, deck + 1.38), 0.13)
    S.strut((0.52, deck + 1.0), (0.3, deck + 1.38), 0.13)
    S.beam(-0.34, 0.34, deck + 1.34, deck + 1.48)
    for y in (deck + 0.3, deck + 0.88):
        S.block(-0.45, 0.45, y, y + 0.05, 0.04, 0.055, "Hierro")
    S.block(0.24, 0.31, deck + 0.6, deck + 0.67, 0.04, 0.08, "Bronce")
    # Farol junto a la puerta y cartel con un libro.
    S.block(0.72, 0.78, deck + 1.38, deck + 1.44, 0.0, 0.24, "Hierro")
    S.block(0.66, 0.84, deck + 1.16, deck + 1.36, 0.12, 0.3, "LuzMiel")
    banner(S, -1.0, 2.35, w=0.4, length=0.78, d=0.1, emblem="book")
    # Ventana redonda sobre la puerta.
    p.box(-0.6, 0.6, 2.75, 3.95, -2.12, -1.6, "Corteza")
    ring(p, (0.0, 3.35, -2.13), "z", 0.44, 0.12, 0.05, 10, "Viga")
    disc(p, (0.0, 3.35, -2.12), "z", 0.4, 0.025, 10, "LuzMiel")
    p.box(-0.4, 0.4, 3.33, 3.37, -2.17, -2.13, "Viga")
    p.box(-0.02, 0.02, 2.95, 3.75, -2.17, -2.13, "Viga")

    # Estantería a la vista en el lado oeste.
    W = Face(p, "x", -1, -2.32)
    W.block(-0.85, 0.85, 0.5, 2.25, -0.8, 0.0, "Corteza")
    W.block(-0.7, 0.7, 0.75, 2.05, 0.0, 0.02, "Ventana")
    W.beam(-0.8, -0.7, 0.65, 2.15)
    W.beam(0.7, 0.8, 0.65, 2.15)
    W.beam(-0.8, 0.8, 2.05, 2.17)
    W.beam(-0.8, 0.8, 0.63, 0.75)
    books = ("Estandarte", "TejadoPip", "PinturaVerde", "Barro", "Lona", "FlorVioleta")
    for row, y in enumerate((0.78, 1.2, 1.62)):
        W.block(-0.7, 0.7, y + 0.36, y + 0.4, 0.0, 0.04, "Viga")
        u = -0.66
        k = 0
        while u < 0.62:
            bwid = 0.07 + ((row * 3 + k) % 3) * 0.025
            bh = 0.24 + ((row + k * 2) % 4) * 0.03
            if (row * 5 + k) % 6 != 4:
                W.block(u, u + bwid, y, y + bh, 0.02, 0.035, books[(row * 2 + k) % len(books)])
            u += bwid + 0.012
            k += 1

    # Porche: tarima, escalones y barandilla.
    p.box(-1.5, 1.5, deck - 0.1, deck, -3.6, -2.2, "MaderaCalida")
    for x in (-1.4, 1.4):
        for z in (-3.5, -2.4):
            p.box(x - 0.06, x + 0.06, 0.0, deck - 0.1, z - 0.06, z + 0.06, "Viga")
    for i in range(3):
        p.box(-0.6, 0.6, 0.0, deck - (i + 1) * 0.15 + 0.0, -3.6 - (i + 1) * 0.3, -3.6 - i * 0.3, "MaderaPip")
    for s in (-1, 1):
        for z in (-3.52, -2.86):
            p.box(s * 1.42 - 0.045, s * 1.42 + 0.045, deck, deck + 0.62, z - 0.045, z + 0.045, "Viga")
        p.box(s * 1.42 - 0.035, s * 1.42 + 0.035, deck + 0.5, deck + 0.57, -3.56, -2.3, "MaderaCalida")
        p.box(min(s * 0.7, s * 1.42), max(s * 0.7, s * 1.42), deck + 0.5, deck + 0.57, -3.555, -3.485, "MaderaCalida")
    # Glicina sobre la portada.
    wisteria(p, [(-1.25, 0.5, -2.4), (-1.2, 2.45, -2.44), (-0.4, 2.72, -2.48), (0.7, 2.66, -2.48), (1.35, 2.3, -2.4)], seed=5, drop=0.42)
    wisteria(p, [(-2.4, 2.3, -1.0), (-2.46, 2.42, 0.0), (-2.4, 2.34, 0.95)], seed=8, drop=0.3)
    # Setas y helechos en las raíces.
    for i, (x, z) in enumerate(((2.6, -1.9), (-2.9, -1.7), (3.1, 0.9))):
        p.frustum((x, 0.0, z), (0, 1, 0), 0.05, 0.04, 0.16, 6, "FlorBlanca")
        p.blob((x, 0.19, z), 0.13, "Estandarte", scale=(1, 0.5, 1), seed=i, subdivisions=1, jitter=0.0)

    q = piece("Biblioteca_Copa")
    for i in range(7):
        a = i * 2 * math.pi / 7 + 0.3
        q.blob((3.3 * math.cos(a), 8.4 + 0.3 * math.sin(i * 1.9), 3.3 * math.sin(a)), 2.4, "Copa", scale=(1, 0.8, 1), seed=70 + i,
               jitter=0.12, subdivisions=3)
    q.blob((0.0, 9.3, 0.0), 3.2, "Copa", scale=(1, 0.8, 1), seed=78, jitter=0.12, subdivisions=3)
    for i in range(4):
        a = i * 2 * math.pi / 4 + 0.9
        q.blob((1.9 * math.cos(a), 10.5, 1.9 * math.sin(a)), 2.0, "CopaClara", scale=(1, 0.8, 1), seed=80 + i, jitter=0.12, subdivisions=3)
    q.blob((0.2, 11.5, -0.2), 1.9, "CopaClara", scale=(1, 0.78, 1), seed=85, jitter=0.12, subdivisions=3)


# ---- Depósito (se entra: fachada y trasera)

def depot():
    """Depósito del camino del molino: cobertizo de tablas abierto por delante (−z)."""
    front, back = piece("Deposito_Fachada"), piece("Deposito_Trasera")
    h, t = 1.6, 0.15
    for (x0, x1) in ((-2.075, -1.0), (1.0, 2.075)):
        front.box(x0, x1, 0, h, -1.575, -1.425, "MaderaCalida")
    for x in (-2.02, -1.06, 1.06, 2.02):
        front.box(x - 0.08, x + 0.08, 0, h + 0.3, -1.63, -1.47, "Viga")
    front.box(-2.1, 2.1, h, h + 0.16, -1.62, -1.46, "Viga")
    front.box(-2.1, 2.1, h + 0.16, h + 0.34, -1.6, -1.48, "MaderaCalida")
    F = Face(front, "z", -1, -1.6)
    banner(F, 0.0, h + 0.3, w=0.34, length=0.5, d=0.02)
    # Tejado a un agua, hacia atrás.
    front.hull([(x, y + k, z) for x in (-2.35, 2.35) for (y, z) in ((h + 0.42, -1.95), (h + 0.02, 1.85)) for k in (0.0, 0.12)], "Tejado")
    front.hull([(x, y + k, z) for x in (-2.35, 2.35) for (y, z) in ((h + 0.4, -1.95), (h + 0.4, -2.0)) for k in (0.0, 0.16)], "Viga")
    roof_patch(front, 3.8, h - 0.185, 0.4, 1, 0.9, 0.76, 0.4, "Musgo", seed=4)
    back.box(-2.0, 2.0, 0, h, 1.425, 1.575, "MaderaCalida")
    for s in (-1, 1):
        back.box(min(s * 1.925, s * 2.075), max(s * 1.925, s * 2.075), 0, h, -1.425, 1.425, "MaderaCalida")
        back.hull([(sx, y, z) for sx in (s * 1.925, s * 2.075) for (y, z) in ((h, -1.5), (h, 1.5), (h + 0.36, -1.5))], "MaderaCalida")
    for x in (-2.02, 2.02):
        back.box(x - 0.08, x + 0.08, 0, h + 0.02, 1.42, 1.58, "Viga")
    crate(front, -2.5, -1.2, 0.42)
    front.frustum((2.55, 0, -1.1), (0, 1, 0), 0.2, 0.25, 0.3, 10, "MaderaCalida")
    front.frustum((2.55, 0.3, -1.1), (0, 1, 0), 0.25, 0.2, 0.3, 10, "MaderaCalida")


# ---------------------------------------------------------------- aldea: plaza, huertos y caminos

def village_bell():
    """Campana de la aldea, en su castillete: referencia de la plaza y recuerdo de los campaneros."""
    p = piece("Campana")
    p.frustum((0, 0, 0), (0, 1, 0), 1.3, 1.3, 0.16, 8, "PiedraMolino", phase=math.pi / 8)
    p.frustum((0, 0.16, 0), (0, 1, 0), 1.0, 1.0, 0.16, 8, "PiedraBlanca", phase=math.pi / 8)
    F = Face(p, "z", -1, 0.0)
    for s in (-1, 1):
        x = s * 0.72
        p.box(x - 0.085, x + 0.085, 0.32, 2.5, -0.085, 0.085, "MaderaCalida")
        F.strut((s * 0.64, 1.92), (s * 0.24, 2.4), 0.1, "MaderaCalida", -0.05, 0.05)
        p.box(x - 0.14, x + 0.14, 0.32, 0.44, -0.3, 0.3, "Viga")
    p.box(-0.98, 0.98, 2.38, 2.52, -0.1, 0.1, "MaderaCalida")
    gable_roof(p, "x", -0.9, 0.9, 0.52, 2.56, 0.42, 0.12, 0.14, 0.07, "Tejado", "Viga")
    p.frustum((0, 1.5, 0), (0, 1, 0), 0.4, 0.33, 0.1, 10, "Bronce")
    p.frustum((0, 1.6, 0), (0, 1, 0), 0.33, 0.22, 0.34, 10, "Bronce")
    p.frustum((0, 1.94, 0), (0, 1, 0), 0.22, 0.09, 0.14, 10, "Bronce")
    p.box(-0.045, 0.045, 2.08, 2.38, -0.045, 0.045, "Hierro")
    p.frustum((0, 1.36, 0), (0, 1, 0), 0.07, 0.07, 0.18, 6, "Hierro")
    p.box(-0.014, 0.014, 0.85, 1.36, -0.014, 0.014, "Cuerda")


def standard():
    """Estandarte del pacto en su mástil."""
    p = piece("Estandarte")
    p.box(-0.1, 0.1, 0.0, 0.1, -0.1, 0.1, "Zocalo")
    p.box(-0.04, 0.04, 0.1, 2.7, -0.04, 0.04, "Viga")
    p.hull([(dx, 2.7, dz) for dx in (-0.06, 0.06) for dz in (-0.06, 0.06)] + [(0.0, 2.86, 0.0)], "Bronce")
    p.box(-0.02, 0.6, 2.5, 2.54, -0.02, 0.02, "Viga")
    for sign, plane in ((-1, -0.022), (1, 0.022)):
        banner(Face(p, "z", sign, plane), 0.32, 2.5, w=0.46, length=1.05, d=0.0)


def stall():
    """Puesto del mercado: mostrador, toldo a rayas y género de huerta."""
    p = piece("Puesto")
    p.box(-1.0, 1.0, 0.0, 0.5, -0.36, 0.36, "MaderaCalida")
    p.box(-1.08, 1.08, 0.5, 0.56, -0.46, 0.46, "MaderaPip")
    for x in (-1.02, 1.02):
        p.box(x - 0.04, x + 0.04, 0.0, 1.36, -0.5, -0.42, "Viga")
        p.box(x - 0.04, x + 0.04, 0.0, 1.66, 0.42, 0.5, "Viga")
    for i in range(7):
        a, b = -1.2 + i * 2.4 / 7, -1.2 + (i + 1) * 2.4 / 7
        mat = "Estandarte" if i % 2 == 0 else "Lona"
        p.hull([(x, y + k, z) for x in (a, b) for (y, z) in ((1.3, -0.72), (1.68, 0.56)) for k in (0.0, 0.035)], mat)
        p.hull([(x, y, z) for x in (a, b) for (y, z) in ((1.335, -0.72), (1.2, -0.72), (1.335, -0.74), (1.2, -0.74))], mat)
    for i, (x, mat, r) in enumerate(((-0.72, "Calabaza", 0.13), (-0.42, "Calabaza", 0.1), (0.0, "Seto", 0.11), (0.26, "Seto", 0.1),
                                    (0.6, "FlorAmarilla", 0.07), (0.76, "Estandarte", 0.07), (0.66, "FlorAmarilla", 0.07))):
        p.blob((x, 0.56 + r * 0.7, -0.1 + (i % 2) * 0.2), r, mat, scale=(1, 0.8, 1), seed=i, subdivisions=1, jitter=0.05)
    crate(p, 1.5, 0.1, 0.38)
    flower_heap(p, 1.5, 0.4, 0.1, 0.2, ("Calabaza", "FlorAmarilla"), seed=6, count=4)


def crates():
    p = piece("Cajas")
    crate(p, 0.0, 0.0, 0.46)
    crate(p, 0.52, 0.06, 0.4, yaw=0.25)
    crate(p, 0.2, 0.02, 0.36, y=0.46, yaw=-0.2)
    p.blob((-0.5, 0.2, 0.15), 0.26, "Lona", scale=(1, 0.85, 0.9), seed=3, subdivisions=2, jitter=0.1)
    p.blob((-0.5, 0.44, 0.15), 0.09, "Lona", scale=(1, 0.8, 1), seed=4, subdivisions=1)


def planter(name, colors, seed):
    """Parterre de piedra de 2 m con flores."""
    p = piece(name)
    for (x0, x1, z0, z1) in ((-1.0, 1.0, -0.4, -0.26), (-1.0, 1.0, 0.26, 0.4), (-1.0, -0.86, -0.26, 0.26), (0.86, 1.0, -0.26, 0.26)):
        p.box(x0, x1, 0.0, 0.26, z0, z1, "PiedraMolino")
    p.box(-0.88, 0.88, 0.1, 0.2, -0.28, 0.28, "TierraOscura")
    for i in range(4):
        flower_heap(p, -0.63 + i * 0.42, 0.24, (i % 2) * 0.08 - 0.04, 0.22, colors if i % 2 else colors[::-1], seed=seed + i * 3)


def rose_arch():
    """Arco de rosas de la entrada de un huerto."""
    p = piece("Arco_Rosas")
    r, y0 = 0.72, 1.35
    for s in (-1, 1):
        p.box(s * r - 0.05, s * r + 0.05, 0.0, y0, -0.05, 0.05, "Valla")
        p.box(s * r - 0.05, s * r + 0.05, 0.0, y0, 0.25, 0.35, "Valla")
    n = 8
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        for z in (0.0, 0.3):
            p.hull([(rr * math.cos(a), y0 + rr * math.sin(a), z + dz) for a in (a0, a1) for rr in (r - 0.04, r + 0.04) for dz in (-0.04, 0.04)], "Valla")
    for i in range(15):
        a = math.pi * i / 14
        x, y = r * math.cos(a), y0 + r * math.sin(a)
        p.blob((x, y, 0.15), 0.2, "Seto", scale=(1, 1, 1.25), seed=i, subdivisions=1, jitter=0.15)
        mat = ("FlorRosa", "FlorBlanca", "FlorRosa")[i % 3]
        p.blob((x * 1.08, y + 0.1 * math.sin(a), -0.12 + (i % 2) * 0.5), 0.075, mat, seed=i + 20, subdivisions=1, smooth=False, jitter=0.0)
    for s in (-1, 1):
        for j in range(4):
            y = 0.3 + j * 0.3
            p.blob((s * r, y, 0.15), 0.17, "Seto", scale=(1, 1, 1.3), seed=40 + j, subdivisions=1, jitter=0.15)
            p.blob((s * (r + 0.1), y + 0.1, -0.08 + (j % 2) * 0.44), 0.07, ("FlorRosa", "FlorBlanca")[j % 2], seed=50 + j, subdivisions=1, smooth=False, jitter=0.0)


def vegetable_bed():
    """Bancal de huerto: coles, calabazas y tutores."""
    p = piece("Bancal")
    for i, z in enumerate((-0.6, 0.0, 0.6)):
        p.hull([(x, y, z + dz) for x in (-1.2, 1.2) for (y, dz) in ((0.0, -0.25), (0.0, 0.25), (0.12, -0.14), (0.12, 0.14))], "TierraOscura")
    for i in range(5):
        p.blob((-1.0 + i * 0.5, 0.2, -0.6), 0.15, "Seto" if i % 2 else "CopaClara", scale=(1, 0.75, 1), seed=i, subdivisions=1, jitter=0.12)
    for i in range(3):
        x = -0.85 + i * 0.8
        p.blob((x, 0.24, 0.02), 0.17, "Calabaza", scale=(1, 0.72, 1), seed=i + 7, subdivisions=2, jitter=0.04)
        p.box(x - 0.015, x + 0.015, 0.34, 0.42, 0.0, 0.03, "Mata")
        p.blob((x + 0.28, 0.14, 0.14), 0.12, "Mata", scale=(1.4, 0.3, 1), seed=i + 12, subdivisions=1)
    for i in range(4):
        x = -0.95 + i * 0.62
        p.box(x - 0.018, x + 0.018, 0.1, 0.85, 0.582, 0.618, "Valla")
        for j in range(3):
            p.blob((x + 0.03 * (j - 1), 0.28 + j * 0.2, 0.6), 0.11, "Mata", seed=i * 3 + j, subdivisions=1, jitter=0.2)
        p.blob((x + 0.06, 0.5, 0.52), 0.045, "Estandarte", seed=i, subdivisions=1, smooth=False, jitter=0.0)


def stone_wall():
    """Murete de piedra seca de 2 m, a lo largo de x."""
    p = piece("Murete")
    p.box(-1.0, 1.0, 0.0, 0.34, -0.17, 0.17, "PiedraMolino")
    x = -1.02
    i = 0
    while x < 0.98:
        length = 0.3 + 0.14 * ((i * 7) % 3)
        x1 = min(1.02, x + length)
        top = 0.44 + 0.04 * ((i * 5) % 3)
        p.hull([(a, y, z) for a in (x + 0.01, x1 - 0.01) for (y, z) in ((0.34, -0.2), (0.34, 0.2), (top, -0.16), (top, 0.16))], "Zocalo")
        x = x1
        i += 1
    p.blob((-0.45, 0.47, 0.02), 0.16, "Musgo", scale=(1.5, 0.3, 1), seed=2, subdivisions=1)


def signpost():
    p = piece("Senal")
    p.box(-0.05, 0.05, 0.0, 1.5, -0.05, 0.05, "Viga")
    p.hull([(dx, 1.5, dz) for dx in (-0.07, 0.07) for dz in (-0.07, 0.07)] + [(0.0, 1.62, 0.0)], "Viga")
    for (y, s) in ((1.22, 1), (0.98, -1)):
        p.hull([(s * a, y + b, z) for (a, b) in ((-0.12, -0.09), (-0.12, 0.09), (0.5, -0.09), (0.5, 0.09), (0.66, 0.0)) for z in (-0.075, -0.045)], "MaderaPip")
    p.hull([(z2, 0.74 + b, a) for (a, b) in ((-0.12, -0.09), (-0.12, 0.09), (0.5, -0.09), (0.5, 0.09), (0.66, 0.0)) for z2 in (0.045, 0.075)], "MaderaPip")


def cairn():
    """Hito de piedras blancas: marca los senderos de la aldea."""
    p = piece("Hito")
    for i, (y, r) in enumerate(((0.08, 0.24), (0.24, 0.19), (0.38, 0.15), (0.49, 0.1))):
        p.blob((0.02 * (i % 2), y, 0.02 * ((i + 1) % 2)), r, "PiedraBlanca", scale=(1.1, 0.5, 0.95), seed=90 + i, jitter=0.16, subdivisions=2, smooth=False)


def mushrooms():
    p = piece("Setas")
    for i, (x, z, h, r) in enumerate(((0.0, 0.0, 0.2, 0.13), (0.2, 0.08, 0.13, 0.09), (-0.14, 0.14, 0.1, 0.07), (0.05, -0.18, 0.08, 0.06))):
        p.frustum((x, 0, z), (0, 1, 0), 0.035, 0.028, h, 6, "FlorBlanca")
        p.blob((x, h + r * 0.25, z), r, "Estandarte", scale=(1, 0.55, 1), seed=i, subdivisions=1, jitter=0.0)


def stump():
    p = piece("Tocon")
    p.frustum((0, 0, 0), (0, 1, 0), 0.36, 0.3, 0.36, 9, "Corteza")
    p.frustum((0, 0.36, 0), (0, 1, 0), 0.27, 0.27, 0.012, 9, "MaderaNueva")
    for i in range(4):
        a = i * 1.7 + 0.3
        c, s = math.cos(a), math.sin(a)
        p.hull([(c * 0.3 - s * 0.08, 0.0, s * 0.3 + c * 0.08), (c * 0.3 + s * 0.08, 0.0, s * 0.3 - c * 0.08), (c * 0.3, 0.2, s * 0.3), (c * 0.6, 0.0, s * 0.6)], "Corteza")
    # Hacha clavada.
    p.hull([(dx + k, y, dz) for (dx, y) in ((0.02, 0.36), (0.32, 0.86)) for dz in (-0.02, 0.02) for k in (0.0, 0.035)], "MaderaPip")
    p.hull([(x, y, dz) for (x, y) in ((-0.06, 0.36), (0.08, 0.36), (-0.1, 0.52), (0.1, 0.5)) for dz in (-0.03, 0.03)], "Hierro")


def log_pile():
    p = piece("Lena")
    for row, count in enumerate((4, 3, 2)):
        for i in range(count):
            z = -0.3 + row * 0.1 + i * 0.2
            p.frustum((-0.4, 0.1 + row * 0.17, z), (1, 0, 0), 0.1, 0.1, 0.8, 7, "Corteza")
            disc(p, (-0.4, 0.1 + row * 0.17, z), "x", 0.08, 0.012, 7, "MaderaNueva")
            disc(p, (0.4, 0.1 + row * 0.17, z), "x", 0.08, 0.012, 7, "MaderaNueva")
    for z in (-0.44, 0.44):
        p.box(-0.04, 0.04, 0.0, 0.62, z - 0.04, z + 0.04, "Valla")


def cart():
    """Carretilla de dos ruedas."""
    p = piece("Carro")
    p.box(-0.6, 0.6, 0.38, 0.44, -0.36, 0.36, "MaderaPip")
    for z in (-0.36, 0.33):
        p.box(-0.6, 0.6, 0.44, 0.7, z, z + 0.03, "MaderaCalida")
    p.box(0.57, 0.6, 0.44, 0.7, -0.36, 0.36, "MaderaCalida")
    for s in (-1, 1):
        ring(p, (0.1, 0.34, s * 0.44), "z", 0.3, 0.07, 0.03, 10, "Viga")
        disc(p, (0.1, 0.34, s * 0.44), "z", 0.07, 0.04, 8, "Hierro")
        for k in range(4):
            a = k * math.pi / 4
            p.hull([(0.1 + rr * math.cos(a) + t * -math.sin(a), 0.34 + rr * math.sin(a) + t * math.cos(a), s * 0.44 + dz)
                    for rr in (-0.27, 0.27) for t in (-0.02, 0.02) for dz in (-0.015, 0.015)], "MaderaCalida")
        p.hull([(x, y + k, s * 0.3 + dz) for (x, y) in ((-0.6, 0.4), (-1.35, 0.62)) for dz in (-0.025, 0.025) for k in (0.0, 0.05)], "MaderaCalida")
    p.box(-0.5, -0.44, 0.0, 0.38, -0.03, 0.03, "MaderaCalida")
    for i, (x, z, mat) in enumerate(((-0.2, -0.1, "Calabaza"), (0.2, 0.1, "Calabaza"), (0.0, 0.18, "Seto"), (0.32, -0.15, "Seto"))):
        p.blob((x, 0.56, z), 0.15, mat, scale=(1, 0.75, 1), seed=i + 30, subdivisions=1, jitter=0.06)


def lily_pads():
    p = piece("Nenufares")
    for i, (x, z, r) in enumerate(((0.0, 0.0, 0.2), (0.36, 0.2, 0.15), (-0.28, 0.3, 0.13), (0.14, -0.36, 0.16), (-0.4, -0.2, 0.11))):
        pts = []
        for k in range(9):
            a = 0.5 + i + k * (2 * math.pi - 0.7) / 8
            pts += [(x + r * math.cos(a), y, z + r * math.sin(a)) for y in (0.0, 0.015)]
        pts += [(x, 0.0, z), (x, 0.015, z)]
        p.hull(pts, "Nenufar")
    p.blob((0.02, 0.05, 0.02), 0.06, "FlorRosa", scale=(1, 0.7, 1), seed=1, subdivisions=1, smooth=False, jitter=0.0)
    p.blob((0.36, 0.045, 0.2), 0.045, "FlorBlanca", scale=(1, 0.7, 1), seed=2, subdivisions=1, smooth=False, jitter=0.0)


def reeds():
    p = piece("Juncos")
    for i in range(11):
        a = i * 2.4
        r = 0.05 + 0.18 * ((i * 7) % 5) / 4
        x, z = r * math.cos(a), r * math.sin(a)
        height = 0.6 + 0.35 * ((i * 3) % 4) / 3
        lean = 0.12 * math.cos(a * 1.3)
        p.hull([(x - 0.022, 0.0, z), (x + 0.022, 0.0, z), (x, 0.0, z + 0.03), (x + lean, height, z + lean * 0.5)], "Junco")
        if i % 3 == 0:
            p.box(x + lean * 0.86 - 0.028, x + lean * 0.86 + 0.028, height * 0.72, height * 0.9, z + lean * 0.43 - 0.028, z + lean * 0.43 + 0.028, "Corteza")


def rune_stone():
    """Piedra del pacto: el árbol blanco grabado."""
    p = piece("Piedra_Runa")
    p.hull([(-0.42, 0.0, -0.2), (0.42, 0.0, -0.2), (-0.45, 0.0, 0.2), (0.45, 0.0, 0.2), (-0.36, 1.1, -0.14), (0.34, 1.2, -0.14),
            (-0.34, 1.12, 0.12), (0.32, 1.2, 0.12), (0.0, 1.42, -0.1), (0.02, 1.4, 0.1)], "Roca")
    F = Face(p, "z", -1, -0.185)
    emblem_tree(F, 0.0, 0.42, 0.0, size=1.5, mat="RaizBlanca")
    p.blob((0.38, 0.06, -0.22), 0.16, "Musgo", scale=(1.3, 0.5, 1), seed=3, subdivisions=1)


def root_arch():
    """Acceso sellado: dos raíces viejas que se cierran en arco y raíces blancas cruzadas en el vano."""
    p = piece("Arco_Raices")
    for s in (-1, 1):
        tube(p, [(s * 2.3, -0.1, 0.0), (s * 2.0, 1.2, 0.1 * s), (s * 1.75, 2.4, -0.1 * s), (s * 1.1, 3.4, 0.05), (0.0, 3.85, 0.0)],
             [0.62, 0.5, 0.42, 0.36, 0.3], "Corteza", segments=8)
        tube(p, [(s * 3.0, -0.1, 0.5), (s * 2.3, 0.9, 0.25), (s * 1.9, 2.0, 0.0)], [0.34, 0.26, 0.16], "Corteza", segments=6)
        tube(p, [(s * 2.6, -0.1, -0.7), (s * 2.1, 0.7, -0.3), (s * 1.95, 1.5, 0.0)], [0.3, 0.22, 0.14], "Corteza", segments=6)
        tube(p, [(s * 1.5, 3.0, 0.1), (s * 0.9, 3.9, -0.2), (s * -0.3, 4.3, -0.1)], [0.26, 0.2, 0.1], "Corteza", segments=6)
        p.blob((s * 2.5, 0.25, 0.75), 0.4, "Musgo", scale=(1.2, 0.5, 1), seed=5 + s, subdivisions=1)
    for i, (a, b) in enumerate((((-1.7, 0.0), (1.2, 3.1)), ((1.7, 0.0), (-1.0, 3.2)), ((-1.8, 1.6), (1.75, 1.9)), ((-0.4, 0.0), (0.3, 3.6)))):
        tube(p, [(a[0], a[1], 0.0), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.12 * (1 if i % 2 else -1)), (b[0], b[1], 0.0)],
             [0.09, 0.075, 0.06], "RaizBlanca", segments=6)
    for i, (x, y) in enumerate(((-1.0, 3.9), (0.2, 4.25), (1.2, 3.8))):
        p.blob((x, y, 0.1), 0.5, "Copa", scale=(1.2, 0.7, 1), seed=20 + i, subdivisions=2)


cottage_a()
cottage_b()
cottage_c()
carpentry()
florist()
tinkerer()
village_hall()
library()
depot()
village_bell()
standard()
stall()
crates()
planter("Parterre_Violeta", ("FlorVioleta", "FlorBlanca"), 1)
planter("Parterre_Rosa", ("FlorRosa", "FlorAmarilla"), 9)
rose_arch()
vegetable_bed()
stone_wall()
signpost()
cairn()
mushrooms()
stump()
log_pile()
cart()
lily_pads()
reeds()
rune_stone()
root_arch()



# ---------------------------------------------------------------- kit v3: rediseño v4 de Valdara

def bridge_profile(x, half, crown):
    """Altura del tablero de un puente curvo: 0 en los extremos y `crown` en el centro."""
    return crown * (1.0 - (x / half) ** 2)


def stone_bridge():
    """Puente de piedra del noreste (D): arco de sillería sobre el arroyo, tablero curvo de 2,2 m con
    pretiles y faroles en el lado de la aldea. Cruza a lo largo de x; el origen es el centro a ras de suelo."""
    p = piece("Puente_Piedra")
    half, crown, w = 3.9, 0.55, 1.1
    n = 16
    for i in range(n):
        x0, x1 = -half + 2 * half * i / n, -half + 2 * half * (i + 1) / n
        pts = []
        for x in (x0, x1):
            top = bridge_profile(x, half, crown)
            a = 2.25
            bottom = -0.5 + 0.72 * math.sqrt(max(0.0, 1 - (x / a) ** 2)) if abs(x) < a else -0.9
            for z in (-w - 0.15, w + 0.15):
                pts += [(x, top - 0.02, z), (x, bottom, z)]
        p.hull(pts, "Piedra")
        # Tablero de losas, un poco por encima de la piedra.
        p.hull([(x, bridge_profile(x, half, crown) + k, z) for x in (x0, x1) for z in (-w + 0.02, w - 0.02) for k in (-0.02, 0.0)], "Losas")
        for s in (-1, 1):
            # Pretil y albardilla.
            p.hull([(x, bridge_profile(x, half, crown) + k, s * z) for x in (x0, x1) for z in (w, w + 0.17) for k in (-0.02, 0.42)], "PiedraMolino")
            p.hull([(x, bridge_profile(x, half, crown) + k, s * z) for x in (x0 - 0.01, x1 + 0.01) for z in (w - 0.03, w + 0.2) for k in (0.42, 0.5)], "PiedraBlanca")
    # Dovelas claras en las dos caras del arco.
    m = 12
    for i in range(m):
        a0, a1 = math.pi * i / m, math.pi * (i + 1) / m
        for s in (-1, 1):
            pts = []
            for a in (a0, a1):
                for r in (1.0, 1.18):
                    x = -2.25 * r * math.cos(a)
                    y = -0.5 + 0.72 * r * math.sin(a)
                    pts += [(x, y, s * (w + 0.15)), (x, y, s * (w + 0.19))]
            p.hull(pts, "PiedraBlanca")
    # Estribos y pilas de las orillas.
    for s in (-1, 1):
        p.box(s * half - 0.35, s * half + 0.35, -0.9, 0.05, -w - 0.3, w + 0.3, "PiedraMolino")
        for z in (-w - 0.1, w + 0.1):
            p.box(s * (half - 0.05) - 0.17, s * (half - 0.05) + 0.17, 0.0, 0.62, z - 0.17, z + 0.17, "PiedraMolino")
            p.box(s * (half - 0.05) - 0.21, s * (half - 0.05) + 0.21, 0.62, 0.7, z - 0.21, z + 0.21, "PiedraBlanca")
    # Faroles en el extremo de la aldea (+x).
    for z in (-w - 0.1, w + 0.1):
        x = half - 0.05
        p.box(x - 0.04, x + 0.04, 0.7, 1.45, z - 0.04, z + 0.04, "Hierro")
        p.box(x - 0.09, x + 0.09, 1.45, 1.68, z - 0.09, z + 0.09, "LuzMiel")
        p.hull([(x + dx, 1.68, z + dz) for dx in (-0.12, 0.12) for dz in (-0.12, 0.12)] + [(x, 1.82, z)], "Hierro")
    for i in range(5):
        p.blob((-half + 0.3 + i * 0.25, 0.05, (w + 0.35) * (1 if i % 2 else -1)), 0.2, "Musgo", scale=(1.4, 0.5, 1), seed=60 + i, subdivisions=1)


def wooden_bridge():
    """Puente de la biblioteca (B): pasarela de madera arqueada con barandillas y farol del lado del árbol (−x)."""
    p = piece("Puente_Biblioteca")
    half, crown, w = 3.3, 0.42, 0.8
    n = 14
    for i in range(n):
        x0, x1 = -half + 2 * half * i / n, -half + 2 * half * (i + 1) / n
        gap = 0.025
        p.hull([(x, bridge_profile(x, half, crown) + k, z) for x in (x0 + gap, x1 - gap) for z in (-w + 0.04, w - 0.04) for k in (-0.07, 0.0)],
               "MaderaCalida" if i % 3 else "MaderaPip")
        for s in (-1, 1):
            p.hull([(x, bridge_profile(x, half, crown) + k, s * z) for x in (x0, x1) for z in (w - 0.18, w - 0.06) for k in (-0.24, -0.07)], "Viga")
            p.hull([(x, bridge_profile(x, half, crown) + k, s * z) for x in (x0 - 0.005, x1 + 0.005) for z in (w - 0.04, w + 0.04) for k in (0.66, 0.72)], "Viga")
            p.hull([(x, bridge_profile(x, half, crown) + k, s * z) for x in (x0, x1) for z in (w - 0.025, w + 0.025) for k in (0.33, 0.37)], "MaderaCalida")
    for i in range(n + 1):
        if i % 2:
            continue
        x = -half + 2 * half * i / n
        for s in (-1, 1):
            y = bridge_profile(x, half, crown)
            p.box(x - 0.05, x + 0.05, y - 0.3, y + 0.76, s * w - 0.05, s * w + 0.05, "Viga")
    for s in (-1, 1):
        for z in (-w, w):
            p.box(s * half - 0.09, s * half + 0.09, -0.8, 0.05, z - 0.09, z + 0.09, "Viga")
    # Farol del lado de la biblioteca y glicina en la barandilla.
    x = -half
    p.box(x - 0.05, x + 0.05, 0.76, 1.5, w - 0.05, w + 0.05, "Viga")
    p.box(x - 0.05, x + 0.3, 1.45, 1.5, w - 0.03, w + 0.03, "Viga")
    p.box(x + 0.18, x + 0.32, 1.18, 1.4, w - 0.07, w + 0.07, "LuzMiel")
    wisteria(p, [(-half + 0.2, 0.75, -w), (-half + 1.2, bridge_profile(-half + 1.2, half, crown) + 0.74, -w),
                 (-half + 2.1, bridge_profile(-half + 2.1, half, crown) + 0.74, -w)], seed=5, drop=0.3)


def footbridge():
    """Pasarela del molino (C): tablones casi a ras del suelo y barandilla de cuerda. Cruza a lo largo de x."""
    p = piece("Pasarela_Molino")
    half, w = 3.4, 0.68
    for s in (-1, 1):
        p.box(-half, half, -0.12, -0.02, s * (w - 0.12) - 0.07, s * (w - 0.12) + 0.07, "Viga")
    i = 0
    x = -half + 0.05
    while x < half - 0.1:
        lift = 0.0 if abs(x) < half - 0.6 else -0.02
        p.box(x, x + 0.27, -0.02 + lift, 0.05 + lift, -w + (0.03 if i % 2 else 0.0), w - (0.0 if i % 2 else 0.04),
              "MaderaCalida" if i % 4 else "MaderaPip")
        x += 0.3
        i += 1
    posts = [-half + 0.1, -1.1, 1.1, half - 0.1]
    for s in (-1, 1):
        for x in posts:
            p.hull([(x + dx, y, s * w + dz) for dx in (-0.055, 0.055) for dz in (-0.055, 0.055) for y in (-0.6, 0.78)] + [(x, 0.86, s * w)], "Valla")
        for a, b in zip(posts, posts[1:]):
            pts = []
            for t in range(5):
                u = t / 4
                xx = a + (b - a) * u
                yy = 0.7 - 0.12 * math.sin(math.pi * u)
                pts.append((xx, yy, s * w))
            tube(p, pts, [0.025] * len(pts), "Cuerda", segments=5)


def arrival_bridge_frame():
    """Barandillas del puente de la llegada (A). Los tablones son de Unity: dos faltan hasta repararlo. Cruza en z."""
    p = piece("Puente_Llegada")
    half, w = 2.3, 0.62
    for s in (-1, 1):
        for z in (-half + 0.1, half - 0.1):
            p.hull([(s * w + dx, y, z + dz) for dx in (-0.06, 0.06) for dz in (-0.06, 0.06) for y in (-0.7, 0.95)] + [(s * w, 1.04, z)], "Valla")
        pts = [(s * w, 0.82 - 0.16 * math.sin(math.pi * t / 6), -half + 0.1 + (2 * half - 0.2) * t / 6) for t in range(7)]
        tube(p, pts, [0.028] * len(pts), "Cuerda", segments=5)
    p.box(-w - 0.08, -w + 0.08, -0.06, 0.02, -half, half, "Viga")
    p.box(w - 0.08, w + 0.08, -0.06, 0.02, -half, half, "Viga")


def flume_segment():
    """Tramo de 3 m del canal del molino: artesa de tablas. El origen es el fondo de la artesa, centrado."""
    p = piece("Canal_Tramo")
    half, w, d = 1.52, 0.34, 0.36
    p.box(-half, half, -0.07, 0.0, -w, w, "MaderaCalida")
    for s in (-1, 1):
        p.box(-half, half, 0.0, d, s * w - 0.04, s * w + 0.04, "MaderaCalida")
        p.box(-half, half, d - 0.04, d + 0.02, s * w - 0.06, s * w + 0.06, "Viga")
    for x in (-half + 0.08, half - 0.08):
        p.box(x - 0.05, x + 0.05, -0.1, d + 0.04, -w - 0.08, w + 0.08, "Viga")


def flume_trestle():
    """Caballete del canal: dos patas abiertas de 4,5 m bajo el fondo de la artesa (Unity las escala hasta el suelo)."""
    p = piece("Canal_Caballete")
    w = 0.34
    for s in (-1, 1):
        p.hull([(dx, y, z) for dx in (-0.06, 0.06) for (y, z) in ((-0.07, s * (w - 0.05)), (-4.5, s * (w + 0.75)))
                for z in (z - 0.06, z + 0.06)], "Viga")
    p.box(-0.04, 0.04, -0.6, -0.5, -w - 0.22, w + 0.22, "Viga")
    p.box(-0.04, 0.04, -2.3, -2.2, -w - 0.5, w + 0.5, "Viga")
    p.box(-0.04, 0.04, -3.9, -3.8, -w - 0.7, w + 0.7, "Viga")


def sluice():
    """Toma del canal: presa de tablas y piedra en el arroyo con el marco de la compuerta (la tablilla es de Unity)."""
    p = piece("Canal_Compuerta")
    # Presa a lo largo de z, la artesa sale hacia −x.
    p.box(-0.35, 0.35, -0.9, 0.25, -2.2, 2.2, "PiedraMolino")
    p.box(-0.3, 0.3, 0.25, 0.4, -2.0, 2.0, "MaderaCalida")
    for z in (-0.45, 0.45):
        p.box(-0.55, -0.4, -0.2, 1.3, z - 0.07, z + 0.07, "Viga")
    p.box(-0.58, -0.37, 1.2, 1.34, -0.55, 0.55, "Viga")
    ring(p, (-0.47, 1.55, 0.0), "x", 0.22, 0.05, 0.03, 10, "Hierro")
    p.box(-0.5, -0.44, 1.34, 1.55, -0.02, 0.02, "Hierro")
    for i in range(6):
        p.blob((0.2, -0.2, -2.0 + i * 0.8), 0.32, "Roca", scale=(1.2, 0.7, 1), seed=70 + i, subdivisions=1, smooth=False)


def fruit_tree():
    """Frutal pequeño del huerto entre la plaza y el molino: copa redonda con frutos naranjas."""
    p = piece("Frutal")
    p.frustum((0, 0, 0), (0, 1, 0), 0.16, 0.11, 1.5, 7, "Corteza", phase=0.3)
    for a in (0.4, 2.5, 4.4):
        d = Vector((math.cos(a) * 0.6, 0.8, math.sin(a) * 0.6))
        p.frustum((0, 1.2, 0), tuple(d), 0.08, 0.04, 0.7, 5, "Corteza")
    crowns = [((0.0, 2.15, 0.0), 0.95, "Copa"), ((0.55, 1.95, 0.25), 0.62, "Copa"), ((-0.55, 2.0, -0.2), 0.65, "Copa"),
              ((0.05, 1.9, -0.6), 0.6, "Copa"), ((-0.1, 2.75, 0.1), 0.6, "CopaClara")]
    for i, (c, r, mat) in enumerate(crowns):
        p.blob(c, r, mat, scale=(1, 0.88, 1), seed=90 + i, jitter=0.12, subdivisions=2)
    for i in range(22):
        a = i * 2.39996
        y = 1.65 + 1.15 * ((i * 7) % 11) / 11
        r = 0.98 * math.sqrt(max(0.15, 1 - ((y - 2.15) / 1.0) ** 2))
        p.blob((r * math.cos(a), y, r * math.sin(a)), 0.085, "Calabaza", seed=i, subdivisions=1, smooth=False, jitter=0.0)


def support_base():
    """Base de soporte de emergencia de la plaza (C10.04): pedestal bajo con el emblema y un encaje de bronce."""
    p = piece("Base_Soporte")
    p.box(-0.48, 0.48, 0.0, 0.12, -0.48, 0.48, "PiedraMolino")
    p.box(-0.38, 0.38, 0.12, 0.52, -0.38, 0.38, "Piedra")
    p.box(-0.44, 0.44, 0.52, 0.6, -0.44, 0.44, "PiedraBlanca")
    p.frustum((0, 0.6, 0), (0, 1, 0), 0.2, 0.2, 0.05, 12, "Bronce")
    p.frustum((0, 0.6, 0), (0, 1, 0), 0.13, 0.13, 0.06, 12, "TierraOscura")
    for key, (axis, s) in FACES.items():
        f = Face(p, axis, s, 0.38)
        emblem_tree(f, 0.0, 0.2, 0.0, size=0.55)


def well_hatch():
    """Tapa cerrada al pie del pozo (C10.05): acceso futuro al Subbosque. Se pisa."""
    p = piece("Tapa_Pozo")
    n = 18
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p.hull([(r * math.cos(a), y, r * math.sin(a)) for a in (a0, a1) for r in (0.52, 0.66) for y in (0.0, 0.045)], "PiedraBlanca")
    p.frustum((0, 0, 0), (0, 1, 0), 0.52, 0.52, 0.035, n, "Piedra")
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        p.hull([(r * math.cos(a) + dx, y, r * math.sin(a) + dz) for r in (0.12, 0.46) for dx in (-0.025, 0.025)
                for dz in (-0.025, 0.025) for y in (0.035, 0.045)], "Zocalo")
    for i in range(10):
        a0, a1 = 2 * math.pi * i / 10, 2 * math.pi * (i + 1) / 10
        p.hull([(0.2 + r * math.cos(a), y, r * math.sin(a)) for a in (a0, a1) for r in (0.07, 0.1) for y in (0.035, 0.06)], "Hierro")


def map_table():
    """Mesa de mapas de Mora en la plaza: tablero con el mapa abierto, rollos, tintero y farolillo."""
    p = piece("Mesa_Mapas")
    p.box(-0.62, 0.62, 0.44, 0.5, -0.36, 0.36, "MaderaCalida")
    for x in (-0.54, 0.54):
        for z in (-0.28, 0.28):
            p.box(x - 0.04, x + 0.04, 0.0, 0.44, z - 0.04, z + 0.04, "Viga")
    p.box(-0.54, 0.54, 0.12, 0.16, -0.25, 0.25, "Viga")
    p.box(-0.45, 0.3, 0.5, 0.51, -0.28, 0.24, "Papel")
    for (x0, z0, x1, z1) in ((-0.38, -0.15, -0.05, 0.1), (-0.05, 0.1, 0.22, -0.08), (-0.3, 0.16, 0.1, 0.18)):
        dx, dz = x1 - x0, z1 - z0
        n = math.hypot(dx, dz)
        nx, nz = -dz / n * 0.008, dx / n * 0.008
        p.hull([(x + sx * nx, 0.512, z + sx * nz) for (x, z) in ((x0, z0), (x1, z1)) for sx in (-1, 1)] +
               [(x0, 0.518, z0)], "Estandarte")
    for i, z in enumerate((-0.2, 0.05)):
        p.frustum((0.36, 0.55, z), (0, 0, 1), 0.04, 0.04, 0.3, 8, "Papel" if i else "Lona")
    p.frustum((0.47, 0.5, 0.22), (0, 1, 0), 0.04, 0.035, 0.06, 8, "Hierro")
    p.box(0.42, 0.56, 0.5, 0.53, -0.3, -0.16, "Hierro")
    p.box(0.45, 0.53, 0.53, 0.66, -0.27, -0.19, "LuzMiel")
    p.hull([(0.49 + dx, 0.66, -0.23 + dz) for dx in (-0.06, 0.06) for dz in (-0.06, 0.06)] + [(0.49, 0.73, -0.23)], "Hierro")


def entrance_arch():
    """Arco de raíces de la entrada (sur): abierto, con un farol colgado y musgo."""
    p = piece("Arco_Entrada")
    for s in (-1, 1):
        tube(p, [(s * 2.2, -0.1, 0.0), (s * 1.95, 1.2, 0.1 * s), (s * 1.7, 2.4, -0.1 * s), (s * 1.05, 3.3, 0.05), (0.0, 3.7, 0.0)],
             [0.55, 0.45, 0.38, 0.32, 0.28], "Corteza", segments=8)
        tube(p, [(s * 2.9, -0.1, 0.5), (s * 2.25, 0.9, 0.25), (s * 1.85, 2.0, 0.0)], [0.3, 0.22, 0.14], "Corteza", segments=6)
        tube(p, [(s * 2.5, -0.1, -0.7), (s * 2.05, 0.7, -0.3), (s * 1.9, 1.5, 0.0)], [0.26, 0.2, 0.12], "Corteza", segments=6)
        tube(p, [(s * 1.4, 2.9, 0.1), (s * 0.85, 3.75, -0.2), (s * -0.3, 4.15, -0.1)], [0.22, 0.17, 0.09], "Corteza", segments=6)
        p.blob((s * 2.4, 0.25, 0.7), 0.38, "Musgo", scale=(1.2, 0.5, 1), seed=15 + s, subdivisions=1)
        p.blob((s * 1.75, 2.6, 0.0), 0.3, "Musgo", scale=(1, 0.6, 1.2), seed=25 + s, subdivisions=1)
    for i, (x, y) in enumerate(((-1.1, 3.75), (0.15, 4.1), (1.15, 3.7), (-0.4, 4.25))):
        p.blob((x, y, 0.1), 0.5, "Copa" if i % 2 else "CopaClara", scale=(1.2, 0.7, 1), seed=30 + i, subdivisions=2)
    for i in range(8):
        a = math.pi * (0.15 + 0.7 * i / 7)
        p.blob((1.9 * math.cos(a) * 1.02, 0.4 + 3.2 * math.sin(a), -0.25), 0.07, ("FlorVioleta", "FlorBlanca")[i % 2],
               seed=40 + i, subdivisions=1, smooth=False, jitter=0.0)
    p.box(-0.015, 0.015, 3.05, 3.55, -0.015, 0.015, "Hierro")
    p.box(-0.1, 0.1, 2.75, 3.05, -0.1, 0.1, "LuzMiel")
    p.hull([(dx, 3.05, dz) for dx in (-0.13, 0.13) for dz in (-0.13, 0.13)] + [(0.0, 3.17, 0.0)], "Hierro")
    p.box(-0.12, 0.12, 2.71, 2.75, -0.12, 0.12, "Hierro")


def destination_support():
    """Soporte de destino de la elección (C02.03): pedestal con una esfera armilar de bronce. La piedra del ancla es de Unity (y 0,95)."""
    p = piece("Soporte_Destino")
    p.box(-0.3, 0.3, 0.0, 0.1, -0.3, 0.3, "PiedraMolino")
    p.frustum((0, 0.1, 0), (0, 1, 0), 0.17, 0.12, 0.55, 8, "Piedra", phase=math.pi / 8)
    p.frustum((0, 0.65, 0), (0, 1, 0), 0.16, 0.16, 0.05, 8, "PiedraBlanca", phase=math.pi / 8)
    ring(p, (0.0, 0.95, 0.0), "x", 0.26, 0.035, 0.018, 16, "Bronce")
    ring(p, (0.0, 0.95, 0.0), "z", 0.26, 0.035, 0.018, 16, "Bronce")
    n = 16
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p.hull([(r * math.cos(a), 0.95 + dy, r * math.sin(a)) for a in (a0, a1) for r in (0.245, 0.28) for dy in (-0.018, 0.018)], "Bronce")
    p.frustum((0, 0.7, 0), (0, 1, 0), 0.03, 0.03, 0.25, 6, "Bronce")


def clothesline():
    """Tendedero de la vivienda del noreste."""
    p = piece("Tendedero")
    for x in (-1.3, 1.3):
        p.box(x - 0.05, x + 0.05, 0.0, 1.45, -0.05, 0.05, "Viga")
        p.box(x - 0.05, x + 0.05, 1.32, 1.38, -0.18, 0.18, "Viga")
    for z in (-0.15, 0.15):
        pts = [(-1.3 + 2.6 * t / 6, 1.34 - 0.08 * math.sin(math.pi * t / 6), z) for t in range(7)]
        tube(p, pts, [0.012] * len(pts), "Cuerda", segments=4)
    for i, (x, w, h, mat) in enumerate(((-0.9, 0.42, 0.5, "Lona"), (-0.35, 0.34, 0.6, "ToldoVioleta"), (0.2, 0.46, 0.42, "FlorBlanca"),
                                        (0.75, 0.3, 0.55, "PinturaVerde"))):
        y = 1.34 - 0.08 * math.sin(math.pi * (x + 1.3) / 2.6)
        z = -0.15 if i % 2 else 0.15
        p.hull([(x + dx, y - dy, z + dz) for dx in (-w / 2, w / 2) for dy in (0.0, h) for dz in (-0.01, 0.01)] +
               [(x, y - h - 0.05, z)], mat)


def white_heart():
    """El Corazón Blanco, lejano: otro árbol, blanco, que se insinúa sobre el bosque del norte. Se escala en Unity."""
    p = piece("Corazon_Blanco")
    p.frustum((0, 0, 0), (0, 1, 0), 0.9, 0.55, 5.0, 10, "CortezaBlanca")
    for a in (0.3, 1.9, 3.4, 5.0):
        d = Vector((math.cos(a) * 0.8, 0.9, math.sin(a) * 0.8))
        p.frustum((0, 3.8, 0), tuple(d), 0.35, 0.15, 2.4, 6, "CortezaBlanca")
    for i, (c, r) in enumerate((((0, 6.4, 0), 2.8), ((2.0, 5.9, 0.6), 1.9), ((-2.1, 6.0, -0.4), 2.0), ((0.4, 5.8, -1.9), 1.8),
                                ((-0.4, 5.9, 2.0), 1.8), ((0.2, 8.0, 0.2), 1.9), ((1.3, 7.4, -0.8), 1.4))):
        p.blob(c, r, "CopaBlanca" if i % 3 else "FlorBlanca", scale=(1, 0.8, 1), seed=110 + i, jitter=0.12, subdivisions=2)


def pip_wing():
    """Ala de la casa de Pip y Elio (al este de la casa de la puerta): hastial al sur con jardineras, lazos violetas y glicina."""
    p = piece("CasaPip_Ala")
    w, d, h, rise = 2.8, 4.0, 1.75, 1.25
    faces = closed_house(p, d, w, h, rise, wall="MaderaPip", roof="TejadoPip", timber=False, plinth=0.25,
                         windows={"S": win(-1.0, 1.0), "N": win(0.0)}, shutter="ToldoVioleta", boxes=[("S", -1.0), ("S", 1.0)],
                         chimney_at=(-0.9, 0.5), moss=[(1, 0.8, 0.5, 0.35)])
    # (closed_house pone la cumbrera en x: el ala se gira 90° en Unity para formar la L.)
    S = faces["S"]
    bow(S, 0.0, 1.55, 0.05, size=0.28)
    bow(S, -1.9, 1.62, 0.05, size=0.22)
    wisteria(p, [(-2.0, h + 0.05, -1.55), (-0.6, h + 0.05, -1.6), (0.6, h + 0.05, -1.6), (2.0, h + 0.05, -1.55)], seed=13)
    for i, x in enumerate((-1.4, 1.35)):
        crate(p, x, -1.95, 0.36)
        flower_heap(p, x, 0.38, -1.95, 0.2, ("FlorVioleta", "FlorRosa", "FlorBlanca"), seed=20 + i * 4, count=5)


def cabin_shed():
    """Leñera adosada al oeste de la cabaña de Brumo: tejado a un agua, postes y leña apilada."""
    p = piece("Cabana_Lenera")
    x0, x1, z0, z1 = -2.0, 0.0, -1.85, 1.85
    for (x, z) in ((x0 + 0.08, z0 + 0.08), (x0 + 0.08, z1 - 0.08), (x0 + 0.08, 0.0)):
        p.box(x - 0.07, x + 0.07, 0.0, 1.45, z - 0.07, z + 0.07, "Viga")
    p.box(x0, x1, 1.45, 1.55, z0, z0 + 0.12, "Viga")
    p.hull([(x, y + k, z) for z in (z0 - 0.25, z1 + 0.25) for (x, y) in ((x0 - 0.25, 1.5), (x1, 2.05)) for k in (0.0, 0.1)], "Tejado")
    p.box(x0 + 0.1, x1, 0.0, 0.12, z0 + 0.1, z1 - 0.1, "Zocalo")
    for row in range(4):
        for i in range(6):
            z = z0 + 0.4 + i * 0.5 + (row % 2) * 0.2
            if z > z1 - 0.3:
                continue
            p.frustum((x0 + 0.35, 0.2 + row * 0.2, z), (1, 0, 0), 0.09, 0.09, 1.2, 6, "MaderaCalida" if (i + row) % 3 else "MaderaNueva")
    p.box(x0 - 0.6, x0 - 0.2, 0.0, 0.42, -0.4, 0.0, "Corteza")
    p.box(x0 - 0.55, x0 - 0.25, 0.42, 0.45, -0.35, -0.05, "MaderaNueva")


def cabin_porch():
    """Porche sobre la puerta de la cabaña: tejadillo sobre dos postes y el letrero de refugio."""
    p = piece("Cabana_Porche")
    for x in (-0.95, 0.95):
        p.box(x - 0.06, x + 0.06, 0.0, 1.62, -0.98, -0.86, "Viga")
    p.box(-1.1, 1.1, 1.62, 1.72, -1.0, -0.84, "Viga")
    p.hull([(x, y + k, z) for x in (-1.25, 1.25) for (y, z) in ((1.72, -1.15), (2.05, 0.0)) for k in (0.0, 0.09)], "Tejado")
    p.box(-0.42, 0.42, 1.78, 2.02, -1.02, -0.98, "MaderaPip")
    emblem_tree(Face(p, "z", -1, -1.03), 0.0, 1.8, 0.0, size=0.42)


def gate():
    """Cancela de huerto abierta (1,2 m de paso) entre dos postes."""
    p = piece("Cancela")
    for x in (-0.66, 0.66):
        p.hull([(x + dx, y, dz) for dx in (-0.07, 0.07) for dz in (-0.07, 0.07) for y in (0.0, 0.92)] + [(x, 1.02, 0.0)], "Valla")
    for y in (0.25, 0.62):
        p.box(-0.6, -0.56, y, y + 0.08, 0.0, 1.05, "Valla")
    for z in (0.15, 0.5, 0.85):
        p.box(-0.62, -0.55, 0.15, 0.78, z - 0.035, z + 0.035, "Valla")


def ribbon_arch():
    """Arco del patio de Pip y Elio: madera clara, cintas violetas y flores."""
    p = piece("Arco_Cintas")
    r, y0 = 0.75, 1.35
    for s in (-1, 1):
        p.box(s * r - 0.06, s * r + 0.06, 0.0, y0, -0.06, 0.06, "MaderaPip")
    n = 8
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        p.hull([(rr * math.cos(a), y0 + rr * math.sin(a), dz) for a in (a0, a1) for rr in (r - 0.05, r + 0.05) for dz in (-0.06, 0.06)], "MaderaPip")
    for i in range(9):
        a = math.pi * i / 8
        x, y = r * math.cos(a), y0 + r * math.sin(a)
        p.blob((x, y, 0.0), 0.16, "Seto", scale=(1, 1, 1.3), seed=130 + i, subdivisions=1, jitter=0.15)
        p.blob((x * 1.1, y + 0.08, -0.12), 0.07, ("FlorVioleta", "FlorBlanca", "FlorRosa")[i % 3], seed=140 + i, subdivisions=1,
               smooth=False, jitter=0.0)
    for s in (-1, 1):
        x = s * r
        p.hull([(x + dx, y, -0.08 + dz) for dx in (-0.06, 0.06) for (y, dz) in ((y0 - 0.05, 0.0), (y0 - 0.9, 0.02), (y0 - 0.85, 0.06))], "ToldoVioleta")
        Fs = Face(p, "z", -1, -0.07)
        bow(Fs, x, y0 + 0.05, 0.0, size=0.22)


stone_bridge()
wooden_bridge()
footbridge()
arrival_bridge_frame()
sluice()
fruit_tree()
support_base()
well_hatch()
map_table()
entrance_arch()
destination_support()
clothesline()
white_heart()
pip_wing()
cabin_shed()
cabin_porch()
gate()
ribbon_arch()


# ---------------------------------------------------------------- kit v4: biblioteca imponente, molino de entramado y acueducto

def great_library():
    """Biblioteca de Lira (v4): un árbol enorme, como en la referencia. Tronco de 6 m de diámetro con
    contrafuertes de raíces, puerta en arco sobre escalones de piedra, ventana redonda iluminada, glicinas,
    estantería y faroles. La copa (unos 18 m) va en otra pieza para ocultarla por separado. Puerta al sur (−z)."""
    p = piece("Biblioteca_Arbol_Tronco")
    # Contrafuertes de raíces: grandes, retorcidos, dejando libre el frente de la puerta.
    for i in range(11):
        a = math.radians(-90 + 34 + i * 29)
        if abs(math.degrees(a) + 90) < 30:
            continue
        c, s_ = math.cos(a), math.sin(a)
        reach = 5.6 + 0.9 * math.sin(i * 2.7)
        bend = 0.5 * math.sin(i * 1.3)
        pts = [(c * 2.4, 2.6, s_ * 2.4), (c * 3.4 - s_ * bend * 0.3, 1.3, s_ * 3.4 + c * bend * 0.3),
               (c * 4.5 - s_ * bend, 0.45, s_ * 4.5 + c * bend), (c * reach - s_ * bend * 1.4, -0.1, s_ * reach + c * bend * 1.4)]
        tube(p, pts, [0.95, 0.75, 0.48, 0.22], "Corteza", segments=8)
        p.blob((c * 4.0, 0.25, s_ * 4.0), 0.45, "Musgo", scale=(1.4, 0.45, 1.2), seed=200 + i, subdivisions=1)
    # Tronco: ancho abajo, con nudos y bultos.
    p.frustum((0, -0.1, 0), (0, 1, 0), 3.1, 2.75, 3.2, 16, "Corteza", phase=0.1)
    p.frustum((0, 3.1, 0), (0, 1, 0), 2.75, 2.3, 4.0, 16, "Corteza", phase=0.1)
    p.frustum((0, 7.0, 0), (0, 1, 0), 2.3, 1.75, 2.8, 14, "Corteza", phase=0.1)
    for i, (a, y, r) in enumerate(((0.6, 2.2, 0.9), (2.3, 4.8, 0.8), (4.0, 1.5, 0.85), (5.3, 6.2, 0.7), (1.4, 7.6, 0.6))):
        p.blob((2.55 * math.cos(a), y, 2.55 * math.sin(a)), r, "Corteza", scale=(1, 1.4, 1), seed=210 + i, subdivisions=1, smooth=False)
    # Ramas gruesas que sostienen la copa.
    for i in range(8):
        a = i * 2 * math.pi / 8 + 0.25
        tube(p, [(1.2 * math.cos(a), 8.6, 1.2 * math.sin(a)), (3.2 * math.cos(a), 10.2, 3.2 * math.sin(a)),
                 (5.4 * math.cos(a + 0.15), 11.4, 5.4 * math.sin(a + 0.15)), (6.6 * math.cos(a + 0.25), 11.9, 6.6 * math.sin(a + 0.25))],
             [0.85, 0.6, 0.38, 0.2], "Corteza", segments=8)

    # Portada: arco de madera en el tronco, escalones de piedra y faroles.
    zf = -2.85
    for k in range(8):
        a0, a1 = math.pi * k / 8, math.pi * (k + 1) / 8
        p.hull([(x, y, z) for (x, y) in ((0.95 * math.cos(a), 2.0 + 0.95 * math.sin(a)) for a in (a0, a1))
                for z in (zf - 0.25, zf + 0.6)] + [(1.25 * math.cos(a), 2.0 + 1.25 * math.sin(a), z) for a in (a0, a1) for z in (zf - 0.25, zf + 0.6)],
               "Viga")
    for x in (-1.1, 1.1):
        p.box(x - 0.15, x + 0.15, 0.4, 2.05, zf - 0.25, zf + 0.6, "Viga")
    door_pts = [(x, y) for x in (-0.95, 0.95) for y in (0.42,)] + [(0.95 * math.cos(math.pi * k / 10), 2.0 + 0.95 * math.sin(math.pi * k / 10)) for k in range(11)]
    p.hull([(x, y, z) for (x, y) in door_pts for z in (zf + 0.05, zf + 0.12)], "Puerta")
    for y in (0.9, 1.7):
        p.box(-0.95, 0.95, y, y + 0.07, zf, zf + 0.06, "Hierro")
    p.box(0.55, 0.68, 1.25, 1.38, zf - 0.05, zf + 0.06, "Bronce")
    for i in range(3):
        p.box(-1.5 + i * 0.22, 1.5 - i * 0.22, 0.0, 0.42 - i * 0.14, zf - 1.5 + i * 0.45, zf - 1.05 + i * 0.45 + 0.4, "PiedraBlanca")
    p.box(-1.7, 1.7, -0.05, 0.05, zf - 1.7, zf + 0.3, "Zocalo")
    for x in (-1.6, 1.6):
        p.box(x - 0.07, x + 0.07, 2.2, 2.3, zf - 0.55, zf, "Hierro")
        p.box(x - 0.14, x + 0.14, 1.85, 2.2, zf - 0.69, zf - 0.41, "LuzMiel")
        p.hull([(x + dx, 2.2, zf - 0.55 + dz) for dx in (-0.18, 0.18) for dz in (-0.18, 0.18)] + [(x, 2.38, zf - 0.55)], "Hierro")
    # Ventana redonda grande sobre la puerta, con luz.
    p.box(-0.9, 0.9, 3.55, 5.25, zf - 0.05, zf + 0.7, "Corteza")
    ring(p, (0.0, 4.4, zf - 0.07), "z", 0.72, 0.18, 0.07, 16, "Viga")
    disc(p, (0.0, 4.4, zf - 0.04), "z", 0.66, 0.03, 16, "LuzMiel")
    p.box(-0.66, 0.66, 4.37, 4.43, zf - 0.11, zf - 0.07, "Viga")
    p.box(-0.03, 0.03, 3.74, 5.06, zf - 0.11, zf - 0.07, "Viga")
    # Ventanita lateral y otra alta al oeste.
    for (a, y, r) in ((math.radians(215), 2.6, 0.38), (math.radians(160), 6.0, 0.32)):
        c, s_ = math.cos(a), math.sin(a)
        center = (2.72 * c, y, 2.72 * s_)
        p.blob(center, r + 0.18, "Viga", scale=(1, 1, 1), seed=230, subdivisions=1, smooth=False, jitter=0.0)
        p.blob((2.86 * c, y, 2.86 * s_), r, "LuzMiel", scale=(1, 1, 1), seed=231, subdivisions=1, smooth=False, jitter=0.0)
    # Estantería con libros apoyada en el tronco (a la izquierda de la puerta), cajas y macetas.
    p.push(-2.35, 0.0, -2.3, 0)
    p.box(-0.75, 0.75, 0.0, 1.55, -0.2, 0.2, "MaderaCalida")
    books = ("Estandarte", "TejadoPip", "PinturaVerde", "Barro", "Lona", "FlorVioleta", "Bronce")
    for row, y in enumerate((0.12, 0.6, 1.08)):
        p.box(-0.7, 0.7, y - 0.04, y, -0.24, 0.18, "Viga")
        u, k = -0.66, 0
        while u < 0.62:
            bw = 0.08 + ((row * 3 + k) % 3) * 0.03
            bh = 0.28 + ((row + k * 2) % 4) * 0.04
            p.box(u, u + bw, y, y + bh, -0.24, -0.06, books[(row * 2 + k) % len(books)])
            u += bw + 0.015
            k += 1
    p.pop()
    crate(p, -3.3, -3.4, 0.45, mat="Caja")
    crate(p, -3.0, -3.95, 0.36, y=0.0, yaw=0.4)
    for (x, z) in ((2.4, -3.6), (-1.9, -4.5)):
        p.frustum((x, 0, z), (0, 1, 0), 0.18, 0.22, 0.3, 10, "Barro")
        flower_heap(p, x, 0.3, z, 0.24, ("FlorVioleta", "FlorBlanca", "FlorRosa"), seed=int(x * 10), count=6)
    # Glicinas: cuelgan de las raíces altas y de las ramas sobre la portada.
    wisteria(p, [(-2.6, 0.6, -1.8), (-2.55, 2.4, -2.2), (-2.2, 3.6, -2.35), (-1.4, 4.4, -2.55)], seed=11, drop=0.7)
    wisteria(p, [(-1.0, 5.4, -2.6), (0.2, 5.6, -2.7), (1.2, 5.3, -2.6), (2.0, 4.6, -2.3)], seed=12, drop=0.55)
    wisteria(p, [(-3.6, 9.6, -3.2), (-4.6, 10.4, -3.6), (-5.6, 11.0, -3.4)], seed=13, drop=1.1)
    wisteria(p, [(3.4, 9.8, -3.0), (4.4, 10.6, -3.4)], seed=14, drop=0.9)
    for i, (x, z) in enumerate(((3.1, -2.4), (-3.6, -1.2), (3.6, 1.0), (1.8, -3.9))):
        p.frustum((x, 0.0, z), (0, 1, 0), 0.06, 0.05, 0.2, 6, "FlorBlanca")
        p.blob((x, 0.24, z), 0.17, "Estandarte", scale=(1, 0.5, 1), seed=240 + i, subdivisions=1, jitter=0.0)

    q = piece("Biblioteca_Arbol_Copa")
    q.blob((0.0, 13.6, 0.0), 6.2, "Copa", scale=(1.25, 0.62, 1.25), seed=299, jitter=0.1, subdivisions=3)
    n = 34
    for i in range(n):
        t = (i + 0.5) / n
        y = 1.0 - 1.5 * t
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + 0.3
        wob = 0.85 + 0.3 * (0.5 + 0.5 * math.sin(i * 12.9898))
        q.blob((math.cos(a) * r * 7.4, 14.0 + y * 3.8, math.sin(a) * r * 7.4), 2.5 * wob, "CopaClara" if y > 0.1 else "Copa",
               scale=(1, 0.88, 1), seed=300 + i, jitter=0.1, subdivisions=2)
    for i in range(10):
        a = i * 2 * math.pi / 10 + 0.15
        q.blob((8.6 * math.cos(a), 10.4, 8.6 * math.sin(a)), 1.5, "Copa", scale=(1, 0.8, 1), seed=380 + i, jitter=0.1, subdivisions=2)


def timber_face(face, u0, u1, h, plinth=0.35, rails=(1.3,), posts=1.2, holes=(), mat="Viga"):
    """Entramado de vigas sobre una cara de muro: postes, solera, carreras y riostras, sin tapar los huecos."""
    bw = 0.14

    def clear(a, b, y0, y1):
        return all(b < ha or a > hb or y1 < hy0 or y0 > hy1 for (ha, hb, hy0, hy1) in holes)

    face.beam(u0 - 0.03, u0 + bw, 0.0, h, mat)
    face.beam(u1 - bw, u1 + 0.03, 0.0, h, mat)
    face.beam(u0, u1, h - bw, h, mat)
    face.block(u0 - 0.04, u1 + 0.04, 0.0, plinth, -0.01, 0.06, "PiedraMolino")
    for y in (plinth,) + tuple(rails):
        a = u0 + bw
        for (ha, hb, hy0, hy1) in sorted(holes) + [(u1 - bw, u1, -1, 99)]:
            if hy0 <= y + bw and hy1 >= y and ha - a > 0.05:
                face.beam(a, ha, y, y + bw * 0.9, mat)
                a = hb
            elif hy0 > y + bw or hy1 < y:
                continue
            a = max(a, hb)
        if u1 - bw - a > 0.05:
            face.beam(a, u1 - bw, y, y + bw * 0.9, mat)
    n = max(1, round((u1 - u0) / posts))
    bands = [plinth] + list(rails) + [h - bw]
    for i in range(1, n):
        u = u0 + (u1 - u0) * i / n
        for (y0, y1) in zip(bands, bands[1:]):
            if clear(u - bw / 2, u + bw / 2, y0, y1):
                face.beam(u - bw / 2, u + bw / 2, y0 + 0.1, y1, mat)
    for (y0, y1) in zip(bands, bands[1:]):
        for s_, end in ((1, u0 + bw), (-1, u1 - bw)):
            reach = min(0.9, (u1 - u0) / n - bw)
            a, b = (end, y0 + 0.12), (end + s_ * reach, y1)
            if clear(min(a[0], b[0]), max(a[0], b[0]), a[1], b[1]):
                face.strut(a, b, 0.11, mat)


def mill_house():
    """Molino de entramado (v4), como en la referencia: un anexo bajo con la puerta en su hastial (el vestíbulo)
    y la casa alta de dos plantas con la rueda (el cuarto de mantenimiento). Coordenadas del molino de Unity:
    puerta en el origen, dentro hacia +z, muros en x ±4,05 y z −0,125 … 14,125, divisoria en z = 7,6.
    Cada muro es una pieza (se ocultan por separado en ISO); los tejados van juntos."""
    t, H1, H2, split = 0.25, 3.2, 4.8, 7.6
    x0, x1, z0, z1 = -4.05, 4.05, -0.125, 14.125

    # Fachada del anexo (hastial oeste) con la puerta.
    p = piece("Molino_Fachada")
    p.box(x0, -0.55, 0, H1, z0, z0 + t, "Enlucido")
    p.box(0.55, x1, 0, H1, z0, z0 + t, "Enlucido")
    p.box(-0.55, 0.55, 1.9, H1, z0, z0 + t, "Enlucido")
    p.hull([(x, y, z) for z in (z0, z0 + t) for (x, y) in ((x0, H1), (x1, H1), (0.0, H1 + 2.1))], "Enlucido")
    F = Face(p, "z", -1, z0)
    timber_face(F, x0, x1, H1, holes=((-0.68, 0.68, 0.0, 2.02), (-2.9, -1.9, 1.05, 1.75), (1.9, 2.9, 1.05, 1.75)))
    F.beam(-0.7, -0.55, 0.0, 2.05)
    F.beam(0.55, 0.7, 0.0, 2.05)
    F.beam(-0.7, 0.7, 1.9, 2.05)
    for u in (-2.4, 2.4):
        F.window(u, 1.4, 0.7, 0.55)
        shutters(F, u, 1.4, 0.7, 0.55, "PinturaVerde")
    gy = H1 + 0.75
    F.window(0.0, gy, 0.45, 0.45, sill=False)
    F.beam(-0.07, 0.07, gy + 0.3, H1 + 2.0)
    for s_ in (-1, 1):
        F.strut((s_ * 3.6, H1 + 0.05), (s_ * 0.35, gy - 0.1), 0.12)
    # Cartel de la rueda y farol junto a la puerta.
    F.block(-1.65, -0.95, 2.2, 2.62, 0.06, 0.1, "MaderaCalida")
    ring(p, (-1.3, 2.41, z0 - 0.12), "z", 0.14, 0.04, 0.02, 10, "Viga")
    F.block(0.95, 1.05, 1.95, 2.0, 0.0, 0.22, "Hierro")
    F.block(0.9, 1.1, 1.65, 1.95, 0.12, 0.3, "LuzMiel")
    # Sacos y leña junto a la entrada.
    for i, (u, d) in enumerate(((-3.2, 0.45), (-2.7, 0.6), (3.1, 0.5))):
        p.blob((u, 0.28, z0 - d), 0.3, "Lona", scale=(1, 0.95, 0.8), seed=400 + i, subdivisions=2, jitter=0.08)

    # Muro norte (bosque): anexo bajo y casa alta.
    for name, xa, xb, sign, plane in (("Molino_Muro_Norte", x0, x0 + t, -1, x0), ("Molino_Muro_Rio", x1 - t, x1, 1, x1)):
        q = piece(name)
        q.box(xa, xb, 0, H1, z0, split, "Enlucido")
        q.box(xa, xb, 0, H2, split, z1, "Enlucido")
        W = Face(q, "x", sign, plane)
        # u recorre z; en la cara +x el sentido de u es el mismo (Face usa la coordenada directa).
        if name == "Molino_Muro_Norte":
            holes_low = ((3.3, 4.3, 1.05, 1.75),)
            timber_face(W, z0, split, H1, holes=holes_low)
            W.window(3.8, 1.4, 0.7, 0.55)
            holes_high = ((8.9, 9.9, 1.05, 1.75), (11.9, 12.9, 1.05, 1.75), (8.9, 9.9, 3.25, 3.95), (11.9, 12.9, 3.25, 3.95))
            timber_face(W, split, z1, H2, rails=(1.3, 2.75), holes=holes_high)
            for u in (9.4, 12.4):
                W.window(u, 1.4, 0.7, 0.55)
                W.window(u, 3.6, 0.7, 0.55)
                shutters(W, u, 3.6, 0.7, 0.55, "PinturaVerde")
        else:
            holes_low = ((3.3, 4.3, 1.05, 1.75),)
            timber_face(W, z0, split, H1, holes=holes_low)
            W.window(3.8, 1.4, 0.7, 0.55)
            flower_box(W, 3.8, 1.4 - 0.275, 0.72, seed=7)
            # Junto a la rueda el muro es de piedra (el cojinete del eje); arriba, entramado con ventanas.
            q.box(xb, xb + 0.3, 0.0, 2.6, 8.6, 12.6, "PiedraMolino")
            q.box(xb + 0.3, xb + 0.55, 1.25, 1.95, 10.25, 10.95, "Hierro")
            holes_high = ((8.6, 12.6, 0.0, 2.65), (13.0, 13.9, 1.05, 1.75), (9.1, 10.1, 3.25, 3.95), (11.6, 12.6, 3.25, 3.95))
            timber_face(W, split, z1, H2, rails=(1.3, 2.75), holes=holes_high)
            for u in (9.6, 12.1):
                W.window(u, 3.6, 0.7, 0.55)
                flower_box(W, u, 3.6 - 0.275, 0.72, seed=int(u))
        W.beam(split - 0.07, split + 0.07, 0.0, H2)

    # Hastial este de la casa alta.
    e = piece("Molino_Muro_Fondo")
    e.box(x0, x1, 0, H2, z1 - t, z1, "Enlucido")
    e.hull([(x, y, z) for z in (z1 - t, z1) for (x, y) in ((x0, H2), (x1, H2), (0.0, H2 + 2.8))], "Enlucido")
    E = Face(e, "z", 1, z1)
    holes = ((-2.9, -1.9, 1.05, 1.75), (1.9, 2.9, 1.05, 1.75), (-0.5, 0.5, 3.25, 3.95))
    timber_face(E, x0, x1, H2, rails=(1.3, 2.75), holes=holes)
    for u in (-2.4, 2.4):
        E.window(u, 1.4, 0.7, 0.55)
    E.window(0.0, 3.6, 0.7, 0.55)
    shutters(E, 0.0, 3.6, 0.7, 0.55, "PinturaVerde")
    E.window(0.0, H2 + 1.0, 0.45, 0.45, sill=False)
    for s_ in (-1, 1):
        E.strut((s_ * 3.6, H2 + 0.05), (s_ * 0.35, H2 + 0.85), 0.12)

    # Tejados: el del anexo, el de la casa alta, su hastial sobre el anexo y la chimenea.
    r = piece("Molino_Tejado")
    gable_roof(r, "z", z0, split, x1, H1, 2.1, 0.42, 0.35, 0.16, "Tejado", "Viga")
    gable_roof(r, "z", split, z1, x1, H2, 2.8, 0.42, 0.35, 0.16, "Tejado", "Viga")
    r.box(x0, x1, H1, H2, split - 0.13, split + 0.13, "Enlucido")
    r.hull([(x, y, z) for z in (split - 0.13, split + 0.13) for (x, y) in ((x0, H2), (x1, H2), (0.0, H2 + 2.8))], "Enlucido")
    G = Face(r, "z", -1, split - 0.13)
    G.beam(x0, x1, H2 - 0.14, H2)
    G.window(0.0, H2 + 1.0, 0.45, 0.45, sill=False)
    for s_ in (-1, 1):
        G.strut((s_ * 3.6, H2 + 0.05), (s_ * 0.35, H2 + 0.85), 0.12)
    chimney(r, -2.0, 12.6, H2 + 1.0, H2 + 3.6, size=0.6)


def aqueduct():
    """Acueducto del molino (v4): artesa robusta de tablas claras con zunchos, caballetes de vigas con riostras y
    zapatas de piedra (la zapata va aparte, a ras de suelo), y la toma de piedra con compuerta en la presa."""
    p = piece("Canal_Tramo")
    half, w, d = 1.52, 0.45, 0.48
    p.box(-half, half, -0.1, 0.0, -w, w, "MaderaCalida")
    for s_ in (-1, 1):
        p.box(-half, half, 0.0, d, min(s_ * (w - 0.07), s_ * w), max(s_ * (w - 0.07), s_ * w), "MaderaCalida")
        p.box(-half, half, d - 0.02, d + 0.06, min(s_ * (w - 0.1), s_ * (w + 0.04)), max(s_ * (w - 0.1), s_ * (w + 0.04)), "Viga")
    for x in (-half + 0.15, 0.0, half - 0.15):
        p.box(x - 0.05, x + 0.05, -0.14, d + 0.04, -w - 0.05, w + 0.05, "Hierro" if x == 0.0 else "Viga")

    t = piece("Canal_Caballete")
    for s_ in (-1, 1):
        t.hull([(dx, y, z) for dx in (-0.09, 0.09) for (y, z) in ((-0.14, s_ * 0.42), (-4.5, s_ * 0.8)) for z in (z - 0.09, z + 0.09)], "Viga")
    t.box(-0.1, 0.1, -0.3, -0.12, -0.75, 0.75, "Viga")
    for y in (-1.6, -3.2):
        t.box(-0.06, 0.06, y - 0.08, y, -0.95, 0.95, "Viga")
    for (ya, yb) in ((-0.3, -1.6), (-1.6, -3.2), (-3.2, -4.4)):
        za, zb = 0.42 + 0.38 * (-ya - 0.14) / 4.36, 0.42 + 0.38 * (-yb - 0.14) / 4.36
        for s_ in (-1, 1):
            t.hull([(dx, y, z) for dx in (-0.04, 0.04) for (y, z) in ((ya, s_ * za), (yb, -s_ * zb)) for z in (z - 0.05, z + 0.05)], "Viga")

    f = piece("Canal_Zapata")
    for s_ in (-1, 1):
        f.box(-0.32, 0.32, -0.4, 0.28, s_ * 0.8 - 0.32, s_ * 0.8 + 0.32, "PiedraMolino")
        f.box(-0.36, 0.36, 0.28, 0.36, s_ * 0.8 - 0.36, s_ * 0.8 + 0.36, "PiedraBlanca")

    g = piece("Canal_Toma")
    # Presa de piedra que cruza el arroyo (a lo largo de z) y caseta de la compuerta en su extremo oeste (−z).
    g.box(-0.5, 0.5, -1.2, 0.35, -2.4, 2.4, "PiedraMolino")
    g.box(-0.55, 0.55, 0.35, 0.45, -2.45, 2.45, "PiedraBlanca")
    g.box(-1.1, 0.6, -1.2, 1.6, -3.2, -1.9, "PiedraMolino")
    g.box(-1.15, 0.65, 1.6, 1.7, -3.25, -1.85, "PiedraBlanca")
    for z in (-2.85, -2.25):
        g.box(-1.35, -1.15, 0.2, 2.6, z - 0.08, z + 0.08, "Viga")
    g.box(-1.4, -1.1, 2.5, 2.66, -3.05, -2.05, "Viga")
    ring(g, (-1.25, 2.95, -2.55), "x", 0.3, 0.06, 0.03, 12, "Hierro")
    g.box(-1.29, -1.21, 2.66, 2.95, -2.57, -2.53, "Hierro")
    for i in range(7):
        g.blob((0.5 + (i % 2) * 0.3, -0.3, -2.0 + i * 0.66), 0.42, "Roca", scale=(1.1, 0.7, 1), seed=420 + i, subdivisions=1, smooth=False)
    for i in range(5):
        g.blob((0.75, 0.32, -1.6 + i * 0.8), 0.16, "FlorBlanca", scale=(1.2, 0.4, 1.4), seed=430 + i, subdivisions=1, jitter=0.0)


great_library()
mill_house()
aqueduct()

# ---------------------------------------------------------------- escena, exportación y vista previa

materials = {}
for name, color in MATERIALS.items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9
    materials[name] = mat

collection = bpy.data.collections.new("Kit Valdara")
bpy.context.scene.collection.children.link(collection)
stats = []
column, row_depth, cursor_x, cursor_y = 0, 0.0, 0.0, 0.0
for p in pieces:
    mesh = bpy.data.meshes.new(p.name)
    p.bm.to_mesh(mesh)
    p.bm.free()
    for name in p.mats:
        mesh.materials.append(materials[name])
    obj = bpy.data.objects.new(p.name, mesh)
    collection.objects.link(obj)
    # Rejilla solo para ver el kit en Blender; Unity usa las mallas y no estas posiciones.
    size = max(mesh.vertices[i].co.x for i in range(len(mesh.vertices))) - min(v.co.x for v in mesh.vertices)
    depth = max(v.co.y for v in mesh.vertices) - min(v.co.y for v in mesh.vertices)
    obj.location = (cursor_x + size / 2, cursor_y, 0)
    cursor_x += size + 1.5
    row_depth = max(row_depth, depth)
    column += 1
    if column == 6:
        column, cursor_x, cursor_y = 0, 0.0, cursor_y - row_depth - 2.5
        row_depth = 0.0
    stats.append((p.name, len(mesh.polygons), sum(len(f.vertices) - 2 for f in mesh.polygons)))

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

bpy.ops.export_scene.fbx(
    filepath=FBX_PATH,
    use_selection=False,
    object_types={"MESH"},
    mesh_smooth_type="FACE",
    apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z",
    axis_up="Y",
    bake_space_transform=True,
    bake_anim=False,
)

for name, faces, tris in stats:
    print(f"[kit] {name}: {tris} triángulos")
print(f"[kit] total: {sum(s[2] for s in stats)} triángulos en {len(stats)} piezas")

if PREVIEW_PATH:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_object_outline = True
    scene.display.shading.show_cavity = False
    scene.render.resolution_x, scene.render.resolution_y = 1800, 1100
    cam_data = bpy.data.cameras.new("Vista")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("Vista", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    shown = [o for o in collection.objects if PREVIEW_ONLY is None or o.name.startswith(PREVIEW_ONLY)]
    for o in collection.objects:
        o.hide_render = o not in shown
    world = bpy.data.worlds.new("Fondo")
    world.color = (0.30, 0.38, 0.26)
    scene.world = world
    if PREVIEW_ONLY:
        # Las piezas pedidas, en fila de lado a lado de la imagen; las mitades de un mismo edificio, juntas.
        # (El .blend y el FBX ya están guardados: esto solo cambia la vista.)
        across = Vector((-1.0, 1.0, 0.0)).normalized()
        cursor, groups = 0.0, {}
        for o in shown:
            base = o.name.rsplit("_", 1)[0] if o.name.endswith(("_Fachada", "_Trasera", "_Tronco", "_Copa")) else o.name
            if base not in groups:
                radius = max(max(abs(v.co.x), abs(v.co.y)) for v in o.data.vertices)
                cursor += radius
                groups[base] = across * cursor
                cursor += radius + 0.6
            o.location = groups[base]
        bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in shown for c in o.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    center = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(c.z for c in corners) / 2))
    # Como la cámara ISO del juego: desde el suroeste de Unity (en Blender, +x +y), 35° de elevación.
    direction = Vector((1, 1, math.tan(math.radians(35)) * math.sqrt(2))).normalized()
    cam.location = center + direction * 80
    cam.rotation_euler = (math.radians(55), 0, math.radians(135))
    cam_data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys), max(c.z for c in corners) * 1.6) * 1.15
    cam_data.clip_end = 300
    scene.render.filepath = PREVIEW_PATH
    bpy.ops.render.render(write_still=True)
