"""Pinos abanderado y joven del claro de Cumbres. Las dos especies usan sus medidas reales."""
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPTS))
from cumbres_arbolado import PIGMENTOS, pino_alpino
from kit_formas import termina

if __name__ == "__main__":
    modelos = [pino_alpino("Pino_Abanderado",6.75,3.60,3.09,916,6),
               pino_alpino("Pino_Joven",2.93,1.96,1.62,216,4)]
    paleta = {k: "#" + PIGMENTOS[k] for k in sorted({k for p in modelos for k in p.mats})}
    ruta = SCRIPTS.parent/"CumbresEco/referencia/paletas/Cumbres_Pinar.json"
    ruta.write_text(json.dumps(paleta,indent=2)+"\n")
    termina("Cumbres · pino de viento y pino de refugio","iso",(.22,.24,.27))
