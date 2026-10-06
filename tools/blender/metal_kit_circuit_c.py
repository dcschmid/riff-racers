"""Tiny utility modules for the expanded circuit (authored by the circuit lead)."""
from metal_kit_geometry import *

def lane_lamp():
    # Flat emissive plate that lights a pulse boost lane on the beat; mounted 7 cm above the road.
    box('lane-plate-base',(0,.02,0),(3.0,.04,5.8),(.06,.075,.11),0)
    box('amp-glow-lane',(0,.05,0),(2.6,.03,5.4),(.2,.9,1.0),0)

CIRCUIT_C={'lane-lamp':lane_lamp}
