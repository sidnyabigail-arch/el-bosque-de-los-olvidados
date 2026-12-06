"""Construye las fuentes editables y los FBX. Ejes de diseño: +Y arriba, +Z hocico, +X derecha.
Ejecutar en Blender pasando tras -- la carpeta que ya contiene las pinturas de texturas.py.
"""

import bpy, sys, math
from math import sin, cos, pi
from mathutils import Vector
from pathlib import Path

DEST = Path(sys.argv[sys.argv.index("--") + 1])
ART = Path(__file__).resolve().parent
CARTAS = {
    "cuerpo": (0.012, 0.53, 0.478, 0.987),
    "cabeza": (0.012, 0.105, 0.478, 0.507),
    "dorso": (0.501, 0.535, 0.989, 0.989),
    "vientre": (0.501, 0.105, 0.989, 0.514),
}
LIBREAS = ("Kohaku", "Sanke", "Ogon", "Shusui", "Utsuri", "Asagi", "Tancho")
CLAVES_AVES = ("Batida", "Remonte", "Planeo", "Timon", "MunecaAlta", "MunecaBaja")
CLAVES_PECES = (
    "TroncoI",
    "TroncoD",
    "PedunculoI",
    "PedunculoD",
    "CaudalI",
    "CaudalD",
    "PectoralI",
    "PectoralD",
    "ArcoSalto",
)


def uv(c, u, v):
    if isinstance(c, int):
        return ((c + 0.5) / 12, 0.05)
    a, b, x, y = CARTAS[c]
    return a + u * (x - a), b + v * (y - b)


def mezcla(a, b, t):
    return a + (b - a) * t


def suave(a, b, x):
    v = max(0, min(1, (x - a) / (b - a)))
    return v * v * (3 - 2 * v)


def perfil(filas, u):
    for i in range(1, len(filas)):
        t, *fin = filas[i]
        t0, *inicio = filas[i - 1]
        if u <= t + 1e-6:
            return [mezcla(a, b, (u - t0) / (t - t0)) for a, b in zip(inicio, fin)]
    return filas[-1][1:]


