#!/usr/bin/env python3
"""Riff Rewind: offer, highlight list, playback controls, save decision, library (UI sprint 2, package 14).

    rewind_access_probe.py <engine> <WxH> <case> <tag>

Every case is one real engine with a throwaway profile and a REAL one-lap race of the full field (expert lap bot, `racing.rewind_probe=1`). To reach the
offer in about a hundred seconds instead of a three-lap race, `racing.rewind_fixture="9:pass:2;21:close:3;33:shortcut;45:jump;57:drift"` labels five real
recorded moments (game/main/rewind_probe.lua): the snapshots, the ring buffer, the edit and the playback are the production ones; only the label of the
moment is injected. The case `empty` uses `racing.rewind_fixture=none` (the recorder is closed from the start: a quiet race with no highlight, the empty list).
Input comes from the engine's own devices: keyboard keys (XTest), the pointer (XTest) and a virtual gamepad (uinput). Nothing is written to the profile
of the player: a profile name makes the saved sets private to this run and the probe deletes them.

Cases:
  empty         no fixture: the finish goes straight to the results, no offer, nothing pending
  offer         the offer screen: what it shows, a picture, Esc discards, nothing is left over
  mash-enter    Enter hammered from the first frame of the finish: what the mash does to the offer
  mash-esc      Esc hammered from the first frame of the finish
  play-enter    Enter during playback
  play-click    a click on the picture during playback
  play-space    Space during playback (the keyboard has no pause key)
  play-escesc   Esc, Esc: ends the replay, then answers the save question unseen
  play-shot     a picture of the playback screen
  natural       watch to the natural end, the save page, Discard (default): nothing is written
  keys          the whole keyboard path of the new controls (see the checks)
  pad           the whole gamepad path
  mouse         the whole pointer path
  saved-play    a saved set played from the library: NEXT, pause, END (the track select), no result, the set stays
  pause         the replay pause screen: SETTINGS and back, RESUME, END HIGHLIGHTS from it
  library-empty the library with nothing saved, from the track select (no race)
  followup      a second race with the same screens (nothing left over, same list)
  library       early end, save, the library: grid focus, delete with an arming press, the empty list, back to the results

Output: CHECK lines (PASS/FAIL), RESULT lines (raw facts), <evidence>/<tag>__<size>__<case>.json and pictures. RIFF_REWIND_EVIDENCE sets the directory,
RIFF_REWIND_STRICT=0 records every case and never fails (for measuring a build before the change). Run inside xvfb-run: the probe injects keys.
"""
import hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
os.environ.setdefault("RIFF_REWIND_EVIDENCE",str(ROOT/"build/evidence/rewind-access"))
OUT=Path(os.environ["RIFF_REWIND_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)
STRICT=os.environ.get("RIFF_REWIND_STRICT","1")!="0"
import ctypes
import menu_probe
from menu_probe import Run,key

W,H=(int(v) for v in SIZE.split("x"))
SCALE=min(W/1280,H/720)
BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back","Tab":"menu_tab","space":"drift"}
FIXTURE="9:pass:2;21:close:3;33:shortcut;45:jump;57:drift"
RESULT={"tag":TAG,"size":SIZE,"case":CASE};CHECKS=[]
run=None;pad=None
PROFILE="rewind-access-%d"%os.getpid()
# The labels and scores of the moments, read from the configuration of Riff Rewind (the probe carries no list of its own).
CONFIG=(ROOT/"game/core/rewind/config.lua").read_text()
LABELS=dict(re.findall(r'([a-z_]+)="([A-Z\- ]+)"',CONFIG[CONFIG.index("labels="):]))
SCORES={k:int(v) for k,v in re.findall(r'([a-z_]+)=(\d+)',CONFIG[CONFIG.index("scores="):CONFIG.index("labels=")])}
SAVES=Path.home()/".local/share/riff-racers"

def path(label): return OUT/("%s__%s__%s__%s.png"%(TAG,SIZE,CASE,label))
def fact(name,value):
    RESULT[name]=value;print("RESULT %s=%s"%(name,json.dumps(value)),flush=True)
def check(case_id,description,ok,detail=""):
    status="N/A" if ok is None else "PASS" if ok else "FAIL"
    CHECKS.append({"id":case_id,"description":description,"status":status,"detail":detail})
    print("CHECK %-5s %-4s %s %s"%(status,case_id,description,("["+json.dumps(detail)+"]") if detail!="" else ""),flush=True)
def text(): return run.log.read_text()
def tail(start): return run.log.read_text()[start:]
def mark(): return run.log.stat().st_size
_LAST=[None]
def shot(label,wait=.5,tries=3):
    for attempt in range(tries):
        time.sleep(wait if attempt==0 else .6)
        subprocess.run(["import","-window","root","-define","png:compression-level=1",str(path(label))],check=True,timeout=30)
        digest=hashlib.md5(path(label).read_bytes()).hexdigest()
        if digest!=_LAST[0]:break
    else:fact("stale_"+label,True)
    _LAST[0]=digest;return digest

# --- reading the engine --------------------------------------------------------------------------------------------------------------------
def states(start=0): return re.findall(r"SHELL_STATE (\w+)",tail(start))
def trace(start=0):
    found=re.findall(r"SHELL_REWIND_STATE ([^\r\n]+)",tail(start))
    return dict(re.findall(r"(\w+)=(\S*)",found[-1])) if found else None
def sends(start=0): return re.findall(r"SHELL_SEND (\w+)",tail(start))
def focus_index(screen,start=0):
    found=re.findall(r"SHELL_FOCUS %s (\d+)"%screen,tail(start))
    return int(found[-1]) if found else None
def view_facts(name,start=0):
    found=re.findall(r"SHELL_REWIND_VIEW %s ([^\r\n]+)"%name,tail(start))
    return dict(re.findall(r"(\w+)=([^|]*)",found[-1])) if found else None
def nodes(screen,start=0):
    found=re.findall(r"SHELL_NODES %s (\d+)"%screen,tail(start))
    return int(found[-1]) if found else None
def errors_clean(): return "ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text()
def saved_files(): return sorted(p.name for p in SAVES.glob(PROFILE+"-rewind-v1-*.json"))
def wait_marker(marker,start,timeout=8.0):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if marker in tail(start):return time.monotonic()
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.003)
def wait_state(name,start,timeout=30):
    return wait_marker("SHELL_STATE "+name,start,timeout)

# --- input ---------------------------------------------------------------------------------------------------------------------------------
def press(label,settle=.3):
    binding=BINDING[label];start=mark();key(label,1)
    try:
        if wait_marker("[%s]"%binding,start,5) is None:raise RuntimeError("no engine acknowledgement of "+label)
    finally:key(label,0)
    if run.process.poll() is None:wait_marker("SHELL_RELEASE",start,5)
    time.sleep(settle)
def mash(label,count,gap):
    """Keys pressed in a burst with no waiting for the engine, like a hand hammering one key."""
    for _ in range(count):
        key(label,1);time.sleep(.03);key(label,0);time.sleep(gap)
def pointer_xy(x,y): return int(W/2+(x-640)*SCALE),int(H/2+(360-y)*SCALE)
def click(x,y,settle=.3):
    px,py=pointer_xy(x,y)
    menu_probe.xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    menu_probe.xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    menu_probe.xt.XTestFakeMotionEvent(menu_probe.display,-1,px,py,0);menu_probe.x.XFlush(menu_probe.display);time.sleep(.12)
    start=mark();menu_probe.xt.XTestFakeButtonEvent(menu_probe.display,1,1,0);menu_probe.x.XFlush(menu_probe.display)
    try:wait_marker("[click]",start,5)
    finally:menu_probe.xt.XTestFakeButtonEvent(menu_probe.display,1,0,0);menu_probe.x.XFlush(menu_probe.display)
    wait_marker("SHELL_RELEASE",start,5);time.sleep(settle)
def hover(x,y,settle=.25):
    px,py=pointer_xy(x,y)
    menu_probe.xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    menu_probe.xt.XTestFakeMotionEvent(menu_probe.display,-1,px,py,0);menu_probe.x.XFlush(menu_probe.display);time.sleep(settle)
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
    def a(self,settle=.3):self.press(1,304,1,"pad_confirm",settle)
    def b(self,settle=.3):self.press(1,305,1,"pad_back",settle)
    def start(self,settle=.3):self.press(1,315,1,"pad_start",settle)
    def left(self,settle=.3):self.press(3,16,-1,"menu_left",settle)
    def right(self,settle=.3):self.press(3,16,1,"menu_right",settle)
    def down(self,settle=.3):self.press(3,17,1,"menu_down",settle)
    def close(self):self.pad.close()

# --- the race ------------------------------------------------------------------------------------------------------------------------------
def boot(extra=()):
    global run
    fixture=["--config=racing.rewind_fixture="+("none" if CASE=="empty" else FIXTURE)]
    run=Run("rewind-access-%s-%s"%(CASE,SIZE),PROFILE,["--config=racing.menu_window="+SIZE,"--config=racing.boot_mode=track_select","--config=racing.rewind_probe=1",
        "--config=racing.lap_probe=expert","--config=racing.lap_probe_laps=1","--config=racing.difficulty=warm_up","--config=racing.unlock_all=1","--config=racing.race_seed=731",
        "--config=racing.track=iron_chorus","--config=racing.layout_audit=1",*fixture,*extra])
    menu_probe.run=run
def start_race():
    run.wait("SHELL_STATE TRACK_SELECT");press("Return");run.wait("SHELL_VIEW TRACK_SELECT track");press("Return");run.wait("SHELL_STATE DIFFICULTY");press("Down");press("Return")
    run.wait("SHELL_STATE RACE_LOADING");run.wait("SHELL_STATE RACE",120)
def to_offer(start=0,timeout=300):
    """Waits until the race is classified (the results are final once every racer is home or 20 s after the last one) and the offer, if any, has come up."""
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if "SHELL_RESULTS_FINAL" in tail(start):break
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.2)
    time.sleep(1.2)
