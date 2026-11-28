"""Textura del gato de Tripo sin la luz pintada: quita el contraluz naranja del pelo oscuro.

    env -u WAYLAND_DISPLAY -u DISPLAY ~/blender/blender --background --factory-startup \\
        --python Art/scripts/gato_tripo_textura.py -- \\
        [Art/Personajes/gato/gato_tripo_v1.blend] [Art/Personajes/gato/texturas/gato_tripo_color_neutro.png] \\
        [Art/Personajes/gato/vistas/tripo/textura_neutra] [todo|textura|nada]

Sin argumentos usa esas rutas y `todo` (unos 90 s). `textura` solo escribe la textura y mide; `nada` mide sin escribir
nada (para comprobar). Para iterar, saca a una carpeta temporal (los tres primeros argumentos). Con
`GATO_NEUTRA_DEPURAR=<carpeta>` deja además los mapas de la máscara por téxel (`pesos.png`: rojo corrección, verde calor
del téxel, azul protegido; `partes.png`: rojo accesorios, verde claro, azul interior de las orejas), para verlos sobre
el modelo.

Solo LEE: el `.blend` (malla, UV, atributo `pieza`; nunca se guarda), la copia para el juego `gato_tripo_color.png`
(la entrada) y, por medio de `gato_tripo.Grafo`, el color original de 4096². Escribe la textura nueva y las vistas.

La textura de Tripo trae pintada la luz de la ilustración: un contraluz naranja en costados, piernas, cola, orejas y,
sobre todo, la nuca. Cómo se quita (todo por téxel, sin filtros sobre la imagen, que es un atlas de 2 058 islas):

1. Cada téxel cubierto por la malla sabe en qué triángulo cae y con qué baricéntricas (`Texeles`): su punto en la
   malla. Todo lo que es «vecindad» se calcula sobre la malla (vértices y aristas, `Campos`) y se vuelve a llevar al
   téxel interpolando: así los dos lados de una costura de UV reciben lo mismo y no aparecen costuras.
2. Máscara de lo que NO es pelo oscuro (`proteger`): bufanda, campanita, bolso y correa por el atributo `pieza` (en
   los triángulos de la costura decide el color: el rojo de la bufanda, el croma del cuero); el interior de las orejas
   por una zona de vértices (cara delantera de la oreja, normal sobre su plano, con color medio rosa o claro) y, dentro,
   por color (lo que no es oscuro ni naranja saturado); el claro malva por zona (vértices claros y poco saturados) y
   por color cerca de esa zona; ojos y nariz por elipses medidas; y los trazos muy claros y grises (bigotes).
3. Calor de cada téxel en OKLab: cuánto se aparta del pelo oscuro hacia el naranja del contraluz. Peso de corrección
   = el máximo de: el calor del téxel, el calor medio de su vecindad (~2 cm por la malla) y una zona más ancha
   alrededor del contraluz (sin la cara de frente), por la máscara de pelo.
4. Corrección en OKLab, separando lo grueso de lo fino: lo grueso (media del pelo en ~2 cm por la malla) se lleva al
   pelo oscuro de referencia (la media del pelo de frente sin contraluz); lo fino (la pincelada: téxel menos lo
   grueso) se conserva en luminosidad, con el contraste rebajado solo donde el contraluz lo había subido, y casi
   nada del croma fino (que es el naranja de los trazos).
5. Los huecos entre islas se rellenan desde el borde de las islas, igual que la copia para el juego (`hacer_textura`).
"""

import math
import os
import subprocess
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gato_tripo as gt  # noqa: E402  (solo funciones y constantes; no ejecuta nada al importarse)

RAIZ = gt.RAIZ
BLEND = os.path.join(RAIZ, "Art/Personajes/gato/gato_tripo_v1.blend")
ENTRADA = os.path.join(RAIZ, "Art/Personajes/gato/texturas/gato_tripo_color.png")
SALIDA = os.path.join(RAIZ, "Art/Personajes/gato/texturas/gato_tripo_color_neutro.png")
VISTAS = os.path.join(RAIZ, "Art/Personajes/gato/vistas/tripo/textura_neutra")
ILUSTRACION = os.path.join(RAIZ, "Art/Gato/conceptos/gato-protagonista-chibi-v2.png")
LADO = 2048

# Ojos y nariz (espacio del juego, x y z; medidos por el ámbar del iris y la nariz en la cara): elipses en el plano
# frontal con su radio. Lo que cae dentro no se toca.
OJOS = (((0.068, 0.636), (0.050, 0.052)), ((-0.056, 0.636), (0.050, 0.052)))
NARIZ = ((0.009, 0.603), (0.022, 0.016))
# Pelo oscuro sin contraluz (OKLab, a y b) y dirección hacia el naranja del contraluz: medidos en la textura.
PELO_AB = np.array([0.036, -0.015])
NARANJA = np.array([0.074, 0.095]) / np.hypot(0.074, 0.095)
VECINDAD = 2           # vueltas de media por las aristas para «lo grueso» (aristas de ~1 cm: unos 2 cm)
ZONA = 8               # vueltas para la zona ancha alrededor del contraluz
CONTRASTE_MIN = 0.30   # lo más que se rebaja la pincelada donde el contraluz la había subido
CROMA_FINO = 0.20      # parte del croma fino (respecto a lo grueso) que se conserva en lo corregido


def suave(x, a, b):
    t = np.clip((np.asarray(x, dtype=np.float64) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------- color

_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def lineal(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0.0, None), 1 / 2.4) - 0.055)


def a_oklab(c):
    """sRGB (0..1) → OKLab (L, a, b)."""
    return np.cbrt(lineal(c) @ _M1.T) @ _M2.T