class Malla:
    def __init__(self):
        self.vertices = []
        self.caras = []
        self.uv = []
        self.grupos = []

    def vert(self, p, g):
        self.vertices.append(tuple(p))
        self.grupos.append(g)
        return len(self.vertices) - 1

    def cara(self, indices, coords):
        self.caras.append(indices)
        self.uv.append(coords)

    def torno(self, filas, n, g, c, junta=None):
        indices = [
            [
                self.vert((x + rx * sin(k * 2 * pi / n), y + ry * cos(k * 2 * pi / n), z), g)
                for k in range(n)
            ]
            for z, x, y, rx, ry in filas
        ]
        for i in range(len(filas) - 1):
            carta = c
            u0 = i / (len(filas) - 1)
            u1 = (i + 1) / (len(filas) - 1)
            if junta:
                carta = "cuerpo" if i < junta else "cabeza"
                u0 = i / junta if i < junta else (i - junta) / (len(filas) - 1 - junta)
                u1 = (i + 1) / junta if i < junta else (i + 1 - junta) / (len(filas) - 1 - junta)
            for j in range(n):
                nxt = (j + 1) % n
                self.cara(
                    [indices[i][j], indices[i + 1][j], indices[i + 1][nxt], indices[i][nxt]],
                    [
                        uv(carta, u0, j / n),
                        uv(carta, u1, j / n),
                        uv(carta, u1, (j + 1) / n),
                        uv(carta, u0, (j + 1) / n),
                    ],
                )
        for i in (0, -1):
            self.cara(indices[i], [uv(c, 0.5, 0.5)] * n)

    def ovoide(self, p, radio, mat, g):
        x, y, z = p
        rx, ry, rz = radio
        self.torno(
            [
                (z + rz * cos(a), x, y, max(0.0001, rx * sin(a)), max(0.0001, ry * sin(a)))
                for a in [pi * (7 - i) / 7 for i in range(8)]
            ],
            14,
            g,
            mat,
        )

    def tubo(self, puntos, mat, g):
        filas = []
        n = 8
        for i, (p, radio) in enumerate(puntos):
            tang = (
                Vector(puntos[min(i + 1, len(puntos) - 1)][0]) - Vector(puntos[max(0, i - 1)][0])
            ).normalized()
            eje = tang.cross(Vector((0, 1, 0)))
            if eje.length < 0.1:
                eje = tang.cross(Vector((0, 0, 1)))
            eje.normalize()
            otro = tang.cross(eje).normalized()
            filas.append(
                [
                    self.vert(
                        Vector(p)
                        + radio * (eje * cos(j * 2 * pi / n) + otro * sin(j * 2 * pi / n)),
                        g,
                    )
                    for j in range(n)
                ]
            )
        for i in range(len(filas) - 1):
            for j in range(n):
                k = (j + 1) % n
                self.cara(
                    [filas[i][j], filas[i + 1][j], filas[i + 1][k], filas[i][k]],
                    [uv(mat, 0.5, 0.5)] * 4,
                )
        for i in (0, -1):
            self.cara(filas[i], [uv(mat, 0.5, 0.5)] * n)

    def lamina(self, ns, nc, punto, g, simetrica=True):
        capas = []
        for h in (1, -1):
            filas = []
            for i in range(ns + 1):
                u = i / ns
                filas.append([self.vert(punto(u, j / nc, h), g) for j in range(nc + 1)])
            capas.append(filas)
            c = "dorso" if h == 1 or simetrica else "vientre"
            for i in range(ns):
                for j in range(nc):
                    pares = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                    self.cara(
                        [filas[a][b] for a, b in pares], [uv(c, a / ns, b / nc) for a, b in pares]
                    )
        for banda in [[(i, j) for i in range(ns + 1)] for j in (0, nc)] + [
            [(i, j) for j in range(nc + 1)] for i in (0, ns)
        ]:
            for i in range(len(banda) - 1):
                a, b = banda[i]
                c, d = banda[i + 1]
                self.cara(
                    [capas[0][a][b], capas[0][c][d], capas[1][c][d], capas[1][a][b]],
                    [
                        uv("dorso", a / ns, b / nc),
                        uv("dorso", c / ns, d / nc),
                        uv("dorso", c / ns, d / nc),
                        uv("dorso", a / ns, b / nc),
                    ],
                )

    def objeto(self, nombre, materiales):
        mesh = bpy.data.meshes.new(nombre)
        mesh.from_pydata([(x, -z, y) for x, y, z in self.vertices], [], self.caras)
        mesh.update()
        obj = bpy.data.objects.new(nombre, mesh)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        canal = mesh.uv_layers.new(name="Pintura").data
        for pol, tex in zip(mesh.polygons, self.uv):
            for i, par in zip(pol.loop_indices, tex):
                canal[i].uv = par
            pol.use_smooth = True
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        obj.data.materials.append(materiales[0])
        return obj


