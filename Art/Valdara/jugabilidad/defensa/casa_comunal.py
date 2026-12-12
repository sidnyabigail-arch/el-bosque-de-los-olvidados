"""Refugio de Valdara. Ejecutar con Blender en background, seguido de -- carpeta."""
from pathlib import Path
from math import pi, sin, cos
import json
import random
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'scripts'))
from kit_formas import MATERIALS, U, bloque, elipsoide, piece, pieces

ROBLE='ComunalRoble'; MIEL='ComunalAliso'; OSC='ComunalViga'
CAL='ComunalCal'; ARENA='ComunalArena'; GRIS='ComunalPizarra'
TEJA='ComunalTeja'; TELA='ComunalAvena'; AZUL='ComunalIndigo'
VERDE='ComunalSalvia'; BRONCE='ComunalCobre'; HIERRO='ComunalHierro'
LUZ='ComunalVidrioMiel'; SOMBRA='ComunalNogal'
PALETA={ROBLE:(.32,.145,.070),MIEL:(.52,.28,.13),OSC:(.16,.082,.059),
        CAL:(.66,.54,.39),ARENA:(.45,.36,.27),GRIS:(.29,.30,.28),TEJA:(.49,.15,.085),
        TELA:(.82,.69,.47),AZUL:(.095,.21,.24),VERDE:(.27,.37,.22),
        BRONCE:(.67,.37,.14),HIERRO:(.095,.105,.107),LUZ:(1,.63,.20),SOMBRA:(.20,.116,.08)}


def b(p,pos,dim,mat,bevel=.015):
    bloque(p,pos,dim,mat,bisel=bevel)


def rod(p,points,r,mat,n=8):
    p.sweep(points,[r]*len(points),mat,segments=n)


