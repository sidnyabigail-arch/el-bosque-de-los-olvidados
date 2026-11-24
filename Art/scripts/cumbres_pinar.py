"""Pinar de Cumbres. Pino de viento en ladera y rebrote de claro con corteza y acículas tridimensionales."""
import json
import math
import random
import sys
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPTS))
from kit_formas import MATERIALS, Vector, elipsoide, piece, termina, tubo
from cumbres_campanarios import lineal

ARTE=SCRIPTS.parent/'CumbresEco'
PALETA={
    'CumPinoCorteza':'#725143','CumPinoCortezaSol':'#997053','CumPinoGrieta':'#4f413c',
    'CumPinoRama':'#72563c','CumPinoMaderaRota':'#bb9371','CumPinoAzul':'#48615a',
    'CumPinoNucleo':'#415c54','CumPinoBajo':'#5f7359','CumPinoVerde':'#82885e',
    'CumPinoOliva':'#a3a064','CumPinoLuz':'#b8ad66','CumPinoYema':'#b4ac62','CumPinoBroteSol':'#c5b969'}
MATERIALS.update({k:tuple(lineal(v[j:j+2]) for j in (1,3,5)) for k,v in PALETA.items()})
UP=Vector((0,1,0))
def tallo(p,pts,radios,mat,lados=6,pasos=2):
    tubo(p,[tuple(v) for v in pts],radios,mat,pasos=pasos,segmentos=lados)


def madera(p,h,adulto):
    rr=.173 if adulto else .108
    # La guía del árbol de ladera dobla sólo arriba; las primeras raíces apoyan en un plano horizontal.
    def eje(t):
        if adulto:return Vector((-.18*t*t+.107*math.sin(t*4.8)*t,t*h,.15*t*math.sin(t*4.2)))
        return Vector((.035*math.sin(3.7*t),h*t,.019*math.sin(t*4.9)))
    anillos=[]
    niveles=(0,.033,.085,.24,.48,.67,.83,.94,1)
    n=11 if adulto else 9
    for i,t in enumerate(niveles):
        r=rr*(1-t*.97)*(1.82 if i==0 else 1.31 if i==1 else 1)
        a=[]
        for j in range(n):
            phi=j*math.tau/n+.033*math.sin(t*9+j);rag=1+.105*math.sin(j*8.1+t*8)
            a.append(eje(t)+Vector((r*rag*math.cos(phi),0,r*rag*math.sin(phi))))
        anillos.append(a)
    v=[tuple(x) for ring in anillos for x in ring];caras=[];mats=[]
    for i in range(len(anillos)-1):
        for j in range(n):
            k=(j+1)%n;caras.append((n*i+j,n*i+k,n*(i+1)+k,n*(i+1)+j))
            mats.append(('CumPinoCorteza','CumPinoRama','CumPinoCorteza','CumPinoCortezaSol','CumPinoCorteza','CumPinoGrieta')[j%6])
    caras+= [list(range(n-1,-1,-1)),list(range((len(anillos)-1)*n,len(anillos)*n))]
    mats+=['CumPinoCorteza','CumPinoMaderaRota']
    f=p.mesh(v,caras,'CumPinoCorteza')
    for face,mat in zip(f,mats):face.material_index=p.slot(mat)
    for j in range(5 if adulto else 4):
        a=j*2.40+.25;d=Vector((math.cos(a),0,math.sin(a)))
        tallo(p,[eje(.105)+d*rr*.53,eje(.038)+d*rr*1.35,d*rr*2.08+UP*.025],[rr*.40,rr*.52,.014],
              'CumPinoCortezaSol' if j%3==0 else 'CumPinoCorteza',5)
    if adulto:
        for i,(t,a,l) in enumerate(((.23,1.1,.58),(.32,3.5,.62),(.42,5.0,.48))):
            base=eje(t);d=Vector((math.cos(a),.34,math.sin(a)));tip=base+d*l+UP*.10
            tallo(p,[base,base+d*l*.65,tip],[.054,.041,.032],'CumPinoRama',6)
            p.frustum(tuple(tip),tuple(d),.031,.030,.017,6,'CumPinoMaderaRota')
    return eje


