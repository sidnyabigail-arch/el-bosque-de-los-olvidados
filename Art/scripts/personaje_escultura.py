"""Ayudas de los personajes de la segunda tanda (Lira, Timo…): escultura con campos de distancia por trozos, pintura de
bordes finos, clips con huesos añadidos, exportación y láminas de revisión.

Complementa a `personaje_base.py` y `personaje_detalles.py` sin cambiarlos. Las ayudas de campos salen de
`personaje_elio.py` (que no se puede importar: se ejecuta entero). La diferencia es `Campo`: cada pieza se calcula solo
en su caja, así caben decenas de mechones y dedos sin recorrer la rejilla entera.
"""

import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import personaje_base as base
from personaje_base import curva, suave, _giro_local

import personaje_detalles as detalles


# ---------------------------------------------------------------- campos de distancia


def mezcla(a, b, k):
    """Unión de dos campos con un filete de unos `k` metros (k pequeño deja un pliegue)."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def elipsoide(c, r, giro=None):
    """Campo de un elipsoide (distancia aproximada) y su caja."""
    c = Vector(c)
    m = giro.to_3x3().transposed() if giro is not None else None
    R = max(r)

    def f(X, Y, Z):
        x, y, z = X - c.x, Y - c.y, Z - c.z
        if m is not None:
            x, y, z = (m[0][0] * x + m[0][1] * y + m[0][2] * z, m[1][0] * x + m[1][1] * y + m[1][2] * z,
                       m[2][0] * x + m[2][1] * y + m[2][2] * z)
        k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
        k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
        return np.where(k0 < 1e-4, -min(r), k0 * (k0 - 1.0) / np.maximum(k1, 1e-6))
    return f, (c - Vector((R, R, R)), c + Vector((R, R, R)))


def tubo_campo(puntos, radios, pasos=4, aplana=None):
    """Campo de un tubo redondo por una curva, con un radio por punto. `aplana` = (eje unitario, factor): lo aprieta en
    esa dirección (mechones y dedos anchos y delgados)."""
    P = curva([Vector(p) for p in puntos], pasos)
    R = curva(list(radios), pasos)
    rm = max(R)
    lo = Vector((min(p.x for p in P) - rm, min(p.y for p in P) - rm, min(p.z for p in P) - rm))
    hi = Vector((max(p.x for p in P) + rm, max(p.y for p in P) + rm, max(p.z for p in P) + rm))

    def f(X, Y, Z):
        d = None
        for a, b, ra, rb in zip(P, P[1:], R, R[1:]):
            ab = b - a
            l2 = max(ab.length_squared, 1e-12)
            t = np.clip(((X - a.x) * ab.x + (Y - a.y) * ab.y + (Z - a.z) * ab.z) / l2, 0.0, 1.0)
            dx, dy, dz = X - a.x - ab.x * t, Y - a.y - ab.y * t, Z - a.z - ab.z * t
            q = dx * dx + dy * dy + dz * dz
            if aplana is not None:
                e, k = aplana
                s = dx * e[0] + dy * e[1] + dz * e[2]
                q = q + s * s * (1.0 / (k * k) - 1.0)
            dd = np.sqrt(q) - (ra + (rb - ra) * t)
            d = dd if d is None else np.minimum(d, dd)
        return d
    return f, (lo, hi)


class Campo:
    """Rejilla de distancias donde se van sumando piezas, cada una solo en su caja."""

    def __init__(self, caja, paso):
        self.paso = paso
        self.ejes = [np.arange(a, b + paso, paso, dtype=np.float32) for a, b in zip(*caja)]
        self.D = np.full([len(e) for e in self.ejes], 0.2, dtype=np.float32)

    def _sub(self, caja, margen):
        ii = []
        for e, a, b in zip(self.ejes, caja[0], caja[1]):
            i0 = int(np.searchsorted(e, a - margen))
            i1 = int(np.searchsorted(e, b + margen))
            ii.append(slice(max(0, i0), max(i0 + 1, i1)))
        s = tuple(ii)
        return s, np.meshgrid(*[e[k] for e, k in zip(self.ejes, s)], indexing="ij")

    def unir(self, pieza, k=0.006):
        f, caja = pieza
        s, (X, Y, Z) = self._sub(caja, k * 2 + self.paso * 3)
        if X.size:
            self.D[s] = mezcla(self.D[s], f(X, Y, Z).astype(np.float32), k)
        return self

    def restar(self, pieza, k=0.004):
        f, caja = pieza
        s, (X, Y, Z) = self._sub(caja, k * 2 + self.paso * 3)
        if X.size:
            self.D[s] = -mezcla(-self.D[s], f(X, Y, Z).astype(np.float32), k)
        return self

    def suelo(self, z, k=0.006):
        """Corta por abajo a la altura `z` (suelas planas)."""
        Z = self.ejes[2][None, None, :]
        self.D = -mezcla(-self.D, np.broadcast_to(Z - z, self.D.shape).astype(np.float32), k)
        return self

    def tallar(self, f):
        """Deforma el campo con f(X, Y, Z) → cuánto se suma (positivo hunde)."""
        X, Y, Z = np.meshgrid(*self.ejes, indexing="ij")
        self.D = self.D + f(X, Y, Z).astype(np.float32)
        return self

    def malla(self, p, nombre, mat, huesos, tris, mover=None, simetria=False):
        import openvdb
        g = openvdb.FloatGrid(0.2)
        g.copyFromArray(np.ascontiguousarray(self.D))
        pts, tri, quad = g.convertToPolygons(isovalue=0.0, adaptivity=0.0)
        origen = np.array([e[0] for e in self.ejes])
        me = bpy.data.meshes.new("_escultura")
        me.from_pydata((np.array(pts) * self.paso + origen).tolist(), [], np.array(tri).tolist() + np.array(quad).tolist())
        ob = bpy.data.objects.new("_escultura", me)
        bpy.context.scene.collection.objects.link(ob)
        sm = ob.modifiers.new("Alisar", "LAPLACIANSMOOTH")
        sm.iterations, sm.lambda_factor = 1, 0.15
        mod = ob.modifiers.new("Reducir", "DECIMATE")
        total = sum(len(q.vertices) - 2 for q in me.polygons)
        mod.ratio = min(1.0, tris / max(1, total))
        if simetria:
            mod.use_symmetry, mod.symmetry_axis = True, "X"
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m2 = ev.to_mesh()
        verts = [p.bm.verts.new((mover @ v.co) if mover is not None else v.co) for v in m2.vertices]
        caras = []
        for q in m2.polygons:
            try:
                caras.append(p.bm.faces.new([verts[i] for i in q.vertices]))
            except ValueError:
                pass
        ev.to_mesh_clear()
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        parte = p._parte(nombre, huesos)
        return p._cerrar(parte, verts, caras, mat)


# ---------------------------------------------------------------- pintura


def dist_poligono(pts):
    """(u, v) → distancia con signo a un polígono cerrado (negativa dentro)."""
    segs = list(zip(pts, pts[1:] + pts[:1]))

    def f(u, v):
        mejor, dentro = 1e9, False
        for (x0, y0), (x1, y1) in segs:
            dx, dy = x1 - x0, y1 - y0
            t = max(0.0, min(1.0, ((u - x0) * dx + (v - y0) * dy) / max(dx * dx + dy * dy, 1e-12)))
            mejor = min(mejor, math.hypot(u - x0 - dx * t, v - y0 - dy * t))
            if (y0 > v) != (y1 > v) and u < (x1 - x0) * (v - y0) / (y1 - y0) + x0:
                dentro = not dentro
        return -mejor if dentro else mejor
    return f


def suaviza(pts, pasos=4, cerrada=True):
    return [(v.x, v.y) for v in curva([Vector((a, b, 0.0)) for a, b in pts], pasos, cerrada)]


def afinar(p, parte, f, margen):
    """Parte en cuatro las caras cercanas a la línea f = 0 (a menos de `margen`): el borde pintado sale curvo."""
    caras = [c for c in parte.caras() if min(abs(f(parte.local(v.co))) for v in c.verts) < margen
             or abs(f(parte.local(c.calc_center_median()))) < margen]
    if not caras:
        return
    res = bmesh.ops.subdivide_edges(p.bm, edges=list({e for c in caras for e in c.edges}), cuts=1, use_grid_fill=True)
    # `subdivide_edges` invalida las referencias guardadas: se recogen los vértices de la pieza (una isla de la malla)
    # andando por las aristas. Por eso se afina la primera pieza del personaje, antes de hacer las demás.
    pila = [g for grupo in res.values() for g in grupo if isinstance(g, bmesh.types.BMVert)][:1]
    isla = set(pila)
    while pila:
        for e in pila.pop().link_edges:
            for w in e.verts:
                if w not in isla:
                    isla.add(w)
                    pila.append(w)
    parte.verts = list(isla)


def pintar_fino(p, parte, mat, f, margen=0.012, sobre=None):
    afinar(p, parte, f, margen)
    return p.pintar(parte, mat, f, sobre=sobre)


def ovalo(ax, ay, n=24, giro=0.0):
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = ax * math.cos(a), ay * math.sin(a)
        out.append((x * c - y * s, x * s + y * c))
    return out


# ---------------------------------------------------------------- dibujo sobre la superficie y piezas de gato


class Superficie:
    """Árbol de una pieza (o varias) ya terminada, para pegarle trazos, hojas y borlas sin rehacerlo en cada rayo."""

    def __init__(self, pj, partes):
        from mathutils.bvhtree import BVHTree
        partes = partes if isinstance(partes, (list, tuple)) else [partes]
        caras = [f for p in partes for f in p.caras()]
        verts = list({v for f in caras for v in f.verts})
        idx = {v: i for i, v in enumerate(verts)}
        self.arbol = BVHTree.FromPolygons([v.co.copy() for v in verts], [[idx[v] for v in f.verts] for f in caras])

    def rayo(self, origen, direccion, lejos=3.0):
        d = Vector(direccion).normalized()
        q, n, _i, _d = self.arbol.ray_cast(Vector(origen), d, lejos)
        if q is None:
            return None, None
        return q, (-n if n.dot(d) > 0 else n)

    def cerca(self, p, fuera=None):
        """Punto más cercano y su normal (hacia fuera si se da `fuera`, un punto interior de referencia)."""
        q, n, _i, _d = self.arbol.find_nearest(Vector(p))
        if fuera is not None and n.dot(q - Vector(fuera)) < 0:
            n = -n
        return q, n


def surco(pj, nombre, puntos, normales, anchos, mat, huesos, alza=0.0012):
    """Trazo plano de dos triángulos por tramo, con un ancho por punto (0 = punta): líneas pintadas."""
    n = len(puntos)
    izq, der = [], []
    for i in range(n):
        t = (Vector(puntos[min(i + 1, n - 1)]) - Vector(puntos[max(i - 1, 0)])).normalized()
        nn = Vector(normales[i]).normalized()
        lado = t.cross(nn).normalized() * max(anchos[i], 0.0002) * 0.5
        q = Vector(puntos[i]) + nn * alza
        izq.append(pj.bm.verts.new(q - lado))
        der.append(pj.bm.verts.new(q + lado))
    caras = [pj.bm.faces.new((izq[i], der[i], der[i + 1], izq[i + 1])) for i in range(n - 1)]
    for f, i in zip(caras, range(n - 1)):
        f.normal_update()
        if f.normal.dot(Vector(normales[i])) < 0:
            bmesh.ops.reverse_faces(pj.bm, faces=[f])
    parte = pj._parte(nombre, huesos)
    return pj._cerrar(parte, izq + der, caras, mat, recalcular=False)


def trazo_sobre(pj, nombre, sup, puntos, ancho, mat, huesos, centro, pasos=4, alza=0.0012, puntas=(0.0, 0.0)):
    """Línea pintada que sigue la superficie: los puntos se pegan al más cercano de `sup`."""
    P = curva([Vector(p) for p in puntos], pasos)
    Q = [sup.cerca(p, centro) for p in P]
    k = len(P) - 1
    an = []
    for i in range(k + 1):
        t = i / k
        a = ancho
        if t < 0.25:
            a = ancho * (puntas[0] + (1 - puntas[0]) * t / 0.25)
        elif t > 0.65:
            a = ancho * (puntas[1] + (1 - puntas[1]) * (1 - t) / 0.35)
        an.append(a)
    return surco(pj, nombre, [q for q, _ in Q], [n for _, n in Q], an, mat, huesos, alza)


def hoja_bordada(pj, nombre, sup, p, direccion, largo, ancho, mat, huesos, centro, alza=0.0016):
    """Hoja plana pegada a la tela (bordado): ocho triángulos."""
    q0, n = sup.cerca(p, centro)
    d = Vector(direccion)
    d = (d - n * d.dot(n)).normalized()
    lado = d.cross(n)
    contorno = [(0.0, 0.0), (0.28, 0.40), (0.55, 0.46), (0.80, 0.26), (1.0, 0.0), (0.80, -0.26), (0.55, -0.46), (0.28, -0.40)]
    vs = []
    for t, w in contorno:
        q, nn = sup.cerca(q0 + d * largo * t + lado * ancho * w, centro)
        vs.append(pj.bm.verts.new(q + nn * alza))
    q, nn = sup.cerca(q0 + d * largo * 0.5, centro)
    c = pj.bm.verts.new(q + nn * alza)
    caras = []
    for i in range(8):
        f = pj.bm.faces.new((vs[i], vs[(i + 1) % 8], c))
        f.normal_update()
        if f.normal.dot(n) < 0:
            bmesh.ops.reverse_faces(pj.bm, faces=[f])
        caras.append(f)
    parte = pj._parte(nombre, huesos)
    return pj._cerrar(parte, vs + [c], caras, mat, recalcular=False)


def borla(pj, nombre, p, abajo, largo, r, mat, huesos, mat_atado=None, seg=7):
    """Borla: nudo, atado y faldón de hilos."""
    p, d = Vector(p), Vector(abajo).normalized()
    pj.tubo(nombre, [p, p + d * largo * 0.10, p + d * largo * 0.22, p + d * largo * 0.80, p + d * largo],
            [r * 0.40, r * 0.66, r * 0.46, r * 1.0, r * 0.82], mat, huesos, seg=seg, pasos=1, tapas=("plana", "plana"))
    if mat_atado:
        pj.tubo(f"{nombre}A", [p + d * largo * 0.26, p + d * largo * 0.38], [r * 0.70, r * 0.66], mat_atado, huesos, seg=seg, pasos=1, tapas=("plana", "plana"))


def oreja_gato(pj, nombre, A, B, T, mat, mat_dentro, huesos, hondo=0.20, espalda=0.16, curva_a=0.02, curva_b=0.05, canto=0.16, raiz=0.22,
               filas=9, cols=10, punta=0.10, recoge=0.45):
    """Oreja de gato: cuenco entre la base `A`–`B` y la punta `T`, con el canto redondo y el fondo de otro color.

    `hondo` y `espalda` = cuánto se hunde la copa y se abomba el dorso (fracción del ancho en cada altura); `curva_a/b` =
    cuánto se abomba cada borde (m); `canto` = ancho del borde de pelo (fracción); `raiz` = cuánto sigue por debajo de la
    base y `recoge` cuánto se estrecha ahí; `punta` = redondez de la punta (fracción del ancho de la base)."""
    A, B, T = Vector(A), Vector(B), Vector(T)
    eje = (T - (A + B) * 0.5)
    n = (B - A).cross(eje).normalized()
    if n.y > 0:                                            # la copa mira hacia delante
        n = -n
    u = (B - A).normalized()
    pa = n.cross(T - A).normalized()
    pa = pa if pa.dot(A - B) > 0 else -pa
    pb = n.cross(T - B).normalized()
    pb = pb if pb.dot(B - A) > 0 else -pb
    ancho0 = (B - A).length
    vs_ = [-raiz] + [k / (filas - 1) for k in range(filas - 1)] + [0.94, 0.975, 0.993, 1.0]
    delante, detras, bordes = [], [], []
    M = cols
    tt = [0.0, canto * 0.5, canto] + [canto + (1 - 2 * canto) * k / (M - 4) for k in range(1, M - 4)] + [1 - canto, 1 - canto * 0.5, 1.0]
    for v in vs_:
        sv = max(0.0, v)
        red = ancho0 * punta * 0.5 * math.sqrt(max(0.0, sv)) * math.sqrt(max(0.0, 1.0 - sv ** 3))
        a = A + (T - A) * v + pa * (curva_a * math.sin(math.pi * sv) + red)
        b = B + (T - B) * v + pb * (curva_b * math.sin(math.pi * sv) + red)
        if v < 0:                                          # la raíz se recoge hacia dentro, para no asomar por detrás
            m_ = (a + b) * 0.5
            a, b = a.lerp(m_, recoge * -v / raiz), b.lerp(m_, recoge * -v / raiz)
        w = (b - a).length
        fd, ft = [], []
        for t in tt:
            q = a.lerp(b, t)
            s = math.sin(math.pi * t)
            copa = suave(canto * 0.45, 0.5, min(t, 1 - t))
            fd.append(pj.bm.verts.new(q + n * (0.010 * suave(0, canto * 0.5, min(t, 1 - t)) * min(1.0, w / 0.05) - hondo * w * copa)))
            ft.append(pj.bm.verts.new(q - n * (espalda * w * s ** 0.7 + hondo * w * copa * 0.55 + 0.004 * s)) if 0 < t < 1 else fd[-1])
        delante.append(fd)
        detras.append(ft)
    caras_d, caras_t, dentro = [], [], set()
    for j in range(len(vs_) - 1):
        for k in range(len(tt) - 1):
            f = pj.bm.faces.new((delante[j][k], delante[j][k + 1], delante[j + 1][k + 1], delante[j + 1][k]))
            caras_d.append(f)
            if canto - 1e-6 <= tt[k] and tt[k + 1] <= 1 - canto + 1e-6 and vs_[j + 1] < 0.93:
                dentro.add(f)
            q = []
            for w_ in (detras[j][k + 1], detras[j][k], detras[j + 1][k], detras[j + 1][k + 1]):
                if w_ not in q:
                    q.append(w_)
            if len(q) >= 3:
                caras_t.append(pj.bm.faces.new(q))
    for f in caras_d:
        f.normal_update()
    if sum(f.normal.dot(n) for f in caras_d) < 0:
        bmesh.ops.reverse_faces(pj.bm, faces=caras_d)
    for f in caras_t:
        f.normal_update()
    if sum(f.normal.dot(n) for f in caras_t) > 0:
        bmesh.ops.reverse_faces(pj.bm, faces=caras_t)
    parte = pj._parte(nombre, huesos)
    verts = list({v for fila in delante + detras for v in fila})
    pj._cerrar(parte, verts, caras_d + caras_t, mat, recalcular=False)
    i = pj._mat(mat_dentro)
    for f in dentro:
        f.material_index = i
    parte.normal = n
    return parte


def _ejes_polo(polo):
    P = Vector(polo).normalized()
    U = P.cross(Vector((0, 0, 1)))
    U = U.normalized() if U.length > 1e-4 else Vector((1, 0, 0))
    return P, U, P.cross(U)


def surcos_bola(centro, polo, n, giro=0.0, fase=0.0, hondo=0.0085, ancho=0.0065, relleno=0.003, peso=None):
    """Para `Campo.tallar`: `n` surcos en meridianos alrededor de `polo`, con `giro` de espiral (moños, pelo recogido).
    `peso(X, Y, Z)` de 0 a 1 limita la zona."""
    centro = Vector(centro)
    P, U, V = _ejes_polo(polo)

    def talla(X, Y, Z):
        x, y, z = X - centro.x, Y - centro.y, Z - centro.z
        h = np.sqrt(x * x + y * y + z * z) + 1e-6
        a = np.arccos(np.clip((x * P.x + y * P.y + z * P.z) / h, -1, 1))
        f = np.arctan2(x * V.x + y * V.y + z * V.z, x * U.x + y * U.y + z * U.z)
        t = f / (2 * math.pi) * n + giro * a + fase
        d = np.abs(t - np.round(t)) * 2 * math.pi / n * np.sin(a) * h              # distancia al surco, en metros
        w = np.clip(np.sin(a) * 1.6, 0.0, 1.0)
        if peso is not None:
            w = w * peso(X, Y, Z)
        return (hondo * np.exp(-(d / ancho) ** 2) - relleno) * w
    return talla


def lineas_bola(pj, nombre, sup, centro, polo, n, mat, huesos, giro=0.0, fase=0.0, a0=16.0, a1=140.0, pasos=11, grueso=0.0026, alza=0.0018, filtro=None):
    """Línea pintada en el fondo de cada surco de `surcos_bola`. `filtro(punto)` descarta puntos."""
    centro = Vector(centro)
    P, U, V = _ejes_polo(polo)
    for k in range(n):
        pts, nrm = [], []
        for j in range(pasos):
            a = math.radians(a0 + (a1 - a0) * j / (pasos - 1))
            f = 2 * math.pi * (k - giro * a - fase) / n
            d = P * math.cos(a) + (U * math.cos(f) + V * math.sin(f)) * math.sin(a)
            q, n_ = sup.rayo(centro + d * 0.5, -d)
            if q is None or (filtro is not None and not filtro(q)):
                continue
            pts.append(q)
            nrm.append(n_)
        if len(pts) >= 3:
            m = len(pts) - 1
            surco(pj, f"{nombre}{k}", pts, nrm, [grueso * max(0.0, math.sin(math.pi * (j + 0.3) / (m + 0.6))) ** 0.5 for j in range(m + 1)], mat, huesos, alza)


# ---------------------------------------------------------------- clips


def con_huesos(renombrar, construye):
    """Ejecuta los clips de la base cambiando nombres de hueso (p. ej. {"Oreja": "Antena"})."""
    original = base.accion

    def nueva(rig, nombre, largo, claves, ciclo):
        out = {}
        for f, pose in claves.items():
            q = {}
            for h, v in pose.items():
                for a, b in renombrar.items():
                    if h.startswith(a):
                        h = b + h[len(a):]
                q[h] = v
            out[f] = q
        return original(rig, nombre, largo, out, ciclo)
    base.accion = nueva
    try:
        return construye()
    finally:
        base.accion = original


def anadir_claves(rig, act, claves):
    """Añade claves {fotograma: pose} a una acción ya hecha (huesos que la base no anima)."""
    rig.animation_data_create()
    rig.animation_data.action = act
    if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None and len(act.slots):
        rig.animation_data.action_slot = act.slots[0]
    previo = {}
    for f in sorted(claves):
        for n, g in claves[f].items():
            b = rig.pose.bones[n]
            b.rotation_mode = "QUATERNION"
            q = _giro_local(b, g)
            if n in previo and previo[n].dot(q) < 0:
                q.negate()
            previo[n] = q
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=f, group=n)
    return act


def vaiven(largo, ciclos, poses, paso=3):
    """Claves senoidales en bucle: `poses` = {hueso: (eje, amplitud, desfase en vueltas)}."""
    claves = {}
    for f in list(range(0, largo, paso)) + [largo]:
        claves[f] = {h: {e: a * math.sin(2 * math.pi * (f * ciclos / largo + d))} for h, (e, a, d) in poses.items()}
    return claves


def fijar_pose(rig, pose):
    """Pone una pose {hueso: {eje: grados}} sin acción, para renderizar."""
    if rig.animation_data:
        rig.animation_data.action = None
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    for n, g in pose.items():
        if n in rig.pose.bones:
            rig.pose.bones[n].rotation_quaternion = _giro_local(rig.pose.bones[n], g)
    bpy.context.view_layer.update()


def islas_rigidas(malla, clave, referencia):
    """Cada isla de material `clave` (borlas) toma los pesos del vértice de `referencia` más cercano a su punto más alto:
    cuelga de la tela sin deformarse."""
    from mathutils.kdtree import KDTree
    me = malla.data
    idx = {m.name.split(".")[0]: i for i, m in enumerate(me.materials)}
    vecinos, dentro, ref = {}, set(), set()
    for q in me.polygons:
        if q.material_index == idx[clave]:
            vs = list(q.vertices)
            dentro.update(vs)
            for a, b in zip(vs, vs[1:] + vs[:1]):
                vecinos.setdefault(a, set()).add(b)
                vecinos.setdefault(b, set()).add(a)
        elif q.material_index == idx[referencia]:
            ref.update(q.vertices)
    ref = sorted(ref)
    kd = KDTree(len(ref))
    for k, i in enumerate(ref):
        kd.insert(me.vertices[i].co, k)
    kd.balance()
    vistos = set()
    for i in dentro:
        if i in vistos:
            continue
        isla, pila = [], [i]
        vistos.add(i)
        while pila:
            j = pila.pop()
            isla.append(j)
            for w in vecinos[j]:
                if w not in vistos:
                    vistos.add(w)
                    pila.append(w)
        alto = max(isla, key=lambda j: me.vertices[j].co.z)
        _co, k, _d = kd.find(me.vertices[alto].co)
        pesos = [(g.group, g.weight) for g in me.vertices[ref[k]].groups]
        for g in malla.vertex_groups:
            g.remove(isla)
        for g, w in pesos:
            malla.vertex_groups[g].add(isla, w, "REPLACE")


# ---------------------------------------------------------------- guardar, exportar y láminas


def guardar_y_exportar(rig, malla, blend, rutas_fbx):
    os.makedirs(os.path.dirname(os.path.abspath(blend)), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    base.reposo_rig(rig)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend))
    for r in rutas_fbx:
        base.exportar_fbx(rig, malla, os.path.abspath(r))


def laminas(estudio, rig, nombre, hoja_png, hoja, recortes, carpeta, escala=2, columnas=2, elevacion=0.0):
    """Comparación hoja | modelo, contorno superpuesto y recortes a `escala`; la lámina final es la comparación."""
    os.makedirs(carpeta, exist_ok=True)
    base.reposo_rig(rig)
    for m in bpy.data.materials:                 # la pintura de la hoja es mate: sin brillo
        bsdf = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
        if bsdf:
            bsdf.inputs["Specular IOR Level"].default_value = 0.0
    vistas, vx = {}, {}
    for k, out in ((1, vistas), (escala, vx)):
        for vista, giro in base.HOJA_VISTAS:
            ruta = os.path.join(carpeta, f"{nombre.lower()}_{vista}_x{k}.png")
            elev = elevacion.get(vista, 0.0) if isinstance(elevacion, dict) else elevacion
            estudio.vista(ruta, 512 * k, hoja["alto"] * k, hoja["px_por_m"] * k, suelo_px=hoja["suelo"] * k, giro=hoja.get("giros", {}).get(vista, giro),
                          elevacion=elev)
            out[vista] = ruta
    base.montar_comparacion(hoja_png, vistas, hoja, os.path.join(carpeta, "final.jpg"),
                            superpuesta=os.path.join(carpeta, "contorno.jpg"))
    detalles.panel_detalles(hoja_png, vx, hoja, recortes, os.path.join(carpeta, "detalles.jpg"), escala=escala, columnas=columnas)
    for r in list(vistas.values()) + list(vx.values()):
        os.remove(r)


__all__ = [n for n in dir() if not n.startswith("_")]
