"""Kit de la galería del pacto. Metros locales de NaraTower. Blender --python … -- salida."""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from kit_formas import MATERIALS, U, bloque, piece, pieces

PALETA = {
    'PactoBasalto': (.095,.123,.163), 'PactoPizarra': (.192,.243,.291),
    'PactoCaliza': (.39,.418,.415), 'PactoVela': (1,.64,.236),
    'PactoBronce': (.445,.244,.091), 'PactoOro': (.72,.466,.194),
    'PactoAbeto': (.127,.066,.043), 'PactoEsmalte': (.045,.185,.19),
    'PactoNieve': (.77,.853,.87), 'PactoHielo': (.373,.508,.584),
    'PactoLejania': (.217,.32,.397), 'PactoSombra': (.116,.20,.26)
}
B,S,C,L,M,G,W,E,N,I,H,D = PALETA
MONTAJE = {}


def nuevo(nombre, posiciones):
    MONTAJE[nombre] = list(posiciones)
    return piece(nombre)


def tubo(p, pts, r, mat, lados=8):
    p.sweep(pts, [r]*len(pts), mat, segments=lados)


def caja(p, centro, dim, mat, bisel):
    bloque(p, centro, dim, mat, bisel=bisel)


def arco(z):
    return 2.14 + .95 * math.sqrt(max(0, 1-(z/1.04)**2)) + .15*(1-abs(z)/1.04)


def boveda():
    p=nuevo('TramoDeBoveda',[(x,0,0,0) for x in (5,7,9,11)])
    # Plementos de piedra diferenciados con su junta rehundida y claves trapezoidales.
    for j in range(14):
        za=-1.04+j*2.08/14
        zb=za+2.08/14
        for k in range(2):
            xa=-1+k
            face=[(xa,arco(za),za),(xa+1,arco(za),za),(xa+1,arco(zb),zb),(xa,arco(zb),zb)]
            p.mesh(face,[(0,1,2,3)],S if (j+k)%5 else C,double=True)
    for way in (-1,1):
        pts=[]
        for j in range(33):
            t=j/32
            z=-1.04+2.08*t
            pts.append((way*(2*t-1),arco(z)-.043,z))
        tubo(p,pts,.056,C)
    for x in (-.97,-.90):
        tubo(p,[(x,arco(z)-.025,z) for z in [-1.04+j*.065 for j in range(33)]],.045,C)
    p.lathe([(.10,-.035),(.137,-.006),(.11,.027)],M,(0,3.12,0),segments=10)
    for s in (-1,1):
        caja(p,(0,1.48,s*1.06),(2,3.00,.052),B,.004)
        for y in (.44,1.90):
            caja(p,(0,y,s*.832),(2,.078,.048),W,.008)
            caja(p,(0,y+.028,s*.806),(2,.013,.012),G,.003)
        for y,d,h,mat in ((.19,.088,.11,S),(.29,.065,.035,C),(2.04,.11,.085,C),(2.14,.15,.062,S)):
            caja(p,(0,y,s*(.782+d/2)),(2,h,d),mat,.009)
        for y,w,d,h in ((1.18,.13,.08,1.77),(2.02,.2,.09,.13),(2.12,.31,.12,.09)):
            caja(p,(-.95,y,s*(.782+d/2)),(w,h,d),C,.015)


def lamparas():
    p=nuevo('FarolDeBoveda',[(x,2.42,0,0) for x in (5.2,8,10.85)])
    tubo(p,[(0,.38,0),(0,.72,0)],.012,M)
    p.lathe([(.025,.37),(.112,.31),(.15,.285),(.128,.267)],M,(0,0,0),segments=8)
    p.lathe([(.067,.05),(.122,.105),(.119,.266)],L,(0,0,0),segments=8)
    for j in range(8):
        a=j*math.tau/8
        tubo(p,[(r*math.cos(a),y,r*math.sin(a)) for r,y in ((.065,.05),(.125,.103),(.13,.274))],.009,M)
    p.lathe([(.014,0),(.061,.037),(.084,.057)],G,(0,0,0),segments=8)
    p=nuevo('ApliqueDeNicho',[(x,1.63,.848,0) for x in (5.15,7.52,9.67,11.55)]+[(x,1.63,-.848,180) for x in (6.1,8.35,10.9)])
    caja(p,(0,0,0),(.165,.36,.045),M,.02)
    for r,y,mat in ((.066,-.13,G),(.073,.10,G)):
        caja(p,(0,y,-.042),(2*r,.04,.062),mat,.009)
    p.lathe([(.036,-.1),(.062,-.05),(.058,.092)],L,(0,0,-.039),segments=8)