def watch_started():
    run.wait("REWIND_NATIVE playing",40);time.sleep(.4)
def current(start=0):
    s=states(start);return s[-1] if s else None

# --- cases ---------------------------------------------------------------------------------------------------------------------------------
NEW=os.environ.get("RIFF_REWIND_NEW","1")=="1"        # 0: the build before package 14 (no list, no playback controls): the cases measure what it does and still run
def audit(screen,start=0):
    found=re.findall(r"LAYOUT_AUDIT %s [^\r\n]*"%screen,tail(start))
    return dict(re.findall(r"(\w+)=(\S+)",found[-1])) if found else None
def nexts(start=0): return [(int(a),int(b),d=="true") for a,b,d in re.findall(r"REWIND_NATIVE next from=(\d+) to=(\d+) done=(\w+)",tail(start))]
def armed(start=0):
    found=re.findall(r"SHELL_REWIND_ARM (\S+)",tail(start));return found[-1] if found else None
def files(): return saved_files()
def wait_audit(screen,start,timeout=6.0):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        a=audit(screen,start)
        if a and "spill" in a:return a                      # the whole line (the log is read while the engine writes it)
        time.sleep(.2)
# How many highlights this race offers. Five moments are labelled, but the real events of the race compete with them (the lap bot drives several real shortcuts, and the edit shows at most
# two moments of one kind and 36 s in all), so the number follows from the race: at least three, at most six, and the same everywhere on the screens.
KEPT=0
def kept(t): return t is not None and KEPT>0 and t.get("clips")==str(KEPT)
def offer_checks(m):
    global KEPT
    t=trace(m);v=view_facts("REWIND_OFFER",m);a=audit("REWIND_OFFER",m)
    fact("trace",t);fact("view",v);fact("audit",a);fact("nodes",nodes("REWIND_OFFER",m))
    check("O-01","the real fixture race reaches the offer",current(m)=="REWIND_OFFER",states(m))
    KEPT=int((t or {}).get("clips","0"))
    check("O-02","the offer holds three to six highlights, pending, nothing saved",t is not None and t.get("pending")=="true" and 3<=KEPT<=6 and files()==[],t)
    if NEW:
        labels=(v or {}).get("labels","").split(",")
        by_label={}
        for kind,text_ in LABELS.items():by_label.setdefault(text_,[]).append(kind)
        known=all(l in by_label for l in labels)
        check("O-04","the offer lists exactly the highlights the recorder kept: one row each, every one a label of Riff Rewind (config.lua), none invented",len(labels)==KEPT and known,labels)
        scores=[max(SCORES.get(k,0) for k in by_label.get(l,[])) for l in labels]
        check("O-05","in the order the edit plays them: it builds toward the strongest moment (scores never fall)",scores==sorted(scores),{"labels":labels,"scores":scores})
        est=float((v or {}).get("estimate","0"));tot=float((v or {}).get("total","0"))
        check("O-06","the estimate is the recorded seconds plus the title card (1.15 s) and the slow motion of the clips that have one",tot+1.15-.1<=est<=tot+1.15+2*1.3+.1,{"total":tot,"estimate":est})
        a=wait_audit("REWIND_OFFER",m)
        fact("audit",a)
        check("O-07","the layout audit finds no clipped, overlapping or edge-crossing text on the offer",a is not None and a.get("clipped")=="0" and a.get("overlaps")=="0" and a.get("edge")=="0",a)
        check("O-08","focus starts on WATCH HIGHLIGHTS",(focus_index("REWIND_OFFER",m) or 1)==1,focus_index("REWIND_OFFER",m))

