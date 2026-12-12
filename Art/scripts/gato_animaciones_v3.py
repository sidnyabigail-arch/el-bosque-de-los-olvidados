"""Animaciones del gato protagonista sobre el modelo de Tripo (los 21 clips del juego), por código.

Uso (sin interfaz; `env -u` evita que Blender se cuelgue al renderizar en esta máquina):
    env -u WAYLAND_DISPLAY -u DISPLAY ~/blender/blender --background Art/Personajes/gato/gato_tripo_v1.blend \
        --python Art/scripts/gato_animaciones_v3.py -- <salida.blend> <salida.fbx> [carpeta_hojas] [todo|clips|hojas]

- Sin carpeta: crea las acciones, guarda el `.blend` nuevo, exporta el FBX (malla, esqueleto y clips), lo reimporta para
  ver qué trae y pasa las comprobaciones (pies, bucles, atravesar y estirones), que escribe en `<salida.fbx>.json`.
- Con carpeta: además, una hoja de fotogramas por clip (`<carpeta>/<Clip>.jpg`). `hojas` solo rehace las hojas (lee
  los clips de `<salida.blend>`); `clips` no pasa comprobaciones.
- `GATO_ANIM_SOLO="Caminar,Correr"` limita clips, comprobaciones y hojas a esos (para iterar).
- Las fotos sueltas de las hojas van a `<carpeta_hojas>/_fotos`, o a `$GATO_ANIM_CACHE/_fotos` si se da (mejor fuera
  del repo). Para comparar con el gato antiguo, antes se sacan sus fotogramas con las mismas cámaras a `<cache>/_antiguo`:
    env -u WAYLAND_DISPLAY -u DISPLAY ~/blender/blender --background Art/Gato/gato_animaciones.blend \
        --python Art/scripts/gato_animaciones_v3.py -- --antiguo <cache>/_antiguo

No modifica el `.blend` de entrada. Todo lo que depende de medidas sale de la armadura y de la malla que se abren
(largos de pierna y brazo, articulaciones, plantas, radios para colisiones, eje de los dedos, holgura del bolso): con
otro `gato_tripo_vN.blend` del mismo esqueleto se vuelve a pasar sin tocar nada.

Clips: la función `clips()` (al final) es la tabla. Añadir un clip es añadir una entrada
`Clip(nombre, dibujos, bucle, claves, marcas=..., contacto=..., velocidad=...)`. Los ocho de siempre (Reposo, Usar,
Alcanzar, Resonar, Empujar, Subir, Dormir, Despertar) conservan nombre, duración, bucle y tiempos clave de
`gato_animaciones.py`; los de combate y locomoción (Ataque, Ataque2, Ataque3, Esquiva, EsquivaAtras, Impacto, Derrota,
Giro, Frenada, ArranqueCarrera, Caminar, Correr) siguen la tabla `Clips` de `ElBosque/.../Combat/CatMoves.cs`: dibujos
a 30 por segundo, dibujo de contacto exacto, bucle. «N dibujos» = acción de 0 a N (dura N/30 s).
Caminar y Correr reproducen su cadencia de autor a stick completo. El informe distingue el recorrido de los pies
del avance del personaje y mide el deslizamiento durante el apoyo.

Convenio de las poses (el de `gato_animaciones.py`, giros en grados sobre los ejes del armature, a 30 f/s):
  X (+) inclina hacia delante lo que apunta arriba (columna, cabeza, orejas) y lleva atrás lo que cuelga.
  Y (+) ladea hacia la izquierda del gato.   Z (+) gira hacia la izquierda del gato.
  "loc": desplaza la cadera (x a su izquierda, y hacia atrás, z arriba), en metros.
Lo nuevo:
  - `tronco(x, y, z)` reparte la flexión entre Spine (60 %) y Spine1 (40 %).
  - "Head" es el giro total de la cabeza: se reparte solo entre Neck (40 %) y Head (60 %) y se limita a 30° por eje
    (la cabeza está cosida a la bufanda: MEDIDAS.md).
  - Brazos por cinemática inversa: `mano(abre, adelante, ext, codo, flex, giro, dedos)` = dónde queda la muñeca respecto
    al hombro, en el marco del pecho: `abre` separa el brazo del costado (grados desde la vertical), `adelante` lo sube
    por delante (0 colgando, 90 horizontal, 180 arriba), `ext` = distancia hombro–muñeca / largo del brazo (1 = recto),
    `codo` gira el plano del codo, `flex` dobla la muñeca hacia la palma, `giro` la gira sobre el antebrazo y `dedos`
    cierra la manopla (0 = como en el modelo, 20 relajada, 60 puño, −10 abierta). El codo dobla siempre sobre su
    bisagra (lo que el Humanoid de Unity sabe reproducir).
  - Piernas por cinemática inversa (salvo en los clips con `piernas="fk"`): `pie(bx, by, bz, pitch, yaw)` = dónde
    queda la bola del pie (el apoyo de los dedos) respecto a su sitio en reposo, en el suelo; `pitch` levanta el talón
    sobre la bola. Sin nada, los pies se quedan plantados y la cadera puede subir y bajar. La cadera nunca sube más de
    lo que dejan las piernas (si no, el pie flotaría).
  - Movimiento secundario simulado (`Cadena`): cola (5 huesos), cabo de la bufanda (4), campanita, bolso y orejas. Cada
    cadena es una cadena de partículas con gravedad, rozamiento con el aire (la velocidad del gato en el juego: el cabo
    vuela hacia atrás al correr), muelles hacia la pose pedida, choques con cápsulas del cuerpo y límites de giro. En
    los bucles se simulan varios ciclos y se cierra el último; en los de un disparo se acaba en la pose de partida.
"""

import json
import math
import os
import subprocess
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

FPS = 30
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SOLO = [s.strip() for s in os.environ.get("GATO_ANIM_SOLO", "").split(",") if s.strip()]
# Fotos sueltas de las hojas (y las del gato antiguo, en `<cache>/_antiguo`): fuera del repo si se indica.
CACHE = os.environ.get("GATO_ANIM_CACHE", "")
EJES = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}
ARRIBA = Vector((0, 0, 1))


def log(*a):
    print("[anim]", *a, flush=True)


# ---------------------------------------------------------------- utilidades de giros


def giro_ejes(g):
    """Giros {X, Y, Z} en grados sobre los ejes del armature, en orden Z, Y, X (convenio de gato_animaciones.py)."""
    q = Quaternion()
    for eje in ("Z", "Y", "X"):
        a = g.get(eje, 0.0)
        if a:
            q = Quaternion(EJES[eje], math.radians(a)) @ q
    return q


