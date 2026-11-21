"""Base común de los personajes chibi (El bosque de los olvidados, H8).

Un personaje se escribe en un script `Art/scripts/personaje_<nombre>.py` que importa este módulo, define sus
materiales, su esqueleto y sus piezas, y termina con `construir()`, `exportar_fbx()` y las vistas. La receta
está en `Art/Personajes/LEEME.md`; el primer personaje hecho con ella es `personaje_mora.py`.

    from personaje_base import *

    pj = Personaje("Mora", esqueleto_chibi(...), {"Pelaje": color("#de7030"), ...})
    cabeza = pj.forma("Cabeza", (0, 0, 0.74), (0.21, 0.19, 0.16), "Pelaje", ["Head"], deformar=...)
    pj.pintar(cabeza, "PelajeClaro", lambda q: q.z + 0.07)        # crema por debajo de z = −0,07 (local)
    ...
    rig, malla = pj.construir()

Convenciones (las del gato, Art/scripts/gato_chibi.py, para que Unity lo monte por el mismo camino):
- Coordenadas de Blender, en metros: el personaje mira hacia −Y, su izquierda es +X, arriba +Z. Origen en el
  suelo entre los pies. El exportador lo pasa a Unity (mira a +Z, pies en y = 0).
- Huesos con los nombres del gato (estilo Mixamo, ver `esqueleto_chibi`): Unity los mapea a Humanoid con
  `CharacterImport.Map` y así las animaciones se comparten. Orejas (`Oreja.L/R`) y cola (`Tail1..3`) son
  huesos extra.
- Un objeto armature con el nombre del personaje y una malla «<Nombre>_Malla» con todos los materiales.
  Los clips salen en el mismo FBX como «<Nombre>|<Clip>»; Unity quita el prefijo.
- Materiales por clave (nombre ASCII) con color plano: Unity crea «<Nombre> <Clave>» con ese color
  (SandboxBuilder.CharacterMat). Los colores de Blender son lineales: `color()` los convierte desde sRGB.
- Sin UV ni texturas: lo que en la hoja es una mancha (pecho, puntas, cejas, ojos) se hace con geometría:
  `pintar` corta la malla por una línea y cambia el material; `calco` y `trazo` pegan láminas finas a la
  superficie.

Pesos: cada pieza dice qué huesos la mueven. Con uno solo es rígida; con varios, cada vértice mezcla los dos
huesos más cercanos (distancia a su segmento, inversa a la cuarta), como el gato. Las prendas usan los mismos
huesos que el cuerpo que cubren y se deforman igual.
"""

import math
import os
import shutil
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, geometry, noise  # noqa: F401
from mathutils.bvhtree import BVHTree


def argumentos():
    """Lo que va después de «--» en la línea de órdenes de Blender."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def escena_vacia(fps=30):
    """Escena sin el cubo, la luz ni la cámara de fábrica, a 30 fotogramas por segundo (como el gato)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = fps


def color(c):
    """Color sRGB ('#rrggbb' o (r, g, b) de 0 a 255) → lineal, que es lo que guarda Blender y lee Unity."""
    if isinstance(c, str):
        c = c.lstrip("#")
        c = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))

    def lin(x):
        x = x / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return tuple(round(lin(x), 4) for x in c)


def hex_srgb(lineal):
    """Inversa de `color`: para escribir la tabla de materiales del informe."""
    def s(x):
        x = max(0.0, min(1.0, x))
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return "#" + "".join(f"{int(round(s(x) * 255)):02x}" for x in lineal)


# ---------------------------------------------------------------- utilidades de forma


def suave(a, b, x):
    """Smoothstep de a a b (0 → 1)."""
    if a == b:
        return 0.0 if x < a else 1.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def campana(x, centro, ancho):
    """Gaussiana de altura 1."""
    return math.exp(-((x - centro) / ancho) ** 2)


def dientes(x, n, fase=0.0):
    """Onda triangular en [−1, 1] con `n` dientes por unidad: bordes de pelo en sierra."""
    t = (x * n + fase) % 1.0
    return 4 * abs(t - 0.5) - 1


def rot(eje, grados):
    return Matrix.Rotation(math.radians(grados), 4, eje)


def _catmull(p0, p1, p2, p3, t):
    return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)


def curva(puntos, pasos=4, cerrada=False):
    """Curva Catmull-Rom que pasa por los puntos (Vector o tuplas; también números sueltos para radios)."""
    escalar = not hasattr(puntos[0], "__len__")
    P = [Vector((p, 0, 0)) if escalar else Vector(p) for p in puntos]
    n = len(P)
    out = []
    if cerrada:
        for i in range(n):
            for s in range(pasos):
                out.append(_catmull(P[(i - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n], s / pasos))
    else:
        if n == 1:
            out = [P[0]]
        else:
            for i in range(n - 1):
                p0 = P[i - 1] if i > 0 else 2 * P[0] - P[1]
                p3 = P[i + 2] if i + 2 < n else 2 * P[-1] - P[-2]
                for s in range(pasos):
                    out.append(_catmull(p0, P[i], P[i + 1], p3, s / pasos))
            out.append(P[-1])
    return [max(0.0, v.x) for v in out] if escalar else out


def marco(origen, eje_x, eje_z):
    """Matriz mundo → local con origen dado, x ≈ eje_x y z = eje_z (se ortogonaliza x)."""
    z = Vector(eje_z).normalized()
    x = Vector(eje_x)
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).to_4x4()  # filas = ejes: proyecta
    return m @ Matrix.Translation(-Vector(origen))


# ---------------------------------------------------------------- personaje


class Parte:
    """Un trozo de la malla: sus vértices, los huesos que lo mueven y un marco local para pintar."""

    def __init__(self, nombre, huesos, matriz=None):
        self.nombre = nombre
        self.huesos = list(huesos)
        self.verts = []
        self.matriz = matriz if matriz is not None else Matrix.Identity(4)

    def caras(self):
        return {f for v in self.verts if v.is_valid for f in v.link_faces}

    def local(self, co):
        return self.matriz @ co