def de_oklab(lab):
    return srgb(((lab @ np.linalg.inv(_M2).T) ** 3) @ np.linalg.inv(_M1).T)


# ---------------------------------------------------------------- malla y téxeles


class Texeles:
    """Cada téxel del atlas que pisa la malla: su triángulo, baricéntricas, punto y normal en la malla."""

    def __init__(self, datos, lado=LADO):
        self.lado = lado
        co = gt.coordenadas(datos)
        n = len(co)
        nr = np.empty(n * 3)
        datos.vertices.foreach_get("normal", nr)
        nr = nr.reshape(-1, 3)
        datos.calc_loop_triangles()
        lt = np.empty(len(datos.loop_triangles) * 3, dtype=np.int32)
        datos.loop_triangles.foreach_get("loops", lt)
        tv = np.empty(len(datos.loop_triangles) * 3, dtype=np.int32)
        datos.loop_triangles.foreach_get("vertices", tv)
        uv = np.empty(len(datos.loops) * 2)
        datos.uv_layers[0].data.foreach_get("uv", uv)
        self.uv_loops = uv.reshape(-1, 2)
        self.lt, self.tv = lt.reshape(-1, 3), tv.reshape(-1, 3)
        tri_id, bary = self._rasterizar(self.uv_loops[self.lt] * lado, lado)
        self.cubierto = tri_id >= 0           # (lado, lado), fila 0 abajo como en Blender
        self.tri = tri_id[self.cubierto]
        self.bb = bary[self.cubierto].astype(np.float64)
        self.V = self.tv[self.tri]
        self.pos = (co[self.V] * self.bb[:, :, None]).sum(1)
        nor = (nr[self.V] * self.bb[:, :, None]).sum(1)
        self.nor = nor / (np.linalg.norm(nor, axis=1, keepdims=True) + 1e-12)
        self.co, self.nr, self.n = co, nr, n

    @staticmethod
    def _rasterizar(tri_uv, lado):
        """Como `gato_tripo.cobertura_uv` (medio téxel de margen), guardando para cada téxel el triángulo en el que
        cae más adentro y sus baricéntricas."""
        tri_id = np.full((lado, lado), -1, dtype=np.int32)
        mejor = np.full((lado, lado), -np.inf, dtype=np.float32)
        bary = np.zeros((lado, lado, 3), dtype=np.float32)
        for k, (a, b, c) in enumerate(tri_uv):
            x0, x1 = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(lado - 1, math.ceil(max(a[0], b[0], c[0]))))
            y0, y1 = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(lado - 1, math.ceil(max(a[1], b[1], c[1]))))
            if x1 < x0 or y1 < y0:
                continue
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-12:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d
            l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
            l3 = 1.0 - l1 - l2
            m = 0.5 / max(1e-9, math.sqrt(abs(d)))
            mn = np.minimum(np.minimum(l1, l2), l3)
            sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
            ok = (mn >= -m) & (mn > mejor[sl])
            if not ok.any():
                continue
            mejor[sl][ok] = mn[ok]
            tri_id[sl][ok] = k
            bb = np.clip(np.stack([l1, l2, l3], -1), 0.0, None)
            bary[sl][ok] = (bb / bb.sum(-1, keepdims=True))[ok]
        return tri_id, bary

    def interp(self, f):
        """Campo por vértice → por téxel (interpolación por baricéntricas)."""
        f = np.asarray(f, dtype=np.float64)
        if f.ndim == 1:
            return (f[self.V] * self.bb).sum(1)
        return (f[self.V] * self.bb[:, :, None]).sum(1)


class Campos:
    """Medias de valores de téxel sobre la malla: se reparten a los vértices por sus baricéntricas (con un peso por
    téxel), se suavizan por las aristas y vuelven a los téxeles ponderadas por cuánto dato había cerca."""

    def __init__(self, T, aristas):
        self.T = T
        self.e0, self.e1 = aristas[:, 0], aristas[:, 1]
        self.grado = np.bincount(aristas.ravel(), minlength=T.n) + 1.0

    def a_vertices(self, vals, peso):
        n = self.T.n
        vals = vals if vals.ndim == 2 else vals[:, None]
        s = np.zeros((n, vals.shape[1]))
        c = np.zeros(n)
        for k in range(3):
            w = self.T.bb[:, k] * peso
            for j in range(vals.shape[1]):
                s[:, j] += np.bincount(self.T.V[:, k], weights=vals[:, j] * w, minlength=n)
            c += np.bincount(self.T.V[:, k], weights=w, minlength=n)
        return s, c

    def suavizar(self, s, c, vueltas):
        """Convolución normalizada por las aristas: devuelve (valor, confianza) por vértice."""
        s, c = s.copy(), c.copy()
        n = self.T.n
        for _ in range(vueltas):
            s2 = s.copy()
            for j in range(s.shape[1]):
                s2[:, j] += np.bincount(self.e0, weights=s[self.e1, j], minlength=n) + np.bincount(self.e1, weights=s[self.e0, j], minlength=n)
            c2 = c + np.bincount(self.e0, weights=c[self.e1], minlength=n) + np.bincount(self.e1, weights=c[self.e0], minlength=n)
            s, c = s2 / self.grado[:, None], c2 / self.grado
        return s / np.maximum(c, 1e-12)[:, None], c

    def campo_v(self, vals, peso, vueltas):
        """Por vértice: la media cercana donde hay datos y, donde no, la lejana (60 vueltas). Devuelve (valor, conf)."""
        s, c = self.a_vertices(vals, np.clip(peso, 0.0, 1.0))
        cerca, cc = self.suavizar(s, c, vueltas)
        lejos, _ = self.suavizar(s, c, 60)
        cc = cc / (cc.max() + 1e-12)
        eps = 1e-4
        return (cerca * cc[:, None] + lejos * eps) / (cc[:, None] + eps), cc + eps

    def a_texeles(self, val, conf):
        T = self.T
        w = T.bb * conf[T.V]
        return (val[T.V] * w[:, :, None]).sum(1) / w.sum(1)[:, None]

    def campo(self, vals, peso, vueltas):
        v, c = self.campo_v(vals, peso, vueltas)
        return self.a_texeles(v, c)


