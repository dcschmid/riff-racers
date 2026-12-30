-- Riff Rewind screens (UI sprint 2, package 14): the list of highlights, the time estimate, the entry guard, the progress strip, the library grid and the
-- sources of the screens (what each key and the pointer do).
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,e) return math.abs(a-b)<=(e or 1e-9) end
hash=hash or function(v) return v end
local C=require "game.core.rewind.config"
local model=require "game.ui.rewind.model"
local function clip(kind,driver,other,lap,from,to)
    local frames={};for i=0,math.floor((to-from)*20) do frames[#frames+1]={t=from+i/20} end
    return {kind=kind,driver=driver,other=other,lap=lap,frames=frames,time=(from+to)/2,score=70}
end
local session={track={laps=3},entries={{display_name="Mika Blaze",driver="mika_blaze"},{display_name="Daniel Stormforge"},{display_name="Tex Rivers"}},
    rewind={clips={clip("pass",1,2,1,10,17),clip("photo",2,1,3,100,107),clip("jump",3,nil,9,30,37)}}}
-- rows: only what the recorder kept, labels from the existing configuration, names upper case, lap clamped to the race, seconds from the real frames
local rows=model.rows(session)
check(#rows==3,"one row per kept highlight")
check(rows[1].label==C.labels.pass and rows[2].label==C.labels.photo and rows[3].label==C.labels.jump,"labels are the Riff Rewind labels, none invented")
check(rows[1].who=="MIKA BLAZE / DANIEL STORMFORGE" and rows[3].who=="TEX RIVERS","who: the racer, and the second racer of a duel")
check(rows[3].lap==3 and rows[2].lap==3 and rows[1].lap==1,"lap is clamped to the laps of the race")
check(near(rows[1].seconds,7,.06) and rows[1].n==1 and rows[3].n==3,"seconds come from the recorded frames, numbers follow the edit's order")
check(#model.rows(nil)==0 and #model.rows({rewind={clips={}}})==0 and #model.rows({})==0,"no session, no recorder or no highlight: an empty list, never an error")
check(model.rows({track={laps=2},entries={},rewind={clips={{kind="nonsense",driver=4,frames={{t=0},{t=1}}}}}})[1].label=="NONSENSE","an unknown kind is shown as itself, upper case")
check(model.rows({track={laps=2},entries={},rewind={clips={{kind="pass",driver=4,frames={{t=0},{t=1}}}}}})[1].who=="RACER 4","a missing entry has a name")
check(model.seconds({frames={{t=1}}})==0 and model.seconds(nil)==0 and model.seconds({})==0,"a clip without two frames has no length")
-- total and estimate: the estimate is the recorded seconds plus the title card plus what slow motion adds (jump and photo slow down, pass does not)
local total=model.total(rows)
check(near(total,21,.2),"the total of the edit is the sum of its clips")
local estimate=model.estimate(rows)
check(near(estimate,total+model.INTRO+2*model.SLOW_EXTRA,.2),"estimate = recorded seconds + title card + the slow-motion extra for each of the two slowed clips ("..estimate..")")
check(model.estimate({})==0,"an empty edit takes no time")
-- the estimate against the numbers measured in the engine: five clips of 6.95 s without slow motion took 35.83 s
local five={};for i=1,5 do five[i]={seconds=6.95,slow=false} end
check(near(model.estimate(five),35.9,.1),"five plain clips: 35.9 s estimated, 35.83 s measured in the engine (docs/riff-rewind-verification.md)")
local measured={{seconds=6.7,slow=true},{seconds=6.7,slow=true},{seconds=6.7,slow=false},{seconds=6.7,slow=false},{seconds=6.7,slow=false}}
check(near(model.estimate(measured),1.15+33.5+1.5,.05),"the slow-motion extra is calibrated on the measured play of the package-14 baseline: 33.5 recorded seconds, two slowed clips, 36.1 s on the clock")
check(model.short(6.95)=="7 S" and model.short(.2)=="1 S" and model.about(35.9)=="ABOUT 36 SECONDS" and model.about(.4)=="ABOUT 1 SECOND","seconds are shown whole")
check(model.count(1)=="1 HIGHLIGHT" and model.count(5)=="5 HIGHLIGHTS","singular and plural")
-- the entry guard: the first half second and a continuing mash are swallowed, a press after a pause is an answer
local carry={}
check(model.swallow(carry,10,10.1)==true,"a press 0.1 s after the screen opened is swallowed")
check(model.swallow(carry,10,10.45)==true,"so is the next press of the hammering, 0.35 s later")
check(model.swallow(carry,10,10.8)==true,"and the one after it: the window follows the last swallowed press")
check(model.swallow(carry,10,11.4)==false,"a press 0.6 s after the last swallowed one is deliberate")
carry={}
check(model.swallow(carry,10,10.6)==false,"after the first half second a single press is an answer")
check(model.swallow({},nil,10.6)==false and model.swallow({},10,nil)==false,"without a clock reading nothing is swallowed")
check(model.swallow({},10,9.9)==false,"a clock that went backwards swallows nothing")
-- a mash at 0.12 s intervals that starts at the entry never answers
local mash={};local answered
for i=0,12 do if not model.swallow(mash,5,5+i*.12) then answered=i end end
check(answered==nil,"thirteen presses 0.12 s apart: none answers")
-- progress: clip index, count and how far into the clip
local player={index=2,clips={1,2,3},clip=clip("pass",1,nil,1,10,20),time=15}
local p=model.progress(player)
check(p and p.index==2 and p.count==3 and near(p.fraction,.5,.01),"progress: second of three, half way")
player.time=99;check(model.progress(player).fraction==1,"progress never passes 1")
player.time=0;check(model.progress(player).fraction==0,"progress never goes below 0")
check(model.progress({index=0,clip=player.clip,clips={}})==nil and model.progress(nil)==nil and model.progress({index=1,clips={}})==nil,"no clip yet: no progress")
-- the dim layers: the title card fades over 0.35 s from 0.85 s, the cuts dip to black from 1.15 s; REDUCED MOTION keeps the card whole, then hard cuts
do
    local function dims(intro,fade,reduced) local c,k=model.dims({intro=intro,fade=fade},reduced);return c,k end
    local c,k=dims(.5,1,false);check(c==1 and k==0,"title card whole, no cut fade while the edit has not started")
    c,k=dims(1.0,1,false);check(near(c,1-.15/.35,1e-9) and k==0,"the card is fading at 1.0 s")
    c,k=dims(1.3,1,false);check(c==0 and near(k,.9),"after the card the cut fade follows the player's fade")
    c,k=dims(2,0,false);check(c==0 and k==0,"no fade in the middle of a clip")
    c,k=dims(1.0,1,true);check(c==1 and k==0,"REDUCED MOTION: the card is whole until it leaves")
    c,k=dims(1.2,1,true);check(c==0 and k==0,"REDUCED MOTION: the card leaves at once and the cut stays hard")
    c,k=dims(5,1,true);check(c==0 and k==0,"REDUCED MOTION: no cut fade at any time")
end
-- segments: equal pieces with a gap, inside the strip
local segments=model.segments(5,60,1160,6)
check(#segments==5 and near(segments[1].x,60) and near(segments[5].x+segments[5].w,1220,1e-6),"five segments span the strip exactly")
check(near(segments[2].x-(segments[1].x+segments[1].w),6),"with the gap between them")
check(#model.segments(0,60,1160,6)==0 and #model.segments(1,60,1160,6)==1,"zero and one highlight")
-- the screen sources: what each key does is written in one place
local function read(file) local f=assert(io.open(file,"rb"));local text=f:read("*a");f:close();return text end
local screen=read("game/ui/rewind/screen.lua")
check(screen:find('"rewind_next"',1,true) and screen:find('"rewind_pause"',1,true) and screen:find('"rewind_skip"',1,true),"the playback bar has NEXT, PAUSE and END")
check(screen:find('name=="hover"',1,true),"the screens follow the pointer")
check(screen:find("model.swallow",1,true),"the decision screens use the entry guard")
check(model.WORDS.skip_note:find("DISCARDS",1,true) and model.WORDS.save_note:find("NOTHING IS SAVED",1,true) and screen:find("W.skip_note",1,true),"the offer says what Skip does and that nothing is saved")
check(not screen:find('"rewind_save"',1,true) or screen:find('"SAVE HIGHLIGHTS","rewind_save"',1,true),"Save is a button of the question and nothing else sends it")
local router=read("game/app/input_router.lua")
check(router:find('id==hash("drift")',1,true) and router:find("flow.pause(self)",1,true),"Space pauses the replay")
local flow=read("game/app/rewind_flow.lua")
check(flow:find('"rewind_next"',1,true) and flow:find('"rewind_pause"',1,true),"the flow knows both controls")
-- the library grid, with the screen's own move function and a stand-in for the gui
do
    local focus_calls={}
    package.loaded["game.ui.common.view"]={focus=function(self,i) self.focus=i;focus_calls[#focus_calls+1]=i end,accent={1,1,1},white={1,1,1},muted={1,1,1}}
    package.loaded["game.app.state"]={current="REWIND_LIBRARY"};package.loaded["game.core.session"]={}
    local ok,screen_module=pcall(require,"game.ui.rewind.screen")
    check(ok,"the screen loads: "..tostring(screen_module))
    local function view_of(rows,at) local b={};for i=1,rows*2+1 do b[i]={command="b"..i} end;return {buttons=b,focus=at} end
    local v=view_of(3,1)   -- load1 del1 load2 del2 load3 del3 back
    screen_module.grid_move(v,"right");check(v.focus==2,"right: from the set to its DELETE")
    screen_module.grid_move(v,"down");check(v.focus==4,"down keeps the column: DELETE of the second set")
    screen_module.grid_move(v,"left");check(v.focus==3,"left: back to the set")
    screen_module.grid_move(v,"down");screen_module.grid_move(v,"down");check(v.focus==7,"down from the last set: BACK")
    screen_module.grid_move(v,"down");check(v.focus==1,"down from BACK wraps to the first set")
    screen_module.grid_move(v,"up");check(v.focus==7,"up from the first set: BACK")
    screen_module.grid_move(v,"up");check(v.focus==5,"up from BACK: the last set")
    v=view_of(1,2);screen_module.grid_move(v,"up");check(v.focus==3,"one set: up from DELETE goes to BACK")
    v=view_of(0,1);check(screen_module.grid_move(v,"down")==false,"no saved set: only BACK, nothing to move")
    check(screen_module.grid_move(view_of(2,1),"confirm")==false,"other keys are not a grid move")
end
-- NEXT HIGHLIGHT is the player's own advance (game/main/rewind.lua next calls it): clip by clip, the last one ends the edit, nothing else moves
do
    local playback=require "game.core.rewind.playback"
    local s={world={},track={laps=3},entries={},profiles={},mode="solo",clock={time=0},weather={},puddles={},karts={{},{}},participants={}}
    local clips={clip("pass",1,nil,1,10,13),clip("jump",2,nil,2,20,23),clip("finish",1,nil,3,30,33)}
    local p=playback.new(s,clips)
    check(p and p.index==0 and not p.done,"a player starts before its first clip")
    check(playback.advance(p)==true and p.index==1 and p.clip==clips[1] and near(p.time,10),"advance shows the first clip")
    check(playback.advance(p)==true and p.index==2 and p.clip==clips[2] and near(p.time,20) and p.cut==true and not p.done,"NEXT: the second clip, a cut for the camera")
    check(playback.advance(p)==true and p.index==3 and p.clip==clips[3] and not p.done,"NEXT: the last clip")
    check(playback.advance(p)==false and p.done==true,"NEXT on the last clip ends the edit (the flow asks the save question)")
    check(#clips==3 and #p.clips==3,"the clips themselves are untouched: a presentation cursor moved, nothing was recorded or removed")
end
print("REWIND UI "..count)
