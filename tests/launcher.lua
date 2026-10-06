-- Local bridge is gated by explicit distribution and session identity; no update logic in Lua.
local build=require "game.core.build_info"
local launcher=require "game.core.launcher"
local saved_sys,saved_open=sys,io.open
local saved_diagnostics=package.loaded["game.render.diagnostics"]
local config={['release.distribution']='standalone',['launcher.session_dir']='fixture',
    ['launcher.session_token']=string.rep('a',48)}
sys={get_config_string=function(key,default) return config[key] or default end}
local writes={}
io.open=function(path) return {write=function(_,value) writes[path]=value;return true end,close=function() end} end
package.loaded["game.render.diagnostics"]={initialized=true}
launcher.ui_ready,launcher.profile_ready,launcher.reported=true,true,false
for _,distribution in ipairs({'steam','itch','web'}) do
    config['release.distribution']=distribution
    assert(build.distribution()==distribution and not launcher.available() and not launcher.check())
    launcher.update({current='INTRO'});assert(not launcher.reported and next(writes)==nil)
end
config['release.distribution']='standalone';config['launcher.session_token']='invalid'
assert(not launcher.available())
config['launcher.session_token']=string.rep('a',48)
assert(launcher.available() and launcher.check())
launcher.update({current='TITLE',scene_ready=false});assert(not launcher.reported)
launcher.update({current='TITLE',scene_ready=true});assert(launcher.reported)
assert(writes['fixture/check']==string.rep('a',48))
assert(writes['fixture/ready']==string.rep('a',48)..' '..build.GAME_VERSION..' '..build.SAVE_VERSION)
sys,io.open=saved_sys,saved_open;package.loaded["game.render.diagnostics"]=saved_diagnostics
launcher.ui_ready,launcher.profile_ready,launcher.reported=false,false,false
print('LAUNCHER BRIDGE PASS explicit distribution, session identity and startup readiness; no save writes')
