"""Ajuste del cabo largo (ronda 4) contra el cuerpo real, desde la cámara de la ilustración.

Como `tramos.py` de la ronda 3 (cinta de marco móvil por tramos), pero:
- la silueta se compara con lo que se VE: la cinta se rasteriza con profundidad y la tapan el cuerpo posado (con las
  manos) y las vueltas de la bufanda (mapa de `escena4.py`); las vueltas visibles cuentan como rojo;
- además del IoU, la distancia entre los bordes de las dos siluetas (chamfer) y el hueco: el rojo pintado bajo el lomo
  que el modelo no cubre;
- tramos con nombre en número libre (los de CABO_LARGO) y el ancho de la raíz como parámetro;
- choca contra el cuerpo real (sin mechones ni manos), en reposo y posado.

  blender -b --factory-startup --python tramos4.py -- ajustar <params.json> [iters] [semillas]
  blender -b --factory-startup --python tramos4.py -- coste <params.json>
"""
import json
import math
import os
import sys

import numpy as np
from mathutils import Quaternion, Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import escena4 as e4  # noqa: E402

acc, base = e4.acc, e4.base
DEV = e4.DEV
VENT = e4.VENT
TRAMOS = ("raiz", "lomo", "pliegue", "caida")
FLECOS = ((118, 724), (293, 780))        # base de los flecos en la ilustración
IZQ_LOMO = (213.0, 598.0)                # punta izquierda del lomo
CRESTA_Y = 517.0
ANG_CAIDA = math.degrees(math.atan2(752 - 585, 205 - 300))   # 120°: abajo a la izquierda
W_DIR = 1.0
W_HUECO = 3.0
ZONA_HUECO_X1 = 450
W_RAIZ = 0.0
W_BAJO = 0.0

LIM = {"px": (400, 470), "py": (540, 700), "prof": (-0.06, 0.16), "yaw": (-60, 90), "pitch": (-80, 80),
       "roll": (-180, 180), "rampa": (0.006, 0.03), "rampa_p": (0.03, 0.09), "a0": (0.100, 0.140)}
for t in TRAMOS:
    LIM.update({f"l_{t}": (0.02, 0.24), f"f_{t}": (-200, 200), f"t_{t}": (-180, 180), f"g_{t}": (-45, 45),
                f"p_{t}": (-62, 62)})
LIM["p_raiz"] = (-10, 10)
ESC = {k: (b - a) / 6 for k, (a, b) in LIM.items()}


def orden(p):
    return tuple(p.get("orden", TRAMOS))


def nombres(p=None):
    n = ["px", "py", "prof", "yaw", "pitch", "roll", "rampa", "rampa_p", "a0"]
    for t in (orden(p) if p else TRAMOS):
        n += [f"l_{t}", f"f_{t}", f"t_{t}", f"g_{t}", f"p_{t}"]
    return n


def lim(k):
    if k in LIM:
        return LIM[k]
    base_ = {"l": (0.02, 0.24), "f": (-200, 200), "t": (-180, 180), "g": (-45, 45), "p": (-62, 62)}
    return base_[k[0]]


def limitar(p):
    p.setdefault("a0", 0.112)
    p.setdefault("rampa_p", 0.045)
    for t in orden(p):
        p.setdefault(f"p_{t}", 0.0)
    for k in nombres(p):
        a, b = lim(k)
        p[k] = min(b, max(a, p[k]))
    return p


def a_cabo(p):
    """Diccionario con la forma de CABO_LARGO del módulo."""
    return {"px": p["px"], "py": p["py"], "prof": p["prof"], "guinada": p["yaw"], "cabeceo": p["pitch"],
            "alabeo": p["roll"], "rampa": p["rampa"], "rampa_sesgo": p["rampa_p"], "ancho": (p["a0"], 0.136),
            "grueso": (0.0155, 0.0140), **({"ensanche": tuple(p["ensanche"])} if "ensanche" in p else {}),
            "tramos": tuple((t, p[f"l_{t}"], p[f"f_{t}"], p[f"t_{t}"], p[f"g_{t}"], p[f"p_{t}"]) for t in orden(p))}


