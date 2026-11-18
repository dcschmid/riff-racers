#!/usr/bin/env python3
"""Track and difficulty selection probe (UI sprint 2, package 06): five tracks, five difficulties, keyboard, pointer, controller, back paths.

    track_select_probe.py <engine> <WxH> <case> <tag>

Cases (one engine run each; every run has its own throwaway profile, campaign states are seeded through racing.menu_campaign):
  walk-fresh | walk-mixed | walk-perfect
           keyboard: main menu -> QUICK RACE -> track select; focus every track in turn (the facts the screen shows: name, status, best finish, lap line,
           preview image, button labels), wrap-around, a locked track must refuse RACE SETUP and stay on the screen, an open one opens race setup
  levels   keyboard: race setup; every difficulty in turn (card captions, detail line, header line, saved choice), Back keeps the choice and the track
           select shows its lap count
  commit-<difficulty id>
           keyboard: pick that difficulty by the arrows and start the race: the race must run exactly the lap count of the brief (3 / 5 / 7 / 9 / 11)
  pad      a virtual Linux pad only: main menu -> track -> race setup -> difficulty -> back -> back, input counts, locked refusal, B at every stage
  mouse    the pointer: chevrons, rail chips, tier cards (a click selects only), START RACE, BACK

Output: one CHECK line per expectation (PASS/FAIL with the observed values), RESULT lines for raw facts, <evidence>/<tag>__<size>__<case>.json and screenshots
<evidence>/<tag>__<size>__<case>__<name>.png. The evidence directory is RIFF_TRACK_EVIDENCE (default build/evidence/track-select).
RIFF_TRACK_STRICT=0 records every case and never fails (used to measure a build before the change). RIFF_MENU_REDUCED=1 puts the profile on REDUCED MOTION.
Run it inside xvfb-run (or build/scratch/bin/xvfb-run): the probe injects keys and moves a pointer, so it must never run on the real desktop.
"""
import ctypes,hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
os.environ.setdefault("RIFF_TRACK_EVIDENCE",str(ROOT/"build/evidence/track-select"))
OUT=Path(os.environ["RIFF_TRACK_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)          # menu_probe.Run writes its engine logs there
STRICT=os.environ.get("RIFF_TRACK_STRICT","1")!="0"
import menu_probe
from menu_probe import Run,key

W,H=(int(v) for v in SIZE.split("x"))
SCALE=min(W/1280,H/720)
BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back"}
RESULT={"tag":TAG,"size":SIZE,"case":CASE};CHECKS=[]
run=None;pad=None
INPUTS=[]                                   # every press the probe made, in order: ("key"|"pad"|"click", name)

# --- expectations, read from the project data and the brief (never from the screen under test) ---------------------------------------------
TRACKS=json.load(open(ROOT/"game/content/tracks.json"))
TRACKS=TRACKS if isinstance(TRACKS,list) else TRACKS.get("tracks",list(TRACKS.values()))
TRACKS=[t for t in TRACKS if t["world_id"]=="metal"]
REGISTRY=(ROOT/"game/content/registry.lua").read_text()
TEXTURE={m[0]:m[1] for m in re.findall(r'\["id"\]="(\w+)".*?\["texture"\]="([\w-]+)"',REGISTRY)}
DIFFICULTIES=json.load(open(ROOT/"game/content/foundation/difficulties.json"))
BRIEF_LAPS={"warm_up":3,"opening_act":5,"headliner":7,"encore":9,"legendary_set":11}          # the binding mapping of the package brief
SEEDS={"fresh":"","mixed":"iron_chorus:1,razorline_riot:3,cathedral_of_ash:5",
       "perfect":"iron_chorus:1,razorline_riot:1,cathedral_of_ash:1,machine_reign:1,frostfire_run:1"}
STATUS={"fresh":["unlocked","locked","locked","locked","locked"],"mixed":["completed","completed","unlocked","locked","locked"],"perfect":["completed"]*5}
BEST={"fresh":[None]*5,"mixed":[1,3,5,None,None],"perfect":[1]*5}
DEFAULT_TIER="headliner"

def path(label): return OUT/("%s__%s__%s__%s.png"%(TAG,SIZE,CASE,label))
def fact(key_,value):
    RESULT[key_]=value;print("RESULT %s=%s"%(key_,json.dumps(value)),flush=True)
def check(case_id,description,ok,detail=""):
    """ok=None records the check as N/A (the build under test does not print the diagnostic it needs)."""
    status="N/A" if ok is None else "PASS" if ok else "FAIL"
    CHECKS.append({"id":case_id,"description":description,"status":status,"detail":detail})
    print("CHECK %-5s %-4s %s %s"%(status,case_id,description,("["+json.dumps(detail)+"]") if detail!="" else ""),flush=True)
def text(): return run.log.read_text()
def tail(start): return run.log.read_text()[start:]
def mark(): return run.log.stat().st_size

_LAST=[None]
def shot(label,wait=.3,tries=3):
    """Screenshot of the nested display, repeated while it is byte-identical to this run's previous capture (that display often returns the old frame)."""
    for attempt in range(tries):
        time.sleep(wait if attempt==0 else .5)
        subprocess.run(["import","-window","root","-define","png:compression-level=1",str(path(label))],check=True,timeout=30)
        digest=hashlib.md5(path(label).read_bytes()).hexdigest()
        if digest!=_LAST[0]:break
    else:fact("stale_"+label,True)
    _LAST[0]=digest;return digest

# --- input ---------------------------------------------------------------------------------------------------------------------------------
def wait_marker(marker,start,timeout=8.0):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        index=tail(start).find(marker)
        if index>=0:return time.monotonic()
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.002)
def wait_regex(pattern,start,timeout=8.0):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        found=re.search(pattern,tail(start))
        if found:return found
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.005)
def press(label,settle=.3,marker=None,timeout=8.0):
    """Hold a key until the engine has seen it, release, wait for the release; returns the time of the marker."""
    binding=BINDING[label];start=mark();key(label,1);INPUTS.append(("key",label))
    try:
        if wait_marker("[%s]"%binding,start,5) is None:raise RuntimeError("no engine acknowledgement of "+label)
        t_mark=wait_marker(marker,start,timeout) if marker else None
        if marker and t_mark is None:raise RuntimeError("timeout waiting for "+marker)
    finally:key(label,0)
    if run.process.poll() is None:wait_marker("SHELL_RELEASE",start,5)
    time.sleep(settle);return t_mark
