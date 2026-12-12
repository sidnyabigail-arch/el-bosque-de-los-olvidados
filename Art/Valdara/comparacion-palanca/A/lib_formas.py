"""Formas por código para la viñeta de la palanca del molino (artista A).

Todo se construye en coordenadas de mundo (metros, Z arriba, muro en y = 0, cuarto hacia -Y) con bmesh,
sobre un acumulador `Forma` por objeto. Los primitivos son sólidos cerrados; las normales se recalculan
hacia fuera y las UV son una proyección cúbica por cara (metros), con eje de veta opcional.
"""
import bpy
import bmesh
import math
from math import pi, sin, cos, radians
from mathutils import Vector, Matrix, Euler

COL = None
EJES = {"x": 0, "y": 1, "z": 2}


def init_coleccion(nombre="Vineta_Palanca"):
    global COL
    COL = bpy.data.collections.new(nombre)
    bpy.context.scene.collection.children.link(COL)
    return COL


def _matriz(rot):
    if rot is None:
        return Matrix.Identity(3)
    if isinstance(rot, Matrix):
        return rot.to_3x3()
    return Euler(rot, "XYZ").to_matrix()


def base_ortonormal(eje, ref=None):
    """Devuelve (u, w, e): e = eje normalizado; u, w perpendiculares a él."""
    e = Vector(eje).normalized()
    if ref is None:
        ref = Vector((0, 0, 1)) if abs(e.z) < 0.9 else Vector((1, 0, 0))
    u = e.cross(ref).normalized()
    w = e.cross(u).normalized()
    return u, w, e


def _uv_cara(p, n, grano):
    ax = max(range(3), key=lambda i: abs(n[i]))
    t = [i for i in range(3) if i != ax]
    g = EJES.get(grano)
    if g is not None and g in t:
        u_i = g
        v_i = t[0] if t[1] == g else t[1]
    else:
        u_i, v_i = t[0], t[1]
    return p[u_i], p[v_i]


