#!/usr/bin/env python3
"""C05.03. Comprueba la geometría de las 54 configuraciones estables antes de abrir el archivo.

Ejemplo: python3 verifica-optica.py --codigo ElBosque/Assets/_Project/Scripts/Mission/GardenGreenhouse.cs
Sin --codigo reproduce el cálculo con las medidas documentadas, sin leer ningún archivo.
No arranca Unity. El modelo no evalúa oclusiones, animación, interacción ni guardado.
"""
import argparse
from collections import Counter
from itertools import product
import math
from pathlib import Path
import re

# SandboxBuilder.JardinInvernadero.cs, Mirror, emitter, receiver y pivotSelector.
# Coordenadas (X, Z) locales de la sala, en metros. Los tres contactos están a Y = 1,02.
EMISOR = (-1.52, -3.83)
OESTE, ESTE, LENTE = (-1.52, -1.28), (1.52, -1.28), (1.52, 1.95)
EJE, RADIO = (-.20, 1.29), .252
RELIEVES = ("Flor", "Hoja", "Copo")

# GardenGreenhouse.cs, MirrorAngle, IndexAngle, Pose, Wall y Trace.
ANGULOS = ((-70, -45, -20), (-95, -70, -45), (-65, 0, 65))
LIMITES = (3.62, 4.25)
TOLERANCIA, VELOCIDAD = 2, 10


def exige(condicion, mensaje):
    if not condicion:
        raise SystemExit("FALLO · " + mensaje)


def cotejar(codigo):
    """El cálculo queda invalidado si cambian las fórmulas que describe."""
    texto = re.sub(r"\s+", "", codigo.read_text(encoding="utf-8-sig"))
    for fragmento in (
        "returnwest?-70f+position*25f:-95f+position*25f;",
        "IndexAngle()=>-65f+65f*PositionOf(Selector);",
        "Segment(incoming,a-Vector3.forward*2.55f,a);",
        "Vector3.Reflect(Vector3.forward,westMirror.localRotation*Vector3.forward)",
        "Vector3.Reflect(Vector3.right,eastMirror.localRotation*Vector3.forward)",
        "hitsEast=PositionOf(West)==1&&Vector3.Angle(first,b-a)<2f;",
        "hitsReceiver=hitsEast&&PositionOf(East)==2&&Vector3.Angle(second,lens-b)<2f;",
        "end=hitsEast?(hitsReceiver?lens:Wall(b,second)):Wall(a,first);",
        "dir.x>0?3.62f:-3.62f", "dir.z>0?4.25f:-4.25f",
        "returnorigin+dir*Mathf.Min(x,z);", "travelled+=10f*Time.deltaTime;",
        "selected=hub+pointer.localRotation*Vector3.forward*.252f;",
        "if(!GameState.Reached(Lit)&&GameState.Reached(Wear)&&PositionOf(West)==1&&"
        "PositionOf(East)==2&&PositionOf(Selector)==1&&Mathf.Abs(Mathf.DeltaAngle(westAngle,eastAngle))<.1f&&"
        "Mathf.Abs(Mathf.DeltaAngle(eastAngle,-45f))<.1f&&Mathf.Abs(indexAngle)<.1f){GameState.SetFlag(Lit);",
    ):
        exige(fragmento in texto, "Cambió la fórmula del modelo en " + codigo.name + " · " + fragmento[:70])


def direccion(a, b):
    d = math.dist(a, b)
    exige(d > 0, "Dos contactos coinciden")
    return (b[0]-a[0])/d, (b[1]-a[1])/d


def rumbo(grados):
    giro = math.radians(grados)
    return math.sin(giro), math.cos(giro)


def refleja(incidente, grados):
    nx, nz = rumbo(grados)
    x, z = incidente
    k = 2 * (x*nx + z*nz)
    return x-k*nx, z-k*nz


def apunta(rayo, origen, destino):
    x, z = rayo
    u, v = direccion(origen, destino)
    return math.degrees(math.atan2(abs(x*v-z*u), x*u+z*v)) < TOLERANCIA


