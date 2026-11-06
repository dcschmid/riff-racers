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
    w.weather_a=ui.text(scene,g,0,-262,{scale=.7})
    w.weather_b=ui.text(scene,g,0,-284,{scale=.7})
    w.weather_c=ui.text(scene,g,0,-306,{scale=.7})
    w.weather_d=ui.text(scene,g,0,-328,{scale=.7})
    w.weather_e=ui.text(scene,g,0,-350,{scale=.7})
    w.weather_f=ui.text(scene,g,0,-372,{scale=.7})
    ui.put(w.title,string.upper(sys.get_config_string("project.title","")))
    ui.put(w.help,HELP)
    for _,item in ipairs({w.title,w.line,w.help,w.weather_a,w.weather_b,w.weather_c,w.weather_d,w.weather_e,w.weather_f}) do ui.tint(item,tokens.white);ui.show(item,false) end
    return w
end
function M.apply(w,v)
    local d=v.debug
    ui.show(w.title,d.on);ui.show(w.line,d.on);ui.show(w.help,d.on);ui.show(w.weather_a,d.on);ui.show(w.weather_b,d.on);ui.show(w.weather_c,d.on);ui.show(w.weather_d,d.on);ui.show(w.weather_e,d.on);ui.show(w.weather_f,d.on)
    if d.on and w.last.line~=d.line then w.last.line=d.line;ui.put(w.line,d.line) end
    if d.on and w.last.weather_a~=d.weather_a then w.last.weather_a=d.weather_a;ui.put(w.weather_a,d.weather_a) end
    if d.on and w.last.weather_b~=d.weather_b then w.last.weather_b=d.weather_b;ui.put(w.weather_b,d.weather_b) end
    if d.on and w.last.weather_c~=d.weather_c then w.last.weather_c=d.weather_c;ui.put(w.weather_c,d.weather_c) end
    if d.on and w.last.weather_d~=d.weather_d then w.last.weather_d=d.weather_d;ui.put(w.weather_d,d.weather_d) end
    if d.on and w.last.weather_e~=d.weather_e then w.last.weather_e=d.weather_e;ui.put(w.weather_e,d.weather_e) end
    if d.on and w.last.weather_f~=d.weather_f then w.last.weather_f=d.weather_f;ui.put(w.weather_f,d.weather_f) end
end
return M
