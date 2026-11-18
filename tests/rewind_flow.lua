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
-- Package 12 follow-up: the finish of a Quick Race reaches the library and comes back to the same finish; no other results page does.
do
    local function results(result) state.current="RESULTS";state.rewind_pending=nil;state.rewind_library_return=nil;state.result=result end
    results({mode="solo",race_id="q1"})
    assert(M.command(self,"rewind_library",flow) and state.current=="REWIND_LIBRARY" and state.rewind_library_return=="RESULTS",'a Quick Race finish opens the library')
    assert(M.command(self,"rewind_back",flow) and state.current=="RESULTS" and not state.rewind_library_return,'Back returns to the finish it came from, not to the track select')
    assert(state.result and state.result.race_id=="q1",'the finish result is untouched by the detour')
    results({mode="solo",championship={instance_id="c"}})
    assert(not M.command(self,"rewind_library",flow) and state.current=="RESULTS",'a championship finish does not open the library (no track select to land on)')
    results({mode="coop"})
    assert(not M.command(self,"rewind_library",flow) and state.current=="RESULTS",'a co-op result does not open the library')
    results(nil)
    assert(not M.command(self,"rewind_library",flow) and state.current=="RESULTS",'without a result there is nothing to return to')
    results({mode="solo"});state.rewind_pending=true
    assert(not M.command(self,"rewind_library",flow) and state.current=="RESULTS",'a pending Rewind offer comes first')
    state.rewind_pending=nil;state.result=nil
    -- Playing a saved highlight from the library drops the return target: the replay ends on the track select like it always did.
    state.current="TRACK_SELECT";state.rewind_library_return=nil
    M.command(self,"rewind_library",flow);assert(state.current=="REWIND_LIBRARY" and state.rewind_library_return==nil,'the track select path is unchanged')
    M.command(self,"rewind_back",flow);assert(state.current=="TRACK_SELECT",'Back from the library of the track select is unchanged')
    print('Rewind flow: the Quick Race finish reaches the library and returns; championship, co-op and a pending offer do not')
end

-- Package 14: the playback controls. NEXT HIGHLIGHT and PAUSE belong to the running replay; at any other moment the press is consumed and starts nothing.
do
    local sent={};local paused=0
    local old_post=msg.post
    msg.post=function(url,id,data) sent[#sent+1]=data and data.command or id end
    local pausing={enter=flow.enter,showcase=flow.showcase,pause=function() paused=paused+1;state.current="PAUSE" end}
    reset();M.command(self,"rewind_watch",pausing)
    assert(state.current=="REWIND_PLAY")
    local before=#sent
    assert(M.command(self,"rewind_next",pausing)==true and sent[#sent]=="rewind_next" and #sent==before+1,'NEXT HIGHLIGHT is passed to the presentation')
    assert(state.current=="REWIND_PLAY" and M.pending(),'NEXT leaves the flow where it is: the edit goes on')
    assert(M.command(self,"rewind_pause",pausing)==true and paused==1 and state.current=="PAUSE",'PAUSE opens the replay pause screen')
    state.current="REWIND_PLAY"
    -- not while the offer or the question is on screen: consumed, nothing posted, nothing paused
    state.current="REWIND_OFFER";local n=#sent
    assert(M.command(self,"rewind_next",pausing)==true and M.command(self,"rewind_pause",pausing)==true and #sent==n and paused==1 and state.current=="REWIND_OFFER",'controls do nothing outside the replay')
    state.current="REWIND_SAVE"
    assert(M.command(self,"rewind_next",pausing)==true and #sent==n and state.current=="REWIND_SAVE",'and not on the save question')
    -- the replay ends through NEXT on its last clip: the player marks it done, the flow moves to the question exactly as at the natural end
    state.current="REWIND_PLAY";bridge.current.rewind_player={done=true};M.update(self,flow)
    assert(state.current=="REWIND_SAVE",'the end of the edit asks the save question')
    bridge.current.rewind_player=nil
    M.command(self,"rewind_discard",flow);state.current="RESULTS"
    msg.post=old_post
    print('Rewind flow: NEXT HIGHLIGHT and PAUSE belong to the running replay and to nothing else')
end
