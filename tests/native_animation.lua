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
-- A negative speed is a counter-rotation at the same rate (a gear that turns the other way), not a frozen gear.
local reverse={id='rev',model='rev#model',config={environment_animation={type='rotate',axis='z',speed=-.4}},native={running=false}}
values['reveuler.z']=30
local before=#calls
native.step(reverse,false,0,120);local spin=calls[before+1]
assert(spin[2]=='euler.z' and spin[4]==30-360,'a negative speed animates toward from-360')
assert(math.abs(spin[6]-math.pi*2/.4)<1e-9,'a negative speed turns at its absolute rate')
native.reset(reverse)
local panel={id='panel',model='panel#model',config={environment_animation={type='pulse',bpm_sync=true,speed=.5,min=.55,max=.85}},native={running=false}}
native.step(panel,false,.3,120);local first=calls[#calls];assert(first[3]==go.PLAYBACK_ONCE_FORWARD)
first[8]();assert(calls[#calls][3]==go.PLAYBACK_LOOP_PINGPONG,'full pulse range restores after resume leg')
native.step(panel,true,.3,120);local count=#calls
first[8]();assert(#calls==count,'stale completion may not resume a paused object')
-- (AP-18) an entry without a music gain does not follow the energy: its level changing restarts nothing (a banner would reverse on its way up); one with a music gain still does
local flag={id='flag',model='flag#model',config={environment_animation={type='sweep',amplitude=.3,speed=.55,axis='y'}},native={running=false}}
local c0,x0=#calls,#cancels
native.step(flag,false,.3,120);assert(#calls==c0+1)
native.step(flag,false,1.2,120);native.step(flag,false,.1,120);native.step(flag,false,.6,120)
assert(#calls==c0+1 and #cancels==x0,'the energy changed three times and the flag was neither cancelled nor restarted')
native.step(flag,false,.6,148);assert(#cancels==x0+1,'a changed tempo still restarts it (bpm_sync entries depend on it)')
local gain={id='gain',model='gain#model',config={environment_animation={type='sweep',amplitude=.3,speed=.55,axis='y',music_gain=.5}},native={running=false}}
native.step(gain,false,.3,120);local c1,x1=#calls,#cancels
native.step(gain,false,1.2,120);assert(#cancels==x1+1 and #calls==c1+1,'with a music gain the energy still restarts it')
print('NATIVE ANIMATION PASS: scheduling, music, pause/resume, full range, stale callback, no restart without a music gain')
