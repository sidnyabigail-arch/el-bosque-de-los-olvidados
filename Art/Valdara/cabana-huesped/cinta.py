"""El lazo violeta que el gato aprieta al amanecer. Los dos bordes siguen el giro de la tela."""
from pathlib import Path
import bpy, math, sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/'scripts'))
import kit_base as k
from math import sin,cos,pi
k.MATERIALS.update({'SedaCiruela':(.27,.097,.39),'BordeDeLavanda':(.53,.29,.62),'NudoVioleta':(.32,.14,.44)})
p=k.piece('Lazo de Pip')

def band(path,widths,axes):
    rails=[]
    for (x,y,z),w,(a,b,c) in zip(path,widths,axes):
        rails.append([(x+a*w*v,y+b*w*v,z+c*w*v+.004*(1-v*v)) for v in (-1,-.76,0,.76,1)])
    for i in range(1,len(rails)):
        for j in range(4):
            corners=[rails[i-1][j],rails[i-1][j+1],rails[i][j+1],rails[i][j]]
            top=[(x,y,z+.0008) for x,y,z in corners]
            low=[(x,y,z-.0008) for x,y,z in corners]
            p.mesh(top+low,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(3,2,6,7)],'BordeDeLavanda' if j%3==0 else 'SedaCiruela')
for side in (-1,1):
    path=[];axes=[];width=[]
    for i in range(21):
        t=i/20;a=t*2*pi
        path.append((side*(.008+.037*(1-cos(a))), .015*sin(a)+.020*(1-cos(a))*.5, .019*sin(a)-.004))
        width.append(.008+.004*sin(pi*t))
        axes.append((0,.73,.68))
    band(path,width,axes)
    path=[];axes=[];width=[]
    for i in range(17):
        t=i/16
        path.append((side*(.008+.021*sin(t*pi*.78)+.011*t),-.005-t*(.129 if side>0 else .112),.006+.014*sin(t*4.9+side)))
        axes.append((cos(t*1.20+side*.2),.20*t,sin(t*1.20+side*.2)))
        width.append(.009+.006*t)
    band(path,width,axes)
p.blob((0,.006,.013),.017,'NudoVioleta',scale=(1,.81,.77),subdivisions=2)
bpy.context.preferences.filepaths.save_version=0
k.export(str(root/'CintaDePip_v1.blend'),str(root/'CintaDePip.fbx'),collection_name='Cinta preservada')
