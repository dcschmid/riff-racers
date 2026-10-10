-- Loading, brief track reveal, reconnect and a thin finish action overlay (Pause and Controls: ui/pause, ui/controls).
local view=require "game.ui.common.view"
local state=require "game.app.state"
local content=require "game.content.catalog"
local bridge=require "game.core.session"
local M={}
local function clock(seconds) return string.format("%d:%05.2f",math.floor((seconds or 0)/60),(seconds or 0)%60) end
function M.enter(self)
    local current=state.current
    local track=state.launch and content.track(state.launch.track_id)
    if current=="RACE_LOADING" then
        view.background(self)
        view.header(self,"UP NEXT",string.upper(track.name),content.world(track.world_id).config.name)
        view.image(self,880,330,590,332,track.texture)
        self.loading=view.text(self,70,360,"LOADING",38)
        view.text(self,70,292,"Find your line. Feel the groove.",22,view.muted)
        if state.error then view.text(self,70,235,"Loading is taking longer than expected.",20,view.muted) end
        view.button(self,70,150,350,"BACK TO TRACK SELECT","track_select")
    elseif current=="RACE_INTRO" then
        view.background(self,.12)
        view.box(self,410,155,820,180,{.024,.032,.07,.88})
        view.text(self,70,196,string.upper(track.name),54)
        local laps=require("game.core.race.difficulty").get(state.launch.difficulty).lap_count
        view.text(self,70,128,content.world(track.world_id).config.name.."   /   "..laps.." LAPS",24,view.accent)
        view.button(self,965,110,245,"SKIP / START","skip_reveal")
    elseif current=="RECONNECT" then
        view.background(self,.9);view.header(self,"YOUR BAND IS ON HOLD","RECONNECT CONTROLLER")
        local devices=require "game.core.input.devices"
        for i=1,2 do
            local slot=devices.slots[i]
            if slot then view.text(self,70,445-(i-1)*65,"P"..i.." / "..devices.description(i)..(slot.lost and " / DISCONNECTED" or " / CONNECTED"),28,slot.lost and view.accent or view.muted) end
        end
        view.text(self,70,245,devices.missing() and "Press Start / Confirm on an available controller to reclaim the missing slot." or "Controllers restored. Confirm to continue.",24)
        view.text(self,70,195,"Race progress is preserved.",22,view.muted)
        if state.controller_error then view.text(self,70,145,state.controller_error,20,view.accent) end
    elseif current=="RACE_FINISH" then
        local session=bridge.current
        if session and session.mode=="coop" then
            view.background(self,.12)
            local d=session.race.drivers[1]
            view.text(self,640,380,"FINISH / "..d.position.." PLACE",54,view.white,true)
            view.text(self,640,305,"THE CROWD GOES WILD",22,view.accent,true)
        else
            -- Solo: the in-race HUD owns the finish card (game.ui.hud.w_finish); nothing here may cover it.
            self.custom_footer,self.no_pop=true,true
        end
    else
        view.background(self);view.header(self,"COMING SOON","GARAGE","Drivers, karts and new ways to race will join the lineup.")
        view.button(self,70,185,400,"BACK","main_menu")
    end
    view.finish(self,self.device)
end
function M.update(self)
    if self.loading then gui.set_text(self.loading,"LOADING"..string.rep(".",math.floor(self.time*3)%4)) end
end
function M.action(self,name,action)
    if view.move(self,name) then return end
    if name=="confirm" or (state.current=="RACE_INTRO" and name=="any") then
        view.send(action.x and view.hit(self,action.x,action.y) or view.command(self))
    elseif name=="back" then
        view.send(state.current=="RACE_INTRO" and "skip_reveal" or state.current=="RACE_LOADING" and "track_select" or "main_menu")
    end
end
return M
