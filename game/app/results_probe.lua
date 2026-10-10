-- Probe-only fixture (racing.boot_mode=results, racing.menu_probe=1): commits one synthetic race through the real
-- complete.commit / campaign rules and opens the real RESULTS screen, so the reveal can be driven and photographed
-- without a three-minute race. Never active in normal play.
-- racing.menu_results="track=iron_chorus,pos=1,grid=8,difficulty=headliner,fans=1250,record=1,challenges=2,rewards=1"
-- Earlier progress comes from racing.menu_campaign (see campaign_probe.lua).
local state=require "game.app.state"
local catalog=require "game.content.catalog"
local complete=require "game.core.results.complete"
local preferences=require "game.app.preferences"
local roster=require "game.core.racers.roster"
local M={}
local function parse(spec)
    local o={}
    for key,value in (spec or ""):gmatch("([%w_]+)=([%w_]+)") do o[key]=value end
    return o
end
function M.result(o,profile)
    local track=catalog.track(o.track or catalog.tracks[1].id)
    local position,grid=tonumber(o.pos) or 1,tonumber(o.grid) or 8
    local laps=require("game.core.race.difficulty").get(o.difficulty).lap_count
    local entries=roster.resolve(grid)
    local field={};local order={}
    for i=1,grid do order[i]=i end
    -- The player takes `position`; the others keep their relative order around it.
    local others={};for i=2,grid do others[#others+1]=i end
    for place=1,grid do
        local entry=place==position and 1 or table.remove(others,1)
        local e=entries[entry]
        field[place]={entrant_id=e.entrant_id,driver_id=e.driver,kart_id=e.kart,driver_name=e.display_name,kart_name=e.kart_name,position=place,
            is_player=place==position,participant_type=place==position and "human" or "ai",riff_score=1000+place*37,status="finished",
            total_time=222.8+place*1.7,best_lap=69.4+place*.3,laps=laps,progress=laps,championship_points=0}
    end
    local challenges,bonuses,bonus_score={},{},0
    for i=1,tonumber(o.challenges) or 0 do challenges[i]={id="probe_challenge_"..i,name="Probe challenge "..i,reward={fans=150}} end
    -- bonuses=N earns N bonuses (default 2); more than the score card has rows exercises the folded row.
    for i=1,tonumber(o.bonuses) or 2 do bonuses[i]={name="Probe bonus "..i,points=100};bonus_score=bonus_score+100 end
    local r={race_id=string.format("probe_%d_%d",os.time(),math.floor(socket.gettime()*1000)%100000),track_id=track.id,world_id=track.world_id,mode="solo",
        driver_id=entries[1].driver,kart_id=entries[1].kart,difficulty=o.difficulty or "headliner",assists={},grid_size=grid,lap_count=laps,player_position=position,
        total_time=222.816,best_lap=69.442,riff_score=4200,telemetry={respawns=0,collisions=0,routes={}},standings=field,
        challenges_completed=challenges,challenge_qualifying={},bonuses=bonuses,bonus_score=bonus_score,position_reward=750,race_score=4950+bonus_score,
        rating="electric",rating_name="Electric",rating_score=4200,progression_earned=tonumber(o.fans) or 1250,rewards_unlocked={},
        record_broken=o.record=="1"}
    return r
end
function M.boot(self,flow)
    local o=parse(require("game.core.build_info").dev_config("racing.menu_results",""))
    local r=M.result(o,state.settings)
    local track=catalog.track(r.track_id)
    for i,w in ipairs(catalog.worlds) do if w.id==track.world_id then state.world_index=i end end
    for i,t in ipairs(catalog.for_world(track.world_id)) do if t.id==track.id then state.track_index=i end end
    state.mode="solo"
    state.launch={world_id=r.world_id,track_id=r.track_id,driver_id=r.driver_id,kart_id=r.kart_id,mode="solo",race_id=r.race_id}
    complete.commit(r,state.settings,preferences.save)
    -- rewards=N announces N rewards, cycling through every kind so each category look is on screen.
    local kinds={{type="badge",name="Rising Fan"},{type="cosmetic_trail",name="Chorus Cyan",color={.2,.85,1}},
        {type="title",name="Iron Chorus Headliner"},{type="kart_color",name="Chorus Orange",color={1,.42,.12}}}
    for i=1,tonumber(o.rewards) or 0 do
        local k=kinds[(i-1)%#kinds+1]
        r.rewards_unlocked[i]={id="probe_reward_"..i,name=k.name,type=k.type,color=k.color}
    end
    state.result,state.result_page,state.results_final=r,"results",true
    local cp=r.campaign
    state.new_unlock=cp and cp.unlocked_id
    if cp then
        print(string.format("SHELL_CAMPAIGN track=%s position=%d trophy=%s improved=%s unlocked=%s world_complete=%s world_perfect=%s",cp.track_id,cp.position,
            tostring(cp.trophy),tostring(cp.improved),tostring(cp.unlocked_id),tostring(cp.world_complete),tostring(cp.world_perfect)))
    end
    print("SHELL_CAMPAIGN_PROFILE_AFTER "..require("game.app.campaign_probe").describe(state.settings))
    flow.enter(self,"RESULTS")
end
return M