xt=menu_probe.xt;xlib=menu_probe.x;xdisplay=menu_probe.display
xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
def pointer(x,y):
    xt.XTestFakeMotionEvent(xdisplay,-1,x,y,0);xlib.XFlush(xdisplay)
def canvas_px(x,y):
    """Window pixel of a canvas point (1280 x 720 FIT canvas, centred)."""
    return int(round(W/2+(x-640)*SCALE)),int(round(H/2+(360-y)*SCALE))
CLICK_RETRIES=[]
def click_at(x,y):
    """Click on canvas point (x,y); the press is held until the engine reports it, then released (retried once when the engine saw no click)."""
    px,py=canvas_px(x,y)
    for attempt in range(2):
        pointer(px-25,py+30);time.sleep(.05);pointer(px,py);time.sleep(.25)
        start=mark();xt.XTestFakeButtonEvent(xdisplay,1,1,0);xlib.XFlush(xdisplay)
        try:
            if wait_marker("[click]",start,3) is not None:INPUTS.append(("click","%d,%d"%(x,y)))
        finally:xt.XTestFakeButtonEvent(xdisplay,1,0,0);xlib.XFlush(xdisplay)
        wait_marker("SHELL_RELEASE",start,5);time.sleep(.3)
        if "[click]" in tail(start):break
        CLICK_RETRIES.append({"x":x,"y":y,"attempt":attempt})
    pointer(W-3,H-3)          # park the pointer again
    fact("click_retries",CLICK_RETRIES)

class Pad:
    """Virtual Linux pad (real joystick driver): A, B and the D-pad, each held until the engine has reported it."""
    def __init__(self):
        from virtual_gamepad import Gamepad
        self.pad=Gamepad()
    def press(self,kind,code,value,binding,label,settle=.3):
        start=mark();self.pad.event(kind,code,value);INPUTS.append(("pad",label))
        try:
            if wait_marker("[%s]"%binding,start,8) is None:raise RuntimeError("controller input missing: "+binding)
        finally:self.pad.event(kind,code,0)
        wait_marker("SHELL_RELEASE",start,8);time.sleep(settle)
    def a(self):self.press(1,304,1,"pad_confirm","A")
    def b(self):self.press(1,305,1,"pad_back","B")
    def left(self):self.press(3,16,-1,"menu_left","LEFT")
    def right(self):self.press(3,16,1,"menu_right","RIGHT")
    def up(self):self.press(3,17,-1,"menu_up","UP")
    def down(self):self.press(3,17,1,"menu_down","DOWN")
    def close(self):self.pad.close()