def grabados():
    p=nuevo('GuiaDeBronce',[(x,.007,z,0) for x in (5,7,9,11) for z in (-.62,.62)])
    caja(p,(0,0,0),(1.997,.008,.022),M,.002)
    for x in (-.87,0,.87):
        tubo(p,[(x-.045,.005,0),(x,.005,.025),(x+.045,.005,0),(x,.005,-.025),(x-.045,.005,0)],.005,G,5)
    for j,nombre in enumerate(('Memoria','Cambio','Despedida','Llave')):
        x=(8.8,9.48,10.16,8.34)[j]
        p=nuevo('Cartela'+nombre,[(x,1.22,-.853 if j!=3 else .853,180 if j!=3 else 0)])
        caja(p,(0,0,0),(.42,.36,.018),W,.035)
        caja(p,(0,0,-.011),(.365,.301,.01),E,.025)
        tubo(p,[(-.151,-.112,-.024),(-.157,.082,-.024),(-.11,.126,-.024),(.11,.126,-.024),(.157,.082,-.024),(.151,-.112,-.024),(-.151,-.112,-.024)],.007,M)
        if j==0:
            paths=[[(t*.012-.105,.025*math.sin(t*.51)+v) for t in range(18)] for v in (-.033,.032)]
        elif j==1:
            paths=[[(.009*t*math.cos(t*.5),.009*t*math.sin(t*.5)) for t in [k/5 for k in range(48)]]]
        elif j==2:
            paths=[[(v+.042*math.cos(t*math.pi/14),-.024+.084*math.sin(t*math.pi/14)) for t in range(15)] for v in (-.045,.045)]
        else:
            paths=[[(-.065+.037*math.cos(t*math.tau/18),.013+.037*math.sin(t*math.tau/18)) for t in range(19)], [(-.028,.013),(.10,.013),(.10,-.036),(.079,-.036),(.079,-.01)]]
        for path in paths:tubo(p,[(x,y,-.026) for x,y in path],.009,G)


def portal():
    p=nuevo('PortadaDeLosTestigos',[(12,0,0,0)])
    for side in (-1,1):
        for y,w,h in ((.16,.24,.32),(1.19,.16,1.75),(2.12,.26,.18)):
            caja(p,(0,y,side*(.769+w/2)),(.36,h,w),S,.025)
    for shift,r,mat in ((-.19,.086,C),(-.22,.028,M),(.18,.073,C)):
        tubo(p,[(shift,arco(z)-.008,z) for z in [-1.04+i*.065 for i in range(33)]],r,mat)
    # El herraje acompaña al cierre y asciende 2,7 m con él.
    p=nuevo('HerrajesDelPorton',[(12,0,0,0)])
    for side in (-1,1):
        x=side*.155
        caja(p,(x,.23,0),(.044,.123,1.76),M,.013)
        for i in range(9):
            z=(i-4)*.195
            caja(p,(x+side*.024,.23,z),(.019,.055,.054),G,.01)
        tubo(p,[(x,.23,-.20),(x+side*.032,.32,0),(x,.23,.20)],.017,G)


    # Se desplaza con el cierre del pacto. Su marco se queda en la bóveda.
    for lado in (-1,1):
        def placa(y,z,h,w,x,d,mat):
            caja(p,(lado*x,y,z),(d,h,w),mat,.008)
        for j in range(11):
            placa(1.329,(j-5)*.152,2.64,.15,.159,.036,W if j%3 else E)
        for y in (.39,1.98):
            placa(y,0,.077,1.68,.201,.038,M)
            for j in range(-4,5):
                placa(y,j*.18,.032,.032,.227,.018,G)
        for z in (-.72,.72):
            placa(1.2,z,2.34,.068,.19,.064,M)
        for radio,r,mat in ((.47,.049,M),(.40,.014,G),(.174,.026,G)):
            tubo(p,[(lado*.209,1.218+radio*math.cos(j*math.tau/32),radio*math.sin(j*math.tau/32))
                    for j in range(33)],r,mat)
        for j in range(8):
            a=j*math.pi/4
            senda=[(lado*.211,1.218+radio*math.cos(a+giro),radio*math.sin(a+giro))
                   for radio,giro in ((.18,0),(.29,-.176),(.375,0),(.29,.176),(.18,0))]
            tubo(p,senda,.012,G,5)
        placa(1.22,0,.18,.042,.208,.037,G)
        placa(1.30,0,.083,.097,.201,.05,G)


