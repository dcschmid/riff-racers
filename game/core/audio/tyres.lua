-- Tyre and brake audio, driven by the cosmetic tyre state of game/core/racers/tyres.lua (published by the racer view as session.tyres[i]):
-- the squeal of locked wheels (a loop whose level follows the smoke and whose pitch follows the speed), a chirp at the moment a wheel locks, and the
-- sizzle of glowing brake discs. The human kart(s) hear their own tyres; of the field the nearest few within earshot (a distance gain and a pan, like the
-- opponent engines) squeal and chirp. Presentation only: it reads the karts and their tyre state and changes nothing in the simulation.
-- Every loop fades in and out (a smoothed gain) and stops when it is silent, so nothing switches on or off with a click.
local audio=require "game.core.audio.service"
local tyres=require "game.core.racers.tyres"
local listener_model=require "game.core.audio.listener"
local M={}
-- Pan of a kart at (x, z) for the human kart `listener`: the camera's heading (audio/listener.lua); until S4-13 the kart's local +x axis, which is the screen's left.
local function pan_of(listener,k) local l=listener_model.of(listener);return l and listener_model.pan(l,k.x,k.z) or 0 end
M.RANGE=34                         -- metres: the field's tyres are heard within this distance of the first human kart
M.OPPONENTS=2                      -- at most this many opponents squeal at a time (the allocator has four skid voices)
M.SQUEAL_GAIN,M.SIZZLE_GAIN,M.CHIRP_GAIN=1,.9,.8
M.FADE_UP,M.FADE_DOWN=.06,.22      -- seconds: how fast a loop swells and dies away
-- The chirp of an opponent's locking wheel (S4-17). A field braking for a corner locks many wheels at once (measured on twelve AI drivers over 100 s: 105 to 134 locks, up to nine different karts inside one
-- second, 28 to 51 chirps of opponents within earshot): the nearest M.OPPONENTS are heard, like their squeal, and at most M.CHIRP_BUDGET of them in any M.CHIRP_WINDOW seconds. The human kart's own chirp is
-- never held back.
M.CHIRP_BUDGET,M.CHIRP_WINDOW=2,1.0
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth(a,b,dt,tau) return a+(b-a)*(1-math.exp(-dt/tau)) end
function M.new(session)
    local humans=session.mode=="coop" and 2 or 1
    local state={humans=humans,karts={},nearest={},order={},heard={},chirps={},chirp_times={},clock=0,chirps_heard=0,chirps_held=0,mix=session.mode=="coop" and require("game.content.foundation.coop").vehicle_mix_gain or 1}
    state.nearer=function(a,b) return state.nearest[a]<state.nearest[b] end        -- one comparison for the state's lifetime: nothing is allocated per frame
    return state
end
local function kart_state(state,i)
    local s=state.karts[i]
    if not s then s={skid=0,sizzle=0,was_hard=false,handle=nil,sizzle_handle=nil};state.karts[i]=s end
    return s
end
-- How loud this kart's squeal is right now (0..1): the smoke of its locked wheels, which already follows the speed and fades out smoothly.
function M.squeal(t) return clamp(math.max(t.smoke_front,t.smoke_rear)*1.15,0,1) end
-- A loop of one kart: starts at the first audible level, follows `target`, stops once it has died away.
local function loop(s,field,handle,sound,owner,target,dt,pitch,pan,mix)
    s[field]=smooth(s[field],target,dt,target>s[field] and M.FADE_UP or M.FADE_DOWN)
    if s[field]>.012 then
        local h=audio.start_loop(sound,owner) or s[handle]
        s[handle]=h
        audio.set_loop_gain(h,s[field]*mix)
        if pitch then audio.set_loop_pitch(h,pitch) end
        if pan then audio.set_loop_pan(h,pan) end
    elseif s[handle] then
        audio.stop_loop(s[handle]);s[handle]=nil;s[field]=0
    end
end
local function stop(s)
    if s.handle then audio.stop_loop(s.handle);s.handle=nil end
    if s.sizzle_handle then audio.stop_loop(s.sizzle_handle);s.sizzle_handle=nil end
    s.skid,s.sizzle=0,0