class Personaje:
    """Malla de un personaje hecha por partes, con su esqueleto, materiales por clave y pesos.

    `huesos`: {nombre: (cabeza, cola, padre)} en metros (ver `esqueleto_chibi`).
    `materiales`: {clave: color lineal (r, g, b)} o {clave: (color, brillo)}; brillo > 0 es emisivo.
    """

    def __init__(self, nombre, huesos, materiales):
        self.nombre = nombre
        self.huesos = huesos
        self.materiales = {}
        for clave, valor in materiales.items():
            if isinstance(valor[0], (tuple, list)):
                self.materiales[clave] = (tuple(valor[0]), float(valor[1]))
            else:
                self.materiales[clave] = (tuple(valor), 0.0)
        self.indices = {k: i for i, k in enumerate(self.materiales)}
        self.bm = bmesh.new()
        self.partes = []

    # ---- registro

    def _mat(self, clave):
        if clave not in self.indices:
            raise KeyError(f"Material sin declarar: {clave}")
        return self.indices[clave]

    def _parte(self, nombre, huesos, matriz=None):
        for h in huesos:
            if h not in self.huesos:
                raise KeyError(f"{nombre}: hueso desconocido {h}")
        p = Parte(nombre, huesos, matriz)
        self.partes.append(p)
        return p

    def _cerrar(self, parte, verts, caras, mat, liso=True, recalcular=True):
        parte.verts.extend(verts)
        caras = [f for f in caras if f.is_valid]
        if recalcular and caras:
            bmesh.ops.recalc_face_normals(self.bm, faces=caras)
        i = self._mat(mat)
        for f in caras:
            f.material_index = i
            f.smooth = liso
        return parte

    # ---- volúmenes

    def forma(self, nombre, centro, radios, mat, huesos, seg=24, anillos=16, deformar=None, giro=None, matriz=None):
        """Bola deformable (cabezas, manos, pies, barrigas, botones). `deformar(q, d)` recibe el punto ya escalado
        `q` y la dirección unitaria `d` (polos en ±z local) y devuelve el punto movido, en coordenadas locales.
        `giro` es una Matrix de rotación. El marco de pintar es el local de la bola (centro en 0)."""
        c = Vector(centro)
        R = (giro.to_3x3() if giro is not None else Matrix.Identity(3))
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=anillos, radius=1.0)
        for v in res["verts"]:
            d = v.co.normalized()
            q = Vector((d.x * radios[0], d.y * radios[1], d.z * radios[2]))
            if deformar:
                q = Vector(deformar(q, d))
            v.co = c + R @ q
        m = matriz if matriz is not None else (R.transposed().to_4x4() @ Matrix.Translation(-c))
        parte = self._parte(nombre, huesos, m)
        caras = list({f for v in res["verts"] for f in v.link_faces})
        return self._cerrar(parte, res["verts"], caras, mat)

    def tubo(self, nombre, puntos, radios, mat, huesos, seg=12, pasos=4, ancho=None, tapas=("redonda", "redonda"),
             deformar=None, cerrado=False, matriz=None, tapa_k=0.85):
        """Tubo liso por una curva que pasa por `puntos`, con un radio por punto: número o (rx, ry) para sección
        elíptica (rx a lo largo de `ancho`, ry en la otra dirección). Brazos, piernas, colas, orejas, cinturones
        (`cerrado=True`). Un radio 0 en un extremo cierra en punta; si no, `tapas` = "redonda" o "plana".
        `deformar(t, a)` → (dx, dy) en metros mueve cada punto de la sección (t de 0 a 1 a lo largo, a el
        ángulo): la copa de una oreja, una sección en D."""
        P = curva(puntos, pasos, cerrado)
        rs = [r if isinstance(r, (tuple, list)) else (r, r) for r in radios]
        if cerrado:
            RX = [max(0.0, v.x) for v in curva([Vector((r[0], 0, 0)) for r in rs], pasos, True)]
            RY = [max(0.0, v.x) for v in curva([Vector((r[1], 0, 0)) for r in rs], pasos, True)]
        else:
            RX = curva([r[0] for r in rs], pasos)
            RY = curva([r[1] for r in rs], pasos)
        n = len(P)
        T = []
        for i in range(n):
            a = P[(i - 1) % n] if cerrado else P[max(i - 1, 0)]
            b = P[(i + 1) % n] if cerrado else P[min(i + 1, n - 1)]
            T.append((b - a).normalized())
        L = [0.0]
        for i in range(1, n):
            L.append(L[-1] + (P[i] - P[i - 1]).length)
        total = L[-1] or 1.0
        ref = Vector(ancho) if ancho is not None else None
        x = T[0].orthogonal().normalized()
        X = []
        for i in range(n):
            t = T[i]
            if ref is not None:
                x = ref - t * ref.dot(t)
            else:
                x = x - t * x.dot(t)
            if x.length < 1e-8:
                x = t.orthogonal()
            x = x.normalized()
            X.append(x)

        def anillo(c, xa, ya, rx, ry, tpar):
            if rx < 1e-5 and ry < 1e-5:
                return [self.bm.verts.new(c)]
            out = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                dx, dy = math.cos(a) * rx, math.sin(a) * ry
                if deformar:
                    ox, oy = deformar(tpar, a)
                    dx, dy = dx + ox, dy + oy
                out.append(self.bm.verts.new(c + xa * dx + ya * dy))
            return out

        rings = []
        for i in range(n):
            rings.append(anillo(P[i], X[i], T[i].cross(X[i]), RX[i], RY[i], L[i] / total))
        if not cerrado:
            for extremo in (0, 1):
                i = 0 if extremo == 0 else n - 1
                if len(rings[i]) == 1 or tapas[extremo] != "redonda":
                    continue
                signo = -1.0 if extremo == 0 else 1.0
                r = (RX[i] + RY[i]) / 2
                extra = []
                for phi in (35.0, 62.0):
                    f = math.radians(phi)
                    c = P[i] + T[i] * signo * r * math.sin(f) * tapa_k
                    extra.append(anillo(c, X[i], T[i].cross(X[i]), RX[i] * math.cos(f), RY[i] * math.cos(f),
                                        0.0 if extremo == 0 else 1.0))
                extra.append([self.bm.verts.new(P[i] + T[i] * signo * r * tapa_k)])
                if extremo == 0:
                    rings = list(reversed(extra)) + rings
                else:
                    rings = rings + extra
        caras = []
        pares = [(rings[i], rings[i + 1]) for i in range(len(rings) - 1)]
        if cerrado:
            pares.append((rings[-1], rings[0]))
        for r0, r1 in pares:
            for k in range(seg):
                j = (k + 1) % seg
                quad = []
                for v in (r0[k % len(r0)], r0[j % len(r0)], r1[j % len(r1)], r1[k % len(r1)]):
                    if v not in quad:
                        quad.append(v)
                if len(quad) >= 3:
                    try:
                        caras.append(self.bm.faces.new(quad))
                    except ValueError:
                        pass
        if not cerrado:
            for extremo in (0, -1):
                ring = rings[extremo]
                if len(ring) >= 3:
                    try:
                        caras.append(self.bm.faces.new(ring if extremo == -1 else list(reversed(ring))))
                    except ValueError:
                        pass
        parte = self._parte(nombre, huesos, matriz)
        verts = [v for ring in rings for v in ring]
        parte.curva = P
        return self._cerrar(parte, verts, caras, mat)

    def mechon(self, nombre, base, direccion, largo, ancho, grueso, mat, huesos, ancho_dir=(0, 0, 1), curva_dir=None,
               curvatura=0.0, seg=8, panza=0.45):
        """Mechón de pelo o llama de tela: lengua aplanada que sale de `base` hacia `direccion`, de `ancho` y
        `grueso` en la raíz, se curva `curvatura`·largo hacia `curva_dir` y acaba en punta. Mejillas de zorro,
        penachos, flecos de la cola, picos de un pañuelo."""
        b = Vector(base)
        d = Vector(direccion).normalized()
        cd = Vector(curva_dir).normalized() if curva_dir is not None else Vector((0, 0, -1))
        pts = [b, b + d * largo * 0.4 + cd * curvatura * largo * 0.15, b + d * largo * 0.75 + cd * curvatura * largo * 0.55,
               b + d * largo + cd * curvatura * largo]
        rad = [(ancho * 0.5, grueso * 0.5), (ancho * 0.5 * (0.8 + panza * 0.4), grueso * 0.5 * 0.9),
               (ancho * 0.5 * 0.45, grueso * 0.5 * 0.6), (0.0, 0.0)]
        return self.tubo(nombre, pts, rad, mat, huesos, seg=seg, pasos=3, ancho=ancho_dir, tapas=("redonda", "punta"))

    def cinta(self, nombre, puntos, normales, ancho, grueso, mat, huesos, cerrada=False, pasos=3):
        """Banda plana por una curva, tumbada sobre una superficie: `normales` (una por punto, o una función del
        punto) dice hacia dónde mira la cara de fuera. Correas, cinturones, pañuelos, lazos."""
        P = curva(puntos, pasos, cerrada)
        if callable(normales):
            N = [Vector(normales(p)).normalized() for p in P]
        else:
            N = [v.normalized() for v in curva([Vector(n) for n in normales], pasos, cerrada)]
        n = len(P)
        w, g = ancho / 2, grueso / 2
        c = min(g, w * 0.4)
        seccion = [(w, 0.0), (w - c, g), (-w + c, g), (-w, 0.0), (-w + c, -g), (w - c, -g)]
        filas = []
        for i in range(n):
            a = P[(i - 1) % n] if cerrada else P[max(i - 1, 0)]
            b = P[(i + 1) % n] if cerrada else P[min(i + 1, n - 1)]
            t = (b - a).normalized()
            nn = N[i] - t * N[i].dot(t)
            nn = nn.normalized() if nn.length > 1e-8 else t.orthogonal().normalized()
            lado = t.cross(nn)
            filas.append([self.bm.verts.new(P[i] + lado * su + nn * sv) for (su, sv) in seccion])
        caras = []
        pares = list(zip(filas, filas[1:])) + ([(filas[-1], filas[0])] if cerrada else [])
        m = len(seccion)
        for f0, f1 in pares:
            for k in range(m):
                k2 = (k + 1) % m
                caras.append(self.bm.faces.new((f0[k], f0[k2], f1[k2], f1[k])))
        if not cerrada:
            caras.append(self.bm.faces.new(list(reversed(filas[0]))))
            caras.append(self.bm.faces.new(filas[-1]))
        parte = self._parte(nombre, huesos)
        parte.curva = P
        return self._cerrar(parte, [v for f in filas for v in f], caras, mat)

    def rayo(self, sobre, origen, direccion, lejos=3.0):
        """Primer punto de `sobre` (Parte o lista) desde `origen` hacia `direccion`: (punto, normal hacia fuera)."""
        partes = sobre if isinstance(sobre, (list, tuple)) else [sobre]
        arbol = self._bvh(partes)
        d = Vector(direccion).normalized()
        loc, nrm, _i, _dist = arbol.ray_cast(Vector(origen), d, lejos)
        if loc is None:
            return None, None
        if nrm.dot(d) > 0:
            nrm = -nrm
        return loc, nrm

    def loft(self, nombre, secciones, mat, huesos, seg=32, pasos=3, forma=None, arco=None, tapas=(True, True)):
        """Superficie por secciones horizontales [(z, cx, cy, rx, ry), ...] de abajo arriba, unidas por curvas
        suaves: torsos, faldones, delantales. Ángulo θ en grados: 0 delante (−Y), 90 a la izquierda (+X).
        `forma(θ, z)` multiplica el radio (espalda plana, barriga). `arco(z)` → (θ0, θ1) deja una lámina abierta
        (un chaleco con la abertura delante): engrósala con `engrosar`. Cerrado, lleva tapas en los extremos."""
        abierto = arco is not None

        # Interpolación de cada componente (cx y cy pueden ser negativos: sin el recorte de los radios).
        def comp(k):
            return [v.x for v in curva([Vector((s[k], 0, 0)) for s in secciones], pasos)]
        Z, CX, CY, RX, RY = comp(0), comp(1), comp(2), comp(3), comp(4)
        filas = []
        for j in range(len(Z)):
            if abierto:
                a0, a1 = arco(Z[j])
                angs = [a0 + (a1 - a0) * k / seg for k in range(seg + 1)]
            else:
                angs = [360.0 * k / seg for k in range(seg)]
            fila = []
            for th in angs:
                f = forma(th, Z[j]) if forma else 1.0
                t = math.radians(th)
                fila.append(self.bm.verts.new((CX[j] + RX[j] * f * math.sin(t), CY[j] - RY[j] * f * math.cos(t), Z[j])))
            filas.append(fila)
        caras = []
        m = len(filas[0])
        for j in range(len(filas) - 1):
            for k in range(m if not abierto else m - 1):
                k2 = (k + 1) % m
                try:
                    caras.append(self.bm.faces.new((filas[j][k], filas[j][k2], filas[j + 1][k2], filas[j + 1][k])))
                except ValueError:
                    pass
        verts = [v for fila in filas for v in fila]
        if not abierto:
            for extremo, j in ((0, 0), (1, len(filas) - 1)):
                if not tapas[extremo]:
                    continue
                r = min(RX[j], RY[j])
                polo = self.bm.verts.new((CX[j], CY[j], Z[j] + (-0.35 if extremo == 0 else 0.35) * r))
                verts.append(polo)
                for k in range(m):
                    k2 = (k + 1) % m
                    try:
                        caras.append(self.bm.faces.new((filas[j][k2], filas[j][k], polo)))
                    except ValueError:
                        pass
        parte = self._parte(nombre, huesos)
        parte.secciones = (Z, CX, CY, RX, RY)
        self._cerrar(parte, verts, caras, mat, recalcular=not abierto)
        if abierto:
            # Normales hacia fuera del eje del loft.
            for f in caras:
                f.normal_update()
            fuera = sum(1 for f in caras if f.normal.dot(f.calc_center_median() - Vector((0, 0, f.calc_center_median().z))) > 0)
            if fuera < len(caras) / 2:
                bmesh.ops.reverse_faces(self.bm, faces=caras)
        return parte

    def apoyar(self, parte, z=0.003):
        """Aplana contra el suelo lo que baja de `z` (colas que descansan en el suelo, suelas)."""
        for v in parte.verts:
            if v.is_valid and v.co.z < z:
                v.co.z = z
        return parte

    def engrosar(self, parte, grueso):
        """Da grosor a una lámina (chalecos, solapas, pañuelos) hacia dentro de su cara buena."""
        caras = list(parte.caras())
        res = bmesh.ops.solidify(self.bm, geom=caras, thickness=grueso)
        nuevos = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
        vistos = set(parte.verts)
        parte.verts.extend(v for v in nuevos if v not in vistos)
        mat = caras[0].material_index if caras else 0
        for f in parte.caras():
            f.material_index = mat
            f.smooth = True
        return parte

    def prisma(self, nombre, centro, contorno, grueso, mat, huesos, eje_u=(1, 0, 0), eje_v=(0, 0, 1), chaflan=0.0, liso=False):
        """Pieza plana extruida: un contorno 2D (u, v) en el plano (eje_u, eje_v) con `grueso` hacia −(u × v)
        y +(u × v), con los cantos matados. Placas, hebillas, chapas, etiquetas."""
        c = Vector(centro)
        u, v = Vector(eje_u).normalized(), Vector(eje_v).normalized()
        nrm = u.cross(v).normalized()
        cu = sum(p[0] for p in contorno) / len(contorno)
        cv = sum(p[1] for p in contorno) / len(contorno)

        def capa(h, meter):
            out = []
            for (pu, pv) in contorno:
                du, dv = pu - cu, pv - cv
                d = math.hypot(du, dv) or 1.0
                k = max(0.0, 1.0 - meter / d)
                out.append(self.bm.verts.new(c + u * (cu + du * k) + v * (cv + dv * k) + nrm * h))
            return out

        g = grueso / 2
        capas = [capa(-g, chaflan), capa(-g + chaflan, 0.0), capa(g - chaflan, 0.0), capa(g, chaflan)] if chaflan > 0 else \
            [capa(-g, 0.0), capa(g, 0.0)]
        caras = []
        n = len(contorno)
        for a, b in zip(capas, capas[1:]):
            for k in range(n):
                k2 = (k + 1) % n
                caras.append(self.bm.faces.new((a[k], a[k2], b[k2], b[k])))
        caras.append(self.bm.faces.new(list(reversed(capas[0]))))
        caras.append(self.bm.faces.new(capas[-1]))
        parte = self._parte(nombre, huesos)
        return self._cerrar(parte, [w for capa_ in capas for w in capa_], caras, mat, liso=liso)

    # ---- pintar y pegar a la superficie

    def pintar(self, parte, mat, f, sobre=None, partes_extra=()):
        """Pinta con `mat` las caras de `parte` donde f(q) < 0, con q en el marco local de la parte (Vector).
        Antes corta la malla por la línea f = 0: el borde sale limpio aunque la malla sea gruesa. Para bordes de
        pelo en sierra, suma `dientes(...)` a f. `sobre` = clave: solo repinta las caras que tienen ese material."""
        objetivos = [parte] + list(partes_extra)
        for pt in objetivos:
            idx_sobre = self._mat(sobre) if sobre else None
            caras = [fc for fc in pt.caras() if idx_sobre is None or fc.material_index == idx_sobre]
            if not caras:
                continue
            val = {}
            for fc in caras:
                for v in fc.verts:
                    if v not in val:
                        x = f(pt.local(v.co))
                        val[v] = x if abs(x) > 1e-7 else 1e-7
            cero = set()
            aristas = {e for fc in caras for e in fc.edges}
            for e in list(aristas):
                a, b = e.verts
                if a not in val or b not in val:
                    continue
                fa, fb = val[a], val[b]
                if fa * fb < 0:
                    t = fa / (fa - fb)
                    _ne, nv = bmesh.utils.edge_split(e, a, t)
                    val[nv] = 0.0
                    cero.add(nv)
                    pt.verts.append(nv)
            for fc in list(caras):
                if not fc.is_valid:
                    continue
                lazo = list(fc.verts)
                ceros = [v for v in lazo if v in cero]
                if len(ceros) < 2:
                    continue
                pares = [(ceros[0], ceros[1])] if len(ceros) < 4 else [(ceros[0], ceros[1]), (ceros[2], ceros[3])]
                actual = [fc]
                for va, vb in pares:
                    for g in list(actual):
                        if not g.is_valid or va not in g.verts or vb not in g.verts:
                            continue
                        lz = list(g.verts)
                        ia, ib = lz.index(va), lz.index(vb)
                        if abs(ia - ib) in (1, len(lz) - 1):
                            continue
                        try:
                            nf, _nl = bmesh.utils.face_split(g, va, vb)
                            nf.material_index, nf.smooth = g.material_index, g.smooth
                            actual.append(nf)
                        except ValueError:
                            pass
                        break
            i = self._mat(mat)
            for fc in pt.caras():
                if idx_sobre is not None and fc.material_index != idx_sobre:
                    continue
                vs = list(fc.verts)
                s = sum(val.get(v, None) if val.get(v, None) is not None else f(pt.local(v.co)) for v in vs) / len(vs)
                if s < 0:
                    fc.material_index = i
        return parte

    def _bvh(self, partes):
        caras = [f for p in partes for f in p.caras()]
        verts = list({v for f in caras for v in f.verts})
        idx = {v: i for i, v in enumerate(verts)}
        return BVHTree.FromPolygons([v.co.copy() for v in verts], [[idx[v] for v in f.verts] for f in caras])

    def en_superficie(self, sobre, origen, derecha, hacia, u=0.0, v=0.0):
        """Punto y normal de la superficie de `sobre` (Parte o lista) que se ve en (u, v) del plano de proyección."""
        partes = sobre if isinstance(sobre, (list, tuple)) else [sobre]
        arbol = self._bvh(partes)
        d, h = Vector(derecha).normalized(), Vector(hacia).normalized()
        arriba = d.cross(h)
        o = Vector(origen) + d * u + arriba * v - h * 0.6
        loc, nrm, _i, _dist = arbol.ray_cast(o, h, 2.0)
        return loc, nrm

    def calco(self, nombre, sobre, contorno, mat, huesos, origen, derecha=(1, 0, 0), hacia=(0, 1, 0), separacion=0.0015,
              escalas=(1.0, 0.78, 0.55, 0.32, 0.12)):
        """Lámina pegada a la superficie de `sobre` (Parte o lista): el contorno 2D [(u, v)] en metros, en estrella
        alrededor de (0, 0), proyectado desde el plano que pasa por `origen` (u hacia `derecha`, v hacia arriba,
        mirando hacia `hacia`). Ojos, iris, brillos, manchas pequeñas. `separacion` = cuánto flota (capas)."""
        partes = sobre if isinstance(sobre, (list, tuple)) else [sobre]
        arbol = self._bvh(partes)
        d, h = Vector(derecha).normalized(), Vector(hacia).normalized()
        arriba = d.cross(h)
        O = Vector(origen)

        def proyecta(u, v):
            o = O + d * u + arriba * v - h * 0.6
            loc, nrm, _i, _dist = arbol.ray_cast(o, h, 2.0)
            if loc is None:
                return None
            if nrm.dot(h) > 0:
                nrm = -nrm
            return loc + nrm * separacion

        cu = sum(p[0] for p in contorno) / len(contorno)
        cv = sum(p[1] for p in contorno) / len(contorno)
        anillos = []
        for s in escalas:
            fila = []
            for (u, v) in contorno:
                p = proyecta(cu + (u - cu) * s, cv + (v - cv) * s)
                fila.append(self.bm.verts.new(p) if p is not None else None)
            anillos.append(fila)
        centro = proyecta(cu, cv)
        cv_ = self.bm.verts.new(centro if centro is not None else O)
        caras = []
        n = len(contorno)
        for a, b in zip(anillos, anillos[1:]):
            for k in range(n):
                k2 = (k + 1) % n
                q = [w for w in (a[k], a[k2], b[k2], b[k]) if w is not None]
                if len(q) >= 3:
                    caras.append(self.bm.faces.new(q))
        for k in range(n):
            k2 = (k + 1) % n
            q = [w for w in (anillos[-1][k], anillos[-1][k2], cv_) if w is not None]
            if len(q) == 3:
                caras.append(self.bm.faces.new(q))
        verts = [w for fila in anillos for w in fila if w is not None] + [cv_]
        self._orientar(caras, h)
        parte = self._parte(nombre, huesos)
        return self._cerrar(parte, verts, caras, mat, recalcular=False)

    def trazo(self, nombre, sobre, linea, anchos, mat, huesos, origen, derecha=(1, 0, 0), hacia=(0, 1, 0),
              separacion=0.002, pasos=3, relieve=0.0):
        """Línea dibujada con malla sobre la superficie: polilínea 2D [(u, v)] suavizada, con un ancho por punto
        (0 = punta). Bocas, párpados, pestañas, cejas, costuras. `relieve` la levanta en el centro (cordón)."""
        partes = sobre if isinstance(sobre, (list, tuple)) else [sobre]
        arbol = self._bvh(partes)
        d, h = Vector(derecha).normalized(), Vector(hacia).normalized()
        arriba = d.cross(h)
        O = Vector(origen)
        pts2 = curva([Vector((u, v, 0)) for (u, v) in linea], pasos)
        ws = curva(list(anchos), pasos) if len(anchos) == len(linea) else [anchos[0]] * len(pts2)
        filas = []
        for i, p in enumerate(pts2):
            a = pts2[max(i - 1, 0)]
            b = pts2[min(i + 1, len(pts2) - 1)]
            t = (b - a)
            t = t.normalized() if t.length > 1e-9 else Vector((1, 0, 0))
            nrm2 = Vector((-t.y, t.x, 0))
            w = ws[i] / 2
            fila = []
            for lado, extra in ((-1, 0.0), (0, relieve), (1, 0.0)):
                q = p + nrm2 * w * lado
                o = O + d * q.x + arriba * q.y - h * 0.6
                loc, n3, _i, _dist = arbol.ray_cast(o, h, 2.0)
                if loc is None:
                    fila = None
                    break
                if n3.dot(h) > 0:
                    n3 = -n3
                fila.append(self.bm.verts.new(loc + n3 * (separacion + extra)))
            if fila:
                filas.append(fila)
        caras = []
        for a, b in zip(filas, filas[1:]):
            for k in range(2):
                q = []
                for w in (a[k], a[k + 1], b[k + 1], b[k]):
                    if w not in q:
                        q.append(w)
                if len(q) >= 3:
                    try:
                        caras.append(self.bm.faces.new(q))
                    except ValueError:
                        pass
        self._orientar(caras, h)
        parte = self._parte(nombre, huesos)
        return self._cerrar(parte, [w for fila in filas for w in fila], caras, mat, recalcular=False)

    def _orientar(self, caras, hacia):
        """Láminas pegadas: la cara buena mira hacia quien proyecta (contra `hacia`)."""
        for f in caras:
            f.normal_update()
            if f.normal.dot(hacia) > 0:
                f.normal_flip()

    # ---- montaje

    def triangulos(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)

    def informe(self):
        """Triángulos y caja (z) por pieza, de más a menos: para ajustar el presupuesto."""
        filas = []
        for p in self.partes:
            caras = p.caras()
            tris = sum(len(f.verts) - 2 for f in caras)
            zs = [v.co.z for v in p.verts if v.is_valid] or [0.0]
            filas.append((tris, p.nombre, min(zs), max(zs)))
        grupos = {}
        for tris, nombre, z0, z1 in filas:
            clave = nombre.rstrip("LR0123456789").replace("Left", "").replace("Right", "")
            g = grupos.setdefault(clave, [0, 0, z0, z1])
            g[0] += tris
            g[1] += 1
            g[2], g[3] = min(g[2], z0), max(g[3], z1)
        for clave, (tris, n, z0, z1) in sorted(grupos.items(), key=lambda kv: -kv[1][0]):
            print(f"[piezas] {clave:<18} {tris:6d} tris  ({n} piezas)  z {z0:.3f}…{z1:.3f}")

    def construir(self, informe=True):
        """Crea la malla «<Nombre>_Malla», el esqueleto «<Nombre>» (como el gato), los materiales usados y los
        pesos. Devuelve (rig, malla)."""
        if informe:
            self.informe()
        usados = sorted({f.material_index for f in self.bm.faces})
        claves = list(self.materiales)
        nuevo = {old: k for k, old in enumerate(usados)}
        for f in self.bm.faces:
            f.material_index = nuevo[f.material_index]
        self.bm.verts.index_update()
        permitidos = {}
        for parte in self.partes:
            for v in parte.verts:
                if v.is_valid:
                    permitidos[v.index] = parte.huesos
        mesh = bpy.data.meshes.new(self.nombre)
        self.bm.to_mesh(mesh)
        self.bm.free()
        malla = bpy.data.objects.new(f"{self.nombre}_Malla", mesh)
        bpy.context.scene.collection.objects.link(malla)
        for old in usados:
            clave = claves[old]
            col, brillo = self.materiales[clave]
            mat = bpy.data.materials.get(clave) or bpy.data.materials.new(clave)
            mat.diffuse_color = (*col, 1.0)
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.75
            if brillo > 0:
                bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
                bsdf.inputs["Emission Strength"].default_value = brillo
            mesh.materials.append(mat)

        grupos = {n: malla.vertex_groups.new(name=n) for n in self.huesos}
        segs = {n: (Vector(h), Vector(t)) for n, (h, t, _p) in self.huesos.items()}

        def dist(p, a, b):
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
            return (a + ab * t - p).length

        for v in mesh.vertices:
            hs = permitidos.get(v.index)
            if not hs:
                continue
            if len(hs) == 1:
                grupos[hs[0]].add([v.index], 1.0, "REPLACE")
                continue
            ds = sorted((dist(v.co, *segs[n]), n) for n in hs)[:2]
            if ds[0][0] < 1e-5:
                grupos[ds[0][1]].add([v.index], 1.0, "REPLACE")
                continue
            inv = [(1.0 / d ** 4, n) for d, n in ds]
            tot = sum(w for w, _ in inv)
            for w, n in inv:
                grupos[n].add([v.index], w / tot, "REPLACE")

        arm = bpy.data.armatures.new(f"{self.nombre}_Rig")
        rig = bpy.data.objects.new(self.nombre, arm)
        bpy.context.scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for n, (h, t, _p) in self.huesos.items():
            eb = arm.edit_bones.new(n)
            eb.head, eb.tail = h, t
        for n, (_h, _t, padre) in self.huesos.items():
            if padre:
                arm.edit_bones[n].parent = arm.edit_bones[padre]
                arm.edit_bones[n].use_connect = False
        bpy.ops.object.mode_set(mode="OBJECT")
        malla.parent = rig
        malla.modifiers.new("Armature", "ARMATURE").object = rig
        tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
        zs = [v.co.z for v in mesh.vertices]
        print(f"[personaje] {self.nombre}: {len(mesh.vertices)} vértices, {tris} triángulos, {len(mesh.materials)} materiales, "
              f"{len(self.huesos)} huesos, alto {max(zs):.3f} m (suelo {min(zs):.3f})")
        return rig, malla


