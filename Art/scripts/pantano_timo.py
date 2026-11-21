"""Timo en el pantano. Pose de espera del sapo inventor y sus útiles de medir.

Generación reproducible, en coordenadas de Unity. El origen de la pieza está entre
los pies y las etiquetas de los materiales se traducen en el constructor de Pantano.
"""
from pathlib import Path
import math
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kit_formas import MATERIALS, Vector, bloque, elipsoide, piece, termina, tubo

TONOS = {
    'TimoOliva':'96a14e', 'TimoSombra':'696c39', 'TimoMarfil':'e7d4ba',
    'TimoCuero':'885b3d', 'TimoLente':'afd0d8', 'TimoOjo':'27212a',
    'OroPantano':'e8ae53', 'MetalPantano':'696776',
    'PiedraCalida':'ae8d72', 'LozaTe':'d7be94',
    'PizarraUmbria':'494252', 'MascaraTrazo':'53404c',
}


def pigmento(hexcode):
    return [min(1, (((int(hexcode[i:i+2],16)/255 + .055)/1.055)**2.4)*1.46)
            for i in (0,2,4)]


MATERIALS.update({n:pigmento(c) for n,c in TONOS.items()})


def volumen(p, centro, tam, material):
    elipsoide(p,centro,tam,material,subdiv=3)


def perfil(p, anillos, material, n=22):
    """Cuerpo construido por secciones ovales. El centro de cada fila puede adelantar el hocico."""
    pts=[]; caras=[]
    for y,x,z,rx,rz in anillos:
        for i in range(n):
            a = i*math.tau/n
            pts.append((x+rx*math.cos(a),y,z+rz*math.sin(a)))
    for j in range(len(anillos)-1):
        for i in range(n):
            k=j*n+i; l=j*n+(i+1)%n
            caras.append((k,l,l+n,k+n))
    caras.extend((tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))))
    p.mesh(pts,caras,material,smooth=True)


def medallon(p, centro, direccion, horizontal, vertical, semiejes, profundidad, mat):
    """Lente o pupila, de frente es oval; en perfil tiene borde biselado y cara convexa."""
    c=Vector(centro); n=Vector(direccion).normalized()
    u=Vector(horizontal).normalized();v=Vector(vertical).normalized()
    rx,ry=semiejes; puntos=[]; caras=[]; lados=24
    for radio, avance in ((.84,-.7),(1,-.28),(.97,.35),(.77,.74),(.39,.92),(.04,1.0)):
        for j in range(lados):
            a=math.tau*j/lados
            puntos.append(tuple(c+n*profundidad*avance+u*(radio*rx*math.cos(a))+v*(radio*ry*math.sin(a))))
    for k in range(5):
        for j in range(lados):
            a=k*lados+j; b=k*lados+(j+1)%lados
            caras.append((a,b,b+lados,a+lados))
    caras.extend((tuple(reversed(range(lados))),tuple(range(5*lados,6*lados))))
    p.mesh(puntos,caras,mat,smooth=True)


def linea(p, puntos, radios, color):
    tubo(p,puntos,radios,color,pasos=4,segmentos=7)


def patas(p):
    for lado in (-1,1):
        p.push(lado*.064,0,.043 if lado==1 else -.027,yaw=-lado*9)
        linea(p,[(0,.234,.007),(lado*.014,.157,.014),(-lado*.008,.098,-.017),(0,.049,-.024)],
              [.039,.034,.031,.029],'TimoSombra')
        # Bota corta con pala de cuero teñido y refuerzo de la suela.
        volumen(p,(0,.020,-.062),(.034,.013,.061),'TimoOjo')
        volumen(p,(0,.032,-.059),(.035,.022,.059),'TimoOliva')
        perfil(p,[(.035,0,-.008,.033,.032),(.078,0,-.002,.034,.037),
                  (.095,0,.002,.040,.036)],'TimoSombra',16)
        perfil(p,[(.082,0,0,.039,.037),(.090,0,0,.041,.038),
                  (.094,0,0,.040,.036)],'TimoCuero',16)
        linea(p,[(-.027,.039,-.102),(-.007,.052,-.087),(.027,.044,-.086)],
              [.001,.003,.001],'TimoSombra')
        p.pop()


