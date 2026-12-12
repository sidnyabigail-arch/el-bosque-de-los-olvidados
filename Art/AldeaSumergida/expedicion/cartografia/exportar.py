"""Blender --background --factory-startup --python exportar.py -- <versión nueva>."""
from pathlib import Path
import sys

folder = Path(__file__).resolve().parent
region = folder.parents[1]
sys.path[:0] = [str(folder), str(region.parent / "scripts")]

from sumergida_base import export, piece
from amarre import amarre
from mapas import mapa
from mueble import mueble

version = int(sys.argv[sys.argv.index("--") + 1])
source = folder / f"CartografiaDelMuelle_v{version}.blend"
if source.exists():
    raise FileExistsError(f"La versión {version} ya existe. Elige otra.")
mueble(piece("Atril_de_la_lonja"))
mapa(piece("Carta_de_la_calle"), False)
mapa(piece("Carta_del_puente"), True)
amarre(piece("Amarre_del_ponton"))
export(str(source), str(region / "fbx" / "Sumergida_Cartografia.fbx"),
       collection_name="Cartografía y amarres del muelle")