end
function M.step(state,session,dt)
    local all=session.tyres
    if not all then return end
    local racing=session.race.phase=="racing"
    local listener=session.karts[1]
    local nearest,order=state.nearest,state.order
    state.clock=state.clock+dt
    local chirps=state.chirps
    for i=#chirps,1,-1 do chirps[i]=nil end                  -- the opponents that lock a wheel in this frame: their chirp is decided once the nearest are known
    for i=#order,1,-1 do order[i]=nil end
    for i,k in ipairs(session.karts) do
        local t=all[i]
        local s=kart_state(state,i)
        local drv=session.race.drivers[i]
        local live=t and racing and not (drv and drv.finished)
        if i<=state.humans then
            -- a human kart hears its own tyres at full level
            if live then
                local speed=clamp(k.speed/28,0,1)
                loop(s,"skid","handle","tyre_skid",i,M.squeal(t)*M.SQUEAL_GAIN,dt,.82+.4*speed,nil,state.mix)
                loop(s,"sizzle","sizzle_handle","disc_sizzle",i,tyres.glow(math.max(t.heat_front,t.heat_rear))*M.SIZZLE_GAIN*(.55+.45*speed),dt,nil,nil,state.mix)
                if t.hard and not s.was_hard and k.speed>7 then audio.play_sfx("tyre_lockup",{owner=i,gain=clamp(.45+k.speed/40,0,1)*M.CHIRP_GAIN*state.mix}) end
            else
                -- not racing (countdown, finished): the loops die away instead of being cut
                loop(s,"skid","handle","tyre_skid",i,0,dt,nil,nil,state.mix)
                loop(s,"sizzle","sizzle_handle","disc_sizzle",i,0,dt,nil,nil,state.mix)
            end
            s.was_hard=live and t.hard or false
        elseif live and listener then
            -- the field: only karts within earshot of the first human kart, the nearest few
            local dx,dz=k.x-listener.x,k.z-listener.z
            local d=math.sqrt(dx*dx+dz*dz)
            if d<(s.handle and M.RANGE*1.2 or M.RANGE) then
                nearest[i]=d;order[#order+1]=i
            end
            if t.hard and not s.was_hard and k.speed>7 and (1-math.min(1,d/M.RANGE))^2>.03 then chirps[#chirps+1]=i end
            s.was_hard=t.hard
        else
            s.was_hard=false
        end
    end
    -- of the field, the nearest few are heard; the others fade out
    table.sort(order,state.nearer)
    local heard=state.heard
    for i in pairs(heard) do heard[i]=nil end
    for n=1,math.min(M.OPPONENTS,#order) do heard[order[n]]=true end
    -- the chirps of the opponents that locked in this frame: only the heard ones, and no more than the budget of the last second
    local times=state.chirp_times
    for n=#times,1,-1 do if state.clock-times[n]>=M.CHIRP_WINDOW then table.remove(times,n) end end
    for _,i in ipairs(chirps) do
        if heard[i] and #times<M.CHIRP_BUDGET then
            local k=session.karts[i]
            local gain=(1-math.min(1,nearest[i]/M.RANGE))^2
            audio.play_world("tyre_lockup",{owner=i,gain=clamp(.45+k.speed/40,0,1)*M.CHIRP_GAIN*gain*.8,pan=pan_of(listener,k)})
            times[#times+1]=state.clock;state.chirps_heard=state.chirps_heard+1
        else state.chirps_held=state.chirps_held+1 end
    end
    for i,k in ipairs(session.karts) do
        if i>state.humans then
            local s=kart_state(state,i)
            local t=all[i]
            if heard[i] and t then
                local dx,dz=k.x-listener.x,k.z-listener.z
                local d=nearest[i]
                local gain=(1-math.min(1,d/M.RANGE))^2
                loop(s,"skid","handle","tyre_skid",i,M.squeal(t)*M.SQUEAL_GAIN*gain*.8,dt,.82+.4*clamp(k.speed/28,0,1),pan_of(listener,k),1)
            elseif s.handle then loop(s,"skid","handle","tyre_skid",i,0,dt,nil,nil,1) end
        end
    end
end
-- How many tyre loops (squeals and sizzles) play right now: the audio debug line prints it.
function M.count(state)
    local n=0
    for _,s in pairs(state.karts) do
        if s.handle then n=n+1 end
        if s.sizzle_handle then n=n+1 end
    end
    return n
end
-- Stops every loop (a restarted race builds a new state; the bank release of the race audio also silences stragglers).
function M.stop(state)
    for _,s in pairs(state.karts) do stop(s) end
end
return M
