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
- `mata_flor` (ronda 6): la almohadilla de la copa del árbol, una mata de «manos» de flor en gradas; `mano` es su
  pieza mínima. Sustituye a `almohadilla` (rondas 3 a 5).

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


# ---------------------------------------------------------------- ronda 6: matas de manos de flor
#
# Las almohadillas de las rondas 3 a 5 (`almohadilla`, arriba; se conserva para el prototipo de comparación) eran láminas
# lisas de hojas grandes que en el juego se fundían en una mancha lila con motas amarillas. La copa pintada son racimos de
# flores pequeñas y sueltas. Medido en la pintura (39–40 px por metro en la copa, que mide 19,2 m):
#   · la «flor» es una mano, como una hoja de roble: una palma ancha con 5 a 7 dedos cortos y romos en abanico, de
#     0,43–0,71 m de punta a punta; cada dedo, 0,10–0,13 m de ancho, de lados paralelos y punta redonda;
#   · una almohadilla es una mata suelta de 5 a 9 manos a la vista (1,15–2,0 m de ancho, 0,56–1,37 de alto) en dos o
#     tres filas: las de arriba con los dedos hacia arriba, las de abajo hacia abajo, cada una tapando un tercio de su vecina;
#   · el borde de la mata lo dibujan los dedos y entre mata y mata se ve el fondo o una rama;
#   · tres tonos por mata (luz, medio y la sombra entre manos), y el tono de la mata entera según su distancia a la luz.
# El prototipo, lo que se probó y no vale, y las comparaciones con la pintura: `Art/scripts/corazon_copa_prototipo.py` y
# `Art/CorazonBlanco/region/arbol/prototipo-ronda6/`. En resumen: una cúpula de hojas tendidas con el cuerpo oscuro (la de
# los árboles del bosque) en blanco da una bola morada; las manos en roseta desde el centro se ven de punta; los dedos en
# cuña se leen como asteriscos; un tono distinto en cada mano vecina, como un mosaico.

RADIO_MANO = 0.29               # del centro de la palma a la yema del dedo de en medio: manos de 0,50–0,67 m
PALMA = 0.56                    # radio de la palma, en radios de la mano: de ahí nacen los dedos, pegados unos a otros

# Tintas: (clave, normales hacia abajo). Una cara con las normales hacia abajo no recibe el cielo y se queda con un tercio
# de la luz alta de la copa. Papeles de las cinco claves desde la ronda 6 (los colores, en SandboxBuilder.CorazonKit.cs):
#   FlorBlanca  manos de delante de las matas templadas (blanco rosado) y alguna suelta en las cálidas;
#   FlorLila    manos de delante de las matas frías (los lados de la copa);
#   FlorCalida  manos de delante de las matas cálidas (crema);
#   FlorDorada  el faldón y la panza de las matas cálidas;
#   FlorSombra  hacia abajo, el tambor de todas las matas (la sombra entre manos); hacia arriba, las manos de detrás de
#               todas (junto al tronco la luz la vuelve melocotón; a los lados se queda en lila oscuro).
# Las manos de delante y las de detrás van en claves distintas: en la pintura la sombra de una flor es de otro color (más
# rosa, más saturado), no la misma flor con menos luz, y a los lados de la copa casi no llega luz. Probado en Unity y
# descartado para las de detrás de las templadas: FlorLila (lo alto de la copa era un mosaico de blanco y lila azulado)
# y FlorBlanca con las normales hacia abajo (apenas se distinguía de las de delante: una masa lisa).
BLANCO = ("FlorBlanca", False)
ROSA = ("FlorBlanca", True)
SOMBRA = ("FlorSombra", True)
ORO = ("FlorDorada", False)
ORO_BAJO = ("FlorDorada", True)
# La paleta de una mata según su zona: con qué tinta van sus manos de delante, las de detrás, el faldón y la panza, y la
# de alguna mano suelta del faldón. En la pintura el tono va por la distancia a la luz del tronco: cálido y brillante
# dentro y abajo, lila en el borde de fuera y arriba a la izquierda. La zona de cada mata la decide corazon_arbol.py.
PALETAS = {
    "calida": dict(frente=("FlorCalida", False), detras=("FlorSombra", False), faldon=ORO, panza=ORO, otra=BLANCO),
    "templada": dict(frente=BLANCO, detras=("FlorSombra", False), faldon=BLANCO, panza=SOMBRA, otra=ROSA),
    "fria": dict(frente=("FlorLila", False), detras=("FlorSombra", False), faldon=("FlorLila", False), panza=SOMBRA, otra=("FlorSombra", False)),
}


