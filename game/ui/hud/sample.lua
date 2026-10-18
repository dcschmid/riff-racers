-- Synthetic race session for HUD tests and the racing.hud_preview fixture. It has the same shape as the live
-- session (race, karts, track, world, entries, bus...) but is plain data a test can mutate frame by frame.
local query=require "game.core.track.query"
local events=require "game.core.audio.events"
local difficulty=require "game.core.race.difficulty"
local M={}
local definitions=require "game.core.racers.definitions"
local function name(i)
    local id=definitions.order[i]
    return id and definitions.data.drivers[id].display_name:upper() or ("RIVAL "..i)
end
local function ring(laps)
    local points={}
    for i=0,23 do   -- 24 nodes on a 300 x 200 loop; node 1 sits at (0,200) heading +x
        local a=i/24*2*math.pi
        points[#points+1]={x=300*math.sin(a),z=200*math.cos(a)}
    end
    local gates={}
    for i=1,24,3 do gates[#gates+1]={node=i} end
    return query.prepare({points=points,checkpoints=gates,width=24,shoulder=3,laps=laps,id="sample_ring"})
end
function M.driver(i,over)
    local d={id=i,laps=0,next_gate=2,last_gate=1,passed=0,position=i,finished=false,lap_start=0,progress=0,valid_progress=true,node=1}
    for k,v in pairs(over or {}) do d[k]=v end
    return d
end
function M.kart(over)
    local k={x=0,z=200,yaw=math.pi/2,speed=18,vx=18,vz=0,vy=0,grounded=true,groove=0,boost_time=0,remix_time=0,drifting=false,
        drift_tier=0,charge=0,stuck=0,surface="road"}
    for key,v in pairs(over or {}) do k[key]=v end
    return k
end
-- opts: difficulty, drivers (count), phase, elapsed, laps, accent
function M.session(opts)
    opts=opts or {}
    local row=difficulty.get(opts.difficulty)
    local n=opts.drivers or row.racer_count
    local track=ring(opts.laps or row.lap_count)
    local s={track=track,track_name="SAMPLE RING",mode="solo",section="intro",debug=false,bus=events.new(),clock={time=0},
        world={name="Heavy Metal",environment={accent=opts.accent or {1,.22,.045},gain_pulse=.12},groove={maximum=100},
            remix={name="AMPLIFY",cost=60,duration=4.5,enabled=true},music={bpm=120}},
        race={phase=opts.phase or "racing",countdown=opts.countdown or 0,elapsed=opts.elapsed or 12,paused=false,drivers={},finish_order={}},
        karts={},entries={},scoring={},routes={},feedbacks={},banners={},assists={track_guidance=true,auto_recovery=true}}
    for i=1,n do
        s.race.drivers[i]=M.driver(i)
        s.karts[i]=M.kart()
        s.entries[i]={display_name=name(i)}
        s.scoring[i]={total=0,multiplier=1}
        s.routes[i]={}
        s.feedbacks[i]={text="",time=0}
    end
    s.feedback=s.feedbacks[1]
    return s
end
return M