def play_enter(via):
    """The offer to the replay with `via` (a callable), after the entry guard has passed."""
    via();wait_state("REWIND_PLAY",0,20)
def case_keys():
    boot();start_race();m=mark();to_offer(m);offer_checks(m)
    shot("offer",.3)
    # a Confirm hammered into the offer: Enter twice 0.15 s apart. The offer has been up for over a second: the first starts the replay, the second is the rest of the
    # same tap and must not skip the first clip it has not seen (the playback's own entry guard)
    mp=mark();press("Return",.15);press("Return",.05)
    wait_state("REWIND_PLAY",mp,20);watch_started()
    check("K-01","Enter starts the replay; the second half of the double tap does not skip the first highlight",nexts(mp)==[] and current(mp)=="REWIND_PLAY",{"nexts":nexts(mp),"states":states(mp)})
    shot("play",.3);fact("play_view",view_facts("REWIND_PLAY",mp));fact("play_nodes",nodes("REWIND_PLAY",mp))
    a=wait_audit("REWIND_PLAY",mp);fact("play_audit",a)
    if NEW:check("K-02","the layout audit finds no clipped, overlapping or edge-crossing text on the playback bars",a is not None and a.get("clipped")=="0" and a.get("overlaps")=="0" and a.get("edge")=="0",a)
    mq=mark();press("Return",.6)
    n=nexts(mq);fact("next_1",n)
    # the replay may already have gone on by itself while the probe waited for the layout audit (a slow window): what matters is that one press moved exactly one clip on
    check("K-03","Enter on the playback bar is NEXT HIGHLIGHT: exactly the next clip, the replay goes on",len(n)==1 and n[0][1]==n[0][0]+1 and n[0][2]==False and current(mq) in (None,"REWIND_PLAY"),{"nexts":n,"states":states(mq)})
    mf=mark();press("Right",.3);press("Right",.3);f1=focus_index("REWIND_PLAY",mf);press("Left",.3);f2=focus_index("REWIND_PLAY",mf)
    check("K-04","Left / Right move the focus along NEXT - PAUSE - END",f1 is not None and f2 is not None and f1>1 and f2<f1,{"after_right":f1,"after_left":f2})
    while (focus_index("REWIND_PLAY",mf) or 1)>1:press("Left",.2);mf=mf
    mp2=mark();press("space",1.0);s1=states(mp2)
    check("K-05","Space pauses the replay (the keyboard had no pause key)",s1[:1]==["PAUSE"],s1)
    shot("pause",.3)
    mp3=mark();press("space",1.2);s2=states(mp3)
    check("K-06","Space again resumes the replay, on the same highlight",s2[:1]==["REWIND_PLAY"] and trace(mp3) is not None and trace(mp3).get("player")=="true",s2)
    # NEXT to the end: the last NEXT ends the edit and asks the save question
    me=mark();taken=0
    for _ in range(6):
        if "REWIND_SAVE" in states(me):break
        press("Return",.75);taken+=1
    wait_state("REWIND_SAVE",me,10)
    all_next=nexts(mp)
    fact("all_next",all_next)
    steps_ok=all(b==a+1 for a,b,_ in all_next) and all(all_next[i][1]==all_next[i+1][0] for i in range(len(all_next)-1))
    check("K-07","NEXT clip by clip to the last highlight: the last NEXT ends the edit (from the last clip, done), the save question follows",current(me)=="REWIND_SAVE" and steps_ok and all_next[-1]==(KEPT,KEPT+1,True),all_next)
    time.sleep(1.0);shot("save",.3);fact("save_view",view_facts("REWIND_SAVE",me))
    sa=wait_audit("REWIND_SAVE",me);fact("save_audit",sa)
    if NEW:check("K-08","the layout audit finds no clipped, overlapping or edge-crossing text on the save question",sa is not None and sa.get("clipped")=="0" and sa.get("overlaps")=="0" and sa.get("edge")=="0",sa)
    check("K-09","nothing is written before the player decides",files()==[],files())
    # a deliberate Esc, long after the question appeared, discards it
    time.sleep(.5);press("Escape",.8)
    t=trace(me);fact("after",t)
    check("K-11","a deliberate Esc discards: results, nothing pending, nothing kept, no file",current(me)=="RESULTS" and t.get("pending")=="false" and t.get("clips") in ("0","-1") and files()==[],{"state":current(me),"trace":t})
