#!/usr/bin/env python3
"""Identifica los puntos de inicio y fin del recorrido jugable de C07."""
import argparse
import json
import math
from pathlib import Path

TRAMOS = ("planos", "refugio", "reloj", "barquero", "cumbres")
LLEGADA = {"sumergida_llegada", "testimonio_cambio", "testimonio_memoria"}
ESCLUSA = {
    "sumergida.plano_archivo", "sumergida.plano_actual", "sumergida_plano_cotejado",
    "sumergida_agua_baja", "sumergida_pieza_de_ancla", "sumergida_bomba_reparada",
    "sumergida_refugio_anclado",
}
REGISTRO = {"sumergida.registro_evacuacion"}
PRUEBA = "sumergida_retencion"
RELOJ = {"sumergida_acceso_frontal", "sumergida_acceso_lateral",
         "sumergida.fecha_0", "sumergida.fecha_1", "sumergida.fecha_2", PRUEBA}
LLAVE = "sumergida_llave_del_camino"
RUTA = "sumergida_ruta_cotejada"
BARQUERO = {
    "sumergida_barquero_encontrado", "sumergida_barquero_libre", LLAVE,
    "sumergida_ascenso_felino", "sumergida.placa_de_ruta", "sumergida.carta_de_nara", RUTA,
    "sumergida_orden_cortada_0", "sumergida_orden_cortada_1", "sumergida_orden_cortada_2",
}
CUMBRES = {"cumbres_llegada"}
NIVELES = (LLEGADA, ESCLUSA, REGISTRO, RELOJ, BARQUERO, CUMBRES)
SALIDAS = {"planos": 2, "refugio": 2, "reloj": 3, "barquero": 4, "cumbres": 5}
ETIQUETAS = {
    "planos": "Registro de evacuación del manantial",
    "refugio": "Registro de evacuación del manantial",
    "reloj": "Las tres fechas del relojero",
    "barquero": "Rumbo a las Cumbres del Eco",
    "cumbres": "Primera llegada a las Cumbres del Eco",
}


def revisar(partida, tramo, salida):
    nivel = SALIDAS[tramo] if salida else TRAMOS.index(tramo)
    escena = "CumbresEco" if nivel == 5 else "AldeaSumergida"
    if partida.get("scene") != escena:
        raise ValueError("El recorrido debe empezar o acabar en " + escena)
    hitos = set(partida["flags"]) | set(partida["consumed"])
    faltan = set().union(*NIVELES[:nivel+1]) - hitos
    if faltan:
        raise ValueError("Faltan hitos del recorrido: " + ", ".join(sorted(faltan)))
    sobrantes = set().union(*NIVELES[nivel+1:]) & hitos
    if sobrantes:
        raise ValueError("La partida ya contiene hitos de otro tramo: " + ", ".join(sorted(sobrantes)))
    if salida and partida.get("label") != ETIQUETAS[tramo]:
        raise ValueError("No se encontró el guardado de salida «" + ETIQUETAS[tramo] + "»")

    x, y, z = (partida["position"][eje] for eje in "xyz")
    if not all(isinstance(n, (int, float)) and math.isfinite(n) for n in (x, y, z)):
        raise ValueError("La partida debe incluir coordenadas finitas.")
    if nivel == 0 and not (-5.5 < x < .5 and .3 < y < 1.4 and -16 < z < -12):
        raise ValueError("El gato debe quedar junto a los dos planos del muelle.")
    if nivel in (1, 2, 4) and not (-12.5 < x < -7.8 and 2 < y < 2.9 and 9.5 < z < 14):
        raise ValueError("El gato debe estar en la terraza del manantial.")
    if nivel == 3 and not (62.4 < x < 67.6 and 7.9 < y < 9 and .9 < z < 5.1):
        raise ValueError("El gato debe quedar dentro del taller del relojero.")

    if nivel >= 3 and partida["evidenceIds"].count(PRUEBA) != 1:
        raise ValueError("El cuaderno debe tener una sola prueba de retención.")
    if nivel >= 4:
        inventario = list(zip(partida["itemIds"], partida["itemCounts"], strict=True))
        if [(i, n) for i, n in inventario if i == LLAVE] != [(LLAVE, 1)]:
            raise ValueError("La partida debe contener una única llave del último camino.")
        if partida["evidenceIds"].count(RUTA) != 1:
            raise ValueError("El cuaderno debe tener una sola placa cotejada.")
    return f"{tramo} {'salida' if salida else 'entrada'} · {partida['label']} · {escena} · ({x:.2f}, {y:.2f}, {z:.2f})"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tramo", choices=TRAMOS)
    cli.add_argument("archivo", type=Path)
    cli.add_argument("--salida", action="store_true")
    args = cli.parse_args()
    try:
        partida = json.loads(args.archivo.read_text(encoding="utf-8"))
        print(revisar(partida, args.tramo, args.salida))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        cli.exit(2, f"{args.archivo} · {error}\n")


if __name__ == "__main__":
    main()
