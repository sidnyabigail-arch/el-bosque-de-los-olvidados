"""Kit «invernadero» del Jardín del Último Atardecer (El bosque de los olvidados).

El invernadero victoriano de la esquina noroeste del concepto (recorte en
Art/JardinUltimo/referencia/det-invernadero.jpg; plano y catálogo en Art/JardinUltimo/PLANO-JARDIN.md, §4.3).

    ~/blender/blender --background --factory-startup --python Art/scripts/jardin_invernadero.py -- \
        Art/JardinUltimo/invernadero_v1.blend Art/JardinUltimo/fbx/Jardin_Invernadero.fbx \
        Art/JardinUltimo/vistas/invernadero_iso.png Invernadero= iso

Piezas (todas con el frente hacia −z):
- `Invernadero`: zócalo de sillares, armazón de madera rojiza (pies derechos, arcadas, durmientes, costillas de
  las bóvedas, cerchas, cumbrera con crestería y remates torneados), puerta doble con arco y rosetón.
  Origen en el suelo, en el centro de la fachada; el edificio ocupa x ±1,975 y z de 0 a 6,7.
- `Invernadero_Cristal`: los vidrios, láminas de una cara que miran hacia fuera (material `Vidrio`).
- `Invernadero_Interior`: suelo, bancales, plantas y farolillos que se ven a través del vidrio. Mismo origen.
- `Invernadero_Cristal_Grande`: el cristal que flota dentro. Origen en su centro; va en ANCLA_CRISTAL.
- `Invernadero_Escalera`: cinco peldaños de 0,12 × 0,26 con muretes. Origen en el centro del borde del primer
  peldaño; sube hacia +z y su cabeza llega al umbral (va en ANCLA_ESCALERA).

Vistas: «iso» (desde el suroeste) es casi la del juego; este archivo añade «juego» (el edificio gira 40° y la
cámara mira al norte), «concepto» (más rasante, como el recorte), «oeste» y «frente». Con el prefijo
`Invernadero=` la vista sale montada, con el cristal y la escalera en su sitio. El vidrio sale opaco en la
vista previa; en Unity es transparente y deja ver el interior.

Lectura del concepto: nave central alta con tejado de vidrio a dos aguas (cabios finos, una correa gruesa a
media altura y cumbrera con remates), dos naves laterales con cubierta de cuarto de bóveda sobre una arcada
de ventanales con arco rebajado, y una fachada con hastial, rosetón en forma de flor y puerta doble con arco.
Los maderos principales son gruesos (14–20 cm) y los junquillos del vidrio, finos (4–5 cm): ese contraste es
lo que más se reconoce de la pintura.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_base import *  # noqa: E402,F401

MATERIALS.update({
    # Vidriera del rosetón: vidrio melocotón que brilla (una cara; emisión parecida a la de `Ventana`).
    "Vidriera": (1.0, 0.64, 0.4),
})

# Vistas propias: «juego» = como queda en el jardín (el edificio gira 40° y la cámara mira al norte);
# «concepto» = más rasante, parecida a la del recorte de referencia.
VIEWS.update({"juego": (40, 35), "concepto": (38, 22), "oeste": (90, 25), "frente": (0, 12)})

MARCO, PUERTA, HIERRO, REMATE = "MarcoInvernadero", "PuertaInvernadero", "Hierro", "Laton"

# ---------------------------------------------------------------- medidas (catálogo §4.3)

ANCHO, FONDO = 3.95, 6.7       # planta del zócalo
SUELO = 0.6                     # alto del zócalo = suelo interior = umbral de la puerta
XZ = ANCHO / 2                  # borde del zócalo
XG = 1.87                       # plano del vidrio de los muros laterales (eje de sus pies derechos)
ZF = 0.11                       # plano del vidrio de la fachada
ZT = FONDO - 0.11               # plano del vidrio del testero trasero
# Eje de los pies derechos de la nave central: nave de 1,9 m (catálogo). INVERNADERO_NAVE=2.4 en el entorno
# prueba otra anchura (el hastial se abre y las naves laterales se estrechan) sin tocar este archivo.
XN = float(os.environ.get("INVERNADERO_NAVE", "1.9")) / 2
Y_SOL = 0.63                    # cara de arriba de la solera de madera que corona el zócalo
Y_TRAV = 1.06                   # travesaño de los ventanales
Y_ARR = 1.49                    # arranque de los arcos de los ventanales
Y_CLAVE = 1.85                  # eje del arco en la clave
Y_DUR = 2.0                     # eje de la viga durmiente de las naves laterales (1,90–2,10)
Y_ALERO = 3.0                   # eje de la viga del alero de la nave central
TRAMOS = 5                      # tramos de la arcada lateral
PASO = (ZT - ZF) / TRAMOS       # 1,296 m
LUCES = 3                       # vidrios por tramo (junquillos cada 0,43 m)

# Faldón del tejado en el corte transversal (|x|, y): línea del vidrio del alero a la cumbrera. Los maderos
# gruesos sobresalen 6 cm de esa línea, así que el hastial acaba a 4,43 m.
PE = (XN + 0.07, 3.06)
PR = (0.07, 4.25)
PENDIENTE = (PR[1] - PE[1]) / (PE[0] - PR[0])
# Cuarto de bóveda de las naves laterales: cuarto de elipse del durmiente al alero.
BC = (XN + 0.04, 2.10)
BA, BB = XG - BC[0], 0.86

# Puntos de anclaje en coordenadas del invernadero (también van en el informe del kit).
ANCLA_CRISTAL = (0.0, 2.6, 2.05)        # centro del cristal grande
ANCLA_ESCALERA = (0.0, 0.0, -1.3)       # origen de `Invernadero_Escalera`


# ---------------------------------------------------------------- ayudas de modelado


def orienta(verts, cara, fuera):
    """Orden de los vértices de `cara` para que su normal mire hacia `fuera`.
    `U` refleja las coordenadas (Unity es zurdo), así que la normal de Blender sale al revés que la calculada
    aquí con la regla de la mano derecha."""
    nx = ny = nz = 0.0
    for i in range(len(cara)):
        ax, ay, az = verts[cara[i]]
        bx, by, bz = verts[cara[(i + 1) % len(cara)]]
        nx += (ay - by) * (az + bz)
        ny += (az - bz) * (ax + bx)
        nz += (ax - bx) * (ay + by)
    return list(cara) if nx * fuera[0] + ny * fuera[1] + nz * fuera[2] < 0 else list(reversed(cara))


def perfil(p, puntos, normales, ancho, fondo, mat, sale=None, tapas="", liso=False, cerrado=False):
    """Madero de sección rectangular a lo largo de `puntos` (recto con dos puntos, curvo con más).

    normales: hacia dónde mira su cara exterior (un vector, o uno por punto en las costillas curvas).
    ancho: de lado a lado; fondo: en la dirección de la normal. sale: cuánto sobresale la cara exterior de
    la línea de puntos (por defecto, la mitad del fondo). tapas: "i", "f" o "if" cierran el inicio o el final;
    sin tapas son 8 triángulos por tramo (los extremos mueren dentro de otro madero). `liso` suaviza las
    caras a lo largo de la curva y deja vivas las aristas."""
    pts = [Vector(q) for q in puntos]
    n = len(pts)
    if sale is None:
        sale = fondo / 2.0
    una = not isinstance(normales, list)
    anillos, tangentes = [], []
    for i in range(n):
        if cerrado:
            a, b = pts[(i - 1) % n], pts[(i + 1) % n]
        else:
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        t = (b - a).normalized()
        nn = Vector(normales if una else normales[i])
        nn = (nn - t * nn.dot(t)).normalized()
        w = t.cross(nn)
        c = pts[i]
        tangentes.append(t)
        anillos.append((c + w * (ancho / 2) + nn * sale, c - w * (ancho / 2) + nn * sale,
                        c - w * (ancho / 2) + nn * (sale - fondo), c + w * (ancho / 2) + nn * (sale - fondo),
                        c + nn * (sale - fondo / 2)))
    tramos = n if cerrado else n - 1
    for k in range(4):
        verts, faces = [], []
        for i in range(n):
            verts += [tuple(anillos[i][k]), tuple(anillos[i][(k + 1) % 4])]
        for i in range(tramos):
            j = (i + 1) % n
            cara = [2 * i, 2 * i + 1, 2 * j + 1, 2 * j]
            centro = sum((Vector(verts[v]) for v in cara), Vector()) / 4
            faces.append(orienta(verts, cara, centro - (anillos[i][4] + anillos[j][4]) / 2))
        p.mesh(verts, faces, mat, smooth=liso, recalc=False)
    for marca, i, signo in (("i", 0, -1.0), ("f", n - 1, 1.0)):
        if marca in tapas:
            verts = [tuple(q) for q in anillos[i][:4]]
            p.mesh(verts, [orienta(verts, [0, 1, 2, 3], tangentes[i] * signo)], mat, recalc=False)


def lamina(p, esquinas, fuera, mat="Vidrio", semilla=None, giro=0.006, doble=False):
    """Lámina plana de una cara que mira hacia `fuera`. Con `semilla`, los vidrios de cuatro esquinas se
    inclinan unos milímetros, como los de un invernadero viejo: cada uno coge el brillo a su manera."""
    pts = [Vector(q) for q in esquinas]
    f = Vector(fuera).normalized()
    if semilla is not None and len(pts) == 4:
        a = (rand(semilla, 1) - 0.5) * 2 * giro
        b = (rand(semilla, 2) - 0.5) * 2 * giro
        pts = [q + f * d for q, d in zip(pts, (a + b, a - b, -a - b, -a + b))]
    verts = [tuple(q) for q in pts]
    p.mesh(verts, [orienta(verts, list(range(len(verts))), f)], mat, recalc=False, double=doble)


def abanico(p, centro, contorno, fuera, mat, cerrado=True):
    """Polígono cualquiera (también cóncavo, si se ve entero desde `centro`) en triángulos desde `centro`."""
    verts = [tuple(centro)] + [tuple(q) for q in contorno]
    n = len(contorno)
    faces = [orienta(verts, [0, 1 + i, 1 + (i + 1) % n], fuera) for i in range(n if cerrado else n - 1)]
    p.mesh(verts, faces, mat, recalc=False)


class Muro:
    """Plano vertical de un muro: `s` a lo largo, `y` arriba y `d` hacia fuera desde el plano del vidrio."""

    def __init__(self, origen, direccion, fuera):
        self.o = Vector((origen[0], 0.0, origen[1]))
        self.u = Vector((direccion[0], 0.0, direccion[1])).normalized()
        self.n = Vector((fuera[0], 0.0, fuera[1])).normalized()

    def pt(self, s, y, d=0.0):
        return self.o + self.u * s + self.n * d + Vector((0.0, y, 0.0))

    def barra(self, p, a, b, ancho, fondo, mat, sale=None, tapas=""):
        perfil(p, [self.pt(*a), self.pt(*b)], self.n, ancho, fondo, mat, sale=sale, tapas=tapas)

    def arco(self, p, centro, radio, a0, a1, pasos, ancho, fondo, mat, sale=None, tapas="", cerrado=False):
        """Arco de madera en el plano del muro; ángulos en grados desde +s hacia arriba."""
        pts = []
        for i in range(pasos if cerrado else pasos + 1):
            a = math.radians(a0 + (a1 - a0) * i / pasos)
            pts.append(self.pt(centro[0] + radio * math.cos(a), centro[1] + radio * math.sin(a)))
        perfil(p, pts, self.n, ancho, fondo, mat, sale=sale, tapas=tapas, liso=True, cerrado=cerrado)

    def caja(self, p, s0, s1, y0, y1, d0, d1, mat):
        p.hull([tuple(self.pt(s, y, d)) for s in (s0, s1) for y in (y0, y1) for d in (d0, d1)], mat)

    def prisma(self, p, contorno, d0, d1, mat):
        """Contorno convexo (s, y) con grosor de d0 a d1."""
        p.hull([tuple(self.pt(s, y, d)) for (s, y) in contorno for d in (d0, d1)], mat)

    def placa(self, p, contorno, d, mat, doble=False, semilla=None):
        """Polígono plano convexo paralelo al muro, a `d` del plano del vidrio, mirando hacia fuera."""
        lamina(p, [self.pt(s, y, d) for (s, y) in contorno], self.n, mat, semilla=semilla, doble=doble)


def faldon(lado, t, z):
    """Punto del faldón del tejado (lado −1 oeste, +1 este): t = 0 en el alero y 1 en la cumbrera."""
    return Vector((lado * (PE[0] + (PR[0] - PE[0]) * t), PE[1] + (PR[1] - PE[1]) * t, z))


def faldon_n(lado):
    return Vector((lado * (PR[1] - PE[1]), PE[0] - PR[0], 0.0)).normalized()


def faldon_y(x, sale=0.0):
    """Altura de la línea del faldón (desplazada `sale` hacia fuera) en |x|."""
    n = faldon_n(1)
    return PE[1] + sale * n.y + (PE[0] + sale * n.x - abs(x)) * PENDIENTE


def boveda(lado, fi, z):
    """Punto del cuarto de bóveda: fi = 0 en el durmiente y 90° en el alero."""
    return Vector((lado * (BC[0] + BA * math.cos(fi)), BC[1] + BB * math.sin(fi), z))


def boveda_n(lado, fi):
    return Vector((lado * math.cos(fi) / BA, math.sin(fi) / BB, 0.0)).normalized()


def boveda_y(x):
    """Altura del vidrio de la bóveda en |x| (entre el alero y el muro lateral)."""
    k = min(1.0, max(0.0, (abs(x) - BC[0]) / BA))
    return BC[1] + BB * math.sqrt(1.0 - k * k)


def remate(p, base, alto=0.36, lados=6, mat=REMATE):
    """Remate torneado: collarín, bulbo y punta de lanza."""
    k = alto / 0.36
    torno = [(0.05, 0.0), (0.05, 0.035), (0.026, 0.07), (0.07, 0.145), (0.068, 0.19), (0.022, 0.265), (0.036, 0.295),
             (0.0, 0.36)]
    p.lathe([(r * k, h * k) for r, h in torno], mat, center=tuple(base), segments=lados)


def mata_musgo(p, centro, radio, semilla, alto=0.05):
    """Almohadilla de musgo sobre un madero o una albardilla."""
    x, y, z = centro
    pts = []
    for i in range(6):
        a = i * math.pi / 3 + rand(semilla, i)
        r = radio * (0.7 + 0.5 * rand(semilla + 1, i))
        pts.append((x + r * math.cos(a) * 1.5, y, z + r * math.sin(a)))
    for i in range(3):
        a = i * 2.1 + rand(semilla + 2, i) * 2
        pts.append((x + radio * 0.4 * math.cos(a), y + alto * (0.7 + 0.6 * rand(semilla + 3, i)), z + radio * 0.3 * math.sin(a)))
    p.hull(pts, "Musgo")


# ================================================================ Invernadero (zócalo y armazón)

e = piece("Invernadero")
ZS = [ZF + k * PASO for k in range(TRAMOS + 1)]          # ejes de los pórticos
FACHADA = Muro((0.0, ZF), (1.0, 0.0), (0.0, -1.0))
TRASERO = Muro((0.0, ZT), (1.0, 0.0), (0.0, 1.0))
PH = 0.52                                                # semiancho del hueco de la puerta
PY = SUELO + 1.22                                        # arranque del arco de la puerta
R_ROS = 0.52                                             # radio exterior del aro del rosetón
ROSETON = (0.0, 2.57 + R_ROS)                            # su centro en la fachada (x, y): descansa en el travesaño

# ---- zócalo de sillares: hilada de base, cuerpo remetido con machones bajo cada pórtico y albardilla
e.box(-XZ, XZ, 0.0, 0.14, 0.0, FONDO, "PiedraJardin")
e.box(-XZ + 0.035, XZ - 0.035, 0.14, 0.5, 0.035, FONDO - 0.035, "PiedraJardin")
e.box(-XZ, XZ, 0.5, 0.56, 0.0, FONDO, "PiedraClara")
for lado in (-1, 1):
    for k, z in enumerate(ZS):
        z0, z1 = max(z - 0.17, 0.0), min(z + 0.17, FONDO)
        e.box(lado * (XZ - 0.2), lado * XZ, 0.14, 0.5, z0, z1, "PiedraJardin")
for z0, z1 in ((0.0, 0.2), (FONDO - 0.2, FONDO)):
    for x in (-XN, XN):
        e.box(x - 0.17, x + 0.17, 0.14, 0.5, z0, z1, "PiedraJardin")

# ---- solera de madera sobre el zócalo (interrumpida en la puerta) y umbral de piedra
for lado in (-1, 1):
    e.box(lado * (XG - 0.095), lado * (XG + 0.095), 0.56, Y_SOL, 0.015, FONDO - 0.015, MARCO)
    e.box(lado * (PH + 0.14), lado * (XG + 0.095), 0.56, Y_SOL, 0.015, ZF + 0.095, MARCO)
e.box(-XG - 0.095, XG + 0.095, 0.56, Y_SOL, ZT - 0.095, FONDO - 0.015, MARCO)
e.box(-PH - 0.14, PH + 0.14, 0.56, SUELO, 0.0, ZF + 0.09, "PiedraClara")

# ---- pies derechos de las cuatro esquinas, con su dado y su remate
for lado in (-1, 1):
    for z in (ZF, ZT):
        e.box(lado * (XG - 0.08), lado * (XG + 0.08), Y_SOL, Y_DUR - 0.1, z - 0.08, z + 0.08, MARCO)
        e.box(lado * (XG - 0.13), lado * (XG + 0.13), Y_DUR + 0.1, Y_DUR + 0.19, z - 0.13, z + 0.13, MARCO)
        remate(e, (lado * XG, Y_DUR + 0.19, z), alto=0.32)


def muro_lateral(lado):
    """Arcada de un costado: pies derechos, arcos rebajados, parteluces, travesaños y durmiente."""
    m = Muro((lado * XG, 0.0), (0.0, 1.0), (lado, 0.0))
    for k, z in enumerate(ZS):
        if 0 < k < TRAMOS:
            m.barra(e, (z, Y_SOL), (z, Y_DUR - 0.1), 0.14, 0.16, MARCO)
        # Capitel en el arranque de los arcos (en las esquinas abraza el pie derecho).
        m.caja(e, z - 0.1, z + 0.1, Y_ARR - 0.035, Y_ARR + 0.03, -0.09, 0.1, MARCO)
    cuerda, flecha = PASO / 2 - 0.05, Y_CLAVE - Y_ARR
    radio = (cuerda * cuerda + flecha * flecha) / (2 * flecha)
    medio = math.degrees(math.asin(cuerda / radio))
    for k in range(TRAMOS):
        z0, z1 = ZS[k], ZS[k + 1]
        zc = (z0 + z1) / 2
        m.arco(e, (zc, Y_CLAVE - radio), radio, 90 - medio, 90 + medio, 6, 0.07, 0.1, MARCO)
        for i in range(1, LUCES):
            s = z0 + PASO * i / LUCES
            tope = Y_CLAVE - radio + math.sqrt(radio * radio - (s - zc) ** 2)
            m.barra(e, (s, Y_SOL), (s, tope), 0.045, 0.06, MARCO)
        m.barra(e, (z0 + 0.06, Y_TRAV), (z1 - 0.06, Y_TRAV), 0.04, 0.05, MARCO, sale=0.022)
        m.barra(e, (z0 + 0.06, Y_ARR), (z1 - 0.06, Y_ARR), 0.04, 0.05, MARCO, sale=0.022)
    # Viga durmiente: el madero grueso con musgo sobre el que arranca la bóveda.
    m.caja(e, 0.01, FONDO - 0.01, Y_DUR - 0.11, Y_DUR + 0.11, -0.1, 0.1, MARCO)


def cubierta(lado):
    """Cuarto de bóveda de la nave lateral, viga del alero y faldón de la nave central de un costado."""
    # Costillas: gruesas en cada pórtico (más las dos de los testeros) y junquillos curvos entre ellas.
    for j in range(TRAMOS * LUCES + 1):
        z = ZF + j * PASO / LUCES
        if j in (0, TRAMOS * LUCES):
            ancho, fondo, pasos = 0.16, 0.14, 9
        elif j % LUCES == 0:
            ancho, fondo, pasos = 0.11, 0.13, 8
        else:
            ancho, fondo, pasos = 0.04, 0.05, 6
        fis = [math.radians(90.0 * i / pasos) for i in range(pasos + 1)]
        perfil(e, [boveda(lado, fi, z) for fi in fis], [boveda_n(lado, fi) for fi in fis], ancho, fondo, MARCO, liso=True)
    for grados in (30.0, 60.0):
        fi = math.radians(grados)
        perfil(e, [boveda(lado, fi, ZF), boveda(lado, fi, ZT)], boveda_n(lado, fi), 0.04, 0.05, MARCO, sale=0.022)
    # Viga del alero de la nave central.
    e.box(lado * (XN - 0.1), lado * (XN + 0.1), Y_ALERO - 0.1, Y_ALERO + 0.1, 0.01, FONDO - 0.01, MARCO)
    # Faldón: cabios gruesos cada dos tramos, medianos en los demás pórticos, junquillos, correa gruesa a
    # media altura y un junquillo horizontal debajo. En cada pórtico, un nudo sobre el alero y la correa.
    n = faldon_n(lado)
    for j in range(1, TRAMOS * LUCES):
        z = ZF + j * PASO / LUCES
        if j % (2 * LUCES) == 0:
            perfil(e, [faldon(lado, -0.02, z), faldon(lado, 1.0, z)], n, 0.13, 0.15, MARCO, sale=0.065)
            perfil(e, [faldon(lado, 0.5, z - 0.11), faldon(lado, 0.5, z + 0.11)], n, 0.2, 0.18, MARCO, sale=0.095, tapas="if")
        elif j % LUCES == 0:
            perfil(e, [faldon(lado, 0.0, z), faldon(lado, 1.0, z)], n, 0.07, 0.09, MARCO, sale=0.045)
        else:
            perfil(e, [faldon(lado, 0.0, z), faldon(lado, 1.0, z)], n, 0.04, 0.06, MARCO, sale=0.03)
        if j % LUCES == 0:
            e.box(lado * (XN - 0.125), lado * (XN + 0.125), Y_ALERO - 0.125, Y_ALERO + 0.125, z - 0.1, z + 0.1, MARCO)
    perfil(e, [faldon(lado, 0.5, ZF), faldon(lado, 0.5, ZT)], n, 0.14, 0.14, MARCO, sale=0.075)
    perfil(e, [faldon(lado, 0.25, ZF), faldon(lado, 0.25, ZT)], n, 0.04, 0.05, MARCO, sale=0.022)


def hoja_puerta(m, sg):
    """Una hoja de la puerta: plafón de madera abajo, cuarterones de vidrio encendido y luz en arco arriba."""
    cara = 0.03                                  # frente de largueros y peinazos (a 8 cm del frente del cerco)
    # Plafón y vidrios (láminas de dos caras: la puerta también da sombra).
    m.placa(e, [(0.0, SUELO), (sg * PH, SUELO), (sg * PH, SUELO + 0.6), (0.0, SUELO + 0.6)], 0.0, PUERTA, doble=True)
    arco = [(sg * PH * math.cos(math.radians(a)), PY + PH * math.sin(math.radians(a))) for a in range(0, 91, 15)]
    m.placa(e, [(0.0, SUELO + 0.6), (sg * PH, SUELO + 0.6)] + arco, 0.005, "Ventana", doble=True)
    # Largueros: el de fuera sigue el arco; el del centro sube hasta la clave.
    m.barra(e, (sg * (PH - 0.035), SUELO), (sg * (PH - 0.035), PY), 0.07, 0.045, PUERTA, sale=cara)
    a0, a1 = (0, 84) if sg > 0 else (180, 96)
    m.arco(e, (0.0, PY), PH - 0.035, a0, a1, 6, 0.07, 0.045, PUERTA, sale=cara)
    m.barra(e, (sg * 0.032, SUELO), (sg * 0.032, PY + PH - 0.02), 0.06, 0.05, PUERTA, sale=cara + 0.005)
    # Peinazos: zócalo, cerradura y arranque del arco.
    for y, alto in ((SUELO + 0.055, 0.11), (SUELO + 0.6, 0.11), (PY, 0.05)):
        m.barra(e, (sg * 0.06, y), (sg * (PH - 0.07), y), alto, 0.04, PUERTA, sale=cara - 0.003)
    # Cuarterones: un junquillo vertical hasta el arco y otro horizontal.
    sc = sg * (0.06 + PH - 0.07) / 2
    m.barra(e, (sc, SUELO + 0.65), (sc, PY + math.sqrt((PH - 0.07) ** 2 - sc * sc)), 0.03, 0.035, PUERTA, sale=cara - 0.006)
    ym = (SUELO + 0.655 + PY - 0.025) / 2
    m.barra(e, (sg * 0.06, ym), (sg * (PH - 0.07), ym), 0.03, 0.035, PUERTA, sale=cara - 0.008)
    # Tracería de la luz en arco: un tirante curvo desde el junquillo hacia el larguero central.
    m.arco(e, (sc + sg * 0.22, PY + 0.02), 0.22, 180 if sg > 0 else 0, 90, 3, 0.03, 0.035, PUERTA, sale=cara - 0.008)
    # Plafón en relieve y pomo.
    m.caja(e, sg * 0.105, sg * (PH - 0.115), SUELO + 0.15, SUELO + 0.5, -0.004, 0.018, PUERTA)
    e.frustum(tuple(m.pt(sg * 0.085, SUELO + 0.6, cara)), tuple(m.n), 0.032, 0.022, 0.045, 6, "Oro")


def puerta(m):
    """Puerta doble con arco de medio punto: cerco de dos escalones, impostas y plintos de piedra."""
    fuera, dentro = PH + 0.085, PH + 0.005        # ejes del cerco exterior (13 cm) y del escalón interior
    for sg in (-1, 1):
        m.barra(e, (sg * fuera, SUELO), (sg * fuera, PY), 0.13, 0.22, MARCO, sale=0.125)
        m.barra(e, (sg * dentro, SUELO), (sg * dentro, PY), 0.05, 0.16, MARCO, sale=0.075)
        m.caja(e, sg * (PH - 0.025), sg * (PH + 0.17), PY - 0.035, PY + 0.035, -0.1, 0.14, MARCO)
        m.caja(e, sg * (PH - 0.025), sg * (PH + 0.175), SUELO, SUELO + 0.2, -0.1, 0.145, "PiedraClara")
        hoja_puerta(m, sg)
    m.arco(e, (0.0, PY), fuera, 0, 180, 12, 0.13, 0.22, MARCO, sale=0.125)
    m.arco(e, (0.0, PY), dentro, 0, 180, 10, 0.05, 0.16, MARCO, sale=0.075)
    # Clave del arco.
    m.prisma(e, [(-0.05, PY + PH - 0.02), (0.05, PY + PH - 0.02), (0.07, PY + PH + 0.17), (-0.07, PY + PH + 0.17)], -0.1, 0.14, MARCO)


def roseton(m):
    """Rosetón: aro grueso de madera, aro fino y una flor de seis pétalos de vidriera sobre fondo oscuro."""
    cx, cy = ROSETON
    m.arco(e, ROSETON, R_ROS - 0.05, 0, 360, 20, 0.1, 0.2, MARCO, sale=0.12, cerrado=True)
    m.arco(e, ROSETON, R_ROS - 0.115, 0, 360, 20, 0.04, 0.12, MARCO, sale=0.07, cerrado=True)
    r = R_ROS - 0.13
    disco = [(cx + r * math.cos(2 * math.pi * i / 20), cy + r * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    m.placa(e, disco, 0.015, "Ventana", doble=True)
    # Pétalos: ovalados con la punta hacia fuera, uno hacia arriba; cada uno con su cerco oscuro (el emplomado).
    petalo = [(0.0, 0.05), (0.09, 0.15), (0.125, 0.25), (0.095, 0.335), (0.0, 0.385), (-0.095, 0.335), (-0.125, 0.25), (-0.09, 0.15)]
    for k in range(6):
        a = math.radians(60.0 * k)
        c, s = math.cos(a), math.sin(a)
        for escala, d, mat in ((1.0, 0.027, MARCO), (0.76, 0.039, "Vidriera")):
            contorno = [m.pt(cx + u * escala * c - (0.225 + (v - 0.225) * escala) * s,
                             cy + u * escala * s + (0.225 + (v - 0.225) * escala) * c, d) for (u, v) in petalo]
            abanico(e, m.pt(cx - 0.225 * s, cy + 0.225 * c, d + 0.006), contorno, m.n, mat)
    e.frustum(tuple(m.pt(cx, cy, 0.035)), tuple(m.n), 0.065, 0.04, 0.04, 8, "Oro")


def testero(m, fachada):
    """Muro de un extremo en coordenadas (s = x, y): hastial de la nave y los dos frentes de las naves laterales."""
    for sg in (-1, 1):
        # Pie derecho de la nave, capitel, dado del alero y remate.
        m.caja(e, sg * (XN - 0.08), sg * (XN + 0.08), Y_SOL, 2.9, -0.1, 0.12, MARCO)
        m.caja(e, sg * (XN - 0.1), sg * (XN + 0.1), Y_ARR - 0.035, Y_ARR + 0.03, -0.11, 0.14, MARCO)
        m.caja(e, sg * (XN - 0.12), sg * (XN + 0.14), 2.9, 3.13, -0.11, 0.13, MARCO)
        remate(e, m.pt(sg * (XN + 0.01), 3.13, 0.01), alto=0.34)
        # Frente de la nave lateral: durmiente, ventanal con arco de medio punto y tímpano bajo la costilla.
        m.caja(e, sg * (XN + 0.08), sg * (XG + 0.1), Y_DUR - 0.1, Y_DUR + 0.1, -0.1, 0.1, MARCO)
        sc = sg * (XN + 0.08 + XG - 0.08) / 2
        ra = (XG - XN - 0.16) / 2 - 0.02
        m.arco(e, (sc, Y_DUR - 0.15 - ra), ra, 0, 180, 8, 0.07, 0.1, MARCO)
        m.barra(e, (sc, Y_SOL), (sc, Y_CLAVE), 0.045, 0.06, MARCO)
        for y in (Y_TRAV, Y_ARR):
            m.barra(e, (sg * (XN + 0.06), y), (sg * (XG - 0.06), y), 0.04, 0.05, MARCO, sale=0.022)
        m.barra(e, (sc, Y_DUR + 0.08), (sc, boveda_y(sc) - 0.01), 0.045, 0.06, MARCO)
        yt = 2.52
        xt = BC[0] + BA * math.sqrt(1.0 - ((yt - BC[1]) / BB) ** 2)
        m.barra(e, (sg * (XN + 0.06), yt), (sg * (xt - 0.01), yt), 0.04, 0.05, MARCO, sale=0.022)
        # Par del hastial: tabla gruesa del dado del alero a la cumbrera, cortada a plomo en el vértice.
        xi = (faldon_y(0.0, -0.11) - 2.92) / PENDIENTE
        m.prisma(e, [(0.0, faldon_y(0.0, 0.06)), (0.0, faldon_y(0.0, -0.11)), (sg * xi, 2.92), (sg * (XN + 0.13), 2.92),
                     (sg * (XN + 0.13), faldon_y(XN + 0.13, 0.06))], -0.1, 0.125, MARCO)
        # Jabalcón curvo: nace vertical en el pie derecho y muere tangente bajo el par (arco apuntado).
        y0, xp = 2.5, XN - 0.08 - 0.045
        k = math.hypot(PENDIENTE, 1.0)
        corte = faldon_y(0.0, -0.155)                        # y = corte − PENDIENTE·|x| es el eje del jabalcón arriba
        r = (corte - PENDIENTE * xp - y0) / (k - PENDIENTE)
        giro = math.degrees(math.atan2(1.0, PENDIENTE))      # ángulo que recorre hasta ser tangente
        pts = []
        for i in range(6):
            a = math.radians(giro * i / 5)
            pts.append(m.pt(sg * (xp - r + r * math.cos(a)), y0 + r * math.sin(a)))
        perfil(e, pts, m.n, 0.09, 0.12, MARCO, liso=True)
    if fachada:
        puerta(m)
        roseton(m)
        # Travesaño sobre el arco de la puerta; el rosetón descansa en él entre dos montantes.
        m.caja(e, -(XN - 0.08), XN - 0.08, 2.47, 2.57, -0.05, 0.09, MARCO)
        for sg in (-1, 1):
            m.barra(e, (sg * (R_ROS - 0.05), 2.57), (sg * (R_ROS - 0.05), ROSETON[1]), 0.1, 0.2, MARCO, sale=0.12)
            # Tirante a la altura del alero, a los lados del rosetón.
            m.caja(e, sg * (R_ROS - 0.03), sg * (XN - 0.08), 2.9, 3.0, -0.04, 0.08, MARCO)
            # Vidrios estrechos entre la puerta y los pies derechos: un travesaño.
            m.barra(e, (sg * (PH + 0.15), Y_ARR), (sg * (XN - 0.08), Y_ARR), 0.04, 0.05, MARCO, sale=0.022)
        # Pendolón del rosetón al vértice, nudillo y florón redondo en el encuentro de los pares.
        m.barra(e, (0.0, ROSETON[1] + R_ROS - 0.02), (0.0, faldon_y(0.0, -0.11) + 0.02), 0.06, 0.1, MARCO)
        yn = 3.8
        xn = (faldon_y(0.0, -0.11) - yn) / PENDIENTE
        m.barra(e, (-xn - 0.03, yn), (xn + 0.03, yn), 0.05, 0.08, MARCO, sale=0.035)
        cy = faldon_y(0.0, -0.03)
        m.prisma(e, [(0.11 * math.cos(i * math.pi / 4), cy + 0.11 * math.sin(i * math.pi / 4)) for i in range(8)], 0.125, 0.155, MARCO)
        e.frustum(tuple(m.pt(0.0, cy, 0.155)), tuple(m.n), 0.05, 0.03, 0.03, 6, "Oro")
    else:
        for s in (-0.32, 0.32):
            m.barra(e, (s, Y_SOL), (s, Y_ALERO), 0.045, 0.06, MARCO)
        for y in (Y_ARR, 2.52):
            m.barra(e, (-(XN - 0.06), y), (XN - 0.06, y), 0.04, 0.05, MARCO, sale=0.022)
        m.caja(e, -(XN - 0.08), XN - 0.08, 2.9, 3.0, -0.04, 0.08, MARCO)
        m.barra(e, (0.0, 3.0), (0.0, faldon_y(0.0, -0.11) + 0.02), 0.06, 0.1, MARCO)


for lado in (-1, 1):
    muro_lateral(lado)
    cubierta(lado)
testero(FACHADA, True)
testero(TRASERO, False)

# ---- cabezas de perno (puntas de diamante) en los durmientes y en el travesaño de la puerta
def perno(en, hacia, radio=0.03):
    e.frustum(tuple(en), tuple(hacia), radio, 0.0, 0.022, 5, REMATE)


for lado in (-1, 1):
    for z in ZS:
        for dz in (-0.06, 0.06):
            if 0.03 < z + dz < FONDO - 0.03:
                perno((lado * (XG + 0.1), Y_DUR, z + dz), (lado, 0.0, 0.0))
    for x in (XN + 0.2, XG - 0.2):
        perno((lado * x, Y_DUR, ZF - 0.1), (0.0, 0.0, -1.0))
    perno((lado * 0.6, 2.52, ZF - 0.09), (0.0, 0.0, -1.0))

# ---- columnas de hierro de la nave y tirantes (se ven a través del vidrio)
for k in range(1, TRAMOS):
    for lado in (-1, 1):
        perfil(e, [(lado * XN, SUELO, ZS[k]), (lado * XN, Y_ALERO - 0.09, ZS[k])], (lado, 0.0, 0.0), 0.08, 0.08, HIERRO)
    if k % 2 == 0:
        perfil(e, [(-XN + 0.09, Y_ALERO - 0.02, ZS[k]), (XN - 0.09, Y_ALERO - 0.02, ZS[k])], (0.0, 1.0, 0.0), 0.06, 0.08, MARCO)

# ---- cumbrera: madero grueso, crestería de rombos y remates torneados
CUMBRE = faldon_y(0.0, 0.06) + 0.012
e.box(-0.085, 0.085, CUMBRE - 0.21, CUMBRE, -0.03, FONDO + 0.03, MARCO)
e.box(-0.035, 0.035, CUMBRE, CUMBRE + 0.035, 0.05, FONDO - 0.05, MARCO)
ZR = [0.06] + [ZS[k] for k in range(1, TRAMOS)] + [FONDO - 0.06]
for k, z in enumerate(ZR):
    grande = k in (0, len(ZR) - 1)
    e.box(-0.1, 0.1, CUMBRE, CUMBRE + 0.07, z - 0.1, z + 0.1, MARCO)
    remate(e, (0.0, CUMBRE + 0.07, z), alto=0.46 if grande else 0.36)
for k in range(len(ZR) - 1):
    cuenta = 4
    for i in range(cuenta):
        z = ZR[k] + (ZR[k + 1] - ZR[k]) * (i + 1) / (cuenta + 1)
        y = CUMBRE + 0.035
        e.hull([(sx, y + dy, z + dz) for sx in (-0.016, 0.016)
                for (dy, dz) in ((0.0, 0.0), (0.07, -0.05), (0.07, 0.05), (0.15, 0.0))], MARCO)

# ---- musgo en los durmientes, el alero y el zócalo del costado que se ve
for i, (x, y, z, r) in enumerate((
        (-XG, Y_DUR + 0.11, 0.7, 0.1), (-XG + 0.02, Y_DUR + 0.11, 1.75, 0.11), (-XG, Y_DUR + 0.11, 3.3, 0.09),
        (-XG + 0.02, Y_DUR + 0.11, 4.6, 0.11), (-XG, Y_DUR + 0.11, 5.9, 0.1),
        (-1.45, Y_DUR + 0.1, ZF, 0.08), (1.3, Y_DUR + 0.1, ZF, 0.07),
        (-XZ + 0.09, 0.56, 2.2, 0.08), (-XZ + 0.09, 0.56, 5.0, 0.07), (1.5, 0.56, 0.1, 0.08))):
    e.push(x, y, z, yaw=90.0 if abs(x) > 1.7 else 0.0)
    mata_musgo(e, (0.0, 0.0, 0.0), r, 31 + i)
    e.pop()


# ================================================================ Invernadero_Cristal (vidrios)

g = piece("Invernadero_Cristal")
semilla = 0
for lado in (-1, 1):
    m = Muro((lado * XG, 0.0), (0.0, 1.0), (lado, 0.0))
    nt = faldon_n(lado)
    for j in range(TRAMOS * LUCES):
        z0, z1 = ZF + j * PASO / LUCES, ZF + (j + 1) * PASO / LUCES
        # Muro: tres vidrios por luz (hasta el travesaño, hasta el arranque del arco y hasta el durmiente).
        for y0, y1 in ((Y_SOL, Y_TRAV), (Y_TRAV, Y_ARR), (Y_ARR, Y_DUR - 0.1)):
            semilla += 1
            m.placa(g, [(z0, y0), (z1, y0), (z1, y1), (z0, y1)], 0.0, "Vidrio", semilla=semilla)
        # Bóveda: seis vidrios planos por luz, que siguen la curva.
        for i in range(6):
            f0, f1 = math.radians(15.0 * i), math.radians(15.0 * (i + 1))
            semilla += 1
            lamina(g, [boveda(lado, f0, z0), boveda(lado, f0, z1), boveda(lado, f1, z1), boveda(lado, f1, z0)],
                   boveda_n(lado, (f0 + f1) / 2), semilla=semilla, giro=0.004)
        # Faldón: dos vidrios bajo la correa y uno largo encima.
        for t0, t1 in ((0.0, 0.25), (0.25, 0.5), (0.5, 1.0)):
            semilla += 1
            lamina(g, [faldon(lado, t0, z0), faldon(lado, t0, z1), faldon(lado, t1, z1), faldon(lado, t1, z0)], nt,
                   semilla=semilla)
for m, fachada in ((FACHADA, True), (TRASERO, False)):
    for sg in (-1, 1):
        # Frente de la nave lateral: ventanal en dos luces y tímpano bajo la costilla.
        sc = sg * (XN + 0.08 + XG - 0.08) / 2
        for s0, s1 in ((sg * (XN + 0.08), sc), (sc, sg * (XG - 0.08))):
            for y0, y1 in ((Y_SOL, Y_TRAV), (Y_TRAV, Y_ARR), (Y_ARR, Y_DUR - 0.1)):
                semilla += 1
                m.placa(g, [(s0, y0), (s1, y0), (s1, y1), (s0, y1)], 0.0, "Vidrio", semilla=semilla)
        arco = [(sg * (BC[0] + BA * math.cos(math.radians(a))), BC[1] + BB * math.sin(math.radians(a))) for a in range(0, 81, 10)]
        m.placa(g, [(sg * (XN + 0.08), Y_DUR + 0.1)] + arco + [(sg * (XN + 0.08), boveda_y(XN + 0.08))], 0.0, "Vidrio")
    cima = [(XN - 0.08, faldon_y(XN - 0.08)), (0.0, faldon_y(0.0)), (-(XN - 0.08), faldon_y(XN - 0.08))]
    if fachada:
        # Hastial sobre el travesaño de la puerta y tiras estrechas a los lados del cerco.
        m.placa(g, [(-(XN - 0.08), 2.57), (XN - 0.08, 2.57)] + cima, 0.0, "Vidrio")
        m.placa(g, [(-(PH + 0.15), PY), (PH + 0.15, PY), (PH + 0.15, 2.47), (-(PH + 0.15), 2.47)], -0.03, "Vidrio")
        for sg in (-1, 1):
            for y0, y1 in ((Y_SOL, Y_ARR), (Y_ARR, 2.47)):
                semilla += 1
                m.placa(g, [(sg * (PH + 0.15), y0), (sg * (XN - 0.08), y0), (sg * (XN - 0.08), y1), (sg * (PH + 0.15), y1)],
                        0.0, "Vidrio", semilla=semilla)
    else:
        m.placa(g, [(-(XN - 0.08), Y_SOL), (XN - 0.08, Y_SOL)] + cima, 0.0, "Vidrio")


# ================================================================ Invernadero_Interior

n = piece("Invernadero_Interior")
OVADA = [(0.0, 0.0), (0.32, 0.3), (0.3, 0.68), (0.0, 1.0), (-0.3, 0.68), (-0.32, 0.3)]

# Suelo de losas y bancales de sillares con tierra a lo largo de los dos muros.
n.box(-XG + 0.1, XG - 0.1, 0.56, SUELO, ZF + 0.1, ZT - 0.1, "LosaJardin")
BANCAL = 0.82
for lado in (-1, 1):
    # Bordillo del pasillo; detrás, el macizo oscuro del seto llega del suelo al vidrio.
    n.box(lado * 1.14, lado * 1.26, SUELO, 0.76, 0.42, 6.28, "PiedraClara")
    n.box(lado * 1.26, lado * (XG - 0.07), SUELO, 1.34, 0.42, 6.28, "FollajeVerdeSombra")
# Bancal redondo bajo el cristal y otro al fondo.
n.lathe([(0.56, 0.0), (0.56, 0.2), (0.5, 0.24), (0.44, 0.24), (0.44, 0.2), (0.0, 0.2)], "PiedraClara",
        center=(ANCLA_CRISTAL[0], SUELO, ANCLA_CRISTAL[2]), segments=12, smooth=False)
n.lathe([(0.44, 0.2), (0.0, 0.22)], "FollajeVerdeSombra", center=(ANCLA_CRISTAL[0], SUELO, ANCLA_CRISTAL[2]), segments=12, cap=False)
n.box(-0.6, 0.6, SUELO, BANCAL, 5.4, 6.2, "PiedraClara")
n.box(-0.54, 0.54, BANCAL, BANCAL + 0.02, 5.46, 6.14, "FollajeVerdeSombra")


def mata(centro, radio, semilla, hojas=34, alto=1.0, mira=(-1.0, 0.7, -0.4), talla=0.38, clara=0.5):
    """Mata frondosa de hoja ancha: bola oscura cubierta de hojas verdes y amarillas por el lado que se ve
    (hacia `mira`: el vidrio del oeste y arriba), para que el interior se lea lleno con pocas hojas."""
    c = Vector(centro)
    n.blob(centro, radio * 0.8, "FollajeVerdeSombra", scale=(1.0, alto, 1.0), seed=semilla, jitter=0.2, subdivisions=1, freq=2.0)
    ver = Vector(mira).normalized()
    abajo = Vector((0.0, -1.0, 0.0))
    puestas, i = 0, 0
    while puestas < hojas and i < hojas * 8:
        i += 1
        y = 1.0 - 1.45 * ((0.5 + i * 0.569840291) % 1.0)         # de la cima a algo por debajo del ecuador
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = 2 * math.pi * ((0.5 + i * 0.754877666) % 1.0) + semilla
        d = Vector((r * math.cos(a), y, r * math.sin(a)))
        if d.dot(ver) < -0.12:
            continue
        puestas += 1
        k = 0.9 + 0.22 * rand(semilla, i)
        at = c + Vector((d.x * radio, d.y * radio * alto, d.z * radio)) * k
        punta = abajo - d * abajo.dot(d)
        punta = punta.normalized() if punta.length > 0.15 else Vector((math.cos(a), 0.0, math.sin(a)))
        giro = math.radians((rand(semilla + 3, i) - 0.5) * 150.0)
        punta = punta * math.cos(giro) + d.cross(punta) * math.sin(giro)
        sube = math.radians(10.0 + 25.0 * rand(semilla + 5, i))
        cara = (d * math.cos(sube) - punta * math.sin(sube)).normalized()
        azar = rand(semilla + 11, i)
        mat = "HojaAmarilla" if (d.y > -0.15 and azar < clara) else ("Tallo" if azar > 0.82 else "HojaVerde")
        leaf(n, at, cara, punta, talla * (0.8 + 0.45 * rand(semilla + 7, i)), mat, outline=OVADA, normal_center=centro, normal_up=0.3)


def pared_hojas(x, y0, y1, z0, z1, hojas, semilla, mira=(-1.0, 0.45, -0.2), talla=0.38, clara=0.4, eje="z"):
    """Pared de hojas anchas que tapa una cara de un seto: de x (o de z, con eje="x") constante."""
    ver = Vector(mira).normalized()
    for i in range(hojas):
        u = z0 + (z1 - z0) * ((0.5 + i * 0.754877666) % 1.0)
        y = y0 + (y1 - y0) * ((0.5 + i * 0.569840291) % 1.0)
        at = Vector((x, y, u)) if eje == "z" else Vector((u, y, x))
        d = (ver + Vector(((rand(semilla, i) - 0.5) * 0.5, (rand(semilla + 1, i) - 0.3) * 0.7, (rand(semilla + 2, i) - 0.5) * 0.9))).normalized()
        a = (rand(semilla + 3, i) - 0.5) * 2.6
        abajo = Vector((0.0, -1.0, 0.0))
        punta = (abajo - d * abajo.dot(d)).normalized()
        punta = punta * math.cos(a) + d.cross(punta) * math.sin(a)
        azar = rand(semilla + 11, i)
        mat = "HojaAmarilla" if azar < clara else ("Tallo" if azar > 0.8 else "HojaVerde")
        centro = (at.x + 0.5, at.y - 0.2, at.z) if eje == "z" else (at.x, at.y - 0.2, at.z + 0.5)
        leaf(n, at + d * 0.03, d, punta, talla * (0.8 + 0.45 * rand(semilla + 7, i)), mat, outline=OVADA, normal_center=centro,
             normal_up=0.3)


def frondas(pie, alto, semilla, hojas=10, largo=0.6, mat="HojaAmarilla", tallo=True, abre=1.0, ancho=0.2, otra=None):
    """Planta de frondas arqueadas (palmera, helecho, platanera): cada fronda es una cometa doblada por el medio."""
    x, y, z = pie
    copa = Vector((x, y + alto, z))
    if tallo and alto > 0.25:
        n.sweep([pie, (x + 0.03, y + alto * 0.5, z - 0.02), tuple(copa)], [0.05, 0.04, 0.035], "FollajeVerdeSombra", segments=5)
    for k in range(hojas):
        a = k * 2.39996 + semilla
        sube = 0.25 + 0.5 * rand(semilla, k)
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        lado = Vector((-d.z, 0.0, d.x))
        L = largo * (0.75 + 0.5 * rand(semilla + 1, k))
        medio = copa + d * (L * 0.5 * abre) + Vector((0.0, L * sube, 0.0))
        punta = copa + d * (L * abre) + Vector((0.0, L * (sube - 0.42), 0.0))
        verts = [tuple(copa), tuple(medio + lado * (L * ancho)), tuple(punta), tuple(medio - lado * (L * ancho))]
        arriba = (0.0, 1.0, 0.0)
        n.mesh(verts, [orienta(verts, [0, 1, 3], arriba), orienta(verts, [1, 2, 3], arriba)],
               otra if (otra and k % 3 == 0) else mat, normal_center=tuple(copa - Vector((0.0, 0.3, 0.0))), normal_up=0.4,
               recalc=False)


def flores(centro, radio, semilla, mat, cuenta=9, talla=0.07, mira=(-1.0, 0.7, -0.4)):
    """Unas cuantas flores pequeñas (hexágonos) repartidas por el lado visible de una mata."""
    c = Vector(centro)
    ver = Vector(mira).normalized()
    puestas, k = 0, 0
    while puestas < cuenta and k < cuenta * 8:
        k += 1
        a = k * 2.39996 + semilla
        h = -0.1 + 1.0 * rand(semilla, k)
        r = math.sqrt(max(0.0, 1.0 - h * h))
        nrm = Vector((r * math.cos(a), h, r * math.sin(a)))
        if nrm.dot(ver) < 0.1:
            continue
        puestas += 1
        at = c + nrm * (radio * 1.12)
        u = nrm.orthogonal().normalized()
        v = nrm.cross(u)
        pts = [tuple(at + (u * math.cos(i * math.pi / 3) + v * math.sin(i * math.pi / 3)) * talla) for i in range(6)]
        n.mesh(pts, [orienta(pts, [0, 1, 2, 3, 4, 5], nrm)], mat, normal_center=tuple(c), recalc=False)


# Bancal del oeste (el que se ve por los ventanales): seto pegado al vidrio desde la solera, matas encima,
# plataneras y palmeras que asoman a la bóveda.
pared_hojas(-XG + 0.08, 0.7, 1.4, 0.45, 6.25, 120, 91)
pared_hojas(0.44, 0.72, 1.35, -XG + 0.12, -1.3, 14, 92, mira=(-0.2, 0.4, -1.0), eje="x")
for i in range(8):
    z = 0.84 + i * 0.725
    r = 0.4 + 0.06 * rand(5, i)
    mata((-1.42 + 0.05 * rand(6, i), 1.42 + 0.14 * rand(7, i), z), r, 40 + i, hojas=26, alto=1.05,
         clara=0.42 + 0.25 * rand(8, i), talla=0.36 + 0.06 * rand(9, i))
for i, (z, alto, largo) in enumerate(((1.5, 1.35, 0.62), (3.4, 1.6, 0.7), (4.8, 1.3, 0.6), (6.0, 1.5, 0.62))):
    frondas((-1.36, BANCAL, z), alto, 3 + i, hojas=11, largo=largo, mat="HojaAmarilla", otra="Tallo")
for i, z in enumerate((0.95, 2.45, 4.1, 5.45)):
    frondas((-1.5, 1.35, z), 0.45, 30 + i, hojas=6, largo=0.95, mat="HojaVerde", otra="HojaAmarilla", tallo=False,
            abre=0.55, ancho=0.17)
flores((-1.42, 1.45, 2.29), 0.44, 3, "FlorNaranja", cuenta=7)
flores((-1.42, 1.45, 5.19), 0.44, 5, "FlorCrema", cuenta=7)
flores((-1.42, 1.45, 3.74), 0.44, 7, "FlorRosa", cuenta=5)
# Bancal del este: se ve a través de todo el interior (su cara del pasillo y su copa), más alto que el del oeste.
pared_hojas(1.24, 0.72, 1.4, 0.45, 6.25, 60, 93, mira=(-1.0, 0.6, -0.2), talla=0.42, clara=0.45)
pared_hojas(0.44, 0.72, 1.35, 1.3, XG - 0.12, 12, 94, mira=(-0.2, 0.4, -1.0), eje="x")
for i in range(7):
    z = 0.9 + i * 0.82
    r = 0.44 + 0.08 * rand(15, i)
    mata((1.42 - 0.05 * rand(16, i), 1.5 + 0.2 * rand(17, i), z), r, 60 + i, hojas=18, alto=1.1, clara=0.55, talla=0.42)
for i, (z, alto) in enumerate(((2.1, 1.5), (4.5, 1.65))):
    frondas((1.4, BANCAL, z), alto, 13 + i, hojas=10, largo=0.72, mat="HojaAmarilla", otra="Tallo")
flores((1.42, 1.6, 3.36), 0.46, 8, "FlorRosa", cuenta=7)
# Bajo el cristal: helechos bajos en el bancal redondo. Al fondo, una palmera grande y dos matas.
frondas((ANCLA_CRISTAL[0], SUELO + 0.2, ANCLA_CRISTAL[2]), 0.12, 21, hojas=14, largo=0.5, mat="Tallo", otra="HojaAmarilla", tallo=False)
flores((ANCLA_CRISTAL[0], SUELO + 0.12, ANCLA_CRISTAL[2]), 0.3, 9, "FlorCrema", cuenta=8, talla=0.06, mira=(-0.3, 1.0, -0.3))
frondas((0.0, BANCAL, 5.85), 1.75, 23, hojas=13, largo=0.9, mat="HojaAmarilla", otra="Tallo")
mata((-0.32, 1.22, 5.8), 0.36, 81, hojas=22, alto=1.0, mira=(-0.6, 0.8, -0.6))
mata((0.34, 1.18, 5.75), 0.34, 82, hojas=20, alto=1.0, clara=0.7, mira=(-0.6, 0.8, -0.6))

# En mitad de la nave, un macetón de piedra con una palmera que llega al tejado y dos helechos en maceta.
n.lathe([(0.34, 0.0), (0.4, 0.3), (0.42, 0.34), (0.34, 0.34), (0.0, 0.32)], "PiedraClara", center=(0.1, SUELO, 3.95), segments=10)
frondas((0.1, SUELO + 0.3, 3.95), 1.75, 25, hojas=14, largo=0.95, mat="HojaAmarilla", otra="Tallo")
frondas((0.1, SUELO + 0.34, 3.95), 0.1, 26, hojas=9, largo=0.45, mat="HojaVerde", otra="Tallo", tallo=False)
for i, (x, z) in enumerate(((-0.72, 3.1), (0.74, 1.15), (-0.7, 4.9))):
    n.lathe([(0.11, 0.0), (0.17, 0.24), (0.19, 0.27), (0.14, 0.27), (0.0, 0.25)], "PiedraClara", center=(x, SUELO, z), segments=8)
    frondas((x, SUELO + 0.25, z), 0.1, 27 + i, hojas=10, largo=0.42, mat="Tallo", otra="HojaAmarilla", tallo=False)

# Farolillos colgados: los puntos de luz ámbar que se adivinan dentro.
FAROLILLOS = [(0.0, 2.62, ZS[2]), (0.0, 2.62, ZS[4]), (-1.42, 1.78, ZS[1] + 0.2), (-1.42, 1.78, ZS[3] + 0.2)]
for (x, y, z) in FAROLILLOS:
    n.box(x - 0.015, x + 0.015, y + 0.2, 2.96 if abs(x) < 0.5 else y + 0.34, z - 0.015, z + 0.015, HIERRO)
    n.hull([(x + sx * 0.1, y + 0.14, z + sz * 0.1) for sx in (-1, 1) for sz in (-1, 1)] + [(x, y + 0.22, z)], HIERRO)
    n.box(x - 0.07, x + 0.07, y - 0.08, y + 0.14, z - 0.07, z + 0.07, "LuzFarol")
    n.box(x - 0.085, x + 0.085, y - 0.11, y - 0.08, z - 0.085, z + 0.085, HIERRO)


def encierra(p, margen=0.05):
    """Mete dentro del vidrio lo que sobresalga: las hojas quedan apretadas contra él, no lo atraviesan."""
    for v in p.bm.verts:
        x, z, y = -v.co.x, -v.co.y, v.co.z
        x = max(-XG + margen, min(XG - margen, x))
        z = max(ZF + margen + 0.03, min(ZT - margen - 0.03, z))
        techo = (boveda_y(x) if abs(x) > BC[0] else faldon_y(x)) - margen - 0.03
        y = max(SUELO - 0.04, min(y, techo))
        v.co = U(x, y, z)


encierra(n)


# ================================================================ Invernadero_Cristal_Grande

c = piece("Invernadero_Cristal_Grande")
RADIO_C, ALTO_C = 0.425, 1.3
CINTURA = ALTO_C / 2 - 0.585                 # la corona es más corta que la culata, como en el concepto
LADOS_C = 8
for k in range(LADOS_C):
    a0, a1 = 2 * math.pi * k / LADOS_C, 2 * math.pi * (k + 1) / LADOS_C
    p0 = (RADIO_C * math.cos(a0), CINTURA, RADIO_C * math.sin(a0))
    p1 = (RADIO_C * math.cos(a1), CINTURA, RADIO_C * math.sin(a1))
    fuera = (math.cos((a0 + a1) / 2), 0.0, math.sin((a0 + a1) / 2))
    for punta, mat in (((0.0, ALTO_C / 2, 0.0), "CristalRosa" if k % 2 == 0 else "CristalLuz"),
                       ((0.0, -ALTO_C / 2, 0.0), "CristalLuz" if k % 2 == 0 else "CristalRosa")):
        verts = [p0, p1, punta]
        c.mesh(verts, [orienta(verts, [0, 1, 2], fuera)], mat, recalc=False)


# ================================================================ Invernadero_Escalera

s = piece("Invernadero_Escalera")
HUELLA, CONTRA, PELDANOS, MEDIO = 0.26, 0.12, 5, 0.8
LARGO = HUELLA * PELDANOS
for i in range(PELDANOS):
    # Cada peldaño es una losa con un vuelo de 1,5 cm sobre un macizo de sillares.
    s.box(-MEDIO, MEDIO, 0.0, CONTRA * (i + 1) - 0.045, HUELLA * i + 0.015, LARGO, "PiedraJardin")
    s.box(-MEDIO, MEDIO, CONTRA * (i + 1) - 0.045, CONTRA * (i + 1), HUELLA * i, LARGO, "LosaJardin")
for lado in (-1, 1):
    x0, x1 = lado * MEDIO, lado * (MEDIO + 0.26)
    # Dado de arranque, zanca inclinada con albardilla y dado alto junto a la fachada (sirve de peana).
    s.box(lado * (MEDIO - 0.02), lado * (MEDIO + 0.3), 0.0, 0.36, -0.06, 0.26, "PiedraJardin")
    s.box(lado * (MEDIO - 0.045), lado * (MEDIO + 0.325), 0.36, 0.43, -0.085, 0.285, "PiedraClara")
    s.hull([(x, y, z) for x in (x0, x1) for (y, z) in ((0.0, 0.2), (0.33, 0.2), (0.72, 0.92), (0.0, 0.92))], "PiedraJardin")
    s.hull([(x, y, z) for x in (lado * (MEDIO - 0.025), lado * (MEDIO + 0.285))
            for (y, z) in ((0.33, 0.2), (0.39, 0.2), (0.78, 0.92), (0.72, 0.92))], "PiedraClara")
    s.box(lado * (MEDIO - 0.02), lado * (MEDIO + 0.4), 0.0, 0.8, 0.88, LARGO, "PiedraJardin")
    s.box(lado * (MEDIO - 0.045), lado * (MEDIO + 0.425), 0.8, 0.87, 0.855, LARGO, "PiedraClara")


finish()


def vista_montada():
    """La vista previa montada (prefijo «Invernadero=») deja todas las piezas en el mismo origen. Aquí se llevan
    el cristal y la escalera a su sitio y se repite el render (el .blend y el FBX ya están guardados)."""
    if len(argv) < 4 or argv[2] in ("", "-") or "Invernadero=" not in argv[3].split(","):
        return
    objetos = bpy.data.objects
    base = objetos["Invernadero"].location.copy()
    objetos["Invernadero_Cristal_Grande"].location = base + U(*ANCLA_CRISTAL)
    objetos["Invernadero_Escalera"].location = base + U(*ANCLA_ESCALERA)
    bpy.context.view_layer.update()
    escena = bpy.context.scene
    camara = escena.camera
    giro = camara.matrix_world.to_3x3()
    derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
    esquinas = [o.matrix_world @ Vector(q) for o in objetos if o.type == "MESH" and not o.hide_render for q in o.bound_box]
    centro = sum(esquinas, Vector()) / len(esquinas)
    us = [(q - centro).dot(derecha) for q in esquinas]
    vs = [(q - centro).dot(arriba) for q in esquinas]
    camara.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 150
    proporcion = escena.render.resolution_x / escena.render.resolution_y
    camara.data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * proporcion, 0.5) * 1.08
    bpy.ops.render.render(write_still=True)


vista_montada()
