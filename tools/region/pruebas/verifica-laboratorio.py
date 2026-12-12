#!/usr/bin/env python3
"""C06.04. Revisa el laboratorio desde los constructores, sin abrir escenas ni Unity.
Por defecto usa los C# instalados. --codigo DIR permite probar las tres copias
SwampInvestigation, SwampStation y SwampJourneyTest juntas en un directorio.
El modelo calcula posiciones nominales y visibilidad geométrica. La interacción
real con mando, la física de las rampas y la recarga se prueban en RunLaboratory.
"""
import argparse
import json
import math
from pathlib import Path
import re


def exige(condicion, mensaje):
    if not condicion:
        raise SystemExit("FALLO · " + mensaje)


def lee(texto, patron):
    resultado = re.search(patron, texto)
    exige(resultado, "Revisar el constructor para " + patron)
    return resultado.groups()


def numero(texto, patron):
    return float(lee(texto, patron + r"\s*(-?[.\d]+)")[0])


def vector(texto, patron):
    valores = lee(texto, patron + r"\s*new Vector3\(([^)]+)\)")[0]
    return tuple(float(x.strip().rstrip("f")) for x in valores.split(","))


def plano(punto):
    return complex(punto[0], punto[2])


def producto(a, b):
    return (a * b.conjugate()).real


raiz = Path(__file__).resolve().parents[3]
proyecto = raiz / "ElBosque/Assets/_Project"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--codigo", type=Path, metavar="DIR", help="Copias de los tres C# del Pantano.")
opciones = parser.parse_args()


def fuente(ruta):
    archivo = opciones.codigo / Path(ruta).name if opciones.codigo else proyecto / "Scripts" / ruta
    exige(archivo.is_file(), f"Falta {archivo}")
    return archivo.read_text(encoding="utf-8")


sala = fuente("Mission/SwampInvestigation.cs")
estacion = fuente("Mission/SwampStation.cs")
prueba = fuente("DevTools/SwampJourneyTest.cs")
editor = proyecto / "Editor"
obra = (editor / "SandboxBuilder.PantanoExpedicion.cs").read_text()
gato = (editor / "SandboxBuilder.cs").read_text()
rig = (proyecto / "Scripts/Camera/CameraRigTER.cs").read_text()
inter = (proyecto / "Scripts/Interaction/Interactor.cs").read_text()
ins = (proyecto / "Scripts/Interaction/InspectionPoint.cs").read_text()
plano_arte = json.loads((raiz / "Art/PantanoOlvido/referencia/trazado.json").read_text())
escala = numero((editor / "SandboxBuilder.Pantano.cs").read_text(), "PantanoMetersPerUnit =")
radio = numero(gato, r"controller\.radius =") + numero(gato, r"controller\.skinWidth =")
ojos = numero(inter, "eyeHeight =")
alcance = numero(inter, "float range =")
altura = numero(inter, "maxHeightDifference =")
retencion = numero(inter, "keepRangeBonus =")
orientacion = numero(inter, "minFacing =")


def px(x, y, h):
    # SandboxBuilder.PantanoPlano.PantanoLocalPx y PantanoCameraLocal.
    d = (13.81 - h) * 4461 / (y + 877)
    return complex(-.32 + (x - 768) * d / 4461, -44.12 + d) * escala


def sitio(p):
    return px(p["x"], p["y"], p["h"])


def punto(nombre):
    return px(*map(float, lee(obra, rf'P\("{nombre}", (\d+), (\d+), ([.\d]+)f\)')))


# Frente de la escalera. La peana de la expedición compensa la escala de Mundo.
fachada = next(p for p in plano_arte["sitios"] if p["id"] == "Laboratorio_Humedal")
escalera = next(p for p in plano_arte["rutas"] if p["id"] == "escalera-laboratorio")
a, b = escalera["puntos"][-3:-1]
desnivel, eje = (b["h"] - a["h"]) * escala, sitio(b) - sitio(a)
angulo = math.radians(fachada["giro"])
frente = complex(-math.sin(angulo), -math.cos(angulo))
origen = sitio(fachada)
exige(abs(origen - sitio(b)) < .001, "La escalera ya no llega al eje del edificio.")
# El origen del FBX está por debajo de la cinta que pisa el gato. Los cálculos
# de altura siguientes solo valen si el umbral se apoya en esa misma cinta.
exige('Find("Pisable/Cinta-escalera-laboratorio")' in sala and
      re.search(r'tread\.Raycast\(new Ray\(threshold.*?Vector3\.down\).*?threshold\.y\s*=\s*hit\.point\.y', sala, re.S),
      "El umbral debe tomar la altura del collider de la escalera.")
