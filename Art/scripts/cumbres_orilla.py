"""Orilla de las pozas de Cumbres. Piedra lavada y saxífraga de las grietas, con corteza mineral y flor en volumen."""
import json
import math
import random
import sys
from pathlib import Path
import bpy

SCRIPTS=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPTS))
from kit_formas import MATERIALS, Vector, elipsoide, piece, termina, tubo
from cumbres_campanarios import lineal

ARTE=SCRIPTS.parent/'CumbresEco'
PALETA={
    'CumOrillaCara':'#77707c','CumOrillaLado':'#686774','CumOrillaContorno':'#585764',
    'CumOrillaCima':'#998999','CumOrillaCanto':'#aa98a7','CumOrillaMica':'#b3a1a2',
    'CumOrillaMojada':'#51545b','CumOrillaHumedad':'#58616a','CumOrillaCal':'#a4978d','CumOrillaGrieta':'#585362',
    'CumOrillaMusgo':'#737454','CumOrillaLiquen':'#948b61','CumOrillaHoja':'#68704d','CumOrillaNervio':'#889058',
    'CumOrillaCarne':'#8e9165','CumOrillaPedunculo':'#797a4d','CumOrillaCorazon':'#cc843f','CumOrillaPolen':'#f1b461',
    'CumOrillaCaliz':'#a87c65','CumOrillaYema':'#d09a82','CumOrillaPetalo':'#faf2de','CumOrillaMarfil':'#fff8e9',
    'CumOrillaPerla':'#e7d9cd','CumOrillaReves':'#d0aaa3'}
MATERIALS.update({n:tuple(lineal(v[j:j+2]) for j in (1,3,5)) for n,v in PALETA.items()})
UP=Vector((0,1,0))

def pinta(p,verts,faces,tones):
    ff=p.mesh([tuple(v) for v in verts],faces,tones[0])
    for f,m in zip(ff,tones):f.material_index=p.slot(m)

def mancha(p,tri,uvs,mat,centro):
    a,b,c=tri
    normal=(b-a).cross(c-a).normalized()
    if normal.dot((a+b+c)/3-centro)<0:normal.negate()
    verts=[a+(b-a)*u+(c-a)*v+normal*.0018 for u,v in uvs]
    if (verts[1]-verts[0]).cross(verts[2]-verts[0]).dot(normal)<0:verts.reverse()
    p.mesh([tuple(k) for k in verts],[tuple(range(len(verts)))],mat,recalc=False)