def case_pad():
    global pad
    pad=Pad();boot();start_race();m=mark();to_offer(m);offer_checks(m)
    mp=mark();pad.a(.15);pad.a(.05)
    wait_state("REWIND_PLAY",mp,20);watch_started()
    check("PD-01","A starts the replay; the second half of the double tap does not skip the first highlight",nexts(mp)==[] and current(mp)=="REWIND_PLAY",{"nexts":nexts(mp)})
    mq=mark();pad.a(.6);n=nexts(mq)
    check("PD-02","A is NEXT HIGHLIGHT",n==[(1,2,False)],n)
    mf=mark();pad.right(.3);f1=focus_index("REWIND_PLAY",mf);pad.left(.3);f2=focus_index("REWIND_PLAY",mf)
    check("PD-03","D-pad left / right move the focus along the playback bar",f1 is not None and f2 is not None and f1>1 and f2<f1,{"right":f1,"left":f2})
    mp2=mark();pad.start(1.0);s1=states(mp2)
    check("PD-04","Start pauses the replay",s1[:1]==["PAUSE"],s1)
    mp3=mark();pad.start(1.2);s2=states(mp3)
    check("PD-05","Start resumes it",s2[:1]==["REWIND_PLAY"],s2)
    me=mark()
    if NEW:pad.b(.12);pad.b(.45)
    else:pad.b(1.0)
    check("PD-06","B ends the edit and the B hammered right after it does not answer the save question (nothing discarded, nothing saved)",current(me)=="REWIND_SAVE" and files()==[] or not NEW,{"state":current(me),"files":files()})
    shot("save",.6)
    time.sleep(.6);pad.b(.8)
    t=trace(me)
    check("PD-08","a deliberate B discards: results, nothing kept, no file",current(me)=="RESULTS" and t.get("pending")=="false" and files()==[],{"state":current(me),"trace":t})
    pad.close();pad=None
