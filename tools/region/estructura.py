#!/usr/bin/env python3
# Uso: estructura.py <región> [tabla]
#
# La estructura de una región: si sus piezas están hechas para jugarse por todos lados o solo para la vista de la
# pintura. Es el bloque «estructura» de auditoria.sh (que la llama sin «tabla»); con «tabla» imprime además las
# cifras de cada pieza con forma de edificio y de cada pieza a escuadra, para ver por qué falla una.
# No abre Unity: mide en Blender (con caché por archivo) los FBX que usa la escena, los de REGION_FBX_DESTINO, y lee
# la escena guardada. Si los de Art (REGION_FBX_ORIGEN) son otros, lo dice en «FBX sin integrar».
#
# Salida, una línea por dato, con el campo de tipo delante (auditoria.sh la convierte en sus líneas ✓/✗):
#   LINEA <nombre> <valor> <mínimo> <pasa 0/1> <nota>     DETALLE <texto>     INFO <texto>     AVISO <texto>
#
# Las cifras y sus criterios (paredes: caras a plomo, normal a menos de 5° de la horizontal):
#   familias      picos del histograma de paredes por acimut (módulo 180°), con su masa (fracción del área de
#                 pared a ±4° del pico). La familia principal es la de más masa.
#   a escuadra    pieza con paredes planas (los picos suman ≥ 60 % del área), con familia perpendicular a la
#                 principal (±5°, ≥ 10 %) y como mucho un 15 % de pared fuera de esas dos direcciones.
#   eje           cuánto se aparta la familia principal de los ejes de la propia pieza (módulo 90°). Si pasa de 5°,
#                 el giro de la pieza está metido en la malla: se modeló girada para la vista de la pintura.
#   edificio      huella ≥ 2 m, alto ≥ 1,8 m, ≥ 6 m² de pared a plomo, pared ≥ 40 % del contorno por el alto
#                 (cerrada, no un toldo, una pasarela o un árbol), picos ≥ 75 % y los dos mayores ≥ 50 %.
#                 Rocas, troncos y raíces tienen la pared repartida en todas direcciones y no llegan.
#   fuera         en un edificio, área de pared en familias que se apartan más de 5° de la principal y de su
#                 perpendicular. Más de un 15 %: sus paredes no forman ángulo recto (cizallado, trapecio...).
#   fondo         en un edificio, lo que mide en la dirección de su familia principal (ancho: la otra).
import filecmp
import glob
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
PROYECTO = os.path.join(RAIZ, "ElBosque")
CACHE = os.path.join(PROYECTO, "Library", "auditoria-estructura")
BLENDER = os.environ.get("BLENDER", os.path.expanduser("~/blender/blender"))
MEDIDOR = os.path.join(AQUI, "estructura_blender.py")
MODELOS = (".fbx", ".obj", ".blend", ".dae", ".3ds", ".max", ".gltf", ".glb")
PRIMITIVAS = "0000000000000000e000000000000000"
HUELLA_VUELTA = 2.5          # piezas a las que vuelta.sh da la vuelta
VERTICES_FUNDIDA = 8000      # una malla generada con más vértices que esto no es una pieza: son muchas cosas juntas
HUELLA_FUNDIDA = 25.0        # ni una de más de 25 m de huella, salvo el terreno, el fondo, el agua y la bóveda
PIVOTE_LEJOS = 3.0


def salida(tipo, *campos):
    print("\t".join([tipo] + [str(c) for c in campos]))


def angdiff(a, b, periodo):
    d = abs(a - b) % periodo
    return min(d, periodo - d)


# ------------------------------------------------------------------ región
def carga_region(nombre):
    """Variables del .env de la región, cargado con comun.sh como lo hacen los demás guiones."""
    nombres = ("REGION_ESCENA", "REGION_FBX_ORIGEN", "REGION_FBX_DESTINO", "REGION_FBX_PATRON", "REGION_TERRENO", "REGION_VISTA",
               "REGION_COMPARACION", "REGION_VISTAS")
    guion = 'source "$1/comun.sh" >/dev/null; carga_region "$2" >&2 || exit 2; for v in %s; do printf "%%s=%%s\\0" "$v" "${!v}"; done' % " ".join(nombres)
    r = subprocess.run(["bash", "-c", guion, "_", AQUI, nombre], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr.strip() or "No puedo cargar la región %s" % nombre)
    return dict(par.split("=", 1) for par in r.stdout.split("\0") if "=" in par)