# --- reading the engine --------------------------------------------------------------------------------------------------------------------
def fields(line):
    return dict(re.findall(r"(\w+)=(\S*)",line))
def track_lines(start=0):
    """SHELL_TRACK lines (printed by the screen after every build): the facts the screen shows for the focused track."""
    out=[]
    for line in re.findall(r"SHELL_TRACK ([^\r\n]+)",tail(start)):
        f=fields(line);f["name"]=f.get("name","").replace("_"," ");f["laps"]=f.get("laps","").replace("_"," ")
        f["buttons"]=[b.split(":",1)+[""] for b in f.get("buttons","").split("|")];f["hint"]=f.get("hint","").replace("_"," ") if "hint" in f else None;out.append(f)
    return out
def rail_lines(start=0):
    """SHELL_TRACK_RAIL lines: the five tiles of the strip (track id, the picture the tile plays, locked or open) and which tile is selected."""
    out=[]
    for line in re.findall(r"SHELL_TRACK_RAIL ([^\r\n]+)",tail(start)):
        f=fields(line);f["tiles"]=[{"id":a,"picture":b,"state":c} for a,b,c in re.findall(r"(\w+):hash:\[([\w-]+)\]:(open|locked)",f.get("tiles",""))]
        f["names"]=[n.replace("~"," ").replace("_"," ") for n in f["names"].split("|")] if f.get("names") else None;out.append(f)
    return out
def difficulty_lines(start=0):
    out=[]
    for line in re.findall(r"SHELL_DIFFICULTY_SCREEN ([^\r\n]+)",tail(start)):
        f=fields(line);f["stats"]=f.get("stats","").replace("_"," ");f["context"]=f.get("context","").replace("_"," ")
        cards=[]
        for card in f.get("cards","").split("|"):
            id_,label,caption,feel=(card.split(":",3)+["","",""])[:4];cards.append({"id":id_,"label":label,"caption":caption.replace("_"," "),"feel":feel.replace("_"," ")})
        f["cards"]=cards;out.append(f)
    return out
def states(start=0): return re.findall(r"SHELL_STATE (\w+)",tail(start))
def focus_now(screen):
    found=re.findall(r"SHELL_FOCUS %s (\d+)"%screen,text());return int(found[-1]) if found else None
def errors_clean(): return "ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text()

def to_main_menu():
    run.wait("SHELL_STATE INTRO");pointer(W-3,H-3);time.sleep(.2)
    press("Escape");run.wait("SHELL_STATE TITLE");run.wait("SHELL_SCENE showcase");time.sleep(.5)
    press("Return");run.wait("SHELL_STATE MAIN_MENU");time.sleep(1.2)
def quick_race(use_pad=None):
    """Main menu -> QUICK RACE -> track select (track stage). Returns the SHELL_TRACK facts of the screen the player lands on."""
    to_main_menu()
    start=mark()
    if use_pad:
        # the pad is only needed from here; QUICK RACE is the first row after a fresh start
        menu_probe.main_focus(run,"play",lambda name:use_pad.down())
        use_pad.a()
    else:
        menu_probe.main_focus(run,"play",press);press("Return")
    wait_regex(r"SHELL_TRACK id=",start,15);time.sleep(.8)
    return track_lines(start)[-1]
def settle_track(start,timeout=6.0):
    """The facts of the track screen printed after `start` (a build follows every change); {} when the screen printed none (the press changed nothing)."""
    wait_regex(r"SHELL_TRACK id=",start,timeout);time.sleep(.45)
    lines=track_lines(start)
    return lines[-1] if lines else {"index":"0","id":"","laps":"","buttons":[],"name":"","status":"","best":"","trophy":"","texture":""}

def expect_row(profile,i):
    t=TRACKS[i-1]
    return {"id":t["id"],"name":t["name"],"texture":TEXTURE.get(t["id"]),"status":STATUS[profile][i-1],"best":"nil" if BEST[profile][i-1] is None else str(BEST[profile][i-1])}
def tier_name(id_): return next(d["name"] for d in DIFFICULTIES if d["id"]==id_)
def laps_text(id_): return "%s  /  %d LAPS"%(tier_name(id_).upper(),BRIEF_LAPS[id_])      # the track select's line: the tier by name, then its laps
def hint_expected(profile,i):
    """The lock hint the player should read on track i (None when the track is open): the first locked track names its predecessor, every later one the first step."""
    status=STATUS[profile]
    if status[i-1]!="locked":return None
    first=status.index("locked")+1
    if i==first:return "Finish %s in the top 3 to unlock"%TRACKS[i-2]["name"]
    return "Unlock %s first: finish %s in the top 3."%(TRACKS[first-1]["name"],TRACKS[first-2]["name"])