# ---------------------------------------------------------------- esqueleto


def esqueleto_chibi(cadera=0.17, columna=0.23, pecho=0.32, cuello=0.41, base_cabeza=0.45, craneo=0.85,
                    clavicula=(0.03, 0.395), hombro=(0.12, 0.0, 0.39), codo=(0.15, -0.005, 0.315),
                    muneca=(0.168, -0.012, 0.245), fin_mano=(0.176, -0.016, 0.205),
                    pierna_x=0.065, rodilla=(0.066, -0.005, 0.10), tobillo=(0.067, 0.0, 0.04),
                    dedos=(0.068, -0.06, 0.016), punta=(0.068, -0.10, 0.016),
                    oreja=((0.12, 0.0, 0.78), (0.165, 0.0, 0.97)),
                    cola=((0.0, 0.10, 0.20), (0.0, 0.19, 0.25), (0.0, 0.25, 0.37), (0.0, 0.24, 0.50))):
    """Esqueleto del gato (mismos nombres, jerarquía y orientación de huesos) con las medidas de otro personaje.
    Con los valores por defecto sale exactamente el del gato. Los puntos se dan para el lado izquierdo (+X) y se
    reflejan. `oreja` = (base, punta) o None; `cola` = 4 puntos (3 huesos) o None.

    Unity solo usa como Humanoid los 21 huesos de CharacterImport.Map; orejas y cola son extra (genéricos)."""
    H = {
        "Hips": ((0, 0, cadera), (0, 0, columna), None),
        "Spine": ((0, 0, columna), (0, 0, pecho), "Hips"),
        "Spine1": ((0, 0, pecho), (0, 0, cuello), "Spine"),
        "Neck": ((0, 0, cuello), (0, 0, base_cabeza), "Spine1"),
        "Head": ((0, 0, base_cabeza), (0, 0, craneo), "Neck"),
    }
    if oreja:
        b, t = oreja
        H["Oreja.L"] = (tuple(b), tuple(t), "Head")
        H["Oreja.R"] = ((-b[0], b[1], b[2]), (-t[0], t[1], t[2]), "Head")
    if cola:
        for i in range(3):
            H[f"Tail{i + 1}"] = (tuple(cola[i]), tuple(cola[i + 1]), "Hips" if i == 0 else f"Tail{i}")
    for lado, sx in (("Left", 1.0), ("Right", -1.0)):
        def s(p):
            return (p[0] * sx, p[1], p[2])
        H[f"{lado}UpLeg"] = (s((pierna_x, 0.0, cadera)), s(rodilla), "Hips")
        H[f"{lado}Leg"] = (s(rodilla), s(tobillo), f"{lado}UpLeg")
        H[f"{lado}Foot"] = (s(tobillo), s(dedos), f"{lado}Leg")
        H[f"{lado}ToeBase"] = (s(dedos), s(punta), f"{lado}Foot")
        H[f"{lado}Shoulder"] = (s((clavicula[0], 0.0, clavicula[1])), s(hombro), "Spine1")
        H[f"{lado}Arm"] = (s(hombro), s(codo), f"{lado}Shoulder")
        H[f"{lado}ForeArm"] = (s(codo), s(muneca), f"{lado}Arm")
        H[f"{lado}Hand"] = (s(muneca), s(fin_mano), f"{lado}ForeArm")
    return H


