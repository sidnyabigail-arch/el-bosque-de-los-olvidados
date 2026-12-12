"""Kit v2 del interior del molino de Valdara (R1, ronda 2). Todo por código, sin servicios externos.

    ~/blender/blender -b --factory-startup --python molino_interior_v2.py -- [--vista ter,frontal,...] [--exporta]
        [--blend ruta.blend] [--fbx ruta.fbx] [--sin-gato]

Piezas en el marco de Unity del molino (ver base.py). El script construye cada pieza (rincon_palanca.py, muro.py,
mobiliario.py), las pasa a objetos con materiales pintados y, según las opciones, renderiza vistas de prueba y exporta el
.blend y el FBX. El FBX lo lee el constructor de Unity (Editor/SandboxBuilder.MolinoInteriorKit.cs) por nombre de pieza y por
clave de material (Mol*).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from base import *  # noqa: E402,F401,F403
import rincon_palanca as RP  # noqa: E402
import muro as MU  # noqa: E402

try:
    import mobiliario as MOB  # noqa: E402
except ImportError:
    MOB = None

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opcion(nombre, defecto=None):
    if nombre in ARGS:
        i = ARGS.index(nombre)
        if i + 1 < len(ARGS) and not ARGS[i + 1].startswith("--"):
            return ARGS[i + 1]
        return True
    return defecto


def construye():
    sc, col, IM = inicia()
    M = crea_materiales_vista(IM)
    RP.construye_palanca()
    MU.muro_sillares()
    MU.zocalo_y_solera()
    MU.muro_sillares(huecos=(), semilla=53, nombre="Muro_Sillares_Fondo", zw=13.875, y_top=2.6)
    MU.zocalo_y_solera(huecos=(), nombre="Muro_Zocalo_Fondo", zw=13.875, y_top=2.68)
    if MOB:
        MOB.construye_mobiliario()
    for pz in list(PIEZAS.values()):
        a_objeto(pz, col, M)
    return sc, col, M


def contexto(sc, col, M):
    """Suelo y muros de relleno SOLO para las vistas de prueba (prefijo VISTA_: vista() los borra al terminar)."""
    def caja(nombre, c, t, mat):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * t[0], v.co.y * t[1], v.co.z * t[2])) + B(c)
        me = bpy.data.meshes.new("VISTA_" + nombre)
        bm.to_mesh(me)
        bm.free()
        # B(c) ya es el centro en el marco de Blender; el tamaño va en ejes de Blender (x, −z→y, y→z)
        ob = bpy.data.objects.new("VISTA_" + nombre, me)
        sc.collection.objects.link(ob)
        me.materials.append(mat)
        return ob

    def t(x, y, z):          # tamaño dado en ejes de Unity → ejes de Blender
        return (x, z, y)
    mor, tab = M["MolMortero"], M["MolTabla"]
    caja("suelo", (0, -0.025, 3.9), t(7.6, 0.05, 7.8), tab)
    caja("muro_div_a", (-3.25, 1.6, 7.6), t(1.1, 3.2, 0.25), mor)
    caja("muro_div_b", (1.25, 1.6, 7.6), t(5.1, 3.2, 0.25), mor)
    caja("muro_div_c", (-2.0, 2.6, 7.6), t(1.4, 1.2, 0.25), mor)
    caja("muro_este", (3.925, 2.4, 3.8), t(0.25, 4.8, 8.0), mor)
    caja("muro_oeste", (-3.925, 2.4, 3.8), t(0.25, 4.8, 8.0), mor)
    caja("cuarto_fondo", (-2.0, 1.0, 8.4), t(1.4, 2.0, 0.1), mor)


VISTAS = {
    # nombre: (cámara, mira, lente, gato (x, z, yaw))
    "ter": ((-0.6, 2.05, 4.6), (1.2, 1.3, 7.4), 30, (0.9, 6.35, 200)),
    "frontal": ((1.15, 1.45, 4.9), (1.15, 1.45, 7.4), 34, None),
    "detalle": ((0.9, 1.5, 6.1), (0.95, 1.4, 7.4), 38, None),
    "compuerta": ((-2.3, 1.6, 5.2), (-2.0, 1.4, 7.5), 32, None),
    "alta": ((0.3, 3.0, 3.6), (0.6, 1.2, 7.4), 34, (0.9, 6.35, 200)),
}


def renderiza(sc, col, M, nombres, ancho=1280, alto=720, muestras=40):
    out = os.path.join(AQUI, "vistas")
    os.makedirs(out, exist_ok=True)
    gato = not opcion("--sin-gato")
    for n in nombres:
        cam, mira, lente, g = VISTAS[n]
        contexto(sc, col, M)
        luces = [(RP.LAMP + Vector((0.0, 0.0, -0.02)), 85.0, (1.0, 0.62, 0.27))]
        vista(sc, col, os.path.join(out, "%s.png" % n), cam, mira, lente=lente, luces=luces, ancho=ancho, alto=alto,
              muestras=muestras, gato=g if gato else None, relleno=float(opcion("--relleno", 150.0)))
        print("vista", n)


def estadisticas(col):
    filas, total = [], 0
    for ob in sorted(col.objects, key=lambda o: o.name):
        if ob.type != "MESH":
            continue
        n = tris(ob)
        total += n
        filas.append((ob.name, n, len(ob.data.materials)))
    for f in filas:
        print("%-26s %6d tris  %d mats" % f)
    print("TOTAL", total, "triángulos en", len(filas), "mallas")
    return total


if __name__ == "__main__":
    sc, col, M = construye()
    estadisticas(col)
    v = opcion("--vista")
    if v:
        renderiza(sc, col, M, list(VISTAS) if v is True or v == "todas" else v.split(","))
    if opcion("--exporta"):
        blend = opcion("--blend", os.path.join(AQUI, "valdara_molino_interior_v2.blend"))
        fbx = opcion("--fbx", os.path.join(AQUI, "fbx", "MolinoInterior_v2.fbx"))
        os.makedirs(os.path.dirname(fbx), exist_ok=True)
        exporta(col, blend, fbx)
        print("exportado", blend, fbx)