def marcos(p, m, ds=0.006):
    fr = acc.marcos_cabo(m, a_cabo(p), ds=ds, reposo=False)
    lims, a = [], 0.0
    for t in orden(p):
        lims.append((a, a + p[f"l_{t}"], t))
        a += p[f"l_{t}"]
    return fr, lims


class Proy:
    def __init__(self, cam):
        der, arr, hacia = acc.ejes_camara(cam)
        self.C = np.array(Vector(cam["objetivo"]) + hacia * cam["distancia"])
        self.d, self.a, self.h = np.array(der), np.array(arr), np.array(hacia)
        self.f = cam["focal_px"]

    def __call__(self, P):
        P = np.asarray(P) - self.C
        z = -(P @ self.h)
        return np.stack([acc.REF_W / 2 + self.f * (P @ self.d) / z, acc.REF_H / 2 - self.f * (P @ self.a) / z, z], -1)


def raster_z(tris, shape, x0, y0):
    """tris (n, 3, 3) con (x, y, z) en píxeles y profundidad: zbuffer (inf donde no hay nada)."""
    H, W = shape
    zb = np.full(shape, np.inf)
    for t in tris:
        xs, ys, zs = t[:, 0] - x0, t[:, 1] - y0, t[:, 2]
        a, b = int(max(0, math.floor(xs.min()))), int(min(W - 1, math.ceil(xs.max())))
        c, d = int(max(0, math.floor(ys.min()))), int(min(H - 1, math.ceil(ys.max())))
        if a > b or c > d:
            continue
        gx, gy = np.meshgrid(np.arange(a, b + 1) + 0.5, np.arange(c, d + 1) + 0.5)
        (x1, x2, x3), (y1, y2, y3) = xs, ys
        den = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        if abs(den) < 1e-9:
            continue
        l1 = ((y2 - y3) * (gx - x3) + (x3 - x2) * (gy - y3)) / den
        l2 = ((y3 - y1) * (gx - x3) + (x1 - x3) * (gy - y3)) / den
        l3 = 1 - l1 - l2
        dentro = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        z = l1 * zs[0] + l2 * zs[1] + l3 * zs[2]
        sub = zb[c:d + 1, a:b + 1]
        np.minimum(sub, np.where(dentro, z, np.inf), out=sub)
    return zb


def triangulos(fr, proy):
    pts = []
    for (P, T, W, N, w, g, s) in fr:
        pts.append([P + W * (w / 2) + N * (g / 2), P - W * (w / 2) + N * (g / 2), P - W * (w / 2) - N * (g / 2),
                    P + W * (w / 2) - N * (g / 2)])
    A = proy(np.array([[list(v) for v in fila] for fila in pts]).reshape(-1, 3)).reshape(len(pts), 4, 3)
    tris = []
    for i in range(len(pts) - 1):
        for k in range(4):
            k2 = (k + 1) % 4
            q = [A[i, k], A[i, k2], A[i + 1, k2], A[i + 1, k]]
            tris.append([q[0], q[1], q[2]])
            tris.append([q[0], q[2], q[3]])
    return np.array(tris), A


def borde(mk):
    b = mk & ~(np.roll(mk, 1, 0) & np.roll(mk, -1, 0) & np.roll(mk, 1, 1) & np.roll(mk, -1, 1))
    return b


