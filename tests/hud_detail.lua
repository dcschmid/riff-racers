-- HUD detail level (Settings > Accessibility > HUD DETAIL): FULL is the unchanged HUD, COMPACT hides only the steady secondary
-- readouts (weather line, plain rubber line, BEST row) and never a recommendation, a warning, a pit process or a new best.
-- Pure Lua on the view table; the engine probes (hud-shots, settings probes) show the drawn result.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local model=require "game.ui.hud.model"
local sample=require "game.ui.hud.sample"
local preview=require "game.ui.hud.preview"
local detail=require "game.ui.hud.detail"
local schema=require "game.core.preferences.schema"
local n=0
local function check(c,msg) n=n+1;assert(c,msg) end
local DT=.05
local function ctx(over)
    local c={dt=DT,track_id="sample_ring"}
    for k,v in pairs(over or {}) do c[k]=v end
    return c
end
local function adv(m,s,seconds,over)
    local v
    for _=1,math.max(1,math.floor(seconds/DT+.5)) do v=model.step(m,s,ctx(over)) end
    return v
end

-- schema: a new, safe preference. FULL by default, only two values, an unknown or damaged value falls back to FULL.
local d=schema.by_id["accessibility.hud_detail"]
check(d and d.default=="FULL" and #d.values==2 and d.values[1]=="FULL" and d.values[2]=="COMPACT","hud_detail is FULL / COMPACT, default FULL")
check(schema.get({},"accessibility.hud_detail")=="FULL","an empty profile reads FULL")
check(schema.get({preferences={accessibility={hud_detail="TINY"}}},"accessibility.hud_detail")=="FULL","a damaged value reads FULL")
check(schema.get({preferences={accessibility={hud_detail="COMPACT"}}},"accessibility.hud_detail")=="COMPACT","COMPACT is kept")
local profile={}
schema.set(profile,"accessibility.hud_detail","COMPACT")
check(schema.sanitize(profile).accessibility.hud_detail=="COMPACT","the value survives sanitize (save/load)")
check(detail.compact("COMPACT") and not detail.compact("FULL") and not detail.compact(nil),"only COMPACT thins the HUD")
-- the settings stay reachable on one page (7 visible rows)
local rows=require("game.ui.settings.model").rows("accessibility",1,function() return true end,false,false)
check(#rows<=require("game.ui.settings.model").VISIBLE,"every accessibility row fits the page")

-- weather: a steady CLEAR is news only for the first seconds; a road note is always news.
local function weather_session(road_wetness)
    local s=sample.session({laps=3,drivers=8})
    s.weather={enabled=true,current_state="clear",snow_amount=0,road_wetness=road_wetness or 0,precipitation=0,snow_intensity=0}
    return s
end
local s=weather_session()
local m=model.new()
local v=model.step(m,s,ctx({compact=true}))
check(v.compact and v.weather.show,"a weather change is shown even in COMPACT (pulse)")
v=adv(m,s,4,{compact=true})
check(v.weather.pulse<=0 and not v.weather.show,"steady CLEAR disappears in COMPACT after the pulse")
v=adv(m,s,.1,{compact=false})
check(not v.compact and v.weather.show,"FULL shows the same weather again, nothing was stored")
s.weather.road_wetness=.6
v=adv(m,s,.1,{compact=true})
check(v.weather.road=="WET ROAD" and v.weather.show,"a road note stays visible in COMPACT")
s.weather.current_state="rain"
v=adv(m,s,.1,{compact=true})
check(v.weather.show,"a changed state pulses again")

-- times: BEST row hidden in COMPACT until this race sets a new best.
s=sample.session({laps=3,drivers=8})
m=model.new()
v=adv(m,s,1,{compact=true})
check(v.times.best_hidden and not v.times.best.new,"BEST row hidden in COMPACT without a new best")
v=adv(m,s,1,{compact=false})
check(not v.times.best_hidden,"FULL always shows the BEST row")
local driver=s.race.drivers[1]
driver.laps,driver.lap_start,driver.best_lap,driver.passed=1,40,40,#s.track.checkpoints
s.race.elapsed=s.race.elapsed+1
v=adv(m,s,.5,{compact=true,records={sample_ring={overall={best_lap=90}}}})
check(v.times.best.new==false or not v.times.best_hidden,"a new best lap is never hidden")

-- pit: the plain rubber line is hidden, the assistant message, thin rubber and the pit machine stay.
local p=preview.new("assist_dry")
m=model.new()
v=adv(m,p.s,.5,{compact=false})
check(v.pit.show,"FULL: the pit corner is drawn")
local full_advice,full_warn=v.pit.advice,v.pit.warn
m=model.new()
v=adv(m,p.s,.5,{compact=true})
check(v.pit.show==(full_advice or full_warn or v.pit.hot or v.pit.machine) and v.pit.show,"COMPACT keeps an assistant message or thin rubber")
check(full_advice or full_warn,"the dry-rubber scenario is a real recommendation, not a steady line")
-- a healthy set with no message: only the plain line, so COMPACT hides it
p=preview.new("assist_dry")
p.s.karts[1].tyres.condition=.95
m=model.new()
v=adv(m,p.s,.5,{compact=false})
local plain_full=v.pit.show and not (v.pit.advice or v.pit.warn or v.pit.hot or v.pit.machine)
p=preview.new("assist_dry")
p.s.karts[1].tyres.condition=.95
m=model.new()
v=adv(m,p.s,.5,{compact=true})
check(plain_full,"the healthy-rubber fixture is a plain line (not a message)")
check(not v.pit.show,"the plain rubber line is hidden in COMPACT")
-- applying the filter by hand: a pit process (machine) always stays
local hand={weather={show=true,pulse=0,road=""},pit={show=true,machine=true,advice=false,warn=false,hot=false},times={best={new=false}}}
detail.apply(hand,true)
check(hand.pit.show and not hand.weather.show and hand.times.best_hidden,"the pit machine stays, steady weather and BEST go")
hand.pit.machine=false
detail.apply(hand,true)
check(not hand.pit.show,"without a message, warning or process the pit line goes")
detail.apply(hand,false)
check(not hand.times.best_hidden and not hand.compact,"FULL clears the flag")
print("HUD DETAIL PASS: "..n.." checks")
