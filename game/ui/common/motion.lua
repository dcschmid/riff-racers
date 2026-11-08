-- Pure easing/timeline helpers for shell screens. No gui or vmath, so a plain Lua host can test them.
-- Screens derive every animated value from view.time with these, so a skipped or rebuilt view has
-- no timer, tween callback or listener left behind.
local M={reduced=false,REDUCED_FADE=.08}
local pi,sin,cos,exp,floor=math.pi,math.sin,math.cos,math.exp,math.floor
-- Accessibility "Reduced motion": every seg() window collapses to a short linear fade and travel() distances
-- vanish, so slides, springs and count-ups settle at once while colour/alpha changes stay readable.
-- The flag is process-wide (shared Lua state), so the shell and the race HUD follow the same preference.
function M.set_reduced(on) M.reduced=on==true end
function M.travel(distance) return M.reduced and 0 or distance end
function M.clamp(x,a,b)
    a=a or 0;b=b or 1
    if x<a then return a elseif x>b then return b end
    return x
end
function M.lerp(a,b,t) return a+(b-a)*t end
function M.linear(t) return t end
function M.inquad(t) return t*t end
function M.outquad(t) return 1-(1-t)*(1-t) end
function M.outcubic(t) local u=1-t;return 1-u*u*u end
function M.inoutsine(t) return .5-.5*cos(pi*t) end
function M.smooth(t) return t*t*(3-2*t) end
function M.outexpo(t) return t>=1 and 1 or 1-2^(-10*t) end
function M.inexpo(t) return t<=0 and 0 or 2^(10*(t-1)) end
function M.outback(t,s)
    s=s or 1.70158
    local u=t-1
    return 1+u*u*((s+1)*u+s)
end
-- Progress of t through [t0,t1] after easing; 0 before and 1 after the window.
function M.seg(t,t0,t1,ease)
    if M.reduced then
        if t1-t0>M.REDUCED_FADE then t1=t0+M.REDUCED_FADE end
        return M.clamp((t-t0)/(t1-t0))
    end
    local x=M.clamp((t-t0)/(t1-t0))
    return ease and ease(x) or x
end
-- Frame-rate independent approach of a toward b with time constant tau.
function M.damp(a,b,dt,tau) return a+(b-a)*(1-exp(-dt/tau)) end
function M.pulse(t,hz,phase) return .5+.5*sin(2*pi*hz*t+(phase or 0)) end
-- Deterministic pseudo-random in [0,1) from two integers.
function M.hash(i,j)
    local s=sin(i*127.1+(j or 0)*311.7)*43758.5453
    return s-floor(s)
end
return M
