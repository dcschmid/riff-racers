"""Four original low-poly modules for the furnace, concert and Solo zones."""
from metal_kit_geometry import *

def furnace():
    box('furnace-plinth',(0,.2,0),(5.3,.4,3.8),STEEL,.08)
    box('furnace-housing',(0,2.35,0),(4.65,4.1,3.2),DARK,.16)
    box('furnace-armour',(0,2.35,1.65),(4.25,3.5,.15),STEEL,.08)
    # Large faceted intake, separate animated rotor, no tiny grille/slats.
    disk('fan-recess',0,2.5,1.78,1.45,.12,CONE)
    ring('fan-frame',0,2.5,1.88,1.52,1.28,.2,LIGHT)
    # fan-rotor.glb is mounted and animated separately by life.json.
    for x in [-1.9,1.9]:
        for y in [1.0,2.0,3.0]: box('hot-vent',(x,y,1.78),(.23,.58,.10),ORANGE)
    for x in [-1.3,1.3]:
        beam('exhaust-stack',(x,4.4,-.3),(x,7.6,-.3),.62,STEEL,10)
        beam('exhaust-collar',(x,6.8,-.3),(x,7.12,-.3),.78,DARK,10)
        beam('exhaust-rim',(x,7.35,-.3),(x,7.6,-.3),.76,LIGHT,10)
        beam('feed-pipe',(x,1,-1.45),(x,4.8,-1.45),.28,STEEL,8)

def pipe():
    points=[(-2.25,.6,0),(-2.25,2.5,0),(-1.35,3.4,0),(1.35,3.4,0),(2.25,2.5,0),(2.25,.6,0)]
    for a,b in zip(points,points[1:]): beam('pipe-bend',a,b,.42,STEEL,8)
    for x in [-2.25,2.25]:
        box('pipe-skid',(x,.13,0),(1.25,.26,1.3),DARK,.06)
        beam('pipe-flange',(x,.35,0),(x,.65,0),.62,LIGHT,8)
        beam('pipe-collar',(x,1.8,0),(x,2.05,0),.55,DARK,8)
    for x in [-.75,0,.75]: box('pipe-warning',(x,3.4,.43),(.35,.18,.07),AMBER)

def truss():
    girder(6,0,.8,1)
    for x in [-3,3]:
        box('truss-end-collar',(x,.5,0),(.18,1,.98),STEEL)

def solo_gate():
    for x in [-3.15,3.15]:
        box('solo-foot',(x,.13,0),(.9,.26,1.3),STEEL,.05)
        beam('solo-upright',(x,.26,0),(x,4.4,0),.17,STEEL)
        for i in range(3): box('solo-string',(x,1.2+i*1.0,.19),(.22,.68,.12),MAGENTA)
        beam('solo-shoulder',(x,4.35,0),(x*.65,5.25,0),.18,LIGHT)
    # Faceted waveform crown rather than a literal instrument.
    points=[(-2.05,5.25,0),(-1.25,5.25,0),(-.65,5.85,0),(0,5.1,0),(.65,5.85,0),(1.25,5.25,0),(2.05,5.25,0)]
    for a,b in zip(points,points[1:]): beam('solo-waveform',a,b,.12,MAGENTA)
    beam('solo-top-tie',(-3.15,4.35,-.2),(3.15,4.35,-.2),.10,STEEL)
    for x in [-1.25,0,1.25]: box('solo-amber-pick',(x,4.75,.25),(.65,.20,.12),AMBER)
    for i in range(6):
        x=(i-2.5)*.30
        beam('solo-six-strings',(x-.1,4.97,.28),(x+.1,5.45,.28),.035,AMBER,4)

INDUSTRIAL={'furnace-module':furnace,'pipe-module':pipe,'stage-truss':truss,'solo-route-gate':solo_gate}