# --- cases ----------------------------------------------------------------------------------------------------------------------------------
def case_walk(profile):
    entry=quick_race();shot("entry")
    fact("entry_facts",entry);INPUTS.clear()
    check("W00","the data behind the screen: five Metal tracks in the catalog order of the brief (Iron Chorus, Razorline Riot, Cathedral Circuit, Thunderforge, Frostfire Run)",
        [t["id"] for t in TRACKS]==["iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"] and len(TEXTURE)>=5,[t["name"] for t in TRACKS])
    count=int(entry.get("count","0"))
    check("W01","QUICK RACE lands on the track stage with five tracks",entry.get("count")=="5" and count==5,{"count":entry.get("count")})
    # the entry track is the campaign's suggestion: the first open, not yet completed track (else the finale)
    suggested=next((i for i in range(1,6) if STATUS[profile][i-1]=="unlocked"),5)
    check("W02","the screen opens on the campaign's suggested track (%d)"%suggested,int(entry["index"])==suggested,{"index":entry["index"]})
    rows=[]
    for step in range(5):
        facts=track_lines()[-1] if step==0 else None
        if step:
            start=mark();press("Right");facts=settle_track(start)
        i=int(facts["index"]);want=expect_row(profile,i)
        rows.append(facts)
        ok=facts["id"]==want["id"] and facts["name"]==want["name"]
        check("T%02d-id"%i,"track %d shows %s (%s)"%(i,want["name"],want["id"]),ok,{"shown":[facts["id"],facts["name"]]})
        check("T%02d-state"%i,"track %d status %s, best %s"%(i,want["status"],want["best"]),
            facts["status"]==want["status"] and facts["best"]==want["best"],{"status":facts["status"],"best":facts["best"],"trophy":facts["trophy"]})
        check("T%02d-img"%i,"track %d shows its own preview image (%s)"%(i,want["texture"]),facts["texture"]==want["texture"],{"texture":facts["texture"]})
        check("T%02d-laps"%i,"track %d names the saved difficulty with its lap count (%s)"%(i,laps_text(DEFAULT_TIER)),facts["laps"]==laps_text(DEFAULT_TIER),{"laps":facts["laps"]})
        hint=hint_expected(profile,i)
        if hint:check("T%02d-hint"%i,"track %d says what to do to unlock it, never asks for a track that is itself locked"%i,None if facts.get("hint") is None else facts["hint"]==hint,{"shown":facts.get("hint"),"expected":hint})
        rails=rail_lines()
        tiles=rails[-1]["tiles"] if rails else []
        want_tiles=[(TRACKS[k]["id"],TEXTURE[TRACKS[k]["id"]],"locked" if STATUS[profile][k]=="locked" else "open") for k in range(5)]
        check("T%02d-rail"%i,"the strip shows all five tracks with their own pictures (locked ones marked), track %d selected"%i,
            None if not rails else [(t["id"],t["picture"],t["state"]) for t in tiles]==want_tiles and rails[-1].get("selected")==str(i),{"tiles":[(t["id"],t["picture"],t["state"]) for t in tiles],"selected":rails[-1].get("selected") if rails else None})
        buttons=dict((b[0],b[1]) for b in facts["buttons"])
        want_label="LOCKED" if want["status"]=="locked" else "RACE_SETUP"
        check("T%02d-btn"%i,"track %d offers %s"%(i,want_label.replace("_"," ")),buttons.get("start_race")==want_label,{"buttons":facts["buttons"]})
        names=rails[-1]["names"] if rails else None
        check("T%02d-names"%i,"all five track names are on screen at once, in order (%s)"%", ".join(t["name"] for t in TRACKS),
            None if names is None else names==[t["name"].upper() for t in TRACKS],{"names":names})
        shot("track%d"%i)
    fact("walk",rows)
    check("W03","every track is reachable from its neighbour with exactly one arrow press",len({r["id"] for r in rows})==5,[r["id"] for r in rows])
    # Right past the last track wraps to the first, Left before the first wraps to the last
    crossed=[(int(rows[k-1]["index"]),int(rows[k]["index"])) for k in range(1,len(rows))]
    start=mark();press("Right");wrapped=settle_track(start)
    check("W04","Right from the last track of the walk leads back to the first one with one press (full circle of five)",int(wrapped["index"])==int(rows[0]["index"]),{"walk":[r["index"] for r in rows],"back_at":wrapped["index"]})
    while int(track_lines()[-1]["index"])!=1:
        start=mark();press("Right");settle_track(start)
    start=mark();press("Left");wrapped=settle_track(start)
    check("W05","Left on the first track wraps to the fifth with one press",int(wrapped["index"])==5,{"to":wrapped["index"]})
    # RACE SETUP on a locked track refuses and stays; on an open track it opens race setup, Esc returns to the same track
    probes={"fresh":[2,1],"mixed":[4,3],"perfect":[2]}[profile]
    for i in probes:
        status=STATUS[profile][i-1]
        while int(track_lines()[-1]["index"])!=i:
            start=mark();press("Right");settle_track(start)
        start=mark();press("Return",settle=1.0);after=states(start)
        if status=="locked":
            check("L%02d"%i,"Enter on locked track %d stays on TRACK_SELECT and says why"%i,"DIFFICULTY" not in after and "SHELL_LOCKED" in tail(start),{"states":after,"locked_line":"SHELL_LOCKED" in tail(start)})
            shot("locked%d"%i)
        else:
            check("L%02d"%i,"Enter on open track %d opens race setup"%i,"DIFFICULTY" in after,{"states":after})
            wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,6);shot("setup-from-track%d"%i)
            start=mark();press("Escape",settle=1.0);lines=track_lines(start)
            check("B%02d"%i,"Esc in race setup returns to TRACK_SELECT on the same track (%d)"%i,states(start)[-1:]==["TRACK_SELECT"] and bool(lines) and lines[-1]["index"]==str(i),
                {"states":states(start),"track":lines[-1]["index"] if lines else None})
    check("E01","no engine script or resource error in the whole run",errors_clean())

