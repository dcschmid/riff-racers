-- The grid waits for the person who has a weather call to make, a retry keeps the pick, a pointer picks and starts (UI sprint 2, package 07 follow-up).
-- Pure Lua: the real race manager, choice rules, tyre geometry and input router with the real device layer; no engine.
hash=hash or function(v) return v end
sys=sys or {get_config_string=function(_,default) return default end,get_sys_info=function() return {system_name="Linux"} end,get_engine_info=function() return {is_debug=false} end}
window=window or {get_size=function() return 1280,720 end}
local checks=0
local function check(ok,message) checks=checks+1;assert(ok,message) end
local manager=require "game.core.race.manager"
local choice=require "game.core.pit.choice"
local weather=require "game.core.weather.manager"
local forecast=require "game.core.pit.forecast"
local geometry=require "game.ui.hud.tyre_layout"
local frame=require "game.ui.common.frame"

-- 1. the race manager: no wait is the old behaviour; a wait ends by itself, by a start key, never while paused, and the opening does not count it
local function race(hold)
    local r=manager.new({checkpoints={{},{},{}},points={}},1)
    if hold then r.hold,r.hold_total=hold,hold end
    return r
end
local r=race()
check(manager.start(r) and r.phase=="countdown","without a wait the countdown starts at once, as it always did")
check(not manager.release(r),"release does nothing when nothing waits")
r=race(10)
check(not manager.start(r) and r.phase=="ready","a waiting grid refuses the ordinary start")
for _=1,60 do manager.step(r,1/60) end
check(r.phase=="ready" and math.abs(r.hold-9)<.02,"it counts the wait down in game time")
r.paused=true;for _=1,120 do manager.step(r,1/60) end;r.paused=false
check(r.phase=="ready" and math.abs(r.hold-9)<.02,"a paused race does not count the wait")
for _=1,60*9+5 do manager.step(r,1/60) end
check(r.phase=="countdown" and r.hold==nil and r.hold_total==nil,"after ten seconds the countdown starts by itself and the wait is gone")
r=race(10)
for _=1,30 do manager.step(r,1/60) end
check(manager.release(r) and r.phase=="countdown" and r.hold==nil,"a start key ends the wait at once")
check(not manager.release(r),"a second press finds nothing waiting (no double start)")
for _=1,60*3+5 do manager.step(r,1/60) end
check(r.phase=="racing","the countdown, GO and the race go on as before")
-- the opening: its seconds are not the wait; skipping it leaves the wait; without a wait the old automatic start stays
package.loaded["game.core.race.intro"]={step=function(p,dt) p.t=p.t+dt;if p.t>=4 then p.finished=true end return p.finished end,
    finish=function(p) p.finished=true end}
r=race(5);r.intro={t=0,active=true,finished=false}
for _=1,60*3 do manager.step(r,1/60) end
check(r.phase=="ready" and r.hold==5,"the wait does not run while the opening plays")
for _=1,60*3 do manager.step(r,1/60) end
check(r.phase=="ready" and r.hold<5 and r.hold>2.5,"after the opening it counts down")
r=race(5);r.intro={t=0,active=true,finished=false}
check(manager.skip_intro(r) and r.phase=="ready" and r.hold==5,"skipping the opening leaves the grid waiting")
r=race();r.intro={t=0,active=true,finished=false}
for _=1,60*5 do manager.step(r,1/60) end
check(r.phase=="countdown","an opening with nothing waiting starts the countdown when it ends, as before")

-- 2. which races wait: exactly one human on the solo HUD, with a forecast that asks for a call
local function session(track,seed,mode)
    local w=weather.new(track,{seed=seed,laps=7})
    local s={track={id=track,laps=7,checkpoints={{},{},{},{}}},seed=seed,weather=w,pit={busy={}},grid_tyres={},clock={time=0},mode=mode or "solo",
        race={phase="ready",track={laps=7,checkpoints={{},{},{},{}}},drivers={}},participants={},ai={},entries={},karts={},
        ai_config={quality=true,personalities={}}}
    for i=1,12 do
        s.participants[i]={type=i==1 and "human" or "ai",player_slot=i==1 and 1 or nil}
        s.race.drivers[i]={laps=0,progress=0,position=i,lap_times={}}
        s.entries[i]={driver="d"..i}
        s.ai_config.personalities[i]={risk=i/12,patience=1-i/12,weather={rain_skill=i/12,snow_skill=.5}}
    end
    return s