# ------------------------------------------------------------------ piezas de los FBX (Blender, con caché)
def mide_fbx(rutas):
    """Medidas crudas de cada pieza (estructura_blender.py), guardadas por archivo según su fecha, su tamaño y la
    versión del medidor: la primera vez tarda lo que tarde Blender; después, nada."""
    os.makedirs(CACHE, exist_ok=True)
    version = hashlib.md5(open(MEDIDOR, "rb").read()).hexdigest()[:10]
    clave = {}
    for r in rutas:
        st = os.stat(r)
        clave[r] = os.path.join(CACHE, hashlib.md5(("%s|%d|%d|%s" % (os.path.realpath(r), st.st_mtime_ns, st.st_size, version)).encode()).hexdigest() + ".jsonl")
    faltan = [r for r in rutas if not os.path.exists(clave[r])]
    if faltan:
        if not os.access(BLENDER, os.X_OK):
            raise RuntimeError("no encuentro Blender en %s (define BLENDER)" % BLENDER)
        p = subprocess.run([BLENDER, "--background", "--factory-startup", "--python", MEDIDOR, "--"] + faltan,
                           capture_output=True, text=True)
        por_fbx = {os.path.basename(r): [] for r in faltan}
        for linea in p.stdout.splitlines():
            if linea.startswith("PIEZA\t"):
                d = json.loads(linea.split("\t", 1)[1])
                por_fbx.setdefault(d["fbx"], []).append(linea.split("\t", 1)[1])
        for r in faltan:
            filas = por_fbx.get(os.path.basename(r), [])
            if not filas:
                raise RuntimeError("Blender no sacó ninguna pieza de %s" % r)
            with open(clave[r] + ".tmp", "w") as f:
                f.write("\n".join(filas) + "\n")
            os.replace(clave[r] + ".tmp", clave[r])
    piezas = []
    for r in rutas:
        piezas += [json.loads(l) for l in open(clave[r]) if l.strip()]
    return piezas, len(faltan)


def perimetro(env):
    return sum(math.dist(env[i], env[(i + 1) % len(env)]) for i in range(len(env))) if len(env) > 2 else 0.0


def analiza(p):
    """Familias de paredes de una pieza y las cifras de la cabecera."""
    h = p["vert_area"]
    f = [h[i] + h[i + 180] for i in range(180)]
    V = sum(f)
    p.update(V=V, picos=[], A=None, eje=None, cp=0.0, perp=0.0, fuera=0.0, desvio=0.0, escuadra=False, edificio=False,
             ancho=None, fondo=None, huella=max(p["dx"], p["dy"]))
    if V < 0.3:
        return p
    k = (0.25, 0.5, 1.0, 0.5, 0.25)
    s = [sum(f[(i + j - 2) % 180] * k[j] for j in range(5)) for i in range(180)]
    picos = []
    for i in sorted(range(180), key=lambda i: -s[i]):
        if s[i] <= 0:
            break
        if any(angdiff(i, q["i"], 180) < 8 for q in picos) or s[i] < s[(i - 1) % 180] or s[i] < s[(i + 1) % 180]:
            continue
        m = sum(f[(i + j) % 180] for j in range(-4, 5))
        if m < 0.08 * V:
            continue
        ang = (sum(f[(i + j) % 180] * (i + j + 0.5) for j in range(-4, 5)) / m) % 180.0
        picos.append(dict(i=i, a=ang, m=m / V))
    if not picos:
        return p
    A = max(picos, key=lambda q: q["m"])["a"]
    sep = lambda q: angdiff(q["a"], A, 180)
    fuera = [q for q in picos if min(sep(q), abs(sep(q) - 90)) > 5]
    p.update(picos=picos, A=A, eje=angdiff(A, p["ejex"] % 180.0, 90), cp=sum(q["m"] for q in picos),
             perp=sum(q["m"] for q in picos if abs(sep(q) - 90) <= 5), fuera=sum(q["m"] for q in fuera),
             desvio=max([min(sep(q), abs(sep(q) - 90)) for q in fuera], default=0.0))
    u = (math.cos(math.radians(A)), math.sin(math.radians(A)))
    pu = [x * u[0] + y * u[1] for x, y in p["envolvente"]]
    pv = [-x * u[1] + y * u[0] for x, y in p["envolvente"]]
    eu, ev = max(pu) - min(pu), max(pv) - min(pv)
    contorno = perimetro(p["envolvente"]) * p["dz"]
    dos = sum(sorted((q["m"] for q in picos), reverse=True)[:2])
    p.update(ancho=max(eu, ev), fondo=eu, lleno=V / contorno if contorno else 0.0,
             escuadra=p["cp"] >= 0.6 and p["perp"] >= 0.10 and p["fuera"] <= 0.15 and V >= 0.5,
             edificio=(p["huella"] >= 2.0 and p["dz"] >= 1.8 and V >= 6.0 and contorno > 0 and V / contorno >= 0.4
                       and p["cp"] >= 0.75 and dos >= 0.5))
    return p