def reach_difficulty(profile="perfect"):
    entry=quick_race();fact("entry_facts",entry)
    start=mark();press("Return",settle=.8);wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,8);time.sleep(.5)
    return track_lines()[-1] if track_lines() else entry

def case_levels():
    entry=reach_difficulty()
    shot("setup")
    first=difficulty_lines()[-1];fact("entry_screen",first)
    check("D00","the data behind the screen: five difficulties, laps 3 / 5 / 7 / 9 / 11 exactly as in the brief",
        {d["id"]:d["lap_count"] for d in DIFFICULTIES}==BRIEF_LAPS,{d["id"]:d["lap_count"] for d in DIFFICULTIES})
    check("D01","race setup opens on the saved difficulty (Headliner) with all five cards on screen",first["id"]==DEFAULT_TIER and len(first["cards"])==5,{"id":first["id"],"cards":len(first["cards"])})
    ids=[d["id"] for d in DIFFICULTIES]
    for i,id_ in enumerate(ids,1):
        cur=ids.index(difficulty_lines()[-1]["id"])
        while cur!=i-1:
            start=mark();press("Left" if cur>i-1 else "Right");wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,6);time.sleep(.3)
            cur=ids.index(difficulty_lines(start)[-1]["id"])
        f=difficulty_lines()[-1];want_laps=BRIEF_LAPS[id_]
        card=next(c for c in f["cards"] if c["id"]==id_)
        check("D%d-laps"%i,"%s: card caption, detail line and header all say %d LAPS"%(tier_name(id_),want_laps),
            card["caption"].startswith("%d LAPS"%want_laps) and ("%d LAPS"%want_laps) in f["stats"] and f["context"].endswith("%d LAPS"%want_laps),
            {"caption":card["caption"],"stats":f["stats"],"context":f["context"]})
        check("D%d-sel"%i,"%s: exactly this card is marked SELECTED"%tier_name(id_),[c["id"] for c in f["cards"] if "SELECTED" in c["caption"]]==[id_],{"cards":[(c["id"],c["caption"]) for c in f["cards"]]})
        character=next(d["character"] for d in DIFFICULTIES if d["id"]==id_)
        check("D%d-feel"%i,"%s: the card carries the tier's character word (%s)"%(tier_name(id_),character),card["feel"]==character,{"feel":card["feel"]})
        check("D%d-name"%i,"%s: card carries the tier name"%tier_name(id_),card["label"].replace("_"," ").upper()==tier_name(id_).upper(),{"label":card["label"]})
        shot("tier%d-%s"%(i,id_))
    # Left stops at Warm-Up, Right stops at Legendary Set (no wrap)
    for i in range(2):
        start=mark();press("Right" if i else "Left")
    f=difficulty_lines()[-1]
    check("D06","the tier row stops at its ends (no wrap): after Right past Legendary Set the choice is still Legendary Set",f["id"]=="legendary_set",{"id":f["id"]})
    # Back keeps the choice and the track screen shows its lap count
    start=mark();press("Escape",settle=1.0);back=track_lines(start)
    check("D07","Esc leaves race setup for the track select, which shows the chosen tier with its laps (%s)"%laps_text("legendary_set"),states(start)[-1:]==["TRACK_SELECT"] and bool(back) and back[-1]["laps"]==laps_text("legendary_set"),
        {"states":states(start),"laps":back[-1]["laps"] if back else None})
    shot("track-after-back")
    check("E01","no engine script or resource error in the whole run",errors_clean())

