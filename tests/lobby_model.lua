-- Co-op lobby and mode-select view-model contract: card states, shared status, device copy, rules read from content and
-- the sound events a status change implies. Pure Lua; the layout itself is checked by the coop-shots probe.
local devices=require "game.core.input.devices"
local model=require "game.ui.coop.model"
local cues=require "game.ui.coop.cues"
local identity=require "game.ui.coop.identity"
local layout=require "game.ui.coop.layout"
local profile=require "game.core.progression.profile"
local tour=require "game.core.coop.tour"
local difficulty=require "game.core.race.difficulty"
local sounds=require "game.content.audio.sounds"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function pad(index,name) return devices.handle("pad_connected",{gamepad=index,gamepad_name=name}) end
local function lobby() return model.lobby(model.snapshot()) end
local function ascii(text) return not tostring(text):find("[^\32-\126]") end

-- Empty lobby: both cards open, only slot 1 lists the keyboard, the keyboard is the one connected device.
devices.reset();devices.lobby()
local m=lobby()
check(#m.cards==2 and m.cards[1].status=="empty" and m.cards[2].status=="empty","two empty cards")
check(m.cards[1].prompt=="PRESS CONFIRM TO JOIN" and m.cards[1].word==nil,"one state line per empty card")
check(m.cards[1].accepts.keyboard and not m.cards[2].accepts.keyboard and m.cards[2].accepts.gamepad,"keyboard joins slot 1 only")
check(m.status.level=="waiting" and m.status.headline=="WAITING FOR PLAYERS" and m.status.sub=="0 / 2 RACERS READY","waiting status")
check(#m.devices==2 and m.devices[1].kind=="keyboard" and m.devices[1].status=="AVAILABLE" and m.devices[2].status=="NOT CONNECTED","real keyboard plus absent-controller status")
check(m.cards[1].available and not m.cards[2].available,"only P1 can join the available keyboard")

-- Joined and ready flow with a controller whose OS name is shown beside its label.
devices.join(devices.devices.keyboard)
local a=pad(0,"Xbox 360 Controller");devices.join(a)
m=lobby()
check(m.cards[1].status=="joined" and m.cards[1].label=="KEYBOARD" and m.cards[1].name==nil,"keyboard card")
check(m.cards[2].label=="CONTROLLER 1" and m.cards[2].name=="XBOX 360 CONTROLLER" and m.cards[2].word=="NOT READY","controller card")
check(m.status.level=="ready_up" and m.status.headline=="READY UP" and not m.status.can_continue,"both joined, nobody ready")
check(m.devices[1].owner=="PLAYER 1" and m.devices[2].owner=="PLAYER 2" and m.devices[2].slot==2,"device list names its owners")
devices.toggle_ready(2);m=lobby()
check(m.ready==1 and m.status.sub=="1 / 2 RACERS READY" and m.cards[2].prompt=="READY" and m.cards[2].word==nil,"one ready")
devices.toggle_ready(1);m=lobby()
check(m.status.level=="band" and m.status.headline=="BAND READY" and m.status.sub=="2 / 2 RACERS READY","band ready")
check(m.status.can_continue and m.status.hint=="CONFIRM TO CONTINUE","continue is offered, not taken")

-- Hot-plug: a lost controller is its own state, blocks Continue, and is told apart from the new device.
devices.handle("pad_disconnected",{gamepad=0});m=lobby()
check(m.cards[2].status=="lost" and m.cards[2].prompt=="CONTROLLER DISCONNECTED" and m.cards[2].label=="CONTROLLER 1","lost card keeps its label")
check(m.status.level=="lost" and m.lost==2 and not m.status.can_continue and m.status.sub:find("PLAYER 2"),"lost status blocks continue")
check(#m.devices==2 and m.devices[2].status=="DISCONNECTED" and m.devices[2].slot==2,"lost owner remains visibly disconnected")
check(m.cards[2].help==model.LOST_HELP and m.status.sub:find("RECONNECT"),"with nothing available the only way out is to reconnect")
local b=pad(0,"Xbox 360 Controller");m=lobby()
check(m.devices[2].status=="DISCONNECTED" and m.devices[3].status=="AVAILABLE" and m.cards[2].status=="lost","old owner and available reconnected pad remain distinct")
check(m.cards[2].help==model.LOST_AVAILABLE and m.status.sub:find("AVAILABLE DEVICE"),"an available device can take over the lost slot")
check(devices.claim(2,b) and lobby().cards[2].status=="ready","claim restores the slot")
devices.handle("pad_disconnected",{gamepad=0});check(devices.release(2) and lobby().cards[2].status=="empty" and not devices.release(2),"a lost slot can be released once")

devices.reset();devices.lobby()
devices.handle("pad_connected",{gamepad=2,gamepad_name="Unknown USB pad",gamepad_unknown=true});m=lobby()
check(m.devices[2].status=="UNMAPPED" and m.devices[2].label=="CONTROLLER 3","unmapped controller is identified honestly")
check(not m.cards[2].available and not devices.join(devices.pads[2]),"unmapped input cannot be offered as joinable")

-- Copy hygiene: ASCII only (the fonts have no more), capped, deduplicated.
check(model.clean("Contr\195\180leur \226\156\147  X",28)=="CONTRLEUR X","non-ASCII is dropped")
check(#model.clean(string.rep("abc ",20),28)==28,"names are capped")
check(model.name({kind="gamepad",label="Controller 4",name="controller 4"})==nil,"a name equal to the label adds nothing")

-- Refusals and the notice window.
devices.reset();devices.lobby();local c=pad(0);devices.join(c)
check(devices.refusal(devices.devices.keyboard)=="keyboard_taken","keyboard blocked by a controller in slot 1")
devices.join(pad(1));check(devices.refusal(pad(2))=="full" and devices.refusal(devices.devices.keyboard)=="full","both slots taken")
local cards={devices.card(1),devices.card(2)}
check(model.lobby({cards=cards,devices={},slots=2,notice={reason="keyboard_taken",at=10},now=11}).notice==model.NOTICE.keyboard_taken,"notice shows")
check(model.lobby({cards=cards,devices={},slots=2,notice={reason="keyboard_taken",at=10},now=10+model.NOTICE_SECONDS+.1}).notice==nil,"notice expires")

-- Co-op Mode Select copy comes from content, never from literals that could drift.
local p=profile.sanitize({})
local legs=tour.tracks("metal_world_1")
local s=model.select{profile=p,cards={},ready=true}
check(#s.cards==2 and s.cards[1].command=="coop_single" and s.cards[2].command=="coop_tour" and not s.blocked,"two modes")
check(s.cards[2].title=="METAL WORLD 1 CO-OP TOUR" and s.cards[2].desc:find(tostring(#legs)) and s.cards[2].desc:find("Heavy Metal"),"tour card states length and world")
check(s.tour.detail:find("BRONZE 60") and s.tour.detail:find("SILVER 90") and s.tour.detail:find("GOLD 120"),"ratings come from coop.json")
check(#s.tour.stops==#legs and s.tour.stops[1].state=="next" and s.tour.stops[2].state=="open","tour path before a start")
check(s.single.unlocked==1 and s.single.total==#legs and s.single.detail:find("1 / "..#legs.." TRACKS UNLOCKED"),"fresh profile has one open track")
check(s.rules[3]:find("top 3") and #s.rules==4,"rules read the unlock threshold")
tour.start(p,"metal_world_1","headliner",{},{})
local run=p.coop_tours.active;run.legs[1]={race_id="r1",track_id=legs[1]};run.team_points=47
s=model.select{profile=p,cards={},ready=true}
check(#s.cards==3 and s.cards[3].command=="coop_resume" and s.cards[3].title=="RESUME TOUR  -  RACE 2 OF "..#legs,"resume card")
check(s.cards[3].meta=="TEAM POINTS 47  -  "..difficulty.get("headliner").name:upper() and s.cards[2].warn,"resume meta and replace warning")
check(s.tour.stops[1].state=="done" and s.tour.stops[2].state=="next" and s.tour.stops[3].state=="open","tour path mid-run")
s=model.select{profile=p,cards={},ready=false,missing=2}
check(s.blocked and s.banner:find("PLAYER 2 CONTROLLER DISCONNECTED"),"disconnect blocks the modes")
check(model.select{profile=p,cards={},ready=false}.banner:find("NOT EVERY RACER IS READY"),"not-ready banner")
for _,line in ipairs(s.rules) do check(ascii(line),"rules are ASCII") end
for _,card in ipairs(s.cards) do check(ascii(card.title) and ascii(card.desc) and ascii(card.meta),"mode copy is ASCII") end
check(ascii(s.single.detail) and ascii(s.tour.detail) and ascii(s.banner),"preview copy is ASCII")

-- Sound hooks: every transition maps to registry sounds, and the table names only real ids.
check(cues.transition("empty","joined")=="join" and cues.transition("joined","ready")=="ready" and cues.transition("ready","joined")=="unready","join, ready, unready")
check(cues.transition("joined","empty")=="leave" and cues.transition("ready","empty")=="leave" and cues.transition("lost","empty")=="leave","leave")
check(cues.transition("ready","lost")=="lost" and cues.transition("lost","ready")=="join" and cues.transition("ready","ready")==nil,"lost, claim, no change")
for event,list in pairs(cues.map) do for _,e in ipairs(list) do check(sounds[e[1]],"cue "..event.." names a registered sound") end end

-- Identity and geometry.
check(identity.color(1)~=identity.color(2) and identity.color(3)==identity.color(1),"player colours are distinct and wrap")
for n=2,4 do
    local rects=layout.cards(n)
    check(#rects==n and rects[1].cx-rects[1].w/2>=layout.col-.01 and rects[n].cx+rects[n].w/2<=layout.right+.01,"cards fit the column for "..n)
    for i=2,n do check(rects[i].cx-rects[i].w/2>=rects[i-1].cx+rects[i-1].w/2,"cards do not overlap") end
end
print("LOBBY MODEL PASS: "..count.." lobby and mode-select assertions")
