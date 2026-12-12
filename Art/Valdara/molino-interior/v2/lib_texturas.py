"""Texturas pintadas por código (numpy dentro de Blender) y fábrica de materiales «pintados».

Las imágenes son tileables (ruido espectral con FFT), se guardan en texturas/ y se empaquetan en el .blend.
La altura para el relieve va en el canal alfa de cada PNG. Sin servicios externos ni IA.
"""
import os
import bpy
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
DIR_TEX = os.path.join(AQUI, "texturas")


# ---------------------------------------------------------------- ruido
def ruido(n, beta, rng, ax=1.0, ay=1.0):
    """Ruido 1/f^beta tileable, media 0 y desviación 1. ax/ay grandes = más liso a lo largo de ese eje."""
    fx = np.fft.fftfreq(n)[None, :] * ax
    fy = np.fft.fftfreq(n)[:, None] * ay
    f2 = fx ** 2 + fy ** 2
    f2[0, 0] = 1.0
    amp = f2 ** (-beta / 2.0)
    amp[0, 0] = 0.0
    w = rng.standard_normal((n, n))
    r = np.fft.ifft2(np.fft.fft2(w) * amp).real
    r -= r.mean()
    return r / (r.std() + 1e-9)


def sm(x, a=0.0, b=1.0):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mezcla(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 else t
    return a * (1 - t) + b * t


def rejilla(n):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    return x, y


def _col(c):
    return np.array(c, dtype=np.float32)[None, None, :]


def _empaqueta(nombre, rgb, h, *, empaquetar=True):
    n = rgb.shape[0]
    rgb = np.clip(rgb, 0, 1)
    h = (h - h.min()) / (h.max() - h.min() + 1e-9)
    px = np.dstack([rgb, h]).astype(np.float32)
    px = px[::-1]  # Blender: origen abajo-izquierda
    ruta = os.path.join(DIR_TEX, nombre + ".png")
    os.makedirs(DIR_TEX, exist_ok=True)
    im = bpy.data.images.new(nombre, n, n, alpha=True)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = ruta
    im.file_format = "PNG"
    im.save()
    if empaquetar:
        im.pack()
    return im


# ---------------------------------------------------------------- texturas
def tex_piedra(n, seed=11):
    """Arenisca cálida pintada: manchas de pigmento, estratos, grano, poros, marcas de cincel y alguna grieta."""
    rng = np.random.default_rng(seed)
    x, y = rejilla(n)
    g1, g2, g3, g4 = ruido(n, 2.2, rng), ruido(n, 1.5, rng), ruido(n, 0.9, rng), ruido(n, 0.3, rng)
    estr = np.sin(2 * np.pi * (y * 9 + 0.5 * g1 * 0.5 + 0.22 * g2))
    ocre, gris, rosa = _col((0.88, 0.66, 0.38)), _col((0.68, 0.61, 0.56)), _col((0.82, 0.60, 0.46))
    col = mezcla(gris, ocre, sm(g1 * 0.5 + 0.5, 0.2, 0.8))
    col = mezcla(col, rosa, sm(g2 * 0.5 + 0.5, 0.5, 0.9) * 0.35)
    col = col * (1 + 0.075 * g2[..., None] + 0.06 * g3[..., None] + 0.05 * estr[..., None] + 0.075 * g4[..., None])
    poros = sm(g3 * 0.7 + g4 * 0.9, 1.15, 2.1)
    col = col * (1 - 0.34 * poros[..., None])
    cincel = sm(0.07 - np.abs(ruido(n, 1.2, rng, ax=14)), 0, 0.07) * sm(ruido(n, 2.5, rng), -0.2, 1.0)
    col = col * (1 - 0.16 * cincel[..., None])
    veta = sm(0.03 - np.abs(ruido(n, 2.0, rng, ax=3)), 0, 0.03) * sm(ruido(n, 3.0, rng), 0.5, 1.4)
    col = mezcla(col, col * _col((1.25, 1.2, 1.1)), veta * 0.6)
    grieta = sm(0.022 - np.abs(ruido(n, 2.1, rng)), 0.0, 0.02) * sm(ruido(n, 3.0, rng), 1.0, 1.9)
    col = col * (1 - 0.40 * grieta[..., None])
    hum = sm(ruido(n, 3.0, rng) * 0.8 + ruido(n, 1.6, rng) * 0.3, 1.0, 2.2)
    col = mezcla(col, col * _col((0.72, 0.68, 0.64)), hum * 0.30)
    pun = rng.random((n, n))
    col = col * (1 + 0.20 * (pun > 0.9985)[..., None]) * (1 - 0.22 * (pun < 0.0015)[..., None])
    alt = 0.5 * g2 + 0.8 * g3 + 0.9 * g4 + 0.3 * estr - 2.4 * poros - 0.8 * cincel - 1.5 * grieta
    return _empaqueta("Piedra", col, alt)


def tex_mortero(n, seed=12):
    rng = np.random.default_rng(seed)
    g1, g2, g3 = ruido(n, 2.4, rng), ruido(n, 1.2, rng), ruido(n, 0.4, rng)
    col = _col((0.38, 0.30, 0.23)) * (1 + 0.12 * g1[..., None] + 0.08 * g2[..., None] + 0.08 * g3[..., None])
    col = mezcla(col, _col((0.55, 0.46, 0.34)), sm(g2 + 1.2, 1.7, 2.6) * 0.5)
    return _empaqueta("Mortero", col, g2 * 0.7 + g3)


def tex_madera(nombre, n, oscuro, claro, anillos=14, nudos=3, seed=21, poros=0.5, gastado=0.0):
    rng = np.random.default_rng(seed)
    x, y = rejilla(n)
    fib = ruido(n, 1.0, rng, ax=22)
    med = ruido(n, 2.1, rng, ax=6)
    bajo = ruido(n, 3.0, rng, ax=2)
    fase = y * anillos + 0.8 * bajo + 0.45 * med
    oscuro_k = np.zeros((n, n))
    for _ in range(nudos):
        cx, cy = rng.random(), rng.random()
        s = rng.uniform(0.018, 0.04)
        dx = np.abs(x - cx)
        dx = np.minimum(dx, 1 - dx)
        dy = np.abs(y - cy)
        dy = np.minimum(dy, 1 - dy)
        r2 = (dx / 2.4) ** 2 + dy ** 2
        fase = fase + 2.6 * np.exp(-r2 / (2 * s * s))
        oscuro_k = np.maximum(oscuro_k, np.exp(-r2 / (2 * (s * 0.55) ** 2)))
    bandas = 0.5 + 0.5 * np.sin(2 * np.pi * fase)
    bandas = bandas ** 1.5
    t = np.clip(0.55 * bandas + 0.25 * (fib * 0.35 + 0.5) + 0.12 * med, 0, 1)
    col = mezcla(_col(claro), _col(oscuro), t)
    pr = sm(ruido(n, 0.2, rng, ax=34) , 1.5, 2.6) * poros
    col = col * (1 - 0.35 * pr[..., None])
    col = col * (1 - 0.45 * oscuro_k[..., None])
    if gastado > 0:
        col = mezcla(col, _col(claro) * 1.18, sm(ruido(n, 2.6, rng) + 0.3, 0.5, 1.6) * gastado)
    alt = 0.7 * bandas + 0.4 * fib - 0.8 * pr - 0.5 * oscuro_k
    return _empaqueta(nombre, col, alt)


def tex_hierro(n, seed=31):
    rng = np.random.default_rng(seed)
    g1, g2, g3 = ruido(n, 2.3, rng), ruido(n, 1.2, rng), ruido(n, 0.5, rng)
    base = _col((0.19, 0.19, 0.22)) * (1 + 0.22 * g1[..., None] + 0.10 * g3[..., None])
    martillo = np.abs(ruido(n, 1.3, rng))
    base = base * (1 + 0.20 * sm(0.5 - martillo, 0, 0.5)[..., None])
    orin = sm(ruido(n, 2.7, rng) * 0.6 + ruido(n, 1.1, rng) * 0.4, 0.45, 1.5)
    base = mezcla(base, _col((0.46, 0.25, 0.13)) * (1 + 0.2 * g2[..., None]), orin * 0.85)
    arañ = sm(0.05 - np.abs(ruido(n, 1.6, rng, ax=9)), 0, 0.05)
    base = base * (1 + 0.8 * arañ[..., None])
    return _empaqueta("Hierro", base, 0.6 * g2 + 0.5 * g3 - 1.2 * orin + 0.6 * sm(0.5 - martillo, 0, 0.5))


def tex_laton(n, seed=32):
    rng = np.random.default_rng(seed)
    g1, g2, g3 = ruido(n, 2.0, rng), ruido(n, 1.0, rng), ruido(n, 0.5, rng)
    col = _col((0.85, 0.64, 0.28)) * (1 + 0.10 * g1[..., None] + 0.05 * g3[..., None])
    col = mezcla(col, _col((0.55, 0.38, 0.14)), sm(g2, 0.6, 2.2) * 0.45)
    rayas = sm(0.05 - np.abs(ruido(n, 1.5, rng, ax=8)), 0, 0.05)
    col = col * (1 + 0.5 * rayas[..., None])
    return _empaqueta("Laton", col, 0.3 * g2 + 0.2 * g3)


def tex_cuerda(n, seed=33):
    rng = np.random.default_rng(seed)
    x, y = rejilla(n)
    fib = ruido(n, 0.9, rng, ax=3)
    g = ruido(n, 2.0, rng)
    fase = x * 28 + y * 5 + 0.25 * fib
    hebra = 0.5 + 0.5 * np.sin(2 * np.pi * fase)
    col = mezcla(_col((0.58, 0.44, 0.27)), _col((0.84, 0.70, 0.46)), np.clip(hebra * 0.8 + 0.1 * g, 0, 1))
    col = col * (1 + 0.1 * ruido(n, 0.5, rng)[..., None])
    return _empaqueta("Cuerda", col, hebra * 0.8 + fib * 0.2)


def tex_saco(n, seed=34):
    """Arpillera con el símbolo de la rueda del molino estampado (UV normalizada 0-1, no repetir)."""
    rng = np.random.default_rng(seed)
    x, y = rejilla(n)
    hilos = 70
    urd = 0.5 + 0.5 * np.sin(2 * np.pi * x * hilos)
    tra = 0.5 + 0.5 * np.sin(2 * np.pi * y * hilos)
    cuad = (np.floor(x * hilos) + np.floor(y * hilos)) % 2
    tej = np.where(cuad > 0, urd, tra)
    g1, g2 = ruido(n, 2.2, rng), ruido(n, 0.9, rng)
    col = mezcla(_col((0.60, 0.46, 0.28)), _col((0.80, 0.66, 0.44)), np.clip(0.3 + 0.5 * tej + 0.1 * g2, 0, 1))
    col = col * (1 + 0.08 * g1[..., None])
    # rueda estampada
    cx, cy = 0.5, 0.45
    r = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    ang = np.arctan2(y - cy, x - cx)
    aro = sm(0.020 - np.abs(r - 0.205), 0, 0.012)
    cubo = sm(0.048 - r, 0, 0.012)
    radios = sm(0.012 - np.abs(((ang * 8 / np.pi / 2) % 1.0) - 0.5) * r * 6.28 / 8 * 0 - 0.0, -0.01, 0.01)
    rad = np.abs(((ang + np.pi / 8) % (np.pi / 4)) - np.pi / 8) * r
    rad = sm(0.011 - rad, 0, 0.007) * (r < 0.2)
    dientes = sm(0.030 - np.abs(((ang * 12 / (2 * np.pi)) % 1.0 - 0.5) * 2 * 0.027 * 0 + (r - 0.235)), 0, 0.01)
    dient = (np.abs(((ang * 12 / (2 * np.pi)) % 1.0) - 0.5) < 0.30) * (np.abs(r - 0.232) < 0.028)
    estampa = np.clip(aro + cubo + rad + dient.astype(np.float32), 0, 1)
    estampa = estampa * (0.65 + 0.35 * sm(ruido(n, 0.6, rng) + 1.2, 0.6, 2.0))
    col = mezcla(col, _col((0.52, 0.20, 0.16)), estampa * 0.9)
    return _empaqueta("Saco", col, tej * 0.8 + g2 * 0.2 - estampa * 0.1)


def tex_cristal_farol(n=256, seed=35):
    rng = np.random.default_rng(seed)
    g = ruido(n, 2.0, rng)
    col = _col((1.0, 0.72, 0.30)) * (0.92 + 0.08 * g[..., None])
    return _empaqueta("CristalFarol", col, g)


def generar_todas(forzar=False):
    """Genera (o carga si ya existen) todas las texturas. Devuelve dict nombre -> Image."""
    imgs = {}
    hechas = {}

    def uno(nombre, f, *a, **k):
        ruta = os.path.join(DIR_TEX, nombre + ".png")
        if (not forzar) and os.path.exists(ruta):
            im = bpy.data.images.load(ruta)
            im.name = nombre
            im.colorspace_settings.name = "sRGB"
            im.pack()
            imgs[nombre] = im
        else:
            imgs[nombre] = f(*a, **k)

    uno("Piedra", tex_piedra, 1024)
    uno("Mortero", tex_mortero, 512)
    uno("MaderaViga", tex_madera, "MaderaViga", 1024, (0.20, 0.12, 0.07), (0.50, 0.33, 0.18), 10, 4, 21, 0.6, 0.3)
    uno("MaderaTabla", tex_madera, "MaderaTabla", 1024, (0.24, 0.15, 0.09), (0.58, 0.40, 0.23), 18, 3, 22, 0.5, 0.5)
    uno("MaderaMiel", tex_madera, "MaderaMiel", 1024, (0.46, 0.27, 0.12), (0.84, 0.58, 0.30), 9, 2, 23, 0.3, 0.7)
    uno("Hierro", tex_hierro, 1024)
    uno("Laton", tex_laton, 512)
    uno("Cuerda", tex_cuerda, 512)
    uno("Saco", tex_saco, 1024)
    uno("CristalFarol", tex_cristal_farol, 256)
    return imgs


# ---------------------------------------------------------------- materiales
def _n(nt, tipo, x=0, y=0, **props):
    nodo = nt.nodes.new(tipo)
    nodo.location = (x, y)
    for k, v in props.items():
        setattr(nodo, k, v)
    return nodo


def material(nombre, img, *, tile=1.0, rug=0.8, rug_var=0.12, metal=0.0, bump=0.4, bump_dist=0.01,
             tinte=True, moho=0.0, ao=0.45, borde=0.0, borde_col=(1.25, 1.15, 1.0), bevel_r=0.012,
             mult=(1.0, 1.0, 1.0), coat=0.0, hoja_uv=False):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _n(nt, "ShaderNodeOutputMaterial", 1500, 0)
    bsdf = _n(nt, "ShaderNodeBsdfPrincipled", 1200, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    uvn = _n(nt, "ShaderNodeUVMap", -900, 200)
    mp = _n(nt, "ShaderNodeMapping", -700, 200)
    mp.inputs["Scale"].default_value = (1.0 / tile, 1.0 / tile, 1.0 / tile)
    nt.links.new(uvn.outputs["UV"], mp.inputs["Vector"])
    tex = _n(nt, "ShaderNodeTexImage", -450, 200)
    tex.image = img
    tex.interpolation = "Cubic"
    tex.extension = "EXTEND" if hoja_uv else "REPEAT"
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    col = tex.outputs["Color"]

    # multiplicador fijo
    if tuple(mult) != (1.0, 1.0, 1.0):
        mx = _n(nt, "ShaderNodeMix", -200, 250, data_type="RGBA", blend_type="MULTIPLY")
        mx.inputs["Factor"].default_value = 1.0
        nt.links.new(col, mx.inputs[6])
        mx.inputs[7].default_value = (*mult, 1.0)
        col = mx.outputs[2]

    # tinte por vértice (R = valor, G = cálido/frío, B = musgo)
    musgo_f = None
    if tinte:
        at = _n(nt, "ShaderNodeAttribute", -700, -100, attribute_name="Tinte", attribute_type="GEOMETRY")
        sp = _n(nt, "ShaderNodeSeparateColor", -500, -100)
        nt.links.new(at.outputs["Color"], sp.inputs["Color"])
        # valor
        mv = _n(nt, "ShaderNodeMix", -200, 100, data_type="RGBA", blend_type="MULTIPLY")
        mv.inputs["Factor"].default_value = 1.0
        nt.links.new(col, mv.inputs[6])
        cv = _n(nt, "ShaderNodeCombineColor", -350, 20)
        nt.links.new(sp.outputs["Red"], cv.inputs["Red"])
        nt.links.new(sp.outputs["Red"], cv.inputs["Green"])
        nt.links.new(sp.outputs["Red"], cv.inputs["Blue"])
        nt.links.new(cv.outputs["Color"], mv.inputs[7])
        col = mv.outputs[2]
        # cálido/frío: (1+0.10w, 1, 1-0.14w) con w = (G-0.5)*2
        w = _n(nt, "ShaderNodeMath", -350, -60, operation="SUBTRACT")
        nt.links.new(sp.outputs["Green"], w.inputs[0])
        w.inputs[1].default_value = 0.5
        w2 = _n(nt, "ShaderNodeMath", -200, -60, operation="MULTIPLY")
        nt.links.new(w.outputs[0], w2.inputs[0])
        w2.inputs[1].default_value = 2.0
        cc = _n(nt, "ShaderNodeCombineColor", -50, -60)
        r_ = _n(nt, "ShaderNodeMath", -50, -140, operation="MULTIPLY_ADD")
        nt.links.new(w2.outputs[0], r_.inputs[0])
        r_.inputs[1].default_value = 0.10
        r_.inputs[2].default_value = 1.0
        b_ = _n(nt, "ShaderNodeMath", -50, -200, operation="MULTIPLY_ADD")
        nt.links.new(w2.outputs[0], b_.inputs[0])
        b_.inputs[1].default_value = -0.14
        b_.inputs[2].default_value = 1.0
        nt.links.new(r_.outputs[0], cc.inputs["Red"])
        cc.inputs["Green"].default_value = 1.0
        nt.links.new(b_.outputs[0], cc.inputs["Blue"])
        mw = _n(nt, "ShaderNodeMix", 100, 100, data_type="RGBA", blend_type="MULTIPLY")
        mw.inputs["Factor"].default_value = 1.0
        nt.links.new(col, mw.inputs[6])
        nt.links.new(cc.outputs["Color"], mw.inputs[7])
        col = mw.outputs[2]
        musgo_f = sp.outputs["Blue"]

    # musgo procedural (pintado: manchas verdes suaves, más densas hacia abajo y en juntas)
    if moho > 0 and musgo_f is not None:
        tc = _n(nt, "ShaderNodeTexCoord", -900, -400)
        nz = _n(nt, "ShaderNodeTexNoise", -700, -400, noise_dimensions="3D")
        nz.inputs["Scale"].default_value = 15.0
        nz.inputs["Detail"].default_value = 8.0
        nz.inputs["Roughness"].default_value = 0.62
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nz2 = _n(nt, "ShaderNodeTexNoise", -700, -560, noise_dimensions="3D")
        nz2.inputs["Scale"].default_value = 60.0
        nz2.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
        mfac = _n(nt, "ShaderNodeMath", -500, -420, operation="MULTIPLY")
        nt.links.new(musgo_f, mfac.inputs[0])
        mfac.inputs[1].default_value = moho
        rmp = _n(nt, "ShaderNodeMapRange", -350, -420)
        nt.links.new(nz.outputs["Fac"], rmp.inputs["Value"])
        rmp.inputs["From Min"].default_value = 0.47
        rmp.inputs["From Max"].default_value = 0.60
        mk0 = _n(nt, "ShaderNodeMath", -200, -420, operation="MULTIPLY")
        nt.links.new(rmp.outputs["Result"], mk0.inputs[0])
        nt.links.new(mfac.outputs[0], mk0.inputs[1])
        hue = _n(nt, "ShaderNodeMath", -200, -520, operation="SUBTRACT")
        hue.inputs[0].default_value = 1.35
        nt.links.new(tex.outputs["Alpha"], hue.inputs[1])
        mk = _n(nt, "ShaderNodeMath", -120, -470, operation="MULTIPLY", use_clamp=True)
        nt.links.new(mk0.outputs[0], mk.inputs[0])
        nt.links.new(hue.outputs[0], mk.inputs[1])
        mcol = _n(nt, "ShaderNodeMix", -50, -520, data_type="RGBA")
        mcol.inputs["Factor"].default_value = 0.6
        nt.links.new(nz2.outputs["Fac"], mcol.inputs["Factor"])
        mcol.inputs[6].default_value = (0.10, 0.17, 0.04, 1.0)
        mcol.inputs[7].default_value = (0.30, 0.38, 0.09, 1.0)
        mm = _n(nt, "ShaderNodeMix", 250, 100, data_type="RGBA")
        nt.links.new(mk.outputs[0], mm.inputs["Factor"])
        nt.links.new(col, mm.inputs[6])
        nt.links.new(mcol.outputs[2], mm.inputs[7])
        col = mm.outputs[2]
        # el musgo también suaviza la rugosidad y levanta relieve (se usa abajo)

    # desgaste de aristas + oclusión (pintura a mano: luz en cantos y suciedad en rincones)
    nrm_bevel = None
    if borde > 0 or bump > 0:
        bv = _n(nt, "ShaderNodeBevel", 250, -300, samples=4)
        bv.inputs["Radius"].default_value = bevel_r
        nrm_bevel = bv.outputs["Normal"]
    if borde > 0:
        geo = _n(nt, "ShaderNodeNewGeometry", 250, -450)
        dt = _n(nt, "ShaderNodeVectorMath", 450, -400, operation="DOT_PRODUCT")
        nt.links.new(nrm_bevel, dt.inputs[0])
        nt.links.new(geo.outputs["Normal"], dt.inputs[1])
        mr = _n(nt, "ShaderNodeMapRange", 650, -400)
        nt.links.new(dt.outputs["Value"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = 0.995
        mr.inputs["From Max"].default_value = 0.93
        fb = _n(nt, "ShaderNodeMath", 850, -400, operation="MULTIPLY")
        nt.links.new(mr.outputs["Result"], fb.inputs[0])
        fb.inputs[1].default_value = borde
        ml = _n(nt, "ShaderNodeMix", 900, 150, data_type="RGBA", blend_type="MULTIPLY")
        ml.inputs["Factor"].default_value = 1.0
        nt.links.new(col, ml.inputs[6])
        ml.inputs[7].default_value = (*borde_col, 1.0)
        mb = _n(nt, "ShaderNodeMix", 1050, 150, data_type="RGBA")
        nt.links.new(fb.outputs[0], mb.inputs["Factor"])
        nt.links.new(col, mb.inputs[6])
        nt.links.new(ml.outputs[2], mb.inputs[7])
        col = mb.outputs[2]
    if ao > 0:
        ac = _n(nt, "ShaderNodeAmbientOcclusion", 700, 300, samples=6)
        ac.inputs["Distance"].default_value = 0.16
        nt.links.new(col, ac.inputs["Color"])
        mo = _n(nt, "ShaderNodeMix", 950, 300, data_type="RGBA", blend_type="MULTIPLY")
        nt.links.new(ac.outputs["AO"], mo.inputs["Factor"])
        # factor = AO (1 = abierto); mezcla entre oscuro y color
        inv = _n(nt, "ShaderNodeMix", 950, 300, data_type="RGBA")
        nt.links.new(ac.outputs["AO"], inv.inputs["Factor"])
        inv.inputs[6].default_value = (1.0 - ao, 1.0 - ao * 0.95, 1.0 - ao * 0.85, 1.0)
        inv.inputs[7].default_value = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(col, mo.inputs[6])
        nt.links.new(inv.outputs[2], mo.inputs[7])
        mo.inputs["Factor"].default_value = 1.0
        # (se deja mo con factor 1: color * oscuridad)
        for l in list(nt.links):
            if l.to_node == mo and l.to_socket.name == "Factor":
                nt.links.remove(l)
        col = mo.outputs[2]
    nt.links.new(col, bsdf.inputs["Base Color"])

    # relieve desde el alfa de la imagen (+ aristas suavizadas por el nodo Bevel)
    if bump > 0:
        bp = _n(nt, "ShaderNodeBump", 900, -150)
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = bump_dist
        nt.links.new(tex.outputs["Alpha"], bp.inputs["Height"])
        nt.links.new(nrm_bevel, bp.inputs["Normal"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    elif nrm_bevel is not None:
        nt.links.new(nrm_bevel, bsdf.inputs["Normal"])

    # rugosidad variable con la altura (zonas gastadas, más pulidas)
    rv = _n(nt, "ShaderNodeMapRange", 700, -150)
    nt.links.new(tex.outputs["Alpha"], rv.inputs["Value"])
    rv.inputs["To Min"].default_value = max(rug - rug_var, 0.05)
    rv.inputs["To Max"].default_value = min(rug + rug_var, 1.0)
    nt.links.new(rv.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35 if metal < 0.3 else 0.6
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.35
    return m


def material_emisivo(nombre, img, color, fuerza, mezcla_img=0.35, rug=0.4, tile=1.0, transp=0.0):
    """Cristal de farol / llama: emisión cálida. `transp` > 0 mezcla con transparencia (se ve lo de dentro)."""
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _n(nt, "ShaderNodeOutputMaterial", 800, 0)
    bsdf = _n(nt, "ShaderNodeBsdfPrincipled", 300, 0)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rug
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = fuerza
    if img is not None:
        tex = _n(nt, "ShaderNodeTexImage", -200, 0)
        tex.image = img
        mp = _n(nt, "ShaderNodeMapping", -400, 0)
        mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
        uvn = _n(nt, "ShaderNodeUVMap", -600, 0)
        nt.links.new(uvn.outputs["UV"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        mx = _n(nt, "ShaderNodeMix", 100, 0, data_type="RGBA")
        mx.inputs["Factor"].default_value = mezcla_img
        mx.inputs[6].default_value = (*color, 1.0)
        nt.links.new(tex.outputs["Color"], mx.inputs[7])
        nt.links.new(mx.outputs[2], bsdf.inputs["Emission Color"])
    if transp > 0:
        tr = _n(nt, "ShaderNodeBsdfTransparent", 300, -250)
        mz = _n(nt, "ShaderNodeMixShader", 600, 0)
        mz.inputs["Fac"].default_value = 1.0 - transp
        nt.links.new(tr.outputs["BSDF"], mz.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mz.inputs[2])
        nt.links.new(mz.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m
