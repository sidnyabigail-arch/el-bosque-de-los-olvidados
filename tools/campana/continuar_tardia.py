"""Conductor externo de campaña. Requiere el observador de esta carpeta y las entradas de la sesión."""
import argparse
import math
import subprocess
import sys
import time

from acciones import focus, talk, use
from enlace_c09_c13 import sugerir
from mando_ruta import buttons, control, directions, root, state, walk
from rutas_c09_c13 import ROUTES, TALLER_MOSAICO, ANDEN, ARCO, CARPINTERIA, TIMO, bridge_to_lira, path


def rumbo(frame, dx, dz):
    yaw = math.degrees(math.atan2(dx, dz)) - frame["cameraYaw"]
    return directions[int(((yaw + 22.5) % 360) // 45)]


def hacia(frame, target, margen):
    dx, dz = target["x"] - frame["x"], target["z"] - frame["z"]
    distancia = math.hypot(dx, dz)
    buttons(rumbo(frame, dx, dz) if distancia > margen else ())
    return distancia


def evasion(s, deseado):
    vx,vz=deseado
    length=max(.01,math.hypot(vx,vz))
    vx,vz=vx/length,vz/length
    urgencia=False
    for marca in s.get("avisos",[]):
        ox,oz=s["x"]-marca["origen"]["x"],s["z"]-marca["origen"]["z"]
        fx,fz=marca["rumbo"]["x"],marca["rumbo"]["z"]
        recta=marca["patron"] in ("Embate","Irrupcion")
        if recta:
            sx,sz=fz,-fx
            if sx*vx+sz*vz<0:sx,sz=-sx,-sz
            vx,vz=sx,sz
        elif math.hypot(ox,oz)<3.7:
            if marca["patron"]=="Cerco":
                if math.hypot(ox,oz)>.12:vx,vz=ox,oz
            elif abs(ox*fx+oz*fz)<1.6:
                signo=1 if ox*fx+oz*fz>=0 else -1
                vx,vz=signo*fx,signo*fz
        else:continue
        if .0<=marca["hastaImpacto"]<.25:urgencia=True
    length=max(.01,math.hypot(vx,vz))
    vx,vz=vx/length,vz/length
    best=-math.inf
    for n in range(-6,7):
        angle=math.radians(n*30)
        x,z=vx*math.cos(angle)-vz*math.sin(angle),vx*math.sin(angle)+vz*math.cos(angle)
        score=x*vx+z*vz
        for crack in s.get("grietas",[]):
            a,b=crack["inicio"],crack["fin"]
            ex,ez=b["x"]-a["x"],b["z"]-a["z"]
            for step in range(1,5):
                px,pz=s["x"]+.38*step*x-a["x"],s["z"]+.38*step*z-a["z"]
                t=max(0,min(1,(px*ex+pz*ez)/max(.0001,ex*ex+ez*ez)))
                score-=max(0,1.25-math.hypot(px-t*ex,pz-t*ez))*(5-step)
        score-=3*max(0,math.hypot(s["x"]+1.4*x-s["center"]["x"],s["z"]+1.4*z-s["center"]["z"])-8.9)
        if score>best:best,result=score,(x,z)
    return result,urgencia


def arena():
    """Los tiempos y objetivos se leen en cada muestra del combate iniciado por el jugador."""
    deadline = time.monotonic() + 180
    last_hit = last_pulse = last_dodge = 0
    while time.monotonic() < deadline:
        s = state()
        if s["hearts"] <= 0:
            buttons(())
            pause=time.monotonic()+12
            while time.monotonic()<pause and not (state()["arena"] and state()["hearts"]>0):
                time.sleep(.18)
            if not state()["arena"]:return
            continue
        if not s["arena"]:return
        now = time.monotonic()
        target = None
        pulse = attack = False
        if s["climbing"]:
            target = s["footing"]
            if s["tied"]:
                target = dict(target, z=target["z"] - .20)
            distance = hacia(s, target, .18)
            if distance <= .24 and s["tied"]:
                knot = s["knot"]
                buttons(rumbo(s, knot["x"]-s["x"], knot["z"]-s["z"]))
                attack = True
            elif distance <= .24:
                pulse = True
        elif s["fightingSeal"] and s["breach"]:
            distance = math.hypot(s["seal"]["x"]-s["x"],s["seal"]["z"]-s["z"])
            if distance>1.10:
                direction=rumbo(s,s["seal"]["x"]-s["x"],s["seal"]["z"]-s["z"])
                buttons((*direction,"Shift_L") if distance>2 else direction)
            else:buttons(())
            attack, pulse = distance < 1.55 and not s["cut"], distance < 2.3 and s["cut"]
        elif s["hasSupport"] and not s["fightingSeal"]:
            distance = hacia(s, s["support"], .8)
            attack, pulse = distance < 1.5 and not s["brokenSupport"], distance < 1.8 and s["brokenSupport"]
        else:
            around=s["seal"] if s["fightingSeal"] else s["center"]
            dx, dz = s["x"]-around["x"], s["z"]-around["z"]
            radius = max(.01, math.hypot(dx, dz))
            correction = max(-1.5, min(1.5, 2.8-radius))
            vector,dodge=evasion(s,(-dz+correction*dx,dx+correction*dz))
            buttons((*rumbo(s,*vector),"Shift_L"))
            if dodge and now-last_dodge>.65:
                control(".045","space")
                last_dodge=now
        if attack and now-last_hit > .42:
            control("button", "1", ".12")
            last_hit = now
        if pulse and now-last_pulse > .8:
            control(".16", "r")
            last_pulse = now
        time.sleep(.06)
    raise TimeoutError("El Conservador sigue en combate")


def cerca(contact, radius=1.25):
    walk(contact["x"], contact["z"], radius)


SENDERO_SUR = [(-.5,-4),(-.5,-8),(-.7,-12.9),(0,-19),(.3,-27),(-.8,-32),
               (-3,-40),(.2,-47.5),(4,-55),(2.6,-62.5),(.9,-68.4)]

def bajar_al_portal(s):
    # El cruce puede reanudarse desde cualquier parada ganada durante la bajada.
    for x,z in SENDERO_SUR:
        if s["z"]>z+.65:
            walk(x,z,.65)

PORCHE_PLAZA=[(-29.5,3.05),(-29.5,1.6),(-28,1.5),(-26.3,1.1),(-22.5,2.4),
              (-17.5,3),(-13.5,2.4),(-9.6,.6),(-6,-.9),(-3,-2.1),(2.8,-4.6),(6.9,-1.8)]
PLAZA_TIMO=ARCO[:5]+[(18.15,23.30)]
NARA=[(6.3,6.6),(2.8,8.2),(-3.8,8.2),(-6.3,6.6),(-9.6,12),(-12.6,17.5),(-13.6,20.1),(-15.35,19.52)]

def retomar_camino(s,puntos):
    nearest=min(range(len(puntos)),key=lambda i:math.hypot(s["x"]-puntos[i][0],s["z"]-puntos[i][1]))
    path(puntos[nearest:],.62)

def ruta_epilogo(s,action):
    if action=="valdara.final.hinge.0" and s["zone"]!="valdara.casa":
        retomar_camino(s,list(reversed(ARCO))+list(reversed(PORCHE_PLAZA)))
    if action=="valdara.final.messenger.0":
        if s["zone"]=="valdara.casa":
            door=next(c for c in s["contacts"] if c["id"]=="valdara.casa.puerta")
            walk(door["x"],door["z"]+.9,.26)
            if not state()["doorOpen"]:use(door["id"])
            walk(door["x"],door["z"]-.74,.25)
            s=state()
        retomar_camino(s,PORCHE_PLAZA+PLAZA_TIMO)
    if action=="valdara.final.visit.0":
        retomar_camino(s,list(reversed(PLAZA_TIMO[1:]))+NARA)

ESCALERA = [(-10.04,8.62),(-9.54,9.09),(-8.66,9.60),(-7.64,10.03),(-6.69,10.21),(-5.78,10.08),(-4.87,10.19),(-3.72,10.59),(-3.12,11.53),(-3.07,12.26)]

def puntos(points):
    path([(p["x"],p["z"]) for p in points],.18)


def aproximar_archivo(s, action):
    zone=s["zone"]
    if action=="subbosque.reparar_entrada":
        terrace=next((c for c in s["contacts"] if c["id"]=="subbosque.atajo_mercado"),None)
        if terrace and math.hypot(s["x"]-terrace["x"],s["z"]-terrace["z"])<3 and abs(s["y"]-terrace["y"])<1.6:
            use(terrace["id"])
            time.sleep(2)
    if action=="subbosque.leer_entregas":
        voice=next((c for c in s["contacts"] if c["id"]=="subbosque.voz_cuarto_contiguo" and c["ready"]),None)
        if voice:
            cerca(voice)
            use(voice["id"])
            time.sleep(.65)
            if state()["dialogue"]:talk("decides")
    if action.endswith("foto_emulsion") and zone!="subbosque.casa_fotografia":
        if s["z"]<4:
            if s["y"]>1.5:use("subbosque.atajo_mercado")
            path(reversed(TALLER_MOSAICO))
        puntos(s["photoPath"])
    if action.endswith("archivo_evacuacion") and zone=="subbosque.casa_fotografia":
        puntos(reversed(s["photoPath"]));path(ESCALERA[:5])
    if action.endswith("reparar_mordaza") and zone!="subbosque.taller_nara":
        path(ESCALERA[4:]);puntos(s["shopPath"])
    if action.endswith("colocar_testimonio_memoria") and zone=="subbosque.taller_nara":
        puntos(reversed(s["shopPath"]));path(reversed(ESCALERA));path(TALLER_MOSAICO);path(ANDEN,.35)
    if action.endswith("desde_pozo") and s["z"] < -3:
        path(reversed(ANDEN),.35);use("subbosque.atajo_terraza");time.sleep(1.5)


def siguiente(s, cinta="devolver_cinta"):
    scene = s["scene"]
    ready = {c["id"]: c for c in s["contacts"] if c.get("ready")}
    if scene=="CumbresEco" and "cumbres.paso_a_valdara" in ready:
        return "cumbres.paso_a_valdara"
    if s.get("cellar"):
        return "sotano"
    if s.get("combat") and scene=="Valdara" and s.get("enemies"):
        return "corteza"
    if scene=="Subbosque" and s.get("archiveAction"):
        task=s["archiveAction"]
        if task=="escort":return "escoltar"
        return "subbosque."+(cinta if task=="cinta" else task)
    if s.get("tracks"):
        return "huellas"
    if s.get("ended"):
        return "guardar"
    if s.get("recoveringName") and s.get("guideTarget")=="valdara.crisis.name.0":
        return "ciro"
    if s.get("arena"):
        return "arena"
    if s["dialogue"] or s["cutscene"] or s["locked"]:
        return None
    if scene == "Valdara" and s.get("zone") == "valdara.casa.nara":
        if "valdara.final.home.0" in ready:
            return "valdara.final.home.0"
        return "valdara.final.table.0" if "valdara.final.table.0" in ready else "acompanar"
    if scene=="Valdara" and s.get("restored"):
        for target in ("hinge","letter","messenger","visit"):
            identifier=f"valdara.final.{target}.0"
            if identifier in ready:
                return identifier
    tramo = sugerir(s)
    if tramo and tramo != "c09-despedidas":
        return tramo
    guide = s.get("guideTarget") or ""
    if guide=="valdara.pozo_hacia_subbosque":
        return guide
    if guide in ready and guide.startswith(("valdara.final.", "valdara.crisis.")):
        return guide
    if scene == "CorazonBlanco":
        if s.get("restored"):
            return "corazon.desde_valdara"
        if "corazon.final.falsebell.0" in ready:
            if not s["houseWindow"]:return "corazon.final.kitchenwindow.0"
            if not s["houseCups"]:return "corazon.final.kitchencups.0"
            return "corazon.final.falsebell.0"
        for i in range(2):
            for action in ("refuge", "defences", "encounter"):
                target = f"corazon.final.{action}.{i}"
                if target in ready:
                    return target
        for action in ("meetkeeper.0","principle.0","principle.1","principle.2","lastseal.0"):
            if "corazon.final."+action in ready:
                return "corazon.final."+action
    return None


def conducir(limit,cinta):
    deadline = time.monotonic() + limit
    prev = None
    repeated = 0
    while time.monotonic() < deadline:
        s = state()
        if not s.get("lateObserver"):
            raise RuntimeError("Este jugador necesita el observador regional actualizado")
        if s["dialogue"]:
            talk("decides")
            continue
        if s["cutscene"] or s["locked"]:
            buttons(())
            time.sleep(.25)
            continue
        action = siguiente(s,cinta)
        if action is None:
            # Las estaciones de la escena destino se instalan después de aparecer el gato.
            until=time.monotonic()+5
            while action is None and time.monotonic()<until:
                time.sleep(.2)
                s=state()
                if s["dialogue"] or s["cutscene"] or s["locked"]:break
                action=siguiente(s,cinta)
            if s["dialogue"] or s["cutscene"] or s["locked"]:continue
        if action is None:
            raise RuntimeError(f"Tramo sin reconocer: {s['scene']} · {s['objective']} · {s['guideTarget']}")
        key = (action, s["objective"], s.get("escortStep"))
        repeated = repeated+1 if key == prev else 0
        if repeated >= 3:
            raise RuntimeError(f"Sin progreso tras {action}")
        prev = key
        print(action, s["scene"], s["objective"], flush=True)
        if action == "guardar":
            subprocess.run([sys.executable,str(root/"guardar.py")],check=True)
            return
        if action == "ciro":
            control(".18","Tab")
            time.sleep(.4)
            for _ in range(3):
                if state()["bookTab"]==2:break
                control(".16","Right");time.sleep(.32)
            for _ in range(160):
                if state().get("place")=="La firma en la lista de mechas":break
                control(".16","Down");time.sleep(.3)
            else:raise RuntimeError("No apareció la firma de Ciro en Lugares")
            control(".16","Escape");time.sleep(.45)
            ROUTES["c09-ciro"][1]()
        elif action=="sotano":
            for target in s["pipes"]:
                walk(target["x"],target["z"],.85)
                for _ in range(3):
                    f=state();buttons(rumbo(f,target["x"]-f["x"],target["z"]-f["z"]))
                    control("button","1",".12");buttons(());time.sleep(.42)
                    control(".18","r");time.sleep(.65)
            ROUTES["c10-pozo"][1]()
        elif action=="corteza":
            subprocess.run([sys.executable,str(root/"combate.py")],check=True)
        elif action=="escoltar":
            if s["escortCross"]:
                use("subbosque.atajo_terraza")
            else:
                point=s["escortPoint"];walk(point["x"],point["z"],.35)
            until=time.monotonic()+10
            while state().get("escortStep")==s["escortStep"] and time.monotonic()<until:time.sleep(.22)
        elif action == "huellas":
            point=s["across"];walk(point["x"],point["z"],.20)
        elif action == "arena":
            try:
                arena()
            finally:
                buttons(())
        elif action in ROUTES:
            ROUTES[action][1]()
        elif action == "acompanar":
            target = next(c for c in s["contacts"] if c["id"] == "valdara.final.table.0")
            walk(target["x"]-.16, target["z"]-.20, .16)
            time.sleep(1.5)
        else:
            if action=="valdara.crisis.return.0":
                if s["z"]< -19:walk(-3.2,-14.3,1.7)
                retomar_camino(state(),[(-2.8,-10.5),(0,-8.4),(2.3,-5.62)])
                s=state()
            if action=="valdara.crisis.goodbye.0":
                retomar_camino(s,[(-4,-22),(-3.3,-18.4),(-3.2,-14.3),(-1.45,-9),(3,-5.2),(6.6,-2.7)])
                s=state()
            if action=="valdara.crisis.goodbye.1":
                retomar_camino(s,CARPINTERIA)
                s=state()
            if action=="valdara.crisis.goodbye.2":
                if not "biblioteca" in s["zone"]:bridge_to_lira()
                s=state()
            if action=="valdara.crisis.goodbye.3":
                if "biblioteca" in s["zone"]:
                    use("valdara.biblioteca.salida");time.sleep(1.6)
                retomar_camino(state(),TIMO)
                s=state()
            if action=="valdara.crisis.detector.0":
                retomar_camino(s,[(14.8,23.9),(12.4,18.4),(10.7,12.4),(7.6,7.4),(5.6,3.6)])
                s=state()
            if action.startswith("valdara.final."):
                ruta_epilogo(s,action)
                s=state()
            if action=="corazon.final.meetkeeper.0" and s["z"] < -18:
                # Rodear el pie de las columnas por el sendero entre los claros y el antepatio.
                points=[(-.8,-32),(.3,-27),(0,-19),(-.7,-12.9)]
                retomar_camino(s,points)
                s=state()
            if action=="corazon.desde_valdara":
                bajar_al_portal(s)
                s=state()
            if action.startswith("subbosque."):
                aproximar_archivo(s,action)
                s=state()
            contact = next(c for c in s["contacts"] if c["id"] == action)
            if action == "valdara.final.hinge.0" and s["zone"] != "valdara.casa":
                door=next(c for c in s["contacts"] if c["id"]=="valdara.casa.puerta")
                walk(door["x"],door["z"]-.72,.20)
                if not s["doorOpen"]:use(door["id"])
                walk(door["x"],door["z"]+.95,.18)
            if action=="corazon.final.kitchencups.0":
                # La campanilla también ocupa la mesa. Mirar las tazas desde el pasillo sur.
                walk(100.08,-1.05,.18)
                walk(100.08,-.44,.16)
            if action=="corazon.final.defences.0":
                cerca(contact,.65)
                time.sleep(1.1)
                if state()["tracks"]:continue
            cerca(contact)
            if action == "corazon.final.lastseal.0":
                focus(action)
                control(".2", "r")
            else:
                use(action, 1.25)
                time.sleep(.6)
                if action.startswith("valdara.crisis.goodbye."):
                    until=time.monotonic()+10
                    while not state()["dialogue"] and state().get("guideTarget")==action and time.monotonic()<until:
                        time.sleep(.16)
                if state()["dialogue"]:talk("decides")
                if action=="subbosque.fijar_regreso":
                    control(".18","Escape")
                    time.sleep(.4)
                if action.startswith("subbosque."):
                    time.sleep(.6)
                    if state()["mode"].lower()=="ins":
                        time.sleep(1.5);control(".18","Escape")
                if action=="corazon.final.falsebell.0":
                    if state()["dialogue"]:talk("decides")
                    control(".23","r")
            if action == "valdara.final.home.0":
                for _ in range(180):
                    t = state()
                    if t["dialogue"]:
                        talk("decides")
                    elif not t["locked"] and not t["cutscene"] and t["zone"] != "valdara.casa.nara" and t.get("ended"):
                        subprocess.run([sys.executable, str(root/"guardar.py")],check=True)
                        return
                    time.sleep(.3)
                raise RuntimeError("El paseo libre todavía no recuperó el control")
        time.sleep(.5)
    raise TimeoutError("Terminó el tiempo asignado al conductor")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--segundos",type=int,default=1800)
    p.add_argument("--cinta",choices=("devolver_cinta","anudar_cinta"),default="devolver_cinta")
    args=p.parse_args()
    try:
        conducir(args.segundos,args.cinta)
    finally:
        buttons(())
