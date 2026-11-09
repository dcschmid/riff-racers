-- Normalized visible service; shared by wheels, hands and tools. Reads gameplay only.
local M={}
function M.ease(a,b,t)
    local u=math.max(0,math.min(1,(t-a)/(b-a)))
    return u*u*(3-2*u)
end
function M.sample(t)
    local e=M.ease
    local removed=e(.28,.44,t)
    local fitted=e(.56,.74,t)
    return {old_out=.62*removed+.45*e(.44,.50,t),old_back=-.65*e(.44,.50,t),
        new_out=.62*(1-fitted),new_ahead=.65*(1-e(.50,.56,t)),
        working=e(.01,.14,t)*(1-e(.88,1,t)),
        tool=(t>=.14 and t<.28) or (t>=.76 and t<.89),fitted=t>=.74}
end
-- The crew chief (pit-chief.glb, three clips): which clip and how it plays for a service state. Pure; the caller only plays it on a change.
--   approach / service up to the step-back   chief_ready    loop   (stands by, glances along the lane)
--   after the step-back, the check, a hold   chief_check    loop   (looks along the lane, points at the kart; a held release stays here)
--   release                                   chief_release  once   (the sign goes up, the free arm points down the lane)
function M.chief_clip(state,t,held)
    if state=="PIT_RELEASE" then return "chief_release","once" end
    if state=="PIT_SERVICING" and (held or t>=.88) then return "chief_check","loop" end
    return "chief_ready","loop"
end
return M
