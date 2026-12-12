#!/usr/bin/env python3
"""E02–03. Comprueba márgenes de cámara, paso y encuadre de la casa de Nara.

Usa los constructores, el recorrido de mando y los FBX del proyecto. No abre
escenas ni lanza Unity. Con --codigo DIR lee de allí HeartJourney.cs y
FinalCampanaTest.cs. Ejecutar sin argumentos para revisar la versión instalada.
"""
import argparse
from functools import lru_cache
import math
from pathlib import Path
import re
import struct
import zlib


RAIZ = Path(__file__).resolve().parents[3]
PROYECTO = RAIZ / "ElBosque/Assets/_Project"


def exige(ok, mensaje):
    if not ok:
        raise SystemExit("FALLO · " + mensaje)


def lee(texto, patron):
    dato = re.search(patron, texto)
    exige(dato, "Ha cambiado el dato de origen " + patron)
    return dato[1]


def numero(texto, patron):
    return float(lee(texto, patron))


def vector(texto, patron):
    xyz = lee(texto, patron + r"\(([^)]+)\)")
    return tuple(float(v.strip().rstrip("f")) for v in xyz.split(","))


def suma(a, b):
    return tuple(x + y for x, y in zip(a, b))


def traza(a, b, n):
    return [tuple(x + (y-x)*i/n for x, y in zip(a, b)) for i in range(n+1)]


def distancia_caja(p, caja):
    return math.hypot(*(max(lo-x, 0, x-hi) for x, (lo, hi) in zip((p[0], p[2]), caja)))


@lru_cache(None)
def malla(archivo, nombre):
    """Geometría local. Solo abre los nodos binarios Geometry de los FBX del kit."""
    ruta = PROYECTO / "Art/Models" / (archivo + ".fbx")
    datos = ruta.read_bytes()
    exige(datos.startswith(b"Kaydara FBX Binary"), "Se necesita el FBX binario de " + str(ruta))
    version = struct.unpack_from("<I", datos, 23)[0]
    cabecera = struct.Struct("<QQQB" if version >= 7500 else "<IIIB")

    def nodos(inicio, limite):
        while inicio + cabecera.size <= limite:
            fin, _, longitud, letras = cabecera.unpack_from(datos, inicio)
            if not fin:
                return
            exige(inicio < fin <= limite, "Límite incorrecto de nodo FBX")
            p = inicio + cabecera.size
            yield datos[p:p+letras], p+letras, p+letras+longitud, fin
            inicio = fin

    def serie(p):
        tipo = chr(datos[p])
        tam, comprimido, longitud = struct.unpack_from("<III", datos, p+1)
        exige(tipo in "dif" and comprimido in (0, 1), "Formato de matriz FBX desconocido")
        valores = datos[p+13:p+13+longitud]
        if comprimido:
            valores = zlib.decompress(valores)
        return struct.unpack(f"<{tam}{tipo}", valores)

    for etiqueta, _, inicio, limite in nodos(27, len(datos)):
        if etiqueta != b"Objects":
            continue
        for clase, p, hijos, fin in nodos(inicio, limite):
            if clase != b"Geometry" or datos[p:p+1] != b"L":
                continue
            tam = struct.unpack_from("<I", datos, p+10)[0]
            if datos[p+14:p+14+tam].split(b"\0")[0].decode() != nombre:
                continue
            tags = {k: i for k, i, _, _ in nodos(hijos, fin)}
            xyz = serie(tags[b"Vertices"])
            puntos = list(zip(xyz[::3], xyz[1::3], xyz[2::3]))
            # Cada índice negativo termina un polígono. Los kits contienen triángulos y cuadriláteros.
            caras, cara = [], []
            for i in serie(tags[b"PolygonVertexIndex"]):
                if i >= 0:
                    cara.append(i)
                else:
                    cara.append(~i)
                    caras.extend((cara[0], a, b) for a, b in zip(cara[1:], cara[2:]))
                    cara = []
            return puntos, caras
    raise SystemExit(f"FALLO · Falta {nombre} en {ruta}")


def coloca(archivo, nombre, yaw, origen):
    puntos, caras = malla(archivo, nombre)
    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    # FBX del proyecto con Y vertical. Al importar a Unity se invierte X.
    return [suma(origen, (s*z-c*x, y, c*z+s*x)) for x, y, z in puntos], caras


def actor(nombre, yaw, origen):
    return coloca(nombre, "Mesh_0" if nombre == "Nara" else nombre, yaw, origen)


