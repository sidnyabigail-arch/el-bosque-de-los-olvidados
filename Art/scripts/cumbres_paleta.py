"""Prepara el catálogo de tintas de FBX que lee JsonUtility al construir Cumbres."""
import ast
import json
from pathlib import Path

scripts = Path(__file__).resolve().parent
region = scripts.parent / "CumbresEco" / "referencia"
carpeta = region / "paletas"


def constantes(archivo, variable):
    nodos = ast.parse((scripts / archivo).read_text()).body
    expresion = next(n.value for n in nodos if isinstance(n, ast.Assign)
                     and any(isinstance(t, ast.Name) and t.id == variable for t in n.targets))
    return ast.literal_eval(expresion)


def guardar(ruta, contenido):
    ruta.write_text(json.dumps(contenido, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


arbolado = constantes("cumbres_arbolado.py", "PIGMENTOS")
muestras = constantes("cumbres_muestras.py", "COLORES") | {k:v for k,v in arbolado.items() if "Hoja" not in k}
naturaleza = muestras | arbolado | constantes("cumbres_naturaleza.py", "PALETA")
for kit, colores in (("Cumbres_Muestras", muestras), ("Cumbres_Naturaleza", naturaleza)):
    guardar(carpeta / (kit + ".json"), {k: "#" + v for k, v in colores.items()})
pigmentos = []
for ruta in sorted(carpeta.glob("Cumbres_*.json")):
    for clave, valor in json.loads(ruta.read_text()).items():
        rgb = valor.lstrip("#")
        if len(rgb) != 6 or not all(c in "0123456789abcdef" for c in rgb.lower()):
            raise ValueError(f"{ruta.name} {clave}: {valor}")
        pigmentos.append({"kit": ruta.stem, "material": clave, "rgb": rgb})
guardar(region / "paleta-unity.json", {"pigmentos": pigmentos})