# ------------------------------------------------------------------ escena guardada (sin Unity)
DOC = re.compile(r"^--- !u!(\d+) &(-?\d+)( stripped)?[^\n]*$", re.M)
TRES = r"\{x: ([-\d.eE+]+), y: ([-\d.eE+]+), z: ([-\d.eE+]+)\}"
CUATRO = r"\{x: ([-\d.eE+]+), y: ([-\d.eE+]+), z: ([-\d.eE+]+), w: ([-\d.eE+]+)\}"


def texto_yaml(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] == "'":
        return s[1:-1].replace("''", "'")
    if len(s) >= 2 and s[0] == s[-1] == '"':
        esc = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "/": "/", "0": "\0"}
        return re.sub(r'\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|.)',
                      lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] in "xuU" and len(m.group(1)) > 1 else esc.get(m.group(1), m.group(1)),
                      s[1:-1])
    return s


def documentos(texto):
    marcas = list(DOC.finditer(texto))
    for n, m in enumerate(marcas):
        fin = marcas[n + 1].start() if n + 1 < len(marcas) else len(texto)
        yield m.group(1), m.group(2), bool(m.group(3)), texto[m.end():fin]


def campo(cuerpo, patron):
    m = re.search(patron, cuerpo, re.M)
    return m.groups() if m else None


_guids = None


def guids():
    global _guids
    if _guids is None:
        _guids = {}
        for meta in glob.glob(os.path.join(PROYECTO, "Assets", "**", "*.meta"), recursive=True):
            try:
                with open(meta, errors="ignore") as f:
                    cabeza = f.read(300)
            except OSError:
                continue
            g = re.search(r"^guid: ([0-9a-f]{32})", cabeza, re.M)
            if g:
                _guids[g.group(1)] = meta[:-5]
    return _guids


def mallas_de(texto):
    """Mallas (clase 43) de un .asset o de la propia escena: nombre, vértices, centro y tamaño locales."""
    out = {}
    for cls, fid, _, b in documentos(texto):
        if cls != "43":
            continue
        n = campo(b, r"^  m_Name: (.*)$")
        c = campo(b, r"m_Center: " + TRES)
        e = campo(b, r"m_Extent: " + TRES)
        v = campo(b, r"m_VertexCount: (\d+)")
        out[fid] = dict(nombre=texto_yaml(n[0]) if n else "?", verts=int(v[0]) if v else 0,
                        centro=[float(x) for x in c] if c else [0.0] * 3, tam=[2 * float(x) for x in e] if e else [0.0] * 3)
    return out


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qrot(q, v):
    x, y, z = qmul(qmul(q, (v[0], v[1], v[2], 0.0)), (-q[0], -q[1], -q[2], q[3]))[:3]
    return (x, y, z)


