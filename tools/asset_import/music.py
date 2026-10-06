#!/usr/bin/env python3
"""Original sixteen-beat distorted power-chord loop. No sampled recordings."""
import math, wave, struct
from pathlib import Path
rate=22050; beat=60/148; count=round(16*beat*rate)
output=Path(__file__).resolve().parents[2]/'assets/processed/iron-chorus.wav'
with wave.open(str(output),'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    data=bytearray()
    for i in range(count):
        t=i/rate; b=int(t/beat); u=(t/beat)%1
        root=[82.4069,82.4069,97.9989,73.4162][b//4]
        guitar=math.tanh(3*(math.sin(2*math.pi*root*t)+.55*math.sin(2*math.pi*root*1.5*t)))*math.exp(-u*5)*.32
        kick=math.sin(2*math.pi*(48+70*math.exp(-u*30))*t)*math.exp(-u*22)*(.32 if b%2==0 else 0)
        # Deterministic noise, local generated composition licensed in ASSETS.md.
        noise=math.sin(i*12.9898)*43758.5453; noise=2*(noise-math.floor(noise))-1
        snare=noise*math.exp(-u*24)*(.2 if b%4==2 else 0)
        hat=noise*math.exp(-(u%0.5)*70)*.07
        sample=max(-1,min(1,guitar+kick+snare+hat))
        data.extend(struct.pack('<h',int(sample*26000)))
    w.writeframes(data)
print('Generated original iron-chorus.wav')