def intervalos(puntos, caras, paso=.004, y0=.51, y1=.83):
    """Obtiene el intervalo cubierto por la malla en cada punto de una rejilla XY."""
    pixeles = {}
    for i, j, k in caras:
        a, b, c = puntos[i], puntos[j], puntos[k]
        bajo = max(y0, min(a[1], b[1], c[1]))
        alto = min(y1, max(a[1], b[1], c[1]))
        if bajo > alto:
            continue
        s, t = b[0]-a[0], b[1]-a[1]
        u, v = c[0]-a[0], c[1]-a[1]
        det = s*v-t*u
        if abs(det) < 1e-11:
            continue
        izq = math.ceil(min(a[0], b[0], c[0])/paso)
        der = math.floor(max(a[0], b[0], c[0])/paso)
        for y in range(math.ceil(bajo/paso), math.floor(alto/paso)+1):
            dy = y*paso-a[1]
            for x in range(izq, der+1):
                dx = x*paso-a[0]
                p, q = (dx*v-dy*u)/det, (dy*s-dx*t)/det
                if min(p, q, 1-p-q) < -1e-8:
                    continue
                z = a[2]+p*(b[2]-a[2])+q*(c[2]-a[2])
                lo, hi = pixeles.get((x, y), (z, z))
                pixeles[x, y] = min(lo, z), max(hi, z)
    return pixeles


def camara(ojo, pitch, fov, aspecto=16/9):
    """Proyección TER en el eje +Z. Interpola profundidad inversa sobre cada triángulo."""
    t = math.tan(math.radians(fov/2))
    c, s = math.cos(pitch), math.sin(pitch)

    def proyecta(p):
        x, y, z = (a-b for a, b in zip(p, ojo))
        fondo = z*c-y*s
        exige(fondo > 0, "La malla rebasa la cámara")
        return .5+x/(2*fondo*t*aspecto), .5+(z*s+y*c)/(2*fondo*t), -1/fondo

    def imagen(modelo, cabeza=False):
        puntos, caras = modelo
        if cabeza:
            caras = [(a, b, c) for a, b, c in caras if min(puntos[a][1], puntos[b][1], puntos[c][1]) >= .51]
        return intervalos([proyecta(p) for p in puntos], caras, 1/420, -1, 2)
    return imagen


def visible(cabeza, obstaculos):
    exige(cabeza, "No hay triángulos de cabeza en la proyección")
    return sum(0 <= x <= 420 and 0 <= y <= 420 and
               all((x, y) not in m or m[x, y][0] > z-.0001 for m in obstaculos)
               for (x, y), (z, _) in cabeza.items()) / len(cabeza)


