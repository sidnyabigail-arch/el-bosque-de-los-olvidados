#!/usr/bin/env python3
"""C07. Geometría local medida en AldeaSumergida.unity y recorrido play1 de 2026-12-10.
No abre Unity ni la escena. Acepta --codigo FloodedVillage.cs para comprobar también
las distancias del Runtime instalado o en preparación. No sustituye la prueba de mando.
"""
import argparse
import math
from pathlib import Path
import re
from typing import NamedTuple


# Orden X, Y, Z en metros. Interactor 513958776, CharacterController con radio 0,18.
ALCANCE, ALTURA, OJO, RADIO = 1.10, 1.20, .60, .18
BORDES = ((6.4749, -4.2614), (6.8733, -5.9103))  # Desembarco de la compuerta, y = 1,05.
ESCALA = (6.65, .72, -4.66)  # Transform y edge 478587349, ContextualStep 478587350.
YAW = 2 * math.atan2(-.68603116, .72757214)
INTERIOR = math.sin(YAW), 0., math.cos(YAW)
PIEZA = (6., .96, -5.63)  # sumergida.pieza, FloodedStation 1939894627, point 442400140.
ARRIBA = (7.35, 1.07, -3.97)  # play1, 67,7 s.
REGRESO = (6.11, .62, -4.78)  # play1, 69,9 s.
FALLO = (-8.690461, 2.320000, 11.406808)  # última partida de play1.


def exige(ok, detalle):
    if not ok:
        raise SystemExit("FALLO · " + detalle)


def mueve(p, eje, distancia):
    return tuple(a + b * distancia for a, b in zip(p, eje))


def horizontal(p, q):
    return math.hypot(q[0] - p[0], q[2] - p[2])


def margen_piedra(p):
    """Distancia firmada al canto recto del desembarco. Positivo en el rellano."""
    (x, z), (u, v) = BORDES
    return ((p[2]-z)*(u-x) - (p[0]-x)*(v-z)) / math.hypot(u-x, v-z)


class Caja(NamedTuple):
    file_id: int
    centro: tuple
    tam: tuple
    giro: float

    def ejes(self):
        a = math.radians(self.giro)
        c, s = math.cos(a), math.sin(a)
        return (c, 0., -s), (0., 1., 0.), (s, 0., c)

    def local(self, p):
        return tuple(sum((a-b)*k for a, b, k in zip(p, self.centro, eje)) for eje in self.ejes())

    def margen(self, p):
        # Distancia horizontal a la caja orientada, negativa al estar dentro.
        u, _, v = self.local(p)
        dx, dz = abs(u) - self.tam[0]/2, abs(v) - self.tam[2]/2
        return math.hypot(max(dx, 0), max(dz, 0)) + min(max(dx, dz), 0)

    def corte(self, a, b):
        """Primer corte del segmento en coordenadas de la caja y su normal exterior."""
        primero, ultimo, normal = 0., 1., None
        for x, y, ancho, eje in zip(self.local(a), self.local(b), self.tam, self.ejes()):
            d = y-x
            if abs(d) < 1e-9:
                if abs(x) > ancho/2:
                    return None
                continue
            t, u = sorted(((-ancho/2-x)/d, (ancho/2-x)/d))
            if t > primero:
                primero = t
                normal = tuple(-math.copysign(1., d)*k for k in eje)
            ultimo = min(ultimo, u)
            if primero > ultimo:
                return None
        if normal is None:
            return None
        return tuple(x+(y-x)*primero for x, y in zip(a, b)), normal


BARANDA = Caja(521416285, (6.691724, 1.75, -5.158787), (.1, 1.6, 1.9463048), -13.58)
CABANA = Caja(1027150050, (-10.052048, 3.60, 12.470887), (2.7, 2.6, 2.5), -18.)
DEPOSITO = Caja(797522822, (-7.730265, 3.50, 13.128983), (1.5, 2.4, 1.4), 0.)


def comprueba(nombre, pies, foco, cajas):
    ojo = mueve(pies, (0, 1, 0), OJO)
    alcance = ALCANCE-horizontal(pies, foco)
    libre = min(c.margen(pies) for c in cajas)-RADIO
    exige(libre >= 0, nombre+" · no cabe el gato en el punto comprobado")
    exige(alcance >= 0 and abs(pies[1]-foco[1]) <= ALTURA, nombre+" · fuera de alcance")
    exige(all(c.corte(ojo, foco) is None for c in cajas), nombre+" · visión interceptada")
    print(f"{nombre} · foco {tuple(round(v, 3) for v in foco)} · sobran {100*alcance:.1f} cm de alcance y {100*libre:.1f} cm para la cápsula")