def ropa(p):
    perfil(p,[(.187,0,.002,.063,.039),(.215,0,.006,.093,.058),
              (.260,0,.001,.103,.066),(.279,0,0,.100,.062)],'TimoCuero')
    for lado in (-1,1):
        perfil(p,[(.131,lado*.058,.013,.035,.035),(.167,lado*.055,.011,.049,.046),
                  (.229,lado*.053,.006,.057,.055),(.260,lado*.040,.004,.053,.052)],'TimoCuero',18)
        linea(p,[(lado*.079,.168,-.016),(lado*.092,.206,-.018),(lado*.087,.235,-.028)],
              [.003,.004,.002],'TimoSombra')
    # La camisa deja vientre claro entre el cinturón y la punta de los tirantes.
    perfil(p,[(.251,0,-.010,.078,.054),(.282,0,-.010,.099,.071),(.355,0,0,.110,.070),
              (.413,0,.010,.109,.058),(.443,0,.008,.071,.047),(.449,0,.006,.041,.039)],
           'TimoMarfil')
    perfil(p,[(.254,0,-.002,.099,.068),(.271,0,-.003,.102,.071),
              (.279,0,-.003,.100,.071)],'TimoCuero')
    for xx in (-.021,.021):
        bloque(p,(xx,.270,-.077),(.005,.021,.006),'OroPantano',.001)
    for y in (.259,.281):
        bloque(p,(0,y,-.077),(.045,.005,.006),'OroPantano',.001)
    bloque(p,(.005,.271,-.081),(.019,.003,.003),'OroPantano',.001)
    for lado in (-1,1):
        # Tira de cuero plana: se apoya en la espalda, pasa el hombro y vuelve al cinturón.
        puntos=[(lado*.062,.267,-.062),(lado*.071,.312,-.070),(lado*.076,.369,-.049),
                (lado*.079,.419,-.028),(lado*.079,.442,.006),(lado*.075,.430,.043),
                (lado*.070,.389,.060),(lado*.063,.318,.060)]
        for a,b in zip(puntos,puntos[1:]):
            w=.011
            p.card([(a[0]-w,a[1],a[2]),(a[0]+w,a[1],a[2]),
                    (b[0]+w,b[1],b[2]),(b[0]-w,b[1],b[2])],'TimoCuero',double=True)
        linea(p,[(lado*.066,.298,-.072),(lado*.073,.309,-.072),(lado*.082,.303,-.069)],
              [.002,.004,.002],'OroPantano')
        perfil(p,[(.340,lado*.133,-.005,.029,.033),(.349,lado*.133,-.003,.038,.039),
                  (.357,lado*.130,0,.039,.038),(.382,lado*.119,.004,.040,.046),
                  (.407,lado*.111,.006,.038,.044),(.426,lado*.107,.013,.030,.037),
                  (.435,lado*.091,.014,.021,.025)],'TimoMarfil',18)
        linea(p,[(lado*.155,.350,-.030),(lado*.143,.355,-.038),(lado*.127,.355,-.040)],
              [.001,.003,.001],'LozaTe')
    # Bandolera en diagonal para el medidor. Se ve un triángulo de camisa entre sus dos correas.
    strap = [( .075,.422,-.034),(.058,.395,-.058),(.035,.368,-.073),
            (.008,.338,-.076),(-.024,.303,-.083),(-.062,.272,-.064)]
    for a,b in zip(strap,strap[1:]):
        w=.009
        p.card([(a[0]-w,a[1]+w*.7,a[2]),(a[0]+w,a[1]-w*.7,a[2]-.002),
                (b[0]+w,b[1]-w*.7,b[2]-.002),(b[0]-w,b[1]+w*.7,b[2])],'TimoCuero',double=True)
    # Bolsillo abombado con tapa y broche sobre el flanco que da a la cámara.
    bloque(p,(-.084,.238,-.045),(.051,.055,.026),'TimoCuero',.009,.001,32,-11)
    p.hull([(-.110,.258,-.061),(-.061,.258,-.067),(-.070,.242,-.070),
            (-.086,.238,-.069),(-.109,.245,-.064),(-.086,.265,-.050)],'PiedraCalida')
    volumen(p,(-.086,.244,-.069),(.005,.005,.002),'OroPantano')


