#!/usr/bin/env python3
"""Driver-select probe (UI sprint 2, package 05): all twelve drivers on the 3D stage, fast browsing, Back, re-entry, mouse, controller.

    driver_select_probe.py <engine> <WxH> <case> <tag>

Cases (one engine run each; every run has its own throwaway profile):
  browse   keyboard: the real path main menu -> World Championship hub -> driver select; focus every card in turn (screenshot + the facts the
           screen shows + where the kart stands in the frame), hold a direction key (fast browsing), Back and re-entry cycles, pick, start the series
  mouse    the same screen with the pointer: a first click previews, a second click picks, SELECT picks, BACK keeps the previous driver
  pad      a virtual Linux pad (real joystick driver): D-pad browsing incl. a held direction, B cancels, A picks
  leak     a running championship (racing.menu_series=valid): hub -> STANDINGS -> hub round trips; how many show karts the engine still holds
           (that route unloads the presentation scene each time, so it is the control case)
  commit-<driver id>   pick that driver by keyboard (card -> Enter) and start the series: the race must carry exactly that driver (one engine run per driver)
  finale   a completed series (show-review fixture): finale -> hub -> WATCH THE FINALE; the hub's show kart must not stay behind in the finale
           (both screens live in the same 3D scene, so only the scene's own clean-up can remove it)

Output: one CHECK line per expectation (PASS/FAIL with the observed values), RESULT lines for raw facts, <evidence>/<tag>__<size>__<case>.json and
screenshots <evidence>/<tag>__<size>__<case>__<name>.png. The evidence directory is RIFF_DRIVER_EVIDENCE (default build/evidence/driver-select).
RIFF_DRIVER_STRICT=0 records every case and never fails (used to measure a build before the change). RIFF_MENU_REDUCED=1 puts the profile on REDUCED MOTION.
Run it inside xvfb-run (or build/scratch/bin/xvfb-run): the probe injects keys and moves a pointer, so it must never run on the real desktop.
"""
import ctypes,hashlib,json,os,re,statistics,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
os.environ.setdefault("RIFF_DRIVER_EVIDENCE",str(ROOT/"build/evidence/driver-select"))
OUT=Path(os.environ["RIFF_DRIVER_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)          # menu_probe.Run writes its engine logs there
STRICT=os.environ.get("RIFF_DRIVER_STRICT","1")!="0"
import menu_probe
from menu_probe import Run,key

W,H=(int(v) for v in SIZE.split("x"))
SCALE=min(W/1280,H/720)
BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back"}
RESULT={"tag":TAG,"size":SIZE,"case":CASE};CHECKS=[]
run=None;pad=None
data=json.load(open(ROOT/"game/content/racers.json"))
IDS=list(data["drivers"].keys())     # roster order = card order (definitions.order / rules.grid)
assert len(IDS)==12
def expected(driver_id):
    d=data["drivers"][driver_id];kart=data["karts"][d["fixed_kart"]]
    return {"name":d["display_name"].upper(),"number":d["roster_index"],"kart":kart["display_name"]}

def path(label): return OUT/("%s__%s__%s__%s.png"%(TAG,SIZE,CASE,label))
def fact(key_,value):
    RESULT[key_]=value;print("RESULT %s=%s"%(key_,json.dumps(value)),flush=True)
def check(case_id,description,ok,detail=""):
    """ok=None records the check as N/A (the build under test does not print the diagnostic it needs)."""
    status="N/A" if ok is None else "PASS" if ok else "FAIL"
    CHECKS.append({"id":case_id,"description":description,"status":status,"detail":detail})
    print("CHECK %-4s %-4s %s %s"%(status,case_id,description,("["+json.dumps(detail)+"]") if detail!="" else ""),flush=True)
def text(): return run.log.read_text()
def tail(start): return run.log.read_text()[start:]
def mark(): return run.log.stat().st_size

_LAST=[None]
def shot(label,wait=.25,tries=3):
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
def press(label,settle=.2,marker=None,timeout=8.0):
    """Hold a key until the engine has seen it, release, wait for the release; returns (t_ack, t_marker)."""
    binding=BINDING[label];start=mark();key(label,1)
    try:
        if wait_marker("[%s]"%binding,start,5) is None:raise RuntimeError("no engine acknowledgement of "+label)
        t_ack=time.monotonic()
        t_mark=wait_marker(marker,start,timeout) if marker else None
        if marker and t_mark is None:raise RuntimeError("timeout waiting for "+marker)
    finally:key(label,0)
    if run.process.poll() is None:wait_marker("SHELL_RELEASE",start,5)
    time.sleep(settle);return t_ack,t_mark
def hold(label,seconds):
    """Key down for `seconds` (the engine repeats a held direction), then up; returns the log offset where the hold began."""
    start=mark();key(label,1)
    try:time.sleep(seconds)
    finally:key(label,0)
    wait_marker("SHELL_RELEASE",start,5);return start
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
    """Click on canvas point (x,y): the engine reads the button once per frame, so the press is held until it is reported and its release awaited.
    A click on a button always makes the screen move the focus onto it (SHELL_FOCUS); when the engine reported the click but no focus followed (seen once in
    three runs on the nested display: the pointer sample was not where the probe put it), the click is repeated once and the retry is recorded as a fact."""
    px,py=canvas_px(x,y)
    for attempt in range(2):
        pointer(px-25,py+30);time.sleep(.05);pointer(px,py);time.sleep(.25)
        start=mark();xt.XTestFakeButtonEvent(xdisplay,1,1,0);xlib.XFlush(xdisplay)
        try:wait_marker("[click]",start,5)
        finally:xt.XTestFakeButtonEvent(xdisplay,1,0,0);xlib.XFlush(xdisplay)
        wait_marker("SHELL_RELEASE",start,5);time.sleep(.2)
        if wait_marker("SHELL_FOCUS",start,1.2) is not None:break
        CLICK_RETRIES.append({"x":x,"y":y,"attempt":attempt})
    pointer(W-3,H-3)          # park the pointer again
    fact("click_retries",CLICK_RETRIES)
def card_xy(i):
    c,r=(i-1)%4,(i-1)//4
    return 60+c*150+70,521-r*122
SELECT_XY=(962,92)
BACK_XY=(255,170)             # canvas centre of the BACK button (driver_select.lua: x 60, width 390, y 170); only a build that has the button is asked for it

# --- reading the engine --------------------------------------------------------------------------------------------------------------------
def focus_now():
    found=re.findall(r"SHELL_FOCUS CHAMPIONSHIP_SETUP (\d+)",text());return int(found[-1]) if found else None
def states(): return re.findall(r"SHELL_STATE (\w+)",text())
def screen_lines(start=0):
    """SHELL_DRIVER_SELECT lines -> dicts (the facts the screen shows after every driver change)."""
    out=[]
    for line in re.findall(r"SHELL_DRIVER_SELECT ([^\r\n]+)",tail(start)):
        fields=dict(re.findall(r"(\w+)=(.*?)(?= \w+=|$)",line));out.append(fields)
    return out
def hub_commands():
    found=re.findall(r"SHELL_HUB ([^\r\n]+?) focus=(\d+)",text());return (found[-1][0].split("|"),int(found[-1][1])) if found else ([],0)
def hub_focus(command):
    """Move the real hub focus onto `command` and return. Rows are Up/Down (driver, difficulty, primary, secondary row); inside the secondary row Left/Right."""
    commands,_f=hub_commands()
    primary=next(i for i,c in enumerate(commands) if c.startswith(("champ_start","champ_resume")));target=commands.index(command)
    for _ in range(14):
        at=(focus_now() or 1)-1
        if at==target:return
        if target>primary and at>primary:press("Right" if target>at else "Left",settle=.25)
        else:press("Down" if target>at else "Up",settle=.25)
    raise RuntimeError("hub focus never reached "+command)

def to_main_menu():
    run.wait("SHELL_STATE INTRO");pointer(W-3,H-3);time.sleep(.2)
    press("Escape");run.wait("SHELL_STATE TITLE");run.wait("SHELL_SCENE showcase");time.sleep(.5)
    press("Return");run.wait("SHELL_STATE MAIN_MENU");time.sleep(1.2)
def open_hub():
    to_main_menu()
    menu_probe.main_focus(run,"championship",press);start=mark();press("Return",marker="SHELL_HUB");time.sleep(1.0)
def open_driver_select(use_pad=False):
    """Hub -> driver select with the driver row focused; returns the seconds from the confirm to the first facts line (screen shows the driver)."""
    commands,_f=hub_commands()
    hub_focus("champ_driver_select");start=mark()
    t_ack,t_mark=press("Return",marker="SHELL_DRIVER_SELECT",settle=.5)
    return t_mark-t_ack
def back_to_hub():
    start=mark();press("Escape",marker="SHELL_HUB",settle=.9);return start
def go_to(j):
    """Focus card j with the arrow keys (rows by Up/Down, columns by Right which wraps inside a row)."""
    for _ in range(14):
        at=focus_now()
        if at==j:return
        if at>12:press("Up",settle=.25);continue
        r1,c1=divmod(at-1,4);r2,c2=divmod(j-1,4)
        press(("Down" if r2>r1 else "Up") if r1!=r2 else "Right",settle=.25)
    raise RuntimeError("focus never reached card %d (at %s)"%(j,focus_now()))
def settle_stage(driver_id,start,timeout=6.0):
    """Wait until the screen shows `driver_id`, the stage has switched to it, and (when it has one) the kart has been framed."""
    wait_regex(r"SHELL_DRIVER_SELECT id=%s "%driver_id,start,timeout)
    wait_regex(r"SHOW_DRIVER %s "%driver_id,start,timeout)
    try:wait_regex(r"SHOW_KART_FRAME %s "%driver_id,start,timeout)
    except RuntimeError:pass
    time.sleep(.4)
def kart_frame(driver_id,start):
    found=re.findall(r"SHOW_KART_FRAME %s x0=(-?\d+) x1=(-?\d+) y0=(-?\d+) y1=(-?\d+) margin_right=(-?\d+) body_len=([\d.]+)"%driver_id,tail(start))
    if not found:return None
    x0,x1,y0,y1,margin,length=found[-1];return {"x0":int(x0),"x1":int(x1),"y0":int(y0),"y1":int(y1),"margin_right":int(margin),"body_len":float(length)}

# --- cases ----------------------------------------------------------------------------------------------------------------------------------
def case_browse():
    open_hub()
    fact("hub_commands",hub_commands()[0]);latency=open_driver_select()
    fact("entry_seconds",round(latency,3));fact("entry_facts",screen_lines()[-1] if screen_lines() else None)
    committed=screen_lines()[-1]["id"]
    # --- 1. every driver in turn --------------------------------------------------------------------------------------------------------
    start=mark();go_to(12);settle_stage(IDS[11],start)      # so that card 1 below is a real switch too
    walk_start=mark();rows=[]
    for j,driver_id in enumerate(IDS,1):
        start=mark();go_to(j);settle_stage(driver_id,start)
        facts=screen_lines(start)[-1];want=expected(driver_id)
        shown_driver=re.findall(r"SHOW_DRIVER (\w+) model=(\w+) kart=(\w+)",tail(start))
        frame=kart_frame(driver_id,start)
        row={"id":driver_id,"focus":focus_now(),"facts":facts,"stage":shown_driver[-1] if shown_driver else None,"kart_frame":frame}
        rows.append(row)
        check("B%02d"%j,"card %d shows %s with the right name, number and own kart"%(j,driver_id),
            facts.get("id")==driver_id and facts.get("name")==want["name"] and facts.get("number")=="%02d"%want["number"] and facts.get("kart")==want["kart"],
            {"want":want,"shown":{k:facts.get(k) for k in ("name","number","kart","title","genre","style")}})
        shot("d%02d_%s"%(j,driver_id))
    fact("walk",rows)
    check("B13","every driver's own rig and own kart are on the stage",all(r["stage"] and r["stage"][1]=="true" and r["stage"][2]=="true" for r in rows),[r["stage"] for r in rows])
    cut=[(r["id"],r["kart_frame"]["margin_right"]) for r in rows if r["kart_frame"] and r["kart_frame"]["margin_right"]<24]
    check("B14","every settled kart stays inside the frame with a 24 px margin at the right edge (1280 x 720 canvas)",None if not all(r["kart_frame"] for r in rows) else not cut,
        {"margins":{r["id"]:(r["kart_frame"] or {}).get("margin_right") for r in rows},"too_close":cut})
    last_actions=re.findall(r"SHELL_CHAMP_ACTIONS ([^\r\n]+)",text())[-1].split("|")
    has_back="champ_driver_cancel" in last_actions
    fact("driver_select_actions",last_actions)
    check("B16","the screen offers a BACK button as the last focus node (mouse, keyboard and pad can all leave without picking)",has_back and last_actions[-1]=="champ_driver_cancel" and last_actions[-2]=="champ_driver_pick",last_actions[-3:])
    labels=[(r["facts"].get("back"),r["facts"].get("back_w")) for r in rows]
    fact("back_labels",labels)
    check("B17","BACK names the driver it keeps while another one is on stage, plain BACK when it is the same one, and the text fits the button",
        None if not has_back else all((l[0]=="BACK") if rows[i]["id"]==committed else (l[0]=="BACK  /  KEEP "+expected(committed)["name"]) for i,l in enumerate(labels)) and all(float(l[1])<=346 for l in labels),labels[:4])
    check("B15","the walk opened no dialog and left no screen",set(states()[states().index("CHAMPIONSHIP_SETUP"):])=={"CHAMPIONSHIP_SETUP"} if "CHAMPIONSHIP_SETUP" in states() else False,states()[-4:])
    # --- 2. fast browsing: hold Right (the engine repeats after 0.32 s, then every 0.1 s) -------------------------------------------------
    go_to(1);time.sleep(.8)
    begin=hold("Right",1.4);time.sleep(.9)
    events=screen_lines(begin);switches=re.findall(r"SHOW_SWITCH (\w+) cpu_ms=([\d.]+) actors=(\d+) karts_live=(\d+)",tail(begin))
    moves=re.findall(r"SHOW_CAM_JUMP \w+ target_m=[\d.]+ px=([\d.]+)(?: full_px=([\d.]+))?",tail(begin))
    jumps=[float(m[0]) for m in moves];fulls=[float(m[1]) if m[1] else float(m[0]) for m in moves]       # a build without full_px cuts: the first frame is the whole move
    ratios=[j/f for j,f in zip(jumps,fulls) if f>=5]
    cpu=[float(s[1]) for s in switches]
    fact("fast_hold",{"driver_changes":len(events),"switches":len(switches),"cpu_ms_max":max(cpu) if cpu else None,"cpu_ms_median":statistics.median(cpu) if cpu else None,
        "actors_max":max((int(s[2]) for s in switches),default=None),"karts_live_max":max((int(s[3]) for s in switches),default=None),
        "cam_jump_px_max":max(jumps) if jumps else None,"cam_jump_px":jumps,"cam_full_px":fulls,"cam_first_frame_share_max":max(ratios) if ratios else None})
    last=screen_lines(begin)[-1] if events else None
    check("F01","a held direction switches the driver several times without a dialog or screen change",len(events)>=5 and states()[-1]=="CHAMPIONSHIP_SETUP",
        {"changes":len(events),"last_state":states()[-1]})
    check("F02","the screen and the stage agree after a fast hold (focused card = shown driver = stage driver)",
        bool(last) and last["id"]==IDS[(focus_now()-1)] and re.findall(r"SHOW_DRIVER (\w+)",tail(begin))[-1]==last["id"],
        {"focus":focus_now(),"shown":last and last["id"],"stage":re.findall(r"SHOW_DRIVER (\w+)",tail(begin))[-1:]})
    check("F03","never more than one show kart exists while browsing fast",max((int(s[3]) for s in switches),default=99)<=1,[s[3] for s in switches])
    check("F04","never more than two rigs exist while browsing fast (one leaving, one arriving)",max((int(s[2]) for s in switches),default=99)<=2,[s[2] for s in switches])
    check("F05","switching a driver costs under 3 ms of script time",bool(cpu) and max(cpu)<3.0,{"max":max(cpu) if cpu else None})
    check("F06","the camera eases when the driver changes: the first frame takes at most half of a move of 5 px or more (a cut takes all of it)",None if not ratios else max(ratios)<=.5,
        {"first_frame_px":jumps,"whole_move_px":fulls,"max_share":max(ratios) if ratios else None})
    # --- 3. Back and re-entry --------------------------------------------------------------------------------------------------------------
    cycles=[]
    for cycle in range(4):
        go_to(((cycle*3+5)%12)+1);time.sleep(.5)
        begin=mark();back_to_hub()
        restored=re.findall(r"SHOW_DRIVER (\w+)",tail(begin));hub_driver=restored[-1] if restored else None
        time.sleep(.5);entry=open_driver_select();opened=screen_lines()[-1]
        cycles.append({"cycle":cycle,"after_back_stage":hub_driver,"expected_prev":committed,"reentry_focus":focus_now(),"reentry_card":IDS.index(opened["id"])+1,
            "reentry_seconds":round(entry,3),"karts_live":int(re.findall(r"karts_live=(\d+)",text())[-1])})
    fact("cycles",cycles)
    check("R01","Back puts the previously chosen driver back on the stage",all(c["after_back_stage"]==c["expected_prev"] for c in cycles),[(c["after_back_stage"],c["expected_prev"]) for c in cycles])
    check("R02","re-entry focuses the card of the chosen driver",all(c["reentry_focus"]==IDS.index(committed)+1 for c in cycles),[(c["reentry_focus"],IDS.index(committed)+1) for c in cycles])
    check("R03","four enter/back cycles keep exactly one show kart and raise no engine error",all(c["karts_live"]<=1 for c in cycles) and "ERROR:SCRIPT" not in text(),[c["karts_live"] for c in cycles])
    # --- 4. pick another driver, then start the series with it ----------------------------------------------------------------------------
    pick=IDS[1];start=mark();go_to(2);settle_stage(pick,start);time.sleep(.7)
    begin=mark();press("Return",marker="SHELL_HUB",settle=.9)
    stage_after=re.findall(r"SHOW_DRIVER (\w+)",tail(begin))
    check("P01","picking a card returns to the hub with that driver on the stage",states()[-1]=="CHAMPIONSHIP_SETUP" and (stage_after[-1:]==[pick] or stage_after==[]),{"stage":stage_after})
    shot("hub_after_pick")
    hub_focus("champ_start");time.sleep(.7);start=mark();press("Return",marker="SHELL_RACE_CONTEXT",timeout=40)
    context=re.findall(r"SHELL_RACE_CONTEXT ([^\r\n]+)",tail(start))
    fact("race_context",context[-1] if context else None)
    check("P02","the series starts with the driver that was picked",bool(context) and "driver=%s"%pick in context[-1] and "championship=true" in context[-1],context[-1:] )
    check("E01","no engine script or resource error in the whole run","ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text())

def case_mouse():
    open_hub();open_driver_select();committed=screen_lines()[-1]["id"]
    pointer(W-3,H-3);time.sleep(.5)
    # first click previews, second click picks
    j=5;start=mark();click_at(*card_xy(j))
    try:settle_stage(IDS[j-1],start)
    except RuntimeError:pass
    facts=screen_lines(start)
    still=states()[-1]=="CHAMPIONSHIP_SETUP" and "SHELL_HUB" not in tail(start)
    check("M01","a first click on a card previews that driver and stays on the screen",bool(facts) and facts[-1]["id"]==IDS[j-1] and still,{"facts":facts[-1]["id"] if facts else None,"stayed":still})
    time.sleep(.8);shot("click_preview")
    start=mark();click_at(*card_xy(j));wait_marker("SHELL_HUB",start,6);time.sleep(.9)
    check("M02","a second click on the same card picks it and returns to the hub","SHELL_HUB" in tail(start) and re.findall(r"SHOW_DRIVER (\w+)",tail(start))[-1:] in ([IDS[j-1]],[]),re.findall(r"SHOW_DRIVER (\w+)",tail(start)))
    time.sleep(.8);open_driver_select();time.sleep(.5)
    start=mark();go_to(8);settle_stage(IDS[7],start);time.sleep(.7)
    start=mark();click_at(*SELECT_XY);wait_marker("SHELL_HUB",start,6)
    check("M03","a click on SELECT picks the driver shown","SHELL_HUB" in tail(start),"")
    time.sleep(1.0);open_driver_select();time.sleep(.5)
    start=mark();go_to(3);settle_stage(IDS[2],start);time.sleep(.7);shot("before_back_click")
    if "champ_driver_cancel" in re.findall(r"SHELL_CHAMP_ACTIONS ([^\r\n]+)",text())[-1]:
        start=mark();click_at(*BACK_XY);reached=wait_marker("SHELL_HUB",start,6) is not None
        stage=re.findall(r"SHOW_DRIVER (\w+)",tail(start))
        check("M04","a click on BACK returns to the hub and keeps the previously chosen driver",reached and stage[-1:]==[IDS[7]],{"reached":reached,"stage":stage})
    else:check("M04","a click on BACK returns to the hub and keeps the previously chosen driver",False,"this build has no BACK button; a mouse can only leave by picking a driver")
    check("E01","no engine script or resource error in the whole run","ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text())

def case_pad():
    global pad
    from virtual_gamepad import Gamepad
    pad=Gamepad()
    def pad_press(kind,code,value,binding,settle=.25):
        start=mark();pad.event(kind,code,value)
        try:
            if wait_marker("[%s]"%binding,start,8) is None:raise RuntimeError("controller input missing: "+binding)
        finally:pad.event(kind,code,0)
        wait_marker("SHELL_RELEASE",start,8);time.sleep(settle)
    def a():pad_press(1,304,1,"pad_confirm")
    def b():pad_press(1,305,1,"pad_back")
    def right():pad_press(3,16,1,"menu_right")
    def down():pad_press(3,17,1,"menu_down")
    def up():pad_press(3,17,-1,"menu_up")
    # reach the hub with the keyboard (the pad is not needed for that), then drive the driver select with the pad only
    open_hub()
    hub_focus("champ_driver_select");time.sleep(.7);start=mark();a();wait_marker("SHELL_DRIVER_SELECT",start,8);time.sleep(.6)
    committed=screen_lines()[-1]["id"]
    seen=[]
    for _ in range(3):
        start=mark();right();wait_regex(r"SHELL_DRIVER_SELECT id=\w+",start,6);seen.append(screen_lines(start)[-1]["id"])
    check("D01","the D-pad moves from card to card and switches the driver each time",seen==IDS[1:4],seen)
    begin=mark();pad.event(3,16,1)
    try:time.sleep(1.4)
    finally:pad.event(3,16,0)
    wait_marker("SHELL_RELEASE",begin,8);time.sleep(.9)
    events=screen_lines(begin);switches=re.findall(r"SHOW_SWITCH (\w+) cpu_ms=([\d.]+) actors=(\d+) karts_live=(\d+)",tail(begin))
    fact("pad_hold",{"driver_changes":len(events),"karts_live_max":max((int(s[3]) for s in switches),default=None),"actors_max":max((int(s[2]) for s in switches),default=None)})
    check("D02","a held D-pad direction browses several drivers with one kart and at most two rigs alive",len(events)>=5 and max((int(s[3]) for s in switches),default=99)<=1 and max((int(s[2]) for s in switches),default=99)<=2,
        {"changes":len(events),"karts":[s[3] for s in switches],"actors":[s[2] for s in switches]})
    begin=mark();b();wait_marker("SHELL_HUB",begin,6);time.sleep(.9)
    stage=re.findall(r"SHOW_DRIVER (\w+)",tail(begin))
    check("D03","B cancels back to the hub with the previous driver on the stage",stage[-1:]==[committed],{"stage":stage,"previous":committed})
    time.sleep(.7);hub_focus("champ_driver_select");time.sleep(.5);start=mark();a();wait_marker("SHELL_DRIVER_SELECT",start,8);time.sleep(.7)
    check("D04","re-entry focuses the previous driver's card",focus_now()==IDS.index(committed)+1,{"focus":focus_now(),"expected":IDS.index(committed)+1})
    right();time.sleep(.5);want=screen_lines()[-1]["id"]
    begin=mark();a();wait_marker("SHELL_HUB",begin,6);time.sleep(.9)
    stage=re.findall(r"SHOW_DRIVER (\w+)",tail(begin))
    check("D05","A on a card picks it and the hub shows that driver",stage[-1:] in ([want],[]),{"stage":stage,"picked":want})
    check("E01","no engine script or resource error in the whole run","ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text())

def case_leak():
    open_hub()
    commands,_f=hub_commands();fact("hub_commands",commands)
    counts=[]
    for trip in range(3):
        hub_focus("champ_table");time.sleep(.7);start=mark();press("Return",marker="SHELL_STATE CHAMPIONSHIP_STANDINGS",settle=1.2)
        reset_a=re.findall(r"SHOW_RESET (\w+) mode=(\w+) karts_live=(\d+)",tail(start))
        start=mark();press("Escape",marker="SHELL_HUB",settle=1.2)
        reset_b=re.findall(r"SHOW_RESET (\w+) mode=(\w+) karts_live=(\d+)",tail(start))
        time.sleep(1.0)
        live=re.findall(r"SHOW_KART create \w+ live=(\d+)",text())
        counts.append({"trip":trip,"reset_to_standings":reset_a,"reset_to_hub":reset_b})
    fact("trips",counts)
    final=[int(v) for v in re.findall(r"SHOW_RESET \w+ mode=\w+ karts_live=(\d+)",text())]
    creates=[int(v) for v in re.findall(r"SHOW_KART create \w+ live=(\d+)",text())]
    check("L01","three hub -> standings -> hub round trips leave at most one show kart in the engine",None if not creates else max(creates+final)<=1,{"live_after_resets":final,"live_at_create":creates})
    check("E01","no engine script or resource error in the whole run","ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text())

def case_finale():
    run.wait("SHELL_SCENE presentation");time.sleep(1.5)
    start=mark();press("Escape",marker="SHOW_CEREMONY_SKIP",timeout=20);time.sleep(.8)
    start=mark();press("Return",marker="SHELL_HUB",timeout=20,settle=1.5)        # CELEBRATE & CONTINUE -> the hub of the completed series
    commands,_f=hub_commands();fact("hub_commands",commands)
    kart_before=int(re.findall(r"SHOW_KART create \w+ live=(\d+)",text())[-1]) if "SHOW_KART create" in text() else None
    hub_focus("champ_ceremony");time.sleep(.8)
    start=mark();press("Return",marker="SHOW_RESET CHAMPIONSHIP_CEREMONY",timeout=20,settle=2.5)
    resets=re.findall(r"SHOW_RESET (\w+) mode=(\w+) karts_live=(\d+)",tail(start))
    shot("finale_after_hub")
    fact("reset_into_finale",resets)
    check("L02","the hub's show kart is gone when the finale is built from it (no kart left standing in front of the podium)",None if not resets else int(resets[-1][2])==0,{"karts_live_in_finale":resets})
    check("E01","no engine script or resource error in the whole run","ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text())

def case_commit(driver_id):
    """Pick `driver_id` the way a player does and start the championship: SHELL_RACE_CONTEXT must name that driver."""
    j=IDS.index(driver_id)+1
    open_hub();open_driver_select()
    start=mark();go_to(j)
    if j!=1:settle_stage(driver_id,start)
    time.sleep(.7);begin=mark();press("Return",marker="SHELL_HUB",settle=.9)
    hub_focus("champ_start");time.sleep(.7);start=mark();press("Return",marker="SHELL_RACE_CONTEXT",timeout=40)
    context=re.findall(r"SHELL_RACE_CONTEXT ([^\r\n]+)",tail(start))
    fact("race_context",context[-1] if context else None)
    check("C01","the series starts with the driver that was picked ("+driver_id+")",bool(context) and "driver=%s "%driver_id in context[-1]+" " and "championship=true" in context[-1],context[-1:])
    check("E01","no engine script or resource error in the whole run","ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text())

CASES={"browse":case_browse,"mouse":case_mouse,"pad":case_pad,"leak":case_leak,"finale":case_finale}
if __name__=="__main__":
    extra=["--config=racing.menu_window="+SIZE]
    if os.environ.get("RIFF_MENU_REDUCED")=="1":extra.append("--config=racing.menu_reduced=1")
    profile="driver-select-%s-%s-%s-%d"%(TAG,CASE,SIZE,os.getpid())
    if CASE=="leak":extra.append("--config=racing.menu_series=valid")
    if CASE=="finale":      # the show-review fixture seeds a completed five-race series in its own throwaway profile
        profile="show-review-driver-finale-%d"%os.getpid();extra+=["--config=racing.show_review=ceremony","--config=racing.show_write=1","--config=racing.show_player=imani_reed"]
    run=Run("driver-%s-%s-%s"%(TAG,CASE,SIZE),profile,tuple(extra));menu_probe.run=run
    try:
        if CASE.startswith("commit-"):case_commit(CASE[7:])
        else:CASES[CASE]()
    except Exception as error:
        import traceback;traceback.print_exc()
        RESULT["aborted"]=str(error)[:600];print("ABORT",error,flush=True);check("ABORT","the case ran to its end",False,str(error)[:300])
    finally:
        if pad:pad.close()
        run.close()
        RESULT["checks"]=CHECKS
        (OUT/("%s__%s__%s.json"%(TAG,SIZE,CASE))).write_text(json.dumps(RESULT,indent=1))
    bad=[c for c in CHECKS if c["status"]=="FAIL"]
    print("DRIVER SELECT %s %s %s: %d PASS, %d FAIL, %d N/A"%(TAG,SIZE,CASE,sum(c["status"]=="PASS" for c in CHECKS),len(bad),sum(c["status"]=="N/A" for c in CHECKS)),flush=True)
    sys.exit(1 if bad and STRICT else 0)
