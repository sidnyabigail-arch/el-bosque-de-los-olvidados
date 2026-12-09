"""Utilería del relojero, del recinto estanco y del embarcadero. Unidades de la aldea en metros."""
from pathlib import Path
import math
import sys

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parents[1] / 'scripts'))
from sumergida_base import bloque, elipsoide, export, maroma, piece, ring, tabla

WOOD = 'MaderaAldea'
LIGHT = 'MaderaAldeaClara'
DARK = 'MaderaAldeaOscura'
BRASS = 'LatonAldea'
IRON = 'HierroAldea'
ROPE = 'CuerdaAldea'
PAPER = 'LonaCrema'
INK = 'VentanaOscura'
WAX = 'LonaRoja'


def box(p, at, sizes, material, bevel=.012):
    bloque(p, at, sizes, material, bisel=bevel)


def stroke(p, points, material, radius=.013):
    p.sweep(points, [radius] * len(points), material, segments=7)


def board(p, left, right, height, z, width, seed):
    tabla(p, (left, z), (right, z), width, .055, [WOOD, LIGHT, DARK][seed % 3], y=height, semilla=seed)


def wedge(p, x, y, z, size, material):
    points = [(x + a*size, y + b*size, z + c) for a,b in [(-.45,-.28),(.52,0),(-.34,.35)] for c in [-.013,.013]]
    p.hull(points, material)


def ink(p, x, y, z, width, lines):
    for i in range(lines):
        stroke(p, [(x,y-.035*i,z),(x+width*(.55-.045*(i%2)),y+.003-.035*i,z),
                   (x+width*(1-.14*(i%3)),y-.002-.035*i,z)], INK,.007)


def map_board(p, current):
    """Contorno de pergamino frente a tabla con dos esquinas cortadas. Los motivos también se distinguen en ISO."""
    for i in range(3):
        box(p,((i-1)*.214,.35,.035),(.216,.52,.050),[WOOD,LIGHT,WOOD][i],.015)
    if current:
        pts=[(-.32,.22),(-.22,.13),(.23,.13),(.32,.20),(.32,.57),(.24,.63),(-.32,.63)]
        p.hull([(x,y,z) for x,y in pts for z in [-.027,.005]], PAPER)
        for k in range(3):
            x=-.19+k*.18
            stroke(p,[(x,.22,-.056),(x,.43+k*.037,-.056)],INK,.017)
            stroke(p,[(x,.24,-.06),(x+.11,.42+k*.037,-.06)],BRASS,.013)
        stroke(p,[(-.26,.39,-.06),(.21,.49,-.06),(.27,.52,-.06)],INK,.024)
    else:
        box(p,(0,.37,-.012),(.64,.43,.026),PAPER)
        for y in [.155,.585]:
            p.frustum((-.342,y,-.037),(1,0,0),.030,.026,.69,9,ROPE)
        for row,y in enumerate([.24,.412]):
            for j in range(2):
                x=-.232+j*.245+row*.035
                stroke(p,[(x,y,-.052),(x,y+.064,-.052),(x+.065,y+.115,-.052),(x+.13,y+.064,-.052),
                          (x+.13,y,-.052),(x,y,-.052)],INK,.012)
        stroke(p,[(-.27,.375,-.058),(.27,.385,-.058)],BRASS,.012)


map_board(piece('Plano_Dos_Calles'), False)
map_board(piece('Plano_Puntales'), True)

wheel=piece('Torno_De_La_Esclusa')
for x in [-.20,.20]:
    box(wheel,(x,.265,.10),(.11,.53,.14),DARK,.023)
box(wheel,(0,.52,.12),(.59,.09,.19),LIGHT)
wheel.frustum((0,.50,.22),(0,0,-1),.09,.082,.44,12,IRON)
ring(wheel,(0,.50,-.18),'z',.30,.055,.032,18,WOOD)
ring(wheel,(0,.50,-.213),'z',.302,.014,.016,18,BRASS)
for i in range(6):
    a=i*math.tau/6
    end=(.32*math.cos(a),.50+.32*math.sin(a),-.18)
    stroke(wheel,[(0,.50,-.18),end],LIGHT,.022)
    wheel.frustum(end,(0,0,-1),.027,.032,.072,8,BRASS)
ring(wheel,(0,.50,-.223),'z',.061,.032,.021,10,BRASS)
# Corona dentada detrás del volante. Eje y cadena rígida terminan en la corredera.
ring(wheel,(-.19,.55,.10),'z',.28,.086,.034,16,IRON)
for i in range(16):
    a=i*math.tau/16
    ca,sa=math.cos(a),math.sin(a)
    wheel.hull([(-.19+rr*ca-t*sa,.55+rr*sa+t*ca,z) for rr in [.261,.337] for t in [-.028,.028] for z in [.053,.143]],BRASS)
