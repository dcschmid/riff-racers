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
return M
