local calls,cancels,values={},{},{}
vmath={vector4=function(...) return {...} end,vector=function(t) return t end,quat=function() return {} end}
go={PLAYBACK_ONCE_FORWARD=1,PLAYBACK_LOOP_FORWARD=2,PLAYBACK_LOOP_PINGPONG=3,EASING_LINEAR=1,EASING_INOUTSINE=2,
 get=function(target,p) return values[target..p] or 0 end,
 set=function(target,p,v) values[target..p]=v end,
 set_rotation=function() end,
 animate=function(...) calls[#calls+1]={...} end,
 cancel_animations=function(...) cancels[#cancels+1]={...} end}
local native=require 'game.core.environment.native_animation'
local item={id='fan',model='fan#model',config={environment_animation={type='rotate',axis='z',speed=.7,music_gain=.25}},native={running=false}}
native.step(item,false,.3,120);assert(#calls==1 and calls[1][2]=='euler.z')
native.step(item,false,.3,120);assert(#calls==1,'same event must not reschedule each frame')
native.step(item,true,.3,120);assert(#cancels==1 and not item.native.running)
native.step(item,true,.3,120);assert(#cancels==1,'pause cancels only once')
native.step(item,false,.3,120);assert(#calls==2,'resume restores native motion')
native.step(item,false,1,120);assert(#calls==3,'music event changes native speed')
native.reset(item);assert(not item.native.running)
local panel={id='panel',model='panel#model',config={environment_animation={type='pulse',bpm_sync=true,speed=.5,min=.55,max=.85}},native={running=false}}
native.step(panel,false,.3,120);local first=calls[#calls];assert(first[3]==go.PLAYBACK_ONCE_FORWARD)
first[8]();assert(calls[#calls][3]==go.PLAYBACK_LOOP_PINGPONG,'full pulse range restores after resume leg')
native.step(panel,true,.3,120);local count=#calls
first[8]();assert(#calls==count,'stale completion may not resume a paused object')
print('NATIVE ANIMATION PASS: scheduling, music, pause/resume, full range, stale callback')
