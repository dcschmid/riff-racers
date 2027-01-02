-- Development-only protocol of the MIXER GROUPS in the REAL engine (Sprint 4, S4-33). It runs inside the audible fixture race (racing.audio_probe=fixture, racing.group_probe=1) INSTEAD of the fixture show,
-- with `racing.audio_solo=none` (every voice of the game runs at a gain of 0), so the recording holds only what this file plays: one reference sound per group, on the REAL components of the game (their `.sound`
-- files decide the group), while the settings' own function (`service.set_category_volume`, `focus_gain`) moves the sliders. It writes `GROUP_MARK` and `GROUP_API` lines; tools/audio_pipeline/group_protocol.py
-- reads them with the recording of OpenAL Soft's `wave` backend and turns them into the facts of docs/engineering/audio-sprint-4/audio-bus-map.md.
--
-- One phase = 1.6 s: the sliders are set, the reference sound plays (a loop is stopped after 1.3 s), the engine's own group table and its group meter (`sound.get_group_gain`, `get_rms`, `get_peak`) are read at 0.8 s.
-- Per group (sfx, ambience, ui, music): gain 1 / 0.5 / 0.25 / 0, master 0.5, master 0.5 with the group 0.5, a storm of 400 slider moves that ends on the 0.5 case, the reset to 1.
-- Then the focus (no focus: silence, focus back), and the crowd's one-shots: which slider carries them.
local audio=require "game.core.audio.service"
local sounds=require "game.content.audio.sounds"
local M={}
local DURATION,STOP_AT,READ_AT=1.6,1.3,.8
local function log(fmt,...) print("GROUP_API "..string.format(fmt,...)) end
local function mark(self,name) print(string.format("GROUP_MARK name=%s t=%.3f",name,self.time)) end