class Datos:
    def __init__(self, m):
        self.m = m
        self.esc = e4.Escena(m, profundidad=False)
        ruta = os.path.join(DEV, "escena4.npz")
        d = np.load(ruta)
        self.prof, self.vuelta = d["prof"], d["vuelta"]
        self.proy = Proy(m["referencia"]["camara"])
        mk = np.load(os.path.join(DEV, "mascara_bufanda.npy"))
        x0, y0, x1, y1 = VENT
        yy, xx = np.mgrid[y0:y1, x0:x1]
        (fx0, fy0), (fx1, fy1) = FLECOS
        linea = fy0 + (xx - fx0) * (fy1 - fy0) / (fx1 - fx0)
        excl = (xx >= 455) | (yy > linea + 3)         # la misma zona «cabo» que coincidencia.json
        self.excl = excl
        self.ref = mk[y0:y1, x0:x1] & ~excl
        # hueco: el rojo pintado entre el lomo y la caída, junto al hombro
        self.zona_hueco = (xx > 320) & (xx < ZONA_HUECO_X1) & (yy > 585) & (yy < 745) & self.ref
        bd = borde(self.ref) & ~(borde(~excl) | np.roll(borde(~excl), 1, 1) | np.roll(borde(~excl), -1, 1)
                                  | np.roll(borde(~excl), 1, 0) | np.roll(borde(~excl), -1, 0))
        ys, xs = np.nonzero(bd)
        self.bref = np.stack([xs, ys], -1).astype(float)
        self.kref = KDTree(len(xs))
        for i, (x, y) in enumerate(self.bref):
            self.kref.insert((x, y, 0.0), i)
        self.kref.balance()
        self.xx, self.yy = xx, yy


def mascara(p, dat, fr=None):
    fr = fr if fr is not None else marcos(p, dat.m)[0]
    tris, A = triangulos(fr, dat.proy)
    x0, y0, x1, y1 = VENT
    zb = raster_z(tris, (y1 - y0, x1 - x0), x0, y0)
    banda = np.isfinite(zb) & (zb < dat.prof + 0.002)
    rojo = (banda | dat.vuelta) & ~dat.excl
    return rojo, banda, A


