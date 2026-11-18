"""Kit «naturaleza» de la Aldea Sumergida (El bosque de los olvidados, C07) → Sumergida_Naturaleza.fbx.

Catálogo y medidas: §4.5 de Art/AldeaSumergida/PLANO-SUMERGIDA.md. Referencia: la pintura
Art/Regions/conceptos-v1/04-aldea-sumergida.png (recortes en Art/AldeaSumergida/referencia/).

    ~/blender/blender --background --factory-startup --python Art/scripts/sumergida_naturaleza.py -- \
        Art/AldeaSumergida/naturaleza_v1.blend Art/AldeaSumergida/fbx/Sumergida_Naturaleza.fbx \
        Art/AldeaSumergida/vistas/<pieza>_<vista>.png "<Prefijo>" <sur|iso|este|bajo>

Piezas: Risco_A/B/C, Roca_Orilla_A/B/C, Pino_A/B/C, Arbol_Frondoso_A/B, Arbusto_Verde_A/B, Lavanda,
Flores_Blancas, Tomatera, Coles, Hiedra_Muro_A/B y Nenufares_Aldea.

Convenciones (las de sumergida_base.py): coordenadas de Unity (x este, y arriba, z norte, metros), frente
hacia −z, sin UV, un material por superficie. Origen en el centro del apoyo, a y = 0:
- riscos y rocas de orilla: a ras de agua; bajan hasta y = −1,5 porque se meten en ella. Risco_A (ancho y
  bajo) y Risco_B (alto) miran al sur; Risco_C es una rinconada: sus peñas van en arco, el ala de la izquierda
  mira al sur y la de la derecha al oeste, y el origen queda en el agua, en el centro del cuadrado que ocupa;
- árboles, matas, flores y huerto: en el suelo;
- nenúfares: en la lámina de agua;
- hiedras: ARRIBA, en el canto del muro del que cuelgan (el muro es el plano z = 0 y la hiedra baja por su
  cara −z hasta y = −alto); así el constructor la pone a la altura del muro y la escala sin que se descuelgue.

Solo para revisar (no cambian las piezas del kit):
- SUMERGIDA_LOTE="Risco_A:sur,iso;pinos>Pino_A,Pino_B,Pino_C:sur,bajo" saca varias vistas en una sola
  ejecución, cada una en <carpeta de vistas>/<alias o primer prefijo en minúsculas>_<vista>.png. La carpeta
  es la de la vista pedida en la línea de órdenes o SUMERGIDA_VISTAS (por defecto, Art/AldeaSumergida/vistas).
- SUMERGIDA_SOLO="Risco,Pino" construye solo las piezas que empiezan así (para iterar deprisa) y
  SUMERGIDA_FANTASMAS=1 añade un muro de prueba para ver las hiedras colgadas («Hiedra_Muro_A=»). Con
  cualquiera de las dos, el .blend y el FBX tienen que ir a una carpeta temporal: el kit se niega a pisar
  los de Art/AldeaSumergida.
- SUMERGIDA_SIN_HOJAS=1 deja los árboles frondosos sin hojas, para revisar tronco y ramas.

Todo sale de semillas fijas: el kit es idéntico en cada ejecución.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sumergida_base import *  # noqa: E402,F401,F403

SOLO = [s for s in os.environ.get("SUMERGIDA_SOLO", "").split(",") if s]
FANTASMAS = os.environ.get("SUMERGIDA_FANTASMAS", "") == "1"
SIN_HOJAS = bool(os.environ.get("SUMERGIDA_SIN_HOJAS"))
ABAJO = Vector((0.0, -1.0, 0.0))

if (SOLO or FANTASMAS) and any("AldeaSumergida" in os.path.abspath(a) for a in argv[:2]):
    raise SystemExit("Con SUMERGIDA_SOLO o SUMERGIDA_FANTASMAS el .blend y el FBX van a una carpeta temporal, no a Art/AldeaSumergida")


def quiero(nombre):
    """¿Se construye esta pieza? (todas, salvo que SUMERGIDA_SOLO pida unas pocas)."""
    return not SOLO or any(nombre.startswith(s) for s in SOLO)


def medido(r, g, b):
    """Color medido en la pintura (sRGB, 0–255) → lineal, que es como van los de MATERIALS (la vista los aclara)."""
    def lineal(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (round(lineal(r), 3), round(lineal(g), 3), round(lineal(b), 3))


# Claves nuevas de este kit, con el color medido en la pintura (sRGB 0–255; k-medias de ImageMagick sobre
# recortes). Los de juego los pone Unity: ver el informe del kit para cuáles son de dos caras y cuáles mece
# el viento. La roca (RiscoAldea, RiscoAldeaClaro), el musgo (MusgoAldea), la hiedra (HiedraAldea,
# HiedraAldeaClara) y la madera de los tutores (MaderaAldea, CuerdaAldea) son las de sumergida_base.
MATERIALS.update({
    # Roca: una cara, sin viento. Es el azul verdoso oscuro de las grietas y de los entrantes del risco.
    "RiscoAldeaSombra": medido(45, 80, 96),        # grietas y roca en sombra (#2D5565 … #305059)
    # Árboles frondosos: láminas de dos caras, viento de árbol.
    "HojaVerdeAldea": medido(116, 136, 84),        # hoja a media luz (#738553)
    "HojaVerdeClaraAldea": medido(182, 178, 82),   # hoja al sol, verde amarilla (#B2B050)
    "HojaVerdeOscuraAldea": medido(84, 109, 84),   # matas en sombra, verde azulado (#546D54)
    "FollajeAldeaSombra": medido(40, 66, 64),      # interior de las matas (#2B4E50 / #243433)
    "CortezaAldea": medido(104, 90, 74),           # tronco pardo grisáceo (#605950, luces #94705C)
    # Pinos: láminas de dos caras, viento de árbol.
    "PinoClaro": medido(136, 162, 85),             # puntas al sol (#88A255)
    "PinoOscuro": medido(76, 108, 72),             # cuerpo de las ramas (#527049)
    "PinoSombra": medido(36, 56, 46),              # interior, entre piso y piso (#273A2E)
    "CortezaPino": medido(98, 72, 56),             # tronco pardo rojizo (#483C35 en sombra)
    # Matas bajas, tallos y hojas del huerto: dos caras, viento de planta.
    "MataVerdeAldea": medido(104, 130, 74),        # hoja de mata (#5C6939 … #708D4A)
    "MataVerdeClaraAldea": medido(170, 172, 78),   # hoja de mata al sol (#A6A74A)
    "MataSombraAldea": medido(44, 62, 50),         # interior de las matas bajas (#273735)
    "TalloAldea": medido(92, 118, 68),             # tallos (#738950 en luz)
    # Flores: dos caras, viento de planta.
    "FlorVioleta": medido(140, 117, 182),          # lavanda, tono medio (#8C75B6)
    "FlorVioletaClara": medido(190, 166, 218),     # lavanda, luces (#AA97D3 … #C6ADDC)
    "FlorVioletaOscura": medido(104, 96, 152),     # lavanda, sombra (#6C6399)
    "FlorBlancaAldea": medido(238, 234, 220),      # pétalos blancos (#F1EFE5 … #E2DECA)
    "FlorCentroAldea": medido(218, 170, 62),       # botón amarillo anaranjado (#D4B958)
    # Huerto: dos caras, viento de planta.
    "Col": medido(140, 168, 88),                   # hoja de col (#97A75B)
    "ColClara": medido(178, 204, 100),             # corazón y nervios (#AFCB61)
    "Tomate": medido(198, 74, 46),                 # fruto rojo (#BF5A36)
    "TomateNaranja": medido(222, 138, 58),         # fruto a medio madurar
    # Agua: dos caras, sin viento.
    "NenufarAldea": medido(170, 196, 79),          # hoja de nenúfar (#AAC44F)
    "LotoAldea": medido(232, 140, 160),            # pétalo rosa (#D6A1A9 y más vivo en el centro)
    "LotoAldeaClaro": medido(244, 226, 232),       # pétalo casi blanco (#F1E0E6)
})


# ================================================================ Ayudas comunes


def casco(p, puntos, mat, cima=None, umbral=0.45, liso=False, grietas=(), sombra=None):
    """Casco convexo, como `Piece.hull`, con las caras siempre hacia fuera y, si se da `cima`, las que miran
    hacia arriba (normal.y > umbral) de ese otro material: las rocas pintadas tienen la cima y los chaflanes
    de arriba más claros que las caras. Las caras que caen sobre uno de los planos de `grietas` [(punto,
    normal)] van del material `sombra`: son las paredes de una grieta."""
    verts = [p.bm.verts.new(U(*p.T(q))) for q in puntos]
    res = bmesh.ops.convex_hull(p.bm, input=verts, use_existing_faces=False)
    sobra = list({g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)})
    if sobra:
        bmesh.ops.delete(p.bm, geom=sobra, context="VERTS")
    caras = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace) and g.is_valid]
    if not caras:
        return
    medio = sum((f.calc_center_median() for f in caras), Vector()) / len(caras)
    base = p.slot(mat)
    alta = p.slot(cima) if cima else base
    oscura = p.slot(sombra) if sombra else base
    planos = []
    if sombra and grietas:
        origen = Vector(p.T((0.0, 0.0, 0.0)))        # las normales giran con la pila de `push`, sin desplazarse
        for (co, no) in grietas:
            planos.append((U(*p.T(tuple(co))), U(*(Vector(p.T(tuple(no))) - origen).normalized())))
    for f in caras:
        f.normal_update()
        centro = f.calc_center_median()
        if f.normal.dot(centro - medio) < 0.0:
            f.normal_flip()
        if any(abs((centro - co).dot(no)) < 2e-3 and abs(f.normal.dot(no)) > 0.999 for (co, no) in planos):
            f.material_index = oscura
        else:
            f.material_index = alta if f.normal.z > umbral else base   # z de Blender = y de Unity
        f.smooth = liso


def cono(p, arriba, r_arriba, abajo, r_abajo, lados, mat, fase=0.0, liso=True):
    """Tronco de cono (o cono, con un radio 0) entre dos centros, de eje vertical."""
    pts = []
    for (c, r) in ((arriba, r_arriba), (abajo, r_abajo)):
        if r < 1e-4:
            pts.append(tuple(c))
            continue
        for i in range(lados):
            a = fase + 2.0 * math.pi * i / lados
            pts.append((c[0] + r * math.cos(a), c[1], c[2] + r * math.sin(a)))
    casco(p, pts, mat, liso=liso)


def girar(v, eje, grados):
    """Gira el vector `v` alrededor de `eje` (fórmula de Rodrigues)."""
    v, k = Vector(v), Vector(eje).normalized()
    a = math.radians(grados)
    return v * math.cos(a) + k.cross(v) * math.sin(a) + k * (k.dot(v) * (1.0 - math.cos(a)))


def orientar(p):
    """Deja cada lámina (cara con normales «de bola») con su cara de delante hacia donde están las cámaras de
    las vistas previas: el sur y arriba. En el juego da igual: los materiales de hoja, flor y musgo se dibujan
    por las dos caras y Dibujo.shader ilumina con la normal del vértice, mire la lámina hacia donde mire. Pero
    la vista previa de Blender da la vuelta a la normal de las caras que ve por detrás y las deja casi negras
    (hojas de lo alto de una copa, pétalos de dentro), y eso engaña al juzgar el reparto de color."""
    hacia_camara = U(0.0, 0.57, -0.82)
    p.bm.normal_update()
    for cara in p.bm.faces:
        if all(v[p.has_nrm] for v in cara.verts) and cara.normal.dot(hacia_camara) < 0.0:
            cara.normal_flip()


class Azar:
    """Números al azar con semilla fija (de jardin_flores.py). Solo usa `random()`."""

    def __init__(self, semilla):
        self._r = random.Random(semilla)

    def u(self, a=0.0, b=1.0):
        return a + (b - a) * self._r.random()

    def prob(self, p):
        return self._r.random() < p

    def elegir(self, opciones):
        return opciones[min(int(self._r.random() * len(opciones)), len(opciones) - 1)]

    def peso(self, pares):
        """Elige un material entre [(material, peso), ...]."""
        x = self._r.random() * sum(w for _, w in pares)
        for m, w in pares:
            x -= w
            if x <= 0.0:
                return m
        return pares[-1][0]


# ================================================================ Roca: riscos y peñascos de orilla
#
# La roca de la pintura no es redonda ni son columnas: son peñas grandes de caras planas y cantos matados,
# montadas unas sobre otras, con entrantes y grietas en sombra entre ellas y repisas con musgo. Aquí cada peña
# es un casco convexo irregular (`Trozo`): se le matan aristas y se parte con planos (`Trozo.recorta`,
# `Trozo.parte`), y los trozos se separan un poco (grieta) o resbalan unos sobre otros (repisa). Todo va sin
# suavizar: las facetas son el dibujo.


class Trozo:
    """Trozo convexo de roca: sus puntos (x, y, z), los planos de las grietas que lo cortaron (las caras que
    quedan sobre ellos van del color de la sombra) y, si se partió por arriba, el plano de su techo."""

    def __init__(self, puntos, grietas=(), techo=None):
        self.puntos = [tuple(q) for q in puntos]
        self.grietas = list(grietas)
        self.techo = techo
        self.salida = 0.0      # cuánto asoma por delante del trozo que tiene encima: el fondo de su repisa

    def caja(self):
        return ([min(q[i] for q in self.puntos) for i in range(3)], [max(q[i] for q in self.puntos) for i in range(3)])

    def mueve(self, dx=0.0, dy=0.0, dz=0.0):
        d = Vector((dx, dy, dz))
        self.puntos = [tuple(Vector(q) + d) for q in self.puntos]
        self.grietas = [(co + d, no) for (co, no) in self.grietas]
        if self.techo is not None:
            self.techo = (self.techo[0] + d, self.techo[1])
        return self

    def parte(self, co, no, hueco=0.0, grieta=True):
        """Parte el trozo por el plano que pasa por `co` con normal `no`, dejando `hueco` metros entre las dos
        mitades. Devuelve (la mitad contraria a la normal, la del lado de la normal); None la que quede vacía."""
        co, no = Vector(co), Vector(no).normalized()
        bm = bmesh.new()
        res = bmesh.ops.convex_hull(bm, input=[bm.verts.new(q) for q in self.puntos], use_existing_faces=False)
        sobra = list({g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)})
        if sobra:
            bmesh.ops.delete(bm, geom=sobra, context="VERTS")
        for s in ((-1.0, 1.0) if hueco > 0.0 else (0.0,)):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                                   plane_co=co + no * (s * hueco / 2.0), plane_no=no)
        mitades = []
        for s in (-1.0, 1.0):
            pts = [tuple(v.co) for v in bm.verts if s * (v.co - co).dot(no) >= hueco / 2.0 - 1e-5]
            caja = [max(q[i] for q in pts) - min(q[i] for q in pts) for i in range(3)] if len(pts) >= 4 else [0.0, 0.0, 0.0]
            if min(caja) < 0.1 or caja[0] * caja[1] * caja[2] < 0.04:
                mitades.append(None)       # una esquirla: no merece la pena
                continue
            mitades.append(Trozo(pts, self.grietas + ([(co + no * (s * hueco / 2.0), no)] if grieta else []), self.techo))
        bm.free()
        return mitades[0], mitades[1]

    def recorta(self, co, no):
        """Quita lo que queda del lado de la normal (un chaflán): la cara nueva es roca vista, no una grieta."""
        return self.parte(co, no, 0.0, grieta=False)[0]


def roca(p, trozo, umbral=0.42):
    """Añade un trozo a la pieza: caras de roca, cima clara y paredes de grieta en sombra."""
    casco(p, trozo.puntos, "RiscoAldea", "RiscoAldeaClaro", umbral=umbral, grietas=trozo.grietas, sombra="RiscoAldeaSombra")


def penasco_puntos(centro, tam, semilla, giro=0.0, bisel=(0.1, 0.4), cima=0.8, inclina=None, panza=0.07, azar=1.0):
    """Puntos de un peñasco anguloso de `tam` = (ancho, alto, fondo) centrado en `centro` (el `bloque` de
    jardin_arboles.py): caja de esquinas matadas; cada esquina de arriba se mete, sube o baja por su cuenta y
    alguna panza rompe los planos grandes."""
    rng = random.Random(semilla * 97 + 3)
    w, h, d = tam
    if inclina is None:
        inclina = (rng.uniform(-0.1, 0.1) * w * azar, rng.uniform(-0.1, 0.1) * d * azar)
    puntos = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            for sy in (-1, 1):
                if sy > 0:
                    k = cima * (1.0 + azar * rng.uniform(-0.18, 0.14))
                    alto = h / 2 * (1.0 + azar * rng.uniform(-0.16, 0.05))
                else:
                    k = 1.0 + azar * rng.uniform(-0.05, 0.1)
                    alto = h / 2
                bx, by, bz = w * rng.uniform(*bisel), h * rng.uniform(*bisel) * (0.3 if sy < 0 else 0.8), d * rng.uniform(*bisel)
                px_, py_, pz_ = sx * w / 2 * k, sy * alto, sz * d / 2 * k
                for q in ((px_ - sx * bx, py_, pz_), (px_, py_ - sy * by, pz_), (px_, py_, pz_ - sz * bz)):
                    puntos.append((q[0] + rng.uniform(-0.03, 0.03) * w * azar, q[1] + rng.uniform(-0.02, 0.02) * h * azar,
                                   q[2] + rng.uniform(-0.03, 0.03) * d * azar))
    if panza > 0:
        for eje, lado in (("x", -1), ("x", 1), ("z", -1), ("z", 1)):
            if rng.random() < 0.75:
                u, v = rng.uniform(-0.2, 0.2), rng.uniform(-0.25, 0.15)
                if eje == "x":
                    puntos.append((lado * w / 2 * (0.92 + panza), v * h, u * d))
                else:
                    puntos.append((u * w, v * h, lado * d / 2 * (0.92 + panza)))
    g = math.radians(giro)
    c, s = math.cos(g), math.sin(g)
    final = []
    for (qx, qy, qz) in puntos:
        t = (qy + h / 2) / h
        qx, qz = qx + inclina[0] * t, qz + inclina[1] * t
        final.append((centro[0] + qx * c + qz * s, centro[1] + qy, centro[2] - qx * s + qz * c))
    return final


def cojin(p, centro, radios, semilla=0, pendiente=(0.0, 0.0), relieve=0.22, lados=8, anillos=2, mat="MusgoAldea"):
    """Cojín de musgo: cúpula baja de contorno irregular, tendida sobre una cuesta (`pendiente` = lo que sube por
    metro en x y en z) y con el borde hundido en la roca. Triángulos: lados · (2 · anillos − 1)."""
    rng = random.Random(semilla * 53 + 11)
    rx, ry, rz = radios
    fase = rng.uniform(0.0, 2.0 * math.pi)
    angulos = [fase + 2.0 * math.pi * (i + rng.uniform(-0.22, 0.22)) / lados for i in range(lados)]
    bultos = [1.0 + relieve * rng.uniform(-1.0, 1.0) for _ in range(lados)]
    perfil = ((1.0, -0.6), (0.72, 0.5)) if anillos == 2 else ((1.0, -0.6), (0.9, 0.25), (0.55, 0.8))
    verts = []
    for (kr, ky) in perfil:
        for a, f in zip(angulos, bultos):
            x, z = rx * kr * f * math.cos(a), rz * kr * f * math.sin(a)
            verts.append((centro[0] + x, centro[1] + ry * ky + pendiente[0] * x + pendiente[1] * z, centro[2] + z))
    verts.append((centro[0], centro[1] + ry, centro[2]))
    n = lados
    caras = []
    for k in range(len(perfil) - 1):
        caras += [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for i in range(n)]
    arriba = (len(perfil) - 1) * n
    caras += [[arriba + i, arriba + (i + 1) % n, len(verts) - 1] for i in range(n)]
    dentro = U(*p.T((centro[0], centro[1] - ry, centro[2])))
    for f in p.mesh(verts, caras, mat, smooth=True, recalc=False):
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - dentro) < 0.0:
            f.normal_flip()


def colgajo(p, arriba, rng, largo=0.4, ancho=0.16, fuera=(0.0, 0.0, -1.0), mat="MusgoAldea"):
    """Lengua de musgo que cuelga por la cara de la roca desde `arriba`: lámina de punta roma, algo torcida y
    despegada de la piedra."""
    f = Vector(fuera).normalized()
    lado = Vector((-f.z, 0.0, f.x))
    a = Vector(arriba)
    w, cae = ancho * rng.uniform(0.7, 1.25) / 2.0, largo * rng.uniform(0.6, 1.1)
    sesgo = rng.uniform(-0.5, 0.5) * w
    pts = []
    for (u, v) in ((-1.0, -0.1), (1.0, -0.1), (0.9, 0.5), (0.45, 0.93), (-0.35, 1.0), (-0.85, 0.6)):
        pts.append(tuple(a + lado * (u * w + sesgo * max(v, 0.0)) - ARRIBA * (v * cae) + f * (0.04 + 0.14 * cae * max(v, 0.0))))
    lamina(p, pts, [[0, 1, 2, 3, 4, 5]], mat, tuple(a - f * 1.0 - ARRIBA * 0.6), normal_up=0.7)


def mechon(p, base, semilla, briznas=4, alto=0.45, abre=0.5, mat="MusgoAldea"):
    """Mechón de hierba: briznas anchas en punta que se abren desde el pie (dos triángulos cada una). Sus
    normales miran hacia arriba: se ilumina como el musgo en que nace."""
    rng = random.Random(semilla * 37 + 3)
    b = Vector(base)
    luz = tuple(b + Vector((0.0, -0.7, 0.4)))
    for i in range(briznas):
        a = 2.0 * math.pi * (i + rng.uniform(-0.3, 0.3)) / briznas
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        lado = Vector((-d.z, 0.0, d.x))
        h = alto * rng.uniform(0.6, 1.0)
        w = rng.uniform(0.05, 0.07)
        pie = b + d * 0.04
        medio = pie + ARRIBA * (h * 0.45) + d * (h * abre * 0.2)
        punta = pie + ARRIBA * h + d * (h * abre * rng.uniform(0.5, 1.0))
        lamina(p, [tuple(q) for q in (pie, medio + lado * w, punta, medio - lado * w)], [[0, 1, 2, 3]], mat, luz, normal_up=1.0)


# ---------------------------------------------------------------- riscos
#
# Recortes: det-risco-norte.jpg (300x200+520+0) y det-risco-este.jpg (250x250+1150+60). Rasgos:
#  1. Peñas grandes y macizas, de 1,5 a 4 m de ancho y de tamaños muy distintos, montadas unas sobre otras y
#     unas delante de otras: de cada una solo asoma un trozo. No columnas ni secciones regulares.
#  2. Cada peña, de 5 a 8 facetas grandes y planas, casi ninguna a plomo: se estrecha hacia arriba, se vence,
#     va girada respecto a sus vecinas y tiene los cantos matados.
#  3. Cimas en cuesta, con un pico a un lado, más claras que las caras.
#  4. Entrantes hondos entre peña y peña, en sombra azul oscura: son lo que da el dibujo.
#  5. Grietas oscuras en diagonal que parten algunas peñas.
#  6. Repisas a distintas alturas (cimas llanas de las peñas de delante y roturas tendidas de las grandes).
#  7. En las repisas, cojines de musgo amarillo verdoso que rebosan el canto y cuelgan en lenguas, hierba y
#     alguna mata; arriba, un borde de hierba.
#  8. Tres o cuatro filas en fondo: escalonado y en talud.
#  9. El pie entra en el agua (hasta −1,5) con dos o tres peñas sueltas más bajas.
# 10. Tres siluetas: una ancha y baja, una alta y una rinconada (para la esquina entre el norte y el este).
#     Los extremos, más bajos y retrasados: dos riscos solapados 1–1,5 m no enseñan la junta.
#
# Un risco es una lista de peñas puestas a mano: (x, z, giro°, ancho, fondo, cima, opciones). Las opciones:
#   `pie`     altura de su base (por defecto −1,5; las encaramadas en una repisa, la de la repisa menos algo);
#   `visto`   altura por encima de la cual se ve (por debajo la tapan las de delante): ahí van grieta y rotura;
#   `llana`   cima casi plana: una repisa grande, donde cabe un pino o una mata;
#   `lado`    hacia dónde sube la cima (−1 izquierda, +1 derecha); `caida`, cuánto;
#   `grieta`, `rotura`: fuerzan (o quitan) la grieta en diagonal y la rotura tendida; si no, al azar;
#   `musgo`, `hierba`, `mata`: cojines, mechones y mata sobre su cima; `borde`: hierba en el canto de arriba;
#   `sombra`  peña entera del color de la sombra, sin nada encima: las que se ven al fondo de los entrantes y
#             por los huecos que dejan las demás.


def pena(rng, w, d, y0, y1, o):
    """Peña en su marco propio (frente hacia −z, centro de la planta en el origen): casco convexo irregular. La
    planta tiene cinco puntos (el frente, quebrado en dos caras); hacia arriba se estrecha, se vence, se echa
    atrás y gira un poco; las altas llevan un quiebro a media altura. La cima va en cuesta (sube hacia `lado` y
    hacia el fondo), con cada esquina a su altura. Devuelve (trozo, esquinas de la cima)."""
    llana = o.get("llana", False)
    lado = o.get("lado", 1)
    h = y1 - y0
    caida = o.get("caida", rng.uniform(0.0, 0.06) if llana else rng.uniform(0.14, 0.5))
    alfrente = rng.uniform(0.0, 0.06) if llana else rng.uniform(0.08, 0.35)
    merma = o.get("merma", rng.uniform(0.74, 0.9) if llana else rng.uniform(0.68, 0.88) if h > 6.5 else rng.uniform(0.58, 0.84))
    quiebro = rng.uniform(0.2, 0.8)
    a1, a2 = rng.uniform(0.12, 0.45), rng.uniform(0.12, 0.45)
    planta = [(-w / 2, d / 2), (-w / 2, -d / 2 + a1 * d), (-w / 2 + quiebro * w, -d / 2), (w / 2, -d / 2 + a2 * d), (w / 2, d / 2)]
    vence = rng.uniform(-0.06, 0.06) * h
    talud = rng.uniform(0.05, 0.13) * h
    giro = math.radians(rng.uniform(-10.0, 10.0))
    ruido = 0.03 if llana else 0.04 * min(h, 3.0)
    pts, cima = [], []
    for t in ((0.0, rng.uniform(0.38, 0.62), 1.0) if h > 4.0 else (0.0, 1.0)):
        k = 1.0 + (merma - 1.0) * t ** 1.3 + (rng.uniform(0.0, 0.06) if 0.0 < t < 1.0 else 0.0)
        c, s = math.cos(giro * t), math.sin(giro * t)
        for (x, z) in planta:
            xk, zk = x * k, d / 2 + (z - d / 2) * (0.45 + 0.55 * k)
            if t < 1.0:
                y = y0 + h * t + (rng.uniform(-0.04, 0.04) * h if t > 0.0 else 0.0)
            else:
                y = y1 - caida * (w * k / 2 - lado * xk) - alfrente * (d / 2 - zk) + rng.uniform(-ruido, ruido)
            q = (xk * c + zk * s + vence * t + rng.uniform(-0.03, 0.03) * w, y,
                 -xk * s + zk * c + talud * t * (d / 2 - zk) / d + rng.uniform(-0.03, 0.03) * d)
            pts.append(q)
            if t == 1.0:
                cima.append(Vector(q))
    return Trozo(pts), cima


def mata_aristas(rng, trozo, cima, h, llana=False):
    """Mata cantos de una peña con chaflanes al sesgo: el de delante de la cima (salvo en las llanas, donde va
    el musgo), las esquinas de arriba que dan al frente y, a veces, una de las del fondo, que recorta la
    silueta. Devuelve (trozo, cuánto se ha comido el canto de delante)."""
    margen = 0.0
    talla = min(1.5, 0.5 + h / 5.0)
    if not llana and rng.random() < 0.65:
        n = Vector((rng.uniform(-0.3, 0.3), 1.0, -rng.uniform(0.7, 1.3))).normalized()
        b = rng.uniform(0.1, 0.26) * talla
        nuevo = trozo.recorta((cima[1] + cima[2] + cima[3]) / 3.0 - n * b, n)
        if nuevo is not None:
            trozo, margen = nuevo, 2.2 * b
    for (i, fuera, al_frente, prob) in ((1, -1.0, True, 0.55), (3, 1.0, True, 0.55), (0, -1.0, False, 0.3), (4, 1.0, False, 0.3)):
        if rng.random() < prob * (0.6 if llana else 1.0):
            n = Vector((fuera * rng.uniform(0.6, 1.2), rng.uniform(0.5, 1.0), (-1.0 if al_frente else 1.0) * rng.uniform(0.2, 0.8))).normalized()
            trozo = trozo.recorta(cima[i] - n * (rng.uniform(0.15, 0.4) * talla * (0.6 if llana else 1.0)), n) or trozo
    return trozo, margen


def _poligono(trozo, plano, junta=0.14):
    """Los puntos del trozo que están sobre un plano, ordenados alrededor de su centro (vistos desde arriba) y
    sin los que casi repiten al anterior."""
    co, no = plano
    pts = [Vector(q) for q in trozo.puntos if abs((Vector(q) - co).dot(no)) < 1e-3]
    if len(pts) < 3:
        return None
    c = sum(pts, Vector()) / len(pts)
    pts.sort(key=lambda q: math.atan2(q.z - c.z, q.x - c.x))
    limpio = []
    for q in pts:
        if not limpio or (q - limpio[-1]).length > junta:
            limpio.append(q)
    if len(limpio) > 3 and (limpio[0] - limpio[-1]).length <= junta:
        limpio.pop()
    return limpio if len(limpio) >= 3 else None


def _corte(poligono, x):
    """Por dónde corta un polígono la recta de abscisa x: (punto de delante, punto del fondo), o None."""
    cortes = []
    n = len(poligono)
    for i in range(n):
        a, b = poligono[i], poligono[(i + 1) % n]
        if abs(b.x - a.x) < 1e-6 or not (min(a.x, b.x) <= x <= max(a.x, b.x)):
            continue
        cortes.append(a.lerp(b, (x - a.x) / (b.x - a.x)))
    if not cortes:
        return None
    return min(cortes, key=lambda q: q.z), max(cortes, key=lambda q: q.z)


def _plano_de(puntos):
    """Plano que mejor sigue unos puntos (mínimos cuadrados): su centro y lo que sube por metro en x y en z."""
    c = sum(puntos, Vector()) / len(puntos)
    sxx = sum((q.x - c.x) ** 2 for q in puntos)
    szz = sum((q.z - c.z) ** 2 for q in puntos)
    sxz = sum((q.x - c.x) * (q.z - c.z) for q in puntos)
    sxy = sum((q.x - c.x) * (q.y - c.y) for q in puntos)
    szy = sum((q.z - c.z) * (q.y - c.y) for q in puntos)
    det = sxx * szz - sxz * sxz
    if abs(det) < 1e-6:
        return c, (0.0, 0.0)
    return c, ((sxy * szz - szy * sxz) / det, (szy * sxx - sxy * sxz) / det)


def matojo(p, centro, radio, semilla, hojas=16):
    """Mata pequeña sobre una repisa: bola verde y unas hojas de tres puntas alrededor, claras arriba."""
    rng = random.Random(semilla * 71 + 5)
    c = Vector(centro)
    cojin(p, (c.x, c.y - radio * 0.3, c.z), (radio * 0.66, radio * 0.66, radio * 0.66), semilla, relieve=0.15, lados=6, mat="MataVerdeAldea")
    luz = tuple(c - ARRIBA * (radio * 0.6))
    for i in range(hojas):
        y = 1.0 - 1.25 * (i + 0.5) / hojas
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + semilla
        n = Vector((r * math.cos(a), y, r * math.sin(a)))
        en = c + Vector((n.x * radio, n.y * radio * 0.8, n.z * radio)) * rng.uniform(0.9, 1.1)
        punta = ABAJO - n * ABAJO.dot(n)
        punta = punta.normalized() if punta.length > 0.2 else Vector((math.cos(a), 0.0, math.sin(a)))
        clara = n.y > 0.3 and rng.random() < 0.7
        leaf(p, tuple(en), tuple(n + ARRIBA * 0.5), tuple(girar(punta, n, rng.uniform(-70.0, 70.0))), radio * rng.uniform(0.7, 0.95),
             "MataVerdeClaraAldea" if clara else "MataVerdeAldea", outline=TREFOIL, normal_center=luz, normal_up=0.3)


def musgo_repisa(p, rng, trozo, semilla, hierba=0.4):
    """Musgo en la repisa de un trozo (la parte de su techo que asoma `trozo.salida` por delante del trozo de
    arriba): cojines a lo largo del canto, que lo rebosan, alguna lengua que cuelga y algún mechón de hierba."""
    poligono = _poligono(trozo, trozo.techo)
    if not poligono:
        return
    no = trozo.techo[1]
    pendiente = (-no.x / no.y, -no.z / no.y)
    xs = [q.x for q in poligono]
    xa, xb = min(xs), max(xs)
    ancho = xb - xa
    if ancho < 0.6:
        return
    cuantos = max(1, min(3, int(round(ancho / 1.0))))
    for i in range(cuantos):
        if cuantos > 1 and rng.random() < 0.25:
            continue
        x = xa + ancho * (0.1 + 0.8 * (i + rng.uniform(0.25, 0.75)) / cuantos)
        corte = _corte(poligono, x)
        if corte is None:
            continue
        q, fondo = corte[0], min(trozo.salida, corte[1].z - corte[0].z)
        rx = min(ancho * 0.45, rng.uniform(0.4, 0.7))
        cojin(p, (q.x, q.y + pendiente[1] * fondo * 0.42, q.z + fondo * 0.42), (rx, rng.uniform(0.1, 0.16), fondo * 0.6 + 0.15),
              semilla * 10 + i, pendiente)
        if rng.random() < 0.55:
            colgajo(p, (q.x + rng.uniform(-0.5, 0.5) * rx, q.y - 0.02, q.z - 0.04), rng, largo=rng.uniform(0.25, 0.5))
        if rng.random() < hierba:
            mechon(p, (q.x + rng.uniform(-0.3, 0.3) * rx, q.y + 0.06 + pendiente[1] * fondo * 0.42, q.z + fondo * 0.42), semilla * 10 + i,
                   alto=rng.uniform(0.4, 0.62))


def musgo_cima(p, rng, cima, semilla, cojines=1, hierbas=0, mata=False, margen=0.0):
    """Lo que crece sobre la cima de una peña (`cima` = sus esquinas): `cojines` de musgo cerca del canto de
    delante (a `margen` metros si el canto va achaflanado), con alguna lengua que cuelga; `hierbas` mechones, y
    una mata hacia el fondo."""
    c0, (bx, bz) = _plano_de(cima)
    xs = [q.x for q in cima]
    xa, xb = min(xs), max(xs)
    ancho = xb - xa

    def en(x, dentro):
        """Punto de la cima a `dentro` metros del canto de delante, en la abscisa x, y su fondo ahí."""
        corte = _corte(cima, x)
        if corte is None:
            return None
        fondo = corte[1].z - corte[0].z
        z = corte[0].z + min(dentro, 0.8 * fondo)
        return Vector((x, c0.y + bx * (x - c0.x) + bz * (z - c0.z), z)), fondo, corte[0]

    if abs(bx) > 0.38:
        cojines = 0                # demasiado en cuesta: ahí no agarra el musgo
    for i in range(cojines):
        r = en(xa + ancho * (0.12 + 0.76 * (i + rng.uniform(0.2, 0.8)) / cojines), margen + rng.uniform(0.2, 0.42))
        if r is None:
            continue
        q, fondo, canto = r
        rx = min(ancho * 0.4, rng.uniform(0.4, 0.75))
        cojin(p, (q.x, q.y - 0.02, q.z), (rx, rng.uniform(0.11, 0.17), min(fondo * 0.4, rng.uniform(0.32, 0.55))), semilla + i, (bx, bz))
        if margen == 0.0 and rng.random() < 0.6:
            colgajo(p, (canto.x + rng.uniform(-0.4, 0.4) * rx, canto.y - 0.04, canto.z - 0.05), rng, largo=rng.uniform(0.25, 0.5))
    for i in range(hierbas):
        r = en(xa + ancho * (0.1 + 0.8 * (i + rng.uniform(0.15, 0.85)) / hierbas), margen + rng.uniform(0.08, 0.5))
        if r is not None:
            mechon(p, (r[0].x, r[0].y + 0.02, r[0].z), semilla + 10 + i, alto=rng.uniform(0.4, 0.65))
    if mata:
        r = en(xa + ancho * rng.uniform(0.35, 0.65), margen + 0.8)
        if r is not None:
            radio = rng.uniform(0.38, 0.5)
            matojo(p, (r[0].x, r[0].y + radio * 0.55, r[0].z), radio, semilla + 30)


def pena_en(p, rng, semilla, x, z, giro, w, d, y1, o=None):
    """Una peña del risco, puesta en (x, z) y girada `giro` grados: su casco con los cantos matados, quizá una
    grieta en diagonal que la parte en dos, quizá una rotura tendida por la que el trozo de abajo asoma por
    delante del de arriba, y lo que crece encima."""
    o = o or {}
    y0 = o.get("pie", -1.5)
    llana = o.get("llana", False)
    visto = max(y0, o.get("visto", 0.0))
    p.push(x, 0.0, z, yaw=giro)
    trozo, cima = pena(rng, w, d, y0, y1, o)
    trozo, margen = mata_aristas(rng, trozo, cima, y1 - y0, llana)
    if o.get("sombra"):
        casco(p, trozo.puntos, "RiscoAldeaSombra")
        p.pop()
        return
    techo_bajo = min(q.y for q in cima) - 0.5
    trozos, partida = [trozo], False
    # Grieta en diagonal: de arriba abajo, torcida; una de las dos mitades queda algo más metida y más baja.
    al_azar = (not llana) and w >= 2.4 and y1 - visto > 2.4 and rng.random() < 0.3
    if o.get("grieta", al_azar):
        no = (1.0, rng.choice((-1.0, 1.0)) * rng.uniform(0.12, 0.36) * min(1.0, 4.0 / max(y1 - visto, 1.0)), rng.uniform(-0.3, 0.3))
        co = (rng.uniform(-0.18, 0.18) * w, visto + (y1 - visto) * rng.uniform(0.35, 0.7), -d / 2)
        mitades = [t for t in trozo.parte(co, no, rng.uniform(0.08, 0.13)) if t is not None]
        anchos = [t.caja()[1][0] - t.caja()[0][0] for t in mitades]
        if len(mitades) == 2 and min(anchos) > 0.9:          # si no, quedaría una esquirla de pie
            k = rng.randrange(2)
            mitades[k].mueve(0.0, -rng.uniform(0.05, 0.3), rng.uniform(0.05, 0.22))
            if y0 <= -1.5:
                mitades[k] = mitades[k].recorta((0.0, -1.5, 0.0), (0.0, -1.0, 0.0)) or mitades[k]      # nada por debajo de −1,5
            trozos, partida = mitades, True
    # Rotura tendida, que sube un poco hacia el fondo: el trozo de abajo asoma por delante.
    repisas, cimas = [], []
    for t in trozos:
        al_azar = (not llana) and w >= 2.0 and techo_bajo - visto > 1.6 and rng.random() < 0.4
        if o.get("rotura", al_azar) and techo_bajo - visto > 0.8:
            no = Vector((rng.uniform(-0.2, 0.2), 1.0, rng.uniform(-0.3, -0.05))).normalized()
            co = Vector((0.0, visto + (techo_bajo - visto) * rng.uniform(0.3, 0.9), -d / 2))
            bajo, arriba = t.parte(co, no, 0.0, grieta=False)
            if bajo is not None and arriba is not None:
                bajo.techo = (co, no)
                bajo.salida = rng.uniform(0.3, 0.6)
                bajo.mueve(rng.uniform(-0.05, 0.05), 0.0, -bajo.salida)
                repisas.append(bajo)
                t = arriba
        cimas.append(t)
    for k, t in enumerate(repisas):
        roca(p, t)
        if rng.random() < 0.85:
            musgo_repisa(p, rng, t, semilla * 40 + k)
    for t in cimas:
        roca(p, t)
    # Lo que crece en la cima.
    cojines = o.get("musgo", (2 if w < 2.6 else 3) if llana else (1 if rng.random() < 0.3 else 0))
    hierbas = o.get("hierba", 2 if llana else (1 if rng.random() < 0.25 else 0))
    if o.get("borde"):
        cojines, hierbas = max(cojines, 1), max(hierbas, 3)
    if not partida and (cojines or hierbas or o.get("mata")):
        musgo_cima(p, rng, cima, semilla * 40 + 20, cojines, hierbas, o.get("mata", False), margen)
    p.pop()


def risco(nombre, semilla, penas):
    """Un risco: sus peñas (ver arriba). Cada una lleva su propio azar: retocar una no cambia las demás."""
    p = piece(nombre)
    for k, (x, z, giro, w, d, y1, o) in enumerate(penas):
        pena_en(p, random.Random(semilla * 7919 + k * 131), semilla * 50 + k, x, z, giro, w, d, y1, o)
    return p


def en_arco(centro, radio, grados, giro=0.0):
    """(x, z, giro) de una peña puesta en un arco de `radio` alrededor de `centro` (a `grados` desde +x hacia
    +z) y mirando al centro, más `giro` de propina. Para la rinconada."""
    a = math.radians(grados)
    return (centro[0] + radio * math.cos(a), centro[1] + radio * math.sin(a), 90.0 - grados + giro)


SOMBRA = {"sombra": True}

if quiero("Risco_A"):
    # Ancho y bajo: paredón de 12 m y 8 de alto, con la peña más alta a la derecha del centro, un entrante en
    # medio y dos repisas grandes de cima llana a media altura.
    risco("Risco_A", 11,
          [  # roca en sombra: al fondo y en el entrante
           (-3.5, 2.4, 0.0, 4.6, 1.3, 4.4, SOMBRA), (0.2, 2.7, 0.0, 4.2, 1.2, 4.8, SOMBRA), (3.6, 2.4, 0.0, 4.6, 1.3, 5.0, SOMBRA),
           (-0.1, 1.2, 8.0, 2.6, 1.3, 2.7, SOMBRA),
           # paredón
           (-4.9, 1.6, 8.0, 2.8, 2.4, 5.6, {"visto": 3.2, "lado": 1, "borde": True}),
           (-2.8, 1.5, -6.0, 3.4, 2.6, 7.3, {"visto": 4.0, "lado": -1, "borde": True, "grieta": True}),
           (-0.2, 2.2, 10.0, 2.4, 1.9, 5.6, {"visto": 3.4, "hierba": 2, "musgo": 1}),                                   # metida: el entrante
           (2.4, 1.4, -8.0, 3.8, 2.7, 8.0, {"visto": 4.0, "lado": 1, "borde": True, "grieta": True}),
           (5.0, 1.7, 5.0, 2.6, 2.3, 6.0, {"visto": 2.6, "lado": -1, "borde": True}),
           # contrafuertes
           (-4.2, 0.0, -5.0, 2.9, 2.2, 3.5, {"visto": 1.6, "llana": True, "mata": True}),
           (-1.6, -0.1, 12.0, 2.4, 2.2, 4.7, {"visto": 2.0, "lado": -1, "rotura": True}),
           (0.9, 0.3, -15.0, 1.7, 1.8, 3.1, {"visto": 1.2}),
           (3.3, 0.0, 6.0, 3.2, 2.2, 4.3, {"visto": 2.0, "llana": True, "mata": True}),
           (5.3, 0.4, -10.0, 1.6, 1.8, 2.7, {"visto": 1.0}),
           # peñas de delante
           (-5.1, -1.4, 10.0, 1.8, 1.7, 1.4, {}),
           (-2.9, -1.6, -8.0, 2.7, 1.8, 2.1, {"llana": True}),
           (-0.6, -1.5, 14.0, 1.5, 1.6, 1.0, {}),
           (1.5, -1.7, -6.0, 2.3, 1.8, 2.4, {"lado": -1, "grieta": True}),
           (4.0, -1.4, 8.0, 2.5, 1.7, 1.5, {"llana": True}),
           # encaramadas en las repisas
           (-4.7, 0.6, 20.0, 1.2, 1.1, 4.5, {"pie": 3.0}),
           (4.2, 0.7, -18.0, 1.3, 1.1, 5.2, {"pie": 3.8}),
           (0.3, 1.4, -12.0, 1.3, 1.2, 4.0, {"pie": 2.2}),
           # sueltas, en el agua
           (-1.4, -3.1, 25.0, 1.4, 1.2, 0.55, {"musgo": 1}),
           (2.8, -3.3, -30.0, 1.1, 0.9, 0.4, {}),
           (5.2, -2.7, 12.0, 1.1, 0.9, 0.45, {})])

if quiero("Risco_B"):
    # Alto: 10 m de ancho y 11 de alto, en cuatro filas que suben hasta dos peñas grandes.
    risco("Risco_B", 23,
          [(-2.6, 2.5, 0.0, 4.2, 1.3, 6.6, SOMBRA), (1.6, 2.6, 0.0, 4.6, 1.3, 7.2, SOMBRA), (0.2, 1.3, 0.0, 3.0, 1.2, 4.4, SOMBRA),
           # paredón
           (-3.7, 1.7, 7.0, 2.8, 2.4, 8.0, {"visto": 5.6, "lado": 1, "borde": True}),
           (-1.3, 1.5, -5.0, 3.4, 2.6, 11.0, {"visto": 6.5, "lado": 1, "borde": True, "grieta": True}),
           (1.8, 1.7, 9.0, 3.2, 2.5, 9.6, {"visto": 6.5, "lado": -1, "borde": True}),
           (4.1, 1.9, -8.0, 2.4, 2.2, 7.4, {"visto": 4.6, "lado": -1, "borde": True}),
           # segunda fila
           (-2.9, 0.6, -10.0, 2.6, 2.2, 6.6, {"visto": 4.0, "rotura": True}),
           (0.1, 0.5, 6.0, 2.9, 2.2, 7.2, {"visto": 4.6, "lado": -1, "grieta": True}),
           (2.9, 0.7, -6.0, 2.5, 2.1, 5.6, {"visto": 3.4, "llana": True, "mata": True}),
           # contrafuertes
           (-3.9, -0.4, 8.0, 2.0, 2.0, 4.1, {"visto": 1.6, "llana": True, "mata": True}),
           (-1.5, -0.6, -12.0, 2.4, 2.0, 5.0, {"visto": 2.4, "rotura": True}),
           (1.2, -0.5, 10.0, 2.7, 2.0, 3.9, {"visto": 1.8, "llana": True}),
           (3.9, -0.2, -7.0, 1.8, 1.8, 3.2, {"visto": 1.2}),
           # peñas de delante
           (-3.7, -1.6, -9.0, 1.8, 1.6, 1.6, {}),
           (-1.6, -1.8, 12.0, 2.4, 1.8, 2.6, {"lado": -1, "grieta": True}),
           (0.7, -1.6, -14.0, 1.6, 1.6, 1.2, {"musgo": 0, "hierba": 1}),
           (2.8, -1.8, 7.0, 2.4, 1.7, 2.0, {"llana": True, "musgo": 2}),
           # encaramadas en las repisas
           (-3.2, 0.9, 22.0, 1.2, 1.0, 7.6, {"pie": 6.0}),
           (2.2, 0.9, -16.0, 1.1, 1.0, 6.9, {"pie": 5.2}),
           # sueltas, en el agua
           (-2.6, -3.2, 20.0, 1.3, 1.1, 0.55, {"musgo": 1}),
           (1.6, -3.3, -25.0, 1.1, 0.9, 0.4, {}),
           (4.0, -2.8, 10.0, 1.0, 0.8, 0.4, {})])

if quiero("Risco_C"):
    # Rinconada: las peñas van en arco, mirando todas al agua; el ala de la izquierda mira al sur (como A y B) y
    # la de la derecha, al oeste. En el rincón, un entrante hondo. El origen queda en el agua, en el centro del
    # cuadrado que ocupa la pieza.
    C0 = (-2.4, -2.4)
    ARCO = [  # (radio, grados, giro de propina, ancho, fondo, cima, opciones)
        # roca en sombra, al fondo
        (7.3, 84.0, 0.0, 4.0, 1.1, 4.6, SOMBRA), (7.8, 45.0, 0.0, 4.2, 1.2, 5.2, SOMBRA), (7.3, 12.0, 0.0, 3.4, 1.1, 4.4, SOMBRA),
        # paredón
        (6.5, 106.0, 6.0, 2.8, 2.4, 6.0, {"visto": 3.6, "lado": 1, "borde": True}),
        (6.6, 82.0, -5.0, 3.4, 2.5, 8.0, {"visto": 4.6, "lado": 1, "borde": True, "grieta": True}),
        (6.5, 59.0, 8.0, 3.2, 2.5, 9.0, {"visto": 5.0, "lado": -1, "borde": True}),
        (7.2, 45.0, 0.0, 2.2, 1.8, 6.0, {"visto": 4.0}),                                          # al fondo del rincón
        (6.5, 31.0, -8.0, 3.2, 2.5, 8.6, {"visto": 5.0, "lado": 1, "borde": True, "grieta": True}),
        (6.6, 8.0, 5.0, 3.4, 2.5, 7.4, {"visto": 4.4, "lado": -1, "rotura": True}),
        (6.5, -16.0, -6.0, 2.8, 2.4, 5.6, {"visto": 3.0, "lado": -1, "borde": True}),
        # contrafuertes
        (5.0, 100.0, -8.0, 2.5, 2.1, 3.9, {"visto": 1.6, "llana": True, "mata": True}),
        (5.1, 73.0, 10.0, 2.4, 2.1, 5.2, {"visto": 2.4, "lado": 1}),
        (5.2, 46.0, -6.0, 2.6, 2.1, 4.2, {"visto": 2.0, "llana": True, "mata": True}),
        (5.1, 19.0, 9.0, 2.4, 2.1, 5.4, {"visto": 2.2, "lado": -1, "rotura": True}),
        (5.0, -8.0, -7.0, 2.4, 2.0, 3.5, {"visto": 1.4, "llana": True}),
        # peñas de delante
        (3.6, 94.0, 12.0, 2.0, 1.6, 1.5, {}),
        (3.7, 62.0, -9.0, 2.3, 1.7, 2.4, {"lado": -1, "grieta": True}),
        (3.6, 34.0, 14.0, 1.8, 1.5, 1.2, {"llana": True}),
        (3.7, 5.0, -8.0, 2.2, 1.7, 2.1, {}),
        # encaramadas en las repisas
        (5.6, 84.0, 20.0, 1.2, 1.0, 6.4, {"pie": 4.9}), (5.5, 10.0, -18.0, 1.2, 1.0, 6.8, {"pie": 5.2}),
        # sueltas, en el agua
        (2.0, 78.0, 30.0, 1.3, 1.1, 0.5, {"musgo": 1}),
        (2.2, 15.0, -25.0, 1.1, 0.9, 0.4, {}),
    ]
    risco("Risco_C", 37, [en_arco(C0, r, a, g) + (w, d, y1, o) for (r, a, g, w, d, y1, o) in ARCO])


# ---------------------------------------------------------------- rocas de orilla
#
# Recorte: det-rocas-orilla.jpg (220x140+60+880). Rasgos:
#  1. Peñascos angulosos, no bolas: bloques de cantos vivos, algo vencidos.
#  2. Cima plana e inclinada, más clara; caras casi a plomo, más oscuras.
#  3. Dos o tres bloques juntos, y alguna grieta oscura que parte un bloque.
#  4. Cojines de musgo amarillo verdoso, gruesos y abollados, que cubren media cima y rebosan por delante.
#  5. Lenguas de musgo que cuelgan por la cara y alguna mata de hierba.
#  6. Se meten en el agua: bajan hasta y = −1,5.
#
# Cada bloque: (x, z, cima, (ancho, fondo), giro, opciones de `penasco_puntos` y `grieta` = (dónde, vuelco,
# sesgo)). Cada musgo: (bloque, (rx, ry, rz), (dx, dz) desde el centro de la cima, bultos y lenguas).


def roca_orilla(nombre, semilla, bloques, musgos, hierbas=()):
    p = piece(nombre)
    rng = random.Random(semilla * 31 + 1)
    cimas = []
    for k, (x, z, cima_y, (ancho, fondo), giro, mas) in enumerate(bloques):
        mas = dict(mas)
        grieta = mas.pop("grieta", None)
        partes = [Trozo(penasco_puntos((x, (cima_y - 1.5) / 2, z), (ancho, cima_y + 1.5, fondo), semilla + k, giro=giro, **mas))]
        arriba = [Vector(q) for q in partes[0].puntos if q[1] > cima_y - 0.35]
        cimas.append(_plano_de(arriba))
        if grieta is not None:
            donde, vuelco, sesgo = grieta
            partes = [t for t in partes[0].parte((x + ancho * (donde - 0.5), cima_y * 0.5, z), (1.0, vuelco, sesgo), hueco=0.07) if t]
            if len(partes) == 2:
                partes[1].mueve(0.0, rng.uniform(-0.14, -0.05), rng.uniform(-0.12, 0.1))      # un lado, algo caído
                partes[1] = partes[1].recorta((0.0, -1.5, 0.0), (0.0, -1.0, 0.0)) or partes[1]      # nada por debajo de −1,5
        for t in partes:
            roca(p, t, umbral=0.5)
    for k, (bloque_, radios, corre, bultos, lenguas) in enumerate(musgos):
        c0, (bx, bz) = cimas[bloque_]
        rx, ry, rz = radios

        def en(dx, dz, sube=0.0):
            """Punto sobre el plano de la cima, a (dx, dz) del centro del cojín."""
            x, z = c0.x + corre[0] + dx, c0.z + corre[1] + dz
            return (x, c0.y + bx * (x - c0.x) + bz * (z - c0.z) + sube, z)

        cojin(p, en(0.0, 0.0, ry * 0.1), radios, semilla + 10 + k, (bx, bz), relieve=0.2, lados=10, anillos=3)
        for i in range(bultos):
            a = math.radians(200.0 + 140.0 * (i + rng.uniform(0.2, 0.8)) / max(bultos, 1))      # por el borde de delante
            r = rng.uniform(0.14, 0.21)
            cojin(p, en(rx * 0.92 * math.cos(a), rz * 0.92 * math.sin(a), -rng.uniform(0.0, 0.05)), (r, r * 0.62, r),
                  semilla + 30 + k * 7 + i, (bx, bz), relieve=0.2, lados=7)
        for i in range(lenguas):
            a = math.radians(210.0 + 120.0 * (i + rng.uniform(0.2, 0.8)) / max(lenguas, 1))
            fuera = (math.cos(a), 0.0, math.sin(a))
            colgajo(p, en(rx * 1.04 * fuera[0], rz * 1.04 * fuera[2], 0.02), rng, largo=rng.uniform(0.2, 0.42), ancho=0.2, fuera=fuera)
    for k, (bloque_, dx, dz) in enumerate(hierbas):
        c0, (bx, bz) = cimas[bloque_]
        mechon(p, (c0.x + dx, c0.y + bx * dx + bz * dz + 0.05, c0.z + dz), semilla + 20 + k, briznas=5, alto=0.38)
    return p


if quiero("Roca_Orilla_A"):
    # Peñasco grande de 3 m: bloque principal partido, hombro a la izquierda y dos pies delante.
    roca_orilla("Roca_Orilla_A", 51,
                [(0.25, 0.15, 1.55, (1.7, 1.5), 10.0, {"cima": 0.84, "grieta": (0.62, 0.12, 0.3)}),
                 (-0.95, -0.05, 1.05, (1.3, 1.3), -16.0, {"cima": 0.86}),
                 (1.05, -0.6, 0.6, (0.95, 0.9), 28.0, {}),
                 (-0.45, -0.85, 0.34, (0.7, 0.65), -30.0, {})],
                [(0, (0.6, 0.2, 0.52), (-0.15, -0.1), 3, 2), (1, (0.5, 0.17, 0.46), (-0.05, -0.1), 2, 2)],
                [(0, 0.1, 0.25), (2, 0.0, 0.0)])

if quiero("Roca_Orilla_B"):
    # Peñasco de pie, más alto que ancho, con un bloque medio a la derecha.
    roca_orilla("Roca_Orilla_B", 56,
                [(-0.15, 0.1, 1.9, (1.15, 1.05), -10.0, {"cima": 0.78, "inclina": (0.14, 0.05), "grieta": (0.4, -0.1, -0.25)}),
                 (0.62, -0.1, 0.95, (0.85, 0.85), 22.0, {"cima": 0.84}),
                 (-0.5, -0.6, 0.4, (0.6, 0.55), -35.0, {})],
                [(0, (0.42, 0.19, 0.38), (0.08, -0.05), 3, 2), (1, (0.38, 0.16, 0.36), (0.0, -0.05), 2, 2)],
                [(1, 0.1, 0.15)])

if quiero("Roca_Orilla_C"):
    # Peña baja de 1,2 m, casi a ras de agua, con su cojín de musgo.
    roca_orilla("Roca_Orilla_C", 61,
                [(0.0, 0.05, 0.62, (1.0, 0.85), 12.0, {"cima": 0.84}),
                 (0.42, -0.3, 0.3, (0.5, 0.48), -25.0, {})],
                [(0, (0.4, 0.16, 0.33), (-0.03, -0.05), 3, 2)],
                [(0, 0.2, 0.15)])


# ================================================================ Pinos
#
# Recorte: det-pinos.jpg (136x200+1400+820). Rasgos:
#  1. Tronco fino y recto, pardo rojizo, a la vista por debajo del primer piso (en el pequeño, casi tapado).
#  2. Pisos de ramas en faldas, cada vez más cortas hacia arriba: cono escalonado, de 1 de radio por 3 de alto.
#  3. Cada piso sale casi tendido del tronco y se vence hasta colgar.
#  4. El borde de cada piso es una fila de dedos en punta, de distinto largo, que cuelgan.
#  5. Dedos verde claro, amarillento, arriba; debajo, otra fila más larga y más oscura.
#  6. Entre dedo y dedo y bajo cada piso se ve el interior, casi negro verdoso: los pisos quedan separados.
#  7. Guía en punta arriba, con un penacho corto de ramas.
#  8. Tres tamaños: 3, 4,5 y 6 m.


def rama_pino(p, base, hacia, alcance, caida, ancho, dentro, fuera, luz, rng, alza=0.0, dedos=4, nace=0.82):
    """Rama de pino: lámina ancha en tejadillo (nervio alto, bordes caídos) que sale de `base` hacia `hacia`,
    casi tendida, y se vence hasta colgar `caida` metros a `alcance` del tronco. Hasta `nace` (parte de su
    largo) es un abanico del material `dentro` (el lomo del piso); de ahí cuelgan `dedos` dedos romos acabados
    en punta, del material `fuera`, cada uno con su largo. Triángulos: 5 · dedos + 4."""
    d = Vector(hacia)
    d.y = 0.0
    d.normalize()
    lado = Vector((-d.z, 0.0, d.x))
    b = Vector(base)

    def punto(u, w, cuelga=0.0):
        """u: del tronco (0) a la punta (1); w: de un borde (−1) al otro (1)."""
        eje = b + d * (alcance * u ** 0.85) + ARRIBA * (alza * math.sin(math.pi * min(1.0, u * 1.4)) - caida * u ** 1.7 - cuelga)
        return tuple(eje + lado * (w * ancho / 2.0) - ARRIBA * (0.22 * abs(w) * ancho / 2.0))

    u1 = 0.3
    ws = [-1.0 + 2.0 * i / dedos for i in range(dedos + 1)]
    borde = [nace + 0.03 * math.cos(3.0 * w) for w in ws]
    # Abanico: del tronco al nacimiento de los dedos, ensanchando.
    verts = [punto(0.0, 0.0), punto(u1, 0.0), punto(u1, -0.5), punto(u1, 0.5)] + [punto(u, w) for u, w in zip(borde, ws)]
    caras = [[0, 1, 2], [0, 3, 1]]
    medio = dedos // 2 + 4               # el primer punto del borde a la derecha del nervio
    caras.append([2, 1] + list(range(medio, 3, -1)))           # del nervio al borde izquierdo
    caras.append([1, 3] + list(range(4 + dedos, medio - (0 if dedos % 2 else 1), -1)))     # del nervio al borde derecho
    if dedos % 2:
        caras.append([1, medio + 1, medio])                    # con dedos impares, el del centro
    lamina(p, verts, caras, dentro, luz, normal_up=0.4)
    # Dedos: romos, con la punta caída.
    cuelga = 0.09 * alcance
    verts, caras = [], []
    for i in range(dedos):
        centro = (ws[i] + ws[i + 1]) / 2.0
        paso = ws[i + 1] - ws[i]
        largo = 1.0 - 0.08 * abs(centro) - rng.uniform(0.0, 0.2)
        hombro = (borde[i] + borde[i + 1]) / 2.0 + 0.58 * (largo - nace)
        k = len(verts)
        verts += [punto(borde[i], ws[i]), punto(borde[i + 1], ws[i + 1]),
                  punto(hombro, ws[i + 1] - 0.2 * paso, cuelga * 0.45), punto(hombro, ws[i] + 0.2 * paso, cuelga * 0.45),
                  punto(largo, centro * 1.04 + rng.uniform(-0.2, 0.2) * paso, cuelga)]
        caras += [[k, k + 1, k + 2, k + 3], [k + 3, k + 2, k + 4]]
    lamina(p, verts, caras, fuera, luz, normal_up=0.4)


def pino(nombre, semilla, alto, pisos, radio, tronco, ramas=(7, 5), nace=0.42, cono_k=0.8):
    """Pino de `alto` metros con `pisos` faldas de ramas; `radio` es el alcance del piso de abajo y `tronco`
    el radio del tronco en el pie. `ramas` = cuántas lleva cada capa del piso de abajo y del de arriba;
    `nace` = a qué altura (parte de `alto`) nace el piso de abajo: cuanto más alto, más tronco se ve."""
    p = piece(nombre)
    rng = random.Random(semilla)
    vence = (rng.uniform(-0.02, 0.02) * alto, rng.uniform(-0.02, 0.02) * alto)

    def en_tronco(y):
        t = max(0.0, y / alto)
        return Vector((vence[0] * t * t, y, vence[1] * t * t))

    # 1. Tronco: fino y recto, con el pie algo abierto.
    alturas = (-0.2, 0.15, 0.3 * alto, 0.6 * alto, 0.9 * alto)
    tubo(p, [tuple(en_tronco(y)) for y in alturas], [tronco * 1.5, tronco * 1.05, tronco * 0.9, tronco * 0.6, 0.03],
         "CortezaPino", pasos=2, segmentos=7)
    # 2–6. Pisos de ramas. De cada piso solo se ve la franja de fuera (lo demás lo tapa el piso de arriba): un
    # trozo de lomo y los dedos. Arriba el árbol es claro; hacia abajo, cada vez más oscuro.
    y_bajo, y_alto = nace * alto, 0.86 * alto
    for k in range(pisos):
        t = k / (pisos - 1)
        y = y_bajo + (y_alto - y_bajo) * t
        r = (radio * (1.0 - cono_k * t) + 0.04) * rng.uniform(0.95, 1.05)
        cae = 0.5 * r + 0.08
        cuantas = int(round(ramas[0] + (ramas[1] - ramas[0]) * t))
        dedos = 4 if r > 0.75 else 3
        c = en_tronco(y)
        luz = tuple(c - ARRIBA * (cae * 1.1 + 0.3))
        # Interior en sombra: tapa el tronco y lo que se ve entre los dedos del piso de arriba.
        cono(p, tuple(c + ARRIBA * 0.12), 0.04 * r + 0.03, tuple(c - ARRIBA * (cae * 0.7)), 0.62 * r, 7, "PinoSombra",
             fase=rng.uniform(0.0, 1.0))
        ancho = 2.0 * math.pi * 0.8 * r / cuantas * 1.3          # con solape: las ramas de un piso hacen falda
        fase = rng.uniform(0.0, 2.0 * math.pi)
        for capa in (0, 1, 2):
            for i in range(cuantas):
                a = fase + 2.0 * math.pi * (i + (0.0, 0.5, 0.25)[capa] + rng.uniform(-0.16, 0.16)) / cuantas
                d = (math.cos(a), 0.0, math.sin(a))
                sube = rng.uniform(-0.05, 0.05) * r
                if capa == 0:
                    # Ramas de debajo: más largas y más caídas; sus dedos, oscuros, asoman bajo los de arriba.
                    rama_pino(p, c + ARRIBA * (sube - 0.1 * cae), d, r * rng.uniform(0.98, 1.12), cae * rng.uniform(1.12, 1.28), ancho * 1.05,
                              "PinoSombra", "PinoOscuro" if t > 0.3 or rng.random() < 0.5 else "PinoSombra", luz, rng,
                              dedos=dedos, nace=0.68)
                elif capa == 1:
                    lomo = "PinoClaro" if t > 0.7 and rng.random() < 0.7 else "PinoOscuro"
                    clara = rng.random() < (0.2 if t < 0.3 else 0.6 if t < 0.7 else 0.9)
                    rama_pino(p, c + ARRIBA * (sube + 0.04), d, r * rng.uniform(0.82, 0.98), cae * rng.uniform(0.8, 0.94), ancho,
                              lomo, "PinoClaro" if clara else "PinoOscuro", luz, rng, alza=0.05 * r, dedos=dedos, nace=0.7)
                else:
                    # Ramas de encima, más cortas: otra fila de dedos a media falda, que rompe el cono liso.
                    lomo = "PinoClaro" if t > 0.7 and rng.random() < 0.6 else "PinoOscuro"
                    clara = rng.random() < (0.35 if t < 0.3 else 0.7 if t < 0.7 else 0.95)
                    rama_pino(p, c + ARRIBA * (sube + 0.1), d, r * rng.uniform(0.66, 0.8), cae * rng.uniform(0.5, 0.62), ancho * 0.85,
                              lomo, "PinoClaro" if clara else "PinoOscuro", luz, rng, alza=0.08 * r, dedos=3, nace=0.62)
    # 7. Guía: penacho corto de ramas que suben y la punta.
    c = en_tronco(0.9 * alto)
    r = 0.17 * radio + 0.08
    for i in range(5):
        a = 2.0 * math.pi * (i + rng.uniform(-0.2, 0.2)) / 5
        rama_pino(p, c, (math.cos(a), 0.0, math.sin(a)), r, 0.55 * r, 2.0 * math.pi * 0.8 * r / 5 * 1.4, "PinoClaro", "PinoClaro",
                  tuple(c - ARRIBA * 0.5), rng, alza=0.1 * r, dedos=3, nace=0.6)
    cono(p, tuple(en_tronco(alto)), 0.0, tuple(en_tronco(0.83 * alto)), 0.045 * radio + 0.035, 5, "PinoClaro")
    return p


if quiero("Pino_A"):
    # Pequeño y rechoncho, con las ramas casi hasta el suelo.
    pino("Pino_A", 71, 3.0, 5, 0.86, 0.07, ramas=(7, 5), nace=0.36, cono_k=0.78)
if quiero("Pino_B"):
    pino("Pino_B", 72, 4.5, 5, 1.2, 0.1, ramas=(7, 5), nace=0.4)
if quiero("Pino_C"):
    # Alto y esbelto, con un buen tramo de tronco a la vista.
    pino("Pino_C", 73, 6.0, 6, 1.55, 0.13, ramas=(8, 5), nace=0.43, cono_k=0.82)


# ================================================================ Árboles frondosos
#
# Recorte: det-arbol.jpg (220x230+0+0). Rasgos:
#  1. Tronco grueso (cerca de 1 m en el pie), retorcido y algo vencido, con nervios de corteza.
#  2. Raíces que se abren en el pie.
#  3. Horquilla a 3–4 m: tres o cuatro ramas gruesas que suben abiertas, y una rama baja casi tendida.
#  4. Ramas desnudas a la vista entre las matas.
#  5. Copa ancha de matas separadas, como nubes; más ancha que alta.
#  6. Hojas grandes de lóbulos romos.
#  7. Matas de arriba verde amarillas, claras; las de abajo y las del fondo, verde azulado; interior muy oscuro.
#  8. Musgo en el pie y en un lado del tronco.
#
# Es la receta de los arces del jardín (jardin_arboles.py: Esqueleto, raices, nervios, rama_curva y mata) con
# hojas verdes. Las funciones se copian aquí porque aquel kit no se puede importar.


def _contorno(lobulos, senos, peciolo=0.16):
    """Contorno de una hoja simétrica. `lobulos`: [(eje° desde la punta, largo, [(desvío°, factor)…])] del
    ápice (eje 0) y del lado derecho, de arriba abajo; `senos`: radio del seno que sigue a cada lóbulo."""
    def polar(angulo, radio):
        a = math.radians(90.0 - angulo)
        return (radio * math.cos(a), radio * math.sin(a))

    derecha = []
    for k, (eje, largo, puntas) in enumerate(lobulos):
        derecha += [polar(eje + d, largo * f) for (d, f) in puntas if eje > 0 or d >= 0]
        if k + 1 < len(lobulos):
            derecha.append(polar((eje + lobulos[k + 1][0]) / 2.0, senos[k]))
    return [polar(180.0, peciolo)] + list(reversed(derecha)) + [(-x, y) for (x, y) in derecha if abs(x) > 1e-9]


def _triangular(puntos):
    """Triangula un polígono simple (recorte de orejas, eligiendo la oreja menos afilada): n − 2 triángulos."""
    n = len(puntos)
    orden = list(range(n))
    if sum(puntos[i][0] * puntos[(i + 1) % n][1] - puntos[(i + 1) % n][0] * puntos[i][1] for i in range(n)) < 0:
        orden.reverse()

    def cruz(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def calidad(a, b, c):
        lados = [math.dist(a, b), math.dist(b, c), math.dist(c, a)]
        return cruz(a, b, c) / (max(lados) ** 2)

    triangulos = []
    while len(orden) > 3:
        mejor, mejor_q = None, -1.0
        for k in range(len(orden)):
            ia, ib, ic = orden[k - 1], orden[k], orden[(k + 1) % len(orden)]
            a, b, c = puntos[ia], puntos[ib], puntos[ic]
            if cruz(a, b, c) <= 1e-9:
                continue
            dentro = False
            for j in orden:
                if j in (ia, ib, ic):
                    continue
                q = puntos[j]
                if cruz(a, b, q) >= -1e-9 and cruz(b, c, q) >= -1e-9 and cruz(c, a, q) >= -1e-9:
                    dentro = True
                    break
            if not dentro and calidad(a, b, c) > mejor_q:
                mejor, mejor_q = k, calidad(a, b, c)
        if mejor is None:
            break
        triangulos.append((orden[mejor - 1], orden[mejor], orden[(mejor + 1) % len(orden)]))
        orden.pop(mejor)
    if len(orden) == 3:
        triangulos.append(tuple(orden))
    return triangulos


def _forma(lobulos, senos, peciolo=0.16):
    puntos = _contorno(lobulos, senos, peciolo)
    return (puntos, _triangular(puntos))


# Hoja grande de la pintura: mancha de cinco lóbulos gruesos y romos con senos poco hondos. 14 triángulos.
HOJA_ALDEA = _forma([(0, 0.55, [(-23, 0.86), (0, 1.0), (23, 0.86)]),
                     (67, 0.52, [(-21, 0.92), (14, 1.0)]),
                     (131, 0.46, [(-20, 0.92), (14, 1.0)])], [0.31, 0.31], 0.2)
# Hoja de mata baja y de tomatera: tres lóbulos romos. 8 triángulos.
HOJA_MATA = _forma([(0, 0.56, [(-24, 0.86), (0, 1.0), (24, 0.86)]),
                    (84, 0.5, [(-24, 0.92), (18, 1.0)])], [0.3], 0.3)


def hoja_arbol(p, en, normal, punta, tam, mat, forma=HOJA_ALDEA, luz=None, ancho=1.0, pliegue=0.0):
    """Una hoja plana de una cara (los materiales de hoja se dibujan por los dos lados): `en` es su centro,
    `normal` hacia dónde mira y `punta` hacia dónde apunta. `luz` es la normal con la que se ilumina la hoja
    entera (la de la mata, no la de la lámina): cada hoja queda de un tono plano, como en la pintura."""
    normal = Vector(normal).normalized()
    punta = Vector(punta)
    punta = punta - normal * punta.dot(normal)
    punta = punta.normalized() if punta.length > 1e-6 else normal.orthogonal().normalized()
    lado = normal.cross(punta)
    en = Vector(en)
    puntos, triangulos = forma
    # Con el centro muy lejos, detrás de la hoja, todos los vértices llevan la misma normal `luz`.
    centro = tuple(en - Vector(luz).normalized() * 1000.0) if luz is not None else None
    # `pliegue` dobla la hoja por el nervio central: de canto no queda en una raya.
    p.mesh([tuple(en + lado * (u * tam * ancho) + punta * (v * tam) + normal * (pliegue * tam * (abs(u) - 0.2))) for (u, v) in puntos],
           triangulos, mat, normal_center=centro, recalc=False)


def mata_arbol(p, centro, radios, principal, clara, sombra, semilla, hojas=70, tam=0.6, giro=0.0, bajo=-0.35,
               fuera=None, parte_clara=0.36, parte_aleta=0.3, relieve=0.26, forma=HOJA_ALDEA, nucleo=0.6, subdiv=1,
               arriba=0.3, desvio=0.22):
    """Mata de hojas (la `mata` de jardin_arboles.py): elipsoide abollado del color de la sombra, para que
    entre las hojas se vea oscuro, cubierto de hojas grandes. `radios` = semiejes (x, y, z), girada `giro`
    grados. `fuera` = dirección (x, z) desde el eje del árbol: ese lado lleva más hojas que el que mira al
    tronco. `bajo` (−1…1) = hasta dónde bajan las hojas por debajo del ecuador. Hay dos clases de hoja:
    «pétalos», que miran hacia fuera y hacia arriba (se ven de cara desde la cámara), y «aletas», que salen
    en planos verticales y recortan la silueta. Cada hoja lleva una sola normal: tonos planos, claros arriba."""
    rx, ry, rz = radios
    rng = random.Random(semilla * 7919 + 13)
    desfase = Vector((semilla * 7.13, semilla * 3.71, semilla * 1.93))
    frecuencia = 1.6
    p.push(centro[0], centro[1], centro[2], yaw=giro)
    if nucleo > 0:
        elipsoide(p, (0.0, 0.0, 0.0), (rx * nucleo, ry * nucleo, rz * nucleo), sombra, semilla=semilla, relieve=relieve,
                  subdiv=subdiv, frecuencia=frecuencia)
    if SIN_HOJAS:
        p.pop()
        return
    fuera_local = None
    if fuera is not None and (abs(fuera[0]) + abs(fuera[1])) > 1e-6:
        g = math.radians(giro)
        f = Vector((fuera[0], 0.0, fuera[1])).normalized()
        # Inversa del giro de `push`: de coordenadas de la pieza a las de la mata.
        fuera_local = Vector((f.x * math.cos(g) - f.z * math.sin(g), 0.0, f.x * math.sin(g) + f.z * math.cos(g)))
    media = 0.8 if fuera_local is not None else 1.0
    candidatos = max(1, int(round(hojas / media)))
    for i in range(candidatos):
        t = (i + 0.5) / candidatos
        y = 1.0 - t * (1.0 - bajo)
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + semilla * 1.7
        d = Vector((r * math.cos(a), y, r * math.sin(a)))
        if fuera_local is not None:
            peso = min(1.0, 0.58 + 0.42 * max(0.0, d.dot(fuera_local) + 0.4) + 0.5 * max(0.0, d.y - 0.45))
            if rng.random() > peso:
                continue
        k = 1.0 + relieve * noise.noise(d * frecuencia + desfase)
        base = Vector((d.x * rx, d.y * ry, d.z * rz)) * k
        n = Vector((d.x / rx, d.y / ry, d.z / rz)).normalized()
        escala = tam * rng.uniform(0.84, 1.2)
        # Tonos agrupados: el casquete de arriba es claro (con alguna hoja del color base) y la falda, del color base.
        casquete = d.y + rng.uniform(-0.2, 0.2) > 1.0 - 1.35 * parte_clara
        mat = clara if (clara and casquete and rng.random() < 0.82) else principal
        luz = (n * 0.5 + d * 0.5 + ARRIBA * arriba
               + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * desvio).normalized()
        acimut = Vector((n.x, 0.0, n.z))
        if acimut.length < 0.3:
            g = rng.uniform(0.0, 2 * math.pi)
            acimut = Vector((math.cos(g), 0.0, math.sin(g)))
        acimut.normalize()
        if abs(d.y) < 0.5 and rng.random() < parte_aleta:
            # Aleta: la punta sale de la mata (algo caída) en un plano vertical.
            punta = (n + Vector((0.0, -rng.uniform(0.0, 0.45), 0.0))).normalized()
            tangente = punta.cross(ARRIBA)
            tangente = tangente.normalized() if tangente.length > 0.2 else acimut.cross(ARRIBA)
            cara = girar(tangente, punta, rng.uniform(-45.0, 45.0))
            en = base * rng.uniform(0.9, 1.0) + punta * (escala * 0.3)
        else:
            # Pétalo: mira hacia fuera y hacia arriba esté donde esté.
            if d.y > 0.6:
                elevacion = rng.uniform(18.0, 42.0)
            elif d.y > 0.0:
                elevacion = rng.uniform(28.0, 52.0)
            else:
                elevacion = rng.uniform(12.0, 36.0)
            elevacion = math.radians(elevacion)
            hacia = girar(acimut, ARRIBA, rng.uniform(-30.0, 30.0))
            cara = hacia * math.cos(elevacion) + ARRIBA * math.sin(elevacion)
            sube = (ARRIBA - cara * cara.y).normalized()
            # Arriba, las puntas suben; abajo, cuelgan.
            vuelta = rng.uniform(-75.0, 75.0) + (180.0 if rng.random() > 0.5 + 0.9 * d.y else 0.0)
            punta = girar(sube, cara, vuelta)
            en = base * rng.uniform(0.95, 1.1)
        hoja_arbol(p, en, cara, punta, escala, mat, forma=forma, luz=luz, ancho=rng.uniform(0.9, 1.08),
                   pliegue=rng.choice((-1.0, 1.0)) * rng.uniform(0.12, 0.3))
    p.pop()


class Esqueleto:
    """Esqueleto de un árbol para `Piece.skin`: nodos con radio unidos por aristas. El primero es la base."""

    def __init__(self):
        self.pos, self.radio, self.aristas = [], [], []

    def nodo(self, padre, pos, radio):
        self.pos.append(tuple(pos))
        self.radio.append(radio)
        if padre is not None:
            self.aristas.append((padre, len(self.pos) - 1))
        return len(self.pos) - 1

    def cadena(self, padre, puntos, radios):
        """Añade una rama de varios nodos seguidos; devuelve sus índices."""
        indices = []
        for pos, radio in zip(puntos, radios):
            padre = self.nodo(padre, pos, radio)
            indices.append(padre)
        return indices

    def piel(self, p, mat, niveles=1):
        p.skin(self.pos, self.aristas, self.radio, mat, levels=niveles, root=0)


def raices(esqueleto, base, semilla, cuantas=6, radio_tronco=0.6, largo=1.25, grosor=0.2):
    """Raíces que se abren desde la base del tronco: gruesas al nacer, con un codo, y hundidas en la punta."""
    rng = random.Random(semilla * 53 + 7)
    x0, _, z0 = esqueleto.pos[base]
    for i in range(cuantas):
        a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / cuantas + semilla * 0.9
        tramo = largo * rng.uniform(0.5, 1.3)
        g = grosor * rng.uniform(0.85, 1.3)
        giro = rng.uniform(-0.55, 0.55)
        puntos = []
        for (k, y, vuelta) in ((0.3, 0.08 + g * 0.55, 0.15), (0.68, 0.02 + g * 0.2, 0.6), (1.0, -0.14, 1.0)):
            r = radio_tronco + k * tramo
            puntos.append((x0 + r * math.cos(a + giro * vuelta), y, z0 + r * math.sin(a + giro * vuelta)))
        esqueleto.cadena(base, puntos, [g * 1.15, g * 0.7, g * 0.22])


def _eje(cadena, y):
    """Centro y radio del tronco a la altura `y`. `cadena`: [((x, y, z), radio)] de abajo arriba."""
    if y <= cadena[0][0][1]:
        return Vector(cadena[0][0]), cadena[0][1]
    for (a, ra), (b, rb) in zip(cadena, cadena[1:]):
        if y <= b[1]:
            t = (y - a[1]) / max(b[1] - a[1], 1e-6)
            return Vector(a).lerp(Vector(b), t), ra + (rb - ra) * t
    return Vector(cadena[-1][0]), cadena[-1][1]


def nervios(p, cadena, semilla, mat, cuantos=5, desde=0.25, alto=3.2, grosor=0.12, vuelta=0.3, pasos=6):
    """Nervios de corteza: cordones que suben pegados al tronco girando despacio y se funden con él arriba.
    Dan el tronco retorcido de la pintura."""
    rng = random.Random(semilla * 31 + 5)
    for i in range(cuantos):
        angulo = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / cuantos + semilla * 0.9
        sentido = vuelta * rng.uniform(0.6, 1.4)
        tope = alto * rng.uniform(0.75, 1.1)
        g = grosor * rng.uniform(0.8, 1.25)
        puntos, radios = [], []
        for k in range(pasos + 1):
            t = k / pasos
            y = desde + (tope - desde) * t
            centro, radio = _eje(cadena, y)
            a = angulo + sentido * y
            grueso = g * (1.0 - 0.5 * t) * (0.6 if k == 0 else 1.0)
            # La piel alisada queda algo por dentro del radio del esqueleto; los extremos se hunden en el tronco.
            fondo = radio * 0.9 - grueso * (0.35 + (0.7 if k in (0, pasos) else 0.0))
            puntos.append((centro.x + math.cos(a) * fondo, y, centro.z + math.sin(a) * fondo))
            radios.append(grueso)
        p.sweep(puntos, radios, mat, segments=6)


def rama_curva(p, desde, hasta, r0, r1, mat, comba=0.3, segmentos=5, tramos=3):
    """Rama de `desde` a `hasta` que sale con poca pendiente y se levanta al final (con comba negativa, cae)."""
    a, b = Vector(desde), Vector(hasta)
    puntos, radios = [], []
    for k in range(tramos + 1):
        t = k / tramos
        q = a.lerp(b, t)
        q.y -= comba * math.sin(math.pi * t) * (b - a).length * 0.35
        puntos.append(tuple(q))
        radios.append(r0 + (r1 - r0) * t)
    p.sweep(puntos, radios, mat, segments=segmentos)


# Paletas de las matas: (hoja, hoja clara del casquete, interior).
AL_SOL = ("HojaVerdeAldea", "HojaVerdeClaraAldea", "FollajeAldeaSombra")
EN_SOMBRA = ("HojaVerdeOscuraAldea", "HojaVerdeAldea", "FollajeAldeaSombra")


def arbol_frondoso(nombre, semilla, cadena, ramas, matas, raiz, nervio, tam, musgos=(), densidad=1.0, encoge=1.0):
    """Árbol frondoso. `cadena` = [((x, y, z), radio)] del tronco, de abajo arriba; `ramas` = {clave: (de,
    nodo, puntos, radios)}, donde `de` es "T" (tronco) u otra rama ya dada; `matas` = [(centro, semiejes,
    rama, nodo, hojas, al sol o en sombra, parte clara)]; `raiz` = (cuántas, radio del pie, largo, grosor);
    `nervio` = (cuántos, hasta qué altura, grosor, vuelta); `musgos` = musgo en el pie y en el tronco (centro,
    radios): cojín si es más ancho que alto, mancha pegada a la corteza si es más alta; `densidad` y `encoge`
    retocan de una vez las hojas y el tamaño de todas las matas."""
    p = piece(nombre)
    rng = random.Random(semilla)
    e = Esqueleto()
    tronco = e.cadena(None, [c[0] for c in cadena], [c[1] for c in cadena])
    raices(e, tronco[0], semilla, cuantas=raiz[0], radio_tronco=raiz[1], largo=raiz[2], grosor=raiz[3])
    nodos = {"T": tronco}
    for clave, (de, nodo, puntos, radios) in ramas.items():
        nodos[clave] = e.cadena(nodos[de][nodo], puntos, radios)
    e.piel(p, "CortezaAldea")
    nervios(p, cadena, semilla, "CortezaAldea", cuantos=nervio[0], alto=nervio[1], grosor=nervio[2], vuelta=nervio[3])
    hx, _, hz = cadena[-1][0]
    for n, (centro, radios, de, nodo, hojas, paleta, parte) in enumerate(matas):
        c = (centro[0] + rng.uniform(-0.1, 0.1), centro[1] + rng.uniform(-0.08, 0.08), centro[2] + rng.uniform(-0.1, 0.1))
        radios = tuple(r * encoge * rng.uniform(0.95, 1.05) for r in radios)
        rama_curva(p, e.pos[nodos[de][nodo]], (c[0], c[1] - radios[1] * 0.3, c[2]), 0.14, 0.06, "CortezaAldea", comba=0.2)
        lejos = math.hypot(c[0] - hx, c[2] - hz)
        mata_arbol(p, c, radios, paleta[0], paleta[1], paleta[2], semilla * 17 + n, hojas=int(round(hojas * densidad)), tam=tam,
                   giro=-math.degrees(math.atan2(c[2] - hz, c[0] - hx)) + 90.0,
                   fuera=(c[0] - hx, c[2] - hz) if lejos > 1.0 else None, parte_clara=parte)
    for k, (centro, radios) in enumerate(musgos):
        if radios[1] > radios[2]:
            # Mancha de musgo pegada a la corteza, de pie.
            elipsoide(p, centro, radios, "MusgoAldea", semilla=semilla + k, relieve=0.25, subdiv=1, frecuencia=2.4)
        else:
            cojin(p, centro, radios, semilla + k, relieve=0.25, lados=7)
    return p


if quiero("Arbol_Frondoso_A"):
    # El árbol de la esquina noroeste de la pintura: tronco vencido a la derecha, rama maestra larga a la
    # derecha, otra a la izquierda, guía y rama de fondo; una rama baja casi tendida a la izquierda.
    arbol_frondoso(
        "Arbol_Frondoso_A", 5,
        [((0.0, 0.12, 0.0), 0.84), ((0.06, 0.6, 0.0), 0.64), ((0.18, 1.2, 0.03), 0.55), ((0.36, 2.1, 0.08), 0.5),
         ((0.44, 3.0, 0.1), 0.47), ((0.38, 3.7, 0.08), 0.48)],
        {"G": ("T", 5, [(0.25, 4.7, 0.1), (0.1, 5.7, 0.15), (0.2, 6.6, 0.1), (0.15, 7.3, 0.1)], [0.34, 0.26, 0.18, 0.11]),
         "A": ("T", 5, [(1.3, 4.35, -0.1), (2.4, 5.0, -0.2), (3.3, 5.6, -0.25)], [0.32, 0.25, 0.16]),
         "B": ("T", 5, [(-0.6, 4.5, 0.2), (-1.6, 5.2, 0.4), (-2.4, 5.8, 0.5)], [0.3, 0.22, 0.15]),
         "C": ("T", 5, [(0.5, 4.5, 1.0), (0.7, 5.2, 1.9), (0.8, 5.7, 2.6)], [0.28, 0.2, 0.13]),
         "D": ("T", 3, [(-0.7, 2.75, -0.15), (-1.6, 3.15, -0.35), (-2.4, 3.3, -0.45)], [0.2, 0.15, 0.1])},
        [((4.1, 6.1, -0.4), (1.4, 0.85, 1.2), "A", 2, 60, AL_SOL, 0.4),
         ((2.6, 6.5, 0.4), (1.35, 0.85, 1.2), "A", 1, 56, AL_SOL, 0.46),
         ((3.4, 5.1, -1.0), (1.2, 0.75, 1.05), "A", 1, 50, EN_SOMBRA, 0.3),
         ((0.3, 8.0, 0.2), (1.4, 0.9, 1.25), "G", 3, 60, AL_SOL, 0.5),
         ((1.5, 7.4, 0.7), (1.3, 0.85, 1.2), "G", 2, 54, AL_SOL, 0.46),
         ((-1.0, 7.5, 0.3), (1.3, 0.85, 1.15), "G", 2, 54, AL_SOL, 0.42),
         ((-3.2, 6.3, 0.6), (1.4, 0.88, 1.25), "B", 2, 58, EN_SOMBRA, 0.36),
         ((-1.9, 6.4, -0.5), (1.3, 0.85, 1.15), "B", 1, 54, AL_SOL, 0.36),
         ((0.9, 6.5, 3.2), (1.4, 0.9, 1.3), "C", 2, 50, EN_SOMBRA, 0.3),
         ((-1.2, 6.7, 2.0), (1.3, 0.85, 1.2), "C", 1, 46, EN_SOMBRA, 0.3),
         ((-3.2, 3.75, -0.6), (1.2, 0.75, 1.05), "D", 2, 50, EN_SOMBRA, 0.3),
         ((0.4, 6.9, -1.3), (1.2, 0.8, 1.05), "G", 2, 50, AL_SOL, 0.44)],
        (7, 0.6, 1.3, 0.26), (6, 3.6, 0.17, 0.3), 0.9,
        [((-0.62, 0.42, -0.55), (0.36, 0.12, 0.26)), ((0.7, 0.2, -0.7), (0.32, 0.1, 0.26)), ((-0.2, 1.5, -0.5), (0.3, 0.42, 0.1)),
         ((0.72, 2.5, -0.2), (0.12, 0.36, 0.26))], densidad=0.74, encoge=0.94)

if quiero("Arbol_Frondoso_B"):
    # Variante en horquilla baja: el tronco se abre a 2,4 m en dos brazos que suben casi a plomo; copa más
    # alta que ancha, vencida a la izquierda.
    arbol_frondoso(
        "Arbol_Frondoso_B", 9,
        [((0.0, 0.12, 0.0), 0.74), ((-0.05, 0.6, 0.02), 0.57), ((-0.16, 1.2, 0.05), 0.49), ((-0.3, 1.9, 0.05), 0.47),
         ((-0.34, 2.4, 0.04), 0.48)],
        {"I": ("T", 4, [(-1.0, 3.3, 0.1), (-1.5, 4.4, 0.2), (-1.6, 5.4, 0.3), (-1.4, 6.2, 0.3)], [0.34, 0.27, 0.2, 0.13]),
         "D": ("T", 4, [(0.4, 3.4, 0.0), (1.0, 4.5, -0.1), (1.3, 5.5, 0.0), (1.2, 6.3, 0.1)], [0.33, 0.26, 0.19, 0.12]),
         "I2": ("I", 1, [(-2.3, 4.9, -0.2), (-2.9, 5.2, -0.3)], [0.17, 0.11]),
         "D2": ("D", 1, [(1.9, 5.0, -0.3), (2.6, 5.4, -0.4)], [0.17, 0.11]),
         "F": ("D", 0, [(0.6, 4.2, 1.0), (0.6, 5.0, 1.8)], [0.18, 0.12])},
        [((-1.5, 7.1, 0.3), (1.35, 0.9, 1.2), "I", 3, 60, AL_SOL, 0.5),
         ((1.2, 7.2, 0.1), (1.3, 0.88, 1.2), "D", 3, 58, AL_SOL, 0.46),
         ((-0.1, 6.9, 1.0), (1.25, 0.85, 1.15), "D", 2, 50, EN_SOMBRA, 0.34),
         ((-3.3, 5.8, -0.3), (1.3, 0.85, 1.15), "I2", 1, 56, EN_SOMBRA, 0.36),
         ((-2.3, 6.3, 1.0), (1.3, 0.85, 1.2), "I", 2, 50, EN_SOMBRA, 0.3),
         ((3.0, 5.9, -0.5), (1.3, 0.85, 1.15), "D2", 1, 56, AL_SOL, 0.4),
         ((2.2, 6.4, 1.0), (1.3, 0.85, 1.2), "D", 2, 50, EN_SOMBRA, 0.3),
         ((0.6, 5.6, 2.3), (1.3, 0.85, 1.2), "F", 1, 46, EN_SOMBRA, 0.3),
         ((-0.2, 6.0, -1.2), (1.2, 0.8, 1.05), "I", 2, 52, AL_SOL, 0.42),
         ((-2.0, 4.5, -1.0), (1.1, 0.72, 1.0), "I2", 0, 46, EN_SOMBRA, 0.3),
         ((1.9, 4.7, -1.1), (1.1, 0.72, 1.0), "D2", 0, 46, AL_SOL, 0.34)],
        (6, 0.52, 1.15, 0.23), (5, 2.4, 0.15, 0.45), 0.86,
        [((0.55, 0.36, -0.5), (0.32, 0.11, 0.24)), ((-0.6, 0.2, -0.55), (0.28, 0.1, 0.22)), ((-0.42, 1.3, -0.42), (0.26, 0.38, 0.1))],
        densidad=0.74, encoge=0.94)


# ================================================================ Matas, flores y huerto
#
# Láminas de una cara con normales «de bola» (cada macizo se ilumina como un volumen), como en
# jardin_flores.py, de donde vienen `flor`, `faldas`, `tallo` y `mata_planta`.

LANZA = [(0.0, 0.0), (0.17, 0.3), (0.19, 0.58), (0.0, 1.0), (-0.19, 0.58), (-0.17, 0.3)]
OVAL = [(0.0, 0.0), (0.2, 0.2), (0.27, 0.5), (0.0, 1.0), (-0.27, 0.5), (-0.2, 0.2)]
# Hoja menuda de tres puntas (matas bajas, tomatera, hiedra), centrada como las de `_forma`: cuatro triángulos.
_TRES = [(0.0, -0.42), (0.42, -0.12), (0.2, 0.08), (0.0, 0.58), (-0.2, 0.08), (-0.42, -0.12)]
HOJA_TRES = (_TRES, _triangular(_TRES))
# Hoja redonda de los arbustos: una escama roma, que montada sobre sus vecinas hace la mata esponjosa. Cuatro triángulos.
_REDONDA = [(0.0, -0.46), (0.36, -0.22), (0.44, 0.14), (0.0, 0.52), (-0.44, 0.14), (-0.36, -0.22)]
HOJA_REDONDA = (_REDONDA, _triangular(_REDONDA))


def marco(normal, punta=(0.0, 1.0, 0.0)):
    """Base de una lámina: (normal, punta, lado), con lado = normal × punta como en `kit_base.leaf`."""
    n = Vector(normal).normalized()
    t = Vector(punta)
    t = t - n * t.dot(n)
    t = t.normalized() if t.length > 1e-6 else n.orthogonal().normalized()
    return n, t, n.cross(t)


def malla_colores(p, verts, caras, nc=None, nup=0.0):
    """Malla con un material por cara: `caras` es una lista de (índices, material)."""
    por_material = {}
    for indices, mat in caras:
        por_material.setdefault(mat, []).append(indices)
    for mat, lista in por_material.items():
        usados = sorted({i for cara in lista for i in cara})
        nuevo = {viejo: k for k, viejo in enumerate(usados)}
        p.mesh([verts[i] for i in usados], [[nuevo[i] for i in cara] for cara in lista], mat,
               normal_center=nc, normal_up=nup, recalc=False)


def flor(p, centro, normal, radio, mat, mat_centro, petalos=6, giro=0.0, ancho=1.0, copa=0.12, nc=None, nup=0.25,
         rng=None, redonda=False):
    """Margarita: `petalos` pétalos de punta redondeada y un botón en el centro. `normal` es hacia dónde mira;
    `copa` levanta las puntas. Triángulos: 4 por pétalo (5 si `redonda`) + 6."""
    n, t, s = marco(normal)
    c = Vector(centro)
    if nc is None:
        nc = tuple(c - n * (radio * 1.3))
    medio = math.pi / petalos
    borde = []
    for i in range(petalos):
        a = giro + 2.0 * medio * i
        largo = radio * (rng.u(0.86, 1.06) if rng else 1.0)
        k = medio * ancho
        puntos = [(0.30, -medio), (0.72, -0.80 * k)]
        puntos += [(0.97, -0.34 * k), (0.97, 0.34 * k)] if redonda else [(1.0, 0.0)]
        puntos.append((0.72, 0.80 * k))
        for (r, da) in puntos:
            rr = r * (radio if r < 0.5 else largo)
            d = s * math.cos(a + da) + t * math.sin(a + da)
            borde.append(tuple(c + d * rr + n * (copa * radio * r * r)))
    m = len(borde)
    p.mesh([tuple(c - n * (0.02 * radio))] + borde, [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)], mat,
           normal_center=nc, normal_up=nup, recalc=False)
    # Botón: pirámide baja de seis lados.
    aro = []
    for j in range(6):
        a = giro + j * math.pi / 3.0
        aro.append(tuple(c + (s * math.cos(a) + t * math.sin(a)) * (0.21 * radio) + n * (0.03 * radio)))
    p.mesh(aro + [tuple(c + n * (0.11 * radio))], [[6, j, (j + 1) % 6] for j in range(6)], mat_centro,
           normal_center=nc, normal_up=nup, recalc=False)


def hoja_planta(p, centro, normal, punta, tam, mat, contorno=LANZA, nc=None, nup=0.0):
    """Hoja plana pequeña. Los contornos convexos (LANZA, OVAL) van en un solo polígono; los de `_forma`
    (HOJA_MATA), con sus triángulos; TREFOIL y MAPLE, con `kit_base.leaf`."""
    if contorno is MAPLE or contorno is TREFOIL:
        leaf(p, centro, normal, punta, tam, mat, outline=contorno, normal_center=nc, normal_up=nup)
        return
    n, t, s = marco(normal, punta)
    c = Vector(centro)
    if isinstance(contorno, tuple):
        puntos, triangulos = contorno
        p.mesh([tuple(c + s * (u * tam) + t * (v * tam)) for (u, v) in puntos], triangulos, mat, normal_center=nc, normal_up=nup,
               recalc=False)
        return
    p.mesh([tuple(c + s * (u * tam) + t * ((v - 0.45) * tam)) for (u, v) in contorno], [list(range(len(contorno)))], mat,
           normal_center=nc, normal_up=nup, recalc=False)


def hoja_larga(p, base, direccion, largo, ancho, caida, mat, nc=None, nup=0.0, tramos=2):
    """Hoja larga que sale de `base` hacia `direccion` y se arquea hacia abajo (`caida` = cuánto baja la punta,
    en partes del largo). Triángulos: 2 · tramos − 1."""
    b = Vector(base)
    d = Vector(direccion).normalized()
    lado = d.cross(ARRIBA)
    lado = lado.normalized() if lado.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    verts, caras = [], []
    for k in range(tramos):
        s = k / tramos
        centro = b + d * (largo * s) - ARRIBA * (caida * largo * s * s)
        w = ancho * 0.5 * (0.5 + 0.5 * min(1.0, s / 0.4)) * (1.0 if s < 0.55 else 1.0 - 0.5 * (s - 0.55) / 0.45)
        verts += [tuple(centro - lado * w), tuple(centro + lado * w)]
    verts.append(tuple(b + d * largo - ARRIBA * (caida * largo)))
    for k in range(tramos - 1):
        caras.append([2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2])
    caras.append([2 * (tramos - 1), 2 * (tramos - 1) + 1, 2 * tramos])
    p.mesh(verts, caras, mat, normal_center=nc, normal_up=nup, recalc=False)


def tallo(p, a, b, r0, r1, mat="TalloAldea", lados=3):
    """Tallo recto: prisma abierto de `lados` caras (el material de tallo se dibuja por las dos)."""
    a, b = Vector(a), Vector(b)
    eje = (b - a)
    if eje.length < 1e-6:
        return
    eje.normalize()
    u = eje.orthogonal().normalized()
    v = eje.cross(u)
    verts = []
    for (c, r) in ((a, r0), (b, r1)):
        for i in range(lados):
            ang = 2.0 * math.pi * i / lados
            verts.append(tuple(c + (u * math.cos(ang) + v * math.sin(ang)) * r))
    p.mesh(verts, [[i, (i + 1) % lados, lados + (i + 1) % lados, lados + i] for i in range(lados)], mat, smooth=True)


def perfil_espiga(t):
    """Radio relativo de una espiga (t = 0 abajo, 1 en la punta): ancha abajo y afilada arriba."""
    return (0.8 + 0.2 * min(1.0, t / 0.16)) * (1.0 - 0.62 * t ** 1.4)


def faldas(p, abajo, arriba, radio, color, rng, perfil=perfil_espiga, puntas=5, paso=0.062, caida=0.85, valle=0.76,
           nc=None, nup=0.2, bulto=0.12, remate=True):
    """Espiga de flores: pisos de florecillas apilados de `abajo` a `arriba`. Cada piso es una falda en
    estrella de `puntas` pétalos que caen hacia fuera y tapan el arranque del piso de debajo; los pisos van
    girados medio paso. `color(t, rng)` da el material de cada pétalo (t = 0 abajo, 1 arriba).
    Triángulos: 2 · puntas por piso (+ `puntas` del remate)."""
    abajo, arriba = Vector(abajo), Vector(arriba)
    eje = arriba - abajo
    largo = eje.length
    eje = eje / largo
    u = eje.orthogonal().normalized()
    v = eje.cross(u)
    pisos = max(3, int(round(largo / paso)))
    dz = largo / pisos
    giro = rng.u(0.0, 2.0 * math.pi)
    if nc is None:
        nc = tuple(abajo + eje * (largo * 0.25))
    verts, caras = [], []
    for k in range(pisos):
        t = k / (pisos - 1)
        r = radio * perfil(t)
        cima = len(verts)
        verts.append(tuple(abajo + eje * (dz * (k + 0.8))))
        fase = giro + (math.pi / puntas) * (k % 2)
        colores = [color(t + rng.u(-0.06, 0.06), rng) for _ in range(puntas)]
        for i in range(puntas):
            a = fase + 2.0 * math.pi * i / puntas
            for (da, rr, h) in ((-math.pi / puntas, r * valle, 0.14), (0.0, r * rng.u(1.0 - bulto, 1.0 + bulto), rng.u(-0.12, 0.06))):
                d = u * math.cos(a + da) + v * math.sin(a + da)
                verts.append(tuple(abajo + eje * (dz * (k + 0.8 - caida + h)) + d * rr))
        for i in range(puntas):
            valle_i, punta_i = cima + 1 + 2 * i, cima + 2 + 2 * i
            valle_s = cima + 1 + 2 * ((i + 1) % puntas)
            caras.append(([cima, valle_i, punta_i], colores[i]))
            caras.append(([cima, punta_i, valle_s], colores[i]))
    if remate:
        r = radio * perfil(1.0) * 0.62
        base = len(verts)
        for i in range(puntas):
            a = giro + 2.0 * math.pi * i / puntas
            verts.append(tuple(abajo + eje * (largo - dz * 0.3) + (u * math.cos(a) + v * math.sin(a)) * r))
        verts.append(tuple(arriba + eje * (dz * 0.35)))
        mat = color(1.0, rng)
        for i in range(puntas):
            caras.append(([base + puntas, base + i, base + (i + 1) % puntas], mat))
    malla_colores(p, verts, caras, nc=nc, nup=nup)


def mata_planta(p, centro, radio, rng, hojas, tam, mats, nucleo=None, aplastado=0.75, bajo=-0.45, contorno=OVAL, nup=0.3,
                atras=1.0, excluir=None, semilla=0, nucleo_sub=1, nucleo_k=0.8, levante=(8.0, 34.0), giro_max=85.0):
    """Mata de hojas sueltas con varios materiales (la `mata` de jardin_flores.py): núcleo oscuro y `hojas`
    hojas repartidas por una bola achatada (`aplastado` = alto/ancho). `mats` = [(material, peso)] o función
    (normal, rng); `atras` = parte de las hojas del lado norte que se conservan; `excluir(punto)` descarta."""
    c = Vector(centro)
    if nucleo:
        elipsoide(p, tuple(c), (radio * nucleo_k, radio * nucleo_k * aplastado, radio * nucleo_k), nucleo, semilla=semilla,
                  relieve=0.2, subdiv=nucleo_sub, frecuencia=2.0)
    giro0 = rng.u(0.0, 2.0 * math.pi)
    for i in range(hojas):
        t = (i + 0.5) / hojas
        y = 1.0 - t * (1.0 - bajo)
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + giro0
        n = Vector((r * math.cos(a), y, r * math.sin(a)))
        k = rng.u(0.86, 1.1)
        giro, lev, escala, suerte = rng.u(-giro_max, giro_max), rng.u(*levante), rng.u(0.8, 1.25), rng.u()
        mat = mats(n, rng) if callable(mats) else rng.peso(mats)
        if n.z > 0.25 and suerte > atras:
            continue
        en = c + Vector((n.x * radio, n.y * radio * aplastado, n.z * radio)) * k
        if excluir and excluir(en):
            continue
        punta = ABAJO - n * ABAJO.dot(n)
        punta = punta.normalized() if punta.length > 0.15 else Vector((math.cos(a), 0.0, math.sin(a)))
        punta = girar(punta, n, giro)
        lev = math.radians(lev)
        cara = (n * math.cos(lev) - punta * math.sin(lev)).normalized()
        hoja_planta(p, en, cara, punta, tam * escala, mat, contorno, nc=tuple(c), nup=nup)


VERDES = [("MataVerdeAldea", 5), ("TalloAldea", 3), ("MataVerdeClaraAldea", 1)]


def mata_verde(p, radio, alto, rng, semilla, hojas=20, tam=0.2, contorno=OVAL):
    """Mata baja de hojas verdes de la que salen las flores: interior oscuro y hojas apuntadas."""
    mata_planta(p, (0.0, alto * 0.4, 0.0), radio, rng, hojas, tam, VERDES, nucleo="MataSombraAldea", aplastado=alto / radio * 0.6,
                bajo=-0.05, contorno=contorno, semilla=semilla, levante=(15.0, 45.0), giro_max=40.0)


# ---------------------------------------------------------------- arbustos verdes
#
# Sin recorte propio; se comparan con las matas del recorte del risco del este (junto a la escalera) y con las
# del pie del árbol. Rasgos: 1. matas redondeadas de 0,8–1,2 m, hechas de varios bultos; 2. hoja menuda y
# redonda, verde amarilla arriba y verde más oscuro en la falda; 3. interior oscuro entre las hojas; 4. la B, más
# alta y suelta, con los tallos a la vista.

LUCES_MATA = ("MataVerdeAldea", "MataVerdeClaraAldea", "MataSombraAldea")


def arbusto_verde_a():
    p = piece("Arbusto_Verde_A")
    rng = random.Random(81)
    mata_arbol(p, (0.0, 0.38, 0.0), (0.56, 0.4, 0.5), *LUCES_MATA, 81 * 17, hojas=110, tam=0.25, bajo=-0.75, forma=HOJA_REDONDA,
               nucleo=0.86, subdiv=2, parte_aleta=0.1, relieve=0.18, parte_clara=0.3)
    giro = rng.uniform(0.0, 6.28)
    for k in range(4):
        a = giro + 2 * math.pi * k / 4 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.26, 0.36)
        mata_arbol(p, (r * math.cos(a), rng.uniform(0.56, 0.7), r * math.sin(a)), (0.33, 0.27, 0.33), *LUCES_MATA, 81 * 17 + 1 + k,
                   hojas=44, tam=0.23, bajo=-0.25, forma=HOJA_REDONDA, nucleo=0.8, parte_aleta=0.12, relieve=0.15, parte_clara=0.46)
    return p


def arbusto_verde_b():
    p = piece("Arbusto_Verde_B")
    rng = random.Random(83)
    # Tres tallos que se abren desde el pie y llevan cada uno su mata; debajo, otra mata baja.
    for k, (x, z, alto, radio) in enumerate(((-0.22, 0.05, 0.9, 0.31), (0.18, 0.14, 1.08, 0.34), (0.05, -0.2, 0.66, 0.3))):
        tubo(p, [(x * 0.2, -0.05, z * 0.2), (x * 0.5, alto * 0.35, z * 0.5), (x, alto * 0.7, z)], [0.035, 0.03, 0.022], "TalloAldea",
             pasos=2, segmentos=4)
        mata_arbol(p, (x, alto, z), (radio, radio * 0.86, radio), *LUCES_MATA, 83 * 17 + k, hojas=56, tam=0.23, bajo=-0.6,
                   forma=HOJA_REDONDA, nucleo=0.78, parte_aleta=0.16, relieve=0.2, parte_clara=0.44)
    mata_arbol(p, (0.02, 0.28, 0.0), (0.42, 0.28, 0.38), *LUCES_MATA, 83 * 17 + 5, hojas=62, tam=0.24, bajo=-0.5, forma=HOJA_REDONDA,
               nucleo=0.84, parte_aleta=0.1, relieve=0.16, parte_clara=0.22)
    return p


if quiero("Arbusto_Verde_A"):
    arbusto_verde_a()
if quiero("Arbusto_Verde_B"):
    arbusto_verde_b()


# ---------------------------------------------------------------- lavanda
#
# Recorte: det-lavanda.jpg (110x80+20+800). Rasgos:
#  1. Mata de espigas erguidas, las del centro más altas (0,6–0,9 m).
#  2. Cada espiga: florecillas redondas apiladas en pisos, rolliza abajo y en punta arriba.
#  3. Violeta medio, lila claro arriba y a la luz, violeta azulado oscuro abajo.
#  4. Tallo verde a la vista bajo la espiga.
#  5. Hojas verdes largas, de lanza, que suben desde el pie entre las espigas.


def color_lavanda(t, rng):
    if t > 0.75:
        return rng.peso([("FlorVioletaClara", 0.6), ("FlorVioleta", 0.4)])
    if t > 0.35:
        return rng.peso([("FlorVioleta", 0.56), ("FlorVioletaClara", 0.28), ("FlorVioletaOscura", 0.16)])
    return rng.peso([("FlorVioletaOscura", 0.45), ("FlorVioleta", 0.55)])


def lavanda():
    p = piece("Lavanda")
    rng = Azar(211)
    mata_verde(p, 0.34, 0.24, rng, 211, hojas=9, tam=0.22, contorno=LANZA)
    espigas = [(0.02, 0.1, 0.9), (-0.25, 0.16, 0.78), (0.27, 0.12, 0.82), (-0.38, -0.08, 0.62), (0.4, -0.1, 0.66),
               (-0.1, -0.24, 0.7), (0.17, -0.27, 0.58)]
    for (x, z, alto) in espigas:
        r = math.hypot(x, z)
        fuera = Vector((x, 0.0, z)) / r if r > 1e-3 else Vector((0.0, 0.0, 0.0))
        pie = Vector((x * 0.7, 0.0, z * 0.7))
        inclinacion = 0.24 * r / 0.45 + rng.u(-0.03, 0.03)
        eje = (ARRIBA + fuera * inclinacion + Vector((rng.u(-0.04, 0.04), 0.0, rng.u(-0.04, 0.04)))).normalized()
        arranque = pie + eje * (alto * rng.u(0.4, 0.48))
        cima = pie + eje * alto
        tallo(p, pie, arranque + eje * 0.05, 0.02, 0.017)
        faldas(p, arranque, cima, 0.1 + 0.022 * alto, color_lavanda, rng, puntas=6, paso=0.078, valle=0.9, caida=0.9, bulto=0.16)
        # Hojas de lanza que suben desde el pie, a los lados de cada espiga.
        for lado in (-1.0, 1.0):
            a = math.atan2(z, x) + lado * rng.u(0.5, 1.3) if r > 1e-3 else rng.u(0.0, 6.28)
            d = Vector((math.cos(a) * 0.45, 1.0, math.sin(a) * 0.45))
            hoja_larga(p, pie + Vector((math.cos(a), 0.0, math.sin(a))) * 0.04, d, alto * rng.u(0.42, 0.6), 0.09, 0.22,
                       rng.peso([("TalloAldea", 2), ("MataVerdeAldea", 3), ("MataVerdeClaraAldea", 1)]), nc=(0.0, -0.3, 0.0), nup=0.35)
    return p


# ---------------------------------------------------------------- flores blancas
#
# Recorte: el mismo de la lavanda y det-rocas-orilla.jpg. Rasgos: 1. corro bajo (0,35 m) de margaritas
# blancas de cinco o seis pétalos redondeados; 2. botón amarillo anaranjado; 3. miran hacia arriba y hacia
# fuera, cada una a su altura; 4. hojas verdes debajo y tallos finos.


def flores_blancas():
    p = piece("Flores_Blancas")
    rng = Azar(221)
    mata_verde(p, 0.33, 0.17, rng, 221, hojas=16, tam=0.17)
    flores, radio, alto = 8, 0.34, 0.35
    for i in range(flores):
        k = (i + 0.35) / flores
        a = i * 2.39996 + 221
        r = radio * math.sqrt(k)
        x, z = r * math.cos(a), r * math.sin(a)
        tam = rng.u(0.1, 0.13) * (1.08 if i < 2 else 1.0)
        y = alto - tam * 0.35 - 0.1 * k - rng.u(0.0, 0.03)
        fuera = Vector((x, 0.0, z)) / max(r, 1e-3)
        normal = ARRIBA + fuera * (0.25 + 0.95 * k) + Vector((0.0, 0.0, -0.35))
        centro = Vector((x, y, z))
        tallo(p, (x * 0.45, 0.02, z * 0.45), centro - normal.normalized() * 0.01, 0.016, 0.014)
        flor(p, centro, normal, tam, "FlorBlancaAldea", "FlorCentroAldea", petalos=5 if i % 3 == 1 else 6, giro=rng.u(0.0, 6.28),
             copa=rng.u(0.05, 0.22), rng=rng, nup=0.3, redonda=True)
    return p


if quiero("Lavanda"):
    lavanda()
if quiero("Flores_Blancas"):
    flores_blancas()


# ---------------------------------------------------------------- huerto: tomatera y coles
#
# Recorte: det-huerto.jpg (190x110+255+205). Rasgos de la tomatera:
#  1. Tres tutores de palo en trípode, atados arriba; se cruzan y sobresalen por encima de la mata.
#  2. Mata que sube por ellos, bastante más ancha abajo.
#  3. Hojas grandes de tres lóbulos, verde claro arriba y más oscuro abajo.
#  4. Frutos redondos rojos y anaranjados por fuera de la mata, más gordos abajo.
# Rasgos de las coles:
#  1. Tres matas en hilera.
#  2. Hojas grandes, redondeadas y acucharadas, que suben abiertas: las de fuera más tendidas, las de dentro
#     casi de pie.
#  3. Corazón y hojas de dentro, más claros.


def tomatera():
    p = piece("Tomatera")
    rng = Azar(231)
    cruce = Vector((0.0, 1.1, 0.0))
    # 1. Tutores: uno detrás y dos delante, que desde la cámara hacen una A.
    for k in range(3):
        a = math.radians(90.0 + 120.0 * k + rng.u(-8.0, 8.0))
        pie = Vector((0.46 * math.cos(a), -0.06, 0.46 * math.sin(a)))
        punta = cruce + (cruce - pie).normalized() * rng.u(0.16, 0.26)
        p.sweep([tuple(pie), tuple(pie.lerp(punta, 0.5) + Vector((rng.u(-0.01, 0.01), 0.0, rng.u(-0.01, 0.01)))), tuple(punta)],
                [0.026, 0.023, 0.019], "MaderaAldea", segments=4, smooth=False)
    p.lathe([(0.035, -0.035), (0.055, -0.02), (0.055, 0.02), (0.035, 0.035)], "CuerdaAldea", center=tuple(cruce - ARRIBA * 0.02), segments=6,
            cap=False)
    # 2. Mata: núcleo oscuro y hojas que suben en espiral, más anchas y más oscuras abajo.
    elipsoide(p, (0.0, 0.48, 0.0), (0.25, 0.46, 0.25), "MataSombraAldea", semilla=231, relieve=0.2, subdiv=1)
    luz = (0.0, 0.25, 0.0)
    hojas = 46
    for i in range(hojas):
        t = (i + 0.5) / hojas
        a = i * 2.39996 + 0.7
        r = (0.4 - 0.25 * t) * rng.u(0.85, 1.12)
        fuera = Vector((math.cos(a), 0.0, math.sin(a)))
        clara = rng.prob(0.25 + 0.5 * t)
        hoja_planta(p, (r * math.cos(a), 0.08 + 0.96 * t, r * math.sin(a)), fuera + ARRIBA * rng.u(0.35, 0.9),
                    girar(fuera * 0.6 + ABAJO, fuera, rng.u(-50.0, 50.0)), rng.u(0.27, 0.33) * (1.0 - 0.35 * t),
                    "MataVerdeClaraAldea" if clara else "MataVerdeAldea", HOJA_MATA, nc=luz, nup=0.35)
    # 3. Frutos, por fuera de las hojas.
    for i in range(15):
        t = (i + 0.5) / 15
        y = 0.14 + 0.78 * t + rng.u(-0.03, 0.03)
        a = i * 2.39996 * 1.31 + 2.1
        r = (0.45 - 0.27 * t) * rng.u(0.95, 1.08)
        radio = rng.u(0.052, 0.066) * (1.0 - 0.25 * t)
        elipsoide(p, (r * math.cos(a), y, r * math.sin(a)), (radio, radio * 0.9, radio), "TomateNaranja" if i % 4 == 2 else "Tomate", subdiv=1)
    return p


def hoja_col(p, base, acimut, elevacion, largo, ancho, mat, luz, rng, vuelve=0.3):
    """Hoja de col: abanico redondeado y acucharado que sale de `base` hacia `acimut` (radianes), levantada
    `elevacion` grados; el borde de fuera se vuelve hacia atrás. Ocho triángulos."""
    d = Vector((math.cos(acimut), 0.0, math.sin(acimut)))
    lado = Vector((-d.z, 0.0, d.x))
    e = math.radians(elevacion)
    eje = d * math.cos(e) + ARRIBA * math.sin(e)
    dentro = -d * math.sin(e) + ARRIBA * math.cos(e)      # hacia el corazón y arriba: la cara de dentro
    b = Vector(base)
    contorno = [(0.0, 0.0), (0.36, 0.2), (0.5, 0.56), (0.33, 0.9), (0.0, 1.0), (-0.33, 0.9), (-0.5, 0.56), (-0.36, 0.2)]

    def punto(u, v):
        cuchara = 0.3 * abs(u) * ancho - vuelve * largo * max(0.0, v - 0.5) ** 2 * 2.0
        return tuple(b + eje * (v * largo) + lado * (u * ancho) + dentro * cuchara)

    verts = [punto(0.0, 0.5)] + [punto(u * rng.u(0.9, 1.1), v * rng.u(0.95, 1.05)) for (u, v) in contorno]
    n = len(contorno)
    lamina(p, verts, [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], mat, luz, normal_up=0.5)


def coles():
    p = piece("Coles")
    rng = Azar(241)
    for k, x in enumerate((-0.52, 0.0, 0.52)):
        cx, cz = x + rng.u(-0.03, 0.03), rng.u(-0.05, 0.05)
        radio = rng.u(0.25, 0.3)
        luz = (cx, -0.2, cz)
        giro = rng.u(0.0, 6.28)
        # Corona de fuera, abierta; corona media; hojas de dentro, casi de pie alrededor del corazón.
        for (cuantas, elev, largo, ancho, mat, y, vuelve) in ((6, 34.0, 1.0, 1.0, "Col", 0.02, 0.4), (5, 56.0, 0.95, 0.9, "Col", 0.04, 0.3),
                                                             (4, 74.0, 0.85, 0.75, "ColClara", 0.05, 0.12)):
            for i in range(cuantas):
                a = giro + 2.0 * math.pi * (i + rng.u(-0.15, 0.15)) / cuantas + elev
                hoja_col(p, (cx + 0.04 * math.cos(a), y, cz + 0.04 * math.sin(a)), a, elev + rng.u(-6.0, 6.0), radio * largo * rng.u(0.9, 1.1),
                         radio * ancho * 1.15, mat if rng.prob(0.8) else "ColClara", luz, rng, vuelve=vuelve)
        elipsoide(p, (cx, 0.14, cz), (radio * 0.34, radio * 0.5, radio * 0.34), "ColClara", semilla=241 + k, relieve=0.12, subdiv=1)
    return p


if quiero("Tomatera"):
    tomatera()
if quiero("Coles"):
    coles()


# ---------------------------------------------------------------- hiedra de muro
#
# Recorte: det-hiedra.jpg (60x120+690+140): la que cuelga de la cornisa de la torre. Rasgos:
#  1. Nace arriba, en el canto del muro, y monta un poco sobre él.
#  2. Arriba, un manto apretado de hoja menuda que no deja ver la piedra; hacia abajo se deshace en hebras de
#     distinto largo.
#  3. Entre las hebras se ve la piedra.
#  4. Hojas de tres puntas, verde amarillas arriba y a la luz, verde oscuro debajo y en el fondo.
#  5. Abulta más arriba (15–20 cm) que en las puntas, que van pegadas al muro.
#
# El origen está ARRIBA, en el canto del muro: la cara del muro es el plano z = 0 (el muro queda en z > 0) y
# la hiedra cuelga por delante, hacia y negativo.


def hiedra_muro(nombre, semilla, ancho, alto, hebras, manto):
    """`hebras` = [(x, largo en partes del alto)]; `manto` = hojas del manto de arriba."""
    p = piece(nombre)
    rng = Azar(semilla)
    medio = ancho / 2.0

    def hoja_hiedra(x, y, z, tam, clara, colgando=1.0):
        normal = Vector((rng.u(-0.5, 0.5), rng.u(0.15, 0.7), -1.0))
        punta = girar(ABAJO, (0.0, 0.0, 1.0), rng.u(-55.0, 55.0) * colgando)
        hoja_planta(p, (x, y, z), normal, punta, tam, "HiedraAldeaClara" if rng.prob(clara) else "HiedraAldea", HOJA_TRES,
                    nc=(x * 0.6, y - 0.4, 1.2), nup=0.35)

    # 1. Fondo del manto: un paño oscuro pegado al muro, de borde en picos; entre las hojas no se ve la piedra.
    hondo = 0.38 * alto
    verts = [(0.0, -hondo * 0.3, -0.03)]
    picos = 7
    for i in range(picos + 1):
        x = -medio * 0.8 + ancho * 0.8 * i / picos
        verts.append((x + rng.u(-0.03, 0.03), -hondo * ((0.5 if i % 2 else 0.92) + rng.u(-0.08, 0.08)) * (1.0 - 0.4 * abs(x) / medio), -0.03))
    verts += [(medio * 0.74, -0.01, -0.03), (medio * 0.3, 0.02, -0.03), (-medio * 0.35, 0.02, -0.03), (-medio * 0.76, -0.02, -0.03)]
    n = len(verts) - 1
    lamina(p, verts, [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], "HiedraAldea", (0.0, -hondo * 0.5, 1.5), normal_up=0.2)
    # 2. Manto: hojas apretadas, más claras y más salientes cuanto más arriba.
    for i in range(manto):
        t = (i + 0.5) / manto
        y = 0.05 - hondo * t ** 0.8 + rng.u(-0.04, 0.04)
        borde = medio * (1.0 - 0.3 * t) * (0.9 + 0.2 * math.sin(i * 1.7))
        hoja_hiedra(rng.u(-1.0, 1.0) * borde, y, -0.05 - rng.u(0.0, 1.0) * (0.17 * (1.0 - t) + 0.03), rng.u(0.15, 0.2) * (1.0 - 0.2 * t),
                    0.66 - 0.36 * t)
    # Lo que monta sobre el muro: hojas tendidas en el canto.
    cuantas = max(4, int(ancho / 0.14))
    for i in range(cuantas):
        x = -medio + ancho * (i + rng.u(0.1, 0.9)) / cuantas
        hoja_planta(p, (x, 0.035 + rng.u(0.0, 0.04), rng.u(0.0, 0.16)), ARRIBA + Vector((rng.u(-0.3, 0.3), 0.0, rng.u(-0.6, 0.0))),
                    (rng.u(-0.6, 0.6), 0.0, -1.0), rng.u(0.15, 0.2), "HiedraAldeaClara" if rng.prob(0.6) else "HiedraAldea", HOJA_TRES,
                    nc=(x, -0.5, 0.3), nup=0.3)
    # 3. Hebras: sarmientos finos que bajan ondulando, con hojas a los lados, más pequeñas y ralas abajo.
    for k, (x0, parte) in enumerate(hebras):
        largo = alto * parte
        fase = rng.u(0.0, 6.28)
        pasos = max(3, int(largo / 0.4))
        puntos = []
        for j in range(pasos + 1):
            t = j / pasos
            puntos.append((x0 + 0.07 * math.sin(fase + t * largo * 3.2) * (0.3 + t), -0.1 - (largo - 0.1) * t, -0.035 - 0.02 * math.sin(fase + j)))
        linea = tubo(p, puntos, [0.017, 0.016, 0.015], "HiedraAldea", pasos=2, segmentos=3, caps=False)      # nada más fino que 3 cm
        cuantas = int(largo / 0.07)
        for i in range(cuantas):
            t = (i + rng.u(0.0, 0.9)) / cuantas
            if t < 0.12:
                continue
            q = Vector(linea[min(len(linea) - 1, int(t * (len(linea) - 1)))])
            lado = (-1.0 if i % 2 else 1.0) * rng.u(0.03, 0.11) * (1.0 - 0.45 * t)
            hoja_hiedra(q.x + lado, q.y + rng.u(-0.03, 0.03), q.z - rng.u(0.015, 0.06) * (1.0 - 0.5 * t), rng.u(0.13, 0.17) * (1.0 - 0.35 * t),
                        0.36 - 0.22 * t, colgando=0.7)
    return p


if quiero("Hiedra_Muro_A"):
    hiedra_muro("Hiedra_Muro_A", 251, 1.2, 2.5, [(-0.46, 0.82), (-0.24, 1.0), (-0.04, 0.6), (0.14, 0.9), (0.34, 0.7), (0.5, 0.5)], 170)
if quiero("Hiedra_Muro_B"):
    hiedra_muro("Hiedra_Muro_B", 257, 0.8, 1.5, [(-0.28, 0.7), (-0.06, 1.0), (0.12, 0.62), (0.3, 0.85)], 96)

if FANTASMAS:
    # Muros de prueba para ver las hiedras colgadas (no van en el kit).
    for _nombre, _ancho, _alto in (("Hiedra_Muro_A", 1.2, 2.5), ("Hiedra_Muro_B", 0.8, 1.5)):
        if quiero(_nombre):
            _p = piece(_nombre + "_Fantasma")
            _p.push(-(_ancho + 1.2) / 2.0, 0.0, 0.0)
            muro_piedra(_p, _ancho + 1.2, -_alto - 0.4, 0.0, 3, grueso=0.5, desde=-10.0)
            _p.pop()


# ---------------------------------------------------------------- nenúfares
#
# Recortes: det-med-nenufar-so.jpg y det-med-nenufar-e.jpg. Rasgos:
#  1. Cinco hojas redondas, verde amarillas, planas sobre el agua, cada una con su muesca corta.
#  2. Las hojas casi se tocan y dejan un hueco en el centro.
#  3. Un loto en el hueco: pétalos en punta que se abren en estrella, casi blancos por fuera y rosa vivo
#     hacia dentro, con el botón amarillo.


PETALO = [(0.0, 0.0), (0.26, 0.28), (0.30, 0.6), (0.0, 1.0), (-0.30, 0.6), (-0.26, 0.28)]


def nenufares_aldea():
    p = piece("Nenufares_Aldea")
    rng = Azar(261)
    hojas = ((18.0, 0.32, 0.2), (92.0, 0.31, 0.18), (163.0, 0.33, 0.21), (236.0, 0.3, 0.19), (308.0, 0.32, 0.2))
    for k, (grados, lejos, r) in enumerate(hojas):
        a = math.radians(grados + rng.u(-6.0, 6.0))
        x, z = lejos * math.cos(a), lejos * math.sin(a)
        muesca = rng.u(0.0, 2.0 * math.pi)
        a0, a1 = muesca + math.radians(9.0), muesca + 2.0 * math.pi - math.radians(9.0)
        # El abanico nace a medio radio, hacia la muesca: así la muesca es un corte corto, no un quesito.
        verts = [(x + 0.45 * r * math.cos(muesca), 0.014, z + 0.45 * r * math.sin(muesca))]
        n = 12
        for i in range(n + 1):
            b = a0 + (a1 - a0) * i / n
            rr = r * (1.0 + 0.04 * math.sin(3.0 * b + k))
            verts.append((x + rr * math.cos(b), 0.011, z + rr * 0.96 * math.sin(b)))
        lamina(p, verts, [[0, i + 1, i + 2] for i in range(n)], "NenufarAldea", (x, -1.5, z))
    # Loto: corona de fuera abierta y casi blanca, corona de dentro levantada y rosa, y botón.
    cx, cz = 0.02, -0.03
    for (cuantos, grados, tam, mat, fase) in ((8, 64.0, 0.19, "LotoAldeaClaro", 0.0), (6, 38.0, 0.16, "LotoAldea", 0.4),
                                              (4, 15.0, 0.11, "LotoAldea", 0.1)):
        for i in range(cuantos):
            a = 2.0 * math.pi * i / cuantos + fase
            d = Vector((math.cos(a), 0.0, math.sin(a)))
            th = math.radians(grados)
            punta = d * math.sin(th) + ARRIBA * math.cos(th)
            mira = -d * math.cos(th) + ARRIBA * math.sin(th)
            base = Vector((cx, 0.03, cz)) + d * 0.02
            leaf(p, tuple(base + punta * (0.45 * tam)), tuple(mira), tuple(punta), tam, mat, outline=PETALO,
                 normal_center=(cx, -0.25, cz), normal_up=0.3)
    elipsoide(p, (cx, 0.07, cz), 0.03, "FlorCentroAldea", subdiv=1)
    return p


if quiero("Nenufares_Aldea"):
    nenufares_aldea()


# ================================================================ Exportación y vistas


def vistas_por_lote(lote, carpeta, coleccion="SumergidaNaturaleza", fondo=(0.05, 0.30, 0.30)):
    """Saca varias vistas previas en una sola ejecución, con el mismo encuadre y la misma lámina de agua que
    `termina_aldea`. `lote` = "alias>Prefijo1,Prefijo2:vista1,vista2;…" (el alias es opcional)."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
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
    scene.render.resolution_x, scene.render.resolution_y = 1800, 1100
    cam = scene.camera
    if cam is None:
        cam_data = bpy.data.cameras.new("Vista")
        cam_data.type = "ORTHO"
        cam = bpy.data.objects.new("Vista", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam_data = cam.data
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    scene.world.color = fondo
    objetos = bpy.data.collections[coleccion].objects
    material_agua = bpy.data.materials.get("_agua") or bpy.data.materials.new("_agua")
    material_agua.diffuse_color = (0.05, 0.42, 0.42, 0.72)
    for trabajo in [t for t in lote.split(";") if t.strip()]:
        nombres, _, vistas = trabajo.strip().partition(":")
        alias, _, nombres = nombres.rpartition(">")
        only = [n for n in nombres.split(",") if n]
        montadas = [n[:-1] for n in only if n.endswith("=")]
        prefijos = tuple(n.rstrip("=") for n in only)
        visibles = [o for o in objetos if o.name.startswith(prefijos)]
        if not visibles:
            print(f"[lote] ninguna pieza empieza por {prefijos}")
            continue
        for o in objetos:
            o.hide_render = o not in visibles
        con_agua = not all(o.name.startswith("Hiedra") for o in visibles)
        for vista in [v for v in (vistas or "sur").split(",") if v]:
            azimut, elevacion = (math.radians(v) for v in VIEWS[vista])
            cam.rotation_euler = (math.radians(90) - elevacion, 0, math.radians(180) - azimut)
            bpy.context.view_layer.update()
            giro = cam.matrix_world.to_3x3()
            derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
            plano = Vector((derecha.x, derecha.y, 0.0)).normalized()
            cursor, grupos = 0.0, {}
            for o in visibles:
                base = next((n for n in montadas if o.name.startswith(n)), o.name)
                if base not in grupos:
                    miembros = [m for m in visibles if m.name.startswith(base)] if base in montadas else [o]
                    radio = max((max(abs(v.co.x), abs(v.co.y)) for m in miembros for v in m.data.vertices), default=0.5)
                    cursor += radio
                    grupos[base] = plano * cursor
                    cursor += radio + 0.6
                o.location = grupos[base]
            bpy.context.view_layer.update()
            esquinas = [o.matrix_world @ Vector(c) for o in visibles for c in o.bound_box]
            viejo = bpy.data.objects.get("_agua")
            if viejo is not None:
                bpy.data.objects.remove(viejo, do_unlink=True)
            if con_agua:
                xs, ys = [c.x for c in esquinas], [c.y for c in esquinas]
                m = 1.2
                malla = bpy.data.meshes.new("_agua")
                malla.from_pydata([(min(xs) - m, min(ys) - m, 0.0), (max(xs) + m, min(ys) - m, 0.0), (max(xs) + m, max(ys) + m, 0.0),
                                   (min(xs) - m, max(ys) + m, 0.0)], [], [(0, 1, 2, 3)])
                malla.materials.append(material_agua)
                scene.collection.objects.link(bpy.data.objects.new("_agua", malla))
                esquinas = [Vector((c.x, c.y, max(c.z, -0.25))) for c in esquinas]
            centro = sum(esquinas, Vector()) / max(len(esquinas), 1)
            us = [(c - centro).dot(derecha) for c in esquinas]
            vs = [(c - centro).dot(arriba) for c in esquinas]
            cam.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 150
            cam_data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * 1800 / 1100, 0.5) * 1.1
            cam_data.clip_end = 500
            ruta = os.path.join(carpeta, f"{(alias or prefijos[0]).lower()}_{vista}.png")
            scene.render.filepath = ruta
            bpy.ops.render.render(write_still=True)
            print(f"[lote] {ruta}")


for _p in pieces:
    orientar(_p)

# Las hiedras cuelgan por debajo de su origen: su vista previa va sin lámina de agua.
_solo_hiedra = len(argv) > 3 and argv[3] not in ("", "-") and all(n.startswith("Hiedra") for n in argv[3].split(",") if n)
termina_aldea(collection_name="SumergidaNaturaleza", view="sur", agua=not _solo_hiedra)

_lote = os.environ.get("SUMERGIDA_LOTE", "")
if _lote:
    _carpeta = os.environ.get("SUMERGIDA_VISTAS") or (
        os.path.dirname(os.path.abspath(argv[2])) if len(argv) > 2 and argv[2] not in ("", "-")
        else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "AldeaSumergida", "vistas"))
    vistas_por_lote(_lote, os.path.abspath(_carpeta))