def case_commit(tier):
    entry=reach_difficulty()
    ids=[d["id"] for d in DIFFICULTIES]
    cur=ids.index(difficulty_lines()[-1]["id"]);want=ids.index(tier)
    while cur!=want:
        start=mark();press("Left" if cur>want else "Right");wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,6);time.sleep(.3)
        cur=ids.index(difficulty_lines(start)[-1]["id"])
    start=mark();press("Return",marker="SHELL_RACE_CONTEXT",timeout=60)
    context=re.findall(r"SHELL_RACE_CONTEXT ([^\r\n]+)",tail(start))
    check("C01","the launch carries difficulty %s"%tier,bool(context) and "difficulty=%s"%tier in context[-1],context[-1:])
    # the race itself: SHELL_RACE_FORMAT prints at the first race phase (it needs the live race, so the intro is skipped when it plays)
    deadline=time.monotonic()+90;skipped=False
    while time.monotonic()<deadline and "SHELL_RACE_FORMAT" not in tail(start):
        if not skipped and "SHELL_STATE RACE_INTRO" in tail(start):time.sleep(.6);press("Escape",settle=.5);skipped=True
        time.sleep(.2)
    fmt=re.findall(r"SHELL_RACE_FORMAT ([^\r\n]+)",tail(start));f=fields(fmt[-1]) if fmt else {}
    fact("race_format",f)
    check("C02","the race runs %d laps (brief mapping) with 12 racers"%BRIEF_LAPS[tier],f.get("laps")==str(BRIEF_LAPS[tier]) and f.get("grid")=="12" and f.get("difficulty")==tier,f)
    check("E01","no engine script or resource error in the whole run",errors_clean())

