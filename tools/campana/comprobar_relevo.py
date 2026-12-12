"""Valida en lectura la continuidad del pozo auténtico hasta el pie del Corazón."""
import argparse
from hashlib import sha256
import json
from math import dist
from pathlib import Path

PROYECTO = Path(__file__).resolve().parents[2]
POZO = PROYECTO / "Art/Valdara/jugabilidad/campana-continua-linux-2026-12-11/relevo-r6/c10-red-del-pozo.json"
SHA_POZO = "fed31f966eb419a4478034589579481a849333d6a18ff1dd70b6281a186690b8"
REQUISITOS = {
    "plano y ruta del mercado": ["subbosque.regreso_fijado", "subbosque.atajo_al_mercado", "subbosque.atajo_a_terraza"],
    "lector y copia": ["subbosque.lector_preparado", "subbosque.filtro_identificado"],
    "cuatro decisiones": ["pacto.decide." + persona for persona in ("mora", "brumo", "lira", "timo")],
    "tres entregas físicas": ["pacto.entregado.testimonio_" + prueba for prueba in ("memoria", "cambio", "despedida")],
    "cinta anudada en el poste": ["subbosque.cinta_anudada", "subbosque_pip_elio_rescatados"],
    "salida hacia el Corazón": ["pacto.autoridad_distribuida", "pacto.lista_de_partida", "corazon_partida_acordada"],
}


def comprobar(original, relevo):
    fallos = []
    for campo in ("evidenceIds", "placeNames", "consumed"):
        perdidos = sorted(set(original[campo]) - set(relevo[campo]))
        if perdidos:
            fallos.append(f"Faltan {campo} de la partida del pozo: {', '.join(perdidos)}")
    marcas = set(relevo["flags"])
    for nombre, necesarias in REQUISITOS.items():
        faltan = sorted(set(necesarias) - marcas)
        if faltan:
            fallos.append(f"{nombre}: falta {', '.join(faltan)}")
    if "subbosque.cinta_devuelta" in marcas:
        fallos.append("La cinta figura como devuelta a Pip")
    if "El pozo y el mercado" not in relevo["placeNames"]:
        fallos.append("Falta la anotación del plano del mercado")
    if "cumbres.nara.plano_cotejado" not in marcas:
        fallos.append("Falta el cotejo del plano de Nara conservado desde C08")
    punto = relevo["position"]
    if relevo["scene"] != "CorazonBlanco" or dist((punto["x"], punto["z"]), (0, -68.2)) > 5:
        fallos.append(f"La posición de llegada es {relevo['scene']} {punto}")
    return fallos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partida", type=Path)
    args = parser.parse_args()
    base = POZO.read_bytes()
    if sha256(base).hexdigest() != SHA_POZO:
        parser.exit(1, "Cambió el archivo de referencia del pozo\n")
    datos = args.partida.read_bytes()
    print(f"SHA-256 relevo {sha256(datos).hexdigest()}")
    try:
        partida = json.loads(datos)
        fallos = comprobar(json.loads(base), partida)
    except (ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Ranura inválida: {error}\n")
    if fallos:
        parser.exit(1, "\n".join(fallos) + "\n")
    print(f"{partida['label']} · {len(partida['evidenceIds'])} pruebas · mapa, cuatro decisiones, tres entregas y cinta anudada")


if __name__ == "__main__":
    main()