def pared(origen, rayo):
    # Primer corte positivo con el rectángulo de Wall. Una dirección paralela no corta su plano.
    d = min((math.copysign(limite, v)-p)/v for limite, p, v in zip(LIMITES, origen, rayo) if abs(v) > 1e-9)
    punto = tuple(p+v*d for p, v in zip(origen, rayo))
    exige(d > 0 and math.isclose(max(abs(p)/b for p, b in zip(punto, LIMITES)), 1), "Impacto fuera del vidrio")
    return punto


def comprobar():
    cuenta, impactos, soluciones = Counter(), {}, []
    recorrido = 0
    exige(math.isclose(math.dist(EMISOR, OESTE), 2.55) and direccion(EMISOR, OESTE) == (0, 1),
          "El rosetón no está alineado con la entrada del primer espejo")
    exige(direccion(OESTE, ESTE) == (1, 0), "El segundo espejo no recibe el haz desde el oeste")
    for o, e, s, leido in product(range(3), range(3), range(3), (False, True)):
        oeste, este, aguja = (angulos[i] for angulos, i in zip(ANGULOS, (o, e, s)))
        primero = refleja(direccion(EMISOR, OESTE), oeste)
        segundo = refleja(direccion(OESTE, ESTE), este)
        recibe = apunta(primero, OESTE, ESTE)
        ilumina = recibe and apunta(segundo, ESTE, LENTE)
        exige(recibe == (o == 1) and ilumina == (o == 1 and e == 2), f"Reflexión incoherente en {o}, {e}")
        origen, rayo = (ESTE, segundo) if recibe else (OESTE, primero)
        destino = LENTE if ilumina else pared(origen, rayo)
        recorrido = max(recorrido, (math.dist(OESTE, ESTE) if recibe else 0) + math.dist(origen, destino))
        cuenta["receptor" if ilumina else "desvío este" if recibe else "desvío oeste"] += 1
        if not ilumina:
            impactos["este" if recibe else "oeste", e if recibe else o] = destino

        # La geometría del selector se contrasta con los tres relieves del banco.
        marca = tuple(p+v*RADIO for p, v in zip(EJE, rumbo(aguja)))
        relieve = tuple(p+v*.252 for p, v in zip(EJE, rumbo(-65+s*65)))
        exige(math.dist(marca, relieve) < .001, "La aguja no coincide con " + RELIEVES[s])
        abre = leido and (o, e, s) == (1, 2, 1) and abs(oeste-este) < .1 and abs(este+45) < .1 and abs(aguja) < .1
        exige(abre == (ilumina and leido and RELIEVES[s] == "Hoja"), "El archivo no concuerda con la luz y el desgaste")
        if abre:
            soluciones.append((o, e, s, leido))

    exige(cuenta == {"desvío oeste": 36, "desvío este": 12, "receptor": 6}, "Distribución inesperada")
    exige(len(set(impactos.values())) == 4, "Se solapan impactos de distintas muescas")
    exige(soluciones == [(1, 2, 1, True)], "No hay una única solución")
    print("OK · 54 estados. 36 desvíos desde el oeste, 12 desde el este y 6 llegadas al receptor.")
    for (espejo, muesca), (x, z) in sorted(impactos.items()):
        print(f"  {espejo} {muesca} · vidrio en X {x:.3f} m, Z {z:.3f} m")
    print("OK · Única apertura con oeste 1, este 2, hoja 1 y desgaste leído. Los índices empiezan en 0.")
    print(f"Recorrido máximo del pulso desde el primer espejo · {recorrido:.3f} m, {recorrido/VELOCIDAD:.3f} s ideales.")
    print("Requiere Play · puntería con mando, visibilidad, movimiento reducido, recarga y apertura de la reja.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--codigo", type=Path, help="Contrastar las fórmulas con la copia de GardenGreenhouse.cs")
    args = parser.parse_args()
    if args.codigo:
        exige(args.codigo.is_file(), "Falta " + str(args.codigo))
        cotejar(args.codigo)
        print("OK · Fórmulas cotejadas con", args.codigo)
    comprobar()