def mirador():
    p=nuevo('PretilNevado',[(x,0,s,0 if s>0 else 180) for x in (13,15,17) for s in (-1,1)])
    caja(p,(0,.667,0),(2,.087,.28),S,.026)
    rng=random.Random(19)
    vert=[]
    for j in range(17):
        x=-1+j/8
        for z,y in ((-.135,.688),(-.124,.723),(0,.757),(.144,.709)):
            vert.append((x,y+.015*math.sin(j*.85)+rng.uniform(-.007,.007),z+.013*math.sin(j*.8)))
    p.mesh(vert,[(4*j+k,4*j+k+1,4*j+k+5,4*j+k+4) for j in range(16) for k in range(3)],N,double=True)
    p=nuevo('BalizaDelDeshielo',[(x,.71,s*1.06,0) for x in (12.8,15.35) for s in (-1,1)])
    for profile,mat in (([(.134,0),(.11,.05),(.068,.08),(.064,.23)],M),([(.062,.22),(.084,.31),(.064,.363)],L),([(.096,.36),(.07,.397),(.016,.44)],S)):
        p.lathe(profile,mat,(0,0,0),segments=8)
    p=nuevo('CrestasDelHorizonte',[(33,-3.8,11,0),(37,-4.5,-12,180)])
    rng=random.Random(815)
    for i,(x,z,h,w) in enumerate(((0,-4,7.3,3.8),(2,1,9.4,4.5),(-1,5,6.4,3.6),(4,8,8.2,5))):
        rings=[]
        for radius,height in ((1,0),(.59,.39),(.31,.64)):
            rings.append([(x+w*radius*math.cos(j*math.tau/7),h*(height+rng.uniform(-.07,.07)),z+w*radius*math.sin(j*math.tau/7)) for j in range(7)])
        for j in range(7):
            k=(j+1)%7
            for a,b,mat in ((0,1,D if j%3==0 else H),(1,2,I if j%3 else H)):
                p.mesh([rings[a][j],rings[a][k],rings[b][k],rings[b][j]],[(0,1,2,3)],mat,double=True)
            p.mesh([rings[2][j],rings[2][k],(x+.51,h,z+.3)],[(0,1,2)],N if j%3 else I,double=True)


