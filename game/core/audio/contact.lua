-- Collisions and wall contacts, as the SOUND follows them (Sprint 4, S4-19). Presentation only: it reads the bus events and plays sounds; the collision response, the damage and every rule
-- stay where they were (body.script, race/contact.lua).
--
-- What the game sends (all of it existed before this package):
--   wall_contact           {driver_id, kind="barrier", contact_id, impact_speed, tangent_speed, px, py, pz, nx, nz}   kart/body.script: EVERY contact point of EVERY physics tick that a kart touches a Bullet body
--   significant_collision  {driver_id, other_id, kind="kart", contact_id, impact_speed, severity}                      race/contact.lua: every tick two karts overlap, once for each of the two
--   (significant_collision kind="barrier" comes with the first wall_contact of a tick and carries the same impact: the wall is heard through wall_contact alone)
-- Measured in the engine (S4-19, scripted drives into the wall on three tracks, a graze, a stretch of stone wall, a 260 s race with eleven rivals): a press of 0.3 to 2.5 s is 15 to 156 wall_contact events with the impact dying away
-- (8.8, 1.2, 0.5, 0.2, 0.06 ...), the contact id changes as the kart slides along the barrier (wall277 -> wall278) or two bodies touch at once (wall605 + wall606 + a landmark's solid), a prop is a landmark
-- body (`landmark_cut_crate_1_body`), and kart against kart at racing speed closes at 0.6 to 0.7 m/s (the AI field avoids contact: nothing above 2 m/s in 260 s).
-- The old rule (an episode PER CONTACT ID, a class gain 0.5 / 0.78 / 1.0, one scrape loop at a flat 0.6, the same four samples for every wall and every kart, the rivals silent) played a second clank when
-- the id changed (on five real streams with 26 presses, 24 of them a knock: 30 calls, 27 audible; one press with a second, differently sounding clank, two clanks inside presses of the stone stretch), two at one instant (the
-- double body, held back only by the voice service's own cooldown), and a scrape that began and ended as a switch. This model:
--   * ONE episode per kart and kind: events no further apart than GAP (0.12 s, the quiet gap of the Sprint-3 sparks, read from vfx.json) are one press, whatever the contact id; the simultaneous events of one
--     frame are one candidate, the hardest (two bodies at one corner, a sandwich of two karts) - `step` decides, so the order of the events does not matter;
--   * a hit is a knock: a new episode, or an impact that has died away below REARM and comes back above the light class (a rebound). A press that merely goes on is no new hit;
--   * ONE clank per COOLDOWN (0.25 s, the sparks' cooldown) per kart, whatever the kind; inside it, and inside a running press, only a clearly harder knock (ESCALATE times the last one AND a higher class: a real
--     crash with a second kart 0.1 s after a ram, measured in the engine) is heard;
--   * the strength is CONTINUOUS (gain and pitch follow the impact; the sample is picked by the class), the material picks the sample (metal and rail: the class set; stone: wall_stone_hit; ice: wall_ice_hit;
--     props by their name), kart against kart is higher and a little lighter;
--   * the scrape swells with the speed along the wall and dies away (it was a switch at a flat 0.6), darker on stone;
--   * the other karts are heard when they hit something near the player (rivals.lua: nearest two, within 50 m, a budget shared with the landings).
-- The classes, the quiet gap and the cooldown are the Sprint-3 spark cue's own numbers (vfx.json profiles collision_wall / wall_scrape): a crunch and its sparks come from the same press.
local audio=require "game.core.audio.service"
local events=require "game.core.audio.events"
local vfx=require "game.content.foundation.vfx"
local rivals=require "game.core.audio.rivals"
local M={}
local wall_profile,scrape_profile=vfx.profiles.collision_wall,vfx.profiles.wall_scrape
M.LIGHT,M.MEDIUM,M.HEAVY=wall_profile.classes[1].from,wall_profile.classes[2].from,wall_profile.classes[3].from      -- m/s: the class of an impact (the sample): 2 / 5 / 10
M.GAP,M.COOLDOWN=wall_profile.gap,wall_profile.cooldown                                                              -- s: the quiet gap that ends a press, the minimum distance of two clanks
M.SCRAPE_FROM,M.SCRAPE_FULL=scrape_profile.classes[1].from,scrape_profile.classes[2].from                           -- m/s along the wall: a scrape from 4, the whole of it from 10 (the "grind" class)
M.SCRAPE_GAP=scrape_profile.gap
-- design values (STARTING VALUES, not heard by the author): the strength curve of a clank, the rebound, the escalation, the kart's own sound, the scrape
M.FLOOR,M.FULL=.5,12                       -- gain at LIGHT, and the impact from which a clank is at its whole (the old steps were .5 / .78 / 1.0 at 2 / 5 / 10 m/s)
M.PITCH_LIGHT,M.PITCH_HEAVY=1.06,.88       -- pitch at LIGHT and at FULL: a harder knock is deeper (the three class samples are all 2.3 kHz: before, a heavy clank differed from a light one by its level alone)
M.REARM=1.0                                -- m/s: an impact that falls below this is over; the next one above LIGHT is a new knock
M.ESCALATE=1.6                             -- a knock that follows another inside its press or inside the cooldown is heard only if it is this many times harder AND of a higher class (a 20 m/s crash
                                           -- with a second kart 0.1 s after a ram of 6 m/s: measured in the engine; a tap after a crash, or a similar knock, is not)
M.SLACK=.01                                -- s: the race clock and the voice service's clock agree to a rounding; a clank this close to the end of the cooldown would be refused by the service (its own
                                           -- cooldown per sample), so ours ends half a frame later
M.KART_GAIN,M.KART_PITCH=.9,1.14           -- kart against kart: lighter shells, higher
M.RIVAL_SCALE=.6                           -- a rival's clank is this much of the player's own before the distance
M.SCRAPE_FLOOR,M.SCRAPE_GAIN=.35,.6        -- the loop at the slowest scrape (share of the whole) and its whole (the old flat level)
M.SCRAPE_UP,M.SCRAPE_DOWN=.05,.12          -- s: time constants of the scrape level
M.SILENT=.01
M.PITCH_SCRAPE_SLOW,M.PITCH_SCRAPE_FAST=.92,1.08
M.STYLES={                                 -- what the wall is made of (track/material.lua wall_style: metal, rail, heavy, stone, ice): the sample, the scrape (gain, pitch)
    metal={scrape_gain=1,scrape_pitch=1},rail={scrape_gain=1,scrape_pitch=1},heavy={scrape_gain=1,scrape_pitch=.94},
    stone={sound="wall_stone_hit",scrape_gain=.7,scrape_pitch=.82},
    ice={sound="wall_ice_hit",scrape_gain=.8,scrape_pitch=.96},
}
M.PROPS={{"crystal","ice"},{"debris","stone"}}      -- the bodies of the landmarks (`landmark_<kind>_<n>_body`): by name, anything else is metal
-- 0 below the light class, 1 light, 2 medium, 3 heavy
local function rank(v) return v>=M.HEAVY and 3 or v>=M.MEDIUM and 2 or v>=M.LIGHT and 1 or 0 end
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth01(x) x=x<0 and 0 or x>1 and 1 or x return x*x*(3-2*x) end
-- the class (the sample) of an impact: nil below the light class
function M.impact_class(speed)
    if speed<M.LIGHT then return end
    return speed>=M.HEAVY and "heavy" or speed>=M.MEDIUM and "medium" or "light"
end
-- How hard a knock sounds, 0..1 (0 below the light class): continuous, no step where the sample changes.
function M.strength(impact)
    if impact<M.LIGHT then return 0 end
    return smooth01((impact-M.LIGHT)/(M.FULL-M.LIGHT))
end
function M.hit_gain(impact) if impact<M.LIGHT then return 0 end return M.FLOOR+(1-M.FLOOR)*M.strength(impact) end
function M.hit_pitch(impact) return M.PITCH_LIGHT+(M.PITCH_HEAVY-M.PITCH_LIGHT)*M.strength(impact) end
-- The level of a scrape at this speed along the wall (0 below the slowest scrape).
function M.scrape_level(tangent)
    if tangent<M.SCRAPE_FROM then return 0 end
    return M.SCRAPE_FLOOR+(1-M.SCRAPE_FLOOR)*smooth01((tangent-M.SCRAPE_FROM)/(M.SCRAPE_FULL-M.SCRAPE_FROM))
end
-- Is this contact id a prop (a landmark's body) and of what is it made: its style, or nil for a wall. (The engine sends the id as the string of a hash, "hash: [/circuit/landmark_cut_crate_1_body]".)
function M.prop_style(contact_id)
    if type(contact_id)~="string" or not contact_id:find("landmark_",1,true) then return nil end
    for _,p in ipairs(M.PROPS) do if contact_id:find(p[1],1,true) then return p[2] end end
    return "metal"
end
-- The resolver of a kart's wall material: a prop by its name, a wall by the road node the kart is at (the Sprint-3 sparks ask the same, track/material.lua wall_style: the Cathedral names its stone
-- stretches, Frostfire Run is ice, the rest metal).
function M.style_resolver(session,id)
    local material=require "game.core.track.material"
    return function(contact_id)
        local prop=M.prop_style(contact_id)
        if prop then return prop end
        local k=session.karts and session.karts[id]
        return material.wall_style(session.track,k and k.track_node)
    end
end
-- one source of knocks per kart: the walls, the karts. `seen` is the time of its last event, `armed` whether the next impact above the light class is a new knock, `knock` the impact of the knock decided
-- in this press (a clearly harder one is a new knock all the same), p_* the hardest candidate of this frame
local function source() return {seen=-1e9,armed=true,knock=nil,p_impact=nil,p_id=nil,p_other=nil} end
-- the counters of AUDIO_HITS (a prop is counted as a wall AND as a prop): events seen, presses (episodes), knocks heard, held back by the cooldown or the service, caught inside a press that goes on
local function counts() return {events=0,episodes=0,hits=0,walls=0,karts=0,props=0,stone=0,ice=0,deduped=0,held=0,escalated=0,scrape_starts=0} end
-- `owner` is the kart (the voice key), `mix` its level (co-op), env: {style=function(contact_id) -> wall style, emit=function(sound, gain, pitch, other) -> played (default: the player's own, player_emit),
-- scrape=false for a kart that has no scrape loop (the rivals)}.
function M.new(owner,mix,env)
    env=env or {}
    return {owner=owner,mix=mix or 1,style=env.style,emit=env.emit or M.player_emit(owner,mix),scrape_on=env.scrape~=false,wall=source(),kart=source(),last_at=-1e9,last_impact=nil,counts=counts(),
        scrape_until=-1e9,scrape_tangent=0,scrape_id=nil,scrape_level=0,scrape=nil,scrape_style=nil}
end
-- One contact event. It only records: the press it belongs to and the hardest knock of this frame; `step` decides what is heard.
function M.hit(state,data,now)
    local c=state.counts;c.events=c.events+1
    local is_kart=data.kind=="kart"
    local src=is_kart and state.kart or state.wall
    local impact=data.impact_speed or data.severity or 0
    local quiet=now-src.seen
    src.seen=now
    if quiet<0 or quiet>=M.GAP then src.armed=true;src.knock=nil;c.episodes=c.episodes+1      -- a new press (and a clock that went back: a restart)
    elseif impact<M.REARM then src.armed=true;src.knock=nil end                                  -- the knock has died away: the next one is new
    if impact>=M.LIGHT then
        local harder=src.knock~=nil and impact>=src.knock*M.ESCALATE and rank(impact)>rank(src.knock)        -- another collision inside the press (another kart): heard when it is clearly harder
        if not src.armed and not harder then c.deduped=c.deduped+1
        elseif not src.p_impact or impact>src.p_impact then src.p_impact,src.p_id,src.p_other=impact,data.contact_id,data.other_id end
    end
    if state.scrape_on and not is_kart and (data.tangent_speed or 0)>=M.SCRAPE_FROM then
        state.scrape_until=now+M.SCRAPE_GAP;state.scrape_tangent=data.tangent_speed;state.scrape_id=data.contact_id
    end
end
-- the sample, the level and pitch factors and the kind of one decided knock
local function sound_of(state,kind,impact,id)
    if kind=="kart" then return "collision_"..M.impact_class(impact),M.KART_GAIN,M.KART_PITCH,"kart" end
    local style=M.prop_style(id) and "prop" or "wall"
    local name=state.style and state.style(id) or "metal"
    local def=M.STYLES[name] or M.STYLES.metal
    return def.sound or "collision_"..M.impact_class(impact),1,1,style,name
end
local function decide(state,kind,src,now)
    local impact=src.p_impact
    if not impact then return end
    local id,other=src.p_id,src.p_other
    src.p_impact,src.p_id,src.p_other=nil,nil,nil
    src.armed=false                                              -- the knock is used up, whether it is heard or not
    local c=state.counts
    local sound,gain_scale,pitch_scale,what,style=sound_of(state,kind,impact,id)
    local gain=M.hit_gain(impact)*gain_scale
    local since=now-state.last_at
    if since>=0 and since<M.COOLDOWN+M.SLACK then
        if not (state.last_impact and impact>=state.last_impact*M.ESCALATE and rank(impact)>rank(state.last_impact)) then c.held=c.held+1;return end
        c.escalated=c.escalated+1
    end
    local played=state.emit and state.emit(sound,gain,M.hit_pitch(impact)*pitch_scale,other)
    if played==false then c.held=c.held+1;state.last_at=now;return end        -- the service refused it (the sample's two voices are still sounding): the attempt starts the cooldown, no retry every frame
    state.last_at,state.last_impact=now,impact
    src.knock=impact
    c.hits=c.hits+1
    if what=="kart" then c.karts=c.karts+1 elseif what=="prop" then c.props=c.props+1;c.walls=c.walls+1 else c.walls=c.walls+1 end
    if style=="stone" then c.stone=c.stone+1 elseif style=="ice" then c.ice=c.ice+1 end
end
-- One frame (race clock `now`, `dt` seconds): decide the knocks of this frame (the harder one first, so the other is the one the cooldown holds back) and move the scrape.
function M.step(state,now,dt)
    dt=dt or 1/60
    local w,k=state.wall,state.kart
    if w.p_impact and k.p_impact and k.p_impact>w.p_impact then decide(state,"kart",k,now);decide(state,"wall",w,now)
    else decide(state,"wall",w,now);decide(state,"kart",k,now) end
    if state.scrape==nil and state.scrape_level<=0 and state.scrape_until<now then return end
    M.scrape_step(state,now,dt)
end
-- the scrape loop: its level follows the speed along the wall (a swell in, a decay out), its voice runs while it is audible
function M.scrape_step(state,now,dt)
    local c=state.counts
    local active=state.scrape_until>now
    local tangent=active and state.scrape_tangent or 0
    local target=M.scrape_level(tangent)
    local level=state.scrape_level
    level=level+(target-level)*(1-math.exp(-dt/(target>level and M.SCRAPE_UP or M.SCRAPE_DOWN)))
    if level<M.SILENT and target==0 then level=0 end
    state.scrape_level=level
    if active then
        local name=state.style and state.style(state.scrape_id) or "metal"
        state.scrape_style=M.STYLES[name] or M.STYLES.metal
    end
    if level>0 then
        local style=state.scrape_style or M.STYLES.metal
        local running=state.scrape~=nil
        local handle=audio.start_loop("scrape",state) or state.scrape
        if handle and not running then c.scrape_starts=c.scrape_starts+1 end
        state.scrape=handle
        if handle then
            audio.set_loop_gain(handle,M.SCRAPE_GAIN*level*style.scrape_gain*state.mix)
            local speed=clamp((tangent-M.SCRAPE_FROM)/(M.SCRAPE_FULL-M.SCRAPE_FROM),0,1)
            audio.set_loop_pitch(handle,(M.PITCH_SCRAPE_SLOW+(M.PITCH_SCRAPE_FAST-M.PITCH_SCRAPE_SLOW)*speed)*style.scrape_pitch)
        end
    elseif state.scrape then audio.stop_loop(state.scrape);state.scrape=nil end
end
-- The player's own emitter: the clank of the kart `owner`, at the level of its mix.
function M.player_emit(owner,mix)
    return function(sound,gain,pitch) return audio.play_sfx(sound,{owner=owner,gain=gain*(mix or 1),pitch=pitch})~=nil end
end
-- ---- the other karts ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- The wall hits and the collisions of the rivals, heard by the nearest two within 50 m (rivals.lua): one state per rival with the same press, cooldown and strength rules as the player's, played through the
-- shared budget. A collision of two rivals is one cue (the event of the lower id); a collision with a human kart is the human's own (its emitter hears it), so the rival side of it is not played twice.
-- Returns the state {karts, counts, step=function(now)}.
function M.bind_rivals(session,shared)
    shared=shared or rivals.new(session)
    local state={shared=shared,karts={},heard=rivals.counters()}
    local function of(id)
        local s=state.karts[id]
        if not s then
            s=M.new(id,1,{style=M.style_resolver(session,id),scrape=false,emit=function(sound,gain,pitch,other)
                return rivals.cue(shared,state.heard,id,sound,gain,M.RIVAL_SCALE,pitch,other)
            end})
            state.karts[id]=s
        end
        return s
    end
    local function on(data)
        local id=data.driver_id
        if not rivals.is_rival(shared,id) then return end
        if data.kind=="kart" and (rivals.is_rival(shared,data.other_id)==false or (data.other_id or 0)<id) then return end
        M.hit(of(id),data,session.race.elapsed)
    end
    events.on(session.bus,"wall_contact",on)
    events.on(session.bus,"significant_collision",function(d) if d.kind~="barrier" then on(d) end end)
    function state.step(now) for _,s in pairs(state.karts) do M.step(s,now) end end
    return state
end
-- The class of a touch-down (nil for an edge hop): the one rule of air.lua, which also holds the quiet gap and the gain (S4-18).
function M.landing_class(data) return require("game.core.audio.air").class_of(data.airtime,data.impact_speed) end
return M
