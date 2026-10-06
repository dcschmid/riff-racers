"""Tiny original synth pulses; no samples or external music dependency."""
import math,struct,wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for name,duration in [('menu-pulse',.75),('menu-cue',.065)]:
    path=ROOT/'assets/processed/ui'/f'{name}.wav'
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,22050,0,'NONE','not compressed'))
        for i in range(int(duration*22050)):
            t=i/22050;env=min(1,t/.004)*math.exp(-t*(7 if duration>.1 else 65))
            tone=(math.sin(2*math.pi*(110*t+35*(1-math.exp(-t*9))))+.25*math.sin(2*math.pi*440*t))
            out.writeframesraw(struct.pack('<h',int(tone*env*6500)))