for x in [-.64,-.52,-.40]:
    box(wheel,(x,.37,.21),(.113,.63,.09),WOOD,.011)
for y in [.16,.48]:
    box(wheel,(-.52,y,.144),(.42,.065,.06),IRON)
    for x in [-.66,-.40]:
        elipsoide(wheel,(x,y,.100),(.026,.026,.014),BRASS,subdiv=1)
stroke(wheel,[(-.60,.535,.135),(-.61,.81,.135),(-.40,.835,.13),(-.23,.80,.13)],IRON,.030)


pump=piece('Bomba_Con_Embolo')
for k in range(4):
    board(pump,-.28,.28,.015,(k-1.5)*.123,.125,k)
# Cuba de duelas, abrazaderas y una tubería que sale por el fondo.
for i in range(13):
    a0=(i+.04)*math.tau/13;a1=(i+.96)*math.tau/13
    pump.hull([(-.09+r*math.cos(a),h,.09+r*math.sin(a)) for r,h in [(.204,.10),(.230,.38),(.204,.675)] for a in [a0,a1]],
              [WOOD,LIGHT,DARK,WOOD][i%4])
pump.lathe([(.204,.10),(.204,.13),(.202,.65),(.215,.684),(.224,.712),(.180,.747),(.04,.755)],
          DARK,(-.09,0,.09),segments=13)
for y,r in [(.16,.221),(.402,.244),(.627,.223)]:
    ring(pump,(-.09,y,.09),'y',r,.025,.018,13,IRON)
    for i in [3,6,9,12]:
        a=i*math.tau/13
        elipsoide(pump,(-.09+(r+.010)*math.cos(a),y,.09+(r+.010)*math.sin(a)),(.015,.015,.015),BRASS,subdiv=1)
box(pump,(-.09,.80,.09),(.105,.12,.082),IRON)
stroke(pump,[(-.09,.801,.09),(-.01,.877,.074),(.22,.943,.058),(.395,.931,.053)],BRASS,.036)
stroke(pump,[(.248,.943,.058),(.405,.93,.051)],DARK,.057)
stroke(pump,[(-.09,.78,.09),(-.19,.92,.09),(-.19,.99,.09)],IRON,.027)
stroke(pump,[(.068,.266,.045),(.29,.266,.045),(.38,.22,.045),(.405,.15,.045),(.405,.014,.045)],IRON,.062)
for x in [.23,.32]:
    pump.frustum((x,.266,.045),(1,0,0),.077,.077,.027,10,BRASS)

part=piece('Pieza_De_Ancla')
ring(part,(0,.16,0),'z',.13,.048,.036,10,BRASS)
for x in [-.12,.12]:
    wedge(part,x,.115,-.037,.145,IRON)
box(part,(0,.035,.0),(.33,.055,.16),DARK)

clock=piece('Reloj_De_Evacuacion')
clock.frustum((0,.55,.08),(0,0,-1),.355,.36,.12,12,DARK)
clock.frustum((0,.55,-.057),(0,0,-1),.29,.29,.036,18,PAPER)
ring(clock,(0,.55,-.073),'z',.324,.04,.02,18,BRASS)
for i in range(12):
    a=i*math.tau/12
    r=.214 if i%4==0 else .253
    stroke(clock,[(r*math.sin(a),.55+r*math.cos(a),-.098),(.277*math.sin(a),.55+.277*math.cos(a),-.098)],INK,.012 if i%4 else .016)
for x in [-.24,.24]:
    box(clock,(x,.15,.05),(.13,.23,.20),WOOD,.021)
box(clock,(0,.046,.08),(.69,.092,.30),LIGHT)
ring(clock,(0,.55,-.105),'z',.042,.02,.018,10,BRASS)
needle=piece('Aguja_De_Evacuacion')
needle.hull([(x,y,z) for x,y in [(0,.265),(-.037,.045),(-.026,-.048),(.026,-.048),(.037,.045)] for z in [-.016,.016]],INK)

desk=piece('Mesa_Del_Relojero')
for i in range(4):
    board(desk,-.72,.72,.21,(i-1.5)*.145,.15,2+i)
for x in [-.62,.62]:
    for z in [-.19,.19]:
        desk.lathe([(.036,0),(.053,.04),(.04,.085),(.032,.16),(.047,.22)],WOOD,(x,0,z),segments=8)
    box(desk,(x,.10,0),(.04,.047,.46),DARK)
box(desk,(0,.183,.19),(1.32,.073,.07),WOOD)
for x in [-.62,.62]:
    for z in [-.23,.23]:
        elipsoide(desk,(x,.271,z),(.016,.007,.016),BRASS,subdiv=1)


