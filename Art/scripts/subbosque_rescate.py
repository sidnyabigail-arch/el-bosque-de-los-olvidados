"""Soporte de salida de C11.02: enganche accesible junto a la puerta oriental.

blender -b -P Art/scripts/subbosque_rescate.py -- <blend> <fbx>
La ranura contiene hilos cortos de la cinta. La pintura proporciona cantería,
color y escala del refugio; el guion proporciona esta pieza de interacción.
"""
import math
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, piece, termina, tubo
from subbosque_arquitectura import V,UP,prism,beam,lin,SITIOS,vistas_aisladas
NOMBRE='Soporte_De_Rescate'
SITIOS[NOMBRE]=(1004,315,1.4)
SITIOS['Orden_De_Retencion']=(719,219,2.7)
PALETA={'PiedraMalva':'71657f','PiedraCeniza':'8e8194','PiedraClaraArchivo':'b3a1ad',
        'MorteroArchivo':'564c64','HierroForja':'47394b','LatonArchivo':'bc8f53','LatonLuz':'e7bc71',
        'FibrasVioleta':'ab7eb5','FibrasSombra':'724c88', 'TintaDeOrden':'483640',
        'LacreArchivo':'713d50', 'SelloDeLacre':'995262', 'MaderaTallada':'694b48',
        'PapelArchivo':'d1b681', 'MarfilArchivo':'efdaad'}
MATERIALS.update({k:tuple(min(1,lin(v[i:i+2])/.62) for i in (0,2,4)) for k,v in PALETA.items()})
def octagonal(w,h,z,c):
    return [V(x,h,y+z) for x,y in ((-w*.50+.046,-c*.5),(w*.5-.044,-c*.5),
                                    (w*.5,-c*.5+.05),(w*.5,c*.5-.045),
                                    (w*.5-.035,c*.5),(-w*.5+.054,c*.5),
                                    (-w*.5,c*.5-.048),(-w*.5,-c*.5+.06))]
def relief(p,rings,mat):
    k=len(rings[0]);vs=[p for ring in rings for p in ring]
    faces=[tuple(reversed(range(k))),tuple(range(len(vs)-k,len(vs)))]
    for i in range(len(rings)-1):
        for j in range(k):
            n=(j+1)%k
            faces.append((k*i+j,k*i+n,k*(i+1)+n,k*(i+1)+j))
    p.mesh(vs,faces,mat)
def arch_pivot(p,x,y,z):
    c=V(x,y,z)
    p.frustum(c,V(0,0,-1),.069,.061,.026,12,'HierroForja')
    p.frustum(c+V(0,0,-.023),V(0,0,-1),.042,.042,.023,8,'LatonArchivo')
    p.frustum(c+V(0,0,-.044),V(0,0,-1),.019,.024,.012,5,'LatonLuz')
