#!/usr/bin/env python3
"""Championship overview probe (UI sprint 2, package 08): the five-race journey, the series standing, resuming and going back.

    championship_overview_probe.py <engine> <WxH> <case> <tag>

Every case is one engine run with its own throwaway profile; the saved championship comes from the probe fixtures `racing.menu_series=...`
(game/app/campaign_probe.lua), which finish races through the real manager.accept, so points, table and route are the production rules.
The player (Mika, first driver of the grid) finishes the five races 2nd, 4th, 1st, 6th, 3rd = 20, 13, 25, 9, 16 points (the championship points table).

Cases:
  hub-new | hub-partial | hub-dnf | hub-late | hub-done | hub-damaged | hub-roster | hub-tracks | hub-roster-partial | hub-tracks-partial
           keyboard: title -> main menu -> WORLD CHAMPIONSHIP -> the hub; the texts the hub draws (SHELL_HUB_FACTS: meta line, card, primary action, secondary
           buttons, the five route cards), a screenshot, the focus, Esc returns to the main menu. new = no series, partial = 2 races finished, dnf = 3 finished with
           a DNF in race 2, late = 4 finished, done = all five (finale not watched), damaged = the saved series is unreadable (kept as recovery data),
           roster / tracks = a series that cannot be resumed (no race driven); roster-partial / tracks-partial = the same after 2 finished races (fixtures
           roster:2 / tracks:2): the standing stays in the notice, the driven races stay DONE, the rest is ON HOLD
  resume   hub-partial, Enter on the focused primary action: race 3 of the series loads (track, race index, driver, tier), no question in between
  menu     hub-partial from the main menu: CONTINUE CHAMPIONSHIP is the first row and one Enter loads race 3
  back     hub-partial: STANDINGS and back, Esc order (standings -> hub -> main menu); the hub is unchanged and the profile file is byte-identical
  finale   hub-done: THE FINALE first, one Enter, the ceremony, back to the hub (the new series now comes first, the finished series is still shown)
  confirm-damaged | confirm-roster | confirm-tracks | confirm-roster-partial
           the first Enter on the primary action opens the replace question (its title is checked), Esc keeps everything (card unchanged, profile file
           byte-identical), "Start New" starts race 1
  legacy         a REAL old save (RIFF_CHAMP_OVERVIEW_PROFILE=<name of a copy>): the hub shows it as a series, its standings open, the file stays byte-identical
  blocked-enter  the same series: Enter on the focused primary action of its standings page starts no race and leads to the hub (it was NEXT RACE, refused)
  blocked-table  hub-roster-partial: STANDINGS opens the standings of the kept series, Esc returns to the unchanged hub (the focus returns to START NEW CHAMPIONSHIP),
           Esc leaves to the main menu, the profile file is byte-identical
  pad | pad-done | pad-damaged | pad-roster
           a virtual Linux pad, no keyboard: hub-partial (STANDINGS, B, B, CONTINUE -> race 3); the finale and back; the replace question with B / A
  mouse    the pointer: STANDINGS, CHAMPIONSHIP HUB, BACK, CONTINUE CHAMPIONSHIP -> race 3

The expected place, points, leader and gap come from oracle(): the championship points table and the documented tie-break, computed independently of the game.

Output: one CHECK line per expectation (PASS/FAIL with the observed values), RESULT lines for raw facts, <evidence>/<tag>__<size>__<case>.json and screenshots
<evidence>/<tag>__<size>__<case>__<name>.png. The evidence directory is RIFF_CHAMP_OVERVIEW_EVIDENCE (default build/evidence/championship-overview).
RIFF_CHAMP_OVERVIEW_STRICT=0 records every case and never fails (used to measure a build before the change).
Run it inside xvfb-run (or build/scratch/bin/xvfb-run): the probe injects keys and moves a pointer, so it must never run on the real desktop.
"""
import ctypes,hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
os.environ.setdefault("RIFF_CHAMP_OVERVIEW_EVIDENCE",str(ROOT/"build/evidence/championship-overview"))
OUT=Path(os.environ["RIFF_CHAMP_OVERVIEW_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)          # menu_probe.Run writes its engine logs there
STRICT=os.environ.get("RIFF_CHAMP_OVERVIEW_STRICT","1")!="0"
AUDIT=os.environ.get("RIFF_CHAMP_OVERVIEW_AUDIT")=="1"          # racing.layout_audit=1: the shell measures every text rectangle of the hub (common/layout_audit.lua)
import menu_probe
from menu_probe import Run,key

W,H=(int(v) for v in SIZE.split("x"))
SCALE=min(W/1280,H/720)
BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back"}
RESULT={"tag":TAG,"size":SIZE,"case":CASE};CHECKS=[]
run=None;pad=None
INPUTS=[]                                   # every press the probe made, in order: ("key"|"pad"|"click", name)

# --- expectations, from the project data and the points table, never from the screen under test --------------------------------------------
TRACK_NAMES=["IRON CHORUS","RAZORLINE RIOT","CATHEDRAL CIRCUIT","THUNDERFORGE","FROSTFIRE RUN"]     # the metal championship order (game/content/foundation/championships)
POINTS=json.load(open(ROOT/"game/content/foundation/results.json"))["championship_points"]
PLAYER_PLACE=[2,4,1,6,3]
def ordinal(n): return "%d%s"%(n,"TH" if 10<=n%100<=20 else {1:"ST",2:"ND",3:"RD"}.get(n%10,"TH"))
def player_points(race,dnf=False): return 0 if dnf else POINTS[PLAYER_PLACE[race-1]-1]      # race is 1-based
SERIES={"new":"","partial":"partial:2","dnf":"partial:3:dnf","late":"partial:4","done":"done","damaged":"damaged","roster":"roster","tracks":"tracks","roster-partial":"roster:2","tracks-partial":"tracks:2"}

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
def words(value): return re.sub(r"\s+"," ",(value or "").replace("_"," ")).strip()
def hub_facts(start=0):
    """The last SHELL_HUB_FACTS line after `start`: the texts the hub draws (meta line, primary action and its sub line, secondary buttons, the route cards)."""
    found=re.findall(r"SHELL_HUB_FACTS ([^\r\n]+)",tail(start))
    if not found:return None
    raw=dict(re.findall(r"(\w+)=(\S*)",found[-1]))
    f={"meta":words(raw.get("meta")),"primary":words(raw.get("primary")),"sub":words(raw.get("sub")),"error":words(raw.get("error")),
       "secondary":[words(s) for s in raw.get("secondary","").split("|") if s],"route":[]}
    for entry in raw.get("route","").split("|"):
        if entry:
            parts=(entry.split(":")+["",""])[:4]      # name:state:label[:chip]; a build before package 08 prints three fields
            f["route"].append({"name":words(parts[0]),"state":parts[1],"label":words(parts[2]),"chip":words(parts[3])})
    kind,_,rest=raw.get("card","none:").partition(":")      # the hub's top-right card: standing / notice / none (absent before package 08)
    f["card"]={"kind":kind,"texts":[words(t) for t in rest.split("~") if t]}
    f["has_card_field"]="card" in raw
    return f
def standing_actions(start=0):
    """The commands of the standings page: SHELL_CHAMP_ACTIONS a|b|c (the last such line after `start`)."""
    found=re.findall(r"SHELL_CHAMP_ACTIONS ([^\r\n]+)",tail(start))
    return found[-1].split("|") if found else []
def hub_line(start=0):
    """The commands and focus of the hub: SHELL_HUB a|b|c focus=N."""
    found=re.findall(r"SHELL_HUB ([^\r\n]+?) focus=(\d+)",tail(start))
    return (found[-1][0].split("|"),int(found[-1][1])) if found else ([],0)
def states(start=0): return re.findall(r"SHELL_STATE (\w+)",tail(start))
def errors_clean(): return "ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text()
def main_actions():
    current=text()[text().rfind("SHELL_STATE MAIN_MENU"):]
    found=re.findall(r"SHELL_MAIN_ACTIONS ([^\r\n]+)",current)
    return found[-1].split("|") if found else []

def to_main_menu():
    # A fresh profile starts with the intro; a profile that has seen it (every real old save) opens on the title screen.
    deadline=time.monotonic()+50          # the same limit run.wait() has always had
    while "SHELL_STATE INTRO" not in text() and "SHELL_STATE TITLE" not in text():
        if time.monotonic()>deadline or run.process.poll() is not None:raise RuntimeError("Timeout SHELL_STATE INTRO or TITLE")
        time.sleep(.2)
    pointer(W-3,H-3);time.sleep(.2)
    if "SHELL_STATE TITLE" not in text():press("Escape")
    run.wait("SHELL_STATE TITLE");run.wait("SHELL_SCENE showcase");time.sleep(.5)
    press("Return");run.wait("SHELL_STATE MAIN_MENU");time.sleep(1.2)
def open_hub(move=None,confirm=None):
    """Main menu -> WORLD CHAMPIONSHIP -> the hub. Returns (facts, commands, focus, mark before the Confirm)."""
    to_main_menu();actions=main_actions();fact("main_actions",actions)
    start=mark()
    if move:
        menu_probe.main_focus(run,"championship",move);confirm()
    else:
        menu_probe.main_focus(run,"championship",press);press("Return")
    wait_regex(r"SHELL_HUB_FACTS",start,20);time.sleep(1.6)
    commands,focus=hub_line(start)
    return hub_facts(start),commands,focus,start


# --- the oracle: the table the championship rules give for the seeded races (an independent reimplementation of the documented tie-break:
# points, then more finishes in 1st, 2nd, ..., then the better place of the last race, then the driver id) ------------------------------------
RACERS=json.load(open(ROOT/"game/content/racers.json"))["drivers"]
GRID=[i for i,d in sorted(RACERS.items(),key=lambda kv:kv[1]["roster_index"]) if d.get("available",True)]
NAME={i:d["display_name"].upper() for i,d in RACERS.items()}
def oracle(races,dnf_race=None):
    """The seeded series after `races` races: the player (GRID[0]) finishes PLAYER_PLACE (race `dnf_race` = DNF); the other eleven fill the remaining places, rotated by one each race."""
    player,others=GRID[0],GRID[1:]
    pts={i:0 for i in GRID};fin={i:[0]*12 for i in GRID};last={i:13 for i in GRID}
    for race in range(1,races+1):
        lost=race==dnf_race;place=12 if lost else PLAYER_PLACE[race-1]
        n=0;result={}
        for position in range(1,13):
            if position!=place:
                n+=1;result[others[(n-1+race-1)%len(others)]]=(position,"finished")
        result[player]=(place,"dnf" if lost else "finished")
        for driver,(position,status) in result.items():
            if status=="finished":
                pts[driver]+=POINTS[position-1];last[driver]=position;fin[driver][position-1]+=1
            else:last[driver]=13
    order=sorted(GRID,key=lambda i:(-pts[i],[-c for c in fin[i]],last[i],i))
    pos=order.index(player)+1
    return {"pos":pos,"pts":pts[player],"leader":order[0],"leader_pts":pts[order[0]],"second":order[1],"second_pts":pts[order[1]],"order":order}

def layout_audit(ctx="CHAMPIONSHIP_SETUP"):
    """The shell's own layout audit of a screen (the hub by default; RIFF_CHAMP_OVERVIEW_AUDIT=1): judged once the text rectangles stopped moving. Returns (summary, findings, items) or None."""
    if not AUDIT:return None
    deadline=time.monotonic()+14
    while "LAYOUT_AUDIT "+ctx+" " not in text():
        if time.monotonic()>deadline or run.process.poll() is not None:return None
        time.sleep(.2)
    time.sleep(.3)
    from layout_probe import parse
    items,findings,summary=parse(text(),ctx)
    return summary,findings,items
def check_standings_layout(audit,label):
    """L10 the standings page: nothing clipped, past the edge, overlapping or spilling (small / tight text is the page's own, older, and is only reported)."""
    if audit is None:
        check("L10","the shell's layout audit of the standings page finds nothing clipped, past the edge, overlapping or spilling (RIFF_CHAMP_OVERVIEW_AUDIT=1)",None,"audit not run");return
    summary,findings,items=audit
    counts={k:int(summary.get(k,0)) for k in ("clipped","edge","overlaps","spill","small","tight","margin")}
    fact("standings_audit",summary);fact("standings_findings",findings[:24])
    caps=[i["cap"] for i in items if i["kind"]=="text" and i["text"].strip()]
    if caps:fact("standings_smallest_cap_px",min(caps))
    check("L10","the standings page (%s): nothing clipped, past the edge, overlapping or spilling"%label,all(counts[k]==0 for k in ("clipped","edge","overlaps","spill")),counts)
def check_layout(audit):
    """L01 no clipped / edge / small / overlapping / spilling text in the hub; L02 the smallest capital height of any text (px) is reported with the 18-unit floor."""
    if audit is None:
        check("L01","the shell's layout audit of the hub finds nothing (RIFF_CHAMP_OVERVIEW_AUDIT=1)",None,"audit not run");return
    summary,findings,items=audit
    counts={k:int(summary.get(k,0)) for k in ("clipped","edge","margin","small","overlaps","spill","tight")}
    fact("layout_audit",summary);fact("layout_findings",findings[:24])
    check("L01","the shell's layout audit of the hub: no clipped, edge, small, overlapping or spilling text",all(counts[k]==0 for k in ("clipped","edge","small","overlaps","spill")),counts)
    caps=[i["cap"] for i in items if i["kind"]=="text" and i["text"].strip()]
    if caps:fact("smallest_cap_px",min(caps))
    fact("audit_text_items",len(caps))
    try:        # contrast of every text against the pixels around it, from the screenshot of this very state (a stale screenshot measures nothing)
        from layout_pixels import summarize_contrast
        summarize_contrast(path("hub"),items,findings,summary,"CHAMPIONSHIP_SETUP",H,bool(RESULT.get("stale_hub")))
        fact("min_contrast",summary.get("min_contrast"));fact("low_contrast_items",summary.get("low_contrast"))
        check("L03","no text of the hub is below the audit's contrast floor",None if summary.get("low_contrast")=="NM" else summary.get("low_contrast")=="0",
            {"low":summary.get("low_contrast"),"min":summary.get("min_contrast")})
    except Exception as error:
        fact("contrast_error",str(error)[:200])

# --- checks shared by the hub cases ----------------------------------------------------------------------------------------------------------
KIND={"new":dict(done=0),"partial":dict(done=2),"dnf":dict(done=3,dnf=2),"late":dict(done=4),"done":dict(done=5),"damaged":dict(done=0),"roster":dict(done=0,blocked=True),"tracks":dict(done=0,blocked=True),"roster-partial":dict(done=2,blocked=True),"tracks-partial":dict(done=2,blocked=True)}
SWAPPED=[TRACK_NAMES[1],TRACK_NAMES[0]]+TRACK_NAMES[2:]        # the "tracks" fixture: a series saved with its first two tracks swapped
def expected_route(kind):
    k=KIND[kind];names=SWAPPED if kind.startswith("tracks") else TRACK_NAMES;out=[]
    for i in range(5):
        if i<k["done"]:
            dnf=k.get("dnf")==i+1
            label="DNF / +0 PTS" if dnf else "%s / +%d PTS"%(ordinal(PLAYER_PLACE[i]),POINTS[PLAYER_PLACE[i]-1])
            out.append({"name":names[i],"state":"done","label":label,"chip":"DONE"})
        elif i==k["done"] and kind!="done" and not k.get("blocked"):out.append({"name":names[i],"state":"next","label":"NEXT RACE","chip":""})
        else:out.append({"name":names[i],"state":"later","label":"ON HOLD" if k.get("blocked") else "LATER","chip":""})
    return out
def check_route(f,kind):
    """R01 five cards in the series' order; R02 the states; R03 the state word under each name (the player's own place and points on a finished one); R04 the DONE word."""
    route=f["route"];want=expected_route(kind)
    check("R01","five route cards in the series' order",[r["name"] for r in route]==[w["name"] for w in want],[r["name"] for r in route])
    check("R02","card states: %d done, then the next race, then later ones"%KIND[kind]["done"],[r["state"] for r in route]==[w["state"] for w in want],[r["state"] for r in route])
    check("R03","the line under each name: the player's own place and points when driven, else NEXT RACE / LATER",[r["label"] for r in route]==[w["label"] for w in want],{"seen":[r["label"] for r in route],"want":[w["label"] for w in want]})
    check("R04","every driven card says DONE in its corner",[r["chip"] for r in route]==[w["chip"] for w in want],[r["chip"] for r in route])
def check_standing(f,kind):
    k=KIND[kind];o=oracle(k["done"],k.get("dnf"));card=f["card"];texts=card["texts"]+[""]*4
    complete=k["done"]==5
    check("S01","a card shows the series standing",card["kind"]=="standing",card["kind"])
    check("S02","the place is the one the championship table gives (%s)"%ordinal(o["pos"]),texts[1]==ordinal(o["pos"]),texts[1])
    check("S03","the points are the player's own sum (%d)"%o["pts"],texts[2]=="%d PTS"%o["pts"],texts[2])
    kicker="FINAL STANDING / 5 RACES" if complete else "SERIES STANDING / %d OF 5 RACES DONE"%k["done"]
    check("S04","the card says how far the series is",texts[0]==kicker,texts[0])
    if o["pos"]==1:line="YOU ARE THE CHAMPION" if complete else "YOU LEAD / %d AHEAD OF %s"%(o["pts"]-o["second_pts"],NAME[o["second"]])
    elif complete:line="CHAMPION %s / %d PTS"%(NAME[o["leader"]],o["leader_pts"])
    else:line="LEADER %s / %d PTS / %d BEHIND"%(NAME[o["leader"]],o["leader_pts"],o["leader_pts"]-o["pts"])
    check("S05","leader and gap (or the lead, or the champion) are named",texts[3]==line,{"seen":texts[3],"want":line})
    check("S06","the small meta line carries no second copy of the series number","SERIES #" not in f["meta"],f["meta"])
    fact("oracle",{"place":o["pos"],"points":o["pts"],"leader":NAME[o["leader"]],"leader_points":o["leader_pts"]})

def case_hub(kind):
    f,commands,focus,start=open_hub()
    fact("facts",f);fact("commands",commands);fact("focus",focus);fact("series_spec",SERIES[kind])
    shot("hub")
    check("H00","the hub reports what it draws (SHELL_HUB_FACTS)",f is not None)
    if f is None:return
    focused=commands[focus-1] if focus else None
    check("H01","the hub names no error line before anything was pressed",f["error"]=="",f["error"])
    if AUDIT:check_layout(layout_audit())
    if kind=="new":
        check_route(f,kind)
        check("A01","START CHAMPIONSHIP is the primary action and holds the focus",f["primary"]=="START CHAMPIONSHIP" and focused=="champ_start",{"primary":f["primary"],"focused":focused})
        check("S00","a fresh championship shows no standing card",f["card"]["kind"]=="none" and "SERIES #" not in f["meta"],{"card":f["card"]["kind"],"meta":f["meta"]})
    elif kind in ("partial","dnf","late"):
        done=KIND[kind]["done"]
        check_route(f,kind);check_standing(f,kind)
        check("A01","CONTINUE CHAMPIONSHIP is the primary action and holds the focus",f["primary"]=="CONTINUE CHAMPIONSHIP" and (focused or "").startswith("champ_resume:"),{"primary":f["primary"],"focused":focused})
        check("A02","the primary line names the next race and its track","RACE %d OF 5"%(done+1) in f["sub"] and TRACK_NAMES[done] in f["sub"],f["sub"])
        check("A03","standings and a confirmed new series stay one step away",f["secondary"]==["STANDINGS","NEW CHAMPIONSHIP","BACK"],f["secondary"])
    elif kind=="done":
        check_route(f,kind);check_standing(f,kind)
        check("A01","a finished series whose finale was never watched offers THE FINALE first, focused",f["primary"]=="WATCH THE FINALE" and focused=="champ_ceremony",{"primary":f["primary"],"focused":focused})
        check("A02","the new series is behind it, not the focused action",f["secondary"][:2]==["FINAL STANDINGS","NEW CHAMPIONSHIP"] if f["primary"]=="WATCH THE FINALE" else False,{"primary":f["primary"],"secondary":f["secondary"]})
    elif kind=="damaged":
        check_route(f,kind)
        check("N01","the hub says the saved series can't be read, and that career and trophies are safe",f["card"]["kind"]=="notice" and f["card"]["texts"][:2]==["THE SAVED SERIES CAN'T BE READ","YOUR CAREER AND TROPHIES ARE SAFE."],f["card"])
        check("N02","it says starting a new one replaces the damaged series",f["card"]["texts"][2:3]==["A NEW CHAMPIONSHIP REPLACES THE DAMAGED SERIES."],f["card"]["texts"])
        check("N03","the action stays START CHAMPIONSHIP, focused, and asks before it replaces",f["primary"]=="START CHAMPIONSHIP" and focused=="champ_start" and "ASKS BEFORE" in f["sub"],{"primary":f["primary"],"sub":f["sub"]})
    elif kind in ("roster","tracks","roster-partial","tracks-partial"):
        check_route(f,kind)
        base=kind.split("-")[0];done=KIND[kind]["done"]
        reason={"roster":"A DRIVER OF THIS SERIES IS NO LONGER IN THE GAME.","tracks":"THE WORLD'S TRACK LIST CHANGED SINCE IT WAS SAVED."}[base]
        check("N01","the hub says the series can't be continued and why",f["card"]["kind"]=="notice" and f["card"]["texts"][:2]==["THIS SERIES CAN'T BE CONTINUED",reason],f["card"])
        if done:
            o=oracle(done)
            kept="YOUR SERIES: %s / %d PTS AFTER %d OF 5 RACES"%(ordinal(o["pos"]),o["pts"],done)
            check("N04","a series with results keeps its standing in the notice, from the championship table (%s)"%kept,f["card"]["texts"][2:3]==[kept],f["card"]["texts"])
            check("N05","only STANDINGS and BACK stay besides the new series (the standings of the kept series stay readable)",f["secondary"]==["STANDINGS","BACK"],f["secondary"])
            fact("oracle",{"place":o["pos"],"points":o["pts"]})
        check("N02","CONTINUE is not offered (it would be refused); the offered action is a new series, focused",not any(c.startswith("champ_resume") for c in commands) and f["primary"]=="START NEW CHAMPIONSHIP" and focused=="champ_start",{"commands":commands,"primary":f["primary"]})
        check("N03","the series number of a series that never ran is not printed","SERIES #" not in f["meta"],f["meta"])
    check("E01","no engine script or resource error in the whole run",errors_clean())
    # Esc leads back to the main menu
    start=mark();press("Escape");wait_marker("SHELL_STATE MAIN_MENU",start,8);time.sleep(.5)
    check("B01","Esc in the hub returns to the main menu",states(start)[-1:]==["MAIN_MENU"],states(start))

# --- the paths: resume, back, finale, confirm, controller, pointer ------------------------------------------------------------------------------
def hub_focus():
    found=re.findall(r"SHELL_FOCUS CHAMPIONSHIP_SETUP (\d+)",text());return int(found[-1]) if found else 0
def go_to(command,commands,start_focus):
    """Move the focus from the primary action (focus `start_focus`) to `command` with the arrow keys: Down to the secondary row, Right along it."""
    index=commands.index(command)+1
    if index==start_focus:return
    press("Down");
    for _ in range(index-start_focus-1):press("Right")
def context(start,timeout=90):
    found=wait_regex(r"SHELL_RACE_CONTEXT ([^\r\n]+)",start,timeout)
    return dict(re.findall(r"(\w+)=(\S*)",found.group(1)))
def save_digest():
    found=re.findall(r"SHELL_SAVE_PATH ([^\r\n]+)",text())
    if not found:return None
    p=Path(found[-1].strip());return hashlib.md5(p.read_bytes()).hexdigest() if p.exists() else "absent"
def expect_race_three(c,label):
    check(label+"1","the race that loads is the series' own: championship, Mika, the saved Headliner tier",c.get("championship")=="true" and c.get("driver")=="mika_blaze" and c.get("difficulty")=="headliner",c)
    check(label+"2","...and it is race 3 on Cathedral Circuit",None if "race_index" not in c else (c.get("race_index")=="3" and c.get("track")=="cathedral_of_ash"),{"race_index":c.get("race_index"),"track":c.get("track")})

def case_resume():
    f,commands,focus,start=open_hub();INPUTS.clear()
    shot("hub")
    before=len(INPUTS);t0=mark();press("Return");c=context(t0)
    expect_race_three(c,"U")
    check("U03","one Enter on the hub starts the race (no question between the hub and the race)",len(INPUTS)-before==1 and "SHELL_CONFIRM " not in tail(t0) and "SHELL_CHAMP_CONFIRM" not in tail(t0),{"inputs":len(INPUTS)-before})
    fact("inputs_from_hub",len(INPUTS)-before)
    check("E01","no engine script or resource error in the whole run",errors_clean())
def case_menu():
    to_main_menu();actions=main_actions();fact("main_actions",actions);shot("menu")
    check("M01","CONTINUE CHAMPIONSHIP is the first row of the main menu",actions[:1]==["champ_resume:metal"],actions)
    INPUTS.clear();t0=mark();press("Return");c=context(t0)
    expect_race_three(c,"M0")
    check("M04","from the main menu: one Enter loads race 3 of the series",len(INPUTS)==1,len(INPUTS))
    check("E01","no engine script or resource error in the whole run",errors_clean())
def case_back():
    f,commands,focus,start=open_hub();digest=save_digest();fact("hub_before",f)
    go_to("champ_table",commands,focus);t0=mark();press("Return");wait_marker("SHELL_STATE CHAMPIONSHIP_STANDINGS",t0,10);time.sleep(1.2);shot("standings")
    check("K01","STANDINGS opens the standings of the series",states(t0)[-1:]==["CHAMPIONSHIP_STANDINGS"],states(t0))
    acts=standing_actions(t0);fact("standings_actions",acts)
    if AUDIT:check_standings_layout(layout_audit("CHAMPIONSHIP_STANDINGS"),"running series")
    check("K07","a running series keeps NEXT RACE first on its standings page",acts[:1]==["champ_continue"],acts)
    t1=mark();press("Escape");wait_regex(r"SHELL_HUB_FACTS",t1,10);time.sleep(1.4)
    again=hub_facts(t1);cmds,foc=hub_line(t1)
    check("K02","Esc in the standings returns to the hub",states(t1)[-1:]==["CHAMPIONSHIP_SETUP"] and again is not None,states(t1))
    check("K03","the hub is unchanged on the way (route, card, primary, secondary)",again is not None and all(again[k]==f[k] for k in ("route","card","primary","sub","secondary","meta")),{"first":f,"again":again})
    check("K04","the focus returns to the primary action",cmds[foc-1].startswith("champ_resume:") if cmds else False,{"focus":foc,"commands":cmds})
    t2=mark();press("Escape");wait_marker("SHELL_STATE MAIN_MENU",t2,8);time.sleep(.5)
    check("K05","Esc in the hub returns to the main menu",states(t2)[-1:]==["MAIN_MENU"],states(t2))
    check("K06","nothing on the way touched the saved profile",save_digest()==digest,{"before":digest,"after":save_digest()})
    check("E01","no engine script or resource error in the whole run",errors_clean())
def case_blocked_table():
    """A series with results that can't be continued (roster:2): its standings stay readable, and nothing on the way touches the save."""
    f,commands,focus,start=open_hub();digest=save_digest();fact("hub_before",f);fact("commands",commands)
    check("T01","the hub offers STANDINGS (and no CONTINUE) for the kept series",f is not None and "champ_table" in commands and not any(c.startswith("champ_resume") for c in commands),commands)
    go_to("champ_table",commands,focus);t0=mark();press("Return");wait_marker("SHELL_STATE CHAMPIONSHIP_STANDINGS",t0,10);time.sleep(1.2);shot("standings")
    check("T02","STANDINGS opens the standings of the kept series",states(t0)[-1:]==["CHAMPIONSHIP_STANDINGS"],states(t0))
    acts=standing_actions(t0);fact("standings_actions",acts)
    if AUDIT:check_standings_layout(layout_audit("CHAMPIONSHIP_STANDINGS"),"series on hold")
    check("T07","the standings page offers the hub first and the career, not NEXT RACE (the flow would refuse it)",acts[:2]==["championship","career"] and "champ_continue" not in acts,acts)
    t1=mark();press("Escape");wait_regex(r"SHELL_HUB_FACTS",t1,10);time.sleep(1.4)
    again=hub_facts(t1);cmds,foc=hub_line(t1)
    check("T03","Esc returns to the hub, unchanged (route, card, primary, secondary, meta)",again is not None and f is not None and all(again[k]==f[k] for k in ("route","card","primary","sub","secondary","meta")),{"first":f,"again":again})
    check("T04","the focus returns to the offered action, START NEW CHAMPIONSHIP",bool(cmds) and cmds[foc-1]=="champ_start",{"focus":foc,"commands":cmds})
    t2=mark();press("Escape");wait_marker("SHELL_STATE MAIN_MENU",t2,8);time.sleep(.5)
    check("T05","Esc in the hub returns to the main menu",states(t2)[-1:]==["MAIN_MENU"],states(t2))
    check("T06","nothing on the way touched the saved profile",save_digest()==digest,{"before":digest,"after":save_digest()})
    check("E01","no engine script or resource error in the whole run",errors_clean())
def case_blocked_enter():
    """Enter on the focused primary action of the standings page of a series that can't be continued (roster:2). It used to be NEXT RACE, which the flow refuses
    (the page stayed, nothing happened); now it is CHAMPIONSHIP HUB and leads to the hub, where the notice says why."""
    f,commands,focus,start=open_hub()
    go_to("champ_table",commands,focus);t0=mark();press("Return");wait_marker("SHELL_STATE CHAMPIONSHIP_STANDINGS",t0,10);time.sleep(1.2)
    acts=standing_actions(t0);fact("standings_actions",acts)
    shot("standings");t1=mark();press("Return");time.sleep(2.4);seen=states(t1);out=tail(t1);shot("after-enter")
    fact("after_enter_states",seen)
    check("T08","Enter on the standings page starts no race (the series can't be continued)","SHELL_STATE RACE_LOADING" not in out and "SHELL_RACE_CONTEXT" not in out,seen)
    check("T09","...it leads somewhere: the hub, where the notice says why",seen[-1:]==["CHAMPIONSHIP_SETUP"],seen)
    check("E01","no engine script or resource error in the whole run",errors_clean())
def case_legacy():
    """A REAL old save (written by an older build, copied to RIFF_CHAMP_OVERVIEW_PROFILE under a new name so the original stays untouched): the current game loads it,
    the hub shows it as the series it is (not as damaged), its standings open, and nothing on the way rewrites the file."""
    f,commands,focus,start=open_hub();digest=save_digest();fact("facts",f);fact("commands",commands);fact("focus",focus)
    shot("hub")
    check("G01","the hub reports what it draws (SHELL_HUB_FACTS)",f is not None)
    if f is None:return
    texts=" / ".join(f["card"]["texts"])
    check("G02","the old series is shown as a series (a standing card or a continue notice), not as unreadable",f["card"]["kind"] in ("standing","notice") and "CAN'T BE READ" not in texts,f["card"])
    check("G03","the route shows five cards",len(f["route"])==5,[r["name"] for r in f["route"]])
    if "champ_table" in commands:
        go_to("champ_table",commands,focus);t0=mark();press("Return");wait_marker("SHELL_STATE CHAMPIONSHIP_STANDINGS",t0,10);time.sleep(1.4);shot("standings")
        fact("standings_actions",standing_actions(t0))
        check("G04","STANDINGS opens the standings of the old series",states(t0)[-1:]==["CHAMPIONSHIP_STANDINGS"],states(t0))
        t1=mark();press("Escape");wait_regex(r"SHELL_HUB_FACTS",t1,10);time.sleep(1.2)
    check("G05","nothing on the way rewrote the old save (byte-identical)",save_digest()==digest,{"before":digest,"after":save_digest()})
    check("E01","no engine script or resource error in the whole run",errors_clean())
def leave_ceremony(back):
    """Back out of the ceremony. Its first Back/B during the reveal skips the reveal (existing behaviour, `skip()` in ui/championship/ceremony.lua), the next one leaves:
    press once, and again when the engine says it skipped. Returns (the mark before the first press, how many presses it took)."""
    t=mark();back();presses=1
    if wait_regex(r"SHELL_HUB_FACTS",t,4) is None and "SHOW_CEREMONY_SKIP" in tail(t):
        back();presses=2;wait_regex(r"SHELL_HUB_FACTS",t,15)
    time.sleep(1.6);fact("ceremony_back_presses",presses)
    return t,presses
def case_finale():
    f,commands,focus,start=open_hub();shot("hub")
    check("F00","the finished series offers THE FINALE first",f["primary"]=="WATCH THE FINALE" and commands[focus-1]=="champ_ceremony",{"primary":f["primary"],"focused":commands[focus-1]})
    t0=mark();press("Return");wait_marker("SHELL_STATE CHAMPIONSHIP_CEREMONY",t0,15);time.sleep(2.5);shot("ceremony")
    check("F01","Enter on the focused primary action opens the ceremony",states(t0)[-1:]==["CHAMPIONSHIP_CEREMONY"],states(t0))
    t1,_=leave_ceremony(lambda:press("Escape"));again=hub_facts(t1);cmds,foc=hub_line(t1);shot("hub-after")
    check("F02","leaving the ceremony returns to the hub, where the finale is now behind the new series",again is not None and again["primary"]=="START NEW CHAMPIONSHIP" and again["secondary"][:1]==["WATCH THE FINALE"],{"primary":again and again["primary"],"secondary":again and again["secondary"]})
    check("F03","the finished series is still shown (route and card unchanged)",again is not None and again["route"]==f["route"] and again["card"]==f["card"],{"first":f["card"],"again":again and again["card"]})
    check("E01","no engine script or resource error in the whole run",errors_clean())
def case_confirm(kind):
    f,commands,focus,start=open_hub();digest=save_digest();fact("facts",f)
    t0=mark();press("Return");time.sleep(1.8);out=tail(t0)
    shown=re.findall(r"SHELL_CHAMP_CONFIRM (\S+)",out);err=hub_facts(t0)
    asked=bool(shown) or "SHELL_CHAMP_ACTIONS champ_cancel|champ_restart" in out          # a build before package 08 opens the same question but does not log its title
    outcome=("confirm:"+words(shown[-1])) if shown else "confirm:(title not logged)" if asked else ("error:"+err["error"]) if err and err["error"] else "nothing"
    fact("enter_outcome",outcome);shot("after-enter")
    want={"damaged":"Replace damaged progress?","roster":"Replace saved progress?","tracks":"Replace saved progress?","roster-partial":"Replace saved progress?"}[kind]
    check("C01","the first Enter on the focused primary action asks the replacement question, and names what is replaced (no refusal message)",
        (outcome=="confirm:"+want) if shown else None if asked else False,outcome)
    if not asked:
        check("E01","no engine script or resource error in the whole run",errors_clean());return
    check("C02","the question names what is replaced and the save is untouched while it is open",save_digest()==digest,save_digest())
    t1=mark();press("Escape");wait_regex(r"SHELL_HUB_FACTS",t1,10);time.sleep(1.4);again=hub_facts(t1)
    check("C03","Esc keeps everything: back on the hub with the same notice, the save unchanged",again is not None and again["card"]==f["card"] and save_digest()==digest,{"card":again and again["card"],"digest":save_digest()})
    t2=mark();press("Return");wait_regex(r"SHELL_CHAMP_CONFIRM",t2,10);time.sleep(1.2)
    t3=mark();press("Right");press("Return");c=context(t3)
    check("C04","Start New (the second button) starts race 1 of a new series",c.get("championship")=="true" and ("race_index" not in c or c.get("race_index")=="1"),c)
    check("E01","no engine script or resource error in the whole run",errors_clean())
def case_pad():
    global pad
    pad=Pad()
    to_main_menu();fact("main_actions",main_actions())
    menu_probe.main_focus(run,"championship",lambda name:pad.down());start=mark();pad.a()
    wait_regex(r"SHELL_HUB_FACTS",start,20);time.sleep(1.6)
    f=hub_facts(start);commands,focus=hub_line(start);INPUTS.clear();fact("facts",f)
    check("P01","on the hub the focus is the primary CONTINUE CHAMPIONSHIP",commands[focus-1].startswith("champ_resume:"),{"focus":commands[focus-1] if focus else None})
    # D-pad down to STANDINGS, A opens the standings, B returns to the hub, B returns to the main menu
    pad.down();t0=mark();pad.a();wait_marker("SHELL_STATE CHAMPIONSHIP_STANDINGS",t0,10);time.sleep(1.2)
    check("P02","D-pad Down + A on STANDINGS opens the standings",states(t0)[-1:]==["CHAMPIONSHIP_STANDINGS"],states(t0))
    t1=mark();pad.b();wait_regex(r"SHELL_HUB_FACTS",t1,10);time.sleep(1.4);back=hub_facts(t1)
    check("P03","B in the standings returns to the hub",back is not None and states(t1)[-1:]==["CHAMPIONSHIP_SETUP"],states(t1))
    t2=mark();pad.b();wait_marker("SHELL_STATE MAIN_MENU",t2,8);time.sleep(.8)
    check("P04","B in the hub returns to the main menu",states(t2)[-1:]==["MAIN_MENU"],states(t2))
    # CONTINUE CHAMPIONSHIP is the first row: one A loads race 3
    menu_probe.main_focus(run,"champ_resume:metal",lambda name:pad.down());time.sleep(.3);t3=mark();pad.a();c=context(t3)
    expect_race_three(c,"P0");check("P07","the pad needed no keyboard anywhere on the way",all(k=="pad" for k,_ in INPUTS),INPUTS)
    fact("inputs",INPUTS);check("E01","no engine script or resource error in the whole run",errors_clean())
def pad_hub():
    """Main menu -> WORLD CHAMPIONSHIP -> hub with the virtual pad only; returns (facts, commands, focus, mark)."""
    global pad
    pad=Pad();to_main_menu();fact("main_actions",main_actions())
    menu_probe.main_focus(run,"championship",lambda name:pad.down());start=mark();pad.a()
    wait_regex(r"SHELL_HUB_FACTS",start,20);time.sleep(1.6)
    commands,focus=hub_line(start);INPUTS.clear()
    return hub_facts(start),commands,focus,start
def case_pad_done():
    f,commands,focus,start=pad_hub();fact("facts",f)
    check("D01","the pad lands on WATCH THE FINALE",f["primary"]=="WATCH THE FINALE" and commands[focus-1]=="champ_ceremony",{"primary":f["primary"],"focused":commands[focus-1]})
    t0=mark();pad.a();wait_marker("SHELL_STATE CHAMPIONSHIP_CEREMONY",t0,15);time.sleep(2.0)
    check("D02","A opens the ceremony",states(t0)[-1:]==["CHAMPIONSHIP_CEREMONY"],states(t0))
    t1,_=leave_ceremony(lambda:pad.b());again=hub_facts(t1)
    check("D03","B leaves the ceremony for the hub (the first B may skip the reveal), where START NEW CHAMPIONSHIP now comes first",again is not None and again["primary"]=="START NEW CHAMPIONSHIP",again and again["primary"])
    t2=mark();pad.b();wait_marker("SHELL_STATE MAIN_MENU",t2,8);time.sleep(.6)
    check("D04","B in the hub returns to the main menu",states(t2)[-1:]==["MAIN_MENU"],states(t2))
    check("D05","the pad needed no keyboard anywhere on the way",all(k=="pad" for k,_ in INPUTS),INPUTS)
    fact("inputs",INPUTS);check("E01","no engine script or resource error in the whole run",errors_clean())
def case_pad_confirm(kind):
    f,commands,focus,start=pad_hub();fact("facts",f);digest=save_digest()
    t0=mark();pad.a();wait_regex(r"SHELL_CHAMP_CONFIRM",t0,10);time.sleep(1.0)
    check("Q01","A on the focused primary action opens the replacement question",bool(re.search(r"SHELL_CHAMP_CONFIRM",tail(t0))),states(t0))
    check("Q02","the save is untouched while it is open",save_digest()==digest,save_digest())
    t1=mark();pad.b();wait_regex(r"SHELL_HUB_FACTS",t1,10);time.sleep(1.4);again=hub_facts(t1)
    check("Q03","B keeps everything: back on the hub with the same notice",again is not None and again["card"]==f["card"] and save_digest()==digest,{"card":again and again["card"]})
    t2=mark();pad.a();wait_regex(r"SHELL_CHAMP_CONFIRM",t2,10);time.sleep(1.0)
    t3=mark();pad.right();pad.a();c=context(t3)
    check("Q04","D-pad Right + A on Start New starts race 1 of a new series",c.get("championship")=="true" and ("race_index" not in c or c.get("race_index")=="1"),c)
    check("Q05","the pad needed no keyboard anywhere on the way",all(k=="pad" for k,_ in INPUTS),INPUTS)
    fact("inputs",INPUTS);check("E01","no engine script or resource error in the whole run",errors_clean())
def case_mouse():
    f,commands,focus,start=open_hub();INPUTS.clear();fact("facts",f)
    widths=[max(100,len(label)*11+44) for label in f["secondary"]];total=sum(widths);gap=min(14,(560-total)/(len(widths)-1)) if len(widths)>1 else 0
    xs=[];x=60
    for w in widths:xs.append(x+w/2);x+=w+gap
    t0=mark();click_at(xs[0],212);wait_marker("SHELL_STATE CHAMPIONSHIP_STANDINGS",t0,10);time.sleep(1.2)
    check("X01","a click on STANDINGS opens the standings",states(t0)[-1:]==["CHAMPIONSHIP_STANDINGS"],states(t0))
    t1=mark();click_at(1085,88);wait_regex(r"SHELL_HUB_FACTS",t1,10);time.sleep(1.4)
    check("X02","a click on CHAMPIONSHIP HUB returns to the hub",states(t1)[-1:]==["CHAMPIONSHIP_SETUP"],states(t1))
    t2=mark();click_at(xs[-1],212);wait_marker("SHELL_STATE MAIN_MENU",t2,8);time.sleep(1.0)
    check("X03","a click on BACK returns to the main menu",states(t2)[-1:]==["MAIN_MENU"],states(t2))
    t3=mark();click_at(268,408);c=context(t3)
    expect_race_three(c,"X0");fact("inputs",INPUTS);check("E01","no engine script or resource error in the whole run",errors_clean())

CASES={"hub-"+k:(lambda k=k:case_hub(k)) for k in SERIES}
CASES.update({"pad-done":case_pad_done,"pad-damaged":lambda:case_pad_confirm("damaged"),"pad-roster":lambda:case_pad_confirm("roster"),"resume":case_resume,"menu":case_menu,"back":case_back,"finale":case_finale,"pad":case_pad,"mouse":case_mouse,
    "confirm-damaged":lambda:case_confirm("damaged"),"confirm-roster":lambda:case_confirm("roster"),"confirm-tracks":lambda:case_confirm("tracks"),
    "confirm-roster-partial":lambda:case_confirm("roster-partial"),"blocked-table":case_blocked_table,"blocked-enter":case_blocked_enter,"legacy":case_legacy})

if __name__=="__main__":
    extra=["--config=racing.menu_window="+SIZE]
    if AUDIT:extra.append("--config=racing.layout_audit=1")
    if CASE.startswith("hub-"):spec=SERIES[CASE[4:]]
    elif CASE.startswith("confirm-"):spec=SERIES[CASE[8:]]
    elif CASE.startswith("pad-") and CASE[4:] in SERIES:spec=SERIES[CASE[4:]]
    elif CASE=="finale":spec="done"
    elif CASE in ("blocked-table","blocked-enter"):spec=SERIES["roster-partial"]
    elif CASE=="legacy":spec=""
    else:spec="partial:2"
    if spec:extra.append("--config=racing.menu_series="+spec)
    profile="champ-overview-%s-%s-%s-%d"%(TAG,CASE,SIZE,os.getpid())
    if CASE=="legacy":profile=os.environ["RIFF_CHAMP_OVERVIEW_PROFILE"]       # a copy of a real old save, made by the caller
    run=Run("champ-overview-%s-%s-%s"%(TAG,CASE,SIZE),profile,tuple(extra));menu_probe.run=run
    try:
        if CASE in CASES:CASES[CASE]()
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
    print("CHAMPIONSHIP OVERVIEW %s %s %s: %d PASS, %d FAIL, %d N/A"%(TAG,SIZE,CASE,sum(c["status"]=="PASS" for c in CHECKS),len(bad),sum(c["status"]=="N/A" for c in CHECKS)),flush=True)
    sys.exit(1 if bad and STRICT else 0)