def apoyos():
    basalto = "PactoBasalto"
    pizarra = "PactoPizarra"
    caliza = "PactoCaliza"
    bronce = "PactoBronce"
    oro = "PactoOro"
    abeto = "PactoAbeto"
    esmalte = "PactoEsmalte"
    nieve = "PactoNieve"
    hielo = "PactoHielo"
    lejania = "PactoLejania"
    sombra = "PactoSombra"

    torre = nuevo("CampanarioDeEnlace", [(19.90+1.04*i, -1.90, -1.35+1.38*i, 0) for i in range(3)])
    # El zapato se solapa con la isla al oscilar alrededor de Y local = 0.
    caja(torre, (0, .045, 0), (.58, .21, .75), basalto, .048)
    caja(torre, (0, .185, 0), (.45, .13, .62), pizarra, .035)
    torre.hull(
        [(sx*x, y, sz*z) for y, x, z in ((.20,.20,.27),(1.81,.135,.20))
         for sx in (-1,1) for sz in (-1,1)], pizarra)
    for altura in (.49, .83, 1.18, 1.53):
        caja(torre, (-.158, altura, 0), (.035,.04,.32), basalto, .012)
    caja(torre, (0,1.82,0), (.52,.15,.84), caliza, .035)
    for lado in (-1,1):
        z = lado*.339
        caja(torre, (0,2.37,z), (.23,1.03,.155), abeto, .023)
        for altura in (1.96,2.79):
            caja(torre, (0,altura,z), (.27,.082,.18), bronce, .018)
        tubo(torre, [(-.07,2.55,z),(-.07,2.80,lado*.12)], .035, bronce, 6)
    caja(torre, (0,2.90,0), (.43,.135,.96), abeto, .026)
    tubo(torre, [(0,2.88,0),(0,2.70,0)], .048, oro, 8)
    torre.lathe(
        [(.049,2.57),(.145,2.52),(.167,2.40),(.24,2.32),
         (.281,2.33),(.28,2.375),(.23,2.44),(.205,2.53),
         (.185,2.62),(.142,2.685),(.10,2.72)],
        bronce, (0,0,0), segments=14)
    torre.lathe([(.277,2.333),(.282,2.345),(.279,2.369),(.254,2.386)],
                oro, (0,0,0), segments=14, cap=False)
    tubo(torre, [(0,2.49,0),(0,2.22,0)], .025, bronce, 7)
    torre.lathe([(.03,2.25),(.059,2.23),(.062,2.19),(.039,2.152),(.004,2.144)],
                oro, (0,0,0), segments=9)

    # Dos faldones con cobre envejecido, cantos claros y una capa irregular.
    for lado in (-1,1):
        torre.hull([(x,y, lado*z) for x in (-.35,.35)
                    for y,z in ((3.31,0),(3.245,0),(2.955,.56),(2.895,.56))], bronce)
        tubo(torre, [(x,2.953,lado*.55) for x in (-.35,.35)], .021, oro, 6)
        for x in (-.31,.0,.31):
            tubo(torre, [(x,3.315,0),(x,2.97,lado*.545)], .011, oro, 5)
        for x0,x1,largo in ((-.318,-.17,.43),(-.17,.015,.48),(.015,.156,.39),(.156,.315,.44)):
            y_borde = 3.328 - .635*largo
            torre.hull([(x,y,lado*z) for x in (x0-.002,x1+.002)
                        for y,z in ((3.35,.024),(3.315,.053),
                                    (y_borde,largo),(y_borde-.029,largo+.012))], nieve)
    tubo(torre, [(-.355,3.324,0),(.355,3.324,0)], .024, bronce, 7)

    isla = nuevo("IslaDeLosApoyos", [(21,-2.72,.1,0)])
    perfil = [(-2.97,-.16),(-2.72,-1.52),(-1.79,-2.55),(-.30,-2.73),
              (1.31,-2.50),(2.67,-1.60),(3.01,-.38),(2.87,1.04),
              (1.68,2.58),(.20,2.72),(-1.17,2.49),(-2.45,1.50)]
    n = len(perfil)
    alturas = (.65,.51,.69,.71,.63,.74,.68,.66,.73,.65,.72,.59)
    cresta = [(x,y,z) for (x,z),y in zip(perfil,alturas)]
    talud = [(x*(1.01 if i%3 else .94)-.11,-.13+.14*math.sin(i*2.2),z*.97)
             for i,(x,z) in enumerate(perfil)]
    estrato = [(x*.88+.13,-.67+.16*math.cos(i*1.55),z*.89)
               for i,(x,z) in enumerate(perfil)]
    pie = [(x*.61+.24,-1.34+.19*math.sin(i*1.54),z*.65)
           for i,(x,z) in enumerate(perfil)]
    centro = (0,.84,0)
    for i in range(n):
        j = (i+1) % n
        isla.mesh([cresta[i], centro, cresta[j]], [(0,1,2)], nieve)
        for alto,bajo,mats in ((cresta,talud,(pizarra,lejania)),
                               (talud,estrato,(pizarra,hielo)),
                               (estrato,pie,(basalto,sombra))):
            isla.mesh([alto[i],alto[j],bajo[j],bajo[i]],
                      [(0,1,3),(1,2,3)], mats[i%2])
    isla.mesh(pie+[(.24,-1.38,0)], [(i,(i+1)%n,n) for i in range(n)], basalto)

    # Las tres bancadas se fijan en la isla, bajo los pivotes exactos del builder.
    for x,z in ((-1.10,-1.45),(-.06,-.07),(.98,1.31)):
        caja(isla, (x,.708,z), (.71,.224,.86), pizarra, .061)
        caja(isla, (x,.791,z), (.69,.06,.79), hielo, .028)

    for x,z,h,r in ((1.99,-1.37,.85,.36),(2.26,.89,.70,.30)):
        caja(isla,(x,.84,z),(.095,.25,.095),abeto,.015)
        for capa in range(3):
            y = .78 + capa*h*.19
            radio = r*(1-capa*.22)
            aros = [(x+radio*math.cos(k*math.tau/7),y+.052*(k%2),
                     z+radio*math.sin(k*math.tau/7)) for k in range(7)]
            punta = (x-.03,y+h*.47,z+.022)
            caras = [(k,7,(k+1)%7) for k in range(7)]
            isla.mesh(aros+[punta],caras,esmalte,double=True)
            copas = [(x+(a-x)*.73, b+.12, z+(c-z)*.73) for a,b,c in aros]
            isla.mesh(copas+[(punta[0],punta[1]+.018,punta[2])],caras,nieve,double=True)