end
local dry_seed,wet_seed
for seed=1,400 do
    local s=session("iron_chorus",seed);choice.init(s,{})
    local call=choice.needs_call(s,1)
    if call and not wet_seed then wet_seed=seed end
    if not call and not dry_seed then dry_seed=seed end
    if dry_seed and wet_seed then break end
end
check(dry_seed and wet_seed,"both a plainly dry forecast and one that asks for a call exist")
local s=session("iron_chorus",wet_seed);choice.init(s,{})
check(choice.hold_seconds(s)==choice.HOLD and choice.HOLD==10,"a forecast that asks for a call: the grid waits ten seconds")
s=session("iron_chorus",dry_seed);choice.init(s,{})
check(choice.hold_seconds(s)==nil,"a plainly dry forecast: no wait")
local panel=s.tyre_panel[1]
for _,stretch in ipairs(panel.stretch) do check(stretch.text=="DRY","a dry forecast has three DRY stretches (the wait's own test)") end
s=session("iron_chorus",wet_seed,"coop");choice.init(s,{})
check(choice.hold_seconds(s)==nil,"co-op never waits (it has its own flow)")
s=session("iron_chorus",wet_seed);s.participants[2].type="human";choice.init(s,{})
check(choice.hold_seconds(s)==nil,"two humans never wait")
s=session("iron_chorus",wet_seed);s.weather=weather.disabled();choice.init(s,{})
check(choice.hold_seconds(s)==nil,"no weather, no panel, no wait")
local snow=session("frostfire_run",9);choice.init(snow,{})
check(choice.needs_call(snow,1)==(snow.tyre_panel[1].pick~="dry" or choice.needs_call(snow,1)),"snow tracks use the same rule")

-- 3. the view says how long the wait is; a click selects by name
s=session("iron_chorus",wet_seed);choice.init(s,{})
check(choice.view(s,1).hold==nil,"no wait: the view carries no hold")
s.race.hold,s.race.hold_total=7.25,10
local view=choice.view(s,1)
check(view.hold and view.hold.left==7.25 and view.hold.total==10,"the view carries the seconds left and the whole wait")
local other=view.options[1].selected and view.options[2].id or view.options[1].id
check(choice.select(s,1,other) and s.tyre_pick[1]==other and s.grid_tyres[1]==other,"select picks a compound that is on offer")
check(not choice.select(s,1,"snow"),"a compound the track does not offer cannot be selected")
check(not choice.select(s,1,"nonsense") and s.tyre_pick[1]==other,"an unknown name changes nothing")
s.race.phase="racing"
check(not choice.select(s,1,"dry"==other and "wet" or "dry") and s.tyre_pick[1]==other,"after the start the choice is locked")

-- 4. a retry keeps the pick of the same race and nothing else
s=session("iron_chorus",wet_seed);choice.init(s,{})
local recommended=s.tyre_panel[1].pick
local flipped=recommended=="wet" and "dry" or "wet"
local again=session("iron_chorus",wet_seed);choice.init(again,{tyre_picks={seed=wet_seed,picks={[1]=flipped}}})
check(again.tyre_pick[1]==flipped and again.grid_tyres[1]==flipped,"the same race: the earlier pick is selected again")
check(again.tyre_panel[1].pick==recommended and choice.view(again,1).pick==recommended,"the recommendation is still the forecast's, only the selection is carried")
again=session("iron_chorus",wet_seed);choice.init(again,{tyre_picks={seed=wet_seed+1,picks={[1]=flipped}}})
check(again.tyre_pick[1]==recommended,"another race (another seed): the pick is ignored")
again=session("iron_chorus",wet_seed);choice.init(again,{tyre_picks={seed=wet_seed,picks={[1]="snow"}}})
check(again.tyre_pick[1]==recommended,"a compound this track does not offer is ignored")
again=session("iron_chorus",wet_seed);choice.init(again,{})
check(again.tyre_pick[1]==recommended,"no options: the recommendation")
local race_options=require "game.app.race_options"
local state=require "game.app.state"
state.launch={seed=wet_seed}
race_options.remember_tyres({seed=wet_seed,tyre_pick={[1]=flipped}})
check(state.launch.tyre_picks and state.launch.tyre_picks.seed==wet_seed and state.launch.tyre_picks.picks[1]==flipped,"a retry remembers the pick with its race seed")
race_options.remember_tyres({seed=wet_seed+9,tyre_pick={[1]=flipped}})
check(state.launch.tyre_picks==nil,"a session of another race is not remembered")
race_options.remember_tyres({seed=wet_seed})
check(state.launch.tyre_picks==nil,"no panel, nothing to remember")