def ave():
    m = Malla()
    g = "tronco"
    # Cuerpo continuo del obispillo al cráneo. El cuello se hunde en el músculo del hombro durante el vuelo.
    costillas = [
        (-0.352, 0.006, 0.012, 0.016),
        (-0.316, 0.007, 0.040, 0.042),
        (-0.259, 0.005, 0.067, 0.061),
        (-0.177, 0.005, 0.088, 0.082),
        (-0.083, 0.007, 0.107, 0.102),
        (0.008, 0.014, 0.117, 0.113),
        (0.074, 0.024, 0.116, 0.115),
        (0.128, 0.035, 0.107, 0.105),
        (0.166, 0.046, 0.092, 0.090),
        (0.195, 0.055, 0.085, 0.083),
        (0.224, 0.057, 0.083, 0.079),
        (0.250, 0.054, 0.078, 0.071),
        (0.272, 0.048, 0.067, 0.057),
        (0.292, 0.042, 0.049, 0.037),
        (0.301, 0.041, 0.033, 0.022),
    ]
    m.torno([(z, 0, y, rx, ry) for z, y, rx, ry in costillas], 32, g, "cuerpo", 8)
    m.torno(
        [
            (z, 0, y, rx, ry)
            for z, y, rx, ry in [
                (0.272, 0.043, 0.055, 0.031),
                (0.296, 0.042, 0.049, 0.029),
                (0.315, 0.037, 0.037, 0.023),
                (0.322, 0.030, 0.028, 0.019),
            ]
        ],
        18,
        g,
        1,
    )
    m.torno(
        [
            (z, 0, y, rx, ry)
            for z, y, rx, ry in [
                (0.303, 0.043, 0.041, 0.020),
                (0.321, 0.039, 0.029, 0.019),
                (0.334, 0.030, 0.020, 0.018),
                (0.339, 0.019, 0.012, 0.016),
                (0.337, 0.006, 0.008, 0.012),
                (0.330, -0.004, 0.001, 0.003),
            ]
        ],
        18,
        g,
        3,
    )
    for s in (-1, 1):
        m.ovoide((s * 0.072, 0.071, 0.249), (0.011, 0.019, 0.019), 1, g)
        m.ovoide((s * 0.080, 0.071, 0.250), (0.0088, 0.015, 0.016), 3, g)
        m.ovoide((s * 0.088, 0.075, 0.255), (0.0018, 0.0038, 0.003), 7, g)
        m.tubo(
            [
                ((s * 0.074, 0.086, 0.261), 0.004),
                ((s * 0.082, 0.090, 0.251), 0.005),
                ((s * 0.087, 0.090, 0.236), 0.005),
                ((s * 0.087, 0.086, 0.221), 0.0015),
            ],
            0,
            g,
        )
        m.ovoide((s * 0.041, -0.057, -0.164), (0.023, 0.023, 0.054), 8, g)
        for j in range(3):
            x = s * (0.029 + j * 0.011)
            m.tubo(
                [
                    ((x, -0.065, -0.154), 0.005),
                    ((x, -0.074, -0.175), 0.005),
                    ((x + s * 0.001, -0.071, -0.193), 0.004),
                    ((x + s * 0.003, -0.065, -0.196), 0.001),
                ],
                5,
                g,
            )
        # Sección alar continua de perfil convexo; las ranuras de las remiges *solo* se abren en su borde libre.
        estaciones = [
            (0, 0.066, 0.097, -0.145, 0.056, 0.026),
            (0.12, 0.142, 0.132, -0.179, 0.065, 0.027),
            (0.29, 0.255, 0.171, -0.200, 0.079, 0.022),
            (0.43, 0.352, 0.181, -0.168, 0.089, 0.016),
            (0.54, 0.426, 0.178, -0.172, 0.088, 0.012),
            (0.64, 0.490, 0.105, -0.193, 0.080, 0.009),
            (0.74, 0.545, 0.033, -0.224, 0.067, 0.007),
            (0.83, 0.594, -0.048, -0.257, 0.051, 0.005),
            (0.91, 0.637, -0.123, -0.285, 0.033, 0.003),
            (0.97, 0.682, -0.219, -0.302, 0.017, 0.0018),
            (1, 0.724, -0.304, -0.306, 0.009, 0.0006),
        ]

        def ala(u, v, h):
            x, frente, tras, y, grosor = perfil(estaciones, u)
            pluma = (u * 14.0 + 0.67 * sin(u * 5.2)) % 1
            # Las secundarias forman un escalón de milímetros; en las primarias el borde vuelve hacia la muñeca.
            escote = (
                (sin(pi * pluma) ** 2)
                * (0.003 + 0.014 * suave(0.54, 0.83, u))
                * (1 - suave(0.94, 1, u))
            )
            tras += escote
            z = mezcla(frente, tras, v)
            panza = sin(v * pi) ** 0.75
            return (
                s * (x + 0.018 * sin(v * pi) * sin(u * pi)),
                y
                + grosor * (0.42 if h == 1 else -0.65)
                + (0.016 * (1 - u) + 0.006) * panza
                + h * grosor * panza,
                z,
            )

        m.lamina(58, 8, ala, "ala", False)

    # Rectrices cerradas en forma de abanico, estrechas en la raíz y ligeramente dentadas en el extremo.
    def cola(u, v, h):
        lat = (u - 0.5) * 2
        ancho = 0.033 + 0.079 * suave(0, 0.83, v)
        z = (
            -0.246
            - 0.289 * v
            + 0.040 * abs(lat) ** 2 * v**3
            + 0.009 * (0.5 + 0.5 * cos((lat + 1) * pi * 5)) * v**5
        )
        return (
            lat * ancho,
            0.015 - 0.027 * v - 0.010 * lat**2 + 0.002 * h * (0.45 + sin(pi * v)),
            z,
        )

    m.lamina(30, 9, cola, "cola", False)
    return m


