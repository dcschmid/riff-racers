-- F1 debug overlay: project title, the checkpoint/surface/velocity/section line and the keyboard control reminder.
-- Only visible while session.debug is on (docs/handoff.md: preserve debug availability).
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
local HELP="WASD  DRIVE      SPACE  DRIFT      Q  AMPLIFY      ENTER  PAUSE      R  RESTART      BACKSPACE  RECOVER      F1  DEBUG"
-- Parented to the top-left group, below the rival rows (cluster extent ends at -172).
function M.build(scene,g)
    local w={last={}}
    w.title=ui.text(scene,g,0,-196,{scale=.7})
    w.line=ui.text(scene,g,0,-218,{scale=.7})
    w.help=ui.text(scene,g,0,-240,{scale=.72})
    ui.put(w.title,string.upper(sys.get_config_string("project.title","")))
    ui.put(w.help,HELP)
    for _,item in ipairs({w.title,w.line,w.help}) do ui.tint(item,tokens.white);ui.show(item,false) end
    return w
end
function M.apply(w,v)
    local d=v.debug
    ui.show(w.title,d.on);ui.show(w.line,d.on);ui.show(w.help,d.on)
    if d.on and w.last.line~=d.line then w.last.line=d.line;ui.put(w.line,d.line) end
end
return M
