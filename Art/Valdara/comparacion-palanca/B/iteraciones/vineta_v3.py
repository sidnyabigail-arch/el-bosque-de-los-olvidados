# -*- coding: utf-8 -*-
"""La esquina de la palanca del molino de Valdara (C03.02) · viñeta B.

Genera desde cero el rincón del vestíbulo del molino: tramo de muro de sillares con zócalo y viga sobre poste,
suelo de tablas, la palanca alta fijada al muro con su rueda dentada, tambor, trinquete y contrapeso, la cadena
que sube por dos poleas de la viga hasta la compuerta del cuarto de mantenimiento y el farol colgado de la viga
que recorta la palanca. Texturas pintadas por código (numpy) en ./texturas y empaquetadas en el .blend.

Uso:  ~/blender/blender -b --python vineta.py -- vineta_vN.blend

Blender Z arriba, metros. Suelo en z = 0, cara del muro en y = 0, el cuarto hacia -Y.
"""
import bpy, bmesh, sys, os, random
import numpy as np
from math import sin, cos, pi, tau, radians, sqrt, atan2, exp
from mathutils import Vector, Matrix, Euler

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DESTINO = os.path.abspath(ARGS[0] if ARGS else 'vineta_v1.blend')
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, 'texturas')
os.makedirs(TEX, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COLE = bpy.data.collections.new('Vineta_Palanca')
scene.collection.children.link(COLE)


# =====================================================================================================
# Utilidades
# =====================================================================================================
def sstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def sstep_np(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def M_(t=(0, 0, 0), r=(0, 0, 0), orden='XYZ'):
    return Matrix.Translation(Vector(t)) @ Euler([radians(a) for a in r], orden).to_matrix().to_4x4()


def orienta(eje, t=(0, 0, 0), giro=0.0):
    """Matriz que lleva el eje local z a `eje` (y gira `giro` grados alrededor de él)."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(eje).normalized())
    return Matrix.Translation(Vector(t)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(radians(giro), 4, 'Z')


# =====================================================================================================
# Texturas pintadas (numpy, repetibles y sin costuras)
# =====================================================================================================
def ruido(n, beta, semilla, ax=1.0, ay=1.0, fmax=None):
    rng = np.random.default_rng(semilla)
    f1 = np.fft.fftfreq(n) * n
    FX, FY = np.meshgrid(f1, f1)  # FX recorre columnas (u), FY filas (v)
    f = np.sqrt((FX * ax) ** 2 + (FY * ay) ** 2)
    f[0, 0] = 1.0
    A = f ** (-beta / 2.0)
    if fmax:
        A = A * np.exp(-(f / fmax) ** 2)
    A[0, 0] = 0.0
    r = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * A))
    return (r - r.mean()) / (r.std() + 1e-9)


def c255(c):
    return np.array(c, dtype=np.float64) / 255.0


def mezcla(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + b * t


def guarda_png(nombre, rgb):
    rgb = np.clip(rgb, 0, 1)
    h, w, _ = rgb.shape
    img = bpy.data.images.new(nombre + '_tmp', w, h, alpha=False)
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = rgb
    img.pixels.foreach_set(px.ravel())
    ruta = os.path.join(TEX, nombre + '.png')
    img.filepath_raw = ruta
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)
    im = bpy.data.images.load(ruta)
    im.name = nombre
    im.pack()
    return im


def grietas(n, cuantas, semilla, pasos=(14, 30), paso_px=6):
    """Máscara de grietas finas por caminos aleatorios (sin costuras)."""
    rng = np.random.default_rng(semilla)
    mk = np.zeros((n, n))
    for _ in range(cuantas):
        x, y = rng.uniform(0, n, 2); a = rng.uniform(0, tau)
        for _ in range(rng.integers(*pasos)):
            a += rng.normal(0, 0.55)
            for _ in range(paso_px):
                x = (x + cos(a)) % n; y = (y + sin(a)) % n
                mk[int(y), int(x)] = 1.0
                mk[int(y), int(x + 1) % n] = 0.6
    return mk


def tex_piedra(n=1024):
    g = ruido(n, 3.3, 11); f = ruido(n, 0.3, 13)
    h = ruido(n, 3.6, 14); h2 = ruido(n, 3.1, 15); po = ruido(n, 0.5, 16, fmax=150)
    pin = ruido(n, 2.6, 17, fmax=14)            # manchas de pincel de 6-10 cm
    pin2 = ruido(n, 2.2, 18, fmax=40, ax=1.8)   # trazos algo tendidos
    t = 0.50 + 0.10 * g + 0.34 * pin + 0.08 * pin2
    q = np.round(t * 4) / 4
    t = np.clip(0.35 * t + 0.65 * q, 0, 1)  # manchas planas de pincel con borde
    col = mezcla(c255((100, 82, 68)), c255((196, 170, 138)), t)
    col = mezcla(col, col * 0.45 + c255((204, 158, 100)) * 0.55, sstep_np(0.1, 1.2, h) * 0.6)
    col = mezcla(col, col * 0.5 + c255((186, 138, 124)) * 0.5, sstep_np(0.3, 1.3, -h) * 0.5)
    col = mezcla(col, col * 0.6 + c255((132, 132, 128)) * 0.4, sstep_np(0.5, 1.5, h2) * 0.45)
    col = col * (1 + 0.035 * f)[..., None]
    col = mezcla(col, c255((84, 70, 60)), sstep_np(2.5, 2.9, po) * 0.8)       # pocos poros
    lasc = ruido(n, 1.2, 20, fmax=60)                                          # desconchones
    m_l = sstep_np(2.2, 2.5, lasc)
    col = mezcla(col, c255((92, 76, 62)), np.clip(np.roll(m_l, -3, 0) - m_l, 0, 1) * 0.7)
    col = mezcla(col, col * 1.18 + 0.03, m_l * 0.8)
    gr = grietas(n, 22, 19)
    k = np.array([[0.2, 0.5, 0.2], [0.5, 1, 0.5], [0.2, 0.5, 0.2]]); k /= k.sum()
    gr2 = sum(np.roll(np.roll(gr, i - 1, 0), j - 1, 1) * k[i, j] for i in range(3) for j in range(3))
    col = mezcla(col, c255((70, 58, 50)), np.clip(gr * 0.75, 0, 1))
    col = mezcla(col, col * 1.12, np.clip(np.roll(gr2, 2, 0) - gr, 0, 1) * 0.6)  # labio claro de la grieta
    return guarda_png('Piedra', np.clip(col, 0, 1))


def tex_mortero(n=512):
    g = ruido(n, 2.6, 21); f = ruido(n, 0.6, 22)
    col = mezcla(c255((98, 86, 74)), c255((138, 123, 104)), np.clip(0.5 + 0.2 * g + 0.08 * f, 0, 1))
    return guarda_png('Mortero', col)


def tex_madera(nombre, osc, med, cla, sem, anillos=16, nudos=2, n=1024):
    rng = np.random.default_rng(sem)
    v = (np.arange(n) / n)[:, None]; u = (np.arange(n) / n)[None, :]
    w = ruido(n, 3.2, sem + 1, ax=6.0) * 0.05
    D = np.zeros((n, n)); K = np.zeros((n, n))
    for _ in range(nudos):
        u0, v0 = rng.random(), rng.random()
        du = (u - u0 + 0.5) % 1 - 0.5; dv = (v - v0 + 0.5) % 1 - 0.5
        r2 = (du / 0.06) ** 2 + (dv / 0.022) ** 2
        D += np.exp(-r2) * rng.uniform(0.5, 0.9) * np.sign(dv + 1e-9)
        K += np.exp(-r2 * 5)
    fase = anillos * (v + w) + D * 0.9
    lin = (0.5 + 0.5 * np.cos(tau * fase)) ** 6
    fib = ruido(n, 1.1, sem + 2, ax=16.0); mot = ruido(n, 2.8, sem + 3, ax=3.0); gr = ruido(n, 0.4, sem + 4, ax=8.0)
    t = np.clip(0.58 + 0.15 * mot + 0.08 * fib + 0.03 * gr - 0.30 * lin - 0.45 * np.clip(K, 0, 1), 0, 1)
    osc, med, cla = c255(osc), c255(med), c255(cla)
    col = np.where(t[..., None] < 0.5, mezcla(osc, med, t * 2), mezcla(med, cla, (t - 0.5) * 2))
    return guarda_png(nombre, col)


def tex_hierro(n=512):
    g = ruido(n, 3.0, 31); m = ruido(n, 1.6, 32, fmax=70); f = ruido(n, 0.5, 33)
    t = np.clip(0.48 + 0.2 * m + 0.08 * f + 0.1 * g, 0, 1)
    col = mezcla(c255((44, 42, 46)), c255((98, 92, 90)), t)
    col = mezcla(col, c255((92, 62, 44)), sstep_np(0.6, 1.6, g + 0.45 * m) * 0.55)
    col = mezcla(col, c255((132, 86, 52)), sstep_np(1.7, 2.5, g + 0.5 * m) * 0.45)
    return guarda_png('Hierro', col)


def tex_laton(n=256):
    m = ruido(n, 2.0, 41); f = ruido(n, 0.6, 42)
    col = mezcla(c255((150, 104, 48)), c255((226, 182, 100)), np.clip(0.55 + 0.2 * m + 0.05 * f, 0, 1))
    return guarda_png('Laton', col)


def tex_arpillera(n=512, hilos=64):
    u = (np.arange(n) / n)[None, :]; v = (np.arange(n) / n)[:, None]
    iu = np.floor(u * hilos); iv = np.floor(v * hilos)
    fu = (u * hilos) % 1; fv = (v * hilos) % 1
    arriba = ((iu + iv) % 2 == 0)
    h = np.where(arriba, np.sin(pi * fv) * (0.75 + 0.25 * np.sin(pi * fu)),
                 np.sin(pi * fu) * (0.75 + 0.25 * np.sin(pi * fv)))
    t = np.clip(0.32 + 0.55 * h + 0.06 * ruido(n, 1.0, 51, fmax=40) + 0.09 * ruido(n, 2.6, 52), 0, 1)
    return guarda_png('Arpillera', mezcla(c255((108, 84, 56)), c255((214, 188, 140)), t))


def tex_cuerda(n=256):
    u = (np.arange(n) / n)[None, :]; v = (np.arange(n) / n)[:, None]
    s = (0.5 + 0.5 * np.cos(tau * (u * 4 + v * 3))) ** 0.6
    t = np.clip(0.22 + 0.68 * s + 0.07 * ruido(n, 1.0, 61, fmax=50), 0, 1)
    return guarda_png('Cuerda', mezcla(c255((92, 68, 44)), c255((210, 178, 122)), t))


# =====================================================================================================
# Materiales: textura × color de vértice (canto claro, cara alta clara, suciedad por zona)
# =====================================================================================================
MATS = {}


def material(nombre, img=None, color=(1, 1, 1), rugo=0.8, metal=0.0, bump=0.0, emis=None, fuerza=0.0, spec=0.5,
             dist=0.004):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    P = N.get('Principled BSDF')
    P.inputs['Roughness'].default_value = rugo
    P.inputs['Metallic'].default_value = metal
    P.inputs['Specular IOR Level'].default_value = spec
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    mul = N.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'
    if img is not None:
        uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
        t = N.new('ShaderNodeTexImage'); t.image = img
        L.new(uvn.outputs['UV'], t.inputs['Vector'])
        L.new(t.outputs['Color'], mul.inputs[0])
        if bump > 0:
            b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump
            if 'Distance' in b.inputs:
                b.inputs['Distance'].default_value = dist
            L.new(t.outputs['Color'], b.inputs['Height'])
            L.new(b.outputs['Normal'], P.inputs['Normal'])
    else:
        mul.inputs[0].default_value = color[:3]
    L.new(vc.outputs['Color'], mul.inputs[1])
    L.new(mul.outputs['Vector'], P.inputs['Base Color'])
    if emis:
        P.inputs['Emission Color'].default_value = (*emis, 1)
        P.inputs['Emission Strength'].default_value = fuerza
    m.diffuse_color = (*color[:3], 1)
    MATS[nombre] = m
    return m


def crea_materiales():
    material('Piedra', tex_piedra(), (0.6, 0.55, 0.48), rugo=0.9, bump=0.9, dist=0.008)
    material('Mortero', tex_mortero(), (0.3, 0.26, 0.22), rugo=0.95, bump=0.3)
    material('MaderaViga', tex_madera('MaderaViga', (66, 42, 28), (106, 72, 46), (150, 106, 66), 101, 14, 2),
             (0.15, 0.08, 0.04), rugo=0.78, bump=0.35)
    material('MaderaSuelo', tex_madera('MaderaSuelo', (70, 44, 28), (114, 76, 46), (158, 112, 70), 111, 20, 3),
             (0.2, 0.1, 0.05), rugo=0.7, bump=0.3)
    material('MaderaRoble', tex_madera('MaderaRoble', (52, 36, 26), (86, 60, 40), (124, 90, 60), 141, 15, 3),
             (0.1, 0.06, 0.035), rugo=0.75, bump=0.35)
    material('MaderaClara', tex_madera('MaderaClara', (104, 68, 40), (150, 104, 62), (196, 146, 92), 121, 16, 2),
             (0.32, 0.17, 0.08), rugo=0.7, bump=0.3)
    material('MaderaPulida', tex_madera('MaderaPulida', (122, 78, 40), (176, 122, 66), (222, 170, 104), 131, 10, 1, 512),
             (0.45, 0.25, 0.1), rugo=0.42, bump=0.15)
    material('Pomo', MATS['MaderaPulida'].node_tree.nodes['Image Texture'].image, (0.5, 0.3, 0.12), rugo=0.32, bump=0.1)
    material('Hierro', tex_hierro(), (0.06, 0.055, 0.055), rugo=0.55, metal=0.35, bump=0.25)
    material('Laton', tex_laton(), (0.6, 0.4, 0.15), rugo=0.32, metal=0.8, bump=0.1)
    material('Arpillera', tex_arpillera(), (0.5, 0.4, 0.26), rugo=0.95, bump=0.5)
    material('Cuerda', tex_cuerda(), (0.45, 0.34, 0.2), rugo=0.9, bump=0.4)
    material('Cera', None, (0.92, 0.84, 0.66), rugo=0.5, emis=(1.0, 0.62, 0.3), fuerza=0.35)
    material('CristalFarol', None, (0.45, 0.26, 0.1), rugo=0.15, emis=(1.0, 0.5, 0.18), fuerza=1.7)
    material('Llama', None, (1.0, 0.8, 0.4), rugo=0.5, emis=(1.0, 0.72, 0.36), fuerza=60.0)
    material('Vano', None, (0.02, 0.018, 0.016), rugo=1.0, spec=0.0)


# =====================================================================================================
# Constructor de mallas: cada pieza acumula geometría (bmesh) con UV, material y color por esquina
# =====================================================================================================
def nuevo_bm():
    bm = bmesh.new()
    bm.faces.layers.int.new('canto')
    return bm


def marca_canto(bm, caras):
    lc = bm.faces.layers.int.get('canto')
    for f in caras:
        if isinstance(f, bmesh.types.BMFace):
            f[lc] = 1


def biselar(bm, b, segs=1, angulo=30, perfil=0.5):
    bm.normal_update()
    es = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > radians(angulo)]
    if not es or b <= 0:
        return
    r = bmesh.ops.bevel(bm, geom=es, offset=b, offset_type='OFFSET', profile_type='SUPERELLIPSE', segments=segs,
                        profile=perfil, affect='EDGES', clamp_overlap=True)
    marca_canto(bm, r['faces'])


def bm_caja(tam, bisel=0.01, segs=1, cortes=0, alabeo=0.0, sem=0):
    bm = nuevo_bm()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= tam[0]; v.co.y *= tam[1]; v.co.z *= tam[2]
    if cortes:
        largo = max(range(3), key=lambda i: tam[i])
        es = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co)[largo]) > tam[largo] * 0.9]
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=cortes, use_grid_fill=True)
        if alabeo:
            r = random.Random(sem)
            fases = [r.uniform(0, tau) for _ in range(6)]
            for v in bm.verts:
                s = v.co[largo] / tam[largo]
                for i in range(3):
                    if i != largo:
                        v.co[i] += alabeo * (sin(s * 7.0 + fases[i]) * 0.6 + sin(s * 17.0 + fases[i + 3]) * 0.4) * \
                                   (1 if v.co[i] > 0 else 0.6)
    biselar(bm, bisel, segs)
    return bm


def bm_torno(perfil, lados=12, cerrado=False, ang0=0.0):
    """Torno alrededor del eje z local. perfil = [(r, z), ...]; r = 0 hace polo."""
    bm = nuevo_bm()
    an = []
    for r, z in perfil:
        if r <= 1e-6:
            an.append([bm.verts.new((0, 0, z))])
        else:
            an.append([bm.verts.new((r * cos(ang0 + tau * k / lados), r * sin(ang0 + tau * k / lados), z))
                       for k in range(lados)])
    pares = list(zip(an[:-1], an[1:])) + ([(an[-1], an[0])] if cerrado else [])
    for a, b in pares:
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for k in range(lados):
                bm.faces.new((a[0], b[k], b[(k + 1) % lados]))
        elif len(b) == 1:
            for k in range(lados):
                bm.faces.new((a[k], a[(k + 1) % lados], b[0]))
        else:
            for k in range(lados):
                bm.faces.new((a[k], a[(k + 1) % lados], b[(k + 1) % lados], b[k]))
    if not cerrado:
        if len(an[0]) > 1:
            bm.faces.new(an[0])
        if len(an[-1]) > 1:
            bm.faces.new(list(reversed(an[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_tubo(pts, radios, lados=6, cerrado=False, tapas=True, ang0=0.0, normal0=None, perfil=None, sv=1.0):
    """Tubo por una polilínea. `perfil` = lista de (a, b) en el marco (normal, binormal) en vez de círculo."""
    P = [Vector(p) for p in pts]
    n = len(P)
    if isinstance(radios, (int, float)):
        radios = [radios] * n
    T = []
    for i in range(n):
        if cerrado:
            t = P[(i + 1) % n] - P[i - 1]
        else:
            t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        T.append(t.normalized())
    nr = Vector(normal0) if normal0 is not None else T[0].orthogonal()
    nr = (nr - T[0] * nr.dot(T[0])).normalized()
    marcos = []
    for i in range(n):
        if i > 0:
            nr = (nr - T[i] * nr.dot(T[i])).normalized()
        marcos.append((nr.copy(), T[i].cross(nr).normalized()))
    if perfil is None:
        perfil = [(cos(ang0 + tau * k / lados), sin(ang0 + tau * k / lados)) for k in range(lados)]
    lados = len(perfil)
    bm = nuevo_bm()
    luv = bm.loops.layers.uv.new('UV')
    an = []
    for i in range(n):
        a, b = marcos[i]; r = radios[i]
        an.append([bm.verts.new(P[i] + (a * pa + b * pb) * r) for pa, pb in perfil])
    s = [0.0]
    for i in range(1, n + (1 if cerrado else 0)):
        s.append(s[-1] + (P[i % n] - P[i - 1]).length)
    for i in range(n - 1 + (1 if cerrado else 0)):
        A = an[i]; B = an[(i + 1) % n]
        for k in range(lados):
            f = bm.faces.new((A[k], A[(k + 1) % lados], B[(k + 1) % lados], B[k]))
            uvs = [(s[i], k / lados * sv), (s[i], (k + 1) / lados * sv), (s[i + 1], (k + 1) / lados * sv),
                   (s[i + 1], k / lados * sv)]
            for l, uv in zip(f.loops, uvs):
                l[luv].uv = uv
    if tapas and not cerrado:
        bm.faces.new(an[0]); bm.faces.new(list(reversed(an[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def desplaza(cont, d):
    """Contorno (x, z) desplazado d hacia dentro."""
    n = len(cont)
    area = sum(cont[i][0] * cont[(i + 1) % n][1] - cont[(i + 1) % n][0] * cont[i][1] for i in range(n))
    sg = 1 if area > 0 else -1
    out = []
    for i in range(n):
        p0 = Vector(cont[i - 1]); p1 = Vector(cont[i]); p2 = Vector(cont[(i + 1) % n])
        e1 = (p1 - p0).normalized(); e2 = (p2 - p1).normalized()
        n1 = Vector((-e1.y, e1.x)) * sg; n2 = Vector((-e2.y, e2.x)) * sg
        b = n1 + n2
        if b.length < 1e-6:
            b = n1
        b.normalize()
        c = max(0.35, b.dot(n1))
        q = p1 + b * (d / c)
        out.append((q.x, q.y))
    return out


def bm_prisma(cont, y0, y1, ch=0.0):
    """Contorno (x, z) extruido a lo largo de y de y0 (frente) a y1, con chaflán ch en las dos caras."""
    bm = nuevo_bm()
    if ch > 0:
        inn = desplaza(cont, ch)
        capas = [(inn, y0), (cont, y0 + ch), (cont, y1 - ch), (inn, y1)]
    else:
        capas = [(cont, y0), (cont, y1)]
    an = [[bm.verts.new((x, y, z)) for (x, z) in c] for c, y in capas]
    n = len(cont)
    ch_caras = []
    for j in range(len(an) - 1):
        for i in range(n):
            f = bm.faces.new((an[j][i], an[j][(i + 1) % n], an[j + 1][(i + 1) % n], an[j + 1][i]))
            if ch > 0 and j != 1:
                ch_caras.append(f)
    bm.faces.new(an[0]); bm.faces.new(list(reversed(an[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    marca_canto(bm, ch_caras)
    return bm


def bm_anillo(ext, inn, y0, y1, ch=0.0):
    """Corona: contorno exterior (con dientes) e interior con el mismo número de puntos."""
    n = len(ext)
    bm = nuevo_bm()
    e_in = desplaza(ext, ch) if ch > 0 else ext
    capas = [(e_in, y0), (ext, y0 + ch), (ext, y1 - ch), (e_in, y1)] if ch > 0 else [(ext, y0), (ext, y1)]
    E = [[bm.verts.new((x, y, z)) for x, z in c] for c, y in capas]
    I0 = [bm.verts.new((x, y0, z)) for x, z in inn]
    I1 = [bm.verts.new((x, y1, z)) for x, z in inn]
    cc = []
    for j in range(len(E) - 1):
        for i in range(n):
            f = bm.faces.new((E[j][i], E[j][(i + 1) % n], E[j + 1][(i + 1) % n], E[j + 1][i]))
            if ch > 0 and j != 1:
                cc.append(f)
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((E[0][i], E[0][k], I0[k], I0[i]))
        bm.faces.new((E[-1][i], E[-1][k], I1[k], I1[i]))
        bm.faces.new((I0[i], I0[k], I1[k], I1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    marca_canto(bm, cc)
    return bm


def proyecta(pts, n, grano, esc, off):
    a = [abs(n.x), abs(n.y), abs(n.z)]
    dom = a.index(max(a))
    ejes = [i for i in (0, 1, 2) if i != dom]
    if grano is not None and grano in ejes:
        u = grano; v = [e for e in ejes if e != grano][0]
    elif dom != 2:
        u = ejes[0]; v = 2
    else:
        u, v = 0, 1
    return [(p[u] * esc + off[0], p[v] * esc + off[1]) for p in pts]


class Malla:
    def __init__(self, nombre, angulo=38):
        self.nombre = nombre; self.angulo = angulo
        self.v = []; self.f = []; self.fm = []; self.uv = []; self.col = []; self.mats = []

    def agrega(self, bm, M=None, mat='Piedra', esc=1.0, off=(0.0, 0.0), grano=None, tinte=(1, 1, 1), campo=None,
               canto=0.15, forma=0.08):
        M = M if M is not None else Matrix.Identity(4)
        R = M.to_3x3()
        bm.normal_update(); bm.verts.index_update()
        lc = bm.faces.layers.int.get('canto'); luv = bm.loops.layers.uv.get('UV')
        if mat not in self.mats:
            self.mats.append(mat)
        mi = self.mats.index(mat)
        base = len(self.v)
        loc = [v.co.copy() for v in bm.verts]
        mundo = [M @ p for p in loc]
        self.v.extend(mundo)
        T = Vector(tinte)
        for fc in bm.faces:
            ids = [l.vert.index for l in fc.loops]
            self.f.append([base + i for i in ids]); self.fm.append(mi)
            if luv is not None and any(l[luv].uv.length > 0 for l in fc.loops):
                uvs = [(l[luv].uv.x * esc + off[0], l[luv].uv.y + off[1]) for l in fc.loops]
            else:
                uvs = proyecta([loc[i] for i in ids], fc.normal, grano, esc, off)
            self.uv.append(uvs)
            nw = R @ fc.normal
            if nw.length > 0:
                nw.normalize()
            k = 1.0 + forma * nw.z
            if lc is not None and fc[lc]:
                k *= 1.0 + canto
            cs = []
            for i in ids:
                c = T * k
                if campo:
                    c = campo(mundo[i], c)
                cs.append((c.x, c.y, c.z, 1.0))
            self.col.append(cs)
        bm.free()

    def crea(self, origen=None, padre=None, sombra=True):
        if not self.v:
            return None
        if origen is None:
            xs = [v.x for v in self.v]; ys = [v.y for v in self.v]; zs = [v.z for v in self.v]
            origen = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))
        o = Vector(origen)
        me = bpy.data.meshes.new(self.nombre)
        me.from_pydata([tuple(v - o) for v in self.v], [], self.f)
        for m in self.mats:
            me.materials.append(MATS[m])
        me.polygons.foreach_set('material_index', self.fm)
        uvl = me.uv_layers.new(name='UVMap')
        plano = [c for f in self.uv for p in f for c in p]
        try:
            uvl.uv.foreach_set('vector', plano)
        except Exception:
            uvl.data.foreach_set('uv', plano)
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        ca.data.foreach_set('color', [c for f in self.col for p in f for c in p])
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=radians(self.angulo))
        me.update()
        ob = bpy.data.objects.new(self.nombre, me)
        ob.location = o
        COLE.objects.link(ob)
        if padre is not None:
            ob.parent = padre
            ob.matrix_parent_inverse = Matrix.Translation(padre.location).inverted()
        if not sombra:
            ob.visible_shadow = False
        return ob


def remache(m, p, eje=(0, -1, 0), r=0.010, mat='Hierro', campo=None):
    bm = bm_torno([(0.0, 0.0), (r, 0.0), (r * 0.95, r * 0.3), (r * 0.7, r * 0.62), (r * 0.3, r * 0.8), (0.0, r * 0.84)], 6)
    m.agrega(bm, orienta(eje, p), mat, esc=3.0, campo=campo, canto=0.0, forma=0.1)


def perno(m, p, eje=(0, -1, 0), lado=0.03, alto=0.012, giro=0.0, mat='Hierro', arandela=True, campo=None):
    """Cabeza cuadrada con arandela; p es el punto de apoyo sobre la superficie."""
    M = orienta(eje, p, giro)
    if arandela:
        bm = bm_torno([(0.0, 0.0), (lado * 0.78, 0.0), (lado * 0.78, 0.003), (lado * 0.7, 0.005), (0.0, 0.005)], 10)
        m.agrega(bm, M, mat, esc=3.0, campo=campo)
    bm = bm_caja((lado, lado, alto), bisel=min(0.0035, alto * 0.3))
    m.agrega(bm, M @ Matrix.Translation((0, 0, (0.005 if arandela else 0) + alto / 2)), mat, esc=3.0, campo=campo)


# =====================================================================================================
# Campos de color (la «pintura» de luz y suciedad que va en los vértices)
# =====================================================================================================
FAROL = Vector((-0.16, -0.44, 1.874))  # llama del farol: arriba a la izquierda del pomo, para recortarlo


def tono(c, r, g, b):
    return Vector((c.x * r, c.y * g, c.z * b))


def campo_muro(p, c):
    k = 0.64 + 0.36 * sstep(0.0, 0.75, p.z)
    k *= 1 - 0.16 * sstep(1.9, 2.34, p.z) * (1 if p.z < 2.4 else 0)
    k *= 1 - 0.10 * sstep(2.6, 2.8, p.z)
    k *= 1 - 0.36 * exp(-((p.x - FAROL.x) / 0.24) ** 2) * sstep(1.95, 2.34, p.z)
    k *= 1 - 0.10 * sstep(1.2, 1.5, abs(p.x))
    c = c * k
    o = exp(-((p.x - 0.22) / 0.16) ** 2) * sstep(0.15, 0.5, p.z) * (1 - sstep(0.52, 0.58, p.z))
    c = tono(c, 1 - 0.04 * o, 1 - 0.14 * o, 1 - 0.24 * o)
    h = sstep(-0.2, -0.9, p.x) * (1 - sstep(0.1, 0.75, p.z))
    return tono(c, 1 - 0.24 * h, 1 - 0.10 * h, 1 - 0.22 * h)


def campo_madera_muro(p, c):
    """Piezas de madera contra el muro: más oscuras abajo y junto a la piedra."""
    k = 0.78 + 0.22 * sstep(0.0, 0.6, p.z)
    k *= 1 - 0.32 * exp(-((p.x - FAROL.x) / 0.22) ** 2) * sstep(2.2, 2.4, p.z)
    return c * k


def campo_suelo(p, c):
    k = 0.70 + 0.30 * sstep(0.0, -0.35, p.y)
    k *= 1 - 0.10 * sstep(-0.9, -1.2, p.y)
    k *= 1 - 0.10 * sstep(1.25, 1.57, abs(p.x))
    gast = exp(-((p.x - 0.25) / 0.42) ** 2 - ((p.y + 0.5) / 0.28) ** 2)
    k *= 1 + 0.10 * gast
    return c * k


def campo_hierro(p, c):
    return c * (0.85 + 0.15 * sstep(0.2, 1.2, p.z))


# =====================================================================================================
# Piezas
# =====================================================================================================
J = 0.022          # junta de mortero
X0, X1 = -1.50, 1.50
ZT = 2.80
TABLERO = (-0.12, 0.56, 0.56, 1.70)   # x0, x1, z0, z1 del tablero de la palanca
G = Vector((0.22, 0.0, 1.02))          # eje de la palanca (x, -, z)
Y_CAD = -0.148                         # plano de la cadena (tambor)
POLEA_A = Vector((-1.073, -0.125, 2.20))
POLEA_B = Vector((0.263, Y_CAD, 2.20))
R_POLEA = 0.08
R_TAMBOR = 0.12


def hiladas(rng):
    tramos = [(0.0, 1.42, 6), (1.42, 2.34, 4), (2.34, 2.60, 1), (2.60, 2.80, 1)]
    zs = [0.0]
    for z0, z1, n in tramos:
        hs = [rng.uniform(0.85, 1.15) for _ in range(n)]; s = sum(hs); acc = z0
        for h in hs[:-1]:
            acc += (z1 - z0) * h / s; zs.append(acc)
        zs.append(z1)
    return zs


def reparte(rng, x0, x1, previas, lmin=0.25, lmax=0.54, primera=None):
    mejor = None
    for _ in range(60):
        xs = [x0]; x = x0
        if primera:
            x = primera; xs.append(x)
        while x1 - x > lmax:
            L = rng.uniform(lmin, lmax) if len(xs) > 1 else rng.uniform(0.16, lmax)
            x += L; xs.append(x)
        if x1 - x < 0.15 and len(xs) > 1:
            xs.pop()
        xs.append(x1)
        internas = xs[1:-1]
        peor = min([min([abs(a - b) for b in previas], default=1.0) for a in internas], default=1.0)
        if mejor is None or peor > mejor[0]:
            mejor = (peor, xs)
        if peor > 0.08:
            break
    return mejor[1]


PALETA = [((0.88, 0.84, 0.78), 0.34), ((0.95, 0.83, 0.66), 0.20), ((0.88, 0.78, 0.74), 0.12),
          ((0.78, 0.80, 0.81), 0.20), ((0.68, 0.62, 0.56), 0.14)]


def elige_tinte(rng):
    r = rng.random(); acc = 0
    for c, p in PALETA:
        acc += p
        if r <= acc:
            break
    b = rng.uniform(0.80, 1.05)
    return (c[0] * b, c[1] * b, c[2] * b)


def deforma(bm, tam, rng, d=(0.012, 0.005, 0.010)):
    """Mueve las ocho esquinas de una caja por separado (interpolación trilineal): sillar irregular, no ladrillo."""
    esq = {(sx, sy, sz): Vector((rng.uniform(-1, 1) * d[0], rng.uniform(-1, 1) * d[1], rng.uniform(-1, 1) * d[2]))
           for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)}
    for v in bm.verts:
        p = [max(-1.0, min(1.0, v.co[i] / (tam[i] / 2))) for i in range(3)]
        off = Vector()
        for (sx, sy, sz), o in esq.items():
            off += o * ((1 + sx * p[0]) * (1 + sy * p[1]) * (1 + sz * p[2]) / 8)
        v.co += off


def muro():
    rng = random.Random(2803)
    m = Malla('Muro_Sillares', angulo=58)
    zs = hiladas(rng)
    previas = []
    for i in range(len(zs) - 1):
        za, zb = zs[i], zs[i + 1]
        if za >= 2.33 and zb <= 2.61:      # hilada tapada por la viga
            previas = []
            continue
        if zb <= 1.4201:                     # junto al vano de la compuerta
            xs = reparte(rng, -0.865, X1, previas)
        elif abs(za - 1.42) < 1e-3:          # hilada del dintel
            xs = reparte(rng, X0, X1, previas, primera=-0.66)
        else:
            xs = reparte(rng, X0, X1, previas)
        previas = xs[1:-1]
        for xa, xb in zip(xs[:-1], xs[1:]):
            x0t, x1t, z0t, z1t = TABLERO
            if xa > x0t + 0.02 and xb < x1t - 0.02 and za > z0t + 0.02 and zb < z1t - 0.02:
                continue
            w = xb - xa - J; h = zb - za - J
            sal = rng.uniform(0.0, 0.02)
            yf, yb = -sal, 0.30
            bm = bm_caja((w, yb - yf, h), bisel=rng.uniform(0.016, 0.032))
            lc = bm.faces.layers.int.get('canto')
            bm.normal_update()
            fr = [f for f in bm.faces if f.normal.y < -0.99 and not f[lc]]
            if fr:
                bmesh.ops.inset_individual(bm, faces=fr, thickness=min(w, h) * rng.uniform(0.16, 0.24),
                                           depth=rng.uniform(0.008, 0.018), use_even_offset=True)
            deforma(bm, (w, yb - yf, h), rng)
            M = M_(((xa + xb) / 2, (yf + yb) / 2, (za + zb) / 2),
                   (rng.uniform(-0.8, 0.8), rng.uniform(-1.4, 1.4), rng.uniform(-0.6, 0.6)))
            m.agrega(bm, M, 'Piedra', esc=1.0, off=(rng.random(), rng.random()), tinte=elige_tinte(rng),
                     campo=campo_muro)
    m.crea()
    # núcleo de mortero que asoma por las juntas
    mm = Malla('Muro_Mortero', angulo=30)
    bm = bm_caja((2.97, 0.30, 2.79), bisel=0.0)
    mm.agrega(bm, M_((0, 0.012 + 0.15, 2.79 / 2)), 'Mortero', esc=2.0, campo=campo_muro)
    mm.crea()


def viga():
    m = Malla('Viga', angulo=40)
    bm = bm_caja((3.12, 0.25, 0.26), bisel=0.024, segs=2, cortes=12, alabeo=0.005, sem=7)
    m.agrega(bm, M_((0.0, -0.125, 2.47)), 'MaderaViga', esc=0.8, grano=0, off=(0.13, 0.41), campo=campo_madera_muro)
    # clavijas de la unión con la zapata
    for x in (1.30, 1.44):
        bm = bm_torno([(0.0, 0.0), (0.016, 0.0), (0.016, 0.012), (0.012, 0.016), (0.0, 0.016)], 8)
        m.agrega(bm, orienta((0, -1, 0), (x, -0.25, 2.40)), 'MaderaViga', esc=4.0, off=(0.3, 0.6))
    m.crea()


def poste():
    m = Malla('Poste', angulo=40)
    bm = bm_caja((0.18, 0.18, 2.10), bisel=0.024, segs=2, cortes=10, alabeo=0.004, sem=3)
    m.agrega(bm, M_((1.33, -0.11, 0.12 + 1.05)), 'MaderaViga', esc=0.8, grano=2, off=(0.5, 0.2),
             campo=campo_madera_muro)
    # zapata con el extremo izquierdo redondeado
    cont = [(1.56, 2.34), (1.04, 2.34)]
    for k in range(7):
        a = pi / 2 * k / 6
        cont.append((1.04 + 0.14 * (1 - cos(a)), 2.34 - 0.03 - 0.09 * sin(a)))
    cont += [(1.56, 2.22)]
    bm = bm_prisma(list(reversed(cont)), -0.215, -0.005, ch=0.012)
    m.agrega(bm, None, 'MaderaViga', esc=0.8, grano=0, off=(0.71, 0.3), campo=campo_madera_muro)
    # clavijas en la cara del poste, a la altura del jabalcón
    for z in (1.86, 1.98):
        bm = bm_torno([(0.0, 0.0), (0.015, 0.0), (0.015, 0.01), (0.011, 0.014), (0.0, 0.014)], 8)
        m.agrega(bm, orienta((0, -1, 0), (1.29, -0.20, z)), 'MaderaViga', esc=4.0)
    m.crea(origen=(1.33, -0.11, 0.12))

    b = Malla('Poste_Basa', angulo=50)
    bm = bm_caja((0.30, 0.265, 0.12), bisel=0.02)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.x *= 0.86; v.co.y *= 0.86
    lc = bm.faces.layers.int.get('canto')
    bm.normal_update()
    top = [f for f in bm.faces if f.normal.z > 0.99 and not f[lc]]
    bmesh.ops.inset_individual(bm, faces=top, thickness=0.03, depth=0.006, use_even_offset=True)
    b.agrega(bm, M_((1.33, -0.1375, 0.06)), 'Piedra', esc=1.0, off=(0.37, 0.18), tinte=(0.98, 0.93, 0.86),
             campo=lambda p, c: c * (0.8 + 0.2 * sstep(0.0, 0.12, p.z)))
    b.crea()

    jb = Malla('Jabalcon', angulo=40)
    A = Vector((1.30, -0.11, 1.74)); B = Vector((0.90, -0.11, 2.39))
    pts = []
    for k in range(11):
        t = k / 10
        p = A.lerp(B, t)
        p += Vector((-0.6, 0, -0.8)).normalized() * (0.045 * sin(pi * t))
        pts.append(p)
    sec = [(0.050, 0.040), (0.040, 0.050), (-0.040, 0.050), (-0.050, 0.040), (-0.050, -0.040), (-0.040, -0.050),
           (0.040, -0.050), (0.050, -0.040)]
    bm = bm_tubo(pts, 1.0, perfil=[(a * 0.85, b * 0.95) for a, b in sec], normal0=(0, 1, 0))
    jb.agrega(bm, None, 'MaderaViga', esc=0.8, off=(0.2, 0.5), campo=campo_madera_muro)
    jb.crea()


def suelo():
    rng = random.Random(731)
    m = Malla('Suelo_Tablas', angulo=40)
    x = -1.575
    while x < 1.57:
        w = rng.uniform(0.17, 0.235)
        x1 = min(x + w, 1.575)
        if 1.575 - x1 < 0.08:
            x1 = 1.575
        cortes = [-1.20, 0.0]
        if rng.random() < 0.65:
            cortes.insert(1, rng.uniform(-0.95, -0.25))
        for ya, yb in zip(cortes[:-1], cortes[1:]):
            dz = rng.uniform(-0.003, 0.002)
            alto = 0.044 + dz
            bm = bm_caja((x1 - x - 0.006, yb - ya - 0.006, alto), bisel=0.006)
            cx = (x + x1) / 2; cy = (ya + yb) / 2
            b = rng.uniform(0.86, 1.06)
            tin = (b * rng.uniform(0.97, 1.03), b, b * rng.uniform(0.94, 1.02))
            m.agrega(bm, M_((cx, cy, -0.045 + alto / 2), (rng.uniform(-0.25, 0.25), rng.uniform(-0.4, 0.4), 0)),
                     'MaderaSuelo', esc=0.8, grano=1, off=(rng.random(), rng.random()), tinte=tin, campo=campo_suelo)
            for ye in (ya + 0.045, yb - 0.045):
                if ye > -0.06:
                    continue
                for sx in (-1, 1):
                    px = cx + sx * (x1 - x) * 0.28
                    m.agrega(bm_caja((0.014, 0.014, 0.005), bisel=0.0),
                             M_((px, ye, dz + 0.0015), (0, 0, rng.uniform(0, 90))), 'Hierro', esc=3.0,
                             campo=campo_suelo, forma=0.15)
        x = x1
    m.crea(origen=(0, -0.6, -0.045))


def zocalo():
    m = Malla('Zocalo', angulo=40)
    for xa, xb, sem in ((-0.74, 0.32, 1), (0.326, 1.19, 2)):
        bm = bm_caja((xb - xa - 0.004, 0.024, 0.16), bisel=0.005)
        m.agrega(bm, M_(((xa + xb) / 2, -0.032, 0.08)), 'MaderaClara', esc=0.8, grano=0, off=(0.2 * sem, 0.37),
                 tinte=(0.86, 0.80, 0.74), campo=campo_madera_muro)
        bm = bm_caja((xb - xa - 0.004, 0.026, 0.022), bisel=0.008, segs=1)
        m.agrega(bm, M_(((xa + xb) / 2, -0.036, 0.168)), 'MaderaClara', esc=0.8, grano=0, off=(0.1, 0.11 * sem),
                 tinte=(0.9, 0.84, 0.78), campo=campo_madera_muro)
    m.crea()


def compuerta():
    rng = random.Random(404)
    m = Malla('Compuerta', angulo=40)
    xa, xb = -1.45, -0.85
    anchos = 4
    w = (xb - xa) / anchos
    for i in range(anchos):
        x0 = xa + i * w
        top = 1.40 + rng.uniform(-0.008, 0.006)
        bm = bm_caja((w - 0.005, 0.034, top - 0.01), bisel=0.006)
        b = rng.uniform(0.85, 1.0)
        m.agrega(bm, M_((x0 + w / 2, -0.065, 0.01 + (top - 0.01) / 2)), 'MaderaClara', esc=0.8, grano=2,
                 off=(rng.random(), rng.random()), tinte=(b * 0.92, b * 0.9, b * 0.86), campo=campo_madera_muro)
    # travesaño alto de madera
    bm = bm_caja((xb - xa - 0.02, 0.022, 0.10), bisel=0.007)
    m.agrega(bm, M_(((xa + xb) / 2, -0.093, 1.345)), 'MaderaClara', esc=0.8, grano=0, off=(0.3, 0.7),
             tinte=(0.82, 0.78, 0.72), campo=campo_madera_muro)
    # flejes de hierro con remaches
    for z in (0.26, 1.08):
        bm = bm_caja((xb - xa - 0.01, 0.007, 0.05), bisel=0.002)
        m.agrega(bm, M_(((xa + xb) / 2, -0.0855, z)), 'Hierro', esc=3.0, campo=campo_hierro)
        for i in range(anchos):
            remache(m, (xa + (i + 0.5) * w, -0.089, z), r=0.009)
    # zapata de hierro abajo
    bm = bm_caja((xb - xa - 0.01, 0.04, 0.025), bisel=0.003)
    m.agrega(bm, M_(((xa + xb) / 2, -0.065, 0.0225)), 'Hierro', esc=3.0, campo=campo_hierro)
    # cáncamo donde engancha la cadena
    cx = POLEA_A.x - R_POLEA
    bm = bm_caja((0.07, 0.03, 0.05), bisel=0.004)
    m.agrega(bm, M_((cx, -0.115, 1.37)), 'Hierro', esc=3.0)
    perno(m, (cx, -0.13, 1.37), lado=0.022, alto=0.008, arandela=False, giro=45)
    bm = bm_caja((0.016, 0.016, 0.05), bisel=0.003)
    m.agrega(bm, M_((cx, POLEA_A.y, 1.405)), 'Hierro', esc=3.0)
    anillo = [(0.022 * sin(t), 0.022 * cos(t)) for t in np.linspace(0, tau, 14, endpoint=False)]
    bm = bm_tubo([(cx + a, POLEA_A.y, 1.452 + b) for a, b in anillo], 0.0065, lados=6, cerrado=True,
                 normal0=(0, 1, 0))
    m.agrega(bm, None, 'Hierro', esc=3.0)
    m.crea()

    for nombre, xc, lado in (('Compuerta_Guia_Izq', -1.50, -1), ('Compuerta_Guia_Der', -0.80, 1)):
        g = Malla(nombre, angulo=40)
        bm = bm_caja((0.12, 0.036, 2.34), bisel=0.008)
        g.agrega(bm, M_((xc, -0.023, 1.17)), 'MaderaViga', esc=0.8, grano=2, off=(0.1, 0.3), campo=campo_madera_muro)
        bm = bm_caja((0.068, 0.064, 2.34), bisel=0.006)
        g.agrega(bm, M_((xc + lado * 0.026, -0.073, 1.17)), 'MaderaViga', esc=0.8, grano=2, off=(0.6, 0.2),
                 campo=campo_madera_muro)
        bm = bm_caja((0.12, 0.022, 2.34), bisel=0.008)
        g.agrega(bm, M_((xc, -0.116, 1.17)), 'MaderaViga', esc=0.8, grano=2, off=(0.3, 0.8), campo=campo_madera_muro)
        bm = bm_caja((0.05, 0.006, 2.30), bisel=0.002)
        g.agrega(bm, M_((xc - lado * 0.03, -0.130, 1.17)), 'Hierro', esc=3.0, campo=campo_hierro)
        for z in np.arange(0.18, 2.3, 0.42):
            perno(g, (xc - lado * 0.03, -0.133, float(z)), lado=0.024, alto=0.009, giro=rng.uniform(0, 30),
                  arandela=False)
        g.crea()

    v = Malla('Compuerta_Vano', angulo=30)
    v.agrega(bm_caja((0.58, 0.05, 1.42), bisel=0.0), M_((-1.15, -0.015, 0.71)), 'Vano')
    v.crea()


def palanca():
    rng = random.Random(1550)
    x0t, x1t, z0t, z1t = TABLERO
    # --- tablero de roble atornillado a la piedra ---
    t = Malla('Palanca_Tablero', angulo=40)
    n = 3; w = (x1t - x0t) / n
    for i in range(n):
        za = z0t + rng.uniform(-0.01, 0.01); zb = z1t + rng.uniform(-0.012, 0.012)
        bm = bm_caja((w - 0.005, 0.042, zb - za), bisel=0.008)
        b = rng.uniform(0.88, 1.0)
        t.agrega(bm, M_((x0t + w * (i + 0.5), -0.041, (za + zb) / 2)), 'MaderaRoble', esc=0.8, grano=2,
                 off=(rng.random(), rng.random()), tinte=(b, b * 0.97, b * 0.93), campo=campo_madera_muro)
    for z in (0.66, 1.60):
        bm = bm_caja((x1t - x0t + 0.004, 0.006, 0.05), bisel=0.002)
        t.agrega(bm, M_(((x0t + x1t) / 2, -0.065, z)), 'Hierro', esc=3.0, campo=campo_hierro)
        for sx, xe in ((-1, x0t), (1, x1t)):
            bm = bm_caja((0.008, 0.044, 0.05), bisel=0.002)
            t.agrega(bm, M_((xe + sx * 0.004, -0.043, z)), 'Hierro', esc=3.0, campo=campo_hierro)
            bm = bm_caja((0.09, 0.007, 0.05), bisel=0.002)
            t.agrega(bm, M_((xe + sx * 0.049, -0.0245, z)), 'Hierro', esc=3.0, campo=campo_hierro)
            perno(t, (xe + sx * 0.06, -0.028, z), lado=0.028, alto=0.011, giro=rng.uniform(0, 40), arandela=False)
        for i in range(n):
            perno(t, (x0t + w * (i + 0.5), -0.068, z), lado=0.026, alto=0.010, giro=rng.uniform(-8, 8),
                  arandela=False)
    t.crea()

    # --- pletina de hierro con el cojinete ---
    p = Malla('Palanca_Placa', angulo=40)
    hw, hh, rc = 0.23, 0.25, 0.05
    cont = []
    for cx, cz, a0 in ((hw - rc, -hh + rc, -90), (hw - rc, hh - rc, 0), (-hw + rc, hh - rc, 90), (-hw + rc, -hh + rc, 180)):
        for k in range(5):
            a = radians(a0 + 90 * k / 4)
            cont.append((G.x + cx + rc * cos(a), G.z + cz + rc * sin(a)))
    bm = bm_prisma(cont, -0.077, -0.062, ch=0.004)
    p.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro)
    for sx in (-1, 1):
        for sz in (-1, 1):
            perno(p, (G.x + sx * (hw - 0.04), -0.077, G.z + sz * (hh - 0.04)), lado=0.03, alto=0.012,
                  giro=rng.uniform(0, 25), arandela=False)
    bm = bm_torno([(0.0, 0.0), (0.06, 0.0), (0.06, 0.010), (0.054, 0.016), (0.0, 0.016)], 20)
    p.agrega(bm, orienta((0, -1, 0), (G.x, -0.077, G.z)), 'Hierro', esc=3.0)
    p.crea()

    # --- rueda dentada ---
    r = Malla('Palanca_Rueda', angulo=35)
    dientes = 16; rt, rr, ri = 0.205, 0.178, 0.148
    ext = []; inn = []
    for k in range(dientes):
        a0 = tau * k / dientes; d = tau / dientes
        for f, rad in ((0.0, rr), (0.16, rt), (0.48, rt), (0.64, rr)):
            a = a0 + d * f
            ext.append((G.x + rad * cos(a), G.z + rad * sin(a)))
            inn.append((G.x + ri * cos(a), G.z + ri * sin(a)))
    bm = bm_anillo(ext, inn, -0.118, -0.094, ch=0.004)
    r.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.3)
    for k in range(6):
        a = tau * k / 6 + 0.26
        L = ri - 0.04
        bm = bm_caja((L + 0.01, 0.018, 0.026), bisel=0.0)
        mid = 0.045 + L / 2
        r.agrega(bm, M_((G.x + mid * cos(a), -0.106, G.z + mid * sin(a)), (0, -360 * a / tau, 0)), 'Hierro', esc=3.0,
                 campo=campo_hierro)
    bm = bm_torno([(0.02, -0.122), (0.052, -0.122), (0.056, -0.118), (0.056, -0.094), (0.052, -0.09), (0.02, -0.09)],
                  16, cerrado=True)
    r.agrega(bm, Matrix.Translation((G.x, 0, G.z)) @ Matrix.Rotation(radians(-90), 4, 'X'), 'Hierro', esc=3.0)
    r.crea(origen=(G.x, -0.106, G.z))

    # --- tambor de la cadena y eje ---
    d = Malla('Palanca_Tambor', angulo=35)
    perf = [(0.02, 0.124), (0.135, 0.124), (0.137, 0.128), (0.135, 0.132), (0.106, 0.134), (0.106, 0.162),
            (0.135, 0.164), (0.137, 0.168), (0.135, 0.172), (0.02, 0.172)]
    bm = bm_torno(perf, 20, cerrado=True)
    Mt = Matrix.Translation((G.x, 0, G.z)) @ Matrix.Rotation(radians(90), 4, 'X')
    d.agrega(bm, Mt, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.25)
    bm = bm_torno([(0.0, 0.077), (0.02, 0.077), (0.02, 0.24), (0.0, 0.24)], 10)
    d.agrega(bm, Mt, 'Hierro', esc=3.0)
    d.crea(origen=(G.x, Y_CAD, G.z))

    # --- palanca: vara, casquillo, anilla y cubo ---
    ang = -22.54
    Mv = Matrix.Translation((G.x, -0.205, G.z)) @ Matrix.Rotation(radians(ang), 4, 'Y')
    v = Malla('Palanca_Vara', angulo=38)
    bm = bm_torno([(0.022, -0.042), (0.048, -0.042), (0.052, -0.038), (0.052, -0.004), (0.048, 0.0), (0.022, 0.0)], 18,
                  cerrado=True)
    Mh = Matrix.Translation((G.x, -0.176, G.z)) @ Matrix.Rotation(radians(90), 4, 'X')
    v.agrega(bm, Mh, 'Hierro', esc=3.0, canto=0.25)
    bm = bm_torno([(0.0, 0.0), (0.03, 0.0), (0.03, 0.014), (0.026, 0.019), (0.0, 0.019)], 6, ang0=0.3)
    v.agrega(bm, orienta((0, -1, 0), (G.x, -0.218, G.z)), 'Hierro', esc=3.0, canto=0.3)
    bm = bm_caja((0.08, 0.07, 0.17), bisel=0.007)
    v.agrega(bm, Mv @ Matrix.Translation((0, 0, 0.09)), 'Hierro', esc=3.0, canto=0.3)
    for s in (0.07, 0.14):
        remache(v, Mv @ Vector((0, -0.035, s)), r=0.009)
    sec = [(0.5, 0.21), (0.21, 0.5), (-0.21, 0.5), (-0.5, 0.21), (-0.5, -0.21), (-0.21, -0.5), (0.21, -0.5),
           (0.5, -0.21)]
    pts = [Mv @ Vector((0, 0, s)) for s in np.linspace(0.15, 0.51, 8)]
    rad = [0.066 - 0.016 * k / 7 for k in range(8)]
    bm = bm_tubo(pts, rad, perfil=sec, normal0=(0, 1, 0))
    v.agrega(bm, None, 'MaderaPulida', esc=1.2, off=(0.2, 0.0), canto=0.0)
    bm = bm_torno([(0.0285, 0.0), (0.0325, 0.003), (0.0325, 0.022), (0.0285, 0.025)], 8, cerrado=True, ang0=pi / 8)
    v.agrega(bm, Mv @ Matrix.Translation((0, 0, 0.43)), 'Hierro', esc=3.0, canto=0.3)
    vara = v.crea(origen=(G.x, -0.205, G.z))

    # --- pomo (malla separada para que el juego lo haga brillar) ---
    po = Malla('Palanca_Pomo', angulo=60)
    sc = 0.5738
    bm = bm_torno([(0.0, 0.498), (0.031, 0.498), (0.035, 0.503), (0.035, 0.52), (0.031, 0.525), (0.024, 0.528),
                   (0.0, 0.528)], 16)
    po.agrega(bm, Mv, 'Laton', esc=3.0, canto=0.2)
    # pomo torneado en pera, con remate de latón
    perfb = [(0.0, sc - 0.050), (0.020, sc - 0.050), (0.024, sc - 0.040), (0.035, sc - 0.029), (0.045, sc - 0.013),
             (0.049, sc + 0.004), (0.047, sc + 0.019), (0.039, sc + 0.033), (0.026, sc + 0.042), (0.012, sc + 0.047),
             (0.0, sc + 0.048)]
    bm = bm_torno(perfb, 16)
    po.agrega(bm, Mv, 'Pomo', esc=2.0, canto=0.0, forma=0.06, tinte=(1.1, 1.06, 1.0))
    bm = bm_torno([(0.0, sc + 0.044), (0.013, sc + 0.044), (0.012, sc + 0.052), (0.007, sc + 0.058),
                   (0.0, sc + 0.060)], 10)
    po.agrega(bm, Mv, 'Laton', esc=3.0, canto=0.0)
    po.crea(origen=tuple(Mv @ Vector((0, 0, sc))), padre=vara)

    # --- cuadrante dentado: el recorrido de la palanca, sobre dos separadores ---
    cu = Malla('Palanca_Cuadrante', angulo=40)
    r0, r1 = 0.452, 0.488
    f0, f1 = -31.0, 7.0
    muescas = (-22.5, -8.0, 3.0)
    n_a = 12
    angs = [(f0 + (f1 - f0) * k / n_a, r1) for k in range(n_a + 1)]
    angs = [(f, r) for f, r in angs if all(abs(f - m_) > 1.6 for m_ in muescas)]
    for m_ in muescas:
        angs += [(m_ - 1.5, r1), (m_ - 0.7, r1 - 0.016), (m_ + 0.7, r1 - 0.016), (m_ + 1.5, r1)]
    angs.sort()
    ext = [(G.x + rr * sin(radians(f)), G.z + rr * cos(radians(f))) for f, rr in angs]
    inn = [(G.x + r0 * sin(radians(f0 + (f1 - f0) * k / n_a)), G.z + r0 * cos(radians(f0 + (f1 - f0) * k / n_a)))
           for k in range(n_a, -1, -1)]
    bm = bm_prisma(ext + inn, -0.166, -0.154, ch=0.002)
    cu.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.35)
    for f in (f0 + 2.5, f1 - 2.5):
        rm = (r0 + r1) / 2
        px, pz = G.x + rm * sin(radians(f)), G.z + rm * cos(radians(f))
        bm = bm_caja((0.028, 0.092, 0.028), bisel=0.004)
        cu.agrega(bm, M_((px, -0.108, pz), (0, -f, 0)), 'Hierro', esc=3.0, campo=campo_hierro)
        perno(cu, (px, -0.166, pz), lado=0.02, alto=0.008, giro=-f, arandela=False)
    cu.crea(origen=(G.x, -0.16, G.z + r0))

    # --- trinquete con su resorte ---
    tq = Malla('Palanca_Trinquete', angulo=40)
    piv = Vector((0.43, 0.0, 1.235))
    a_t = radians(30)
    tip = Vector((G.x + 0.188 * cos(a_t), 0, G.z + 0.188 * sin(a_t)))
    d2 = Vector((tip.x - piv.x, tip.z - piv.z)); L = d2.length; d2.normalize()
    pp = Vector((-d2.y, d2.x))
    cont = []
    for k in range(9):
        a = atan2(pp.y, pp.x) + pi * k / 8
        cont.append((piv.x + 0.026 * cos(a), piv.z + 0.026 * sin(a)))
    for f, wdt in ((0.55, 0.018), (0.85, 0.012)):
        q = Vector((piv.x, piv.z)) + d2 * (L * f) - pp * wdt
        cont.append((q.x, q.y))
    q = Vector((piv.x, piv.z)) + d2 * (L + 0.006)
    cont.append((q.x, q.y))
    for f, wdt in ((0.9, 0.012), (0.55, 0.02)):
        q = Vector((piv.x, piv.z)) + d2 * (L * f) + pp * wdt
        cont.append((q.x, q.y))
    bm = bm_prisma(cont, -0.115, -0.097, ch=0.003)
    tq.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.3)
    bm = bm_torno([(0.0, 0.0), (0.014, 0.0), (0.014, 0.05), (0.02, 0.05), (0.02, 0.056), (0.016, 0.062), (0.0, 0.063)], 10)
    tq.agrega(bm, orienta((0, -1, 0), (piv.x, -0.062, piv.z)), 'Hierro', esc=3.0, canto=0.3)
    # resorte de lámina que aprieta el trinquete contra los dientes
    sp = [(0.50, -0.106, 1.33), (0.49, -0.106, 1.30), (0.465, -0.106, 1.275), (0.44, -0.106, 1.262),
          (0.415, -0.106, 1.255)]
    bm = bm_tubo(sp, 1.0, perfil=[(0.004, 0.009), (-0.004, 0.009), (-0.004, -0.009), (0.004, -0.009)],
                 normal0=(1, 0, 0))
    tq.agrega(bm, None, 'Hierro', esc=3.0)
    perno(tq, (0.50, -0.062, 1.335), lado=0.024, alto=0.01, giro=10)
    tq.crea(origen=(piv.x, -0.106, piv.z))

    # --- contrapeso colgado de la cadena ---
    c = Malla('Contrapeso', angulo=40)
    cx = G.x - R_TAMBOR
    perf = [(0.0, 0.47), (0.066, 0.47), (0.075, 0.477), (0.079, 0.492), (0.079, 0.59), (0.072, 0.64), (0.056, 0.672),
            (0.034, 0.688), (0.0, 0.692)]
    bm = bm_torno(perf, 8, ang0=pi / 8)
    c.agrega(bm, Matrix.Translation((cx, Y_CAD, 0)), 'Hierro', esc=3.0, campo=campo_hierro, canto=0.25)
    for z in (0.505, 0.56):
        bm = bm_torno([(0.080, 0.0), (0.085, 0.004), (0.085, 0.016), (0.080, 0.02)], 8, cerrado=True, ang0=pi / 8)
        c.agrega(bm, Matrix.Translation((cx, Y_CAD, z)), 'Hierro', esc=3.0, canto=0.3)
    bm = bm_caja((0.016, 0.016, 0.04), bisel=0.003)
    c.agrega(bm, M_((cx, Y_CAD, 0.705)), 'Hierro', esc=3.0)
    anillo = [(0.022 * sin(t), 0.022 * cos(t)) for t in np.linspace(0, tau, 14, endpoint=False)]
    bm = bm_tubo([(cx + a, Y_CAD, 0.746 + b) for a, b in anillo], 0.0065, lados=6, cerrado=True, normal0=(0, 1, 0))
    c.agrega(bm, None, 'Hierro', esc=3.0)
    c.crea()


def poleas():
    for nombre, C in (('Polea_Compuerta', POLEA_A), ('Polea_Palanca', POLEA_B)):
        h = Malla(nombre, angulo=40)
        bm = bm_caja((0.13, 0.10, 0.012), bisel=0.003)
        h.agrega(bm, M_((C.x, C.y, 2.334)), 'Hierro', esc=3.0, campo=campo_hierro)
        for sx in (-1, 1):
            perno(h, (C.x + sx * 0.047, C.y, 2.328), eje=(0, 0, -1), lado=0.022, alto=0.009, arandela=False, giro=8)
        cont = [(-0.018, 0.128), (0.018, 0.128), (0.018, 0.0)]
        for k in range(1, 8):
            a = -pi * k / 8
            cont.append((0.024 * cos(a), 0.024 * sin(a)))
        cont.append((-0.018, 0.0))
        cont = [(C.x + x, C.z + z) for x, z in cont]
        for sy in (-1, 1):
            y = C.y + sy * 0.036
            bm = bm_prisma(cont, y - 0.004, y + 0.004, ch=0.0015)
            h.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.3)
        bm = bm_torno([(0.0, -0.05), (0.011, -0.05), (0.011, 0.05), (0.0, 0.05)], 8)
        h.agrega(bm, Matrix.Translation((C.x, C.y, C.z)) @ Matrix.Rotation(radians(90), 4, 'X'), 'Hierro', esc=3.0)
        for sy in (-1, 1):
            bm = bm_torno([(0.0, 0.0), (0.016, 0.0), (0.016, 0.008), (0.0, 0.009)], 6)
            h.agrega(bm, orienta((0, sy, 0), (C.x, C.y + sy * 0.040, C.z)), 'Hierro', esc=3.0, canto=0.3)
        h.crea(origen=(C.x, C.y, C.z))

        w = Malla(nombre + '_Rueda', angulo=35)
        perf = [(0.012, -0.025), (0.03, -0.025), (0.034, -0.009), (0.058, -0.009), (0.062, -0.025), (0.085, -0.025),
                (0.087, -0.02), (0.064, -0.004), (0.064, 0.004), (0.087, 0.02), (0.085, 0.025), (0.062, 0.025),
                (0.058, 0.009), (0.034, 0.009), (0.03, 0.025), (0.012, 0.025)]
        bm = bm_torno(perf, 14, cerrado=True)
        w.agrega(bm, Matrix.Translation((C.x, C.y, C.z)) @ Matrix.Rotation(radians(90), 4, 'X'), 'MaderaViga',
                 esc=2.0, canto=0.25)
        w.crea(origen=(C.x, C.y, C.z))


def recorrido_cadena():
    """Polilínea densa del eje de la cadena: compuerta → polea A → viga → polea B → tambor → contrapeso."""
    pts = []

    def arco(c, r, a0, a1, y0, y1, n=14):
        for k in range(n + 1):
            a = radians(a0 + (a1 - a0) * k / n)
            pts.append(Vector((c.x + r * cos(a), y0 + (y1 - y0) * k / n, c.z + r * sin(a))))

    xa = POLEA_A.x - R_POLEA
    pts.append(Vector((xa, POLEA_A.y, 1.478)))
    arco(POLEA_A, R_POLEA, 180, 90, POLEA_A.y, POLEA_A.y)
    arco(POLEA_B, R_POLEA, 90, 0, Y_CAD, Y_CAD)
    arco(Vector((G.x, 0, G.z)), R_TAMBOR, 0, 180, Y_CAD, Y_CAD, 20)
    pts.append(Vector((G.x - R_TAMBOR, Y_CAD, 0.778)))
    out = [pts[0]]
    for p in pts[1:]:
        if (p - out[-1]).length > 1e-5:
            out.append(p)
    return out


def muestrea(pts, paso):
    acc = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        acc.append(acc[-1] + (b - a).length)
    tot = acc[-1]
    res = []
    s = 0.0; j = 0
    while s <= tot + 1e-9:
        while j < len(acc) - 2 and acc[j + 1] < s:
            j += 1
        t = (s - acc[j]) / max(1e-9, acc[j + 1] - acc[j])
        res.append(pts[j].lerp(pts[j + 1], min(1.0, t)))
        s += paso
    return res


def eslabon(m, a, b, plano, rw=0.0062, medio=0.0155):
    """Eslabón entre dos puntos de contacto a y b; `plano` = normal de su plano."""
    eje = (b - a)
    L = eje.length
    t = eje.normalized()
    nrm = Vector(plano)
    nrm = (nrm - t * nrm.dot(t)).normalized()
    s = t.cross(nrm)
    c = (a + b) / 2
    lc = L / 2 + rw - medio
    loop = [(medio, -lc), (medio, lc), (0, lc + medio), (-medio, lc), (-medio, -lc), (0, -lc - medio)]
    pts = [c + s * x + t * y for x, y in loop]
    bm = bm_tubo(pts, rw, lados=4, cerrado=True, normal0=nrm, ang0=pi / 4)
    m.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.0, forma=0.12)


def cadena():
    m = Malla('Cadena', angulo=80)
    pts = muestrea(recorrido_cadena(), 0.045)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        t = (b - a).normalized()
        perp = Vector((0, 1, 0)) if i % 2 == 0 else t.cross(Vector((0, 1, 0)))
        eslabon(m, a, b, perp)
    m.crea()
    return len(pts) - 1


def farol():
    # brazo de forja atornillado a la viga
    b = Malla('Farol_Brazo', angulo=50)
    x = FAROL.x
    bm = bm_caja((0.07, 0.008, 0.18), bisel=0.002)
    b.agrega(bm, M_((x, -0.254, 2.47)), 'Hierro', esc=3.0, campo=campo_hierro)
    for z in (2.40, 2.54):
        remache(b, (x, -0.258, z), r=0.011)
    sq = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    ye = FAROL.y - 0.04
    brazo = [(x, -0.258, 2.50), (x, -0.33, 2.50), (x, ye + 0.035, 2.50), (x, ye, 2.505)]
    for k in range(1, 12):
        a = -pi / 2 - tau * 0.85 * k / 11
        r = 0.032 * (1 - 0.55 * k / 11)
        brazo.append((x, ye - r * cos(a), 2.537 + r * sin(a)))
    bm = bm_tubo(brazo, 0.0085, perfil=sq, normal0=(1, 0, 0))
    b.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.0)
    vol = [(x, -0.258, 2.40), (x, -0.295, 2.403), (x, -0.33, 2.415), (x, -0.36, 2.437), (x, -0.385, 2.466),
           (x, -0.40, 2.50)]
    bm = bm_tubo(vol, 0.0065, perfil=sq, normal0=(1, 0, 0))
    b.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.0)
    cur = [(x, -0.258 - 0.026 + 0.026 * cos(a), 2.40 - 0.026 * sin(a) * 0.9) for a in np.linspace(0.3, 4.6, 10)]
    bm = bm_tubo(cur, 0.005, perfil=sq, normal0=(1, 0, 0))
    b.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.0)
    # gancho en J
    yh = FAROL.y
    gan = [(x, yh, 2.50), (x, yh, 2.46), (x, yh, 2.445)]
    for k in range(1, 9):
        a = pi + pi * 1.1 * k / 8
        gan.append((x, yh + 0.018 + 0.018 * cos(a), 2.445 + 0.018 * sin(a)))
    bm = bm_tubo(gan, 0.0055, lados=6, normal0=(1, 0, 0))
    b.agrega(bm, None, 'Hierro', esc=3.0, campo=campo_hierro, canto=0.0)
    # cadenilla
    zc = 2.432
    for i in range(7):
        a = Vector((x, yh, zc - i * 0.040)); bb = Vector((x, yh, zc - (i + 1) * 0.040))
        eslabon(b, a, bb, (0, 1, 0) if i % 2 else (1, 0, 0), rw=0.0045, medio=0.011)
    b.crea(origen=(x, -0.33, 2.38))

    # cuerpo del farol: origen en la anilla para que pueda balancearse
    ztop = zc - 7 * 0.040
    f = Malla('Farol', angulo=45)
    xc, yc = FAROL.x, FAROL.y
    anillo = [(0.02 * sin(t), 0.02 * cos(t)) for t in np.linspace(0, tau, 14, endpoint=False)]
    bm = bm_tubo([(xc + a, yc, ztop - 0.024 + bz) for a, bz in anillo], 0.005, lados=6, cerrado=True, normal0=(0, 1, 0))
    f.agrega(bm, None, 'Hierro', esc=3.0, canto=0.0)
    zr = ztop - 0.045  # arranque del sombrerete
    bm = bm_torno([(0.0, zr + 0.003), (0.016, zr + 0.003), (0.02, zr - 0.006), (0.032, zr - 0.02), (0.036, zr - 0.028),
                   (0.0, zr - 0.028)], 10)
    f.agrega(bm, Matrix.Translation((xc, yc, 0)), 'Hierro', esc=3.0, canto=0.3)
    # tejadillo a cuatro aguas con alero
    zt0 = zr - 0.028
    bm = bm_torno([(0.0, zt0), (0.03, zt0), (0.062, zt0 - 0.045), (0.105, zt0 - 0.072), (0.118, zt0 - 0.08),
                   (0.114, zt0 - 0.088), (0.0, zt0 - 0.088)], 4, ang0=pi / 4)
    f.agrega(bm, Matrix.Translation((xc, yc, 0)), 'Hierro', esc=3.0, canto=0.3, campo=campo_hierro)
    zc0 = zt0 - 0.088           # techo del cuerpo
    zb1 = zc0 - 0.215           # base del cuerpo
    h = 0.076
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm = bm_caja((0.014, 0.014, zc0 - zb1 + 0.01), bisel=0.002)
            f.agrega(bm, M_((xc + sx * h, yc + sy * h, (zc0 + zb1) / 2)), 'Hierro', esc=3.0, campo=campo_hierro)
    for z in (zc0 - 0.008, zb1 + 0.008):
        for ax in (0, 1):
            for s in (-1, 1):
                tam = (0.17, 0.012, 0.014) if ax == 0 else (0.012, 0.17, 0.014)
                pos = (xc, yc + s * h, z) if ax == 0 else (xc + s * h, yc, z)
                f.agrega(bm_caja(tam, bisel=0.002), M_(pos), 'Hierro', esc=3.0, campo=campo_hierro)
    for ax in (0, 1):
        for s in (-1, 1):
            pos = (xc, yc + s * (h + 0.001), (zc0 + zb1) / 2) if ax == 0 else (xc + s * (h + 0.001), yc, (zc0 + zb1) / 2)
            f.agrega(bm_caja((0.006, 0.006, zc0 - zb1), bisel=0.0), M_(pos), 'Hierro', esc=3.0, campo=campo_hierro)
            tam2 = (0.15, 0.006, 0.006) if ax == 0 else (0.006, 0.15, 0.006)
            f.agrega(bm_caja(tam2, bisel=0.0), M_((pos[0], pos[1], zb1 + 0.075)), 'Hierro', esc=3.0,
                     campo=campo_hierro)
    # bandeja, plato de la vela y remate
    bm = bm_caja((0.19, 0.19, 0.024), bisel=0.006, segs=1)
    f.agrega(bm, M_((xc, yc, zb1 - 0.010)), 'Hierro', esc=3.0, campo=campo_hierro, canto=0.3)
    bm = bm_torno([(0.0, 0.0), (0.04, 0.0), (0.044, 0.008), (0.04, 0.01), (0.0, 0.006)], 12)
    f.agrega(bm, Matrix.Translation((xc, yc, zb1 + 0.002)), 'Laton', esc=3.0, canto=0.2)
    bm = bm_torno([(0.0, 0.0), (0.05, 0.0), (0.035, -0.014), (0.018, -0.03), (0.007, -0.044), (0.0, -0.05)], 8,
                  ang0=pi / 8)
    f.agrega(bm, Matrix.Translation((xc, yc, zb1 - 0.022)), 'Hierro', esc=3.0, canto=0.2)
    farol_ob = f.crea(origen=(xc, yc, ztop), sombra=False)

    cr = Malla('Farol_Cristal', angulo=30)
    for ax in (0, 1):
        for s in (-1, 1):
            tam = (0.142, 0.003, zc0 - zb1 - 0.02) if ax == 0 else (0.003, 0.142, zc0 - zb1 - 0.02)
            pos = (xc, yc + s * (h - 0.002), (zc0 + zb1) / 2) if ax == 0 else (xc + s * (h - 0.002), yc, (zc0 + zb1) / 2)
            cr.agrega(bm_caja(tam, bisel=0.0), M_(pos), 'CristalFarol')
    cr.crea(origen=(xc, yc, zb1), padre=farol_ob, sombra=False)

    ve = Malla('Farol_Vela', angulo=60)
    zv = zb1 + 0.012
    bm = bm_torno([(0.0, zv), (0.021, zv), (0.022, zv + 0.03), (0.021, zv + 0.062), (0.017, zv + 0.068),
                   (0.012, zv + 0.064), (0.004, zv + 0.066), (0.0, zv + 0.066)], 12)
    ve.agrega(bm, Matrix.Translation((xc, yc, 0)), 'Cera', canto=0.0, forma=0.15)
    bm = bm_torno([(0.0, 0.0), (0.006, 0.0), (0.008, -0.012), (0.005, -0.026), (0.0, -0.03)], 6)
    ve.agrega(bm, Matrix.Translation((xc + 0.019, yc - 0.008, zv + 0.064)), 'Cera', canto=0.0)
    mecha = [(xc, yc, zv + 0.064), (xc + 0.001, yc, zv + 0.074)]
    ve.agrega(bm_tubo(mecha, 0.0012, lados=4), None, 'Hierro', esc=3.0)
    ve.crea(origen=(xc, yc, zv), padre=farol_ob, sombra=False)

    ll = Malla('Farol_Llama', angulo=80)
    zl = zv + 0.07
    bm = bm_torno([(0.0, zl), (0.006, zl + 0.004), (0.0085, zl + 0.012), (0.0075, zl + 0.022), (0.004, zl + 0.034),
                   (0.0, zl + 0.044)], 8)
    ll.agrega(bm, Matrix.Translation((xc, yc, 0)), 'Llama', canto=0.0, forma=0.0)
    ll.crea(origen=(xc, yc, zl), padre=farol_ob, sombra=False)

    luz = bpy.data.lights.new('Luz_Farol', 'POINT')
    luz.energy = float(os.environ.get('LUZ_FAROL', '80'))
    luz.color = (1.0, 0.62, 0.32)
    luz.shadow_soft_size = 0.014
    lo = bpy.data.objects.new('Luz_Farol', luz)
    lo.location = (xc, yc, zl + 0.016)
    COLE.objects.link(lo)
    lo.parent = farol_ob
    lo.matrix_parent_inverse = Matrix.Translation(farol_ob.location).inverted()
    return zl + 0.016


def saco():
    rng = random.Random(91)
    m = Malla('Saco', angulo=75)
    cx, cy = -0.52, -0.215
    perfil = [(0.0, 0.0), (0.12, 0.0), (0.168, 0.022), (0.188, 0.07), (0.192, 0.15), (0.186, 0.24), (0.168, 0.31),
              (0.13, 0.37), (0.085, 0.415), (0.052, 0.442), (0.05, 0.458), (0.07, 0.48), (0.09, 0.505), (0.078, 0.53),
              (0.04, 0.545), (0.0, 0.548)]
    lados = 16
    bm = nuevo_bm()
    an = []
    fases = [rng.uniform(0, tau) for _ in range(4)]
    for j, (r, z) in enumerate(perfil):
        if r == 0:
            an.append([bm.verts.new((0, 0, z))])
            continue
        anillo = []
        for k in range(lados):
            a = tau * k / lados
            cuello = sstep(0.26, 0.44, z) * (1 - sstep(0.47, 0.5, z))
            copete = sstep(0.46, 0.5, z)
            pl = 1 + (0.03 + 0.11 * cuello) * sin(a * 7 + 0.7 * sin(a * 3 + fases[0])) + 0.16 * copete * sin(a * 9 + fases[1])
            pl *= 1 + 0.035 * sin(a * 2 + fases[2] + z * 6) + 0.02 * sin(a * 5 + z * 13)
            rr = r * pl
            x = rr * cos(a); y = rr * sin(a) * 0.80
            y += 0.09 * (z / 0.548) ** 1.6
            x += 0.025 * (z / 0.548) ** 2
            y = min(y, -0.022 - cy)
            z2 = max(0.0, z) if z < 0.03 else z + 0.006 * sin(a * 3 + fases[3])
            anillo.append(bm.verts.new((x, y, z2)))
        an.append(anillo)
    for a, b in zip(an[:-1], an[1:]):
        if len(a) == 1:
            for k in range(lados):
                bm.faces.new((a[0], b[k], b[(k + 1) % lados]))
        elif len(b) == 1:
            for k in range(lados):
                bm.faces.new((a[k], a[(k + 1) % lados], b[0]))
        else:
            for k in range(lados):
                bm.faces.new((a[k], a[(k + 1) % lados], b[(k + 1) % lados], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    def campo_saco(p, c):
        c = c * (0.72 + 0.28 * sstep(0.0, 0.35, p.z))
        polvo = sstep(0.40, 0.52, p.z) * 0.45     # harina en la boca del saco
        return c * (1 - polvo) + Vector((1.25, 1.2, 1.12)) * polvo
    m.agrega(bm, Matrix.Translation((cx, cy, 0)), 'Arpillera', esc=3.0, off=(0.3, 0.1), canto=0.0, forma=0.12,
             campo=campo_saco)
    # atadura del cuello
    zc = 0.452
    pts = []
    for k in range(16):
        a = tau * k / 16
        r = 0.056
        y = r * sin(a) * 0.8 + 0.09 * (zc / 0.548) ** 1.6
        pts.append((cx + r * cos(a) + 0.025 * (zc / 0.548) ** 2, cy + min(y, -0.022 - cy), zc + 0.004 * sin(a * 2)))
    bm = bm_tubo(pts, 0.0095, lados=5, cerrado=True, normal0=(0, 0, 1))
    m.agrega(bm, None, 'Cuerda', esc=10.0, canto=0.0)
    for s, dz in ((1, 0.0), (-1, 0.01)):
        p0 = Vector((cx - 0.05 + 0.012, cy - 0.03, zc))
        cola = [p0, p0 + Vector((-0.02, -0.012 * s, -0.04)), p0 + Vector((-0.03, -0.02 * s, -0.09 - dz)),
                p0 + Vector((-0.032, -0.024 * s, -0.12 - dz))]
        bm = bm_tubo(cola, [0.009, 0.008, 0.007, 0.006], lados=5)
        m.agrega(bm, None, 'Cuerda', esc=10.0, canto=0.0)
    m.crea(origen=(cx, cy, 0.0))


def cuerda_rollo():
    rng = random.Random(57)
    cl = Malla('Clavija', angulo=50)
    zp = 1.585
    bm = bm_torno([(0.0, -0.02), (0.017, -0.02), (0.017, 0.10), (0.021, 0.106), (0.022, 0.118), (0.017, 0.128),
                   (0.0, 0.13)], 10)
    cl.agrega(bm, orienta((0, -1, 0.12), (0.80, 0.0, zp)), 'MaderaViga', esc=2.0, canto=0.2)
    cl.crea(origen=(0.80, 0.0, zp))
    m = Malla('Cuerda_Rollo', angulo=80)
    for k in range(4):
        cx = 0.80 + rng.uniform(-0.012, 0.012)
        y = -0.032 - 0.016 * k
        a = rng.uniform(0.08, 0.098); b = rng.uniform(0.145, 0.168)
        ztop = zp + 0.017 + 0.011 + 0.12 * (-y)
        zc = ztop - b
        tilt = radians(rng.uniform(-7, 7)); fy = rng.uniform(0, tau)
        pts = []
        for i in range(22):
            t = tau * i / 22
            xx = a * sin(t) * (1 - 0.25 * (cos(t) > 0.85)); zz = b * cos(t)
            xx, zz = xx * cos(tilt) - (zz - b) * sin(tilt), xx * sin(tilt) + (zz - b) * cos(tilt) + b
            pts.append((cx + xx, y + 0.01 * sin(2 * t + fy), zc + zz))
        bm = bm_tubo(pts, 0.0105, lados=5, cerrado=True, normal0=(0, 1, 0))
        g = rng.uniform(0.92, 1.02)
        m.agrega(bm, None, 'Cuerda', esc=10.0, off=(rng.random(), 0), canto=0.0, tinte=(g, g, g))
    cabo = [(0.868, -0.075, 1.48), (0.875, -0.082, 1.40), (0.872, -0.086, 1.32), (0.878, -0.084, 1.24),
            (0.874, -0.08, 1.17)]
    bm = bm_tubo(cabo, [0.0105, 0.0105, 0.0102, 0.0098, 0.0094], lados=5)
    m.agrega(bm, None, 'Cuerda', esc=10.0, canto=0.0)
    for k in range(4):
        a = tau * k / 4 + 0.4
        hil = [(0.874, -0.08, 1.172), (0.874 + 0.008 * cos(a), -0.08 + 0.008 * sin(a), 1.15),
               (0.874 + 0.014 * cos(a), -0.08 + 0.014 * sin(a), 1.13)]
        m.agrega(bm_tubo(hil, [0.0045, 0.004, 0.003], lados=4), None, 'Cuerda', esc=10.0, canto=0.0)
    m.crea()


def mazo():
    """Mazo de madera colgado por una gaza de un clavo del poste (la herramienta del molinero)."""
    m = Malla('Mazo', angulo=50)
    yf = -0.20                       # cara del poste
    clavo = Vector((1.33, yf, 1.585))
    bm = bm_torno([(0.0, 0.0), (0.005, 0.0), (0.005, 0.03), (0.011, 0.03), (0.011, 0.036), (0.0, 0.037)], 6)
    m.agrega(bm, orienta((0, -1, -0.15), clavo), 'Hierro', esc=3.0)
    gaza = [(clavo.x + 0.016 * sin(t), yf - 0.026 + 0.006 * cos(t), clavo.z - 0.035 + 0.04 * cos(t))
            for t in np.linspace(0, tau, 12, endpoint=False)]
    m.agrega(bm_tubo(gaza, 0.004, lados=4, cerrado=True, normal0=(0, 1, 0)), None, 'Cuerda', esc=10.0, canto=0.0)
    gir = Matrix.Translation((clavo.x, yf - 0.02, 1.52)) @ Matrix.Rotation(radians(-8), 4, 'X') @ \
        Matrix.Rotation(radians(5), 4, 'Y') @ Matrix.Translation((0, 0, -1.52))
    bm = bm_torno([(0.0, 1.52), (0.014, 1.52), (0.018, 1.505), (0.018, 1.43), (0.020, 1.30), (0.021, 1.25),
                   (0.0, 1.25)], 8)
    m.agrega(bm, gir, 'MaderaPulida', esc=1.5, canto=0.0)
    cab = Matrix.Translation((0, 0, 1.195)) @ Matrix.Rotation(radians(90), 4, 'Y')
    bm = bm_torno([(0.0, -0.105), (0.054, -0.105), (0.06, -0.097), (0.063, 0.0), (0.06, 0.097), (0.054, 0.105),
                   (0.0, 0.105)], 10)
    m.agrega(bm, gir @ cab, 'MaderaViga', esc=1.5, canto=0.2, tinte=(1.12, 1.05, 0.95))
    for zz in (-0.08, 0.08):
        bm = bm_torno([(0.06, -0.01), (0.066, -0.007), (0.066, 0.007), (0.06, 0.01)], 10, cerrado=True)
        m.agrega(bm, gir @ cab @ Matrix.Translation((0, 0, zz)), 'Hierro', esc=3.0, canto=0.3)
    m.crea(origen=(clavo.x, yf - 0.05, 1.13))


# =====================================================================================================
# Montaje
# =====================================================================================================
crea_materiales()
muro()
viga()
poste()
suelo()
zocalo()
compuerta()
palanca()
poleas()
n_eslabones = cadena()
z_luz = farol()
saco()
cuerda_rollo()
mazo()

w = bpy.data.worlds.new('Mundo_Vineta'); w.use_nodes = True
scene.world = w
bg = w.node_tree.nodes.get('Background')
if bg:
    bg.inputs[0].default_value = (0.03, 0.028, 0.032, 1)
scene.render.engine = 'CYCLES'
try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass

deps = bpy.context.evaluated_depsgraph_get()
total = 0
filas = []
for o in COLE.objects:
    if o.type != 'MESH':
        continue
    me = o.evaluated_get(deps).to_mesh(); me.calc_loop_triangles()
    n = len(me.loop_triangles); total += n
    filas.append((o.name, n))
    o.evaluated_get(deps).to_mesh_clear()
for nombre, n in sorted(filas, key=lambda x: -x[1]):
    print(f'  {nombre:28s} {n:6d}')
print('VINETA_TRIS', total, 'eslabones', n_eslabones, 'luz z', round(z_luz, 3))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=DESTINO, compress=True)
print('GUARDADO', DESTINO)
