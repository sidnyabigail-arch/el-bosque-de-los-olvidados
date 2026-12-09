"""Motivo vocal de quien atiende el cuarto contiguo. Las palabras se leen en sus subtítulos."""
from math import exp, pi, sin
from pathlib import Path
import struct, sys, wave
rate = 22050
samples = []
for base, duration in [(146, .16), (154, .13), (137, .21)]:
    phase = 0
    for i in range(round(rate*duration)):
        t = i/rate
        pitch = base * (1 + .046*sin(pi*t/duration) - .03*t/duration)
        phase += 2*pi*pitch/rate
        voice = 0
        for h in range(1, 24):
            amplitude = .06 / h
            for center, width, gain in [(525,92,.18),(1410,154,.13),(2370,195,.072)]:
                amplitude += gain*exp(-.5*((pitch*h-center)/width)**2)/(1+.06*h)
            voice += amplitude*sin(phase*h)
        envelope = max(0,min(1, t/.018, (duration-t)/.052))
        samples.append(round(voice*envelope*16800))
    samples.extend([0]*1100)
with wave.open(str(Path(sys.argv[1])),'wb') as file:
    file.setparams((1,2,rate,0,'NONE','NONE'))
    file.writeframes(struct.pack('<%dh'%len(samples),*samples))