marcas = re.findall(r"threshold\s*\+\s*outward\s*\*\s*([.\d]+)f\s*\+\s*Vector3.up\s*\*\s*([.\d]+)f", sala)
exige(len(marcas) == 2, "Revisar el montaje del picaporte y el descanso de la escalera.")
(tirador, alto), (distancia, elevacion) = [tuple(map(float, p)) for p in marcas]
puerta = origen + frente * tirador
salida = origen + frente * distancia
pies = plano(vector(prueba, r"Motor.Teleport\("))

# Art/scripts/pantano_hitos.py, puerta(). Plano de tablillas, centro y grosor del aro.
saliente = (.023 + .064 + .010) * escala


def reserva(separacion):
    return separacion - saliente - radio


exige(reserva(.08) < 0, "El control negativo de la llegada anterior dejó de detectar el solapamiento.")
exige(reserva(distancia) > 0, f"El gato invade la fachada al salir a {distancia:.2f} m. "
      f"Faltan {-reserva(distancia):.3f} m para librar el aro y la cápsula.")
for posicion in (pies, salida):
    t = producto(origen - posicion, eje) / abs(eje)**2
    exige(0 < t < 1 and abs(origen - posicion - t * eje) + radio < escalera["ancho"] * escala / 2,
          "El gato no cabe en la escalera.")
    exige(abs(puerta - posicion) <= alcance and 0 < alto + t * desnivel - .026 < altura,
          "El picaporte exterior está fuera del alcance.")
    if posicion == salida:
        # TravelArrival.Supported lanza un rayo 20 cm por encima de la marca.
        exige(1 / math.hypot(1, desnivel / abs(eje)) >= .68 and 0 < .20 + elevacion + t * desnivel < .64,
              "La pendiente o la altura impide confirmar el apoyo de la salida.")
        print(f"ISO · fachada a {distancia:.2f} m, margen de {reserva(distancia):.3f} m ante el aro. "
              f"El control anterior de 0,08 m invade {-reserva(.08):.3f} m.")

# Interactor.SelectTarget con objetivo previo. Se suponen visibles todos los mandos.
prioridad = numero(estacion, r"station.SetRuntimePriority\(")
resto = numero(obra, r'SetInt\(station, "priority",')
lector = punto("Lector de tres contactos")
asientos, = lee(obra, r"var contactOffsets = new\[\] \{([^}]+)\}")
contactos = re.findall(r"new Vector3\(([-.\d]+)f, 0, ([-.\d]+)f\)", asientos)
exige(len(contactos) == 3, "Faltan contactos del lector en el plano.")
objetivos = {"puerta": puerta, "aguja": punto("Aguja de orden pendiente"),
             "auricular": punto("Auricular de la bobina"),
             **{f"contacto{i}": lector + complex(float(x), float(z)) for i, (x, z) in enumerate(contactos)}}


def seleccion(deseado, anterior):
    mirada = objetivos[deseado] - pies
    pesos = {}
    for nombre, pos in objetivos.items():
        delta = pos - pies
        previo = nombre == anterior
        coseno = producto(mirada, delta) / (abs(mirada) * abs(delta))
        if abs(delta) > alcance + retencion * previo or (not previo and coseno < orientacion):
            continue
        base = prioridad if nombre == "puerta" else resto
        pesos[nombre] = base * 10 + 2 * coseno - abs(delta) + .5 * previo
    exige(pesos and max(pesos, key=pesos.get) == deseado, f"Foco bloqueado de {anterior} a {deseado}. {pesos}")


for anterior in ("aguja", "contacto2", "auricular"):
    seleccion("puerta", anterior)
seleccion("aguja", "puerta")
print(f"Umbral · cambio de foco entre aguja y puerta en ambos sentidos con prioridad {prioridad:g}.")

# Volúmenes de la sala en metros locales. Las dos mesas se construyen en el mismo bucle.
def marca(nombre):
    return vector(sala, rf'"{nombre}",')


def caja(nombre):
    cuerpo = lee(sala, rf'Solid\("{nombre}",([^;]+);')[0].replace("(x,", "(0,")
    return [tuple(float(v.strip().rstrip("f")) for v in grupo.split(","))
            for grupo in re.findall(r"new Vector3\(([^)]+)\)", cuerpo)]