# ---------------------------------------------------------------- animación
# Las poses se escriben como en Art/scripts/gato_animaciones.py: giros en grados alrededor de los ejes del
# armature (no del hueso), así la misma pose sirve para cualquier personaje con este esqueleto.
#   X (+) inclina hacia delante lo que apunta arriba (columna, cabeza, orejas) y lleva hacia atrás lo que cuelga
#     (piernas, brazos): adelantar una pierna o un brazo es X negativo; doblar la rodilla, X positivo en Leg;
#     doblar el codo hacia delante, X negativo en ForeArm.
#   Y (+) ladea hacia la izquierda del personaje. Separar el brazo izquierdo del cuerpo es Y negativo; el
#     derecho, Y positivo.
#   Z (+) gira hacia la izquierda del personaje.
# "loc" desplaza las caderas en metros (x a la izquierda, y hacia atrás, z arriba).

EJES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


def espejo(pose):
    """La misma pose con izquierda y derecha intercambiadas."""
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
    """Copia la pose de los huesos izquierdos (y .L) a los derechos, en espejo."""
    out = dict(pose)
    out.update(espejo({h: v for h, v in pose.items() if "Left" in h or h.endswith(".L")}))
    return out


def _giro_local(hueso, giros):
    reposo = hueso.bone.matrix_local.to_quaternion()
    mundo = Quaternion()
    for eje in ("Z", "Y", "X"):
        if eje in giros:
            mundo = Quaternion(EJES[eje], math.radians(giros[eje])) @ mundo
    return reposo.inverted() @ mundo @ reposo


