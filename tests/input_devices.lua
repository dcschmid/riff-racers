hash=function(v) return v end
local devices=require "game.core.input.devices"
local input=require "game.core.kart.input"
local nav=require "game.ui.common.navigation"
local n=0
local function check(ok,message) n=n+1;assert(ok,message) end
local function pad(index) return devices.handle('pad_connected',{gamepad=index}) end
devices.reset();local a,b=pad(4),pad(7)
check(devices.join(b)==1 and devices.join(a)==2,'joining determines slots, not gamepad index')
check(not devices.join(b) and not devices.join(devices.devices.keyboard),'device exclusivity')
devices.toggle_ready(1);devices.toggle_ready(2);check(devices.ready(),'two ready players')
devices.handle('pad_throttle',{gamepad=7,value=.35});devices.handle('pad_right',{gamepad=4,value=.73})
local states=devices.read();check(states[1].throttle==.35 and math.abs(states[2].steer+(.73-.2)/.8)<1e-9 and states[1].steer==0,'independent analog axes (steering rescaled past the 0.2 dead zone)')
devices.handle('pad_confirm',{gamepad=7,pressed=true});check(devices.read()[1].boost,'logical boost')
check(not devices.read()[1].boost,'boost consumed once')
devices.handle('pad_back',{gamepad=4,value=1});check(devices.read()[2].drift,'east face button drifts')
devices.clear();check(devices.read()[1].throttle==0,'clear holds at pause')
devices.handle('pad_throttle',{gamepad=7,value=.35});check(devices.read()[1].throttle==0,'held input remains blocked')
devices.handle('pad_throttle',{gamepad=7,value=0,released=true});devices.handle('pad_throttle',{gamepad=7,value=.7})
check(devices.read()[1].throttle==.7,'release rearms controls')
local p1=devices.slots[1].device
devices.handle('pad_disconnected',{gamepad=4});check(devices.missing()==2 and not devices.ready(),'disconnect identifies slot')
check(devices.slots[1].device==p1 and not devices.claim(2,b),'other player retains ownership')
local c=pad(4);check(c.id~=a.id and devices.claim(2,c),'index reuse requires explicit claim')
check(devices.ready() and devices.read()[2].steer==0,'neutral reconnect')
local unknown=devices.handle('pad_connected',{gamepad=9,gamepad_unknown=true})
check(not devices.join(unknown) and not devices.claim(2,unknown),'unmapped controller safe')
devices.lobby();check(devices.join(devices.devices.keyboard)==1 and devices.join(c)==2,'keyboard plus controller')
check(not devices.join(devices.devices.keyboard),'keyboard cannot occupy two slots')
devices.solo(c);check(devices.slots[1].device==c.id and not devices.slots[2],'Solo controller')
c.connected=false;devices.solo(c);check(devices.slots[1].device=='keyboard','Solo fallback from stale device')
local navigation=nav.new();nav.event(navigation,'pad_up',{gamepad=4,value=1})
nav.event(navigation,'pad_up',{gamepad=7,value=0,released=true})
check(nav.update(navigation,.4)=='up','other device release does not cancel navigation')
nav.event(navigation,'pad_disconnected',{gamepad=4});check(not nav.update(navigation,1),'disconnect stops repeat')
local raw=input.new();input.event(raw,'pad_right',{value=1.7});input.event(raw,'pad_brake',{value=-.1})
check(input.read(raw).steer==-1 and input.read(raw).brake==0,'normalized range')
-- Lobby rules the co-op screens depend on: a controller in slot 1 blocks the keyboard, claims ready the slot, lost slots can be released.
devices.reset();devices.lobby();local first,second=pad(0),pad(1)
check(devices.next_slot(devices.devices.keyboard)==1 and devices.next_slot(first)==1,'empty lobby: keyboard and controller both start at slot 1')
check(devices.join(first)==1 and devices.next_slot(devices.devices.keyboard)==nil and not devices.join(devices.devices.keyboard),'controller first blocks the keyboard')
check(devices.refusal(devices.devices.keyboard)=='keyboard_taken' and devices.next_slot(second)==2 and devices.refusal(second)==nil,'refusal reasons')
check(devices.join(second)==2 and devices.refusal(pad(2))=='full' and devices.refusal(devices.devices.keyboard)=='full','slots full')
check(devices.card(1).status=='joined' and devices.card(1).kind=='gamepad' and devices.card(1).label=='Controller 1','card facts')
devices.toggle_ready(1);devices.toggle_ready(2);check(devices.card(2).status=='ready' and devices.ready(),'card ready')
local stamp=devices.ready_at
devices.handle('pad_disconnected',{gamepad=1});check(devices.card(2).status=='lost' and devices.card(2).label=='Controller 2' and not devices.ready(),'card lost')
check(not devices.release(1),'a live slot is never released')
local back=pad(1);check(devices.claim(2,back) and devices.card(2).status=='ready' and devices.ready(),'claim sets ready')
devices.handle('pad_disconnected',{gamepad=1});check(devices.release(2) and devices.card(2).status=='empty' and not devices.missing(),'lost slot released')
check(devices.SLOTS==2 and stamp~=nil,'two local racers')
print('DEVICE PASS: '..n..' assignment, analog, held inputs, hot-plug and navigation assertions')