def lee_escena(ruta):
    texto = open(ruta, encoding="utf-8", errors="ignore").read()
    go, tr, padre_de, mf, rend, col = {}, {}, {}, {}, {}, []
    for cls, fid, stripped, b in documentos(texto):
        if stripped:
            continue
        if cls == "1":
            n = campo(b, r"^  m_Name: (.*)$")
            a = campo(b, r"^  m_IsActive: (\d)")
            go[fid] = dict(nombre=texto_yaml(n[0]) if n else "?", activo=(a is None or a[0] == "1"))
        elif cls in ("4", "224"):
            g = campo(b, r"m_GameObject: \{fileID: (-?\d+)\}")
            f = campo(b, r"m_Father: \{fileID: (-?\d+)\}")
            p = campo(b, r"m_LocalPosition: " + TRES)
            r = campo(b, r"m_LocalRotation: " + CUATRO)
            s = campo(b, r"m_LocalScale: " + TRES)
            if g:
                tr[g[0]] = dict(fid=fid, padre=f[0] if f else "0", pos=[float(x) for x in p] if p else [0.0] * 3,
                                rot=[float(x) for x in r] if r else [0.0, 0.0, 0.0, 1.0], esc=[float(x) for x in s] if s else [1.0] * 3)
        elif cls == "33":
            g = campo(b, r"m_GameObject: \{fileID: (-?\d+)\}")
            m = campo(b, r"m_Mesh: \{fileID: (-?\d+)(?:, guid: ([0-9a-f]+))?")
            if g and m:
                mf[g[0]] = (m[0], m[1])
        elif cls in ("23", "137", "212", "120", "96", "199", "218", "102", "1971053207"):
            g = campo(b, r"m_GameObject: \{fileID: (-?\d+)\}")
            e = campo(b, r"^  m_Enabled: (\d)")
            if g and (e is None or e[0] == "1"):
                rend.setdefault(g[0], set()).add(cls)
        elif cls in ("64", "65", "135", "136"):
            g = campo(b, r"m_GameObject: \{fileID: (-?\d+)\}")
            t = campo(b, r"^  m_IsTrigger: (\d)")
            e = campo(b, r"^  m_Enabled: (\d)")
            if g and (t is None or t[0] == "0") and (e is None or e[0] == "1"):
                col.append(g[0])
    go_de_tr = {t["fid"]: g for g, t in tr.items()}
    for g, t in tr.items():
        padre_de[g] = go_de_tr.get(t["padre"])
    hijos = {}
    for g, pg in padre_de.items():
        hijos.setdefault(pg, []).append(g)

    memo = {}

    def mundo(g):
        """Posición, giro y escala en el mundo (sin cizalla: la escala del padre se aplica por ejes)."""
        if g in memo:
            return memo[g]
        t = tr.get(g)
        if t is None:
            return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0))
        pg = padre_de.get(g)
        if pg is None:
            r = (tuple(t["pos"]), tuple(t["rot"]), tuple(t["esc"]))
        else:
            pp, pr, ps = mundo(pg)
            lp = qrot(pr, [t["pos"][i] * ps[i] for i in range(3)])
            r = (tuple(pp[i] + lp[i] for i in range(3)), qmul(pr, tuple(t["rot"])), tuple(ps[i] * t["esc"][i] for i in range(3)))
        memo[g] = r
        return r

    activo_memo = {}

    def activo(g):
        if g in activo_memo:
            return activo_memo[g]
        r = go.get(g, {}).get("activo", True) and (padre_de.get(g) is None or activo(padre_de[g]))
        activo_memo[g] = r
        return r

    visible_memo = {}

    def visible(g):
        if g not in visible_memo:
            visible_memo[g] = bool(rend.get(g)) or any(visible(h) for h in hijos.get(g, []))
        return visible_memo[g]

    G = guids()
    assets = {}
    propias = None
    fbx, generadas = [], []
    for g, (fid, guid) in mf.items():
        if not activo(g) or "23" not in rend.get(g, set()) or fid == "0":
            continue
        if guid == PRIMITIVAS:
            continue
        ruta = G.get(guid, "") if guid else ""
        if ruta.lower().endswith(MODELOS):
            fbx.append((guid, fid, g))
            continue
        if guid:
            if ruta not in assets:
                try:
                    t = open(ruta, encoding="utf-8", errors="ignore").read() if ruta else ""
                except OSError:
                    t = ""
                assets[ruta] = mallas_de(t) if t.startswith("%YAML") else {}
            malla = assets[ruta].get(fid)
            origen = os.path.basename(ruta) or guid
        else:
            if propias is None:
                propias = mallas_de(texto)
            malla = propias.get(fid)
            origen = "dentro de la escena"
        if malla is None:
            malla = dict(nombre="?", verts=0, centro=[0.0] * 3, tam=[0.0] * 3)
        pos, _, esc = mundo(g)
        ex, ez = abs(esc[0]), abs(esc[2])
        generadas.append(dict(clave=(guid, fid), objeto=go.get(g, {}).get("nombre", "?"), malla=malla["nombre"], verts=malla["verts"],
                              huella=max(malla["tam"][0] * ex, malla["tam"][2] * ez),
                              pivote=math.hypot(malla["centro"][0] * ex, malla["centro"][2] * ez),
                              en_origen=max(abs(c) for c in pos) < 0.01, origen=origen))
    invisibles = [g for g in col if activo(g) and not visible(g)]
    return dict(fbx=fbx, generadas=generadas, invisibles=invisibles, nombres={g: go[g]["nombre"] for g in go})