def coste(p, dat, detalle=False):
    m = dat.m
    fr, lims = marcos(p, m)
    rojo, banda, A = mascara(p, dat, fr)
    ref = dat.ref
    iou = (rojo & ref).sum() / max((rojo | ref).sum(), 1)
    E = 6.0 * (1 - iou)
    # hueco bajo el lomo: rojo pintado sin cubrir
    hueco = 1.0 - (rojo & dat.zona_hueco).sum() / max(dat.zona_hueco.sum(), 1)
    E += W_HUECO * hueco
    # chamfer entre bordes
    bm_ = borde(rojo) & ~(dat.excl | np.roll(dat.excl, 1, 1) | np.roll(dat.excl, -1, 1) | np.roll(dat.excl, 1, 0)
                         | np.roll(dat.excl, -1, 0))
    ys, xs = np.nonzero(bm_)
    if len(xs) > 10:
        d1 = np.mean([min(dat.kref.find((x, y, 0.0))[2], 40.0) for x, y in zip(xs[::3], ys[::3])])
        km = KDTree(len(xs))
        for i, (x, y) in enumerate(zip(xs, ys)):
            km.insert((x, y, 0.0), i)
        km.balance()
        d2 = np.mean([min(km.find((x, y, 0.0))[2], 40.0) for x, y in dat.bref[::3]])
    else:
        d1 = d2 = 40.0
    cham = (d1 + d2) / 2
    E += 1.0 * (cham / 8.0) ** 2
    der, arr, hacia = acc.ejes_camara(m["referencia"]["camara"])
    # final (base de los flecos)
    e1, e2 = (A[-1, 0, :2] + A[-1, 3, :2]) / 2, (A[-1, 1, :2] + A[-1, 2, :2]) / 2
    t1, t2 = np.array(FLECOS[0]), np.array(FLECOS[1])
    de = min(np.sum((e1 - t1) ** 2) + np.sum((e2 - t2) ** 2), np.sum((e1 - t2) ** 2) + np.sum((e2 - t1) ** 2))
    E += 1.0 * de / 15.0 ** 2
    por = {t: (a_, b_) for a_, b_, t in lims}
    a_l, b_l = por.get("lomo", (0, 0))
    a_p, b_p = por.get("pliegue", lims[-2][:2])
    a_c, b_c = lims[-1][:2]
    pen_caida, nc = 0.0, 0
    pen_lomo, nl = 0.0, 0
    for i, (P, T, W, N, w, g, s) in enumerate(fr):
        if s > b_p + 0.01:
            pen_caida += max(0.0, 0.65 - abs(N.dot(hacia))) ** 2
            nc += 1
        if a_l + 0.01 < s < b_l - 0.01:
            # el lomo enseña una cara que mira arriba y hacia la cámara (la de fuera, iluminada)
            nv = N if N.dot(arr) > 0 else -N
            pen_lomo += max(0.0, 0.35 - nv.dot(arr)) ** 2 + max(0.0, 0.25 - nv.dot(hacia)) ** 2
            nl += 1
    E += 6.0 * pen_caida / max(nc, 1) + 3.0 * pen_lomo / max(nl, 1)
    # dirección de la caída en la imagen: del medio del labio al medio de la base de los flecos
    i0 = min(range(len(fr)), key=lambda i: abs(fr[i][6] - a_c))
    d_ = A[-1, :, :2].mean(0) - A[i0, :, :2].mean(0)
    ang = math.degrees(math.atan2(d_[1], d_[0]))
    E += W_DIR * ((ang - ANG_CAIDA) / 15.0) ** 2
    # la raíz (y lo que hay hasta el lomo) de cara a la cámara: es la tela oscura entre el lomo y la caída
    pen_raiz, nr = 0.0, 0
    a_r, b_r = lims[0][:2]
    for (P, T, W, N, w, g, s) in fr:
        if s < b_r:
            pen_raiz += max(0.0, 0.6 - abs(N.dot(hacia))) ** 2
            nr += 1
    E += W_RAIZ * pen_raiz / max(nr, 1)
    # la tela oscura de junto al hombro acaba redonda hacia la fila 705: la raíz no cuelga más abajo
    i_r = max(i for i in range(len(fr)) if fr[i][6] <= b_r)
    bajo = float(A[:i_r + 1, :, 1].max())
    E += W_BAJO * max(0.0, bajo - 708.0) ** 2 / 10.0 ** 2
    # choque con el cuerpo real (posado y en reposo)
    pen = 0.0
    for (P, T, W, N, w, g, s) in fr[::2]:
        if s < 0.012:
            continue
        for u in (-0.5, -0.25, 0.0, 0.25, 0.5):
            q = P + W * (w * u)
            d1_, _n = dat.esc.posado.dentro(q + dat.esc.d, 0.008)
            d2_, _n = dat.esc.reposo.dentro(dat.esc.Mi @ q, 0.008)
            pen += max(0.0, d1_) ** 2 + max(0.0, d2_) ** 2
    E += 3000.0 * pen
    # la raíz sale de debajo de la vuelta, pegada al cuerpo
    P0 = fr[0][0]
    _l, _n, dist = dat.esc.posado.cercano(P0 + dat.esc.d)
    E += 2.0 * max(0.0, dist - 0.012) ** 2 / 0.01 ** 2
    # filas que se cruzan en los cantos
    cruce = 0.0
    for i in range(len(fr) - 1):
        P0_, T0, W0, N0, w0, _g, _s = fr[i]
        P1, _T, W1, _N, w1, _g1, _s1 = fr[i + 1]
        paso = (P1 - P0_).length
        for u in (-0.5, 0.5):
            av = ((P1 + W1 * (w1 * u)) - (P0_ + W0 * (w0 * u))).dot(T0)
            cruce += max(0.0, 0.35 * paso - av) ** 2 / max(paso, 1e-6) ** 2
    E += 2.0 * cruce
    if detalle:
        return E, {"iou": round(float(iou), 3), "hueco": round(float(hueco), 3), "chamfer": round(float(cham), 1),
                   "final_px": round(math.sqrt(de / 2), 1), "caida": round(pen_caida / max(nc, 1), 4),
                   "lomo": round(pen_lomo / max(nl, 1), 4), "pen": round(pen * 1e6, 2), "raiz_dist": round(dist, 4),
                   "cruce": round(cruce, 3), "ang_caida": round(ang, 1),
                   "raiz_cara": round(pen_raiz / max(nr, 1), 4), "raiz_bajo": round(bajo, 1)}
    return E