-- 5. the geometry the widget draws and the router tests. An input action carries the project display's coordinates (1280 x 720, stretched over the window),
-- so the test goes from a canvas point to the action coordinate the engine would report for the real window (measured: window pixel 1634,772 of 1920 x 1080 arrives as 1090,205).
local f=frame.compute(1280,720)
local function action_xy(frame_,cx,cy)        -- canvas point -> what the engine reports (project coordinates, origin bottom left)
    local wx,wy=(cx-640)*frame_.u+frame_.w/2,(cy-360)*frame_.u+frame_.h/2
    return wx*1280/frame_.w,wy*720/frame_.h
end
local rects=geometry.rects(f,1,2,true)
check(#rects.cards==2 and rects.start,"two cards and the START row while the grid waits")
check(geometry.rects(f,1,2,false).start==nil,"no START row when it does not wait")
local function centre(b) return (b[1]+b[3])/2,(b[2]+b[4])/2 end
local function hit_at(frame_,rect_set,n,hold,part) local cx,cy=centre(part);local ax,ay=action_xy(frame_,cx,cy);return geometry.hit(frame_,1,n,hold,ax,ay) end
check(hit_at(f,rects,2,true,rects.cards[1])==1,"the middle of the first card hits it")
check(hit_at(f,rects,2,true,rects.cards[2])==2,"the middle of the second card hits it")
check(hit_at(f,rects,2,true,rects.start)=="start","the middle of START RACE hits it")
local ax,ay=action_xy(f,centre(rects.start))
local without=geometry.hit(f,1,2,false,ax,ay)
check(type(without)~="string","without the wait the START row is not there")
check(geometry.hit(f,1,2,true,100,100)==nil and geometry.hit(f,1,2,true,640,360)==nil,"the middle of the screen and the left corner hit nothing")
for _,size in ipairs({{1920,1080},{1280,800},{2560,1440},{1024,768},{2560,1080}}) do
    local fr=frame.compute(size[1],size[2])
    local r=geometry.rects(fr,1,2,true)
    check(hit_at(fr,r,2,true,r.cards[1])==1 and hit_at(fr,r,2,true,r.cards[2])==2 and hit_at(fr,r,2,true,r.start)=="start",
        string.format("every part is hit at its own middle in a %dx%d window (the engine stretches the pointer over any shape)",size[1],size[2]))
end
-- the measured case: a click at window pixel (1634,772) of a 1920x1080 window arrives as (1090,205) and is on the first card
local big=frame.compute(1920,1080)
check(geometry.hit(big,1,2,true,1090,205)==1 and geometry.hit(big,1,2,true,1090,72)=="start","the measured engine coordinates of the 1920x1080 run hit the first card and START RACE")
local scaled=geometry.rects(f,1.2,2,true)
check(scaled.cards[1][3]-scaled.cards[1][1]>rects.cards[1][3]-rects.cards[1][1],"HUD SCALE grows the hit areas with the panel")
-- the panel never grows past its cluster extent (layout.lua GR)
local layout=require "game.ui.hud.layout"
for n=1,3 do for _,hold in ipairs({false,true}) do check(geometry.gr_height(n,hold)<=layout.extent.GR[4],"the right panel fits its cluster extent") end end
check(geometry.GL_H<=layout.extent.GL[4],"the left panel fits its cluster extent")

-- 6. the router: Enter / A / Start ends the wait once, a second tap of the Confirm that began the race does not, Esc pauses, clicks pick and start
local devices=require "game.core.input.devices"
local router=require "game.app.input_router"
local bridge=require "game.core.session"
local now=100
devices.clock=function() return now end
local self={nav=require("game.ui.common.navigation").new()}
local commands={}
local flow={command=function(_,name) commands[#commands+1]=name end,enter=function() end,pause=function() commands[#commands+1]="pause" end,resume=function() end,showcase=function() end}
local function dispatch() end
local function send(id,action) return router.handle(self,id,action,flow,dispatch) end
local function later(seconds) now=now+(seconds or 5) end
local function grid(hold)
    devices.reset();devices.solo(devices.devices.keyboard)
    state.current="RACE";self.boot=nil;state.confirm_double=false
    local g=session("iron_chorus",wet_seed);choice.init(g,{})
    g.race.phase="ready"
    if hold then g.race.hold,g.race.hold_total=10,10 end
    bridge.current=g;commands={}
    return g
end
local g=grid(true)
later();send("start",{pressed=true});send("start",{released=true})
check(#commands==1 and commands[1]=="grid_start","Enter during the wait asks for the start")
commands={};later();send("pad_confirm",{pressed=true});send("pad_confirm",{released=true})
check(commands[1]=="grid_start","a pad's A does too")
g=grid(true);later();send("pad_start",{pressed=true});send("pad_start",{released=true})
check(commands[1]=="grid_start" and commands[2]==nil,"and Start (it pauses a running race, it starts a waiting grid)")
g=grid(true)
state.confirm_prev,state.confirm_at=nil,nil
later();send("start",{pressed=true});send("start",{released=true})
check(commands[1]=="grid_start","the first tap starts")
g=grid(true);commands={}
state.confirm_prev,state.confirm_at=nil,nil
later();send("pad_confirm",{pressed=true});send("pad_confirm",{released=true})     -- the Confirm that began the race (YES, START RACE) ...
later(.1);commands={};send("start",{pressed=true});send("start",{released=true})   -- ... tapped twice 100 ms later
check(commands[1]~="grid_start","a second tap 100 ms after the first is a double tap and starts nothing")
later()
g=grid(true);later();send("back",{pressed=true});send("back",{released=true})
check(commands[1]=="pause","Esc pauses the waiting grid as it pauses the race")
g=grid(false);g.race.phase="countdown"
later();send("start",{pressed=true});send("start",{released=true})
check(commands[1]==nil,"Enter during the countdown starts nothing (as before)")
-- steering picks during the wait too
g=grid(true);local before=g.tyre_pick[1]
send("key_right",{pressed=true});send("key_right",{released=true})
check(g.tyre_pick[1]~=before,"steering picks the compound while the grid waits")
-- pointer
local function click(px,py,pressed) return send("click",{pressed=pressed~=false,released=pressed==false,x=px,y=py}) end
g=grid(true);local pick=g.tyre_pick[1]
local rect=geometry.rects(f,layout.hud_scale(),2,true)
local want=choice.view(g,1).options[1].selected and 2 or 1
x,y=centre(rect.cards[want]);click(x,y)
check(g.tyre_pick[1]==choice.view(g,1).options[want].id and g.tyre_pick[1]~=pick,"a click on a card selects that compound")
commands={};x,y=centre(rect.start);click(x,y)
check(commands[1]=="grid_start","a click on START RACE asks for the start")
commands={};click(100,100)
check(commands[1]==nil,"a click elsewhere does nothing")
g=grid(false);g.race.phase="countdown";commands={}
local rect2=geometry.rects(f,layout.hud_scale(),2,false)
x,y=centre(rect2.cards[1]);local sel=choice.view(g,1).options[1].id;click(x,y)
check(g.tyre_pick[1]==sel,"in the countdown a click on a card selects it too")
x,y=centre(geometry.rects(f,layout.hud_scale(),2,true).start);commands={};click(x,y)
check(commands[1]==nil,"there is no START button in the countdown")
g=grid(false);g.race.phase="racing";before=g.tyre_pick[1];x,y=centre(rect2.cards[1]);click(x,y)
check(g.tyre_pick[1]==before,"a click during the race changes nothing")
-- 7. the command the router sends exists once in the flow (a first version reused the name of the track screen's RACE SETUP button and opened the difficulty page)
local flow_source=assert(io.open("game/app/flow.lua","rb")):read("a")
local _,known=flow_source:gsub('command=="grid_start"',"")
check(known==1,"flow.lua handles grid_start exactly once")
check(not flow_source:find('command=="grid_start" and',1,true),"and nothing else is hung on it")
print(string.format("GRID HOLD PASS: %d assertions",checks))
