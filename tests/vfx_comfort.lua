-- The effects' view of the accessibility settings (Sprint 3, AP-20; game/core/environment/comfort.lua, docs/engineering/vfx-sprint-3/07-accessibility.md): ONE adapter reads the three settings of Sprint 2, DECORATION
-- is reduced (the peak of the lightning bolts, the beat pulse of decorative flames, the density of the embers, smoke and sparks, the confetti), and what the player needs is never reduced (the signals of the cue gate,
-- obstacle feedback never below its weakest standard cue, warning lamps and beacons). Against the REAL adapter, the REAL preferences runtime and schema, the REAL gate with the REAL profiles, and the REAL life, fx and
-- effects code with the REAL entries of the tracks. Nothing here reads the music clock.
--   python3 tools/validation/run_lua.py tests/vfx_comfort.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,quat_rotation_z=function(a) return quat(0,a) end,
    quat=function() return quat(0,0) end,vector=function(t) return t end}
msg={url=function(_,id) return id end,post=function() end}
-- the engine as far as the code uses it
local animations,cancels={}, {}
local engine_tint=0                                      -- the colour the engine's animation has reached (the code reads it back for the lightning bolts)
go={PLAYBACK_ONCE_FORWARD=1,PLAYBACK_LOOP_FORWARD=2,PLAYBACK_LOOP_PINGPONG=3,EASING_LINEAR=1,EASING_INOUTSINE=2,
    get=function(_,property) if property=="tint" then return vec(engine_tint,engine_tint,engine_tint,1) end return 0 end,set=function() end,set_position=function() end,set_rotation=function() end,set_parent=function() end,set_scale=function() end,
    animate=function(target,property,playback,to,easing,duration,delay,callback) animations[#animations+1]={target=target,property=property,playback=playback,to=to,easing=easing,duration=duration,callback=callback} end,
    cancel_animations=function(target) cancels[#cancels+1]=target end}
local creates=0
factory={create=function(url,pos) creates=creates+1;return {url=url,x=pos and pos.x,z=pos and pos.z} end}
local plays,stops={}, {}
particlefx={play=function(o) plays[#plays+1]=o;o.playing=true end,stop=function(o,opts) stops[#stops+1]={o=o,opts=opts};o.playing=false end,set_constant=function() end}
sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local comfort=require "game.core.environment.comfort"
local schema=require "game.core.preferences.schema"
local runtime=require "game.core.preferences.runtime"
local life=require "game.core.environment.life"
local fx=require "game.core.environment.fx"
local gate=require "game.core.feedback.gate"
local data=require "game.content.foundation.vfx"
local catalog=require "game.content.catalog"
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}
local KEYS={flashing="accessibility.reduced_flashing",motion="accessibility.reduced_motion",brightness="accessibility.reduced_brightness"}
-- a REAL profile of the preferences (the shape the menus write), with the settings the test turns on
local function profile_with(on)
    local p={preferences={}}
    for field,key in pairs(KEYS) do schema.set(p,key,on and on[field] or false) end
    return p
end
local function use(on) runtime.use(profile_with(on)) end

-- 1. The adapter: defaults and fallbacks leave the effects FULL; each setting is its own; the master switch is asked only when the schema has it.
do
    runtime.use(nil)
    check(not comfort.flashing() and not comfort.motion() and not comfort.brightness() and not comfort.calm(),"no profile at all: nothing is reduced")
    close(comfort.flash_scale(),1,0,"and a decorative flash keeps all of it");close(comfort.particle_share(),1,0,"and the decorative particles all of them")
    use({brightness=true});close(comfort.particle_share(),1,0,"REDUCED BRIGHT EFFECTS thins no particle (the render path dims what glows)");use(nil)
    use(nil)
    check(not comfort.flashing() and not comfort.motion() and not comfort.brightness(),"a default profile: nothing is reduced (the full effects are the standard)")
    use({flashing=true})
    check(comfort.flashing() and not comfort.motion() and not comfort.brightness() and comfort.calm(),"REDUCED STAGE FLASHES alone: flashes only")
    close(comfort.flash_scale(),comfort.FLASH,0,"the flash share");close(comfort.particle_share(),comfort.PARTICLES,0,"the decorative particles glow and move: either setting thins them (Sprint 2's calm())")
    use({motion=true})
    check(comfort.motion() and not comfort.flashing() and comfort.calm(),"REDUCED MOTION alone: motion only")
    close(comfort.particle_share(),comfort.PARTICLES,0,"the particle share");close(comfort.flash_scale(),1,0,"a flash that only changes in brightness is not touched by it")
    use({brightness=true})
    check(comfort.brightness() and not comfort.flashing() and not comfort.motion() and not comfort.calm(),"REDUCED BRIGHT EFFECTS alone: brightness only (the render path reads it, nothing of it here)")
    check(comfort.FLASH>0 and comfort.FLASH<1 and comfort.PARTICLES>0 and comfort.PARTICLES<1,"the shares are real reductions, and never zero (decoration stays visible)")
    -- the preferences module missing, or raising: the full effects
    local real=package.loaded["game.core.preferences.runtime"]
    package.loaded["game.core.preferences.runtime"]=nil
    package.preload["game.core.preferences.runtime"]=function() error("no preferences in this build") end
    check(not comfort.flashing() and not comfort.motion(),"no preferences module: nothing is reduced")
    package.preload["game.core.preferences.runtime"]=nil
    package.loaded["game.core.preferences.runtime"]={get=function() error("boom") end}
    check(not comfort.flashing() and not comfort.motion(),"a preferences module that raises: nothing is reduced")
    package.loaded["game.core.preferences.runtime"]={get=function() return "yes" end}
    check(not comfort.flashing(),"anything but `true` is not a reduction (no accidental truthiness)")
    package.loaded["game.core.preferences.runtime"]=real
    -- the override (tests, another front end)
    comfort.override({flashing=true})
    check(comfort.flashing() and not comfort.motion(),"an override names the settings it replaces")
    comfort.override({motion=false});use({motion=true})
    check(not comfort.motion(),"and wins over the preferences")
    comfort.override(nil)
    check(comfort.motion(),"taken away, the preferences speak again")
    -- the master switch: not in the schema today, so never asked, even if a module would answer true for any key
    local asked={}
    package.loaded["game.core.preferences.runtime"]={get=function(key) asked[key]=true;return true end}
    check(comfort.flashing() and comfort.motion(),"(the three keys themselves answer true here)")
    check(not asked[comfort.MASTER],"the master switch is not asked while the schema does not have it")
    package.loaded["game.core.preferences.runtime"]={get=function(key) asked[key]=true;return key==comfort.MASTER end}
    check(not comfort.flashing(),"a module that says true only for the master: without the key in the schema it counts for nothing")
    schema.by_id[comfort.MASTER]={id=comfort.MASTER}
    check(comfort.flashing() and comfort.motion() and comfort.brightness(),"once Sprint 2 adds the key and it is on, it counts as all three")
    schema.by_id[comfort.MASTER]=nil
    package.loaded["game.core.preferences.runtime"]=real
    use(nil)
end

-- 2. Decoration dims, warnings never: the lightning bolts (class storm) and the beat-pulsing flames (class fire, pulse) keep a share of their flash; every other native animation, above all the lamps, beacons and hazards, gets 1.
local function session_for(track,x,z)
    local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false,position=i} end
    local karts={};for i=1,12 do karts[i]={x=x+i*4,z=z,y=0,remix_time=0,grounded=true} end
    karts[1].x,karts[1].z=x,z
    return {track=track,race={paused=false,phase="racing",elapsed=20,drivers=drivers},humans={{entrant_id=1}},karts=karts,clock={time=0},
        world={environment={section_energy={chorus=.5},solo_energy={}},music={bpm=148}},section="chorus"}
end
local function run(state,s,frames) for _=1,frames or 1 do s.clock.time=s.clock.time+1/60;life.step(state,s,1/60) end end
local function peak_of(item)
    -- the newest animation of the item's tint that ends in a colour: a blink's `to` is its peak
    for k=#animations,1,-1 do
        local a=animations[k]
        if a.target==item.model and a.property=="tint" and type(a.to)=="table" and a.playback==go.PLAYBACK_LOOP_FORWARD then return a.to.x end
    end
end
do
    local id="machine_reign"
    local track=require(catalog.track(id).runtime_module)
    local entries=require(WORLD[id])
    local bolt
    for _,e in ipairs(entries) do if e.asset and e.asset:find("^tf%-bolt") then bolt=e;break end end
    local lamp                                      -- the Thunderforge warning beacon (timed hazard lamp): never dimmed
    for _,e in ipairs(entries) do if e.asset=="tf-beacon" then lamp=e;break end end
    check(bolt~=nil and lamp~=nil,"Thunderforge has lightning bolts and warning beacons")
    local function bolts_state()
        animations,cancels,creates={}, {},0
        local state=life.new({bolt},vmath.vector4(.3,.3,.4,1),nil,{})
        local item=state.objects[1]
        local s=session_for(track,bolt.position[1]+40,bolt.position[3])
        return state,item,s
    end
    use(nil)
    local state,item,s=bolts_state()
    run(state,s,3)
    check(item.class=="storm" and item.native~=nil,"a bolt is a storm prop with a native blink")
    local full=peak_of(item)
    check(full and full>0,"standard: the bolt flashes to a peak ("..tostring(full)..")")
    -- (Sprint 6 T04-T16) between two strikes the sheet is black: its model is off, and on only while it strikes; one message per change, none while the race is paused, and again right after it was out of reach
    do
        local real,posts=msg.post,{}
        msg.post=function(target,message) if target==item.model then posts[#posts+1]=message end end
        engine_tint=1;run(state,s,4);check(table.concat(posts," ")=="enable","a strike switches the bolt on once ("..table.concat(posts," ")..")")
        engine_tint=0;run(state,s,4);check(table.concat(posts," ")=="enable disable","after the strike it is off, not a black crack in the sky ("..table.concat(posts," ")..")")
        engine_tint=comfort.FLASH;run(state,s,4);check(posts[#posts]=="enable" and #posts==3,"a strike dimmed by REDUCED STAGE FLASHES is still shown")
        s.race.paused=true;engine_tint=0;run(state,s,4);check(#posts==3,"a paused race changes nothing");s.race.paused=false
        run(state,s,2);check(posts[#posts]=="disable","and it goes off when the race runs again")
        local x=s.karts[1].x;s.karts[1].x=x+5000;run(state,s,60);s.karts[1].x=x;posts={};run(state,s,60)
        check(posts[1]=="enable" and posts[#posts]=="disable" and #posts==2,"back in reach between two strikes: switched on by the reach and off again in the same frame ("..table.concat(posts," ")..")")
        msg.post=real
        animations,cancels={}, {};life.reset(state);run(state,s,3)
    end
    -- the setting turns on in the middle of the race: the bolt restarts with a dim peak (once), nothing is created
    local n_cancel,c0=#cancels,creates
    use({flashing=true})
    run(state,s,2)
    local dim=peak_of(item)
    close(dim/full,comfort.FLASH,1e-9,"REDUCED STAGE FLASHES: the bolt keeps "..comfort.FLASH.." of its peak")
    check(#cancels-n_cancel==1 and creates==c0,"the change restarts the bolt's animation once and creates nothing ("..(#cancels-n_cancel)..")")
    run(state,s,120)
    check(#cancels-n_cancel==1,"and then it stays: no restart while the setting stands")
    -- REDUCED MOTION and REDUCED BRIGHT EFFECTS do not dim a flash
    use({motion=true,brightness=true});run(state,s,2)
    close(peak_of(item)/full,1,1e-9,"motion and brightness settings leave the flash alone")
    -- the setting off again
    use({flashing=true});run(state,s,2);use(nil);run(state,s,2)
    close(peak_of(item)/full,1,1e-9,"turned off again: the full peak is back")
    -- a pause: the setting changes while the race is paused (the settings are reachable from the pause menu) and takes effect when the race runs again
    use({flashing=true});s.race.paused=true;run(state,s,5);s.race.paused=false;run(state,s,3)
    close(peak_of(item)/full,comfort.FLASH,1e-9,"changed while paused: dim as soon as the race runs")
    use(nil)
    -- a restart (the same race again) and a change of track: the setting is read again, nothing is remembered wrongly
    use({flashing=true})
    life.reset(state);run(state,s,3)
    close(peak_of(item)/full,comfort.FLASH,1e-9,"after a restart: still dim")
    local other=require(catalog.track("iron_chorus").runtime_module)
    local st2,it2,s2=bolts_state()                               -- a NEW life state (what a change of track makes): the setting is applied from the first frame
    run(st2,s2,3)
    close(peak_of(it2)/full,comfort.FLASH,1e-9,"a new track (a new life state): dim from the first frame")
    use(nil)
    -- the warning beacon of the track is not decoration: no class, never handed a dim, whatever is on
    animations,cancels={}, {}
    local st3=life.new({lamp},vmath.vector4(.3,.3,.4,1),nil,{})
    local lamp_item=st3.objects[1]
    local s3=session_for(track,lamp.position[1]+30,lamp.position[3])
    use({flashing=true,motion=true,brightness=true})
    run(st3,s3,5)
    check(lamp_item.class==nil and (lamp_item.native==nil or (lamp_item.native.dim or 1)==1),"a warning beacon: no class, never dimmed with every setting on")
    use(nil)
end
-- the other tracks: every native item that is dimmed is a bolt or a pulsing flame, and the Razorline beacons (blinking warning lamps) never are
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}) do
    local track=require(catalog.track(id).runtime_module)
    local entries=require(WORLD[id])
    animations,cancels={}, {}
    local state=life.new(entries,vmath.vector4(.3,.3,.4,1),nil,{})
    local spawn=track.points[track.spawns[1].node]
    local s=session_for(track,spawn.x,spawn.z)
    use({flashing=true,motion=true,brightness=true})
    run(state,s,30)
    local dimmed,seen=0,0
    for _,item in ipairs(state.objects) do
        local c=item.config.environment_animation
        if item.native then
            seen=seen+1
            local dim=item.native.dim or 1
            if dim~=1 then
                dimmed=dimmed+1
                check(item.class=="storm" or (item.class=="fire" and c.type=="pulse"),id..": "..tostring(item.config.asset).." is dimmed: it must be a bolt or a pulsing flame")
            end
            if (item.config.asset or ""):find("beacon") or (item.config.asset or ""):find("lamp") then check(dim==1,id..": a warning lamp is never dimmed") end
        end
    end
    check(seen>0,id..": native animations seen ("..seen..")")
    use(nil)
end
do
    -- the pulsing flames of Frostfire Run (class fire, pulse, beat clock): they breathe instead of throbbing
    local id="frostfire_run"
    local track=require(catalog.track(id).runtime_module)
    local flame
    for _,e in ipairs(require(WORLD[id])) do if e.asset=="flame-big" and e.environment_animation.type=="pulse" and e.environment_animation.bpm_sync then flame=e;break end end
    check(flame~=nil,"Frostfire Run has a beat-pulsing flame")
    local function swing()
        animations,cancels={}, {}
        local state=life.new({flame},vmath.vector4(.3,.3,.4,1),nil,{})
        local item=state.objects[1]
        local s=session_for(track,flame.position[1]+30,flame.position[3])
        run(state,s,3)
        for k=1,#animations do                                        -- the first leg of a pulse ends: its full range starts (the engine would call this)
            local a=animations[k]
            if a.callback then a.callback() end
        end
        local low,high
        for k=1,#animations do
            local a=animations[k]
            if a.target==item.model and a.property=="tint" and type(a.to)=="table" then
                if a.playback==go.PLAYBACK_ONCE_FORWARD then low=a.to.x else high=a.to.x end
            end
        end
        return low,high,item
    end
    use(nil)
    local lo,hi=swing()
    use({flashing=true})
    local lo2,hi2,item2=swing()
    use(nil)
    check(lo and hi and lo2 and hi2 and item2.class=="fire","the flame's swing was read ("..tostring(lo)..", "..tostring(hi)..")")
    close(hi2,hi,1e-9,"the bright end of the pulse is the same")
    close(hi2-lo2,(hi-lo)*comfort.FLASH,1e-9,"the swing of a beat-pulsing flame keeps "..comfort.FLASH.." of its depth")
end

-- 3. The density of the decorative embers, smoke and sparks under either setting: the same rank rule as the quality tiers, a subset of what plays in standard, soft (nothing is cleared), back when it is off.
do
    local id="iron_chorus"
    local track=require(catalog.track(id).runtime_module)
    local entries=require(WORLD[id])
    local spawn=track.points[track.spawns[1].node]
    local function playing(state) local n,set=0,{} for _,src in ipairs(state.sources) do if src.playing then n=n+1;set[src]=true end end return n,set end
    use(nil)
    plays,stops={}, {}
    local state=fx.new(entries,nil,nil,{})
    local s=session_for(track,spawn.x,spawn.z)
    for _=1,120 do fx.step(state,s,1/60) end
    local full,full_set=playing(state)
    check(full>=8 and full*2<=52,"standard: effects play on Iron Chorus' grid, inside the emitter budget ("..full..")")
    use({motion=true})
    for _=1,60 do fx.step(state,s,1/60) end
    local reduced,reduced_set=playing(state)
    local ratio=reduced/full
    check(ratio>=.3 and ratio<=.7,string.format("REDUCED MOTION: about half of the decorative sources play (%d of %d)",reduced,full))
    for src in pairs(reduced_set) do check(full_set[src],"every source that plays when reduced also played in standard (the rank rule)") end
    local hard=0
    for _,st in ipairs(stops) do if st.opts and st.opts.clear==true then hard=hard+1 end end
    check(hard==0,"the sources that went were stopped softly: their particles die out, nothing was cleared ("..hard..")")
    use({brightness=true})
    for _=1,60*9 do fx.step(state,s,1/60) end                     -- (a source that went keeps its emitters 7 s until its last particle has died: nothing replays on top of a dying effect)
    local back=playing(state)
    check(back==full,"the brightness setting alone thins no particle: the full number is back ("..back..")")
    use({flashing=true});for _=1,60*9 do fx.step(state,s,1/60) end
    local flashed=playing(state)
    check(flashed>=full*.3 and flashed<=full*.7,"REDUCED STAGE FLASHES thins the glowing, moving embers too ("..flashed.." of "..full..")")
    use({motion=true});for _=1,60*9 do fx.step(state,s,1/60) end
    use(nil);for _=1,60*9 do fx.step(state,s,1/60) end
    check(playing(state)==full,"REDUCED MOTION off again: all of them play again")
    -- a quality tier and the setting multiply: PERFORMANCE-like density times the share, still within the budget
    tier.fire=.5;tier.smoke=.5;tier.sparks=.5
    use({motion=true});for _=1,60*9 do fx.step(state,s,1/60) end
    local both=playing(state)
    check(both<=reduced and both*2<=52,"a thinner tier and the setting multiply ("..both.." not more than "..reduced..")")
    tier.fire,tier.smoke,tier.sparks=1,1,1
    use(nil)
end

-- 4. The confetti: half under either setting, the banner and the result are not its business.
do
    local effects=require "game.core.feedback.effects"
    local profile=data.tracks.iron_chorus.atmosphere.confetti
    local function burst()
        local state=effects.new(18)
        effects.confetti(state,{profile=profile,x=0,y=0,z=0,yaw=0,vx=0,vz=0,floor=0})
        local n=0
        for _,p in ipairs(state.pool) do if p.time and p.time>0 then n=n+1 end end
        return n
    end
    use(nil)
    local full=burst()
    check(full==profile.count,"standard: the whole confetti ("..full..")")
    use({motion=true})
    local half=burst()
    check(half==math.floor(profile.count*comfort.PARTICLES+.5),"REDUCED MOTION: half of it ("..half..")")
    use({flashing=true});check(burst()==math.floor(profile.count*comfort.PARTICLES+.5),"REDUCED STAGE FLASHES: half of it too (confetti glows and moves: Sprint 2's calm())")
    use({brightness=true});check(burst()==full,"the brightness setting does not touch it")
    use(nil)
end

-- 5. The cue gate: SIGNALS are never reduced, FEEDBACK is calmed but never below its weakest standard class, only decoration can be switched off.
do
    local SIGNALS={"jump_takeoff","boost_pad","hazard_hit","pit_release","press_strike"}
    for _,kind in ipairs(SIGNALS) do
        check(data.profiles[kind].priority=="signal" and data.profiles[kind].reduced==nil,kind..": a signal carries no `reduced` rule")
    end
    for kind,profile in pairs(data.profiles) do
        if profile.reduced then
            check(profile.priority~="signal","no signal profile reduces ("..kind..")")
            check(profile.reduced.mode=="calm" or profile.priority~="feedback","a feedback profile is never switched off ("..kind..")")
            check(profile.reduced.scale and profile.reduced.scale>0 and profile.reduced.scale<1,kind..": a calm scale between 0 and 1")
        end
    end
    local function accept(prefs,kind,payload,now)
        local g=gate.new{track="machine_reign",prefs=function(key) return prefs[key]==true end}
        return gate.accept(g,kind,payload,now,nil,3)
    end
    local all={["accessibility.reduced_flashing"]=true,["accessibility.reduced_motion"]=true,["accessibility.reduced_brightness"]=true}
    -- a hazard cue and a jump: the same with every setting on
    local ev={jump_takeoff={driver_id=1},boost_pad={driver_id=1,pad_id="a"},hazard_hit={driver_id=1,hazard_id="h"},pit_release={driver_id=1,bay=1}}
    for kind,payload in pairs(ev) do
        local a,b=accept({},kind,payload,10),accept(all,kind,payload,10)
        check(a and b and a.intensity==b.intensity,kind..": the signal's intensity is the same with every setting on")
    end
    -- obstacle feedback: collisions with a wall and with a kart, in every class; the cue is still there, never weaker than the weakest standard class
    for _,kind in ipairs({"collision_wall","collision_kart"}) do
        local profile=data.profiles[kind]
        local weakest=1
        for _,c in ipairs(profile.classes) do weakest=math.min(weakest,c.intensity) end
        for _,speed in ipairs({2.5,6,12}) do
            local payload={kind=profile.source.kind,driver_id=1,other_id=2,contact_id=1,impact_speed=speed}
            local normal=accept({},kind,payload,10)
            local calm=accept({["accessibility.reduced_flashing"]=true},kind,payload,10)
            check(normal and calm,kind.." at "..speed..": the cue is accepted in both modes (an obstacle always answers)")
            check(calm.intensity>=weakest-1e-9 and calm.intensity<=normal.intensity+1e-9,string.format("%s at %.1f: calm %.2f is between the weakest class %.2f and standard %.2f",kind,speed,calm.intensity,weakest,normal.intensity))
        end
        local heavy=accept({},kind,{kind=data.profiles[kind].source.kind,driver_id=1,other_id=2,contact_id=2,impact_speed=12},20)
        local heavy_calm=accept({["accessibility.reduced_flashing"]=true},kind,{kind=data.profiles[kind].source.kind,driver_id=1,other_id=2,contact_id=2,impact_speed=12},20)
        check(heavy_calm.intensity<heavy.intensity,kind..": a heavy hit is calmer when reduced")
        local light=accept({},kind,{kind=data.profiles[kind].source.kind,driver_id=1,other_id=2,contact_id=3,impact_speed=2.5},30)
        local light_calm=accept({["accessibility.reduced_flashing"]=true},kind,{kind=data.profiles[kind].source.kind,driver_id=1,other_id=2,contact_id=3,impact_speed=2.5},30)
        close(light_calm.intensity,light.intensity,1e-9,kind..": a light hit is already the weakest class: not reduced further")
    end
    -- the scrape: its weakest class is .6
    local scrape=accept({},"wall_scrape",{kind="barrier",driver_id=1,tangent_speed=12},10)
    local scrape_calm=accept({["accessibility.reduced_flashing"]=true},"wall_scrape",{kind="barrier",driver_id=1,tangent_speed=12},10)
    check(scrape_calm.intensity>=.6-1e-9,"a scrape is never calmer than its weakest class")
    -- decoration may be switched off, feedback and signals may not (a synthetic profile through the real gate)
    local function with(priority)
        local g=gate.new{track="machine_reign",prefs=function(key) return key=="accessibility.reduced_flashing" end,
            profiles={x={source={type="bus",event="x"},priority=priority,key="driver",gap=0,cooldown=0,life=.5,max_active=4,reduced={by={"accessibility.reduced_flashing"},mode="off",scale=.5}}},
            global={max_active=24,feedback_share=.8,decoration_share=.5}}
        return gate.accept(g,"x",{driver_id=1},10,nil,3)
    end
    check(with("decoration")==nil,"decoration with mode `off`: switched off")
    check(with("feedback")~=nil,"feedback with mode `off`: still answers (calmed)")
    check(with("signal")~=nil,"a signal with mode `off`: ignored, still answers")
end

-- 6. Standard stays standard: with every setting off the effects are exactly the designed ones (the previous packages' numbers are in their own tests; here the adapter changes nothing).
do
    use(nil)
    local id="machine_reign"
    local track=require(catalog.track(id).runtime_module)
    animations,cancels={}, {}
    local state=life.new(require(WORLD[id]),vmath.vector4(.3,.3,.4,1),nil,{})
    local spawn=track.points[track.spawns[1].node]
    local s=session_for(track,spawn.x,spawn.z)
    run(state,s,60)
    for _,item in ipairs(state.objects) do
        if item.native then check((item.native.dim or 1)==1,"standard: no native animation is dimmed") end
    end
    check(#cancels==0,"standard: nothing is cancelled or restarted by the adapter")
end

print(string.format("vfx_comfort PASS: %d checks",checks))