def pez(morf):
    m = Malla()
    fino = 0.83 if morf == "KoiJuvenil" else 1.0
    largo = 1.12 if morf == "KoiMariposa" else 0.84 if morf == "KoiJuvenil" else 1.0
    g = "cuerpo"
    cost = [
        (-0.252, 0.003, 0.009, 0.017),
        (-0.228, 0.002, 0.021, 0.034),
        (-0.201, 0.004, 0.026, 0.043),
        (-0.157, 0.009, 0.039, 0.058),
        (-0.105, 0.013, 0.056, 0.079),
        (-0.054, 0.017, 0.074, 0.098),
        (0.005, 0.019, 0.086, 0.108),
        (0.064, 0.016, 0.091, 0.117),
        (0.101, 0.012, 0.092, 0.112),
        (0.135, 0.007, 0.090, 0.103),
        (0.156, 0.003, 0.089, 0.096),
        (0.178, 0, 0.084, 0.090),
        (0.200, -0.001, 0.079, 0.082),
        (0.222, -0.006, 0.072, 0.070),
        (0.243, -0.010, 0.061, 0.059),
        (0.261, -0.016, 0.053, 0.047),
        (0.277, -0.020, 0.042, 0.031),
        (0.286, -0.022, 0.030, 0.021),
    ]
    m.torno([(z, 0, y, rx * fino, ry * fino) for z, y, rx, ry in cost], 28, g, "cuerpo", 10)
    # Los labios finos en forma de media luna y dos pares de barbillas dibujan la boca subterminal de la carpa.
    for s in (-1, 1):
        m.ovoide((s * 0.064 * fino, 0.019, 0.224), (0.007, 0.013, 0.013), 8, g)
        m.ovoide((s * 0.066 * fino, 0.020, 0.226), (0.006, 0.009, 0.010), 3, g)
        m.ovoide((s * 0.071 * fino, 0.023, 0.229), (0.0014, 0.0015, 0.0018), 7, g)
        m.tubo(
            [
                ((s * 0.030, -0.026, 0.284), 0.003),
                ((s * 0.044, -0.040, 0.287), 0.0027),
                ((s * 0.054, -0.062, 0.293), 0.0007),
            ],
            9,
            g,
        )
        m.tubo(
            [
                ((s * 0.043, -0.028, 0.271), 0.0034),
                ((s * 0.059, -0.038, 0.259), 0.0028),
                ((s * 0.072, -0.049, 0.238), 0.0007),
            ],
            9,
            g,
        )

        def pectoral(u, v, h):
            vuelo = morf == "KoiMariposa"
            xt = 0.121 if vuelo else 0.094
            ancho = 0.015 * (1 - u) + 0.040 * sin(pi * u) ** 0.72
            x = 0.068 * fino + xt * u
            z = 0.116 - 0.087 * u * largo + (1 - 2 * v) * ancho
            y = -0.023 - 0.037 * u + 0.010 * sin(pi * u) - 0.006 * sin(pi * v) * u
            if vuelo:
                z -= 0.067 * u * u + 0.010 * sin(23 * u) * v * v * sin(pi * u)
                y += 0.015 * u * u * sin(v * pi + u * 4)
            return (s * x, y + 0.0025 * h * sin(u * pi) * sin(v * pi), z)

        m.lamina(13, 8, pectoral, "pectoralI" if s < 0 else "pectoralD")

        def ventral(u, v, h):
            return (
                s * (0.034 + 0.035 * u),
                -0.045 - 0.034 * u + 0.0013 * h * sin(pi * u),
                -0.051 - 0.077 * u - 0.024 * v * (1 - 0.66 * u),
            )

        m.lamina(8, 5, ventral, g)

    def dorsal(u, v, h):
        z = mezcla(0.105, -0.169, u)
        altura = (
            perfil([(0, 0.106), (0.23, 0.125), (0.5, 0.118), (0.77, 0.093), (1, 0.061)], u)[0]
            * fino
        )
        ext = (
            perfil(
                [(0, 0), (0.15, 0.039), (0.24, 0.041), (0.48, 0.028), (0.8, 0.019), (1, 0.004)], u
            )[0]
            * largo
        )
        return (0.0016 * h * sin(pi * v), altura + ext * v, z - 0.024 * v * largo)

    m.lamina(27, 5, dorsal, g)

    def anal(u, v, h):
        return (
            0.0014 * h * sin(pi * v),
            -0.053 - 0.041 * v * (1 - u),
            -0.096 - 0.075 * u - 0.033 * v,
        )

    m.lamina(10, 4, anal, g)

    # Caudal emarginada, con borde libre curvo y dos lóbulos de longitud distinta.
    def caudal(u, v, h):
        t = u * 2 - 1
        at = abs(t)
        cola = perfil(
            [
                (0, 0.295),
                (0.20, 0.315),
                (0.43, 0.344),
                (0.68, 0.373),
                (0.80, 0.380),
                (0.89, 0.367),
                (1, 0.299),
            ],
            at,
        )[0]
        vuelo = morf == "KoiMariposa"
        cola = (cola - 0.237) * largo + 0.237 + (0.047 if vuelo else 0.006) * at**1.6
        yz = t * (0.012 + 0.090 * v**0.85 * largo) * (0.88 if t < 0 else 1.0)
        z = -0.226 - 0.012 * at - v * (cola - 0.226)
        suave_borde = (0.004 if vuelo else 0.0015) * sin(15 * pi * u) * v**3
        x = (0.014 if vuelo else 0.006) * sin(at * 4.2 + v * 1.25) * v**2
        return (x + 0.0028 * h * sin(pi * v), yz + suave_borde, z + suave_borde * 0.8)

    m.lamina(27, 8, caudal, "caudal")
    for s in (-1, 1):
        m.tubo(
            [
                ((s * 0.028, -0.030, 0.277), 0.0037),
                ((s * 0.020, -0.026, 0.284), 0.0041),
                ((s * 0.009, -0.025, 0.286), 0.0036),
                ((0, -0.025, 0.287), 0.0031),
            ],
            9,
            g,
        )
    return m


