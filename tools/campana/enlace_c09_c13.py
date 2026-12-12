"""Selección pura de tramos C09–13 para el conductor. Importar sugerir no activa XTest."""
from math import hypot

# El punto de entrada importa: tener el hito correcto a otro lado de un puente no autoriza
# a tomar el tramo desde allí. La guía es el destino que publica la interfaz real del juego.
MATCHES = (
    ('Valdara','valdara.crisis.goodbye.0',-3,-18,10,'c09-despedidas'),
    ('Valdara','valdara.crisis.lampplan.0',3,-4,7,'c10-mesa'),
    ('Valdara','valdara.crisis.bridgelamp.1',3,-4,7,'c10-puente-nordeste'),
    ('Valdara','valdara.crisis.escort.1',18,46,7,'c10-puente-sur'),
    ('Valdara','valdara.crisis.witnessbrumo.0',-4,-22,5,'c10-casa'),
    ('Valdara','valdara.final.assembly.0',2.65,-1.1,5,'c12-asamblea'),
    ('Valdara','valdara.salida_hacia_corazon',7,-1,6,'c12-arco'),
)

def sugerir(frame):
    if frame.get('locked') or frame.get('dialogue') or frame.get('combat') or frame.get('cutscene'):
        return None
    for scene,guide,x,z,radius,segment in MATCHES:
        if frame.get('scene')!=scene or frame.get('guideTarget')!=guide: continue
        if hypot(frame['x']-x,frame['z']-z)<=radius:
            # Durante la defensa la guía ya pide la escolta mientras la Corteza sigue viva.
            if segment=='c10-puente-sur' and 'espera mi señal' not in (frame.get('objective') or ''):
                return None
            return segment
    return None

def ejecutar_si_coincide(segmento):
    """Entrada explícita del conductor continuo. Comprueba de nuevo el estado antes de pasar los controles."""
    from mando_ruta import state, buttons
    from rutas_c09_c13 import ROUTES
    frame=state()
    if sugerir(frame)!=segmento or segmento not in ROUTES: return False
    try: ROUTES[segmento][1]()
    finally: buttons(set())
    return True