def revisa(s, prueba):
    def fuente(relativa):
        return (PROYECTO / relativa).read_text()

    ter = fuente("Scripts/Camera/CameraRigTER.cs")
    builder = fuente("Editor/SandboxBuilder.cs")
    kit = (RAIZ / "Art/scripts/valdara_kit.py").read_text()
    muebles = fuente("Editor/SandboxBuilder.CorazonCampanaValdara.cs")
    mando = fuente("Scripts/DevTools/RecorridoConMandoTest.cs")
    interactor = fuente("Scripts/Interaction/Interactor.cs")

    def param(nombre):
        return numero(ter, r"float " + nombre + r" = ([.0-9]+)f")

    radio = numero(builder, r"controller.radius = ([.0-9]+)f")
    piel = numero(builder, r"controller.skinWidth = ([.0-9]+)f")
    cerca = numero(builder, r"camera.nearClipPlane = ([.0-9]+)f")
    brazo, minimo = param("distance"), param("minDistance")
    pivote, sonda = param("pivotHeight"), param("collisionRadius")
    yaw = math.radians(param("yawLimit"))
    pitch = math.radians(numero(s, r"ConfigureInterior\(NaraZone, ([.0-9]+)f"))
    max_pitch = math.radians(vector(ter, "pitchLimits = new Vector2")[1])
    planta = lee(kit, r'house\("Casa", ([0-9., ]+?), 1.55,')
    w, d, h, grosor = (float(x) for x in planta.split(","))
    escala = lee(s, r"var shell = new Vector3\(([^)]+)\)")
    def factor(expresion):
        valores = [float(v.strip().rstrip("f")) for v in expresion.split("/")]
        return valores[0] / math.prod(valores[1:])

    sx, sy, sz = map(factor, escala.split(","))
    def grosor_tabique(nombre, eje):
        return vector(s, rf'Box\("{nombre}", new Vector3\([^)]+\), new Vector3')[eje]

    lateral = numero(s, r'Box\("Tabique lateral", new Vector3\(side \* ([.0-9]+)f')
    lateral -= grosor_tabique("Tabique lateral", 0) / 2
    sur = numero(s, r'Box\("Tabique del testero".*?side (?:\* |< 0 \? -)([.0-9]+)f')
    sur -= grosor_tabique("Tabique del testero", 2) / 2
    tirador = vector(s, r"door.position = indoors \? At")
    entrada = vector(s, r'entry = Part\("[^"]+", new Vector3')
    mesa = vector(s, r"furniture.SetPositionAndRotation\(At")
    fin = vector(s, r"Seat.SetPositionAndRotation\(At")
    nara = vector(s, r"mother.SetPositionAndRotation\(At")
    accion = vector(s, r"table.position = At")
    salida = vector(s, r"walk.position = At")
    tope_x = (w-grosor)*sx/2 - (lateral-radio+piel+minimo*math.sin(yaw))
    tope_z = (d-grosor)*sz/2 - (sur-radio+piel+minimo)
    altura = pivote+.026+brazo*math.sin(max_pitch)
    print(f"Ojo a {altura:.3f} m como máximo, arranque del tejado a {h*sy:.3f} m.")
    print(f"Margen de cámara contra el muro sur {100*tope_z:+.1f} cm y los costados {100*tope_x:+.1f} cm.")
    print(f"El tirador interior está {100*(sur+tirador[2]):.1f} cm delante de la colisión.")
    # Sobre el eje de entrada el primer impacto de la sonda es el plano del muro sur.
    distancia = max(minimo, min(brazo, (sur+entrada[2]-sonda)/math.cos(pitch)))
    ojo = suma(entrada, (0, pivote+.02+distancia*math.sin(pitch), -distancia*math.cos(pitch)))
    imagen = camara(ojo, pitch, param("fieldOfView"))
    print(f"Al entrar, cámara a {distancia:.2f} m del pivote y {100*((d-grosor)*sz/2+ojo[2]):.1f} cm del muro.")

    # Recorrido de FinalCampanaTest.VisitNara. El mando suelta el stick dentro del radio de destino.
    medio = suma(entrada, (0, 0, numero(prueba, r"Travel\(arrival \+ Vector3.forward \* ([.0-9]+)f")))
    destino = suma(fin, vector(prueba, r"Travel\(seat.position \+ new Vector3"))
    tolerancia = numero(prueba, r"Travel\(seat.position \+ new Vector3\([^)]+\), ([.0-9]+)f")
    llegada = suma(destino, (0, 0, -tolerancia*.75))
    ancho, _, fondo = vector(muebles, r'Blocker\("Mesa", setting, new Vector3\([^)]+\), new Vector3')
    tablero = ((-fondo/2, fondo/2), (mesa[2]-ancho/2, mesa[2]+ancho/2))
    cajas = [tablero]
    asientos = 'Box("Asiento de la mesa"' in s
    if asientos:
        patron = r'Box\("Asiento de la mesa", new Vector3\(side \* '
        x, _, z = (float(v.strip().rstrip("f")) for v in lee(s, patron+r"([^)]+)\)").split(","))
        u, _, v = vector(s, patron+r"[^)]+\), new Vector3")
        cajas += [((i*x-u/2, i*x+u/2), (z-v/2, z+v/2)) for i in (-1, 1)]
    # Use descarta candidatas sin espacio para la cápsula y Travel se para al aparecer el prompt.
    rango = numero(interactor, r"float range = ([.0-9]+)f")
    intento = numero(mando, r"near\*([.0-9]+)f")
    giros = lee(mando, r"foreach\(float angle in new\[\]\{([^}]+)").split(",")
    direccion = math.atan2(llegada[0]-salida[0], llegada[2]-salida[2])
    for giro in giros:
        ang = direccion + math.radians(float(giro.rstrip("f")))
        pie = suma(salida, (intento*math.sin(ang), 0, intento*math.cos(ang)))
        if min(distancia_caja(pie, caja) for caja in cajas) > radio:
            break
    else:
        raise SystemExit("FALLO · Sin posición desde donde activar la despedida")
    frente = next((p for p in traza(llegada, pie, 100) if math.dist(p, salida) < rango), None)
    exige(frente and math.dist(llegada, accion) < rango, "Acción de mesa o despedida fuera del alcance")
    ruta = traza(entrada, medio, 40) + traza(medio, llegada, 60) + traza(llegada, frente, 30)
    margen = min(distancia_caja(p, caja)-radio for p in ruta for caja in cajas)
    print(f"Ruta nominal de {len(ruta)} muestras. Margen de la cápsula {100*margen:.1f} cm. "
          f"Primera aproximación libre a la despedida con giro de {giro.rstrip('f')}°.")
    print(f"Distancia a mesa y despedida {math.dist(llegada, accion):.2f} y {math.dist(frente, salida):.2f} m. "
          f"Alcance {rango:.2f} m. Asientos con colisión {'sí' if asientos else 'no'}.")

    # Secciones longitudinales del abrazo sobre una rejilla de 4 mm. Intervalos de la pose de origen.
    delta = vector(s, r"var near = Cat.position \+ new Vector3")
    eje = math.degrees(math.atan2(delta[0], delta[2]))
    yg = numero(s, r"entry.rotation = Quaternion.Euler\(0, ([.0-9-]+)")
    ya = numero(s, r"Alma.rotation = Quaternion.Slerp\(Quaternion.Euler\(0, ([.0-9-]+)")
    gato = intervalos(*actor("Gato", yg-eje, (0, .02, 0)))
    alma = intervalos(*actor("Alma", ya-eje, (0, 0, 0)))
    hueco = math.hypot(delta[0], delta[2]) - max(gato[k][1]-alma[k][0] for k in gato.keys() & alma.keys())
    g = imagen(actor("Gato", yg, suma(entrada, (0, .02, 0))), True)
    a = imagen(actor("Alma", ya, suma(entrada, delta)), True)
    print(f"Abrazo a 16:9. Distancia entre perfiles {100*hueco:+.2f} cm. "
          f"Cabeza visible frente a la otra, gato {visible(g, [a]):.1%} y Alma {visible(a, [g]):.1%}.")

    # El plano final es el que LateFrame aplica después de CameraDirector.
    estancias = [coloca("EstanciaDeNara", "MesaDeLasDosTazas", 90, mesa)]
    desplazamiento = numero(s, r"Mathf.Sign\(piece.localPosition.z\) \* ([.0-9]+)f")
    for lado in (-1, 1):
        estancias.append(coloca("EstanciaDeNara", "TazaDelTaller", 90 if lado < 0 else 270,
                                suma(mesa, (0, .808, lado*.3))))
        estancias.append(coloca("EstanciaDeNara", "SillaDeNara", 90 if lado < 0 else 270,
                                suma(mesa, (lado*desplazamiento, 0, 0))))
    estancias.append(actor("Gato", 20, suma(llegada, (0, .02, 0))))
    ojo = vector(s, r"Vector3 eye = At")
    altura_foco = numero(s, r"mother.position\) \* .5f \+ Vector3.up \* ([.0-9]+)")
    foco = suma(traza(fin, nara, 2)[1], (0, altura_foco, 0))
    elevacion = math.atan2(ojo[1]-foco[1], foco[2]-ojo[2])
    ancho_plano = numero(s, r"float fit = .*?Atan\(([.0-9]+)f")
    fov_min = numero(s, r"view.fieldOfView = .*?Mathf.Max\(([.0-9]+), fit")
    lecturas = []
    for formato, aspecto in (("4:3", 4/3), ("16:9", 16/9), ("21:9", 21/9)):
        fit = max(fov_min, 2*math.degrees(math.atan(ancho_plano/(math.dist(ojo, foco)*aspecto))))
        imagen = camara(ojo, elevacion, fit, aspecto)
        fijos = [imagen(o) for o in estancias]
        rostros = [imagen(actor("Nara", 106, nara), True), imagen(actor("Alma", -106, fin), True)]
        vistos = [visible(cara, fijos) for cara in rostros]
        lecturas.extend(vistos)
        print(f"Mesa en {formato} a {fit:.1f}°. Cabeza libre frente a mesa, tazas, asientos y gato, "
              f"Nara {vistos[0]:.1%} y Alma {vistos[1]:.1%}.")
    print("Modelo geométrico en reposo. Verificar física, animación, cámaras serializadas y mando en Play.")
    exige(min(tope_x, tope_z) > cerca and altura < h*sy and sur+tirador[2] > 0, "Cámara o tirador fuera del límite")
    exige(margen > 0 and asientos, "Paso de la cápsula o protección de los asientos")
    exige(hueco >= 0 and min(lecturas) > .97, "Cruce de cabezas o pérdida del encuadre")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--codigo", type=Path, help="Carpeta con las dos copias de C#")
    args = cli.parse_args()
    mision = args.codigo or PROYECTO / "Scripts/Mission"
    ensayos = args.codigo or PROYECTO / "Scripts/DevTools"
    revisa((mision / "HeartJourney.cs").read_text(), (ensayos / "FinalCampanaTest.cs").read_text())
