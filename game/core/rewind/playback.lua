local snapshot=require "game.core.rewind.snapshot"
local events=require "game.core.audio.events"
local M={}
local function copy(t)
    local out={};for k,v in pairs(t or {}) do out[k]=type(v)=="table" and copy(v) or v end;return out
end
function M.new(s,clips)
    if not clips or #clips==0 then return end
    -- Shared resources are read-only. Mutable visual state belongs exclusively to this facade.
    local scene={world=s.world,track=s.track,entries=s.entries,profiles=s.profiles,mode=s.mode,
        pit=s.pit and {anchors=s.pit.anchors},participants={},humans={}}
    scene.karts={};scene.clock=copy(s.clock);scene.weather=copy(s.weather)
    scene.weather.on_change=nil;scene.weather.on_surface=nil;scene.weather.log=nil;scene.weather.opts=nil
    scene.race={phase="racing",paused=false,elapsed=0,drivers={}}
    scene.bus=events.new();scene.tyres={};scene.puddles=copy(s.puddles);scene.surface=nil;scene.road_scratch=nil;scene.intro=nil;scene.shell_reveal=false
    scene.rewind_playback=true;scene.devcap_target=1;scene.section="intro"
    scene.hazard_breaks=s.hazard_breaks          -- the smashed icefalls (F05-T11), by cycle of the race clock: read only
    for i in ipairs(s.karts) do
        scene.karts[i]=copy(s.karts[i]);scene.race.drivers[i]={finished=false}
        local p=s.participants and s.participants[i] or {type=i==1 and "human" or "ai"}
        local participant={id=p.id,type=p.type,player_slot=p.player_slot,entrant_id=i,vehicle=scene.karts[i]}
        scene.participants[i]=participant
        if p.type=="human" then scene.humans[#scene.humans+1]=participant end
    end
    return {scene=scene,clips=clips,index=0,intro=0,speed=1,fade=1}
end
function M.advance(p)
    p.index=p.index+1;p.cursor=1;p.cut=true
    local c=p.clips[p.index]
    if not c or not c.frames or #c.frames<2 then p.done=true;return false end
    p.clip=c;p.time=c.frames[1].t;p.scene.devcap_target=c.driver
    return true
end
function M.step(p,dt)
    if p.done then return false end
    p.intro=p.intro+dt
    if p.index==0 then if not M.advance(p) then return false end end
    local c=p.clip;local frames=c.frames
    if p.intro<1.15 then dt=0 end
    local slow=(c.kind=="photo" or (c.kind=="jump" or c.kind=="airtime") or (c.kind=="collision" or c.kind=="pileup") or c.kind=="winning_pass")
    local desired=slow and math.abs(p.time-c.time)<.6 and .5 or 1
    p.speed=p.speed+(desired-p.speed)*math.min(1,dt*7)
    p.time=p.time+dt*p.speed;p.scene.rewind_speed=p.speed
    if p.time>=frames[#frames].t then
        if not M.advance(p) then return false end
        c=p.clip;frames=c.frames
    end
    while p.cursor<#frames-1 and frames[p.cursor+1] and type(frames[p.cursor+1].t)=="number" and frames[p.cursor+1].t<p.time do p.cursor=p.cursor+1 end
    local a,b=frames[p.cursor],frames[p.cursor+1]
    if not a or not b or type(a.t)~="number" or type(b.t)~="number" or b.t<=a.t then p.done=true;return false end
    local t=math.max(0,math.min(1,(p.time-a.t)/(b.t-a.t)))
    if not snapshot.apply(a,b,t,p.scene) then p.done=true;return false end
    local edge=math.min(p.time-frames[1].t,frames[#frames].t-p.time)
    p.fade=1-math.min(1,edge/.22)
    return true
end
return M
