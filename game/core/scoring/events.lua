local events=require "game.core.audio.events"
local score=require "game.core.scoring.score"
local M={}
function M.bind(session)
    session.scoring={}
    for i=1,#session.karts do session.scoring[i]=score.new() end
    local function on(name,fn)
        events.on(session.bus,name,function(d)
            local s=session.scoring[d.driver_id]
            if s and not s.frozen and session.race.phase=="racing" then fn(d,s) end
        end)
    end
    local function award(d,name,source,units) return score.award(session,d.driver_id,name,source,units) end
    on("drift_boost",function(d) award(d,d.tier==3 and "perfect_drift" or "drift",nil,d.tier) end)
    on("jump",function(d) if d.ramp_id then award(d,"jump",d.ramp_id) end end)
    on("land",function(d)
        if d.ramp_id and (d.airtime or 0)>score.config.airtime_minimum then award(d,"airtime",d.ramp_id,math.floor(d.airtime)) end
    end)
    on("jump_landing",function(d) if d.quality=="perfect" or d.quality=="clean" then award(d,"clean_landing",d.zone_id or d.ramp_id) end end)
    on("special_route_complete",function(d,s)
        if not score.valid(session,d.driver_id) then return end
        s.routes[d.route_id]=true
        award(d,score.config.route_events[d.route_id] or "shortcut",d.route_id)
    end)
    on("remix_activated",function(d) award(d,"amplify_action") end)
    for _,name in ipairs({"boost_pad","boost_lane","drift_boost"}) do
        on(name,function(d,s)
            if not score.valid(session,d.driver_id) then return end
            local source=d.pad_id or d.lane_id or "drift"
            local last=s.boosts.last
            if last and last.source~=source and session.race.elapsed-last.time<score.config.boost_chain_window then
                award(d,"boost_chain",last.source..":"..source)
            end
            s.boosts.last={source=source,time=session.race.elapsed}
        end)
    end
    on("recovery",function(_,s) s.respawns=s.respawns+1;score.loss(s,score.config.style.recovery_loss) end)
    on("significant_collision",function(d,s)
        if (d.severity or 0)<score.config.collision_severity then return end
        if session.race.elapsed-(s.last_collision or -10)<1 then return end
        s.last_collision=session.race.elapsed;s.collisions=s.collisions+1;score.loss(s,score.config.style.collision_loss)
    end)
    on("hazard_hit",function(d,s)
        if session.karts[d.driver_id].speed>score.config.collision_severity then
            s.collisions=s.collisions+1;score.loss(s,1)
        end
    end)
end
return M
