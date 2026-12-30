-- Builds the per-frame view table (v) the HUD widgets draw from. Everything is derived from the session and
-- the model clock, so no widget keeps its own animation state; the table is allocated once and reused.
local motion=require "game.ui.common.motion"
local derive=require "game.ui.hud.derive"
local tokens=require "game.ui.hud.tokens"
local triggers=require "game.ui.hud.triggers"
local callouts=require "game.ui.hud.callouts"
local tuning=require "game.core.kart.tuning"
local campaign=require "game.core.progression.campaign"
local util=require "game.core.math"
local copy=tokens.copy
local seg,outback,outcubic=motion.seg,motion.outback,motion.outcubic
local M={}
function M.new()
    return {fade={0,0,0,0},dim=1,position={},lap={},times={time={},lap={},best={}},rivals={ahead={},behind={}},
        groove={},drift={pips={false,false,false}},riff={},feed={},speed={},guidance={},
        start={lit={false,false,false}},finish={},debug={},weather={},pit={},tyres={},map={}}
end
-- The mini-map: the outline of the track sampled once (`dots` points, scaled to `size` units), every kart as a dot, all in cluster units (y up).
M.MAP={size=105,dots=120}     -- 105 units (140 until UI sprint 2, package 09: at 75 % and at the right edge the map is under the road ahead in about 2 % of the frames instead of 9 %)
local function map(m,v,s,id)
    local out=v.map
    local track=s.track
    if not track or not track.points or #track.points<3 then out.show=false;return end
    local c=m.map_cache
    if not c or c.id~=track.id or c.n~=#track.points then
        local minx,maxx,minz,maxz=math.huge,-math.huge,math.huge,-math.huge
        for _,p in ipairs(track.points) do
            minx=math.min(minx,p.x);maxx=math.max(maxx,p.x);minz=math.min(minz,p.z);maxz=math.max(maxz,p.z)
        end
        local span=math.max(maxx-minx,maxz-minz,1)
        m.map_serial=(m.map_serial or 0)+1
        c={id=track.id,n=#track.points,cx=(minx+maxx)/2,cz=(minz+maxz)/2,scale=M.MAP.size/span,points={},key=m.map_serial}
        for i=1,M.MAP.dots do
            local p=track.points[math.floor((i-1)*#track.points/M.MAP.dots)+1]
            c.points[i]={x=(p.x-c.cx)*c.scale,y=(p.z-c.cz)*c.scale}
        end
        m.map_cache=c
    end
    out.show,out.key,out.points,out.start=true,c.key,c.points,c.points[1]
    out.dots=out.dots or {}
    local n=0
    for i,k in ipairs(s.karts) do
        n=n+1
        local d=out.dots[n] or {};out.dots[n]=d
        d.x,d.y,d.me=(k.x-c.cx)*c.scale,(k.z-c.cz)*c.scale,i==id
    end
    for i=#out.dots,n+1,-1 do out.dots[i]=nil end
end
local function position(m,v,s,race)
    local p=v.position
    p.n,p.suffix,p.total,p.p1=m.shown,derive.ordinal(m.shown),#race.drivers,m.shown==1
    local b=m.bump
    if b then
        local age=m.clock-b.t0
        p.scale,p.pulse,p.gain=1+.38*(1-seg(age,0,.38,outback)),1-seg(age,0,.6),b.gain
    else p.scale,p.pulse,p.gain=1,0,false end
end
local function times(m,v,race,d)
    local t,base=v.times,m.baseline
    t.time.whole,t.time.frac=derive.clock_parts(derive.race_time(race,d))
    local lap,tone=0,nil
    if d.finished then lap=m.last_lap or 0
    elseif m.lap_hold and m.clock-m.lap_hold.t0<triggers.cfg.lap_hold then lap,tone=m.last_lap or 0,m.lap_hold.best and "good" or nil
    elseif race.phase=="racing" then lap=math.max(0,race.elapsed-d.lap_start) end
    t.lap.whole,t.lap.frac=derive.clock_parts(lap)
    t.lap.tone=tone
    local best=math.min(base.best_lap or math.huge,d.best_lap or math.huge)
    if best<math.huge then t.best.whole,t.best.frac=derive.clock_parts(best) else t.best.whole,t.best.frac="-:--",".--" end
    t.best.new=base.best_lap~=nil and d.best_lap~=nil and d.best_lap<base.best_lap
end
-- The weather indicator: the state in words (the sky), a note on the road when it matters, and a pulse that decays after the state changed.
local weather_words=require "game.ui.hud.weather"
local lines_core=require "game.core.weather.lines"
local function weather(m,v,s,k)
    local out=weather_words.describe(v.weather,s.weather)
    if not out.show then return end
    -- The racing line and the side of the road are different surfaces (weather/lines.lua): when they differ the second line says both, from the
    -- same numbers the grip is computed from ("LINE DRY/SIDE DAMP"). Same wording as the road line otherwise.
    if s.surface and k and k.track_distance then
        local line,side=lines_core.words(s.surface,k.track_distance)
        if line~=side then out.road="LINE "..(line=="PACKED" and "PACK" or line).."/SIDE "..(side=="PACKED" and "PACK" or side)
        elseif line=="ICE" then out.road="ICE" end        -- S5-07: a frozen spot ices both bands, so the two words agree; it is announced like every other change of the road under the kart
    end
    if m.weather_state~=s.weather.current_state then m.weather_state,m.weather_t0=s.weather.current_state,m.clock end
    out.pulse=m.weather_t0 and m.weather_t0>0 and 1-seg(m.clock-m.weather_t0,0,3.2) or 0
end
local function rival(m,row,s,d,k,other,dt)
    if not other or s.race.phase~="racing" or d.finished then row.show,row.id=false,nil;return end
    local od=s.race.drivers[other]
    if row.id~=other then row.id,row.gap=other,nil end   -- snap when the neighbour changes
    local _,secs=derive.gap(s.track,d,od,k,s.karts[other])
    row.show,row.fin,row.name=true,od.finished,triggers.name_of(s,other)
    row.gap=row.gap and motion.damp(row.gap,secs,dt,.3) or secs
    row.text=od.finished and copy.finished or row.gap<10 and string.format("~%.1fs",row.gap) or string.format("~%ds",math.floor(row.gap+.5))
end
local function groove(m,v,s,k)
    local g,remix,max=v.groove,s.world.remix or {},s.world.groove.maximum
    local amount,rt,clock=k.groove or 0,k.remix_time or 0,m.clock
    local usable=remix.enabled~=false and remix.cost~=nil
    g.fill=util.clamp(amount/max,0,1)
    g.state=rt>0 and "amplify" or (usable and amount>=remix.cost) and "ready" or "build"
    g.marker=usable and remix.cost/max or nil
    g.gain_k=m.gain_t0 and 1-seg(clock-m.gain_t0,0,.3) or 0
    g.ready_k=m.ready_t0 and 1-seg(clock-m.ready_t0,0,.6) or 0
    g.use_k=m.use_t0 and 1-seg(clock-m.use_t0,0,.25) or 0
    g.full=amount>=max-.01
    g.amp_frac=remix.duration and util.clamp(rt/remix.duration,0,1) or 0
    g.boost_frac=m.boost_peak>0 and util.clamp((k.boost_time or 0)/m.boost_peak,0,1) or 0
    g.label=g.state=="amplify" and string.format("%s  %.1f",remix.name or "AMPLIFY",rt)
        or g.state=="ready" and ((remix.name or "AMPLIFY").." "..copy.ready) or ""
    g.pulse=1+((s.world.environment or {}).gain_pulse or 0)*1.5*g.gain_k
    local music=s.world.music
    g.beat=s.clock and music and music.bpm and (s.clock.time*music.bpm/60)%1 or nil
end
local function drift(v,k)
    local dr,tier=v.drift,k.drift_tier or 0
    dr.active,dr.tier=k.drifting and true or false,tier
    for i=1,3 do dr.pips[i]=(k.charge or 0)>=tuning.drift_tiers[i] end
    dr.label=k.drifting and (tier>0 and ("RIFF "..tier.."  RELEASE") or copy.build_riff) or (k.boost_time or 0)>0 and "BOOST" or ""
end
local function guidance(m,v,s,id,d,racing,dt)
    local gd=v.guidance
    local route=s.routes and s.routes[id] and s.routes[id].active
    gd.on=(s.assists and s.assists.track_guidance and racing and not d.finished) and true or false
    gd.hold=route and ((route.label or "SOLO").."  /  "..copy.hold) or nil
    if not gd.on then m.g_angle=nil;return end
    local rel,meters=derive.guidance(s,id)
    m.g_angle=m.g_angle and util.angle(m.g_angle+util.angle(rel-m.g_angle)*(1-math.exp(-dt/.08))) or rel
    gd.angle,gd.meters,gd.bright=m.g_angle,derive.round_distance(meters),math.abs(rel)>.35
end
local function start(m,v,s,d,ctx)
    local st,race=v.start,s.race
    local counting=race.phase=="countdown"
    local go=race.phase=="racing" and race.elapsed<.8
    st.lights,st.go,st.counting=counting or go,go,counting
    for i=1,3 do st.lit[i]=counting and race.countdown<=4-i end
    st.digit=counting and math.max(1,math.ceil(race.countdown)) or nil
    if counting then
        local frac=st.digit-race.countdown
        st.digit_scale,st.digit_alpha=1.15+.9*(1-seg(frac,0,.25,outcubic)),1-seg(frac,.85,1)
    end
    if go then st.go_scale,st.go_alpha=1.2+.8*seg(race.elapsed,0,.25,outback),1-seg(race.elapsed,.5,.8) end
    local gone=race.phase=="racing" and seg(race.elapsed,1,1.4) or race.phase=="finished" and 1 or 0
    st.card=d.finished and 0 or seg(m.clock,.15,.5)*(1-gone)
    st.track=string.upper(s.track_name or s.track.id or "")
    st.world=string.upper((s.world and s.world.name) or "")
    st.grid=string.format("STARTING %d%s / %d   %d LAPS",d.position,derive.ordinal(d.position),#race.drivers,s.track.laps)
    -- who drives what: the driver and the kart of the person at the controls (the roster's own display names; nothing when the entry has none)
    local entry=s.entries and s.entries[m.id]
    st.who=entry and entry.display_name and string.upper(entry.display_name..(entry.kart_name and "  /  "..entry.kart_name or "")) or ""
    st.prompt,st.prompt_sub=nil,nil
    if race.phase=="ready" and not race.hold then st.prompt,st.prompt_sub=st.track,copy.start
    elseif race.paused and ctx.screen~="RACE_FINISH" and not d.finished then st.prompt,st.prompt_sub=copy.paused,copy.resume end
end
-- One authoritative finish reveal: FINISH, the place, its trophy and (when the stored best changes) a chip, the crowd line,
-- then the time. The verdict is the campaign's own (campaign.judge), computed against the best finish snapshotted at race
-- start, so the card announces exactly what the results commit stores. Re-judged only if the place changes.
local function finish(m,v,d)
    local f,fin=v.finish,m.finish
    if not fin then f.show=false;v.dim=1;return end
    if fin.place~=d.position then fin.place,fin.verdict=d.position,campaign.judge(m.baseline.best_position,d.position) end
    local j=fin.verdict
    local tier=j and j.race_trophy
    f.show,f.age,f.n=true,m.clock-fin.t0,d.position
    f.place=d.position..derive.ordinal(d.position)
    f.tier=tier
    f.trophy=tier and copy.trophy[tier] or nil
    -- Upgrading an owned trophy outranks NEW BEST; both only apply to a podium finish, and never to a worse result.
    f.chip=tier and ((j.improved and j.previous_trophy) and copy.trophy_upgraded or j.new_best and copy.new_best) or nil
    f.crowd=copy.crowd[tier or "none"]
    f.time=derive.clock(d.finish_time)
    f.best_lap=d.best_lap and derive.clock(d.best_lap) or nil
    f.new_time,f.new_lap,f.p1=fin.new_time,fin.new_lap,d.position==1
    v.dim=1-.65*seg(f.age,0,.3)
end
-- The pit readout of one racer: the rubber as letters (DRY/WET/SNOW and the condition) while racing, the
-- machine as one plain line while it runs (a request, the lane, the bay, the service). No lane: no line.
local pit_state=require "game.core.pit.manager"
local advisor=require "game.core.pit.advisor"
local assist_data=require("game.content.foundation.pitstop").assistant
local assist_hold=assist_data.hold
local keys=require "game.ui.hud.keys"
local PIT_WORDS={PIT_REQUESTED="PIT STOP ASKED",PIT_ENTRY="PIT IN",PIT_SPEED_LIMITED="SLOW DOWN",
    PIT_APPROACH="TO THE BAY",PIT_WAITING="IN QUEUE",PIT_STOPPED="STOPPED",PIT_RELEASE="SERVICE COMPLETE",
    PIT_EXIT="PIT OUT",PIT_MERGE="MERGE"}
PIT_WORDS.HOLD_TRAFFIC="HOLD - TRAFFIC"          -- (Sprint 6 P06) at the merge line, racing traffic has the road
-- The last stretch to the box (S5-34, O-139): the stop needs the kart almost still (pitstop.json stop_speed 0.8 m/s inside stop_radius), the lane only caps the pace at dock_floor + dock_gain times
-- the distance, so a driver who holds the throttle rolls past the box at 1-2 m/s and is served nothing, silently. Inside BRAKE_ZONE metres the name line says what the box wants.
local BRAKE_ZONE=45
PIT_WORDS.BRAKE="BRAKE TO STOP"
PIT_WORDS.STRAIGHTEN="STRAIGHTEN"      -- Sprint 6 P03: the stop needs the kart within 10 degrees of the lane inside the box
M.PIT_WORDS=PIT_WORDS     -- read by tests/ui_text_fit.lua: every machine line must fit the pit band
local tyres_core=require "game.core.pit.tyres"
local choice=require "game.core.pit.choice"
local damage_core=require "game.core.pit.damage"
local damage_data=require "game.content.foundation.pitstop".damage
-- "SPEED 84%" (the compound the player reads and the condition), "SPEED 64% / DAMAGED" when the set is hurt.
local function rubber(k)
    local text=tyres_core.label(k.tyres.compound).." "..math.floor((k.tyres.condition or 1)*100+.5).."%"
    local level=damage_core.level(k.tyres)
    return level and text.." / "..level or text
end
-- The rubber gauge (UI sprint 2, package 10): six leaning segments that empty as the set wears, next to the percentage. The number is what the tyre model holds (`condition`: 100 % = new,
-- 0 % = spent), so a full gauge is a fresh set and the gauge reads like a fuel gauge. The segments change colour at the advisor's own thresholds (`assistant.plan_condition` amber,
-- `assistant.recommend_condition` red), but the lit count and the number carry the same information without the colour.
M.GAUGE_N=require("game.ui.hud.layout").PIT_GAUGE.n
local function gauge(out,k)
    local t=out.tyre
    local c=math.max(0,math.min(1,k.tyres.condition or 1))
    t.label,t.frac,t.percent=tyres_core.label(k.tyres.compound),c,math.floor(c*100+.5)
    t.lit=c<=0 and 0 or math.max(1,math.floor(c*M.GAUGE_N+.5))       -- rounded: 84 % reads 5 of 6, a full gauge needs 92 % or more; a thread of rubber is still one segment
    t.tone=c<=assist_data.recommend_condition and "low" or c<=assist_data.plan_condition and "worn" or "ok"
    t.level=damage_core.level(k.tyres)
end
-- The words of the pit corner's kicker row. OPTIONAL stands on every message that is about a stop: the game has no mandatory stop (docs/pit-strategy.md), so a recommendation is
-- always the person's call, and the button that answers it is named. ADVICE is the one message that is not about a stop (STAY OUT - FINAL LAP).
M.PIT_HINTS={optional="OPTIONAL",advice="ADVICE",pit="PIT",cancel="CANCEL",change="CHANGE SET"}
-- The advisor message keys that are not about a stop; every other key is a recommendation to stop (tests/hud_tactics.lua reads the keys from the advisor's source).
M.ADVICE_ONLY={final=true,info=true}
local function pit(v,s,k,id,now,key)
    local out=v.pit
    out.show=false;out.line="";out.sub="";out.warn=false;out.hot=false;out.advice=false;out.machine=false
    out.kicker="";out.hint="";out.gauge=nil
    out.tyre=out.tyre or {}
    key=key or keys.FALLBACK
    if not s.pit then return end
    local read=pit_state.readout(s,k,id)
    if read then
        out.show,out.machine=true,true
        out.line=read.state=="PIT_SERVICING" and (read.held and "HOLD - LANE BUSY" or (read.service or 0)>=1 and "CHIEF CHECK" or string.format("SERVICE %d%%",math.floor((read.service or 0)*100+.5)))
            or read.service_done and "SERVICE COMPLETE"
            or PIT_WORDS[read.state] or ""
        if read.state=="PIT_EXIT" and read.merge_wait then out.line=PIT_WORDS.HOLD_TRAFFIC end
        if read.bay and read.bay>0 and (read.state=="PIT_APPROACH" or read.state=="PIT_STOPPED" or read.state=="PIT_SERVICING") then
            out.line=string.format("BOX %02d / %s",read.bay,out.line)
        end
        if read.state=="PIT_APPROACH" and s.entries and s.entries[id] then
            out.line=string.format("BOX %02d / %s",read.bay,string.upper(s.entries[id].short_name or s.entries[id].driver_name or s.entries[id].driver))
        end
        if read.state=="PIT_APPROACH" and read.bay and read.bay>0 and read.bay_distance and read.bay_distance<=BRAKE_ZONE then
            out.line=string.format("BOX %02d / %s",read.bay,PIT_WORDS.BRAKE)
        elseif read.state=="PIT_SERVICING" and k.tyres then
            out.sub="FITTING "..tyres_core.label(k.tyres.compound)..(read.held and "" or "")      -- the compound goes on at 74 % of the service
        end
        if read.state=="PIT_APPROACH" and read.straighten and read.bay and read.bay>0 then out.line=string.format("BOX %02d / %s",read.bay,PIT_WORDS.STRAIGHTEN) end
        -- the stop was asked for and the lane has not taken the racer yet: the advisor's entry notice (the lane mouth within `entry_distance`, with the metres) and the estimate of
        -- where the racer rejoins, which it computes for exactly this state; the same button cancels it. Until package 10 this state never reached the advisor (the readout is
        -- non-nil from PIT_REQUESTED on), so PIT ENTRY APPROACHING, the distance and the estimate could not show.
        if read.state=="PIT_REQUESTED" then
            local word=advisor.assist(s,id,k)
            if word then
                if word.key=="entry" then out.line=word.text end
                out.sub=word.sub or ""
            end
            out.hint=key..": "..M.PIT_HINTS.cancel
        end
        -- the next set (a human's own stop): the compound that will be fitted, and the word of the button that changes it
        if read.pick then out.sub="NEXT SET "..tyres_core.label(read.pick);out.hint=key..": "..M.PIT_HINTS.change end
        out.warn=read.state=="PIT_WAITING"
        out.hot=read.state=="PIT_SERVICING" or read.service_done and true or false
    elseif k.tyres then
        -- the assistant (game/core/pit/advisor.lua): a suggestion from the real state of the race, never a decision. A message
        -- is shown for `hold` seconds when it appears (and once more every lap while it holds), then the plain rubber line returns:
        -- it informs, it does not nag. Estimates are marked EST.
        local mem=out.memory
        if not mem then mem={key="",since=-100,lap=-1};out.memory=mem end
        -- the hold clock starts at GO: on the grid the corner is hidden behind the tyre panel, a message shown there would run out unseen
        local word=s.race.phase=="racing" and advisor.assist(s,id,k) or nil
        out.show=true
        -- `now` is the HUD's own steady clock: the session clock follows the music and can jump at the start
        local lap=s.race.drivers[id] and s.race.drivers[id].laps or 0
        if word and (word.key~=mem.key or (lap~=mem.lap and word.status~="INFO")) then mem.key,mem.since,mem.lap=word.key,now,lap end
        if word then mem.word=word end
        -- a message that flickers away (the road crosses a threshold for a moment) stays up for the rest of its hold: it informs, it does not blink
        if not word then
            mem.key=""
            if mem.word and now-mem.since<=assist_hold then word=mem.word else mem.word=nil end
        end
        local live=word and now-mem.since<=assist_hold
        local text=rubber(k)
        gauge(out,k)
        if live and word.text~="" then
            -- the message, the estimate under it (when the message is about a stop), the rubber as a gauge beside the estimate (it used to be replaced by the estimate, so the wear
            -- was invisible exactly while the game recommended a stop) and the kicker row: OPTIONAL and the pit button's word, or ADVICE when the message is not about a stop
            out.line=word.text;out.sub=word.sub or ""
            out.gauge="sub"
            local stop=not M.ADVICE_ONLY[word.key]
            out.kicker=stop and M.PIT_HINTS.optional or M.PIT_HINTS.advice
            out.hint=stop and (key..": "..M.PIT_HINTS.pit) or ""
            out.advice=true
            out.warn=word.status=="PLAN"
            out.hot=word.status=="NOW"
        else
            out.line=text;out.sub=live and word.sub or ""
            out.gauge="line"
            out.warn=(k.tyres.condition or 1)<.3 or (k.tyres.damage or 0)>=damage_data.warn
        end
    end
end
-- The tyre choice on the grid (two panels, w_tyres.lua): the left one says what the sky and the road do now and what the forecast believes for the three
-- stretches of the race (an estimate, marked), the right one lists the compounds on offer with what each is for and what the forecast makes of its grip next to the
-- best compound on offer. Every value is the game's own (pit/choice.lua view); a value the game did not compute is left out, never replaced by a guess.
-- The fixed words are exported for tests/ui_text_fit.lua: each must fit its column at 18 units.
local TYRE_SUITS={dry="DRY ROAD",wet="WET ROAD",snow="SNOW ROAD"}
M.TYRE_WORDS={head="TYRES",lock="LOCKS AT GO",hint="STEER < > TO CHANGE",sure="~ ESTIMATE",unsure="~ UNSURE",best="BEST GRIP",
    recommended="RECOMMENDED",selected="SELECTED",suits=TYRE_SUITS,start="START RACE",start_key="ENTER / A"}
-- The word that counts the wait on the grid (right of the title while the START RACE button is up).
function M.tyre_auto(seconds) return string.format("AUTO START %d S",math.max(0,math.ceil(seconds))) end
function M.tyre_grip(option)
    if option.loss==nil then return "" end
    return option.loss<=0 and M.TYRE_WORDS.best or string.format("-%d%% GRIP",option.loss)
end
local function grid(v,s,id)
    local t=v.tyres
    t.show=false
    local view=choice.view(s,id)
    if not view then return end
    local words=M.TYRE_WORDS
    t.show=true
    t.now,t.road="NOW  "..view.sky,"ROAD  "..view.road
    t.chips=t.chips or {}
    for i,stretch in ipairs(view.stretch) do
        -- short words so the line fits the column: "RAIN?" = possible, "RAIN" = likely; "~" marks the believed chance (an estimate)
        local word=stretch.text:gsub(" POSSIBLE","?"):gsub(" LIKELY","")
        local chip=t.chips[i] or {}
        chip.text=stretch.name.." "..word..(stretch.percent>0 and " ~"..stretch.percent.."%" or "")
        chip.kind=word:find("^SNOW") and "snow" or word:find("^RAIN") and "rain" or "dry"
        t.chips[i]=chip
    end
    t.sure=view.confident and words.sure or words.unsure
    t.head,t.lock,t.hint=words.head,words.lock,words.hint
    -- the grid waits for the person: a START RACE button, the key, the seconds left (a bar and the word right of the title)
    if view.hold then
        t.hold=t.hold or {}
        t.hold.k=view.hold.total>0 and math.min(1,view.hold.left/view.hold.total) or 0
        t.lock=M.tyre_auto(view.hold.left)
        t.start,t.start_key=words.start,words.start_key
    else t.hold=nil end
    t.cards=t.cards or {}
    for i=#t.cards,#view.options+1,-1 do t.cards[i]=nil end
    for i,option in ipairs(view.options) do
        local card=t.cards[i] or {}
        card.id,card.label=option.id,option.label
        card.selected=option.selected;card.recommended=option.recommended
        card.tag=option.recommended and words.recommended or (option.selected and words.selected or "")
        card.suits=TYRE_SUITS[option.id] or ""
        card.grip=M.tyre_grip(option)
        t.cards[i]=card
    end
end
function M.build(m,s,id,d,k,ctx)
    local v,race=m.v,s.race
    local dt=ctx.dt or 0
    local racing=race.phase=="racing" and not race.paused
    local fa,age=m.fade,m.clock-m.fade.t0
    for i=1,4 do v.fade[i]=seg(age,(i-1)*fa.stagger,(i-1)*fa.stagger+fa.dur,outcubic) end
    position(m,v,s,race);times(m,v,race,d)
    local lap,laps,final=derive.lap_state(d,s.track)
    v.lap.n,v.lap.laps,v.lap.final=lap,laps,final
    local ahead,behind=derive.neighbors(race,id)
    rival(m,v.rivals.ahead,s,d,k,ahead,dt);rival(m,v.rivals.behind,s,d,k,behind,dt)
    groove(m,v,s,k);drift(v,k)
    local st=s.scoring and s.scoring[id]
    v.riff.score,v.riff.style=st and st.total or 0,st and st.multiplier or 1
    local fb=triggers.feedback_of(s,id)
    v.feed.text=fb and fb.time>0 and fb.text or ""
    v.feed.alpha,v.feed.dy=fb and math.min(1,fb.time*3) or 0,fb and (1.5-math.min(1.5,fb.time))*8 or 0
    v.speed.kmh=math.floor(math.max(0,k.speed or 0)*3.6+.5)
    v.speed.boosted=((k.boost_time or 0)>0 or (k.remix_time or 0)>0) and true or false
    v.speed.off_track=(racing and not d.finished and k.surface=="offroad") and true or false
    guidance(m,v,s,id,d,racing,dt);start(m,v,s,d,ctx);finish(m,v,d);weather(m,v,s,k);pit(v,s,k,id,m.clock,ctx.pit_key);grid(v,s,id);map(m,v,s,id)
    v.accent=m.accent
    v.callouts=callouts.view(m.q)
    require("game.ui.hud.detail").apply(v,ctx.compact)
    v.debug.on=s.debug and true or false
    v.debug.line=s.debug and string.format("CP %d -> %d / %s / v %.1f %.1f %.1f / %s",d.last_gate,d.next_gate,
        tostring(k.surface),k.vx or 0,k.vy or 0,k.vz or 0,string.upper(s.section or "")) or ""
    if s.debug then v.debug.weather_a,v.debug.weather_b,v.debug.weather_c,v.debug.weather_d,v.debug.weather_e,v.debug.weather_f=require("game.core.weather.debug").lines(s) else v.debug.weather_a,v.debug.weather_b,v.debug.weather_c,v.debug.weather_d,v.debug.weather_e,v.debug.weather_f="","","","","","" end
    return v
end
return M
