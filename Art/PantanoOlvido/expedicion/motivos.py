"""Motivos vocales originales: oscilación de glotis y tres formantes. Los subtítulos dan las palabras."""
import math,struct,wave,sys
from pathlib import Path
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'audio'
root.mkdir(parents=True,exist_ok=True)
voices={'Timo':(129,[1,1.27,1.08],[.18,.12,.23],[580,940,2200]),'Mora':(169,[1.14,.98,1.17,.91],[.13,.19,.11,.20],[620,1560,2520]),'Eira':(185,[1,.95,1.21,1.04],[.155,.11,.19,.22],[540,1280,2440])}
rate=22050
for name,(pitch,notes,lengths,formants) in voices.items():
    result=[]
    for n,(note,length) in enumerate(zip(notes,lengths)):
        phase=0
        for i in range(round(length*rate)):
            t=i/rate; pct=t/length; f0=pitch*note*(1+.035*math.sin(math.pi*pct)-.08*pct)
            phase+=2*math.pi*f0/rate
            env=min(1,t/.019,(length-t)/.045)
            value=0
            for h in range(1,27):
                hz=f0*h
                weight=.08*(h**-.95)
                for k,fc in enumerate(formants):
                    weight+=(.19-.046*k)*math.exp(-.5*((hz-fc*(1+.09*math.sin(math.pi*(pct+n*.42))))/(95+40*k))**2)/(1+h*.056)
                value+=weight*math.sin(h*phase)
            result.append(max(-32760,min(32760,round(value*env*18100))))
        result.extend([0]*int(rate*.055))
    with wave.open(str(root/(name+'Pantano.wav')),'wb') as out:
        out.setparams((1,2,rate,0,'NONE','not compressed'));out.writeframes(struct.pack('<%dh'%len(result),*result))
