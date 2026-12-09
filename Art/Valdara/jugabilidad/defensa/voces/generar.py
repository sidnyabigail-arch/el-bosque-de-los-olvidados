"""Motivos sin palabras de los emisores de C09.05 y de los dos vecinos en C10.02."""
import math
from pathlib import Path
import struct
import wave

out=Path(__file__).resolve().parent
rate=24000
voices={
    "OrdenDiurna":([(176,.22),(165,.20),(137,.31)],.15,True),
    "PreguntaMaestra":([(365,.11),(422,.14),(365,.19)],.043,False),
    "RecuerdaMaestra":([(365,.12),(425,.12),(481,.19)],.043,False),
    "RespondeAprendiz":([(641,.085),(738,.095),(670,.13)],.026,False),
    "PasoAprendiz":([(641,.10),(738,.12)],.026,False),
    "PasoMaestra":([(365,.11),(422,.15)],.043,False)}
for name,(notes,breath,echo) in voices.items():
    samples=[]
    for i,(hz,duration) in enumerate(notes):
        for n in range(int(rate*duration)):
            t=n/rate
            env=min(1,t/.018,max(0,(duration-t)/.045))
            phase=2*math.pi*hz*t+.028*math.sin(t*2*math.pi*5.4)
            samples.append(.38*env*(math.sin(phase)+.23*math.sin(phase*2)+.09*math.sin(3*phase)))
        samples.extend([0]*int(rate*breath))
    if echo:
        delay=int(.115*rate);dry=samples[:];samples.extend([0]*(2*delay))
        for j,x in enumerate(dry):
            samples[j+delay]+=.29*x;samples[j+2*delay]+=.11*x
    with wave.open(str(out/(name+".wav")),"wb") as wav:
        wav.setparams((1,2,rate,0,"NONE","not compressed"))
        wav.writeframes(b"".join(struct.pack("<h",round(max(-1,min(1,x))*32767)) for x in samples))