class Forma:
    """Geometría de un único objeto, en coordenadas de mundo."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.tinte = self.bm.loops.layers.float_color.new("Tinte")

    # ---------------------------------------------------------------- fusión
    def anadir(self, src, grano=None, off=(0.0, 0.0), tinte=(1.0, 0.5, 0.0, 1.0), uvf=None):
        bmesh.ops.recalc_face_normals(src, faces=src.faces[:])
        src.normal_update()
        m = {}
        for v in src.verts:
            m[v] = self.bm.verts.new(v.co)
        for f in src.faces:
            try:
                nf = self.bm.faces.new([m[v] for v in f.verts])
            except ValueError:
                continue
            for l, ls in zip(nf.loops, f.loops):
                if uvf is not None:
                    u, v = uvf(ls.vert.co, f.normal)
                else:
                    u, v = _uv_cara(ls.vert.co, f.normal, grano)
                l[self.uv].uv = (u + off[0], v + off[1])
                l[self.tinte] = tinte
        src.free()

    # ------------------------------------------------------------ primitivos
    def caja(self, centro, tam, bisel=0.01, segs=1, rot=None, jit=0.0, rng=None, perfil=0.5, **kw):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * tam[0], v.co.y * tam[1], v.co.z * tam[2]))
        if bisel > 0:
            w = min(bisel, 0.48 * min(tam))
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=w, offset_type="OFFSET",
                            segments=segs, profile=perfil, affect="EDGES")
        if jit and rng is not None:
            for v in bm.verts:
                v.co += Vector((rng.uniform(-jit, jit), rng.uniform(-jit, jit), rng.uniform(-jit, jit)))
        M = Matrix.Translation(Vector(centro)) @ _matriz(rot).to_4x4()
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        self.anadir(bm, **kw)

    def barra(self, a, b, w, h, arriba=(0, 0, 1), bisel=0.008, segs=1, fin=None, jit=0.0, rng=None, **kw):
        """Caja entre los puntos a y b (largo = |b-a|), con sección w (en 'arriba'-perpendicular) × h.
        `fin=(w2,h2)` la afila hacia b."""
        a = Vector(a)
        b = Vector(b)
        d = b - a
        L = d.length
        x = d.normalized()
        up = Vector(arriba)
        up = (up - x * up.dot(x))
        if up.length < 1e-5:
            up = Vector((0, 1, 0)) - x * x.y
        z = up.normalized()
        y = z.cross(x).normalized()
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            t = v.co.x + 0.5
            ww, hh = w, h
            if fin is not None:
                ww = w + (fin[0] - w) * t
                hh = h + (fin[1] - h) * t
            v.co = Vector((v.co.x * L, v.co.y * ww, v.co.z * hh))
        if bisel > 0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bisel, 0.48 * min(w, h)), offset_type="OFFSET",
                            segments=segs, profile=0.5, affect="EDGES")
        if jit and rng is not None:
            for v in bm.verts:
                v.co += Vector((rng.uniform(-jit, jit), rng.uniform(-jit, jit), rng.uniform(-jit, jit)))
        M = Matrix.Translation((a + b) * 0.5) @ Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z))).to_4x4()
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        self.anadir(bm, **kw)

    def torno(self, base, eje, perfil, seg=12, giro0=0.0, escala=(1.0, 1.0), ref=None, **kw):
        """Sólido de revolución. perfil = [(radio, altura_sobre_base), ...]; r = 0 en los polos."""
        u, w, e = base_ortonormal(eje, ref)
        base = Vector(base)
        bm = bmesh.new()
        anillos = []
        for r, h in perfil:
            c = base + e * h
            if r <= 1e-7:
                anillos.append(bm.verts.new(c))
            else:
                anillos.append([bm.verts.new(c + u * (cos(giro0 + 2 * pi * i / seg) * r * escala[0])
                                             + w * (sin(giro0 + 2 * pi * i / seg) * r * escala[1]))
                                for i in range(seg)])
        for a, b in zip(anillos[:-1], anillos[1:]):
            la, lb = isinstance(a, list), isinstance(b, list)
            if la and lb:
                for i in range(seg):
                    bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
            elif la:
                for i in range(seg):
                    bm.faces.new((a[i], a[(i + 1) % seg], b))
            elif lb:
                for i in range(seg):
                    bm.faces.new((a, b[(i + 1) % seg], b[i]))
        self.anadir(bm, **kw)

    def tubo(self, pts, radios, seg=6, cerrado=False, tapas=True, plano=None, **kw):
        pts = [Vector(p) for p in pts]
        n = len(pts)
        rs = list(radios) if isinstance(radios, (list, tuple)) else [radios] * n
        tans = []
        for i in range(n):
            if cerrado:
                t = pts[(i + 1) % n] - pts[(i - 1) % n]
            else:
                t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            tans.append(t.normalized())
        frames = []
        if plano is not None:
            pl = Vector(plano).normalized()
            for t in tans:
                nn = (pl - t * pl.dot(t)).normalized()
                frames.append((nn, t.cross(nn).normalized()))
        else:
            n0 = tans[0].cross(Vector((0, 0, 1)))
            if n0.length < 1e-4:
                n0 = tans[0].cross(Vector((1, 0, 0)))
            nrm = n0.normalized()
            for i in range(n):
                if i > 0:
                    nrm = tans[i - 1].rotation_difference(tans[i]) @ nrm
                nrm = (nrm - tans[i] * nrm.dot(tans[i])).normalized()
                frames.append((nrm, tans[i].cross(nrm).normalized()))
        bm = bmesh.new()
        anillos = []
        for i in range(n):
            nn, bb = frames[i]
            anillos.append([bm.verts.new(pts[i] + (nn * cos(2 * pi * k / seg) + bb * sin(2 * pi * k / seg)) * rs[i])
                            for k in range(seg)])
        tramos = n if cerrado else n - 1
        for i in range(tramos):
            a, b = anillos[i], anillos[(i + 1) % n]
            for k in range(seg):
                bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        if not cerrado and tapas:
            c0 = bm.verts.new(pts[0])
            c1 = bm.verts.new(pts[-1])
            for k in range(seg):
                bm.faces.new((c0, anillos[0][(k + 1) % seg], anillos[0][k]))
                bm.faces.new((c1, anillos[-1][k], anillos[-1][(k + 1) % seg]))
        self.anadir(bm, **kw)

    def poligono(self, pts2d, espesor, origen=(0, 0, 0), eje_u=(1, 0, 0), eje_v=(0, 0, 1), bisel=0.004,
                 segs=1, **kw):
        """Polígono plano (en el plano u,v) extruido `espesor` hacia la normal u×v. Los puntos son 2D."""
        U, Vv = Vector(eje_u).normalized(), Vector(eje_v).normalized()
        N = U.cross(Vv).normalized()
        o = Vector(origen)
        bm = bmesh.new()
        cara0 = [bm.verts.new(o + U * x + Vv * y) for x, y in pts2d]
        cara1 = [bm.verts.new(o + U * x + Vv * y + N * espesor) for x, y in pts2d]
        n = len(pts2d)
        bm.faces.new(cara0)
        bm.faces.new(cara1[::-1])
        for i in range(n):
            bm.faces.new((cara0[i], cara0[(i + 1) % n], cara1[(i + 1) % n], cara1[i]))
        if bisel > 0:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bisel, offset_type="OFFSET", segments=segs,
                            profile=0.5, affect="EDGES")
        self.anadir(bm, **kw)

    def engranaje(self, centro, eje, dientes, r_raiz, r_punta, r_int, ancho, rayos=5, r_cubo=0.05,
                  ancho_cubo=None, giro=0.0, **kw):
        """Rueda dentada: corona con dientes trapezoidales, radios y cubo. eje = normal de la rueda."""
        u, w, e = base_ortonormal(eje)
        c = Vector(centro)
        p = 2 * pi / dientes
        ext = []
        for i in range(dientes):
            t = giro + i * p
            for da, r in ((-0.30, r_raiz), (-0.15, r_punta), (0.15, r_punta), (0.30, r_raiz), (0.5, r_raiz * 0.995)):
                ext.append((t + da * p, r))
        m = len(ext)
        bm = bmesh.new()
        h = ancho * 0.5

        def pt(a, r, z):
            return c + u * (cos(a) * r) + w * (sin(a) * r) + e * z
        ot = [bm.verts.new(pt(a, r, h)) for a, r in ext]
        ob = [bm.verts.new(pt(a, r, -h)) for a, r in ext]
        it = [bm.verts.new(pt(a, r_int, h)) for a, r in ext]
        ib = [bm.verts.new(pt(a, r_int, -h)) for a, r in ext]
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((ot[j], ot[k], it[k], it[j]))
            bm.faces.new((ob[k], ob[j], ib[j], ib[k]))
            bm.faces.new((ot[j], ob[j], ob[k], ot[k]))
            bm.faces.new((it[k], ib[k], ib[j], it[j]))
        self.anadir(bm, **kw)
        # radios
        ch = (ancho_cubo or ancho) * 0.5
        for i in range(rayos):
            a = giro + 2 * pi * i / rayos + p * 0.25
            d = u * cos(a) + w * sin(a)
            self.barra(c + d * r_cubo * 0.6, c + d * (r_int + 0.004), r_cubo * 0.62, ancho * 0.8,
                       arriba=e, bisel=0.004, **kw)
        # cubo
        self.torno(c - e * ch, e, [(0, 0), (r_cubo * 0.82, 0), (r_cubo, ch * 0.3), (r_cubo, ch * 1.7),
                                   (r_cubo * 0.82, ch * 2.0), (0, ch * 2.0)], seg=12, **kw)

    def perno(self, centro, normal, r=0.012, alto=0.012, seg=6, **kw):
        n = Vector(normal).normalized()
        self.torno(Vector(centro), n, [(0, 0), (r, 0), (r * 0.92, alto * 0.45), (r * 0.55, alto * 0.92), (0, alto)],
                   seg=seg, **kw)

    def esfera(self, centro, radio, seg=10, aros=6, escala=(1, 1, 1), **kw):
        perf = [(0, -radio)]
        for i in range(1, aros):
            a = -pi / 2 + pi * i / aros
            perf.append((radio * cos(a), radio * sin(a)))
        perf.append((0, radio))
        pf = [(r * 1.0, h * escala[2]) for r, h in perf]
        self.torno(Vector(centro), (0, 0, 1), pf, seg=seg, escala=(escala[0], escala[1]), **kw)


# ---------------------------------------------------------------- utilidades
def curva(puntos, pasos=8):
    """Catmull-Rom por los puntos de control."""
    P = [Vector(p) for p in puntos]
    out = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]
        p1, p2 = P[i], P[i + 1]
        p3 = P[min(i + 2, len(P) - 1)]
        for k in range(pasos):
            t = k / pasos
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return out


def arco(centro, radio, a0, a1, n, eje_u=(1, 0, 0), eje_v=(0, 0, 1)):
    """Puntos de un arco en el plano (eje_u, eje_v): ángulos en grados."""
    c = Vector(centro)
    U, W = Vector(eje_u), Vector(eje_v)
    return [c + U * (cos(radians(a0 + (a1 - a0) * i / n)) * radio) + W * (sin(radians(a0 + (a1 - a0) * i / n)) * radio)
            for i in range(n + 1)]


def longitud(ruta):
    return sum((ruta[i + 1] - ruta[i]).length for i in range(len(ruta) - 1))


def recorre(ruta, paso, inicio=0.0):
    """Puntos y tangentes a paso fijo sobre una polilínea."""
    ruta = [Vector(p) for p in ruta]
    res = []
    acc = 0.0
    objetivo = inicio
    for i in range(len(ruta) - 1):
        a, b = ruta[i], ruta[i + 1]
        seg = (b - a).length
        if seg < 1e-9:
            continue
        t = (b - a) / seg
        while objetivo <= acc + seg + 1e-9:
            res.append((a + t * (objetivo - acc), t))
            objetivo += paso
        acc += seg
    return res


def cadena(forma, ruta, paso=0.04, a=0.032, b=0.0175, hilo=0.0095, ref_plano=(0, 1, 0), inicio=0.0, **kw):
    """Cadena de eslabones alternos a lo largo de una polilínea. a = media longitud, b = media anchura del eslabón."""
    muestras = recorre(ruta, paso, inicio)
    estadio = []
    for k in range(3):
        ang = radians(-90 + 180 * k / 2)
        estadio.append((cos(ang) * b + (a - b), sin(ang) * b))
    for k in range(3):
        ang = radians(90 + 180 * k / 2)
        estadio.append((cos(ang) * b - (a - b), sin(ang) * b))
    ref = Vector(ref_plano)
    for i, (p, t) in enumerate(muestras):
        w1 = (ref - t * ref.dot(t))
        if w1.length < 1e-5:
            w1 = Vector((1, 0, 0)) - t * t.x
        w1.normalize()
        w2 = t.cross(w1).normalized()
        w = w1 if i % 2 == 0 else w2
        plano = t.cross(w).normalized()
        pts = [p + t * x + w * y for x, y in estadio]
        forma.tubo(pts, hilo, seg=4, cerrado=True, plano=plano, **kw)
    return len(muestras)


def objeto(nombre, forma, mat, pivote=None, ang_agudo=55, normales=True, colec=None):
    """Convierte una Forma en objeto: suaviza con aristas duras por ángulo y deja el origen en `pivote`."""
    bm = forma.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    lim = radians(ang_agudo)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        try:
            ang = e.calc_face_angle()
        except ValueError:
            ang = None
        e.smooth = (ang is not None and ang < lim)
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nombre, me)
    (colec or COL).objects.link(ob)
    if pivote is not None:
        p = Vector(pivote)
        me.transform(Matrix.Translation(-p))
        ob.location = p
    if mat is not None:
        me.materials.append(mat)
    if normales:
        wn = ob.modifiers.new("Normales", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
        wn.weight = 50
        wn.mode = "FACE_AREA"
    return ob


def tris(ob):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    ev.to_mesh_clear()
    return n