def _marco_mano(normal, punta):
    """Base ortonormal (n, t, s): n la normal, t la punta proyectada en el plano."""
    n = Vector(normal).normalized()
    t = Vector(punta)
    t = t - n * t.dot(n)
    t = t.normalized() if t.length > 1e-5 else n.orthogonal().normalized()
    return n, t, n.cross(t).normalized()


def _girar(v, eje, grados):
    a = math.radians(grados)
    e = Vector(eje).normalized()
    v = Vector(v)
    return v * math.cos(a) + e.cross(v) * math.sin(a) + e * (e.dot(v) * (1.0 - math.cos(a)))


def malla_tintas(p, verts, caras, tintas, nc, nc_sombra):
    """Láminas con una tinta por cara. Las caras de una tinta «a la luz» llevan las normales de la cúpula de su mata
    (salen de `nc`, un punto bajo su centro); las de una tinta «hacia abajo», normales que salen de `nc_sombra`, un punto
    muy por encima. Cada grupo lleva sus propios vértices (la normal va por vértice) y cada cara se ordena hacia fuera."""
    B = [U(*p.T(tuple(v))) for v in verts]
    c_luz, c_sombra = U(*p.T(tuple(nc))), U(*p.T(tuple(nc_sombra)))
    grupos = {}
    for cara, tinta in zip(caras, tintas):
        grupos.setdefault(tinta, []).append(cara)
    for (mat, abajo), lista in grupos.items():
        c = c_sombra if abajo else c_luz
        vs = {}
        for i in {i for cara in lista for i in cara}:
            bv = p.bm.verts.new(B[i])
            n = B[i] - c
            bv[p.nrm] = n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))
            bv[p.has_nrm] = 1
            vs[i] = bv
        indice = p.slot(mat)
        for cara in lista:
            n = (B[cara[1]] - B[cara[0]]).cross(B[cara[2]] - B[cara[0]])
            medio = sum((B[i] for i in cara), Vector()) / len(cara)
            orden = list(cara) if n.dot(medio - c_luz) >= 0.0 else list(reversed(cara))
            try:
                f = p.bm.faces.new([vs[i] for i in orden])
            except ValueError:
                continue
            f.material_index = indice
            f.smooth = True