def piedra():
    p=piece('Piedra_De_Poza')
    # La pequeña entrada en el canto frontal divide una cara recorrida por una diaclasa. El talón no es plano.
    cont=[(-.90,-.29),(-.64,-.58),(-.30,-.69),(-.018,-.704),(.035,-.664),(.109,-.702),
          (.49,-.655),(.78,-.46),(.95,-.11),(.91,.32),(.62,.59),(.17,.71),
          (-.37,.68),(-.74,.49),(-.96,.18)]
    az=[(0,.72),(.116,.914),(.270,1),(.52,.977),(.82,.847),(.935,.726),(.983,.62)]
    n=len(cont);vs=[];corazon=Vector((0,.67,0));faces=[];mats=[];paneles=[]
    for k,(t,factor) in enumerate(az):
        for i,(x,z) in enumerate(cont):
            dent=(.018,.027,.051,.069,.071,.028,.003)[k] if i==4 else 0
            xx=x*factor + .210*t - .097 + .032*math.sin(i*1.7+k*.79)
            if i in (2,3,4,5):xx+=((-.170,-.134,-.079,-.029,.018,.047,.024)[k])
            zz=z*factor + .075*t + dent+.027*math.cos(i*.92+k*.80)*math.sin(t*math.pi)
            # Franja húmeda casi horizontal en ambos flancos. El plano seco superior inclina hacia el suroeste.
            y=(1.42+.164*x+.105*z)*t+(.033 if k not in (1,2,6) else .008)*math.sin(i*1.8+k*.74)*(0 if k==0 else 1)
            vs.append(Vector((xx,y,zz)))
    alto=len(vs);vs.append(Vector((.244,1.506,.14)))
    for k in range(len(az)-1):
        for i in range(n):
            j=(i+1)%n;a=k*n+i;b=k*n+j;c=b+n;d=a+n
            if k==0:tono='CumOrillaMojada'
            elif k==1:tono='CumOrillaHumedad' if i%5 in (0,1) else 'CumOrillaMojada'
            elif k==2:tono='CumOrillaLado' if i not in (2,4,5,13) else 'CumOrillaContorno'
            elif k==3:tono='CumOrillaCara' if i not in (1,3,4,5,12) else 'CumOrillaLado'
            elif k==4:tono='CumOrillaCara' if i in (1,2,5,6,7,11) else 'CumOrillaLado'
            else:tono='CumOrillaCima' if i%4 else 'CumOrillaCara'
            if i==3 and k in (2,3):tono='CumOrillaGrieta'
            if i==4 and k==3:tono='CumOrillaCara'
            for f in ((a,b,d),(b,c,d)):
                faces.append(f);mats.append(tono);paneles.append((f,k,i))
                if k==4 and i==3:mats[-1]='CumOrillaCara'
                if k in (2,3) and i in (1,2,5,6,7,8,9,12):mats[-1]=('CumOrillaCara' if i in (2,6,7) else 'CumOrillaLado')
                if k==4 and i in (0,6,8,9,11):mats[-1]='CumOrillaCara'
    for i in range(n):
        face=((len(az)-1)*n+i,(len(az)-1)*n+(i+1)%n,alto)
        faces.append(face);mats.append('CumOrillaCima' if i%5 in (1,2,3,4) else 'CumOrillaCanto');paneles.append((face,6,i))
    faces.append(tuple(range(n-1,-1,-1)));mats.append('CumOrillaMojada')
    pinta(p,vs,faces,mats);rng=random.Random(487)
    for f,k,i in paneles:
        tri=[vs[a] for a in f]
        # La marca de cal se concentra en ensenadas bañadas, por manchones irregulares y discontinuos.
        if k==1 and i in (0,1,2,5,6,7,9,11,12):
            for _ in range(2):
                u=rng.uniform(.06,.44);v=rng.uniform(.06,.34)
                mancha(p,tri,[(u,v),(u+.15,v+.025),(u+.24,v+.01),(u+.17,v+.096),(u+.06,v+.08)],'CumOrillaCal',corazon)
        if k==4 and i in (4,5,6,7,10,11,12):
            mancha(p,tri,[(.04,.25),(.245,.18),(.56,.23),(.49,.39),(.28,.49),(.165,.43)],'CumOrillaLiquen' if i in (5,6,11) else 'CumOrillaMusgo',corazon)
        if i in (2,3,4,10) and k in (1,2):
            verts=[(.11,.11),(.26,.075),(.37,.22),(.34,.40),(.265,.52),(.20,.39),(.14,.42)]
            mancha(p,tri,verts,'CumOrillaMusgo',corazon)
        if k>=5:
            for _ in range(2):
                u=rng.uniform(.07,.42);v=rng.uniform(.06,.39);l=rng.uniform(.035,.14)
                mancha(p,tri,[(u,v),(u+l,v+.03),(u+.19*l,v+.077)],'CumOrillaMica',corazon)
    return p

def hoja(p,base,d,ancho,largo,h,oscura):
    mid=base+d*largo*.55+UP*h*.76;tip=base+d*largo+UP*h
    side=d.cross(UP).normalized();q=ancho
    verts=[base,mid-side*q*.49,tip-side*q*.245,tip,tip+side*q*.239,mid+side*q*.5,
           mid+UP*.023,mid-UP*.028]
    ids=[];mats=[]
    for i in range(6):
        j=(i+1)%6;ids.extend(((i,j,6),(i,7,j)))
        mats.extend(('CumOrillaHoja' if oscura or i>2 else 'CumOrillaNervio','CumOrillaHoja'))
    pinta(p,verts,ids,mats)

def roseta(p,base,r,ang,rng):
    for piso,n in [(0,8),(1,6),(2,4)]:
        for j in range(n):
            a=j*math.tau/n+ang+piso*1.62;d=Vector((math.cos(a),0,math.sin(a)))
            l=r*(1-.31*piso)*rng.uniform(.88,1.02)
            hoja(p,base+UP*.032*piso,d,.42*l,l,.036+.055*piso+.026*rng.random(),piso==0 and j%3==0)

