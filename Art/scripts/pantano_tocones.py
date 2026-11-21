"""Cipreses cortados y raíces de cantil de C06. Un objeto por origen, en metros de Unity."""
import math
import random
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
# Importar kit_base reinicia la escena; el modo de vistas entra antes, con el .blend abierto.
if '--vistas' in sys.argv:
    import pantano_ribera_vistas as vistas
    vistas.SITIOS = [
        ('Tocon_De_Contrafuertes', 693, 953, -.34, 0, (205,135,587,838)),
        ('Tocon_Hendido', 754, 453, -.34, 0, (52,63,727,399)),
        ('Tocon_Astillado', 1035, 869, -.06, 0, (36,33,1019,844)),
        ('Raiz_De_Cantil', 1298, 443, -.34, 0, (164,111,1206,338)),
    ]
    vistas.capturar()
else:
    from kit_formas import MATERIALS, Vector, curva, elipsoide, lamina, piece, remuestra, termina, tubo
    from pantano_ribera import Ancla, srgb_lin

    ALBEDO = {
        'CortezaPantano': (83,65,69), 'MaderaHumeda': (98,78,82),
        'MaderaPantano': (108,80,74), 'MaderaClara': (152,112,88),
        'MascaraTrazo': (54,43,50), 'MascaraPantano': (121,110,126),
        'RaizVoz': (184,163,164), 'PiedraMusgo': (112,111,78),
        'MusgoPantano': (128,123,56), 'BarbaMusgo': (144,135,73),
        'LiquenDorado': (169,151,68), 'MascaraEsquisto': (132,116,140),
    }
    MATERIALS.update({name: tuple(srgb_lin(c) / .57 for c in rgb) for name, rgb in ALBEDO.items()})

    CORTEZA, OSCURA, TEMPLADA = 'CortezaPantano','MaderaHumeda','MaderaPantano'
    ALBURA, VIEJA, GRIETA = 'MaderaClara','MascaraEsquisto','MascaraTrazo'
    MUSGO, LIQUEN, GRIS = 'MusgoPantano','LiquenDorado','PiedraMusgo'
    UP = Vector((0,1,0))
    TAU = math.tau

    def radial(a):
        return Vector((math.cos(a),0,math.sin(a)))

    def linea(p, puntos, radios, mat):
        tubo(p, puntos, radios, mat, pasos=2, segmentos=5)

    def placa(p, center, tam, mat, seed):
        """Lóbulo de líquen: borde recortado, corona poco convexa y sombra en la falda."""
        rng=random.Random(seed)
        c=Vector(center);rx,ry,rz=tam
        vs=[tuple(c+UP*ry)]
        for altura,radio in ((.70,.72),(.08,1),(-.34,.85)):
            for i in range(9):
                ang=TAU*i/9 + .065*math.sin(i*3+seed);r=radio*rng.uniform(.88,1.12)
                vs.append((c.x+rx*r*math.cos(ang),c.y+ry*altura,c.z+rz*r*math.sin(ang)))
        caras=[[0,1+i,1+(i+1)%9] for i in range(9)]
        for k in (0,1):
            st=1+9*k
            caras.extend([[st+i,st+(i+1)%9,st+9+(i+1)%9,st+9+i] for i in range(9)])
        caras.append(list(range(19,28)))
        p.mesh(vs,caras,mat,smooth=True)

    def falda(p, eje, anchos, altos, mat, semilla):
        """Contrafuerte de sección aplastada; su hueco inferior se sostiene sobre la puntera."""
        pts=list(map(Vector,curva(eje,3)))
        widths=remuestra(anchos,len(pts));heights=remuestra(altos,len(pts))
        vs=[];caras=[];n=8
        for i,(q,w,h) in enumerate(zip(pts,widths,heights)):
            d=(pts[min(len(pts)-1,i+1)]-pts[max(0,i-1)]).normalized()
            side=UP.cross(d).normalized()
            zenith=d.cross(side).normalized()
            for j in range(n):
                ang=TAU*j/n
                vs.append(tuple(q+side*(w*math.cos(ang))+zenith*(h*math.sin(ang))))
            if i:
                st=(i-1)*n
                caras.extend([[st+j,st+(j+1)%n,st+n+(j+1)%n,st+n+j] for j in range(n)])
        caras.extend([list(range(n)),list(range(len(vs)-n,len(vs)))])
        faces=p.mesh(vs,caras,mat,smooth=True)
        for k,f in enumerate(faces[:-2]):
            if k%n in (1,3,5): f.smooth=False
            side=k%n
            if side in (0,3) and (k//n+semilla)%8 not in (6,7):
                f.material_index=p.slot(OSCURA)
            elif side==6:
                f.material_index=p.slot(CORTEZA)
        # Dos pinceladas largas y afiladas siguen cada pliegue de la madera,
        # sobre las caras de la cresta, sin dibujar una espiral alrededor de la raíz.
        for franja,ang in enumerate((.89,2.17)):
            inds=range(2,len(pts)-2)
            trazos=[]
            for i in inds:
                d=(pts[i+1]-pts[i-1]).normalized()
                side=UP.cross(d).normalized();zen=d.cross(side).normalized()
                angulo=ang+.13*math.sin(i*.7+semilla)
                q=pts[i]+side*widths[i]*math.cos(angulo)*1.045+zen*heights[i]*math.sin(angulo)*1.045
                pincel=side*(.01+.13*widths[i])*math.sin(math.pi*(i-1)/(len(pts)-3))
                trazos += [tuple(q-pincel),tuple(q+pincel)]
            if len(trazos)>=4:
                fs=[[k,k+1,k+3,k+2] for k in range(0,len(trazos)-2,2)]
                lamina(p,trazos,fs,TEMPLADA if franja==0 else OSCURA,tuple(pts[0]-UP*.2))
        return pts

    def fuste(p, semilla, alto, radio, plano, tronco_y, vuelta, elipse):
        """Perfiles acanalados de una misma corteza. El corazón y los anillos siguen el plano real del corte."""
        rng=random.Random(semilla)
        n=26 if radio>.2 else 16
        jitter=[rng.uniform(-.055,.055) for _ in range(n)]
        heights=[rng.uniform(-.035,.022)*alto for _ in range(n)]
        cen=Vector((-.10*radio,0,.09*radio))
        def corte(a,r):
            return alto+radio*r*(plano[0]*math.cos(a)+plano[1]*math.sin(a))
        def canto(i):
            a=TAU*i/n
            return 1+.10*math.cos(3*a+.2)+.045*math.sin(7*a+1.1)+jitter[i]
        def lugar(a,r,y):
            return cen+Vector((math.cos(a)*r*radio,y,math.sin(a)*r*radio*elipse))
        vs=[];caras=[]
        perfiles=[(tronco_y,1.2),(.23+(1-tronco_y)*.18,1.09),(.67,1.01),(.89,.99),(.97,1), (1,.98)]
        def lobulos(a,t):
            return 1.18*max(0,1-t)**2.4 * (0.5+.5*math.cos(6*a+.8))**2
        def pared(a,fraction):
            i=round((a%TAU)/TAU*n)%n
            rr=canto(i)*(1+.18*(1-fraction)**2)+lobulos(a,fraction)
            rr+=(.04+.06*(1-fraction))*math.sin(a*9+1.4)
            return lugar(a+(1-fraction)*vuelta,rr,corte(a,1)*fraction+heights[i]*fraction)
        for k,(fraction,scale) in enumerate(perfiles):
            for i in range(n):
                a0=TAU*i/n
                a=a0+(1-fraction)*vuelta
                y=corte(a,1)*fraction+heights[i]*fraction
                ribs=(.04+.06*(1-fraction))*math.sin(a0*9+1.4)
                vs.append(tuple(lugar(a,canto(i)*scale+ribs+lobulos(a0,fraction),y)))
            if k:
                base=(k-1)*n
                caras.extend([[base+i,base+(i+1)%n,base+n+(i+1)%n,base+n+i] for i in range(n)])
        caras += [list(range(n))]
        faces=p.mesh(vs,caras,CORTEZA)
        for k,f in enumerate(faces[:-1]):
            i=k%n; nivel=k//n
            if i%7 in (0,3) or i%11==2 and nivel>=2: f.material_index=p.slot(OSCURA)
            if i%13 in (3,7) and nivel>=2: f.material_index=p.slot(TEMPLADA)
            if nivel>=3 and i in (3,9,18,23): f.material_index=p.slot(VIEJA)
        # El borde de duramen recibe una transición gris, sin un disco circular perfecto.
        top=[Vector(q) for q in vs[-n:]]
        centro=lugar(0,0,alto+.013)
        centro.x-=.13*radio;centro.z+=.065*radio
        def testa(t,a):
            u=(a%TAU)/TAU*n
            i=math.floor(u)
            rim=top[i].lerp(top[(i+1)%n], u-i)
            return centro.lerp(rim,t)+UP*(.012*radio+.003)
        v=[tuple(centro+UP*.006)];cs=[]
        estratos=[(.23,ALBURA),(.50,ALBURA),(.72,TEMPLADA),(.85,ALBURA),(.925,VIEJA),(1,OSCURA)]
        for j,(r,_) in enumerate(estratos):
            for i in range(n):v.append(tuple(testa(r,TAU*i/n)))
            if not j: cs.extend([[0,i+1,(i+1)%n+1] for i in range(n)])
            else:
                st=1+(j-1)*n
                cs.extend([[st+i,st+(i+1)%n,st+n+(i+1)%n,st+n+i] for i in range(n)])
        fs=p.mesh(v,cs,ALBURA,recalc=False)
        for k,face in enumerate(fs):
            face.normal_update()
            if face.normal.z<0: face.normal_flip()
            face.material_index=p.slot(estratos[k//n][1])
        for ring,(r,starts) in enumerate(((.22,[(.05,2.7),(3.1,5.8)]),(.44,[(.3,1.75),(2.,4.7)]),
                                           (.65,[(1.9,3.7),(4.1,6.0)]),(.79,[(.8,2.7),(3.25,5.3)]))):
            if radio<.10 and ring in (0,2): continue
            for a0,a1 in starts:
                pts=[]
                for k in range(12):
                    a=a0+(a1-a0)*k/11
                    pts.append(testa(r+.016*math.sin(3*a+ring),a)+UP*.0032)
                p.sweep(pts,remuestra([.003*radio,.019*radio,.014*radio,.003*radio],len(pts)),OSCURA,segments=4)
        for a,op in ((4.62,.52),(1.21,.33),(.2,.68)):
            outer=testa(.98,a)
            q1=testa(.81,a+.035);q2=testa(op,a-.085)
            p.card([tuple(outer+UP*.006),tuple(q1+UP*.006),tuple(q2+UP*.006),
                    tuple(testa(.79,a-.07)+UP*.006)],GRIETA)
        return testa,pared

    def costillas(p, config, mat=CORTEZA):
        sem,alto,radio,largo,lista=config
        for i,(deg,arranque,alcanza,giro,arco) in enumerate(lista):
            a=math.radians(deg);g=math.radians(giro)
            A=radial(a);B=radial(a+g*.65);C=radial(a+g)
            w=radio*(.42 if i%3==0 else .32)
            pts=[A*(radio*.67)+UP*alto*arranque,
                 radial(a+.04)*(radio*1.02)+UP*(alto*arranque*(.54 if radio>.2 else .71)),
                 B*(largo*alcanza*.64)+UP*(alto*arco),
                 C*(largo*alcanza*.86)+UP*(alto*(.105 if arco>.2 else .08)),
                 radial(a+g*1.14)*(largo*alcanza)-UP*(alto*.072)]
            pies_cortos=radio>.2 and deg in (161,254,294)
            if radio>.2:
                for point in pts: point.z*=.75
            if pies_cortos:
                pts[3]=pts[2].lerp(pts[4],.82)+UP*(alto*.19)
                pts[4].x=pts[3].x*1.03
                pts[4].z=pts[3].z*1.05
            falda(p,pts,[w*.55,w,w*.92,w*.75,w*(.78 if pies_cortos else .23)],
                  [w*.73,w*1.19,w*1.25,w*.89,w*(.78 if pies_cortos else .18)],mat,sem+i)
            if i%3!=1:
                base=pts[2].lerp(pts[3],.25)
                rama=[base,base.lerp(pts[4],.48)+radial(a+math.pi*.52)*w*1.7+UP*w*.3,
                      pts[4]+radial(a+math.pi*.48)*w*(2.6+i%3)-UP*.025]
                linea(p,rama,[w*.50,w*.34,w*.055],OSCURA)
            if i%2==0:
                q=pts[2]+UP*w*.97
                placa(p,q,(w*.84,w*.21,w*1.20),MUSGO,sem+i)
                linea(p,[q+UP*w*.1,pts[2].lerp(pts[3],.46)+UP*w*.72,
                         pts[2].lerp(pts[3],.67)+UP*w*.43],
                      [w*.10,w*.15,w*.015],MUSGO)

    def astilla(p,a,b,w,tono):
        a,b=Vector(a),Vector(b)
        d=b-a;side=UP.cross(d)
        if side.length<.001:side=Vector((1,0,0))
        side.normalize()
        v=[tuple(a-side*w),tuple(a+side*w),tuple(a+Vector((0,0,w*.7))),tuple(b)]
        fs=p.mesh(v,[[0,1,2],[0,3,1],[1,3,2],[2,3,0]],tono)
        fs[-1].material_index=p.slot(OSCURA)

    def flecos(p, q, dir, w, length, seed):
        """Cae sobre la cara del tronco, con dos lóbulos más cortos a los lados."""
        rng=random.Random(seed)
        lateral=UP.cross(dir).normalized()
        q=Vector(q)
        for k in range(3):
            c=q+lateral*((k-1)*w*.58)+dir*w*.05
            l=length*(1 if k==1 else rng.uniform(.29,.66))
            lado=lateral*w*(.45 if k==1 else .29)
            v=[c-lado,c+lado,c+lado*.63-UP*l*.66+dir*.008,
               c-lado*.2-UP*l+dir*.011,c-lado*.68-UP*l*.61+dir*.009]
            lamina(p,[tuple(a) for a in v],[[0,1,2,3,4]],MUSGO,tuple(c-dir*.24-UP*.15),normal_up=.35)

    def principal():
        p=piece('Tocon_De_Contrafuertes')
        testa,pared=fuste(p,161,.699,.234,(-.09,.13),-.04,-.14,.86)
        costillas(p,(84,.699,.234,.685,[
            (2,.83,.91,2,.26),(60,.58,.72,16,.20),(110,.63,.92,-15,.30),
            (161,.75,1.03,20,.22),(203,.86,1.05,4,.25),(254,.82,.68,-16,.17),
            (294,.69,.63,16,.15),(328,.76,.87,-11,.23)]))
        for i,deg in enumerate((0,29,55,82,104,125,142,166,190,210,228,245,270,316,342)):
            a=math.radians(deg);r=(.75,.68,.79,.84)[i%4]
            q=testa(r,a)
            w=.069+.026*math.sin(i*3.7)**2
            placa(p,q+UP*.010,(w,.019,.054),MUSGO,501+i)
            placa(p,q+radial(a+1)*.023+UP*.027,(w*.77,.010,.040),LIQUEN,571+i)
            if i%2==0:
                q2=testa(.55,a)+UP*.017
                placa(p,q2,(.043,.011,.039),LIQUEN,903+i)
            if i in (0,3,4,7,8,10):
                flecos(p,testa(.997,a)+radial(a)*.006,radial(a),.064,.12+.075*(i%3),645+i)
        for deg,h in ((240,.048),(38,.028),(320,.041)):
            a=math.radians(deg)
            q=testa(.94,a)
            astilla(p,q-UP*.020,q+UP*h+radial(a-.2)*.014,.014,VIEJA)
        # Placas deshilachadas adheridas a la corteza entre las raíces,
        # de la misma familia que el faldón de los cantiles de la Aldea.
        for i,(a,high,low,width) in enumerate(((4.05,.99,.63,.23),(4.96,.82,.52,.29),
                  (3.31,.78,.46,.20),(5.89,.96,.61,.19),(3.89,.47,.32,.26),
                  (4.61,.39,.22,.20),(2.51,.88,.58,.21),(5.61,.52,.28,.17))):
            vs=[]
            for j in range(5):
                t=j/4
                u=a+.07*math.sin(t*7+i)
                w=width*(1.07-t*.90) * (.79 if j%2 else 1)
                for delta in (-w,w*.9):
                    q=pared(u+delta,high*(1-t)+low*t)+radial(u+delta)*(.013 if j!=4 else .008)
                    vs.append(tuple(q))
            lamina(p,vs,[[j,j+1,j+3,j+2] for j in (0,2,4,6)],MUSGO,tuple(pared(a,low)-UP*.13))
            q=pared(a,high-.04)+radial(a)*.020
            placa(p,q,(.020,.011,.015),LIQUEN,822+i)
        # Un liquen trepa en colonias. Los lóbulos se pisan en el centro y se separan en los márgenes.
        rng=random.Random(3317)
        for colonia,(angulo,altura,dispersion) in enumerate(((3.40,.75,.15),(4.05,.89,.12),
                  (4.62,.57,.16),(5.18,.72,.10),(5.98,.89,.14),(4.0,.30,.16),
                  (5.1,.29,.13),(2.49,.78,.11),(.32,.92,.16))):
            for j in range(8):
                a=angulo+rng.uniform(-dispersion,dispersion)
                t=altura+rng.uniform(-.085,.06)
                ancho=rng.uniform(.026,.084)
                largo=rng.uniform(.018,.047)
                puntos=[(a-ancho*.87,t+largo*.23),(a-ancho*.26,t+largo*.87),
                        (a+ancho*.81,t+largo*.55),(a+ancho,t-largo*.08),
                        (a+ancho*.39,t-largo*.85),(a-ancho*.61,t-largo)]
                borde=[pared(az,fr)+radial(az)*.022 for az,fr in puntos]
                q=pared(a,t)+radial(a)*.025
                vs=[tuple(q)]+[tuple(bb) for bb in borde]
                fs=[[0,k+1,(k+1)%len(borde)+1] for k in range(len(borde))]
                lamina(p,vs,fs,LIQUEN if j in (0,3,5) else MUSGO,tuple(q-radial(a)*.17-UP*.18))
        # Paños de médula gris desprendida. Dejan la veta oscura en los cantos del corte.
        for i,(a,anch,cae) in enumerate(((4.59,.14,.16),(3.48,.13,.19),(5.55,.11,.10))):
            q=[pared(a-anch,.99),pared(a+anch,.99),pared(a+anch*.67,1-cae),
               pared(a-anch*.12,1-cae*1.25),pared(a-anch*.89,1-cae*.65)]
            q=[x+radial(a)*.019 for x in q]
            lamina(p,[tuple(x) for x in q],[[0,1,2,3,4]],VIEJA,tuple(q[0]-radial(a)*.18-UP*.2))

    def hendido():
        p=piece('Tocon_Hendido')
        testa,_=fuste(p,203,.443,.093,(-.32,.16),.48,-.18,.83)
        costillas(p,(116,.443,.093,.288,[
            (19,.76,.91,21,.27),(107,.78,.87,23,.44),(172,.84,1.08,7,.35),
            (235,.86,.75,-24,.37),(315,.81,1.01,9,.30)]),OSCURA)
        # Falta una gran loncha delantera que descubre la veta. Debajo de los labios se ve agua.
        a=math.radians(263)
        q=testa(.92,a)
        astilla(p,q-UP*.093,q+UP*.035+radial(a)*.013,.021,ALBURA)
        astilla(p,testa(.81,1.10)-UP*.024,testa(.91,1.10)+UP*.031,.012,VIEJA)
        linea(p,[q-UP*.019,q-UP*.075+radial(a)*.012,q-UP*.155+radial(a)*.014],
              [.010,.013,.002],GRIETA)
        for i,(r,a) in enumerate(((.76,.9),(.83,1.7),(.80,2.3))):
            placa(p,testa(r,a)+UP*.004,(.025,.006,.016),MUSGO,118+i)

    def astillado():
        p=piece('Tocon_Astillado')
        testa,_=fuste(p,304,.139,.060,(.23,.27),-.25,.16,.89)
        costillas(p,(76,.139,.060,.10,[(15,.63,.8,19,.12),(142,.79,1.03,-16,.21),
                                       (237,.65,.85,2,.09),(299,.81,.96,22,.24)]))
        for i,(a,alt,w) in enumerate(((.35,.037,.016),(2.4,.025,.013),(4.9,.021,.010),(5.4,.029,.012))):
            q=testa(.96,a)
            astilla(p,q-UP*.028,q+UP*alt+radial(a)*.012,w,VIEJA if i!=2 else ALBURA)
        for i,(az,ra) in enumerate(((.7,.78),(2.9,.87),(3.4,.90))):
            placa(p,testa(ra,az)+UP*.003,(.020,.007,.015),MUSGO,344+i)

    def raiz():
        p=piece('Raiz_De_Cantil');ancla=Ancla(1298,443,-.34)
        def camino(datos,rs):
            qs=[ancla.punto(x,y,h) for x,y,h in datos]
            path=tubo(p,qs,rs,'RaizVoz',pasos=3,segmentos=8)
            if max(rs)>=.037:
                # Islas de corteza vieja entre paños de albura, visibles bajo luz lateral.
                points=list(map(Vector,path));radios=remuestra(rs,len(points))
                for j in range(2,len(points)-2,4):
                    q=points[j]+Vector((-.22,.32,-.91))*radios[j]
                    a=points[j+1]+Vector((-.18,.33,-.94))*radios[j+1]
                    if (a-q).length>.012:
                        l=UP.cross(a-q).normalized()*radios[j]*.20
                        p.card([tuple(q-l),tuple(q+l*.60),tuple(a+l*.48),tuple(a-l*.45)],VIEJA)
            return qs
        # La S principal enraíza en el sillar alto antes de dividirse sobre la repisa.
        principal=camino([(1316,337,1.05),(1315,355,.88),(1308,369,.81),(1291,381,.69),
                          (1281,396,.47),(1268,404,.38),(1250,410,.30),(1242,422,.18),
                          (1234,427,.12),(1231,438,.008)], [.047,.069,.067,.058,.043,.037,.028,.021,.012,.003])
        camino([(1308,369,.81),(1311,382,.71),(1320,391,.60),(1320,402,.44),(1322,410,.35),
                (1335,417,.29),(1342,427,.17),(1358,432,.10),(1364,438,.01)],
               [.043,.047,.043,.030,.026,.020,.015,.011,.002])
        camino([(1289,383,.68),(1289,396,.51),(1292,410,.36),(1304,416,.35),(1320,418,.34),
                (1327,426,.24),(1330,438,.06),(1335,447,-.02)],
               [.037,.038,.028,.025,.029,.021,.010,.003])
        camino([(1267,404,.38),(1263,413,.26),(1261,424,.19),(1265,437,.02)],
               [.026,.025,.018,.003])
        camino([(1243,421,.20),(1231,425,.14),(1222,429,.08),(1218,438,-.02)], [.015,.012,.008,.002])
        camino([(1321,401,.46),(1327,409,.38),(1338,416,.28),(1344,420,.25)], [.018,.015,.010,.002])
        camino([(1261,424,.19),(1254,430,.12),(1251,442,-.01)], [.012,.009,.002])
        camino([(1308,367,.83),(1300,367,.80),(1302,356,.91),(1304,348,1.04)],
               [.026,.024,.015,.003])
        for i,(pt,rx) in enumerate(((principal[1],.056),(principal[4],.040),
                                     (ancla.punto(1298,414,.365),.047),
                                     (ancla.punto(1320,418,.34),.040))):
            plaque_center=pt+UP*(.036 if i==0 else .020)
            placa(p,plaque_center,(rx,.011,rx*.63),MUSGO,583+i)
            placa(p,plaque_center+Vector((.014,.008,.006)),(rx*.48,.007,rx*.45),GRIS,609+i)

    principal()
    hendido()
    astillado()
    raiz()
    termina(collection_name='Tocones cortados y raíz de cantil', fondo=(.05,.15,.16))