def mano(p, centro, normal, punta, radio, tinta, nc, nc_sombra, rng, dedos=6, abre=270.0, copa=0.16, caida=0.28, corta=0.22,
         roma=True, grueso=1.0):
    """Una mano de flor, como las pintadas: una palma (`PALMA` del radio) de la que salen `dedos` dedos en un abanico de
    `abre` grados, de `radio` metros del centro a la yema del dedo de en medio. `normal`, hacia dónde mira su cara;
    `punta`, hacia dónde apunta ese dedo; los de los lados son hasta un `corta` más cortos y por detrás queda la muñeca.
    Cada dedo es de lados PARALELOS (tan ancho en la yema como en el arranque, 0,10–0,13 m) y acaba en redondo: tres
    puntos en la yema (seis triángulos por dedo; cuatro con `roma=False`, en pico, para lo que queda detrás). Los dedos
    nacen pegados en el borde de la palma y la muesca entre dos se abre hacia fuera. Con dedos en cuña (estrechos en el
    arranque) la mano se lee como un asterisco o un engranaje, no como una mano. Acucharada (`copa`) y con cada dedo
    caído a su manera (`caida`): de canto no es una raya. `tinta`: una tinta fija, o una función `tinta(punto, parte)`
    con parte «palma», «dedo» o «yema». Devuelve sus triángulos."""
    n, t, s = _marco_mano(normal, punta)
    c = Vector(centro)
    abre = math.radians(abre)
    paso = abre / dedos
    medio = paso / 2.0

    def alza(q, cae):
        r = (q - c).length / radio
        return q + n * ((copa * (1.0 - r * r) - cae * max(0.0, r - 0.4) ** 2 / 0.36) * radio)

    def polar(r, ang):
        return c + (t * math.cos(ang) + s * math.sin(ang)) * (r * radio)

    verts = [c + n * (copa * radio)]
    valles = [len(verts) + k for k in range(dedos + 1)]
    for k in range(dedos + 1):
        ang = -abre / 2.0 + k * paso
        verts.append(alza(polar(PALMA * (0.85 if k in (0, dedos) else rng.uniform(0.94, 1.06)), ang), caida * 0.5))
    semi = PALMA * radio * math.sin(medio) * grueso           # medio ancho del dedo, en metros
    arranques, yemas = [], []
    for i in range(dedos):
        ang = -abre / 2.0 + (i + 0.5) * paso
        lejos = abs(ang) / (abre / 2.0)
        largo = radio * (1.0 - corta * lejos ** 1.5) * rng.uniform(0.9, 1.08)
        cae = caida * rng.uniform(0.5, 1.5)
        ang = ang + rng.uniform(-0.10, 0.10) * paso
        eje = t * math.cos(ang) + s * math.sin(ang)
        lado = s * math.cos(ang) - t * math.sin(ang)
        w = semi * rng.uniform(0.95, 1.12)
        arranques.append(len(verts))
        verts.append(alza(c + eje * (0.80 * largo) - lado * w, cae))
        if roma:
            verts.append(alza(c + eje * (0.95 * largo) - lado * (0.62 * w), cae))
            verts.append(alza(c + eje * largo, cae))
            verts.append(alza(c + eje * (0.95 * largo) + lado * (0.62 * w), cae))
        else:
            verts.append(alza(c + eje * largo, cae))
        verts.append(alza(c + eje * (0.80 * largo) + lado * w, cae))
        yemas.append(c + eje * largo)
    fija = not callable(tinta)
    caras = [[0, valles[-1], valles[0]]]
    tintas = [tinta if fija else tinta(c, "palma")]
    for i in range(dedos):
        v0, v1, b = valles[i], valles[i + 1], arranques[i]
        t_palma = tinta if fija else tinta(c, "palma")
        t_dedo = tinta if fija else tinta(yemas[i], "dedo")
        t_yema = tinta if fija else tinta(yemas[i], "yema")
        if roma:
            h0, p0, pc, p1, h1 = b, b + 1, b + 2, b + 3, b + 4
            caras += [[0, v0, v1], [v0, h0, h1], [v0, h1, v1], [h0, p0, pc], [h0, pc, p1], [h0, p1, h1]]
            tintas += [t_palma, t_dedo, t_dedo, t_yema, t_yema, t_yema]
        else:
            h0, pc, h1 = b, b + 1, b + 2
            caras += [[0, v0, v1], [v0, h0, h1], [v0, h1, v1], [h0, pc, h1]]
            tintas += [t_palma, t_dedo, t_dedo, t_yema]
    malla_tintas(p, verts, caras, tintas, nc, nc_sombra)
    return (6 if roma else 4) * dedos + 1


