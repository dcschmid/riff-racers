-- The close finish of a race, for the finish screen and the 3D podium (UI sprint 2, package 13). Pure: a read of the classified result and nothing else.
-- It invents no rule: the two limits are the ones Riff Rewind already uses for its PHOTO FINISH and RACE TO THE LINE highlights (core/rewind/config.lua,
-- core/rewind/detect.lua: a gap of the two finishing times strictly below photo_seconds is a photo finish, below close_finish_seconds a close one), and the
-- words are the highlight labels of that file. Only the two contests of the podium count (1st against 2nd, 2nd against 3rd): the player's own tight finish further
-- down is a Riff Rewind highlight, not a podium moment. A margin that is missing, negative (a classification that does not follow the times) or between two
-- drivers who are not neighbours in the classification is never turned into a call.
local config=require "game.core.rewind.config"
local standings=require "game.core.results.standings"
local M={}
-- Seconds as the card writes a margin: "0.031" (under a minute), "1:02.300" above. nil for a dead heat: there is no margin to say.
function M.margin(gap)
    if not gap or gap<=0 then return nil end
    return gap<60 and string.format("%.3f",gap) or standings.time(gap)
end
local function kind_of(gap)
    if gap<config.photo_seconds then return "photo" elseif gap<config.close_finish_seconds then return "close" end
    return nil
end
-- result: {standings={{position,status,total_time,driver_id,...}}}. Returns nil for an ordinary finish, else
-- {kind="photo"|"close", place=1|2 (the better place of the contest), title, detail, gap, winner=driver id of the better place, other=driver id of the other one}.
function M.of(result)
    local rows={}
    for _,r in ipairs(type(result)=="table" and result.standings or {}) do
        if r.status=="finished" and type(r.total_time)=="number" and type(r.position)=="number" then rows[#rows+1]=r end
    end
    table.sort(rows,function(a,b) return a.position<b.position end)
    local best
    for place=1,2 do
        local a,b=rows[place],rows[place+1]
        if a and b and a.position==place and b.position==place+1 then
            local gap=b.total_time-a.total_time
            local kind=gap>=0 and kind_of(gap) or nil
            -- A photo finish outranks a close one; between equals the better place (the win) comes first.
            if kind and (not best or (kind=="photo" and best.kind=="close")) then
                best={kind=kind,place=place,gap=gap,winner=a.driver_id,other=b.driver_id}
            end
        end
    end
    if not best then return nil end
    best.title=config.labels[best.kind=="photo" and "photo" or "finish"]
    local margin=M.margin(best.gap)
    local held=best.place==1 and "WIN" or "2ND PLACE"
    best.detail=margin and (held.." BY "..margin.." S") or "SAME FINISHING TIME"
    return best
end
return M