def pliego(nombre, asiento, original, caja, jugador, margen):
    origen = asiento[0], original[1], asiento[2]
    contacto = caja.corte(origen, original)
    exige(contacto and caja.margen(original)<0, nombre+" · no se reproduce el bloqueo original")
    punto, normal = contacto
    foco = mueve(punto, normal, margen)
    exige(caja.margen(foco) >= .0399, nombre+" · proyección insuficiente")
    exige(math.dist(mueve(jugador, (0, 1, 0), OJO), foco) <= 1.2, nombre+" · lectura demasiado lejos")
    print(f"{nombre} · colisionador {caja.file_id} · margen del foco {100*caja.margen(original):+.1f} → {100*caja.margen(foco):+.1f} cm")
    comprueba(nombre, jugador, foco, (CABANA, DEPOSITO))
    return foco


def distancias(archivo):
    if not archivo:
        return .26, .39, .60, .33, .10, .04
    codigo = archivo.read_text(encoding="utf8")
    def numeros(linea):
        origen = next((l for l in codigo.splitlines() if linea in l), "")
        valores = re.findall(r"(\d*\.\d+|\d+)f\b", origen)
        exige(valores, "No se encuentra el cálculo de "+linea)
        return [float(v) for v in valores]
    return (*numeros("basinStep.position +="), *numeros("BasinGrip =>"), *numeros("BasinFoot =>"), *numeros("grip.position = hit.point"))


def placa(archivo):
    # Piso del primer ascenso, grip, summit y placa de SandboxBuilder.SumergidaViaje.
    piso = Caja(0, (.50, 1.94, -15.80), (1.26, .14, 1.09), 0.)
    borde = (-2.20, .83, -14.48)  # Borde seco 3 tras cancelar.
    agarre = (.08, 1.13, -14.95)
    bajo = (-.90, .80, -14.75)  # A pie, antes de mantener el botón.
    cima = (.45, 2.06, -15.72)
    foco = (.64, 2.49, -16.13)
    ajuste = (-.19, .02, .52)
    umbral = .30
    if archivo:
        codigo = archivo.read_text(encoding="utf8")
        bloque = re.search(r"if\s*\(page\.PersistentId\s*==\s*Plaque\)\s*{([^}]+)}", codigo)
        exige(bloque, "Falta el ajuste de pies de la placa")
        posicion = re.search(r"reader\.localPosition\s*=\s*new Vector3\(([^)]+)\)", bloque[1])
        exige(posicion, "Falta la posición del lector de la placa")
        ajuste = tuple(float(v.strip().rstrip("f")) for v in posicion[1].split(","))
        estacion = archivo.with_name("FloodedStation.cs").read_text(encoding="utf8")
        regla = re.search(r"if\(action==Use.Climb&&interactor&&interactor.transform.position.y>=landing.position.y-([.0-9]+)f\)returnAvailability.Hidden;", "".join(estacion.split()))
        exige(regla, "El agarre inferior puede recuperar el foco sobre la placa")
        umbral = float(regla[1])
    pies_pliego = tuple(a+b for a, b in zip((.64, 2.03, -16.04), ajuste, strict=True))
    distancia = horizontal(borde, agarre)
    exige(distancia > ALCANCE + .25, "La suelta ya no exige recuperar el foco")
    print(f"Agarre · al cancelar queda a {distancia:.3f} m. Hay que volver a pie.")
    comprueba("Agarre desde el muelle", bajo, agarre, (piso,))
    ojo = mueve(cima, (0, 1, 0), OJO)
    apoyo = -piso.margen(cima)-RADIO
    exige(apoyo > 0 and 0 < cima[1]-piso.centro[1]-piso.tam[1]/2 < .12,
          "El gato no queda apoyado sobre el piso del ascenso")
    exige(piso.margen(foco)<0 and horizontal(cima, foco)<ALCANCE and math.dist(ojo, foco)<=1.2,
          "Placa fuera de alcance desde la cima")
    exige(not piso.corte(ojo, foco), "El piso tapa la placa")
    altura_piso = piso.centro[1] + piso.tam[1]/2
    exige(bajo[1] < cima[1]-umbral <= altura_piso, "El agarre debe ofrecerse solo abajo")
    margen = -piso.margen(pies_pliego)-RADIO
    exige(margen >= 0 and 0 <= pies_pliego[1]-altura_piso <= .12,
          "El lector de la placa queda fuera del rellano")
    ojos = mueve(pies_pliego, (0, 1, 0), OJO)
    exige(horizontal(pies_pliego, foco) <= ALCANCE and math.dist(ojos, foco) <= 1.2 and
          not piso.corte(ojos, foco), "La placa no se puede leer desde el rellano")
    print(f"Placa · apoyo desde la llegada {100*apoyo:.1f} cm. Pies {tuple(round(v, 3) for v in pies_pliego)} · "
          f"sobran {100*margen:.1f} cm de apoyo y {100*(ALCANCE-horizontal(pies_pliego,foco)):.1f} cm de alcance.")