def petalo(p,base,radial,normal,r,tono):
    side=radial.cross(normal).normalized();perfil=[(0,-.065),(.36,-.24),(.75,-.34),(.935,-.33),(1.015,-.132),(.998,.043),(.946,.296),(.73,.34),(.36,.255),(0,.06)]
    verts=[base+radial*r*s+side*r*w+normal*r*(.030+.245*s*s+.062*abs(w)+.023*math.sin(w*8)) for s,w in perfil]
    umb=base+radial*r*.58;verts.extend((umb+normal*r*.128,umb-normal*r*.075))
    f=[];col=[]
    for i in range(len(perfil)):
        j=(i+1)%len(perfil);f.extend(((i,j,len(perfil)),(j,i,len(perfil)+1)));col.extend((tono,'CumOrillaReves' if i%3!=1 else 'CumOrillaPerla'))
    pinta(p,verts,f,col)

def corola(p,centro,normal,radio,ang,rng):
    normal.normalize();der=normal.cross(UP)
    if der.length<.1:der=normal.cross(Vector((1,0,0)))
    der.normalize();vertical=der.cross(normal).normalized()
    elipsoide(p,tuple(centro-normal*.017),(.044,.041,.041),'CumOrillaCaliz',subdiv=1,liso=False)
    for j in range(5):
        a=ang+j*math.tau/5;rd=der*math.cos(a)+vertical*math.sin(a)
        petalo(p,centro,rd,normal,radio*rng.uniform(.92,1.01),['CumOrillaPetalo','CumOrillaMarfil','CumOrillaPetalo','CumOrillaPerla','CumOrillaMarfil'][j])
        eje=centro+rd*radio*.18+normal*radio*.135
        elipsoide(p,tuple(eje),(.016,.018,.014),'CumOrillaPolen',subdiv=1,liso=False)
    elipsoide(p,tuple(centro+normal*radio*.143),(radio*.27,radio*.19,radio*.237),'CumOrillaCorazon',subdiv=1,liso=False)

def tallo(p,pts,rs):
    tubo(p,[tuple(x) for x in pts],rs,'CumOrillaPedunculo',pasos=3,segmentos=5)

def saxifraga():
    p=piece('Saxifraga_Blanca');rng=random.Random(1358)
    bases=[Vector((-.31,.01,.045)),Vector((.022,.01,-.036)),Vector((.42,.012,.044))]
    for j,b in enumerate(bases):roseta(p,b,.197 if j!=1 else .26,.49*j,rng)
    defs=[(1,(-.075,.676,.074),(.03,.66,-.84),.212,.25),(0,(-.47,.42,-.085),(-.43,.58,-.83),.176,.54),
          (1,(.05,.458,-.20),(-.18,.45,-.89),.159,.06),(2,(.493,.401,.021),(.41,.57,-.81),.179,.85),
          (2,(.276,.59,.22),(.42,.75,-.62),.127,.43)]
    for idx,(bi,coord,n,r,a) in enumerate(defs):
        b=bases[bi];c=Vector(coord);normal=Vector(n).normalized()
        medio=b.lerp(c,.51)+UP*.045+Vector((-.045 if idx%2 else .022,0,.032))
        tallo(p,[b,medio,c-normal*.037,c],[.022,.017,.012,.014])
        e=Vector((.06 if idx%2 else -.065,.075,.034));hdir=Vector((e.x,0,e.z)).normalized()
        hoja(p,medio,hdir,.037,.099,.086,True)
        corola(p,c,normal,r,a,rng)
    for b,d in [(bases[0],(-.16,.33,.18)),(bases[1],(.13,.44,.16))]:
        c=b+Vector(d);tallo(p,[b,b.lerp(c,.60)+UP*.04,c],[.012,.009,.007])
        elipsoide(p,tuple(c),(.035,.048,.031),'CumOrillaYema',subdiv=1,semilla=8,liso=False)
    return p

def superficies(dummy):
    for n in PALETA:
        mat=bpy.data.materials.get(n)
        if not mat or not mat.use_nodes:continue
        r={'CumOrillaMojada':.26,'CumOrillaHumedad':.39,'CumOrillaCal':.87,'CumOrillaGrieta':.62,
           'CumOrillaMica':.56,'CumOrillaHoja':.62,'CumOrillaNervio':.60}.get(n,.77)
        mat.roughness=r;mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=r

if __name__=='__main__':
    modelos=[piedra(),saxifraga()]
    (ARTE/'referencia/paletas/Cumbres_Orilla.json').write_text(json.dumps({n:PALETA[n] for n in sorted({m for p in modelos for m in p.mats})},indent=2)+'\n')
    bpy.app.handlers.save_pre.append(superficies)
    try:termina('Cumbres · granito lavado y flor de la grieta','iso',(.235,.247,.264))
    finally:bpy.app.handlers.save_pre.remove(superficies)