def build():
    p=piece(NOMBRE)
    relief(p,[octagonal(.70,.01,0,.56),octagonal(.72,.072,0,.58),octagonal(.61,.139,.025,.478)],'PiedraCeniza')
    relief(p,[octagonal(.55,.125,.04,.42),octagonal(.47,.32,.065,.373),octagonal(.43,.53,.075,.336)],'PiedraMalva')
    relief(p,[octagonal(.46,.503,.065,.38),octagonal(.58,.568,.065,.47),octagonal(.55,.629,.065,.449)],'PiedraClaraArchivo')
    # Las dos orejas de la horquilla se tallan cada una al borde de la ranura.
    # Un canal real queda abierto entre ellas hasta el herraje de la espalda.
    for s in (-1,1):
        ear=[V(s*x,h,-.153)for x,h in ((.030,.613),(.255,.609),(.264,.713),(.241,.844),
                                          (.171,.884),(.111,.830),(.111,.755),(.030,.716))]
        prism(p,ear,V(0,0,.316),'PiedraCeniza')
        plate=[V(s*x,h,-.167) for x,h in ((.114,.683),(.221,.672),(.241,.713),(.207,.809),
                                           (.171,.838),(.138,.822))]
        prism(p,plate,V(0,0,.026),'HierroForja')
        arch_pivot(p,s*.18,.749,-.174)
    # Grapa fundida fija al muro. El puente curvo une los dos tetones
    # laterales; por delante queda el paso para que el gato inserte la cinta.
    anchor=V(0,.776,.169)
    p.frustum(anchor,V(0,0,1),.107,.096,.042,9,'HierroForja')
    loop=[]
    for i in range(19):
        t=math.tau*i/18
        loop.append(V(.102*math.cos(t),.768+.098*math.sin(t),.107+.012*math.cos(t)))
    p.sweep(loop,[.018]*len(loop),'LatonArchivo',segments=6)
    for s in (-1,1):
        beam(p,V(s*.178,.73,-.162),V(s*.114,.779,.105),.026,.023,'LatonArchivo')
    # Lengüeta de resorte y marcas de roce en la cara de entrada.
    pts=[V(x,y,z)for x,y,z in ((-.064,.705,-.158),(.067,.705,-.158),(.052,.736,.118),(-.050,.736,.118))]
    prism(p,pts,-UP*.017,'HierroForja')
    for i in range(3):
        xx=-.043+.043*i
        beam(p,V(xx,.716,-.109),V(xx+.009,.726,-.017),.007,.005,'LatonArchivo')
    # Filamentos atrapados, trenza fina en el hombro, y tres puntas abiertas.
    points=[V(-.171,.776,-.182),V(-.105,.759,-.135),V(-.054,.720,-.145),
            V(-.013,.717,-.178),V(.058,.704,-.178),V(.119,.678,-.184),
            V(.128,.642,-.190),V(.175,.621,-.178)]
    for j in range(3):
        rope=[p+V(.008*math.sin(1.32*i+j*2),.006*math.cos(1.6*i+j),-.004*j)
              for i,p in enumerate(points)]
        tubo(p,rope,[.006,.010,.011,.012,.011,.010,.007,.003],
             'FibrasVioleta' if j!=1 else 'FibrasSombra',pasos=2,segmentos=5)
    for i in range(4):
        c=points[-1]+V(-.009*i,.003*i,0)
        tubo(p,[c,c+V(.028+.015*i,-.025,.001),c+V(.043+.021*i,-.051+.009*i,.012)],
             [.006,.006,.002],'FibrasVioleta' if i%2==0 else 'FibrasSombra',pasos=2,segmentos=4)
    orden_reciente()
    termina(collection_name='SubbosqueRescate',view='sur',fondo=(.16,.12,.2))

