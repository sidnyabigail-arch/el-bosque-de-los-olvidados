"""Cumbres del Eco · cornisa de granito, piedra rodada y plantas de los taludes.
Cada roca y cada planta es un objeto editable, con su origen en el apoyo declarado en el plano.
"""
import json
import math
import random
import sys
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPTS))
from kit_formas import MATERIALS, Vector, brizna, elipsoide, piece, termina, tubo
from cumbres_campanarios import lineal

ARTE=SCRIPTS.parent/'CumbresEco'
PALETA={
    'CumCornGranito':'#787686','CumCornUmbria':'#625e75','CumCornPizarra':'#828298','CumCornPanza':'#898599',
    'CumCornCresta':'#b6aab5','CumCornTesta':'#aba0b3','CumCornCapilar':'#675e70','CumCornVeta':'#b79e91',
    'CumCornCuarzo':'#d1b3a1','CumCornCostra':'#8e945e','CumCornCalma':'#796d39','CumCornOliva':'#9d9444',
    'CumCornBrotes':'#c5b74e','CumCornPunta':'#e2c75b','CumCornHierba':'#737e3b','CumCornTallo':'#75683a',
    'CumCornAulaga':'#e8ad44','CumCornGenista':'#f6c45c','CumCornYema':'#e9a536','CumCornAla':'#f3b950'}
MATERIALS.update({n:tuple(lineal(v[j:j+2]) for j in (1,3,5)) for n,v in PALETA.items()})
UP=Vector((0,1,0))


def tesela(p,a,b,c,ton,lejos):
    """Marca pegada al plano real de una faceta. Su normal se comprueba respecto al centro de la roca."""
    a,b,c=map(Vector,(a,b,c))
    if (b-a).cross(c-a).dot((a+b+c)/3-lejos)<0:b,c=c,b
    p.mesh([tuple(a),tuple(b),tuple(c)],[(0,1,2)],ton,recalc=False)


def peso(tri,u,v):return tri[0]+(tri[1]-tri[0])*u+(tri[2]-tri[0])*v


def pinta_roca(p,tri,rng,luz,superior,rodado):
    a,b,c=tri;n=(b-a).cross(c-a).normalized()
    if n.dot((a+b+c)/3-luz)<0:n=-n
    tri=[v+n*.003 for v in tri]
    if superior and rng.random()<.55:
        # Falla oscura y un borde de cuarzo que se pierde antes del final.
        u,v=rng.uniform(.10,.21),rng.uniform(.21,.29)
        coords=[(.00,.00),(.190,.021),(.220,-.067),(.53,-.03)]
        for (u0,v0),(u1,v1) in zip(coords,coords[1:]):
            x=peso(tri,u+u0,v+v0);y=peso(tri,u+u1,v+v1)
            z=peso(tri,u+u0+.020,v+v0+.018)
            tesela(p,x,y,z,'CumCornCapilar',luz)
            if rng.random()<.54:tesela(p,z,y,peso(tri,u+u1+.012,v+v1+.012),'CumCornVeta',luz)
    # La veta fría ocupa una fracción apreciable de la faceta; las fibras finas entran dentro del mismo plano.
    if not superior and rng.random()<.61:
        u,v=rng.uniform(.04,.12),rng.uniform(.04,.12)
        tint=rng.choice(('CumCornPizarra','CumCornPanza','CumCornCapilar','CumCornVeta'))
        zz=[peso(tri,u+.04,v),peso(tri,u+.32,v+.08),peso(tri,u+.14,v+.24),peso(tri,u+.07,v+.37)]
        for j in (1,2):tesela(p,zz[0],zz[j],zz[j+1],tint,luz)
    cuantos=(5 if rodado else 9) if superior else 3
    for j in range(cuantos):
        u=rng.uniform(.09,.62);v=rng.uniform(.055,.82-u);t=rng.uniform(.023,.093)
        mat=rng.choice(('CumCornCuarzo','CumCornVeta','CumCornTesta','CumCornCostra') if superior else ('CumCornPanza','CumCornCapilar','CumCornVeta'))
        ang=rng.uniform(.3,1.3)
        tesela(p,peso(tri,u-.02,v),peso(tri,u+t,v+.01),peso(tri,u+.006,v+t*ang),mat,luz)