def marco(a, b):
    """Base ortonormal (columnas a, b', a × b') con a primero."""
    a = a.normalized()
    b = (b - a * a.dot(b)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


def girar_hacia(u, v, t):
    """Vector entre u y v (unitarios), a la fracción t del ángulo."""
    return Quaternion().slerp(u.rotation_difference(v), t) @ u


def suave(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- esqueleto (reposo y cinemática directa propia)


class Esqueleto:
    """Datos de reposo de la armadura y FK en el espacio del armature (la fórmula de Blender: pose = padre · (reposo_padre⁻¹
    · reposo) · base). Así las poses, la cinemática inversa y las cadenas se calculan sin evaluar la escena."""

    def __init__(self, rig):
        self.rig = rig
        huesos = rig.data.bones
        self.orden = []

        def visitar(b):
            self.orden.append(b.name)
            for c in b.children:
                visitar(c)

        for b in huesos:
            if b.parent is None:
                visitar(b)
        self.reposo = {b.name: b.matrix_local.copy() for b in huesos}
        self.rq = {n: m.to_quaternion() for n, m in self.reposo.items()}
        self.padre = {b.name: (b.parent.name if b.parent else None) for b in huesos}
        self.rel = {n: (self.reposo[p].inverted() @ self.reposo[n] if p else self.reposo[n].copy()) for n, p in self.padre.items()}
        self.largo = {b.name: b.length for b in huesos}
        self.cabeza0 = {b.name: b.head_local.copy() for b in huesos}
        self.cola0 = {b.name: b.tail_local.copy() for b in huesos}

    def tiene(self, *n):
        return all(x in self.reposo for x in n)

    def fk(self, rot, loc=None):
        loc = loc or {}
        M = {}
        for n in self.orden:
            base = rot.get(n, Quaternion()).to_matrix().to_4x4()
            if n in loc:
                base = Matrix.Translation(loc[n]) @ base
            p = self.padre[n]
            M[n] = (M[p] @ self.rel[n] if p else self.rel[n]) @ base
        return M

    def local(self, M, n, R):
        """Giro local (cuaternión) que deja el hueso `n` con la orientación R (3×3 del armature), dado el padre posado."""
        p = self.padre[n]
        base = (M[p] @ self.rel[n]) if p else self.rel[n]
        return (base.to_3x3().inverted() @ R).to_quaternion()

    def conj(self, n, q_mundo):
        """Giro alrededor de ejes del armature expresado como giro local (en reposo; viaja con el padre)."""
        return self.rq[n].inverted() @ q_mundo @ self.rq[n]

    def dir0(self, n):
        return (self.cola0[n] - self.cabeza0[n]).normalized()


# ---------------------------------------------------------------- medidas leídas del modelo


class Cuerpo:
    """Malla en reposo, pesos, piezas y las medidas que necesitan los clips y las comprobaciones."""

    def __init__(self, esq, malla):
        self.esq = esq
        self.malla = malla
        m = esq.rig.matrix_world.inverted() @ malla.matrix_world
        datos = malla.data
        n = len(datos.vertices)
        co = np.empty(n * 3)
        datos.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        A = np.array(m)
        self.V = co @ A[:3, :3].T + A[:3, 3]
        self.nombres = list(esq.orden)
        idx = {nm: i for i, nm in enumerate(self.nombres)}
        gi = {g.index: idx.get(g.name) for g in malla.vertex_groups}
        W = np.zeros((n, len(self.nombres)))
        for v in datos.vertices:
            for g in v.groups:
                j = gi.get(g.group)
                if j is not None:
                    W[v.index, j] += g.weight
        s = W.sum(1, keepdims=True)
        self.W = np.where(s > 0, W / np.maximum(s, 1e-12), 0.0)
        self.dom = np.array(self.nombres)[np.argmax(self.W, axis=1)]
        if "pieza" in datos.attributes:
            p = np.zeros(n, dtype=np.int64)
            datos.attributes["pieza"].data.foreach_get("value", p)
        else:
            p = np.zeros(n, dtype=np.int64)
        self.pieza = p
        datos.calc_loop_triangles()
        t = np.empty(len(datos.loop_triangles) * 3, dtype=np.int64)
        datos.loop_triangles.foreach_get("vertices", t)
        self.tris = t.reshape(-1, 3)
        e = np.empty(len(datos.edges) * 2, dtype=np.int64)
        datos.edges.foreach_get("vertices", e)
        self.aristas = e.reshape(-1, 2)
        self.largo0 = np.linalg.norm(self.V[self.aristas[:, 0]] - self.V[self.aristas[:, 1]], axis=1)
        self.reposo_inv = np.array([np.array(esq.reposo[nm].inverted()) for nm in self.nombres])
        self._partes()
        self._medir()

    # -- piezas
    def _partes(self):
        d, pz = self.dom, self.pieza
        pelo = pz == 0

        def de(*hs):
            return np.isin(d, [h for h in hs if h in self.esq.reposo])

        P = {
            "cabeza": pelo & de("Head", "Oreja.L", "Oreja.R"),
            "tronco": (pelo | (pz == 5)) & de("Hips", "Spine", "Spine1", "Neck"),
            "cola": pelo & np.char.startswith(d.astype(str), "Tail"),
            "vuelta": pz == 1, "cabo": pz == 2, "campanita": pz == 3, "bolso": pz == 4,
        }
        for L, lado in (("L", "Left"), ("R", "Right")):
            P[f"brazo.{L}"] = pelo & de(f"{lado}Arm", f"{lado}ForeArm", f"{lado}Hand", f"Dedos.{L}")
            P[f"mano.{L}"] = pelo & de(f"{lado}Hand", f"Dedos.{L}")
            P[f"pierna.{L}"] = pelo & de(f"{lado}UpLeg", f"{lado}Leg", f"{lado}Foot", f"{lado}ToeBase")
            P[f"muslo.{L}"] = pelo & de(f"{lado}UpLeg")
            planta = pelo & de(f"{lado}Foot", f"{lado}ToeBase")
            zmin = self.V[planta, 2].min()
            P[f"planta.{L}"] = planta & (self.V[:, 2] < zmin + 0.008)
        self.P = P

    def zona(self, i):
        nombres = {1: "vuelta de la bufanda", 2: "cabo", 3: "campanita", 4: "bolso", 5: "correa"}
        return nombres.get(int(self.pieza[i]), str(self.dom[i]))

    # -- medidas
    def _medir(self):
        e = self.esq
        self.suelo0 = float(self.V[:, 2].min())
        self.pierna = {}
        for L, lado in (("L", "Left"), ("R", "Right")):
            up, leg, foot, toe = (f"{lado}{x}" for x in ("UpLeg", "Leg", "Foot", "ToeBase"))
            H, K, A, B = e.cabeza0[up], e.cabeza0[leg], e.cabeza0[foot], e.cabeza0[toe]
            self.pierna[L] = dict(up=up, leg=leg, foot=foot, toe=toe, L1=(K - H).length, L2=(A - K).length,
                                  cadera=H.copy(), tobillo=A.copy(), bola=B.copy(),
                                  zplanta=float(self.V[self.P[f"planta.{L}"], 2].min()))
        self.brazo = {}
        for L, lado, s in (("L", "Left", 1), ("R", "Right", -1)):
            arm, fore, hand = f"{lado}Arm", f"{lado}ForeArm", f"{lado}Hand"
            S, E, Wr = e.cabeza0[arm], e.cabeza0[fore], e.cabeza0[hand]
            a0, f0 = (E - S).normalized(), (Wr - E).normalized()
            k0 = a0.cross(f0).normalized()
            u0 = (Wr - S).normalized()
            p0 = (E - S) - u0 * (E - S).dot(u0)
            # Palma: el eje más fino de la manopla; mira hacia la línea media del cuerpo.
            mano = self.V[self.P[f"mano.{L}"]]
            c = mano.mean(0)
            _, _, vt = np.linalg.svd(mano - c, full_matrices=False)
            n = Vector(vt[2])
            if n.x * s > 0:
                n = -n
            dedos = f"Dedos.{L}"
            dd = e.dir0(dedos) if dedos in e.reposo else e.dir0(hand)
            self.brazo[L] = dict(arm=arm, fore=fore, hand=hand, dedos=dedos if dedos in e.reposo else None, s=s,
                                 L1=(E - S).length, L2=(Wr - E).length, a0=a0, f0=f0, k0=k0, u0=u0,
                                 p0=p0.normalized(), palma=n,
                                 eje_dedos=dd.cross(n).normalized(), eje_mano=e.dir0(hand).cross(n).normalized(),
                                 eje_antebrazo=f0)
            # Muñeca en reposo en los términos de `mano`: abre, adelante, ext.
            v = Wr - S
            ext = v.length / ((E - S).length + (Wr - E).length)
            dv = v.normalized()
            abre = math.degrees(math.asin(max(-1, min(1, dv.x * s))))
            ca = max(1e-6, math.cos(math.radians(abre)))
            adelante = math.degrees(math.atan2(-dv.y / ca, -dv.z / ca))
            self.brazo[L]["reposo"] = dict(abre=abre, adelante=adelante, ext=ext)
        # Radios de cápsula por hueso (mediana de la distancia de sus vértices de pelo al eje del hueso).
        self.radio, self.radio_ext = {}, {}
        for nm in self.nombres:
            sel = (self.dom == nm) & (self.pieza == 0)
            if nm == "Bolso":
                sel = self.pieza == 4
            if sel.sum() < 8:
                continue
            a, b = np.array(e.cabeza0[nm]), np.array(e.cola0[nm])
            ab = b - a
            t = np.clip(((self.V[sel] - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
            d = np.linalg.norm(self.V[sel] - (a + t[:, None] * ab), axis=1)
            self.radio[nm] = float(np.percentile(d, 55))
            self.radio_ext[nm] = float(np.percentile(d, 90))
        cab = self.V[self.P["cabeza"] & (self.dom == "Head")]
        self.cabeza_c = Vector(cab.mean(0))
        self.cabeza_r = float(np.percentile(np.linalg.norm(cab - cab.mean(0), axis=1), 50))
        # Campanita: cuánto de la vuelta que la rodea va con la cabeza y cuánto con el cuello.
        if e.tiene("Campanita"):
            cerca = (self.pieza == 1) & (np.linalg.norm(self.V - np.array(e.cabeza0["Campanita"]), axis=1) < 0.05)
            iH, iN = self.nombres.index("Head"), self.nombres.index("Neck")
            wh, wn = self.W[cerca, iH].sum(), self.W[cerca, iN].sum()
            self.campanita_cabeza = float(wh / max(wh + wn, 1e-9))
        else:
            self.campanita_cabeza = 0.0

    def deformar(self, M, V=None):
        """Piel lineal (lo que hace el modificador Armature) con las matrices posadas M."""
        V = self.V if V is None else V
        S = np.array([np.array(M[nm]) for nm in self.nombres]) @ self.reposo_inv
        T = np.einsum("bij,vj->vbi", S[:, :3, :3], V) + S[:, :3, 3][None]
        return np.einsum("vb,vbi->vi", self.W, T)


# ---------------------------------------------------------------- lenguaje de poses


def espejo(pose):
    """La misma pose con izquierda y derecha cambiadas (también manos y pies)."""
    out = {}
    for h, v in pose.items():
        if h == "loc":
            out[h] = (-v[0], v[1], v[2])
            continue
        o = h.replace("Left", "#").replace("Right", "Left").replace("#", "Right")
        o = o.replace(".L", "#").replace(".R", ".L").replace("#", ".R")
        if h.startswith("mano.") or h.startswith("pie."):
            v = dict(v)
            if "bx" in v:
                v["bx"] = -v["bx"]
            if "yaw" in v:
                v["yaw"] = -v["yaw"]
            out[o] = v
        else:
            out[o] = {eje: (g if eje == "X" else -g) for eje, g in v.items()}
    return out


def ambos(pose):
    out = dict(pose)
    out.update(espejo({h: v for h, v in pose.items() if "Left" in h or h.endswith(".L")}))
    return out


def tronco(x=0.0, y=0.0, z=0.0, reparto=0.6):
    return {"Spine": {"X": x * reparto, "Y": y * reparto, "Z": z * reparto},
            "Spine1": {"X": x * (1 - reparto), "Y": y * (1 - reparto), "Z": z * (1 - reparto)}}


def cabeza(x=0.0, y=0.0, z=0.0):
    return {"Head": {"X": x, "Y": y, "Z": z}}


def orejas(x=0.0, fuera=0.0, giro=0.0, lado=None):
    """Orejas: x (+) adelante, (−) atrás; `fuera` las abre hacia los lados (agachadas); `giro` las vuelve hacia fuera."""
    o = {"Oreja.L": {"X": x, "Y": -fuera, "Z": giro}, "Oreja.R": {"X": x, "Y": fuera, "Z": -giro}}
    if lado:
        return {k: v for k, v in o.items() if k.endswith(lado)}
    return o


def mano(lado="L", **p):
    return {f"mano.{lado}": p}


def manos(**p):
    return {"mano.L": dict(p), "mano.R": dict(p)}


def pie(lado="L", **p):
    return {f"pie.{lado}": p}


def cola(*giros):
    """Giros de Tail1… (tuplas X, Y, Z)."""
    return {f"Tail{i + 1}": {"X": g[0], "Y": g[1], "Z": g[2]} for i, g in enumerate(giros)}


PARAM_MANO = ("abre", "adelante", "ext", "codo", "flex", "giro", "dedos")
PARAM_PIE = ("bx", "by", "bz", "pitch", "yaw")


class Curva:
    """Interpolación cúbica con tangentes «auto con tope» (como Blender): las claves extremas se aplanan. En los bucles
    las tangentes dan la vuelta, así el ciclo cierra sin escalón de velocidad."""

    def __init__(self, claves, largo, bucle):
        self.k = sorted(claves.items())
        self.largo, self.bucle = largo, bucle
        ts = [t for t, _ in self.k]
        vs = [v for _, v in self.k]
        self.const = None
        if bucle:
            # Claves de 0 a largo−1 (la del largo es la del 0); las vecinas dan la vuelta.
            pares = [(t, v) for t, v in self.k if t < largo]
            ts = [t for t, _ in pares]
            vs = [v for _, v in pares]
            if len(ts) == 1:
                self.const = vs[0]
            sig_t = [ts[1] + largo] if len(ts) > 1 else [ts[0] + 2 * largo]
            sig_v = [vs[1]] if len(vs) > 1 else [vs[0]]
            self.ts = [ts[-1] - largo] + ts + [ts[0] + largo] + sig_t
            self.vs = [vs[-1]] + vs + [vs[0]] + sig_v
        else:
            self.ts, self.vs = ts, vs
        n = len(self.ts)
        self.m = [0.0] * n
        for i in range(n):
            if 0 < i < n - 1:
                a, b, c = self.vs[i - 1], self.vs[i], self.vs[i + 1]
                if (b - a) * (c - b) <= 0:
                    self.m[i] = 0.0
                else:
                    self.m[i] = (c - a) / (self.ts[i + 1] - self.ts[i - 1])
                    # Tope: que no se pase de las claves vecinas.
                    lim = 3 * min(abs(b - a) / (self.ts[i] - self.ts[i - 1]), abs(c - b) / (self.ts[i + 1] - self.ts[i]))
                    self.m[i] = max(-lim, min(lim, self.m[i]))

    def __call__(self, t):
        if self.const is not None:
            return self.const
        if self.bucle:
            t = t % self.largo
        ts, vs, m = self.ts, self.vs, self.m
        if t <= ts[0]:
            return vs[0]
        if t >= ts[-1]:
            return vs[-1]
        i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
        h = ts[i + 1] - ts[i]
        s = (t - ts[i]) / h
        h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
        return h00 * vs[i] + h10 * h * m[i] + h01 * vs[i + 1] + h11 * h * m[i + 1]


# ---------------------------------------------------------------- clips


class Clip:
    """Una entrada de la tabla. `claves` = {fotograma: pose}; `marcas` = {nombre: fotograma} (momentos clave que usa el
    juego, salen en las hojas y como marcadores de la acción); `velocidad` = m/s del gato en el juego mientras suena
    (empuja el aire contra el cabo y la cola) o función del tiempo en s; `piernas` = "ik" (pies plantados salvo que una
    clave los mueva) o "fk" (giros, como el guion antiguo); `pasos` = parámetros del ciclo de pasos (locomoción);
    `post` = ajuste de cadera por fotograma (voltereta, ovillo); `apoyo` = clips donde los pies deben pisar."""

    def __init__(self, nombre, largo, bucle, claves, marcas=None, velocidad=0.0, piernas="ik", pasos=None, post=None,
                 cadenas=None, apoyo=False, nota="", contacto=None, giro_raiz=None, canal_extra=None):
        self.nombre, self.largo, self.bucle, self.claves = nombre, largo, bucle, claves
        self.marcas = marcas or {}
        self.velocidad = velocidad
        self.piernas = piernas
        self.pasos = pasos
        self.post = post
        self.cadenas = cadenas or {}
        self.apoyo = apoyo
        self.nota = nota
        self.contacto = contacto          # dibujo de contacto que pide CatMoves.cs (o None)
        self.giro_raiz = giro_raiz        # t (s) → grados que el código gira la raíz (Giro); las cadenas lo notan
        self.canal_extra = canal_extra    # f → canales que pisan las claves (pie de pivote del Giro)

    def vel(self, t):
        """Velocidad del gato en el juego (vector en el marco del gato al empezar, m/s)."""
        v = self.velocidad(t) if callable(self.velocidad) else self.velocidad
        return v if isinstance(v, Vector) else Vector((0, -v, 0))


class Animador:
    def __init__(self, esq, cuerpo):
        self.e = esq
        self.c = cuerpo
        e = esq
        self.cola = [n for n in ("Tail1", "Tail2", "Tail3", "Tail4", "Tail5") if n in e.reposo]
        self.cabo = [n for n in ("Bufanda1", "Bufanda2", "Bufanda3", "Bufanda4") if n in e.reposo]
        # Brazos colgando: el izquierdo cerca del costado y el derecho por fuera del bolso (medido sobre la malla).
        self.cinta = {}
        self.avisos = set()
        # En reposo las piernas están casi rectas: la cadera baja lo justo para que las rodillas queden algo flojas
        # (97,5 % del largo) y la cinemática inversa no vaya siempre contra el tope.
        M0 = esq.fk({})
        self.baja = min(0.0, min(self.alto_max_cadera(L, {}, M0, 0.975) for L in ("L", "R")))
        log(f"cadera base: {self.baja * 1000:.1f} mm")
        self.brazo_reposo = {L: self._abre_minimo(L) for L in ("L", "R")}
        log("brazos colgando:", {L: {k: round(v, 1) for k, v in b.items()} for L, b in self.brazo_reposo.items()})

    # -- brazos
    def defecto_mano(self, L):
        d = dict(self.brazo_reposo[L])
        d.setdefault("codo", 0.0)
        d.setdefault("flex", 0.0)
        d.setdefault("giro", 0.0)
        d.setdefault("dedos", DEDOS_RELAJADOS)
        return d

    def muneca(self, L, p, M):
        """Posición de la muñeca (armature) y polo del codo para los parámetros `p` de `mano` con el cuerpo posado M."""
        b = self.c.brazo[L]
        s = b["s"]
        th, ph = math.radians(p["abre"]), math.radians(p["adelante"])
        d = Vector((s * math.sin(th), -math.cos(th) * math.sin(ph), -math.cos(th) * math.cos(ph)))
        R = (M["Spine1"].to_3x3() @ self.e.reposo["Spine1"].to_3x3().inverted())
        S = (M[self.e.padre[b["arm"]]] @ self.e.rel[b["arm"]]).translation
        u = R @ d
        Wr = S + u * (p["ext"] * (b["L1"] + b["L2"]))
        # Polo: el del reposo, llevado con la dirección del brazo, y girado `codo` grados sobre ella.
        pol = R @ (b["u0"].rotation_difference(d) @ b["p0"])
        pol = Quaternion(u, math.radians(p["codo"] * s)) @ pol
        return S, Wr, pol

    def ik_brazo(self, L, p, M, rot):
        b = self.c.brazo[L]
        e = self.e
        S, Wr, pol = self.muneca(L, p, M)
        L1, L2 = b["L1"], b["L2"]
        v = Wr - S
        d = min(max(v.length, abs(L1 - L2) + 1e-4), (L1 + L2) * 0.9995)
        u = v.normalized()
        pp = (pol - u * pol.dot(u))
        if pp.length < 1e-6:
            pp = u.orthogonal()
        pp.normalize()
        ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
        sa = math.sqrt(max(0.0, 1 - ca * ca))
        E = S + (u * ca + pp * sa) * L1
        a = (E - S).normalized()
        f = (S + u * d - E).normalized()
        k = a.cross(f)
        k = k.normalized() if k.length > 1e-4 else pp.cross(u).normalized()
        Ra = marco(a, k) @ marco(b["a0"], b["k0"]).transposed() @ e.reposo[b["arm"]].to_3x3()
        rot[b["arm"]] = e.local(M, b["arm"], Ra)
        M2 = e.fk(rot)
        Rf = marco(f, k) @ marco(b["f0"], b["k0"]).transposed() @ e.reposo[b["fore"]].to_3x3()
        rot[b["fore"]] = e.local(M2, b["fore"], Rf)
        qm = Quaternion(b["eje_mano"], math.radians(p["flex"])) @ Quaternion(b["eje_antebrazo"], math.radians(p["giro"]))
        rot[b["hand"]] = e.conj(b["hand"], qm)
        if b["dedos"]:
            rot[b["dedos"]] = e.conj(b["dedos"], Quaternion(b["eje_dedos"], math.radians(p["dedos"])))

    def _abre_minimo(self, L):
        """El ángulo más cerrado (≥ 22°) al que cuelga el brazo sin tocar el bolso ni el costado (8 mm de holgura)."""
        b = self.c.brazo[L]
        r = b["reposo"]
        obst = self.c.P["bolso"] | self.c.P["tronco"] | self.c.P["pierna.L"] | self.c.P["pierna.R"]
        pts = self.c.V[obst]
        bvh = BVHTree.FromPolygons([tuple(v) for v in self.c.V], [tuple(t) for t in self.c.tris
                                                                   if obst[t[0]] and obst[t[1]] and obst[t[2]]])
        sel = self.c.P[f"mano.{L}"] | (self.c.P[f"brazo.{L}"] & (self.c.dom == b["fore"]))
        rot0 = {}
        for ab in range(22, int(r["abre"]) + 1, 2):
            p = dict(abre=float(ab), adelante=min(r["adelante"], 14.0), ext=r["ext"], codo=0.0, flex=0.0, giro=0.0,
                     dedos=DEDOS_RELAJADOS)
            rot = dict(rot0)
            self.ik_brazo(L, p, self.e.fk(rot), rot)
            V = self.c.deformar(self.e.fk(rot))
            hol = min(bvh.find_nearest(Vector(v))[3] for v in V[sel][::3])
            if hol > 0.008:
                return dict(abre=float(ab), adelante=min(r["adelante"], 14.0), ext=r["ext"])
        return dict(abre=r["abre"], adelante=r["adelante"], ext=r["ext"])

    # -- piernas
    def ik_pierna(self, L, p, M, rot, polo=None):
        """Pie con la bola en su sitio de reposo + (bx, by, bz), talón levantado `pitch` sobre la bola y girado `yaw`."""
        g = self.c.pierna[L]
        e = self.e
        s = 1 if L == "L" else -1
        yaw = Quaternion(ARRIBA, math.radians(p.get("yaw", 0.0)))
        lat = yaw @ Vector((1, 0, 0))
        pit = Quaternion(lat, math.radians(p.get("pitch", 0.0)))
        B = g["bola"] + Vector((p.get("bx", 0.0), p.get("by", 0.0), p.get("bz", 0.0)))
        # La bola gira con el pie alrededor de sí misma: el tobillo sale de girar su brazo de palanca.
        A = B + (pit @ yaw) @ (g["tobillo"] - g["bola"])
        H = (M["Hips"] @ e.rel[g["up"]]).translation
        L1, L2 = g["L1"], g["L2"]
        v = A - H
        d = min(max(v.length, abs(L1 - L2) + 1e-4), (L1 + L2) * 0.9995)
        u = v.normalized()
        hips_r = M["Hips"].to_3x3() @ e.reposo["Hips"].to_3x3().inverted()
        pol = polo if polo is not None else hips_r @ (yaw @ Vector((s * 0.12, -1, 0)).normalized())
        pp = pol - u * pol.dot(u)
        pp = pp.normalized() if pp.length > 1e-6 else u.orthogonal().normalized()
        ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
        sa = math.sqrt(max(0.0, 1 - ca * ca))
        K = H + (u * ca + pp * sa) * L1
        t = (K - H).normalized()
        sh = (H + u * d - K).normalized()
        k = pp.cross(u).normalized()
        t0, s0 = e.dir0(g["up"]), e.dir0(g["leg"])
        x0 = Vector((1, 0, 0))
        Rt = marco(t, k) @ marco(t0, x0).transposed() @ e.reposo[g["up"]].to_3x3()
        rot[g["up"]] = e.local(M, g["up"], Rt)
        M2 = e.fk(rot)
        Rs = marco(sh, k) @ marco(s0, x0).transposed() @ e.reposo[g["leg"]].to_3x3()
        rot[g["leg"]] = e.local(M2, g["leg"], Rs)
        M3 = e.fk(rot)
        Rp = (pit @ yaw).to_matrix() @ e.reposo[g["foot"]].to_3x3()
        rot[g["foot"]] = e.local(M3, g["foot"], Rp)
        M4 = e.fk(rot)
        rot[g["toe"]] = e.local(M4, g["toe"], yaw.to_matrix() @ e.reposo[g["toe"]].to_3x3())
        return (A - H).length - (L1 + L2) * 0.9995

    def alto_max_cadera(self, L, p, M, tope=0.985):
        """Altura máxima de la cadera (loc z) con la que la pierna aún llega al pie."""
        g = self.c.pierna[L]
        yaw = Quaternion(ARRIBA, math.radians(p.get("yaw", 0.0)))
        pit = Quaternion(yaw @ Vector((1, 0, 0)), math.radians(p.get("pitch", 0.0)))
        B = g["bola"] + Vector((p.get("bx", 0.0), p.get("by", 0.0), p.get("bz", 0.0)))
        A = B + (pit @ yaw) @ (g["tobillo"] - g["bola"])
        H = (M["Hips"] @ self.e.rel[g["up"]]).translation
        r = (g["L1"] + g["L2"]) * tope
        dxy = math.hypot(A.x - H.x, A.y - H.y)
        if dxy >= r:
            return None
        return A.z + math.sqrt(r * r - dxy * dxy) - H.z

    # -- un clip entero
    def canales(self, clip):
        """Pasa las claves a curvas escalares por canal."""
        largo, bucle = clip.largo, clip.bucle
        ch = {}

        def poner(k, f, v):
            ch.setdefault(k, {})[f] = v

        claves = {f: dict(p) for f, p in clip.claves.items()}
        for f, pose in claves.items():
            for h, v in pose.items():
                if h == "loc":
                    for i in range(3):
                        poner(("loc", i), f, float(v[i]))
                elif h.startswith("mano."):
                    L = h[-1]
                    full = self.defecto_mano(L)
                    full.update(v)
                    for k in PARAM_MANO:
                        poner(("mano", L, k), f, float(full[k]))
                elif h.startswith("pie."):
                    L = h[-1]
                    for k in PARAM_PIE:
                        poner(("pie", L, k), f, float(v.get(k, 0.0)))
                else:
                    for eje in "XYZ":
                        poner(("rot", h, eje), f, float(v.get(eje, 0.0)))
        curvas = {}
        for k, c in ch.items():
            c = dict(c)
            if k[0] == "mano":
                defecto = float(self.defecto_mano(k[1])[k[2]])
            else:
                defecto = 0.0
            if 0 not in c:
                c[0] = defecto
            if largo not in c:
                c[largo] = c[0] if bucle else defecto
            curvas[k] = Curva(c, largo, bucle)
        return curvas

    def pose_en(self, clip, curvas, f, pasos, extra_z=0.0):
        """Giros locales del cuerpo (sin cadenas) en el fotograma f (puede ser fraccionario)."""
        e = self.e
        val = {k: c(f) for k, c in curvas.items()}
        for fuente in (pasos, clip.canal_extra):
            if fuente is not None:
                for k, v in fuente(f).items():
                    val[k] = v
        giros = {}
        for (tipo, *r), v in val.items():
            if tipo == "rot":
                giros.setdefault(r[0], {})[r[1]] = v
        # Cabeza repartida entre cuello (40 %) y cabeza (60 %), con tope.
        if "Head" in giros and not any(k[0] == "rot" and k[1] == "Neck" for k in curvas):
            h = giros.pop("Head")
            for eje in "XYZ":
                tot = h.get(eje, 0.0)
                if abs(tot) > TOPE_CABEZA + 1e-6:
                    self.avisos.add(f"{clip.nombre}: cabeza {eje} {tot:.0f}° > {TOPE_CABEZA}°, recortada")
                    tot = max(-TOPE_CABEZA, min(TOPE_CABEZA, tot))
                h[eje] = tot
            giros["Neck"] = {eje: h.get(eje, 0.0) * 0.4 for eje in "XYZ"}
            giros["Head"] = {eje: h.get(eje, 0.0) * 0.6 for eje in "XYZ"}
        rot = {}
        for n, g in giros.items():
            if n in e.reposo:
                rot[n] = e.conj(n, giro_ejes(g))
        locv = Vector((val.get(("loc", 0), 0.0), val.get(("loc", 1), 0.0), val.get(("loc", 2), 0.0)))
        if clip.piernas == "ik":
            locv.z += self.baja + extra_z
        loc = {"Hips": e.rq["Hips"].inverted() @ locv}
        self.recorte = 0.0
        M = e.fk(rot, loc)
        apoyo = {}
        if clip.piernas == "ik":
            for L in ("L", "R"):
                p = {k: val.get(("pie", L, k), 0.0) for k in PARAM_PIE}
                apoyo[L] = p["bz"] <= 0.0005
                if apoyo[L]:
                    tope = self.alto_max_cadera(L, p, M)
                    if tope is None:
                        self.avisos.add(f"{clip.nombre} f{f:.1f}: el pie {L} queda demasiado lejos en horizontal")
                    elif tope < 0:
                        if tope < -0.0015:
                            self.avisos.add(f"{clip.nombre} f{f:.1f}: la pierna {L} no llega; cadera {tope * 1000:.0f} mm")
                        self.recorte = min(self.recorte, tope)
                        locv.z += tope
                        loc = {"Hips": e.rq["Hips"].inverted() @ locv}
                        M = e.fk(rot, loc)
            for L in ("L", "R"):
                p = {k: val.get(("pie", L, k), 0.0) for k in PARAM_PIE}
                self.ik_pierna(L, p, M, rot)
                M = e.fk(rot, loc)
        for L in ("L", "R"):
            p = {k: val.get(("mano", L, k), self.defecto_mano(L)[k]) for k in PARAM_MANO}
            self.ik_brazo(L, p, M, rot)
            M = e.fk(rot, loc)
        return rot, loc, apoyo, val

    def clip(self, clip):
        self.avisos = set()
        curvas = self.canales(clip)
        pasos = clip.pasos(self) if clip.pasos else None
        N = clip.largo
        cuerpo, recortes = [], []
        for f in range(N + 1):
            cuerpo.append(self.pose_en(clip, curvas, f, pasos))
            recortes.append(self.recorte)
        if clip.piernas == "ik" and min(recortes) < -0.0005:
            # Donde la pierna no llegaba, la cadera se bajó de golpe: se cambia por una envolvente suave (siempre por
            # debajo del tope) y se vuelve a posar.
            r = np.array(recortes)
            idx = (lambda i: i % N) if clip.bucle else (lambda i: min(max(i, 0), N))
            env = np.array([min(r[idx(i)] for i in range(f - 2, f + 3)) for f in range(N + 1)])
            env = np.array([np.mean([env[idx(i)] for i in range(f - 1, f + 2)]) for f in range(N + 1)])
            env = np.minimum(env, r) - 0.0005
            self.avisos = {a for a in self.avisos if "no llega" not in a}
            cuerpo = [self.pose_en(clip, curvas, f, pasos, extra_z=float(env[f])) for f in range(N + 1)]
            self.bajada_auto = float(env.min())
        # Ajustes de cadera por fotograma con la malla (voltereta, ovillo).
        if clip.post:
            clip.post(self, cuerpo)
        # Cadenas.
        def simular_cadenas():
            Mfr = [self.e.fk(r, l) for r, l, _a, _v in cuerpo]
            res = [dict(r) for r, _l, _a, _v in cuerpo]
            for nombre, cad in self.cadenas(clip).items():
                qs = cad.simular(self, clip, cuerpo, Mfr, curvas)
                for f in range(N + 1):
                    res[f].update(qs[f])
            return res

        res = simular_cadenas()
        if clip.piernas == "fk" and clip.post in (post_voltereta, post_suelo):
            # Lo que las cadenas (cabo, cola) bajan del suelo en la voltereta: la cadera sube lo que falte (suavizado) y
            # se vuelven a simular.
            falta = np.zeros(N + 1)
            for f in range(1, N + 1):
                V = self.c.deformar(self.e.fk(res[f], cuerpo[f][1]))
                falta[f] = max(0.0, (self.c.suelo0 + 0.001) - V[:, 2].min())
            if falta.max() > 0:
                suav = np.array([max(falta[max(0, f - 1):f + 2]) for f in range(N + 1)])
                suav[0] = 0.0
                for f in range(1, N + 1):
                    lv = self.e.rq["Hips"] @ cuerpo[f][1]["Hips"]
                    lv.z += suav[f]
                    cuerpo[f][1]["Hips"] = self.e.rq["Hips"].inverted() @ lv
                res = simular_cadenas()
        frames = [(res[f], cuerpo[f][1]) for f in range(N + 1)]
        if clip.bucle:
            frames[N] = (dict(frames[0][0]), dict(frames[0][1]))
        for a in sorted(self.avisos):
            log("aviso:", a)
        return frames, [c[2] for c in cuerpo]

    def cadenas(self, clip):
        e = self.e
        out = {}
        conf = dict(CADENAS)
        for k, v in clip.cadenas.items():
            conf[k] = {**conf.get(k, {}), **v}
        if self.cola:
            out["cola"] = Cadena(e, self.c, self.cola, **conf["cola"])
        if self.cabo:
            out["cabo"] = Cadena(e, self.c, self.cabo, **conf["cabo"])
        if e.tiene("Campanita"):
            out["campanita"] = Cadena(e, self.c, ["Campanita"], **conf["campanita"])
        if e.tiene("Bolso"):
            out["bolso"] = Cadena(e, self.c, ["Bolso"], **conf["bolso"])
        for L in ("L", "R"):
            if e.tiene(f"Oreja.{L}"):
                out[f"oreja.{L}"] = Cadena(e, self.c, [f"Oreja.{L}"], **conf["oreja"])
        return out


# ---------------------------------------------------------------- movimiento secundario


class Cadena:
    """Cadena de huesos simulada como partículas en sus colas: Verlet con gravedad, aire (rozamiento con la velocidad
    del gato en el juego) y la inercia del cuerpo; muelle hacia la pose pedida (giro de cada hueso respecto al anterior),
    largos fijos, choques con cápsulas del cuerpo y con el suelo, y un tope de desvío respecto a la pose pedida."""

    def __init__(self, esq, cuerpo, huesos, rigidez, amort, gravedad, aire, limite, radio=None, choca=(), suelo=False,
                 sigue_cabeza=False, cerrar=0.25, ancho=False, choca_desde=0):
        self.e, self.c, self.h = esq, cuerpo, huesos
        n = len(huesos)
        self.k = rigidez if isinstance(rigidez, (list, tuple)) else [rigidez] * n
        self.lim = [math.radians(x) for x in (limite if isinstance(limite, (list, tuple)) else [limite] * n)]
        self.amort, self.g, self.aire = amort, gravedad, aire
        if radio is None:
            radio = [cuerpo.radio.get(h, 0.02) for h in huesos]
        self.r = radio if isinstance(radio, (list, tuple)) else [radio] * n
        self.choca = [h for h in choca if h in esq.reposo and (h in cuerpo.radio or h == "Head")]
        self.suelo = suelo
        self.sigue_cabeza = sigue_cabeza
        self.cerrar = cerrar
        self.ancho = ancho
        self.choca_desde = choca_desde
        self.raiz = esq.padre[huesos[0]]

    def _capsulas(self, M):
        caps = []
        for h in self.choca:
            if h == "Head":
                c = M["Head"] @ (self.e.reposo["Head"].inverted() @ self.c.cabeza_c)
                caps.append((c, c, self.c.cabeza_r))
            else:
                a = M[h].translation
                b = M[h] @ Vector((0, self.e.largo[h], 0))
                caps.append((a, b, (self.c.radio_ext if self.ancho else self.c.radio)[h]))
        return caps

    def _objetivo(self, f, cuerpo, Mf):
        """Giros locales pedidos para cada hueso de la cadena en el fotograma f."""
        rot = cuerpo[f][0]
        q = [rot.get(h, Quaternion()) for h in self.h]
        if self.sigue_cabeza:
            # La campanita va cosida a la vuelta, que se reparte entre cuello y cabeza: sigue a la mezcla.
            e = self.e
            M = Mf[f]
            Rn = M["Neck"].to_3x3() @ e.reposo["Neck"].to_3x3().inverted()
            Rh = M["Head"].to_3x3() @ e.reposo["Head"].to_3x3().inverted()
            Rb = Rn.to_quaternion().slerp(Rh.to_quaternion(), self.c.campanita_cabeza)
            q[0] = e.local(M, self.h[0], Rb.to_matrix() @ e.reposo[self.h[0]].to_3x3()) @ q[0]
        return q

    def _paso(self, Mr, qobj, x, xp, dt, viento, acel, caps, k_mult=1.0):
        e = self.e
        g = Vector((0, 0, -self.g)) - acel
        for i in range(len(self.h)):
            v = x[i] - xp[i]
            xp[i] = x[i].copy()
            fa = -(v / dt + viento) * self.aire
            x[i] = x[i] + v * (1 - self.amort) + (g + fa) * dt * dt
        Mp = Mr
        marcos = []
        for i, h in enumerate(self.h):
            Mt = Mp @ e.rel[h] @ qobj[i].to_matrix().to_4x4()
            cab = Mt.translation
            dt_dir = (Mt.to_3x3() @ Vector((0, 1, 0))).normalized()
            L = e.largo[h]
            x[i] = x[i] + ((cab + dt_dir * L) - x[i]) * min(1.0, self.k[i] * k_mult)
            for (a, b, r) in (caps if i >= self.choca_desde else ()):
                ab = b - a
                t = 0.0 if ab.length_squared < 1e-12 else max(0.0, min(1.0, (x[i] - a).dot(ab) / ab.length_squared))
                c = a + ab * t
                dv = x[i] - c
                m = r + self.r[i]
                if dv.length < m:
                    x[i] = c + (dv.normalized() if dv.length > 1e-9 else ARRIBA) * m
            if self.suelo and x[i].z < self.r[i] * 1.4:
                x[i].z = self.r[i] * 1.4
            d = (x[i] - cab)
            d = d.normalized() if d.length > 1e-9 else dt_dir
            ang = d.angle(dt_dir, 0.0)
            if ang > self.lim[i]:
                d = girar_hacia(dt_dir, d, self.lim[i] / ang)
                # Contra el tope, el choque no rebota: se pierde la mitad de la velocidad (si no, la punta oscila al
                # ritmo de los fotogramas de un tope al otro).
                nuevo = cab + d * L
                xp[i] = nuevo - (nuevo - xp[i]) * 0.5
            x[i] = cab + d * L
            Ri = dt_dir.rotation_difference(d).to_matrix() @ Mt.to_3x3()
            Mi = Matrix.Translation(cab) @ Ri.to_4x4()
            marcos.append(Mi)
            Mp = Mi
        return marcos

    def _locales(self, Mr, marcos):
        e = self.e
        out = []
        Mp = Mr
        for h, Mi in zip(self.h, marcos):
            base = Mp @ e.rel[h]
            out.append((base.to_3x3().inverted() @ Mi.to_3x3()).to_quaternion())
            Mp = Mi
        return out

    def _inicio(self, Mr, qobj):
        e = self.e
        x = []
        Mp = Mr
        for i, h in enumerate(self.h):
            Mt = Mp @ e.rel[h] @ qobj[i].to_matrix().to_4x4()
            x.append(Mt @ Vector((0, e.largo[h], 0)))
            Mp = Mt
        return x

    def simular(self, anim, clip, cuerpo, Mfr, curvas):
        e = self.e
        N = clip.largo
        sub = SUBPASOS
        dt = 1.0 / (FPS * sub)
        objs = [self._objetivo(f, cuerpo, Mfr) for f in range(N + 1)]
        # Si el código gira la raíz (Giro), se simula en el mundo: las cadenas notan el giro (salen hacia fuera).
        Rw = [Matrix.Rotation(math.radians(clip.giro_raiz(f / FPS)), 4, "Z") if clip.giro_raiz else Matrix.Identity(4)
              for f in range(N + 1)]
        raices = [Rw[f] @ M[self.raiz] for f, M in enumerate(Mfr)]
        capsf = [[(Rw[f] @ a, Rw[f] @ b, r) for a, b, r in self._capsulas(M)] for f, M in enumerate(Mfr)]

        def raiz_en(t):
            f0 = int(math.floor(t))
            a = t - f0
            if clip.bucle:
                f0 %= N
                f1 = f0 + 1
            else:
                f0 = min(f0, N)
                f1 = min(f0 + 1, N)
            A, B = raices[f0], raices[f1]
            q = A.to_quaternion().slerp(B.to_quaternion(), a)
            return Matrix.Translation(A.translation.lerp(B.translation, a)) @ q.to_matrix().to_4x4(), f0, f1, a

        def obj_en(f0, f1, a):
            return [q0.slerp(q1, a) for q0, q1 in zip(objs[f0], objs[f1])]

        def viento(t):
            s = t / FPS
            return clip.vel(s % (N / FPS) if clip.bucle else min(max(s, 0.0), N / FPS))

        def acel(t):
            if clip.bucle and not callable(clip.velocidad):
                return Vector()
            h = 0.5
            return (viento(t + h) - viento(t - h)) / (2 * h / FPS)

        # Reposo de partida: la cadena colgando quieta en la pose del primer fotograma.
        def asentar(f, vt, pasos=FPS * 3):
            Mr = raices[f]
            q = objs[f]
            x = self._inicio(Mr, q)
            xp = [v.copy() for v in x]
            mar = None
            for _ in range(pasos * sub):
                mar = self._paso(Mr, q, x, xp, dt, vt, Vector(), capsf[f])
            return x, xp, mar

        # Antes de un disparo el gato está quieto (sin viento); un bucle arranca ya con su velocidad.
        x, xp, _ = asentar(0, viento(0) if (clip.bucle or callable(clip.velocidad)) else Vector())
        guardado = []
        ciclos = max(5, int(math.ceil(240 / N))) if clip.bucle else 1
        total = N * ciclos
        for paso in range(total * sub + 1):
            t = paso / sub
            Mr, f0, f1, a = raiz_en(t)
            q = obj_en(f0, f1, a)
            caps = capsf[f0] if a < 0.5 else capsf[f1]
            mar = self._paso(Mr, q, x, xp, dt, viento(t), acel(t), caps)
            if paso % sub == 0:
                fr = int(round(t))
                if fr >= total - 2 * N:
                    guardado.append(self._locales(Mr, mar))
        # guardado: fotogramas (total − N) … total → N + 1 fotogramas.
        qs = guardado[-(N + 1):]
        if clip.bucle:
            # Cierre del ciclo: se funden los dos últimos ciclos simulados (el actual pesa al principio y el anterior al
            # final, con pesos suaves): el último fotograma es el primero y llegan con la misma velocidad.
            prev = guardado[-(2 * N + 1):-N]
            for f in range(N + 1):
                w = suave(f / N)
                qs[f] = [a_.slerp(b_ if a_.dot(b_) >= 0 else -b_, w) for a_, b_ in zip(qs[f], prev[f])]
        else:
            # Acaba en la pose de partida (o la de llegada asentada): se funde en el último cuarto.
            fin = asentar(N, viento(N))[2]
            qfin = self._locales(raices[N], fin)
            n0 = max(1, int(round(N * self.cerrar)))
            for f in range(N - n0, N + 1):
                w = suave((f - (N - n0)) / n0)
                qs[f] = [a_.slerp(b_ if a_.dot(b_) >= 0 else -b_, w) for a_, b_ in zip(qs[f], qfin)]
        return [{h: qs[f][i] for i, h in enumerate(self.h)} for f in range(N + 1)]


# ---------------------------------------------------------------- parámetros de las cadenas y del cuerpo

SUBPASOS = 6
TOPE_CABEZA = 30.0
DEDOS_RELAJADOS = 18.0
PUNO = 58.0
ABIERTA = -8.0

CADENAS = {
    # La cola es músculo: muelle firme que se afloja hacia la punta (latigazo con retraso de la raíz a la punta).
    # Doblar una junta de la cola más de unos 30° respecto a la pose pedida estira el lado de fuera (×3 a 50°).
    "cola": dict(rigidez=[0.50, 0.26, 0.17, 0.13, 0.11], amort=0.16, gravedad=2.5, aire=0.30, limite=[10, 20, 24, 24, 24],
                 choca=("LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg", "LeftFoot", "RightFoot", "Hips", "Spine",
                        "Bolso"), suelo=True, choca_desde=1),
    # El cabo es tela: casi sin muelle, cuelga con la gravedad, el aire lo echa atrás y choca con espalda, brazo y bolso.
    # La junta Bufanda2→Bufanda3 es un pliegue con los pesos en escalón: doblarla más de unos 20° abre la tela (×4 con
    # 57°). El cabo cuelga girando sobre todo por la raíz (Bufanda1–2), como la prueba `cabo_colgando` del esqueleto.
    # Colgando, el cabo no cae a plomo: desde la nuca, a plomo, entraría en hombro, brazo y bolso (la tela mide 11 cm de
    # ancho y la cadena solo choca por su línea media). Se queda cerca de su forma, que ya cuelga, y se mueve alrededor.
    "cabo": dict(rigidez=[0.030, 0.030, 0.06, 0.04], amort=0.10, gravedad=9.8, aire=2.6, limite=[25, 30, 16, 28],
                 radio=0.045, choca=("Spine", "Spine1", "RightShoulder", "RightArm", "RightForeArm", "RightHand", "Bolso",
                                    "Head", "RightUpLeg"), suelo=True, ancho=True),
    # Campanita: cosida a la bufanda; sigue a la vuelta (cuello + cabeza) y se balancea poco (≤ 10°).
    # Balancearla 25° estira su costura ×5,5 (MEDIDAS.md): como mucho 5° respecto a la vuelta.
    "campanita": dict(rigidez=0.05, amort=0.10, gravedad=9.8, aire=0.3, limite=5.0, radio=0.01, sigue_cabeza=True),
    # Bolso: rígido, cosido a cadera y costado; solo un vaivén pequeño.
    "bolso": dict(rigidez=0.08, amort=0.12, gravedad=9.8, aire=0.3, limite=6.0, radio=0.04),
    # Orejas: siguen la pose pedida con un poco de retraso y rebote.
    "oreja": dict(rigidez=0.22, amort=0.10, gravedad=0.0, aire=0.0, limite=10.0, radio=0.02),
}


# ---------------------------------------------------------------- ciclos de pasos (locomoción)


def ciclo_pasos(N, apoyo, zancada, alto, levanta, talon, bajada, fase_R=0.5, adelante=0.0, abre=0.0, guinada=0.0,
                altura_cadera=None, vaiven=0.0, fase_baja=0.12, tangente=None, tobillo=None):
    """Pasos en el sitio con los pies que pisan: durante el apoyo la bola del pie va hacia atrás a velocidad fija (una
    cinta: `zancada` m en `apoyo`·N fotogramas) y en el aire vuelve por delante, a `levanta` m de alto. El vuelo es una
    curva de Hermite que sale y llega a la velocidad de la cinta (sin tirones al pisar ni al despegar): el pie sigue un
    poco hacia atrás al despegar y se adelanta de más antes de pisar. `talon` = grados de talón levantado al despegar;
    `bajada` = cuánto baja la cadera respecto al paso, con lo más bajo a `fase_baja` del paso (andando, al pisar;
    corriendo, a mitad del apoyo). `tangente` escala la velocidad de salida y llegada del vuelo; si no se da, se elige
    para que el recorrido del tobillo (lo que mide CharacterImport.NaturalSpeed) sea el de la bola en el apoyo: así la
    velocidad a la que el juego cree que no resbala es la de la cinta. `tobillo` = (bola → tobillo en reposo) para
    calcularlo. Devuelve una función f → canales que pisan las claves, y la velocidad de la cinta en m/s."""
    T_ap = apoyo * N
    T_sw = N - T_ap
    v = zancada / T_ap

    def un_pie(f, fase, k_t):
        t = ((f / N) - fase) % 1.0 * N
        if t < T_ap:
            s = t / T_ap
            by = -zancada / 2 + v * t + adelante
            pitch = talon * suave((s - 0.55) / 0.45) if talon else 0.0
            return dict(bx=0.0, by=by, bz=0.0, pitch=pitch, yaw=0.0)
        s = (t - T_ap) / T_sw
        p0, p1, m = zancada / 2, -zancada / 2, v * T_sw * k_t
        h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
        by = h00 * p0 + h10 * m + h01 * p1 + h11 * m + adelante
        bz = levanta * math.sin(math.pi * s) ** 2
        pitch = talon * (1 - suave(s / 0.35)) - 7.0 * math.sin(math.pi * suave((s - 0.25) / 0.75))
        return dict(bx=0.0, by=by, bz=bz + 0.0006, pitch=pitch, yaw=0.0)

    def recorrido(k_t):
        ys = []
        for i in range(4 * N):
            p = un_pie(i / 4, 0.0, k_t)
            o = Vector(tobillo or (0.0, 0.042, 0.027))
            rot = Quaternion((1, 0, 0), math.radians(p["pitch"]))
            ys.append(p["by"] + (rot @ o).y)
        return max(ys) - min(ys)

    objetivo = v * N / 2          # recorrido del tobillo con el que NaturalSpeed da la velocidad de la cinta
    if tangente is None:
        lo, hi = 0.0, 2.5
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if recorrido(mid) < objetivo:
                lo = mid
            else:
                hi = mid
        tangente = 0.5 * (lo + hi)

    def canal(f):
        out = {}
        for L, fase in (("L", 0.0), ("R", fase_R)):
            p = un_pie(f, fase, tangente)
            for k, val in p.items():
                out[("pie", L, k)] = val
        ph = 2 * math.pi * (2 * f / N)
        out[("loc", 2)] = (altura_cadera or 0.0) - bajada * 0.5 * (1 + math.cos(ph - 2 * math.pi * fase_baja))
        out[("loc", 0)] = vaiven * math.cos(2 * math.pi * f / N)
        return out

    canal.tangente = tangente
    return canal, v * FPS


# ---------------------------------------------------------------- ajustes con la malla


def post_voltereta(anim, cuerpo):
    """Voltereta en el sitio: en cada fotograma la cadera sube o baja para que lo más bajo roce el suelo y se corre en
    y para que el centro del ovillo no avance (el desplazamiento real lo pone CatCombat)."""
    e, c = anim.e, anim.c
    yc0 = None
    for f, (rot, loc, ap, val) in enumerate(cuerpo):
        M = e.fk(rot, loc)
        V = c.deformar(M)
        zmin = V[:, 2].min()
        yc = 0.5 * (V[:, 1].min() + V[:, 1].max())
        if yc0 is None:
            yc0 = yc
        lv = e.rq["Hips"] @ loc["Hips"]
        if f > 0:
            lv.z += (c.suelo0 + 0.002) - zmin
            lv.y += (yc0 - yc)
        loc["Hips"] = e.rq["Hips"].inverted() @ lv


def post_suelo(anim, cuerpo):
    """Caídas (Derrota): la cadera sube o baja para que lo más bajo toque el suelo, sin correrse en y."""
    e, c = anim.e, anim.c
    for f, (rot, loc, ap, val) in enumerate(cuerpo):
        if f == 0:
            continue
        V = c.deformar(e.fk(rot, loc))
        lv = e.rq["Hips"] @ loc["Hips"]
        lv.z += (c.suelo0 + 0.002) - V[:, 2].min()
        loc["Hips"] = e.rq["Hips"].inverted() @ lv


def post_ovillo(anim, cuerpo):
    """Ovillo: si algo que no es planta se mete bajo el suelo (nalgas, cola baja), la cadera sube lo justo."""
    e, c = anim.e, anim.c
    no_planta = ~(c.P["planta.L"] | c.P["planta.R"])
    for f, (rot, loc, ap, val) in enumerate(cuerpo):
        V = c.deformar(e.fk(rot, loc))
        zmin = V[no_planta, 2].min()
        if zmin < c.suelo0 + 0.003:
            lv = e.rq["Hips"] @ loc["Hips"]
            lv.z += (c.suelo0 + 0.003) - zmin
            loc["Hips"] = e.rq["Hips"].inverted() @ lv
            for L in ("L", "R"):
                p = {k: val.get(("pie", L, k), 0.0) for k in PARAM_PIE}
                anim.ik_pierna(L, p, e.fk(rot, loc), rot)


# ---------------------------------------------------------------- la tabla de clips

# Poses base. Los ángulos del tronco y la cabeza son los del guion antiguo cuando ya funcionaban; brazos y piernas se
# vuelven a sacar por dónde quedan manos y pies (el reposo del modelo de Tripo es una A abierta). Duraciones, bucles y
# dibujos de contacto: los ocho de siempre, de gato_animaciones.py; los de combate y locomoción, de CatMoves.cs.

def _tobillo(anim):
    a = anim if anim is not None else anim_ref.get("anim")
    if a is None:
        return None
    g = a.c.pierna["L"]
    return tuple(g["tobillo"] - g["bola"])


def pasos_lentos(anim=None):
    """Paso de 18 dibujos con transferencia de peso y contacto alterno en 0 y 9."""
    canal, v = ciclo_pasos(18, apoyo=0.51, zancada=0.294, alto=0, levanta=0.046, talon=24, bajada=0.016,
                           altura_cadera=-0.039, vaiven=0.006, fase_baja=0.12, tobillo=_tobillo(anim))
    if anim is not None:
        anim.cinta["CaminarLento"] = v

    def rodar(f):
        pose = canal(f)
        for lado, fase in (("L", 0), ("R", 9)):
            t = (f - fase) % 18
            if t < 2 or t > 16:
                # El talón recibe el peso. Se levanta la bola lo que desciende el talón.
                angulo = -13 * (1 - suave(t / 2) if t < 2 else suave((t - 16) / 2))
                pose[("pie", lado, "pitch")] += angulo
                pose[("pie", lado, "bz")] += 0.057 * math.sin(math.radians(-angulo))
        return pose
    return rodar


def pasos_caminar(anim=None):
    """Trote bajo de cuatro dibujos de apoyo. Con 0,2933 m de rodadura avanza a 2,2 m/s."""
    canal, v = ciclo_pasos(18, apoyo=4 / 18, zancada=2.2 * 4 / FPS, alto=0, levanta=0.042,
                           talon=23, bajada=0.026, altura_cadera=-0.028, vaiven=0.005,
                           adelante=0.008, fase_baja=0.19, tangente=0.13)
    if anim is not None:
        anim.cinta["Caminar"] = v
    return canal


def pasos_correr(anim=None):
    """Carrera de 14 dibujos con apoyos alternos y suspensión entre ellos."""
    canal, v = ciclo_pasos(14, apoyo=2.25 / 14, zancada=0.285, alto=0, levanta=0.080, talon=27, bajada=0.042,
                           altura_cadera=-0.022, adelante=0.010, vaiven=0.004, fase_baja=0.15, tangente=0.08)
    if anim is not None:
        anim.cinta["Correr"] = v
    return canal


def _canales_a_pose(canal):
    """Canales de un ciclo de pasos (un dibujo) como claves: pies y cadera."""
    pose = {"pie.L": {}, "pie.R": {}}
    for k, v in canal.items():
        if k[0] == "pie":
            pose[f"pie.{k[1]}"][k[2]] = v
    pose["loc"] = (canal.get(("loc", 0), 0.0), 0.0, canal.get(("loc", 2), 0.0))
    return pose


CORRER_ZANCADA = {"Hips": {"Z": -14}, **tronco(28, 3, 20), **cabeza(-14, 0, -2),
                  **mano("L", abre=30, adelante=-32, ext=0.70, codo=-20, dedos=40),
                  **mano("R", abre=22, adelante=64, ext=0.60, codo=-30, dedos=40),
                  **orejas(-22, 6), **cola((4, 0, -10), (4, 0, -6), (6, 0, 0), (-4, 0, 0))}
CORRER_VUELO = {"Hips": {"Z": 0}, **tronco(28, 0, 0), **cabeza(-14, 0, 0),
                **mano("L", abre=30, adelante=-5, ext=0.66, codo=-20, dedos=40),
                **mano("R", abre=34, adelante=20, ext=0.66, codo=-20, dedos=40),
                **orejas(-26, 8), **cola((6, 0, -10), (6, 0, -6), (8, 0, 0), (-6, 0, 0))}

# Cadena de golpes: el golpe acaba con el brazo derecho cruzado delante y de ahí sale el revés (y del revés, el remate).
GOLPE_FIN = {"loc": (0, -0.006, -0.012), **tronco(6, 0, 14), **cabeza(0, 0, -6),
             **mano("R", abre=-8, adelante=84, ext=0.74, codo=-55, dedos=40),
             **mano("L", abre=34, adelante=-22, ext=0.9, dedos=30), **orejas(-6, 2)}
REVES_FIN = espejo(GOLPE_FIN)


def golpe(lado="R"):
    """Zarpazo de fuera adentro con el puño del lado dado (R golpe, L revés): carga en f1, contacto en f3, activo f3–f5.
    El pie contrario da un paso adelante mientras el código hace el avance (f0–f3) y vuelve al final."""
    p = lambda pose: pose if lado == "R" else espejo(pose)
    carga = p({"loc": (0, 0.014, -0.024), **tronco(-4, -4, -28), **cabeza(0, 0, 16),
               **mano("R", abre=86, adelante=-28, ext=0.82, codo=20, dedos=PUNO, flex=-10),
               **mano("L", abre=34, adelante=52, ext=0.8, codo=-30, dedos=30), **orejas(-14, 6),
               **cola((0, 0, 22), (0, 0, 14), (0, 0, 8)), **pie("L", by=-0.02, bz=0.03)})
    medio = {**carga, **p({"loc": (0, 0.0, -0.028), **tronco(6, 0, 4),
               **mano("R", abre=48, adelante=50, ext=0.92, codo=0, dedos=PUNO), **pie("L", by=-0.055, bz=0.02)})}
    contacto = p({"loc": (0, -0.034, -0.030), **tronco(18, 4, 26), **cabeza(2, -6, -10),
                  **mano("R", abre=-14, adelante=86, ext=1.0, codo=-40, dedos=PUNO),
                  **mano("L", abre=40, adelante=-38, ext=0.88, dedos=30), **orejas(-24, 10),
                  **cola((0, 0, -28), (0, 0, -18), (0, 0, -10)), **pie("L", by=-0.07, bz=0.0)})
    sigue = {**contacto, **p(mano("R", abre=-20, adelante=82, ext=0.97, codo=-45, dedos=PUNO))}
    vuelve = p({**GOLPE_FIN, "loc": (0, -0.02, -0.02), **pie("L", by=-0.06, bz=0.0)})
    pasito = p({**pie("L", by=-0.03, bz=0.018)})
    fin = p({**GOLPE_FIN, **pie("L", by=0.0, bz=0.0)})
    inicio = {} if lado == "R" else dict(GOLPE_FIN)
    if lado == "L":
        # El brazo derecho, al irse atrás, por fuera del bolso.
        contacto.update(mano("R", abre=52, adelante=-18, ext=0.88, dedos=30))
        sigue.update(mano("R", abre=52, adelante=-18, ext=0.88, dedos=30))
        # La cola no se espeja: hacia delante por su derecha barrería el bolso.
        carga.update(cola((0, 0, -24), (0, 0, -14), (0, 0, -8)))
        contacto.update(cola((0, 0, 8), (0, 0, 4), (0, 0, 2)))
        sigue.update(cola((0, 0, 8), (0, 0, 4), (0, 0, 2)))
    return {0: inicio, 1: carga, 2: medio, 3: contacto, 5: sigue, 8: vuelve, 10: pasito, 12: fin}


def clips():
    C = []
    # ---- Reposo (2 s, bucle): respira, se mece sobre los pies, la cabeza se ladea y la oreja izquierda da un tic.
    C.append(Clip("Reposo", 60, True, {
        0: {"loc": (0, 0, 0), **tronco(0, 0, 0), **cabeza(0, 3, 0), **cola((0, 0, 8), (0, 2, 6), (0, 0, 4)),
            **mano("L", adelante=8), **mano("R", adelante=8), **orejas(0)},
        30: {"loc": (0.006, 0, -0.008), **tronco(3, -2, 0), **cabeza(-4, -3, 2), **cola((0, 0, -8), (0, 2, -6), (0, 0, -4)),
             **mano("L", adelante=12), **mano("R", adelante=12)},
        42: orejas(0, lado="L"),
        45: {"Oreja.L": {"X": -18, "Y": -6}},
        49: {"Oreja.L": {"X": 5}},
        53: orejas(0, lado="L"),
    }, marcas={"tic de oreja": 45}, apoyo=True))

    # ---- Caminar (18 dibujos, bucle; CatMoves): pisa el izquierdo en f0 y el derecho en f9.
    # Al pisar con la izquierda adelanta la cadera izquierda (Z−) y los hombros giran al revés.
    paso = {"Hips": {"Z": -14}, **tronco(5, 3, 13), **cabeza(-3, -4, -4),
            **mano("L", adelante=-22, ext=0.95), **mano("R", adelante=36, ext=0.88, codo=-10),
            **orejas(3), **cola((0, 0, 14), (0, 0, 10), (0, 0, 6))}
    cruce = {"Hips": {"Z": 0}, **tronco(4, 0, 0), **cabeza(2, 0, 0), **orejas(-8),
             **mano("L", adelante=6), **mano("R", adelante=6)}
    C.append(Clip("CaminarLento", 18, True, {0: paso, 4: cruce, 9: espejo(paso), 13: espejo(cruce)},
                 marcas={"pisa izq.": 0, "pisa der.": 9}, velocidad=1.0, pasos=pasos_lentos, apoyo=True, contacto=0))
    C.append(Clip("Caminar", 18, True, {0: paso, 4: cruce, 9: espejo(paso), 13: espejo(cruce)},
                 marcas={"pisa izq.": 0, "pisa der.": 9}, velocidad=2.2, pasos=pasos_caminar, apoyo=True, contacto=0))

    # ---- Correr (14 dibujos, bucle; CatMoves): con vuelo; pisa el izquierdo en f0 y el derecho en f7.
    C.append(Clip("Correr", 14, True, {0: CORRER_ZANCADA, 3: CORRER_VUELO, 7: espejo(CORRER_ZANCADA), 10: espejo(CORRER_VUELO)},
                 marcas={"pisa izq.": 0, "pisa der.": 7}, velocidad=3.8, pasos=pasos_correr, apoyo=True, contacto=0))

    # ---- Ataque, golpe (12; contacto f3, activo f3–f5): zarpazo de la derecha de fuera adentro, acaba cruzado delante.
    C.append(Clip("Ataque", 12, False, golpe("R"), marcas={"carga": 1, "golpe": 3, "fin activo": 5}, contacto=3))
    # ---- Ataque2, revés (12; contacto f3): de la izquierda, desde la pose final del golpe, cadera al revés.
    C.append(Clip("Ataque2", 12, False, golpe("L"), marcas={"carga": 1, "golpe": 3, "fin activo": 5}, contacto=3))

    # ---- Ataque3, remate (20; contacto f6, activo f6–f8): sube con las dos zarpas arriba (f0–f5), las clava en el suelo
    # por delante (f6–f8), se queda agachado (f8–f16) y se incorpora (f16–f20). El salto de 0,45 m lo pone el código.
    # La cola sube por detrás (no por su derecha, donde vuela el cabo).
    arriba = {"loc": (0, 0.01, 0.0), **tronco(-16, 0, 0), **cabeza(-16, 0, 0),
              **manos(abre=30, adelante=138, ext=0.84, codo=-20, dedos=PUNO), **orejas(10, 0),
              **cola((18, 6, -26), (10, 4, -12), (6, 0, 0)), **pie("L", pitch=22), **pie("R", pitch=22)}
    suelo = {"loc": (0, -0.03, -0.075), **tronco(44, 0, 0), **cabeza(-14, 0, 0),
             **manos(abre=26, adelante=74, ext=1.0, codo=-10, dedos=PUNO, flex=-20), **orejas(-26, 14),
             **cola((14, 10, 0), (6, 6, 0)), **pie("L", by=-0.03), **pie("R", by=-0.03)}
    C.append(Clip("Ataque3", 20, False, {
        0: REVES_FIN,
        1: {"loc": (0, 0.01, -0.035), **tronco(14, 0, 0), **cabeza(6, 0, 0),
            **manos(abre=34, adelante=-30, ext=0.9, dedos=PUNO), **orejas(-6), **pie("L", pitch=8), **pie("R", pitch=8)},
        3: {**arriba, **pie("L", bz=0.03, pitch=10), **pie("R", bz=0.03, pitch=10)},
        4: {**arriba, "loc": (0, 0.01, 0.01), **pie("L", by=-0.01, bz=0.05, pitch=-6), **pie("R", by=-0.01, bz=0.05, pitch=-6)},
        5: {**arriba, **tronco(8, 0, 0), **manos(abre=30, adelante=118, ext=0.95, codo=-10, dedos=PUNO),
            **pie("L", by=-0.03, bz=0.02), **pie("R", by=-0.03, bz=0.02)},
        6: suelo,
        8: {**suelo, "loc": (0, -0.03, -0.080)},
        12: {**suelo, "loc": (0, -0.025, -0.070), **tronco(38, 0, 0), **cabeza(-18, 0, 0),
             **manos(abre=30, adelante=70, ext=0.9, dedos=30)},
        16: {**suelo, "loc": (0, -0.02, -0.060), **tronco(30, 0, 0), **cabeza(-12, 0, 0),
             **manos(abre=30, adelante=50, ext=0.9, dedos=DEDOS_RELAJADOS), **pie("L", by=-0.03), **pie("R", by=-0.01, bz=0.015)},
        18: {**pie("L", by=-0.015, bz=0.012), **pie("R", by=0.0)},
    }, marcas={"arriba": 4, "golpe": 6, "fin activo": 8, "se incorpora": 16}, contacto=6))

    # ---- Impacto (9; la pose más fuerte en f1): sacudida hacia atrás, cabeza atrás, brazos abiertos, orejas agachadas.
    recibe = {"loc": (0, 0.035, -0.008), **tronco(-20, 4, 0), **cabeza(-18, 6, 0),
              **mano("L", abre=82, adelante=30, ext=0.9, dedos=-5), **mano("R", abre=80, adelante=30, ext=0.9, dedos=-5),
              **orejas(-32, 22), **cola((0, -12, 0), (0, -6, 0)), **pie("R", by=0.035, bz=0.0)}
    C.append(Clip("Impacto", 9, False, {
        1: recibe,
        4: {"loc": (0, 0.025, -0.012), **tronco(-6, 2, 0), **cabeza(-6, 3, 0),
            **mano("L", abre=52, adelante=14, ext=0.9), **mano("R", abre=56, adelante=14, ext=0.9),
            **orejas(-26, 18), **pie("R", by=0.035, bz=0.0)},
        7: {**pie("R", by=0.012, bz=0.014)},
    }, marcas={"golpe recibido": 1}, contacto=1))

    # ---- Esquiva (11): impulso hacia delante, ya en movimiento en f0; vuela bajo hasta f6, pisa en f7, frena y se pone
    # de pie (f8–f11). Los 1,2 m los pone el código (1 − (1 − t)^2,2): su velocidad empuja cabo y cola.
    T = 11 / FPS
    esq_v = lambda t: Vector((0, -1.2 * 2.2 / T * max(0.0, 1 - t / T) ** 1.2, 0))
    impulso = {"loc": (0, -0.02, -0.045), **tronco(32, 0, 0), **cabeza(-14, 0, 0),
               **manos(abre=28, adelante=-55, ext=0.92, dedos=20), **orejas(-30, 18),
               **cola((16, 0, -30), (8, 0, -10), (4, 0, 0)), **pie("R", by=0.07, pitch=36), **pie("L", by=-0.04, bz=0.035)}
    planeo = {"loc": (0, -0.02, -0.02), **tronco(36, 0, 0), **cabeza(-15, 0, 0),
              **manos(abre=34, adelante=-40, ext=0.9, dedos=20), **orejas(-34, 20),
              **cola((20, 0, -32), (10, 0, -10), (6, 0, 0)), **pie("R", by=0.07, bz=0.07, pitch=20),
              **pie("L", by=-0.08, bz=0.04, pitch=-8)}
    C.append(Clip("Esquiva", 11, False, {
        0: impulso, 3: planeo, 5: {**planeo, **pie("L", by=-0.08, bz=0.02)},
        7: {"loc": (0, -0.01, -0.05), **tronco(20, 0, 0), **cabeza(-10, 0, 0), **manos(abre=40, adelante=20, ext=0.9),
            **orejas(-20, 12), **pie("L", by=-0.07, bz=0.0), **pie("R", by=0.02, bz=0.03)},
        9: {"loc": (0, 0.0, -0.025), **tronco(-4, 0, 0), **cabeza(2, 0, 0), **manos(abre=36, adelante=30, ext=0.9),
            **orejas(-6), **pie("L", by=-0.05, bz=0.0), **pie("R", by=0.0, bz=0.0)},
        11: {**pie("L", by=0.0, bz=0.0)},
    }, marcas={"sale": 0, "pisa": 7, "de pie": 11}, velocidad=esq_v,
        nota="f0–f7 invulnerable; impulso en vez de la voltereta antigua (f0 ya en movimiento)"))

    # ---- EsquivaAtras (11): salto atrás mirando al enemigo, guardia delante; mismos tiempos que Esquiva.
    esq_atras_v = lambda t: -esq_v(t)
    C.append(Clip("EsquivaAtras", 11, False, {
        0: {"loc": (0, 0.01, -0.045), **tronco(10, 0, 0), **cabeza(-6, 0, 0),
            **manos(abre=30, adelante=56, ext=0.78, codo=-30, dedos=30), **orejas(-22, 12),
            **pie("L", pitch=26), **pie("R", pitch=26)},
        2: {"loc": (0, 0.02, 0.0), **tronco(-10, 0, 0), **cabeza(4, 0, 0),
            **manos(abre=52, adelante=62, ext=0.86, codo=-20, dedos=10), **orejas(-26, 14),
            **cola((-10, 20, 0), (-6, 12, 0)), **pie("L", by=-0.03, bz=0.05, pitch=-6), **pie("R", by=-0.01, bz=0.06, pitch=-6)},
        5: {"loc": (0, 0.02, -0.005), **tronco(-6, 0, 0), **manos(abre=48, adelante=58, ext=0.86, codo=-20, dedos=10),
            **pie("L", by=-0.035, bz=0.03), **pie("R", by=-0.015, bz=0.04)},
        7: {"loc": (0, 0.0, -0.05), **tronco(14, 0, 0), **cabeza(-4, 0, 0), **manos(abre=40, adelante=40, ext=0.85),
            **orejas(-14, 8), **pie("L", by=-0.03, bz=0.0), **pie("R", by=-0.01, bz=0.0)},
        11: {**pie("L", by=0.0), **pie("R", by=0.0)},
    }, marcas={"salta": 0, "pisa": 7, "de pie": 11}, velocidad=esq_atras_v))

    # ---- Derrota (24; el último dibujo se sostiene): golpe, cae de rodillas, se tambalea y se desploma de lado (izquierdo).
    rodillas = ambos({"LeftUpLeg": {"X": -8}, "LeftLeg": {"X": 105}, "LeftFoot": {"X": 35}})
    C.append(Clip("Derrota", 24, False, {
        2: {**tronco(-14, 3, 0), **cabeza(-16, 6, 0), **manos(abre=60, adelante=24, ext=0.9, dedos=-5),
            **orejas(-30, 20), **cola((0, -10, 0))},
        8: {"loc": (0, 0.02, -0.10), **rodillas, **tronco(22, 0, 0), **cabeza(24, 0, 0),
            **mano("L", abre=24, adelante=10, ext=0.95, dedos=10), **mano("R", abre=44, adelante=16, ext=0.95, dedos=10),
            **orejas(-28, 22)},
        12: {"loc": (0.01, 0.02, -0.10), **rodillas, **tronco(26, 8, 0), **cabeza(26, 8, 0),
             **mano("L", abre=26, adelante=6, ext=0.95, dedos=10), **mano("R", abre=46, adelante=12, ext=0.95, dedos=10),
             "Hips": {"Y": 10}},
        18: {"loc": (0.06, 0.02, -0.13), **ambos({"LeftUpLeg": {"X": -30}, "LeftLeg": {"X": 80}, "LeftFoot": {"X": 20}}),
             **tronco(14, 10, 0), **cabeza(10, 18, 0), "Hips": {"Y": 62}, **manos(abre=50, adelante=30, ext=0.95, dedos=0),
             **orejas(-30, 24)},
        22: {"loc": (0.08, 0.02, -0.15), **ambos({"LeftUpLeg": {"X": -40}, "LeftLeg": {"X": 70}, "LeftFoot": {"X": 10}}),
             **tronco(10, 6, 0), **cabeza(6, 20, 0), "Hips": {"Y": 88}, **manos(abre=58, adelante=36, ext=0.98, dedos=0),
             **orejas(-30, 24), **cola((0, -20, 0), (0, -10, 0))},
        24: {"loc": (0.08, 0.02, -0.15), **ambos({"LeftUpLeg": {"X": -42}, "LeftLeg": {"X": 72}, "LeftFoot": {"X": 10}}),
             **tronco(10, 6, 0), **cabeza(6, 22, 0), "Hips": {"Y": 90}, **manos(abre=60, adelante=36, ext=0.98, dedos=0),
             **orejas(-30, 24), **cola((0, -22, 0), (0, -12, 0))},
    }, marcas={"de rodillas": 8, "se desploma": 18, "en el suelo": 22}, piernas="fk", post=post_suelo,
        nota="el último dibujo se sostiene hasta el fundido"))

    # ---- Giro (7): media vuelta corriendo hacia su izquierda; planta el pie de fuera (derecho) y pivota; cabeza y
    # hombros por delante. El código gira la raíz 180° de forma lineal entre f0 y f7: el pie de apoyo, quieto en el
    # mundo, gira al revés en el sitio del clip.
    T7 = 7 / FPS
    yaw = lambda t: 180.0 * min(max(t / T7, 0.0), 1.0)

    def pivote(f):
        if f > 2.0:
            return {}
        b0 = Vector((0.0, -0.05, 0.0))          # la bola del pie derecho, adelantada al plantarlo
        q = Quaternion(ARRIBA, math.radians(-yaw(f / FPS)))
        reposo = anim_ref["anim"].c.pierna["R"]["bola"]
        w = q @ (Vector((reposo.x, reposo.y, 0)) + b0) - Vector((reposo.x, reposo.y, 0))
        return {("pie", "R", "bx"): w.x, ("pie", "R", "by"): w.y, ("pie", "R", "bz"): 0.0,
                ("pie", "R", "yaw"): -0.5 * yaw(f / FPS), ("pie", "R", "pitch"): 0.0}
    giro_v = lambda t: Vector((0, -max(0.0, 3.8 - 30 * t), 0)) + Vector((0, 1.6 * suave((t - 0.13) / 0.1), 0))
    C.append(Clip("Giro", 7, False, {
        0: {**CORRER_ZANCADA, "Hips": {"Z": 0}, "loc": (0, 0.0, -0.03), **tronco(-8, 8, 14), **cabeza(0, 6, 20),
            **mano("L", abre=50, adelante=-10, ext=0.85), **mano("R", abre=44, adelante=40, ext=0.8),
            **pie("L", by=0.04, bz=0.03), **orejas(-18, 8)},
        2: {"loc": (0, 0.0, -0.035), **tronco(-4, 10, 20), **cabeza(0, 6, 20), **mano("L", abre=56, adelante=10, ext=0.85),
            **mano("R", abre=48, adelante=20, ext=0.85), **pie("L", by=-0.02, bz=0.06), **orejas(-20, 10)},
        4: {"loc": (0, 0.0, -0.03), **tronco(10, 4, 10), **cabeza(-6, 2, 10), **pie("L", by=-0.03, bz=0.0),
            **pie("R", by=0.03, bz=0.04), **mano("L", abre=36, adelante=20), **mano("R", abre=40, adelante=-10)},
        7: {"loc": (0, 0.0, -0.015), **tronco(8, 0, 0), **cabeza(-4, 0, 0), **pie("L", by=0.0), **pie("R", by=0.0),
            **orejas(-6)},
    }, marcas={"planta": 0, "pivota": 2, "sale": 7}, velocidad=giro_v, giro_raiz=yaw, canal_extra=pivote,
        nota="gira hacia su izquierda; para la derecha haría falta el espejo"))

    # ---- Frenada (9): derrapa echado atrás con los pies por delante (f0–f5) y se endereza (f5–f9).
    fren_v = lambda t: Vector((0, -max(0.0, 3.8 * (1 - t / 0.22)), 0))
    derrape = {"loc": (0, 0.04, -0.045), **tronco(-16, 0, 0), **cabeza(8, 0, 0),
               **manos(abre=46, adelante=50, ext=0.88, dedos=-5), **orejas(-20, 10),
               **cola((-14, 18, 0), (-8, 12, 0)), **pie("L", by=-0.05), **pie("R", by=-0.02)}
    C.append(Clip("Frenada", 9, False, {
        0: {**derrape, **tronco(-8, 0, 0)}, 2: derrape, 5: {**derrape, "loc": (0, 0.03, -0.035), **tronco(-10, 0, 0)},
        7: {"loc": (0, 0.01, -0.012), **tronco(4, 0, 0), **manos(abre=34, adelante=20, ext=0.92), **orejas(-4),
            **pie("L", by=-0.03), **pie("R", by=-0.01)},
        9: {**pie("L", by=0.0), **pie("R", by=0.0)},
    }, marcas={"derrapa": 0, "se endereza": 5}, velocidad=fren_v))

    # ---- ArranqueCarrera (6): impulso muy inclinado y acaba en la pose del f0 de Correr.
    c0 = _canales_a_pose(pasos_correr()(0))
    fin = {**CORRER_ZANCADA, **c0}
    arr_v = lambda t: Vector((0, -min(2.2, 16 * t) - max(0.0, 5.5 * (t - 0.1375)), 0))
    C.append(Clip("ArranqueCarrera", 6, False, {
        1: {"loc": (0, 0.0, -0.04), **tronco(30, 0, 4), **cabeza(-8, 0, 0),
            **mano("R", abre=20, adelante=50, ext=0.7, codo=-30, dedos=40), **mano("L", abre=20, adelante=-50, ext=0.75, dedos=40),
            **orejas(-20, 6), **pie("R", by=0.03, pitch=34), **pie("L", by=-0.04, bz=0.05)},
        3: {"loc": (0, 0.0, -0.03), **tronco(32, 0, 0), **cabeza(-8, 0, 0), **pie("R", by=0.09, bz=0.03, pitch=30),
            **pie("L", by=-0.06, bz=0.04)},
        6: fin,
    }, marcas={"impulso": 1, "como Correr f0": 6}, velocidad=arr_v))

    # ---- Usar (0,5 s): se echa atrás, alarga la mano abierta y toca del 6 al 10.
    toca = {"loc": (0, -0.012, 0), **tronco(10, 0, -8), **cabeza(-4, 0, 8),
            **mano("R", abre=26, adelante=80, ext=0.98, codo=-40, dedos=ABIERTA, flex=-15),
            **mano("L", abre=30, adelante=-8, ext=0.95), **orejas(8)}
    C.append(Clip("Usar", 15, False, {
        2: {"loc": (0, 0.008, 0), **tronco(-6, 0, 0), **cabeza(-6, 0, 0),
            **mano("R", abre=34, adelante=30, ext=0.7, dedos=DEDOS_RELAJADOS), **orejas(4)},
        6: toca,
        10: {**toca, **mano("R", abre=26, adelante=82, ext=0.96, codo=-40, dedos=ABIERTA, flex=-10)},
    }, marcas={"contacto": 6, "suelta": 10}, apoyo=True, contacto=6))

    # ---- Alcanzar (bucle de 0,67 s, mientras sostiene): brazo derecho estirado con la mano abierta y esfuerzo.
    sost = {"loc": (0, -0.012, 0), **tronco(10, 0, -8), **cabeza(-4, 0, 8),
            **mano("R", abre=26, adelante=80, ext=0.96, codo=-40, dedos=ABIERTA, flex=-15),
            **mano("L", abre=30, adelante=-8, ext=0.95), **orejas(8), **cola((0, 0, 6))}
    C.append(Clip("Alcanzar", 20, True, {
        0: sost,
        10: {**sost, **cabeza(-2, -2, 8),
             **mano("L", abre=33, adelante=-12, ext=0.92), **orejas(4),
             **cola((0, 0, -6))},
    }, marcas={"contacto": 0}, apoyo=True, contacto=0))

    # ---- Resonar (0,6 s): las dos manos a la campanita, la cabeza baja a mirarla; la sueltan de un toque hacia arriba,
    # el gato se estira de puntillas con la cabeza alta y las orejas arriba y se sacude para que suene.
    junta = ambos({"loc": (0, 0, -0.02), **tronco(8, 0, 0), **cabeza(14, 0, 0),
                   **mano("L", abre=8, adelante=74, ext=0.62, codo=-55, dedos=ABIERTA, flex=-20), **orejas(-10)})
    junta.update(cola((0, -6, 0)))
    arriba_r = ambos({"loc": (0, 0, 0.010), **tronco(-8, 0, 0), **cabeza(-16, 0, 0),
                      **mano("L", abre=40, adelante=80, ext=0.8, codo=-30, dedos=ABIERTA), **orejas(14),
                      **pie("L", pitch=18)})
    arriba_r.update(cola((0, 22, 0), (0, 16, 0), (0, 8, 0)))
    C.append(Clip("Resonar", 18, False, {
        3: junta,
        5: {**arriba_r, **tronco(-6, 0, 0)},
        6: {**arriba_r, "Spine1": {"X": -3, "Y": 9}},
        8: {**arriba_r, "Spine1": {"X": -3, "Y": -9}},
        10: {**arriba_r, "Spine1": {"X": -3, "Y": 6}},
        13: ambos({"loc": (0, 0, 0.003), **tronco(-5, 0, 0), **cabeza(-12, 0, 0),
                   **mano("L", abre=36, adelante=40, ext=0.9), **orejas(10), **pie("L", pitch=6)}),
    }, marcas={"toca la campanita": 3, "suena": 6}, apoyo=True))

    # ---- Empujar (bucle de 0,53 s): inclinado, las dos manos abiertas delante, pasos cortos que empujan.
    def empujar(anim):
        canal, v = ciclo_pasos(16, apoyo=0.68, zancada=0.12, alto=0, levanta=0.028, talon=18, bajada=0.006,
                               altura_cadera=-0.035, adelante=0.03)
        anim.cinta["Empujar"] = v
        return canal
    emp = {**tronco(30, 0, 4), **cabeza(-16, 0, -2),
           **mano("L", abre=22, adelante=96, ext=0.82, codo=-50, dedos=ABIERTA, flex=-35),
           **mano("R", abre=22, adelante=92, ext=0.80, codo=-50, dedos=ABIERTA, flex=-35),
           **orejas(-12, 6), **cola((10, 0, -16), (4, 0, -8))}
    C.append(Clip("Empujar", 16, True, {0: emp, 8: espejo(emp)}, marcas={"pisa izq.": 0, "pisa der.": 8},
                 velocidad=1.0, pasos=empujar, apoyo=True))

    # ---- Subir (0,47 s; el paso contextual dura 0,45): se agacha, sube la izquierda al borde (apoyo en el 6) con los
    # brazos arriba, y se endereza. El motor del juego levanta al gato mientras tanto.
    C.append(Clip("Subir", 14, False, {
        2: {**ambos({"loc": (0, 0.01, -0.05), **tronco(28, 0, 0), **cabeza(-10, 0, 0),
                     **mano("L", abre=30, adelante=-30, ext=0.9), **orejas(-10)})},
        6: {"loc": (0, -0.02, -0.012), **tronco(18, 0, 0), **cabeza(-14, 0, 0),
            **pie("L", by=-0.07, bz=0.10, pitch=-10), **pie("R", pitch=20),
            **manos(abre=26, adelante=110, ext=0.86, codo=-30, dedos=ABIERTA), **orejas(10),
            **cola((-10, 0, -14), (-4, 0, -6))},
        10: {"loc": (0, -0.012, -0.022), **tronco(10, 0, 0), **pie("L", by=-0.05, bz=0.0), **pie("R", pitch=8),
             **manos(abre=30, adelante=40, ext=0.9)},
        12: {**pie("L", by=-0.025, bz=0.012)},
    }, marcas={"apoyo en el borde": 6}, apoyo=False, contacto=6,
        nota="el motor sube al gato: en el juego el pie de apoyo queda bajo el suelo local"))

    # ---- Dormir (bucle de 2 s): hecho un ovillo en cuclillas, los brazos sobre las rodillas, la cola enroscada.
    dormido = {"loc": (0, 0.060, -0.118), **tronco(38, 0, 0), **cabeza(30, 0, 0),
               **mano("L", abre=24, adelante=60, ext=0.56, codo=-40, dedos=30),
               **mano("R", abre=30, adelante=58, ext=0.56, codo=-40, dedos=30),
               **orejas(-20, 14), **cola((0, -24, 24), (0, -8, 26), (0, 0, 26), (0, 0, 22), (0, 0, 18))}
    C.append(Clip("Dormir", 60, True, {
        0: dormido,
        30: {**dormido, "loc": (0, 0.060, -0.123), **tronco(41, 0, 0), **cabeza(30, 0, 0)},
    }, marcas={"respira": 30}, post=post_ovillo, apoyo=True))

    # ---- Despertar (1,5 s): del ovillo se incorpora, se despereza de puntillas con los brazos abiertos y se sacude.
    C.append(Clip("Despertar", 45, False, {
        0: dormido, 10: dormido,
        18: {"loc": (0, 0.01, -0.03), **tronco(10, 0, 0), **cabeza(4, 0, 0),
             **manos(abre=24, adelante=30, ext=0.85), **orejas(-6)},
        26: {"loc": (0, 0, 0.004), **tronco(-14, 0, 0), **cabeza(-18, 0, 0),
             **manos(abre=112, adelante=14, ext=0.9, codo=0, dedos=ABIERTA), **orejas(14),
             **cola((0, 26, 0), (0, 18, 0), (0, 10, 0)), **pie("L", pitch=14), **pie("R", pitch=14)},
        33: {"loc": (0, 0, 0.006), **tronco(-12, 0, 0), **cabeza(-18, 0, 0),
             **manos(abre=118, adelante=10, ext=0.92, codo=0, dedos=ABIERTA - 4), **orejas(16),
             **cola((0, 28, 0), (0, 20, 0), (0, 12, 0)), **pie("L", pitch=16), **pie("R", pitch=16)},
        37: {"Spine1": {"Y": 10}, **cabeza(0, 14, 0)},
        40: {"Spine1": {"Y": -10}, **cabeza(0, -14, 0)},
    }, marcas={"se despereza": 26, "se sacude": 37}, post=post_ovillo, apoyo=False))
    return [c for c in C if not SOLO or c.nombre in SOLO]


anim_ref = {}


# ---------------------------------------------------------------- acciones, FBX


def hornear(rig, esq, nombre, frames, clip):
    act = bpy.data.actions.new(nombre)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    previo = {}
    for f, (rot, loc) in enumerate(frames):
        for b in rig.pose.bones:
            q = rot.get(b.name, Quaternion()).copy()
            q.normalize()
            if b.name in previo and previo[b.name].dot(q) < 0:
                q.negate()
            previo[b.name] = q
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=f, group=b.name)
        h = rig.pose.bones["Hips"]
        h.location = loc.get("Hips", Vector())
        h.keyframe_insert("location", frame=f, group="Hips")
    for nm, f in clip.marcas.items():
        m = act.pose_markers.new(nm)
        m.frame = int(f)
    if hasattr(act, "use_frame_range"):
        act.use_frame_range = True
    act.frame_range = (0, clip.largo)
    act["bucle"] = bool(clip.bucle)
    return act


def afinar_apoyos(anim, clip, frames):
    """Muestrea IK entre dibujos: los arcos de rotación del muslo pueden hundir la planta entre dos claves válidas."""
    rig, e, c = anim.e.rig, anim.e, anim.c
    ad = rig.animation_data
    canal = clip.pasos(anim)
    sc = bpy.context.scene
    plantas = c.P["planta.L"] | c.P["planta.R"]
    muestras = []
    for i in range(clip.largo * 4 + 1):
        f = i / 4
        sc.frame_set(i // 4, subframe=(i % 4) / 4)
        rot = {b.name: b.rotation_quaternion.copy() for b in rig.pose.bones}
        loc = {"Hips": rig.pose.bones["Hips"].location.copy()}
        val = canal(f)
        for lado in ("L", "R"):
            objetivo = {k: val[("pie", lado, k)] for k in PARAM_PIE}
            anim.ik_pierna(lado, objetivo, e.fk(rot, loc), rot)
        # Ajuste vertical de conjunto, calculado sobre el contorno del pie pintado.
        suelo = c.deformar(e.fk(rot, loc))[plantas, 2].min() - c.suelo0
        debe_apoyar = (clip.nombre == "CaminarLento" or
                        clip.nombre == "Caminar" and f % 9 <= 4 or
                        clip.nombre == "Correr" and f % 7 <= 2.25)
        dz = -suelo if debe_apoyar else max(0.0, -suelo)
        loc["Hips"] += e.rq["Hips"].inverted() @ Vector((0, 0, dz))
        muestras.append((f, loc["Hips"], rot))
    previas = {}
    for f, cadera, rot in muestras:
        h = rig.pose.bones["Hips"]
        h.location = cadera
        h.keyframe_insert("location", frame=f, group=h.name)
        for lado in ("L", "R"):
            for k in ("up", "leg", "foot", "toe"):
                nombre = c.pierna[lado][k]
                b, q = rig.pose.bones[nombre], rot[nombre]
                if nombre in previas and q.dot(previas[nombre]) < 0:
                    q.negate()
                b.rotation_quaternion = q
                b.keyframe_insert("rotation_quaternion", frame=f, group=nombre)
                previas[nombre] = q


def exportar(rig, malla, ruta):
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    rig.animation_data.action = None
    for b in rig.pose.bones:
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    malla.select_set(True)
    bpy.context.view_layer.objects.active = rig
    # Blender 5.2 aplica un único paso a todas las acciones. Sus 15 tomas originales
    # se entregaron con una clave FBX por dibujo; reinterpolar sus Bézier a 120 Hz
    # cambia el movimiento que ya reproduce el juego entre esos dibujos.
    from io_scene_fbx import export_fbx_bin
    from unittest.mock import patch
    subfotogramas = {"CaminarLento", "Caminar", "Correr", "ArranqueCarrera", "Alcanzar", "Ataque2"}
    hornear_toma = export_fbx_bin.fbx_animations_do

    def hornear_con_su_paso(escena, referencia, *args, **kwargs):
        if isinstance(referencia, tuple) and referencia[1].name in subfotogramas:
            ajustes = escena.settings._replace(bake_anim_step=0.25)
            escena = escena._replace(settings=ajustes)
        return hornear_toma(escena, referencia, *args, **kwargs)

    with patch.object(export_fbx_bin, "fbx_animations_do", hornear_con_su_paso):
        bpy.ops.export_scene.fbx(
            filepath=ruta, use_selection=True, object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE",
            apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
            add_leaf_bones=False, use_armature_deform_only=True, path_mode="STRIP",
            bake_anim=True, bake_anim_step=1.0, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
            bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)
    log(f"FBX: {ruta} ({os.path.getsize(ruta) / 1e6:.2f} MB)")


# ---------------------------------------------------------------- comprobaciones


def _normales(V, tris, n):
    a, b, c = V[tris[:, 0]], V[tris[:, 1]], V[tris[:, 2]]
    fn = np.cross(b - a, c - a)
    vn = np.zeros((n, 3))
    for k in range(3):
        np.add.at(vn, tris[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


def _bvh(V, tris):
    usados = np.unique(tris)
    mapa = -np.ones(len(V), dtype=np.int64)
    mapa[usados] = np.arange(len(usados))
    return BVHTree.FromPolygons([tuple(v) for v in V[usados]], [tuple(t) for t in mapa[tris]])


def numero_de_giro(P, A, B, C):
    """Número de giro (winding number) de la malla de triángulos A, B, C en los puntos P: 1 dentro, 0 fuera. Aguanta
    los agujeros de una malla que no está del todo cerrada (los flecos de la bufanda), al revés que contar cortes."""
    out = np.zeros(len(P))
    for i0 in range(0, len(P), 32):
        p = P[i0:i0 + 32][:, None, :]
        a, b, c = A[None] - p, B[None] - p, C[None] - p
        la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        num = np.einsum("pti,pti->pt", a, np.cross(b, c))
        den = la * lb * lc + np.einsum("pti,pti->pt", a, b) * lc + np.einsum("pti,pti->pt", b, c) * la \
            + np.einsum("pti,pti->pt", c, a) * lb
        out[i0:i0 + 32] = np.arctan2(num, den).sum(1) / (2 * math.pi)
    return out


VEL_JUEGO = {"CaminarLento": 1.0, "Caminar": 2.2, "Correr": 3.8}        # CatMotor / CharacterImport (m/s)
MOVILES = ("brazo.L", "brazo.R", "cola", "cabo", "pierna.L", "pierna.R")
LEJOS_EN_REPOSO = 0.025
PROFUNDIDAD_MAX = 0.04


def _atraviesa(c, V, prueba, ajenos, signo, excluir=None):
    """{"A en zona": (profundidad máxima, vértices, ids)}: vértices de A que quedan dentro del cuerpo (número de giro de
    toda la malla, a 1,5 mm de su propia superficie) y su distancia a la superficie ajena más cercana."""
    out = {}
    vn = _normales(V, c.tris, len(V))
    TA, TB, TC = V[c.tris[:, 0]], V[c.tris[:, 1]], V[c.tris[:, 2]]
    for a, idx in prueba.items():
        bv = _bvh(V, ajenos[a][0])
        cand, prof, zona = [], [], []
        for i in idx:
            p = Vector(V[i])
            loc_, nor, k, d = bv.find_nearest(p, PROFUNDIDAD_MAX)
            if loc_ is None or (p - loc_).dot(nor) >= -0.001:
                continue
            cand.append(i)
            prof.append(d)
            zona.append(ajenos[a][1][k])
        if not cand:
            continue
        cand = np.array(cand)
        # Dentro a 1,5 mm y a 5 mm de su propia superficie: un vértice de un pliegue con la normal torcida da dentro
        # de su propia pieza a una distancia y no a la otra.
        w1 = numero_de_giro(V[cand] + vn[cand] * 0.0015, TA, TB, TC) * signo
        w2 = numero_de_giro(V[cand] + vn[cand] * 0.005, TA, TB, TC) * signo
        for j in np.where((w1 > 0.5) & (w2 > 0.5))[0]:
            if excluir is not None and cand[j] in excluir.get(a, ()):
                continue
            k = f"{a} en {zona[j]}"
            dmax, nv, ids = out.get(k, (0.0, 0, set()))
            out[k] = (max(dmax, prof[j]), nv + 1, ids | {int(cand[j])})
    return out


def _zona_cara(c, t):
    z = [c.zona(int(v)) for v in t]
    return max(set(z), key=z.count)


def comprobar(anim, hechos, ruta_json):
    e, c = anim.e, anim.c
    n = len(c.V)
    # Superficie ajena a cada parte que se mueve (lo que no es ella) y vértices de prueba lejos de ella en reposo
    # (costuras y articulaciones no cuentan). Lo que ya sale dentro en reposo, tampoco.
    ajenos, prueba = {}, {}
    for a in MOVILES:
        m = c.P[a]
        t = c.tris[~(m[c.tris[:, 0]] | m[c.tris[:, 1]] | m[c.tris[:, 2]])]
        ajenos[a] = (t, [_zona_cara(c, x) for x in t])
        bv = _bvh(c.V, t)
        idx = np.where(m)[0][::3]
        prueba[a] = np.array([i for i in idx if bv.find_nearest(Vector(c.V[i]))[3] > LEJOS_EN_REPOSO])
    V0 = c.V
    TA, TB, TC = V0[c.tris[:, 0]], V0[c.tris[:, 1]], V0[c.tris[:, 2]]
    signo = 1.0 if numero_de_giro(np.array([[0.0, 0.0, 0.30]]), TA, TB, TC)[0] > 0 else -1.0
    base = _atraviesa(c, V0, prueba, ajenos, signo)
    excluir = {}
    for k, (d, nv, ids) in base.items():
        excluir.setdefault(k.split(" en ")[0], set()).update(ids)
    log(f"atravesar: signo {signo:+.0f}; en reposo ya salen dentro (no cuentan): "
        + (", ".join(f"{k} {nv} v ({d * 1000:.0f} mm)" for k, (d, nv, ids) in base.items()) or "nada"))
    informe = {}
    puntas = {k: v for k, v in {
        "punta de la cola": ("Tail5", 1.0), "punta del cabo": ("Bufanda4", 1.0), "campanita": ("Campanita", 1.0),
        "mano izq.": ("Dedos.L", 1.0), "mano der.": ("Dedos.R", 1.0), "pie izq.": ("LeftToeBase", 0.0),
        "pie der.": ("RightToeBase", 0.0), "oreja izq.": ("Oreja.L", 1.0), "bolso": ("Bolso", 1.0)}.items() if v[0] in e.reposo}
    for clip, frames, apoyos in hechos:
        N = clip.largo
        Ms = [e.fk(r, l) for r, l in frames]
        Vs = [c.deformar(M) for M in Ms]
        r = {"dibujos": N, "bucle": clip.bucle, "segundos": round(N / FPS, 3), "contacto": clip.contacto,
             "marcas": clip.marcas}
        # -- pies
        if clip.apoyo:
            v = anim.cinta.get(clip.nombre, 0.0) / FPS
            pies = {}
            for L, lado in (("L", "Left"), ("R", "Right")):
                planta = c.P[f"planta.{L}"]
                zs, desl = [], []
                tramo = None
                for f in range(N + 1):
                    if not apoyos[f].get(L, False):
                        tramo = None
                        continue
                    zs.append(Vs[f][planta, 2].min() - c.suelo0)
                    b = Ms[f][f"{lado}ToeBase"].translation
                    if tramo is None:
                        tramo = (f, b.copy())
                    else:
                        f0, b0 = tramo
                        esperado = Vector((0, v * (f - f0), 0))
                        d = (b - b0) - esperado
                        desl.append(math.hypot(d.x, d.y))
                if zs:
                    pies[L] = {"apoyo_f": len(zs), "planta_mm": [round(float(min(zs)) * 1000, 1), round(float(max(zs)) * 1000, 1)],
                               "patina_mm": round(max(desl) * 1000, 2) if desl else 0.0}
            r["pies"] = pies
            r["cinta_m_s"] = round(anim.cinta.get(clip.nombre, 0.0), 3)
            if clip.bucle and clip.nombre in VEL_JUEGO:
                # Lo que mide CharacterImport.NaturalSpeed: recorrido adelante-atrás del tobillo respecto a la raíz.
                rec = [max(M[f"{l}Foot"].translation.y for M in Ms) - min(M[f"{l}Foot"].translation.y for M in Ms)
                       for l in ("Left", "Right")]
                nat = 2 * (sum(rec) / 2) / (N / FPS)
                vj = VEL_JUEGO[clip.nombre]
                esc = 1.0
                r["recorrido_pie_m"] = round(sum(rec) / 2, 3)
                r["recorrido_pide_m"] = round(vj * (N / FPS) / 2, 3)
                r["velocidad_natural_m_s"] = round(nat, 2)
                r["escala_en_juego"] = round(esc, 2)
                # Resbale real en el juego: la bola en el apoyo va a cinta × escala; el suelo, a la velocidad del gato
                # (+ = el pie va hacia atrás más deprisa que el suelo; − = se queda corto y patina hacia delante).
                r["resbala_en_juego"] = round((anim.cinta.get(clip.nombre, 0.0) * esc - vj) / vj, 3)
        # -- bucles
        if clip.bucle:
            ang = max(frames[0][0].get(b, Quaternion()).rotation_difference(frames[N][0].get(b, Quaternion())).angle
                      for b in e.orden)
            costura = {}
            for nombre, (h, t) in puntas.items():
                P = [M[h] @ Vector((0, e.largo[h] * t, 0)) for M in Ms]
                pos = (P[0] - P[N]).length
                # Salto de velocidad entre los dos lados de un fotograma (parábola por tres fotogramas a cada lado): en la
                # costura (f0) y, para comparar, el mayor del resto del ciclo (en 8 dibujos la parábola ya se equivoca).
                def salto(f):
                    A = [P[(f + k) % N] for k in (-2, -1, 0, 1, 2)]
                    return (((A[2] * 3 - A[1] * 4 + A[0]) - (A[2] * -3 + A[3] * 4 - A[4])) / 2).length
                costura[nombre] = {"pos_mm": round(pos * 1000, 2), "salto_vel_mm_f": round(salto(0) * 1000, 2),
                                   "salto_vel_max_resto_mm_f": round(max(salto(f) for f in range(1, N)) * 1000, 2)}
            r["bucle_cierre_grados"] = round(math.degrees(ang), 4)
            r["costura"] = costura
        # -- estirones (todas las aristas) y suelo
        est, enc, rmax, rmin, donde, peor = set(), set(), 0.0, 9.0, {}, None
        suelo = 0.0
        for f, V in enumerate(Vs):
            lar = np.linalg.norm(V[c.aristas[:, 0]] - V[c.aristas[:, 1]], axis=1)
            q = lar / np.maximum(c.largo0, 1e-9)
            for i in np.where(q > 2.0)[0]:
                est.add(int(i))
            for i in np.where(q < 0.5)[0]:
                enc.add(int(i))
            if q.max() > rmax:
                rmax, peor = float(q.max()), (f, int(np.argmax(q)))
            rmin = min(rmin, float(q.min()))
            if float(V[:, 2].min() - c.suelo0) < suelo:
                suelo = float(V[:, 2].min() - c.suelo0)
                r["bajo_suelo_zona"] = f"{c.zona(int(np.argmin(V[:, 2])))} (f{f})"
        for i in est:
            z = c.zona(c.aristas[i, 0])
            donde[z] = donde.get(z, 0) + 1
        dz = {}
        for i in enc:
            z = c.zona(c.aristas[i, 0])
            dz[z] = dz.get(z, 0) + 1
        r["estiradas_x2"] = len(est)
        r["estiradas_donde"] = dict(sorted(donde.items(), key=lambda x: -x[1]))
        r["estiron_max"] = round(rmax, 2)
        r["estiron_max_f"] = peor[0] if peor else None
        r["estiron_max_zona"] = c.zona(c.aristas[peor[1], 0]) if peor else None
        r["encogidas_x05"] = len(enc)
        r["encogidas_donde"] = dict(sorted(dz.items(), key=lambda x: -x[1])[:6])
        r["bajo_suelo_mm"] = round(suelo * 1000, 1)
        r.setdefault("bajo_suelo_zona", None)
        # -- atravesar: candidatos por la cara más cercana de B (detrás de ella) y confirmación con el número de giro de
        # toda la malla (el punto, separado 1,5 mm de su propia superficie, cae dentro del cuerpo). Lo que ya da positivo
        # en reposo no cuenta.
        pen = {}
        for f, V in enumerate(Vs):
            pen_f = _atraviesa(c, V, prueba, ajenos, signo, excluir)
            for k, (dmax, nv, _ids) in pen_f.items():
                ent = pen.setdefault(k, {"max_mm": 0.0, "f": None, "vertices_max": 0})
                ent["vertices_max"] = max(ent["vertices_max"], nv)
                if dmax * 1000 > ent["max_mm"]:
                    ent["max_mm"], ent["f"] = round(dmax * 1000, 1), f
        r["atraviesa"] = dict(sorted(pen.items(), key=lambda x: -x[1]["max_mm"]))
        # -- campanita, bolso y cabeza
        extra = {}
        for h in ("Campanita", "Bolso"):
            if h in e.reposo:
                extra[h] = round(max(math.degrees(fr[0].get(h, Quaternion()).angle) for fr in frames), 1)
        extra["cabeza_total"] = round(max(math.degrees((fr[0].get("Neck", Quaternion()) @ fr[0].get("Head", Quaternion())).angle)
                                          for fr in frames), 1)
        r["giros_max_grados"] = extra
        informe[clip.nombre] = r
        log(f"{clip.nombre}: estiradas ×2 {r['estiradas_x2']} (máx ×{r['estiron_max']} en {r['estiron_max_zona']}, f{r['estiron_max_f']}),"
            f" bajo suelo {r['bajo_suelo_mm']} mm ({r['bajo_suelo_zona']}), pies {r.get('pies')}, atraviesa "
            + ", ".join(f"{k} {v['max_mm']} mm (f{v['f']}, {v['vertices_max']} v)" for k, v in list(r["atraviesa"].items())[:6]))
    with open(ruta_json, "w") as fh:
        json.dump(informe, fh, indent=1, ensure_ascii=False)
    log("comprobaciones:", ruta_json)
    return informe


# ---------------------------------------------------------------- hojas de fotogramas

HOJA_TILE = (250, 300)
HOJA_ALTO_M = 1.10
JUEGO_PX = 120            # alto del gato en pie desde la cámara del juego
VISTAS = (("juego", -35.0, 35.0), ("perfil", -90.0, 0.0))


def fotogramas_hoja(clip, maximo=10):
    N = clip.largo
    ultimo = N - 1 if clip.bucle else N
    todos = list(range(0, ultimo + 1))
    if len(todos) <= maximo:
        return todos
    fijos = sorted(set([0, ultimo] + [int(f) for f in clip.marcas.values() if 0 <= f <= ultimo]))
    resto = [round(i * ultimo / (maximo - 1)) for i in range(maximo)]
    sel = sorted(set(fijos + resto))
    while len(sel) > maximo:
        # quita el no fijo con la vecina más cercana
        cand = [(sel[i + 1] - sel[i - 1], sel[i]) for i in range(1, len(sel) - 1) if sel[i] not in fijos]
        if not cand:
            break
        sel.remove(min(cand)[1])
    return sel


class Estudio:
    def __init__(self, color="TEXTURE"):
        sc = bpy.context.scene
        self.sc = sc
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = color
        sh.show_shadows = False
        sh.show_cavity = False
        sh.show_specular_highlight = False
        sh.show_backface_culling = False
        sc.display.render_aa = "8"
        sc.view_settings.view_transform = "Standard"
        sc.render.film_transparent = False
        sc.world = bpy.data.worlds.get("HojaAnim") or bpy.data.worlds.new("HojaAnim")
        sc.world.color = (0.42, 0.42, 0.45)
        col = bpy.data.collections.get("HojaAnim") or bpy.data.collections.new("HojaAnim")
        if col.name not in sc.collection.children:
            sc.collection.children.link(col)
        datos = bpy.data.cameras.new("HojaCam")
        datos.type = "ORTHO"
        datos.clip_end = 50.0
        self.cam = bpy.data.objects.new("HojaCam", datos)
        col.objects.link(self.cam)
        sc.camera = self.cam
        # Suelo: un tablero algo más oscuro que el fondo (en perfil, una raya).
        import bmesh
        me = bpy.data.meshes.new("HojaSuelo")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= 12.0
            v.co.y *= 12.0
            v.co.z = (v.co.z - 0.5) * 0.004
        bm.to_mesh(me)
        bm.free()
        mat = bpy.data.materials.new("HojaSuelo")
        mat.diffuse_color = (0.22, 0.22, 0.25, 1.0)
        me.materials.append(mat)
        self.suelo = bpy.data.objects.new("HojaSuelo", me)
        col.objects.link(self.suelo)
        self.col = col

    def vista(self, salida, giro, elev, px, alto_m, centro=(0.0, 0.0, 0.40)):
        sc = self.sc
        sc.render.resolution_x, sc.render.resolution_y = px
        self.cam.data.sensor_fit = "VERTICAL"
        self.cam.data.ortho_scale = alto_m
        a, el = math.radians(giro), math.radians(elev)
        d = Vector((math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el)))
        c = Vector(centro)
        self.cam.location = c + d * 6.0
        self.cam.rotation_euler = (c - self.cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = salida
        bpy.ops.render.render(write_still=True)
        return salida


def renderizar_fotos(rig, clips_, carpeta, prefijo, color="TEXTURE"):
    """Saca los fotogramas de las hojas: por clip, las vistas de VISTAS y la silueta a tamaño de juego."""
    os.makedirs(carpeta, exist_ok=True)
    est = Estudio(color)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sh = sc.display.shading
    for clip in clips_:
        act = bpy.data.actions.get(clip.nombre)
        if act is None:
            log("sin acción", clip.nombre)
            continue
        rig.animation_data_create()
        rig.animation_data.action = act
        if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None and len(act.slots):
            rig.animation_data.action_slot = act.slots[0]
        for f in fotogramas_hoja(clip):
            sc.frame_set(f)
            for nombre, giro, elev in VISTAS:
                est.vista(os.path.join(carpeta, f"{prefijo}{clip.nombre}_{nombre}_{f:02d}.png"), giro, elev, HOJA_TILE, HOJA_ALTO_M)
            # Silueta a tamaño de juego: negro plano sobre blanco, el gato en pie de JUEGO_PX de alto.
            luz, col, mundo, suelo = sh.light, sh.color_type, tuple(sc.world.color), est.suelo.hide_render
            sh.light, sh.color_type, sh.single_color = "FLAT", "SINGLE", (0.0, 0.0, 0.0)
            sc.world.color = (1.0, 1.0, 1.0)
            est.suelo.hide_render = True
            alto_m = 150 / (JUEGO_PX / (0.841 * math.cos(math.radians(35)) + 0.12))
            est.vista(os.path.join(carpeta, f"{prefijo}{clip.nombre}_sil_{f:02d}.png"), -35.0, 35.0, (150, 150), alto_m,
                      centro=(0.0, 0.0, 0.36))
            sh.light, sh.color_type = luz, col
            sc.world.color = mundo
            est.suelo.hide_render = suelo
    rig.animation_data.action = None


def montar_hojas(clips_, carpeta, fotos, antiguas):
    os.makedirs(carpeta, exist_ok=True)
    W, H = HOJA_TILE
    for clip in clips_:
        fs = fotogramas_hoja(clip)
        filas = []
        titulos = [("juego", "nuevo · cámara de juego (35°)"), ("perfil", "nuevo · perfil (der.)"),
                   ("sil", f"silueta a {JUEGO_PX} px (×2)")]
        if os.path.exists(os.path.join(antiguas, f"{clip.nombre}_juego_{fs[0]:02d}.png")):
            titulos.insert(0, ("antiguo", "antiguo · mismo instante"))
        for clave, titulo in titulos:
            tiles = []
            for f in fs:
                if clave == "antiguo":
                    src = os.path.join(antiguas, f"{clip.nombre}_juego_{f:02d}.png")
                else:
                    src = os.path.join(fotos, f"{clip.nombre}_{clave}_{f:02d}.png")
                if not os.path.exists(src):
                    continue
                marca = [k for k, v in clip.marcas.items() if int(v) == f]
                texto = f"f{f}  {f / FPS:.2f} s" + (f"\n{marca[0]}" if marca else "")
                dst = src.replace(".png", "_t.png")
                cmd = ["magick", src]
                if clave == "sil":
                    cmd += ["-filter", "point", "-resize", "200%", "-gravity", "center", "-background", "white",
                            "-extent", f"{W}x{H}"]
                cmd += ["-gravity", "north", "-fill", "#202020" if clave == "sil" else "white", "-pointsize", "13",
                        "-annotate", "+0+4", texto, dst]
                subprocess.run(cmd, check=True)
                tiles.append(dst)
            if not tiles:
                continue
            fila = os.path.join(fotos, f"_{clip.nombre}_{clave}_fila.png")
            rot = os.path.join(fotos, f"_{clip.nombre}_{clave}_rot.png")
            subprocess.run(["magick", "-size", f"{H}x26", "-background", "#2b2b30", "-fill", "white", "-gravity", "center",
                            "-pointsize", "14", f"label:{titulo}", "-rotate", "-90", rot], check=True)
            subprocess.run(["magick", rot] + tiles + ["+append", fila], check=True)
            filas.append(fila)
        cab = os.path.join(fotos, f"_{clip.nombre}_cab.png")
        ancho = 26 + W * len(fs)
        info = (f"{clip.nombre} — {clip.largo} dibujos ({clip.largo / FPS:.2f} s), "
                f"{'bucle' if clip.bucle else 'un disparo'}" + (f", contacto f{clip.contacto}" if clip.contacto is not None else "")
                + (f"  ·  {clip.nota}" if clip.nota else ""))
        subprocess.run(["magick", "-size", f"{ancho}x30", "-background", "#1b1b1f", "-fill", "white", "-gravity", "west",
                        "-pointsize", "16", f"label: {info}", cab], check=True)
        salida = os.path.join(carpeta, f"{clip.nombre}.jpg")
        subprocess.run(["magick", cab] + filas + ["-background", "#1b1b1f", "-append", "-quality", "88", salida], check=True)
        log("hoja:", salida)


def comprobar_fbx(ruta):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=ruta) if hasattr(bpy.ops.wm, "fbx_import") else bpy.ops.import_scene.fbx(filepath=ruta)
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            log(f"[fbx] armature {o.name}: {len(o.data.bones)} huesos")
        if o.type == "MESH":
            log(f"[fbx] malla {o.name}: {sum(len(p.vertices) - 2 for p in o.data.polygons)} triángulos, "
                f"{len(o.vertex_groups)} grupos, materiales {[m.name for m in o.data.materials]}")
    log("[fbx] tomas:", ", ".join(f"{a.name} ({int(round(a.frame_range[1] - a.frame_range[0])) + 1} f)" for a in bpy.data.actions))


# ---------------------------------------------------------------- principal


def antiguo(carpeta):
    """Fotogramas del gato antiguo (Art/Gato/gato_animaciones.blend) con las mismas cámaras, para las hojas."""
    rig = bpy.data.objects["Gato"]
    est_clips = clips()
    os.makedirs(carpeta, exist_ok=True)
    est = Estudio("MATERIAL")
    sc = bpy.context.scene
    sc.render.fps = FPS
    for clip in est_clips:
        act = bpy.data.actions.get(clip.nombre)
        if act is None:
            continue
        rig.animation_data_create()
        rig.animation_data.action = act
        if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None and len(act.slots):
            rig.animation_data.action_slot = act.slots[0]
        n_ant = int(round(act.frame_range[1] - act.frame_range[0]))
        for f in fotogramas_hoja(clip):
            # Si la duración cambió (CatMoves.cs), el mismo instante relativo del clip antiguo.
            sc.frame_set(int(round(f * n_ant / clip.largo)))
            est.vista(os.path.join(carpeta, f"{clip.nombre}_juego_{f:02d}.png"), -35.0, 35.0, HOJA_TILE, HOJA_ALTO_M)
    log("fotogramas del gato antiguo en", carpeta)


def main():
    if argv and argv[0] == "--antiguo":
        antiguo(argv[1])
        return
    if len(argv) < 2:
        raise SystemExit("uso: ... -- <salida.blend> <salida.fbx> [carpeta_hojas] [todo|clips|hojas]")
    blend_out, fbx_out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    resto = argv[2:]
    modo = resto[-1] if resto and resto[-1] in ("todo", "clips", "hojas") else "todo"
    hojas_dir = os.path.abspath(resto[0]) if resto and resto[0] not in ("todo", "clips", "hojas") else None
    sc = bpy.context.scene
    sc.render.fps, sc.render.fps_base = FPS, 1.0
    rig = bpy.data.objects["Gato"]
    malla = bpy.data.objects["Gato_Malla"]
    tabla = clips()
    if modo == "hojas":
        bpy.ops.wm.open_mainfile(filepath=blend_out)
        rig = bpy.data.objects["Gato"]
        cache = CACHE or hojas_dir
        fotos = os.path.join(cache, "_fotos")
        renderizar_fotos(rig, tabla, fotos, "")
        montar_hojas(tabla, hojas_dir, fotos, os.path.join(cache, "_antiguo"))
        return
    esq = Esqueleto(rig)
    cuerpo = Cuerpo(esq, malla)
    log(f"modelo: {len(cuerpo.V)} vértices, {len(esq.orden)} huesos; piernas {cuerpo.pierna['L']['L1']:.3f} + "
        f"{cuerpo.pierna['L']['L2']:.3f} m, brazos {cuerpo.brazo['L']['L1']:.3f} + {cuerpo.brazo['L']['L2']:.3f} m, "
        f"suelo {cuerpo.suelo0 * 1000:.1f} mm; la campanita sigue a la cabeza al {cuerpo.campanita_cabeza * 100:.0f} %")
    anim = Animador(esq, cuerpo)
    anim_ref["anim"] = anim
    hechos = []
    for clip in tabla:
        frames, apoyos = anim.clip(clip)
        hornear(rig, esq, clip.nombre, frames, clip)
        if clip.nombre in VEL_JUEGO:
            afinar_apoyos(anim, clip, frames)
        hechos.append((clip, frames, apoyos))
        log(f"{clip.nombre}: {clip.largo + 1} f, {'bucle' if clip.bucle else 'un disparo'}"
            + (f", cinta {anim.cinta[clip.nombre]:.2f} m/s" if clip.nombre in anim.cinta else ""))
    rig.animation_data.action = None
    for b in rig.pose.bones:
        b.rotation_quaternion = Quaternion()
        b.location = Vector()
    nombres = {c.nombre for c in tabla}
    for a in list(bpy.data.actions):
        if a.name not in nombres:
            log("fuera del archivo de animaciones:", a.name)
            bpy.data.actions.remove(a)
    os.makedirs(os.path.dirname(blend_out), exist_ok=True)
    if hojas_dir:
        os.makedirs(hojas_dir, exist_ok=True)
    # La fuente se puede mover del taller temporal a Art/Personajes/gato. Conserva
    # el enlace relativo original y empaqueta la textura para poder abrirla en ambos sitios.
    for imagen in bpy.data.images:
        if imagen.source == 'FILE' and imagen.filepath and imagen.users and not imagen.packed_file:
            imagen.pack()
    bpy.ops.wm.save_as_mainfile(filepath=blend_out, relative_remap=False)
    log("blend:", blend_out)
    exportar(rig, malla, fbx_out)
    if modo == "todo":
        comprobar(anim, hechos, os.path.join(hojas_dir, "comprobaciones.json") if hojas_dir
                  else os.path.splitext(fbx_out)[0] + "_comprobaciones.json")
    if hojas_dir:
        cache = CACHE or hojas_dir
        fotos = os.path.join(cache, "_fotos")
        renderizar_fotos(rig, tabla, fotos, "")
        montar_hojas(tabla, hojas_dir, fotos, os.path.join(cache, "_antiguo"))
    comprobar_fbx(fbx_out)


if __name__ == "__main__":
    main()
