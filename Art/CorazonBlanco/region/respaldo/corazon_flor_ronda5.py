"""Racimo de flor estrellada del Corazón Blanco (El bosque de los olvidados).

La copa del árbol pintado (`Art/Regions/conceptos-v1/07-corazon-blanco-v2.png`, recorte `det-arbol-copa.jpg`) no es
follaje: son cientos de matas con forma de estrella u hoja de arce, de cinco a siete puntas, blancas y rosadas, con el
borde lila y el interior encendido en amarillo cálido, montadas unas sobre otras como tejas. Este módulo hace esa
pieza mínima y las agrupaciones que se repiten:

- `racimo`: una estrella de 5–7 lóbulos redondeados con volumen (cúpula baja cuyas puntas caen), en tres zonas de
  material (centro, lóbulo y punta). Unos 30 triángulos. Dos caras en Unity (materiales de flor).
- `mata`: un cojín de racimos solapados como tejas sobre un núcleo bajo y cálido; es la unidad de la copa.
- `ramillete`: de 6 a 10 flores estrelladas pequeñas de corazón amarillo, para el arco florido (kit «raíces») y los
  nichos (kit «sello»).

Se importa desde un kit, después de `kit_formas` (no exporta nada al importarse):

    from kit_formas import *
    from corazon_flor import racimo, mata, ramillete, MATERIALES_FLOR

Ejecutado solo, saca el estudio de racimos que se compara con `det-arbol-copa.jpg`:

    ~/blender/blender --background --factory-startup --python Art/scripts/corazon_flor.py -- \\
        <estudio.blend> <estudio.fbx> <estudio.png> "" sur

Coordenadas de Unity (x este, y arriba, z norte), metros, como `kit_base`. Lo escribió el kit «árbol»
(`corazon_arbol.py`); el plano es `Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md` (§5, §8.6 y §9).
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kit_formas import *  # noqa: E402,F401,F403


def srgb(r, g, b):
    """Color de la pintura (sRGB 0–255) → lineal, que es lo que guarda MATERIALS."""
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b))


# Claves del §5 del plano. Con `setdefault`, si el módulo común de la región ya las declaró, mandan las suyas.
MATERIALES_FLOR = {
    "FlorBlanca": srgb(235, 225, 220),   # dos caras: flores del árbol, del arco y de los nichos
    "FlorLila": srgb(200, 170, 205),     # dos caras: puntas de la copa
    "FlorCalida": srgb(250, 225, 185),   # dos caras, algo emisiva: flores de dentro de la copa
}
for _k, _v in MATERIALES_FLOR.items():
    MATERIALS.setdefault(_k, _v)


def _marco(normal, giro):
    """Base ortonormal (u, v, n) de un racimo: n su normal, u girado `giro` radianes alrededor de n."""
    n = Vector(normal).normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(n.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(n).normalized()
    v = n.cross(u).normalized()
    c, s = math.cos(giro), math.sin(giro)
    return u * c + v * s, v * c - u * s, n


def lamina_mats(p, verts, caras, mats, luz, normal_up=0.3):
    """Como `lamina` de kit_formas, pero con un material por cara y los vértices compartidos: normales «de bola»
    alrededor de `luz` y cada cara ordenada para mirar hacia ellas (la vista previa de Blender deja negras las que
    quedan de espaldas). `mats` es una clave por cara."""
    B = [U(*p.T(v)) for v in verts]
    c = U(*p.T(tuple(luz)))
    arriba = Vector((0.0, 0.0, 1.0))
    vs = []
    for co in B:
        bv = p.bm.verts.new(co)
        n = co - c
        n = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        bv[p.nrm] = (n + arriba * normal_up).normalized()
        bv[p.has_nrm] = 1
        vs.append(bv)
    for cara, mat in zip(caras, mats):
        n = (B[cara[1]] - B[cara[0]]).cross(B[cara[2]] - B[cara[0]])
        medio = sum((B[i] for i in cara), Vector()) / len(cara)
        hacia = (medio - c).normalized() + arriba * normal_up
        orden = list(cara) if n.dot(hacia) >= 0.0 else list(reversed(cara))
        try:
            f = p.bm.faces.new([vs[i] for i in orden])
        except ValueError:
            continue
        f.material_index = p.slot(mat)
        f.smooth = True


def contorno_estrella(lobulos, rng, forma="racimo", lobulo="redondo"):
    """Contorno de la estrella en su plano, como lista de (radio, ángulo, lóbulo, tipo) en vuelta. Tipo: 'v' valle,
    'h' hombro, 'p' punta. `forma`: 'racimo' (lóbulos anchos y redondos, como la copa pintada) o 'flor' (pétalos
    más estrechos y valles hondos, como las flores del arco y los nichos). `lobulo`: 'redondo' (dos puntos en la
    punta, cinco por lóbulo) o 'punta' (uno, cuatro por lóbulo: el racimo barato de debajo y de dentro de la copa)."""
    paso = 2.0 * math.pi / lobulos
    # Racimo: lóbulos anchos y romos con muescas estrechas entre ellos (borde festoneado, como una nube o una hoja
    # de arce redondeada); el lóbulo es más ancho en el hombro que en el arranque. Flor: pétalos y valles hondos.
    valle = rng.uniform(0.42, 0.50) if forma == "racimo" else rng.uniform(0.24, 0.32)
    ancho = 0.70 if forma == "racimo" else 0.42     # semiancho del hombro, en fracción de medio paso
    punta = 0.38 if forma == "racimo" else 0.16
    hombro = 0.82 if forma == "racimo" else 0.80
    pts = []
    for i in range(lobulos):
        a = i * paso + rng.uniform(-0.08, 0.08) * paso
        largo = 1.0 + rng.uniform(-0.15, 0.06)
        pts.append((valle * rng.uniform(0.9, 1.1), a - paso / 2.0, i, "v"))
        if lobulo == "punta":
            # Hombros más anchos y punta algo más corta: el lóbulo sigue leyéndose romo.
            pts.append((hombro * largo, a - 0.80 * paso / 2.0, i, "h"))
            pts.append((largo * 0.96, a + rng.uniform(-0.06, 0.06) * paso, i, "p"))
            pts.append((hombro * largo, a + 0.80 * paso / 2.0, i, "h"))
            continue
        pts.append((hombro * largo, a - ancho * paso / 2.0, i, "h"))
        pts.append((largo, a - punta * paso / 2.0, i, "p"))
        pts.append((largo * rng.uniform(0.93, 1.0), a + punta * paso / 2.0, i, "p"))
        pts.append((hombro * largo, a + ancho * paso / 2.0, i, "h"))
    return pts


def racimo(p, centro, normal, tam, mats=("FlorBlanca", "FlorBlanca", "FlorLila"), luz=None, lobulos=None,
           semilla=0, cupula=0.22, caida=0.32, giro=None, normal_up=0.3, forma="racimo", lobulo="redondo"):
    """Racimo de flor estrellada: estrella de `lobulos` (5–7 al azar) lóbulos redondeados, de `tam` metros de
    diámetro, con el centro levantado (`cupula`, en radios) y las puntas caídas (`caida`), cada lóbulo con su propia
    caída. `mats` = (centro, lóbulo, punta). `luz` es el centro de las normales «de bola» (el de su mata); por defecto,
    un punto detrás del racimo. Tiene volumen y se ve por las dos caras: nunca es una tarjeta hacia una cámara.
    5 triángulos por lóbulo (4 con `lobulo="punta"`). Devuelve el número de triángulos."""
    rng = random.Random(semilla * 7919 + 17)
    if lobulos is None:
        lobulos = rng.choices((5, 6, 7), weights=(0.40, 0.42, 0.18))[0]
    if giro is None:
        giro = rng.uniform(0.0, 2.0 * math.pi)
    R = tam / 2.0
    u, v, n = _marco(normal, giro)
    c = Vector(centro)
    if luz is None:
        luz = tuple(c - n * (R * 2.5))
    contorno = contorno_estrella(lobulos, rng, forma, lobulo)
    caidas = [rng.uniform(0.7, 1.3) for _ in range(lobulos)]
    # Torsión suave: medio racimo un poco más alto que el otro (no son platos).
    ladeo = rng.uniform(-0.10, 0.10)

    def punto(r, a, k):
        z = cupula * (1.0 - r * r) - caida * caidas[k] * max(0.0, r - 0.45) ** 2 / 0.3025 + ladeo * r * math.cos(a)
        return tuple(c + (u * math.cos(a) + v * math.sin(a)) * (r * R) + n * (z * R))

    verts = [tuple(c + n * (cupula * R))]
    for (r, a, k, _t) in contorno:
        verts.append(punto(r, a, k))
    caras, mats_cara = [], []
    m_centro, m_lobulo, m_punta = mats
    k = 4 if lobulo == "punta" else 5
    for i in range(lobulos):
        b = 1 + k * i
        v1 = 1 + (k * (i + 1)) % (k * lobulos)
        if k == 5:
            v0, h0, p0, p1, h1 = b, b + 1, b + 2, b + 3, b + 4
            caras += [[0, v0, v1], [v0, h0, h1, v1], [h0, p0, p1, h1]]
        else:
            v0, h0, p0, h1 = b, b + 1, b + 2, b + 3
            caras += [[0, v0, v1], [v0, h0, h1, v1], [h0, p0, h1]]
        mats_cara += [m_centro, m_lobulo, m_punta]
    lamina_mats(p, verts, caras, mats_cara, luz, normal_up=normal_up)
    return k * lobulos


def _fib_casquete(n, y_alto, y_bajo, desfase):
    """`n` direcciones repartidas (espiral de Fibonacci) en la franja de la esfera entre las alturas y_alto e y_bajo."""
    out = []
    for i in range(n):
        t = (i + 0.5) / n
        y = y_alto - t * (y_alto - y_bajo)
        r = math.sqrt(max(0.0, 1.0 - y * y))
        a = i * 2.39996 + desfase
        out.append(Vector((r * math.cos(a), y, r * math.sin(a))))
    return out


# Paletas de un racimo (centro, lóbulo, punta). En la pintura el color va por racimo y por su sitio en la mata, no
# por anillos dentro de cada estrella (eso la convierte en margarita): arriba y fuera, blanco y lila; en el borde,
# blanco o cálido; debajo y dentro, cálido encendido con la punta blanca.
P_BLANCO = ("FlorBlanca", "FlorBlanca", "FlorBlanca")
P_BLANCO_LILA = ("FlorBlanca", "FlorBlanca", "FlorLila")
P_LILA = ("FlorLila", "FlorLila", "FlorLila")
P_LILA_BLANCO = ("FlorLila", "FlorLila", "FlorBlanca")
P_CALIDO = ("FlorCalida", "FlorCalida", "FlorBlanca")
P_CALIDO_PLENO = ("FlorCalida", "FlorCalida", "FlorCalida")
P_BLANCO_CALIDO = ("FlorCalida", "FlorBlanca", "FlorBlanca")   # corazón dorado y lóbulos blancos: la franja media


def paleta(rng, altura, tono):
    """Paleta de un racimo según su altura en la mata (−1 debajo … 1 arriba) y el `tono` de la mata (0 fría, de
    fuera y arriba de la copa; 1 cálida, de dentro y cerca de la luz)."""
    r = rng.random()
    if altura < -0.2:
        return P_CALIDO_PLENO if r < 0.35 + 0.3 * tono else P_CALIDO
    if altura < 0.3:
        return P_CALIDO if r < 0.25 + 0.6 * tono else (P_BLANCO if r < 0.85 else P_BLANCO_LILA)
    calido = 0.05 + 0.45 * tono
    if r < calido:
        return P_CALIDO
    r = (r - calido) / (1.0 - calido)
    # El lila de la pintura es sombra y borde: pocos racimos lila enteros, más puntas lila.
    lila = 0.50 * (1.0 - tono)
    if r < lila * 0.18:
        return P_LILA
    if r < lila * 0.45:
        return P_LILA_BLANCO
    if r < lila + 0.25:
        return P_BLANCO_LILA
    return P_BLANCO


def nucleo_bajo(p, centro, radios, giro, mat, semilla, lados=7):
    """Núcleo de mata barato (4 lados × 7 = 28 triángulos): cuerpo cerrado y aplanado, más ancho arriba que abajo,
    con el borde movido al azar. Va hundido bajo los racimos; solo asoma entre ellos y por debajo."""
    rng = random.Random(semilla * 37 + 1)
    c = Vector(centro)
    rx, ry, rz = radios
    cg, sg = math.cos(giro), math.sin(giro)
    perfil = [(0.0, -1.0), (0.78, -0.45), (1.0, 0.25), (0.0, 0.85)]
    verts = []
    for (r, y) in perfil:
        if r == 0.0:
            verts.append(tuple(c + Vector((0.0, y * ry, 0.0))))
            continue
        for k in range(lados):
            a = 2.0 * math.pi * (k + rng.uniform(-0.15, 0.15)) / lados
            q = rng.uniform(0.85, 1.12)
            x, z = math.cos(a) * rx * r * q, math.sin(a) * rz * r * q
            verts.append(tuple(c + Vector((x * cg + z * sg, y * ry * rng.uniform(0.85, 1.1), -x * sg + z * cg))))
    caras = []
    abajo, anillo1, anillo2, arriba = 0, 1, 1 + lados, 1 + 2 * lados
    for k in range(lados):
        j = (k + 1) % lados
        caras.append([abajo, anillo1 + j, anillo1 + k])
        caras.append([anillo1 + k, anillo1 + j, anillo2 + j, anillo2 + k])
        caras.append([anillo2 + k, anillo2 + j, arriba])
    p.mesh(verts, caras, mat, smooth=True)
    return 4 * lados


def mata(p, centro, radios, semilla, racimos=16, debajo=4, tam=(0.62, 0.86), nucleo=True, tono=0.3,
         nucleo_mat="FlorCalida", giro_mata=0.0, teja=0.9, fuera=None, peso_fuera=0.9):
    """Mata de la copa: cojín aplanado (`radios` = (rx, alto, rz), semiejes) de racimos montados como tejas: los de
    arriba blancos y lila, los del borde blancos o cálidos y, por debajo, `debajo` racimos cálidos que miran al suelo
    (se ven desde abajo, con el gato debajo). `tono` (0–1) calienta la mata entera: las de dentro de la copa, junto a
    la luz, son doradas. El núcleo bajo y cálido es el «interior encendido» que asoma entre racimos. Cada racimo
    sigue la superficie del cojín con la punta hacia fuera y abajo. Con `fuera` (dirección desde el centro de la copa
    hasta la mata) los racimos de arriba y del borde se vuelven además hacia fuera de la copa entera, como en la
    pintura, donde cada estrella mira a quien mira: así no se ven de canto desde los lados ni desde la cámara de la
    pintura. Devuelve los triángulos que añadió."""
    rng = random.Random(semilla * 104729 + 3)
    c = Vector(centro)
    rx, ry, rz = radios
    tris = 0
    if nucleo == "bajo":
        tris += nucleo_bajo(p, tuple(c - Vector((0.0, ry * 0.38, 0.0))), (rx * 0.74, ry * 0.56, rz * 0.74),
                            giro_mata, nucleo_mat, semilla)
    elif nucleo:
        # Núcleo hundido bajo los racimos: solo asoma entre ellos y por debajo, nunca como bola.
        antes = len(p.bm.faces)
        elipsoide(p, tuple(c - Vector((0.0, ry * 0.30, 0.0))), (rx * 0.66, ry * 0.55, rz * 0.66), nucleo_mat,
                  semilla=semilla, relieve=0.22, subdiv=1, frecuencia=2.2)
        tris += len(p.bm.faces) - antes
    luz = tuple(c - Vector((0.0, ry * 1.2, 0.0)))
    cg, sg = math.cos(giro_mata), math.sin(giro_mata)
    dirs = _fib_casquete(racimos, 0.98, -0.38, rng.uniform(0, 6.28))
    dirs += [Vector((d.x, -d.y, d.z)) for d in _fib_casquete(debajo, 0.95, 0.30, rng.uniform(0, 6.28))]
    # Sin la espiral perfecta: cada racimo se corre un poco (en la pintura no van en filas).
    dirs = [(d + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.06, 0.06), rng.uniform(-0.12, 0.12)))).normalized()
            for d in dirs]
    for i, d in enumerate(dirs):
        abajo = i >= racimos
        k = rng.uniform(0.80, 0.98)
        local = Vector((d.x * rx, d.y * ry, d.z * rz)) * k
        local = Vector((local.x * cg + local.z * sg, local.y, -local.x * sg + local.z * cg))
        pos = c + local
        # Normal del elipsoide en ese punto, más tendida hacia arriba: el racimo hace teja sobre el de abajo.
        nrm = Vector((d.x / rx, d.y / ry, d.z / rz))
        nrm = Vector((nrm.x * cg + nrm.z * sg, nrm.y, -nrm.x * sg + nrm.z * cg)).normalized()
        if not abajo:
            nrm = nrm + Vector((0.0, teja * max(0.0, d.y), 0.0))
            if fuera is not None:
                nrm = nrm + Vector(fuera) * peso_fuera
            nrm = nrm.normalized()
        mats = paleta(rng, -1.0 if abajo else d.y, tono)
        # Los de debajo, de cinco lóbulos (se ven menos y cuestan menos).
        tris += racimo(p, tuple(pos), tuple(nrm), rng.uniform(*tam), mats=mats, luz=luz, semilla=semilla * 131 + i,
                       caida=0.42 if d.y < 0.3 else 0.32, lobulos=5 if abajo else None)
    return tris


def ramillete(p, base, direccion, semilla, flores=8, tam=(0.15, 0.22), abierto=0.9,
              mats=("FlorCalida", "FlorBlanca", "FlorBlanca")):
    """Ramillete de `flores` flores estrelladas pequeñas (pétalos estrechos, corazón amarillo) que se abren desde
    `base` hacia `direccion` en un casquete de `abierto` radianes: el arco florido y los nichos. Devuelve los
    triángulos."""
    rng = random.Random(semilla * 613 + 5)
    eje = Vector(direccion).normalized()
    u, v, _n = _marco(eje, 0.0)
    b = Vector(base)
    tris = 0
    for i in range(flores):
        a = i * 2.39996 + rng.uniform(-0.3, 0.3)
        t = math.sqrt((i + 0.5) / flores) * abierto
        d = (eje * math.cos(t) + (u * math.cos(a) + v * math.sin(a)) * math.sin(t)).normalized()
        dist = rng.uniform(0.08, 0.16)
        pos = b + d * dist
        tris += racimo(p, tuple(pos), tuple(d), rng.uniform(*tam), mats=mats, luz=tuple(b - eje * 0.2),
                       lobulos=rng.choice((5, 6)), semilla=semilla * 37 + i, cupula=0.30, caida=0.25, forma="flor")
    return tris


# ---------------------------------------------------------------- ronda 3: hojas grandes en estrella y almohadillas
#
# La copa pintada no es una nube de racimos pequeños: son almohadillas anchas y planas, colocadas en pisos, y cada una
# está hecha de hojas grandes en estrella (de arce, de cinco a siete puntas, 0,5–0,9 m) montadas como tejas, que se
# distinguen una a una en el borde. Blancas rosadas por arriba (lilas lejos de la luz), lilas en el borde y doradas
# por abajo, que es por donde les da la luz de dentro del árbol.

MATERIALS.setdefault("FlorDorada", srgb(248, 214, 150))   # dos caras, emisiva: la cara de abajo de las almohadillas
MATERIALS.setdefault("FlorSombra", srgb(150, 118, 134))    # dos caras, no brilla: el faldón en sombra de cada almohadilla


def contorno_hoja(lobulos, rng, romo=True):
    """Contorno de una hoja en estrella, como lista de (radio, ángulo, lóbulo, tipo) en vuelta. Valles a 0,46 del
    radio, lóbulos anchos en el hombro que se estrechan poco hacia una punta roma y el lóbulo 0 (la punta de la hoja) algo
    más largo que los de junto al rabillo: de lejos se lee estrella, no disco. `romo`: punta roma de dos puntos (cinco
    triángulos por lóbulo) o en pico (cuatro)."""
    paso = 2.0 * math.pi / lobulos
    pts = []
    for i in range(lobulos):
        a = i * paso + rng.uniform(-0.07, 0.07) * paso
        lejos = 0.5 * (1.0 - math.cos(i * paso))          # 0 en la punta de la hoja, 1 junto al rabillo
        largo = (1.0 - 0.16 * lejos) * rng.uniform(0.92, 1.04)
        pts.append((rng.uniform(0.44, 0.52), a - paso / 2.0, i, "v"))
        if romo:
            pts.append((0.88 * largo, a - 0.76 * paso / 2.0, i, "h"))
            pts.append((largo, a - 0.48 * paso / 2.0, i, "p"))
            pts.append((largo * rng.uniform(0.96, 1.0), a + 0.48 * paso / 2.0, i, "p"))
            pts.append((0.88 * largo, a + 0.76 * paso / 2.0, i, "h"))
        else:
            pts.append((0.72 * largo, a - 0.62 * paso / 2.0, i, "h"))
            pts.append((largo, a, i, "p"))
            pts.append((0.72 * largo, a + 0.62 * paso / 2.0, i, "h"))
    return pts


def hoja_estrella(p, centro, normal, hacia, tam, mats, luz, lobulos=None, semilla=0, cupula=0.16, caida=0.30,
                  romo=True, normal_up=0.3):
    """Hoja grande en estrella de `tam` metros de punta a punta: `normal` es hacia dónde mira su cara y `hacia`, hacia
    dónde apunta su lóbulo principal (se proyecta en el plano de la hoja). Algo abombada (`cupula`) y con cada punta
    caída a su manera (`caida`): tiene volumen y se ve por las dos caras, nunca es una tarjeta hacia una cámara.
    `mats` = (centro, lóbulo, punta); `luz`, el centro de las normales «de bola» (el de su almohadilla).
    Devuelve sus triángulos (cinco por lóbulo, cuatro si no es roma)."""
    rng = random.Random(semilla * 7919 + 29)
    if lobulos is None:
        lobulos = rng.choices((5, 6, 7), weights=(0.25, 0.45, 0.30))[0]
    R = tam / 2.0
    n = Vector(normal).normalized()
    h = Vector(hacia)
    h = h - n * h.dot(n)
    if h.length < 1e-4:
        h = n.orthogonal()
    u = h.normalized()
    v = n.cross(u).normalized()
    c = Vector(centro)
    contorno = contorno_hoja(lobulos, rng, romo)
    caidas = [rng.uniform(0.6, 1.4) for _ in range(lobulos)]
    ladeo = rng.uniform(-0.08, 0.08)

    def punto(r, a, k):
        z = cupula * (1.0 - r * r) - caida * caidas[k] * max(0.0, r - 0.4) ** 2 / 0.36 + ladeo * r * math.sin(a)
        return tuple(c + (u * math.cos(a) + v * math.sin(a)) * (r * R) + n * (z * R))

    verts = [tuple(c + n * (cupula * R))] + [punto(r, a, k) for (r, a, k, _t) in contorno]
    caras, mats_cara = [], []
    m_centro, m_lobulo, m_punta = mats
    k = 5 if romo else 4
    for i in range(lobulos):
        b = 1 + k * i
        v1 = 1 + (k * (i + 1)) % (k * lobulos)
        if romo:
            v0, h0, p0, p1, h1 = b, b + 1, b + 2, b + 3, b + 4
            caras += [[0, v0, v1], [v0, h0, h1, v1], [h0, p0, p1, h1]]
        else:
            v0, h0, p0, h1 = b, b + 1, b + 2, b + 3
            caras += [[0, v0, v1], [v0, h0, h1, v1], [h0, p0, h1]]
        mats_cara += [m_centro, m_lobulo, m_punta]
    lamina_mats(p, verts, caras, mats_cara, luz, normal_up=normal_up)
    return k * lobulos


# Paletas de una hoja (centro, lóbulo, punta) según el sitio de la almohadilla. `tono`: 0 lejos de la luz (los pisos de
# fuera y de arriba), 1 junto a la cruz. Arriba, blanco rosado (crema junto a la luz); el lila, solo en el borde.
H_LILA = ("FlorLila", "FlorLila", "FlorLila")
H_BLANCO_LILA = ("FlorBlanca", "FlorLila", "FlorLila")
H_BLANCO_PUNTA = ("FlorBlanca", "FlorBlanca", "FlorLila")
H_BLANCO = ("FlorBlanca", "FlorBlanca", "FlorBlanca")
H_CREMA = ("FlorCalida", "FlorBlanca", "FlorBlanca")
H_CALIDA = ("FlorCalida", "FlorCalida", "FlorBlanca")
H_ORO_PUNTA = ("FlorDorada", "FlorDorada", "FlorCalida")
H_ORO = ("FlorDorada", "FlorDorada", "FlorDorada")
H_SOMBRA = ("FlorSombra", "FlorSombra", "FlorSombra")


def _paleta_hoja(rng, zona, tono, sombra=0.5):
    """Casi todas las hojas son de un solo color (en la pintura el color va por hoja, no por anillos). Arriba, blancas
    rosadas (crema junto a la luz). El lila es sombra: solo en hojas del borde, y más cuanto más da ese lado la
    espalda a la luz de la cruz (`sombra`: 0 mira a la luz, 1 le da la espalda) y más lejos está de ella. Debajo,
    doradas."""
    r = rng.random()
    if zona == "abajo":
        return H_ORO
    lejos = 1.0 if tono < 0.33 else (0.7 if tono < 0.68 else 0.25)
    if zona == "falda":
        # La capa de debajo, por el lado que no mira a la luz, también se queda en lila.
        if r < 0.75 * lejos * sombra:
            return H_LILA
        return H_ORO if rng.random() < 0.8 else H_ORO_PUNTA
    if zona == "arriba":
        # Ronda 5 del árbol: lejos de la luz (los bordes de la copa) un tercio de las hojas lleva la punta lila, como en la
        # pintura (193, 166, 202); en blanco puro, en Unity salían (186, 161, 168), grises. Junto a la cruz, algo más de
        # crema: el centro pintado es (248, 216, 194) y salía blanco rosado (254, 225, 230).
        if tono < 0.33:
            return H_BLANCO if r < 0.6 else (H_BLANCO_PUNTA if r < 0.95 else H_CREMA)
        if tono < 0.68:
            return H_BLANCO if r < 0.9 else H_CREMA
        return H_BLANCO if r < 0.35 else (H_CREMA if r < 0.75 else H_CALIDA)
    # borde
    if r < 0.80 * lejos * sombra:
        return H_LILA if rng.random() < 0.7 else H_BLANCO_LILA
    if tono >= 0.68 and rng.random() < 0.3:
        return H_CREMA
    return H_BLANCO


def almohadilla(p, centro, eje1, eje2, arriba, radios, semilla, tono=0.5, hoja=(0.55, 0.95), detalle=True,
                escala_hoja=1.0, hacia_luz=None, copete=True, en_sombra_total=False):
    """Almohadilla de follaje: masa ancha y plana de hojas grandes en estrella. `centro`; `eje1` y `eje2`, sus dos
    ejes tendidos; `arriba`, su normal (algo vencida hacia fuera de la copa); `radios` = (a, b, t), semiejes a lo largo
    de `eje1` y `eje2` y medio grueso; `hacia_luz`, hacia dónde queda la luz de la cruz (para saber qué borde está en
    sombra). Tres capas de hojas tendidas (nunca colgando: de lado se ve un montón de hojas, no un sombrero):
    - el copete: un montón abombado de hojas menores en el centro, corrido a un lado, que le da cuerpo (las
      almohadillas pintadas son más altas en el centro, no nenúfares);
    - arriba, hojas casi horizontales en espiral hasta el mismo borde, las de dentro más altas (montan sobre las de
      fuera como tejas) y las de fuera vencidas hasta 25°: sus lóbulos, que sobresalen a distinta distancia, dan el
      contorno festoneado. Blancas rosadas (crema con `tono` alto) y, las del borde, con el lila;
    - debajo, a un palmo, otra capa de hojas doradas algo más grandes y más salidas, vencidas 30–40° hacia fuera:
      asoman por el borde bajo la capa blanca (el filo dorado de cada piso de la pintura) y es lo que se ve desde
      abajo.
    Y un núcleo en lente (blanco por arriba, dorado por abajo) para que no se vea a través. `escala_hoja` agranda o
    achica las hojas (menos de 1 en las almohadillas que la pintura enseña de cerca, más en las de dentro y las del
    dorso, que gastan menos triángulos); `copete=False` deja sin copete las de dentro, que no se ven desde arriba.
    Ronda 4 (vista en Unity, cuyo sombreado es de tinta plana con un color de sombra lila oscuro): lo que separa una
    almohadilla de la de detrás es su **faldón en sombra**, una corona de hojas en `FlorSombra` (lila oscuro, no
    brilla) que cuelga bajo el borde con las normales hacia fuera y hacia abajo. Las luces de dentro del árbol
    alumbran ese faldón desde abajo, así que la sombra tiene que venir del color y no del sombreado: con `FlorLila`
    salía rosa claro. `en_sombra_total` deja en `FlorSombra` la almohadilla entera (las de dentro).
    Con `detalle=False`, solo el núcleo a tamaño completo: el bulto de la fase de estructura. Devuelve los
    triángulos."""
    rng = random.Random(semilla * 104729 + 11)
    c = Vector(centro)
    n = Vector(arriba).normalized()
    e1 = Vector(eje1)
    e1 = (e1 - n * e1.dot(n)).normalized()
    e2 = Vector(eje2)
    e2 = e2 - n * e2.dot(n) - e1 * e2.dot(e1)
    e2 = e2.normalized() if e2.length > 1e-4 else n.cross(e1).normalized()
    a, b, t = radios
    # Hojas mayores en las almohadillas grandes: las mismas hojas por almohadilla, más o menos.
    k_hoja = max(0.9, min(1.15, math.sqrt(a * b) / 0.75)) * escala_hoja
    hoja = (hoja[0] * k_hoja, hoja[1] * k_hoja)
    medio = 0.5 * (hoja[0] + hoja[1])
    a2, b2 = max(0.25, a - 0.30 * medio), max(0.25, b - 0.30 * medio)
    luz = c - n * (1.6 * t + 0.9 * min(a, b))
    # Centro de las normales de lo que está en sombra: por encima de la almohadilla, así miran hacia fuera y abajo.
    luz_sombra = c + n * (2.5 * t + 0.5 * min(a, b))
    tris = 0

    # El contorno no es una elipse: se sale y se mete por lados (ninguna almohadilla pintada es un disco).
    f_a, f_b = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.0, 2.0 * math.pi)
    k_irr = 1.0 if detalle else 0.0

    f_c = rng.uniform(0.0, 2.0 * math.pi)
    L = Vector(hacia_luz).normalized() if hacia_luz is not None else None

    def contorno(al):
        return 1.0 + k_irr * (0.28 * math.sin(2.0 * al + f_a) + 0.20 * math.sin(3.0 * al + f_b)
                              + 0.10 * math.sin(5.0 * al + f_c))

    def en_sombra(o):
        return 0.5 if L is None else max(0.0, min(1.0, 0.25 - o.dot(L)))

    def en_planta(al, rho):
        return (e1 * (math.cos(al) * a2) + e2 * (math.sin(al) * b2)) * (rho * contorno(al))

    def fuera(al):
        d = e1 * (math.cos(al) * b2) + e2 * (math.sin(al) * a2)
        return d.normalized()

    # Núcleo en lente de ocho gajos: cumbre, anillo a media ladera, borde y panza.
    lados = 8
    f0 = rng.uniform(0.0, 2.0 * math.pi)
    # En la fase de estructura el núcleo es el bulto entero (a × b × t); con hojas, queda metido bajo ellas.
    na, nb, k_alto, k_medio, k_panza = (a, b, 0.95, 0.78, 0.95) if not detalle else (0.74 * a2, 0.74 * b2, 0.35, 0.25, 0.75)
    cumbre = c + n * (t * k_alto)
    panza = c - n * (t * k_panza)
    medio_a, borde = [], []
    for k in range(lados):
        al = f0 + 2.0 * math.pi * k / lados
        d = (e1 * (math.cos(al) * na) + e2 * (math.sin(al) * nb)) * rng.uniform(0.9, 1.1) * contorno(al)
        medio_a.append(c + d * 0.56 + n * (t * k_medio))
        borde.append(c + d - n * (t * 0.15 if detalle else 0.0))
    m_arriba = "FlorBlanca" if tono < 0.8 else "FlorCalida"
    verts = [tuple(cumbre)] + [tuple(q) for q in medio_a] + [tuple(q) for q in borde]
    caras = []
    for k in range(lados):
        j = (k + 1) % lados
        caras.append([0, 1 + k, 1 + j])
        caras.append([1 + k, 1 + lados + k, 1 + lados + j, 1 + j])
    lamina_mats(p, verts, caras, [m_arriba] * len(caras), tuple(luz), normal_up=0.3)
    verts = [tuple(panza)] + [tuple(q) for q in borde]
    caras = [[0, 1 + (k + 1) % lados, 1 + k] for k in range(lados)]
    lamina_mats(p, verts, caras, ["FlorDorada"] * len(caras), tuple(c + n * t), normal_up=0.0)
    tris += 4 * lados
    if not detalle:
        return tris

    def tam():
        return rng.uniform(*hoja)

    # Arriba: hojas tendidas en espiral hasta el borde; las de dentro, más altas.
    n_arriba = max(5, round(1.3 * math.pi * a * b / (0.43 * medio * medio)))
    for i in range(n_arriba):
        rho = math.sqrt((i + 0.5) / n_arriba) * rng.uniform(0.86, 1.16)
        al = f0 + i * 2.39996
        o = fuera(al)
        pos = c + en_planta(al, rho) + n * (t * (0.25 + 0.55 * (1.0 - min(1.0, rho) ** 2)) + (i % 3 - 1) * 0.07)
        nr = (n + o * (0.44 * min(1.0, rho)) + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12),
                                                         rng.uniform(-0.12, 0.12)))).normalized()
        giro = rng.uniform(-1.1, 1.1)
        hacia = o * math.cos(giro) + n.cross(o) * math.sin(giro)
        zona = "borde" if rho > 0.80 else "arriba"
        mats = H_SOMBRA if en_sombra_total else _paleta_hoja(rng, zona, tono, en_sombra(o))
        lila = mats[1] in ("FlorLila", "FlorSombra")
        tris += hoja_estrella(p, tuple(pos), tuple(nr), tuple(hacia), tam(), mats, tuple(luz_sombra if lila else luz),
                              semilla=semilla * 131 + i, cupula=0.12, caida=0.18, normal_up=0.0 if lila else 0.3)
    # El faldón en sombra: hojas lilas que cuelgan bajo el borde, mirando hacia fuera y abajo. Junto a la cruz, por el
    # lado que mira a la luz, doradas (el filo dorado de los pisos de la mitad baja de la pintura).
    per = math.pi * (3.0 * (a2 + b2) - math.sqrt((3.0 * a2 + b2) * (a2 + 3.0 * b2)))
    n_faldon = max(6, round(per / (0.38 * medio))) if not en_sombra_total else 0
    f1 = rng.uniform(0.0, 2.0 * math.pi)
    for i in range(n_faldon):
        al = f1 + 2.0 * math.pi * (i + rng.uniform(-0.25, 0.25)) / n_faldon
        o = fuera(al)
        vence = math.radians(rng.uniform(100.0, 125.0))
        pos = c + en_planta(al, rng.uniform(0.90, 1.0)) - n * (t * rng.uniform(0.45, 0.95))
        nr = n * math.cos(vence) + o * math.sin(vence)
        lado = n.cross(o) * rng.uniform(-0.3, 0.3)
        dorada = tono >= 0.62 and en_sombra(o) < 0.5 and not en_sombra_total
        tris += hoja_estrella(p, tuple(pos), tuple(nr), tuple(o * 0.25 - n + lado), tam() * 0.55,
                              H_ORO if dorada else H_SOMBRA, tuple(luz_sombra), lobulos=4 + i % 2,
                              semilla=semilla * 157 + 300 + i,
                              cupula=0.12, caida=0.25, romo=False, normal_up=0.0)
    # El copete: hojas menores amontonadas en el centro (algo corrido), abombado.
    n_copete = max(3, round(0.42 * n_arriba)) if copete else 0
    al_c = rng.uniform(0.0, 2.0 * math.pi)
    centro_c = c + en_planta(al_c, 0.20)
    alto_c = t * rng.uniform(0.9, 1.25)
    for i in range(n_copete):
        rho = 0.50 * math.sqrt((i + 0.5) / n_copete)
        al = f0 + 0.7 + i * 2.39996
        o = fuera(al)
        cae = (rho / 0.50) ** 2
        pos = centro_c + en_planta(al, rho) + n * (t * 0.85 + alto_c * (1.0 - cae) + (i % 2) * 0.04)
        nr = (n + o * (1.05 * rho / 0.50) + Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1),
                                                     rng.uniform(-0.1, 0.1)))).normalized()
        giro = rng.uniform(-1.1, 1.1)
        hacia = o * math.cos(giro) + n.cross(o) * math.sin(giro)
        tris += hoja_estrella(p, tuple(pos), tuple(nr), tuple(hacia), tam() * 0.70, _paleta_hoja(rng, "arriba", tono),
                              tuple(luz), lobulos=rng.choice((5, 6, 6)), semilla=semilla * 151 + 200 + i, cupula=0.16,
                              caida=0.22, romo=False)
    # Debajo: la capa dorada, más salida y más vencida, que asoma por el borde.
    # (Solo junto a la luz: lejos de ella, debajo del borde manda el faldón en sombra.)
    n_falda = max(3, round(0.55 * n_arriba)) if (tono >= 0.45 and not en_sombra_total) else 0
    for i in range(n_falda):
        # Lejos de la luz la capa dorada queda metida bajo la blanca (solo se ve desde abajo); junto a la cruz
        # sobresale: es el filo dorado de los pisos de la mitad baja de la pintura.
        rho = (0.40 + (0.22 + 0.46 * tono) * math.sqrt((i + 0.5) / n_falda)) * rng.uniform(0.95, 1.05)
        al = f0 + 1.1 + i * 2.39996
        o = fuera(al)
        vence = math.radians(18.0 + 20.0 * tono + rng.uniform(-6.0, 6.0))
        pos = c + en_planta(al, rho) - n * (t * (0.55 + 0.40 * min(1.0, rho)))
        nr = n * math.cos(vence) + o * math.sin(vence)
        giro = rng.uniform(-0.7, 0.7)
        hacia = o * math.cos(giro) + n.cross(o) * math.sin(giro)
        tris += hoja_estrella(p, tuple(pos), tuple(nr), tuple(hacia), tam() * (0.95 + 0.13 * tono),
                              _paleta_hoja(rng, "falda", tono, en_sombra(o)),
                              tuple(c + n * (2.0 * t)), lobulos=rng.choice((5, 5, 6)), semilla=semilla * 139 + 90 + i,
                              cupula=0.10, caida=0.22, romo=False, normal_up=0.0)
    # Y tres o cuatro hojas doradas boca abajo que tapan la panza del núcleo: desde debajo de la copa no se ve
    # ningún plano liso, solo hojas.
    n_abajo = 3 if a * b < 0.9 else 4
    for i in range(n_abajo):
        al = f0 + 2.0 + 2.0 * math.pi * i / n_abajo
        pos = c + en_planta(al, 0.30) - n * (t * (0.92 + 0.06 * (i % 2)))
        nr = (-n + fuera(al) * 0.25).normalized()
        tris += hoja_estrella(p, tuple(pos), tuple(nr), tuple(fuera(al)), tam() * 1.1, H_ORO, tuple(c + n * t), lobulos=5,
                              semilla=semilla * 149 + 130 + i, cupula=0.10, caida=0.18, romo=False, normal_up=0.0)
    return tris


# ---------------------------------------------------------------- estudio: racimos junto a det-arbol-copa.jpg

if __name__ == "__main__":
    # Un tramo de copa como el del recorte: tres matas solapadas sobre una rama, de 15 a 20 racimos a la vista cada
    # una, y una cuarta mata suelta abajo, cálida, como las que cuelgan junto al tronco.
    MATERIALS.setdefault("CortezaBlanca", srgb(190, 165, 160))
    est = piece("Estudio_Racimos")
    tubo(est, [(-2.6, 1.0, 0.4), (-1.2, 1.25, 0.2), (0.0, 1.45, 0.0), (1.4, 1.9, -0.1), (2.6, 2.3, 0.1)],
         [0.16, 0.13, 0.11, 0.08, 0.05], "CortezaBlanca", segmentos=7)
    mata(est, (-1.5, 1.55, 0.3), (1.35, 0.42, 1.0), semilla=1, racimos=18, debajo=4, tono=0.15)
    mata(est, (0.6, 2.05, 0.0), (1.45, 0.45, 1.05), semilla=2, racimos=19, debajo=4, tono=0.1)
    mata(est, (2.2, 1.55, -0.6), (1.1, 0.40, 0.85), semilla=3, racimos=15, debajo=3, tono=0.5)
    mata(est, (-0.2, 0.75, -0.9), (1.0, 0.36, 0.8), semilla=4, racimos=14, debajo=4, tono=0.9)
    for i in range(3):
        racimo(est, (-2.9 + i * 2.6, 0.2, 1.4), (0.0, 1.0, -0.4), 0.8, semilla=50 + i, lobulos=5 + i)
    ramillete(est, (0.0, 0.1, 2.4), (0.0, 1.0, -0.6), semilla=9, flores=9)
    termina(collection_name="CorazonFlor", fondo=(0.035, 0.06, 0.08))