def accion(rig, nombre, largo, claves, ciclo):
    """Crea la acción `nombre` de `largo` fotogramas con poses {fotograma: {hueso: {eje: grados}, "loc": (x,y,z)}}.
    Cada hueso animado se fija al principio y al final: los ciclos cierran sobre su primera pose y las acciones
    de un disparo vuelven al reposo (como el gato)."""
    act = bpy.data.actions.new(nombre)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    animados = {b for pose in claves.values() for b in pose}
    fot = dict(claves)
    primero = dict(fot.get(0, {}))
    ultimo = dict(fot.get(largo, {}))
    for b in animados:
        if b not in primero:
            primero[b] = {} if b != "loc" else (0, 0, 0)
        if b not in ultimo:
            ultimo[b] = primero[b] if ciclo else ({} if b != "loc" else (0, 0, 0))
    fot[0], fot[largo] = primero, ultimo
    hips = rig.pose.bones["Hips"]
    previo = {}
    for f in sorted(fot):
        for n, valor in fot[f].items():
            if n == "loc":
                hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ Vector(valor)
                hips.keyframe_insert("location", frame=f, group="Hips")
                continue
            if n not in rig.pose.bones:
                continue
            b = rig.pose.bones[n]
            q = _giro_local(b, valor)
            if n in previo and previo[n].dot(q) < 0:
                q.negate()
            previo[n] = q
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=f, group=n)
    act.frame_range = (0, largo)
    return act


