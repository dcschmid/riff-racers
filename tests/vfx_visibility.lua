-- Sprint 3 / AP-21: what the decorative effects of the five Metal tracks stand on, against the places a player has to read, from the REAL data of the game (tools/vfx_visibility_census.lua: the track's own
-- points, width and shoulder, the life entries of the world, the ember / smoke / spark sources that game/core/environment/fx.lua makes from them, the extra embers and steam stacks of the atmosphere profiles):
--   1. every track has its critical features in the census (pit mouth and exit, jump take-off and landing, shortcut mouths and routes, boost pads, timed hazards): a census that finds nothing proves nothing
--   2. NOTHING decorative stands over the road or within 3 m of its edge, at deck height, near a jump (take-off, landing), a shortcut mouth, a shortcut exit or the pit lane (30 m): the places where a player has
--      to read the road, the kart in front and the warnings; boost pads and the one shortcut ramp that the census found are listed below, with the reason
--   3. what DOES stand over the road is a short, named list (Cathedral's drifting embers, Frostfire's braziers on the Dragon's Maw arch): a new one fails here and has to be looked at
--   4. no native blink or pulse of a prop is faster than three per second (the general flash threshold), and the only blinking props that are not decoration are the Razorline beacons (warnings, <= 0.9 Hz)
--   python3 tools/validation/run_lua.py tests/vfx_visibility.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
VISIBILITY_QUIET=true
local out=dofile("tools/vfx_visibility_census.lua")
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local by={}
for _,o in ipairs(out) do by[o.id]=o end
local TRACKS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
-- 1. the census sees the critical features of every track
for _,id in ipairs(TRACKS) do
    local o=by[id]
    check(o~=nil,id..": in the census")
    local kinds={}
    for _,f in ipairs(o.features) do kinds[f.kind]=(kinds[f.kind] or 0)+1 end
    for _,kind in ipairs({"ramp","landing","shortcut","pit_entry","pit_exit","hazard","boost","route_entry","route_exit"}) do
        check((kinds[kind] or 0)>0,id..": a "..kind.." in the census")
    end
    check(o.things>=60,id..": the census found its decorative things ("..o.things..")")
end
-- the shortcut routes with a ramp of their own (the `ramps` entries that name a `route`): one on each track (Iron Chorus since Sprint 6 I01-T08: the Backstage Step's step_kicker)
local ROUTE_RAMP={razorline_riot=1,cathedral_of_ash=1,machine_reign=1,frostfire_run=1,iron_chorus=1}
for _,id in ipairs(TRACKS) do
    local n=0
    for _,f in ipairs(by[id].features) do if f.kind=="route_ramp" then n=n+1 end end
    check(n==ROUTE_RAMP[id],id..": route ramps in the census ("..n..")")
end
-- 2. the places where the road must stay readable
local CLEAR={ramp=true,landing=true,shortcut=true,pit_entry=true,pit_exit=true,hazard=true,route_ramp=true,route_entry=true,route_exit=true}
-- (listed with their reason, see docs/engineering/vfx-sprint-3/07-accessibility.md, Sprint 3 AP-21)
local KNOWN={}
for _,id in ipairs(TRACKS) do
    for _,f in ipairs(by[id].features) do
        if CLEAR[f.kind] then
            local key=id..":"..f.kind..":"..f.name
            if f.over_low~=0 or f.at_edge~=0 then KNOWN[key]={over_low=f.over_low,at_edge=f.at_edge} end
        end
    end
end
local ALLOWED={
    -- the ramps and exits of the shortcut routes are narrow decks (5.8 to 9 m) with a gap in them: the flame towers stand beside the deck by design (Razorline's Catwalk Cut: the towers flank the landing deck
    -- 2.7 to 3 m outside its edge, the fire pit lies 4 m BELOW the gap, `over` 22 at -4 m: not at deck height; Frostfire Run's Hellfire Leap is named after the flames at its sides)
    -- (11, was 10, since the twelve-bay pit lane: the same flame towers stand there; the inner core of a small flame goes to every third one by its running number, which moved by one)
    ["razorline_riot:route_ramp:cut_kicker"]={over_low=0,at_edge=11},
    ["frostfire_run:route_ramp:leap_kicker"]={over_low=0,at_edge=7},
    ["frostfire_run:route_exit:hellfire_leap"]={over_low=0,at_edge=1},
    -- Sprint 6 I01-T10: the first Hot Grate lies on the apex of the first bend of the guitar S, 18 m behind the two flame torches of the headstock (flame_26/27 with their embers and smoke,
    -- 10.4 m up on the pegs, 2.2 m outside the road edge). The grate's warning is the glow on the road and the beacon on the barrier below them; the engine pictures (chase camera on the
    -- crest, I01_T10_evidence/after/g_chase189-*) show the plate and the beacon clear of the flames
    ["iron_chorus:hazard:hot_grate_1"]={over_low=0,at_edge=8},
    -- Sprint 6 R02-T10: the second Gravel & Dust field (gravel_dust_2, on the left edge of the bridge's second bend exit) lies 13 m behind flame_19, the torch of the bend board that stands beside the deck
    -- 1.9 m outside its edge and 6.4 m up (with its embers and smoke). It is the track's own bend signage, not decoration over the road: the field's slabs lie in front of it on the deck and its
    -- warning is the amber outline and the beacon on the barrier (engine pictures: R02_T10_evidence/after/1280x720/over2-*, approach2-*); the first field has nothing near it
    ["razorline_riot:hazard:gravel_dust_2"]={over_low=0,at_edge=3},
}
for key,got in pairs(KNOWN) do
    local want=ALLOWED[key]
    check(want~=nil,key..": decorative things over the road or at its edge near a place that must stay readable (over "..got.over_low..", edge "..got.at_edge..") and it is not on the list")
    check(got.over_low<=want.over_low and got.at_edge<=want.at_edge,key..": more than the list allows ("..got.over_low.." / "..got.at_edge..")")
end
for key,want in pairs(ALLOWED) do check(KNOWN[key]~=nil,key..": on the list but the census no longer finds it: take it off the list") end
-- 3. what stands over the road, kind by kind, at any height
local OVER={cathedral_of_ash={motes=14},frostfire_run={fire=2,embers=2,smoke=5,sparks=2}}
for _,id in ipairs(TRACKS) do
    for kind,v in pairs(by[id].kinds) do
        local allowed=(OVER[id] and OVER[id][kind]) or 0
        check(v.over<=allowed,id..": "..v.over.." "..kind.." over the road, the list allows "..allowed)
    end
    for kind,allowed in pairs(OVER[id] or {}) do check((by[id].kinds[kind] or {over=0}).over==allowed,id..": the list says "..allowed.." "..kind.." over the road and the census finds "..((by[id].kinds[kind] or {over=0}).over)) end
end
-- everything that stands over the road at deck height (-1 .. 12 m above it) is an ember source that the atmosphere of Cathedral drifts over it (3.5 to 6 m up): never a prop, never a flame
for _,f in ipairs(by.cathedral_of_ash.close) do
    if f.clearance<0 then check(f.kind=="motes" and f.height>=3.4 and f.height<=6.1,"Cathedral: over the road only drifting embers, 3.4 to 6.1 m up ("..f.kind.." at "..f.height..")") end
end
-- 4. blinking
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}
local life=require "game.core.environment.life"
local catalog=require "game.content.catalog"
local BPM=148                            -- the visual beat clock of the metal world
local fastest,blinkers=0,{}
for _,id in ipairs(TRACKS) do
    for _,entry in ipairs(require(WORLD[id])) do
        local c=entry.environment_animation
        if c and (c.type=="blink" or c.type=="pulse") then
            local speed=math.max(.001,math.abs(c.speed or 1)*(c.bpm_sync and BPM/60 or 1))
            -- a blink is one cycle per 1/speed seconds, a pulse goes up and down in 1/speed seconds: `speed` cycles per second
            check(speed<=3,id..": "..entry.id.." changes brightness "..speed.." times per second, the general flash threshold is 3")
            fastest=math.max(fastest,speed)
            if c.type=="blink" and not life.class(entry.asset) then blinkers[entry.asset]=math.max(blinkers[entry.asset] or 0,speed) end
        end
    end
end
check(fastest>0 and fastest<=3,"the fastest native blink or pulse: "..fastest.." per second")
for asset,speed in pairs(blinkers) do
    check(asset=="razor-beacon" and speed<=.9+1e-9,asset..": a blinking prop that is not decoration must be a Razorline beacon of at most 0.9 Hz ("..speed..")")
end
check(blinkers["razor-beacon"]~=nil,"the Razorline beacons are the blinking warnings of the census")
-- 5. the lightning bolts (class storm, a blink with a 4.5 % duty): how many of them can flash within one second of each other, for the bolts that are in range (280 m, the reach of the class in life.lua)
-- of some point of the road. The bound is read from the data, not from a picture: it is the most that a view of the whole surroundings could ever hold; what one camera sees is less (the scans of
-- tools/vfx_flash_scan.py found no regional flash in a standard run). A new bolt that raises the bound has to be looked at.
local REACH=280
local worst,sets=0,0
for _,id in ipairs(TRACKS) do
    local track=require(catalog.track(id).runtime_module)
    local bolts={}
    for _,entry in ipairs(require(WORLD[id])) do
        local c=entry.environment_animation
        if c and c.type=="blink" and life.class(entry.asset)=="storm" then
            check(c.duty and c.duty<=.05,id..": "..entry.id.." flashes for at most 5 % of its period ("..tostring(c.duty)..")")
            check((c.speed or 1)<=.125+1e-9,id..": "..entry.id.." flashes at most once per 8 s ("..tostring(c.speed)..")")
            bolts[#bolts+1]=entry
        end
    end
    local seen={}
    for i=1,#track.points,2 do
        local p=track.points[i]
        local key,near={},{}
        for _,b in ipairs(bolts) do
            if math.sqrt((b.position[1]-p.x)^2+(b.position[3]-p.z)^2)<=REACH then near[#near+1]=b;key[#key+1]=b.id end
        end
        key=table.concat(key,",")
        if not seen[key] and #near>0 then
            seen[key]=true;sets=sets+1
            local starts={}
            for _,b in ipairs(near) do
                local c=b.environment_animation
                local first=((1-(c.phase or 0))%1)/c.speed
                local k=0
                while first+k/c.speed<=1500 do starts[#starts+1]=first+k/c.speed;k=k+1 end
            end
            table.sort(starts)
            local j=1
            for i2=1,#starts do
                while starts[j]<starts[i2]-1 do j=j+1 end
                worst=math.max(worst,i2-j+1)
            end
        end
    end
end
check(sets>=10,"the census of bolt sets along the road ("..sets..")")
check(worst<=5,"at most 5 bolt flashes in any second for the bolts in range of one place ("..worst..")")
check(worst>=1,"the bolts of Thunderforge are counted")
print(string.format("vfx_visibility PASS: %d checks (fastest native blink or pulse %.2f per second; bolts: at most %d flash starts in any second among the bolts in range of one place of the road)",checks,fastest,worst))