def record(days):
    p=piece(['Vispera_De_Salida','Orden_De_Conservacion','Protesta_De_La_Familia'][days])
    box(p,(.02,.51,.10),(.43,.30,.061),DARK)
    box(p,(.02,.51,.055),(.37,.25,.024),BRASS)
    for k in range(days+1):
        x=.02 + (k-days*.5)*.078
        stroke(p,[(x-.019,.58,.030),(x+.012,.46,.030)],INK,.017)
    for x in [-.156,.204]:
        elipsoide(p,(x,.62,.035),(.012,.012,.009),BRASS,subdiv=1)
    if days==0:
        for x in [-.64,-.33]:
            box(p,(x,.26,.023),(.06,.035,.18),DARK)
        box(p,(-.485,.435,.035),(.48,.32,.20),WOOD,.043)
        for x in [-.65,-.32]:
            box(p,(x,.44,-.072),(.045,.302,.031),DARK)
            box(p,(x,.457,-.091),(.058,.050,.02),BRASS)
        stroke(p,[(-.57,.597,.034),(-.566,.663,.034),(-.535,.692,.034),(-.43,.692,.034),(-.40,.657,.034),(-.40,.597,.034)],DARK,.018)
        box(p,(-.17,.292,-.09),(.27,.035,.24),PAPER)
    elif days==1:
        box(p,(-.493,.48,-.042),(.40,.38,.038),PAPER)
        ink(p,-.655,.62,-.065,.31,4)
        p.frustum((-.489,.39,-.068),(0,0,-1),.063,.060,.028,9,WAX)
        # La reja se interpone entre el lector y el pliego. Se reconoce incluso cuando el papel ocupa pocos píxeles.
        for x in [-.735,-.56,-.385,-.255]:
            stroke(p,[(x,.27,-.105),(x,.66,-.105),(x,.81,-.105)],IRON,.032)
            wedge(p,x,.825,-.106,.110,BRASS)
        for y in [.29,.719,.80]:
            box(p,(-.495,y,-.106),(.54,.042,.062),IRON)
    else:
        # Pliego rasgado en dos pedazos. La cicatriz atraviesa las líneas y las mitades de lacre se apartan.
        contours=[
            [(-.73,.76),(-.537,.80),(-.492,.72),(-.55,.62),(-.504,.556),(-.569,.516),(-.535,.441),(-.600,.361),(-.720,.39)],
            [(-.439,.80),(-.288,.769),(-.255,.38),(-.431,.344),(-.471,.421),(-.440,.513),(-.483,.569),(-.455,.632),(-.474,.713)]]
        for edge in contours:
            p.mesh([(x,y,.09+(.016 if i%3==1 else 0)) for i,(x,y) in enumerate(edge)],[list(range(len(edge)))],PAPER,double=True)
        for n in range(4):
            y=.727-.050*n
            stroke(p,[(-.69,y,.074),(-.59,y-.006,.074)],INK,.007)
            stroke(p,[(-.439,y+.005,.072),(-.301,y-.008,.072)],INK,.007)
        for side in [-1,1]:
            outline=[(-.01,.12),(-.09,.087),(-.13,.015),(-.092,-.084),(-.016,-.108),(-.044,-.035),(-.01,.013),(-.033,.071)]
            x0=-.505+side*.113
            p.hull([(x0+side*x,.379+y,z) for x,y in outline for z in [-.068,-.015]],WAX)
            stroke(p,[(x0+side*-.06,.439,-.074),(x0+side*-.099,.379,-.074),(x0+side*-.066,.328,-.074)],BRASS,.012)
    return p


for day in range(3):
    record(day)

# Pequeños anclajes y pictogramas reutilizados por los mecanismos.
chalk=piece('Cuna_De_Cal')
wedge(chalk,0,0,0,.20,PAPER)
coils=piece('Nudo_De_Orden')
for i in range(3):
    ring(coils,(0,.11+i*.043,0),'y',.058+i*.005,.028,.015,12,ROPE)
maroma(coils,(-.04,.15,0),(.09,.022,-.035),comba=.015,grosor=.022,mat=ROPE)
buoy=piece('Boya_Encalada')
buoy.lathe([(.035,-.14),(.12,-.09),(.16,.0),(.143,.09),(.062,.16),(.035,.215)],PAPER,segments=14)
for y,r in [(-.045,.143),(.096,.13)]:
    ring(buoy,(0,y,0),'y',r,.024,.014,14,ROPE)
ring(buoy,(0,.204,0),'z',.041,.015,.012,12,BRASS)
p=piece('Perno_De_Bronce')
p.frustum((0,-.08,0),(0,1,0),.035,.041,.16,9,BRASS)
p=piece('Agua_Del_Recinto')
p.mesh([(-.5,0,-.5),(.5,0,-.5),(.5,0,.5),(-.5,0,.5)],[[0,3,2,1]],'VentanaOscura',double=True)
export(str(folder/'InstrumentosDelLago_v2.blend'),str(folder/'InstrumentosDelLago.fbx'),collection_name='Expedición del lago')