def brazos(p):
    for lado in (-1,1):
        z0 = .015 if lado < 0 else -.007
        p.push(0,0,z0)
        linea(p,[(lado*.127,.364,.0),(lado*.138,.320,-.009),
                 (lado*.145,.287,-.019),(lado*.150,.259,-.035)],
              [.023,.023,.020,.019],'TimoOliva')
        volumen(p,(lado*.150,.249,-.040),(.024,.029,.025),'TimoOliva')
        for j in range(3):
            x=lado*(.133+.010*j)
            z=-.043-.003*(2-j)
            linea(p,[(x,.246,z),(x,.227,z-.011),(x+lado*.002,.219+j*.003,z-.01)],
                  [.0065,.006,.0045],'TimoOliva')
        volumen(p,(lado*.132,.248,-.059),(.009,.017,.009),'TimoSombra')
        p.pop()


def herramientas(p):
    # Mochila estratificada; situada algo a la izquierda para dejar ver los dos instrumentos.
    p.push(-.086,.153,.141,yaw=7)
    for yy,ancho,alto,fondo,color in ((.103,.178,.184,.118,'TimoCuero'),
                                       (.118,.180,.051,.131,'PiedraCalida'),
                                       (.181,.183,.073,.136,'TimoCuero')):
        bloque(p,(0,yy,0),(ancho,alto,fondo),color,.014,.002,51+int(yy*100))
    bloque(p,(0,.235,.006),(.183,.068,.124),'TimoCuero',.027,.003,61)
    for lado in (-1,1):
        x=lado*.054
        for zz in (-.067,.072):
            bloque(p,(x,.131,zz),(.023,.209,.012),'TimoOjo',.004)
        for y in (.071,.146):
            bloque(p,(x,y,.079),(.027,.010,.007),'OroPantano',.001)
    # Cuello ondulado del morral de herramientas y dos nervios verticales de cuero cosido.
    for j in range(2):
        asa=[]
        for i in range(29):
            a=math.tau*i/28
            asa.append((.106*math.cos(a),.239+.013*j+.006*math.sin(3*a),.006+.073*math.sin(a)))
        linea(p,asa,[.007],'PiedraCalida' if j else 'TimoCuero')
    for yy in (.040,.134,.213):
        for zz in (-.038,-.014,.015,.047):
            linea(p,[(-.094,yy,zz-.005),(-.097,yy+.003,zz+.004)],[.0016],'LozaTe')
    # Bolsillos del costado y pestañas de la solapa.
    for yy in (.087,.161):
        bloque(p,(-.090,yy,.015),(.051,.060,.086),'TimoCuero',.010,.004,221)
        bloque(p,(-.117,yy+.018,.014),(.008,.021,.081),'PiedraCalida',.003)
        volumen(p,(-.122,yy+.006,.018),(.003,.005,.005),'OroPantano')
    # Dos llaves de boca, una más alta y otra orientada de canto. Las uñas quedan separadas.
    for x,z,largo,signo in ((-.052,.034,.172,-1),(-.040,.071,.198,-1)):
        a=Vector((x,.203,z))
        v=Vector((signo*(.054 if largo<.18 else .018),largo,.024))
        c=a+v
        linea(p,[tuple(a),tuple(a+v*.42),tuple(c)],[.011,.013,.014],'MetalPantano')
        for lado in (-1,1):
            pts=[tuple(c+Vector((0,-.009,0))),tuple(c+Vector((lado*.021,.008,0))),
                 tuple(c+Vector((lado*.023,.027,0))),tuple(c+Vector((lado*.014,.039+(.007 if lado==signo else 0),.003)))]
            linea(p,pts,[.014,.012,.010,.006],'MetalPantano')
    p.pop()