def nelder_mead(f, x0, paso, iters=1500, tol=1e-6):
    n = len(x0)
    pts = [np.array(x0, dtype=float)]
    for i in range(n):
        x = np.array(x0, dtype=float)
        x[i] += paso[i]
        pts.append(x)
    vals = [f(x) for x in pts]
    for _it in range(iters):
        orden = np.argsort(vals)
        pts = [pts[i] for i in orden]
        vals = [vals[i] for i in orden]
        if abs(vals[-1] - vals[0]) < tol:
            break
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1])
        fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1])
            fe = f(xe)
            if fe < fr:
                pts[-1], vals[-1] = xe, fe
            else:
                pts[-1], vals[-1] = xr, fr
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                for i in range(1, len(pts)):
                    pts[i] = pts[0] + 0.5 * (pts[i] - pts[0])
                    vals[i] = f(pts[i])
    i = int(np.argmin(vals))
    return pts[i], vals[i]


def ajustar(dat, ruta, iters=700, semillas=2, salida=None):
    salida = salida or ruta.replace(".json", "_aj.json")
    with open(ruta) as fh:
        p0 = limitar(json.load(fh))
    claves = nombres(p0)
    esc_ = np.array([(lim(k)[1] - lim(k)[0]) / 6 for k in claves])
    x0 = np.array([p0[k] for k in claves]) / esc_

    def f(xn):
        return coste(limitar(dict(zip(claves, (xn * esc_).tolist()), orden=orden(p0))), dat)
    mejor = (f(x0), x0)
    print("inicial", coste(limitar(dict(zip(claves, (x0 * esc_).tolist()), orden=orden(p0))), dat, True), flush=True)
    rng = np.random.default_rng(11)
    for sem in range(semillas):
        xs = mejor[1] + (rng.normal(0, 0.2, len(x0)) if sem else 0)
        for _r in range(2):
            xs, v = nelder_mead(f, xs, [0.35] * len(x0), iters=iters)
        p = limitar(dict(zip(claves, (xs * esc_).tolist()), orden=orden(p0)))
        print("semilla", sem, round(v, 4), coste(p, dat, True)[1], flush=True)
        if v < mejor[0]:
            mejor = (v, xs)
            with open(salida, "w") as fh:
                json.dump(p, fh, indent=1)
    p = limitar(dict(zip(claves, (mejor[1] * esc_).tolist()), orden=orden(p0)))
    with open(salida, "w") as fh:
        json.dump(p, fh, indent=1)
    print("mejor", round(mejor[0], 4), coste(p, dat, True)[1], flush=True)
    return p


def ver_mascara(p, dat, salida):
    rojo, banda, A = mascara(p, dat)
    ref = dat.ref
    img = np.zeros(ref.shape + (3,), dtype=np.float32)
    img[ref & rojo] = (0.8, 0.8, 0.8)
    img[ref & ~rojo] = (1.0, 0.2, 0.2)      # pintado sin cubrir
    img[rojo & ~ref] = (0.2, 0.6, 1.0)      # sobra
    img[dat.excl] *= 0.4
    img[dat.excl & (rojo | banda)] = (0.3, 0.3, 0.6)
    base._guardar(np.repeat(np.repeat(img, 2, 0), 2, 1), salida)


if __name__ == "__main__":
    args = base.argumentos()
    if os.environ.get("ZONA_HUECO_X1"):
        ZONA_HUECO_X1 = float(os.environ["ZONA_HUECO_X1"])
    m = acc.cargar_medidas()
    dat = Datos(m)
    if args[0] == "ajustar":
        if len(args) > 4:
            W_DIR = float(args[4])
        if len(args) > 5:
            W_HUECO = float(args[5])
        if len(args) > 6:
            W_RAIZ = float(args[6])
        if len(args) > 7:
            W_BAJO = float(args[7])
        ajustar(dat, args[1], int(args[2]) if len(args) > 2 else 700, int(args[3]) if len(args) > 3 else 2)
    else:
        with open(args[1]) as fh:
            p = limitar(json.load(fh))
        print(coste(p, dat, True))
        ver_mascara(p, dat, os.path.abspath(args[1]).replace(".json", "_mascara.jpg"))
