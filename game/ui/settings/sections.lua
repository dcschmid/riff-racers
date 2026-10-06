-- Settings layout builders (1280 x 720 canvas): the AUDIO slider list on the left, the DRIVING and GAME cards on the
-- right. Buttons are created in the contract order (sliders 1-5, DRIVING ASSISTS 6, REPLAY INTRO 7); the screen adds BACK 8.
local view=require "game.ui.common.view"
local controls=require "game.ui.common.controls"
local slider=require "game.ui.common.slider"
local state=require "game.app.state"
local model=require "game.ui.settings.model"
local dmodel=require "game.ui.difficulty.model"
local M={}
local G={left={x=70,w=500,y=476,pitch=64,h=60},right={x=620,w=616}}
local function section(self,x,y,text,w)
    view.text(self,x,y,text,16,self.accent)
    view.box(self,x+w/2,y-14,w,2,{self.accent[1],self.accent[2],self.accent[3],.4})
end
-- The five audio rows; returns the slider widgets.
function M.audio(self)
    local L=G.left
    section(self,L.x,530,"AUDIO",L.w)
    local out={}
    for i,s in ipairs(model.SLIDERS) do
        local y=L.y-(i-1)*L.pitch
        view.button(self,L.x,y,L.w,s.label,s.id,{h=L.h,size=24,pad=24,dy=10,marker=false,nudge=false})
        view.text(self,L.x+24,y-14,s.sub,14,view.muted)
        out[i]=slider.new(self,{y=y,lx=262,bx=288,pitch=17,rx=466,px=556})
        slider.set(out[i],state.settings[s.id],0)
    end
    return out
end
-- DRIVING ASSISTS card + the read-only deadzone row, then the GAME section with REPLAY INTRO.
function M.right(self,paused,locked)
    local R=G.right
    section(self,R.x,530,"DRIVING",R.w)
    view.button(self,R.x,476,R.w,"DRIVING ASSISTS","assists",{h=60,size=24,pad=24,dy=8,marker=false,nudge=false})
    local summary=controls.text_right(self,R.x+R.w-24,484,dmodel.assists_line(state.settings.assists),16,view.muted)
    controls.fit(summary,300)
    view.text(self,R.x+24,456,model.assists_caption(paused,locked),14,self.accent)
    -- The deadzone is built into the engine configuration, so it is shown as information, not as a control.
    view.box(self,R.x+R.w/2,414,R.w,56,{.06,.075,.12,.7})
    view.text(self,R.x+24,424,"CONTROLLER DEADZONE",16,view.muted)
    controls.text_right(self,R.x+R.w-24,424,model.deadzone_text(sys.get_config_number("input.gamepad_deadzone",.2)),20,view.white)
    view.text(self,R.x+24,402,model.DEADZONE_NOTE,14,view.muted)
    section(self,R.x,346,"GAME",R.w)
    local enabled=model.replay_enabled(paused)
    view.button(self,R.x,292,R.w,"REPLAY INTRO","replay_intro",{h=60,size=24,pad=24,dy=8,marker=false,nudge=false,disabled=not enabled})
    view.text(self,R.x+24,272,enabled and "Watch the opening again." or model.REPLAY_NOTE,14,enabled and view.muted or self.accent)
end
return M