# ---- clips comunes de los personajes no jugadores (parametrizados: cada personaje ajusta amplitudes)
# Nombres de los clips, como los del gato: Reposo y Caminar (ciclos), Hablar (ciclo) y Senalar (un disparo).
# Un personaje sin orejas o sin cola puede usarlos igual: los huesos que no existen se saltan.


def clip_reposo(rig, largo=60, respiro=3.0, cola=8.0, oreja=-18.0, brazos=4.0):
    """Reposo en bucle: respiración (pecho y cabeza), brazos que se abren un poco, cola que se mece con retraso
    y un tic de la oreja izquierda."""
    c = cola
    return accion(rig, "Reposo", largo, {
        0: {"loc": (0, 0, 0), "Spine": {}, "Spine1": {}, "Head": {"Y": 2}, "LeftArm": {}, "RightArm": {},
            "Tail1": {"Z": c}, "Tail2": {"Z": c * 0.25}, "Tail3": {"Z": -c * 0.4}, "Oreja.R": {}},
        10: {"Tail2": {"Z": c}, "Tail3": {"Z": c * 0.5}},
        20: {"Tail3": {"Z": c * 1.2}},
        int(largo * 0.5): {"loc": (0, 0, 0.004), "Spine": {"X": -respiro * 0.3}, "Spine1": {"X": -respiro},
                           "Head": {"X": -respiro * 0.7, "Y": -2}, "LeftArm": {"Y": -brazos}, "RightArm": {"Y": brazos},
                           "Tail1": {"Z": -c}, "Oreja.R": {"X": -4}},
        int(largo * 0.5) + 10: {"Tail2": {"Z": -c}},
        int(largo * 0.5) + 20: {"Tail3": {"Z": -c * 1.2}},
        int(largo * 0.68): {"Oreja.L": {}},
        int(largo * 0.72): {"Oreja.L": {"X": oreja, "Y": 6}},
        int(largo * 0.77): {"Oreja.L": {"X": 4}},
        int(largo * 0.82): {"Oreja.L": {}},
    }, True)


def clip_caminar(rig, largo=16, muslo=28.0, brazo=26.0, rebote=0.022, cola=10.0):
    """Paso en bucle (contacto, paso, contacto, paso) como el del gato, con amplitudes del personaje."""
    m, b = muslo, brazo
    contacto = {
        "loc": (0.006, 0, -0.004), "Spine": {"X": 4, "Y": 4, "Z": 5}, "Head": {"Y": -4, "Z": -4},
        "LeftUpLeg": {"X": -m}, "LeftLeg": {"X": 6}, "LeftFoot": {"X": 12},
        "RightUpLeg": {"X": m * 0.85}, "RightLeg": {"X": m * 0.85}, "RightFoot": {"X": -12},
        "LeftArm": {"X": b}, "LeftForeArm": {"X": -10}, "RightArm": {"X": -b}, "RightForeArm": {"X": -22},
        "Oreja.L": {"X": 3}, "Oreja.R": {"X": 3}, "Tail1": {"Z": cola}, "Tail2": {"Z": cola * 0.6},
    }
    paso = {
        "loc": (0, 0, rebote), "Spine": {"X": 3}, "Head": {"X": 2},
        "LeftUpLeg": {"X": -5}, "LeftLeg": {"X": 4},
        "RightUpLeg": {"X": -m * 0.5}, "RightLeg": {"X": m * 1.6}, "RightFoot": {"X": -10},
        "LeftArm": {"X": 5}, "RightArm": {"X": -5},
        "Oreja.L": {"X": -8}, "Oreja.R": {"X": -8}, "Tail1": {"Z": 0}, "Tail2": {"Z": cola},
    }
    q = largo // 4
    return accion(rig, "Caminar", largo, {0: contacto, q: paso, 2 * q: espejo(contacto), 3 * q: espejo(paso)}, True)


def clip_hablar(rig, largo=48, lado="Right", brazo=1.0):
    """Gesto de conversación en bucle: un brazo delante con el antebrazo doblado que acompaña lo que dice, la
    otra mano que se mueve poco, la cabeza que asiente y se ladea, orejas atentas."""
    p = {"Right": lambda pose: pose, "Left": espejo}[lado]
    k = brazo
    return accion(rig, "Hablar", largo, {
        0: p({"Spine": {"X": -2}, "Spine1": {}, "Head": {"X": -3, "Y": 3}, "RightArm": {"X": -35 * k, "Y": 8 * k},
              "RightForeArm": {"X": -45 * k}, "RightHand": {"X": -10}, "LeftArm": {"X": -6, "Y": -4},
              "LeftForeArm": {"X": -10}, "Oreja.L": {}, "Oreja.R": {}, "Tail1": {"Z": 6}}),
        int(largo / 6): p({"Head": {"X": 4, "Y": 1}, "RightArm": {"X": -42 * k, "Y": 14 * k}, "RightForeArm": {"X": -60 * k},
                           "Spine1": {"Z": -3}}),
        int(largo / 3): p({"Head": {"X": -2, "Y": -2, "Z": 4}, "RightArm": {"X": -30 * k, "Y": 18 * k},
                           "RightForeArm": {"X": -40 * k}, "RightHand": {"X": 5, "Y": 10}, "Oreja.L": {"X": -8},
                           "Oreja.R": {"X": -8}}),
        int(largo / 2): p({"Spine": {"X": 1}, "Head": {"X": 5, "Z": 2}, "RightArm": {"X": -38 * k, "Y": 6 * k},
                           "RightForeArm": {"X": -55 * k}, "LeftArm": {"X": -14, "Y": -8}, "LeftForeArm": {"X": -25},
                           "Tail1": {"Z": -6}}),
        int(largo * 2 / 3): p({"Head": {"X": -3, "Y": 3, "Z": -3}, "RightArm": {"X": -45 * k, "Y": 16 * k},
                               "RightForeArm": {"X": -50 * k}, "Spine1": {"Z": 3}, "Oreja.L": {"X": 4}, "Oreja.R": {"X": 4}}),
        int(largo * 5 / 6): p({"Head": {"X": 3}, "RightArm": {"X": -33 * k, "Y": 10 * k}, "RightForeArm": {"X": -48 * k},
                               "LeftArm": {"X": -6, "Y": -4}, "LeftForeArm": {"X": -10}}),
    }, True)