def punta(p,ancla,d,l,ancho,tono,rng):
    # Fascículo en forma de estuche alargado, con cuatro bordes de grosor y ápice que cae por gravedad.
    lado=d.cross(UP).normalized();base=ancla;medio=ancla+d*l*.55+UP*l*.05
    fin=ancla+d*l-UP*l*rng.uniform(.22,.40);w=ancho*.5
    pts=[base,medio+lado*w,medio+UP*w*.64,medio-lado*w,medio-UP*w*.62,fin]
    cs=[(0,1,2),(0,2,3),(0,3,4),(0,4,1),(1,5,2),(2,5,3),(3,5,4),(4,5,1)]
    p.mesh(list(map(tuple,pts)),cs,tono)


def penacho(p,base,dire,largo,caida,ancho,tono,umbra,sol,rng,filos):
    d=Vector(dire).normalized();lado=d.cross(UP).normalized()
    def sitio(u,w,lev):
        return base+d*(u*largo)+lado*(w*largo)+UP*(largo*(.14*math.sin(math.pi*u)-caida*u*u+lev))
    def casquete(vertices,caras,mats):
        ff=p.mesh([tuple(v) for v in vertices],caras,tono)
        for cara,mat in zip(ff,mats):cara.material_index=p.slot(mat)
    # El cuerpo da sombra a la inserción de las agujas. Tiene nervio superior y vientre, no una tapa plana.
    centro=sitio(.35,0,.122);inf=sitio(.35,0,-.14)
    v=[sitio(.0,0,0),sitio(.26,-ancho*.48,.015),sitio(.66,-ancho*.65,-.02),sitio(.75,0,-.03),sitio(.66,ancho*.65,-.02),sitio(.26,ancho*.48,.015)]
    N=len(v);capas=[];mats=[]
    for i in range(N):
        capas.extend(((i,(i+1)%N,N),((i+1)%N,i,N+1)));mats.extend((tono,umbra))
    casquete(v+[centro,inf],capas,mats)
    dedos=4 if filos else 3
    for j in range(dedos):
        k=j/(dedos-1)*2-1;wave=.012*math.sin(j*1.7)+rng.uniform(-.013,.012)
        inicio=sitio(.33+.028*abs(k),ancho*k*.28,.026+wave)
        fin=sitio(.98-.22*abs(k)+rng.uniform(-.04,.08),ancho*k*.94,-.035+wave)
        anchura=largo*ancho*(.31 if filos else .38)
        f=(fin-inicio).normalized();lat=f.cross(UP).normalized();su=lat.cross(f).normalized()
        v=[inicio]
        # Sección romboidal gruesa en el hombro y redondeada en el ápice del brote.
        for frac,wd,th in ((.49,1,.087),(.89,.47,.034)):
            cen=inicio.lerp(fin,frac)+UP*(.042*(1-frac)*largo)
            v.extend([cen+lat*anchura*wd,cen+su*largo*th,cen-lat*anchura*wd,cen-su*largo*th*.74])
        v.append(fin);cs=[];pig=[]
        for i in range(4):
            ix=(i+1)%4;col=sol if j%3==1 and i<2 else tono if i<2 else umbra
            cs.extend(((0,1+i,1+ix),(1+i,5+i,5+ix,1+ix),(5+i,9,5+ix)));pig.extend((col,col,col))
        casquete(v,cs,pig)
    # Manojo suelto hacia sotavento en parte de los grandes brotes.
    if filos and rng.random()<.48:
        origen=sitio(.53,-ancho*.35,.012)
        punta(p,origen,(d-lado*.46).normalized(),largo*.32,largo*.072,tono,rng)


