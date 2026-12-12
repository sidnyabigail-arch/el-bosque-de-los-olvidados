"""Mesa de fichas de Lira (pueblo vivo, interacción 1): mesa baja, caja de fichas, fichas sueltas, registro abierto,
tintero con pluma y platillo, más la ficha móvil (la que el gato empuja) como malla aparte.

Para usar:  ~/blender/blender -b -t 6 -P modelar.py -- DESTINO
  DESTINO recibe PuebloVivoLira.fbx y PuebloVivoLira.png (el atlas de pintar.py). El .blend de la fuente y los renders de
  revisión quedan junto a este archivo (versión nueva en cada versión: PuebloVivoLira-v1.blend, nunca se sobrescribe una anterior).
Mismas herramientas de modelado que Art/Valdara/biblioteca/mobiliario-v1/modelar.py (biseles reales, torneados, sin
primitivas lisas); el frente mira a −Y en Blender y a −Z en Unity.
"""
from pathlib import Path
from math import sin, cos, pi, tau, radians
import sys, random, shutil, os
import bpy
from mathutils import Vector, Matrix

BASE = Path(__file__).resolve().parent
OUT = Path(sys.argv[sys.argv.index('--') + 1])
OUT.mkdir(exist_ok=True, parents=True)
REV = BASE / 'revision'
REV.mkdir(exist_ok=True)
VERSION = int(os.environ.get('MESA_VERSION', '1'))
rng = random.Random(55021)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
mats = {}
tex_names = ['Nogal', 'Hondura', 'Canto', 'Notas', 'Cartulina', 'CartulinaCorregida']
solid_names = ['Laton', 'SombraMetal', 'Cuero', 'Tinta', 'Violeta', 'Lacre', 'PlumaClara', 'PlumaOscura', 'Marfil', 'Vidrio']
colors = {'Nogal': (127, 79, 48), 'Hondura': (82, 49, 41), 'Canto': (191, 156, 104), 'Notas': (229, 211, 170),
          'Cartulina': (231, 215, 178), 'CartulinaCorregida': (231, 215, 178), 'Laton': (186, 142, 79),
          'SombraMetal': (111, 81, 52), 'Cuero': (126, 91, 61), 'Tinta': (46, 40, 52), 'Violeta': (133, 86, 149),
          'Lacre': (164, 62, 54), 'PlumaClara': (232, 222, 196), 'PlumaOscura': (118, 98, 76), 'Marfil': (221, 204, 158),
          'Vidrio': (94, 76, 62)}


def linear(c):
    t = c / 255
    return t / 12.92 if t <= .04045 else ((t + .055) / 1.055) ** 2.4


for key, col in colors.items():
    m = bpy.data.materials.new('Fichas' + key)
    m.diffuse_color = (*[linear(v) for v in col], 1)
    m.use_nodes = True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = m.diffuse_color
    m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = .74
    if key in tex_names:
        tex = m.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(BASE / 'texturas' / (key + '.png')))
        tex.image.pack()
        m.node_tree.links.new(tex.outputs['Color'], m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    mats[key] = m


class Fabricacion:
    def __init__(self):
        self.v = []; self.f = []; self.face_m = []; self.uv = []; self.xf = Matrix.Identity(4); self.keys = []

    def geom(self, verts, faces, mat, uvs=None):
        j = len(self.v)
        if mat not in self.keys:
            self.keys.append(mat)
        mi = self.keys.index(mat)
        vecs = [Vector(v) for v in verts]
        self.v.extend(tuple(self.xf @ v) for v in vecs)
        for k, f in enumerate(faces):
            self.f.append(tuple(j + i for i in f)); self.face_m.append(mi)
            if uvs:
                self.uv.append(uvs[k]); continue
            pts = [vecs[i] for i in f]; n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            idx = sorted(range(3), key=lambda i: abs(n[i]))[:2]
            idx.sort(key=lambda i: max(p[i] for p in pts) - min(p[i] for p in pts), reverse=True)
            self.uv.append([(p[idx[0]] * .94 + .14, p[idx[1]] * 2 + .21) for p in pts])

    def finish(self, name):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); me.update()
        ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
        uv = me.uv_layers.new(name='UVMap')
        for key in self.keys:
            me.materials.append(mats[key])
        for face, mi, coords in zip(me.polygons, self.face_m, self.uv):
            face.material_index = mi
            for li, coord in zip(face.loop_indices, coords):
                uv.data[li].uv = coord
        return ob