def clip_senalar(rig, largo=40, lado="Right", alto=62.0, delante=25.0):
    """Señala con el brazo hacia su lado (`lado`) y algo hacia delante, gira la cabeza y el pecho hacia allí,
    lo sostiene y vuelve al reposo. Un disparo. `alto` = cuánto sube el brazo desde el reposo."""
    p = {"Right": lambda pose: pose, "Left": espejo}[lado]
    apunta = {"loc": (0, 0, 0.005), "Spine": {"Z": -12, "Y": 3}, "Spine1": {"Z": -6}, "Head": {"Z": -22, "X": -4, "Y": -3},
              "RightShoulder": {"Y": 8}, "RightArm": {"X": -delante, "Y": alto}, "RightForeArm": {"X": -6},
              "RightHand": {"Y": 8}, "LeftArm": {"Y": -6}, "Oreja.L": {"X": -10}, "Oreja.R": {"X": -10}, "Tail1": {"Z": 10}}
    return accion(rig, "Senalar", largo, {
        int(largo * 0.12): p({"Spine": {"Z": 4}, "RightArm": {"X": 10, "Y": 10}, "RightForeArm": {"X": -30}, "Head": {"Z": 6},
                              "Tail1": {"Z": -4}}),
        int(largo * 0.28): p(apunta),
        int(largo * 0.35): p({**apunta, "RightArm": {"X": -delante - 2, "Y": alto + 4}}),
        int(largo * 0.7): p({**apunta, "RightArm": {"X": -delante + 1, "Y": alto}, "Head": {"Z": -20, "X": -2},
                             "Spine": {"Z": -11}, "Spine1": {"Z": -5}, "Tail1": {"Z": 6}}),
        int(largo * 0.85): p({"Spine": {"Z": -4}, "RightArm": {"X": -8, "Y": alto * 0.35}, "RightForeArm": {"X": -12},
                              "Head": {"Z": -8}}),
    }, False)


def reposo_rig(rig):
    """Quita la acción activa y deja el esqueleto en su pose de descanso."""
    if rig.animation_data:
        rig.animation_data.action = None
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    bpy.context.view_layer.update()


def poner_accion(rig, act, fotograma):
    """Muestra la acción `act` en el fotograma dado (para vistas y pruebas)."""
    rig.animation_data_create()
    rig.animation_data.action = act
    if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None and len(act.slots):
        rig.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(fotograma))
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- exportación


def exportar_fbx(rig, malla, ruta, animaciones=True):
    """FBX con las convenciones de Gato.fbx: malla, esqueleto y (si se pide) todas las acciones del archivo,
    −Z adelante, Y arriba, escala aplicada, sin huesos hoja. En Unity: Humanoid con CharacterImport.Map."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    reposo_rig(rig)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    malla.select_set(True)
    bpy.context.view_layer.objects.active = rig
    opciones = dict(
        filepath=ruta, use_selection=True, object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE",
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        add_leaf_bones=False, use_armature_deform_only=True, bake_anim=animaciones,
    )
    if animaciones:
        opciones.update(bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)
    bpy.ops.export_scene.fbx(**opciones)
    print(f"[personaje] FBX: {ruta}")


def comprobar_fbx(ruta):
    """Vacía la escena, importa el FBX y dice qué trae: huesos, triángulos, materiales y tomas (clips).
    Va al final del script, cuando ya se ha guardado todo."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=ruta)
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            print(f"[fbx] armature {o.name}: {len(o.data.bones)} huesos: {', '.join(b.name for b in o.data.bones)}")
        if o.type == "MESH":
            tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
            zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
            print(f"[fbx] malla {o.name}: {tris} triángulos, alto {max(zs) - min(zs):.3f} m, "
                  f"materiales {[m.name for m in o.data.materials]}, grupos {len(o.vertex_groups)}")
    print(f"[fbx] tomas: {', '.join(f'{a.name} ({int(round(a.frame_range[1] - a.frame_range[0]))} f)' for a in bpy.data.actions)}")


# ---------------------------------------------------------------- vistas


class Estudio:
    """Cámara ortográfica y luces suaves para comparar con las hojas de concepto (EEVEE, colores sin curva de
    película). Va en su propia colección «Estudio» y no sale en el FBX."""

    def __init__(self, fondo=(213, 202, 196), luz=2.6, transparente=True):
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = 32
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.render.film_transparent = transparente
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
        self.coleccion = bpy.data.collections.get("Estudio") or bpy.data.collections.new("Estudio")
        if self.coleccion.name not in sc.collection.children:
            sc.collection.children.link(self.coleccion)
        mundo = bpy.data.worlds.get("Estudio") or bpy.data.worlds.new("Estudio")
        mundo.use_nodes = True
        fondo_lin = color(fondo)
        bg = mundo.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (*fondo_lin, 1.0)
        bg.inputs["Strength"].default_value = 0.9
        sc.world = mundo
        self.fondo = fondo
        cam_data = bpy.data.cameras.new("Vista")
        cam_data.type = "ORTHO"
        cam_data.clip_end = 100
        self.cam = bpy.data.objects.new("Vista", cam_data)
        self.coleccion.objects.link(self.cam)
        sc.camera = self.cam
        # Luz principal desde delante, arriba y un poco a la izquierda de la imagen (como las hojas), y relleno.
        self.luces = []
        for nombre, energia, giro in (("Clave", luz, (52, 0, -28)), ("Relleno", luz * 0.35, (70, 0, 140))):
            ld = bpy.data.lights.new(nombre, "SUN")
            ld.energy = energia
            ld.angle = math.radians(25)
            lo = bpy.data.objects.new(nombre, ld)
            lo.rotation_euler = tuple(math.radians(a) for a in giro)
            self.coleccion.objects.link(lo)
            self.luces.append(lo)

    def vista(self, salida, ancho_px, alto_px, px_por_m, centro=(0.0, 0.0), suelo_px=None, giro=0.0, elevacion=4.0,
              objetivo_z=None, luces_con_camara=True, renderizar=True):
        """Render ortográfico: la cámara gira `giro` grados alrededor del personaje (0 = de frente; 180 = espalda;
        −40 = tres cuartos con la nariz hacia la derecha de la imagen) y lo mira con `elevacion`. `px_por_m` fija la
        escala; el suelo (z = 0) cae en la fila `suelo_px` (contada desde arriba) y el eje del personaje en la
        columna central."""
        sc = bpy.context.scene
        sc.render.resolution_x, sc.render.resolution_y = ancho_px, alto_px
        sc.render.resolution_percentage = 100
        cam = self.cam
        cam.data.ortho_scale = max(ancho_px, alto_px) / px_por_m
        e = math.radians(elevacion)
        g = math.radians(giro)
        # Dirección desde el personaje hacia la cámara: de frente es −Y.
        hacia_cam = Vector((math.sin(g) * math.cos(e), -math.cos(g) * math.cos(e), math.sin(e)))
        if suelo_px is None:
            suelo_px = alto_px * 0.9
        # Altura del punto mirado para que z = 0 caiga en suelo_px.
        abajo_m = (suelo_px - alto_px / 2) / px_por_m
        tz = abajo_m / math.cos(e) if objetivo_z is None else objetivo_z
        objetivo = Vector((centro[0], centro[1], tz))
        cam.location = objetivo + hacia_cam * 20
        cam.rotation_euler = (math.pi / 2 - e, 0, g)
        if luces_con_camara:
            for lo, base in zip(self.luces, ((52, 0, -28), (70, 0, 140))):
                lo.rotation_euler = (math.radians(base[0]), 0, math.radians(base[2]) + g)
        sc.render.filepath = salida
        if renderizar:
            bpy.ops.render.render(write_still=True)
        return salida


# Encuadre de una hoja de concepto de personajes (1536 × 1024): tres vistas a la izquierda, del mismo tamaño.
# `px_por_m` sale de medir la hoja (cráneo → suelo); `centros` es la columna del eje del personaje en cada vista.
HOJA_VISTAS = (("frente", 0.0), ("tresc", -40.0), ("espalda", 180.0))


def vistas_de_hoja(estudio, carpeta, prefijo, hoja, elevacion=4.0):
    """Renders de frente, tres cuartos y espalda con el encuadre de la hoja: cada uno de 512 × alto px, el eje del
    personaje en la columna 256 y el suelo en la fila `hoja["suelo"]`. Devuelve {vista: ruta}."""
    os.makedirs(carpeta, exist_ok=True)
    out = {}
    for vista, giro in HOJA_VISTAS:
        giro = hoja.get("giros", {}).get(vista, giro)
        ruta = os.path.join(carpeta, f"{prefijo}_{vista}.png")
        estudio.vista(ruta, 512, hoja["alto"], hoja["px_por_m"], suelo_px=hoja["suelo"], giro=giro, elevacion=elevacion)
        out[vista] = ruta
    return out