def case_mouse():
    boot();start_race();m=mark();to_offer(m);offer_checks(m)
    mf=mark();hover(325,255);f=focus_index("REWIND_OFFER",mf)
    check("MS-01","the pointer over SKIP focuses it (hover), without choosing",f==2 and current(m)=="REWIND_OFFER",{"focus":f})
    hover(325,330);mp=mark();click(325,330,.5)
    wait_state("REWIND_PLAY",mp,20);watch_started()
    mc=mark();click(640,380,.6)
    check("MS-02","a click on the picture itself does nothing (it used to end the whole edit)",current(mc) in (None,"REWIND_PLAY") and nexts(mc)==[],{"states":states(mc),"nexts":nexts(mc)})
    mq=mark();click(175,41,.6);n=nexts(mq)
    check("MS-03","a click on NEXT HIGHLIGHT shows the next one",n==[(1,2,False)],n)
    mh=mark();hover(365,41);f=focus_index("REWIND_PLAY",mh)
    check("MS-04","the pointer over PAUSE focuses it",f==2,f)
    mp2=mark();click(365,41,1.0);s1=states(mp2)
    check("MS-05","a click on PAUSE opens the replay pause screen",s1[:1]==["PAUSE"],s1)
    shot("pause",.3)
    mp3=mark();click(290,488,1.4);s2=states(mp3)
    check("MS-06","RESUME there returns to the replay",s2[:1]==["REWIND_PLAY"],s2)
    me=mark();click(555,41,1.0)
    check("MS-07","a click on END HIGHLIGHTS ends the edit: the save question",current(me)=="REWIND_SAVE" and files()==[],{"state":current(me)})
    time.sleep(.7);shot("save",.2)
    mg=mark();hover(325,255);f=focus_index("REWIND_SAVE",mg)
    check("MS-08","the pointer over SAVE HIGHLIGHTS focuses it",f==2,f)
    ms=mark();click(325,255,1.0)
    t=trace(ms)
    check("MS-09","a click on SAVE HIGHLIGHTS saves exactly one set and leaves for the results",current(ms)=="RESULTS" and len(files())==1 and t.get("pending")=="false",{"state":current(ms),"files":files(),"trace":t})
def case_library():
    boot();start_race();m=mark();to_offer(m);offer_checks(m)
    press("Return",.3);wait_state("REWIND_PLAY",m,20);watch_started()
    me=mark()
    if NEW:press("Escape",.12);press("Escape",.5)
    else:press("Escape",1.0)
    check("L-01","Esc during the replay ends the edit early and the Esc hammered right after it does not answer the question: the save question stays (every highlight is still kept)",current(me)=="REWIND_SAVE" or not NEW,states(me))
    time.sleep(.5)
    press("Down",.3)
    check("L-02","the question's default is DISCARD, the focus moves to SAVE HIGHLIGHTS",focus_index("REWIND_SAVE",me)==2,focus_index("REWIND_SAVE",me))
    press("Return",1.2)
    check("L-03","Save: one file, results",current(me)=="RESULTS" and len(files())==1,{"state":current(me),"files":files()})
    wait_marker("SHELL_REVEAL ready",m,60);time.sleep(.6)
    acts=re.findall(r"SHELL_RESULT_ACTIONS ([^\r\n]+)",tail(m));acts=acts[-1].split("|") if acts else []
    fact("result_actions",acts)
    if "rewind_library" in acts:
        target=acts.index("rewind_library")+1
        for label in ("Up","Up","Up","Left","Left","Left","Up"):
            found=re.findall(r"SHELL_FOCUS RESULTS (\d+)",tail(m));focus=int(found[-1]) if found else None
            if focus==target:break
            press(label,.25)
    ml=mark();press("Return",1.2)
    check("L-04","SAVED HIGHLIGHTS opens the library",current(ml)=="REWIND_LIBRARY",states(ml))
    shot("library",.3)
    la=wait_audit("REWIND_LIBRARY",ml);fact("library_audit",la)
    if NEW:check("L-05","the layout audit finds no clipped, overlapping or edge-crossing text in the library",la is not None and la.get("clipped")=="0" and la.get("overlaps")=="0" and la.get("edge")=="0",la)
    mf=mark();press("Right",.3);f_right=focus_index("REWIND_LIBRARY",mf)
    press("Down",.3);f_down=focus_index("REWIND_LIBRARY",mf);press("Up",.3);f_up=focus_index("REWIND_LIBRARY",mf)
    fact("library_focus",{"right":f_right,"down":f_down,"up":f_up})
    if NEW:check("L-06","one saved set: Right reaches its DELETE, Down reaches BACK, Up returns to the set",f_right==2 and f_down==3 and f_up==1,{"right":f_right,"down":f_down,"up":f_up})
    else:check("L-06","(before the change) the focus order is a single column: Right does nothing, Down moves to DELETE",f_right in (None,1) and f_down==2,{"right":f_right,"down":f_down,"up":f_up})
    ma=mark();press("Right" if NEW else "Down",.3);press("Return",.5);a1=armed(ma)
    if NEW:
        check("L-07","the first press on DELETE only arms it (CONFIRM DELETE), the file stays",a1=="rewind_delete_1" and len(files())==1,{"armed":a1,"files":files()})
        press("Escape",.5);a2=armed(ma)
        check("L-08","Esc disarms and stays in the library",a2=="none" and current(ml)=="REWIND_LIBRARY" and len(files())==1,{"armed":a2,"state":current(ml)})
        press("Return",.4);time.sleep(1.2);shot("armed",.3,3)
        lab=re.findall(r"SHELL_REWIND_ARM rewind_delete_1 label=([^\r\n]*)",tail(ma))
        check("L-08b","the armed button reads CONFIRM DELETE (the label the engine set, read back from the GUI node)",bool(lab) and lab[-1].strip().endswith("CONFIRM DELETE"),lab[-2:])
        time.sleep(4.6)
        check("L-09","an armed DELETE disarms by itself after four seconds",armed(ma)=="none" and current(ml)=="REWIND_LIBRARY" and len(files())==1,{"armed":armed(ma),"state":current(ml)})
        press("Return",.4);press("Return",1.0)
        check("L-10","pressing DELETE twice deletes the set",files()==[],files())
    else:
        check("L-07","(before the change) one press on DELETE deletes the saved set at once, with no question",files()==[],files())
    shot("empty",.3)
    m3=mark();press("Escape",1.0)
    check("L-11","BACK TO RESULTS returns to the finish",current(m3)=="RESULTS",states(m3))