from contextlib import contextmanager


@contextmanager
def frame(x=0, y=0, z=0, angle=0, roll=0, pitch=0):
    old = B.xf
    B.xf = old @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(radians(angle), 4, 'Z') @ Matrix.Rotation(radians(roll), 4, 'Y') @ Matrix.Rotation(radians(pitch), 4, 'X')
    try:
        yield
    finally:
        B.xf = old


def box(x, y, z, w, d, h, mat, b=.012):
    # Barras y bloques con un bisel real que recoge la luz en los encuentros de carpintería.
    pos = (x, y, z); rad = (w / 2, d / 2, h / 2); b = min(b, min(rad) * .43)
    verts = []; faces = []; lookup = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                s = (sx, sy, sz)
                for axis in range(3):
                    lookup[s, axis] = len(verts); verts.append(tuple(pos[i] + s[i] * (rad[i] - (b if axis != i else 0)) for i in range(3)))
    for axis in range(3):
        for sign in (-1, 1):
            a = (axis + 1) % 3; c = (axis + 2) % 3
            face = []
            for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                s = [0] * 3; s[axis] = sign; s[a] = u; s[c] = v; face.append(lookup[tuple(s), axis])
            if sign < 0:
                face.reverse()
            faces.append(face)

    def orient(ids):
        a, b2, c = [Vector(verts[i]) for i in ids[:3]]
        if (b2 - a).cross(c - a).dot(sum((Vector(verts[i]) - Vector(pos) for i in ids), Vector()) / len(ids)) < 0:
            ids.reverse()
        return ids
    for (s, a), v in lookup.items():
        if a != 0:
            continue
        faces.append(orient([lookup[s, k] for k in range(3)]))
        for free in range(3):
            if s[free] > 0:
                continue
            t = list(s); t[free] = 1; t = tuple(t); p = (free + 1) % 3; q = (free + 2) % 3
            faces.append(orient([lookup[s, p], lookup[t, p], lookup[t, q], lookup[s, q]]))
    B.geom(verts, faces, mat)


def lathe(x, y, z, profile, mat, n=12):
    v = [(x + r * cos(t * tau / n), y + r * sin(t * tau / n), z + hh) for hh, r in profile for t in range(n)]
    f = [list(reversed(range(n)))]
    for j in range(len(profile) - 1):
        for i in range(n):
            f.append([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i])
    f.append(list(range((len(profile) - 1) * n, len(profile) * n))); B.geom(v, f, mat)


def tube(points, r, mat, n=6, close=False):
    pp = [Vector(p) for p in points]
    if close:
        pp.append(pp[0])
    verts = []; last = None
    for i, p in enumerate(pp):
        tangent = (pp[min(i + 1, len(pp) - 1)] - pp[max(0, i - 1)]).normalized()
        if last is None:
            base = tangent.orthogonal().normalized()
        else:
            base = (last - tangent * last.dot(tangent)).normalized()
        last = base; other = tangent.cross(base).normalized()
        for k in range(n):
            verts.append(tuple(p + r * (base * cos(tau * k / n) + other * sin(tau * k / n))))
    ff = [list(reversed(range(n)))]
    for j in range(len(pp) - 1):
        for k in range(n):
            ff.append([j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k])
    ff.append(list(range((len(pp) - 1) * n, len(pp) * n))); B.geom(verts, ff, mat)


