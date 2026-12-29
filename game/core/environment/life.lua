local native=require "game.core.environment.native_animation"
local motion=require "game.core.environment.motion"
local presentation=require "game.core.audio.presentation"
local gimmicks=require "game.core.track.gimmicks"
local fx=require "game.core.environment.fx"
local cheer=require "game.core.environment.cheer"
local crowd=require "game.core.environment.crowd"
local viewers=require "game.core.environment.viewers"
local comfort=require "game.core.environment.comfort"
local quality=require "game.render.quality"
local scratch=require "game.core.scratch"
local vector3,vector4=scratch.vector3,scratch.vector4        -- one reused vector each: only as the argument of the next engine call
local WHITE={1,1,1}
-- The two colours of a prop's model are only sent when they changed: every go.set of a component property leaves about 90 bytes of garbage in the engine binding, and most props keep theirs for seconds.
local function light(item,energy,pulse,unlit,solo)
    if energy==item.light_e and pulse==item.light_p and solo==item.light_s then return end          -- (`unlit` never changes for a prop)
    item.light_e,item.light_p,item.light_s=energy,pulse,solo
    go.set(item.model,"concert",vector4(energy,pulse,unlit,solo))
end
local function tint(item,r,g,b)
    if r==item.tint_r and g==item.tint_g and b==item.tint_b then return end
    item.tint_r,item.tint_g,item.tint_b=r,g,b
    go.set(item.model,"tint",vector4(r,g,b,1))
end
local visual=require("game.content.foundation.weather").visual
local M={}
local atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local function rotation(axis,angle)
    if axis=="x" then return vmath.quat_rotation_x(angle) end
    if axis=="z" then return vmath.quat_rotation_z(angle) end
    return vmath.quat_rotation_y(angle)