def case_pause():
    """The replay pause screen on the keyboard: SETTINGS and back (the edit is held, nothing leaks), RESUME on the same highlight, END HIGHLIGHTS from the pause screen."""
    boot();start_race();m=mark();to_offer(m);offer_checks(m)
    press("Return");wait_state("REWIND_PLAY",m,20);watch_started()
    mp=mark();press("space",1.0)
    check("PA-01","Space pauses the replay",current(mp)=="PAUSE",states(mp))
    t=trace(mp);check("PA-02","the pause keeps the edit: pending, all clips, the player alive",kept(t) and t.get("pending")=="true" and t.get("player")=="true" and t.get("resume")=="true",t)
    shot("pause",.2)
    ms=mark();press("Down",.3);press("Return",1.0)
    t=trace(ms)
    check("PA-03","SETTINGS from the replay pause holds the edit (pending, player alive, replay resume owned)",current(ms)=="SETTINGS" and t is not None and t.get("pending")=="true" and t.get("player")=="true",{"state":current(ms),"trace":t})
    mb=mark();press("Escape",1.0)
    check("PA-04","Esc leaves SETTINGS for the replay pause screen again, the focus on SETTINGS",current(mb)=="PAUSE" and focus_index("PAUSE",mb)==2,{"state":current(mb),"focus":focus_index("PAUSE",mb)})
    mr=mark();press("Escape",1.6)
    t=trace(mr)
    check("PA-05","Esc on the pause screen resumes the replay: the same edit, the player alive, nothing lost",current(mr)=="REWIND_PLAY" and t is not None and t.get("pending")=="true" and t.get("player")=="true" and kept(t),{"state":current(mr),"trace":t})
    mq=mark();press("space",1.0);press("Down",.3);press("Down",.3);press("Return",1.4)
    t=trace(mq)
    check("PA-06","END HIGHLIGHTS on the pause screen stops the replay and asks the save question: pending, the player gone, nothing saved",current(mq)=="REWIND_SAVE" and t is not None and t.get("pending")=="true" and t.get("player")=="false" and t.get("resume")=="false" and files()==[],{"state":current(mq),"trace":t,"files":files()})
    time.sleep(.8);press("Return",.8);t=trace(mq)
    check("PA-07","Discard: results, nothing pending, nothing kept, no file",current(mq)=="RESULTS" and t.get("pending")=="false" and files()==[],{"state":current(mq),"trace":t})
def case_saved_play():
    """A saved set played from the library (the same playback screen and controls, no race, no result): NEXT, END, back on the track select; the set stays saved."""
    boot();start_race();m=mark();to_offer(m)
    press("Return",.3);wait_state("REWIND_PLAY",m,20);watch_started()
    press("Escape",.12);press("Escape",.5);time.sleep(.6);press("Down",.3);press("Return",1.2)
    check("SP-01","one set saved (Esc ended the edit early, then Save)",current(m)=="RESULTS" and len(files())==1,{"state":current(m),"files":files()})
    wait_marker("SHELL_REVEAL ready",m,60);time.sleep(.6)
    acts=re.findall(r"SHELL_RESULT_ACTIONS ([^\r\n]+)",tail(m));acts=acts[-1].split("|") if acts else []
    target=acts.index("rewind_library")+1
    for label in ("Up","Up","Up","Left","Left","Left","Up"):
        found=re.findall(r"SHELL_FOCUS RESULTS (\d+)",tail(m));focus=int(found[-1]) if found else None
        if focus==target:break
        press(label,.25)
    ml=mark();press("Return",1.2)
    check("SP-02","SAVED HIGHLIGHTS opens the library",current(ml)=="REWIND_LIBRARY",states(ml))
    finals=tail(m).count("SHELL_RESULTS_FINAL")
    ms=mark();press("Return",0.5);wait_state("REWIND_PLAY",ms,90);watch_started()
    t=trace(ms);fact("saved_play_trace",t)
    check("SP-03","Enter on the saved set plays it: the same playback screen, library play on, no new race result",t is not None and t.get("library_play")=="true" and tail(m).count("SHELL_RESULTS_FINAL")==finals,{"trace":t,"results_final":tail(m).count("SHELL_RESULTS_FINAL"),"before":finals})
    shot("play",.3);a=wait_audit("REWIND_PLAY",ms);fact("audit",a)
    mn=mark();press("Return",.6);n=nexts(mn)
    check("SP-04","NEXT HIGHLIGHT works on a saved set",len(n)==1 and n[0][1]==n[0][0]+1,n)
    mp=mark();press("space",1.0);s1=states(mp)
    check("SP-05","Space pauses a saved replay",s1[:1]==["PAUSE"],s1)
    mr=mark();press("space",1.2);s2=states(mr)
    check("SP-06","and resumes it",s2[:1]==["REWIND_PLAY"],s2)
    me=mark();press("Escape",1.5)
    t=trace(me);fact("saved_end_trace",t)
    check("SP-07","END HIGHLIGHTS ends a saved replay on the track select (no save question, no results), library play off, nothing pending, the set still saved",current(me)=="TRACK_SELECT" and t.get("library_play")=="false" and t.get("pending")=="false" and len(files())==1 and "REWIND_SAVE" not in states(me),{"state":current(me),"trace":t,"files":files()})
