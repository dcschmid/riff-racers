#!/usr/bin/env python3
"""Photo finish and podium ceremony probe (UI sprint 2, package 13).

    finish_call_probe.py <engine> <WxH> <case> <tag>

The finish screen is the real RESULTS screen with the real 3D podium. The fixtures `racing.show_review=quick|results` (game/app/show_review_probe.lua) classify a
synthetic race through the production rules; `racing.show_gap=<ms>` / `racing.show_gap2=<ms>` set the margin of 1st to 2nd and of 2nd to 3rd (default 1.7 s apart),
`racing.show_pos=<n>` the player's place, `racing.show_calm=1` switches REDUCED MOTION and REDUCED STAGE FLASHES on. Every case is one engine with a throwaway
profile. The limits of a close finish are not the probe's: the expected words are written from the two Riff Rewind limits (0.05 s photo, 0.4 s close).

Cases:
  plain         an ordinary finish (1.7 s apart): no call on the card, no stage flash
  photo-win     31 ms for the win: PHOTO FINISH / WIN BY 0.031 S, ONE stage flash when the winner appears (scene time), the plate on screen
  photo-lose    the same race with the player second: the call is the race's, not the player's
  close-win     240 ms: RACE TO THE LINE / WIN BY 0.240 S (a close finish, not a photo finish)
  edge-photo | edge-close   49 ms / 51 ms: either side of the photo limit (the limit itself is strict, tested to 1 microsecond in tests/championship_finish.lua)
  photo-second  20 ms for second place: PHOTO FINISH / 2ND PLACE BY 0.020 S, the flash when the second place appears
  champ-photo   the same call on the championship finish
  calm          REDUCED MOTION + REDUCED STAGE FLASHES: the plate is there, there is no flash
  skip-early    Esc in the first frames: no flash, no reaction after it, the plate and every control are live at once
  skip-mid      Esc right after the flash (inside the reveal): no podium reaction starts afterwards, no error
  late-esc      Esc after the reveal has ended (first reaction running): the screen does not change, the gestures still to come end (SHOW_HUSH), no error
  repeat        PERFORMANCE and back four times (championship): a page change keeps the 3D show alive, nothing replays
  replay        SAVED HIGHLIGHTS and back three times (Quick Race): every return rebuilds the show; it holds its final performance at once, no second flash / reaction / reveal, no leftovers
  pad           a virtual pad: A skips the reveal, no flash afterwards
  finale-mash | finale-enter   the championship finale: five Esc / Enter taps in a burst from the first frame skip the show once and leave nothing
  finale-deliberate   Esc skips, an Esc after a pause continues (the guard does not swallow a deliberate press)
  finale-glint | finale-glint-calm | finale-glint-skip   the trophy glint: one, at scene 7.4 s; none in calm mode or after a skip
  finale-plates       the wide shot (scene time frozen at 5.5 s): the three name plates, a picture
  rival-third | rival-winner   the player (2nd) has a rival on the podium (fixture racing.show_rival): the podium reactions of the pair are aimed at each other

Output: CHECK lines (PASS/FAIL), RESULT lines (raw facts), <evidence>/<tag>__<size>__<case>.json and screenshots <evidence>/<tag>__<size>__<case>__<name>.png.
RIFF_FINISH_EVIDENCE sets the directory (default build/evidence/finish-call), RIFF_FINISH_STRICT=0 records every case and never fails (for measuring a build before
the change). Run inside xvfb-run (build/scratch/bin/xvfb-run): the probe injects keys, it must never run on the desktop.
"""
import hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
os.environ.setdefault("RIFF_FINISH_EVIDENCE",str(ROOT/"build/evidence/finish-call"))
OUT=Path(os.environ["RIFF_FINISH_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)
STRICT=os.environ.get("RIFF_FINISH_STRICT","1")!="0"
import menu_probe
from menu_probe import Run,key

W,H=(int(v) for v in SIZE.split("x"))
SCALE=min(W/1280,H/720)
BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back","Tab":"menu_tab"}
RESULT={"tag":TAG,"size":SIZE,"case":CASE};CHECKS=[]
run=None;pad=None
# The two limits of Riff Rewind (game/core/rewind/config.lua), read from the file so that the probe never carries its own.
REWIND=(ROOT/"game/core/rewind/config.lua").read_text()
PHOTO=float(re.search(r"photo_seconds=([\d.]+)",REWIND).group(1));CLOSE=float(re.search(r"close_finish_seconds=([\d.]+)",REWIND).group(1))
ENTER={3:.9,2:1.5,1:2.2}           # game/ui/presentation/podium.lua RACE_ENTER
# case -> (fixture mode, player place, gap ms, gap2 ms, calm, expected call "TITLE/DETAIL" or None, place of the flash or None)
PHOTO_T,CLOSE_T="PHOTO_FINISH","RACE_TO_THE_LINE"
SPEC={
 "plain":       ("quick",1,None,None,False,None,None),
 "photo-win":   ("quick",1,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",1),
 "photo-lose":  ("quick",2,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",1),
 "close-win":   ("quick",1,240,None,False,CLOSE_T+"/WIN_BY_0.240_S",1),
 "edge-photo":  ("quick",1,int(round(PHOTO*1000))-1,None,False,PHOTO_T+"/WIN_BY_0.049_S",1),
 "edge-close":  ("quick",1,int(round(PHOTO*1000))+1,None,False,CLOSE_T+"/WIN_BY_0.051_S",1),
 "photo-second":("quick",3,None,20,False,PHOTO_T+"/2ND_PLACE_BY_0.020_S",2),
 "champ-photo": ("results",1,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",1),
 "calm":        ("quick",1,31,None,True,PHOTO_T+"/WIN_BY_0.031_S",None),
 "skip-early":  ("quick",1,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",None),
 "skip-mid":    ("quick",1,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",None),
 "late-esc":    ("quick",1,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",None),
 "repeat":      ("results",1,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",1),
 "replay":      ("quick",1,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",1),
 "pad":         ("quick",1,31,None,False,PHOTO_T+"/WIN_BY_0.031_S",None),
 "finale-mash":     ("ceremony",1,None,None,False,None,None),
 "finale-enter":    ("ceremony",1,None,None,False,None,None),
 "finale-deliberate":("ceremony",1,None,None,False,None,None),
 "finale-plates":   ("ceremony",1,None,None,False,None,None),
 "finale-glint":    ("ceremony",1,None,None,False,None,None),
 "finale-glint-calm":("ceremony",1,None,None,True,None,None),
 "finale-glint-skip":("ceremony",1,None,None,False,None,None),
 "rival-third": ("quick",2,None,None,False,None,None),      # the player is second; racing.show_rival=<third> below
 "rival-winner":("quick",2,None,None,False,None,None),      # the player is second; racing.show_rival=<winner> below
}
RIVAL={"rival-third":"tex_rivers","rival-winner":"daniel_stormforge"}      # the quick fixture's field is the roster: 1st daniel_stormforge, 2nd the player (mika_blaze), 3rd tex_rivers

def path(label): return OUT/("%s__%s__%s__%s.png"%(TAG,SIZE,CASE,label))
def fact(key_,value):
    RESULT[key_]=value;print("RESULT %s=%s"%(key_,json.dumps(value)),flush=True)
def check(case_id,description,ok,detail=""):
    status="N/A" if ok is None else "PASS" if ok else "FAIL"
    CHECKS.append({"id":case_id,"description":description,"status":status,"detail":detail})
    print("CHECK %-5s %-4s %s %s"%(status,case_id,description,("["+json.dumps(detail)+"]") if detail!="" else ""),flush=True)
def text(): return run.log.read_text()
def tail(start): return run.log.read_text()[start:]
def mark(): return run.log.stat().st_size
_LAST=[None]
def shot(label,wait=.5,tries=3):
    """Screenshot of the nested display, repeated while it is byte-identical to this run's previous capture (that display often returns the old frame)."""
    for attempt in range(tries):
        time.sleep(wait if attempt==0 else .6)
        subprocess.run(["import","-window","root","-define","png:compression-level=1",str(path(label))],check=True,timeout=30)
        digest=hashlib.md5(path(label).read_bytes()).hexdigest()
        if digest!=_LAST[0]:break
    else:fact("stale_"+label,True)
    _LAST[0]=digest;return digest

# --- input ---------------------------------------------------------------------------------------------------------------------------------
def wait_marker(marker,start,timeout=8.0):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if marker in tail(start):return time.monotonic()
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.003)
def press(label,settle=.3):
    binding=BINDING[label];start=mark();key(label,1)
    try:
        if wait_marker("[%s]"%binding,start,5) is None:raise RuntimeError("no engine acknowledgement of "+label)
    finally:key(label,0)
    if run.process.poll() is None:wait_marker("SHELL_RELEASE",start,5)
    time.sleep(settle)
class Pad:
    def __init__(self):
        from virtual_gamepad import Gamepad
        self.pad=Gamepad()
    def press(self,kind,code,value,binding,settle=.3):
        start=mark();self.pad.event(kind,code,value)
        try:
            if wait_marker("[%s]"%binding,start,8) is None:raise RuntimeError("controller input missing: "+binding)
        finally:self.pad.event(kind,code,0)
        wait_marker("SHELL_RELEASE",start,8);time.sleep(settle)
    def a(self):self.press(1,304,1,"pad_confirm")
    def close(self):self.pad.close()

# --- reading the engine --------------------------------------------------------------------------------------------------------------------
def actions(start=0):
    found=re.findall(r"SHELL_RESULT_ACTIONS ([^\r\n]+)",tail(start))
    return found[-1].split("|") if found else []
def focus_index(start=0):
    found=re.findall(r"SHELL_FOCUS RESULTS (\d+)",tail(start))
    return int(found[-1]) if found else None
def facts(start=0):
    found=re.findall(r"SHELL_FINISH_FACTS ([^\r\n]+)",tail(start))
    return dict(re.findall(r"(\w+)=(\S*)",found[-1])) if found else None
def loads(start=0): return len(re.findall(r"SHELL_STATE RACE_LOADING",tail(start)))
def states(start=0): return re.findall(r"SHELL_STATE (\w+)",tail(start))
def errors_clean(): return "ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text()
def flashes(start=0): return [(int(p),k,float(t)) for p,k,t in re.findall(r"SHOW_FLASH place=(\d+) kind=(\w+) t=([\d.]+)",tail(start))]
def performs(start=0): return [(int(p),i,sk=="true",float(t)) for p,i,sk,t in re.findall(r"SHOW_PERFORM place=(\d+) id=(\w+) skipped=(\w+) t=([\d.]+)",tail(start))]
def reactions(start=0): return [(float(a),float(t)) for a,t in re.findall(r"SHOW_REACTION .* at=([\d.]+) t=([\d.]+) played=",tail(start))]
def partners(start=0): return re.findall(r"SHOW_REACTION (\d+) (\w+) (\w+) -> .* partner=(\w+)",tail(start))

def boot(case=None):
    global run
    mode,place,gap,gap2,calm,_,_=SPEC[case or CASE]
    profile="show-review-finish-%d"%os.getpid()
    extra=["--config=racing.show_review="+mode,"--config=racing.show_write=1","--config=racing.menu_window="+SIZE]
    if mode=="quick":extra.append("--config=racing.show_pos=%d"%place)
    if gap is not None:extra.append("--config=racing.show_gap=%d"%gap)
    if gap2 is not None:extra.append("--config=racing.show_gap2=%d"%gap2)
    if calm:extra.append("--config=racing.show_calm=1")
    if (case or CASE) in RIVAL:extra.append("--config=racing.show_rival="+RIVAL[case or CASE])
    run=Run("finish-call-%s-%s"%(CASE,SIZE),profile,extra);menu_probe.run=run
    run.wait("SHOW_REVIEW_FIXTURE",60);run.wait("SHELL_FINISH",60)
    return mark()
def reveal_over(timeout=40):
    run.wait("SHELL_REVEAL ready",timeout);time.sleep(.5)

# --- the plate on the screen ---------------------------------------------------------------------------------------------------------------
def plate_pixels(label):
    """Gold or cyan accent pixels in the plate's rectangle (canvas x 480..880, y 595..661) of a screenshot; the plate's title and rule are the only large flat accent there."""
    from PIL import Image
    image=Image.open(path(label)).convert("RGB")
    x0,x1=int(W/2+(480-640)*SCALE),int(W/2+(880-640)*SCALE);y0,y1=int(H/2+(360-661)*SCALE),int(H/2+(360-595)*SCALE)
    count=0
    for x in range(x0,x1):
        for y in range(y0,y1):
            r,g,b=image.getpixel((x,y))
            if (r>215 and 160<g<225 and b<130) or (r<80 and g>200 and b>225):count+=1
    return count

def expected_call(case=None): return SPEC[case or CASE][5]
def finish_case():
    mode,place,gap,gap2,calm,call,flash_place=SPEC[CASE]
    start=boot()
    flash_seen=None
    reveal_over()
    f=facts();fact("facts",f)
    got=(f or {}).get("call","absent")
    check("C-01","the card facts name the call of the race: %s"%(call or "none"),got==(call or "none"),{"expected":call or "none","got":got})
    flashes_=flashes(start);fact("flashes",flashes_)
    if flash_place is None and not calm:pass
    if CASE in ("plain",):
        check("C-02","an ordinary finish has no stage flash",flashes_==[],flashes_)
    elif calm:
        check("C-02","REDUCED MOTION / REDUCED STAGE FLASHES: no stage flash, the plate is still there",flashes_==[] and (f or {}).get("call")==call,flashes_)
    elif flash_place:
        ok=len(flashes_)==1 and flashes_[0][0]==flash_place and ENTER[flash_place]<=flashes_[0][2]<=ENTER[flash_place]+.35
        check("C-02","exactly one stage flash, when the better of the two appears (scene %.1f s)"%ENTER[flash_place],ok,flashes_)
    shot("final",1.0)
    n=plate_pixels("final");fact("plate_pixels",n)
    if call:check("C-03","the plate is on screen after the reveal (%d accent pixels in its rectangle)"%n,n>600,n)
    else:check("C-03","an ordinary finish shows no plate (%d accent pixels in its rectangle)"%n,n<300,n)
    acts=actions();fact("actions",acts)
    check("C-04","the finish keeps its exits (the plate adds no control)",bool(acts) and acts[0]=="retry" if mode=="quick" else bool(acts) and acts[0]=="champ_next",acts)
    check("C-05","no script error",errors_clean())

def skip_early_case():
    start=boot()
    press("Escape",.2)
    reveal_over(20)
    time.sleep(6)           # the whole timeline would have played by now
    check("K-01","an early Esc: no stage flash, no podium reaction afterwards",flashes(start)==[] and reactions(start)==[],{"flashes":flashes(start),"reactions":reactions(start)})
    f=facts();check("K-02","the call is on the card, the plate shows at once",(f or {}).get("call")==expected_call(),f and f.get("call"))
    shot("final",1.0);n=plate_pixels("final");check("K-03","the plate is fully drawn (%d accent pixels)"%n,n>600,n)
    check("K-04","no script error, and nothing was started",errors_clean() and loads(start)==0,states(start))
    p=performs(start);fact("performs",p)
    check("K-09","every occupant holds its final performance at once (no entry clip after the skip)",len(p)>=3 and all(x[2] for x in p),p)

def skip_mid_case():
    """Esc inside the reveal (3.4 s of scene time), after the flash: the beats of the runners-up start at 3.3 s at the earliest, so none may start after the skip."""
    start=boot()
    wait_marker("SHOW_FLASH",start,60)
    press("Escape",.2)
    time.sleep(8)
    check("K-05","Esc right after the flash: no podium reaction starts afterwards",reactions(start)==[],reactions(start))
    check("K-06","the flash happened once, before the skip",len(flashes(start))==1,flashes(start))
    shot("final",1.0);n=plate_pixels("final");check("K-07","the plate is on screen after the skip (%d accent pixels)"%n,n>600,n)
    check("K-08","no script error, nothing started",errors_clean() and loads(start)==0,states(start))
    p=performs(start);fact("performs",p)

def late_esc_case():
    """Esc after the reveal has ended (the first reaction has started): the screen is live, Esc does what the plain page does (no state change, no load), and it ends the
    gestures of the podium that are still to come (state.podium_hush): the one playing settles, no further beat starts. Enter / A keep their button meaning (not tested here)."""
    start=boot()
    wait_marker("SHOW_REACTION",start,60)
    before=len(reactions(start));m=mark();press("Escape",.3)
    check("L-01","Esc after the reveal changes nothing on the screen: no state change, no load",loads(m)==0 and [s for s in states(m) if s!="RESULTS"]==[],states(m))
    hush=re.findall(r"SHOW_HUSH settled=(\d+) next_beat=(\d+) of (\d+)",tail(m));fact("hush",hush)
    time.sleep(10)
    n_after=len(reactions(start));fact("reactions",[before,n_after])
    check("L-05","Esc ends the show's gestures: one SHOW_HUSH, and no reaction starts after it (the follow-up beats are planned for up to about 10 s)",len(hush)==1 and n_after==before,{"hush":hush,"before":before,"after":n_after})
    shot("final",1.0);n=plate_pixels("final");check("L-03","the plate and the controls are unchanged (%d accent pixels)"%n,n>600,n)
    check("L-04","no script error",errors_clean())

def focus_to(command):
    """Move the focus to `command` with the arrow keys the page offers (Left, then Right); True when it is focused."""
    for direction in ("Left","Right"):
        for _ in range(8):
            acts=actions()
            if command not in acts:return False
            if focus_index()==acts.index(command)+1:return True
            press(direction,.2)
    acts=actions();return command in acts and focus_index()==acts.index(command)+1
def repeat_case():
    """PERFORMANCE and back, four times (the result page toggles with results_next): every return rebuilds the 3D show and the finish."""
    start=boot();reveal_over()
    base_flashes=len(flashes(start));base_reactions=len(reactions(start));fact("first_visit",{"flashes":base_flashes,"reactions":base_reactions})
    rounds=[]
    for round_ in range(1,5):
        m=mark()
        ok_out=focus_to("results_next");press("Return",1.2)
        out=states(m);acts=actions(m)
        m2=mark()
        ok_back=focus_to("results_next");press("Return",1.5)
        back=states(m2)
        rounds.append({"round":round_,"focus_out":ok_out,"focus_back":ok_back,"states_out":out,"states_back":back})
    fact("rounds",rounds)
    time.sleep(3)
    check("R-01","every round reaches PERFORMANCE and returns to the finish, and starts no race",all(r["focus_out"] and r["focus_back"] and r["states_back"][-1:]==["RESULTS"] for r in rounds) and loads(start)==0,rounds)
    resets=len(re.findall(r"SHOW_RESET",text()));fact("scene_resets",resets)
    shot("final",1.0)
    # The first visit may flash once (the reveal) and react; every return is a replay: no further flash.
    check("R-02","a returned finish replays no flash",len(flashes(start))==base_flashes or len(flashes(start))<=1,{"flashes":flashes(start)})
    p=performs(start);fact("performs",p)
    returned=[x for x in p if x[3]<0.3 or x[2]]
    check("R-04","a rebuilt show holds the final performance at once: after the first visit every occupant starts skipped",all(x[2] for x in p[3:]) and len(p)>=3,p)
    n=plate_pixels("final");check("R-05","the plate is on screen after the last return (%d accent pixels)"%n,n>600,n)
    check("R-03","no script error",errors_clean())

def replay_case():
    """The finish is left and entered again (SAVED HIGHLIGHTS and back, three times): this rebuilds the 3D show each time. A re-entered finish is a replay: every occupant holds its
    final performance at once, no second flash, no second reaction, no second reveal, and the stage leaves nothing behind."""
    start=boot();reveal_over()
    first={"flashes":len(flashes(start)),"performs":len(performs(start))}
    fact("first_visit",first)
    rounds=[]
    for round_ in range(1,4):
        acts=actions();target=acts.index("rewind_library")+1
        focus=focus_index() or 1
        for label in ("Up","Up","Up","Left","Left","Left"):
            if focus==target:break
            press(label,.2);now=focus_index()
            if now is not None:focus=now
        m=mark();press("Return");time.sleep(1.5);seen=states(m)
        m2=mark();press("Escape");time.sleep(2.5);back=states(m2)
        ready="SHELL_REVEAL ready" in tail(m2)
        rounds.append({"round":round_,"focused":focus==target,"out":seen[:1],"back":back[:1],"ready":ready,"shows":len(re.findall(r"SHOW_PODIUM 1 ",tail(m2))),"loads":loads(m)})
    fact("rounds",rounds)
    p=performs(start);fact("performs",p);fact("resets",re.findall(r"SHOW_RESET [^\r\n]+",text()))
    check("Y-01","every round opens the library and returns to the same finish, and starts no race",all(r["focused"] and r["out"]==["REWIND_LIBRARY"] and r["back"]==["RESULTS"] and r["loads"]==0 for r in rounds),rounds)
    check("Y-02","every return rebuilds the show once and shows the finish ready at once (no second reveal)",all(r["shows"]==1 and r["ready"] for r in rounds),rounds)
    again=p[3:]
    check("Y-03","a re-entered show holds the final performance at once (every occupant of a rebuilt show starts skipped)",len(again)==9 and all(x[2] for x in again),again)
    check("Y-04","no second flash and no second reaction after the first visit",len(flashes(start))==first["flashes"] and len(reactions(start))<=4,{"flashes":flashes(start),"reactions":reactions(start)})
    live=[int(v) for v in re.findall(r"SHOW_RESET RESULTS mode=podium karts_live=(\d+)",text())]
    check("Y-05","the stage leaves no kart or actor behind (karts_live of every rebuild is 0)",bool(live) and all(v==0 for v in live),live)
    shot("final",1.0);n=plate_pixels("final");check("Y-06","the plate is on screen after the last return (%d accent pixels)"%n,n>600,n)
    check("Y-07","no script error",errors_clean())

def finale_boot(extra=()):
    """The championship finale (fixture racing.show_review=ceremony: the player is the champion of a synthetic five-race series)."""
    global run
    profile="show-review-finale-%d"%os.getpid()
    args=["--config=racing.show_review=ceremony","--config=racing.show_write=1","--config=racing.menu_window="+SIZE,*extra]
    run=Run("finish-call-%s-%s"%(CASE,SIZE),profile,args);menu_probe.run=run
    run.wait("SHOW_REVIEW_FIXTURE",60);run.wait("SHOW_FINALE",60)
    return mark()
def tap_burst(label,count,hold=.06,gap=.06):
    for _ in range(count):
        key(label,1);time.sleep(hold);key(label,0);time.sleep(gap)
def finale_mash_case():
    """Esc five times in 0.6 s from the first frame: the first press skips the show, the rest are the same intention. Nothing may leave the finale (CELEBRATE & CONTINUE marks
    the ceremony seen and goes to the hub), and the final state must be on screen. Enter does the same through finale-enter."""
    start=finale_boot()
    label="Return" if CASE=="finale-enter" else "Escape"
    tap_burst(label,5);time.sleep(3)
    seen=states(start);fact("states",seen);skips=text().count("SHOW_CEREMONY_SKIP");fact("skips",skips)
    check("F-01","five %s taps in a burst skip the show once and leave nothing (no hub, no continue)"%label,skips==1 and "CHAMPIONSHIP_SETUP" not in seen and "CAREER" not in seen,{"states":seen,"skips":skips})
    shot("final",1.0)
    check("F-02","no script error",errors_clean())
def finale_deliberate_case():
    """A press after a pause is deliberate: Esc skips, then, after 1.5 s, one Esc continues (the guard must not swallow it)."""
    start=finale_boot()
    press("Escape",1.5);m=mark();press("Escape",2.0)
    seen=states(m);fact("states",seen)
    check("F-03","an Esc after a pause continues (CELEBRATE & CONTINUE)",seen[:1]==["CHAMPIONSHIP_SETUP"],seen)
    check("F-02","no script error",errors_clean())
def finale_plates_case():
    """The wide shot of the finale (scene time frozen at 5.5 s): the three name plates, for a picture; the numbers are in tests/championship_finish.lua."""
    start=finale_boot(["--config=racing.show_hold=5.5"])
    run.wait("SHOW_T 5.0",60);time.sleep(2.5)
    shot("wide",1.0)
    check("F-04","no script error",errors_clean())

def glints(start=0): return [float(t) for t in re.findall(r"SHOW_GLINT t=([\d.]+)",tail(start))]
def finale_glint_case():
    """The trophy glint of the finale (podium.GLINT, scene time 7.4 s): once, calm mode and an early skip have none."""
    calm=SPEC[CASE][4]
    start=finale_boot(["--config=racing.show_calm=1"] if calm else [])
    if CASE=="finale-glint-skip":
        press("Escape",.3);time.sleep(12)
        check("G-03","a skipped finale has no glint",glints(start)==[],glints(start))
    elif calm:
        run.wait("SHOW_T 9.0",90);time.sleep(.5)
        check("G-02","REDUCED MOTION / REDUCED STAGE FLASHES: no glint",glints(start)==[],glints(start))
    else:
        wait_marker("SHOW_GLINT",start,90);time.sleep(5)
        g=glints(start);fact("glints",g)
        check("G-01","exactly one glint, when the cup is up (scene %.1f s)"%7.4,len(g)==1 and 7.4<=g[0]<=7.8,g)
    check("G-04","no script error",errors_clean())

def rival_case():
    start=boot();reveal_over();time.sleep(2)
    rival=RIVAL[CASE];seen=partners(start);fact("beats",seen)
    wait_deadline=time.monotonic()+40
    while time.monotonic()<wait_deadline and len(partners(start))<2 and run.process.poll() is None:time.sleep(.5)
    seen=partners(start);fact("beats",seen)
    check("V-01","the podium plays reactions for the runners-up",len(seen)>=1,seen)
    # the player is mika_blaze (second); the rival stands on the podium, so the beats of the pair are aimed at each other
    pair={"mika_blaze":rival,rival:"mika_blaze"}
    aimed=[b for b in seen if b[1] in pair]
    check("V-02","the beats of the two who quarrelled are aimed at each other",bool(aimed) and all(b[3]==pair[b[1]] for b in aimed),seen)
    if CASE=="rival-third":
        check("V-03","the third place gestures at the player, not at the winner",all(b[3]=="mika_blaze" for b in seen if b[1]=="tex_rivers"),seen)
    check("V-04","no script error",errors_clean())
    shot("final",.5)

def pad_case():
    global pad
    pad=Pad()
    start=boot()
    pad.a();time.sleep(.4)
    reveal_over(20);time.sleep(4)
    check("P-01","A skips the reveal: no flash, no reaction afterwards, nothing started",flashes(start)==[] and reactions(start)==[] and loads(start)==0,{"flashes":flashes(start),"reactions":reactions(start)})
    check("P-02","no script error",errors_clean())

CASES={"plain":finish_case,"photo-win":finish_case,"photo-lose":finish_case,"close-win":finish_case,"edge-photo":finish_case,"edge-close":finish_case,"photo-second":finish_case,
       "champ-photo":finish_case,"calm":finish_case,"skip-early":skip_early_case,"skip-mid":skip_mid_case,"late-esc":late_esc_case,"repeat":repeat_case,"replay":replay_case,"pad":pad_case,"rival-third":rival_case,"finale-mash":finale_mash_case,"finale-enter":finale_mash_case,"finale-deliberate":finale_deliberate_case,"finale-plates":finale_plates_case,"finale-glint":finale_glint_case,"finale-glint-calm":finale_glint_case,"finale-glint-skip":finale_glint_case,"rival-winner":rival_case}
try:
    CASES[CASE]()
except Exception as error:
    check("X-00","the case ran to its end",False,str(error)[:600])
finally:
    if pad:pad.close()
    if run:run.close()
    for line in (run.log.read_text().splitlines() if run else []):
        if "SHELL_SAVE_PATH " in line:
            save=Path(line.split("SHELL_SAVE_PATH ",1)[1]);save.unlink(missing_ok=True);Path(str(save)+".backup").unlink(missing_ok=True)
RESULT["checks"]=CHECKS
(OUT/("%s__%s__%s.json"%(TAG,SIZE,CASE))).write_text(json.dumps(RESULT,indent=1,ensure_ascii=False))
failed=[c for c in CHECKS if c["status"]=="FAIL"]
print("FINISH CALL %s %s %s: %d checks, %d failed"%(TAG,SIZE,CASE,len(CHECKS),len(failed)))
sys.exit(1 if failed and STRICT else 0)