def _festones(semilla, fuerza=1.0):
    """Contorno de la mata en planta: se mete y se sale por lados; g(ángulo) ≤ 1."""
    rng = random.Random(semilla * 911 + 5)
    f2, f3, f5 = (rng.uniform(0.0, 2.0 * math.pi) for _ in range(3))

    def cruda(al):
        return 1.0 + fuerza * (0.14 * math.sin(2.0 * al + f2) + 0.10 * math.sin(3.0 * al + f3) + 0.06 * math.sin(5.0 * al + f5))
    tope = max(cruda(2.0 * math.pi * k / 90.0) for k in range(90))
    return lambda al: cruda(al) / tope


def _dentro(q, otra, k=1.0):
    c, r = otra
    return ((q[0] - c[0]) / (r[0] * k)) ** 2 + ((q[1] - c[1]) / (r[1] * k)) ** 2 + ((q[2] - c[2]) / (r[2] * k)) ** 2 < 1.0


def _tapada(q, otras):
    """Cuánto queda `q` debajo de otra mata (0 nada, 1 de lleno)."""
    peor = 0.0
    for (c, r) in otras:
        sube = c[1] - q[1]
        if sube < 0.25 * r[1] or sube > 2.0:
            continue
        e = math.hypot((q[0] - c[0]) / r[0], (q[2] - c[2]) / r[2])
        if e < 1.0:
            peor = max(peor, min(1.0, (1.0 - e) / 0.4))
    return peor


CARA = 32.0                     # grados sobre la horizontal a los que mira la cara de cada mano de las gradas
COLUMNA = 1.5                   # separación entre manos de una misma fila, en radios de mano (0,43 m): se montan un quinto
HACIA_FUERA = 0.4               # cuánto se vuelven las manos hacia el eje corto de la mata (hacia fuera y hacia dentro de la copa)
GRADA = (0.30, 0.22)            # lo que cada grada se mete hacia el centro y lo que sube sobre la de delante (m)


