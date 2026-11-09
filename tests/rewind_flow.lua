-- Flow contracts: explicit save, once-only viewing, scene exits, and saved playback cannot commit results.
local state={current="RESULTS",revision=0}
local bridge={current={rewind={clips={{kind="jump"}}},race={paused=true}}}
local messages={};msg={post=function(url,id,data) messages[#messages+1]=data.command end}
local saves=0;local discarded=0
package.loaded['game.app.state']=state;package.loaded['game.core.session']=bridge
package.loaded['game.core.rewind.recorder']={finish=function(r) return r.clips end,discard=function(r) r.clips={};discarded=discarded+1 end}
package.loaded['game.core.rewind.storage']={save=function() saves=saves+1;return true end}
local M=require "game.app.rewind_flow"
local self={race_url="race",loader={loaded={proxy="race",kind="race"}}}
local flow={enter=function(_,name) state.current=name end,showcase=function(_,name) state.current=name;M.leaving(self,name) end}
local function reset()
    bridge.current.rewind={clips={{kind="jump"}}};state.current="RESULTS";state.rewind_pending=nil
    M.finish(self,bridge.current,flow.enter)
    assert(state.current=="REWIND_OFFER" and M.pending())
end
reset();assert(saves==0)
M.command(self,"rewind_skip",flow)
assert(state.current=="RESULTS" and #bridge.current.rewind.clips==0 and saves==0 and not M.pending())
reset();M.command(self,"rewind_watch",flow)
assert(state.current=="REWIND_PLAY" and saves==0)
bridge.current.rewind_player={done=true};M.update(self,flow)
assert(state.current=="REWIND_SAVE" and saves==0)
M.command(self,"rewind_library",flow)
assert(state.current=="REWIND_LIBRARY" and M.pending() and saves==0,'managing storage retains the pending set')
M.command(self,"rewind_back",flow)
assert(state.current=="REWIND_SAVE" and M.pending(),'returning from storage never discards or autosaves')
M.command(self,"rewind_discard",flow)
assert(state.current=="RESULTS" and saves==0 and #bridge.current.rewind.clips==0)
reset();M.command(self,"rewind_watch",flow);M.command(self,"rewind_skip",flow)
assert(state.current=="REWIND_SAVE" and saves==0)
M.command(self,"rewind_save",flow)
assert(saves==1 and not M.pending() and #bridge.current.rewind.clips==0)
assert(not M.command(self,"rewind_save",flow) and saves==1,'duplicate Save ignored')
reset();M.command(self,"rewind_watch",flow);state.current="PAUSE";self.rewind_resume=true
M.command(self,"rewind_skip",flow)
assert(state.current=="REWIND_SAVE" and not self.rewind_resume,'ending a paused replay restores delivery and clears resume ownership')
M.command(self,"rewind_discard",flow)
reset();state.pause_ui=true
M.leaving(self,"SETTINGS");M.leaving(self,"HELP")
assert(M.pending() and #bridge.current.rewind.clips==1,"replay settings and controls retain the pending edit")
state.pause_ui=false
reset();M.leaving(self,"RECONNECT");assert(M.pending(),'disconnect retains pending choice')
M.leaving(self,"TRACK_SELECT");assert(not M.pending() and #bridge.current.rewind.clips==0,'scene exit discards')
reset();state.rewind_library_play=true;state.current="REWIND_PLAY";bridge.current.rewind_player={done=true}
M.update(self,flow)
assert(state.current=="TRACK_SELECT" and saves==1 and not state.rewind_library_play,'saved playback returns without committing a result')
print('Rewind flow: Watch, Skip, natural end, explicit Save, Discard, duplicate input, disconnect, scene exit and library return passed')

state.current="RESULTS";bridge.current.rewind.clips={};state.rewind_pending=nil
M.finish(self,bridge.current,flow.enter)
assert(state.current=="RESULTS" and not M.pending(),'empty selections bypass Rewind')