def panel(p,xy,z,thick,mat):
    n=len(xy)
    vertices=[(x,y,d) for d in (z,z+thick) for x,y in xy]
    faces=[list(range(n)),list(reversed(range(n,2*n)))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    p.mesh(vertices,faces,mat)


def liston(p,x1,y1,x2,y2,w,z,d,mat):
    dx,dy=x2-x1,y2-y1
    l=(dx*dx+dy*dy)**.5
    nx,ny=-dy*w/(2*l),dx*w/(2*l)
    panel(p,[(x1+nx,y1+ny),(x2+nx,y2+ny),(x2-nx,y2-ny),(x1-nx,y1-ny)],z,d,mat)


def muro(nombre,largo,testero):
    p=piece(nombre)
    rng=random.Random(int(largo*100))
    b(p,(0,1.59,.028),(largo,3.18,.16),CAL)
    for row in range(3):
        x=-largo/2
        while x<largo/2-.005:
            w=min(rng.uniform(.63,1.03) if x>-largo/2 or row!=1 else .44,largo/2-x)
            if w>.014:b(p,(x+w/2,.135+row*.275,-.083),(w-.012,.258,.12),rng.choice((ARENA,GRIS,ARENA)),.026)
            x+=w
    for y,h,d,mat in ((.85,.11,.22,OSC),(.94,.046,.19,MIEL),(2.85,.16,.24,ROBLE),(3.12,.18,.28,OSC)):
        b(p,(0,y,-.055),(largo,h,d),mat)
    for x in (-largo*.477,-largo*.237,0,largo*.237,largo*.477):
        b(p,(x,1.96,-.068),(.13,2.29,.20),ROBLE)
        for sign in (-1,1):
            if abs(x+sign*.43)>largo/2:continue
            liston(p,x,2.33,x+sign*.43,2.84,.084,-.16,.09,MIEL)
        for y in (1.02,2.75):
            b(p,(x,y,-.183),(.041,.04,.014),HIERRO,.005)
    if testero:
        panel(p,[(-largo/2,3.12),(largo/2,3.12),(0,4.62)],-.04,.18,CAL)
        for i in range(-6,7):
            x=i*.61; top=4.55-abs(x)*1.50/(largo*.5)
            b(p,(x,(3.18+top)/2,-.082),(.074,top-3.18,.10),ROBLE)
        for s in (-1,1):
            liston(p,s*largo/2,3.13,0,4.63,.18,-.14,.23,OSC)


def cubierta():
    p=piece('CubiertaDelRefugio')
    for s in (-1,1):
        for i in range(12):
            def pt(t,z):
                return (s*(4.49-4.49*t),3.18+1.5*t,z)
            a=i/12; q=(i+1)/12
            p.hull([tuple(v+h if k==1 else v for k,v in enumerate(pt(t,z)))
                    for t in (a,q) for z in (-3.88,3.88) for h in (0,.09)],
                   (ROBLE,MIEL,ROBLE,SOMBRA)[i%4])
        for z in (-3.65,-1.88,0,1.88,3.65):
            liston(p,s*4.45,3.12,0,4.61,.15,z-.075,.15,OSC)
    b(p,(0,4.54,0),(.22,.18,7.78),ROBLE)


def farol(p,x,y):
    rod(p,[(x,y+.26,-.12),(x,y+.37,-.26),(x,y+.31,-.46),(x,y+.18,-.46)],.025,HIERRO)
    for r,h,mat in ((.17,.17,HIERRO),(.128,.11,BRONCE),(.135,-.16,BRONCE),(.105,-.21,HIERRO)):
        p.lathe([(r*.68,h-.035),(r,h),(r*.84,h+.026)],mat,(x,y,-.46),segments=8)
    p.lathe([(.10,-.15),(.128,-.09),(.12,.09),(.093,.12)],LUZ,(x,y,-.46),segments=8)
    for i in range(4):
        a=pi/4+i*pi/2
        rod(p,[(x+.104*cos(a),y-.14,-.46+.104*sin(a)),
               (x+.124*cos(a),y+.11,-.46+.124*sin(a))],.013,HIERRO)


def hoja(p,x,y,z,w,h,sign,mat):
    panel(p,[(x,y),(x+sign*w*.24,y+h*.67),(x+sign*w,y+h),
             (x+sign*w*.87,y+h*.31)],z,.009,mat)


def tapiz(p):
    # Un roble cobija tres hogares. Las figuras son insertos textiles.
    rod(p,[(-1.43,2.65,-.29),(1.43,2.65,-.29)],.035,MIEL)
    panel(p,[(-1.19,2.59),(1.19,2.59),(1.19,1.45),(0,1.27),(-1.19,1.45)],-.229,.045,AZUL)
    for x in (-1.09,-.54,0,.54,1.09):
        b(p,(x,2.59,-.285),(.075,.18,.049),TEJA)
    for x in (-1.10,1.10):
        b(p,(x,2.04,-.246),(.036,1.09,.02),TELA)
    for s in (-1,1):
        liston(p,0,1.36,s*1.12,1.51,.038,-.257,.022,TELA)
    liston(p,0,1.69,0,2.20,.07,-.269,.025,MIEL)
    for s in (-1,1):
        liston(p,0,1.88,s*.43,2.22,.048,-.267,.02,MIEL)
        for i in range(4):
            hoja(p,s*i*.112,2.01+i*.056,-.28,.14,.15,s,VERDE if i%2 else TELA)
        for i in range(2):
            x=s*(.55+.24*i)
            panel(p,[(x-.11,1.67),(x+.11,1.67),(x+.11,1.81),(x,1.91),(x-.11,1.81)],-.268,.018,MIEL if i else TEJA)
    for s in (-1,1):
        # Ramillas extendidas con hojas y frutos que coronan el emblema.
        liston(p,s*.24,2.12,s*.67,2.29,.033,-.285,.02,MIEL)
        for j in range(3):
            xx=s*(.32+j*.13); yy=2.18+j*.045
            hoja(p,xx,yy,-.30,.10,.13,s,VERDE)
            hoja(p,xx+s*.035,yy+.02,-.30,.072,.10,-s,TELA)
            elipsoide(p,(xx+s*.077,yy-.036,-.285),(.027,.035,.016),TEJA,subdiv=1)
        liston(p,0,2.14,s*.20,2.42,.033,-.288,.018,MIEL)
        hoja(p,s*.12,2.30,-.30,.06,.14,-s,VERDE)
    for x in (-.84,-.71,-.58,.58,.71,.84):
        b(p,(x,2.41,-.257),(.052,.035,.022),TELA,.004)


def asiento(p,x,w):
    for dx in (-w*.39,w*.39):
        b(p,(x+dx,.23,-.33),(.13,.46,.36),OSC)
    b(p,(x,.48,-.36),(w,.10,.49),MIEL)
    b(p,(x,.75,-.18),(w,.19,.09),ROBLE)


def mantas(p,x,y,z):
    for i,mat in enumerate((AZUL,TEJA,TELA)):
        b(p,(x+i*.014,y+i*.077,z),(.68-i*.026,.09,.34),mat,.036)
        for dx in (-.22,-.17,.21):
            b(p,(x+dx,y+i*.077,z-.169),(.023,.047,.014),TELA if i<2 else TEJA,.006)


def lamparas_y_refugio():
    p=piece('ParedDelRoble')
    tapiz(p);farol(p,-2.05,2.15);farol(p,2.02,2.15)
    p=piece('BancoDeMantas')
    asiento(p,0,2.46);mantas(p,-.72,.57,-.36);mantas(p,.62,.57,-.36)
    b(p,(0,1.58,-.19),(2.24,.10,.08),ROBLE)
    for x in (-.65,-.32,.24,.75):
        rod(p,[(x,1.57,-.19),(x,1.54,-.30),(x,1.60,-.33)],.022,BRONCE)
    for x,mat in ((-.65,AZUL),(.24,TEJA)):
        panel(p,[(x-.065,1.58),(x+.065,1.58),(x+.14,.96),(x+.05,.93),(x+.018,1.10),(x-.05,.89),(x-.17,.94)],-.30,.05,mat)
    p=piece('RegistroDeFamilias')
    b(p,(0,1.71,-.16),(1.43,.84,.095),OSC)
    b(p,(0,1.71,-.218),(1.32,.73,.035),ROBLE)
    for i in range(3):
        x=(i-1)*.39; y=1.75+(i%2)*.065
        b(p,(x,y,-.25),(.295,.44,.022),TELA)
        b(p,(x,y+.17,-.269),(.035,.032,.017),BRONCE)
        for j in range(3):
            b(p,(x-.016,y+.077-j*.068,-.269),(.19-.022*j,.014,.012),SOMBRA,.003)
    asiento(p,0,1.8)
    b(p,(-.28,.62,-.34),(.40,.19,.26),TEJA,.04)
    for dx in (-.42,-.17):
        b(p,(dx,.62,-.477),(.038,.16,.02),MIEL)


def puerta():
    p=piece('PuertaDeTablones')
    w=1.36
    panel(p,[(-w/2,.025),(w/2,.025),(w/2,1.87),(.49,2.09),(0,2.18),(-.49,2.09),(-w/2,1.87)],-.23,.11,OSC)
    for i in range(7):
        x=(i-3)*.168; h=2.05-.24*(abs(x)/.51)**2
        b(p,(x,h/2+.035,-.245),(.162,h,.075),ROBLE if i%3 else MIEL,.009)
    for y in (.47,1.49):
        b(p,(0,y,-.309),(1.25,.086,.065),OSC)
        for x in (-.52,.52):b(p,(x,y,-.35),(.04,.039,.022),BRONCE)
    rod(p,[(.38,1.04,-.30),(.38,1.04,-.39),(.49,1.04,-.39),(.49,1.04,-.30)],.024,HIERRO)
    for s in (-1,1):
        b(p,(s*.72,1.01,-.12),(.14,2.02,.25),OSC)
        liston(p,s*.71,1.96,s*.51,2.18,.13,-.25,.25,MIEL)
        liston(p,s*.51,2.18,0,2.27,.13,-.25,.25,MIEL)


def conducciones():
    p=piece('DobleConduccion')
    for s in (-1,1):
        x=s*2.2
        # Discurre por el fondo y el suelo hasta el perímetro de la raíz.
        rod(p,[(x,1.58,3.49),(x,.29,3.49),(x,.105,3.32),(x,.088,1.59)],.054,BRONCE,10)
        for y in (.50,1.30):
            b(p,(x,y,3.58),(.23,.09,.19),HIERRO)
            b(p,(x,y,3.43),(.15,.074,.064),MIEL)
        for z in (2.03,2.98):
            b(p,(x,.074,z),(.22,.14,.086),HIERRO)
        b(p,(x,1.85,3.56),(.57,.42,.11),OSC)
        for i in range(1 if s<0 else 2):
            dx=(i-(0 if s<0 else .5))*.14
            b(p,(x+dx,1.87,3.486),(.071,.23,.035),TELA)
    p=piece('SenalDelSotano')
    b(p,(0,1.40,-.185),(.52,.44,.099),AZUL)
    for x in (-.105,.105):
        liston(p,x,1.52,x,1.30,.048,-.254,.023,TELA)
        liston(p,x-.062,1.36,x,1.30,.036,-.255,.023,TELA)
        liston(p,x+.062,1.36,x,1.30,.036,-.255,.023,TELA)


def camino():
    p=piece('CaminoDeLaAsamblea')
    b(p,(0,.013,0),(1.49,.02,2.64),AZUL,.009)
    for s in (-1,1):
        for dx,mat in ((.65,TELA),(.60,TEJA)):
            b(p,(s*dx,.027,0),(.026,.008,2.59),mat,.003)
        for dz in (1.07,1.19):
            b(p,(0,.027,s*dz),(1.29,.008,.034),TELA,.003)
        for i in range(23):
            b(p,((i-11)*.061,.012,s*1.345),(.023,.014,.07),TELA,.004)
    for z in (-.82,.82):
        for i in range(7):
            x=(i-3)*.147
            p.hull([(x+dx,y,z+dz) for y in (.025,.032)
                    for dx,dz in ((-.042,0),(0,.073),(.042,0),(0,-.073))],TEJA if i%2 else TELA)


def pozo_de_distribucion():
    """Dos tapas de registro y su canaleta de reparto, en coordenadas del sótano."""
    p = piece('PozoDeDistribucion')

    def sector(x, z, interior, exterior, inicio, fin, base, alto, mat, pasos):
        # Sección con bisel en el canto exterior. Se ensamblan las cuatro
        # superficies para dar espesor sin llenar el paso de la abrazadera.
        perfil = ((interior, base), (exterior, base),
                  (exterior, alto-.004), (exterior-.008, alto), (interior, alto))
        verts = []
        caras = []
        for i in range(pasos+1):
            angulo = inicio+(fin-inicio)*i/pasos
            for radio,y in perfil:
                verts.append((x+radio*cos(angulo),y,z+radio*sin(angulo)))
            if i:
                for j in range(len(perfil)):
                    n=(j+1)%len(perfil)
                    a=(i-1)*len(perfil)
                    caras.append((a+j,a+n,a+n+len(perfil),a+j+len(perfil)))
        caras.extend((list(reversed(range(len(perfil)))),
                      list(range(pasos*len(perfil),(pasos+1)*len(perfil)))))
        p.mesh(verts,caras,mat)

    def incrustacion(x,z,contorno,alto,mat):
        # Relieve mínimo de fundición, legible con la luz rasante de la sala.
        p.hull([(x+dx,y,z+dz) for dx,dz in contorno
                for y in (alto-.005,alto)],mat)

    # Grapa central de reparto. Los dos bordes de la canaleta describen un
    # único recorrido y se encuentran con el canto interior de cada tapa.
    b(p,(0,.009,.54),(2.91,.023,.180),OSC,.008)
    for dz in (-.071,.071):
        b(p,(0,.029,.54+dz),(2.91,.019,.025),BRONCE,.006)
    for x in (-1.21,-.73,.73,1.21):
        b(p,(x,.038,.54),(.071,.021,.19),HIERRO,.008)
    incrustacion(0,.54,[(-.37,0),(-.21,-.20),(.21,-.20),(.37,0),(.21,.20),(-.21,.20)],.044,BRONCE)
    incrustacion(0,.54,[(-.29,0),(-.17,-.145),(.17,-.145),(.29,0),(.17,.145),(-.17,.145)],.050,AZUL)
    # Dos hojas de aliso grabadas en la piedra central de la casa.
    for s in (-1,1):
        incrustacion(0,.54,[(.012*s,-.075),(.09*s,-.065),(.18*s,.064),
                            (.11*s,.088),(.036*s,.037)],.056,MIEL)

    for s,color in ((-1,AZUL),(1,TEJA)):
        x,z=s*2.2,.85
        # Boca oscura de 47 cm de diámetro para el mecanismo del juego.
        # El aviso destella fuera de esta pieza. Sus primeros radios
        # empiezan a 90 cm y el borde de nuestra fundición termina en 82 cm.
        for j in range(8):
            a=j*pi/4
            sector(x,z,.235,.820,a+.006,a+pi/4-.006,.001,.019,HIERRO,5)
            sector(x,z,.753,.813,a+.008,a+pi/4-.008,.019,.034,ROBLE,5)
            sector(x,z,.735,.758,a+.011,a+pi/4-.011,.020,.039,BRONCE,5)
            sector(x,z,.252,.329,a+.012,a+pi/4-.012,.020,.043,BRONCE,4)
            # Radios robustos de aliso con una chapa pintada entre los radios.
            sector(x,z,.345,.713,a+.067,a+pi/4-.067,.019,.030,color,5)
            sector(x,z,.372,.686,a-.030,a+.030,.020,.042,MIEL,2)
            # Respiradero oscuro realzado por una arista corta de metal.
            sector(x,z,.519,.565,a+.16,a+.60,.031,.038,OSC,4)
            for r in (.47,.76):
                an=a+pi/8
                p.lathe([(.029,.030),(.033,.037),(.024,.046)],HIERRO if r>.7 else BRONCE,
                        (x+r*cos(an),0,z+r*sin(an)),segments=6)
        # Uno o dos contrapesos bajo el pie de la fundición corresponden a las
        # marcas del muro. Pátina mate para distinguirlos del destello de peligro.
        for k in range(1 if s<0 else 2):
            dx=0 if s<0 else (k-.5)*.19
            b(p,(x+dx,.04,z-.632),(.133,.027,.102),BRONCE,.012)
            b(p,(x+dx,.058,z-.632),(.047,.014,.073),TELA,.006)


def crear():
    muro('HastialComunal',8.93,True);muro('LateralComunal',7.63,False)
    cubierta();lamparas_y_refugio();puerta();conducciones();camino();pozo_de_distribucion()
    p=piece('FarolDeGaleria');farol(p,0,2.07)


def exportar(carpeta):
    carpeta.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS.update(PALETA); crear()
    mats={}
    for key,rgb in PALETA.items():
        m=bpy.data.materials.new(key);m.diffuse_color=(*rgb,1)
        mats[key]=m
    for p in pieces:
        m=bpy.data.meshes.new(p.name); p.bm.to_mesh(m);p.bm.free()
        for key in p.mats:m.materials.append(mats[key])
        m.update();o=bpy.data.objects.new(p.name,m);bpy.context.collection.objects.link(o)
    bpy.ops.export_scene.fbx(filepath=str(carpeta/'CasaComunal_v1.fbx'),object_types={'MESH'},axis_forward='-Z',axis_up='Y',
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,bake_anim=False,add_leaf_bones=False)
    origen=bpy.data.collections.new('Piezas del kit');bpy.context.scene.collection.children.link(origen)
    for o in list(bpy.context.scene.objects):
        bpy.context.scene.collection.objects.unlink(o);origen.objects.link(o)
    origen.hide_viewport=True;origen.hide_render=True
    for planta,offset in (('Vestíbulo',0),('Sótano',17)):
        coleccion=bpy.data.collections.new(planta);bpy.context.scene.collection.children.link(coleccion)
        props=[('HastialComunal',0,3.8,0),('HastialComunal',0,-3.8,180),('LateralComunal',-4.4,0,-90),
               ('LateralComunal',4.4,0,90),('CubiertaDelRefugio',0,0,0),('PuertaDeTablones',0,-3.8,180)]
        if not offset:
            props += [('CaminoDeLaAsamblea',0,-1.44,0),('ParedDelRoble',0,3.8,0),('PuertaDeTablones',2.81,3.8,0),('SenalDelSotano',3.72,3.8,0),
                      ('BancoDeMantas',-4.4,.3,-90),('RegistroDeFamilias',4.4,.1,90)]
        else:
            props += [('PozoDeDistribucion',0,0,0),('DobleConduccion',0,0,0),('FarolDeGaleria',0,3.8,0)]
        for name,x,z,yaw in props:
            o=bpy.data.objects.new(planta+' '+name,bpy.data.meshes[name]);coleccion.objects.link(o)
            o.location=U(x+offset,0,z);o.rotation_euler.z=-yaw*pi/180
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(carpeta/'CasaComunal_v2.blend'))
    (carpeta/'paleta_lineal.json').write_text(json.dumps(PALETA,indent=2))
    for p in pieces:
        m=bpy.data.meshes[p.name];m.calc_loop_triangles();print(p.name,len(m.loop_triangles))


if __name__=='__main__':
    exportar(Path(sys.argv[sys.argv.index('--')+1]))