def carta_y_cotejo(archivo, margen):
    # El registro tenía el primer bloqueo. La carta y su carpeta comparten ahora el lado libre.
    ajuste = (.22, .02, -.68)
    if archivo:
        codigo = archivo.read_text(encoding="utf8")
        estacion = archivo.with_name("FloodedStation.cs").read_text(encoding="utf8")
        asignacion = re.search(r"feet\.localPosition\s*=\s*new Vector3\(([^)]+)\)", codigo)
        exige(asignacion, "Falta el ajuste de pies de la carta")
        ajuste = tuple(float(v.strip().rstrip("f")) for v in asignacion[1].split(","))
        exige('station.PersistentId == "sumergida.cotejo_ruta"' in codigo and
              'ExposeGrip(station.transform.Find("Asidero de " + station.Prompt), page.ActorPosition)' in codigo,
              "Falta proyectar el foco del cotejo desde la carta")
        regla = "if(action==Use.CompareRoute&&!FloodedVillage.H(FloodedVillage.Letter))returnAvailability.Hidden;"
        exige(regla in "".join(estacion.split()), "La carpeta puede tapar la carta antes de leerla")
        constructor = Path(__file__).resolve().parents[3]/"ElBosque/Assets/_Project/Editor/SandboxBuilder.SumergidaViaje.cs"
        fuente = constructor.read_text(encoding="utf8")
        exige('Set(page,"readFromReach",p=>p.boolValue=true)' in fuente and
              'SetInt(s,"priority",3)' in fuente, "Cambió la lectura desde el alcance o la prioridad de las estaciones")
    pies = tuple(a+b for a, b in zip((-8.32, 2.30, 12.55), ajuste))
    carta = pliego("Carta", pies, (-8.32, 2.76, 12.46), DEPOSITO, pies, margen)
    carpeta = pliego("Cotejo", pies, (-9.81, 2.65, 13.10), CABANA, pies, margen)
    # Desde los pies del lector, mirando al frente (+Z). Fórmula del Interactor.
    def puntuacion(punto, prioridad, retenido):
        distancia = horizontal(pies, punto)
        orientacion = (punto[2]-pies[2])/distancia
        exige(orientacion >= .20, "El punto queda detrás del lector")
        return 10*prioridad + 2*orientacion - distancia + (.5 if retenido else 0.)
    lectura = puntuacion(carta, 0, True)
    cotejo = puntuacion(carpeta, 3, False)
    exige(cotejo > lectura, "La carpeta no recupera el foco tras la lectura")
    print(f"Prioridad · carta retenida {lectura:.2f}, carpeta {cotejo:.2f}. Oculta hasta leer la carta, la carpeta gana después.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codigo", type=Path, help="ruta de FloodedVillage.cs")
    archivo = parser.parse_args().codigo
    paso, asa, alto, tramo, bajada, margen = distancias(archivo)
    inferior = mueve(ESCALA, INTERIOR, paso)
    superior = mueve(mueve(inferior, INTERIOR, -asa), (0, 1, 0), alto)
    pie = mueve(mueve(inferior, INTERIOR, tramo), (0, 1, 0), -bajada)
    exige(BARANDA.corte(mueve(ARRIBA, (0, 1, 0), OJO), PIEZA), "No se reproduce la baranda entre rellano y pieza")
    exige(margen_piedra(ESCALA)>0 and margen_piedra(inferior)<0<margen_piedra(superior), "Asideros en el lado incorrecto")
    exige(margen_piedra(pie)<-RADIO and margen_piedra(REGRESO)<-RADIO, "La cápsula roza el canto del rellano")
    exige(margen_piedra(ARRIBA)>RADIO and abs(pie[1]-.60)<.05, "El paso no termina sobre el piso seco")
    exige(all(BARANDA.margen(p)>.04 for p in (superior, inferior)), "Asidero demasiado cerca de la baranda")
    print(f"Escala 478587350 · asidero de vuelta a {100*margen_piedra(ESCALA):.1f} cm dentro de la piedra antes y {-100*margen_piedra(inferior):.1f} cm fuera ahora")
    print(f"Baranda {BARANDA.file_id} · márgenes superior e inferior {100*BARANDA.margen(superior):.1f} y {100*BARANDA.margen(inferior):.1f} cm")
    comprueba("Bajar", ARRIBA, superior, (BARANDA,))
    comprueba("Recoger", pie, PIEZA, (BARANDA,))
    comprueba("Volver", REGRESO, inferior, (BARANDA,))
    # sumergida.registro_evacuacion, point y subject 606713234, actorPoint 338655029.
    asiento = (-9.44, 2.32, 11.10)
    registro = pliego("Registro", asiento, (-9.44, 2.76, 11.69), CABANA, asiento, margen)
    comprueba("Registro desde la posición de play1", FALLO, registro, (CABANA, DEPOSITO))
    placa(archivo)
    carta_y_cotejo(archivo, margen)
    print("OK · alcance mirando al foco y visión contra los obstáculos medidos. Pendiente de confirmar en Play lo que aún no se haya jugado.")


if __name__ == "__main__":
    main()