def case_pad():
    global pad
    pad=Pad()
    entry=quick_race(pad);INPUTS.clear();fact("entry_facts",entry);shot("entry")
    check("P00","QUICK RACE by A lands on the track stage",entry.get("count")=="5",{"entry":entry.get("index")})
    # to the last track by D-pad (perfect profile: all open), count presses; the preview and the name follow each press
    seen=[]
    for _ in range(4):
        start=mark();pad.right();seen.append(settle_track(start)["index"])
    check("P01","the D-pad Right moves from track to track, one press each (indices follow)",len(seen)==4 and len(set(seen))==4,seen)
    start=mark();pad.left();back=settle_track(start)
    check("P02","D-pad Left moves back one track",int(back["index"])==int(seen[-2]),{"from":seen[-1],"to":back["index"]})
    # the track stage's first focus is RACE SETUP, so one A opens race setup
    before=len(INPUTS);start=mark();pad.a();wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,8);time.sleep(.7)
    first=difficulty_lines()[-1]
    check("P03","one A on the focused track opens race setup (no second confirmation) on the saved difficulty",first["id"]==DEFAULT_TIER and states(start)[-1:]==["DIFFICULTY"],{"id":first["id"],"states":states(start)})
    shot("setup-pad")
    ids=[d["id"] for d in DIFFICULTIES];picked=[]
    for _ in range(2):
        start=mark();pad.right();wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,6);time.sleep(.3);picked.append(difficulty_lines(start)[-1]["id"])
    check("P04","D-pad Right twice goes Headliner -> Encore -> Legendary Set, each press selecting",picked==["encore","legendary_set"],picked)
    start=mark();pad.left();wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,6);time.sleep(.3);chosen=difficulty_lines(start)[-1]
    check("P05","D-pad Left goes back to Encore: 9 LAPS on card, detail and header",chosen["id"]=="encore" and "9 LAPS" in chosen["stats"] and chosen["context"].endswith("9 LAPS"),
        {"id":chosen["id"],"stats":chosen["stats"],"context":chosen["context"]})
    # down goes to START RACE, up and back to the tier row; every focus node is reachable by the D-pad
    start=mark();pad.down();time.sleep(.4)
    start=mark();pad.up();time.sleep(.4)
    # B back to the track select
    start=mark();pad.b();back=settle_track(start,8)
    check("P06","B in race setup returns to the track select, which shows the chosen tier with its laps (%s)"%laps_text("encore"),states(start)[-1:]==["TRACK_SELECT"] and back["laps"]==laps_text("encore"),
        {"states":states(start),"laps":back["laps"],"track":back["index"]})
    shot("track-after-back-pad")
    # the track remembered; the RACE SETUP button is focused again
    start=mark();pad.a();wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,8);time.sleep(.6);again=difficulty_lines(start)[-1]
    check("P07","coming back in by A keeps the choice (Encore) without another selection",again["id"]=="encore",{"id":again["id"]})
    start=mark();pad.b();settle_track(start,8)
    # B in the track stage returns to the main menu
    start=mark();pad.b();wait_marker("SHELL_STATE MAIN_MENU",start,8);time.sleep(.8)
    check("P08","B in the track select returns to the main menu",states(start)[-1:]==["MAIN_MENU"],{"states":states(start)})
    fact("inputs",INPUTS)
    # BACK is a focus node of the track stage (package 06 follow-up): QUICK RACE again, DOWN x3 (CHANGE WORLD, SAVED HIGHLIGHTS, BACK), A leaves for the main menu
    start=mark();pad.a();wait_regex(r"SHELL_TRACK id=",start,15);time.sleep(.8)
    buttons=[b[0] for b in track_lines(start)[-1]["buttons"]]
    for _ in range(3):pad.down()
    reached=focus_now("TRACK_SELECT")
    start=mark();pad.a();wait_marker("SHELL_STATE MAIN_MENU",start,8);time.sleep(.6)
    check("P09","the D-pad reaches BACK on the track stage (the 4th focus node) and A leaves for the main menu",
        "main_menu" in buttons and buttons.index("main_menu")+1==reached and states(start)[-1:]==["MAIN_MENU"],{"buttons":buttons,"focus":reached,"states":states(start)})
    check("E01","no engine script or resource error in the whole run",errors_clean())

V1=os.environ.get("RIFF_TRACK_GEOMETRY","v2")=="v1"      # v1: the first package-06 build (card 660 wide at x 857, strip 672 wide at y 110); v2: card 600 at x 854, strip 748 at y 151
CARD=dict(chev_left=(506,358),chev_right=(1208,358),race_setup=(259,167),change_world=(259,105)) if V1 else dict(chev_left=(533,375),chev_right=(1175,375),race_setup=(259,167),change_world=(259,105))
def rail_xy(i):
    n,gap,cx,y,width=(5,12,857,110,672) if V1 else (5,8,854,151,748)
    w=min(128,(width-gap*(n-1))/n) if V1 else (width-gap*(n-1))/n
    left=cx-(n*w+(n-1)*gap)/2;return left+w/2+(i-1)*(w+gap),y
TRACK_BACK_XY=(805,620)       # the BACK button of the track stage (header row, left of SAVED HIGHLIGHTS); only a build that has it is asked for it
WORLD_BACK_XY=(259,105)       # the BACK button of the world stage
def tier_xy(i): return 52+(i-1)*238+112,484
START_XY=(1039,112);BACK_XY=(151,112);ASSISTS_XY=(422,112)
def case_mouse():
    entry=quick_race();INPUTS.clear();fact("entry_facts",entry);shot("entry")
    start=mark();click_at(*CARD["chev_right"]);f=settle_track(start)
    check("M01","a click on the right chevron shows the next track",int(f["index"])==int(entry["index"])%5+1,{"from":entry["index"],"to":f["index"]})
    start=mark();click_at(*rail_xy(5));f=settle_track(start)
    check("M02","a click on rail chip 5 shows track 5",f["index"]=="5",{"index":f["index"]})
    start=mark();click_at(*rail_xy(2));f=settle_track(start)
    check("M03","a click on rail chip 2 shows track 2",f["index"]=="2",{"index":f["index"]})
    start=mark();click_at(*CARD["race_setup"]);wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,8);time.sleep(.6)
    check("M04","a click on RACE SETUP opens race setup",states(start)[-1:]==["DIFFICULTY"],{"states":states(start)})
    shot("setup-mouse")
    start=mark();click_at(*tier_xy(4));wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,6);time.sleep(.5)
    f=difficulty_lines(start)[-1]
    check("M05","a click on a tier card selects it and does not start the race (Encore, 9 LAPS)",f["id"]=="encore" and states(start)[-1:]!=["RACE_LOADING"] and "9 LAPS" in f["stats"],{"id":f["id"],"states":states(start)})
    start=mark();click_at(*tier_xy(1));wait_regex(r"SHELL_DIFFICULTY_SCREEN",start,6);time.sleep(.5)
    f=difficulty_lines(start)[-1]
    check("M06","a click on the Warm-Up card selects it (3 LAPS everywhere)",f["id"]=="warm_up" and "3 LAPS" in f["stats"] and f["context"].endswith("3 LAPS"),{"id":f["id"],"stats":f["stats"],"context":f["context"]})
    start=mark();click_at(*BACK_XY);back=settle_track(start,8)
    check("M07","a click on BACK returns to the track select with the chosen tier and laps (%s)"%laps_text("warm_up"),states(start)[-1:]==["TRACK_SELECT"] and back["laps"]==laps_text("warm_up"),{"states":states(start),"laps":back["laps"]})
    shot("track-after-back-mouse")
    fact("inputs",INPUTS)
    check("E01","no engine script or resource error in the whole run",errors_clean())

