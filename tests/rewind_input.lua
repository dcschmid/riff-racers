hash=function(v) return v end
local state={current='REWIND_PLAY',revision=0}
local bridge={current={race={paused=true},rewind_player={}}}
local event='disconnected';local missing=true;local resumed=false
local device={id='keyboard'}
local devices={pads={},slots={{device='pad'}}}
function devices.handle() local e=event;event=nil;return device,e end
function devices.missing() return missing and 1 or nil end
function devices.slot_for() return 1 end
function devices.claim() missing=false;return true end
function devices.clear() end
local navigation={event=function(_,id,a) return a.pressed and (id=='back' and 'back' or 'confirm') end,
    press=function(_,_,a) return a.pressed end,clear=function() end,observe=function() end}
package.loaded['game.app.state']=state;package.loaded['game.core.session']=bridge
package.loaded['game.core.input.devices']=devices;package.loaded['game.ui.common.navigation']=navigation
local flow={pause=function(self) self.rewind_resume=true;state.current='PAUSE' end,enter=function(_,name) state.current=name end,
    resume=function(_,name) resumed=name;state.current=name end}
local router=require 'game.app.input_router'
local self={nav={}}
local dispatched
local function dispatch(_,name) dispatched=name end
router.handle(self,'pad_disconnected',{},flow,dispatch)
assert(state.current=='RECONNECT' and self.reconnect_return=='REWIND_PLAY' and not self.reconnect_was_paused)
router.handle(self,'start',{pressed=true},flow,dispatch)
assert(not missing and state.current=='RECONNECT')
router.handle(self,'start',{pressed=true},flow,dispatch)
assert(resumed=='REWIND_PLAY','reconnect must restore the proxy time step, not only enter the screen')
router.handle(self,'back',{pressed=true},flow,dispatch)
assert(dispatched=='back','keyboard/controller Back remains a replay Skip')
router.handle(self,'pad_start',{pressed=true},flow,dispatch)
assert(state.current=='PAUSE','controller Start pauses playback')
print('Rewind input: disconnect, explicit reclaim, replay resume, Skip and Start pause passed')

-- Package 14: the keyboard pauses the replay with Space; Enter and A stay Confirm (NEXT HIGHLIGHT on the playback bar), Esc and B stay Back (END HIGHLIGHTS).
state.current='REWIND_PLAY'
router.handle(self,'drift',{pressed=true},flow,dispatch)
assert(state.current=='PAUSE','Space pauses the replay')
state.current='REWIND_PLAY';dispatched=nil
router.handle(self,'drift',{released=true},flow,dispatch)
assert(state.current=='REWIND_PLAY' and dispatched==nil,'releasing Space does nothing')
router.handle(self,'start',{pressed=true},flow,dispatch)
assert(dispatched=='confirm','Enter is Confirm in the replay')
dispatched=nil;router.handle(self,'click',{pressed=true,x=10,y=10},flow,dispatch)
assert(dispatched=='confirm','a click reaches the screen as Confirm with its position, the screen decides what it hit')
print('Rewind input: Space pauses, Enter and a click stay Confirm for the playback bar')
