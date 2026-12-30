-- Runtime bridge for Defold components. Pure gameplay modules never import this.
-- `steps` counts the fixed steps of the race scene: a reader that keeps the last value knows whether the frame at hand carried a simulation step (the heavy frames, see docs/performance.md).
return {current=nil,steps=0}