-- reference sounds: the real components, so the group is the one the `.sound` file names (loops are stopped by id, one-shots end themselves)
local function component(bank,id) local b=audio.voices.banks[bank];return b and b.prefix..sounds[id].components[1] end
local REF={
    sfx={bank="race",id="engine_low",loop=true},
    ambience={bank="iron_chorus",id="crowd_distant",loop=true},
    ui={bank="ui",id="challenge_complete"},
    music={url="app:/app#pulse"},
    swell={bank="race",id="crowd_start_swell"},
    cheer={bank="ui",id="crowd_podium_cheer"},
}
local BYSTANDER=.3          -- the sliders that are not under test sit at 0.3: a leak between groups would show
local PHASES={}
local function phase(name,reference,volumes,extra) local p={name=name,reference=reference,volumes=volumes};for k,v in pairs(extra or {}) do p[k]=v end;PHASES[#PHASES+1]=p end
local function sliders(group,value,master)
    local v={master=master or 1,music=BYSTANDER,sfx=BYSTANDER,ambience=BYSTANDER,ui=BYSTANDER}
    if group then v[group]=value end
    return v
end
for _,group in ipairs({"sfx","ambience","ui","music"}) do
    phase(group.."_g100",group,sliders(group,1))
    phase(group.."_g050",group,sliders(group,.5))
    phase(group.."_g025",group,sliders(group,.25))
    phase(group.."_g000",group,sliders(group,0))
    phase(group.."_m050",group,sliders(group,1,.5))
    phase(group.."_m050_g050",group,sliders(group,.5,.5))
    phase(group.."_storm",group,sliders(group,.5),{storm=true})
    phase(group.."_reset",group,{master=1,music=1,sfx=1,ambience=1,ui=1})
end
phase("sfx_nofocus","sfx",sliders("sfx",1),{focus=false})
phase("sfx_refocus","sfx",sliders("sfx",1),{focus=true})
-- the crowd's one-shots: mixed in the ambience group (the slider that is promised to carry the crowd), not in sfx / ui
phase("swell_ambience_only","swell",{master=1,music=1,sfx=0,ambience=1,ui=1})
phase("swell_sfx_only","swell",{master=1,music=1,sfx=1,ambience=0,ui=1})
phase("cheer_ui_zero","cheer",{master=1,music=1,sfx=1,ambience=1,ui=0})
phase("cheer_ambience_zero","cheer",{master=1,music=1,sfx=1,ambience=0,ui=1})
phase("silence_end",nil,{master=1,music=1,sfx=1,ambience=1,ui=1})
local START=1.0

function M.new() return {time=0,step=0,failures=0,ids={},storm_us={}} end

local function try(label,fn,...) local ok,a,b=pcall(fn,...);if not ok then log("ERROR %s: %s",label,tostring(a)) end;return ok,a,b end
local function readout(self,p)
    local parts={}
    for _,g in ipairs({"master","music","sfx","ambience","ui"}) do
        local ok,v=pcall(sound.get_group_gain,hash(g));parts[#parts+1]=string.format("%s=%s",g,ok and v and string.format("%.4f",v) or "nil")
    end
    local meter={}
    for _,g in ipairs({"sfx","ambience","ui","music"}) do
        local ok,l,r=pcall(sound.get_rms,hash(g),.2)
        local ok2,pl,pr=pcall(sound.get_peak,hash(g),.2)
        meter[#meter+1]=string.format("%s:rms=%s/%s,peak=%s/%s",g,ok and l and string.format("%.5f",l) or "nil",ok and r and string.format("%.5f",r) or "nil",ok2 and pl and string.format("%.5f",pl) or "nil",ok2 and pr and string.format("%.5f",pr) or "nil")
    end
    log("PHASE name=%s gains %s | stored master=%.3f music=%.3f sfx=%.3f ambience=%.3f ui=%.3f focused=%s",p.name,table.concat(parts," "),audio.volumes.master,audio.volumes.music,audio.volumes.sfx,audio.volumes.ambience,audio.volumes.ui,tostring(audio.focused))
    log("METER name=%s %s",p.name,table.concat(meter," "))
end

function M.step(self,session,dt,state)
    self.time=self.time+dt
    if not self.begun then
        self.begun=true
        log("ENGINE version=%s",tostring(sys.get_engine_info and sys.get_engine_info().version))
        local names={};for k,v in pairs(sound) do if type(v)=="function" then names[#names+1]=k end end;table.sort(names)
        log("API %s",table.concat(names,","))
        local ok,groups=pcall(sound.get_groups)
        if ok and type(groups)=="table" then
            local list={};for _,g in ipairs(groups) do local n_ok,n=pcall(sound.get_group_name,g);list[#list+1]=n_ok and tostring(n) or tostring(g) end
            table.sort(list);log("GROUPS %d %s",#list,table.concat(list,","))
        else log("GROUPS unavailable") end
        for _,id in ipairs({"engine_low","crowd_distant","challenge_complete","crowd_start_swell","crowd_podium_cheer"}) do
            log("SOUND %s bus=%s group=%s category=%s bank=%s",id,tostring(sounds[id].bus),tostring(sounds[id].group),tostring(sounds[id].category),tostring(sounds[id].bank))
        end
        for k in pairs(audio.volumes) do audio.set_category_volume(k,1) end
        audio.focus_gain(true)
    end
    local current=self.current
    if current then
        local age=self.time-current.began
        if current.loop_id and not current.stopped and age>=STOP_AT then current.stopped=true;try("stop",sound.stop,current.url,{play_id=current.loop_id}) end
        if not current.read and age>=READ_AT then current.read=true;readout(self,current.phase) end
        if age>=DURATION then self.current=nil end
        if self.current then return end
    end
    local p=PHASES[self.step+1]
    local at=START+self.step*DURATION
    if not p then
        if self.time>=START+#PHASES*DURATION+.4 then
            log("FINISH phases=%d failures=%d",#PHASES,self.failures)
            print("AUDIO_FIXTURE_PASS group_probe=1 phases="..#PHASES)
            sys.exit(self.failures==0 and 0 or 1)
        end
        return
    end
    if self.time<at then return end
    self.step=self.step+1
    mark(self,p.name)
    -- the settings' own functions move the sliders (the same calls as game/app/preferences.lua and core/preferences/runtime.lua)
    if p.storm then
        local clock=socket.gettime;local t0=clock();local calls=400
        local list={"master","music","sfx","ambience","ui"}
        local seed=p.name:len()*7919
        for i=1,calls do seed=(seed*48271)%2147483647;audio.set_category_volume(list[1+seed%5],(seed%1001)/1000) end
        log("STORM name=%s calls=%d us_per_call=%.2f",p.name,calls,(clock()-t0)/calls*1e6)
    end
    for _,g in ipairs({"music","sfx","ambience","ui","master"}) do audio.set_category_volume(g,p.volumes[g]) end
    if p.focus~=nil then audio.focus_gain(p.focus) else audio.focus_gain(true) end
    self.current={phase=p,began=self.time}
    local reference=p.reference and REF[p.reference]
    if reference then
        local url=reference.url or component(reference.bank,reference.id)
        if not url then log("ERROR no component for %s",p.reference);self.failures=self.failures+1;return end
        -- the .sound file's own values (a play option gain is multiplied with the component's): only the components of THIS collection can be set from here (go.set cannot cross into the shell's `app:/`);
        -- the shell's components carry the file's values, since the service never sets a property on them
        -- a property reaches EVERY voice on the component: a loop of the track that lives there at a gain of 0 would sound in the recording (Sprint 6.5: the far crowd of the canyon), so it is stopped first;
        -- its module starts it again as a new voice, which gets its 0 by play_id
        for _,h in pairs(audio.voices.active) do if h.url==url then audio.stop_loop(h);break end end
        if url:sub(1,5)=="main:" then go.set(url,"gain",1);go.set(url,"pan",0) end
        local id=sound.play(url,{gain=1,pan=0,speed=1})
        self.current.url=url
        if reference.loop then self.current.loop_id=id end
        log("PLAY name=%s url=%s id=%s",p.name,url,tostring(id))
    end
end
return M
