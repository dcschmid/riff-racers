-- Pure stage data for the 3D podium scenes (race podium and championship finale): slot layout, per-place performance clips,
-- camera paths and the 3D -> GUI canvas projection used to hang name plates under the real podium steps.
-- No gui/go/vmath here, so a plain Lua host can test it (tests/podium_stage.lua).
local M={}
-- Step tops of championship-stage.glb (metres). Winner centre, second left, third right.
M.SLOT={{x=0,y=.98,z=0,turn=0},{x=-2.1,y=.65,z=0,turn=.28},{x=2.1,y=.43,z=0,turn=-.28}}
-- A player who is not on the podium stands apart on the stage floor right of the third step (the left column holds the text card;
-- x must stay inside the frame: about +/-3.8 m at that depth).
M.OUTSIDE={x=3.75,y=0,z=-.3,turn=-.4}
-- Own clips only. The rigs' `victory_small` / `defeat` / `garage_idle` clips are SEATED (kart pose) and look wrong on a podium, so the
-- standing set is stand_idle + victory_stand(+hold). A dejected finish has no standing clip: it is the idle pose played slowly,
-- turned away and leaning (see podium_scene); a real standing defeat clip would need new authoring in Blender.
local PERFORMANCE={
    winner={"victory_stand","victory_stand_hold"},
    cheer={"victory_stand_hold","victory_stand_hold"},
    proud={"stand_idle","stand_idle"},
    gutted={"stand_idle","stand_idle"},
}
-- Which performance a result earns. Only an honest finish earns a cheer; a DNF/DSQ stands gutted.
function M.performance(place,status)
    if status~="finished" then return "gutted" end
    if place==1 then return "winner" elseif place<=3 then return "cheer" end
    return place<=6 and "proud" or "gutted"
end
function M.clips(kind) local c=PERFORMANCE[kind] or PERFORMANCE.proud;return c[1],c[2] end
local function smooth(t) t=math.max(0,math.min(1,t));return t*t*(3-2*t) end
M.smooth=smooth
local function mix(a,b,k) return {a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k,a[3]+(b[3]-a[3])*k} end
-- Final framing of the race podium: the winner's feet at about y=339 of the 720 canvas, step fronts 189..321 (plates sit on them).
M.REST={pos={-.45,2.3,9.4},target={-.45,1.15,0}}
-- Final show timeline (scene seconds): the giant trophy leaves at `trophy_out`, occupants appear in order, the champion lifts at `lift`.
M.FINAL={crane=2.5,trophy_out=2.7,push=6.0,enter={[3]=3.1,[2]=3.7,[1]=4.4},lift=4.6,done=9.5}
-- Camera rigs. Returns position, target, vertical fov (radians) for a scene time t.
-- race: sweep in from low left, settle on a front shot, breathe. final: a longer crane-and-orbit for the champion.
function M.camera(kind,t,reduced)
    local fov=math.rad(34)
    if kind=="final" then
        if reduced then return M.REST.pos,M.REST.target,fov end
        -- Act 1: slow orbit around the giant trophy. Act 2: crane out to a wide stage shot. Act 3: push in on the champion.
        local angle=.55+.11*t
        local a1p,a1t={math.sin(angle)*7.8,2.6,math.cos(angle)*7.8},{0,2.0,0}
        local wide={-3.6,3.4,13.2}
        local k2=smooth((t-M.FINAL.crane)/2.8)
        local pos,target=mix(a1p,wide,k2),mix(a1t,{0,1.7,0},k2)
        local k3=smooth((t-M.FINAL.push)/3.2)
        pos,target=mix(pos,M.REST.pos,k3),mix(target,M.REST.target,k3)
        return pos,target,math.rad(30+4*k2)
    end
    local k=reduced and 1 or smooth((t-.2)/3.0)
    local pos=mix({-5.6,.9,7.4},M.REST.pos,k)
    local target=mix({-1.1,1.0,0},M.REST.target,k)
    if k>=1 and not reduced then pos[1]=pos[1]+math.sin(t*.32)*.18;pos[2]=pos[2]+math.sin(t*.23)*.05 end
    return pos,target,fov
end
local function norm(v) local l=math.sqrt(v[1]*v[1]+v[2]*v[2]+v[3]*v[3]);return {v[1]/l,v[2]/l,v[3]/l} end
local function cross(a,b) return {a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]} end
local function dot(a,b) return a[1]*b[1]+a[2]*b[2]+a[3]*b[3] end
-- World point -> 1280 x 720 shell canvas. The scene camera keeps the 16:9 field of view whatever the window shape
-- (scene.script widens fov for narrower windows), and the GUI canvas is that same 16:9 frame (FIT), so one mapping serves all sizes.
function M.project(p,pos,target,fov)
    local f=norm({target[1]-pos[1],target[2]-pos[2],target[3]-pos[3]})
    local r=norm(cross(f,{0,1,0}));local u=cross(r,f)
    local d={p[1]-pos[1],p[2]-pos[2],p[3]-pos[3]}
    local depth=dot(d,f)
    if depth<=.01 then return nil end
    local th=math.tan(fov/2)
    return 640+640*(dot(d,r)/depth)/(th*16/9),360+360*(dot(d,u)/depth)/th,depth
end
-- Spot pools for the stage lights (position, radius, colour, intensity). Winner gets gold, second/third the world colours.
-- Plate anchor on a podium step front: follows the moving camera but sits on the shared baseline `y` when the camera rests.
function M.plate(i,kind,t,reduced,y)
    local point={M.SLOT[i].x,.45,.95}
    local pos,target,fov=M.camera(kind,t,reduced)
    local sx,sy=M.project(point,pos,target,fov)
    local _,ry=M.project(point,M.REST.pos,M.REST.target,math.rad(34))
    if not sx then return nil end
    return sx,y+(sy-ry)
end
-- Giant trophy of the finale: where it stands and how it leaves (scale, height) at scene time t.
function M.trophy(t)
    local out=M.FINAL.trophy_out
    local k=smooth((t-out)/.7)
    return {x=0,y=1.75+1.2*k,z=0.2,scale=4.6*(1-k)+.001,spin=t*.6}
end
function M.pools(theme,mode,t)
    local pulse=1+.05*math.sin(t*2.1)
    local gold={1,.78,.34}
    local out={
        {position={0,4.2,3.4},radius=7.5,color=gold,intensity=(mode=="final" and 1.35 or 1.0)*pulse},
        {position={-3.4,3.2,2.4},radius=6.2,color=theme.accent,intensity=.85},
        {position={3.4,3.2,2.4},radius=6.2,color=theme.secondary,intensity=.85},
        {position={0,2.5,-3},radius=9,color={.35,.2,.8},intensity=.6},
    }
    if mode=="final" then
        -- Searchlights sweeping the crowd side to side while the champion is crowned.
        out[5]={position={math.sin(t*.9)*4.5,3.6,4.2},radius=5.5,color=theme.accent,intensity=.7}
        out[6]={position={-math.sin(t*.9)*4.5,3.6,4.2},radius=5.5,color=theme.secondary,intensity=.7}
    end
    return out
end
return M