def mata_flor(p, base, e1, e2, arriba, radios, semilla, zona="templada", otras=(), radio=RADIO_MANO, nivel=0, cuenta=None):
    """Una almohadilla de la copa: una mata de manos de flor en gradas. `base`, el centro de su borde (donde nacen las
    manos del faldón); `e1` y `e2`, sus dos ejes tendidos; `arriba`, su normal (algo vencida hacia fuera de la copa);
    `radios` = (a, b): hasta dónde llegan las yemas a lo largo de `e1` y de `e2`.

    En la pintura una mata son pocas manos grandes, de cara, en dos o tres filas: la de abajo con los dedos hacia abajo,
    las de arriba con los dedos hacia arriba, y cada una tapa un tercio de su vecina. Aquí eso se hace para cualquier
    lado, no para una cámara:
      · cuerpo: un tambor cerrado y en sombra (FlorSombra) que llena el centro; de él solo se ven rendijas entre mano
        y mano. No llega a las yemas: por fuera de él, entre dedo y dedo se ve el fondo;
      · faldón: una fila de manos alrededor del pie del tambor, una cada 0,43 m, con los dedos hacia fuera y hacia
        abajo; doradas (FlorDorada) en las matas bajas o de junto a la cruz, blancas con las normales hacia abajo en las
        demás (el juego las da un punto más rosadas que las de arriba);
      · gradas: de una a tres filas por encima, cada una 0,30 m más adentro y 0,22 más arriba, con los dedos hacia
        arriba; la última, casi de pie: sus dedos son el borde de arriba de la mata;
      · entre el faldón y la primera grada, pegada al tambor, una fila de manos en el tono medio con los dedos de lado:
        las manos «de detrás», que tapan casi todo el tambor;
      · en el centro, dos o tres manos medio levantadas que cierran la mata por arriba;
      · sueltas: dos manos en cada punta del eje largo, con los dedos hacia fuera.
    Todas las manos de las filas miran hacia SU lado de la mata, `CARA` grados sobre la horizontal: la cámara de la
    pintura mira con 20° y la de juego con 35°, así que las del lado de quien mira se ven de lleno, sea cual sea ese lado
    (las de los costados, vistas de canto, se vuelven algo hacia el eje corto: `HACIA_FUERA`). El tono va por fila, no
    por mano. Ninguna mano mira a una cámara: de lado y por detrás la mata es igual.
    `zona`: «calida», «templada» o «fria», la paleta de la mata (`PALETAS`). `otras`: las demás matas [(centro, (rx, ry, rz))]: no se ponen manos
    dentro de ellas, y lo que queda debajo de otra pierde las gradas. `nivel`: 0, la mata entera (las medidas en la
    pintura); 1, más rala, con la fila de detrás en pico y sin sueltas (las del dorso); 2, solo faldón y una grada, en
    pico (las de dentro de la copa, que se ven a trozos entre las demás). `cuenta`: diccionario donde suma manos por
    fila. Devuelve los triángulos."""
    rng = random.Random(semilla * 7919 + 61)
    c = Vector(base)
    n = Vector(arriba).normalized()
    e1 = Vector(e1)
    e1 = (e1 - n * e1.dot(n)).normalized()
    e2 = Vector(e2)
    e2 = e2 - n * e2.dot(n) - e1 * e2.dot(e1)
    e2 = e2.normalized() if e2.length > 1e-4 else n.cross(e1).normalized()
    a, b = radios[0], radios[1]
    ancho = 0.5 * (a + b)
    feston = _festones(semilla, 0.6)
    antes = len(p.bm.faces)
    cuenta = cuenta if cuenta is not None else {}
    pal = PALETAS[zona]
    # El pie del tambor: las palmas del faldón nacen ahí, y sus yemas llegan a los semiejes medidos.
    pa, pb = max(0.28, a - 0.62 * radio), max(0.28, b - 0.62 * radio)
    # Gradas: (lo que se mete, altura) de cada fila de arriba, mientras quede sitio.
    gradas = [(0.08, GRADA[1] + 0.03)]
    while min(pa, pb) - gradas[-1][0] - GRADA[0] > 0.20 and len(gradas) < (3 if nivel < 2 else 1):
        gradas.append((gradas[-1][0] + GRADA[0], gradas[-1][1] + GRADA[1]))
    cima = gradas[-1][1] + 0.10
    nc_arriba = c - n * (1.0 * ancho)
    nc_sombra = c + n * (2.5 * max(a, b))
    nc_abajo = c + n * (0.8 * ancho + cima)

    def en_planta(al, ra, rb):
        return e1 * (math.cos(al) * ra) + e2 * (math.sin(al) * rb)

    # ---- Cuerpo: tambor cerrado, en sombra. Panza dorada donde llega la luz de abajo.
    lados = 8
    fase = rng.uniform(0.0, 2.0 * math.pi)
    angulos = [fase + 2.0 * math.pi * (i + rng.uniform(-0.15, 0.15)) / lados for i in range(lados)]
    pie = [c + en_planta(al, pa * 0.82, pb * 0.82) * feston(al) - n * 0.06 for al in angulos]
    k_alto = max(0.35, (min(pa, pb) - gradas[-1][0] - 0.08) / min(pa, pb))
    hombro = [c + en_planta(al, pa * k_alto, pb * k_alto) * feston(al) + n * (cima - 0.06) for al in angulos]
    verts = pie + hombro + [c + n * (cima + 0.04)]
    caras = []
    for i in range(lados):
        j = (i + 1) % lados
        caras += [[i, j, lados + j], [i, lados + j, lados + i], [lados + i, lados + j, 2 * lados]]
    medio = pal["detras"]
    malla_tintas(p, verts, caras, [SOMBRA, SOMBRA, medio] * lados, nc_arriba, nc_sombra)
    panza = pal["panza"]
    malla_tintas(p, pie + [c - n * 0.20], [[i, (i + 1) % lados, lados] for i in range(lados)], [panza] * lados, nc_abajo, nc_sombra)

    def fila(nombre, mete, sube, apunta_a, tinta, k_radio=1.0, roma=True, paso=COLUMNA, luz=nc_arriba, alta=False, media=False,
             cara=CARA, otra=None, falta=0.0, tope=None):
        """Una fila de manos alrededor de la mata, `mete` metros hacia dentro del pie y a la altura `sube`. `apunta_a`:
        −1 dedos abajo, +1 arriba, 0 de lado. Con `media`, pegada al tambor (es la fila de detrás). `otra`: (tinta,
        cuántas de cada diez la llevan), para que dos manos vecinas no sean siempre del mismo tono. `falta`: qué parte
        de las manos no se pone (la mata no es una rueda: le faltan manos y las que hay no están a la misma distancia)."""
        ra, rb = max(0.12, pa - mete), max(0.12, pb - mete)
        per = math.pi * (3.0 * (ra + rb) - math.sqrt((3.0 * ra + rb) * (ra + 3.0 * rb)))
        cuantas = max(3, int(round(per / (paso * radio * k_radio))))
        if tope:
            cuantas = min(cuantas, tope)
        fase = rng.uniform(0.0, 2.0 * math.pi)
        for i in range(cuantas):
            al = fase + 2.0 * math.pi * (i + rng.uniform(-0.2, 0.2)) / cuantas
            fuera = en_planta(al, rb, ra).normalized()                      # la normal de la elipse en ese punto
            sale = 0.0 if media else rng.uniform(-0.05, 0.18)
            pos = c + en_planta(al, ra, rb) * feston(al) + fuera * sale + n * (sube + rng.uniform(-0.07, 0.07))
            # Las matas son pisos tendidos a lo largo del contorno de la copa y se miran sobre todo de través: las manos
            # de los extremos se vuelven un poco hacia el eje corto, para que desde fuera de la copa no queden de canto.
            fuera = (fuera + e2 * (HACIA_FUERA * (1.0 if fuera.dot(e2) >= 0.0 else -1.0))).normalized()
            fuera = _girar(fuera, n, rng.uniform(-20.0, 20.0))
            ca = math.radians(cara + rng.uniform(-12.0, 12.0))
            mira = fuera * math.cos(ca) + n * math.sin(ca)
            arriba_en_plano = (n - mira * n.dot(mira)).normalized()
            if apunta_a == 0:
                apunta = n.cross(fuera) * rng.choice((-1.0, 1.0)) + arriba_en_plano * rng.uniform(-0.4, 0.4)
            else:
                apunta = _girar(arriba_en_plano * apunta_a, mira, rng.uniform(-35.0, 35.0))
            talla = rng.uniform(0.82, 1.14)
            # El tono va por fila (por altura en la mata), como en la pintura; solo alguna mano suelta lleva otro. Con un
            # tono distinto en cada mano vecina la mata se vuelve un mosaico.
            esta = otra[0] if (otra is not None and rng.random() < otra[1]) else tinta
            if rng.random() < falta:
                continue
            if any(_dentro(pos, o, 0.75) for o in otras):
                continue
            if alta and _tapada(pos, otras) > 0.35:
                continue
            mano(p, pos + mira * (0.02 if media else 0.07), mira, apunta, radio * k_radio * talla, esta, luz,
                 nc_sombra, rng, dedos=rng.choice((5, 6, 6, 7)) if roma else rng.choice((5, 6)), copa=0.10, caida=0.16, corta=0.36,
                 roma=roma, abre=rng.uniform(245.0, 295.0))
            cuenta[nombre] = cuenta.get(nombre, 0) + 1

    paso = (COLUMNA, 1.8, 2.0)[nivel]
    # El faldón mira más de frente (20°): las manos del lado de atrás, que asoman por encima de la mata, se ven así como
    # manos y no como láminas de canto.
    fila("faldon", 0.0, 0.0, -1, pal["faldon"], luz=nc_abajo, falta=0.12, otra=(pal["otra"], 0.15),
         paso=paso, roma=nivel < 2, cara=20.0)
    if nivel < 2:
        # La fila de detrás tapa casi todo el tambor: de él solo quedan a la vista rendijas, que son la sombra entre manos.
        fila("detras", 0.05, 0.13, 0, medio, k_radio=1.05, paso=1.5 if nivel == 0 else 2.0, media=True, roma=nivel == 0)
    for k, (mete, sube) in enumerate(gradas):
        # La grada de arriba, más de pie: sus dedos son el borde de arriba de la mata.
        # Y más rala (una cada 0,55 m): entre mano y mano de la última fila se ve el cielo, como en el borde pintado.
        ultima = k == len(gradas) - 1
        fila("grada", mete, sube, 1, pal["frente"], alta=True, otra=(medio, 0.15), falta=0.12, cara=18.0 if ultima else CARA,
             paso=max(paso, 1.9) if ultima else paso, roma=nivel < 2)
        if k > 0 and nivel == 0:
            # En las matas grandes, otra fila de detrás entre grada y grada: tapa la ladera del tambor.
            fila("detras", mete - 0.5 * GRADA[0], sube - 0.5 * GRADA[1] + 0.02, 0, medio, k_radio=1.05, paso=1.6, media=True, alta=True)
    if nivel < 2:
        # Y en el centro, dos o tres manos medio levantadas que tapan la tapa del tambor para quien mira desde arriba.
        fila("centro", min(pa, pb) - 0.13, cima + 0.02, 1, pal["frente"], alta=True, paso=1.2, cara=52.0, tope=3 if nivel == 0 else 2)
    # ---- Sueltas: dos manos en cada punta del eje largo, con los dedos hacia fuera, una mirando a cada lado. Son las
    # que en la pintura alargan la mata por los extremos; sin ellas la mata es una bola.
    for lado in ((-1.0, 1.0) if nivel == 0 else ()):
        for mira_a in (-1.0, 1.0):
            if rng.random() < 0.2:
                continue
            pos = c + e1 * (lado * (pa + rng.uniform(0.08, 0.26))) + e2 * (mira_a * pb * rng.uniform(0.1, 0.5)) + n * rng.uniform(0.0, 0.3)
            if any(_dentro(pos, o, 0.75) for o in otras):
                continue
            ca = math.radians(rng.uniform(15.0, 40.0))
            mira = (e2 * mira_a * math.cos(ca) + n * math.sin(ca) + e1 * (lado * 0.25)).normalized()
            apunta = _girar(e1 * lado, mira, rng.uniform(-40.0, 40.0))
            mano(p, pos, mira, apunta, radio * rng.uniform(0.85, 1.1), pal["frente"] if rng.random() < 0.6 else medio, nc_arriba, nc_sombra, rng,
                 dedos=rng.choice((5, 6)), copa=0.10, caida=0.16, corta=0.36, abre=rng.uniform(245.0, 290.0))
            cuenta["sueltas"] = cuenta.get("sueltas", 0) + 1
    # ---- Debajo: manos boca abajo que tapan la panza (a pie, desde debajo de la copa, no se ve un plano liso).
    fase = rng.uniform(0.0, 2.0 * math.pi)
    debajo = 3 if nivel < 2 else 2
    for i in range(debajo):
        al = fase + 2.0 * math.pi * i / debajo
        fuera = en_planta(al, 1.0, 1.0).normalized()
        pos = c + en_planta(al, pa * 0.35, pb * 0.35) - n * (0.22 + 0.03 * (i % 2))
        if any(_dentro(pos, o, 0.75) for o in otras):
            continue
        mano(p, pos, (-n + fuera * 0.3).normalized(), fuera, radio * 1.3, panza, nc_abajo, nc_sombra, rng,
             dedos=5, copa=0.12, caida=0.2, roma=False, abre=320.0)
        cuenta["debajo"] = cuenta.get("debajo", 0) + 1
    return len(p.bm.faces) - antes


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