def mover(p, g, k):
    x, y, z = p
    if k in CLAVES_AVES:
        if g == "ala" and k != "Timon":
            lado = 1 if x > 0 else -1
            d = abs(x)
            raiz = 0.069
            muneca = 0.377
            r = max(0, d - raiz)
            a, al, barrido = {
                "Batida": (-0.46, -0.07, 0.025),
                "Remonte": (0.73, -0.25, -0.16),
                "Planeo": (0.045, -0.115, -0.018),
                "MunecaAlta": (0, 0.40, -0.075),
                "MunecaBaja": (0, -0.47, 0.035),
            }[k]
            brazo = min(r, muneca - raiz)
            mano = max(0, d - muneca)
            nuevo = raiz + brazo * cos(a) + mano * cos(a + al)
            y += brazo * sin(a) + mano * sin(a + al)
            z += barrido * mano
            x = lado * nuevo
        elif k == "Timon" and g == "cola":
            x *= 1 + 0.59 * suave(-0.26, -0.51, z)
            y -= 0.021 * suave(-0.25, -0.51, z)
        return x, y, z
    if k in ("TroncoI", "TroncoD", "PedunculoI", "PedunculoD", "CaudalI", "CaudalD"):
        # Tres articulaciones independientes. Cada una mueve el tramo posterior entero para conservar los volúmenes.
        pivote, grados = {
            "Tronco": (0.105, 0.14),
            "Pedunculo": (-0.101, 0.29),
            "Caudal": (-0.226, 0.46),
        }[k[:-1]]
        peso = suave(pivote + 0.031, pivote - 0.065, z)
        angulo = grados * peso * (1 if k.endswith("I") else -1)
        dz = z - pivote
        x, z = x * cos(angulo) + dz * sin(angulo), pivote + dz * cos(angulo) - x * sin(angulo)
    elif k in ("PectoralI", "PectoralD") and g.lower() == k.lower():
        r = max(0, abs(x) - 0.065)
        sgn = -1 if x < 0 else 1
        x += sgn * r * 0.16
        y += r * 0.54
        z += r * 0.40
    elif k == "ArcoSalto":
        cur = suave(0.12, -0.33, z)
        y += 0.085 * cur**1.5 - 0.016 * suave(0.11, 0.26, z)
        z += 0.031 * cur**1.5
    return x, y, z


