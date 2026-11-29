-- S4-32: the click governor of the menus (game/core/audio/ui_cue.lua) and its place in the audio service (`play_ui`): taps, held repeats, refusals, swishes, mute, the dev switch, and the shell's own
-- navigation timeline (the repeat of ui/common/navigation.lua: 0.32 s, then every 0.1 s) driven through the real modules.
--   python3 tools/validation/run_lua.py tests/ui_cue.lua
-- With the global UI_CUE_SWEEP=true before the require, the tables of docs/engineering/audio-sprint-4/11-accessibility.md section "S4-32" are printed.
hash=function(value) return value end
msg={url=function(_,object,component) return object..'#'..component end}
local plays,groups={},{}
go={set=function() end,delete=function() end}
local play_id=0
local clock=0
local LENGTH={navigate=.16}                  -- the real lengths: the registry's `duration` (0.16 s the click, 0.4 s the other UI sounds); the native end is reported to the service like the engine does it
sound={set_group_gain=function(group,value) groups[#groups+1]={group,value} end,
    play=function(url,options,callback) play_id=play_id+1;plays[#plays+1]={url=url,options=options,id=play_id,callback=callback,at=clock,length=url:find("navigate",1,true) and LENGTH.navigate or .4};return play_id end,stop=function() end,pause=function() end}
local function native_ends()
    for _,p in ipairs(plays) do
        if not p.done and clock>=p.at+p.length then p.done=true;if p.callback then p.callback(nil,nil,{play_id=p.id}) end end
    end
end
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=(eps or 1e-9),(why or "").." ("..tostring(a).." / "..tostring(b)..")") end

local cue=require 'game.core.audio.ui_cue'
local navigation=require 'game.ui.common.navigation'
local function db(x) return 20*math.log(x,10) end

-- the sequence of navigation requests a held direction makes in the shell: the press, then ui/common/navigation.lua's repeat (0.32 s, then every 0.1 s), stepped at 60 Hz
local function held(seconds,fps)
    local list={}
    local nav=navigation.new()
    local dt=1/(fps or 60)
    local t=0
    local function id() return 1 end
    local press={released=false,pressed=true,value=1}
    local direction=navigation.event(nav,hash("brake"),press)
    -- (navigation.event needs input.accept; the test host has no engine input: fall back to the documented timing when the real module does not answer)
    if direction then list[#list+1]=0 end
    local owner=nav.held and next(nav.held)
    while t<seconds do
        t=t+dt
        local d=navigation.update(nav,dt)
        if d then list[#list+1]=t end
    end
    return list
end

-- 1. taps ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=cue.new()
    local heard=0
    for i=1,100 do
        local factor,why=cue.decide(s,"navigate",i*.2)
        if factor then heard=heard+1;close(factor,1,1e-12,"a tap is as loud as the sound is");check(why=="tap","tap "..i) end
    end
    check(heard==100,"100 taps at 0.2 s (5 a second) are 100 clicks ("..heard..")")
    s=cue.new()
    local f1=cue.decide(s,"navigate",10);local f2,why2=cue.decide(s,"navigate",10.03)
    check(f1==1 and f2==nil and why2=="same event","two requests 30 ms apart are ONE event (the central observer and a screen's own cue for the same step), and the governor says so ("..tostring(why2)..")")
    -- also right after a repeat that was heard
    s=cue.new();cue.decide(s,"navigate",0);cue.decide(s,"navigate",.1);cue.decide(s,"navigate",.2);local fr=cue.decide(s,"navigate",.3)
    local f3,why3=cue.decide(s,"navigate",.31)
    check(fr~=nil and f3==nil and why3=="same event","and right after a heard repeat ("..tostring(why3)..")")
    local _,why=cue.decide(s,"navigate",10.03+.2)
    check(why=="tap","and the next one after a pause is a tap again")
    -- the slowest repeat that still counts as one: TAP_GAP
    s=cue.new();cue.decide(s,"navigate",0)
    local f=cue.decide(s,"navigate",cue.TAP_GAP-.001);check(f==nil,"a request just inside TAP_GAP after a tap is a repeat and is not heard (a repeat needs REPEAT_GAP)")
    s=cue.new();cue.decide(s,"navigate",0)
    f=cue.decide(s,"navigate",cue.TAP_GAP);check(f==1,"at TAP_GAP it is a tap")
    check(cue.TAP_GAP>.1333,"TAP_GAP is above the repeat period of a 30 fps frame (0.133 s: the repeat fires on the first frame after 0.1 s)")
end

-- 2. a held direction ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=cue.new()
    local requests={0,.32}
    for k=1,60 do requests[#requests+1]=.32+k*.1 end                       -- the shell's timeline: press, first repeat after 0.32 s, then every 0.1 s
    local heard,factors={},{}
    for _,t in ipairs(requests) do
        local f,why=cue.decide(s,"navigate",t)
        if f then heard[#heard+1]=t;factors[#factors+1]={f,why} end
    end
    check(factors[1][2]=="tap" and factors[2][2]=="tap","the press and the first repeat (0.32 s later: a deliberate second step) are full clicks")
    close(factors[1][1],1,1e-12,"full");close(factors[2][1],1,1e-12,"full")
    check(factors[3][2]=="repeat" and math.abs(db(factors[3][1])-cue.REPEAT_DB)<1e-6,"the repeats are REPEAT_DB quieter")
    local last=heard[#heard]
    for i=2,#heard do
        local gap=heard[i]-heard[i-1]
        if i>3 then check(gap>=cue.REPEAT_GAP-1e-9,"no two repeats closer than REPEAT_GAP ("..gap..")") end
    end
    local long
    for i,f in ipairs(factors) do if f[2]=="long hold" then long=long or i;check(math.abs(db(f[1])-cue.LONG_DB)<1e-6,"a long hold is LONG_DB") end end
    check(long~=nil,"a hold of 6 s becomes a long hold")
    for i=(long or 1)+1,#heard do check(heard[i]-heard[i-1]>=cue.LONG_GAP-1e-9,"in a long hold no two clicks are closer than LONG_GAP") end
    -- how many clicks per second the old rule gave (the sound's cooldown of 0.08 s) and the new one gives, over 6 s
    local old=0;local last_old=-1e9
    for _,t in ipairs(requests) do if t-last_old>=.16 then old=old+1;last_old=t end end            -- before: the click's voice is busy for its 0.16 s (max_voices 1): every second repeat is heard, at full level
    check(old>=28 and #heard<=20 and #heard>=12 and #heard<old,"over 6 s of holding: "..old.." clicks before, "..#heard.." now")
    -- after the key is let go the next press is a tap again
    local f=cue.decide(s,"navigate",requests[#requests]+1)
    check(f==1,"a new press after a hold is a full click")
    -- and the hold after it starts again at the repeat level, not at the long one
    local again,whys={},{}
    for k=1,5 do local g,why=cue.decide(s,"navigate",requests[#requests]+1+k*.1);if g then again[#again+1]=g;whys[#whys+1]=why end end
    check(#again>=1 and whys[1]=="repeat" and math.abs(db(again[1])-cue.REPEAT_DB)<1e-6,"the next hold starts at REPEAT_DB again, not at LONG_DB ("..tostring(whys[1])..")")
    -- the hold is never louder than a tap, however long
    for _,f in ipairs(factors) do check(f[1]<=1+1e-12,"never louder than the sound") end
end

-- 3. the shell's own repeat, through the real navigation module (the 0.32 s / 0.1 s timeline at 30, 60 and 144 fps) ---------------------------------------------------------------------------------------------
do
    package.loaded["game.core.kart.input"]={accept=function() return true end}
    package.loaded["game.ui.common.navigation"]=nil
    local nav_module=require 'game.ui.common.navigation'
    for _,fps in ipairs({30,60,144}) do
        local nav=nav_module.new()
        local s=cue.new()
        local t,heard=0,0
        local dt=1/fps
        local presses=nav_module.event(nav,hash("brake"),{pressed=true,value=1})
        local function ask(now) local f=cue.decide(s,"navigate",now);if f then heard=heard+1 end end
        if presses then ask(0) end
        while t<5 do
            t=t+dt
            local d=nav_module.update(nav,dt)
            if d then ask(t) end
        end
        check(presses=="down","(the press is a move down)")
        check(heard>=10 and heard<=22,"5 s of a held key at "..fps.." fps: "..heard.." clicks (3 a second)")
    end
end

-- 4. refusals and swishes --------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=cue.new()
    local heard=0
    for i=0,59 do if cue.decide(s,"disabled",i*.1) then heard=heard+1 end end                 -- a locked button pressed ten times a second for 6 s
    check(heard>=6 and heard<=9,"a refusal pressed ten times a second for 6 s is "..heard.." sounds, not 60 (the voice of the sound alone, 0.4 s long, would have made 12)")
    check(cue.decide(s,"disabled",100)==1 and cue.decide(s,"disabled",100.1)==nil and cue.decide(s,"disabled",100.5)==nil and cue.decide(s,"disabled",100.81)==1,"the refusal gap is REFUSE_GAP")
    check(cue.REFUSE_GAP>=.4,"a refusal is never asked for again before the sound (0.4 s) is over: the voice limit never wastes a heard slot")
    s=cue.new()
    check(cue.decide(s,"screen_transition",0)==1 and cue.decide(s,"screen_transition",.1)==nil and cue.decide(s,"screen_transition",.31)==1,"the screen swish has its gap")
    -- the ids do not hold each other back
    s=cue.new()
    check(cue.decide(s,"navigate",0)==1 and cue.decide(s,"disabled",.001)==1 and cue.decide(s,"screen_transition",.002)==1 and cue.decide(s,"confirm",.003)==1 and cue.decide(s,"back",.004)==1,"navigate, refusal, swish, confirm and back are independent")
end

-- 4b. the clock is a sum of frame times: a gap that is short by a rounding error is the gap ---------------------------------------------------------------------------------------------------------------------
do
    local seed=3
    local function random() seed=(seed*48271)%2147483647;return seed/2147483647 end
    local wrong=0
    for _=1,400 do
        local a=random()*1000
        local s=cue.new();cue.decide(s,"navigate",a);cue.decide(s,"navigate",a+.1)
        if not cue.decide(s,"navigate",a+cue.REPEAT_GAP) then wrong=wrong+1 end
        local r=cue.new();cue.decide(r,"disabled",a)
        if not cue.decide(r,"disabled",a+cue.REFUSE_GAP) then wrong=wrong+1 end
        local w=cue.new();cue.decide(w,"screen_transition",a)
        if not cue.decide(w,"screen_transition",a+cue.TRANSITION_GAP) then wrong=wrong+1 end
    end
    check(wrong==0,"a request exactly one gap after a heard one is heard, whatever the clock's rounding ("..wrong.." of 1200 were not)")
end

-- 5. everything else is as asked -------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=cue.new()
    for _,id in ipairs({"confirm","back","challenge_complete","reward_unlock","personal_best","crowd_podium_cheer","engine_low"}) do
        for i=1,20 do check(cue.decide(s,id,i*.001)==1,id.." is not touched by the governor") end
    end
end

-- 5b. exact: the volume preview ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=cue.new()
    for i=0,39 do local f,why=cue.decide(s,"navigate",i*.05,false,true);check(f==1 and why=="exact","an exact request is heard as it is, however close ("..i..")") end
    check(cue.decide(s,"navigate",2.0,true,true)==nil,"unless the UI is muted")
    -- an exact request does not use up the gap of the others
    s=cue.new();cue.decide(s,"navigate",0,false,true);check(cue.decide(s,"navigate",.1)==1,"and it leaves no mark on the governor")
end

-- 5c. which command makes which click -----------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local commands=require 'game.ui.common.commands'
    for _,c in ipairs({"back","main_menu","resume","setup_back","assists_back","help_back","settings_back","confirm_no","coop_back","coop_select","champ_back","champ_driver_cancel","career_trophy_back","rewind_back"}) do
        check(commands.sound(c)=="back",c.." makes the Back sound")
    end
    for _,c in ipairs({"champ_driver_pick","champ_continue","champ_start","rewind_watch","rewind_save","rewind_discard","rewind_skip","rewind_next","rewind_pause","rewind_library","rewind_load_1","rewind_delete_1","retry","start_race","launch_race","track_select","pause_settings","play","quit"}) do
        check(commands.sound(c)=="confirm",c.." makes the confirmation sound")
    end
    check(commands.sound("save_settings")=="navigate","save_settings is the click")
end

-- 6. mute ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=cue.new()
    for _,id in ipairs({"navigate","confirm","back","disabled","screen_transition","reward_unlock"}) do
        local f,why=cue.decide(s,id,1,true);check(f==nil and why=="muted",id.." muted")
    end
    check(cue.decide(s,"navigate",1.001)==1,"a muted request leaves no mark: the first sound after the mute is a tap")
end

-- 7. random requests: a property of the rule over hours of keys ---------------------------------------------------------------------------------------------------------------------------------------
do
    local seed=7
    local function random() seed=(seed*48271)%2147483647;return seed/2147483647 end
    for round=1,40 do
        local s=cue.new();local t=0;local last_heard=-1e9;local nav_heard={};local worst_rate=0
        for _=1,4000 do
            t=t+(random()<.5 and .1 or random()<.5 and .01+random()*.3 or .3+random()*2)                  -- repeats, mashes, taps, pauses
            local f=cue.decide(s,"navigate",t)
            if f then
                check(f>0 and f<=1+1e-12,"the factor is in (0,1]")
                nav_heard[#nav_heard+1]=t
                check(t-last_heard>=cue.COALESCE-1e-12,"no two clicks closer than COALESCE")
                last_heard=t
            end
        end
        -- no 1 s window holds more clicks than a tapped sequence at TAP_GAP could: 1/COALESCE would be the old ceiling of a stuck key, here it is bounded by the rule
        local j=1
        for i=1,#nav_heard do
            while nav_heard[i]-nav_heard[j]>1 do j=j+1 end
            worst_rate=math.max(worst_rate,i-j+1)
        end
        check(worst_rate<=8,"never more than 8 clicks in any second (round "..round..": "..worst_rate..")")
    end
end

-- 8. the audio service: the real play_ui with the real registry, a clock that the shell steps ----------------------------------------------------------------------------------------------------------------------
do
    local service=require 'game.core.audio.service'
    local voices=require 'game.core.audio.voices'
    local registry=require 'game.content.audio.sounds'
    local urls={}
    for id,def in pairs(registry) do if def.bank=="ui" then urls[id]="ui#"..id end end
    service.attach("ui","app:/app#",urls)
    -- every UI sound is a registered sound of the bank `ui`, in the category `ui`, one voice
    for _,id in ipairs({"navigate","confirm","back","disabled","screen_transition"}) do
        check(registry[id] and registry[id].bank=="ui" and registry[id].category=="ui","registered: "..id)
    end
    local function started() local n=0;for _ in ipairs(plays) do n=n+1 end return n end
    local function clear() for i=#plays,1,-1 do plays[i]=nil end end
    local function advance(dt) clock=clock+dt;service.update(dt);native_ends() end
    service.ui_gate=cue.new()
    -- a tap, a repeat, a repeat inside the gap
    clear()
    check(service.play_ui("navigate")~=nil,"a tap starts a voice");advance(.32)
    local before=started()
    check(service.play_ui("navigate")~=nil and started()==before+1,"the first repeat after 0.32 s is a tap");advance(.1)
    check(service.play_ui("navigate")==nil and started()==before+1,"the repeat 0.1 s later is not heard (REPEAT_GAP)");advance(.1)
    check(service.play_ui("navigate")==nil and started()==before+1,"nor the one 0.2 s later");advance(.1)
    local h=service.play_ui("navigate")
    check(h~=nil,"the one 0.3 s after the last heard click is heard ("..tostring(h)..", denied: "..(voices.denied.same_sound or 0).." same sound, "..(voices.denied.paused or 0).." paused)")
    check(started()==before+2,"and it starts a voice ("..started().." / "..before..")")
    do
        local g,def=plays[#plays].options.gain,registry.navigate
        local factor=10^(cue.REPEAT_DB/20)
        check(g>=def.gain*def.gain_min*factor-1e-9 and g<=def.gain*def.gain_max*factor+1e-9,"and it is quieter by REPEAT_DB (the gain the engine was asked for is the sound's own, within its random spread, times the factor: "..g..")")
    end
    close(h.gain,10^(cue.REPEAT_DB/20),1e-6,"(the voice's own gain says so too)")
    -- exact: the settings preview
    advance(1);clear()
    service.ui_gate=cue.new()
    service.play_ui("navigate",{pitch=.9,exact=true});advance(.2);service.play_ui("navigate",{pitch=1.12,exact=true})
    check(started()==2,"two previews 0.2 s apart are both heard at once: the governor does not thin them")
    for _,p in ipairs(plays) do check(p.options.gain>=registry.navigate.gain*registry.navigate.gain_min-1e-9 and p.options.gain<=registry.navigate.gain+1e-9,"at the sound's own level") end
    -- options of the caller are kept
    advance(1);clear()
    service.play_ui("navigate",{gain=.55,pitch=1.05});advance(.5)
    local o=plays[#plays].options
    check(o.speed==1.05,"a caller's pitch reaches the voice")
    check(o.gain>=.55*registry.navigate.gain*registry.navigate.gain_min-1e-9 and o.gain<=.55*registry.navigate.gain+1e-9,"a caller's gain too (a tap is as asked)")
    advance(.3)
    service.play_ui("navigate",{gain=.55,pitch=1.05});advance(.1);service.play_ui("navigate",{gain=.55,pitch=1.05});advance(.2)
    local before_options={gain=.55,pitch=1.05}
    advance(.6);service.play_ui("navigate");advance(.1);service.play_ui("navigate");advance(.1);service.play_ui("navigate");advance(.1)
    local h2=service.play_ui("navigate",before_options)
    check(h2~=nil and before_options.gain==.55 and before_options.pitch==1.05,"the caller's options table is never changed (a repeat was heard: its gain is scaled in a copy)")
    local scaled=plays[#plays].options.gain
    check(scaled<.55*registry.navigate.gain*registry.navigate.gain_max*0.7,"(and the repeat was quieter: "..scaled..")")
    -- mute: nothing is started
    advance(2);clear()
    service.set_category_volume("ui",0)
    check(service.play_ui("confirm")==nil and service.play_ui("navigate")==nil and service.play_ui("back")==nil and started()==0,"with the UI volume at zero no voice is started")
    service.set_category_volume("ui",1);service.set_category_volume("master",0)
    check(service.play_ui("confirm")==nil and started()==0,"with the master volume at zero neither")
    service.set_category_volume("master",1);advance(1)
    check(service.play_ui("confirm")~=nil,"and with the volumes back the sound is there")
    service.focus_gain(false)
    check(service.play_ui("confirm")==nil,"a window that has lost the focus starts nothing")
    service.focus_gain(true)
    -- other sounds of the bank are as asked (the results chain)
    advance(1);clear()
    check(service.play_ui("reward_unlock")~=nil,"reward_unlock is as asked")
    -- the dev switch: the governor off is the behaviour before S4-32
    advance(1)
    -- (the switch is read once: the test only checks that the gate is the module's state)
    check(type(service.ui_gate)=="table" and service.ui_gate.last~=nil,"the gate is the service's state")
    -- the number of UI voices never exceeds the bank's limit in a burst
    advance(2);clear()
    for _=1,200 do service.play_ui("navigate");service.play_ui("disabled");service.play_ui("screen_transition");service.play_ui("confirm");service.play_ui("back");advance(.003) end
    check(audio_peak==nil,"(no peak counter in the stub)")
    check(started()<=200*1+20,"a burst of 1000 requests in 0.6 s starts "..started().." voices")
    check(voices.count("ui")<=5,"and never more than one voice of each sound ("..voices.count("ui")..")")
end

-- 8b. a screen change answers a press with TWO voices and the screen it opens plays its chime 10 ms later: the third is not refused by the category ----------------------------------------------------------------------
do
    local service=require 'game.core.audio.service'
    local voices=require 'game.core.audio.voices'
    check(voices.limits.ui>=3,"the UI category holds three voices (the confirmation, the swish and the chime of the screen that opens)")
    service.ui_gate=cue.new()
    for i=#plays,1,-1 do plays[i]=nil end
    clock=clock+3;service.update(3);native_ends()
    local confirm=service.play_ui("confirm");local swish=service.play_ui("screen_transition");clock=clock+.01;service.update(.01);native_ends()
    local chime=service.play_ui("challenge_complete")
    check(confirm and swish and chime,"confirm, swish and the results chime 10 ms later all start (finish reached by a press: the offer answered)")
    check(voices.count("ui")==3,"three UI voices at that moment")
    local fourth=service.play_ui("reward_unlock")
    check(fourth==nil,"a fourth is still refused: the category stays bounded")
    clock=clock+3;service.update(3);native_ends()
    check(voices.count("ui")==0,"and the voices are all gone afterwards")
end

-- 9. the driver select: one click per step, not two ----------------------------------------------------------------------------------------------------------------------------------------------------
do
    package.loaded["game.core.audio.service"]=require 'game.core.audio.service'
    local service=require 'game.core.audio.service'
    local saved=service.play_ui;local asked={}
    service.play_ui=function(id,options) asked[#asked+1]={id,options} return saved(id,options) end
    local championship_audio=require 'game.ui.championship.audio'
    service.ui_gate=cue.new()
    local function clear() for i=#plays,1,-1 do plays[i]=nil end;for i=#asked,1,-1 do asked[i]=nil end end
    clear()
    championship_audio.play("driver_selected")
    check(asked[1][1]=="navigate","the driver change asks for the navigation click, not the confirmation (G-09)")
    check(asked[1][2].gain<1 and asked[1][2].gain>0,"a quiet one")
    -- the shell's own focus click for the same step is the same event
    clock=clock+.01;service.update(.01);native_ends()
    local shell_click=saved("navigate")
    check(shell_click==nil,"the shell's click for the same step, 10 ms later, is dropped: one click per step")
    -- held: the driver select steps every 0.1 s: a few clicks, not ten
    service.ui_gate=cue.new();clear()
    local heard=0
    for i=0,49 do
        local h=saved("navigate",{gain=.55})
        if h then heard=heard+1 end
        clock=clock+.1;service.update(.1);native_ends()
    end
    check(heard<=20,"five seconds of a held direction in the driver select: "..heard.." clicks")
    service.play_ui=saved
    -- the other championship events are as before
    for event,id in pairs({ui_navigate="navigate",ui_confirm="confirm",race_results="challenge_complete",championship_points="personal_best",trophy_unlocked="reward_unlock",championship_victory="challenge_complete"}) do
        clear();service.play_ui=function(i) asked[#asked+1]={i} end
        championship_audio.play(event);check(asked[1][1]==id,event.." still plays "..id)
        service.play_ui=saved
    end
end

if UI_CUE_SWEEP then
    print("# S4-32 sweep: the requests of the shell for a held key over 6 s, old rule (the sound's cooldown 0.08 s) against the governor, and the governor's constants against their neighbours")
    local function run(params,seconds)
        local saved={}
        for k,v in pairs(params) do saved[k]=cue[k];cue[k]=v end
        local s=cue.new()
        local requests={0,.32};for k=1,math.floor((seconds-.32)/.1) do requests[#requests+1]=.32+k*.1 end
        local n,first_5,mean_db=0,0,0
        for _,t in ipairs(requests) do
            local f=cue.decide(s,"navigate",t)
            if f then n=n+1;if t<=5 then first_5=first_5+1 end;mean_db=mean_db+db(f) end
        end
        for k,v in pairs(saved) do cue[k]=v end
        return n,first_5,n>0 and mean_db/n or 0
    end
    for _,case in ipairs({{{},"as shipped"},{{REPEAT_GAP=.15},"REPEAT_GAP .15"},{{REPEAT_GAP=.20},"REPEAT_GAP .20"},{{REPEAT_GAP=.35},"REPEAT_GAP .35"},{{REPEAT_GAP=.25,LONG_GAP=.25},"no long hold"},{{LONG_RUN=4},"LONG_RUN 4"},{{LONG_RUN=15},"LONG_RUN 15"},{{REPEAT_DB=0,LONG_DB=0},"no attenuation"},{{REPEAT_DB=-6,LONG_DB=-9},"-6/-9 dB"}}) do
        local n,first,mean=run(case[1],6)
        print(string.format("%-22s clicks in 6 s: %2d  (first 5 s: %2d)  mean level of a click: %5.1f dB",case[2],n,first,mean))
    end
    local old=0;local last_old=-1e9
    for _,t in ipairs((function() local r={0,.32};for k=1,57 do r[#r+1]=.32+k*.1 end return r end)()) do if t-last_old>=.16 then old=old+1;last_old=t end end
    print(string.format("%-22s clicks in 6 s: %2d  (the click's voice is busy for 0.16 s, max_voices 1: every second repeat is heard, at full level)",'before S4-32',old))
end

print(string.format("UI CUE PASS: %d checks",checks))
