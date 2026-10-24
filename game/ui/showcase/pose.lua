-- Showcase camera poses. Pure math (no vmath/go) so tests can project the stage for any aspect.
-- Pose 0 is the original slow orbit used by the menus. Pose 1 is the title framing: a longer lens
-- sits back so the stage and portal fit (the right tower may crop at the screen edge), then slides sideways so the stage centre lands at
-- +K NDC (70 % of the window width) and leaves room for the logo. Sliding the
-- camera along its right axis keeps the view direction, so there is no edge stretch.
local M={}
local sin,cos,tan,atan,sqrt,rad=math.sin,math.cos,math.tan,math.atan,math.sqrt,math.rad
M.TARGET={-1,7,0}
M.K=.40
M.WIDE=16/9
M.BASE_FOV=rad(60)
M.TITLE_FOV=rad(45)
local TITLE_DISTANCE,TITLE_AZIMUTH,TITLE_HEIGHT=62,rad(18),9.5
local function lerp(a,b,t) return a+(b-a)*t end
local function sub(a,b) return {a[1]-b[1],a[2]-b[2],a[3]-b[3]} end
local function len(a) return sqrt(a[1]*a[1]+a[2]*a[2]+a[3]*a[3]) end
local function unit(a) local l=len(a);return {a[1]/l,a[2]/l,a[3]/l} end
local function cross(a,b) return {a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]} end
local function dot(a,b) return a[1]*b[1]+a[2]*b[2]+a[3]*b[3] end
-- 1 while the title is showing, 0 on every other shell screen (and as the title starts leaving).
function M.target(state)
    return state.current=="TITLE" and not state.title_leaving and 1 or 0
end
function M.base(t) return {28+sin(t*.07)*4,11+sin(t*.11)*.7,43+cos(t*.07)*3} end
function M.title(t)
    local d,t0=TITLE_DISTANCE,M.TARGET
    return {t0[1]+d*sin(TITLE_AZIMUTH)+sin(t*.07)*1.5,TITLE_HEIGHT+sin(t*.11)*.35,t0[3]+d*cos(TITLE_AZIMUTH)+cos(t*.07)*1.2}
end
-- Narrower than 16:9 the GUI canvas fits the window width while the 3D fits its height, so widen
-- the vertical fov to keep the same horizontal coverage as 16:9.
function M.fov_for(fov,aspect)
    if aspect<M.WIDE then return 2*atan(tan(fov/2)*M.WIDE/aspect) end
    return fov
end
-- blend: 0..1. Returns position, look-at target and vertical fov (radians).
function M.camera(t,blend,aspect)
    local e=blend*blend*(3-2*blend)
    local a,b=M.base(t),M.title(t)
    local pos={lerp(a[1],b[1],e),lerp(a[2],b[2],e),lerp(a[3],b[3],e)}
    local target={M.TARGET[1],M.TARGET[2],M.TARGET[3]}
    local fov=lerp(M.BASE_FOV,M.fov_for(M.TITLE_FOV,aspect),e)
    if e>0 then
        local forward=sub(target,pos)
        local distance=len(forward)
        local right=unit(cross(unit(forward),{0,1,0}))
        local shift=-e*M.K*aspect*tan(fov/2)*distance
        for i=1,3 do pos[i]=pos[i]+right[i]*shift;target[i]=target[i]+right[i]*shift end
    end
    return pos,target,fov
end
-- Main Menu keeps the title's long lens, lifting the concert above the theme block.
M.MENU_K,M.MENU_KY=.43,.19
function M.menu_target(state)
    local setup=(state.current=="TRACK_SELECT" or state.current=="DIFFICULTY" or state.current=="ASSISTS" or state.current=="COOP_LOBBY" or state.current=="SETTINGS" or state.current=="CREDITS") and not state.pause_ui
    return (state.current=="MAIN_MENU" or setup) and 1 or 0
end
function M.menu(t,aspect)
    local pos,target,fov=M.camera(t,1,aspect)
    local forward=unit(sub(target,pos));local right=unit(cross(forward,{0,1,0}));local up=cross(right,forward)
    local scale=tan(fov/2)*len(sub(M.TARGET,M.title(t)))
    for i=1,3 do
        local shift=-(M.MENU_K-M.K)*aspect*scale*right[i]-M.MENU_KY*scale*up[i]
        pos[i]=pos[i]+shift;target[i]=target[i]+shift
    end
    return pos,target,fov
end
function M.menu_blend(pos,target,fov,t,blend,aspect)
    if blend<=0 then return pos,target,fov end
    local e=blend*blend*(3-2*blend)
    local mp,mt,mf=M.menu(t,aspect)
    local function mix(a,b) return {lerp(a[1],b[1],e),lerp(a[2],b[2],e),lerp(a[3],b[3],e)} end
    return mix(pos,mp),mix(target,mt),lerp(fov,mf,e)
end
-- Normalised device coordinates (-1..1) of a world point; used by tests.
function M.project(pos,target,fov,aspect,point)
    local forward=unit(sub(target,pos))
    local right=unit(cross(forward,{0,1,0}))
    local up=cross(right,forward)
    local d=sub(point,pos)
    local depth=dot(d,forward)
    local scale=tan(fov/2)
    return dot(d,right)/(depth*scale*aspect),dot(d,up)/(depth*scale),depth
end
return M
