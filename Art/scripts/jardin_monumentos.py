"""Kit «monumentos» del Jardín del Último Atardecer (El bosque de los olvidados) → Jardin_Monumentos.fbx.

Catálogo y medidas: §4.2 de Art/JardinUltimo/PLANO-JARDIN.md. Referencia: la pintura
Art/Regions/conceptos-v1/02-jardin-ultimo-atardecer.png (recortes en Art/JardinUltimo/referencia/).

    ~/blender/blender --background --factory-startup --python Art/scripts/jardin_monumentos.py -- \
        Art/JardinUltimo/monumentos_v1.blend Art/JardinUltimo/fbx/Jardin_Monumentos.fbx \
        Art/JardinUltimo/vistas/monumentos_<algo>.png [Prefijo1,Prefijo2 [sur|iso|bajo|este|cenital|norte]]

Con MONUMENTOS_VISTAS=<carpeta> en el entorno se escriben además las vistas montadas del kit
(`monumentos_<conjunto>_<vista>.png`): la fuente con su agua, la terraza con su escalinata en la posición
del plano y el mirador.

Piezas: Fuente, Fuente_Agua, Fuente_Chorros_Agua, Terraza_Base, Escalera_Terraza y Mirador.

Cómo está hecho:
- La piedra se talla con volumen, no con textura: los sillares del brocal y de la taza son bloques sueltos
  con las juntas biseladas, y las molduras son perfiles barridos (`banda`).
- `banda` barre un perfil por una curva en planta (círculo, óvalo o polígono). Las aristas vivas del perfil
  no comparten vértices: quedan duras aunque la superficie sea lisa alrededor.
- El agua va en piezas aparte y es plana, con la cara hacia arriba.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_base import *  # noqa: E402,F401

# Clave nueva (ver el informe del kit). En Unity: mate, una cara, sin brillo.
# - RelieveFlor: terracota anaranjada de la flor en relieve de la placa de la fuente.
MATERIALS.update({
    "RelieveFlor": (0.85, 0.50, 0.28),
})

PIEDRA, CLARA, LOSA = "PiedraJardin", "PiedraClara", "LosaJardin"


# ---------------------------------------------------------------- medidas (catálogo §4.2)

# Fuente. Origen en el centro del estanque, en el suelo.
FUENTE_A, FUENTE_B = 2.85, 2.30     # semiejes exteriores del brocal (x, z)
BROCAL_ANCHO = 0.45
BROCAL_ALTO = 0.50
AGUA_Y = 0.38                       # lámina del estanque
# El catálogo pide radio 1,7. En la pintura la taza mide la mitad del ancho del agua del estanque (radio
# ≈ 1,2) y con la cámara del juego (35°) un vuelo mayor tapa el pedestal entero. Ver el informe del kit.
# MONUMENTOS_TAZA_R=1.7 en el entorno la devuelve al catálogo.
TAZA_R = float(os.environ.get("MONUMENTOS_TAZA_R", "1.20"))
# Altura del borde de la taza. El catálogo decía 1,75; en la pintura la fuente es baja y robusta. Con la cámara
# del concepto (`vista_concepto`) la taza pintada coincide con un borde a ≈ 1,35: los cascos de la cervatilla
# quedan 1,05 m por encima del pie del pedestal, que está a ras del agua del estanque (0,38), no del suelo.
# De esta altura cuelgan el agua de la taza, la peana, el pedestal y la caída de los chorros
# (MONUMENTOS_TAZA_Y la cambia; ver monumentos_fuente_concepto_comparacion.png).
TAZA_Y = float(os.environ.get("MONUMENTOS_TAZA_Y", "1.35"))
TAZA_BANDA = 0.30                   # alto de la banda de sillares de la taza
TAZA_AGUA_Y = TAZA_Y - 0.07         # lámina de la taza
PEDESTAL_Y = TAZA_Y - 0.40          # fin del pedestal (cornisa), arranque de la taza
PEANA_Y = TAZA_AGUA_Y + 0.045       # apoyo de la cervatilla: una losa casi a ras del agua
PEANA_R = 0.36

# Terraza de la Guardiana. Origen en su centro, en el suelo.
TERRAZA_A, TERRAZA_B = 6.1, 4.8     # semiejes exteriores (x, z)
TERRAZA_Y = 0.60
ALBARDILLA = 0.42                   # ancho de la albardilla clara donde apoya la balaustrada

# Escalinata. Origen en el suelo, en el centro del borde del primer peldaño; sube hacia +z.
# Su sitio respecto al centro de la terraza sale del plano (§2): (1,8 − 2,6; 7,24 − 13,2).
ESCALERA_X, ESCALERA_Z = -0.8, -5.96
ESCALERA_ANCHO = 2.4
PELDANOS, HUELLA, TABICA = 5, 0.24, 0.12
PILAR_X, PILAR_Z = 1.4, 1.06        # pilares de los faroles (plano: faroles en (0,4; 8,3) y (3,2; 8,3))
PILAR_Y = TERRAZA_Y + 0.55          # donde apoya el farol

# Mirador. Origen en su centro, en el suelo; la entrada mira a −z.
MIRADOR_R = 1.12                    # eje de las columnas
MIRADOR_SUELO = 0.24
ANILLO_Y0, ANILLO_Y1 = 2.12, 2.27   # anillo sobre los arcos
CUPULA_Y = 3.0


# ---------------------------------------------------------------- utilidades


def _normal(puntos):
    """Normal de un polígono (método de Newell) con la regla de la mano derecha."""
    nx = ny = nz = 0.0
    for i in range(len(puntos)):
        x0, y0, z0 = puntos[i]
        x1, y1, z1 = puntos[(i + 1) % len(puntos)]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    return (nx, ny, nz)


def _orientada(cara, verts, hacia):
    """Devuelve la cara (lista de índices) ordenada para que en el juego mire hacia `hacia`.
    `U` refleja la geometría (Unity es zurdo): la cara visible es la contraria a la regla de la mano derecha."""
    n = _normal([verts[i] for i in cara])
    if n[0] * hacia[0] + n[1] * hacia[1] + n[2] * hacia[2] > 0.0:
        return list(reversed(cara))
    return list(cara)


class Ovalo:
    """Elipse en planta (semiejes `a` en x y `b` en z) recorrida por longitud de arco.
    u = 0 en el ángulo `fase` (grados desde +x hacia +z; −90 = frente) y crece hacia +x; u = 1 es la vuelta."""

    def __init__(self, a, b, fase=-90.0, fino=1440):
        self.a, self.b = a, b
        t0 = math.radians(fase)
        self.ts = [t0 + 2 * math.pi * i / fino for i in range(fino + 1)]
        self.acum = [0.0]
        ant = (a * math.cos(t0), b * math.sin(t0))
        for t in self.ts[1:]:
            q = (a * math.cos(t), b * math.sin(t))
            self.acum.append(self.acum[-1] + math.dist(ant, q))
            ant = q
        self.largo = self.acum[-1]

    def en(self, u):
        """(x, z, nx, nz): punto y normal hacia fuera en la fracción de arco u."""
        s = (u % 1.0) * self.largo
        lo, hi = 0, len(self.acum) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.acum[mid] <= s:
                lo = mid
            else:
                hi = mid
        f = (s - self.acum[lo]) / max(self.acum[hi] - self.acum[lo], 1e-12)
        t = self.ts[lo] + (self.ts[hi] - self.ts[lo]) * f
        c, sn = math.cos(t), math.sin(t)
        nx, nz = c / self.a, sn / self.b
        k = math.hypot(nx, nz)
        return (self.a * c, self.b * sn, nx / k, nz / k)

    def muestras(self, n, u0=0.0):
        return [self.en(u0 + i / n) for i in range(n)]


def circulo(n, centro=(0.0, 0.0), fase=0.0):
    """Curva «de radio cero» para tornear con `banda`: el desplazamiento del perfil es el radio.
    `fase` en grados desde +x hacia +z."""
    f = math.radians(fase)
    return [(centro[0], centro[1], math.cos(f + 2 * math.pi * i / n), math.sin(f + 2 * math.pi * i / n)) for i in range(n)]


def radial(angulo, centro=(0.0, 0.0)):
    """Estación de una curva circular en el ángulo dado (grados desde +x hacia +z)."""
    a = math.radians(angulo)
    return (centro[0], centro[1], math.cos(a), math.sin(a))


def banda(p, curva, perfil, mat, liso=True, suave=False, cerrada=True):
    """Barre un perfil [(desplazamiento, altura), ...] por una curva en planta [(x, z, nx, nz), ...].
    El perfil se recorre dejando el interior a la izquierda (sube por fuera y vuelve por dentro): cada tramo
    mira a su derecha. Con `suave` los tramos comparten vértices (perfil curvo); si no, cada arista del perfil
    queda viva. `liso` suaviza alrededor de la curva (False = facetas, como un pedestal octogonal)."""
    n = len(curva)
    tramos = [perfil] if suave else [perfil[k:k + 2] for k in range(len(perfil) - 1)]
    for tramo in tramos:
        verts, filas = [], []
        for (o, y) in tramo:
            aro = [(x + nx * o, y, z + nz * o) for (x, z, nx, nz) in curva]
            if all(math.dist(aro[0], q) < 1e-6 for q in aro):
                filas.append([len(verts)] * n)
                verts.append(aro[0])
            else:
                filas.append(list(range(len(verts), len(verts) + n)))
                verts.extend(aro)
        caras = []
        for k in range(len(tramo) - 1):
            do, dy = tramo[k + 1][0] - tramo[k][0], tramo[k + 1][1] - tramo[k][1]
            for i in range(n if cerrada else n - 1):
                j = (i + 1) % n
                cara = []
                for v in (filas[k][i], filas[k][j], filas[k + 1][j], filas[k + 1][i]):
                    if v not in cara:
                        cara.append(v)
                if len(cara) < 3:
                    continue
                nx, nz = (curva[i][2] + curva[j][2]) / 2, (curva[i][3] + curva[j][3]) / 2
                caras.append(_orientada(cara, verts, (dy * nx, -do, dy * nz)))
        p.mesh(verts, caras, mat, smooth=liso, recalc=False)


def tapa(p, contorno, y, mat, arriba=True):
    """Cara plana horizontal a la altura `y` a partir de su contorno [(x, z), ...]; puede ser cóncava."""
    verts = [(x, y, z) for (x, z) in contorno]
    cara = _orientada(list(range(len(verts))), verts, (0.0, 1.0 if arriba else -1.0, 0.0))
    hechas = p.mesh(verts, [cara], mat, recalc=False)
    if len(verts) > 4:
        bmesh.ops.triangulate(p.bm, faces=hechas)


def desplazada(curva, o):
    """Contorno [(x, z), ...] de una curva desplazada `o` a lo largo de sus normales."""
    return [(x + nx * o, z + nz * o) for (x, z, nx, nz) in curva]


def curva_de_contorno(puntos):
    """Convierte un contorno cerrado [(x, z), ...] en curva para `banda`: cada vértice lleva la «normal» de
    inglete, así un desplazamiento `o` aleja `o` los dos lados que se juntan en él."""
    n = len(puntos)
    area = sum(puntos[i][0] * puntos[(i + 1) % n][1] - puntos[(i + 1) % n][0] * puntos[i][1] for i in range(n))
    signo = 1.0 if area > 0 else -1.0

    def normal(a, b):
        dx, dz = b[0] - a[0], b[1] - a[1]
        largo = math.hypot(dx, dz) or 1.0
        return (signo * dz / largo, -signo * dx / largo)

    curva = []
    for i in range(n):
        n1, n2 = normal(puntos[i - 1], puntos[i]), normal(puntos[i], puntos[(i + 1) % n])
        k = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
        curva.append((puntos[i][0], puntos[i][1], (n1[0] + n2[0]) / k, (n1[1] + n2[1]) / k))
    return curva


def bloque(p, x0, x1, y0, y1, z0, z1, mat, bisel=0.02, canto=0.0):
    """Sillar: caja con las aristas de arriba biseladas (`bisel`) y, si se pide, también las verticales (`canto`)."""
    b, c = bisel, canto
    if c > 0.0:
        planta = [(x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)]
    else:
        planta = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    puntos = [(x, y, z) for (x, z) in planta for y in (y0, y1 - b)]
    m = b + c * 0.4
    puntos += [(x, y1, z) for x in (x0 + m, x1 - m) for z in (z0 + m, z1 - m)]
    p.hull(puntos, mat)


def sillar(p, estaciones, secciones, mat):
    """Bloque convexo entre varias estaciones de una curva; `secciones` da el corte [(desplazamiento, altura)]
    de cada estación (o uno solo para todas)."""
    if secciones and isinstance(secciones[0], tuple):
        secciones = [secciones] * len(estaciones)
    puntos = []
    for (x, z, nx, nz), corte in zip(estaciones, secciones):
        puntos += [(x + nx * o, y, z + nz * o) for (o, y) in corte]
    p.hull(puntos, mat)


def corte_sillar(fuera, dentro, y0, y1, bisel, merma=0.0):
    """Corte de un sillar de albardilla: cara de fuera, bisel, cara de arriba, bisel y cara de dentro.
    `merma` lo encoge por arriba y por los lados: es el corte de los extremos, que deja la junta en V."""
    f, d, t = fuera - merma, dentro + merma, y1 - merma
    return [(f, y0), (f, t - bisel), (f - bisel, t), (d + bisel, t), (d, t - bisel), (d, y0)]


def sillar_junta(p, ovalo, u0, u1, fuera, dentro, y0, y1, mat, bisel=0.03, junta=0.025, medio=False):
    """Sillar de albardilla entre las fracciones u0 y u1 de un óvalo, con los extremos mermados: dos sillares
    seguidos dejan una junta en V que la luz dibuja. Con `medio` lleva una estación central y sigue la curva
    en dos facetas."""
    estacion = ovalo.en
    du = junta / ovalo.largo
    lleno = corte_sillar(fuera, dentro, y0, y1, bisel)
    mermado = corte_sillar(fuera, dentro, y0, y1, bisel, merma=junta)
    us = [u0, u0 + du] + ([(u0 + u1) / 2] if medio else []) + [u1 - du, u1]
    cortes = [mermado, lleno] + ([lleno] if medio else []) + [lleno, mermado]
    sillar(p, [estacion(u) for u in us], cortes, mat)


# ---------------------------------------------------------------- fuente


def fuente():
    p = piece("Fuente")
    ovalo = Ovalo(FUENTE_A, FUENTE_B)

    # --- Brocal: núcleo liso (zócalo y muro) y albardilla de sillares sueltos.
    curva = ovalo.muestras(40)
    banda(p, curva, [(-0.01, 0.0), (-0.01, 0.09), (-0.055, 0.125), (-0.055, 0.37)], PIEDRA)
    dentro = ovalo.muestras(24)
    banda(p, dentro, [(-BROCAL_ANCHO + 0.04, 0.37), (-BROCAL_ANCHO + 0.04, 0.10)], PIEDRA)
    tapa(p, desplazada(dentro, -BROCAL_ANCHO + 0.04), 0.10, "Tierra")

    n = 26
    cortes = [(i - 0.5 + 0.22 * (rand(11, i) - 0.5)) / n for i in range(n)]
    for i in range(n):
        u0, u1 = cortes[i], (cortes[(i + 1) % n] + (1.0 if i == n - 1 else 0.0))
        fuera = -0.022 * rand(12, i)
        alto = BROCAL_ALTO - 0.014 * rand(13, i)
        sillar_junta(p, ovalo, u0, u1, fuera, -BROCAL_ANCHO, 0.36, alto, CLARA, bisel=0.03, junta=0.022)

    # Sillares que sobresalen del muro (los que más se ven: frente y costados).
    for i, u in enumerate((0.105, 0.17, 0.25, 0.75, 0.83, 0.895)):
        largo = (0.42 + 0.2 * rand(21, i)) / ovalo.largo
        y0 = 0.125 + (0.115 if rand(22, i) > 0.5 else 0.0)
        sillar(p, [ovalo.en(u - largo / 2), ovalo.en(u), ovalo.en(u + largo / 2)],
               [(-0.06, y0), (-0.03, y0 + 0.012), (-0.03, y0 + 0.103), (-0.06, y0 + 0.115)], PIEDRA)

    frente(p)
    pedestal(p)
    taza(p)
    return p


def contorno_placa(ancho, y0, y_hombro, y_clave, pasos=8, exponente=0.72):
    """Contorno (x, y) de la placa: lados rectos y remate en arco rebajado de hombros redondos."""
    puntos = [(-ancho / 2, y0)]
    for i in range(pasos + 1):
        a = math.pi * (1.0 - i / pasos)
        c, s = math.cos(a), math.sin(a)
        x = ancho / 2 * math.copysign(abs(c) ** exponente, c)
        puntos.append((x, y_hombro + (y_clave - y_hombro) * abs(s) ** exponente))
    puntos.append((ancho / 2, y0))
    return puntos


def frente(p):
    """Frente de la fuente (−z): placa con la flor en relieve, dos peldaños, dados y machones."""
    z_muro = -FUENTE_B
    z_panel, z_marco, z_fondo = z_muro - 0.075, z_muro - 0.13, z_muro + 0.12
    ancho, y0, y_hombro, y_clave, cerco = 0.76, 0.20, 0.50, 0.82, 0.085

    # Cuerpo de la placa y cerco.
    fuera = contorno_placa(ancho, 0.0, y_hombro, y_clave)
    p.hull([(x, y, z) for (x, y) in fuera for z in (z_panel, z_fondo)], PIEDRA)
    dentro = contorno_placa(ancho - 2 * cerco, y0 + 0.05, y_hombro, y_clave - cerco)
    for i in range(len(fuera) - 1):
        cuatro = [fuera[i], fuera[i + 1], dentro[i + 1], dentro[i]]
        p.hull([(x, y, z_panel) for (x, y) in cuatro] + [(x * 0.985, y - 0.004, z_marco) for (x, y) in cuatro], CLARA)
    # Alféizar bajo el panel.
    bloque(p, -ancho / 2 - 0.03, ancho / 2 + 0.03, y0, y0 + 0.05, z_marco - 0.03, z_panel, CLARA, bisel=0.015)

    # Flor de seis pétalos en relieve.
    # Clave del arco.
    p.hull([(x, y, z) for (x, y) in ((-0.05, y_clave - cerco - 0.012), (0.05, y_clave - cerco - 0.012), (0.062, y_clave + 0.012), (-0.062, y_clave + 0.012))
            for z in (z_marco - 0.022, z_panel)], CLARA)
    cy = (y0 + 0.05 + y_clave - cerco) / 2 - 0.02
    petalo = [(0.04, 0.0), (0.075, 0.041), (0.13, 0.066), (0.185, 0.058), (0.225, 0.0), (0.185, -0.058), (0.13, -0.066), (0.075, -0.041)]
    for k in range(6):
        a = math.radians(90 + 60 * k)
        c, s = math.cos(a), math.sin(a)
        base = [(v * c - w * s, cy + v * s + w * c, z_panel) for (v, w) in petalo]
        cara = [((0.13 + (v - 0.13) * 0.88) * c - w * 0.84 * s, cy + (0.13 + (v - 0.13) * 0.88) * s + w * 0.84 * c, z_panel - 0.024)
                for (v, w) in petalo]
        p.hull(base + cara, "RelieveFlor")
    p.frustum((0.0, cy, z_panel), (0.0, 0.0, -1.0), 0.045, 0.03, 0.042, 6, CLARA)

    # Peldaños: tres losas cada uno.
    for (y, medio_ancho, z0, z1, semilla) in ((0.10, 0.80, -2.64, -2.22, 31), (0.0, 0.87, -2.96, -2.62, 32)):
        cortes = [-medio_ancho, -medio_ancho * (0.30 + 0.1 * rand(semilla, 0)), medio_ancho * (0.36 - 0.1 * rand(semilla, 1)), medio_ancho]
        for i in range(3):
            bloque(p, cortes[i], cortes[i + 1], y, y + 0.10 - 0.005 * rand(semilla, 5 + i), z0 - 0.012 * rand(semilla, 9 + i), z1, LOSA, bisel=0.014)

    # Dados a los lados de los peldaños (dos por lado, como en la pintura) y machones del brocal.
    for lado in (-1, 1):
        p.push(dx=lado * 1.13, dz=-2.78, yaw=lado * 3.0)
        bloque(p, -0.23, 0.23, 0.0, 0.41, -0.23, 0.23, PIEDRA, bisel=0.03, canto=0.025)
        p.pop()
        p.push(dx=lado * 1.62, dz=-2.70, yaw=-lado * 5.0)
        bloque(p, -0.22, 0.22, 0.0, 0.31, -0.21, 0.21, PIEDRA, bisel=0.03, canto=0.025)
        p.pop()
        x0, x1 = (0.89, 1.11) if lado > 0 else (-1.11, -0.89)
        bloque(p, x0, x1, 0.0, 0.50, -2.34, -2.0, PIEDRA, bisel=0.0)
        bloque(p, x0 - 0.03, x1 + 0.03, 0.50, 0.555, -2.37, -1.97, CLARA, bisel=0.02)


def cara_octogono(k):
    """Marco de la cara k del pedestal octogonal: (radial, tangente) en planta. La cara 0 mira al frente (−z)."""
    a = math.radians(-90.0 + 45.0 * k)
    return (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))


def sillar_octogono(p, k, d0, d1, y0, y1, mat, bisel=0.03, junta=0.012):
    """Sillar de una cara del pedestal: de la distancia d0 a la d1 del eje, con el canto de arriba y las
    esquinas biselados."""
    (rx, rz), (tx, tz) = cara_octogono(k)
    t = math.tan(math.radians(22.5))

    def pt(d, w, y):
        return (rx * d + tx * w, y, rz * d + tz * w)

    puntos = []
    for y in (y0, y1 - bisel):
        for s in (-1, 1):
            puntos += [pt(d0, s * d0 * t, y), pt(d1 - bisel, s * ((d1 - bisel) * t - junta), y), pt(d1, s * (d1 * t - junta - bisel), y)]
    for s in (-1, 1):
        puntos += [pt(d0, s * d0 * t, y1), pt(d1 - bisel, s * ((d1 - bisel) * t - junta - bisel), y1)]
    p.hull(puntos, mat)


# Pedestal corto y grueso: distancia del eje a las caras de la basa y del fuste, y vuelo de la cornisa.
PEDESTAL_BASA, PEDESTAL_FUSTE, PEDESTAL_VUELO = 0.90, 0.68, 0.11


def pedestal(p):
    """Pedestal octogonal de sillares: basa ancha a ras del agua, fuste corto (con medallón si cabe) y cornisa."""
    alto = PEDESTAL_Y - AGUA_Y
    y_basa = AGUA_Y + min(0.22, max(0.12, 0.38 * alto))
    cornisa = min(0.13, max(0.06, 0.2 * alto))
    y_fuste = PEDESTAL_Y - cornisa
    d_basa, d_fuste = PEDESTAL_BASA, PEDESTAL_FUSTE
    for k in range(8):
        sillar_octogono(p, k, 0.30, d_basa + 0.012 * (rand(41, k) - 0.5), 0.10, y_basa - 0.012 * rand(42, k), PIEDRA, bisel=0.035)
        sillar_octogono(p, k, 0.20, d_fuste, y_basa - 0.03, y_fuste + 0.01, PIEDRA, bisel=0.02, junta=0.01)
    # Medallón del frente, si el fuste tiene alto para llevarlo.
    if y_fuste - y_basa >= 0.2:
        (rx, rz), _ = cara_octogono(0)
        y, r = (y_basa + y_fuste) / 2, min(0.155, 0.43 * (y_fuste - y_basa))
        p.frustum((rx * d_fuste, y, rz * d_fuste), (rx, 0.0, rz), r, r * 0.84, 0.035, 12, CLARA, phase=math.pi / 12)
        p.frustum((rx * d_fuste, y, rz * d_fuste), (rx, 0.0, rz), r * 0.65, r * 0.58, 0.037, 10, PIEDRA)
    # Cornisa: filete, caveto y listel.
    oct = circulo(8, fase=-90.0 + 22.5)
    k = 1.0 / math.cos(math.radians(22.5))
    perfil = [(d_fuste, y_fuste - 0.015), (d_fuste + 0.045, y_fuste - 0.015), (d_fuste + 0.045, y_fuste + 0.2 * cornisa),
              (d_fuste + PEDESTAL_VUELO, PEDESTAL_Y - 0.3 * cornisa), (d_fuste + PEDESTAL_VUELO, PEDESTAL_Y)]
    banda(p, oct, [(d * k, y) for (d, y) in perfil], CLARA, liso=False)
    tapa(p, desplazada(oct, (d_fuste + PEDESTAL_VUELO) * k), PEDESTAL_Y, CLARA)


# Vertederos de la taza: ángulos (grados desde +x hacia +z) por donde cae el agua. Dos a cada lado.
VERTEDEROS = (-8.0, -42.0, 188.0, 222.0)
VERTEDERO_ANCHO = 0.24


def taza(p):
    """Taza ancha de sillares sobre el pedestal, con cuatro vertederos y la peana de la cervatilla."""
    r = TAZA_R
    r_bajo, r_dentro = r - 0.10, r - 0.28
    y_banda = TAZA_Y - TAZA_BANDA
    y_fondo = TAZA_AGUA_Y - 0.12
    # Vuelo por debajo: del pedestal al canto de la banda.
    r_cuello = PEDESTAL_FUSTE + PEDESTAL_VUELO - 0.04
    banda(p, circulo(28), [(r_cuello, PEDESTAL_Y), (r_cuello + (r_bajo - r_cuello) * 0.62, PEDESTAL_Y + (y_banda - PEDESTAL_Y) * 0.45), (r_bajo, y_banda)],
          PIEDRA, suave=True)

    # Banda de sillares. Los vertederos son sillares cortos, más bajos y con labio.
    medio = math.degrees(VERTEDERO_ANCHO / r) / 2
    cortes = []
    orden = sorted(a % 360.0 for a in VERTEDEROS)
    for i, a in enumerate(orden):
        siguiente = orden[(i + 1) % len(orden)] + (360.0 if i == len(orden) - 1 else 0.0)
        cortes.append((a - medio, a + medio, True))
        hueco = siguiente - a - 2 * medio
        partes = max(1, round(hueco / 27.0))
        for j in range(partes):
            cortes.append((a + medio + hueco * j / partes, a + medio + hueco * (j + 1) / partes, False))

    def corte(merma, alto, labio=0.0):
        t, f, d = alto - merma, r - merma + labio, r_dentro + merma
        bisel = 0.03
        return [(r_bajo - merma + labio, y_banda), (f, t - bisel), (f - bisel, t), (d + bisel, t), (d, t - bisel), (d, y_banda)]

    for i, (a0, a1, vertedero) in enumerate(cortes):
        alto = TAZA_AGUA_Y + 0.02 if vertedero else TAZA_Y - 0.012 * rand(51, i)
        labio = 0.07 if vertedero else -0.012 * rand(52, i)
        da = math.degrees(0.022 / r)
        angulos = [a0, a0 + da] + ([] if vertedero else [(a0 + a1) / 2]) + [a1 - da, a1]
        lleno, mermado = corte(0.0, alto, labio), corte(0.022, alto, labio)
        sillar(p, [radial(a) for a in angulos], [mermado] + [lleno] * (len(angulos) - 2) + [mermado], CLARA)

    # Fondo de la taza y peana de la cervatilla.
    tapa(p, desplazada(circulo(24), r_dentro + 0.02), y_fondo, PIEDRA)
    # La peana es una losa redonda que apenas asoma del agua: la cervatilla parece pisar la lámina.
    banda(p, circulo(20), [(PEANA_R + 0.07, y_fondo), (PEANA_R + 0.07, TAZA_AGUA_Y + 0.005), (PEANA_R, PEANA_Y), (0.0, PEANA_Y)], PIEDRA)


def fuente_agua():
    p = piece("Fuente_Agua")
    ovalo = Ovalo(FUENTE_A, FUENTE_B)
    tapa(p, desplazada(ovalo.muestras(44), -BROCAL_ANCHO + 0.02), AGUA_Y, "Agua")
    tapa(p, desplazada(circulo(24), TAZA_R - 0.27), TAZA_AGUA_Y, "Agua")
    return p


def cinta(p, puntos, anchos, grosor, lado, mat):
    """Cinta de agua de sección en rombo a lo largo de unos puntos; `lado` es la dirección del ancho."""
    lado = Vector(lado).normalized()
    pts = [Vector(q) for q in puntos]
    verts, caras = [], []
    for i, q in enumerate(pts):
        tangente = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        canto = lado.cross(tangente).normalized()
        w, g = anchos[i] / 2, grosor / 2
        verts += [tuple(q + lado * w), tuple(q + canto * g), tuple(q - lado * w), tuple(q - canto * g)]
    for i in range(len(pts) - 1):
        centro = (pts[i] + pts[i + 1]) / 2
        for k in range(4):
            cara = [4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k]
            medio = sum((Vector(verts[v]) for v in cara), Vector()) / 4 - centro
            caras.append(_orientada(cara, verts, tuple(medio)))
    for extremo, hacia in ((0, pts[0] - pts[1]), (len(pts) - 1, pts[-1] - pts[-2])):
        caras.append(_orientada([4 * extremo + k for k in range(4)], verts, tuple(hacia)))
    p.mesh(verts, caras, mat, smooth=True, recalc=False)


def onda(p, centro, r0, r1, y, mat, lados=14):
    """Anillo plano (onda en el agua) con la cara hacia arriba."""
    cx, cz = centro
    verts = []
    for r in (r0, r1):
        verts += [(cx + r * math.cos(2 * math.pi * i / lados), y, cz + r * math.sin(2 * math.pi * i / lados)) for i in range(lados)]
    caras = [_orientada([i, (i + 1) % lados, lados + (i + 1) % lados, lados + i], verts, (0.0, 1.0, 0.0)) for i in range(lados)]
    p.mesh(verts, caras, mat, recalc=False)


def espuma(p, centro, radio, y, alto, mat, lados=8):
    """Borbollón donde el chorro rompe el agua: cono muy bajo."""
    cx, cz = centro
    verts = [(cx + radio * math.cos(2 * math.pi * i / lados), y, cz + radio * math.sin(2 * math.pi * i / lados)) for i in range(lados)]
    verts.append((cx, y + alto, cz))
    caras = [_orientada([i, (i + 1) % lados, lados], verts, (0.0, 1.0, 0.0)) for i in range(lados)]
    p.mesh(verts, caras, mat, smooth=True, recalc=False)


# Caída de cada chorro: (ángulo del vertedero, alcance horizontal, ancho arriba, ancho abajo). El alcance es el
# de una caída de 1,3 m; con otra altura de taza cambia con la raíz de la caída (misma velocidad de salida).
_ALCANCE = math.sqrt(max(TAZA_AGUA_Y + 0.035 - AGUA_Y, 0.05) / 1.335)
CHORROS = tuple((angulo, alcance * _ALCANCE, a0, a1) for (angulo, alcance, a0, a1) in
                ((-8.0, 0.30, 0.18, 0.11), (-42.0, 0.15, 0.10, 0.07), (188.0, 0.30, 0.18, 0.11), (222.0, 0.15, 0.10, 0.07)))


def caida_chorro(angulo, alcance):
    """Punto (x, z) donde el chorro de ese vertedero rompe el agua del estanque."""
    a = math.radians(angulo)
    r = TAZA_R + 0.07 + alcance
    return (r * math.cos(a), r * math.sin(a))


def fuente_chorros():
    p = piece("Fuente_Chorros_Agua")
    y_labio = TAZA_AGUA_Y + 0.035
    y_onda = AGUA_Y + 0.015
    for (angulo, alcance, ancho0, ancho1) in CHORROS:
        a = math.radians(angulo)
        d = (math.cos(a), math.sin(a))
        lado = (-d[1], 0.0, d[0])

        def en(radio, y):
            return (d[0] * radio, y, d[1] * radio)

        # Sale de la lámina de la taza, pasa por el labio y cae en parábola.
        r0 = TAZA_R + 0.07
        puntos = [en(TAZA_R - 0.34, TAZA_AGUA_Y - 0.01), en(TAZA_R - 0.24, y_labio), en(r0 - 0.02, y_labio)]
        anchos = [ancho0 * 0.7, ancho0, ancho0]
        for s in (0.2, 0.38, 0.55, 0.7, 0.85, 1.0):
            puntos.append(en(r0 + alcance * s, y_labio - (y_labio - AGUA_Y + 0.03) * s * s))
            anchos.append(ancho0 + (ancho1 - ancho0) * s)
        cinta(p, puntos, anchos, 0.04, lado, "Agua")
        centro = caida_chorro(angulo, alcance)
        escala = 1.0 if ancho0 > 0.15 else 0.72
        espuma(p, centro, 0.15 * escala, y_onda, 0.05, "Agua")
        onda(p, centro, 0.24 * escala, 0.29 * escala, y_onda, "Agua")
        onda(p, centro, 0.40 * escala, 0.44 * escala, y_onda, "Agua")
    # El agua que escurre por el pedestal riza el estanque a su pie.
    r_basa = PEDESTAL_BASA / math.cos(math.radians(22.5))
    onda(p, (0.0, 0.0), r_basa + 0.07, r_basa + 0.11, y_onda, "Agua", lados=16)
    return p


# ---------------------------------------------------------------- terraza


def contorno_terraza(muestras=44):
    """Planta de la terraza: la elipse con el frente recto donde llega la escalinata. El rellano sale hasta la
    última tabica (z = ESCALERA_Z + 5 huellas) entre los pilares de los faroles; a la izquierda de la
    escalinata sobresale de la elipse y hace de rellano bajo el pilar."""
    z_frente = ESCALERA_Z + PELDANOS * HUELLA
    x_izq = ESCALERA_X - (PILAR_X + 0.25)
    x_der = TERRAZA_A * math.sqrt(1.0 - (z_frente / TERRAZA_B) ** 2)
    z_izq = -TERRAZA_B * math.sqrt(1.0 - (x_izq / TERRAZA_A) ** 2)
    ovalo = Ovalo(TERRAZA_A, TERRAZA_B)
    puntos = [(x_der, z_frente)]
    for (x, z, _, _) in ovalo.muestras(muestras):
        if z < 0.0 and x_izq - 0.2 < x < x_der + 0.2:
            continue
        puntos.append((x, z))
    puntos += [(x_izq, z_izq), (x_izq, z_frente)]
    return puntos


def terraza_base():
    p = piece("Terraza_Base")
    contorno = contorno_terraza()
    curva = curva_de_contorno(contorno)
    y = TERRAZA_Y
    # Zócalo y muro de sillares; albardilla clara con vuelo; suelo de mosaico.
    banda(p, curva, [(0.0, 0.0), (0.0, 0.13), (-0.045, 0.165), (-0.045, y - 0.10)], PIEDRA, liso=False)
    banda(p, curva, [(-0.045, y - 0.10), (0.0, y - 0.10), (0.0, y), (-ALBARDILLA, y)], CLARA, liso=False)
    tapa(p, desplazada(curva, -ALBARDILLA), y, "Mosaico")
    # Sillares que sobresalen del muro en la mitad que se ve (sur) y en los costados.
    n = len(contorno)
    hechos = 0
    for i in range(n):
        (x0, z0), (x1, z1) = contorno[i], contorno[(i + 1) % n]
        largo = math.hypot(x1 - x0, z1 - z0)
        if (z0 + z1) / 2 > 1.2 or largo < 0.5 or rand(71, i) < 0.42 or hechos >= 14:
            continue
        if ESCALERA_X - 1.7 < (x0 + x1) / 2 < ESCALERA_X + 1.7 and (z0 + z1) / 2 < 0.0:
            continue
        hechos += 1
        nx, nz = (z1 - z0) / largo, -(x1 - x0) / largo
        a, b = 0.12 + 0.2 * rand(72, i), 0.62 + 0.26 * rand(73, i)
        y0 = 0.18 + (0.15 if rand(74, i) > 0.5 else 0.0)
        estaciones = [(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, nx, nz) for t in (a, b)]
        sillar(p, estaciones, [(-0.05, y0), (-0.018, y0 + 0.014), (-0.018, y0 + 0.126), (-0.05, y0 + 0.14)], PIEDRA)
    return p


def escalera_terraza():
    p = piece("Escalera_Terraza")
    medio = ESCALERA_ANCHO / 2
    fondo = PELDANOS * HUELLA
    # Peldaños de tres losas. El último es el rellano: llega justo al frente recto de la terraza.
    for i in range(PELDANOS):
        ultimo = i == PELDANOS - 1
        cortes = [-medio, -medio * (0.26 + 0.16 * rand(61, i)), medio * (0.28 + 0.16 * rand(62, i)), medio]
        for k in range(3):
            z0 = i * HUELLA - (0.0 if i == 0 else 0.012 * rand(63, 3 * i + k))
            bloque(p, cortes[k], cortes[k + 1], max(0.0, i * TABICA - 0.02), (i + 1) * TABICA, z0, fondo if ultimo else fondo + 0.06,
                   LOSA, bisel=0.014)
    for lado in (-1, 1):
        def x(a, b):
            return sorted((lado * a, lado * b))

        # Zanca: dado abajo, murete en rampa con albardilla y pilar del farol arriba.
        x0, x1 = x(1.18, 1.62)
        bloque(p, x0, x1, 0.0, 0.40, -0.16, 0.30, PIEDRA, bisel=0.0, canto=0.02)
        bloque(p, x0 - 0.025, x1 + 0.025, 0.40, 0.46, -0.185, 0.325, CLARA, bisel=0.025)
        x0, x1 = x(1.24, 1.54)
        p.hull([(xx, yy, zz) for xx in (x0, x1) for (zz, yy) in ((0.26, 0.0), (0.26, 0.38), (0.84, 0.80), (0.84, 0.0))], PIEDRA)
        x0, x1 = x(1.20, 1.58)
        p.hull([(xx, yy, zz) for xx in (x0, x1) for (zz, yy) in ((0.24, 0.385), (0.24, 0.455), (0.84, 0.875), (0.84, 0.805))], CLARA)
        cx = lado * PILAR_X
        bloque(p, cx - 0.29, cx + 0.29, 0.0, 0.14, PILAR_Z - 0.29, PILAR_Z + 0.29, PIEDRA, bisel=0.03)
        p.box(cx - 0.25, cx + 0.25, 0.0, PILAR_Y - 0.09, PILAR_Z - 0.25, PILAR_Z + 0.25, PIEDRA)
        bloque(p, cx - 0.31, cx + 0.31, PILAR_Y - 0.09, PILAR_Y, PILAR_Z - 0.31, PILAR_Z + 0.31, CLARA, bisel=0.03)
    return p


# ---------------------------------------------------------------- mirador

# Columnas: ángulos en grados desde +x hacia +z. La entrada (−z) y el fondo son los vanos anchos.
COLUMNAS = (-128.0, -52.0, 0.0, 52.0, 128.0, 180.0)


def arco_mirador(p, a0, a1, y0, flecha, canto, mat, pasos=6):
    """Arco entre dos columnas que sigue el círculo del anillo: dovelas de `canto` de alto."""
    am, medio = (a0 + a1) / 2, (a1 - a0) / 2
    r0, r1 = MIRADOR_R - 0.075, MIRADOR_R + 0.03

    def estacion(t):
        c, s = math.cos(t), math.sin(t)
        puntos = []
        for (ang, y) in ((am + medio * c, y0 + flecha * s), (am + (medio + 2.5) * c, y0 + (flecha + canto) * s + 0.0)):
            a = math.radians(ang)
            puntos += [(r * math.cos(a), y, r * math.sin(a)) for r in (r0, r1)]
        return puntos

    for i in range(pasos):
        p.hull(estacion(math.pi * i / pasos) + estacion(math.pi * (i + 1) / pasos), mat)


def mirador():
    p = piece("Mirador")
    suelo = MIRADOR_SUELO
    # Base de dos peldaños.
    base = circulo(32)
    banda(p, base, [(1.45, 0.0), (1.45, 0.12), (1.30, 0.12), (1.30, suelo), (0.0, suelo)], LOSA)

    y_plinto, y_capitel, y_abaco = suelo + 0.36, 1.38, 1.52
    for angulo in COLUMNAS:
        a = math.radians(angulo)
        cx, cz = MIRADOR_R * math.cos(a), MIRADOR_R * math.sin(a)
        p.push(dx=cx, dz=cz, yaw=90.0 - angulo)
        bloque(p, -0.15, 0.15, suelo, y_plinto, -0.15, 0.15, CLARA, bisel=0.025)
        bloque(p, -0.15, 0.15, y_abaco - 0.07, y_abaco, -0.15, 0.15, CLARA, bisel=0.0)
        # Machón sobre el capitel, de donde arrancan los arcos.
        p.box(-0.085, 0.085, y_abaco, ANILLO_Y0 + 0.02, -0.08, 0.08, CLARA)
        p.pop()
        # Basa, fuste esbelto, collarino y capitel.
        banda(p, circulo(8, centro=(cx, cz)), [(0.135, y_plinto), (0.135, y_plinto + 0.035), (0.102, y_plinto + 0.07), (0.095, y_plinto + 0.09),
                                               (0.08, y_capitel - 0.07), (0.105, y_capitel - 0.055), (0.105, y_capitel - 0.03), (0.084, y_capitel - 0.015),
                                               (0.088, y_capitel), (0.14, y_abaco - 0.07)], CLARA)

    # Arcos entre columnas y anillo.
    for i in range(len(COLUMNAS)):
        a0 = COLUMNAS[i]
        a1 = COLUMNAS[(i + 1) % len(COLUMNAS)] + (360.0 if i == len(COLUMNAS) - 1 else 0.0)
        arco_mirador(p, a0 + 3.5, a1 - 3.5, y_abaco, ANILLO_Y0 - y_abaco - 0.10, 0.10, CLARA, pasos=8 if a1 - a0 > 60 else 6)
    banda(p, circulo(24), [(MIRADOR_R - 0.10, ANILLO_Y0), (MIRADOR_R + 0.04, ANILLO_Y0), (MIRADOR_R + 0.04, ANILLO_Y0 + 0.05), (MIRADOR_R + 0.07, ANILLO_Y0 + 0.08),
                           (MIRADOR_R + 0.07, ANILLO_Y1 - 0.02), (MIRADOR_R + 0.05, ANILLO_Y1), (MIRADOR_R - 0.09, ANILLO_Y1),
                           (MIRADOR_R - 0.10, ANILLO_Y0)], CLARA)

    # Cúpula abierta: ocho nervios, un aro a media altura y remate.
    alto = CUPULA_Y - 0.03 - ANILLO_Y1
    r_base = MIRADOR_R - 0.02
    for k in range(8):
        a = math.radians(22.5 + 45.0 * k)
        puntos = []
        for t in (0.0, 0.2, 0.4, 0.6, 0.8, 0.94):
            th = math.radians(90.0 * t)
            r = 0.07 + (r_base - 0.07) * math.cos(th)
            puntos.append((r * math.cos(a), ANILLO_Y1 - 0.02 + (alto + 0.02) * math.sin(th), r * math.sin(a)))
        p.sweep(puntos, [0.045, 0.042, 0.04, 0.038, 0.036, 0.034], CLARA, segments=5)
    th = math.radians(90.0 * 0.56)
    r_aro, y_aro = 0.07 + (r_base - 0.07) * math.cos(th), ANILLO_Y1 + alto * math.sin(th)
    banda(p, circulo(24, fase=22.5), [(r_aro - 0.022, y_aro - 0.022), (r_aro + 0.022, y_aro - 0.022), (r_aro + 0.022, y_aro + 0.022), (r_aro - 0.022, y_aro + 0.022),
                                      (r_aro - 0.022, y_aro - 0.022)], CLARA)
    banda(p, circulo(8), [(0.0, CUPULA_Y - 0.10), (0.12, CUPULA_Y - 0.08), (0.14, CUPULA_Y - 0.03), (0.09, CUPULA_Y + 0.02), (0.05, CUPULA_Y + 0.05),
                          (0.075, CUPULA_Y + 0.09), (0.05, CUPULA_Y + 0.13), (0.0, CUPULA_Y + 0.15)], CLARA, suave=True)

    # Murete bajo entre las columnas de detrás (de la columna del este a la del oeste, por el norte).
    arco = [radial(0.0 + 180.0 * i / 16) for i in range(17)]
    banda(p, arco, [(MIRADOR_R + 0.07, suelo), (MIRADOR_R + 0.07, suelo + 0.27), (MIRADOR_R + 0.10, suelo + 0.27), (MIRADOR_R + 0.10, suelo + 0.34),
                    (MIRADOR_R - 0.10, suelo + 0.34), (MIRADOR_R - 0.10, suelo + 0.27), (MIRADOR_R - 0.07, suelo + 0.27), (MIRADOR_R - 0.07, suelo)],
          CLARA, cerrada=False)
    return p


fuente()
fuente_agua()
fuente_chorros()
terraza_base()
escalera_terraza()
mirador()


# ---------------------------------------------------------------- exportación y vistas


def vista_montada(ruta, colocacion, vista="sur", resolucion=(1600, 1000), fondo=(0.33, 0.27, 0.2)):
    """Vista previa propia: coloca las piezas {nombre: (x, y, z, giro)} en coordenadas de Unity y las
    renderiza juntas, como `kit_base.export` pero con cada pieza en su sitio del plano."""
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
    scene.render.resolution_x, scene.render.resolution_y = resolucion
    cam = bpy.data.objects.get("VistaMontada")
    if cam is None:
        cam_data = bpy.data.cameras.new("VistaMontada")
        cam_data.type = "ORTHO"
        cam = bpy.data.objects.new("VistaMontada", cam_data)
        scene.collection.objects.link(cam)
    scene.camera = cam
    mostradas = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        o.hide_render = o.name not in colocacion
        if o.name in colocacion:
            x, y, z, giro = colocacion[o.name]
            o.location = U(x, y, z)
            o.rotation_euler = (0.0, 0.0, -math.radians(giro))
            mostradas.append(o)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    scene.world.color = fondo
    azimut, elevacion = (math.radians(g) for g in VIEWS[vista])
    cam.rotation_euler = (math.radians(90) - elevacion, 0, math.radians(180) - azimut)
    bpy.context.view_layer.update()
    giro = cam.matrix_world.to_3x3()
    derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
    esquinas = [o.matrix_world @ Vector(c) for o in mostradas for c in o.bound_box]
    centro = sum(esquinas, Vector()) / max(len(esquinas), 1)
    us = [(c - centro).dot(derecha) for c in esquinas]
    vs = [(c - centro).dot(arriba) for c in esquinas]
    cam.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 150
    cam.data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * resolucion[0] / resolucion[1], 0.5) * 1.06
    cam.data.clip_end = 500
    scene.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


def vista_concepto(ruta, colocacion):
    """La misma pieza vista por la cámara de la pintura (plano §1): mira al norte en horizontal desde
    (−0,6, 23,4, −50,62) con el encuadre bajo el horizonte; 1536 × 1024 como el concepto."""
    vista_montada(ruta, colocacion, "sur", resolucion=(1536, 1024))
    cam = bpy.data.objects["VistaMontada"]
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36.0
    cam.data.lens = 3324.0 * 36.0 / 1536.0
    cam.data.shift_x, cam.data.shift_y = 0.0, -(1009.0 + 512.0) / 1536.0
    cam.location = U(-0.6, 23.4, -50.62)
    cam.rotation_euler = (math.radians(90), 0, math.radians(180))
    bpy.ops.render.render(write_still=True)
    cam.data.type = "ORTHO"
    cam.data.shift_y = 0.0


def informe():
    """Datos que usa el constructor de Unity, sacados de las medidas de arriba y de las mallas."""
    for p in pieces:
        xs, ys, zs = ([-v.co.x for v in p.bm.verts], [v.co.z for v in p.bm.verts], [-v.co.y for v in p.bm.verts])
        print(f"[monumentos] {p.name}: x {min(xs):.2f}..{max(xs):.2f}, y {min(ys):.2f}..{max(ys):.2f}, z {min(zs):.2f}..{max(zs):.2f}; "
              f"{p.triangles()} triángulos; {', '.join(p.mats)}")
    print(f"[monumentos] fuente: brocal a y = {BROCAL_ALTO}, semiejes {FUENTE_A} × {FUENTE_B} (dentro {FUENTE_A - BROCAL_ANCHO:.2f} × "
          f"{FUENTE_B - BROCAL_ANCHO:.2f}); agua a {AGUA_Y}; taza de radio {TAZA_R} con el borde a {TAZA_Y} y el agua a {TAZA_AGUA_Y}; "
          f"peana de radio {PEANA_R} a {PEANA_Y}")
    for (angulo, alcance, _, _) in CHORROS:
        x, z = caida_chorro(angulo, alcance)
        print(f"[monumentos] chorro a {angulo:.0f}°: cae en ({x:.2f}, {AGUA_Y}, {z:.2f})")
    print(f"[monumentos] escalinata: pilares de los faroles en (±{PILAR_X}, {PILAR_Y:.2f}, {PILAR_Z}); "
          f"va en ({ESCALERA_X}, 0, {ESCALERA_Z}) respecto al centro de la terraza")
    print(f"[monumentos] mirador: anillo de y = {ANILLO_Y0} a {ANILLO_Y1}, radio exterior {MIRADOR_R + 0.07:.2f}; suelo a {MIRADOR_SUELO}; "
          f"columnas a {MIRADOR_R} del centro en los ángulos {COLUMNAS}")


informe()

# Las caras traseras no se dibujan en el juego: tampoco en las vistas previas, para ver los fallos.
bpy.context.scene.display.shading.show_backface_culling = True

finish()

# Conjuntos montados para las vistas: cada pieza en su sitio (x, y, z, giro) respecto a la primera, y las
# vistas que salen si no se pide otra cosa.
CONJUNTOS = {
    "fuente": ({"Fuente": (0, 0, 0, 0), "Fuente_Agua": (0, 0, 0, 0), "Fuente_Chorros_Agua": (0, 0, 0, 0)}, ("sur", "iso", "bajo")),
    "terraza": ({"Terraza_Base": (0, 0, 0, 0), "Escalera_Terraza": (ESCALERA_X, 0, ESCALERA_Z, 0)}, ("sur", "iso")),
    "escalinata": ({"Escalera_Terraza": (0, 0, 0, 0)}, ("sur", "iso")),
    "mirador": ({"Mirador": (0, 0, 0, 0)}, ("sur", "bajo")),
}
carpeta = os.environ.get("MONUMENTOS_VISTAS", "")
if carpeta:
    # MONUMENTOS_VISTAS_SOLO="fuente_sur,mirador_norte" limita las vistas o pide otras de `kit_base.VIEWS`.
    pedidas = [v for v in os.environ.get("MONUMENTOS_VISTAS_SOLO", "").split(",") if v]
    for nombre, (colocacion, vistas) in CONJUNTOS.items():
        for vista in VIEWS:
            if (f"{nombre}_{vista}" in pedidas) if pedidas else (vista in vistas):
                vista_montada(os.path.join(carpeta, f"monumentos_{nombre}_{vista}.png"), colocacion, vista)
    # La fuente está en el origen del plano: se puede comparar píxel a píxel con la pintura.
    if "fuente_concepto" in pedidas:
        vista_concepto(os.path.join(carpeta, "monumentos_fuente_concepto.png"), CONJUNTOS["fuente"][0])
