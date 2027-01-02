-- Explicit verbs and accurate reset scope; reducers and persistence stay with settings/dialogs and the schema.
local bindings=require "game.core.preferences.bindings"
local model=require "game.ui.settings.model"
local M={}
function M.get(kind,o,target)
 o=o or {}
 if kind=="capture" then
  local action=target and bindings.labels[target.action] or "INPUT"
  return {kicker="CONTROLS",title="BIND "..action,body="Press a key or controller button. Escape or controller Start cancels. Menu, pause and quick restart stay reserved.",no="CANCEL",capture=true}
 elseif kind=="swap" then
  return {kicker="CONTROLS",title="SWAP BINDINGS?",body=o.label.." is assigned to "..bindings.labels[o.conflict]..". Swap it with the previous input for "..bindings.labels[o.action].."?",
   no="KEEP BINDINGS",yes="SWAP BINDINGS"}
 elseif kind=="display" then
  return {kicker="GRAPHICS",title="RESTART FOR "..o.mode.."?",body="Your display mode is saved. Restart once to apply it, or choose LATER to keep playing and apply it on the next launch.",
   no="LATER",yes="RESTART GAME",danger=true}
 elseif kind=="renderer" then
  return {kicker="GRAPHICS",title="RESTART WITH "..o.value.."?",body="Your choice is saved. Restart once to apply it, or choose LATER to apply it on the next launch. If the game does not come back, open it again: it returns to AUTO.",
   no="LATER",yes="RESTART GAME",danger=true}
 elseif kind=="bindings" then
  local device=o.kind=="keyboard" and "KEYBOARD" or "CONTROLLER"
  return {kicker="CONTROLS",title="RESET "..device.." BINDINGS?",body="Restore only the driving bindings for this input device. Other settings and your race progress stay unchanged.",
   no="KEEP BINDINGS",yes="RESET BINDINGS",danger=true}
 elseif kind=="new_profile" then
  return {kicker="PROFILE",title="START A NEW PROFILE?",body="Your current save is kept, renamed next to the new one; nothing is deleted. The new profile starts empty. Rename the kept file back to return to it.",
   no="KEEP MY SAVE",yes="START NEW PROFILE",danger=true}
 elseif kind=="category" then
  local label=o.category:upper()
  for _,c in ipairs(model.categories) do if c.id==o.category then label=c.label end end
  return {kicker="SETTINGS",title="RESET "..label.."?",body="Restore this category to its defaults. Fans, records, unlocks and race progress stay unchanged.",
   no="KEEP SETTINGS",yes="RESET "..label,danger=true}
 end
 return {kicker="SETTINGS",title="RESET ALL SETTINGS?",body="Restore preferences, driving bindings and assists to their defaults. Fans, records, unlocks, difficulty and intro history stay unchanged.",
  no="KEEP SETTINGS",yes="RESET SETTINGS",danger=true}
end
return M