def orden_reciente():
    p=piece('Orden_De_Retencion')
    # Tablero de roble montado a altura de lectura. El metal de los herrajes
    # es el latón del archivo, pero estas presillas son más rectas y recientes.
    relief(p,[octagonal(.79,.012,.016,.44),octagonal(.79,.066,.016,.44),
              octagonal(.67,.128,.021,.358)],'PiedraCeniza')
    for x in (-.205,.205):
        beam(p,V(x,.099,.107),V(x,.475,.151),.079,.076,'MaderaTallada')
    beam(p,V(-.27,.30,.137),V(.265,.30,.139),.055,.064,'LatonArchivo')
    def pos(u,v,lift=0):
        return V(u+.085*v,.339+.766*v,-.127+.296*v+.08*u)-V(0,0,lift)
    def patch(coords,mat,th=.019,up=.0):
        verts=[pos(x,y,up)for x,y in coords]
        prism(p,verts,V(0,0,th),mat)
    for i,mat in enumerate(('MaderaTallada','MorteroArchivo','MaderaTallada')):
        x=-.404+i*.27
        patch([(x+.003,0),(x+.261,.005),(x+.263,.995),(x+.004,1)],mat,.054)
    patch([(-.421,-.006),(.419,.001),(.412,.042),(-.424,.035)],'LatonArchivo',.048,.009)
    for side in (-1,1):
        for y in (.06,.94):
            x=.356*side
            patch([(x-.049,y-.040),(x+.049,y-.04),(x+.044,y+.047),(x-.045,y+.047)],'HierroForja',.025,.018)
            start=pos(x,y,.030)
            p.frustum(start,V(0,0,-1),.020,.015,.018,6,'LatonLuz')
    # Hoja ligeramente curvada, borde con pliegue y segunda hoja desplazada.
    back=[(-.317,.101),(-.296,.820),(.277,.848),(.313,.750),(.302,.120),(.248,.097)]
    patch(back,'PapelArchivo',.010,.024)
    outline=[(-.303,.151),(-.32,.873),(-.248,.896),(.276,.878),(.304,.804),(.30,.185),
             (.245,.152),(.15,.16),(.111,.139),(-.031,.152),(-.222,.147)]
    patch(outline,'MarfilArchivo',.012,.036)
    patch([(.276,.878),(.242,.808),(.304,.804)],'PapelArchivo',.008,.044)
    # Presillas largas y remaches mantenían legible el papel aunque se combase.
    for x in (-.259,.234):
        start=pos(x,.898,.041)
        p.frustum(start,V(0,0,-1),.026,.022,.013,7,'LatonLuz')
        patch([(x-.016,.911),(x+.016,.912),(x+.013,.795),(x,.774),(x-.011,.796)],'LatonArchivo',.012,.049)
    # Vectores de tinta para poder leer los dos términos canónicos al inspeccionar.
    # Cada pareja indica un punto del retículo de la letra. La tilde de
    # las dos vocales acentuadas sobresale por encima de las mayúsculas.
    glyphs={
        'O':['100103143443413010'], 'R':['00043443423202','2240'],
        'D':['00042443413000'], 'E':['40000444','0222'],
        'N':['00044044'], 'T':['0444','2420'], 'C':['43140301103041'],
        'I':['0424','1410','0020'], 'Ó':['100103143443413010','2536'],
    }
    def ink(text,cx,y,scale):
        step=5.2*scale
        base=cx-.5*((len(text)-1)*step+4*scale)
        for i,ch in enumerate(text):
            for path in glyphs[ch]:
                pairs=[(int(path[z]),int(path[z+1]))for z in range(0,len(path),2)]
                for (u,v),(e,w) in zip(pairs,pairs[1:]):
                    ax=base+i*step+u*scale;ay=y+v*scale*1.15
                    bx=base+i*step+e*scale;by=y+w*scale*1.15
                    vx=bx-ax;vy=by-ay;l=math.hypot(vx,vy)
                    t=.29*scale
                    dx=-vy/l*t;dy=vx/l*t
                    pts=[pos(x0,y0,.051)for x0,y0 in ((ax+dx,ay+dy),(bx+dx,by+dy),(bx-dx,by-dy),(ax-dx,ay-dy))]
                    p.mesh(pts,[(0,1,2,3)],'TintaDeOrden',double=True)
    ink('ORDEN',0,.682,.0155)
    ink('RETENCIÓN',0,.525,.0113)
    ink('CORRECCIÓN',.003,.407,.0108)
    for v,width in ((.627,.420),(.328,.440),(.290,.381),(.250,.276)):
        patch([(-.245,v),(-.245+width,v+.003),(-.249+width,v+.009),(-.245,v+.008)],'TintaDeOrden',.003,.046)
    # Sello de lacre con marca impresa y dos colas de cinta. El sello se lee
    # sobre el tercio inferior y deja libres ambas órdenes.
    patch([(.126,.262),(.165,.267),(.147,.085),(.124,.113),(.102,.087)],'LacreArchivo',.009,.045)
    patch([(.161,.258),(.189,.258),(.232,.110),(.206,.128),(.195,.105)],'LacreArchivo',.009,.045)
    for j,(radius,thick,mat) in enumerate(((.066,.009,'LacreArchivo'),(.053,.012,'SelloDeLacre'))):
        pts=[]
        for k in range(14):
            a=math.tau*k/14;r=radius*(1+.081*math.sin(5*a+.6))
            pts.append((.158+math.cos(a)*r,.247+math.sin(a)*r*1.26))
        patch(pts,mat,thick,.056+j*.010)
    for pa,pb in (((.158,.216),(.158,.278)),((.158,.243),(.139,.262)),((.158,.256),(.179,.278))):
        beam(p,pos(*pa,.076),pos(*pb,.076),.006,.004,'LacreArchivo')

if __name__=='__main__':
    if '--vistas' in sys.argv:
        i=sys.argv.index('--vistas')
        vistas_aisladas(sys.argv[i+1],sys.argv[i+2])
    else:build()