def crear(nombre):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    es_ave = nombre == "HalconEco"
    materiales = []
    for nom in ("Halcon",) if es_ave else LIBREAS:
        img = bpy.data.images.load(str(DEST / (nom + ".png")))
        img.pack()
        mat = bpy.data.materials.new(nom + " · pintura")
        mat.use_nodes = True
        mat.use_fake_user = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Roughness"].default_value = 0.86
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        mat.node_tree.nodes.active = tex
        mat.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
        materiales.append(mat)
    m = ave() if es_ave else pez(nombre)
    obj = m.objeto(nombre, materiales)
    obj.shape_key_add(name="Reposo")
    claves = CLAVES_AVES if es_ave else CLAVES_PECES
    for clave in claves:
        key = obj.shape_key_add(name=clave)
        for i, (p, g) in enumerate(zip(m.vertices, m.grupos)):
            x, y, z = mover(p, g, clave)
            key.data[i].co = x, -z, y
    bpy.ops.export_scene.fbx(
        filepath=str(DEST / (nombre + ".fbx")),
        use_selection=True,
        object_types={"MESH"},
        axis_forward="-Z",
        axis_up="Y",
        apply_scale_options="FBX_SCALE_ALL",
        apply_unit_scale=True,
        bake_space_transform=True,
        use_mesh_modifiers=False,
        bake_anim=False,
        add_leaf_bones=False,
        path_mode="STRIP",
    )
    for frame in range(1, 98, 3):
        t = (frame - 1) / 24
        if es_ave:
            f = 1 - suave(1.9, 2.5, t)
            a = sin(t * 2 * pi * 2.15)
            b = sin(t * 2 * pi * 2.15 - 0.83)
            vals = (
                max(0, -a) * f,
                max(0, a) * f,
                1 - f,
                0.23 + 0.20 * (1 - f),
                max(0, b) * 0.67 * f,
                max(0, -b) * 0.67 * f,
            )
        else:
            ondas = [sin(t * 2 * pi * 1.28 + k) for k in (0, -0.51, -1.09)]
            vals = [v for a in ondas for v in (max(0, a) * 0.78, max(0, -a) * 0.78)] + [
                0.40 + 0.38 * sin(t * 3.7),
                0.45 + 0.37 * sin(t * 3.27 + 0.5),
                0,
            ]
        for k, v in zip(claves, vals):
            key = obj.data.shape_keys.key_blocks[k]
            key.value = v
            key.keyframe_insert(data_path="value", frame=frame)
    bpy.context.scene.frame_end = 96
    bpy.context.scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 2.2 if es_ave else 1.06
            area.spaces.active.shading.color_type = "TEXTURE"
    bpy.ops.wm.save_as_mainfile(filepath=str(ART / (nombre + "-v2.blend")), compress=True)
    print(nombre, len(m.vertices), "vértices", len(m.caras), "caras", flush=True)


for nombre in ("HalconEco", "KoiLago", "KoiJuvenil", "KoiMariposa"):
    crear(nombre)