def exportar(carpeta):
    carpeta.mkdir(exist_ok=True,parents=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    MATERIALS.update(PALETA)
    boveda();lamparas();grabados();portal();mirador();apoyos()
    mats={}
    for nombre,rgb in PALETA.items():
        m=bpy.data.materials.new(nombre);m.diffuse_color=(*rgb,1);m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*rgb,1)
        bs.inputs['Metallic'].default_value=.48 if nombre in (M,G) else 0
        bs.inputs['Roughness'].default_value=.43 if nombre in (M,G) else .83
        if nombre==L:
            bs.inputs['Emission Color'].default_value=(*rgb,1)
            bs.inputs['Emission Strength'].default_value=1.45
        mats[nombre]=m
    kit=bpy.data.collections.new('Piezas maestras');bpy.context.scene.collection.children.link(kit)
    montaje=bpy.data.collections.new('Galería del pacto y mirador');bpy.context.scene.collection.children.link(montaje)
    info={}
    for p in pieces:
        mesh=bpy.data.meshes.new(p.name);p.bm.to_mesh(mesh);p.bm.free()
        for name in p.mats:mesh.materials.append(mats[name])
        mesh.update();mesh.calc_loop_triangles();info[p.name]=len(mesh.loop_triangles)
        obj=bpy.data.objects.new(p.name,mesh);kit.objects.link(obj);obj.select_set(True)
        for i,(x,y,z,yaw) in enumerate(MONTAJE[p.name]):
            obj=bpy.data.objects.new(f'{p.name} · {i+1}',mesh);montaje.objects.link(obj)
            obj.location=U(x,y,z);obj.rotation_euler.z=-math.radians(yaw)
    bpy.ops.export_scene.fbx(filepath=str(carpeta/'GaleriaPacto_v1.fbx'),use_selection=True,object_types={'MESH'},
        axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,bake_anim=False,add_leaf_bones=False)
    kit.hide_render=True;kit.hide_viewport=True
    bpy.ops.wm.save_as_mainfile(filepath=str(carpeta/'GaleriaPacto_v3.blend'))
    (carpeta/'montaje.json').write_text(json.dumps(dict(montaje=MONTAJE,paleta_lineal=PALETA,triangulos=info),indent=2))
    (carpeta/'paleta_lineal.json').write_text(json.dumps(PALETA,indent=2))


if __name__=='__main__':
    exportar(Path(sys.argv[sys.argv.index('--')+1]))