# ---------------------------------------------------------------- máscara


def piezas_y_zonas(malla):
    """Piezas por vértice del `.blend` y zonas del guion del esqueleto (cabeza, orejas, cola, tronco…)."""
    datos = malla.data
    pieza = np.zeros(len(datos.vertices), dtype=np.int32)
    datos.attributes["pieza"].data.foreach_get("value", pieza)
    g = gt.Grafo(datos)
    P = gt.Piezas(g)
    gt.calcular_pesos(g, P, gt.huesos(), informe=False)
    return g, P, pieza


def proteger(T, CM, g, P, pieza, lab):
    """Peso 0..1 de «no es pelo oscuro» por téxel, y sus partes (para las vistas y las medidas)."""
    L, A, B = lab.T
    C = np.hypot(A, B)
    tono = np.degrees(np.arctan2(B, A)) % 360
    n = T.n
    x, y, z = T.pos.T
    labv_s, labv_c = CM.a_vertices(lab, np.ones(len(lab)))
    labv = labv_s / np.maximum(labv_c, 1e-9)[:, None]
    Lv, Cv = labv[:, 0], np.hypot(labv[:, 1], labv[:, 2])

    # Bufanda, campanita, bolso y correa (atributo `pieza`). En los triángulos de la costura decide el color: junto a
    # la bufanda se protege su rojo; junto al bolso y la correa, todo menos el naranja más saturado que el cuero (el
    # cuero no pasa de croma 0,11 en el 97 % de sus téxeles); junto a la campanita, todo.
    bufanda_v = (pieza == 1) | (pieza == 2)
    buf_t = T.interp(bufanda_v.astype(float))
    campanita_t = T.interp((pieza == 3).astype(float))
    cuero_t = T.interp((pieza >= 4).astype(float))
    d_buf = g.geodesica(np.where(bufanda_v)[0], tope=0.05)
    cerca_buf = T.interp(suave(-np.minimum(d_buf, 1.0), -0.03, -0.015))
    rojo = suave(-tono, -30, -24) * suave(C, 0.09, 0.12) * suave(-L, -0.6, -0.5)
    no_cuero = suave(C, 0.105, 0.125)
    accesorios = np.maximum.reduce([suave(campanita_t, 0.05, 0.3), (cuero_t > 0.999).astype(float), suave(cuero_t, 0.6, 0.9),
                                    suave(cuero_t, 0.2, 0.5) * (1.0 - no_cuero),
                                    (buf_t > 0.999).astype(float), suave(buf_t, 0.6, 0.9), cerca_buf * rojo])

    # Interior de las orejas: los vértices de la cara de delante de la oreja (normal sobre el plano de la oreja) cuyo
    # color medio es rosa o claro, y ahí, por téxel, todo lo que no sea oscuro ni naranja saturado (el rosa y los
    # pelillos claros de la base). La zona va por vértices porque el dorso, cerca del borde, también mira algo hacia
    # delante y tiene trazos rojizos sueltos que por color pasarían por rosa.
    d_oreja = np.minimum(np.nan_to_num(P.d_oreja["L"], posinf=9.0), np.nan_to_num(P.d_oreja["R"], posinf=9.0))
    lado_v = np.zeros(n)
    for d in (P.d_oreja["L"], P.d_oreja["R"]):
        d = np.nan_to_num(d, posinf=9.0)
        m = P.cabeza & (d < 0.09)
        p = g.co[m]
        normal = np.linalg.svd(p - p.mean(0))[2][2]
        if normal[1] > 0:
            normal = -normal
        mm = P.cabeza & (d < 0.21)
        lado_v[mm] = T.nr[mm] @ normal
    oreja_t = T.interp(suave(-d_oreja, -0.19, -0.17))
    lado_t = T.interp(lado_v)
    tono_v = np.degrees(np.arctan2(labv[:, 2], labv[:, 1])) % 360
    rosa_v = P.cabeza & (d_oreja < 0.19) & (lado_v > 0.05) & (
        ((Lv > 0.46) & (tono_v < 31) & (Cv > 0.08)) | ((Lv > 0.5) & (Cv < 0.09)))
    rosa_v = g.mayoria(rosa_v, 1) | rosa_v                    # tapa poros de un vértice
    zona_rosa = suave(T.interp(rosa_v.astype(float)), 0.1, 0.35)
    naranja = suave(tono, 31, 35) * suave(C, 0.08, 0.11)
    rosa = suave(zona_rosa * suave(lado_t, 0.0, 0.15) * suave(L, 0.38, 0.46) * (1.0 - naranja), 0.3, 0.7)

    # Claro malva (hocico, babero, dedos, punta de la cola): zona de vértices claros y poco saturados, y el color claro
    # cerca de ella. Y en todas partes, los trazos muy claros y grises (bigotes).
    crema_v = (Lv > 0.55) & (Cv < 0.10) & (pieza == 0)
    crema_s, _ = CM.suavizar(crema_v.astype(float)[:, None], np.ones(n), 1)
    crema_s = crema_s[:, 0]
    crema_t = T.interp(suave(crema_s, 0.35, 0.65))
    d_crema = g.geodesica(np.where(crema_s > 0.5)[0], tope=0.05)
    cerca_crema = T.interp(suave(-np.minimum(d_crema, 1.0), -0.03, -0.01))
    color_crema = suave(L, 0.50, 0.58) * suave(-C, -0.11, -0.085)
    gris_claro = suave(L, 0.58, 0.66) * suave(-C, -0.07, -0.05)
    claro = np.maximum.reduce([crema_t, color_crema * cerca_crema, gris_claro])

    # Ojos y nariz.
    cara = (y < -0.03).astype(float)
    ojos = np.zeros(len(L))
    for (cx, cz), (rx, rz) in OJOS:
        r = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2
        ojos = np.maximum(ojos, suave(-r, -1.3, -1.0) * cara)
    (cx, cz), (rx, rz) = NARIZ
    nariz = suave(-(((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2), -1.3, -1.0) * (y < -0.08)

    total = np.clip(np.maximum.reduce([accesorios, rosa, claro, ojos, nariz]), 0.0, 1.0)
    partes = {"accesorios": accesorios, "rosa": rosa, "claro": claro, "ojos": np.maximum(ojos, nariz),
              "crema_t": crema_t, "oreja_t": oreja_t, "lado_t": lado_t}
    return total, partes


# ---------------------------------------------------------------- corrección


def neutralizar(T, CM, lab, prot):
    """Devuelve el OKLab corregido y los pesos. Ver la cabecera, puntos 3 y 4."""
    L, A, B = lab.T
    pelo = 1.0 - prot
    calor = (A - PELO_AB[0]) * NARANJA[0] + (B - PELO_AB[1]) * NARANJA[1]
    w_texel = suave(calor, 0.015, 0.05)
    grueso_v, conf_v = CM.campo_v(np.column_stack([lab, calor]), pelo, VECINDAD)
    grueso = CM.a_texeles(grueso_v, conf_v)
    L_g, A_g, B_g, calor_g = grueso.T
    w_vecindad = suave(calor_g, 0.008, 0.03)
    zona_v, _ = CM.suavizar(suave(grueso_v[:, 3], 0.008, 0.03)[:, None] * conf_v[:, None], conf_v.copy(), ZONA)
    w_zona = suave(CM.a_texeles(zona_v, conf_v)[:, 0], 0.12, 0.35) * suave(T.nor[:, 1], -0.6, -0.2)
    w_area = np.maximum(w_vecindad, w_zona)
    w = np.maximum(w_texel, w_area) * pelo

    # Referencia: el pelo de frente sin contraluz.
    ref = (pelo > 0.95) & (w_texel < 0.05) & (w_vecindad < 0.05) & (w_zona < 0.05) & (T.nor[:, 1] < -0.3)
    Lr, Ar, Br = L[ref].mean(), A[ref].mean(), B[ref].mean()

    fino = L - L_g
    sigma = np.sqrt(np.maximum(CM.campo(fino ** 2, pelo, VECINDAD)[:, 0], 0.0))
    sigma_ref = np.sqrt(np.mean(fino[ref] ** 2))
    g_c = np.clip(sigma_ref / np.maximum(sigma, 1e-6), CONTRASTE_MIN, 1.0)
    ganancia = 1.0 - np.maximum(w_area, w_texel) * (1.0 - g_c)
    L_base = L_g + w_area * (Lr - L_g)
    A_base = A_g + w_area * (Ar - A_g)
    B_base = B_g + w_area * (Br - B_g)
    Ln = L_base + ganancia * fino
    sobra = np.maximum(Ln - L_base - 0.10, 0.0)          # luces de trazo: por encima de +0,10 se comprimen a la mitad
    Ln = Ln - 0.5 * sobra
    nuevo = np.column_stack([Ln, A_base + CROMA_FINO * (A - A_g), B_base + CROMA_FINO * (B - B_g)])
    out = lab * (1.0 - w[:, None]) + nuevo * w[:, None]
    info = {"w": w, "w_texel": w_texel * pelo, "w_area": w_area * pelo, "pelo": pelo, "ref": ref, "ref_lab": (Lr, Ar, Br),
            "sigma_ref": sigma_ref, "L_g": L_g, "fino": fino}
    return out, info


def rellenar(img, cubierto):
    """Como `gato_tripo.hacer_textura`: los téxeles fuera de las islas toman, pasada a pasada, la media (en luz
    lineal) de sus vecinos ya llenos."""
    lin = lineal(img) * cubierto[:, :, None]
    lleno = cubierto.copy()
    pasadas = 0
    while not lleno.all() and pasadas < 64:
        suma = np.zeros_like(lin)
        cuenta = np.zeros(lleno.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            m = np.roll(np.roll(lleno, dy, 0), dx, 1)
            suma += np.roll(np.roll(lin, dy, 0), dx, 1) * m[:, :, None]
            cuenta += m
        nuevo = (~lleno) & (cuenta > 0)
        lin[nuevo] = suma[nuevo] / cuenta[nuevo][:, None]
        lleno |= nuevo
        pasadas += 1
    return np.clip(srgb(lin), 0.0, 1.0), pasadas, bool(lleno.all())


# ---------------------------------------------------------------- medidas


def media_circular(h):
    r = np.radians(h)
    return np.degrees(np.arctan2(np.sin(r).mean(), np.cos(r).mean())) % 360


def color_por_vertice(T, CM, rgb):
    s, c = CM.a_vertices(rgb, np.ones(len(rgb)))
    return s / np.maximum(c, 1e-9)[:, None]


def medir(T, CM, g, P, pieza, antes, despues, info, partes):
    x, y, z = T.pos.T
    pelo = info["pelo"] > 0.95
    cab = T.interp(P.cabeza.astype(float)) > 0.99
    print("[medidas] pelo oscuro (téxeles de pelo, sin claro, rosa, ojos ni accesorios): media antes → después")
    zonas = {
        "todo el pelo de frente (normal hacia delante)": pelo & (T.nor[:, 1] < -0.3),
        "todo el pelo de espaldas (normal hacia atrás)": pelo & (T.nor[:, 1] > 0.3),
        "cabeza de frente": pelo & cab & (T.nor[:, 1] < -0.3),
        "cabeza por detrás (nuca)": pelo & cab & (T.nor[:, 1] > 0.3),
        "dorso de las orejas": pelo & (partes["oreja_t"] > 0.9) & (partes["lado_t"] < -0.2),
    }
    for nombre, m in zonas.items():
        lineas = []
        for c in (antes, despues):
            h, s, v = gt.hsv(c[m])
            lineas.append(f"RGB {tuple(int(round(t)) for t in c[m].mean(0) * 255)} H {media_circular(h):.0f}° S {s.mean():.2f} "
                          f"V {v.mean():.2f} L {a_oklab(c[m])[:, 0].mean():.3f}")
        print(f"  {nombre} ({int(m.sum())} téxeles): {lineas[0]}  →  {lineas[1]}")

    # Lo que no debía cambiar.
    print("[medidas] color propio: diferencia media por canal (0–255) y téxeles que cambian más de 2")
    puro = lambda k: T.interp(np.isin(pieza, k).astype(float)) > 0.999  # noqa: E731
    propias = {
        "ojos y nariz": partes["ojos"] > 0.99,
        "interior de las orejas": partes["rosa"] > 0.9,
        "claro malva": partes["crema_t"] > 0.9,
        "bufanda (vuelta y cabo)": puro([1, 2]),
        "campanita": puro([3]),
        "bolso": puro([4]),
        "correa": puro([5]),
    }
    for nombre, m in propias.items():
        d = np.abs(despues[m] - antes[m]) * 255
        print(f"  {nombre} ({int(m.sum())} téxeles): R {d[:, 0].mean():.2f} G {d[:, 1].mean():.2f} B {d[:, 2].mean():.2f}; "
              f"más de 2: {100 * (d.max(1) > 2).mean():.2f} %")

    # Pincelada: contraste fino (téxel menos su media de ~2 cm) en el pelo con contraluz y en el de referencia.
    fino_d = a_oklab(despues)[:, 0] - CM.campo(a_oklab(despues)[:, 0], info["pelo"], VECINDAD)[:, 0]
    m_c = pelo & (info["w"] > 0.8)
    print(f"[medidas] pincelada (desviación de la luminosidad fina, OKLab): pelo corregido {np.std(info['fino'][m_c]):.3f} → "
          f"{np.std(fino_d[m_c]):.3f}; pelo de referencia sin contraluz {info['sigma_ref']:.3f}")

    # Contraluz en superficie, con el mismo criterio que `gato_tripo.contraluz` (por vértice: tono cálido y saturado).
    tri = T.tv
    co = T.co
    area_t = 0.5 * np.linalg.norm(np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]), axis=1)
    area = np.zeros(T.n)
    for k in range(3):
        area += np.bincount(tri[:, k], weights=area_t / 3.0, minlength=T.n)
    zonas_v = {"todo el pelo": P.pelo, "cabeza por detrás": P.cabeza & (co[:, 1] > 0.03),
               "orejas (con el rosa)": P.cabeza & ((P.d_oreja["L"] < 0.11) | (P.d_oreja["R"] < 0.11)), "tronco": P.tronco,
               "tronco sin la correa": P.tronco & ~P.correa,
               "brazos": P.brazo["L"] | P.brazo["R"], "piernas": P.pierna["L"] | P.pierna["R"], "cola": P.cola}
    res = []
    for c in (antes, despues):
        cv = color_por_vertice(T, CM, c)
        h, s, v = gt.hsv(cv)
        calido = ((h < 55) | (h > 352)) & (s > 0.42) & (v > 0.30) & P.pelo
        res.append({k: 100.0 * area[m & calido].sum() / max(area[m].sum(), 1e-9) for k, m in zonas_v.items()})
    print("[medidas] pelo con tono cálido y saturado en superficie (criterio de gato_tripo.contraluz): "
          + "; ".join(f"{k} {res[0][k]:.0f} → {res[1][k]:.0f} %" for k in zonas_v))

    # Comparación con la ilustración, en zonas sin contraluz.
    ilu = gt._leer_imagen(ILUSTRACION)[:, :, :3].astype(np.float64)
    h_ilu = ilu.shape[0]

    def parche(x0, y0, w, h):        # coordenadas de imagen (fila 0 arriba)
        return ilu[h_ilu - (y0 + h):h_ilu - y0, x0:x0 + w].reshape(-1, 3).mean(0) * 255
    frente_n = T.nor[:, 1] < -0.3
    comparar = {
        "frente (sobre el ojo derecho)": (parche(480, 175, 35, 30), pelo & frente_n & (x > -0.10) & (x < -0.04) & (z > 0.70) & (z < 0.76)),
        "mejilla derecha": (parche(450, 330, 50, 50), pelo & frente_n & (x > -0.17) & (x < -0.11) & (z > 0.58) & (z < 0.65)),
        "muslo izquierdo": (parche(710, 1000, 50, 80), pelo & frente_n & (x > 0.03) & (x < 0.10) & (z > 0.10) & (z < 0.18)),
    }
    print("[medidas] pelo oscuro contra la ilustración (RGB medio): ilustración | antes | después (diferencia)")
    for nombre, (ref, m) in comparar.items():
        a_, d_ = antes[m].mean(0) * 255, despues[m].mean(0) * 255
        print(f"  {nombre}: {tuple(int(round(t)) for t in ref)} | {tuple(int(round(t)) for t in a_)} | "
              f"{tuple(int(round(t)) for t in d_)} ({', '.join(f'{t:+.0f}' for t in d_ - ref)})")


def costuras(T, img_antes, img_despues):
    """Diferencia de color a los dos lados de las costuras de UV (el mismo punto de la malla en dos islas), antes y
    después: si la corrección no mete costuras, no sube."""
    lado = T.lado
    # Aristas de la malla con UV distintas a cada lado: se buscan por los pares de vértices de cada triángulo.
    aristas = {}
    for t in range(len(T.lt)):
        for i, j in ((0, 1), (1, 2), (2, 0)):
            va, vb = int(T.tv[t, i]), int(T.tv[t, j])
            p, q = T.lt[t, i], T.lt[t, j]
            uvs = (T.uv_loops[p], T.uv_loops[q]) if va < vb else (T.uv_loops[q], T.uv_loops[p])
            aristas.setdefault((min(va, vb), max(va, vb)), []).append((t, uvs))
    pares = []
    for clave, lados in aristas.items():
        if len(lados) != 2:
            continue
        (t1, (a1, b1)), (t2, (a2, b2)) = lados
        if np.abs(a1 - a2).max() * lado < 1.5 and np.abs(b1 - b2).max() * lado < 1.5:
            continue
        if np.linalg.norm(b1 - a1) * lado < 3:
            continue
        pares.append((t1, a1, b1, t2, a2, b2))

    def centro(t):
        return T.uv_loops[T.lt[t]].mean(0)
    muestras = []
    for t1, a1, b1, t2, a2, b2 in pares:
        for s in (0.25, 0.5, 0.75):
            p1 = a1 + (b1 - a1) * s
            p2 = a2 + (b2 - a2) * s
            # Un téxel y medio hacia dentro de cada triángulo.
            for p, t in ((p1, t1), (p2, t2)):
                d = centro(t) - p
                d = d / (np.linalg.norm(d) + 1e-12)
                muestras.append(p + d * 1.5 / lado)
    pts = np.array(muestras).reshape(-1, 2, 2)
    ij = np.clip((pts * lado).astype(int), 0, lado - 1)
    out = []
    for img in (img_antes, img_despues):
        c1 = img[ij[:, 0, 1], ij[:, 0, 0]]
        c2 = img[ij[:, 1, 1], ij[:, 1, 0]]
        out.append(np.abs(c1 - c2).mean() * 255)
    print(f"[medidas] costuras de UV: {len(pares)} aristas de costura, {len(pts)} muestras; diferencia media entre los dos "
          f"lados: antes {out[0]:.2f}, después {out[1]:.2f} (0–255)")


# ---------------------------------------------------------------- vistas

VISTAS_JUEGO = (("frente", 0), ("tres cuartos", -40), ("perfil", -90), ("espalda", 180), ("tres cuartos de espaldas", 140))


class Render:
    def __init__(self, malla, rig):
        self.malla, self.rig = malla, rig
        sc = bpy.context.scene
        self.sc = sc
        sc.render.engine = "BLENDER_EEVEE"
        sc.view_settings.view_transform = "Standard"
        sc.render.film_transparent = False
        sc.eevee.taa_render_samples = 32
        self.mundo = bpy.data.worlds.new("Juego")
        self.mundo.use_nodes = True
        sc.world = self.mundo
        cam = next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
        if cam is None:
            cam = bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara"))
            sc.collection.objects.link(cam)
        cam.data.type = "ORTHO"
        cam.data.sensor_fit = "VERTICAL"
        cam.data.clip_end = 60.0
        sc.camera = cam
        self.cam = cam
        self.sol = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
        self.sol.data.energy = math.pi
        self.sol.data.angle = math.radians(3.0)
        sc.collection.objects.link(self.sol)
        sm = bpy.data.meshes.new("Suelo")
        sm.from_pydata([(-8, -8, 0), (8, -8, 0), (8, 8, 0), (-8, 8, 0)], [], [(0, 1, 2, 3)])
        self.suelo = bpy.data.objects.new("Suelo", sm)
        sc.collection.objects.link(self.suelo)
        sm.materials.append(gt._material_juego("_suelo", color=gt.SUELO_JUEGO))
        self.profundidad = gt._material_profundidad()
        rig.data.pose_position = "REST"
        rig.hide_render = True
        self.mats = {}

    def materiales(self, nombre, ruta):
        img = bpy.data.images.load(ruta, check_existing=False)
        img.name = nombre
        self.mats[nombre] = (gt._material_juego(f"_{nombre}_luz", img), gt._material_juego(f"_{nombre}_sin", img, con_luz=False))

    def vista(self, ruta, mat, giro, elev, px, px_por_m, centro, con_luz, contorno, suelo=True):
        sc = self.sc
        self.malla.data.materials[0] = mat
        self.suelo.hide_render = not suelo
        fondo = gt.SUELO_JUEGO if suelo else (0.42, 0.42, 0.45)
        self.mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (*fondo, 1.0)
        sc.render.resolution_x, sc.render.resolution_y = px
        self.cam.data.ortho_scale = px[1] / px_por_m
        a, e = math.radians(giro), math.radians(elev)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        c = Vector(centro)
        self.cam.location = c + d * 20.0
        self.cam.rotation_euler = (c - self.cam.location).to_track_quat("-Z", "Y").to_euler()
        luz = Matrix.Rotation(a, 3, "Z") @ gt.LUZ_JUEGO          # el sol sigue a la cámara, como en vista_juego
        self.sol.rotation_euler = luz.to_track_quat("Z", "Y").to_euler()
        self.sol.hide_render = not con_luz
        for m in (mat, bpy.data.materials["_suelo"]):
            for nodo in m.node_tree.nodes:
                if nodo.type == "VECT_MATH":
                    nodo.inputs[1].default_value = luz
                if nodo.type == "BSDF_DIFFUSE":
                    nodo.inputs["Normal"].default_value = luz
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_depth = "8"
        sc.render.filepath = ruta
        bpy.ops.render.render(write_still=True)
        if contorno:
            gt._contorno(sc, ruta, px_por_m, self.profundidad)
        return ruta


def rotular(ruta, texto, tam=26):
    subprocess.run(["magick", ruta, "-gravity", "northwest", "-font", "Liberation-Sans-Bold", "-pointsize", str(tam), "-fill", "white", "-stroke", "#202020",
                    "-strokewidth", "3", "-annotate", "+10+8", texto, "-stroke", "none", "-annotate", "+10+8", texto, ruta], check=True)


def filas(rutas_por_fila, salida, rotulos):
    """Una fila por textura (rotulada en la primera imagen), una columna por vista."""
    tmp = []
    for k, (rutas, rot) in enumerate(zip(rutas_por_fila, rotulos)):
        f = f"{salida}.fila{k}.png"
        subprocess.run(["magick"] + rutas + ["+append", f], check=True)
        rotular(f, rot)
        tmp.append(f)
    subprocess.run(["magick"] + tmp + ["-append", "-quality", "92", salida], check=True)
    for f in tmp + [r for fila in rutas_por_fila for r in fila]:
        if os.path.exists(f):
            os.remove(f)
    return salida


def vistas(R, T, info, partes, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    tmp = os.path.join(carpeta, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    texturas = (("antes", "antes (gato_tripo_color.png)"), ("despues", "después (gato_tripo_color_neutro.png)"))
    centro = (-0.03, 0.02, 0.40)
    hechas = []
    medidas_vista = {}
    # 1. Cámara de juego a 4×: sin luz (solo textura) y con la emulación del sombreador.
    for variante, con_luz, contorno, suelo in (("textura", False, False, False), ("juego", True, True, True)):
        por_fila = []
        for nombre, _r in texturas:
            mat = R.mats[nombre][0 if con_luz else 1]
            por_fila.append([R.vista(os.path.join(tmp, f"{variante}_{nombre}_{k}.png"), mat, giro, 35.0, (680, 680),
                                     gt.PX_POR_M_JUEGO * 4, centro, con_luz, contorno, suelo)
                             for k, (_v, giro) in enumerate(VISTAS_JUEGO)])
        if variante == "textura":
            medidas_vista = medir_vistas(R, por_fila, centro, tmp)
        salida = os.path.join(carpeta, f"{variante}_antes_despues_x4.jpg")
        hechas.append(filas(por_fila, salida, [r for _n, r in texturas]))
    # 2. Tamaño de juego (1×), ampliado sin filtrar.
    por_fila = []
    for nombre, _r in texturas:
        fila = []
        for k, (_v, giro) in enumerate(VISTAS_JUEGO):
            r = R.vista(os.path.join(tmp, f"j1_{nombre}_{k}.png"), R.mats[nombre][0], giro, 35.0, (170, 170), gt.PX_POR_M_JUEGO,
                        centro, True, True, True)
            subprocess.run(["magick", r, "-sample", "300%", r], check=True)
            fila.append(r)
        por_fila.append(fila)
    hechas.append(filas(por_fila, os.path.join(carpeta, "juego_antes_despues_x1.png"), [r for _n, r in texturas]))
    # 3. Primer plano de la nuca y las orejas por detrás (sin luz y con la luz del juego, sin contorno).
    por_fila, rot = [], []
    for con_luz in (False, True):
        for nombre, r_ in texturas:
            mat = R.mats[nombre][0 if con_luz else 1]
            por_fila.append([R.vista(os.path.join(tmp, f"nuca_{nombre}_{int(con_luz)}_{k}.png"), mat, giro, elev, (620, 620),
                                     1450.0, (0.0, 0.02, 0.67), con_luz, False, False)
                             for k, (giro, elev) in enumerate(((180, 15), (145, 25), (215, 25), (-120, 10)))])
            rot.append(f"{r_.split(' ')[0]}, {'con la luz del juego' if con_luz else 'sin luz'}")
    hechas.append(filas(por_fila, os.path.join(carpeta, "nuca_orejas_antes_despues.jpg"), rot))
    # 4. La máscara: rojo = cuánto se corrige; azul = color propio protegido; negro = pelo sin contraluz.
    v = np.zeros((len(info["w"]), 3))
    v[:, 0] = info["w"]
    v[:, 2] = 1.0 - info["pelo"]
    m = np.zeros((T.lado, T.lado, 3))
    m[T.cubierto] = v
    ruta_m = os.path.join(tmp, "mascara.png")
    _guardar(m, ruta_m)
    R.materiales("mascara", ruta_m)
    fila = [R.vista(os.path.join(tmp, f"m_{k}.png"), R.mats["mascara"][1], giro, 35.0, (520, 520), 437.0, centro, False, False, False)
            for k, (_v, giro) in enumerate(VISTAS_JUEGO)]
    os.remove(ruta_m)
    hechas.append(filas([fila], os.path.join(carpeta, "mascara.jpg"), ["rojo: cuánto se corrige; azul: color propio (no se toca); negro: pelo sin contraluz (no se toca)"]))
    try:
        os.rmdir(tmp)
    except OSError:
        pass
    print("[vistas] " + ", ".join(os.path.relpath(h, RAIZ) for h in hechas))
    return medidas_vista


def medir_vistas(R, por_fila, centro, tmp):
    """Pelo visible desde la cámara de juego (sin luz): media de tono, saturación y valor, y parte con tono cálido y
    saturado (el criterio de `gato_tripo.contraluz`), de frente, de espaldas…"""
    ruta_p = os.path.join(tmp, "_pelo.png")
    p = np.zeros((LADO, LADO, 3))
    p[R.T.cubierto] = (R.info["pelo"] > 0.95).astype(float)[:, None]
    _guardar(p, ruta_p)
    R.materiales("pelo", ruta_p)
    print("[medidas] pelo visible desde la cámara de juego (sin luz): antes → después")
    for k, (nombre, giro) in enumerate(VISTAS_JUEGO):
        r = R.vista(os.path.join(tmp, f"_p{k}.png"), R.mats["pelo"][1], giro, 35.0, (680, 680), gt.PX_POR_M_JUEGO * 4, centro,
                    False, False, False)
        mascara = gt._leer_imagen(r)[:, :, 0] > 0.9
        os.remove(r)
        txt = []
        for fila in por_fila:
            img = gt._leer_imagen(fila[k])[:, :, :3].astype(np.float64)[mascara]
            h, s, v = gt.hsv(img)
            calido = ((h < 55) | (h > 352)) & (s > 0.42) & (v > 0.30)
            txt.append(f"H {media_circular(h):.0f}° S {s.mean():.2f} V {v.mean():.2f}, cálido {100 * calido.mean():.0f} %")
        print(f"  {nombre}: {txt[0]}  →  {txt[1]}")
    os.remove(ruta_p)
    return True


def _guardar(px, ruta):
    out = np.ones((px.shape[0], px.shape[1], 4), dtype=np.float32)
    out[:, :, :3] = px
    gt._guardar_imagen(out, ruta)


# ---------------------------------------------------------------- principal


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    blend = os.path.abspath(argv[0]) if len(argv) > 0 else BLEND
    salida = os.path.abspath(argv[1]) if len(argv) > 1 else SALIDA
    carpeta = os.path.abspath(argv[2]) if len(argv) > 2 else VISTAS
    modo = argv[3] if len(argv) > 3 else "todo"
    if os.path.abspath(salida) in (os.path.abspath(ENTRADA), os.path.abspath(gt.COLOR_ORIGINAL)):
        raise SystemExit("La salida no puede ser la textura de entrada ni el original.")

    bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)        # solo se lee: no se guarda nunca
    malla = bpy.data.objects["Gato_Malla"]
    rig = bpy.data.objects["Gato"]
    T = Texeles(malla.data)
    g, P, pieza = piezas_y_zonas(malla)
    CM = Campos(T, g.e)
    entrada = gt._leer_imagen(ENTRADA)[:, :, :3].astype(np.float64)
    antes = entrada[T.cubierto]
    lab = a_oklab(antes)
    print(f"[neutra] {int(T.cubierto.sum())} téxeles cubiertos ({100 * T.cubierto.mean():.1f} %), {T.n} vértices")
    prot, partes = proteger(T, CM, g, P, pieza, lab)
    out, info = neutralizar(T, CM, lab, prot)
    Lr, Ar, Br = info["ref_lab"]
    print(f"[neutra] referencia (pelo de frente sin contraluz, {int(info['ref'].sum())} téxeles): OKLab {Lr:.3f} {Ar:+.4f} {Br:+.4f} "
          f"= RGB {tuple(int(round(t)) for t in de_oklab(np.array([[Lr, Ar, Br]]))[0] * 255)}; pincelada de referencia {info['sigma_ref']:.3f}")
    print(f"[neutra] téxeles de pelo corregidos: {100 * (info['w'] > 0.5).sum() / max((info['pelo'] > 0.95).sum(), 1):.1f} % del pelo "
          f"con peso > 0,5; protegidos (color propio): {100 * (info['pelo'] < 0.05).mean():.1f} % de los téxeles")
    depurar = os.environ.get("GATO_NEUTRA_DEPURAR")
    if depurar:                                  # mapas por téxel para revisar la máscara sobre el modelo
        os.makedirs(depurar, exist_ok=True)
        for nombre, canales in (("pesos", (info["w"], info["w_texel"], 1.0 - info["pelo"])),
                                ("partes", (partes["accesorios"], partes["claro"], partes["rosa"])),
                                ("ojos_oreja", (partes["ojos"], partes["oreja_t"], np.clip(partes["lado_t"], 0, 1)))):
            m = np.zeros((LADO, LADO, 3))
            m[T.cubierto] = np.column_stack(canales)
            _guardar(m, os.path.join(depurar, f"{nombre}.png"))
    img = entrada.copy()
    tocado = info["w"] > 0                      # lo demás se copia tal cual (sin ida y vuelta por OKLab)
    img[T.cubierto] = np.where(tocado[:, None], np.clip(de_oklab(out), 0.0, 1.0), antes)
    img, pasadas, todo_lleno = rellenar(img, T.cubierto)
    despues = img[T.cubierto]
    if modo != "nada":
        os.makedirs(os.path.dirname(salida), exist_ok=True)
        _guardar(img, salida)
        print(f"[neutra] textura: {os.path.relpath(salida, RAIZ)} ({LADO}², huecos entre islas rellenados en {pasadas} pasadas"
              f"{'' if todo_lleno else ', QUEDAN HUECOS'})")
        # Lo guardado es lo que se mide (PNG de 8 bits).
        img = gt._leer_imagen(salida)[:, :, :3].astype(np.float64)
        despues = img[T.cubierto]
    medir(T, CM, g, P, pieza, antes, despues, info, partes)
    costuras(T, entrada, img)
    if modo == "todo":
        R = Render(malla, rig)
        R.T, R.info = T, info
        R.materiales("antes", ENTRADA)
        R.materiales("despues", salida)
        vistas(R, T, info, partes, carpeta)


if __name__ == "__main__":
    main()
