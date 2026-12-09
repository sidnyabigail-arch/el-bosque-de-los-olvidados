"""Utilería portátil de C06. Medidas en metros Unity y pivotes de operación bajo los dedos del gato."""
import math
import sys
from pathlib import Path

# Usa el mismo taller de mallas y paleta de Coro_Ruina; se ejecuta desde la raíz del proyecto.
sys.path.insert(0, str(Path.cwd() / "Art/scripts"))
from kit_formas import bloque, elipsoide, piece, ring, termina, tubo
from pantano_hitos import farol, perfil_viga

wood, edge, iron, copper = "MaderaPantano", "MaderaHumeda", "MetalPantano", "OroPantano"
stone, light, ink = "SillarCoro", "LuzPantano", "MascaraTrazo"
tau = 2 * math.pi

def bolt(p, at, r=.016):
    elipsoide(p, at, (r,r*.65,r), copper, subdiv=1)

def wound(p, center, radius, height, turns=4, nick=False):
    x,y,z=center
    count=turns*18+1
    path=[]
    for n in range(count):
        f=n/(count-1); a=tau*turns*f
        dent=.74 if nick and .3<f<.38 else 1
        path.append((x+radius*math.cos(a)*dent,y+height*f,z+radius*math.sin(a)*dent))
    p.sweep(path, [.014]*count, copper, segments=6)

def spool(name, broken=False):
    p=piece(name)
    bloque(p,(0,.045,0),(.31,.09,.28),wood,.018,azar=.015,semilla=43)
    p.lathe([(.114,.075),(.123,.095),(.076,.112),(.071,.27),(.127,.278),(.130,.299),(.049,.313)],
            iron,segments=16)
    wound(p,(0,.12,0),.09,.14,5,broken)
    for angle in (0,2.15,4.3):
        bolt(p,(.103*math.cos(angle),.298,.103*math.sin(angle)),.011)
    if broken:
        tubo(p,[(.083,.20,0),(.151,.19,-.035),(.147,.130,-.056)],[.013,.010,.006],copper,2,6)
    else:
        bloque(p, (.067,.108,-.10),(.082,.06,.025),stone,.006)
        tubo(p,[(.042,.115,-.118),(.072,.13,-.118),(.081,.116,-.118)],[.003]*3,copper,2,5)

def sign():
    p=piece("Poste_Rumbos")
    bloque(p,(0,.233,0),(.087,.47,.091),edge,.011,azar=.028,semilla=2)
    for i,(w,y) in enumerate(((.46,.43),(.39,.327))):
        bloque(p,(-.018*i,y,-.025), (w,.103,.059),wood,.014,azar=.02,semilla=12+i)
        for x in (-.15,.13): bolt(p,(x,y,-.063),.013)
    for z in (-.062,.013):
        tubo(p,[(-.12,.395,z),(-.035,.44,z),(.045,.407,z),(.126,.466,z)],[.009]*4,copper,2,5)
    ring(p,(0,.211,0),"y",.064,.020,.009,8,"CuerdaPantano")

def lamp():
    p=piece("Farol_Viajero")
    farol(p,0,.325,0,1.10)
    ring(p,(0,.37,.054),"z",.046,.010,.008,12,iron)
    p=piece("Mecha_Encendida")
    elipsoide(p,(0,0,0),(.042,.066,.043),light,subdiv=2)
    p=piece("Caja_Aceite")
    bloque(p,(0,.14,0),(.36,.26,.26),edge,.015)
    for i in range(4):
        bloque(p,(-.139+i*.093,.15,-.131),(.085,.243,.019),wood,.006,azar=.03,semilla=i)
    for x in (-.16,.16):
        bloque(p,(x,.15,0),(.033,.279,.294),edge,.008)
    perfil_viga(p,(-.147,.035,-.149),(.142,.25,-.149),.031,.034,wood)
    for x in (-.11,0,.11):
        p.lathe([(.037,.249),(.036,.306),(.017,.315),(.015,.339)],"PinturaRoja",center=(x,0,-.015),segments=8)
        bloque(p,(x,.34,-.015),(.028,.015,.028),wood,.004)