def case_library_empty():
    """The library with nothing saved, reached from the track select (no race needed): the empty list, its wording, the focus, the way back."""
    boot();run.wait("SHELL_STATE TRACK_SELECT");press("Return");run.wait("SHELL_VIEW TRACK_SELECT track")
    m=mark();press("Down");press("Down");press("Return");wait_state("REWIND_LIBRARY",m,20);time.sleep(.8)
    shot("empty",.3);a=audit("REWIND_LIBRARY",m);fact("audit",a);fact("nodes",nodes("REWIND_LIBRARY",m))
    check("LE-01","the library opens from the track select and is empty (no saved set in this profile)",current(m)=="REWIND_LIBRARY" and files()==[],states(m))
    if NEW:check("LE-02","the layout audit finds no clipped, overlapping or edge-crossing text on the empty library",a is not None and a.get("clipped")=="0" and a.get("overlaps")=="0" and a.get("edge")=="0",a)
    mf=mark();press("Down",.3);press("Up",.3);press("Right",.3);press("Left",.3)
    check("LE-03","with no saved set the focus rests on BACK whatever is pressed",set(re.findall(r"SHELL_FOCUS REWIND_LIBRARY (\d+)",tail(mf)))<={"1"},re.findall(r"SHELL_FOCUS REWIND_LIBRARY (\d+)",tail(mf)))
    m2=mark();press("Escape",1.0)
    check("LE-04","Esc leaves for the track select",current(m2)=="TRACK_SELECT",states(m2))
def case_followup():
    boot();start_race();m=mark();to_offer(m);offer_checks(m)
    first=view_facts("REWIND_OFFER",m)
    time.sleep(.3);press("Escape",1.0);t1=trace(m);fact("after_first",t1)
    check("F-01","the first offer was skipped: nothing pending, nothing saved",current(m)=="RESULTS" and t1.get("pending")=="false" and files()==[],{"state":current(m),"trace":t1})
    wait_marker("SHELL_REVEAL ready",m,60);time.sleep(.8)
    m2=mark();press("Return",1.0)
    check("F-02","RACE AGAIN loads a second race",any(s in ("RACE_LOADING","RACE_INTRO","RACE") for s in states(m2)),states(m2))
    wait_state("RACE",m2,120)
    t2=trace(m2);fact("second_race_start",t2)
    check("F-03","nothing of the first edit is left at the start of the second race (no pending flag, no error, no replay, no library return)",t2 is None or (t2.get("pending")=="false" and t2.get("error")=="nil" and t2.get("player")=="false" and t2.get("library_return")=="nil"),t2)
    to_offer(m2,300)
    second=view_facts("REWIND_OFFER",m2);t3=trace(m2);fact("second_offer",second);fact("second_trace",t3)
    check("F-04","the second race offers its own highlights, with the same screen: as many rows, pending, focus on WATCH",current(m2)=="REWIND_OFFER" and kept(t3) and t3.get("pending")=="true" and (focus_index("REWIND_OFFER",m2) or 1)==1 and ((second or {}).get("rows")==(first or {}).get("rows") or not NEW),{"first":first,"second":second,"trace":t3})
    shot("offer2",.5)
    press("Escape",1.0);t4=trace(m2)
    check("F-05","the second offer skipped too: results, nothing pending, nothing saved",current(m2)=="RESULTS" and t4.get("pending")=="false" and files()==[],{"state":current(m2),"trace":t4})
def case_empty():
    boot();start_race();m=mark();to_offer(m)
    s=states(m);fact("states",s);t=trace(m);fact("trace",t)
    check("E-01","a quiet race has no offer: the finish goes straight to the results","REWIND_OFFER" not in s and "RESULTS" in s,s)
    check("E-02","nothing is pending after the finish",t is None or (t.get("pending")=="false" and t.get("clips") in ("0","-1")),t)
    check("E-03","no replay was ever started","REWIND_PLAY" not in s,s)
    shot("results",1.0)
