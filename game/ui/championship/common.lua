local view=require "game.ui.common.view"
local buttons=require "game.ui.common.buttons"
local state=require "game.app.state"
local M={gold={1,.79,.38,1}}
function M.begin(self,kicker,title,subtitle,world_id)
    self.ui_theme=require("game.ui.common.theme").resolve(world_id,nil,self.theme_definitions)
    self.accent=self.ui_theme.accent_text
    view.background(self,.98,self.ui_theme.background,"waveform",true)
    view.header(self,kicker,title,subtitle)
end
function M.button(self,x,y,w,label,command,primary)
    return buttons.build(self,x,y,w,label,command,{h=46,size=21,primary=primary})
end
function M.finish(self)
    if state.error then view.text(self,70,704,state.error,18,{1,.65,.48,1}) end
    view.finish(self,self.device)
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local commands={};for _,b in ipairs(self.buttons) do commands[#commands+1]=b.command end
        print("SHELL_CHAMP_ACTIONS "..table.concat(commands,"|"))
    end
end
function M.action(self,name,action,back)
    if name=="left" or name=="right" then view.focus(self,self.focus+(name=="left" and -1 or 1));return end
    if view.move(self,name) then return end
    if name=="back" then view.send(back)
    elseif name=="confirm" then
        if view.carried(action) then return end      -- the second half of a double tap that brought the player here (career, standings, world cards)
        view.send(view.target(self,action))
    end
end
-- A driver the game no longer knows (a roster change, a save from another build) is shown by his saved id as words: driver ids are the lower-case name
-- with underscores ("tex_rivers" is "Tex Rivers"), so "ella_rune" reads "Ella Rune". Nothing is looked up or invented; a known driver keeps his display name.
local function readable(id)
    return (tostring(id):gsub("_"," "):gsub("(%a)([%w]*)",function(first,rest) return first:upper()..rest end))
end
function M.driver(id)
    local d=require("game.core.racers.definitions").driver(id)
    return d and d.display_name or readable(id)
end
return M