def bench():
    p=piece("Lector_Tres")
    bloque(p,(0,.13,0),(.56,.25,.34),edge,.025,azar=.025)
    for x in (-.19,.19):
        bloque(p,(x,.269,0),(.073,.036,.38),copper,.007)
        bolt(p,(x,.294,-.136))
    p.lathe([(.117,.259),(.122,.275),(.075,.295),(.065,.37)],iron,segments=16)
    wound(p,(0,.291,0),.077,.060,2)
    p=piece("Auricular_De_Timon")
    bloque(p,(0,.07,0),(.28,.14,.23),edge,.014)
    tubo(p,[(-.09,.12,0),(-.10,.26,-.016),(0,.36,.016),(.097,.26,0),(.085,.145,0)],[.018]*5,copper,4,7)
    for x in (-.09,.09): elipsoide(p,(x,.18,-.015),(.041,.075,.047),iron)
    p=piece("Cadran_De_Presion")
    p.lathe([(.192,.03),(.207,.055),(.184,.08),(.131,.204),(.18,.26),(.19,.28),(.173,.304)],iron,segments=24)
    p.lathe([(.174,.300),(.169,.307)],stone,segments=24)
    for n in range(8):
        a=math.radians(-124+n*35)
        tubo(p,[(r*math.sin(a),.31,r*math.cos(a)) for r in (.12,.156)],[.006,.009],copper,1,5)
    p=piece("Indice_Grabado")
    p.hull([(-.020,0,0),(.018,0,0),(0,.010,.145),(0,.021,0),(-.009,0,-.048)],ink)
    bolt(p,(0,.018,0))
    p=piece("Lengueta_Contacto")
    p.hull([(-.055,-.13,.006),(.055,-.13,.006),(.044,.147,.014),(-.044,.147,.014),(0,.096,-.046),(0,-.1,-.039)],copper)
    ring(p,(0,.118,-.015),"z",.044,.011,.009,12,iron)
    for n in range(1,4):
        p=piece("Asiento_Contacto_"+str(n))
        bloque(p,(0,.105,0),(.22,.205,.19),edge,.023)
        for j in range(n):
            x=(j-(n-1)/2)*.042
            perfil_viga(p,(x,.074,-.099),(x,.15,-.106),.010,.012,copper)
    p=piece("Acta_Con_Sello")
    bloque(p,(0,0,0),(.258,.034,.23),edge,.009)
    p.hull([(-.118,.018,-.101),(.116,.018,-.1),(.119,.032,.098),(-.11,.039,.105),(-.1,.010,.04)],stone)
    for z in (-.03,.002,.033): perfil_viga(p,(-.08,.026,z),(.035,.029,z),.006,.004,ink)
    elipsoide(p,(.075,.028,-.067),(.028,.010,.021),"PinturaRoja",subdiv=2)

def chorus():
    p=piece("Mascara_Valvula")
    p.lathe([(.16,.015),(.17,.042),(.108,.083),(.105,.15),(.071,.18),(.065,.48),(.127,.50),(.12,.55)],iron,segments=15)
    wound(p,(0,.18,0),.078,.218,3)
    # Una rejilla acampanada, dos tornillos laterales y volante trasero separan la defensa de una cara viva.
    elipsoide(p,(0,.615,0),(.184,.174,.10),"MascaraPantano",subdiv=2)
    for x in (-.18,.18): elipsoide(p,(x,.621,0),(.032,.045,.048),copper,subdiv=1)
    for n in range(4):
        y=.526+n*.044
        w=.093-.016*abs(1.4-n)
        tubo(p,[(-w,y,-.092),(0,y-.007,-.109),(w,y,-.092)],[.011,.014,.011],ink,3,6)
    ring(p,(0,.612,.106),"z",.13,.019,.012,18,copper)
    for a in (0,tau/3,2*tau/3):
        perfil_viga(p,(0,.612,.11),(.12*math.sin(a),.612+.12*math.cos(a),.11),.012,.014,iron)
    p=piece("Fenda_De_Laton")
    tubo(p,[(0,-.19,0),(-.03,-.083,-.019),(.018,-.01,-.028),(-.018,.073,-.016),(.008,.201,0)],
         [.017,.025,.029,.025,.014],"MascaraLuz",3,7)
    p=piece("Onda_De_Descarga")
    # El borde sigue legible contra suelo pálido y bajo la lluvia: contorno oscuro + diente interior luminoso.
    for r,w,m in ((.92,.075,ink),(.88,.06,light)):
        ring(p,(0,.018,0),"y",r,w,.007,32,m)
    for j in range(8):
        a=j*tau/8
        p.hull([(r*math.cos(a+da),.024,r*math.sin(a+da)) for r,da in ((.70,0),(.875,-.09),(.875,.09))]
               +[(.81*math.cos(a),.038,.81*math.sin(a))],copper)
    p=piece("Brazo_De_Descarga")
    perfil_viga(p,(0,-.226,0),(0,.18,-.029),.070,.067,iron)
    ring(p,(0,.20,-.03),"z",.078,.028,.018,14,copper)
    for x in (-.07,.07): elipsoide(p,(x,-.19,0),(.041,.048,.04),copper,subdiv=1)
    p=piece("Resguardo_Interior")
    for i in (-1,0,1):
        x=i*.116
        tubo(p,[(x,.012,-.161),(x,.16,-.184),(x,.312,-.161),(x,.36,-.09)], [.014]*4,copper,3,6)
    for y in (.07,.27):
        perfil_viga(p,(-.151,y,-.179),(.151,y,-.179),.037,.025,iron)

sign();spool("Bobina_Doblada",True);spool("Bobina_De_Registro");lamp();bench();chorus()
termina("Instrumentos del Pantano",view="iso",fondo=(.18,.21,.21))
