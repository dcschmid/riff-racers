local view=require "game.ui.common.view"
local state=require "game.app.state"
local bridge=require "game.core.session"
local standings=require "game.core.results.standings"
local motion=require "game.ui.common.motion"
local staged=require "game.ui.results.reveal"
local M={}
local gold={1,.79,.38,1}
local function reveal(self,node,delay)
    self.reveals[#self.reveals+1]={node=node,delay=delay};gui.set_enabled(node,false)
end
local function rows(self)
    local list=state.result and state.result.standings or standings.snapshot(bridge.current,false)
    self.list=list
    for i,row in ipairs(self.rows) do
        local r=list[self.offset+i]
        for _,node in ipairs(row) do gui.set_enabled(node,r~=nil) end
        if r then
            gui.set_color(row[1],vmath.vector4(r.is_player and .12 or .05,r.is_player and .24 or .07,r.is_player and .32 or .12,1))
            gui.set_text(row[2],string.format("%02d",r.position));gui.set_color(row[2],vmath.vector4(unpack(r.position==1 and gold or view.white)))
              gui.set_text(row[3],r.driver_name..(bridge.current.mode=="coop" and r.player_slot and " / P"..r.player_slot or r.is_player and " / YOU" or ""))
            gui.set_text(row[4],r.kart_name)
            gui.set_text(row[5],r.status=="finished" and standings.time(r.total_time) or r.status=="dnf" and "DNF" or "RACING")
            gui.set_text(row[6],standings.time(r.best_lap))
        end
    end
    gui.set_text(self.range,string.format("%d-%d / %d     UP / DOWN SCROLL",self.offset+1,math.min(#list,self.offset+#self.rows),#list))
    gui.set_text(self.wait,state.results_final and "FIELD CLASSIFIED" or "Waiting for the field / unfinished racers receive DNF after 20 seconds")
end
function M.enter(self)
    local r=state.result
    if r and r.championship and not r.championship_error and state.results_final and state.result_page~="performance" then return require("game.ui.championship.finish").enter(self) end
    -- A Quick Race classified by the real race flow opens on the same 3D podium (state.podium is set at finalization; fixtures keep the GUI pages).
    if r and r.mode~="coop" and not r.championship and state.results_final and state.podium and state.result_page=="podium" then return require("game.ui.championship.finish").enter(self) end
    -- Solo: the three staged pages (RESULTS, PERFORMANCE, WHAT'S NEXT) replace the old page chain.
    -- Co-op, and the live standings waiting room, keep the original pages below.
    if r and r.mode~="coop" and staged.is_page(state.result_page) then return staged.enter(self) end
    self.reveals={};self.reveal_time=0;self.fast=false;self.offset=0
    -- Gameplay dims in once when results open (the clock lives in the carry, so page changes never replay it).
    self.dim=view.background(self,.97,nil,"waveform")
    local track=require("game.content.catalog").track(state.launch.track_id)
    local difficulty=require("game.core.race.difficulty").get(r and r.difficulty or bridge.current.difficulty.id)
    view.header(self,string.upper(track.name).." / "..string.upper(difficulty.name),
        state.result_page=="standings" and "RACE RESULTS" or state.result_page=="performance" and "YOUR PERFORMANCE" or state.result_page=="rewards" and "CHALLENGES" or "YOUR NEXT SET")
    if state.result_page=="standings" then
        for _,col in ipairs({{80,"POS"},{155,"DRIVER"},{495,"KART"},{850,"TIME"},{1040,"BEST LAP"}}) do view.text(self,col[1],524,col[2],18,view.accent) end
        self.rows={}
        for i=1,7 do
            local y=480-(i-1)*45
            self.rows[i]={view.box(self,640,y,1140,41),view.text(self,80,y,"",28),view.text(self,155,y,"",23),
                view.text(self,495,y,"",22,view.muted),view.text(self,850,y,"",22),view.text(self,1040,y,"",22,view.muted)}
        end
        self.range=view.text(self,70,150,"",18,view.muted);self.wait=view.text(self,70,174,"",18,view.accent)
        local list=r and r.standings or standings.snapshot(bridge.current,false)
        for i,row in ipairs(list) do if row.is_player then self.offset=math.max(0,math.min(#list-7,i-4)) end end
        view.button(self,880,105,330,"CONTINUE","results_next");rows(self)
    elseif state.result_page=="performance" and r.mode=="coop" then
        require("game.ui.coop.results").performance(self,r)
    elseif state.result_page=="rewards" then
        view.text(self,70,510,"COMPLETED CHALLENGES",20,view.accent)
        if #r.challenges_completed==0 then view.text(self,70,452,"Keep racing to complete your next challenge.",21,view.muted) end
        for i,c in ipairs(r.challenges_completed) do
            reveal(self,view.text(self,70,470-(i-1)*57,string.upper(c.name).."   +"..((c.reward or {}).fans or 0).." FANS",24),i*.15)
            reveal(self,view.text(self,70,448-(i-1)*57,c.description,18,view.muted),i*.15)
        end
        view.button(self,880,105,330,"CONTINUE","results_next")
    else
        require("game.ui.coop.results").actions(self,r,state.settings)
    end
    if r and r.save_pending then view.text(self,70,75,"Progress earned. Saving is pending; retrying when you leave results.",18,view.muted) end
    view.finish(self,self.device)
end
function M.update(self,dt)
    if self.champ_results then return require("game.ui.championship.finish").update(self,dt) end
    if self.reveal then return staged.update(self,dt) end
    local c=self.carry;c.t=(c.t or 0)+dt
    if c.t<.3 then gui.set_color(self.dim,vmath.vector4(.024,.032,.07,.97*motion.seg(c.t,0,.3,motion.outquad))) end
    self.reveal_time=self.reveal_time+dt
    if self.rows then rows(self) end
    for _,r in ipairs(self.reveals) do gui.set_enabled(r.node,self.fast or self.reveal_time>=r.delay) end
end
function M.action(self,name,action)
    if self.champ_results then return require("game.ui.championship.finish").action(self,name,action) end
    if self.reveal then return staged.action(self,name,action) end
    if self.rows and (name=="up" or name=="down") then
        self.offset=math.max(0,math.min(math.max(0,#self.list-7),self.offset+(name=="up" and -1 or 1)));rows(self);return
    end
    if view.move(self,name) then return end
    if name=="confirm" or name=="back" then
        if not state.results_final then return end
        if #self.reveals>0 and self.reveal_time<1.7 and not self.fast then self.fast=true;return end
        view.send(action.x and view.hit(self,action.x,action.y) or view.command(self))
    end
end
return M