def construye(nombre,h,adulto):
    p=piece(nombre);rng=random.Random(916 if adulto else 216)
    eje=madera(p,h,adulto)
    # Alturas heterogéneas: la copa mayor guarda aire por encima de los brazos más largos.
    alturas=(.40,.51,.63,.72,.82,.91,.965) if adulto else (.425,.624,.808,.948)
    pp=(6,5,5,5,4,4,3) if adulto else (6,5,4,3)
    for nivel,(t,count) in enumerate(zip(alturas,pp)):
        frac=nivel/(len(alturas)-1);alcance=(1.68 if adulto else .93)*(1-.79*frac**1.16)
        for j in range(count):
            a=(j+.10)*math.tau/count+nivel*2.33+rng.uniform(-.13,.13)
            ang=Vector((math.cos(a),0,math.sin(a)))
            lado=ang.cross(UP).normalized();hacia=ang.copy()
            if adulto:
                hacia=(ang+Vector((.19,.00,.08))).normalized();e=.78+.36*(.5+.5*math.cos(a))
            else:e=rng.uniform(.92,1.04)
            largo=alcance*e*rng.uniform(.92,1.07)*(1-.22*abs(hacia.z))
            base=eje(t+rng.uniform(-.019,.019));dist=largo*(.47 if adulto else .40)
            punta_rama=base+hacia*dist-UP*largo*.055;ax=(hacia+UP*.09).normalized()
            tallo(p,[base,base+hacia*largo*.20+UP*largo*.037,punta_rama],
                  [largo*.037,largo*.023,largo*.015],'CumPinoRama',5,pasos=2 if adulto else 1)
            sombra='CumPinoNucleo' if not adulto else 'CumPinoBajo'
            tono=('CumPinoOliva','CumPinoOliva','CumPinoVerde','CumPinoLuz')[(nivel+j*3)%4]
            sol='CumPinoLuz' if nivel<len(alturas)-2 else 'CumPinoYema'
            # Una roseta principal llena el espacio hasta el tronco. Las ramillas laterales nacen a distinta altura.
            if j%2==0:
                s=1 if (j+nivel)%3 else -1
                origen=base.lerp(punta_rama,.35)+UP*.05
                sdir=(hacia+lado*(s*.82)).normalized()
                penacho(p,origen,sdir,largo*.74,rng.uniform(.22,.34),.57,tono,sombra,sol,rng,False)
            penacho(p,base.lerp(punta_rama,.38),ax,largo*1.02,rng.uniform(.27,.40),.69,tono,sombra,sol,rng,True)
        # El brote interior forma un volumen de acículas bajo el nacimiento de las ramas.
        centro=eje(t)-UP*alcance*.068
        elipsoide(p,tuple(centro),(max(.042,alcance*.38),max(.045,alcance*.33),max(.044,alcance*.29)),
                  'CumPinoNucleo' if not adulto else 'CumPinoBajo',semilla=75+nivel,relieve=.16,subdiv=1,liso=False)
    for j in range(3):
        a=j*math.tau/3+.18
        rama=Vector((math.cos(a),.62,math.sin(a))).normalized()
        punta(p,eje(.939),rama,h*.052,h*.031,'CumPinoYema',rng)
    top=eje(.966)
    elipsoide(p,tuple(eje(.986)),(h*.016,h*.019,h*.011),'CumPinoYema',semilla=18,subdiv=1,liso=False)
    for i in range(4):
        a=i*math.tau/4;d=Vector((math.cos(a),.62,math.sin(a))).normalized()
        punta(p,top,d,h*.048,h*.028,'CumPinoBroteSol' if i%2==0 else 'CumPinoYema',rng)
    tallo(p,[top,eje(1)],[h*.017,.008],'CumPinoYema',5)
    return p


if __name__=='__main__':
    modelos=[construye('Pino_Abanderado',6.75,True),construye('Pino_Joven',2.93,False)]
    (ARTE/'referencia/paletas/Cumbres_Pinar.json').write_text(json.dumps({m:PALETA[m] for m in sorted({k for p in modelos for k in p.mats})},indent=2)+'\n')
    termina('Cumbres · pino de viento y pino de refugio','iso',(.22,.24,.27))