entrada, regreso = marca("Recepción del laboratorio"), marca("Picaporte de regreso")
lectura, detalle = marca("Ante el manómetro"), marca("Leer la presión")
banco = vector(sala, "bench.localPosition =")
alza = numero(obra, r'Act.Master, "pantano.laboratorio.maestra", Vector3.up \*')
bobina, recogida = (banco[0], banco[1] + alza, banco[2]), (banco[0], .026, .74)
pared = vector(sala, r"var center = frame\*")[2] - vector(sala, r'Solid\("Muro del laboratorio",center,side%2==0\?')[2] / 2
hojas, tam = caja("Hojas de la puerta")
mesa, medidas = caja("Banco de instrumentos")
_, suelo = caja("Suelo del laboratorio")
zona = vector(sala, "volume.size =")
xs = lee(sala, r"foreach\s*\(float x in new\[\]\{([^}]+)\}\)\s*\{\s*Solid\(\"Banco de instrumentos\"")[0]
cajas = [(hojas, tam)] + [((float(x.strip().rstrip("f")), *mesa[1:]), medidas) for x in xs.split(",")]
exige(min(zona[0], zona[2], suelo[0], suelo[2]) / 2 > pared, "El suelo o la zona TER dejan un hueco.")
exige(abs(plano(marca("Sala de las bobinas")) - salida) > max(zona) + alcance, "Solapamiento interior y exterior.")


def libre(p, margen):
    if max(abs(p[0]), abs(p[2])) + margen >= pared:
        return False
    return all(any(abs(x - y) > ancho / 2 + margen for x, y, ancho in zip(p, centro, lados))
               for centro, lados in cajas)


def tramo(inicio, fin, margen=0):
    return all(libre(tuple(x + (y - x) * i / 100 for x, y in zip(inicio, fin)), margen) for i in range(101))


for pie, objeto in ((entrada, regreso), (lectura, detalle), (recogida, bobina)):
    vista = (pie[0], pie[1] + ojos, pie[2])
    exige(libre(pie, radio) and tramo(vista, objeto), f"Colisión o línea de visión cortada hacia {objeto}.")
    exige(abs(plano(pie) - plano(objeto)) <= alcance and abs(pie[1] - objeto[1]) < altura
          and math.dist(pie, objeto) < 1.8, f"Fuera del alcance del mando en {pie}.")
    if objeto == detalle:
        exige(math.dist(vista, objeto) <= numero(ins, "MaxReach ="), "Manómetro fuera de alcance INS.")
        dial = vector(sala, r"var dial =(?=\s*new Vector3)")
        giro = math.radians(numero(sala, r"var tilt = Quaternion.Euler\("))
        brazo = numero(sala, r"dial\+tilt\*Vector3.up\*")
        punta = (dial[0], dial[1] + brazo * math.cos(giro), dial[2] + brazo * math.sin(giro))
        exige(math.dist(punta, objeto) < .025, "INS no apunta al índice del manómetro.")
        print(f"INS · aguja a {math.dist(vista, objeto):.3f} m de los ojos, por encima del banco.")
for inicio, fin in ((entrada, lectura), (lectura, recogida), (entrada, recogida)):
    exige(tramo(inicio, fin, radio), f"El recorrido de {inicio} a {fin} invade un mueble.")
exige(abs(plano(entrada) - plano(bobina)) > alcance + retencion, "Se puede recoger la bobina desde la entrada.")
margen_hojas = hojas[0] - tam[0] / 2 - regreso[0]
exige(margen_hojas > 0, "El picaporte interior queda detrás de las hojas.")
print(f"Salida · el picaporte queda {margen_hojas:.3f} m delante de la colisión.")

# CameraRigTER a orientación inicial. A 4:3 el encuadre horizontal es más estrecho que a 16:9.
pitch = math.radians(numero(sala, r"ConfigureInterior\(LaboratoryRoom,"))
d = numero(rig, "float distance =")
fov = math.radians(numero(rig, "float fieldOfView ="))
for nombre, pie, objeto in (("entrada", entrada, bobina), ("lectura", lectura, detalle), ("recogida", recogida, bobina)):
    x, y, z = pie
    pivote = (x, y + numero(rig, "float pivotHeight ="), z)
    camara = (x, pivote[1] + d * math.sin(pitch), z - d * math.cos(pitch))
    exige(tramo(camara, pivote, numero(rig, "float collisionRadius =")) and tramo(camara, objeto),
          f"La cámara TER choca con un sólido en {nombre}.")
    dx, dy, dz = [u - v for u, v in zip(objeto, camara)]
    mitad = (dz * math.cos(pitch) - dy * math.sin(pitch)) * math.tan(fov / 2)
    exige(abs(dx) < mitad * 4 / 3 and abs(dy * math.cos(pitch) + dz * math.sin(pitch)) < mitad,
          f"El objetivo queda fuera del plano TER en {nombre}.")
    print(f"TER · {nombre}, cámara {tuple(round(x, 3) for x in camara)}. Objetivo visible en 4:3 y 16:9.")
print("OK · C06.04, geometría nominal de la sala y sus accesos.")
