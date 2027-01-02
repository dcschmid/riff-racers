-- Pure presentation rules; defaults and validation live in the preference schema.
local schema=require "game.core.preferences.schema"
local bindings=require "game.core.preferences.bindings"
local M={VISIBLE=7}
M.categories={
 {id="audio",label="AUDIO",sub="Sound and music",icon="speaker"},
 {id="controls",label="CONTROLS",sub="Controller and keyboard",icon="gamepad"},
 {id="graphics",label="GRAPHICS",sub="Visual quality",icon="monitor"},
 {id="gameplay",label="GAMEPLAY",sub="Race, camera and drivers",icon="wheel"},
 {id="accessibility",label="ACCESSIBILITY",sub="HUD, motion and clarity",icon="accessibility"},
 {id="credits",label="CREDITS",sub="People and attributions",icon="list"},
}
M.tabs={"GENERAL","CONTROLLER","KEYBOARD"}
M.presets={audio={
 {label="QUIET",values={master=.35,music=.65,sfx=.65,ambience=.45,ui=.65}},
 {label="BALANCED",values={master=.8,music=.8,sfx=.9,ambience=.7,ui=.8}},
 {label="LOUD",values={master=1,music=1,sfx=1,ambience=1,ui=1}}}}
function M.rows(category,tab,available,paused,locked)
 local out={}
 if category~="controls" or tab==1 then
  for _,d in ipairs(schema.definitions) do if d.category==category and not d.hidden and available(d) then out[#out+1]=d end end
 else
  local kind=tab==2 and "gamepad" or "keyboard"
  for _,id in ipairs(kind=="keyboard" and bindings.actions or bindings.pad_actions) do
   out[#out+1]={id="binding:"..kind..":"..id,type="binding",label=bindings.labels[id],sub="Select to change binding",kind=kind,action=id,
    description="Choose a new physical input. A conflict requires an explicit swap. Menu navigation, pause and quick restart keep their fixed bindings."}
  end
  out[#out+1]={id="reset_bindings:"..kind,type="button",label="RESET BINDINGS",sub="Restore this input device",description="Restores the original driving bindings for this input device."}
 end
 if category=="gameplay" then
  table.insert(out,1,{id="assists",type="button",label="DRIVING ASSISTS",sub=locked and "Tour keeps its own assists" or paused and "Applies from your next race" or "Recovery and track guidance",
   description="Open Driving Assists to change auto recovery and track guidance. An active race keeps its starting assists."})
  out[#out+1]={id="replay_intro",type="button",label="REPLAY INTRO",sub=paused and "Available after this race" or "Watch the opening again",disabled=paused,description="Replays the opening sequence and returns here. Available outside a race."}
 elseif category=="credits" then
  out[#out+1]={id="settings_credits",type="button",label="VIEW CREDITS",sub="People, tools and licences",disabled=paused,description="Read the project credits and registered third-party asset notices. Available outside a race."}
  if require("game.core.launcher").available() then out[#out+1]={id="check_updates",type="button",label="CHECK FOR UPDATES",sub="Open the update launcher",description="Opens the installed launcher. Close the game before installing an update."} end
 end
 return out
end
-- The values a selector offers on this machine. BORDERLESS only exists next to the window manager's real fullscreen (Linux/X11).
function M.values(d)
 if d.id=="graphics.display_mode" then
  local ok,display=pcall(require,"game.core.preferences.display")
  local wm=ok and type(display)=="table" and display.wm_listed and select(2,pcall(display.wm_listed))
  local list={}
  for _,v in ipairs(d.values) do if v~="BORDERLESS" or wm==true then list[#list+1]=v end end
  return list
 end
 if d.renderer then return require("game.core.preferences.renderer").values() end
 return d.values
end
function M.adjust(d,value,dir)
 if d.type=="toggle" then return not value end
 if d.type=="slider" then
  local grid=(value-d.min)/d.step
  local n=dir>0 and math.floor(grid+1e-7)+1 or math.ceil(grid-1e-7)-1
  return math.floor(math.max(d.min,math.min(d.max,d.min+n*d.step))*10000+.5)/10000
 end
 if d.values then
  local list=M.values(d)
  -- A stored value that is not offered here (BORDERLESS on a machine without a fullscreen-capable window manager) steps from the first entry.
  local at=1
  for i,v in ipairs(list) do if v==value then at=i;break end end
  return list[(at-1+dir)%#list+1]
 end
 return value
end
function M.preset(profile,category)
 if category=="graphics" then return require("game.render.quality").preset(profile) end
 for _,p in ipairs(M.presets[category] or {}) do
  local match=true;for key,v in pairs(p.values) do if schema.get(profile,category.."."..key)~=v then match=false end end
  if match then return p.label end
 end
 return "CUSTOM"
end
function M.apply_preset(profile,category,index)
 for key,v in pairs(M.presets[category][index].values) do schema.set(profile,category.."."..key,v) end
end
function M.value(profile,d)
 if d.type=="binding" then return bindings.caption(profile.preferences.controls.bindings,d.kind,d.action) end
 if d.type=="button" then return "OPEN  >" end
 local v=schema.get(profile,d.id)
 if d.type=="toggle" then return v and "ON" or "OFF" end
 if d.type=="slider" then return string.format("%d%%",math.floor(v*100+.5)) end
 if d.id=="graphics.frame_limit" then return schema.get(profile,"graphics.vsync") and "DISPLAY" or v.." FPS" end
 if d.id=="graphics.render_scale" then return v==0 and "PRESET" or v.."%" end
 if d.id=="accessibility.hud_scale" then return v.."%" end
 return tostring(v)
end
function M.window(first,index,count)
 if index<first then first=index elseif index>=first+M.VISIBLE then first=index-M.VISIBLE+1 end
 return math.max(1,math.min(first,math.max(1,count-M.VISIBLE+1)))
end
-- Presentation timing, separate from schema defaults and actual preference application.
function M.effect(d,paused,locked)
 if d.disabled then return "AVAILABLE AFTER THIS RACE" end
 -- The opening cinematic is chosen when a race starts (app/race_options.lua), never in the middle of one.
 if d.id=="gameplay.race_intro" then return "APPLIES FROM YOUR NEXT RACE" end
 if d.type=="binding" then return "APPLIES WHEN ASSIGNED" end
 if d.id=="assists" then return paused and (locked and "AFTER THIS TOUR" or "APPLIES FROM YOUR NEXT RACE") or "CHOOSE IN RACE SETUP" end
 if d.id=="graphics.display_mode" then return paused and "APPLIES ON NEXT LAUNCH" or "WINDOWED RESTARTS ONCE" end
 if d.renderer then return paused and "APPLIES ON NEXT LAUNCH" or "NOW "..require("game.core.preferences.renderer").running_label().." / RESTARTS" end
 if d.id=="settings_credits" then return "OPENS CREDITS" end
 if d.id=="check_updates" then return "OPENS UPDATE LAUNCHER" end
 if d.id=="replay_intro" then return "PLAYS THE INTRO" end
 if d.id:match("^reset_bindings:") then return "ASKS BEFORE RESETTING" end
 return "APPLIES NOW"
end
-- Prefer a usable mapped controller; an unmapped HID must not conceal a connected pad.
function M.controller(pads)
 local chosen,unmapped
 unmapped=0
 for _,p in pairs(pads) do if p.connected then
  if p.unknown then unmapped=unmapped+1 end
  if not chosen or (chosen.unknown and not p.unknown) or
   ((not chosen.unknown)==(not p.unknown) and p.index<chosen.index) then chosen=p end
 end end
 return chosen,unmapped
end
return M