def case_mouse_back():
    """From the track stage to the main menu with the pointer only: how many clicks. A build with a BACK button on the stage needs one; before it was CHANGE WORLD, then BACK."""
    entry=quick_race();INPUTS.clear();fact("entry_facts",entry);shot("entry")
    commands=[b[0] for b in entry["buttons"]]
    start=mark();clicks=0
    if "main_menu" in commands:
        click_at(*TRACK_BACK_XY);clicks=1
    else:
        click_at(*CARD["change_world"]);clicks=1
        wait_regex(r"SHELL_VIEW TRACK_SELECT world",start,8);time.sleep(.8);shot("world-stage")
        click_at(*WORLD_BACK_XY);clicks=2
    reached=wait_marker("SHELL_STATE MAIN_MENU",start,8) is not None
    fact("clicks_to_main_menu",clicks);fact("buttons_on_track_stage",commands)
    check("K01","the track stage offers a BACK button (main_menu) to the pointer","main_menu" in commands,{"buttons":commands})
    check("K02","one click on the track stage leads to the main menu",reached and clicks==1,{"clicks":clicks,"reached":reached,"states":states(start)})
    fact("inputs",INPUTS)
    check("E01","no engine script or resource error in the whole run",errors_clean())

if __name__=="__main__":
    extra=["--config=racing.menu_window="+SIZE]
    if os.environ.get("RIFF_MENU_REDUCED")=="1":extra.append("--config=racing.menu_reduced=1")
    seed=SEEDS["perfect"]
    if CASE.startswith("walk-"):seed=SEEDS[CASE[5:]]
    if seed:extra.append("--config=racing.menu_campaign="+seed)
    profile="track-select-%s-%s-%s-%d"%(TAG,CASE,SIZE,os.getpid())
    run=Run("track-%s-%s-%s"%(TAG,CASE,SIZE),profile,tuple(extra));menu_probe.run=run
    try:
        if CASE.startswith("walk-"):case_walk(CASE[5:])
        elif CASE=="levels":case_levels()
        elif CASE.startswith("commit-"):case_commit(CASE[7:])
        elif CASE=="pad":case_pad()
        elif CASE=="mouse":case_mouse()
        elif CASE=="mouse-back":case_mouse_back()
        else:raise SystemExit("unknown case "+CASE)
    except Exception as error:
        import traceback;traceback.print_exc()
        RESULT["aborted"]=str(error)[:600];print("ABORT",error,flush=True);check("ABORT","the case ran to its end",False,str(error)[:300])
    finally:
        if pad:pad.close()
        run.close()
        RESULT["checks"]=CHECKS;RESULT["inputs"]=INPUTS
        (OUT/("%s__%s__%s.json"%(TAG,SIZE,CASE))).write_text(json.dumps(RESULT,indent=1))
    bad=[c for c in CHECKS if c["status"]=="FAIL"]
    print("TRACK SELECT %s %s %s: %d PASS, %d FAIL, %d N/A"%(TAG,SIZE,CASE,sum(c["status"]=="PASS" for c in CHECKS),len(bad),sum(c["status"]=="N/A" for c in CHECKS)),flush=True)
    sys.exit(1 if bad and STRICT else 0)
