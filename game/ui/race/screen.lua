-- Loading, brief track reveal, reconnect and a thin finish action overlay (Pause and Controls: ui/pause, ui/controls).
local view=require "game.ui.common.view"
local state=require "game.app.state"
local content=require "game.content.catalog"
local bridge=require "game.core.session"
local M={}
local function clock(seconds) return string.format("%d:%05.2f",math.floor((seconds or 0)/60),(seconds or 0)%60) end
function M.enter(self)
    local current=state.current
    if current=="RECONNECT" then return require("game.ui.reconnect").enter(self) end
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
        require("game.ui.race.intro").enter(self,track,content.world(track.world_id).config)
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
function M.update(self,dt)
    if state.current=="RECONNECT" then return require("game.ui.reconnect").update(self,dt) end
    if state.current=="RACE_INTRO" then require("game.ui.race.intro").update(self) end
    if self.loading then      -- the dots count up three times a second; REDUCED STAGE FLASHES / MOTION: the word stands still
        gui.set_text(self.loading,"LOADING"..string.rep(".",require("game.ui.common.calm")() and 3 or math.floor(self.time*3)%4))
    end
end
-- What Back does on these screens. RACE_FINISH has none: the result is committed (Fans, records, a championship race's points) while the finish coasts and the
-- RESULTS screen waits for the field, and that commit only runs while the state is RACE_FINISH or RESULTS (app/results_flow.lua). Back there used to leave for the
-- main menu and the race was gone: measured in package 00 (R-01, Esc 0.31 s after the line: 0 Fans and no record on a restart, 692 and a record without the Esc),
-- and a player mashing Esc at the line is exactly the player who would do it. RESULTS ignores Back until the result is final in the same way.
function M.back_command(current)
    if current=="RACE_INTRO" then return "skip_reveal" end
    if current=="RACE_LOADING" then return "track_select" end
    if current=="RACE_FINISH" then return nil end
    return "main_menu"
end
function M.action(self,name,action)
    if state.current=="RECONNECT" then return require("game.ui.reconnect").action(self,name,action) end
    if view.move(self,name) then return end
    if name=="confirm" or (state.current=="RACE_INTRO" and name=="any") then
        view.send(action.x and view.hit(self,action.x,action.y) or view.command(self))
    elseif name=="back" then
        local command=M.back_command(state.current)
        if command then view.send(command) end
    end
end
return M