def _leer(ruta):
    img = bpy.data.images.load(ruta, check_existing=False)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1].copy()
    bpy.data.images.remove(img)
    return a


def _guardar(arr, ruta, formato="JPEG"):
    h, w = arr.shape[:2]
    img = bpy.data.images.new("_salida", w, h, alpha=True)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :arr.shape[2]] = arr[:, :, :4] if arr.shape[2] >= 4 else arr
    if arr.shape[2] == 3:
        rgba[:, :, 3] = 1.0
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = ruta
    img.file_format = formato
    img.save()
    bpy.data.images.remove(img)


def _sobre_fondo(rgba, fondo):
    f = np.array(fondo, dtype=np.float32) / 255.0
    a = rgba[:, :, 3:4]
    return rgba[:, :, :3] * a + f * (1 - a)


def montar_comparacion(hoja_png, vistas, hoja, salida, superpuesta=None, recortes=None):
    """`salida`: la hoja (las tres vistas) | los renders con el mismo encuadre, lado a lado. `superpuesta`: la hoja
    con el contorno de los renders encima, en cian, para ver dónde sobra o falta. `recortes`:
    {nombre: (x, y, w, h, ruta)} saca además ese trozo de hoja y render lado a lado, ampliado (la cara)."""
    sheet = _leer(hoja_png)[:, :, :3]
    H, W = sheet.shape[:2]
    ancho = hoja.get("ancho", 1180)
    lienzo = np.ones((H, ancho, 3), dtype=np.float32) * (np.array(hoja.get("fondo", (213, 202, 196))) / 255.0)
    alfa = np.zeros((H, ancho), dtype=np.float32)
    for vista, ruta in vistas.items():
        r = _leer(ruta)
        cx = int(hoja["centros"][vista])
        x0 = cx - r.shape[1] // 2
        xa, xb = max(0, x0), min(ancho, x0 + r.shape[1])
        sub = r[:H, xa - x0:xb - x0]
        a = sub[:, :, 3:4]
        lienzo[:sub.shape[0], xa:xb] = sub[:, :, :3] * a + lienzo[:sub.shape[0], xa:xb] * (1 - a)
        alfa[:sub.shape[0], xa:xb] = np.maximum(alfa[:sub.shape[0], xa:xb], sub[:, :, 3])
    izq = sheet[:, :ancho]
    sep = np.ones((H, 8, 3), dtype=np.float32) * 0.15
    _guardar(np.concatenate([izq, sep, lienzo], axis=1), salida)
    if superpuesta:
        m = alfa > 0.5
        borde = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        borde = borde | np.roll(borde, 1, 0) | np.roll(borde, 1, 1)
        sup = izq.copy()
        sup[borde] = (0.0, 0.9, 1.0)
        _guardar(sup, superpuesta)
    for nombre, (x, y, w, h, ruta, escala) in (recortes or {}).items():
        a = izq[y:y + h, x:x + w]
        b = lienzo[y:y + h, x:x + w]
        par = np.concatenate([a, np.ones((h, 4, 3), dtype=np.float32) * 0.15, b], axis=1)
        if escala > 1:
            par = np.repeat(np.repeat(par, escala, axis=0), escala, axis=1)
        _guardar(par, ruta)
    return salida


def tira(rutas, salida, fondo=(213, 202, 196), columnas=None):
    """Junta varias imágenes del mismo alto en una tira (hojas de poses)."""
    imgs = [_sobre_fondo(_leer(r), fondo) for r in rutas]
    if columnas:
        filas = [imgs[i:i + columnas] for i in range(0, len(imgs), columnas)]
        ancho = max(sum(i.shape[1] for i in f) for f in filas)
        bloques = []
        for f in filas:
            fila = np.concatenate(f, axis=1)
            if fila.shape[1] < ancho:
                fila = np.concatenate([fila, np.ones((fila.shape[0], ancho - fila.shape[1], 3), dtype=np.float32)
                                       * (np.array(fondo) / 255.0)], axis=1)
            bloques.append(fila)
        out = np.concatenate(bloques, axis=0)
    else:
        out = np.concatenate(imgs, axis=1)
    _guardar(out, salida)
    return salida


# ---------------------------------------------------------------- el gato, de referencia


def cargar_gato(ruta_blend, acciones=False):
    """Añade el gato (armature «Gato» y «Gato_Malla») desde una COPIA temporal de su .blend, sin abrir ni tocar
    el original. Con `acciones`, trae también sus clips. Devuelve (rig, malla, {nombre: acción})."""
    tmp = tempfile.mkdtemp(prefix="gato_")
    copia = os.path.join(tmp, "gato_copia.blend")
    shutil.copyfile(ruta_blend, copia)
    nombres = []
    with bpy.data.libraries.load(copia, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("Gato", "Gato_Malla")]
        if acciones:
            nombres = list(src.actions)
            dst.actions = list(nombres)
    rig = malla = None
    for o in dst.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)
        if o.type == "ARMATURE":
            rig = o
        else:
            malla = o
    # Por su nombre original: si el personaje ya tiene un clip con ese nombre, el del gato llega como «.001».
    nuevas = {n: a for n, a in zip(nombres, dst.actions if acciones else []) if a is not None}
    for a in nuevas.values():
        a.use_fake_user = False
    if rig and rig.animation_data:
        rig.animation_data.action = None
    shutil.rmtree(tmp, ignore_errors=True)
    return rig, malla, nuevas


def aplicar_accion_ajena(rig, act, fotograma):
    """Pone en `rig` una acción hecha para otro esqueleto con los mismos nombres de hueso (p. ej. un clip del gato).
    Las rotaciones se copian tal cual en el espacio de cada hueso: funciona bien si los huesos tienen la misma
    orientación de reposo que en el original (por eso `esqueleto_chibi` conserva las del gato)."""
    poner_accion(rig, act, fotograma)


def hoja_de_poses(estudio, rig, poses, salida, ancho=380, alto=560, px_por_m=470, giro=-30.0, elevacion=8.0, columnas=None):
    """Una imagen por pose [(acción o None, fotograma[, giro de cámara])], en fila: para revisar clips y pesos."""
    carpeta = tempfile.mkdtemp(prefix="poses_")
    rutas = []
    for i, pose in enumerate(poses):
        act, f = pose[0], pose[1]
        g = pose[2] if len(pose) > 2 else giro
        if act is None:
            reposo_rig(rig)
        else:
            poner_accion(rig, act, f)
        ruta = os.path.join(carpeta, f"pose_{i:02d}.png")
        estudio.vista(ruta, ancho, alto, px_por_m, suelo_px=alto * 0.94, giro=g, elevacion=elevacion)
        rutas.append(ruta)
    tira(rutas, salida, fondo=estudio.fondo, columnas=columnas)
    shutil.rmtree(carpeta, ignore_errors=True)
    reposo_rig(rig)
    return salida


def vista_con_gato(estudio, rig, gato, salida, separacion=0.72, px_por_m=560):
    """El personaje y el gato a escala, lado a lado: de frente, en tres cuartos y con la cámara ISO del juego
    (35° de elevación). El personaje a la izquierda de la imagen."""
    rig.location.x = -separacion / 2
    gato.location.x = separacion / 2
    bpy.context.view_layer.update()
    carpeta = tempfile.mkdtemp(prefix="gato_")
    rutas = []
    for i, (giro, elev) in enumerate(((0.0, 6.0), (-30.0, 8.0), (-20.0, 35.0))):
        ruta = os.path.join(carpeta, f"v{i}.png")
        estudio.vista(ruta, 760, 820, px_por_m, suelo_px=760, giro=giro, elevacion=elev)
        rutas.append(ruta)
    tira(rutas, salida, fondo=estudio.fondo)
    shutil.rmtree(carpeta, ignore_errors=True)
    rig.location.x = gato.location.x = 0.0
    bpy.context.view_layer.update()
    return salida
