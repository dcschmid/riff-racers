-- S4-35: the audio options of the player, as the AUDIO side sees them (docs/engineering/audio-sprint-4/11-accessibility.md section 5, sprint2-audio-settings-handoff.md). The SETTINGS belong to Sprint 2
-- (game/core/preferences/schema.lua; the menus that set them are the UI's); this module is the ONE place where the audio reads three options and says what each does to the sound, and the stable API for the
-- rest (a trim per bus). It follows the pattern of Sprint 3's game/core/environment/comfort.lua: the keys are read from the preferences ONLY when the schema has them (an unknown key would raise), there is an
-- override for tests and for a front end that is not the settings menu, and without any of it the sound is exactly what it was before S4-35 (every factor is 1).
--
--   audio.reduced_dynamics  OFF | MODERATE | STRONG   fewer SUDDEN LOUD ACCENTS and a steadier soundtrack. Two things, both with the gain functions that exist (there is no compressor in Defold 1.14.1):
--                           (1) a one-shot whose STATIC PEAK (the file's peak plus its registry gain, `peak` in sounds.lua) stands above CEILING is turned down by the excess times the amount: STRONG puts the
--                               peak AT the ceiling, MODERATE halves the excess. Race cues (countdown, go, laps, finish), the menus' sounds, loops and the music are never touched;
--                           (2) the music's ducks and the duel mix are `1 - DUCK_SCALE * amount` as deep (the pit stop's duck keeps its depth: it is what makes the pit tools understood) and its energy swell
--                               shrinks with the amount. What it cannot do: make the soundtrack's own files quieter in their loud passages.
--   audio.stereo_width      FULL | NARROW | CENTRE    the pan of every positional effect times 1 | 0.5 | 0. EVERY registry sound is a mono file, so CENTRE puts every effect in the middle of both ears:
--                           for a player who hears with one ear, or through one speaker. The soundtrack's files are stereo and cannot be narrowed by the engine's sound functions (no mid/side, no mono fold-down): that
--                           stays as it is, and is mono compatible as recorded (10-mixing.md 13.5).
--   audio.engine_level      100% | 80% | 60% | 40% | 20%   the engines' bus (the player's two layers and the rivals) times the number. Environment is not offered: it IS the Ambience slider (crowd and environment
--                           share the group `ambience`, audio-bus-map.md).
-- Every change is BLENDED: the value moves to its target with a time constant of TAU (0.25 s), so a toggle is a short ramp, never a step, and a change in the middle of a race or a menu leaves no click.
local M={}
M.KEYS={dynamics="audio.reduced_dynamics",width="audio.stereo_width",engine="audio.engine_level"}
M.DYNAMICS={OFF=0,MODERATE=.5,STRONG=1}
M.WIDTH={FULL=1,NARROW=.5,CENTRE=0}
M.ENGINE={["100%"]=1,["80%"]=.8,["60%"]=.6,["40%"]=.4,["20%"]=.2}
M.CEILING=-18          -- dBFS: the static peak above which a one-shot's accent is turned down (the median of the 59 one-shots is -18.6)
M.DUCK_SCALE=.5        -- at the full amount the music's ducks and the duel mix are half as deep
M.EXEMPT={cues=true,ui=true,engines=true}       -- the buses whose one-shots are SIGNALS (a race cue, a menu's answer) or whose sound is the kart: never turned down by the amount
M.TAU=.25              -- seconds: the time constant of every change
M.SNAP=.002
M.state={dynamics=0,width=1,trim={}}            -- what the sound is NOW (blended)
M.target={dynamics=0,width=1,trim={}}           -- where it is going
M.version=0                                     -- counts the changes of `state`: the service re-applies the gains and pans of the voices that live when it moves
local override={}
local api={}                                    -- trims set by the API (a bus -> number)
local TRIM_BUS="engines"

-- For tests, development, and a front end that is not the settings menu: `{dynamics=0..1 or "OFF"|"MODERATE"|"STRONG", width=0..1 or "FULL"|"NARROW"|"CENTRE", engine=0..1 or "100%"...}`; a field left out
-- is not overridden; `M.set(nil)` takes everything away.
function M.set(options)
    override={}
    for key,value in pairs(options or {}) do override[key]=value end
end
function M.clear() override={} end
-- A trim for ONE bus (the stable API of S4-35; any bus of tools/audio_pipeline/buses.py, `master` and `music` excluded: those are the groups). 1 = untouched; nil takes it away.
function M.set_trim(bus,value)
    if value~=nil and (type(value)~="number" or value~=value) then return end
    api[bus]=value and math.max(0,math.min(1,value)) or nil
end

local function runtime() return package.loaded["game.core.preferences.runtime"] or select(2,pcall(require,"game.core.preferences.runtime")) end
local function preference(key)
    local schema=package.loaded["game.core.preferences.schema"]
    if not (schema and schema.by_id and schema.by_id[key]) then return nil end           -- the option does not exist (yet): the default
    local prefs=runtime()
    if type(prefs)~="table" or type(prefs.get)~="function" then return nil end
    local ok,value=pcall(prefs.get,key)
    return ok and value or nil
end
local dev
local function dev_value(name)
    if dev==nil then local ok,build=pcall(require,"game.core.build_info");dev=ok and build.dev_config or false end
    if not dev then return nil end
    local value=dev(name,"")
    return value~="" and value or nil
end
local function number_of(value,names)
    if type(value)=="number" then return value==value and math.max(0,math.min(1,value)) or nil end
    if type(value)=="string" then
        local n=names[value:upper()]
        if n then return n end
        local percent=tonumber((value:gsub("%%","")))
        if percent and names==M.ENGINE then return math.max(0,math.min(1,percent/100)) end
    end
    return nil
end
-- the value a field wants: the override, else the development switch, else the preference, else `default`
local function want(field,names,default)
    local value=number_of(override[field],names)
    if value==nil then value=number_of(dev_value("racing.audio_"..(field=="dynamics" and "reduced_dynamics" or field=="width" and "stereo_width" or "engine_level")),names) end
    if value==nil then value=number_of(preference(M.KEYS[field]),names) end
    if value==nil then value=default end
    return value
end
function M.read()
    local t=M.target
    t.dynamics=want("dynamics",M.DYNAMICS,0)
    t.width=want("width",M.WIDTH,1)
    local engine=want("engine",M.ENGINE,1)
    t.trim[TRIM_BUS]=api[TRIM_BUS] or engine
    for bus,value in pairs(api) do if bus~=TRIM_BUS then t.trim[bus]=value end end
    for bus in pairs(t.trim) do if bus~=TRIM_BUS and api[bus]==nil then t.trim[bus]=nil end end
    return t
end

-- one step of `dt` seconds towards the target: every value follows with TAU, and a value this close to its target is there
local function follow(x,target,k)
    local d=target-x
    if d==0 then return x end
    x=x+d*k
    if math.abs(target-x)<M.SNAP then x=target end
    return x
end
function M.update(dt)
    M.read()
    if dt<=0 then return false end
    local k=1-math.exp(-dt/M.TAU)
    local s,t=M.state,M.target
    local before_d,before_w=s.dynamics,s.width
    s.dynamics=follow(s.dynamics,t.dynamics,k)
    s.width=follow(s.width,t.width,k)
    local changed=s.dynamics~=before_d or s.width~=before_w
    for bus,value in pairs(t.trim) do
        local x=s.trim[bus] or 1
        local y=follow(x,value,k)
        if y~=x or s.trim[bus]==nil then s.trim[bus]=y;if y~=x then changed=true end end
    end
    for bus,x in pairs(s.trim) do
        if t.trim[bus]==nil then
            local y=follow(x,1,k)
            if y==1 then s.trim[bus]=nil else s.trim[bus]=y end
            if y~=x then changed=true end
        end
    end
    if changed then M.version=M.version+1 end
    return changed
end
-- the state at once, with no blend (a test, a restart that must not ramp): the state IS the target
function M.settle()
    M.read()
    local s,t=M.state,M.target
    s.dynamics,s.width=t.dynamics,t.width
    s.trim={}
    for bus,value in pairs(t.trim) do s.trim[bus]=value end
    M.version=M.version+1
end

-- what a voice of this registry entry is multiplied by (1 = as before S4-35)
function M.voice_factor(def)
    if not def then return 1 end
    local f=1
    local trim=M.state.trim[def.bus]
    if trim then f=f*trim end
    local amount=M.state.dynamics
    if amount>0 and not def.loop and def.category~="music" and not M.EXEMPT[def.bus or ""] and def.peak then
        local excess=def.peak-M.CEILING
        if excess>0 then f=f*10^(-excess*amount/20) end
    end
    return f
end
function M.pan(pan) return pan*M.state.width end
-- the scale of the depth of the music's ducks and of the duel mix, and of the energy swell (dB): 1 as before
function M.duck_scale() return 1-M.DUCK_SCALE*M.state.dynamics end
function M.energy_scale() return 1-M.state.dynamics end

return M