def rostro(p):
    # Barbilla amplia y garganta crema en forma de cuenco, planas al llegar al labio.
    perfil(p,[(.415,0,.002,.039,.032),(.447,0,-.006,.069,.047),(.466,.002,-.012,.107,.068),
              (.497,.004,-.025,.138,.106),(.515,.003,-.031,.148,.112),
              (.523,0,-.027,.148,.11)],'TimoMarfil')
    perfil(p,[(.503,0,-.003,.114,.073),(.515,0,-.028,.152,.114),
              (.53,0,-.028,.157,.119),(.556,0,-.011,.151,.11),
              (.587,0,.001,.140,.103),(.616,0,.016,.116,.092),
              (.650,0,.019,.080,.076),(.664,0,.018,.040,.052)],'TimoOliva')
    boca=[]
    for i in range(15):
        a=math.pi*(i/14-.5)
        x=.144*math.sin(a)
        y=.524+.017*(abs(x)/.144)**2
        z=-.032-.122*math.cos(a)
        boca.append((x,y,z-.001))
    linea(p,boca,[.001,.0035,.003,.004,.003,.002],'TimoSombra')
    labio=[(x,y-.006,z+.002) for x,y,z in boca[2:-2]]
    linea(p,labio,[.001,.0025,.003,.0025,.001],'TimoMarfil')
    for lado in (-1,1):
        volumen(p,(lado*.045,.569,-.114),(.006,.003,.004),'TimoSombra')
        # El color del iris pertenece al borde de un ojo de sapo; no es una lente de las gafas.
        c=Vector((lado*.084,.609,-.049))
        volumen(p,tuple(c),(.054,.067,.050),'TimoOliva')
        n=Vector((lado*.40,.20,-.91)).normalized()
        u=Vector((.91,0,lado*.40)).normalized()
        v=n.cross(u).normalized()
        if v.y<0: v=-v
        centro=c+n*.038
        medallon(p,centro,n,u,v,(.037,.045),.015,'OroPantano')
        medallon(p,centro+n*.012,n,u,v,(.026,.032),.009,'TimoOjo')
        volumen(p,tuple(centro+n*.020+u*.008+v*.014),(.004,.006,.003),'TimoMarfil')
    # Gafas de latón con correa hundida en la frente y deja un ojo grande visible por debajo.
    corona=[]
    for i in range(29):
        a=math.tau*i/28
        corona.append((.108*math.cos(a),.653+.008*math.sin(a),.012+.055*math.sin(a)))
    linea(p,corona,[.012],'TimoCuero')
    for lado in (-1,1):
        c=Vector((lado*.066,.675,-.009))
        n=Vector((lado*.18,.76,-.62)).normalized()
        u=Vector((.96,0,lado*.28)).normalized()
        v=n.cross(u).normalized()
        medallon(p,c,n,u,v,(.053,.037),.020,'TimoCuero')
        medallon(p,c+n*.017,n,u,v,(.044,.031),.008,'OroPantano')
        medallon(p,c+n*.023,n,u,v,(.037,.024),.009,'TimoLente')
        linea(p,[tuple(c+n*.032-u*.009+v*.01),tuple(c+n*.032+u*.009+v*.011),tuple(c+n*.028+u*.020+v*.008)],
              [.001,.002,.0007],'TimoMarfil')
    linea(p,[(-.021,.68,-.028),(0,.672,-.039),(.021,.68,-.028)],
          [.007,.006,.007],'TimoCuero')


def construir():
    p=piece('Timo_Explorador')
    p.push(yaw=-37)
    patas(p)
    ropa(p)
    brazos(p)
    herramientas(p)
    p.push(.012,-.035,-.045)
    rostro(p)
    p.pop()
    p.pop()
    # Adelanta el pecho sobre el pie de apoyo. La inclinación conserva en cámara
    # el perfil recogido del sapo al llevar las gafas a 75 cm desde las suelas.
    piso=min(v.co.z for v in p.bm.verts)
    alto=max(v.co.z for v in p.bm.verts)-piso
    for v in p.bm.verts:
        altura=v.co.z-piso
        elevacion=altura*(.75/alto-1)
        v.co.z=altura+elevacion
        v.co.y+=2.52*elevacion
        v.co.x-=.25*elevacion
    p.bm.normal_update()
    termina('Timo en el pantano',fondo=(.10,.20,.21))


if __name__=='__main__':
    construir()
