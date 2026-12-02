-- Development-only media director, dormant unless explicit cap_* options are set.
-- Camera/logging are read-only. The optional cap_stint startup fixture below declares
-- its initial lap/tyre state; all later gameplay uses the production systems.
-- 1. racing.cap_log=1 (or any cap_plan): print the race as machine-readable lines (CAPINFO / CAPGRID / CAP samples at 10 Hz / CAPEV events / CAPCAM)
--    so footage can be searched for overtakes, battles, jumps, shortcuts and rivalry afterwards.
-- 2. racing.cap_plan="T:MODE;T:MODE;..." (T = race seconds): switches the camera of the player's kart between modes during one take.
--    Modes: chase | low | wide | mid | lowwide | high | chase:DIST:HEIGHT:FOV:LOOK | <rig> | view:<rig> | orbit:R:H:FOV:SPEED:A0 | fix:AHEAD:LAT:H:FOV
local build=require "game.core.build_info"
local events=require "game.core.audio.events"
local chase=require "game.core.camera.chase"
local M={}
local function cfg(key,default) return build.dev_config("racing."..key,default) end
local function round(v,n) local m=10^(n or 1);return math.floor((v or 0)*m+.5)/m end
local PRESETS={
    chase={kind="chase"},
    low={kind="chase",distance=3.6,height=.8,base_fov=68,look_ahead=7},
    wide={kind="chase",distance=18,height=9,base_fov=60,look_ahead=14},
    mid={kind="chase",distance=5,height=1.7,base_fov=64,look_ahead=6},
    lowwide={kind="chase",distance=4.4,height=.65,base_fov=80,look_ahead=8},
    high={kind="chase",distance=11,height=11,base_fov=58,look_ahead=12},
}
-- kart-relative rigs: offset and target are in the kart frame (x right-ish, y up, z forward), like game.main.showcase
local RIGS={
    pit={o={3.3,3.6,5.4},t={0,.7,0},fov=57},
    pit_side={o={3.4,3.8,0},t={0,.65,0},fov=70},
    wheel_front={o={3.2,1.15,2.65},t={1,.4,1.0},fov=47},
    wheel_rear={o={3.2,1.15,-2.8},t={1,.4,-1.0},fov=47},
    pit_high={o={5.8,6.7,5.7},t={0,.6,0},fov=47},
    v1={o={2.0,1.15,2.9},t={0,.75,0},fov=34},v2={o={-1.7,1.55,-3.2},t={0,.85,0},fov=34},v3={o={3.6,.9,0},t={0,.62,0},fov=30},
    v5={o={26,6,-8},t={-3,2,6},fov=58},v7={o={0,34,-62},t={0,2,24},fov=52},v9={o={0,2.6,-9},t={0,16,70},fov=64},v10={o={-5,3.5,-14},t={0,8,40},fov=70},
    front={o={1.6,1.2,7.5},t={0,.9,-2},fov=52},lowfront={o={1.2,.5,6.2},t={0,.9,-1},fov=64},
    sidewide={o={8,1.7,-1},t={0,.9,0},fov=54},sidelow={o={6.5,.6,-2},t={0,.8,1},fov=58},
    heli={o={0,15,-17},t={0,0,8},fov=62},rear34={o={-3.4,1.5,-6.5},t={0,.9,2},fov=48},
}
local function parse_mode(text)
    local a={};for part in string.gmatch(text,"[^:]+") do a[#a+1]=part end
    local name=a[1]
    if name=="chase" and #a>1 then return {kind="chase",distance=tonumber(a[2]),height=tonumber(a[3]),base_fov=tonumber(a[4]),look_ahead=tonumber(a[5])} end
    if PRESETS[name] then return PRESETS[name] end
    local rig=RIGS[name=="view" and a[2] or name]
    if rig then return {kind="rig",rig=rig} end
    if name=="orbit" then return {kind="orbit",r=tonumber(a[2]) or 8,h=tonumber(a[3]) or 2.2,fov=tonumber(a[4]) or 50,speed=tonumber(a[5]) or .35,a0=tonumber(a[6]) or 2.6} end
    if name=="fix" then return {kind="fix",ahead=tonumber(a[2]) or 45,lat=tonumber(a[3]) or 16,h=tonumber(a[4]) or 3,fov=tonumber(a[5]) or 42} end
    error("devcap: unknown camera mode "..text)
end
local LOGGED={"jump","jump_landing","boost_pad","special_route_enter","special_route_complete","special_route_failed","race_incident","rivalry_change",
    "rivalry_resolved","hazard_hit","recovery","drift_start","drift_boost","land"}
local function flat(data)
    local out={}
    for k,v in pairs(data or {}) do
        local t=type(v)
        if t=="number" then out[k]=round(v,3) elseif t=="string" or t=="boolean" then out[k]=v end
    end
    return out
end
local function emit(line,st,tag,payload)
    local now=round(st.session.race.elapsed,2)
    if payload.t then payload.te=now else payload.t=now end      -- an event that carries its own time (race_incident: contact start) keeps it; te = when it was logged
    payload.w=round(socket.gettime(),3)
    print(tag.." "..json.encode(payload))
end
-- Development only (racing.cap_mote_probe=above|below, Sprint 3 AP-14): the depth behaviour of the particle pass in the real engine, seen from above (racing.cap_plan camera `high`, which looks down at the road).
-- An ember source at a node of the track (racing.cap_mote_node, default 12; 2 m left of the centre line), played at race second 2.0 and photographed about a second later: `above` stands 1.5 m above the road (it must be
-- drawn), `below` 14 m under it (the embers rise 3 to 4 m in that time: they stay under the road; the opaque road is between them and the camera, so they must NOT be drawn). Nothing is written to the race.
local function mote_probe(session,which)
    local probe={}
    local track=session.track
    local p=track.points[tonumber(cfg("cap_mote_node","12")) or 12]
    local yaw=p.yaw or 0
    local specs={}
    if which=="above" then specs[#specs+1]={lat=-2,y=1.5,name="above"} end
    if which=="below" then specs[#specs+1]={lat=-2,y=-14,name="below"} end
    for _,spec in ipairs(specs) do
        local pos=vmath.vector3(p.x+spec.lat*math.cos(yaw),(p.y or 0)+spec.y,p.z-spec.lat*math.sin(yaw))
        -- created and stopped here, played a moment later in `M.step`: a play in the frame of the factory.create leaves a ghost emitter (docs/engineering/vfx-sprint-3/02-defold-particle-optimizations.md L-08)
        local id=factory.create("#fx_embers",pos,nil,nil,2)
        local url=msg.url(nil,id,"fx")
        particlefx.stop(url)
        probe[#probe+1]=url
        print("CAPPROBE mote "..spec.name.." x="..round(pos.x,1).." y="..round(pos.y,1).." z="..round(pos.z,1))
    end
    return probe
end
function M.attach(self,session)
    local probe=cfg("cap_mote_probe","0")
    if probe=="above" or probe=="below" then M.mote_urls=mote_probe(session,probe) end
    if cfg("cap_sfx_only","0")=="1" then require("game.core.audio.service").set_category_volume("music",0) end
    if cfg("cap_stint","0")=="1" then
        for i,k in ipairs(session.karts) do
            k.tyres=require("game.core.pit.tyres").new("dry");k.tyres.condition=.28
            local d=session.race.drivers[i];d.laps=3;d.passed=d.passed+3*#session.track.checkpoints
        end
        print("CAPFIXTURE end-stint: initial lap 4, condition 28%; subsequent wear, grip, advice and strategy are production-owned")
    end
    local st={session=session,plan={},index=0,next_sample=0,mode=PRESETS.chase,mode_name="chase",shot_start=0}
    for entry in string.gmatch(cfg("cap_plan",""),"[^;]+") do
        local t,rest=string.match(entry,"^%s*([%d%.]+):(.+)$")
        if t then
            local target,mode=string.match(rest,"^@([^:]+):(.+)$")
            if target then st.uses_targets=true else mode=rest end
            st.plan[#st.plan+1]={t=tonumber(t),text=rest,mode=parse_mode(mode),target=target}
        end
    end
    st.active=#st.plan>0 and session.mode~="coop"
    st.target=1
    st.log=st.active or cfg("cap_log","0")=="1"
    st.fx=cfg("cap_fx","0")=="1";st.next_fx=0
    local off=cfg("cap_fx_arena_off","0")
    if off~="0" then
        -- (AP-12 A/B) the same build without the atmosphere of the track: the profile is taken away before anything reads it. Development only.
        -- 1 = the whole profile; a part's name (`strikes`, `cheer` AP-13; `motes`, `accents` AP-14) takes away only that part, so each effect can be filmed alone. (`motes` and `accents` are also read
        -- by game/core/environment/depth.lua at the start of the race, before this runs; the switch there is the one that counts. AP-15: `steam` is read the same way by steam.lua; `strikes` also covers Thunderforge's hammers.)
        local data=require "game.content.foundation.vfx"
        for _,track in pairs(data.tracks) do
            if off=="1" then track.atmosphere=nil
            elseif track.atmosphere then track.atmosphere[off]=nil end
        end
        print("CAPFIXTURE atmosphere off ("..off..") (racing.cap_fx_arena_off): A/B")
    end
    if cfg("cap_fx_unbounded","0")=="1" then
        -- (AP-11 measurement) take every limit of the cue gate away, so that the census sees the real demand: the most cues of each kind that are alive at once. Development only.
        local data=require "game.content.foundation.vfx"
        for _,profile in pairs(data.profiles) do if profile.max_active then profile.max_active=64 end end
        data.global.max_active=999;data.global.relevance=nil
        print("CAPFIXTURE cue gate unbounded (racing.cap_fx_unbounded): demand measurement")
    end
    self.devcap=st
    if not st.log then return end
    print("CAPINFO "..json.encode({track=session.track.id,difficulty=session.difficulty and session.difficulty.id,seed=session.seed,laps=session.track.laps,
        length=round(session.track.length,1),w=round(socket.gettime(),3),plan=cfg("cap_plan",""),drivers=#session.karts}))
    local grid={}
    for i,e in ipairs(session.entries) do grid[i]={i,e.driver,e.kart,e.grid_slot,session.participants and session.participants[i] and session.participants[i].type or "?"} end
    print("CAPGRID "..json.encode(grid))
    for _,name in ipairs(LOGGED) do
        events.on(session.bus,name,function(data) local p=flat(data);p.e=name;emit(nil,st,"CAPEV",p) end)
    end
    -- the contact sparks (AP-09, game/core/feedback/hits.lua): one CAPSPARK line per spark request, so a frame can be cut at the moment a contact really threw sparks
    -- the take-off and touch-down puffs (AP-10, game/core/feedback/jumps.lua): one CAPJUMP line per puff asked for
    require("game.core.feedback.jumps").log=function(kind,cue,amount,material)
        emit(nil,st,"CAPJUMP",{k=kind,d=cue.driver_id,i=round(cue.intensity,2),a=round(amount,3),m=material})
    end
    -- the press strikes (AP-13, game/core/feedback/strikes.lua): one CAPSTRIKE line per accepted strike, and one per refusal after the gate
    require("game.core.feedback.strikes").log=function(kind,h,what)
        if type(what)=="table" then emit(nil,st,"CAPSTRIKE",{h=h.id,n=what.count,rank=what.rank,x=round(what.x,1),z=round(what.z,1)})
        else emit(nil,st,"CAPSTRIKE",{h=h.id,refused=what}) end
    end
    -- the group reactions of the crowd (AP-17, game/core/environment/crowd.lua): one CAPCROWD line per event that reaches at least one block
    require("game.core.environment.crowd").log=function(kind,x,z,blocks,areas)
        emit(nil,st,"CAPCROWD",{k=kind,x=round(x,1),z=round(z,1),n=blocks,a=areas})
    end
    -- what the accessibility settings really do to the decorative effects (AP-20, game/core/environment/life.lua `comfort_probe`, racing.cap_comfort=1): one CAPCOMFORT line per race second with the adapter's shares, the
    -- brightest a lightning bolt (class storm) got in that second (the engine's own tint, read back), the swing (largest minus smallest brightness) of the beat-pulsing flames, and how many ember, smoke and spark
    -- sources play (tools/vfx_comfort_probe.py reads it). Set the settings with racing.menu_reduced=1 (motion), 2 (flashes), 3 (both).
    if cfg("cap_comfort","0")=="1" then
        local comfort=require "game.core.environment.comfort"
        local window={bolt=0,lo=1e9,hi=-1e9,t0=nil}
        require("game.core.environment.life").comfort_probe=function(state,session)
            for _,item in ipairs(state.objects) do
                if item.class=="storm" and item.native and not item.hidden then
                    local tint=go.get(item.model,"tint")
                    if tint and tint.x>window.bolt then window.bolt=tint.x end
                elseif item.class=="fire" and item.native and not item.hidden and item.config.environment_animation.type=="pulse" then
                    local tint=go.get(item.model,"tint")
                    if tint then window.lo=math.min(window.lo,tint.x);window.hi=math.max(window.hi,tint.x) end
                end
            end
            local now=session.race.elapsed
            window.t0=window.t0 or now
            if now-window.t0>=1 then
                local sources=0
                for _,source in ipairs(state.fx.sources) do if source.playing then sources=sources+1 end end
                emit(nil,st,"CAPCOMFORT",{flash=comfort.flash_scale(),share=comfort.particle_share(),bolt=round(window.bolt,3),swing=window.hi>=window.lo and round(window.hi-window.lo,3) or -1,sources=sources})
                window={bolt=0,lo=1e9,hi=-1e9,t0=now}
            end
        end
        print("CAPFIXTURE comfort probe (racing.cap_comfort)")
    end
    -- how the classed props really change size (AP-19, game/core/environment/life.lua `lod_probe`, racing.cap_lod=1): one CAPLOD line per race second with how many classed props are at full size, in the 30 m band and
    -- hidden right now, the largest change of any prop's size from one frame to the next in that second (1.0 = a pop) and how often a prop went from hidden to shown or back (tools/vfx_lod_probe.py)
    if cfg("cap_lod","0")=="1" then
        local prev,window={}, {max_step=0,flips=0,frames=0}
        require("game.core.environment.life").lod_probe=function(state,session)
            local full,band,hidden=0,0,0
            for _,item in ipairs(state.objects) do
                if item.class then
                    local v=item.hidden and 0 or (item.lod or 1)
                    local before=prev[item]
                    if before~=nil then
                        local d=math.abs(v-before)
                        if d>window.max_step then window.max_step=d end
                        if (before==0)~=(v==0) then window.flips=window.flips+1 end
                    end
                    prev[item]=v
                    if v==0 then hidden=hidden+1 elseif v<1 then band=band+1 else full=full+1 end
                end
            end
            window.frames=window.frames+1
            local now=session.race.elapsed
            window.t0=window.t0 or now
            if now-window.t0>=1 then
                emit(nil,st,"CAPLOD",{full=full,band=band,hidden=hidden,max_step=round(window.max_step,4),flips=window.flips,frames=window.frames})
                window={max_step=0,flips=0,frames=0,t0=now}
            end
        end
        print("CAPFIXTURE LOD probe (racing.cap_lod)")
    end
    -- how the banners really move (AP-18, game/core/environment/life.lua `sway_probe`, racing.cap_sway=1): three banners nearest to the followed kart at the first frame, their sweep angle (euler.y of the object,
    -- degrees) once per frame, plus the swell and the quantized flutter of the first one: the proof that the wider sweep has no jump (tools/vfx_stage_sway.py reads it)
    if cfg("cap_sway","0")=="1" then
        local picked
        require("game.core.environment.life").sway_probe=function(state,session)
            local focus=session.karts[session.devcap_target or 1]
            if not picked and focus then
                local list={}
                for _,item in ipairs(state.objects) do
                    if item.banner and item.native then
                        local p=item.config.position
                        list[#list+1]={item=item,d=(p[1]-focus.x)^2+(p[3]-focus.z)^2}
                    end
                end
                table.sort(list,function(a,b) return a.d<b.d end)
                picked={}
                for i=1,math.min(3,#list) do picked[i]=list[i].item end
            end
            if not picked or #picked==0 then return end
            -- a = the banner's total sway: its own native sweep (the object) plus the extra sway on its pivot (the pivot's yaw minus the banner's own yaw), x = the extra alone
            local angles,extra={}, {}
            for i,item in ipairs(picked) do
                local own=go.get(item.id,"euler.y")
                local e=item.pivot and (go.get(item.pivot,"euler.y")-math.deg(item.config.yaw or 0)) or 0
                e=(e+180)%360-180
                angles[i]=round(own+e,3);extra[i]=round(e,3)
            end
            emit(nil,st,"CAPSWAY",{a=angles,x=extra,c=round(session.cheer or 0,3),f=picked[1].fluttering and 1 or 0,r=picked[1].native.running and 1 or 0})
        end
        print("CAPFIXTURE banner sway probe (racing.cap_sway)")
    end
    -- the steam puffs at the vent stacks (AP-15, game/core/environment/fx.lua): one CAPPUFF line per puff that plays
    require("game.core.environment.fx").puff_log=function(hazard,t,x,z)
        emit(nil,st,"CAPPUFF",{h=hazard,t=round(t,2),x=round(x,1),z=round(z,1)})
    end
    require("game.core.feedback.hits").log=function(kind,cue,req)
        emit(nil,st,"CAPSPARK",{k=kind,d=cue.driver_id,i=round(cue.intensity,2),n=req.count,metal=req.metal,debris=req.debris,x=round(req.x,1),z=round(req.z,1)})
    end
end
-- Development only (racing.spark_load=sparks|chips): keeps the contact-spark pool of game/core/feedback/effects.lua full of flying sparks (or chips) at the followed kart, so that the cost of the pool
-- can be measured against a run without it (tools/vfx_spark_cost.py). It only calls effects.burst (the same drawing the real contacts use, its own random numbers) and writes nothing to the race.
function M.spark_load_new()
    local mode=cfg("spark_load","")
    if mode~="sparks" and mode~="chips" then return nil end
    return {mode=mode,clock=0}
end
function M.spark_load(st,effects,session,dt)
    if session.race.paused or session.race.phase~="racing" then return end
    st.clock=st.clock+dt
    if st.clock<.1 then return end
    st.clock=st.clock-.1
    local k=session.karts[1]
    if not k then return end
    local data=require "game.content.foundation.vfx"
    local chips=st.mode=="chips"
    local look=data.sparks.look
    local sin,cos=math.sin(k.yaw or 0),math.cos(k.yaw or 0)
    require("game.core.feedback.effects").burst(effects,{x=k.x+cos*1.2,y=(k.y or 0)+.1,z=k.z-sin*1.2,dx=cos,dz=-sin,vx=(k.vx or 0)*.4,vz=(k.vz or 0)*.4,up=3.5,speed=8,intensity=1,count=6,
        color=chips and data.sparks.walls.styles.stone.color or data.sparks.colors.warm,accent=chips and data.sparks.walls.styles.stone.accent or nil,accent_share=chips and .45 or nil,
        kind="collision_wall",metal=false,debris=chips,cool=(not chips) and look.cooling.warm or nil})
end
-- Development only (racing.cap_fx=1 with racing.cap_log=1): once per 0.5 s of race time one CAPFX line with what the effects of a dense field really use (Sprint 3, AP-11): how many karts are inside the
-- range of the GPU effect fields (the rule of render/tyre_smoke.lua `apply`: nearer than 78 m to the followed kart and not more than 9 m behind it), how many of all karts and of those carry smoke, dust or a
-- puff, how many of the 18 spark pool entries are alive (contact sparks and decoration), and the running totals of the two cue gates (accepted and refused, by reason). Read-only.
local function fx_sample(st,self,session)
    local tyre_smoke=require "game.render.tyre_smoke"
    local humans=session.humans
    local focus_id=1
    if humans and next(humans) then for _,h in pairs(humans) do focus_id=h.entrant_id or 1;break end end
    local f=session.karts[focus_id]
    if not f then return end
    local fwx,fwz=math.sin(f.yaw),math.cos(f.yaw)
    local vis,smoking,smoking_vis,total=0,0,0,#session.karts
    local near25,near60=0,0
    for i,k in ipairs(session.karts) do
        local dx,dz=k.x-f.x,k.z-f.z
        local d=math.sqrt(dx*dx+dz*dz)
        local inside=i==focus_id or (d<tyre_smoke.FADE_FAR and dx*fwx+dz*fwz>=-9)
        if inside then vis=vis+1 end
        if i~=focus_id then if d<25 then near25=near25+1 end;if d<60 then near60=near60+1 end end
        local t=session.tyres and session.tyres[i]
        if t then
            local strength=math.max(t.smoke_front or 0,t.smoke_rear or 0,t.dust or 0,t.puff_front or 0,t.puff_rear or 0,t.puff_dust or 0)
            if strength>.01 or (t.trail_peak or 0)>.01 then
                smoking=smoking+1
                if inside then smoking_vis=smoking_vis+1 end
            end
        end
    end
    local live,contact=0,0
    local pool=self.effects and self.effects.pool or {}
    for _,p in ipairs(pool) do if p.time>0 then live=live+1;if p.streak then contact=contact+1 end end end
    local function gate_totals(state)
        if not state then return nil end
        local out={req=state.requests,ref=state.refused}
        local kinds={}
        for kind,row in pairs(state.gate.stats) do kinds[kind]=row end
        out.gate=kinds
        out.lost=state.lost
        out.peak=state.gate.peak
        return out
    end
    local quality=require("game.render.quality").current()
    emit(nil,st,"CAPFX",{cheer=session.cheer,celebrated=self.effects and self.effects.celebrated,q={particles=quality.particles,smoke=quality.smoke,sparks=quality.sparks},denied=self.effects and self.effects.denied,n=total,vis=vis,near25=near25,near60=near60,smoking=smoking,smoking_vis=smoking_vis,pool=live,pool_contact=contact,
        hits=gate_totals(self.effects and self.effects.hits),jumps=gate_totals(self.effects and self.effects.jumps),
        strikes=self.effects and self.effects.strikes and {n=self.effects.strikes.strikes,spawned=self.effects.strikes.spawned,refused=self.effects.strikes.refused,lost=self.effects.strikes.lost}})
end
local function sample(st,session)
    local race=session.race
    local rows,ais={},{}
    for i,k in ipairs(session.karts) do
        local d=race.drivers[i]
        rows[i]={i,d.position,d.laps,round(k.track_distance,1),round(k.track_lateral,1),round(k.speed,1),k.grounded and 0 or 1,k.drifting and 1 or 0,
            (k.boost_time or 0)>0 and 1 or 0,d.finished and 1 or 0,round(k.x,1),round(k.z,1),round(k.y,1),round(d.finish_time or 0,2),k.pit and k.pit.state or "",k.pit and round(k.pit.service,3) or 0,k.tyres and round(k.tyres.condition,3) or 1,k.tyres and k.tyres.compound or "dry",round(k.throttle or 0,2),round(k.brake or 0,2),round(k.visual_steer or 0,2)}   -- the last three columns: the pedals the kart was given (S5-05; controller.step sets kart.throttle/kart.brake) and the steering value it was given (S5-06; runtime.lua sets kart.visual_steer from controls.steer, + = left); appended, so every reader that indexes the row keeps its columns
        local ai=session.ai[i]
        if ai then ais[i]={tostring(ai.state or ""),tostring(ai.reason or ""),type(ai.route)=="table" and tostring(ai.route.id) or "",round(ai.pressure or 0,2),ai.near_count or 0} end
    end
    local width,height=window.get_size()
    emit(nil,st,"CAP",{ph=race.phase,k=rows,a=ais,width=width,height=height,frame=st.frame})
end
local function place_fix(st,session,kart,mode)
    local track=session.track
    local node,left=kart.track_node or 1,mode.ahead
    local count=#track.points
    while left>0 do local p=track.points[node];left=left-p.length;node=node%count+1 end
    local p=track.points[node]
    local side=vmath.vector3(math.cos(p.yaw),0,-math.sin(p.yaw))
    st.fix_eye=vmath.vector3(p.x,(p.y or 0)+mode.h,p.z)+side*mode.lat
    st.fix_aim=vmath.vector3(kart.x,kart.y+.9,kart.z)
end
local function look(eye,target,fov)
    local view=vmath.matrix4_look_at(eye,target,vmath.vector3(0,1,0))
    go.set_position(eye,"/camera")
    go.set_rotation(vmath.quat_matrix4(vmath.inv(view)),"/camera")
    go.set("/camera#camera","fov",math.rad(fov))
end
local function rig_world(kart,o)
    local c,s=math.cos(kart.yaw),math.sin(kart.yaw)
    return vmath.vector3(kart.x+o[1]*c+o[3]*s,kart.y-.28+o[2],kart.z-o[1]*s+o[3]*c)
end
function M.step(self,session,dt)
    local st=self.devcap
    if M.mote_urls and session.race.phase=="racing" and session.race.elapsed>=2.0 then
        for _,url in ipairs(M.mote_urls) do particlefx.play(url) end
        M.mote_urls=nil
    end
    if not st or st.session~=session then return false end
    st.frame=(st.frame or 0)+1
    local race=session.race
    if st.log and race.phase~="ready" and race.phase~="countdown" and race.elapsed>=st.next_sample then
        st.next_sample=race.elapsed+.1
        sample(st,session)
    end
    if st.fx and race.phase=="racing" and not race.paused and race.elapsed>=st.next_fx then
        st.next_fx=race.elapsed+.5
        fx_sample(st,self,session)
    end
    if not st.active then return false end
    local now=race.phase=="racing" and race.elapsed or race.phase=="finished" and 1e9 or 0
    while st.plan[st.index+1] and now>=st.plan[st.index+1].t do
        st.index=st.index+1
        local entry=st.plan[st.index]
        st.mode,st.mode_name,st.shot_start=entry.mode,entry.text,race.elapsed
        if entry.target then
            local id=tonumber(entry.target)
            if not id then for i,e in ipairs(session.entries) do if e.driver==entry.target then id=i end end end
            assert(id and session.karts[id],"devcap: unknown target "..tostring(entry.target))
            st.target=id
        end
        if st.uses_targets then session.devcap_target=st.target end
        local kart=session.karts[st.target]
        if entry.target then self.camera=chase.new();self.cameras[1]=self.camera end
        if st.mode.kind=="chase" then
            self.camera=chase.new();self.cameras[1]=self.camera
            local merged={};for k,v in pairs(session.world.camera or {}) do merged[k]=v end
            for k,v in pairs(st.mode) do if k~="kind" then merged[k]=v end end
            st.config=merged
        elseif st.mode.kind=="fix" then place_fix(st,session,kart,st.mode) end
        emit(nil,st,"CAPCAM",{mode=entry.text,target=st.target})
    end
    if st.index==0 then return false end
    local mode,kart=st.mode,session.karts[st.target]
    if mode.kind=="chase" then
        chase.step(self.cameras[1],kart,dt,st.config)
    elseif mode.kind=="rig" then
        look(rig_world(kart,mode.rig.o),rig_world(kart,mode.rig.t),mode.rig.fov)
    elseif mode.kind=="orbit" then
        local a=mode.a0+mode.speed*(race.elapsed-st.shot_start)
        look(rig_world(kart,{mode.r*math.sin(a),mode.h,mode.r*math.cos(a)}),rig_world(kart,{0,.9,0}),mode.fov)
    elseif mode.kind=="fix" then
        local aim=vmath.vector3(kart.x+(kart.vx or 0)*.12,kart.y+.9,kart.z+(kart.vz or 0)*.12)
        st.fix_aim=vmath.lerp(1-math.exp(-12*dt),st.fix_aim,aim)
        look(st.fix_eye,st.fix_aim,mode.fov)
    end
    return true
end
return M