end
-- Entries the quality settings may thin out or slow down; gameplay machines (presses, gates, lamps) are never touched.
local FIRE={["flame-big"]=true,["flame-core"]=true,["flame-riot"]=true,["flame-riot-core"]=true,["ember-riot"]=true}
-- Decorative machinery (gears, fans, manipulator arms): the quality tier's `deco` share of them runs, the rest stays out of view.
local DECO={["gear-wheel"]=true,["fan-rotor"]=true,["robot-arm"]=true,["cath-bat-flock"]=true,
    -- Thunderforge background life: cranes slew, lava breathes, a train, a cart and the cableway gondola shuttle, the pit crew turns (an entry's `deco_rank` says from which tier on it runs: see quality_presets `deco`)
    ["tf-far-crane"]=true,["tf-lava-pool-a"]=true,["tf-lava-pool-b"]=true,["tf-cargo-train"]=true,["tf-ingot-cart"]=true,["tf-cable-car"]=true,["vent-rotor"]=true,["tf-pit-crew-a"]=true,["tf-pit-crew-b"]=true,
    -- Razorline Riot: the far cranes slew, the pit crew turns toward the lane
    ["riot-far-crane"]=true,["riot-pit-crew-a"]=true,["riot-pit-crew-b"]=true}
function M.class(asset)
    if FIRE[asset] then return "fire" end
    if DECO[asset] then return "deco" end
    if asset and asset:find("^tf%-bolt") then return "storm" end
    if asset and asset:find("^crowd%-") then return "crowd" end
end
-- The banners (Sprint 3, AP-18): the cloth on a pole that sweeps (`riot-flag-*`, `cath-flag-*`, `ff-flag-*`); they answer the arena's swell with a wider, quicker sweep (cheer.lua `flutter`). Not a class: they are never
-- thinned, hidden or put to a quality share, only their native sweep is told how wide to go.
-- The reach of the classed props (fire, deco, storm, crowd) is 280 m times the tier's `prop_distance`. Sprint 3 AP-19: a prop does not pop out at that distance any more: its size runs from 1 to 0 over the last
-- LOD_BAND metres (smoothstep), and the size it shows moves toward that target by at most LOD_RATE per second (a quality tier or an AUTO pressure step changes the reach of a whole ring of props at once:
-- they shrink away in a quarter of a second instead of vanishing in one frame). A prop below LOD_OFF is hidden (scale .001) and its model disabled (G09: a tiny model is still drawn, with every vertex). The distance is the one to the NEAREST human kart (viewers.lua).
local LOD_BAND,LOD_RATE,LOD_OFF=30,4,.02
function M.banner(asset) return asset~=nil and asset:find("%-flag%-")~=nil end
-- A banner's flutter (cheer.lua `flutter`): a second, quicker sway ON TOP of its own native sweep, turned on the banner's stationary pivot. The sweep's animation is never restarted or touched (a first version that
-- widened it restarted the native animation at every step and reversed a banner that was on its way up: the engine's CAPSWAY probe showed the kink), so the sum of the two is smooth by construction.
-- The extra sway runs at 2.3 times the banner's own rate (never above ~2 Hz) and its size is the flutter times the banner's own amplitude; with no flutter the pivot is put back once.
local FLUTTER_RATE=2.3
local function flutter_sway(item,flutter,time)
    local c=item.config.environment_animation
    if flutter>0 then
        local extra=flutter*(c.amplitude or .4)*math.sin(((c.speed or 1)*FLUTTER_RATE*time+(c.phase or 0))*math.pi*2)
        go.set_rotation(item.base*vmath.quat_rotation_y(extra),item.pivot)
        item.fluttering=true
    elseif item.fluttering then
        go.set_rotation(item.base,item.pivot)
        item.fluttering=false
    end
end
M.comfort_probe=nil    -- development only (game/main/devcap.lua, racing.cap_comfort=1): function(state, session, dt) once per frame, to see what the accessibility settings really do to the decorative effects
M.lod_probe=nil         -- development only (game/main/devcap.lua, racing.cap_lod=1): function(state, session, dt) once per frame, to count how the classed props change size
M.sway_probe=nil        -- development only (game/main/devcap.lua, racing.cap_sway=1): function(state, session) once per frame, to sample how the banners really move
function M.new(config,fog,weather,extras)
    local state={objects={},time=0,fx=fx.new(config,nil,weather,extras),cheer=cheer.new()}
    -- development only (racing.cap_lod_hard=1, inert in a release): the hard pop of before AP-19 in the SAME build, for A/B runs of the LOD (tools/vfx_lod_probe.py)
    state.hard_lod=require("game.core.build_info").dev_config("racing.cap_lod_hard","0")=="1"
    for _,entry in ipairs(config or {}) do
        local p=entry.position
        local base=vmath.quat_rotation_y(entry.yaw or 0)
        if entry.pitch then base=base*vmath.quat_rotation_x(entry.pitch) end           -- a plate that lies on a grade (Iron Chorus Hot Grates): + tips the model's +z end down
        if entry.roll then base=base*vmath.quat_rotation_z(entry.roll) end             -- a part that lies on a grade across its own x (Iron Chorus Scaffold Sweeps, I01-T11): + lifts the model's +x end
        local id=factory.create(entry.factory,vmath.vector3(p[1],p[2],p[3]),base)
        if entry.scale then go.set_scale(entry.scale,id) end             -- native animations (sweeps, rotations) never set it: a big crane keeps its size
        local model=msg.url(nil,id,"model")
        local steamy=entry.environment_animation and entry.environment_animation.steam          -- the steam field has its own material (game/render/steam.material): no fog colour, no tint, no glow
        if not entry.sky and not steamy then go.set(model,"fog_color",fog) end
        -- `deco_rank` (0..1) fixes where an entry sits in the quality tier's `deco` share: the big motions (cranes) have a low rank and run from the lowest tier that has any, the small ones a high one
        local c=entry.environment_animation
        -- A hazard's own parts (a flame jet, a lamp, a press ram) follow its timeline and are never thinned out by the quality tier: the trap must look the same on every tier.
        local item={id=id,model=model,config=entry,base=base,class=not (c and c.type=="timed") and M.class(entry.asset) or nil,banner=M.banner(entry.asset),rank=entry.deco_rank or ((p[1]*7.13+p[3]*3.71)%1)}
        if c and native.types[c.type] and item.class~="crowd" and sys.get_config_string("racing.native_animation","1")=="1" then
            item.native={running=false}
            if c.type=="rotate" or c.type=="sweep" then
                item.pivot=factory.create("#animation_pivot_factory",vmath.vector3(p[1],p[2],p[3]),base)
                go.set_parent(id,item.pivot,false)
                go.set_position(vmath.vector3(),id);go.set_rotation(vmath.quat(),id)
            end
        end
        if c and c.fall then
            -- a falling block sheds dust where it hangs when it starts to shake and bursts it on the road when it lands (one-shot emitters, played on the stage changes)
            local function emitter(x,y,z,scale) local e=factory.create("#fx_dust",vmath.vector3(x,y,z),nil,nil,scale);local url=msg.url(nil,e,"fx");particlefx.stop(url);return url,e end
            item.dust_high,item.dust_high_id=emitter(p[1],p[2]+(c.dust or (c.travel or 8)-1.5),p[3],.7)          -- `dust`: its height where the block hangs lower than the edge that sheds it
            item.dust_low,item.dust_low_id=emitter(p[1],p[2]+.4,p[3],1.5)
        end
        state.objects[#state.objects+1]=item
    end
    state.crowd=crowd.new(state.objects)        -- the crowd blocks answer a few events by groups (Sprint 3, AP-17)
    return state
end
function M.reset(state)
    state.time=0
    cheer.reset(state.cheer)
    crowd.reset(state.crowd)
    fx.reset(state.fx)
    for _,item in ipairs(state.objects) do
        item.angle=nil;item.turned=nil;native.reset(item)
        item.stage=nil;item.clock=nil
        item.lod=nil;item.banded=nil              -- (AP-19) a restart takes the distance as it is: no prop shrinks or grows into place
        if item.fluttering and item.pivot then go.set_rotation(item.base,item.pivot) end
        item.fluttering=nil
        if item.dust_high then particlefx.stop(item.dust_high,{clear=true});particlefx.stop(item.dust_low,{clear=true}) end
    end
end
function M.step(state,session,dt)
    local paused=session.race.paused
    if not paused then state.time=state.time+dt end
    fx.step(state.fx,session,dt)
    cheer.step(state.cheer,session,dt)         -- the arena's swell (AP-12), before anything reads the energy
    if not paused then crowd.step(state.crowd,session,dt,state.time) end
    local energy,solo,pulse,beat=presentation.values(session)
    pulse=math.floor(pulse*16+.5)/16                -- in steps of 1/16 (one percent of a glow at most): the tail of a beat then changes nothing for half of its length
    local flash=comfort.flash_scale()               -- (AP-20) 1, or the share of a decorative flash that REDUCED STAGE FLASHES leaves
    local flutter=cheer.flutter(session)            -- how much wider the banners sweep while the arena cheers (AP-18): 0 on a track without the profile
    -- the crowd does not take the swell with the rest of the arena: it has its own group reactions (AP-17)
    local crowd_energy,crowd_solo=energy,solo
    if session.cheer and session.cheer>0 then crowd_energy,crowd_solo=presentation.values(session,true) end
    local q=quality.current()
    crowd.move(session,paused and 0 or dt,session.world.music.bpm,crowd_energy,q.crowd)       -- what the spectators' own movement follows (game/render/crowd.vp), and how many of them the quality tier shows
    local views,nviews=viewers.list(session,state.viewers)           -- the karts a camera looks at: one in single player, both in co-op (AP-19)
    state.viewers=views
    local focus=views[1] or session.karts[1]
    -- Crowd animation runs at the quality's update rate (a beat of the crowd needs no more than 30 Hz).
    state.crowd_clock=(state.crowd_clock or 0)+dt
    local crowd_due=state.crowd_clock>=1/q.crowd_rate
    if crowd_due then state.crowd_clock=0 end
    local reach_d=280*q.prop_distance
    local reach=reach_d*reach_d
    local band=state.hard_lod and 1e-3 or math.min(LOD_BAND,reach_d*.2)
    local inner=(reach_d-band)^2
    local ease=state.hard_lod and 1 or math.min(1,dt*LOD_RATE)
    -- The pit crew is a crew, not a statue: while a kart sits at a bay under service, the crew props near
    -- that bay work faster (the same sway, the same place, quicker hands - pit/manager.lua's service clock
    -- is the only truth; a missing prop never delays a service).
    local crews
    for _,k in ipairs(session.karts) do
        local m=k.pit
        if m and m.state=="PIT_SERVICING" then crews=crews or {} ; crews[#crews+1]={x=k.x,z=k.z} end
    end
    -- Lightning belongs to the storm: with the weather system on, the bolts only strike once the rain is heavy (more of them the heavier it gets).
    local storm=1
    local weather=session.weather
    if weather and weather.enabled then storm=math.max(0,math.min(1,(weather.rain_intensity-visual.storm_from)/visual.storm_span)) end
    for _,item in ipairs(state.objects) do
        local entry=item.config; local p=entry.position; local c=entry.environment_animation
        local skip=false
        local lod=1                                   -- how big the prop shows right now, 0..1 (only the classed props are ever below 1)
        if item.class then
            local d2
            if nviews==1 then local dx,dz=p[1]-focus.x,p[3]-focus.z;d2=dx*dx+dz*dz      -- (the common case, one human: no call)
            else d2=viewers.d2(views,nviews,p[1],p[3]) end
            local density=item.class=="crowd" and 1 or item.class=="deco" and (q.deco or 1) or item.class=="storm" and (q.storm or 1)*storm or q.fire
            local target=0
            if item.rank<=density then
                if d2<=inner then target=1
                elseif d2<reach then local t=(reach_d-math.sqrt(d2))/band;target=t*t*(3-2*t) end
            end
            local current=item.lod or target            -- the first frame takes the target as it is: a prop that starts far away never "appears"
            if current<target then current=math.min(target,current+ease) elseif current>target then current=math.max(target,current-ease) end
            item.lod=current
            lod=current
            if current<=LOD_OFF then
                skip=true
                lod=0
                if not item.hidden then item.hidden=true;go.set_scale(.001,item.id);msg.post(item.model,"disable") end
            else
                -- (native animations never set the scale: a prop that is in the band, or has just left it or come back, gets its size here; the others multiply their own size by `lod` below)
                if item.hidden or current<1 or item.banded then go.set_scale((entry.scale or 1)*current,item.id) end
                if item.hidden then msg.post(item.model,"enable");item.dark=nil end
                item.banded=current<1
                item.hidden=false
                skip=item.class=="crowd" and not crowd_due
            end
        end
        -- A paused race must still reach native animations (they are cancelled by native.step), so only running frames may skip them.
        if skip and not (item.native and paused) then
        elseif item.class=="crowd" then
            -- The stand stands: every spectator moves on their own in game/render/crowd.vp (the music, the kart that passes). Only the reaction to an event of the race is per block, sent when it changes.
            if not paused then
                local boost=crowd.boost(state.crowd,item,state.time)
                local react=math.floor((boost-1)*16+.5)/16
                if react~=(item.react or 0) then item.react=react;go.set(item.model,"crowd_react",vmath.vector4(react,0,0,0)) end
                light(item,entry.group=="solo" and crowd_solo or crowd_energy,pulse,entry.unlit and 1 or 0,solo)
            end
        elseif item.native then
            local e=entry.group=="solo" and solo or energy
            -- only DECORATION is ever dimmed: the lightning bolts (class storm) and the beat-pulsing flames (class fire); a lamp, a beacon or any warning has no class and gets 1
            local decorative=item.class=="storm" or item.class=="fire" and c.type=="pulse"
            native.step(item,paused,e,session.world.music.bpm,decorative and flash or 1)
            -- (Sprint 6 T04-T16) A lightning bolt is lit for 4.5 % of its cycle and its sheet is BLACK for the rest: it hung as a dark crack in the rain sky. Its model is off until it strikes (the blink runs on, so
            -- the rhythm and the peak are the same); `dark` is nil whenever the reach above has switched the model on.
            if item.class=="storm" and not paused then
                local dark=go.get(item.model,"tint").x<=.02
                if dark~=item.dark then item.dark=dark;msg.post(item.model,dark and "disable" or "enable") end
            end
            if item.banner and item.pivot then flutter_sway(item,flutter,state.time) end          -- (a paused race has no clock and no swell moving: the same rotation again)
            if not paused then light(item,e,pulse,entry.unlit and 1 or 0,solo) end
        elseif c and c.type=="timed" then
            -- Visuals sample the same pure race-clock functions as the gameplay gimmicks.
            local track=session.track
            local t=session.clock.time
            if c.hazard then
                -- the hazard of this prop: looked up once per list of hazards
                local hazards=track.timed_hazards
                if item.hazards~=hazards then
                    item.hazards,item.hazard=hazards,nil
                    for _,h in ipairs(hazards or {}) do if h.id==c.hazard then item.hazard=h;break end end
                end
                do
                    local h=item.hazard
                    if h then
                        -- axis z (default): slide along the visual's facing; x: sideways; y: up/down (presses).
                        -- `travel` overrides the stroke length, `sign` flips direction (presses move down).
                        -- `lamp` lights the visual while the hazard telegraphs or is out; `fixed` keeps it in place.
                        -- `swing` turns the visual about its own axis (default x) by the pendulum angle of a swing hazard (the origin of the model is the pivot).
                        -- `fall` is a loose block: it hangs `travel` m above its resting place, shakes while the hazard telegraphs, drops on the strike, lies there and crumbles on the retract.
                        -- `shadow` is the warning patch under it: it grows during the telegraph and vanishes with the block. `grow` stretches a visual along its facing with the extension (flame jets);
                        -- with `up` it stretches upward instead (steam columns, arcs of a `burst` hazard).
                        if c.swing then
                            -- a sweep (I01-T11) turns its truss about y by the sweep angle; `sign` = the hazard's side, so the truss swings toward the middle of the road
                            -- a windsock (T04-T06, the wind of the Stormwalk Connector) hangs from its hinge and lifts with the same angle
                            local angle=h.kind=="swing" and gimmicks.swing_angle(h,t) or gimmicks.sweep_angle(h,t)
                            go.set_rotation(item.base*rotation(c.axis or "x",angle*(c.sign or 1)),item.id)
                            -- with `lamp` the visual also carries the state of its hazard (the hot parts of a Hammer Sweeper, Sprint 6 T04-T11, a layer of their own on the iron): cold while it is parked, it heats
                            -- up through the telegraph from dull red to orange, stays hot while it is out and cools as it swings back
                            if c.lamp and h.telegraph then
                                local stage,u=gimmicks.stage(h,t)
                                local level=stage=="idle" and .05 or stage=="telegraph" and .15+.85*u or stage=="retract" and 1-.8*u or 1
                                local warm=stage=="telegraph" and .25+.75*u or 1
                                tint(item,level,level*warm,level*warm)
                                light(item,energy,pulse,1,solo)
                            end
                        elseif h.kind=="swing" and not h.telegraph then
                            -- (Sprint 6 C03-T09) the warnings of a FREE pendulum, the bell of the Cathedral Circuit: it has no telegraph, so its beacon and its shadow patch follow where the bell is.
                            -- `lamp`: lit while the bell is low enough to hit and for `lead` seconds before (gimmicks.swing_warning), dark through the cooldown.
                            -- `shadow`: the patch of its footprint on the road, riding straight under the bell (gimmicks.swing_ground): a third of its size while the bell is high, full size from the moment it
                            -- can hurt (the footprint is the reach of the bell plus the radius of a kart); `pitch` of the entry lays it on the grade of the road.
                            if c.lamp then
                                if entry.scale and not item.scaled then item.scaled=true;go.set_scale(entry.scale,item.id) end
                                local level=gimmicks.swing_warning(h,t) and 1 or .12
                                tint(item,level,level,level)
                                light(item,energy,pulse,1,solo)
                            elseif c.shadow then
                                local x,y,z=gimmicks.swing_ground(track,h,t)
                                local low,high=h.pivot-h.arm-h.drop,h.pivot-h.arm*math.cos(h.amplitude)-h.drop
                                local size=.3+.7*math.min(1,gimmicks.swing_nearness(h,t)/((high-(h.clear or 1.4))/(high-low)))
                                go.set_position(vector3(x,y+(c.lift or .04),z),item.id)
                                go.set_scale(size*(entry.scale or 1),item.id)
                            end
                        else
                            local phase,lit=gimmicks.piston(h,t)
                            local gone=h.brittle and gimmicks.broken(session,h,t)          -- (F05-T11) seconds since a kart smashed the ice of this cycle: its parts show that the zone is free
                            if c.lamp then
                                if entry.scale and not item.scaled then item.scaled=true;go.set_scale(entry.scale,item.id) end
                                local level=(lit or phase>.02) and not gone and 1 or .12
                                local warm=1          -- green and blue of the tint relative to red: 1 keeps the model's own colour
                                -- `glow` (a hot grate's ember bed, Sprint 6 I01-T10): cold through the cooldown, a dull RED pulse that grows through the warning (the green and blue of the
                                -- tint held at .25, so it reads as a different colour from the live heat, not only darker: the orange glow saturates at half level), full orange heat while
                                -- live, then it cools
                                if c.glow then
                                    local stage,u=gimmicks.stage(h,t)
                                    if stage=="idle" then level=.05
                                    elseif stage=="telegraph" then level=.30+.40*u+.18*math.sin(u*h.telegraph*math.pi*2*3);warm=.25
                                    elseif stage=="retract" then level=1-.95*u
                                    else level=1 end
                                end
                                tint(item,level,level*warm,level*warm)
                                light(item,energy,pulse,1,solo)
                            end
                            if c.fall then
                                local stage,u=gimmicks.stage(h,t)
                                if stage~=item.stage then
                                    item.stage=stage
                                    local dx,dz=p[1]-focus.x,p[3]-focus.z
                                    if dx*dx+dz*dz<160*160 then
                                        -- (Sprint 3, AP-16 follow-up) the dust effect has ONE emitter whose sprites face along the object's +Z (fx_dust: PARTICLE_ORIENTATION_DEFAULT): from the side they are edge-on lines, so the
                                        -- object is turned to face the followed kart before the play (the same turn as the steam puffs of game/core/environment/fx.lua)
                                        -- (development only: racing.cap_dust_face=0 leaves the turn out, for same-build A/B films; inert in a release build)
                                        local face=require("game.core.build_info").dev_config("racing.cap_dust_face","1")~="0"
                                        local yaw=vmath.quat_rotation_y(atan2(focus.x-p[1],focus.z-p[3]))
                                        if stage=="telegraph" then
                                            if face then go.set_rotation(yaw,item.dust_high_id) end
                                            particlefx.play(item.dust_high)
                                        elseif stage=="extended" then
                                            if face then go.set_rotation(yaw,item.dust_low_id) end
                                            particlefx.play(item.dust_low)
                                        end
                                    end
                                end
                                local top=p[2]+(c.travel or 8)
                                local x,y,z,size=p[1],top,p[3],1
                                if stage=="idle" then size=math.min(1,.15+u*3.6)
                                elseif stage=="telegraph" then
                                    local shake=.05+.1*u
                                    x,z=x+math.sin(t*47)*shake,z+math.cos(t*39)*shake
                                elseif stage=="strike" then y=top-(c.travel or 8)*u*u
                                elseif stage=="extended" then y=p[2]
                                else y,size=p[2]-.3*u,math.max(.001,1-u) end
                                if gone then size=math.max(.001,size*(1-gone/.18)) end          -- smashed: it goes to pieces within a fifth of a second (the chips: feedback/strikes.lua)
                                go.set_position(vector3(x,y,z),item.id)
                                go.set_scale(size*(entry.scale or 1),item.id)
                            elseif c.shadow then
                                local stage,u=gimmicks.stage(h,t)
                                local size=gone and .001 or stage=="telegraph" and .25+.75*u or (stage=="strike" or stage=="extended") and 1 or stage=="retract" and 1-u or .001
                                go.set_scale(math.max(.001,size)*(entry.scale or 1),item.id)
                            elseif c.steam then
                                -- `steam` (the Steam Vents, Sprint 6 T04-T10): a GPU field of soft puffs (game/render/steam.vp; the gusts of the Ice Bridge Winds and the Cinder Drifts, spindrift.vp and cinders.vp, take the same two uniforms) that needs nothing but the clock of its hazard: thin wisps through the telegraph, the
                                -- blast from the strike to the end of the hold, then what hangs there tears apart and is gone. Every tier shows it (it is a warning), a low one with fewer puffs.
                                local begins=h.period-h.strike-h.extended-h.retract
                                if not item.steam_run then item.steam_run,item.steam_cfg=vmath.vector4(0,h.period,begins,begins+h.strike+h.extended),vmath.vector4(-1,1,begins-h.telegraph,0) end
                                item.steam_run.x=t-(h.offset or 0);go.set(item.model,"steam_run",item.steam_run)
                                local density=math.max(.6,math.min(1,q.particles or 1))
                                if density~=item.steam_cfg.x then item.steam_cfg.x=density;go.set(item.model,"steam_cfg",item.steam_cfg) end
                            elseif c.grow then
                                if entry.unlit and not item.unlit_set then item.unlit_set=true;go.set(item.model,"concert",vmath.vector4(0,0,1,0)) end          -- a flame column is unlit like every other flame
                                -- `fill` = n (the core of a Thunder Coil, Sprint 6 T04-T09): the column does not follow the extension but fills in n steps through the telegraph, at full width
                                if c.fill then phase=gone and 0 or gimmicks.fill(h,t,c.fill) end
                                local length=math.max(c.min or .001,phase)*(c.travel or h.reach)
                                local width=c.fill and 1 or .6+.4*phase
                                if c.hide and phase<=0 then width=.001 end          -- `hide`: nothing of it stays on the road while the hazard rests (a column stretched to nothing is still a flat pattern)
                                local height=width
                                -- `settle` (the ash of a Cinder Drift, Sprint 6 F05-T12): on the retract it does not run back, it stays where it lies and thins out into the bed
                                if c.settle then local stage,u=gimmicks.stage(h,t);if stage=="retract" then length,width,height=(c.travel or h.reach),1,math.max(.001,1-u) end end
                                -- `ldr` (the steam of Frostfire Run, Sprint 6 F05-T14): its paint is dark, the emissive gain of the float scene target makes it white. A quality tier without that target
                                -- (PERFORMANCE, LOW) gets the brightness from the tint instead, or the steam looks like a pile of grey rock
                                if c.ldr then local k=q.hdr and 1 or c.ldr;tint(item,k,k,k) end
                                local s=entry.scale or 1
                                -- `up`: the visual is a column (a steam jet, an arc) that rises from the floor instead of running along its facing
                                if c.up then go.set_scale(vector3(width*s,length*s,width*s),item.id)
                                else go.set_scale(vector3(width*s,height*s,length*s),item.id) end
                            elseif c.judder then
                                -- `judder` (a Forge Grate's plate, Sprint 6 I01-T12): still through the cooldown, a tremble that grows to 2 cm while the grate warns, a 5 cm shake while it is live,
                                -- settling on the retract. Only the position moves and only upward (the plate never sinks into the road); the rotation is the entry's own.
                                local stage,u=gimmicks.stage(h,t)
                                local a=stage=="telegraph" and .02*u or (stage=="strike" or stage=="extended") and .05 or stage=="retract" and .05*(1-u) or 0
                                go.set_position(vector3(p[1]+math.sin(t*53)*a*.4,p[2]+a*(.5+.5*math.sin(t*71)),p[3]+math.cos(t*61)*a*.4),item.id)
                            elseif not c.fixed then
                                local extension=phase*(c.travel or h.reach)*(c.sign or 1)
                                local yaw=entry.yaw or 0
                                if c.axis=="y" then go.set_position(vector3(p[1],p[2]+extension,p[3]),item.id)
                                elseif c.axis=="x" then go.set_position(vector3(p[1]+math.cos(yaw)*extension,p[2],p[3]-math.sin(yaw)*extension),item.id)
                                else go.set_position(vector3(p[1]+math.sin(yaw)*extension,p[2],p[3]+math.cos(yaw)*extension),item.id) end
                            end
                        end
                    end
                end
            elseif c.lane then
                for _,lane in ipairs(track.pulse_lanes or {}) do
                    if lane.id==c.lane then
                        local level=gimmicks.lane_active(lane,beat) and 1 or .1
                        tint(item,level,level,level)
                        light(item,energy,pulse,1,solo)
                    end
                end
            end
        elseif c and not paused then
            local e=entry.group=="solo" and solo or energy
            if c.cheer then e=e+motion.cheer(c,math.sqrt(viewers.d2(views,nviews,p[1],p[3]))) end          -- crowds jump and flames flare as the kart passes
            -- The pit crew works while a bay serves: the same sway, quicker hands (item's own clock, so a
            -- rate change never snaps the phase; the machine, not the prop, owns the service).
            local clock=state.time
            if crews and entry.asset and entry.asset:find("pit%-crew") then
                local working
                for _,station in ipairs(crews) do
                    local dx,dz=p[1]-station.x,p[3]-station.z
                    if dx*dx+dz*dz<196 then working=true;break end
                end
                item.clock=(item.clock or state.time)+dt*(working and 2.4 or 1)
                clock=item.clock
            end
            local angle,offset,intensity,scale,squash=motion.sample(c,clock,beat,e)
            if c.type=="rotate" then
                local rate=(c.speed or 1)*(1+(c.music_gain or 0)*e)
                if c.bpm_sync then rate=rate*session.world.music.bpm/60 end
                item.angle=((item.angle or c.phase or 0)+dt*rate)%(math.pi*2)
                angle=item.angle
            end
            local axis=c.axis or "y"
            if angle~=item.turned then item.turned=angle;go.set_rotation(item.base*rotation(axis,angle),item.id) end          -- (a flame or a crowd block never turns)
            -- `local_axis`: an oscillation along the prop's own x (across) or z (along its facing) instead of the world axes: a gantry crane rolling on rails that run across its span.
            local ox,oy,oz=0,0,0
            if axis=="y" then oy=offset
            elseif c.local_axis then
                local yaw=entry.yaw or 0
                if axis=="z" then ox,oz=math.sin(yaw)*offset,math.cos(yaw)*offset else ox,oz=math.cos(yaw)*offset,-math.sin(yaw)*offset end
            elseif axis=="x" then ox=offset else oz=offset end
            local size=(entry.scale or 1)*scale*lod
            if intensity<=0 then size=.001 end
            -- the flame towers flare with the arena's swell (AP-12); 1 on every other class and without a reaction
            local boost=cheer.boost(session,item.class)
            if boost~=1 and c.type=="flicker" then size=size*boost end
            go.set_position(vector3(p[1]+ox,p[2]+oy,p[3]+oz),item.id)
            if c.type=="flicker" then go.set_scale(vector3(size*squash,size,size*squash),item.id) else go.set_scale(size,item.id) end
            local color=entry.tint or WHITE
            tint(item,color[1]*intensity,color[2]*intensity,color[3]*intensity)
            light(item,e,pulse,entry.unlit and 1 or 0,solo)
        elseif entry.scale then go.set_scale(entry.scale*lod,item.id) end
    end
    if M.sway_probe then M.sway_probe(state,session) end
    if M.lod_probe then M.lod_probe(state,session,dt) end
    if M.comfort_probe then M.comfort_probe(state,session,dt) end
end
return M
