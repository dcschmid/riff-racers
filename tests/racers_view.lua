-- game/core/racers/view.lua against stub engine APIs: the glue between the race session and the driver clips
-- (driver_motion.lua is covered separately). Globals are replaced only for the duration of the test.
local names={"vmath","msg","factory","go","model"}
local saved={}
for _,n in ipairs(names) do saved[n]=rawget(_G,n) end
local calls={play={},rate={},finish={}}
local ids=0
local made={}
local function quat() return setmetatable({},{__mul=function() return {} end}) end
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,vector4=function(x,y,z,w) return {x,y,z,w} end,
    quat_rotation_x=quat,quat_rotation_y=quat,quat_rotation_z=quat}
msg={url=function(_,id,component) return tostring(id).."#"..component end}
factory={create=function(proto) ids=ids+1;made[#made+1]=proto;return "go"..ids end}
go={PLAYBACK_LOOP_FORWARD="loop",PLAYBACK_ONCE_FORWARD="once",set_parent=function() end,set_position=function() end,set_rotation=function() end,
    set=function(url,property,value)
        if property=="playback_rate" then calls.rate[#calls.rate+1]={url=url,value=value}
        elseif property=="wheel_finish" then calls.finish[#calls.finish+1]={url=url,value=value} end
    end}
model={play_anim=function(url,clip,mode,props) calls.play[#calls.play+1]={url=url,clip=clip,mode=mode,blend=props and props.blend_duration} end}

local ok,err=pcall(function()
    package.loaded["game.core.racers.view"]=nil
    local definitions=require "game.core.racers.definitions"
    local events=require "game.core.audio.events"
    -- Official drivers without their own model show a placeholder figure; pick a driver by the clips of the figure it shows.
    local function showing(asset) for _,id in ipairs(definitions.order) do if definitions.driver(id).asset_id==asset then return id end end end
    local view=require "game.core.racers.view"
    local entry=definitions.data.entries[1]
    local driver=definitions.resolve(entry)
    assert(driver.animated,"the first Golden Sample driver is animated")
    local state=view.new({1,1,1,1},{entry},nil,1)
    local visual=state.entries[1]
    assert(visual.motion,"an animated driver gets a motion state")
    -- the hero kart brings its own wheel model and tyre radius; every other kart keeps the shared wheel
    local kart=definitions.data.karts[entry.kart]
    assert(kart.wheel_factory=="#wheels_riff_runner_wheel" and visual.radius==kart.wheel_radius,"the hero kart uses its own wheel and radius")
    local hero=0;for _,proto in ipairs(made) do if proto==kart.wheel_factory then hero=hero+1 end end
    assert(hero==4,"four hero wheels are spawned, got "..hero)
    local other=view.new({1,1,1,1},{definitions.data.entries[2]},nil,1)
    assert(other.entries[1].radius==.33 and made[#made]==definitions.data.wheel_factory,"other karts keep the shared wheel and radius")
    local painted=view.new({1,1,1,1},{entry,definitions.data.entries[2]},{wheel_style={.2,.6,1}},1)
    assert(#calls.finish==4,"only the human's four rims receive the finish")
    for i,c in ipairs(calls.finish) do assert(c.url==painted.entries[1].wheels[i].."#model" and c.value[4]==1,"finish binds to wheel models") end
    assert(painted.entries[1].radius==kart.wheel_radius,"cosmetic rim finish preserves the wheel radius")
    local session={race={paused=false,drivers={{finished=false,position=1}}},
        karts={{speed=20,visual_steer=0,roll=0,boost_time=0}},bus=events.new()}
    local function step(n) for _=1,n do view.step(state,session,1/60) end end
    local function played() local out={};for _,c in ipairs(calls.play) do out[#out+1]=c.clip end;return table.concat(out,",") end

    step(10)
    assert(#calls.play==0,"steady driving restarts nothing: "..played())

    session.karts[1].visual_steer=.6;step(40)
    assert(played()=="drive_left","steering plays its clip once: "..played())
    assert(calls.play[1].mode=="loop" and calls.play[1].blend==.18,"steering clip loops and cross-fades")
    assert(calls.play[1].url==visual.driver.."#model","the clip is played on the driver's model component")

    session.karts[1].visual_steer=0;step(60)
    assert(played()=="drive_left,drive_idle")

    -- a hit comes from the race's own bus; a different driver id and a scrape do nothing
    events.emit(session.bus,"wall_contact",{driver_id=2,impact_speed=9})
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=1.0})
    step(2)
    assert(played()=="drive_left,drive_idle","other drivers and scrapes are ignored: "..played())
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=6})
    step(1)
    local last=calls.play[#calls.play]
    assert(last.clip=="drive_hit" and last.mode=="once" and last.blend==.06,"a wall impact plays the hit once")
    step(5);assert(calls.play[#calls.play].clip=="drive_hit" and #calls.play==3,"hit is not restarted every frame")
    events.emit(session.bus,"significant_collision",{driver_id=1,severity=5})
    step(1);assert(#calls.play==4 and calls.play[4].clip=="drive_hit","a kart collision restarts the hit clip")
    step(60)

    -- pause freezes the clip, resume restores the rate, and nothing is restarted meanwhile
    local before=#calls.play
    session.race.paused=true;step(30)
    assert(calls.rate[#calls.rate].value==0 and #calls.play==before,"pause freezes playback")
    session.race.paused=false;step(1)
    assert(calls.rate[#calls.rate].value==1 and #calls.play==before,"resume restores playback")

    -- crossing the line: the podium celebrates, the rest are disappointed, once
    session.race.drivers[1].finished=true;session.race.drivers[1].position=2;step(1)
    assert(calls.play[#calls.play].clip=="victory" and calls.play[#calls.play].mode=="once","podium finish celebrates")
    local count=#calls.play;step(30);assert(#calls.play==count,"the result clip is requested once")
    local lower=view.new({1,1,1,1},{entry},nil,1)
    session.race.drivers[1].position=7
    view.step(lower,session,1/60)
    assert(calls.play[#calls.play].clip=="defeat","a back-of-field finish is disappointed")

    -- a new race has a new bus: listeners follow it and reset returns to idle
    view.reset(state)
    assert(calls.play[#calls.play].clip=="drive_idle" and calls.play[#calls.play].mode=="loop")
    session.race.drivers[1].finished=false;session.bus=events.new()
    step(2);events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=7});step(1)
    assert(calls.play[#calls.play].clip=="drive_hit","a restarted race listens on its new bus")

    local kira=view.new({1,1,1,1},{{driver=showing("kira_volt"),kart="riff_runner"}},nil,1)
    session.race.phase="countdown";session.karts[1].grounded=true;session.karts[1].boost_time=0
    view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="start_anticipation" and calls.play[#calls.play].mode=="loop")
    session.race.phase="racing";session.karts[1].boost_time=1
    view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_boost" and calls.play[#calls.play].mode=="once")
    session.karts[1].grounded=false;view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_airborne" and calls.play[#calls.play].mode=="loop")
    session.karts[1].grounded=true;view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_land" and calls.play[#calls.play].mode=="once")
    view.reset(kira)
    session.race.phase="countdown";view.step(kira,session,1/60)
    assert(calls.play[#calls.play].clip=="start_anticipation","restart preserves the driver's optional clips")

    -- The Driver 01 figure ships hard-steering, spin-out and recover clips; they follow the same race signals as every other clip.
    local d1=view.new({1,1,1,1},{{driver=showing("driver_01"),kart="riff_runner"}},nil,1)
    session.race.phase="racing";session.race.drivers[1].finished=false
    local k=session.karts[1];k.grounded=true;k.boost_time=0;k.visual_steer=.95;k.drifting=false
    for _=1,60 do view.step(d1,session,1/60) end
    local hard=calls.play[#calls.play]
    assert(hard.clip=="drive_left_hard" and hard.mode=="loop" and hard.blend==.16,"full lock plays the hard steering clip")
    k.visual_steer=0;for _=1,60 do view.step(d1,session,1/60) end
    events.emit(session.bus,"wall_contact",{driver_id=1,impact_speed=9})
    view.step(d1,session,1/60)
    assert(calls.play[#calls.play].clip=="drive_spin" and calls.play[#calls.play].mode=="loop","a heavy impact spins the driver")
    local spun=#calls.play
    for _=1,30 do view.step(d1,session,1/60) end
    assert(#calls.play==spun,"the spin loop is not restarted every frame")
    for _=1,40 do view.step(d1,session,1/60) end
    local recovered=false
    for i=spun+1,#calls.play do if calls.play[i].clip=="drive_recover" and calls.play[i].mode=="once" then recovered=true end end
    assert(recovered,"the spin ends with the recover one-shot")

    -- The opt-in development review holds one clip; race events cannot replace it.
    local build=require "game.core.build_info"
    local config=build.dev_config
    local review_ok,review_error=pcall(function()
        build.dev_config=function(key,default) return key=="racing.review_clip" and "victory" or default end
        local review=view.new({1,1,1,1},{{driver=showing("kira_volt"),kart="riff_runner"}},nil,1)
        local before_review=#calls.play
        view.step(review,session,1/60);view.step(review,session,1/60)
        assert(#calls.play==before_review+1 and calls.play[#calls.play].clip=="victory","review clip plays once")
        assert(calls.play[#calls.play].mode=="once","review preserves normal playback by default")
        build.dev_config=function(key,default)
            if key=="racing.review_clip" then return "drive_land" end
            if key=="racing.review_loop" then return "1" end
            return default
        end
        local loop_review=view.new({1,1,1,1},{{driver=showing("kira_volt"),kart="riff_runner"}},nil,1)
        view.step(loop_review,session,1/60)
        assert(calls.play[#calls.play].clip=="drive_land" and calls.play[#calls.play].mode=="loop","opt-in review repeats short reactions")
        assert(kira.entries[1].review_clip==nil,"ordinary races have no review override")
        build.dev_config=function(key,default) return key=="racing.review_clip" and "missing_clip" or default end
        assert(not pcall(view.new,{1,1,1,1},{{driver=showing("kira_volt"),kart="riff_runner"}},nil,1),"unknown review clips fail before playback")
    end)
    build.dev_config=config
    assert(review_ok,review_error)
end)
for _,n in ipairs(names) do _G[n]=saved[n] end
package.loaded["game.core.racers.view"]=nil
assert(ok,err)
print("RACERS VIEW PASS: hero wheel, steering, hit from the race bus, pause, result clips, restart")