# ------------------------------------------------------------------ vuelta
def lee_vuelta(carpeta):
    indice = os.path.join(carpeta, "indice.tsv")
    if not os.path.exists(indice):
        return None
    filas = []
    for linea in open(indice, encoding="utf-8"):
        if linea.startswith("#") or linea.startswith("pieza\t") or not linea.strip():
            continue
        c = linea.rstrip("\n").split("\t")
        if len(c) >= 4:
            filas.append(dict(pieza=c[0], guid=c[1], fid=c[2], huella=float(c[3]) if c[3] not in ("", "-") else 0.0))
    return dict(filas=filas, fecha=os.path.getmtime(indice))


def vista(carpeta, nombre, lado):
    for suf in ("", "_tapada"):
        if os.path.exists(os.path.join(carpeta, "%s_%s%s.jpg" % (nombre, lado, suf))):
            return suf or "limpia"
    return None


# ------------------------------------------------------------------ informe
def main():
    if len(sys.argv) < 2:
        sys.exit("Uso: estructura.py <región> [tabla]")
    region = sys.argv[1]
    tabla = len(sys.argv) > 2 and sys.argv[2] == "tabla"
    env = carga_region(region)
    os.chdir(RAIZ)
    arte = os.path.dirname(env.get("REGION_COMPARACION") or env.get("REGION_VISTA") or "")
    vistas = env.get("REGION_VISTAS") or os.path.join(arte, "vistas")
    carpeta_vuelta = os.path.join(vistas, "vuelta")
    escena = os.path.join(PROYECTO, "Assets", "_Project", "Scenes", env.get("REGION_ESCENA", ""))

    # --- Piezas de los FBX que usa la escena (los de Unity, REGION_FBX_DESTINO), no los de Art: si los de Art son
    # otros, la escena todavía no los tiene y la región no está como dicen sus fuentes.
    patron_fbx = env.get("REGION_FBX_PATRON", "*.fbx")
    origen = sorted(glob.glob(os.path.join(env.get("REGION_FBX_ORIGEN", ""), patron_fbx)))
    carpeta = env.get("REGION_FBX_DESTINO") or env.get("REGION_FBX_ORIGEN", "")
    rutas = sorted(glob.glob(os.path.join(carpeta, patron_fbx)))
    if env.get("REGION_FBX_DESTINO"):
        sin = []
        for o in origen:
            d = os.path.join(env["REGION_FBX_DESTINO"], os.path.basename(o))
            if not os.path.exists(d):
                sin.append((os.path.basename(o), "no está en Unity"))
            elif not filecmp.cmp(o, d, shallow=False):
                fecha = lambda r: time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(r)))
                sin.append((os.path.basename(o), "Art %s · Unity %s" % (fecha(o), fecha(d))))
        salida("LINEA", "FBX sin integrar", len(sin), 0, int(not sin),
               "las cifras miden los FBX de Unity: integra.sh %s y reconstruir" % region if sin else "las cifras miden los FBX de Unity (%s)" % carpeta)
        for nombre, nota in sin:
            salida("DETALLE", "%-30s %s" % (nombre, nota))
    else:
        salida("INFO", "la región no declara REGION_FBX_DESTINO: se miden los FBX de %s" % carpeta)
    try:
        piezas, medidas = mide_fbx(rutas) if rutas else ([], 0)
        error = None if rutas else "no hay FBX en %s/%s" % (carpeta, patron_fbx)
    except RuntimeError as e:
        piezas, medidas, error = [], 0, str(e)
    for p in piezas:
        analiza(p)
    if error:
        for nombre in ("piezas rectas con el giro en la malla", "edificios con paredes fuera de escuadra"):
            salida("LINEA", nombre, "sin medir", "-", 0, error)
    else:
        rectas = [p for p in piezas if p["escuadra"]]
        giradas = sorted((p for p in rectas if p["eje"] > 5), key=lambda p: -p["eje"])
        pct = 100.0 * len(giradas) / len(rectas) if rectas else 0.0
        salida("LINEA", "piezas rectas con el giro en la malla", "%d de %d (%.0f %%)" % (len(giradas), len(rectas), pct), "≤ 20 %",
               int(pct <= 20), "paredes a más de 5° de los ejes de su pieza: girada para la vista de la pintura")
        for p in giradas[:14]:
            salida("DETALLE", "%-30s %4.0f°  (%s)" % (p["pieza"], p["eje"], p["fbx"]))
        if len(giradas) > 14:
            salida("DETALLE", "... y %d más (estructura.py %s tabla)" % (len(giradas) - 14, region))
        torcidos = sorted((p for p in piezas if p["edificio"] and p["fuera"] > 0.15), key=lambda p: -p["fuera"])
        salida("LINEA", "edificios con paredes fuera de escuadra", len(torcidos), 0, int(not torcidos),
               "paredes que no forman 90°: cizallados o trapecios para imitar la perspectiva")
        for p in torcidos:
            salida("DETALLE", "%-30s %2.0f %% de la pared a %2.0f° de la escuadra  (%s)" % (p["pieza"], 100 * p["fuera"], p["desvio"], p["fbx"]))
        delgados = [p for p in piezas if p["edificio"] and p["fondo"] is not None and p["fondo"] < 1.5 and p["fondo"] < p["ancho"] / 3]
        if delgados:
            salida("AVISO", "edificios de menos de 1,5 m de fondo (arcos, portones, muros o fachadas sin cuerpo): mira en la vuelta que tengan dorso: "
                   + ", ".join("%s %.1f×%.1f" % (p["pieza"], p["ancho"], p["fondo"]) for p in delgados))
        if medidas:
            salida("INFO", "medidos en Blender %d FBX nuevos o cambiados (caché en %s)" % (medidas, os.path.relpath(CACHE, RAIZ)))

    # --- Escena
    if not os.path.exists(escena):
        salida("LINEA", "mallas fundidas", "sin escena", "-", 0, escena)
        salida("LINEA", "vuelta a pie", "sin escena", "-", 0, escena)
        return
    E = lee_escena(escena)
    terreno = env.get("REGION_TERRENO", "")
    patron = re.compile(terreno, re.I) if terreno else None
    unicas = {}
    for m in E["generadas"]:
        unicas.setdefault(m["clave"], m)
    grandes = [m for m in unicas.values() if m["verts"] >= VERTICES_FUNDIDA or m["huella"] >= HUELLA_FUNDIDA]
    fundidas = [m for m in grandes if not (patron and (patron.search(m["malla"]) or patron.search(m["objeto"])))]
    fundidas.sort(key=lambda m: (-m["verts"], -m["huella"]))
    salida("LINEA", "mallas fundidas", len(fundidas), 0, int(not fundidas),
           "generadas con ≥ %d vértices o ≥ %.0f m de huella que no son REGION_TERRENO%s" % (VERTICES_FUNDIDA, HUELLA_FUNDIDA, "" if terreno else " (sin declarar en el .env)"))
    for m in fundidas[:16]:
        salida("DETALLE", "%-34s %6d vértices, %5.1f m  (objeto «%s», %s)" % (m["malla"], m["verts"], m["huella"], m["objeto"], m["origen"]))
    if len(fundidas) > 16:
        salida("DETALLE", "... y %d más" % (len(fundidas) - 16))
    nfbx = len(E["fbx"])
    salida("INFO", "piezas de FBX colocadas: %d (%d distintas) · mallas generadas por código: %d (%d distintas)"
           % (nfbx, len({(g, f) for g, f, _ in E["fbx"]}), len(E["generadas"]), len(unicas)))
    lejos = [m for m in unicas.values() if m["pivote"] > PIVOTE_LEJOS]
    salida("INFO", "mallas generadas con el pivote a más de %.0f m de su geometría: %d de %d (%d con el objeto en el origen)"
           % (PIVOTE_LEJOS, len(lejos), len(unicas), sum(1 for m in E["generadas"] if m["en_origen"])))
    salida("INFO", "objetos con colisión y sin nada que se vea (ni ellos ni sus hijos): %d" % len(E["invisibles"]))

    # --- Vuelta a pie
    V = lee_vuelta(carpeta_vuelta)
    if V is None:
        salida("LINEA", "vuelta a pie", "no hay", "todas las piezas ≥ 2,5 m", 0, "tools/region/vuelta.sh %s y mirar las hojas" % region)
    else:
        conocidas = {(f["guid"], f["fid"]) for f in V["filas"]}
        nuevas = {(g, f) for g, f, _ in E["fbx"]} - conocidas
        grandes_v = [f for f in V["filas"] if f["huella"] >= HUELLA_VUELTA and f["pieza"] != "general"]
        sin = [f["pieza"] for f in grandes_v if not all(vista(carpeta_vuelta, f["pieza"], l) for l in ("n", "e", "s", "o"))]
        generales = all(vista(carpeta_vuelta, "general", l) for l in ("n", "e", "s", "o"))
        tapadas = sum(1 for f in grandes_v for l in ("n", "e", "s", "o") if vista(carpeta_vuelta, f["pieza"], l) == "_tapada")
        imagenes = len(glob.glob(os.path.join(carpeta_vuelta, "*.jpg"))) - len(glob.glob(os.path.join(carpeta_vuelta, "hoja_*.jpg")))
        hojas = len(glob.glob(os.path.join(carpeta_vuelta, "hoja_*.jpg")))
        pasa = not nuevas and not sin and generales and hojas >= max(1, math.ceil(imagenes / 12))
        nota = "tools/region/vuelta.sh %s y mirar las hojas" % region
        if nuevas:
            nota = "la escena tiene %d piezas de FBX que la vuelta no conoce: %s" % (len(nuevas), nota)
        elif sin or not generales:
            nota = "faltan vistas de %s: %s" % (", ".join(sin[:6] + ([] if generales else ["general"])), nota)
        elif hojas < math.ceil(imagenes / 12):
            nota = "faltan hojas de contacto: %s" % nota
        else:
            nota = "%d hojas en %s%s" % (hojas, carpeta_vuelta, "; %d vistas sin sitio limpio (_tapada)" % tapadas if tapadas else "")
        salida("LINEA", "vuelta a pie", "%d de %d piezas" % (len(grandes_v) - len(sin), len(grandes_v)), "todas las piezas ≥ 2,5 m", int(pasa), nota)
        if os.path.getmtime(escena) > V["fecha"] + 60:
            salida("INFO", "la escena se guardó después de la última vuelta: si cambió algo que se ve, repítela")

    if tabla and not error:
        print()
        print("%-30s %-24s %5s %5s %5s %6s %5s %5s %5s %6s %5s %5s  %s" % ("pieza", "fbx", "huella", "alto", "pared", "eje", "picos", "perp", "fuera", "desvío", "ancho", "fondo", "clase"))
        for p in sorted(piezas, key=lambda p: (not p["edificio"], not p["escuadra"], -p["huella"])):
            if not (p["edificio"] or p["escuadra"]):
                continue
            print("%-30s %-24s %5.1f %5.1f %5.1f %5.1f° %5.2f %5.2f %5.2f %5.1f° %5.1f %5.1f  %s" % (
                p["pieza"][:30], p["fbx"][:24], p["huella"], p["dz"], p["V"], p["eje"], p["cp"], p["perp"], p["fuera"], p["desvio"],
                p["ancho"], p["fondo"], ("edificio " if p["edificio"] else "") + ("a escuadra" if p["escuadra"] else "")))


if __name__ == "__main__":
    main()
