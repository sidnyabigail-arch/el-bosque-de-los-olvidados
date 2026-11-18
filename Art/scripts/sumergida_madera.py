"""Kit «madera» de la Aldea Sumergida (El bosque de los olvidados, C07): la carpintería del §4.4 de
Art/AldeaSumergida/PLANO-SUMERGIDA.md. Piezas sueltas de las pasarelas (tablas, postes, maroma, vigas),
escaleras, baranda, faroles, cajas, barril, nasa y rollo de cuerda, puesto del mercader, barca, depósito de
agua, toldo del refugio, valla del huerto, torno de la compuerta, estandarte y puntal.

    ~/blender/blender --background --factory-startup --python Art/scripts/sumergida_madera.py -- \
        Art/AldeaSumergida/madera_v2.blend Art/AldeaSumergida/fbx/Sumergida_Madera.fbx \
        [vista.png [prefijos [sur|iso|este|bajo|cenital|norte [seco][,caras]]]]

(madera_v1.blend es la primera pasada del kit y se conserva; desde el repaso del 2026-11-18 se guarda en madera_v2.)

El sexto argumento es de este kit, con opciones separadas por comas para las vistas previas: «seco» saca la
vista sin la lámina de agua (para las piezas cuyo origen está en las tablas y no a ras de agua), «corta» quita
los pilotes (lo que baja más de 30 cm del origen) y «caras» oculta las caras traseras (una cara del revés se ve
como un agujero). Con «corta» no se exporta al proyecto: el FBX saldría sin pilotes.

Convenciones (las de sumergida_base.py): coordenadas de Unity (x este, y arriba, z norte, metros), frente
hacia −z, sin UV, un material por superficie. El origen de cada pieza es el del catálogo y se repite en la
cabecera de su función, porque el constructor (SandboxBuilder.SumergidaMadera.cs y SumergidaEfectos.cs) coloca
con él:
- tablas, larguero y travesaño: centro de su cara de arriba, a lo largo de x;
- postes y poste del farol: su eje, a la altura de la cara de arriba de las tablas;
- maroma: un extremo (en el eje del poste, a ALTURA_CUERDA sobre las tablas), hacia +x;
- escaleras: abajo, en el centro del ancho; suben hacia +z;
- barca: centro de su planta, a ras de agua; lo demás, centro de su planta en el suelo en que apoya.
Los puntos de encaje (anillas de los faroles, mostrador, tubería) son las constantes en mayúsculas; al
exportar se imprimen en una línea «[encaje]».

Las medidas son las de la pintura a la escala del plano (en ella el gato pintado mide 1,36 m).

`Prueba_Pasarela` no es del juego: monta un tramo como lo hace el constructor para ver juntas las piezas sueltas.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sumergida_base import *  # noqa: E402,F401,F403

# Claves nuevas (color de vista previa, lineal). Las demás son de sumergida_base.MATERIALS.
MATERIALS.update({
    "MaderaGranate": (0.27, 0.09, 0.10),       # madera pintada de granate: las tracas altas de la barca
    "MaderaVerdin": (0.06, 0.09, 0.10),        # madera gris verdosa de lo que anda en el agua: fondo de la barca
    "HierroClaroAldea": (0.20, 0.19, 0.21),    # hierro gris: tubería del depósito, pletinas, pernos
})

M, MC, MO, MG, MV = "MaderaAldea", "MaderaAldeaClara", "MaderaAldeaOscura", "MaderaGranate", "MaderaVerdin"
CU, FE, FC, LA, LUZ = "CuerdaAldea", "HierroAldea", "HierroClaroAldea", "LatonAldea", "LuzFarolAldea"
LC, LR = "LonaCrema", "LonaRoja"
HUECO = "VentanaOscura"        # verde negro liso: el agua de una cuba, el fondo de la nasa
CARBON = "PiedraAldeaOscura"

GRUESO_TABLA = 0.07
# Altura sobre las tablas del centro de la atadura del poste, de donde sale la maroma (SRopeHeight del
# constructor). La atadura son tres vueltas, de 0,26 a 0,38.
ALTURA_CUERDA = 0.32
OPCIONES = argv[5].split(",") if len(argv) > 5 else []


# ================================================================ Ayudas de modelado


def reparto(n):
    """n tramos iguales de 0 a 1."""
    return [i / n for i in range(n + 1)]


def malla(p, verts, caras, liso=False, desde=None, fuera=None, dentro=False):
    """Malla libre con un material por cara: `caras` = [(índices, material)]. Cada cara se ordena para que mire
    lejos del punto `desde` o hacia la dirección `fuera` (con `dentro`, al revés); sin ninguno de los dos se
    recalculan las normales (solo vale para sólidos cerrados). Los vértices que no usa ninguna cara se quitan."""
    vs = [p.bm.verts.new(U(*p.T(v))) for v in verts]
    ref_p = U(*p.T(tuple(desde))) if desde is not None else None
    ref_d = (U(*p.T(tuple(fuera))) - U(*p.T((0.0, 0.0, 0.0)))) if fuera is not None else None
    hechas = []
    for idx, mat in caras:
        idx = list(idx)
        cos = [vs[i].co for i in idx]
        if ref_p is not None or ref_d is not None:
            n = Vector((0.0, 0.0, 0.0))
            for k in range(len(cos)):
                a, b = cos[k], cos[(k + 1) % len(cos)]
                n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
            medio = sum(cos, Vector()) / len(cos)
            ref = ref_d if ref_d is not None else (medio - ref_p)
            if (n.dot(ref) < 0.0) != dentro:
                idx.reverse()
        try:
            cara = p.bm.faces.new([vs[i] for i in idx])
        except ValueError:
            continue
        cara.material_index = p.slot(mat)
        cara.smooth = liso
        hechas.append(cara)
    if ref_p is None and ref_d is None and hechas:
        bmesh.ops.recalc_face_normals(p.bm, faces=hechas)
    sueltos = [v for v in vs if not v.link_faces]
    if sueltos:
        bmesh.ops.delete(p.bm, geom=sueltos, context="VERTS")
    return hechas


def _marco(a, b, arriba):
    """Ejes de la sección de un madero que va de a a b: (dirección, de lado, hacia arriba)."""
    t = (Vector(b) - Vector(a)).normalized()
    lado = t.cross(Vector(arriba))
    if lado.length < 1e-4:
        lado = t.cross(Vector((0.0, 0.0, 1.0)))
    lado.normalize()
    return t, lado, lado.cross(t).normalized()


def madero(p, a, b, ancho, alto, mat, bisel=0.012, arriba=(0.0, 1.0, 0.0), k=(1.0, 1.0)):
    """Madero escuadrado entre dos puntos cualesquiera (x, y, z): sección de `ancho` (de lado) × `alto` (hacia
    `arriba`), con los cuatro cantos largos matados; con `bisel` = 0 queda en caja (12 triángulos en vez de 28).
    `k` adelgaza cada punta. Para los casi verticales conviene `arriba` = (0, 0, 1): ancho en x y alto en z.
    Es el `obox` de kit_base en cualquier dirección: jabalcones, pares, zancas, pasamanos, palos."""
    t, lado, sube = _marco(a, b, arriba)
    pts = []
    for q, f in ((Vector(a), k[0]), (Vector(b), k[1])):
        w, h = ancho / 2 * f, alto / 2 * f
        c = min(bisel, w * 0.45, h * 0.45)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            if c > 1e-4:
                pts.append(q + lado * (sx * (w - c)) + sube * (sy * h))
                pts.append(q + lado * (sx * w) + sube * (sy * (h - c)))
            else:
                pts.append(q + lado * (sx * w) + sube * (sy * h))
    p.hull([tuple(v) for v in pts], mat)


def testa(p, punta, hacia, ancho, alto, mat=MC, arriba=(0.0, 1.0, 0.0), grueso=0.014, mete=0.8):
    """Testa clara de un madero: tapa algo menor que su sección en la punta `punta`, mirando hacia `hacia`.
    Es lo que en la pintura distingue un poste de un palo: la cabeza cortada, más clara que los costados."""
    q = Vector(punta)
    t, lado, sube = _marco((0.0, 0.0, 0.0), hacia, arriba)
    pts = []
    for (d, k) in ((-0.004, mete), (grueso, mete * 0.84)):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append(q + t * d + lado * (sx * ancho / 2 * k) + sube * (sy * alto / 2 * k))
    p.hull([tuple(v) for v in pts], mat)


def cuadro(y, h, ox=0.0, oz=0.0, b=0.0):
    """Sección cuadrada de semilado `h` a la altura `y`, con centro en (ox, oz); con `b`, de esquinas matadas."""
    if b <= 0.0:
        return [(ox + sx * h, y, oz + sz * h) for sx in (-1, 1) for sz in (-1, 1)]
    return [(ox + sx * (h - (b if q else 0.0)), y, oz + sz * (h - (0.0 if q else b))) for sx in (-1, 1) for sz in (-1, 1)
            for q in (0, 1)]


def prisma4(p, niveles, mat, centro=(0.0, 0.0, 0.0), liso=False):
    """Prisma de planta cuadrada por niveles (semilado, altura), de abajo arriba: dados, tejadillos, pirámides."""
    p.lathe([(hw * math.sqrt(2.0), y) for (hw, y) in niveles], mat, center=centro, segments=4, phase=math.pi / 4, smooth=liso)


def disco(p, centro, radio, mat, seg=12, fase=0.0):
    """Tapa redonda horizontal que mira hacia arriba."""
    cx, cy, cz = centro
    verts = [(cx + radio * math.cos(fase + 2 * math.pi * i / seg), cy, cz + radio * math.sin(fase + 2 * math.pi * i / seg)) for i in range(seg)]
    malla(p, verts, [(list(range(seg)), mat)], fuera=(0.0, 1.0, 0.0))


def aro(p, centro, eje, radio, grosor, mat, n=8, lados=4, liso=True, ovalo=1.0, ref=None):
    """Anilla: toro de radio `radio` y tubo de radio `grosor` alrededor de `eje`, con centro en `centro`.
    `ovalo` lo achata en el segundo eje de su plano; `ref` fija hacia dónde va el primero."""
    c = Vector(centro)
    e = Vector(eje).normalized()
    u = Vector(ref) if ref is not None else e.orthogonal()
    u = (u - e * u.dot(e)).normalized()
    v = e.cross(u)
    verts, caras = [], []
    for i in range(n):
        ang = 2 * math.pi * i / n
        sale = u * math.cos(ang) + v * math.sin(ang)
        base = c + u * (radio * math.cos(ang)) + v * (radio * ovalo * math.sin(ang))
        for q in range(lados):
            phi = 2 * math.pi * (q + 0.5) / lados
            verts.append(tuple(base + (sale * math.cos(phi) + e * math.sin(phi)) * grosor))
    for i in range(n):
        j = (i + 1) % n
        for q in range(lados):
            r = (q + 1) % lados
            caras.append([i * lados + q, j * lados + q, j * lados + r, i * lados + r])
    p.mesh(verts, caras, mat, smooth=liso)


def atadura(p, centro, eje, sw, sh, vueltas=2, grosor=0.028, paso=0.042, mat=CU, arriba=(0.0, 1.0, 0.0), chaflan=0.0, fleje=False):
    """Vueltas de cuerda alrededor de un madero cuyo eje pasa por `centro` con dirección `eje`: `sw` es su
    semiancho de lado y `sh` su semialto hacia `arriba` (en un poste vertical, x y z). Cada vuelta es un anillo
    en cuña (dos caras): apiladas se leen como las vueltas de la maroma. Con `chaflan` las esquinas van matadas
    (la cuerda no dobla en arista viva). Con `fleje`, una banda plana de tres caras: un fleje de hierro."""
    c, e = Vector(centro), Vector(eje).normalized()
    u = e.cross(Vector(arriba))
    if u.length < 1e-4:
        u = e.cross(Vector((0.0, 0.0, 1.0)))
    u.normalize()
    v = u.cross(e)

    def lazo(W, H):
        if chaflan <= 0.0:
            return [(-W, -H), (W, -H), (W, H), (-W, H)]
        k = chaflan
        return [(-W, -H + k), (-W + k, -H), (W - k, -H), (W, -H + k), (W, H - k), (W - k, H), (-W + k, H), (-W, H - k)]

    perfil = [(0.0, -0.5), (1.0, -0.4), (1.0, 0.4), (0.0, 0.5)] if fleje else [(0.0, -0.5), (1.0, 0.0), (0.0, 0.5)]
    for i in range(vueltas):
        s0 = (i - (vueltas - 1) / 2.0) * paso
        verts, caras = [], []
        n = 0
        for (o, s) in perfil:
            anillo = lazo(sw + o * grosor, sh + o * grosor)
            n = len(anillo)
            verts += [tuple(c + e * (s0 + s * paso) + u * a + v * b) for (a, b) in anillo]
        for q in range(len(perfil) - 1):
            for j in range(n):
                r = (j + 1) % n
                caras.append(([q * n + j, q * n + r, (q + 1) * n + r, (q + 1) * n + j], mat))
        malla(p, verts, caras, desde=tuple(c + e * s0))


def soga(p, puntos, radio=0.042, mat=CU, lados=3, tapas=True):
    """Maroma por unos puntos ya repartidos (uno cada radio y medio o dos radios): cada sección, de `lados`
    lados, va girada medio lado respecto a la anterior y se une a ella con triángulos planos. Esas caras en
    zigzag son los cordones: se lee la torsión de la maroma, cosa que un tubo liso no da, y la silueta sale con
    bultos. `radio` puede ser una lista, uno por punto."""
    P = [Vector(p.T(q)) for q in puntos]
    n = len(P)
    radios = [p.S(r) for r in (list(radio) if isinstance(radio, (list, tuple)) else [radio] * n)]
    ejes = [U(*q) for q in P]
    normal = None
    anillos = []
    for i in range(n):
        t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        t = t.normalized() if t.length > 1e-9 else Vector((1.0, 0.0, 0.0))
        if normal is None:
            normal = t.orthogonal()
        normal = normal - t * normal.dot(t)
        normal = normal.normalized() if normal.length > 1e-9 else t.orthogonal().normalized()
        binormal = t.cross(normal)
        fase = math.pi / lados * i
        anillos.append([p.bm.verts.new(U(*(P[i] + (normal * math.cos(fase + 2 * math.pi * q / lados)
                                                   + binormal * math.sin(fase + 2 * math.pi * q / lados)) * radios[i]))) for q in range(lados)])
    caras = []

    def cara(vs, lejos_de):
        f = p.bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - lejos_de) < 0.0:
            f.normal_flip()
        caras.append(f)

    for i in range(n - 1):
        medio = (ejes[i] + ejes[i + 1]) / 2
        for q in range(lados):
            r = (q + 1) % lados
            cara([anillos[i][q], anillos[i][r], anillos[i + 1][q]], medio)
            cara([anillos[i][r], anillos[i + 1][r], anillos[i + 1][q]], medio)
    if tapas and lados >= 3:
        cara(anillos[0], ejes[1])
        cara(anillos[-1], ejes[-2])
    p._finish(caras, mat, False, recalc=False)


def pano(p, punto, us, vs, mat_de, fuera=(0.0, 1.0, 0.0), liso=True):
    """Paño de lona: rejilla sobre la superficie punto(u, v), con las líneas de `us` y `vs` (no hace falta que
    vayan a paso igual: se ponen donde apoya la lona y donde cambia de color). `mat_de(i, j)` da el material de
    cada cara (rayas, remiendos) o None para dejar un roto. Una sola cara: las lonas se dibujan por los dos lados."""
    nu, nv = len(us) - 1, len(vs) - 1
    verts = [tuple(punto(u, v)) for v in vs for u in us]
    caras = []
    for j in range(nv):
        for i in range(nu):
            mat = mat_de(i, j)
            if mat:
                a = j * (nu + 1) + i
                caras.append(([a, a + 1, a + nu + 2, a + nu + 1], mat))
    malla(p, verts, caras, liso=liso, fuera=fuera)


def fleco(p, borde, mats, largo, semilla, baja=(0.0, -1.0, 0.0), fuera=(0.0, 0.0, -1.0), onda=False, ancho=0.13):
    """Borde colgante de una lona. Cada tramo de `borde` (puntos x, y, z), del material mats[i], se parte en
    lenguas de unos `ancho` metros. Por defecto, deshilachado: lenguas de largo y forma distintos (en pico,
    en trapo de bajo torcido, rotas casi a ras), con muescas entre una y otra. Con `onda`, festón de ondas iguales."""
    rng = random.Random(semilla * 37 + 5)
    d = Vector(baja)
    verts, caras = [], []
    for i in range(len(borde) - 1):
        if mats[i] is None:
            continue
        A, B = Vector(borde[i]), Vector(borde[i + 1])
        partes = max(1, round((B - A).length / ancho))
        for k in range(partes):
            a, b = A.lerp(B, k / partes), A.lerp(B, (k + 1) / partes)
            base = len(verts)
            if onda:
                lengua = [a, b, b + d * (largo * 0.3), a.lerp(b, 0.75) + d * (largo * 0.85), a.lerp(b, 0.5) + d * largo,
                          a.lerp(b, 0.25) + d * (largo * 0.85), a + d * (largo * 0.3)]
            else:
                tipo = rng.random()
                la, lb = largo * rng.uniform(0.3, 0.65), largo * rng.uniform(0.3, 0.65)
                if tipo < 0.42:
                    lengua = [a, b, b + d * lb, a.lerp(b, rng.uniform(0.25, 0.75)) + d * (largo * rng.uniform(0.8, 1.05)), a + d * la]
                elif tipo < 0.84:
                    lengua = [a, b, b + d * (lb * 1.25), a + d * (la * 1.25)]
                else:
                    lengua = [a, b, b + d * (largo * 0.14), a + d * (largo * 0.22)]
            verts += [tuple(q) for q in lengua]
            caras.append((list(range(base, base + len(lengua))), mats[i]))
    malla(p, verts, caras, fuera=fuera)


def clavo(p, x, z, y=0.0, lado=0.045, alto=0.012, sx=1.0, sz=1.0, mat=FE, fondo=None):
    """Cabeza de clavo: pirámide baja de cuatro caras, sin base. `fondo` = su medida en z (por defecto, `lado`)."""
    h, g = lado / 2, (fondo if fondo is not None else lado) / 2
    verts = [((x - h) * sx, y - 0.003, (z - g) * sz), ((x + h) * sx, y - 0.003, (z - g) * sz), ((x + h) * sx, y - 0.003, (z + g) * sz),
             ((x - h) * sx, y - 0.003, (z + g) * sz), (x * sx, y + alto, z * sz)]
    malla(p, verts, [([0, 1, 4], mat), ([1, 2, 4], mat), ([2, 3, 4], mat), ([3, 0, 4], mat)], fuera=(0.0, 1.0, 0.0))


# ================================================================ Farol
#
# det-poste-farol.jpg: 1. anilla y eslabón; 2. casquete; 3. tejadillo de hierro en pirámide de dos pendientes,
# con mucho alero y canto grueso; 4. cuerpo de cuatro vidrios, alto, que se estrecha hacia abajo; 5. montantes
# en las esquinas; 6. un parteluz en medio de cada vidrio; 7. base que sobresale y pinjante. Es grande: el alero
# mide el doble que el grueso del poste (0,5 m en la pintura).

ALTO_FAROL = 0.79            # de lo alto de la anilla a la punta del pinjante
CRISTAL_FAROL = 0.525        # de la anilla al centro del cristal (donde va la luz); todo se multiplica por `k`


def farol(p, anilla=(0.0, 0.0, 0.0), giro=0.0, k=1.0):
    """Farol colgado del punto `anilla` (lo más alto de su anilla). Mide 0,49 de alero y 0,79 de alto; `k` lo escala."""
    p.push(anilla[0], anilla[1], anilla[2], yaw=giro, scale=k)
    aro(p, (0.0, -0.05, 0.0), (0.0, 0.0, 1.0), 0.036, 0.014, FE, n=8, lados=3)
    p.lathe([(0.055, -0.15), (0.055, -0.122), (0.03, -0.098), (0.0, -0.09)], FE, segments=6, smooth=False)
    prisma4(p, [(0.245, -0.335), (0.245, -0.305), (0.14, -0.225), (0.05, -0.14)], FE)
    prisma4(p, [(0.20, -0.36), (0.20, -0.335)], FE)
    prisma4(p, [(0.152, -0.69), (0.185, -0.36)], LUZ)
    for sx in (-1, 1):
        for sz in (-1, 1):
            madero(p, (sx * 0.156, -0.69, sz * 0.156), (sx * 0.189, -0.36, sz * 0.189), 0.042, 0.042, FE, bisel=0.0, arriba=(0.0, 0.0, 1.0))
    for (nx, nz) in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        lx, lz = -nz * 0.013, nx * 0.013
        malla(p, [(nx * 0.155 - lx, -0.69, nz * 0.155 - lz), (nx * 0.155 + lx, -0.69, nz * 0.155 + lz), (nx * 0.188 + lx, -0.36, nz * 0.188 + lz),
                  (nx * 0.188 - lx, -0.36, nz * 0.188 - lz)], [([0, 1, 2, 3], FE)], fuera=(nx, 0.0, nz))
    prisma4(p, [(0.125, -0.752), (0.18, -0.725), (0.18, -0.69)], FE)
    p.lathe([(0.0, -0.79), (0.035, -0.77), (0.035, -0.752)], FE, segments=6, smooth=False)
    p.pop()


def farol_colgante():
    """El farol solo. Origen en lo más alto de su anilla; cuelga hasta y = −0,79."""
    p = piece("Farol_Colgante")
    farol(p)
    return p


# ================================================================ Piezas sueltas de las pasarelas
#
# det-pasarela.jpg y det-med-pasarela-oeste.jpg:
# 1. tablas gruesas y anchas (40–50 cm) atravesadas, cada una con su largo y su punta (al sesgo, con una esquina
#    rota, astillada); 2. cantos de arriba gastados; 3. clavos oscuros junto a las puntas y alguna raja a lo
#    largo; 4. tonos rosado y pardo, alguna clara;
# 5. postes cuadrados, lisos, por fuera de las tablas, que bajan al agua como pilotes más oscuros;
# 6. cabeza del poste sin vuelo: testa clara y cantos matados, alguna cortada torcida o con una esquina rota;
# 7. tres vueltas de cuerda al 60 % de la altura, con su nudo; 8. alguna argolla de hierro a ras de tablas;
# 9. maroma gruesa de cordones que cuelga hasta media altura; 10. viga oscura bajo las puntas de las tablas.


def tablon(p, variante, sx=1.0, sz=1.0):
    """Tabla de pasarela de 2,0 × 0,3 × 0,07 a lo largo de x. Origen en el centro de su cara de arriba. El
    constructor la ensancha vez y media (a 45–49 cm) y la estira a lo ancho de cada pasarela: por eso los clavos
    son más cortos en z de lo que se verán. `sx` y `sz` la estiran igual (solo para la pieza de prueba).
    A: entera, parda, con las puntas al sesgo, dos clavos y dos rajas que entran desde las testas.
    B: clara, más estrecha de un lado, con una esquina rota, un clavo y algo alabeada (una punta levanta un canto).
    C: parda, con una astilla saltada del canto (la tira que queda es más corta, oscura y está algo hundida),
       una punta rota al sesgo y una raja.
    Cantos de arriba matados 2,6 cm y costados metidos 1,5 cm hacia abajo: estirada vez y media, cada tabla enseña
    un canto claro al sol y una junta honda y oscura con la vecina, que es lo que dibuja la pintura (tablas de
    canto brillante separadas por rayas casi negras). Ninguna pasa de 30 triángulos."""
    t, c, m = GRUESO_TABLA, 0.026, 0.015

    def P(x, y, z):
        return (x * sx, y, z * sz)

    def raja(x0, z0, x1, z1, abre=0.007):
        """Raja: cuña oscura pegada a la cara de arriba, abierta en (x0, z0) y cerrada en (x1, z1)."""
        malla(p, [P(x0, 0.003, z0 - abre), P(x0, 0.003, z0 + abre), P(x1, 0.003, z1)], [([0, 1, 2], MO)], fuera=(0.0, 1.0, 0.0))

    if variante == "A":
        pts = []
        for (x_izq, x_der, w) in ((-1.0, -0.955, 0.143), (0.972, 1.0, 0.15)):
            for (lado, x) in ((-1, x_izq), (1, x_der)):
                pts += [P(x, -t, lado * (w - m)), P(x, -c, lado * w), P(x, 0.0, lado * (w - c))]
        p.hull(pts, M)
        clavo(p, -0.90, 0.045, sx=sx, sz=sz, fondo=0.03)
        clavo(p, 0.905, -0.04, sx=sx, sz=sz, fondo=0.03)
        raja(-0.972, -0.035, -0.38, -0.012)
        raja(0.985, 0.06, 0.55, 0.045, 0.005)
    elif variante == "B":
        contorno = [(-1.0, -0.15), (0.985, -0.136), (1.0, 0.05), (0.83, 0.136), (-0.97, 0.15)]
        pts = []
        for (x, z) in contorno:
            alabeo = 0.007 * x * z / 0.15            # una punta levanta un canto y la otra el contrario
            pts += [P(x, -t, z * (1.0 - m / 0.15)), P(x, -c + alabeo, z), P(x, alabeo, z * (1.0 - c / 0.15))]
        p.hull(pts, MC)
        clavo(p, -0.89, -0.04, sx=sx, sz=sz, fondo=0.03)
    else:
        pts = []
        for (xa, xb, zi) in ((-1.0, -1.0, 0.085), (0.90, 0.975, 0.098)):
            pts += [P(xa, -t, -0.15 + m), P(xa, -c, -0.15), P(xa, 0.0, -0.15 + c), P(xb, -t, zi), P(xb, 0.0, zi)]
        p.hull(pts, M)
        p.hull([P(x, y, z) for (x, z) in ((-0.99, 0.092), (-0.99, 0.149), (0.52, 0.104), (0.33, 0.15)) for y in (-t, -0.007)], MO)
        raja(0.925, -0.03, 0.30, -0.05)


def poste_pasarela(p, variante):
    """Poste de pasarela: cuadrado de 0,24, 0,5 sobre las tablas y pilote de 1,8 hacia abajo. Origen en su eje,
    a la altura de la cara de arriba de las tablas; la maroma sale de sus caras ±x a ALTURA_CUERDA.
    A: derecho, de 0,52, con la testa clara de cantos matados.
    B: vencido, de 0,49, con la testa cortada torcida, a sierra; por su cara −z cuelga el chicote de la atadura
    y lleva una pletina con argolla."""
    h = 0.12
    es_a = variante == "A"
    alto = 0.52 if es_a else 0.49
    ix, iz = (0.0, 0.0) if es_a else (0.022, -0.014)       # lo que se vence la cabeza
    # Pilote: más oscuro (mojado) y algo más fino abajo.
    p.hull(cuadro(-1.8, h * 0.84, -ix * 3.0, -iz * 3.0) + cuadro(-0.30, h * 0.99, -ix * 0.5, -iz * 0.5), MO)
    cx, cz = ix * 0.6, iz * 0.6                              # eje del poste a la altura de la atadura
    if es_a:
        p.hull(cuadro(-0.34, h, b=0.02) + cuadro(alto - 0.04, h * 0.97, b=0.02) + cuadro(alto, h * 0.97 - 0.03, b=0.012), M)
        p.hull(cuadro(alto - 0.004, h * 0.97 - 0.038) + cuadro(alto + 0.009, h * 0.97 - 0.05), MC)
    else:
        hh = h * 0.965
        # Testa cortada a sierra, algo torcida y sin matar los cantos: un plano inclinado.
        cabeza = [(ix + sx * hh, alto - 0.008 + 0.012 * sx - 0.006 * sz, iz + sz * hh) for sx in (-1, 1) for sz in (-1, 1)]
        p.hull(cuadro(-0.34, h, -ix * 0.55, -iz * 0.55, 0.02) + cuadro(alto - 0.12, hh, ix * 0.8, iz * 0.8, 0.02) + cabeza, M)
        p.hull([(ix + (x - ix) * 0.86, y - 0.006, iz + (z - iz) * 0.86) for (x, y, z) in cabeza]
               + [(ix + (x - ix) * 0.8, y + 0.007, iz + (z - iz) * 0.8) for (x, y, z) in cabeza], MC)
        # Chicote de la atadura, que cuelga por la cara −z, y pletina con argolla a ras de tablas.
        zc = cz - h - 0.036
        soga(p, [(cx - 0.035, ALTURA_CUERDA - 0.03, zc), (cx - 0.045, ALTURA_CUERDA - 0.09, zc - 0.006), (cx - 0.035, ALTURA_CUERDA - 0.15, zc),
                 (cx - 0.04, ALTURA_CUERDA - 0.20, zc - 0.004)], [0.024, 0.022, 0.022, 0.03], tapas=False)
        p.box(0.03, 0.11, 0.10, 0.20, -h - 0.016, -h + 0.006, FE)
        aro(p, (0.07, 0.072, -h - 0.03), (1.0, 0.0, 0.0), 0.044, 0.012, FE, n=6, lados=3)
    # Tres vueltas de cuerda y los nudos por donde sale la maroma hacia los postes vecinos.
    atadura(p, (cx, ALTURA_CUERDA, cz), (0.0, 1.0, 0.0), h * 0.975, h * 0.975, vueltas=3, grosor=0.03, paso=0.042, chaflan=0.03)
    for s in (-1, 1):
        nx, ny, nz = cx + s * (h + 0.03), ALTURA_CUERDA - 0.008, cz + s * 0.015
        p.hull([(nx - 0.05, ny, nz), (nx + 0.045, ny, nz), (nx, ny - 0.055, nz), (nx, ny + 0.055, nz), (nx, ny, nz - 0.06), (nx, ny, nz + 0.06)], CU)


def cuerda_tramo(p, sx=1.0, caida=0.18):
    """Maroma combada de 2,0 m. Origen en un extremo; va hacia +x. Los 12 cm de cada punta quedan dentro del
    poste. El constructor la estira solo a lo largo: la comba no cambia."""
    n = 33
    soga(p, [(2.0 * sx * i / n, -caida * 4.0 * (i / n) * (1.0 - i / n), 0.0) for i in range(n + 1)], 0.042, tapas=False)


def viga(p, largo, ancho, alto, semilla, sx=1.0, mat=MO):
    """Viga a lo largo de x con el origen en el centro de su cara de arriba: cara de arriba plana (apoyan las
    tablas) y el resto labrado a mano, en dos tramos con un quiebro y las puntas cortadas al sesgo."""
    rng = random.Random(semilla * 19 + 1)
    w, c = ancho / 2, 0.016

    def seccion(x, baja, de_lado, sesgo):
        pts = []
        for sz in (-1, 1):
            xx = (x + sesgo * sz) * sx
            pts += [(xx, 0.0, sz * (w - c) + de_lado), (xx, -c, sz * w + de_lado), (xx, -alto - baja + c, sz * w + de_lado),
                    (xx, -alto - baja, sz * (w - c) + de_lado)]
        return pts

    cortes = [seccion(-largo / 2, 0.0, 0.0, rng.uniform(-0.02, 0.02)), seccion(rng.uniform(-0.2, 0.2), rng.uniform(0.008, 0.02), rng.uniform(-0.012, 0.012), 0.0),
              seccion(largo / 2, 0.0, 0.0, rng.uniform(-0.02, 0.02))]
    p.hull(cortes[0] + cortes[1], mat)
    p.hull(cortes[1] + cortes[2], mat)


def larguero(p, sx=1.0):
    """Larguero de 2,0 × 0,16 × 0,24 a lo largo de x. Origen en el centro de su cara de arriba (va bajo las tablas)."""
    viga(p, 2.0, 0.16, 0.24, 1, sx)


def travesano(p, sx=1.0):
    """Travesaño de 2,0 × 0,12 × 0,16 a lo largo de x. Origen en el centro de su cara de arriba."""
    viga(p, 2.0, 0.12, 0.16, 2, sx)


# ================================================================ Poste del farol
#
# det-poste-farol.jpg: 1. poste cuadrado grueso que sigue 30 cm por encima del brazo; 2. testa clara de cantos
# matados; 3. brazo casi tan grueso como el poste, a media madera por delante, que asoma un palmo por detrás;
# 4. perno gris en el cruce; 5. jabalcón del poste al brazo; 6. fleje de hierro en la punta del brazo con su
# gancho; 7. farol grande colgado, con el tejadillo más ancho que el brazo.

FAROL_DEL_POSTE = (0.78, 1.86, -0.07)      # anilla del farol del Poste_Farol; el farol va a 0,86 de su tamaño


def poste_farol(p):
    """Poste de 2,3 con brazo hacia +x, jabalcón y farol colgado. Origen en su eje, a la altura de las tablas;
    baja 1,8 como pilote."""
    h = 0.12
    p.hull(cuadro(-1.8, h * 0.84) + cuadro(-0.30, h * 0.99), MO)
    p.hull(cuadro(-0.34, h, b=0.022) + cuadro(2.26, h * 0.9, 0.012, 0.0, 0.02) + cuadro(2.30, h * 0.9 - 0.03, 0.012, 0.0, 0.012), M)
    p.hull(cuadro(2.296, 0.07, 0.012) + cuadro(2.31, 0.058, 0.012), MC)
    # Brazo a media madera por delante del poste.
    madero(p, (-0.34, 2.0, -0.07), (0.98, 1.99, -0.07), 0.15, 0.17, M, bisel=0.02)
    testa(p, (0.98, 1.99, -0.07), (1.0, 0.0, 0.0), 0.15, 0.17)
    testa(p, (-0.34, 2.0, -0.07), (-1.0, 0.0, 0.0), 0.15, 0.17)
    p.frustum((0.0, 2.0, -0.143), (0.0, 0.0, -1.0), 0.04, 0.03, 0.022, 6, FC)
    # Jabalcón.
    madero(p, (0.07, 1.42, -0.06), (0.55, 1.95, -0.06), 0.09, 0.10, M, bisel=0.014, arriba=(0.0, 0.0, -1.0))
    # Fleje y gancho del farol.
    atadura(p, (FAROL_DEL_POSTE[0], 1.992, -0.07), (1.0, 0.0, 0.0), 0.075, 0.085, vueltas=1, grosor=0.014, paso=0.07, mat=FE, fleje=True)
    aro(p, (FAROL_DEL_POSTE[0], 1.89, -0.07), (1.0, 0.0, 0.0), 0.028, 0.012, FE, n=6, lados=3, ovalo=1.4, ref=(0.0, 0.0, 1.0))
    farol(p, FAROL_DEL_POSTE, k=0.86)
    # Fleje de hierro al pie.
    atadura(p, (0.0, 0.07, 0.0), (0.0, 1.0, 0.0), h, h, vueltas=1, grosor=0.012, paso=0.08, mat=FE, fleje=True)


# ================================================================ Escaleras y baranda
#
# det-escalera-central.jpg: 1. peldaños gruesos como losas, de testa clara; 2. raya oscura bajo cada huella;
# 3. zancas anchas a los lados, más altas que las huellas; 4. postes de arranque cuadrados con cabeza en dado;
# 5. pasamanos grueso paralelo a la zanca, que se pasa del poste; 6. algún balaustre a media altura;
# 7. voluta de hierro al pie del poste derecho; 8. pilotes por debajo.


def escalera(p, ancho, sube, largo, n, semilla, voluta=True):
    """Escalera de madera de `n` contrahuellas: origen abajo, en el centro del ancho; sube `sube` hacia +z en
    `largo` metros. Los peldaños van centrados en la rampa que pisa el gato (ninguno pasa de 0,12)."""
    rng = random.Random(semilla * 43 + 9)
    w = ancho / 2
    h, paso = sube / n, largo / n
    pend = sube / largo
    grueso, vuela = 0.056, 0.045
    xi = w - 0.08                 # hasta donde llegan las huellas
    # Peldaños como en la pintura, macizos: un taco oscuro (la contrahuella), metido 4,5 cm, y encima la huella
    # gruesa, de canto redondeado, que vuela sobre él. Desde la cámara cada peldaño enseña su huella clara, el
    # frente de la tabla y debajo la raya oscura de la contrahuella en sombra.
    for k in range(1, n + 1):
        z0 = (k - 0.5) * paso
        y = k * h if k < n else sube - 0.008
        z1 = (k + 0.5) * paso + 0.05 if k < n else largo - 0.11
        p.box(-xi + 0.01, xi - 0.01, (k - 1) * h - 0.06, y - grueso + 0.004, z0, z1, MO)
        fondo = z1 - z0 + vuela
        tabla(p, (-xi - rng.uniform(0.0, 0.012), z0 - vuela + fondo / 2), (xi + rng.uniform(0.0, 0.012), z0 - vuela + fondo / 2), fondo, grueso,
              M if k % 3 else MC, y=y - grueso, semilla=semilla * 100 + k, canto=0.02)
    # Zancas: tablones de canto, más altos que las huellas, con el pie cortado a nivel.
    arriba, abajo = 0.15, 0.13
    perfil = [(0.03, 0.0), (abajo / pend, 0.0), (largo - 0.03, sube - abajo - pend * 0.03), (largo - 0.03, sube + arriba - pend * 0.03),
              (0.03, pend * 0.03 + arriba)]
    for s in (-1, 1):
        xs = s * (w - 0.05)
        p.hull([(xs + dx, y, z) for dx in (-0.035, 0.035) for (z, y) in perfil], M)
    # Postes de arranque y de llegada, con cabeza en dado, y pasamanos que se pasa de ellos.
    za, zb = 0.11, largo - 0.10
    alto_poste, alto_mano = 0.74, 0.60
    for s in (-1, 1):
        xp = s * (w - 0.065)
        for (z, y0, y1) in ((za, 0.0, alto_poste + rng.uniform(-0.03, 0.02)), (zb, sube - 0.36, sube + alto_poste + rng.uniform(-0.03, 0.02))):
            p.hull(cuadro(y0, 0.065, xp, z, 0.014) + cuadro(y1, 0.06, xp, z, 0.014), M)
            bloque(p, (xp, y1 + 0.028, z), (0.155, 0.07, 0.155), M, bisel=0.02, semilla=semilla + int(z * 10))
            p.hull(cuadro(y1 + 0.06, 0.058, xp, z) + cuadro(y1 + 0.074, 0.048, xp, z), MC)
        sale = 0.16
        m = (sube) / (zb - za)
        madero(p, (xp, alto_mano - m * sale, za - sale), (xp, sube + alto_mano + m * sale, zb + sale), 0.085, 0.10, MC, bisel=0.018)
        # Balaustre a media escalera, de la zanca al pasamanos.
        zm = (za + zb) / 2 + s * 0.12
        madero(p, (xp, pend * zm + arriba - 0.03, zm), (xp, alto_mano + m * (zm - za) - 0.03, zm), 0.06, 0.06, M, bisel=0.0, arriba=(0.0, 0.0, 1.0))
    # Pilotes bajo la zanca, con su travesaño.
    zp = largo * 0.62
    yp = pend * zp - abajo
    for s in (-1, 1):
        p.hull(cuadro(-2.1, 0.068, s * (w - 0.07), zp) + cuadro(yp + 0.06, 0.075, s * (w - 0.07), zp), MO)
    madero(p, (-w + 0.02, yp - 0.07, zp), (w - 0.02, yp - 0.07, zp), 0.12, 0.14, MO, bisel=0.0)
    if voluta:
        # Voluta de hierro al pie del poste de la derecha, por delante.
        xv, zv = w - 0.065, za - 0.085
        espiral = []
        for i in range(12):
            a = math.radians(-90.0 + 46.0 * i)
            r = 0.085 - 0.0055 * i
            espiral.append((xv + r * math.cos(a) * 0.9, 0.165 + r * math.sin(a), zv))
        p.sweep([(xv - 0.02, 0.45, zv + 0.02), (xv + 0.03, 0.33, zv)] + espiral, [0.014] * 14, FE, segments=4, smooth=False)


def escalera_central():
    """Sube 0,60 en 2,09 m (los puntos del plano: de (690, 531) a 0,75 a (748, 460) a 1,35), 1,5 de ancho."""
    p = piece("Escalera_Central")
    escalera(p, 1.5, 0.60, 2.09, 6, 1)
    return p


def escalera_relojero():
    """Sube 0,65 en 1,68 m (de la pasarela alta, a 1,35, a la terraza del relojero, a 2,0), 1,6 de ancho."""
    p = piece("Escalera_Relojero")
    escalera(p, 1.6, 0.65, 1.68, 6, 2)
    return p


ALTO_BARANDA = 0.64        # cara de arriba del pasamanos de Baranda_Madera


def baranda_madera():
    """Tramo de baranda de 2,0 m a lo largo de x (det-pasarela-alta.jpg): dos postes con la cabeza matada, a
    −0,55 y +0,50 (encadenados quedan cada metro), pasamanos grueso que se pasa de los dos y travesaño fino.
    Origen en el centro, en el suelo."""
    p = piece("Baranda_Madera")
    for i, (x, alto) in enumerate(((-0.55, 0.74), (0.50, 0.71))):
        p.hull(cuadro(0.0, 0.065, x, 0.0, 0.014) + cuadro(alto - 0.05, 0.06, x, 0.0, 0.014), M)
        prisma4(p, [(0.075, alto - 0.05), (0.075, alto - 0.012), (0.05, alto + 0.012)], MC, centro=(x, 0.0, 0.0))
    alto = ALTO_BARANDA - 0.045
    madero(p, (-1.0, alto - 0.012, 0.0), (0.02, alto + 0.004, 0.006), 0.09, 0.09, M, bisel=0.018)
    madero(p, (0.0, alto + 0.004, 0.006), (1.0, alto - 0.006, -0.004), 0.09, 0.09, M, bisel=0.018)
    madero(p, (-0.96, 0.31, 0.0), (0.98, 0.275, 0.0), 0.06, 0.075, M, bisel=0.012)
    return p


# ================================================================ Cajas, barril, nasa y rollo de cuerda
#
# det-cajas.jpg y las cajas del puesto: 1. cajón ancho y bajo, abierto, que se abre hacia arriba, con aspa en el
# frente, esquineras y un cerco grueso y claro; lleva algo oscuro a granel; 2. cajas cerradas de tablas
# verticales, cada una de su tono y con la junta oscura, esquineras, listón abajo y tapa gruesa y clara que
# vuela; 3. barril de duelas oscuras con aros claros y la boca rehundida; 4. nasa en forma de huevo, de fondo
# oscuro y red clara en rombos, con un aro arriba y otro abajo.

CARAS = {"frente": (0, -1), "atras": (0, 1), "derecha": (1, 0), "izquierda": (-1, 0)}


def caja(p, ancho, fondo, alto, semilla, tapa=True, aspas=None, abre=0.0, marco=MC, llena=None, cerco=False, lados=tuple(CARAS)):
    """Caja de tablas con marco. Cuerpo oscuro y, en cada cara de `lados` (las que se ven), tablas verticales de
    tonos distintos separadas por su junta, listón arriba y abajo y, si lo dice `aspas`, aspa ("x") o diagonal
    ("/", "\\"). Cuatro esquineras. Con `tapa`, tapa de tablas que vuela; sin ella, `cerco` (remate grueso) y
    `llena` (material de lo que guarda). `abre` = lo que se abre hacia arriba por cada lado. Origen en el centro
    de su base."""
    rng = random.Random(semilla * 29 + 3)
    aspas = aspas or {}
    w, d = ancho / 2, fondo / 2
    e, g = 0.062, 0.024           # ancho de los listones y lo que sobresalen de las tablas

    def hw(y):
        return w + abre * y / alto

    def hd(y):
        return d + abre * y / alto

    ya, yb = 0.012, alto - 0.02
    p.hull([(sx * (hw(y) - g - 0.007), y, sz * (hd(y) - g - 0.007)) for sx in (-1, 1) for sz in (-1, 1) for y in (ya, yb)], MO)
    for sx in (-1, 1):
        for sz in (-1, 1):
            madero(p, (sx * (hw(0.0) - e / 2), 0.0, sz * (hd(0.0) - e / 2)), (sx * (hw(alto) - e / 2), alto - 0.004, sz * (hd(alto) - e / 2)), e, e, marco,
                   bisel=0.0, arriba=(0.0, 0.0, 1.0))
    for nombre in lados:
        nx, nz = CARAS[nombre]

        def medio_ancho(y):
            return hw(y) if nz else hd(y)

        def hondo(y):
            return (hd(y) if nz else hw(y)) - g

        def en_cara(s, y, sale=0.0):
            """Punto de la cara: `s` a lo ancho, a la altura y, `sale` hacia fuera de las tablas."""
            return (s, y, nz * (hondo(y) + sale)) if nz else (nx * (hondo(y) + sale), y, s)

        # Tablas verticales.
        cuantas = max(2, round(2 * medio_ancho(0.0) / 0.17))
        verts, caras = [], []
        for i in range(cuantas):
            base = len(verts)
            for y in (ya, yb):
                for q, junta in ((i, 0.005), (i + 1, -0.005)):
                    verts.append(en_cara(-medio_ancho(y) + 2 * medio_ancho(y) * q / cuantas + junta, y))
            caras.append(([base, base + 1, base + 3, base + 2], rng.choice((M, M, M, MC, MC, MO))))
        malla(p, verts, caras, fuera=(nx, 0.0, nz))
        # Listones de abajo y de arriba.
        for (y0, y1) in ((0.0, e), (alto - e - 0.004, alto - 0.004)):
            ym = (y0 + y1) / 2
            madero(p, en_cara(-(medio_ancho(ym) - e), ym, g / 2), en_cara(medio_ancho(ym) - e, ym, g / 2), y1 - y0, g, marco, bisel=0.0, arriba=(nx, 0.0, nz))
        # Aspa o diagonal.
        forma = aspas.get(nombre)
        if forma:
            y0, y1 = e, alto - e - 0.004
            for signo in ((1, -1) if forma == "x" else (1,) if forma == "/" else (-1,)):
                sale = g * (0.5 if signo > 0 else 0.3)
                madero(p, en_cara(-signo * (medio_ancho(y0) - e), y0, sale), en_cara(signo * (medio_ancho(y1) - e), y1, sale), 0.052, g, marco, bisel=0.0,
                       arriba=(nx, 0.0, nz))
    if tapa:
        # Tapa de tablas a lo largo de x, con el canto matado en las juntas.
        vuelo, c = 0.022, 0.012
        tw, td = hw(alto) + vuelo, hd(alto) + vuelo
        y0, y1 = alto - 0.012, alto + 0.038
        cuantas = max(2, round(2 * td / 0.2))
        for i in range(cuantas):
            z0, z1 = -td + 2 * td * i / cuantas + 0.003, -td + 2 * td * (i + 1) / cuantas - 0.003
            x1 = tw + rng.uniform(0.0, 0.012)
            p.hull([(sx * x1, y, z) for sx in (-1, 1) for (za, zb) in ((z0, z0 + c), (z1, z1 - c)) for (y, z) in ((y0, za), (y1 - c, za), (y1, zb))],
                   marco if (i + semilla) % 3 else M)
    else:
        if cerco:
            a = alto + 0.012
            for (nx, nz) in CARAS.values():
                if nz:
                    madero(p, (-hw(alto) - 0.02, a, nz * (hd(alto) - 0.012)), (hw(alto) + 0.02, a, nz * (hd(alto) - 0.012)), 0.075, 0.055, marco, bisel=0.0)
                else:
                    madero(p, (nx * (hw(alto) - 0.012), a, -hd(alto) + 0.02), (nx * (hw(alto) - 0.012), a, hd(alto) - 0.02), 0.075, 0.055, marco, bisel=0.0)
        if llena:
            # Montón a granel: un bulto bajo y unos cuantos trozos encima.
            ww, dd = hw(alto) - 0.05, hd(alto) - 0.05
            p.hull([(ww * math.cos(a) * k, alto - 0.07 + 0.07 * (1.0 - k * k) + rng.uniform(-0.01, 0.01), dd * math.sin(a) * k)
                    for k in (1.0, 0.55) for a in [2 * math.pi * i / 7 + k for i in range(7)]], llena)
            for i in range(5):
                c = (rng.uniform(-ww, ww) * 0.6, alto + rng.uniform(-0.01, 0.025), rng.uniform(-dd, dd) * 0.6)
                r = rng.uniform(0.05, 0.085)
                p.hull([(c[0] + r * rng.uniform(-1.0, 1.0), c[1] + r * rng.uniform(-0.5, 0.7), c[2] + r * rng.uniform(-1.0, 1.0)) for _ in range(6)],
                       llena if i % 2 else "PiedraAldea")


def caja_a():
    """Cajón abierto de 0,7 × 0,6 × 0,46, algo abierto hacia arriba, con aspa, cerco claro y carga oscura."""
    p = piece("Caja_A")
    caja(p, 0.70, 0.60, 0.46, 1, tapa=False, aspas={"frente": "x", "derecha": "/"}, abre=0.025, llena=CARBON, cerco=True)
    return p


def caja_b():
    """Caja cerrada de 0,5 de lado: tablas verticales, esquineras, una diagonal en el frente y tapa de tres tablas."""
    p = piece("Caja_B")
    caja(p, 0.50, 0.50, 0.50, 2, tapa=True, aspas={"frente": "/", "derecha": "\\"})
    return p


def tonel(p, radio, alto, seg=12, duela=MO, cerco=MC, boca=MO, aros=(0.15, 0.5, 0.85), fondo_boca=0.035, panza=0.2,
          cortes=(0.0, 0.14, 0.32, 0.5, 0.68, 0.86, 1.0)):
    """Barril o cuba: torno de `seg` caras planas (cada cara se lee como una duela), panzudo, con aros que
    sobresalen y la boca rehundida. Origen en el centro de su base."""
    def r(t):
        return radio * (1.0 - panza + panza * math.sin(math.pi * (0.1 + 0.8 * t)))

    perfil = [(r(t), alto * t) for t in cortes]
    perfil += [(r(1.0) - 0.028, alto), (r(1.0) - 0.028, alto - fondo_boca)]
    p.lathe(perfil, duela, segments=seg, smooth=False, cap=False)
    disco(p, (0.0, alto - fondo_boca, 0.0), r(1.0) - 0.028, boca, seg=seg)
    for t in aros:
        rr, y = r(t), alto * t
        p.lathe([(rr + 0.02, y - 0.028), (rr + 0.02, y + 0.022), (rr + 0.002, y + 0.03)], cerco, segments=seg, smooth=False, cap=False)


def barril():
    """Barril de 0,52 de panza y 0,78 de alto: duelas oscuras, tres aros claros y la boca rehundida."""
    p = piece("Barril")
    tonel(p, 0.26, 0.78)
    return p


def nasa():
    """Nasa de 0,54 × 0,62: huevo de fondo oscuro envuelto en una red de tiras claras cruzadas en rombos, con
    aro arriba y abajo. Origen en el centro de su base."""
    p = piece("Nasa")
    perfil = [(0.11, 0.0), (0.19, 0.06), (0.25, 0.19), (0.27, 0.33), (0.235, 0.47), (0.155, 0.57), (0.10, 0.61)]

    def radio(y):
        for (r0, y0), (r1, y1) in zip(perfil, perfil[1:]):
            if y <= y1:
                return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
        return perfil[-1][0]

    p.lathe(perfil, HUECO, segments=10, smooth=True)
    # Red: dos familias de tiras en hélice, pegadas al huevo y mirando hacia fuera.
    tiras, pasos = 8, 5
    for sentido in (1, -1):
        for k in range(tiras):
            verts, caras = [], []
            for j in range(pasos + 1):
                y = 0.03 + 0.57 * j / pasos
                a = 2 * math.pi * k / tiras + sentido * math.radians(105.0) * j / pasos
                r = radio(y) + 0.012
                ancho = 0.016 / max(r, 0.05)
                for da in (-ancho, ancho):
                    verts.append((r * math.cos(a + da), y, r * math.sin(a + da)))
            for j in range(pasos):
                caras.append(([2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2], CU))
            malla(p, verts, caras, liso=True, desde=(0.0, 0.3, 0.0))
    aro(p, (0.0, 0.035, 0.0), (0.0, 1.0, 0.0), 0.165, 0.022, CU, n=8, lados=3)
    aro(p, (0.0, 0.605, 0.0), (0.0, 1.0, 0.0), 0.105, 0.022, CU, n=8, lados=3)
    return p


def rollo_cuerda():
    """Rollo de maroma de 0,6 de diámetro: tres vueltas apiladas y el chicote por el suelo."""
    p = piece("Rollo_Cuerda")
    pts = []
    vueltas, por_vuelta = 3.0, 16
    for i in range(int(vueltas * por_vuelta) + 1):
        a = 2 * math.pi * i / por_vuelta
        capa = i / por_vuelta
        r = 0.25 + 0.015 * math.sin(a * 1.7 + 1.0) - 0.012 * capa
        pts.append((r * math.cos(a), 0.04 + 0.072 * capa, r * math.sin(a)))
    soga(p, pts, 0.04)
    soga(p, [(0.25, 0.04, 0.0), (0.27, 0.038, -0.1), (0.32, 0.036, -0.19), (0.40, 0.036, -0.245), (0.49, 0.036, -0.25), (0.57, 0.036, -0.21)], 0.038)
    return p


# ================================================================ Puesto del mercader
#
# det-puesto.jpg (se compara con la vista iso: enseña el frente y el hastial izquierdo):
# 1. toldo a dos aguas con la cumbrera a lo largo, de lona granate con paños crema: uno ancho arriba y dos
#    abajo, con una franja granate entre medias y otra en cada punta (remiendos de borde torcido);
# 2. borde del alero deshilachado, en lenguas desiguales; 3. la lona hace bolsa entre los pares y acaba sobre
#    el par del hastial, sin volar; 4. hastial de madera a la vista: tirante grueso, pares y pendolón;
# 5. cuatro postes gruesos (25 cm) con jabalcones; 6. farol colgado del tirante del hastial izquierdo;
# 7. mesa baja de tablón grueso sobre dos tacos, con un armario de cuarterones detrás; 8. cuba de pescado junto
#    al poste de la derecha; 9. dos cajas con tapa en el hastial izquierdo; 10. suelo de tablas.

ALTO_MOSTRADOR = 0.50
FAROL_DEL_PUESTO = (-1.30, 1.20, -0.26)       # anilla; el farol va a 0,66 de su tamaño


def saco(p, c, r, semilla):
    """Saco de arpillera lleno, con el cuello atado."""
    elipsoide(p, (c[0], c[1] + r * 0.72, c[2]), (r, r * 0.78, r * 0.9), LC, semilla=semilla, relieve=0.16, subdiv=1)
    p.lathe([(r * 0.3, c[1] + r * 1.3), (r * 0.2, c[1] + r * 1.45), (r * 0.34, c[1] + r * 1.62)], LC, center=(c[0], 0.0, c[2]), segments=6, smooth=False)


def tinaja(p, c, r, alto, mat="TejaClara", seg=6):
    """Tinaja de barro panzuda, con el cuello estrecho."""
    x, y, z = c
    p.lathe([(r * 0.62, y), (r, y + alto * 0.3), (r * 0.95, y + alto * 0.62), (r * 0.5, y + alto * 0.88), (r * 0.62, y + alto)], mat, center=(x, 0.0, z),
            segments=seg)


def pez(p, c, largo, giro, mat):
    """Pescado: huso de pocas caras con la cola abierta."""
    p.push(c[0], c[1], c[2], yaw=giro)
    L = largo / 2
    p.hull([(-L, 0.0, 0.0), (-L * 0.2, 0.035, 0.0), (-L * 0.2, -0.02, 0.045), (-L * 0.2, -0.02, -0.045), (L * 0.6, 0.0, 0.0)], mat)
    p.hull([(L * 0.5, 0.0, 0.0), (L, 0.0, 0.05), (L, 0.0, -0.05), (L * 0.9, 0.014, 0.0)], mat)
    p.pop()


def puesto_mercader():
    """Puesto de 3,0 × 2,0 × 2,1 con la cumbrera a lo largo de x y el frente (mesa) hacia −z. Origen en el
    centro de su planta, a la altura de las tablas del embarcadero; trae su tarima (3 cm más alta) y sus cuatro
    postes bajan 1,8 como pilotes. Es más bajo que el 2,3 del catálogo: en la pintura la cumbrera queda a 2,1 y
    el toldo es tendido (37°). La lona dobla 7 cm pasada la carrera y cae en un faldón de 0,23 con pliegues: las
    lenguas del borde quedan a 1,2 sobre la tarima, como en la pintura.
    La pintura lo dibuja de tres cuartos, con el hastial izquierdo a la vista; girado +5° (como lo pone ahora el
    constructor) se ve de frente y el hastial no asoma. Girado unos −20° enseña el hastial con su armadura."""
    p = piece("Puesto_Mercader")
    rng = random.Random(880)
    X, Z = 1.30, 0.68                 # ejes de los postes
    G = 0.105                         # semigrueso de los postes
    SUELO = 0.03                      # cara de arriba de la tarima
    POSTE, TIRANTE, ALERO, CUMBRE = 1.22, 1.38, 1.50, 2.06
    # Tarima de tablas atravesadas y sus dos largueros.
    cuantas = 10
    for i in range(cuantas):
        x = -1.5 + 3.0 * (i + 0.5) / cuantas
        tabla(p, (x + rng.uniform(-0.01, 0.01), -0.9 - rng.uniform(0.0, 0.05)), (x + rng.uniform(-0.01, 0.01), 0.9 + rng.uniform(0.0, 0.05)),
              3.0 / cuantas - 0.014, 0.06, rng.choice((M, M, MC)), y=SUELO - 0.06 + rng.uniform(-0.004, 0.004), semilla=900 + i)
    for s in (-1, 1):
        madero(p, (-1.5, -0.15, s * Z), (1.5, -0.15, s * Z), 0.14, 0.22, MO, bisel=0.0)
    # Postes gruesos (pilote oscuro abajo); los del frente, con dos vueltas de cuerda.
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * X, sz * Z
            p.hull(cuadro(-1.8, G * 0.84, x, z) + cuadro(-0.26, G * 0.97, x, z), MO)
            p.hull(cuadro(-0.28, G, x, z, 0.02) + cuadro(POSTE, G * 0.94, x, z, 0.02), M)
            if sz < 0:
                atadura(p, (x, POSTE - 0.2, z), (0.0, 1.0, 0.0), G * 0.96, G * 0.96, vueltas=2, grosor=0.024, paso=0.04)
    # Tirantes sobre los postes (no pasan del faldón de la lona), carreras encima, pares, pendolón y cumbrera.
    pend = (CUMBRE - ALERO - 0.05) / Z
    for sx in (-1, 1):
        madero(p, (sx * X, (POSTE + TIRANTE) / 2, -Z - 0.05), (sx * X, (POSTE + TIRANTE) / 2, Z + 0.05), 0.16, TIRANTE - POSTE, MO, bisel=0.02)
        madero(p, (sx * X, TIRANTE, 0.0), (sx * X, CUMBRE - 0.06, 0.0), 0.09, 0.09, MO, bisel=0.0, arriba=(0.0, 0.0, 1.0))
    for sz in (-1, 1):
        madero(p, (-1.44, (TIRANTE + ALERO) / 2, sz * Z), (1.44, (TIRANTE + ALERO) / 2, sz * Z), 0.13, ALERO - TIRANTE, MO, bisel=0.016)
    baja = 0.05 * math.hypot(1.0, pend) + 0.012  # del eje del par a la lona (menos su holgura), en vertical
    for x in (-X, 0.0, X):
        for sz in (-1, 1):
            zf = Z + 0.05
            madero(p, (x, CUMBRE - pend * zf - baja, sz * zf), (x, CUMBRE - baja, 0.0), 0.11 if x else 0.08, 0.10, MO, bisel=0.014 if x else 0.0,
                   arriba=(0.0, 1.0, sz * pend))
    madero(p, (-1.5, CUMBRE - 0.075, 0.0), (1.5, CUMBRE - 0.075, 0.0), 0.08, 0.10, MO, bisel=0.0)
    for sx in (-1, 1):
        testa(p, (sx * 1.5, CUMBRE - 0.075, 0.0), (sx, 0.0, 0.0), 0.08, 0.10)
    # Jabalcones: de cada poste a su carrera y a su tirante.
    for sx in (-1, 1):
        for sz in (-1, 1):
            madero(p, (sx * X, 0.92, sz * Z), (sx * (X - 0.4), TIRANTE + 0.03, sz * Z), 0.085, 0.09, M, bisel=0.0, arriba=(0.0, 0.0, sz))
            madero(p, (sx * X, 0.96, sz * Z), (sx * X, POSTE + 0.04, sz * (Z - 0.3)), 0.085, 0.09, M, bisel=0.0, arriba=(sx, 0.0, 0.0))

    # Lona (det-puesto): apoya en la cumbrera y en los tres pares y hace bolsa entre ellos; al pasar la carrera
    # dobla y cae en un faldón casi vertical, con pliegues que se abren hacia abajo y el borde en lenguas
    # desiguales. El faldón es la tercera parte de lo que se ve del toldo: en sombra, bajo el paño inclinado al
    # sol, es lo que hace leer el toldo como tejado y no como cortina cuando se mira de frente.
    XS = [-1.42, -1.30, -1.02, -0.76, -0.50, -0.25, 0.0, 0.25, 0.50, 0.78, 1.04, 1.30, 1.42]
    QUIEBRO = Z + 0.075               # donde la lona dobla sobre la carrera (en planta, desde la cumbrera)
    tuerce = random.Random(7)

    def cae(x, f):
        """Altura de la lona inclinada en x; f = 0 en la cumbrera y 1 en el quiebro."""
        ax, z = abs(x), f * QUIEBRO
        y = CUMBRE + 0.028 - pend * z
        if ax <= X:
            y -= 0.07 * math.sin(math.pi * ax / X) ** 2 * max(0.0, math.sin(math.pi * f)) ** 0.8
        else:
            y -= 0.04 * ((ax - X) / 0.12) ** 2 * min(1.0, f / 0.3)          # vence pasado el par del hastial
        # Arrugas: la lona no es una chapa (en el quiebro, ninguna: ahí empieza el faldón).
        return y + 0.012 * math.sin(7.3 * x + 5.1 * z) * min(z / 0.2, 1.0) * (1.0 - f ** 4)

    def paños(signo, filas, color, falda, pliegue, semilla, largo_fleco):
        """Un faldón del toldo: el paño inclinado (filas de 0 a 1), el faldón que cae `falda` metros con pliegues de
        `pliegue` y las lenguas del borde. `color(x, banda)` da la lona de cada cara por su x."""
        mueve = {(i, j): (tuerce.uniform(-0.05, 0.05), tuerce.uniform(-0.035, 0.035)) for i in range(1, len(XS) - 1) for j in range(1, len(filas) - 1)}

        def punto(i, j):
            # Los bordes de los remiendos van torcidos: cada cruce de la rejilla se mueve un poco sobre la lona.
            dx, df = mueve.get((i, j), (0.0, 0.0))
            x, f = XS[i] + dx, filas[j] + df
            return (x, cae(x, f), signo * f * QUIEBRO)

        pano(p, punto, range(len(XS)), range(len(filas)), lambda i, j: color((XS[i] + XS[i + 1]) / 2, j))
        for (i, lado) in ((0, -1.0), (len(XS) - 1, 1.0)):
            fleco(p, [punto(i, j) for j in range(len(filas))], [color(XS[i] + lado * -0.05, j) for j in range(len(filas) - 1)], 0.08, semilla + 3 + i,
                  baja=(lado * 0.2, -1.0, 0.0), fuera=(lado, 0.3, 0.0), ancho=0.15)
        # Faldón: columnas de unos 10 cm (cada tramo de XS en dos o tres), alternando dentro y fuera: los pliegues.
        xf = [XS[0]]
        for a, b in zip(XS, XS[1:]):
            k = max(1, round((b - a) / 0.1))
            xf += [a + (b - a) * q / k for q in range(1, k + 1)]
        sale = [0.0 if q in (0, len(xf) - 1) else (1.0 if q % 2 else -0.6) * tuerce.uniform(0.6, 1.0) for q in range(len(xf))]

        def cuelga(q, g):
            x = xf[q]
            return (x, cae(x, 1.0) - falda * g + 0.012 * g * tuerce.uniform(-1.0, 1.0) * (q % 3 == 1),
                    signo * (QUIEBRO + 0.035 * g + pliegue * sale[q] * g ** 0.7))

        bordes = [cuelga(q, 1.0) for q in range(len(xf))]
        pano(p, lambda q, g: cuelga(q, (0.0, 0.5, 1.0)[g]) if g < 2 else bordes[q], range(len(xf)), range(3),
             lambda q, g: color((xf[q] + xf[q + 1]) / 2, len(filas) - 2), fuera=(0.0, 0.0, signo))
        fleco(p, bordes, [color((xf[q] + xf[q + 1]) / 2, len(filas) - 2) for q in range(len(xf) - 1)], largo_fleco, semilla,
              baja=(0.0, -1.0, signo * 0.08), fuera=(0.0, 0.1, signo), ancho=0.1)

    def frente(x, banda):
        # Arriba, un paño crema ancho entre puntas granate; en medio, una franja granate; abajo y en el faldón, dos
        # paños crema con un remiendo granate entre ellos y las puntas granate.
        if banda <= 1:
            return LC if -1.02 < x < 0.78 else LR
        if banda == 2:
            return LR
        return LC if (-0.76 < x < -0.25 or 0.0 < x < 1.04) else LR

    def trasera(x, banda):
        return LC if (-0.80 < x < -0.27 or 0.25 < x < 0.75) else LR

    paños(-1, [0.0, 0.3, 0.6, 0.72, 0.86, 1.0], frente, 0.23, 0.026, 21, 0.11)
    paños(1, [0.0, 0.5, 1.0], trasera, 0.12, 0.0, 22, 0.06)

    # Mesa baja por el frente: tablón grueso sobre dos tacos.
    x0, x1, zm = -0.22, 0.70, -0.42
    bloque(p, ((x0 + x1) / 2, ALTO_MOSTRADOR - 0.045, zm), (x1 - x0, 0.09, 0.46), MC, bisel=0.02, azar=0.008, semilla=11)
    for x in (x0 + 0.14, x1 - 0.14):
        bloque(p, (x, (SUELO + ALTO_MOSTRADOR - 0.09) / 2, zm), (0.17, ALTO_MOSTRADOR - 0.09 - SUELO, 0.36), M, bisel=0.02, semilla=int(x * 10))
    # Género sobre la mesa: un cajón de pescado, una tinaja y un saco.
    p.push(x0 + 0.26, ALTO_MOSTRADOR, zm - 0.02, yaw=7.0)
    caja(p, 0.40, 0.30, 0.14, 31, tapa=False, lados=("frente", "izquierda", "derecha"))
    p.pop()
    for i, (dx, dz, giro) in enumerate(((-0.06, -0.03, 20.0), (0.05, 0.03, -15.0), (0.0, -0.06, 70.0))):
        pez(p, (x0 + 0.26 + dx, ALTO_MOSTRADOR + 0.135 + 0.012 * i, zm - 0.02 + dz), 0.24, giro, FC if i != 1 else LA)
    tinaja(p, (x1 - 0.13, ALTO_MOSTRADOR, zm - 0.07), 0.09, 0.22)
    saco(p, (x1 - 0.34, ALTO_MOSTRADOR, zm + 0.05), 0.12, 4)
    # Armario de cuarterones detrás de la mesa, con género encima.
    ax0, ax1, az0, az1, ay = -0.18, 0.66, -0.14, 0.22, 0.98
    p.box(ax0, ax1, SUELO, ay, az0 + 0.02, az1, MO)
    for x in (ax0, (ax0 + ax1) / 2 - 0.035, ax1 - 0.07):
        p.box(x, x + 0.07, SUELO, ay, az0, az0 + 0.03, M)
    for y in (SUELO, 0.5, ay - 0.07):
        p.box(ax0, ax1, y, y + 0.07, az0 - 0.004, az0 + 0.03, M)
    bloque(p, ((ax0 + ax1) / 2, ay + 0.02, (az0 + az1) / 2), (ax1 - ax0 + 0.06, 0.045, az1 - az0 + 0.06), M, bisel=0.012)
    p.push(ax0 + 0.2, ay + 0.042, 0.05, yaw=-6.0)
    caja(p, 0.30, 0.24, 0.22, 34, aspas={"frente": "/"}, lados=("frente", "izquierda"))
    p.pop()
    tinaja(p, (ax0 + 0.52, ay + 0.042, 0.02), 0.085, 0.24, "TejaRoja")
    tinaja(p, (ax0 + 0.72, ay + 0.042, 0.06), 0.07, 0.18)
    # Cuba de pescado junto al poste de la derecha.
    p.push(0.98, SUELO, -0.36)
    tonel(p, 0.25, 0.5, seg=10, duela=M, cerco=FE, boca=HUECO, aros=(0.2, 0.8), fondo_boca=0.06, panza=0.1, cortes=(0.0, 0.5, 1.0))
    for i, (dx, dz, giro) in enumerate(((-0.07, 0.02, 10.0), (0.06, -0.05, -40.0), (0.04, 0.08, 95.0), (-0.03, -0.09, 150.0))):
        pez(p, (dx, 0.47 + 0.012 * i, dz), 0.27, giro, (FC, LA, FC, "TejaClara")[i])
    p.pop()
    # Dos cajas con tapa en el hastial izquierdo, bajo el farol: arrimadas a la punta para que, de frente, no
    # tapen la mesa.
    p.push(-0.95, SUELO, 0.24, yaw=-5.0)
    caja(p, 0.62, 0.56, 0.62, 32, aspas={"izquierda": "/"}, lados=("frente", "izquierda"))
    p.pop()
    p.push(-0.92, SUELO, -0.30, yaw=9.0)
    caja(p, 0.48, 0.46, 0.44, 33, lados=("frente", "izquierda", "derecha"))
    p.pop()
    saco(p, (-0.4, SUELO, 0.5), 0.17, 8)
    # Farol del hastial izquierdo, colgado del tirante por un gancho.
    aro(p, (FAROL_DEL_PUESTO[0], POSTE - 0.012, FAROL_DEL_PUESTO[2]), (0.0, 0.0, 1.0), 0.03, 0.012, FE, n=6, lados=3)
    farol(p, FAROL_DEL_PUESTO, k=0.66)
    return p


# ================================================================ Barca del Barquero
#
# det-barca.jpg: 1. casco panzudo y romo por las dos puntas, de tracas montadas una sobre otra (tingladillo);
# 2. regala gruesa y clara que da toda la vuelta; 3. debajo, banda granate y, a ras de agua, fondo gris verdoso;
# 4. roda recta y tendida que acaba en un taco por encima de la borda; codaste grueso echado hacia atrás;
# 5. por dentro, tablas verticales con la junta oscura; 6. suelo de tablas, bancada en medio, banco de proa y
# tarima de popa con un cabo adujado; 7. toldo casi plano sobre cuatro palos: crema, granate, crema, con una
# faldilla en ondas que cae por los cuatro lados; 8. un cabo cruza el toldo por encima y cuelga con su borla;
# 9. farol colgado de la punta de la cumbrera, en la proa, entre los dos palos; 10. remo apoyado en la regala
# con la pala en el agua; 11. pletinas de hierro gris en el costado.

FLOTACION_BARCA = 0.50        # altura de la regala sobre el agua en el centro (el origen está a ras de agua)
FAROL_DE_LA_BARCA = (-1.12, 1.63, 0.0)        # anilla; el farol va a 0,8 de su tamaño


def barca():
    """Bote de 3,3 × 1,3 con la proa hacia −x y la popa hacia +x. Origen en el centro de su planta, a ras de
    agua: cala 0,22 y la regala queda a 0,50 en el centro, 0,66 en la proa y 0,60 en la popa. El costado que
    mira a la cámara es el de −z."""
    p = piece("Barca")
    X0, ESLORA = -1.65, 3.30
    EST = [0.0, 0.025, 0.065, 0.12, 0.20, 0.30, 0.42, 0.55, 0.67, 0.78, 0.87, 0.93, 0.975, 1.0]
    MANGA = [0.03, 0.16, 0.29, 0.40, 0.505, 0.585, 0.635, 0.65, 0.635, 0.585, 0.50, 0.41, 0.27, 0.10]
    BORDA = [0.66, 0.648, 0.628, 0.60, 0.565, 0.53, 0.508, 0.50, 0.503, 0.518, 0.54, 0.562, 0.585, 0.60]
    QUILLA = [0.30, 0.16, 0.04, -0.07, -0.16, -0.21, -0.22, -0.22, -0.215, -0.19, -0.14, -0.08, -0.01, 0.07]

    def entre(valores, u):
        u = min(max(u, 0.0), 1.0)
        for k in range(len(EST) - 1):
            if u <= EST[k + 1]:
                return valores[k] + (valores[k + 1] - valores[k]) * (u - EST[k]) / (EST[k + 1] - EST[k])
        return valores[-1]

    def manga(u):
        return entre(MANGA, u)

    def borda(u):
        return entre(BORDA, u)

    def quilla(u):
        return entre(QUILLA, u)

    def de_x(x):
        return (x - X0) / ESLORA

    def seccion(u, t):
        """Media cuaderna: (z, y) del forro a la altura relativa t (0 = quilla, 1 = borda)."""
        th = t * math.pi / 2
        e = 0.72 + 0.45 * max(0.0, 1.0 - u / 0.25)          # la proa, más en V
        return manga(u) * math.sin(th) ** e, quilla(u) + (borda(u) - quilla(u)) * (1.0 - math.cos(th) ** 1.35)

    def pt(u, t, lado=1, fuera=0.0, dy=0.0):
        z, y = seccion(u, t)
        if fuera:
            z0, y0 = seccion(u, max(t - 0.03, 0.0))
            z1, y1 = seccion(u, min(t + 0.03, 1.0))
            n = math.hypot(z1 - z0, y1 - y0) or 1.0
            z += fuera * (y1 - y0) / n
            y -= fuera * (z1 - z0) / n
        return (X0 + ESLORA * u, y + dy, lado * max(z, 0.004))

    def interior(u, y):
        """Semimanga por dentro del forro a la altura y."""
        a, b = 0.0, 1.0
        for _ in range(24):
            m = (a + b) / 2
            if seccion(u, m)[1] < y:
                a = m
            else:
                b = m
        return seccion(u, (a + b) / 2)[0] - 0.04

    TRACAS = [([0.0, 0.30, 0.48], MV), ([0.48, 0.61], MV), ([0.61, 0.73], MG), ([0.73, 0.85], MG), ([0.85, 1.0], M)]
    centro = (0.0, 0.25, 0.0)
    n = len(EST)
    for lado in (-1, 1):
        # Forro: cada traca monta 2 cm sobre la de abajo.
        for j, (filas, mat) in enumerate(TRACAS):
            m = len(filas)
            verts = [pt(u, t, lado, fuera=(0.02 * (1.0 - q / (m - 1)) if j > 0 else 0.0)) for u in EST for q, t in enumerate(filas)]
            caras = [([i * m + q, (i + 1) * m + q, (i + 1) * m + q + 1, i * m + q + 1], mat) for i in range(n - 1) for q in range(m - 1)]
            malla(p, verts, caras, liso=True, desde=centro)
        # Forro por dentro.
        dentro = EST[1:]
        filas = [0.24, 0.5, 0.72, 0.88, 1.0]
        m = len(filas)
        verts = [pt(u, t, lado, fuera=-0.035) for u in dentro for t in filas]
        caras = [([i * m + q, (i + 1) * m + q, (i + 1) * m + q + 1, i * m + q + 1], MO) for i in range(len(dentro) - 1) for q in range(m - 1)]
        malla(p, verts, caras, liso=True, desde=centro, dentro=True)
        # Regala: listón grueso y claro que remata la borda por fuera, por arriba y por dentro.
        A, B, C, D = [], [], [], []
        for u in EST:
            mete = -min(0.085, manga(u) - 0.012)
            A.append(pt(u, 0.84, lado, fuera=0.05))
            B.append(pt(u, 1.0, lado, fuera=0.05, dy=0.035))
            C.append(pt(u, 1.0, lado, fuera=mete, dy=0.035))
            D.append(pt(u, 0.93, lado, fuera=mete))
        for (abajo, arriba, opciones) in ((A, B, {"desde": centro}), (B, C, {"fuera": (0.0, 1.0, 0.0)}), (C, D, {"desde": centro, "dentro": True})):
            malla(p, abajo + arriba, [([i, i + 1, n + i + 1, n + i], MC) for i in range(n - 1)], liso=False, **opciones)
    # Tablas verticales por dentro del costado del fondo (el que la cámara ve por dentro), con la junta oscura.
    xb, cual = -1.12, 0
    while xb < 1.32:
        ancho = 0.17
        filas = [0.34, 0.55, 0.75, 0.9, 0.985]
        m = len(filas)
        verts = [pt(de_x(x), t, 1, fuera=-0.047) for x in (xb + 0.012, xb + ancho - 0.012) for t in filas]
        malla(p, verts, [([q, q + 1, m + q + 1, m + q], MC if cual % 3 == 1 else M) for q in range(m - 1)], liso=True, desde=centro, dentro=True)
        xb += ancho
        cual += 1
    # Espejo de popa, estrecho, y la regala que lo cruza.
    filas = [0.0, 0.3, 0.48, 0.61, 0.73, 0.85, 1.0]
    m = len(filas)
    verts = [pt(1.0, t, lado) for lado in (1, -1) for t in filas]
    caras = [([0, 1, m + 1], MV)] + [([q, q + 1, m + q + 1, m + q], MV if filas[q + 1] <= 0.61 else MG if filas[q + 1] <= 0.85 else M) for q in range(1, m - 1)]
    malla(p, verts, caras, fuera=(1.0, 0.0, 0.0))
    madero(p, (X0 + ESLORA - 0.035, borda(1.0) - 0.005, -manga(1.0) - 0.05), (X0 + ESLORA - 0.035, borda(1.0) - 0.005, manga(1.0) + 0.05), 0.13, 0.085, MC, bisel=0.014)
    filas = [0.24, 0.5, 0.72, 0.88, 1.0]
    m = len(filas)
    verts = [(x - 0.035, y, z) for lado in (1, -1) for (x, y, z) in (pt(1.0, t, lado, fuera=-0.035) for t in filas)]
    malla(p, verts, [([q, q + 1, m + q + 1, m + q], MO) for q in range(m - 1)], fuera=(-1.0, 0.0, 0.0))
    # Cubierta de proa: cierra el hueco entre las bordas hasta el banco.
    ua, ub = 0.012, 0.115
    p.hull([(X0 + ESLORA * u, borda(u) - 0.055 + dy, s * (manga(u) - 0.02)) for u in (ua, ub) for s in (-1, 1) for dy in (0.0, 0.04)], M)
    # Codaste: madero grueso echado hacia atrás, con la testa clara.
    madero(p, (1.60, 0.25, 0.0), (1.80, 1.02, 0.0), 0.15, 0.10, M, bisel=0.016, arriba=(1.0, 0.0, 0.0), k=(1.0, 0.9))
    testa(p, (1.80, 1.02, 0.0), (0.2, 0.77, 0.0), 0.135, 0.09, arriba=(1.0, 0.0, 0.0))
    # Roda: recta y tendida desde el pie hasta un taco por encima de la borda.
    roda = [(X0 + 0.44, -0.11), (X0 + 0.21, 0.035), (X0 + 0.075, 0.17), (X0 - 0.03, 0.36), (X0 - 0.075, 0.80)]
    for (a, b) in zip(roda, roda[1:]):
        d = Vector((b[0] - a[0], b[1] - a[1], 0.0)).normalized() * 0.02
        madero(p, (a[0] - d.x, a[1] - d.y, 0.0), (b[0] + d.x, b[1] + d.y, 0.0), 0.095, 0.13, M, bisel=0.016, arriba=(-1.0, 0.0, 0.0))
    testa(p, (X0 - 0.077, 0.82, 0.0), (-0.045, 0.44, 0.0), 0.095, 0.13, arriba=(-1.0, 0.0, 0.0))
    # Suelo de tablas.
    for i, (z, xa, xb) in enumerate(((-0.27, -0.45, 0.95), (-0.135, -0.95, 1.2), (0.0, -1.0, 1.25), (0.135, -0.95, 1.2), (0.27, -0.45, 0.95))):
        tabla(p, (xa, z), (xb, z), 0.126, 0.035, MO if i % 2 else M, y=-0.105, semilla=60 + i, canto=0.008)
    # Banco de proa, bancada del centro y tarima de popa.
    def bancada(x0, x1, y, mat, grueso=0.05):
        """Tablón de banda a banda entre x0 y x1, con la cara de arriba a la altura y: cada punta sigue el forro."""
        pts = []
        for x in (x0, x1):
            z = interior(de_x(x), y) + 0.004
            pts += [(x, yy, s * z) for s in (-1, 1) for yy in (y - grueso, y)]
        p.hull(pts, mat)

    bancada(-1.15, -0.96, 0.36, M)
    bancada(0.0, 0.25, 0.28, MC)
    xa, xb, yq = 0.80, 1.60, 0.31
    bancada(xa, 1.2, yq, M)
    bancada(1.2, 1.46, yq, M)
    bancada(1.46, xb, yq, M)
    za = interior(de_x(xa), yq)
    p.box(xa - 0.03, xa + 0.02, -0.08, yq - 0.05, -za * 0.8, za * 0.8, MO)
    soga(p, [(1.12 + 0.13 * math.cos(a), yq + 0.03 + 0.012 * i / 9, 0.1 + 0.13 * math.sin(a)) for i, a in enumerate([2 * math.pi * i / 9 for i in range(19)])],
         0.028)
    # Clavos de latón en la cara de la regala que mira a la cámara.
    for i in range(10):
        u = 0.09 + 0.86 * i / 9 + (0.012 if i % 2 else -0.008)
        x, y, z = pt(u, 0.93, -1, fuera=0.052)
        malla(p, [(x - 0.02, y - 0.02, z), (x + 0.02, y - 0.02, z), (x + 0.02, y + 0.02, z), (x - 0.02, y + 0.02, z), (x, y, z - 0.014)],
              [([0, 1, 4], LA), ([1, 2, 4], LA), ([2, 3, 4], LA), ([3, 0, 4], LA)], desde=(x, y, z + 0.1))
    # Pletinas de hierro en el costado que mira a la cámara, colgando de la regala.
    for xq in (-0.16, 0.86):
        u = de_x(xq)
        a, b = pt(u, 0.70, -1, fuera=0.03), pt(u, 0.93, -1, fuera=0.058)
        p.hull([(x + dx, y, z + dz) for (x, y, z) in (a, b) for dx in (-0.05, 0.05) for dz in (-0.012, 0.012)], FC)

    # Toldo: cuatro palos, dos largueros, dos travesaños y cumbrera; la lona apoya en la cumbrera y en los largueros.
    XA, XB, ZP, YT = -0.80, 0.80, 0.50, 1.56
    for xq in (XA, XB):
        u = de_x(xq)
        for s in (-1, 1):
            pie = (xq, borda(u) - 0.14, s * (manga(u) - 0.11))
            madero(p, pie, (xq, YT - 0.02, s * ZP), 0.085, 0.085, MC, bisel=0.014, arriba=(0.0, 0.0, 1.0))
            if s < 0:
                atadura(p, (xq, borda(u) + 0.12, s * (manga(u) - 0.11 + (ZP - manga(u) + 0.11) * 0.24)), (0.0, 1.0, 0.0), 0.045, 0.045, vueltas=2, grosor=0.018,
                        paso=0.034)
        madero(p, (xq, YT - 0.015, -ZP), (xq, YT - 0.015, ZP), 0.06, 0.07, M, bisel=0.0)
        madero(p, (xq, YT + 0.01, 0.0), (xq, YT + 0.085, 0.0), 0.05, 0.05, M, bisel=0.0, arriba=(0.0, 0.0, 1.0))
    for s in (-1, 1):
        madero(p, (XA - 0.04, YT - 0.015, s * ZP), (XB + 0.04, YT - 0.015, s * ZP), 0.06, 0.07, M, bisel=0.0)
    madero(p, (XA - 0.46, YT + 0.105, 0.0), (XB + 0.2, YT + 0.105, 0.0), 0.06, 0.06, M, bisel=0.012)
    testa(p, (XA - 0.46, YT + 0.105, 0.0), (-1.0, 0.0, 0.0), 0.06, 0.06)
    LX = [-0.96, -0.80, -0.41, -0.10, 0.22, 0.53, 0.80, 1.08]
    ZS = [-0.585, -0.50, -0.26, 0.0, 0.26, 0.50, 0.585]
    PERFIL = [(0.0, 0.152), (0.26, 0.072), (0.50, 0.04), (0.585, -0.02)]

    def lona(x, z):
        az = min(abs(z), PERFIL[-1][0])
        y = YT + PERFIL[-1][1]
        for (z0, y0), (z1, y1) in zip(PERFIL, PERFIL[1:]):
            if az <= z1:
                y = YT + y0 + (y1 - y0) * (az - z0) / (z1 - z0)
                break
        if x < XA:
            y -= 0.035 * ((XA - x) / (XA - LX[0])) ** 2 * min(az / 0.26, 1.0)       # en la cumbrera no cae: la sostiene
        elif x > XB:
            y -= 0.05 * ((x - XB) / (LX[-1] - XB)) ** 2 * min(0.3 + az / 0.26, 1.0)
        else:
            y -= 0.02 * math.sin(math.pi * (x - XA) / (XB - XA)) * max(0.0, 1.0 - abs(az - 0.26) / 0.24)
        return (x, y, z)

    def raya(i, j=0):
        return LR if 2 <= i <= 4 else LC

    pano(p, lona, LX, ZS, raya)
    for (z, s) in ((ZS[0], -1.0), (ZS[-1], 1.0)):
        fleco(p, [lona(x, z) for x in LX], [raya(i) for i in range(len(LX) - 1)], 0.15, 40, baja=(0.0, -1.0, s * 0.12), fuera=(0.0, 0.2, s), onda=True, ancho=0.17)
    for (x, s) in ((LX[0], -1.0), (LX[-1], 1.0)):
        fleco(p, [lona(x, z) for z in ZS], [LC] * (len(ZS) - 1), 0.11, 41, baja=(s * 0.1, -1.0, 0.0), fuera=(s, 0.2, 0.0), onda=True, ancho=0.17)
    # Cabo que cruza el toldo por encima de la franja granate y cuelga, con su borla, por el lado de la cámara.
    xc = 0.06
    cabo = [(xc, lona(xc, z)[1] + 0.022, z) for z in (0.585, 0.5, 0.38, 0.26, 0.13, 0.0, -0.13, -0.26, -0.38, -0.5, -0.585)]
    cabo += [(xc, YT - 0.1, -0.615), (xc + 0.01, YT - 0.2, -0.62), (xc, YT - 0.3, -0.618)]
    soga(p, cabo, 0.02, tapas=False)
    for (xq, yq, zq) in ((xc, YT - 0.3, -0.618), (0.66, YT - 0.2, -ZP - 0.05)):
        if xq != xc:
            soga(p, [(xq, YT - 0.03, zq), (xq + 0.008, YT - 0.11, zq - 0.006), (xq, yq, zq)], 0.018, tapas=False)
        p.hull([(xq, yq + 0.01, zq), (xq - 0.035, yq - 0.05, zq), (xq + 0.035, yq - 0.05, zq), (xq, yq - 0.05, zq - 0.035), (xq, yq - 0.05, zq + 0.035),
                (xq, yq - 0.13, zq)], CU)
    # Farol de proa: cuelga de la punta de la cumbrera, entre los dos palos.
    fx, fy, fz = FAROL_DE_LA_BARCA
    aro(p, (fx, fy + 0.012, fz), (0.0, 0.0, 1.0), 0.03, 0.012, FE, n=6, lados=3)
    farol(p, FAROL_DE_LA_BARCA, k=0.8)
    # Remo: cuelga de su tolete en la regala que mira a la cámara, con la pala en el agua.
    ur = de_x(0.38)
    tolete = Vector((0.38, borda(ur) + 0.085, -manga(ur) - 0.01))
    pala = Vector((0.82, -0.07, -1.27))
    d = (pala - tolete).normalized()
    puno = tolete - d * 0.5
    cuello = pala - d * 0.5
    p.sweep([tuple(puno), tuple(tolete), tuple(cuello)], [0.027, 0.027, 0.024], MC, segments=6)
    madero(p, tuple(cuello - d * 0.03), tuple(pala), 0.15, 0.032, MC, bisel=0.008, k=(0.42, 1.0))
    for dx in (-0.05, 0.05):
        p.box(0.38 + dx - 0.014, 0.38 + dx + 0.014, borda(ur) + 0.03, borda(ur) + 0.15, -manga(ur) - 0.03, -manga(ur) + 0.012, FC)
    return p


# ================================================================ Depósito de agua
#
# det-deposito.jpg: 1. cuba alta de duelas, cada una de su tono (alguna clara, alguna gris); 2. tres aros de
# hierro: arriba, en medio y abajo; 3. tapa cónica de tablas en abanico que vuela sobre la cuba; 4. pomo en
# tambor con su remate; 5. caballete de cuatro patas con cruces en los cuatro lados; 6. marco de vigas que
# asoman por las esquinas, con una pletina delante; 7. tubería gruesa de hierro gris que sale de abajo a la
# derecha, hace un codo y baja; 8. bridas de latón en la tubería.

TUBO_SALE = (0.66, 1.29, -0.15)       # donde la tubería sale de la cuba, a ras de su fondo
TUBO_ACABA = (1.20, -0.60, -0.15)     # boca de abajo, sobre la pila


def deposito_agua():
    """Cuba de 1,4 de diámetro sobre un caballete de 1,0. Origen en el centro de su planta, en el suelo de la
    terraza. La tubería sale hacia +x y baja hasta 0,6 por debajo del suelo de la terraza."""
    p = piece("Deposito_Agua")
    rng = random.Random(402)
    PATA = 0.5
    # Caballete: patas, cruces y marco.
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.hull(cuadro(0.0, 0.08, sx * PATA, sz * PATA, 0.016) + cuadro(0.92, 0.074, sx * PATA, sz * PATA, 0.016), M)
            bloque(p, (sx * PATA, 0.03, sz * PATA), (0.26, 0.06, 0.26), "PiedraAldea", bisel=0.02, azar=0.01, semilla=sx * 2 + sz)
    for (nx, nz) in ((0, -1), (0, 1), (1, 0), (-1, 0)):
        for signo in (1, -1):
            sale = 0.085 + 0.03 * signo
            if nz:
                a, b = (-signo * PATA, 0.16, nz * (PATA + sale)), (signo * PATA, 0.86, nz * (PATA + sale))
            else:
                a, b = (nx * (PATA + sale), 0.16, -signo * PATA), (nx * (PATA + sale), 0.86, signo * PATA)
            madero(p, a, b, 0.085, 0.035, M if signo > 0 else MO, bisel=0.0, arriba=(nx, 0.0, nz))
    for s in (-1, 1):
        madero(p, (-0.76, 0.96, s * PATA), (0.76, 0.96, s * PATA), 0.16, 0.14, MO, bisel=0.02)
        madero(p, (s * PATA, 1.07, -0.76), (s * PATA, 1.07, 0.76), 0.16, 0.12, MO, bisel=0.02)
    p.box(-0.07, 0.07, 0.90, 1.02, -PATA - 0.1, -PATA - 0.078, FC)
    cuantas = 6
    for i in range(cuantas):
        z = -0.72 + 1.44 * (i + 0.5) / cuantas
        tabla(p, (-0.72, z), (0.72, z), 1.44 / cuantas - 0.01, 0.045, M if i % 2 else MO, y=1.125, semilla=20 + i)
    # Cuba: duelas sueltas, cada una con su tono, su grueso y su altura.
    Y0, Y1, R0, R1 = 1.17, 2.35, 0.70, 0.672
    duelas = 28
    for i in range(duelas):
        a0, a1 = 2 * math.pi * (i + 0.03) / duelas, 2 * math.pi * (i + 0.97) / duelas
        sale = rng.uniform(0.0, 0.012)
        arriba = Y1 + rng.uniform(-0.012, 0.02)
        mat = rng.choice([M] * 6 + [MC] * 2 + [MO] * 2)
        p.hull([(r * math.cos(a), y, r * math.sin(a)) for (y, rr) in ((Y0, R0 + sale), (arriba, R1 + sale)) for a in (a0, a1) for r in (rr - 0.06, rr)], mat)
    for y in (Y0 + 0.09, (Y0 + Y1) / 2 - 0.02, Y1 - 0.13):
        r = R0 + (R1 - R0) * (y - Y0) / (Y1 - Y0)
        p.lathe([(r + 0.012, y - 0.04), (r + 0.03, y - 0.026), (r + 0.03, y + 0.026), (r + 0.012, y + 0.04)], FE, segments=duelas, smooth=False, cap=False)
        p.box(-0.05, 0.05, y - 0.035, y + 0.035, -r - 0.05, -r - 0.02, FC)
    # Tapa cónica de tablas en abanico, pomo y remate.
    tablas = 14
    for i in range(tablas):
        a0, a1 = 2 * math.pi * (i + 0.04) / tablas, 2 * math.pi * (i + 0.96) / tablas
        fuera = R1 + 0.05 + rng.uniform(-0.008, 0.02)
        mat = rng.choice([M] * 4 + [MC] * 2 + [MO] * 3)
        p.hull([(r * math.cos(a), y + dy, r * math.sin(a)) for (r, y) in ((fuera, Y1 - 0.03), (0.17, Y1 + 0.27)) for a in (a0, a1) for dy in (0.0, 0.04)], mat)
    p.lathe([(0.23, Y1 + 0.23), (0.23, Y1 + 0.39), (0.19, Y1 + 0.43), (0.06, Y1 + 0.45)], MO, segments=10, smooth=False)
    p.lathe([(0.237, Y1 + 0.30), (0.247, Y1 + 0.31), (0.247, Y1 + 0.345), (0.237, Y1 + 0.355)], FE, segments=10, smooth=False, cap=False)
    p.lathe([(0.05, Y1 + 0.44), (0.062, Y1 + 0.50), (0.04, Y1 + 0.54), (0.05, Y1 + 0.58), (0.0, Y1 + 0.61)], MC, segments=6, smooth=False)
    # Tubería: sale de la cuba, codo y bajada, con bridas de latón.
    sx_, sy_, sz_ = TUBO_SALE
    ex, ey, _ = TUBO_ACABA
    rc = 0.17
    camino = [(sx_ - 0.06, sy_, sz_), (ex - rc, sy_, sz_)]
    for i in range(1, 6):
        a = math.radians(90.0 * i / 6)
        camino.append((ex - rc + rc * math.sin(a), sy_ - rc + rc * math.cos(a), sz_))
    camino += [(ex, sy_ - rc, sz_), (ex, ey, sz_)]
    p.sweep(camino, [0.09] * len(camino), FC, segments=8)
    for (c, eje) in (((sx_ + 0.03, sy_, sz_), (1.0, 0.0, 0.0)), ((ex - rc - 0.05, sy_, sz_), (1.0, 0.0, 0.0)), ((ex, sy_ - rc - 0.01, sz_), (0.0, -1.0, 0.0)),
                     ((ex, 0.55, sz_), (0.0, -1.0, 0.0)), ((ex, -0.25, sz_), (0.0, -1.0, 0.0))):
        p.frustum(c, eje, 0.122, 0.122, 0.07, 8, LA)
    p.frustum((ex, ey + 0.02, sz_), (0.0, -1.0, 0.0), 0.075, 0.075, 0.025, 8, HUECO)
    # Abrazadera que sujeta la bajada a la pata.
    madero(p, (PATA + 0.06, 0.62, -PATA + 0.05), (ex, 0.62, sz_), 0.05, 0.05, FE, bisel=0.0)
    return p


# ================================================================ Toldo del refugio
#
# det-toldo.jpg: 1. lona crema tendida del costado de la cabaña (+x) a dos palos por fuera, más baja de ese
# lado; la esquina de atrás junto a la cabaña es la más alta (el pico, a la altura del caballete del hastial) y
# la lona baja de ella en diagonal hacia los palos y hacia delante: desde la cámara se le ve la cara de arriba;
# 2. hace mucha bolsa en el centro y sus orillas se comban de atadura a atadura, con las esquinas en pico;
# 3. una franja granate desvaída la cruza cerca del lado de la cabaña; 4. festón de ondas por delante y por el
# lado de fuera; 5. palos finos y algo torcidos que asoman por encima de la lona, atados con cuerda; 6. mesa
# rústica de tablón grueso sobre caballetes; 7. un banco a cada lado; 8. cuenco con pan y jarra sobre la mesa;
# 9. farol colgado de un brazo, por fuera del palo de atrás del lado bajo.
# El tejado de la cabaña vuela 0,4 por su costado oeste: con los sitios del constructor (toldo en (182, 204) a
# −15°, cabaña en (295, 204) a −18°) su borde cae en x ≈ 0,66–0,78 del toldo. Los palos de ese lado van en
# x = 0,62, por fuera del alero; con la mesa en su sitio de la pintura (unos 1,8 m más al sur) la esquina alta
# queda junto al caballete del hastial, como el pico pintado.

FAROL_DEL_TOLDO = (-1.76, 1.26, 1.0)          # anilla; el farol va a 0,72 de su tamaño


def banco(p, largo, alto, fondo, semilla):
    """Banco de tablón sobre dos patas de tabla y un travesaño. Origen en el centro de su planta."""
    tabla(p, (-largo / 2, 0.0), (largo / 2, 0.0), fondo, 0.05, M, y=alto - 0.05, semilla=semilla, canto=0.014)
    for s in (-1, 1):
        x = s * (largo / 2 - 0.16)
        p.hull([(x + dx, y, dz) for dx in (-0.025, 0.025) for (y, dz) in ((0.0, -fondo / 2 + 0.01), (0.0, fondo / 2 - 0.01), (alto - 0.05, -fondo / 2 + 0.04),
                                                                             (alto - 0.05, fondo / 2 - 0.04))], MO)
    madero(p, (-largo / 2 + 0.16, alto * 0.45, 0.0), (largo / 2 - 0.16, alto * 0.45, 0.0), 0.04, 0.06, MO, bisel=0.0)


def toldo_refugio():
    """Toldo de 2,0 × 2,0 junto al costado oeste de la cabaña: lona crema con una franja granate desvaída, atada a
    cuatro palos. Los de fuera (−x) van en x = −1,42 y la lona se ata a 1,72 delante y a 1,98 detrás; los del lado
    de la cabaña, en x = 0,62 (por fuera del alero de la cabaña), a 1,92 delante y a 2,32 detrás: esa esquina es
    el pico. Debajo, mesa y dos bancos; el farol cuelga de un brazo por fuera del palo de atrás a la izquierda.
    Origen en el centro de su planta, que es el de la mesa (la lona va corrida hacia −x)."""
    p = piece("Toldo_Refugio")
    rng = random.Random(110)
    XL, XR, PZ = -1.42, 0.62, 1.0
    ATA = {(-1, -1): 1.67, (-1, 1): 1.98, (1, -1): 1.87, (1, 1): 2.32}
    for (sx, sz), ya in ATA.items():
        x, z = (XL if sx < 0 else XR), sz * PZ
        alto = ya + (0.24 if (sx, sz) == (1, 1) else 0.18)
        tubo(p, [(x + rng.uniform(-0.03, 0.03), -0.02, z + rng.uniform(-0.03, 0.03)), (x + rng.uniform(-0.025, 0.025), alto * 0.5, z + rng.uniform(-0.025, 0.025)),
                 (x, alto, z)], [0.074, 0.066, 0.05], M, pasos=2, segmentos=6)
        for dy in (0.0, -0.045):
            aro(p, (x, ya + dy, z), (0.0, 1.0, 0.0), 0.066, 0.02, CU, n=6, lados=3)

    US, VS = reparto(10), reparto(8)
    XM, XH = (XL + XR) / 2, (XR - XL) / 2

    def lona(u, v):
        # Plano alabeado por las cuatro ataduras; las orillas se meten y bajan entre palo y palo y el centro hace bolsa.
        su, sv = math.sin(math.pi * u), math.sin(math.pi * v)
        y = (ATA[(-1, -1)] * (1 - u) * (1 - v) + ATA[(1, -1)] * u * (1 - v) + ATA[(-1, 1)] * (1 - u) * v + ATA[(1, 1)] * u * v)
        y -= 0.11 * (su ** 0.75 + sv ** 0.75) + 0.16 * (su * sv) ** 0.8
        return (XM + (-1 + 2 * u) * XH * (1.0 - 0.06 * sv), y, (-PZ + 2 * PZ * v) * (1.0 - 0.07 * su))

    def color(i, j=0):
        # Franja granate cerca del lado de la cabaña, desvaída: estrecha y gastada, con un borde que entra y sale.
        return LR if (i == 8 and j != 7) or (i == 7 and 2 <= j <= 4) else LC

    pano(p, lona, US, VS, color)
    fleco(p, [lona(u, 0.0) for u in US], [color(i) for i in range(10)], 0.16, 5, baja=(0.0, -1.0, -0.12), fuera=(0.0, 0.2, -1.0), onda=True, ancho=0.2)
    fleco(p, [lona(0.0, v) for v in VS], [LC] * 8, 0.14, 6, baja=(-0.12, -1.0, 0.0), fuera=(-1.0, 0.2, 0.0), onda=True, ancho=0.2)
    fleco(p, [lona(u, 1.0) for u in US], [color(i, 7) for i in range(10)], 0.09, 7, baja=(0.0, -1.0, 0.1), fuera=(0.0, 0.2, 1.0), onda=True, ancho=0.28)
    # Chicote de la atadura del palo de delante, que cuelga.
    soga(p, [(XL + 0.05, ATA[(-1, -1)] - 0.03, -PZ - 0.04), (XL + 0.07, ATA[(-1, -1)] - 0.16, -PZ - 0.05), (XL + 0.06, ATA[(-1, -1)] - 0.3, -PZ - 0.045),
             (XL + 0.07, ATA[(-1, -1)] - 0.42, -PZ - 0.05)], 0.02, tapas=False)
    # Mesa: tablero de tres tablas sobre dos caballetes en A y un larguero. Más corta que el 1,5 de antes, para que
    # no asome por el lado de la cabaña.
    largo, fondo, alto = 1.32, 0.78, 0.52
    for i in range(3):
        z = -fondo / 2 + fondo * (i + 0.5) / 3
        tabla(p, (-largo / 2 - rng.uniform(0.0, 0.03), z), (largo / 2 + rng.uniform(0.0, 0.03), z), fondo / 3 - 0.008, 0.06, MC if i != 1 else M, y=alto - 0.06,
              semilla=30 + i, canto=0.016)
    for s in (-1, 1):
        x = s * (largo / 2 - 0.2)
        for sz in (-1, 1):
            madero(p, (x, 0.0, sz * (fondo / 2 - 0.03)), (x, alto - 0.06, sz * (fondo / 2 - 0.17)), 0.085, 0.085, M, bisel=0.012, arriba=(1.0, 0.0, 0.0))
        madero(p, (x, 0.2, -fondo / 2 + 0.1), (x, 0.2, fondo / 2 - 0.1), 0.05, 0.07, M, bisel=0.0)
        madero(p, (x, alto - 0.09, -fondo / 2 + 0.06), (x, alto - 0.09, fondo / 2 - 0.06), 0.06, 0.06, M, bisel=0.0)
    madero(p, (-largo / 2 + 0.2, 0.2, 0.0), (largo / 2 - 0.2, 0.2, 0.0), 0.06, 0.08, M, bisel=0.0)
    for sz in (-1, 1):
        p.push(0.02 * sz, 0.0, sz * 0.66, yaw=3.0 * sz)
        banco(p, 1.18, 0.30, 0.26, 40 + sz)
        p.pop()
    # Cuenco con pan y jarra.
    p.lathe([(0.07, alto), (0.15, alto + 0.045), (0.16, alto + 0.075), (0.135, alto + 0.075), (0.11, alto + 0.04)], MO, center=(0.1, 0.0, 0.02), segments=8,
            smooth=False, cap=False)
    disco(p, (0.1, alto + 0.04, 0.02), 0.11, MO, seg=8)
    for i, (dx, dz) in enumerate(((-0.04, 0.02), (0.06, -0.03), (0.0, 0.06))):
        elipsoide(p, (0.1 + dx, alto + 0.085 + 0.02 * (i == 2), 0.02 + dz), (0.07, 0.045, 0.055), MC, semilla=i, relieve=0.1, subdiv=1)
    tinaja(p, (-0.38, alto, -0.12), 0.075, 0.2, seg=8)
    # Farol: cuelga de un brazo con jabalcón, por fuera del palo de atrás a la izquierda.
    fx, fy, fz = FAROL_DEL_TOLDO
    madero(p, (XL + 0.1, fy + 0.07, PZ), (fx - 0.1, fy + 0.07, fz), 0.055, 0.065, M, bisel=0.0)
    madero(p, (XL, fy - 0.2, PZ), (fx + 0.07, fy + 0.04, fz), 0.045, 0.05, M, bisel=0.0, arriba=(0.0, 0.0, 1.0))
    aro(p, (fx, fy + 0.014, fz), (0.0, 0.0, 1.0), 0.028, 0.012, FE, n=6, lados=3)
    farol(p, FAROL_DEL_TOLDO, k=0.72)
    return p


# ================================================================ Estandarte
#
# Los dos estandartes de la escalera del risco (píxeles 1425–1455 × 25–95 y 1445–1480 × 245–325):
# 1. poste redondo de 2,6 m con la cabeza torneada; 2. travesaño redondo por delante, cerca de lo alto, que
# vuela 70 cm hacia la izquierda y un palmo hacia la derecha, con una bola en cada punta; 3. cruce atado con
# cuerda; 4. paño granate de 0,5 × 1,15 colgado del travesaño por dos trabillas; 5. acaba en tres picos, el del
# centro más largo; 6. una rama clara bordada en el centro: hoja de arriba, dos pares de hojas y tallo.

def estandarte():
    """Estandarte: poste de 2,6 m con un travesaño hacia −x del que cuelga un paño granate de 0,5 × 1,15 con una
    rama clara. Origen en el pie del poste; el paño mira a −z y cuelga a la izquierda del poste (x de −0,66 a
    −0,16), de y = 2,28 a 1,13."""
    p = piece("Estandarte")
    tubo(p, [(0.0, -0.05, 0.0), (0.014, 1.3, 0.008), (0.0, 2.50, 0.0)], [0.064, 0.058, 0.05], M, pasos=2, segmentos=6)
    p.lathe([(0.05, 2.48), (0.07, 2.52), (0.07, 2.57), (0.045, 2.61), (0.0, 2.63)], MC, segments=6, smooth=False)
    # Travesaño, con una bola en cada punta, atado al poste.
    YB, ZB = 2.34, -0.085
    p.sweep([(0.17, YB + 0.004, ZB), (-0.72, YB - 0.006, ZB)], [0.034, 0.03], M, segments=6)
    for (x, s) in ((0.17, 1.0), (-0.72, -1.0)):
        p.frustum((x, YB, ZB), (s, 0.0, 0.0), 0.046, 0.03, 0.055, 6, MC)
    atadura(p, (0.0, YB - 0.075, 0.0), (0.0, 1.0, 0.0), 0.054, 0.054, vueltas=2, grosor=0.02, paso=0.034, chaflan=0.02)
    atadura(p, (0.0, YB + 0.07, 0.0), (0.0, 1.0, 0.0), 0.052, 0.052, vueltas=1, grosor=0.02, paso=0.034, chaflan=0.02)
    # Paño: cuelga con una panza suave y acaba en tres picos.
    XI, XD, YA, LARGO = -0.66, -0.16, YB - 0.06, 1.15

    def tela(x, y):
        u, v = (x - XI) / (XD - XI), (YA - y) / LARGO
        return ZB - 0.012 - 0.035 * math.sin(math.pi * u) * v - 0.022 * math.sin(2.4 * v + 0.5) * v

    cols = [XI + (XD - XI) * i / 6 for i in range(7)]
    filas = [YA - LARGO * f for f in (0.0, 0.2, 0.42, 0.62, 0.8)]
    verts = [(x, y, tela(x, y)) for y in filas for x in cols]
    caras = [([j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i], LR) for j in range(4) for i in range(6)]
    base = 4 * 7
    for k, (x, y) in enumerate(((cols[1] - 0.012, YA - 1.03), (cols[3], YA - LARGO), (cols[5] + 0.012, YA - 1.03))):
        verts.append((x, y, tela(x, y)))
        pico = len(verts) - 1
        caras += [([base + 2 * k, base + 2 * k + 1, pico], LR), ([base + 2 * k + 1, base + 2 * k + 2, pico], LR)]
    malla(p, verts, caras, liso=True, fuera=(0.0, 0.0, -1.0))
    for x in (cols[1], cols[5]):
        p.box(x - 0.04, x + 0.04, YA - 0.03, YB + 0.042, ZB - 0.042, ZB + 0.042, LR)
    # Rama bordada, pegada a la tela por delante.
    xc, yc = (XI + XD) / 2, YA - 0.46

    def hoja(puntos):
        vs = [(xc + 1.18 * dx, yc + 1.12 * dy, tela(xc + 1.18 * dx, yc + 1.12 * dy) - 0.006) for (dx, dy) in puntos]
        malla(p, vs, [(list(range(len(vs))), LC)], fuera=(0.0, 0.0, -1.0))

    hoja([(0.0, 0.02), (0.036, 0.13), (0.0, 0.26), (-0.036, 0.13)])
    for s in (-1, 1):
        hoja([(s * 0.012, 0.03), (s * 0.085, 0.07), (s * 0.135, 0.17), (s * 0.055, 0.115)])
        hoja([(s * 0.012, -0.045), (s * 0.09, -0.03), (s * 0.145, 0.05), (s * 0.06, 0.02)])
    hoja([(-0.012, 0.03), (0.012, 0.03), (0.012, -0.19), (-0.012, -0.19)])
    hoja([(0.0, -0.17), (0.05, -0.2), (0.0, -0.23), (-0.05, -0.2)])
    return p


# ================================================================ Valla, torno y puntal


def valla_huerto():
    """Tramo de valla de 2,0 m a lo largo de x (det-huerto.jpg): cuatro estacas cuadradas de 0,5 con la cabeza
    matada, a ±0,25 y ±0,75 (encadenadas quedan cada medio metro), y dos largueros escuadrados, algo torcidos,
    clavados por delante. Origen en el centro, en el suelo."""
    p = piece("Valla_Huerto")
    rng = random.Random(255)
    for i, x in enumerate((-0.75, -0.25, 0.25, 0.75)):
        alto = 0.5 + rng.uniform(-0.04, 0.05)
        vence = rng.uniform(-0.02, 0.02)
        p.hull(cuadro(0.0, 0.045, x, 0.0) + cuadro(alto - 0.05, 0.042, x + vence, 0.0) + cuadro(alto, 0.024, x + vence, 0.0), M if i != 2 else MO)
    for (y, alto) in ((0.37, 0.07), (0.18, 0.062)):
        xm = rng.uniform(-0.25, 0.25)
        ya, ym, yb = y + rng.uniform(-0.015, 0.015), y + rng.uniform(-0.02, 0.02), y + rng.uniform(-0.015, 0.015)
        madero(p, (-1.0, ya, -0.068), (xm + 0.01, ym, -0.071), 0.046, alto, MC, bisel=0.012)
        madero(p, (xm - 0.01, ym, -0.071), (1.0, yb, -0.068), 0.046, alto, MC, bisel=0.012)
    return p


def torno_compuerta():
    """Torno de la compuerta (det-torno.jpg), de 0,9 de alto: rueda de ocho radios con cubo de hierro, mirando
    a −z, sobre un cajón con dos montantes; detrás, el tambor con la maroma arrollada. Origen en el centro de
    la planta del cajón."""
    p = piece("Torno_Compuerta")
    EJE, R = 0.545, 0.33
    caja(p, 0.56, 0.44, 0.34, 9, tapa=True, aspas={"frente": "x", "derecha": "/", "izquierda": "\\"}, marco=M)
    for z in (-0.14, 0.14):
        madero(p, (0.0, 0.34, z), (0.0, EJE + 0.09, z), 0.11, 0.07, M, bisel=0.014, arriba=(0.0, 0.0, 1.0))
        madero(p, (-0.2, 0.36, z), (-0.03, EJE - 0.02, z), 0.05, 0.05, M, bisel=0.0, arriba=(0.0, 0.0, 1.0))
        madero(p, (0.2, 0.36, z), (0.03, EJE - 0.02, z), 0.05, 0.05, M, bisel=0.0, arriba=(0.0, 0.0, 1.0))
    p.frustum((0.0, EJE, -0.36), (0.0, 0.0, 1.0), 0.035, 0.035, 0.6, 6, FE)
    # Tambor con la maroma y el cabo que baja.
    p.sweep([(0.0, EJE, -0.095 + 0.038 * i) for i in range(6)], [0.085, 0.105, 0.09, 0.105, 0.09, 0.105], CU, segments=8)
    soga(p, [(0.1, EJE - 0.02, 0.05), (0.12, 0.47, 0.055), (0.14, 0.42, 0.06), (0.15, 0.38, 0.065), (0.16, 0.345, 0.07)], 0.026, tapas=False)
    # Rueda: llanta en ocho pinas, ocho radios y cubo con su casquillo de hierro.
    zr = -0.285
    aro(p, (0.0, EJE, zr), (0.0, 0.0, 1.0), R, 0.04, M, n=16, lados=4, liso=False)
    for i in range(8):
        a = math.radians(22.5 + 45.0 * i)
        madero(p, (0.05 * math.cos(a), EJE + 0.05 * math.sin(a), zr), ((R - 0.02) * math.cos(a), EJE + (R - 0.02) * math.sin(a), zr), 0.045, 0.04, MC, bisel=0.0,
               arriba=(0.0, 0.0, 1.0))
    p.frustum((0.0, EJE, zr - 0.05), (0.0, 0.0, 1.0), 0.08, 0.08, 0.1, 8, M)
    p.frustum((0.0, EJE, zr - 0.075), (0.0, 0.0, 1.0), 0.03, 0.045, 0.03, 6, FC)
    # Manivela clara que baja del cubo, con su empuñadura.
    madero(p, (0.03, EJE - 0.03, zr - 0.055), (0.25, EJE - 0.36, zr - 0.055), 0.055, 0.03, MC, bisel=0.0, arriba=(0.0, 0.0, 1.0))
    p.frustum((0.25, EJE - 0.36, zr - 0.07), (0.0, 0.0, -1.0), 0.024, 0.02, 0.12, 6, M)
    return p


def puntal():
    """Viga de 3 m para apoyar contra las casas. Origen en su pie; sube recta por +y (el constructor la inclina)."""
    p = piece("Puntal")
    pts = []
    for (y, k, sesgo) in ((0.0, 1.0, 0.0), (3.0, 0.9, 0.05)):
        w, d, c = 0.08 * k, 0.07 * k, 0.018
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            yy = y + sesgo * sx
            pts += [(sx * (w - c), yy, sz * d), (sx * w, yy, sz * (d - c))]
    p.hull(pts, MC)
    return p


# ================================================================ Piezas


def suelta(nombre, forma, *datos):
    p = piece(nombre)
    forma(p, *datos)
    return p


def prueba_pasarela():
    """Tramo de pasarela montado como lo hace SandboxBuilder.SumergidaMadera.cs, a 0,6 m sobre el agua: una
    tabla cada 50 cm ensanchada vez y media y estirada al ancho de la pasarela, largueros bajo los bordes,
    postes por fuera cada 2 m con su maroma y travesaño bajo cada pareja. Va en diagonal, como la pasarela del
    oeste vista por la cámara del juego."""
    p = piece("Prueba_Pasarela")
    rng = random.Random(4711)
    ancho, alto = 2.0, 0.6
    a, b = Vector((-3.3, alto, 2.7)), Vector((3.3, alto, -2.7))
    t = (b - a).normalized()
    n = Vector((-t.z, 0.0, t.x))
    muestras = [a + t * (0.25 * i) for i in range(int((b - a).length / 0.25) + 1)]

    def giro_x(d):
        return math.degrees(math.atan2(-d.z, d.x))

    def pon(q, giro, forma, *datos):
        p.push(q.x, q.y, q.z, yaw=giro)
        forma(p, *datos)
        p.pop()

    for s in muestras[::2]:
        pon(s + n * rng.uniform(-0.05, 0.05) + ARRIBA * rng.uniform(-0.006, 0.006), giro_x(n) + rng.uniform(-2.0, 2.0), tablon, rng.choice("ABC"),
            (ancho + rng.uniform(0.02, 0.2)) / 2.0, rng.uniform(1.5, 1.62))
    for i in range(0, len(muestras) - 1, 8):
        m0, m1 = muestras[i], muestras[min(i + 8, len(muestras) - 1)]
        largo = (m1 - m0).length
        for lado in (1, -1):
            pon((m0 + m1) / 2 + n * (lado * (ancho / 2 - 0.05)) - ARRIBA * 0.07, giro_x(m1 - m0), larguero, (largo + 0.06) / 2.0)
    antes = {}
    for i in range(3, len(muestras), 8):
        for lado in (1, -1):
            en = muestras[i] + n * (lado * (ancho / 2 + 0.1))
            pon(en, giro_x(t) + rng.uniform(-10.0, 10.0), poste_pasarela, rng.choice("AB"))
            if lado in antes:
                desde, hasta = antes[lado] + ARRIBA * ALTURA_CUERDA, en + ARRIBA * ALTURA_CUERDA
                pon(desde, giro_x(hasta - desde), cuerda_tramo, (hasta - desde).length / 2.0)
            antes[lado] = en
        pon(muestras[i] - ARRIBA * 0.34, giro_x(n), travesano, (ancho + 0.3) / 2.0)
    pon(muestras[1] + n * (ancho / 2 + 0.1), giro_x(t) - 90.0, poste_farol)
    return p


for letra in "ABC":
    suelta("Tablon_" + letra, tablon, letra)
for letra in "AB":
    suelta("Poste_Pasarela_" + letra, poste_pasarela, letra)
suelta("Cuerda_Tramo", cuerda_tramo)
suelta("Larguero", larguero)
suelta("Travesano", travesano)
escalera_central()
escalera_relojero()
baranda_madera()
suelta("Poste_Farol", poste_farol)
farol_colgante()
caja_a()
caja_b()
barril()
nasa()
rollo_cuerda()
puesto_mercader()
barca()
deposito_agua()
toldo_refugio()
estandarte()
valla_huerto()
torno_compuerta()
puntal()
prueba_pasarela()

print(f"[encaje] maroma atada a {ALTURA_CUERDA} sobre las tablas (vueltas de 0.26 a 0.38); anilla del farol del Poste_Farol en {FAROL_DEL_POSTE} (farol a 0.86); "
      f"del puesto en {FAROL_DEL_PUESTO} (farol a 0.66); de la barca en {FAROL_DE_LA_BARCA} (a 0.8); del toldo en {FAROL_DEL_TOLDO} (a 0.72); "
      f"el centro del cristal queda {CRISTAL_FAROL} × escala por debajo de la anilla; baranda a {ALTO_BARANDA}; mostrador a {ALTO_MOSTRADOR}; "
      f"regala de la barca a {FLOTACION_BARCA} sobre el agua; tubería de {TUBO_SALE} a {TUBO_ACABA}")

if "caras" in OPCIONES:
    bpy.context.scene.display.shading.show_backface_culling = True
if "corta" in OPCIONES:
    # Solo para las vistas previas (no se usa al exportar): quita lo que queda 30 cm por debajo del origen, los
    # pilotes que en el juego tapa el agua, para que la vista encuadre lo que se ve.
    for q in pieces:
        bmesh.ops.bisect_plane(q.bm, geom=q.bm.verts[:] + q.bm.edges[:] + q.bm.faces[:], plane_co=(0.0, 0.0, -0.3), plane_no=(0.0, 0.0, 1.0),
                               clear_inner=True)
termina_aldea(collection_name="SumergidaMadera", agua="seco" not in OPCIONES)