def case_offer():
    boot();start_race();m=mark();to_offer(m);offer_checks(m)
    shot("offer",1.0)
    press("Escape");time.sleep(.6);t2=trace(m);fact("after",t2)
    check("O-03","Esc on the offer skips: results next, pending cleared, no clip kept, nothing saved",current(m)=="RESULTS" and t2 and t2.get("pending")=="false" and t2.get("clips") in ("0","-1") and files()==[],{"state":current(m),"trace":t2})
def mash_case(label):
    """A key hammered from the moment the offer comes up (the player was mashing to get past the finish): the keys start within a tenth of a second of the offer's first frame."""
    boot();start_race();m=mark()
    deadline=time.monotonic()+300
    while "SHELL_RESULTS_FINAL" not in tail(m):
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        if time.monotonic()>deadline:raise RuntimeError("race never classified")
        time.sleep(.004)
    late=mark();mash(label,8,.12);time.sleep(3.5)
    s2=states(m);t2=trace(late);fact("states",s2);fact("late_trace",t2)
    offered="REWIND_OFFER" in s2
    watched="REWIND_PLAY" in s2
    discarded=offered and (s2[-1]=="RESULTS" or "REWIND_SAVE" in s2) and (t2 or {}).get("clips") in ("0","-1")
    fact("offered",offered);fact("watched_unrequested",watched);fact("discarded_unseen",discarded)
    shot("after",.2)
    check("M-01","a %s hammered from the moment the offer appears neither starts the replay nor throws the highlights away unseen: the offer is still there, waiting"%label,offered and not watched and not discarded and s2[-1]=="REWIND_OFFER",{"states":s2[-6:],"trace":t2})
def play_prepare():
    boot();start_race();m=mark();to_offer(m)
    check("P-00","offer reached",current(m)=="REWIND_OFFER",states(m))
    press("Return");wait_state("REWIND_PLAY",m,20);watch_started();return m
def case_play(kind):
    m=play_prepare();start=mark()
    if kind=="shot":time.sleep(1.8);shot("play",.2);fact("nodes",nodes("REWIND_PLAY",start));fact("audit",audit("REWIND_PLAY",start))
    elif kind=="enter":press("Return",.8)
    elif kind=="space":press("space",.8)
    elif kind=="click":click(640,360,.8)
    elif kind=="escesc":press("Escape",.15);press("Escape",.5)
    s=states(start);t=trace(start);fact("states",s);fact("trace",t);fact("nexts",nexts(start))
    shot("after",.5)
def case_natural():
    boot();start_race();m=mark();to_offer(m)
    press("Return");wait_state("REWIND_PLAY",m,20);watch_started()
    t0=time.monotonic();wait_state("REWIND_SAVE",m,120);fact("play_seconds",round(time.monotonic()-t0,1));time.sleep(.6)
    shot("save",1.0);fact("save_nodes",nodes("REWIND_SAVE",m));fact("save_focus",focus_index("REWIND_SAVE",m))
    check("N-01","the natural end of the edit leads to the save question",current(m)=="REWIND_SAVE",states(m))
    check("N-02","nothing is written before the player decides",files()==[],files())
    time.sleep(1.0);press("Return",.8)
    t=trace(m);fact("trace",t)
    check("N-03","Discard (the default) keeps nothing: results, pending cleared, no file",current(m)=="RESULTS" and t.get("pending")=="false" and t.get("clips") in ("0","-1") and files()==[],{"state":current(m),"trace":t})

CASES={"empty":case_empty,"offer":case_offer,"mash-enter":lambda:mash_case("Return"),"mash-esc":lambda:mash_case("Escape"),
    "play-enter":lambda:case_play("enter"),"play-click":lambda:case_play("click"),"play-space":lambda:case_play("space"),"play-escesc":lambda:case_play("escesc"),"play-shot":lambda:case_play("shot"),"natural":case_natural,
    "keys":case_keys,"pad":case_pad,"mouse":case_mouse,"library":case_library,"library-empty":case_library_empty,"pause":case_pause,"saved-play":case_saved_play,"followup":case_followup}
try:
    CASES[CASE]()
    errors=errors_clean();check("Z-01","no script or resource error in the engine log",errors)
finally:
    if run is not None:
        (OUT/("%s__%s__%s.log"%(TAG,SIZE,CASE))).write_text(run.log.read_text());run.close()
    for p in SAVES.glob(PROFILE+"-rewind-v1-*.json"):p.unlink(missing_ok=True)
    for p in SAVES.glob(PROFILE+"*"):
        if p.is_file():p.unlink(missing_ok=True)
RESULT["checks"]=CHECKS
(OUT/("%s__%s__%s.json"%(TAG,SIZE,CASE))).write_text(json.dumps(RESULT,indent=2)+"\n")
failed=[c for c in CHECKS if c["status"]=="FAIL"]
print("REWIND ACCESS %s %s %s: %d checks, %d failed"%(TAG,SIZE,CASE,len(CHECKS),len(failed)),flush=True)
if failed and STRICT:sys.exit(1)