def card(x, y, z, w, d, h, tex, angle=0, bevel=.0012):
    """Cartulina fina con la cara de arriba pintada (UV 0–1 de la celda) y el canto marfil."""
    with frame(x, y, z, angle):
        box(0, 0, 0, w, d, h, 'Marfil', bevel)
        top = h / 2
        B.geom([(-w / 2 + bevel, -d / 2 + bevel, top + .0003), (w / 2 - bevel, -d / 2 + bevel, top + .0003),
                (w / 2 - bevel, d / 2 - bevel, top + .0003), (-w / 2 + bevel, d / 2 - bevel, top + .0003)], [[0, 1, 2, 3]], tex,
               [[(0, 0), (1, 0), (1, 1), (0, 1)]])


def open_volume(x, y, z, w, d, orientation, pigment, engraving):
    with frame(x, y, z, orientation):
        for side, texture in [(-1, engraving), (1, 'Notas')]:
            with frame(side * w * .24, 0, .009, 0, side * -3):
                box(0, 0, 0, w * .517, d + .024, .015, pigment, .003)
            # Secciones combadas entre el lomo, el centro de la hoja y las esquinas.
            cols = [(0, .030), (.09, .052), (.26, .075), (.51, .077), (.75, .066), (1, .039)]
            verts = []
            for a, hh in cols:
                for t in (0, 1):
                    verts.append((side * (w * .494 * a + .003), (t - .5) * d, .010 + hh))
            faces = []; uv = []
            for i in range(len(cols) - 1):
                ix = [2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1]
                if side == -1:
                    ix.reverse()
                faces.append(ix); uv.append([((1 - cols[j // 2][0]) if side < 0 else cols[j // 2][0], j % 2) for j in ix])
            B.geom(verts, faces, texture, uv)
            for idx in (0, 1):
                for i in range(len(cols) - 1):
                    a = verts[2 * i + idx]; b = verts[2 * (i + 1) + idx]
                    B.geom([a, b, (b[0], b[1], .018), (a[0], a[1], .018)], [[0, 1, 2, 3] if ((idx == 1) ^ (side > 0)) else [3, 2, 1, 0]], 'Canto')
            a, b = verts[-2:]
            B.geom([a, b, (b[0], b[1], .018), (a[0], a[1], .018)], [[3, 2, 1, 0] if side > 0 else [0, 1, 2, 3]], 'Canto')
        tube([(0, -d / 2 - .01, .016), (0, -d * .34, .030), (0, d / 2, .029)], .009, 'Cuero')
        # La cinta marcapáginas: cae por el borde de delante.
        tube([(.02, -d * .1, .090), (.03, -d * .5, .05), (.035, -d * .5 - .06, .012)], .0035, 'Violeta', 5)


TOP = .665  # cara de arriba del tablero (m)


def mesa():
    # ---------- Armazón: patas torneadas como las de la mesa de cotejo, travesaños y cajón ----------
    for x in (-.425, .425):
        for y in (-.225, .225):
            lathe(x, y, 0, [(0, .034), (.014, .047), (.03, .044), (.046, .032), (.07, .03), (.09, .04), (.108, .033),
                            (.2, .029), (.26, .037), (.278, .045), (.296, .042), (.31, .034), (.4, .031), (.5, .033), (.55, .04)], 'Nogal')
            box(x, y, .595, .1, .1, .1, 'Nogal')
    for x in (-.425, .425):
        box(x, 0, .165, .035, .41, .038, 'Nogal', .006)
    box(0, .02, .165, .84, .04, .042, 'Nogal', .006)
    for y in (-.225, .225):
        box(0, y, .595, .76, .056, .098, 'Hondura')
        box(0, y + (-.03 if y < 0 else .03), .603, .75, .012, .066, 'Nogal', .004)
    for x in (-.425, .425):
        box(x, 0, .595, .056, .4, .098, 'Hondura')
    # Cajón de delante con su tirador de latón.
    box(0, -.263, .590, .5, .016, .074, 'Nogal', .004)
    box(0, -.2715, .592, .43, .003, .052, 'Canto', .001)
    lathe(0, -.2795, .590, [(0, .0), (.004, .016), (.012, .018), (.02, .012)], 'Laton', 10)
    # ---------- Tablero: bastidor oscuro y cuatro tablas, igual que la mesa de cotejo ----------
    box(0, 0, .636, 1.0, .6, .03, 'Hondura', .01)
    for j in range(4):
        box(0, (j - 1.5) * .148, .6535, 1.02, .147, .024, 'Nogal', .004)
    # ---------- Caja de fichas (izquierda): paredes, tapa levantada, fichas de pie con pestañas ----------
    with frame(-.30, .09, TOP, 3):
        box(0, 0, .007, .35, .17, .014, 'Hondura', .004)
        for sx in (-1, 1):
            box(sx * .169, 0, .055, .012, .17, .082, 'Nogal', .003)
        for sy in (-1, 1):
            box(0, sy * .079, .055, .35, .012, .082, 'Nogal', .003)
        # Latón del frente: portaetiqueta con su tarjeta, y esquineros.
        box(0, -.0875, .062, .105, .005, .035, 'Laton', .0015)
        box(0, -.0905, .062, .084, .003, .024, 'Marfil', .001)
        for sx in (-1, 1):
            box(sx * .172, -.087, .095, .012, .006, .02, 'Laton', .002)
        # 28 fichas de pie, con holgura y distinta altura. Las pestañas de color marcan las ya revisadas.
        for i in range(28):
            x = -.150 + i * .0108 + rng.uniform(-.001, .001)
            top = .098 + rng.uniform(-.008, .006) + (.004 if i % 5 == 0 else 0)
            with frame(x, rng.uniform(-.006, .006), .016 + (top - .016) / 2, 0, rng.uniform(-5, 5)):
                box(0, 0, 0, .0036, .148, top - .016, 'Marfil', .0007)
            if i % 4 == 1:
                with frame(x, -.056, top + .0035, 0, 0):
                    box(0, 0, 0, .0038, .032, .014, ['Violeta', 'Lacre', 'Laton'][i // 4 % 3], .0006)
        # Tapa abierta hacia atrás, con bisagras de latón.
        with frame(0, .086, .097, 0, 0, -132):
            box(0, -.085, .0, .352, .17, .012, 'Nogal', .003)
        for sx in (-.12, .12):
            box(sx, .089, .1, .034, .01, .012, 'Laton', .002)
    # ---------- Fichas sueltas, en abanico, delante a la izquierda del centro ----------
    for i, (x, y, a) in enumerate([(-.025, -.065, 14), (.015, -.088, 3), (.058, -.07, -11), (.095, -.104, -4), (.0, -.045, 20)]):
        card(x, y, TOP + .003 + i * .0045, .17, .11, .004, 'Cartulina', a)
    # ---------- Registro abierto, detrás a la derecha del centro ----------
    open_volume(.10, .15, TOP, .43, .27, 6, 'Cuero', 'Notas')
    # ---------- Tintero con pluma, en la esquina de atrás ----------
    lathe(.405, .21, TOP, [(0, .0), (0, .038), (.004, .043), (.026, .042), (.04, .036), (.048, .026), (.056, .022)], 'Vidrio', 14)
    lathe(.405, .21, TOP + .054, [(0, .026), (.003, .03), (.012, .03), (.014, .024)], 'Laton', 14)
    tube([(.405, .21, TOP + .05), (.377, .195, TOP + .12), (.337, .173, TOP + .19)], .0028, 'PlumaOscura', 5)
    for dx, dz, col in [(.0, .0, 'PlumaClara'), (.014, -.014, 'PlumaClara'), (-.012, .018, 'PlumaOscura')]:
        tube([(.351 + dx, .181 + dx * .5, TOP + .146 + dz), (.330 + dx, .168, TOP + .19 + dz), (.323 + dx, .158, TOP + .24 + dz)], .0048, col, 6)
    # ---------- Platillo de latón para las fichas apartadas (esquina delantera derecha) ----------
    lathe(.385, -.165, TOP, [(0, 0), (0, .072), (.006, .082), (.016, .088), (.024, .086), (.023, .080), (.010, .070), (.008, 0)], 'Laton', 24)
    lathe(.385, -.165, TOP + .009, [(0, 0), (0, .064), (.002, .066), (.003, 0)], 'Cuero', 24)


def ficha_movil():
    # Cartulina corregida: se mueve sola en Unity (cae de la mesa, pasa a la mano de Lira, va al platillo).
    card(0, 0, 0, .17, .11, .004, 'CartulinaCorregida', 0)


ESCABEL = .34  # altura a la que pisa Lira (m): así sus hombros quedan a la altura del tablero


def escabel():
    # Escalón de biblioteca de la propia Lira: cuatro patas torneadas algo abiertas, travesaños, tabla biselada
    # y un cojín violeta raso con tachuelas de latón.
    for sx in (-1, 1):
        for sy in (-1, 1):
            with frame(sx * .15, sy * .108, 0, 0, -sx * 4, sy * 4):
                lathe(0, 0, 0, [(0, .02), (.012, .029), (.028, .026), (.045, .018), (.12, .019), (.15, .027), (.17, .019),
                                (.25, .023), (.30, .03)], 'Nogal')
    for sx in (-1, 1):
        box(sx * .154, 0, .095, .024, .22, .026, 'Hondura', .004)
    box(0, 0, .095, .31, .024, .026, 'Hondura', .004)
    box(0, 0, .298, .35, .25, .022, 'Hondura', .004)
    box(0, 0, .318, .38, .28, .024, 'Nogal', .008)
    box(0, 0, ESCABEL - .005, .31, .21, .012, 'Violeta', .005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lathe(sx * .142, sy * .093, ESCABEL - .001, [(0, .009), (.003, .007), (.004, .0)], 'Laton', 8)


def atlas_final(ob):
    tex = BASE / 'texturas' / 'PuebloVivoLira.png'
    key = 'PuebloVivoLira'
    if key not in mats:
        m = bpy.data.materials.new(key); m.use_nodes = True
        node = m.node_tree.nodes.new('ShaderNodeTexImage'); node.image = bpy.data.images.load(str(tex)); node.image.pack()
        m.node_tree.links.new(node.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
        mats[key] = m
        shutil.copy2(tex, OUT / tex.name)
    uv = ob.data.uv_layers.active
    for face in ob.data.polygons:
        slot = ob.data.materials[face.material_index].name.removeprefix('Fichas')
        if slot in tex_names:
            index = tex_names.index(slot); x, y = index % 4, index // 4
            coords = [tuple(uv.data[i].uv) for i in face.loop_indices]
            us = [u for u, v in coords]; vs = [v for u, v in coords]
            from math import floor
            for i, (u, v) in zip(face.loop_indices, coords):
                uu = (u - min(us)) / max(.001, max(us) - min(us)) if floor(min(us)) != floor(max(us)) else u - floor(min(us))
                vv = (v - min(vs)) / max(.001, max(vs) - min(vs)) if floor(min(vs)) != floor(max(vs)) else v - floor(min(vs))
                if slot in ('Notas', 'Cartulina', 'CartulinaCorregida'):
                    uu, vv = u, v
                uv.data[i].uv = ((x + .014 + .972 * uu) / 4, (3 - y + .014 + .972 * vv) / 4)
        else:
            index = len(tex_names) + solid_names.index(slot); xx = ((index % 4) + .5) / 4; yy = 1 - ((index // 4) + .5) / 4
            for i in face.loop_indices:
                uv.data[i].uv = (xx, yy)
        face.material_index = 0
    ob.data.materials.clear(); ob.data.materials.append(mats[key])


def make(name, build):
    global B
    B = Fabricacion(); build(); ob = B.finish(name)
    atlas_final(ob)
    low = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]
    high = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
    print('[pueblo-vivo-lira]', name, 'ancho×fondo×alto', tuple(round(high[i] - low[i], 3) for i in range(3)),
          'triángulos', sum(len(p.vertices) - 2 for p in ob.data.polygons), flush=True)
    return ob


mesa_ob = make('MesaFichas', mesa)
ficha_ob = make('FichaMovil', ficha_movil)
escabel_ob = make('Escabel', escabel)


def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def light(name, at, color, energy, size):
    dat = bpy.data.lights.new(name, 'AREA'); dat.color = color; dat.energy = energy; dat.shape = 'DISK'; dat.size = size
    ob = bpy.data.objects.new(name, dat); scene.collection.objects.link(ob); ob.location = at; aim(ob, (0, 0, .6))


def shot_setup():
    world = bpy.data.worlds.new('Taller'); world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.47, .43, .39, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = .58; scene.world = world
    light('Luz del taller', (-3, -4, 6), (1, .86, .69), 330, 4)
    light('Luz del papel', (4, -1.5, 4), (.84, .89, 1), 130, 4)
    light('Canto superior', (2, 4, 5), (1, .82, .62), 200, 3)
    camera = bpy.data.cameras.new('Cámara de pieza'); camera.type = 'ORTHO'
    ob = bpy.data.objects.new('Cámara de pieza', camera); scene.collection.objects.link(ob); scene.camera = ob
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 10; scene.cycles.use_denoising = True
    scene.render.threads_mode = 'FIXED'; scene.render.threads = 6
    scene.render.film_transparent = True
    scene.render.resolution_x = 900; scene.render.resolution_y = 900; scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'
    return ob


def render(name, direction, dim, center):
    scene.camera.location = Vector(center) + Vector(direction) * 7; aim(scene.camera, center)
    scene.camera.data.ortho_scale = dim; scene.render.filepath = str(REV / name)
    bpy.ops.render.render(write_still=True)


# La ficha móvil se pone sobre el borde de delante de la mesa para la vista de revisión (en Unity la coloca el constructor).
ficha_ob.location = (.06, -.235, TOP + .003)
escabel_ob.location = (.22, .43, 0)
shot = shot_setup()
render('MesaFichas-v%d.png' % VERSION, (-.55, -1, .62), 1.55, (0, 0, .45))
render('MesaFichas-v%d-frente.png' % VERSION, (0, -1, .12), 1.55, (0, 0, .45))
render('MesaFichas-v%d-cenital.png' % VERSION, (0, -.02, 1), 1.35, (0, 0, .5))
render('MesaFichas-v%d-detalle.png' % VERSION, (-.35, -1, .52), .62, (-.04, 0, .74))
# El escabel solo, por detrás de la mesa (que lo taparía desde delante).
render('MesaFichas-v%d-escabel.png' % VERSION, (.7, 1, .5), .75, (.22, .43, .2))

# Exportación: las dos mallas en un FBX, con el frente de la mesa a −Z en Unity (mismo giro que el mobiliario).
ficha_ob.location = (0, 0, 0)
escabel_ob.location = (0, 0, 0)
for ob in (mesa_ob, ficha_ob, escabel_ob):
    ob.data.transform(Matrix.Rotation(pi, 4, 'Z'))
bpy.ops.object.select_all(action='DESELECT')
for ob in (mesa_ob, ficha_ob, escabel_ob):
    ob.select_set(True)
bpy.context.view_layer.objects.active = mesa_ob
bpy.ops.export_scene.fbx(filepath=str(OUT / 'PuebloVivoLira.fbx'), use_selection=True, object_types={'MESH'},
                         apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_space_transform=True,
                         mesh_smooth_type='FACE', bake_anim=False, path_mode='STRIP')
# Fuente de trabajo: versión nueva cada vez.
for ob in (mesa_ob, ficha_ob, escabel_ob):
    ob.data.transform(Matrix.Rotation(pi, 4, 'Z'))
ficha_ob.location = (.06, -.235, TOP + .003)
escabel_ob.location = (.22, .43, 0)
bpy.ops.wm.save_as_mainfile(filepath=str(BASE / ('PuebloVivoLira-v%d.blend' % VERSION)), compress=True)
