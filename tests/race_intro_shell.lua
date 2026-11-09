-- Regression for a future track without authored camera data: retry/skip must still release the shell.
hash=hash or function(v) return v end
local state=require "game.app.state"
local bridge=require "game.core.session"
local manager=require "game.core.race.manager"
local shell=require "game.main.shell"
local content=require "game.content.catalog"
local input=require "game.core.kart.input"
local names={"msg","sound"};local saved={}
for _,key in ipairs(names) do saved[key]=rawget(_G,key) end
local old_camera=package.loaded['game.main.cameras']
local old_launch,old_settings,old_session=state.launch,state.settings,bridge.current
local posted={}
msg={post=function(url,id,data) posted[#posted+1]={id=id,data=data} end}
sound={pause=function() end}
package.loaded['game.main.cameras']={reset=function() end,publish=function() end}
local ok,err=pcall(function()
    state.launch={track_id=content.tracks[1].id,mode="solo"};state.settings=require("game.app.preferences").defaults()
    local function restart()
        bridge.current={race=manager.new(content.tracks[1].runtime,12)}
    end
    local self={input=input.new(true)};restart()
    shell.message(self,'shell_control',{command='start'},restart)
    assert(bridge.current.race.phase=='countdown' and posted[#posted].id=='race_intro_done','missing data skip releases shell')
    shell.message(self,'shell_control',{command='start'},restart)
    assert(bridge.current.race.countdown==3,'repeat start does not duplicate/advance countdown')
    shell.message(self,'shell_control',{command='retry'},restart)
    assert(bridge.current.race.phase=='countdown' and posted[#posted].id=='race_intro_done','missing data retry releases shell')
    bridge.current.rewind_player={};bridge.current.race.paused=true
    shell.message(self,'shell_control',{command='resume'},restart)
    assert(bridge.current.race.paused,'resuming presentation never resumes the finished simulation')
end)
for _,key in ipairs(names) do _G[key]=saved[key] end
package.loaded['game.main.cameras']=old_camera
state.launch,state.settings,bridge.current=old_launch,old_settings,old_session
assert(ok,err)
print('RACE INTRO SHELL PASS: missing-anchor skip/retry fallback and repeated start')