def peñasco(n,w,h,d,rodado):
    p=piece(n);rng=random.Random(303 if rodado else 155)
    # Frente irregular con un quiebro diagonal a la izquierda y plano externo alto en la derecha.
    contorno=[(-.91,-.53),(-.48,-.95),(.02,-1.00),(.45,-.87),(.91,-.48),
              (.99,.13),(.74,.72),(.21,1.00),(-.42,.91),(-.91,.55),(-1.00,-.02)]
    pisos=[(.018,.73),(.20,.99),(.51,1.0),(.78,.85),(.90,.70)] if rodado else [(.012,.88),(.18,.99),(.53,.94),(.76,.80),(.91,.72)]
    anillos=[]
    for j,(y,amp) in enumerate(pisos):
        row=[]
        for i,(u,v) in enumerate(contorno):
            alt=(.055*u+.025*v+math.sin(i*1.8+j*.56)*(.033 if j==3 else .016))
            xx=(u*amp + (.15 if not rodado else .035)*(y-.40)+.022*math.cos(j+i*1.1))*w*.5
            zz=(v*amp+.055*(1-y)+.024*math.sin(i+j*.63))*d*.5
            row.append(Vector((xx,max(0,(y+alt*(.15 if j==0 else 1))*h),zz)))
        anillos.append(row)
    apex=Vector((w*.11,h*(.994 if not rodado else .979),d*.08))
    # La losa se ve desde el reverso y desde abajo. Los triángulos tallados comparten anillos.
    vet=[v for row in anillos for v in row]+[apex];nn=len(contorno);ids=[];colors=[];terreno=[]
    color_lado=('CumCornGranito','CumCornUmbria','CumCornPizarra','CumCornPanza')
    for piso in range(len(pisos)-1):
        for i in range(nn):
            j=(i+1)%nn;aa=piso*nn+i;bb=piso*nn+j;cc=bb+nn;dd=aa+nn
            diag=[(aa,bb,cc),(aa,cc,dd)] if (piso+i*3)%3 else [(aa,bb,dd),(bb,cc,dd)]
            for k,fi in enumerate(diag):
                ids.append(fi)
                if piso>=3:mat='CumCornCresta' if (i%4) else 'CumCornTesta'
                else:mat=color_lado[(i//2+piso//3)%4]
                colors.append(mat);terreno.append((fi,piso>=3))
    for i in range(nn):
        inds=((len(pisos)-1)*nn+i,(len(pisos)-1)*nn+(i+1)%nn,len(vet)-1)
        ids.append(inds);colors.append('CumCornCresta' if i<7 else 'CumCornTesta');terreno.append((inds,True))
    ids.append(list(range(nn-1,-1,-1)));colors.append('CumCornUmbria')
    caras=p.mesh([tuple(x) for x in vet],ids,'CumCornGranito')
    for face,col in zip(caras,colors):face.material_index=p.slot(col)
    center=Vector((0,h*.47,0))
    for fi,top in terreno:
        tri=[vet[i] for i in fi]
        if top or rng.random()<.78:pinta_roca(p,tri,rng,center,top,rodado)
    # En el bloque bajo la costra es una presencia localizada sobre la testa.
    if rodado:
        t=[vet[(len(pisos)-1)*nn+i] for i in (1,2)]+[apex]
        for i in range(15):
            u=rng.uniform(.05,.39);v=rng.uniform(.26,.89-u);sz=rng.uniform(.12,.24)
            vals=[peso(t,u,v)+UP*.009,peso(t,u+sz,v-.025)+UP*.005,peso(t,u+sz*.48,v+sz*.64)+UP*.006]
            tesela(p,*vals,rng.choice(('CumCornCostra','CumCornCalma','CumCornOliva')),center)
    return p


def trozo_poligono(pol,ancla,rival):
    """Celda de fractura 2D. Se recortan los bordes por la bisectriz de dos inclusiones."""
    a,b=Vector(ancla),Vector(rival);mitad=(a+b)/2;n=b-a
    fin=[]
    for x,y in zip(pol,pol[1:]+pol[:1]):
        dx=(x-mitad).dot(n);dy=(y-mitad).dot(n)
        if dx<=0:fin.append(x)
        if (dx<0)!=(dy<0):fin.append(x.lerp(y,dx/(dx-dy)))
    return fin


def cornisa_labrada():
    p=piece('Cornisa_De_Granito');rng=random.Random(7718)
    per=[(-1.66,-.57),(-1.33,-.99),(-.82,-1.13),(-.13,-1.14),(.62,-1.04),(1.24,-.77),
         (1.62,-.33),(1.69,.36),(1.31,.91),(.77,1.10),(-.28,1.15),(-1.15,.86),(-1.63,.33)]
    borde=[Vector(t) for t in per]
    semillas=[(-1.14,-.48),(-.19,-.56),(.75,-.61),(1.10,.32),(.12,.44),(-.91,.31)]
    centro=Vector((0,1.1,0))
    for i,s in enumerate(semillas):
        pol=borde
        for t in semillas:
            if t!=s:pol=trozo_poligono(pol,s,t)
        sx,sz=s; alto=[1.59,1.93,1.95,2.20,2.14,1.72][i]
        verts=[];gr=[(.00,.98,0.),(.35,1.005,.005),(.72,.875,.019),(.91,.833,.025),(1,.755,.042)]
        def par(x,z,piso):
            # Una grieta entre placas exteriores, mucho más fina que el ancho de cada bloque.
            y,contorno,ret=gr[piso];xx=x+(.26+.08*x)*y;zz=z-.090*y
            v=Vector((xx*contorno,zz*contorno));eq=Vector((sx,sz))
            v=v.lerp(eq,ret if piso>=2 else .003)
            yy=y*(alto+.174*(x-sx)+.091*(z-sz))+.021*math.sin(i*2.28+x*3.7+z)*y
            return Vector((v.x,max(.0,yy),v.y))
        n=len(pol);caras=[];col=[];teselas=[]
        for k in range(len(gr)):
            for x,z in pol:verts.append(par(x,z,k))
        cima=sum(verts[-n:],Vector())/n;cima+=Vector((.024,.044,-.02));verts.append(cima)
        for k in range(4):
            for j in range(n):
                a=k*n+j;b=k*n+(j+1)%n;c=b+n;d=a+n
                mat=('CumCornGranito','CumCornPanza','CumCornPizarra','CumCornPanza','CumCornGranito')[(i+j)%5] if k<3 else 'CumCornTesta'
                if (pol[j].y+pol[(j+1)%n].y)>1.3 and k<3:mat='CumCornUmbria'
                for aa in ((a,b,c),(a,c,d)):
                    caras.append(aa);col.append(mat);teselas.append((aa,k>=3))
        for j in range(n):
            aa=(4*n+j,4*n+(j+1)%n,len(verts)-1)
            caras.append(aa);col.append('CumCornCresta' if i in (0,2,4) else 'CumCornTesta');teselas.append((aa,True))
        caras.append(list(range(n-1,-1,-1)));col.append('CumCornUmbria')
        bm=p.mesh([tuple(v) for v in verts],caras,'CumCornGranito')
        for f,m in zip(bm,col):f.material_index=p.slot(m)
        for face,top in teselas:
            if top or rng.random()<.52:pinta_roca(p,[verts[q] for q in face],rng,centro,top,False)
    return p


def folio(p,c,direccion,ancho,mat):
    d=Vector(direccion);side=d.cross(UP)
    if side.length<.0001:side=Vector((1,0,0))
    side.normalize();c=Vector(c);k=c+d*.52
    v=[c,k+side*ancho*.53,k+UP*.027,c+d,k-side*ancho*.51]
    # Una delgada quilla en el envés garantiza lectura desde el reverso con el material de URP.
    v.append(k-UP*.014);p.mesh([tuple(q) for q in v],[(0,1,2),(1,3,2),(3,4,2),(4,0,2),(0,5,1),(1,5,3),(3,5,4),(4,5,0)],mat)


def flor(p,c,r,dire,rng):
    # Corola papilionácea de tres masas. El estandarte superior es algo más ancho que las alas.
    c=Vector(c);f=Vector(dire).normalized();side=f.cross(UP).normalized();up=side.cross(f).normalized()
    for s,ancho,alto in ((0,.76,.90),(-1,.54,.61),(1,.53,.60)):
        out=up if not s else (up*.16+side*s+f*.18).normalized();across=f.cross(out).normalized()
        m=c+out*r*.52;fin=c+out*r*alto
        vert=[c,m+across*r*ancho*.52,fin+across*r*.17+f*r*.09,fin-across*r*.17+f*r*.09,m-across*r*ancho*.5,m+f*.023]
        p.mesh([tuple(q) for q in vert],[(0,1,5),(1,2,5),(2,3,5),(3,4,5),(4,0,5),(4,3,2,1,0)],rng.choice(('CumCornGenista','CumCornAla','CumCornAulaga')))
    elipsoide(p,tuple(c),(.030,.028,.027),'CumCornYema',subdiv=1)


def aulaga():
    p=piece('Aulaga_Florida');rng=random.Random(128);luz=Vector((0,.3,0))
    for j in range(8):
        a=math.tau*j/8+.32;dist=(.25+.60*(j%3)/2)
        end=Vector((math.cos(a)*1.29*dist,1.20-.33*dist+(.18 if j==3 else 0),math.sin(a)*.45*dist))
        base=Vector((end.x*.19,0,end.z*.21));middle=base*.32+end*.68+Vector((-.04,0,.04))
        tubo(p,list(map(tuple,[base,middle,end])),[.035,.022,.012],'CumCornTallo',pasos=2,segmentos=5)
        for k in range(3):
            t=.32+.22*k;c=base.lerp(end,t);az=a+k*2.51
            tip=c+Vector((math.cos(az)*(.17+.095*k),.155+.085*k,math.sin(az)*(.11+.048*k)))
            tubo(p,[tuple(c),tuple(tip)],[.017,.008],'CumCornTallo',pasos=1,segmentos=4)
            for z in (-1,1):
                dir=Vector((math.cos(az+z*.76)*.24,.17+.036*k,math.sin(az+z*.76)*.11))
                folio(p,c+Vector((0,.025,0)),dir,.059,'CumCornOliva' if k else 'CumCornHierba')
            if k>0:
                for side in (-1,1):
                    offset=Vector((math.cos(az+side)*.060,side*.02,math.sin(az+side)*.053))
                    flor(p,tip+offset,.182+(j%3)*.011,(math.cos(az),.25,math.sin(az)),rng)
        flor(p,end,.203,(math.cos(a),.27,math.sin(a)),rng)
        # Dos brácteas tiernas hacen la transición del tallo leñoso al racimo de inflorescencias.
        for lado in ((-1,1) if j not in (0,2,3,6) else (1,)):
            br=Vector((math.cos(a+lado)*.19,.16,math.sin(a+lado)*.11))
            folio(p,middle+Vector((0,.07,0)),br,.08,'CumCornAla' if j%3 else 'CumCornBrotes')
    return p


def cesped():
    p=piece('Cesped_De_Altura');rng=random.Random(946)
    for j in range(16):
        a=j*2.4+.53;dist=.09*math.sqrt((j+.4)/16)
        x=math.cos(a)*dist;z=math.sin(a)*dist*.64
        ancho=.030+rng.uniform(.006,.02);reach=.17+.185*(j%5)/4
        ht=.225+.215*(1-dist/.105)+.075*(j%4)/3
        if j==2:ht=.455
        normal=Vector((math.cos(a),.01,math.sin(a)*.63)).normalized();lateral=normal.cross(UP).normalized()
        base=Vector((x,0,z));verts=[];caras=[]
        for k in range(5):
            t=k/4;cent=base+Vector((normal.x*reach,.0,normal.z*reach*.73))*(t**1.52)+UP*(ht*(1.18*t-.18*t*t));wide=ancho*(1-.70*t)
            if k==4:wide*=.55
            verts.extend((cent-lateral*wide*.5,cent+normal*(.010*(1-t)),cent+lateral*wide*.5,cent-normal*(.008*(1-t))))
        for k in range(4):
            for i in range(4):caras.append((k*4+i,k*4+(i+1)%4,(k+1)*4+(i+1)%4,(k+1)*4+i))
        caras.extend(((0,1,2,3),(16,17,18,19)))
        p.mesh([tuple(q) for q in verts],caras,('CumCornHierba','CumCornOliva','CumCornBrotes','CumCornPunta')[(j+(j%3==0))%4])
    return p


def cortina():
    p=piece('Cortina_De_Liquen');rng=random.Random(543)
    # Almohadillas parcialmente apoyadas sobre la coronación; las guías sólo caen por la fachada.
    for j in range(7):
        x=(j-3)*.196
        elipsoide(p,(x,-.033,.045+rng.uniform(-.06,.04)),(.17,.052,.164),'CumCornOliva' if j%3 else 'CumCornCalma',semilla=67+j,relieve=.07,subdiv=1)
    for i,(x,largo) in enumerate([(-.61,.26),(-.47,.42),(-.26,.77),(-.21,.41),(-.13,1.74),(.02,1.02),(.24,.52),(.43,.64),(.56,.33)]):
        curva=[]
        for k in range(7):
            t=k/6
            curva.append(Vector((x+.138*math.sin(i+.94*k)*t+.105*math.sin(3*t),-.025-largo*t,-.035-(.09+.085*math.sin(i*.8))*math.sin(min(t*3,1)*math.pi/2)+.04*math.sin(k*.8))))
        tubo(p,[tuple(q) for q in curva],[.035,.026,.022,.020,.015,.011,.005],'CumCornCalma',pasos=2,segmentos=4)
        n=max(3,round(largo*8.5))
        for k in range(n):
            t=(k+.19+.39*rng.random())/n;v=t*6;j=min(int(v),5);punto=curva[j].lerp(curva[j+1],v-j)
            for s in (-1,1):
                ly=rng.uniform(.062,.13)*(1-.60*t);lx=s*rng.uniform(.077,.147)*(1-.62*t)
                folio(p,punto,Vector((lx,-ly,-.037-rng.uniform(-.024,.025))),.09+.055*(1-t),
                     ('CumCornOliva','CumCornBrotes','CumCornCalma','CumCornOliva','CumCornPunta')[(i+2*k+(s>0))%5])
    return p


def construir():
    modelos=[cornisa_labrada(),peñasco('Bloque_Rodado',1.49,.88,1.17,True),aulaga(),cesped(),cortina()]
    pal={m:PALETA[m] for m in sorted({m for p in modelos for m in p.mats})}
    (ARTE/'referencia/paletas/Cumbres_Cornisas.json').write_text(json.dumps(pal,indent=2)+'\n')


if __name__=='__main__':
    construir();termina('Cumbres · cornisa y sotobosque de altura','iso',(.23,.24,.29))
