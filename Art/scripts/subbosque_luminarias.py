"""Farol suspendido del archivo y candela del pupitre (medidas en referencia/luminarias.md)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, U, bloque, piece, termina, tubo
from subbosque_arquitectura import SITIOS, lin, vistas_aisladas

SITIOS.update({'Farol_De_Muro': (582, 175, 3.785), 'Candela_De_Escritorio': (1440, 467, 3.747)})
PALETA = {'ForjaDeAplique': '412e40', 'CantoDeChapa': '815c57', 'BronceAntiguo': '946650',
          'LatonBunido': 'd99c60', 'VidrioDeAceite': 'ef9541', 'MielTraslucida': 'ffdb8a',
          'AscuaDeMarfil': 'fffacb'}
MATERIALS.update({k: tuple(min(1,lin(v[i:i+2])/.62) for i in (0,2,4)) for k,v in PALETA.items()})


def anilla(p, centro, ancho, alto, profundidad, grosor):
    # El eje de la segunda anilla se gira 90° para que atraviese la primera.
    x,y,z=centro
    angulo=math.radians(profundidad); loops=10
    puntos=[]
    for i in range(loops+1):
        t=math.tau*i/loops
        d=ancho*math.cos(t)
        puntos.append((x+d*math.cos(angulo),y+alto*math.sin(t),z+d*math.sin(angulo)))
    p.sweep(puntos,[grosor]*len(puntos),'ForjaDeAplique',segments=5, caps=False)


def anillos(p,contorno,tono,lados,giro):
    p.lathe(contorno,tono,segments=lados,phase=giro,smooth=False)


def cristal(p,ancho,alto,base,caras,giro,reflector):
    """Cada paño ocupa una cara de la caja y lleva muestras progresivas del vidrio encendido."""
    puntos=[(math.cos(giro+i*math.tau/caras), math.sin(giro+i*math.tau/caras)) for i in range(caras)]
    for i,(lx,lz) in enumerate(puntos):
        rx,rz=puntos[(i+1)%caras]
        def cara(t,h,prof=0):
            r=ancho*(.91+.09*h)
            return (r*(lx+(rx-lx)*t)*(1+prof),base+alto*h,r*(lz+(rz-lz)*t)*(1+prof))
        # Un reflector convexo macizo ocupa únicamente los paños traseros de la candela.
        if reflector and (lz+rz)*.5>.5:
            vs=[cara(0,0),cara(1,0),cara(1,1),cara(.5,1.025,-.11),cara(0,1),cara(.5,.46,-.20)]
            p.mesh(vs,[(0,1,5),(1,2,5),(2,3,5),(3,4,5),(4,0,5)],'LatonBunido',double=True)
        else:
            # Las tres zonas de color comparten aristas; a distancia no hay superficies
            # coplanares de vidrio que produzcan trama o parpadeen en la cámara.
            anillos_uv=[
                [(0,0),(.55,0),(1,0),(1,.41),(1,1),(.55,1),(0,1),(0,.44)],
                [(.07,.05),(.57,.028),(.92,.045),(.946,.47),(.87,.96),(.53,.982),(.10,.95),(.052,.46)],
                [(.21,.14),(.51,.108),(.71,.13),(.76,.43),(.57,.65),(.52,.82),(.33,.67),(.21,.54)]]
            vs=[cara(t,h)for ring in anillos_uv for t,h in ring]
            for row,mat in enumerate(('VidrioDeAceite','MielTraslucida')):
                for j in range(8):
                    a=j+8*row;b=(j+1)%8+8*row
                    p.mesh([vs[a],vs[b],vs[b+8],vs[a+8]],[(0,1,2,3)],mat,double=True)
            p.mesh(vs[16:],[tuple(range(8))],'AscuaDeMarfil',double=True)
        # Canto vertical del bastidor más grueso que las marcas del vidrio.
        p.sweep([cara(0,.0,.024),cara(0,1,.024)],[.011,.012],'BronceAntiguo',segments=5,smooth=False)


def farol():
    p=piece('Farol_De_Muro')
    # Placa al muro con dos cabezas de clavo hundidas y canto doblado.
    bloque(p,(0,.136,-.009),(.108,.340,.034),'ForjaDeAplique',.015)
    for h in (.011,.264):
        p.frustum((0,h,-.026),(0,0,-1),.024,.016,.017,6,'BronceAntiguo')
    # El cuerno se separa del muro en profundidad y también se proyecta a un costado.
    tubo(p,[(0,.008,-.024),(.004,.240,-.061),(.027,.480,-.116),(.075,.618,-.189),
            (.168,.749,-.277),(.248,.789,-.325),(.280,.770,-.345),(.275,.735,-.342)],
         [.018,.023,.027,.029,.028,.020,.014,.009],'ForjaDeAplique',3,6)
    tubo(p,[(0,.135,-.034),(.014,.332,-.101),(.032,.502,-.172),
            (.099,.628,-.229),(.157,.693,-.263),(.188,.705,-.261)],
         [.014,.016,.016,.016,.014,.006],'CantoDeChapa',3,5)
    # Dos eslabones dejan el tejadillo suspendido hasta cuando se ve de perfil.
    anilla(p,(.266,.731,-.341),.024,.035,24,.008)
    anilla(p,(.266,.686,-.342),.022,.034,102,.008)
    soporte=set(p.bm.verts)
    p.push(dx=.266,dz=-.342)
    g=math.radians(-79);n=4
    # El remate inferior tiene la forma de una gota. La cara inferior es visible desde la calle.
    anillos(p,[(.010,-.033),(.031,.012),(.044,.052),(.034,.084),(.059,.110)],'ForjaDeAplique',8,0)
    anillos(p,[(.050,.102),(.174,.134),(.197,.153),(.198,.173)],'ForjaDeAplique',n,g)
    anillos(p,[(.187,.151),(.199,.165),(.197,.173)],'BronceAntiguo',n,g)
    cristal(p,.191,.324,.172,n,g,False)
    anillos(p,[(.201,.483),(.223,.498),(.223,.519),(.198,.536)],'ForjaDeAplique',n,g)
    # Cubierta de chapa con cuatro faldones, recercados de estaño y pináculo hueco.
    anillos(p,[(.216,.517),(.189,.536),(.094,.590),(.062,.617)],'CantoDeChapa',n,g)
    anillos(p,[(.068,.612),(.067,.635),(.050,.651),(.027,.659)],'ForjaDeAplique',8,0)
    for i in range(n):
        a=g+i*math.tau/n; c,s=math.cos(a),math.sin(a)
        p.sweep([(.207*c,.516,.207*s),(.095*c,.588,.095*s),(.059*c,.615,.059*s)],
                [.008,.006,.004],'BronceAntiguo',segments=4)
    p.pop()
    # La medición superpuesta de la caja deja un píxel entre los cristales y la riostra.
    centro=U(.266,.660,-.342)
    for v in p.bm.verts:
        if v in soporte:continue
        v.co.x=centro.x+(v.co.x-centro.x)*.85
        v.co.y=centro.y+(v.co.y-centro.y)*.87
        v.co.z=centro.z+(v.co.z-centro.z)*.93


def candela():
    p=piece('Candela_De_Escritorio')
    # Pie que apoya sobre madera, con un filete de latón reflejado en el tablero.
    n=6;g=math.radians(-72)
    anillos(p,[(.120,0),(.164,.014),(.163,.041),(.144,.051),(.132,.068)],'ForjaDeAplique',n,g)
    anillos(p,[(.160,.033),(.164,.040),(.150,.052)],'BronceAntiguo',n,g)
    anillos(p,[(.123,.050),(.135,.063),(.138,.095),(.129,.108)],'CantoDeChapa',n,g)
    # Tazas del aceite y collar del quemador protegidos por la jaula y el reflector.
    anillos(p,[(.119,.098),(.142,.110),(.149,.125)],'LatonBunido',n,g)
    cristal(p,.148,.317,.122,n,g,True)
    # El pequeño reflector de biblioteca vuelve la luz al libro, con canto claro por detrás.
    for i in range(2):
        a=.30+i*.075;pts=[]
        for j in range(9):
            t=math.pi*(.18+j*.080)
            pts.append((.143*math.cos(t),a+.030*math.sin(t),.145*math.sin(t)))
        p.sweep(pts,[.006]*len(pts),'LatonBunido',segments=4)
    anillos(p,[(.151,.430),(.174,.447),(.172,.468)],'ForjaDeAplique',n,g)
    anillos(p,[(.170,.465),(.147,.477),(.089,.511),(.064,.541)],'CantoDeChapa',n,g)
    # Respiraderos de la chimenea: huecos reales entre cuatro pestañas.
    for i in range(4):
        a=g+i*math.tau/4
        p.frustum((.037*math.cos(a),.537,.037*math.sin(a)),(0,1,0),
                  .010,.008,.050,5,'ForjaDeAplique')
    anillos(p,[(.052,.586),(.054,.596),(.030,.609),(.020,.616)],'ForjaDeAplique',8,0)
    anilla(p,(0,.645,0),.025,.035,24,.008)
    # El vidrio cabe en el canto estrecho del pupitre; conserva todo su tiro vertical.
    for v in p.bm.verts:
        v.co.x*=.85
        v.co.y*=.91


if __name__=='__main__':
    if '--vistas' in sys.argv:
        i=sys.argv.index('--vistas')
        vistas_aisladas(sys.argv[i+1],sys.argv[i+2])
    else:
        farol();candela()
        termina(collection_name='Subbosque_Luminarias',fondo=(.13,.11,.15))
