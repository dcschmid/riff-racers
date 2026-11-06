-- Shared track card for series route, next race and career records. Display only; never launches a locked race.
local P=require "game.ui.championship.presentation"
local M={}
function M.build(self,run,index,x,y,w,h)
    local track=require("game.content.catalog").track(run.track_ids[index])
    local race=run.results[index];local own
    for _,r in ipairs(race and race.rows or {}) do if r.driver_id==run.driver_id then own=r end end
    local current=not run.completed and index==#run.results+1
    P.preview(self,x,y,w,h,track.texture)
    P.shade(self,x+w/2,y-h*.16,w,h*.68,true)
    P.panel(self,x,y,w,h,current and "frame_warm" or "frame_cool")
    P.text(self,x+12,y+h/2-18,string.format("RACE %02d",index),12,current and P.gold or P.cyan)
    P.display(self,x+12,y-h/2+35,track.name,17,P.white,w-24)
    local label=own and (own.status=="finished" and "#"..own.position.." / +"..own.points.." PTS" or string.upper(own.status)) or current and "UP NEXT" or "LOCKED / IN SEQUENCE"
    P.text(self,x+12,y-h/2+14,label,11,current and P.gold or P.white,w-24)
end
return M
