#!/usr/bin/env python3
"""Pre-race view probe (UI sprint 2, package 07): the grid's tyre panel in real races, real shell route, keyboard and a virtual pad.

    pre_race_view_probe.py <engine> <WxH> <case> <tag>

The pre-race view is the grid panel of the race HUD (game/ui/hud/w_tyres.lua, data from game/core/pit/choice.lua): it exists while the race is in the
`ready` / `countdown` phases. The probe reads what the HUD prints (HUD_TYRES lines, racing.menu_probe=1) and what the race really starts on (HUD_TYRES_GO).

Cases (one engine run each, every run has its own throwaway profile; weather is steered with racing.weather_state / racing.weather_seed):
  grid-<scenario>-<intro>   scenario rain | clear | snow | auto, intro show | skip. Shell route into the race; the timeline of the panel
                            (first frame, how long it is on screen before GO), what it says (conditions, forecast, compounds, grip, driver and kart),
                            the default selection, two screenshots, how much of the player's own kart the panel hides
  steer-<scenario>          keyboard: Right / Left during the countdown, one step per push; the start compound is the last selection
  held-<scenario>           keyboard: Right held down is exactly one step, also through the start key and GO
  auto-<scenario>           nobody presses anything: the wait ends by itself after ten seconds of game time
  enter-<scenario>          Enter on the waiting grid starts at once; a second Enter starts nothing more
  click-<scenario>          a real pointer: a click on a card selects it, a click on START RACE ends the wait
  pad-<scenario>            virtual pad (the racing device): D-pad and left stick during the countdown, same expectations
  pause-<scenario>          Esc during the countdown and resume: the selection survives and the race starts on it
  retry-<scenario>          pick the other compound, pause, retry: what the new grid shows and starts on
  commit-<scenario>         the changed selection is the compound the kart runs on at GO; one countdown, one GO, one start
Output: one CHECK line per expectation (PASS/FAIL/N/A with the observed values), RESULT lines for raw facts, <evidence>/<tag>__<size>__<case>.json and
screenshots <evidence>/<tag>__<size>__<case>__<name>.png. The evidence directory is RIFF_PRERACE_EVIDENCE (default build/evidence/pre-race).
RIFF_PRERACE_STRICT=0 records every case and never fails (used to measure a build before the change). RIFF_PRERACE_AUDIT=1 adds the HUD layout audit
(racing.layout_audit=1) and records its findings at HUD clock 2 (the countdown).
Run it inside xvfb-run (or build/scratch/bin/xvfb-run): the probe injects keys, so it must never run on the real desktop.
"""
import hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
os.environ.setdefault("RIFF_PRERACE_EVIDENCE",str(ROOT/"build/evidence/pre-race"))
OUT=Path(os.environ["RIFF_PRERACE_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)          # menu_probe.Run writes its engine logs there
STRICT=os.environ.get("RIFF_PRERACE_STRICT","1")!="0"
import menu_probe
from menu_probe import Run,key

W,H=(int(v) for v in SIZE.split("x"))
BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back"}
RESULT={"tag":TAG,"size":SIZE,"case":CASE};CHECKS=[]
run=None;pad=None
# scenario -> (track, weather state, seed, what the game recommends there (read from the forecast, not from the screen under test: set after the first look))
SCENARIOS={"rain":("iron_chorus","heavy_rain","731"),"clear":("razorline_riot","clear","731"),"snow":("frostfire_run","heavy_snow","731"),"auto":("iron_chorus","","")}
# what the rules say about a scenario (docs/pit-strategy.md, game/core/pit/choice.lua): the sky word, the two compounds a rain / snow track offers, and the
# compound the recommendation preselects on that sky. "auto" draws the race's own weather: only the offer is known.
EXPECT={"rain":{"sky":"HEAVY RAIN","cards":["SPEED","RAIN"],"default":"wet"},"clear":{"sky":"CLEAR","cards":["SPEED","RAIN"],"default":"dry"},
        "snow":{"sky":"HEAVY SNOW","cards":["SPEED","FROST"],"default":"snow"},"auto":{"sky":None,"cards":["SPEED","RAIN"],"default":None}}
def other(compound,scenario): return {"dry":EXPECT[scenario]["cards"][1] and ("wet" if EXPECT[scenario]["cards"][1]=="RAIN" else "snow"),"wet":"dry","snow":"dry"}[compound]
ROSTER=json.load(open(ROOT/"game/content/racers.json"))
def who_expected(driver="mika_blaze"):
    entry=next(e for e in ROSTER["entries"] if e["driver"]==driver)
    return (ROSTER["drivers"][driver]["display_name"]+"  /  "+ROSTER["karts"][entry["kart"]]["display_name"]).upper()
LABEL={"dry":"SPEED","wet":"RAIN","snow":"FROST"}

def path(label): return OUT/("%s__%s__%s__%s.png"%(TAG,SIZE,CASE,label))
def fact(key_,value):
    RESULT[key_]=value;print("RESULT %s=%s"%(key_,json.dumps(value)),flush=True)
def check(case_id,description,ok,detail=""):
    """ok=None records the check as N/A (the build under test does not print the diagnostic it needs)."""
    status="N/A" if ok is None else "PASS" if ok else "FAIL"
    CHECKS.append({"id":case_id,"description":description,"status":status,"detail":detail})
    print("CHECK %-5s %-5s %s %s"%(status,case_id,description,("["+json.dumps(detail)+"]") if detail!="" else ""),flush=True)
def text(): return run.log.read_text()
def mark(): return run.log.stat().st_size
def tail(start): return run.log.read_text()[start:]
_LAST=[None]
def shot(label,wait=.15,tries=3):
    """Screenshot of the nested display, repeated while it is byte-identical to this run's previous capture."""
    for attempt in range(tries):
        time.sleep(wait if attempt==0 else .4)
        subprocess.run(["import","-window","root","-define","png:compression-level=1",str(path(label))],check=True,timeout=30)
        digest=hashlib.md5(path(label).read_bytes()).hexdigest()
        if digest!=_LAST[0]:break
    else:fact("stale_"+label,True)
    _LAST[0]=digest;return digest
def fast_shot(label):
    """One frame straight from the X display (ffmpeg x11grab): fast enough for the three seconds of the countdown (the root-window grab of `shot` takes seconds)."""
    subprocess.run(["ffmpeg","-v","error","-y","-f","x11grab","-video_size",SIZE,"-i",os.environ["DISPLAY"],"-frames:v","1",str(path(label))],check=True,timeout=30)
def fields(line): return dict(re.findall(r"(\w+)=(\S*)",line))
def wait_marker(marker,start,timeout=8.0):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if marker in tail(start):return time.monotonic()
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.005)
def wait_regex(pattern,start,timeout=8.0):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        found=re.search(pattern,tail(start))
        if found:return found
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.005)
def press(label,settle=.3):
    """A shell key: held until the engine has seen it (menus only; the race reads its own input)."""
    binding=BINDING[label];start=mark();key(label,1)
    try:
        if wait_marker("[%s]"%binding,start,5) is None:raise RuntimeError("no engine acknowledgement of "+label)
    finally:key(label,0)
    if run.process.poll() is None:wait_marker("SHELL_RELEASE",start,5)
    time.sleep(settle)
xt=menu_probe.xt;xlib=menu_probe.x;xdisplay=menu_probe.display
xt.XTestFakeMotionEvent.argtypes=[__import__("ctypes").c_void_p,__import__("ctypes").c_int,__import__("ctypes").c_int,__import__("ctypes").c_int,__import__("ctypes").c_ulong]
def park_pointer():
    """Park the pointer in the corner of the nested display (a pointer over the window can move the menu focus: the other probes do the same)."""
    xt.XTestFakeMotionEvent(xdisplay,-1,W-3,H-3,0);xlib.XFlush(xdisplay)
def tap_steer(label,hold=.18):
    """A race key: held for `hold` seconds (the race adapter has no acknowledgement line)."""
    key(label,1);time.sleep(hold);key(label,0)
class Pad:
    """Virtual Linux pad (real joystick driver): A and the D-pad for the menus (each held until the engine has reported it), D-pad and stick for the grid."""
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
    def down(self):self.press(3,17,1,"menu_down")
    def right(self):self.press(3,16,1,"menu_right")
    def dpad(self,value,hold=.18):
        self.pad.event(3,16,value);time.sleep(hold);self.pad.event(3,16,0)
    def stick(self,value,hold=.18):
        self.pad.event(3,0,value);time.sleep(hold);self.pad.event(3,0,0)
    def close(self): self.pad.close()

# --- the engine's own lines ---------------------------------------------------------------------------------------------------------------
def panel_lines(start=0):
    """HUD_TYRES lines after `start`, parsed. A build before package 07 prints `title=`; the new one `now= road= sure= head= lock= detail= chips= who=`."""
    out=[]
    for line in tail(start).splitlines():
        if "HUD_TYRES t=" not in line:continue
        f=fields(line.split("HUD_TYRES ",1)[1])
        for key in ("hint","title","now","road","sure","head","lock","who"):
            if key in f:f[key]=f[key].replace("_"," ")
        f["chips"]=[c.replace("_"," ") for c in f["chips"].split("|")] if f.get("chips") not in (None,"") else []
        cards=[]
        for card in (f.get("detail","").split("|") if f.get("detail") else []):
            label,suits,grip,tag,sel=(card.split("~")+["","","","",""])[:5]
            cards.append({"label":label.replace("_"," "),"suits":suits.replace("_"," "),"grip":grip.replace("_"," "),"tag":tag.replace("_"," "),"selected":sel=="sel"})
        f["card_detail"]=cards
        out.append(f)
    return out
def shown_lines(start=0): return [l for l in panel_lines(start) if l.get("show")=="1"]
def go_lines(start=0): return [fields(l) for l in re.findall(r"HUD_TYRES_GO ([^\r\n]+)",tail(start))]
def sel_now(start=0):
    lines=shown_lines(start)
    return lines[-1]["sel"] if lines else None
def phase_count(name,start=0): return len(re.findall(r"SHELL_RACE_PHASE "+name+r"\b",tail(start)))
class Timeline:
    """Wall-clock arrival of the markers the probe waits on (log polling at 5 ms)."""
    def __init__(self): self.t={}
    def at(self,name): self.t.setdefault(name,time.monotonic())
ORDER=["iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"]
PERFECT="iron_chorus:1,razorline_riot:1,cathedral_of_ash:1,machine_reign:1,frostfire_run:1"          # every track open: the probe walks to the one it needs
def reach_race(track,state,seed,intro,tl,use_pad=None):
    """The player's real route: title -> main menu -> QUICK RACE -> track -> race setup -> START (keyboard device joined as in a normal session;
    with `use_pad` the pad makes every choice from the main menu on, so the pad is the device that races)."""
    extra=["--config=racing.menu_window="+SIZE,"--config=racing.menu_campaign="+PERFECT]
    extra+=["--config=racing.grid_hold="+os.environ.get("RIFF_PRERACE_HOLD","1")]          # the wait on the grid is on here (the other shell probes switch it off)
    if state:extra+=["--config=racing.weather_state="+state]
    if seed:extra+=["--config=racing.weather_seed="+seed]
    if os.environ.get("RIFF_PRERACE_AUDIT")=="1":extra+=["--config=racing.layout_audit=1"]
    global run
    run=Run("prerace-%s-%s"%(CASE,TAG),"prerace-%s-%d"%(CASE,os.getpid()),tuple(extra))
    menu_probe.run=run
    run.wait("SHELL_STATE INTRO");park_pointer();time.sleep(.2)
    press("Escape");run.wait("SHELL_STATE TITLE");run.wait("SHELL_SCENE showcase");time.sleep(.5)
    press("Return");run.wait("SHELL_STATE MAIN_MENU");time.sleep(1.2)
    start=mark()
    if use_pad:
        menu_probe.main_focus(run,"play",lambda name:use_pad.down());use_pad.a()
    else:
        menu_probe.main_focus(run,"play",press);press("Return")
    wait_regex(r"SHELL_TRACK id=",start,15);time.sleep(.8)
    for _ in range(5):
        shown=re.findall(r"SHELL_TRACK id=(\w+)",text())[-1]
        if shown==track:break
        start=mark()
        if use_pad:use_pad.right()
        else:press("Right")
        wait_regex(r"SHELL_TRACK id=",start,6);time.sleep(.45)
    assert re.findall(r"SHELL_TRACK id=(\w+)",text())[-1]==track,"track select did not reach "+track
    if use_pad:use_pad.a(settle=.8)
    else:press("Return",settle=.8)
    run.wait("SHELL_STATE DIFFICULTY");time.sleep(.8)
    start=mark()
    if use_pad:use_pad.a(settle=.05)
    else:press("Return",settle=.05)
    wait_marker("SHELL_STATE RACE_LOADING",start,40);tl.at("loading")
    return start
def wait_panel(start,phase,timeout=30):
    """Wait until a HUD_TYRES line with show=1 and this race phase exists after `start`; returns its wall-clock arrival."""
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if any(l.get("phase")==phase for l in shown_lines(start)):return time.monotonic()
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.01)
    raise RuntimeError("no panel in phase "+phase)
def start_key(use_pad=None):
    """The start action of a waiting grid: Enter, or A on the pad."""
    if use_pad:use_pad.a(settle=.05)
    else:press("Return",settle=.05)
def to_wait(scenario,use_pad=None,intro="skip"):
    """Route into the race, skip the opening when asked, and stand on the waiting grid (the wait is on for a forecast that asks for a call).
    Returns (start mark, timeline, waiting): `waiting` is False when this race's forecast is plainly dry and the countdown simply began."""
    track,state,seed=SCENARIOS[scenario];tl=Timeline()
    start=reach_race(track,state,seed,intro,tl,use_pad=use_pad)
    if wait_marker("SHELL_STATE RACE_INTRO",start,60):tl.at("intro")
    if intro=="skip":
        time.sleep(.6);press("Escape",settle=.05);tl.at("skip_pressed")
    wait_marker("HUD_TYRES t=",start,90);tl.at("panel")
    first=shown_lines(start)[0]
    return start,tl,first.get("phase")=="ready"
def to_countdown(scenario,use_pad=None,intro="skip"):
    """Like to_wait, then the start key: the countdown is running with the panel up."""
    start,tl,waiting=to_wait(scenario,use_pad,intro)
    if waiting:start_key(use_pad)
    wait_marker("SHELL_RACE_PHASE countdown",start,90);tl.at("countdown")
    wait_panel(start,"countdown")
    return start,tl
def finish_run(start,timeout=30):
    wait_marker("SHELL_RACE_PHASE racing",start,timeout);time.sleep(.35)
def clean():
    if run is None:return
    for line in run.log.read_text().splitlines():
        if "SHELL_SAVE_PATH " in line:
            save=Path(line.split("SHELL_SAVE_PATH ",1)[1]);save.unlink(missing_ok=True);Path(str(save)+".backup").unlink(missing_ok=True)
def no_errors(): return "ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text()
def audit_facts():
    """The HUD layout audit at HUD clock 2 (countdown): the findings the rules of common/layout.lua count."""
    found=re.findall(r"LAYOUT_AUDIT HUD:clock2 ([^\r\n]+)",text())
    if not found:return None
    f=fields(found[-1]);return {k:f.get(k) for k in ("window","items","clipped","edge","margin","small","tight","overlaps","spill","min_cap")}

# --- the player's own kart: how much of it the panel hides ------------------------------------------------------------------------------------
def kart_zone():
    """Window pixels of the zone the player's own kart occupies on the grid (read from the chase camera: centred, from 120 to 260 canvas units under the middle)."""
    scale=H/720
    cx=W/2
    return int(cx-100*scale),int(H/2+120*scale),int(cx+100*scale),int(H/2+260*scale)
def changed_share(a_path,b_path):
    """Percentage of the whole frame whose luminance differs by more than 12 % between two captures."""
    import numpy as np
    from PIL import Image
    a=np.asarray(Image.open(a_path).convert("L"),float)/255
    b=np.asarray(Image.open(b_path).convert("L"),float)/255
    return float((np.abs(a-b)>.12).mean())*100
def cover(before_path,after_path):
    """Share of the kart zone whose luminance changes by more than 12 % between a frame with the panel and the first frame without it
    (the grid is at rest in between: what changed is what the panel hid)."""
    import numpy as np
    from PIL import Image
    box=kart_zone()
    a=np.asarray(Image.open(before_path).convert("L").crop(box),float)/255
    b=np.asarray(Image.open(after_path).convert("L").crop(box),float)/255
    return round(float((np.abs(a-b)>.12).mean())*100,1)

# --- cases ---------------------------------------------------------------------------------------------------------------------------------
def hud_clock(line): return float(line["t"])
def panel_point(part,n=2,hold=True):
    """X11 pixel of the middle of a part of the right panel (the same numbers as game/ui/hud/tyre_layout.lua, GR anchored at the HUD's bottom-right corner)."""
    u=min(W/1280,H/720)
    right,bottom=640+W/u/2-52,360-H/u/2+38
    height=120+(max(n,1)-1)*56+(50 if hold else 0)
    cx=right-139
    cy=bottom+(34 if part=="start" else height-59-(part-1)*56)
    return int(round(W/2+(cx-640)*u)),int(round(H/2-(cy-360)*u))
xt.XTestFakeButtonEvent.argtypes=[__import__("ctypes").c_void_p,__import__("ctypes").c_uint,__import__("ctypes").c_int,__import__("ctypes").c_ulong]
def click_part(part,n=2,hold=True):
    """A real pointer click on a part of the panel (XTest in the nested display); returns once the engine has reported the click."""
    x,y=panel_point(part,n,hold)
    for attempt in range(2):
        xt.XTestFakeMotionEvent(xdisplay,-1,x-20,y+20,0);xlib.XFlush(xdisplay);time.sleep(.05)
        xt.XTestFakeMotionEvent(xdisplay,-1,x,y,0);xlib.XFlush(xdisplay);time.sleep(.15)
        mark_=mark();xt.XTestFakeButtonEvent(xdisplay,1,1,0);xlib.XFlush(xdisplay)
        try:wait_marker("[click]",mark_,3)
        finally:xt.XTestFakeButtonEvent(xdisplay,1,0,0);xlib.XFlush(xdisplay)
        if "[click]" in tail(mark_):break
    park_pointer()
    return (x,y)
def other_compound(start):
    """The compound that is not selected now (what a click or a push should switch to)."""
    last=shown_lines(start)[-1]
    return next(c["label"] for c in last["card_detail"] if not c["selected"])

# --- cases ---------------------------------------------------------------------------------------------------------------------------------
def case_grid(scenario,intro):
    track,state,seed=SCENARIOS[scenario];tl=Timeline()
    start=reach_race(track,state,seed,intro,tl)
    exp=EXPECT[scenario]
    fact("scenario",{"track":track,"state":state,"seed":seed,"intro":intro})
    got_intro=wait_marker("SHELL_STATE RACE_INTRO",start,60)
    if got_intro:tl.at("intro")
    if intro=="skip":
        time.sleep(.6);press("Escape",settle=.05);tl.at("skip_pressed")
    wait_marker("HUD_TYRES t=",start,90);t_first=time.monotonic()
    first=shown_lines(start)[0]
    waiting=first.get("phase")=="ready"
    fact("waiting",waiting)
    if got_intro:fact("t_intro_to_first_panel_s",round(t_first-tl.t["intro"],2))
    if waiting:
        fast_shot("wait-a")
        wait_panel(start,"ready")
        before_enter=len(shown_lines(start))
        press("Return",settle=.02);tl.at("start_key")
    wait_marker("SHELL_RACE_PHASE countdown",start,90);t_countdown=time.monotonic()
    wait_panel(start,"countdown")
    fast_shot("countdown-b")
    wait_marker("show=0",start,20)
    # the display often hands back the previous frame: a go frame is only fresh when the picture as a whole has changed since the countdown frame
    # (GO!, the clock, karts leaving: well over 5 %; a stale frame differs by rain only)
    for attempt in range(6):
        fast_shot("go-frame")
        if changed_share(path("countdown-b"),path("go-frame"))>5:break
        time.sleep(.25)
    else:fact("stale_go-frame",True)
    finish_run(start)
    lines=panel_lines(start);shown=[l for l in lines if l.get("show")=="1"]
    fact("panel_lines",lines)
    fact("panel_shown_frames",len(shown))
    fact("hud_clock_first_panel",shown[0]["t"] if shown else None);fact("hud_clock_panel_hidden",next((l["t"] for l in lines if l.get("show")=="0"),None))
    go=go_lines(start);fact("go_line",go)
    check("G01","the panel is drawn before GO (a HUD_TYRES show=1 line exists)",bool(shown),{"lines":len(lines)})
    check("G02","the panel appears when the opening is over (the HUD is covered during the cinematic): HUD clock of the first frame < 0.3 s",hud_clock(first)<.3,{"t":first["t"],"phase":first.get("phase")})
    last=first
    sky=exp["sky"];now=last.get("now") or last.get("title","")
    check("G03","the conditions name the real sky (%s) and the road"%sky if sky else "the conditions name a sky and a road",
        ((sky in now) if sky else bool(now)) and ("ROAD" in (last.get("road","")+now) or "TRACK" in now),{"now":now,"road":last.get("road")})
    check("G04","the hint says how to choose (STEER < >)","STEER" in last["hint"],{"hint":last["hint"]})
    if last["chips"]:check("G05","three forecast stretches (EARLY / MID / LATE) are listed",len(last["chips"])==3 and [c.split()[0] for c in last["chips"]]==["EARLY","MID","LATE"],{"chips":last["chips"]})
    else:check("G05","three forecast stretches (EARLY / MID / LATE) are listed",None,"this build prints no chip list")
    cards=last["card_detail"]
    if cards:
        check("G06","the compounds on offer are exactly the real ones (%s)"%" + ".join(exp["cards"]),[c["label"] for c in cards]==exp["cards"],[c["label"] for c in cards])
        best=[c for c in cards if c["grip"]=="BEST GRIP"]
        rest=[c for c in cards if c["grip"]!="BEST GRIP"]
        check("G07","the grip line is the forecast's own number: at least one BEST GRIP, any other -N% GRIP with N between 1 and 22 (the model's cap)",
            bool(best) and all(re.fullmatch(r"-(\d+)% GRIP",c["grip"]) and 1<=int(re.fullmatch(r"-(\d+)% GRIP",c["grip"]).group(1))<=22 for c in rest),[c["grip"] for c in cards])
        rec=[c for c in cards if c["tag"]=="RECOMMENDED"]
        check("G08","exactly one compound is marked RECOMMENDED and it is selected by default",len(rec)==1 and rec[0]["selected"],[(c["label"],c["tag"],c["selected"]) for c in cards])
        check("G09","each compound says what it is for (DRY ROAD / WET ROAD / SNOW ROAD)",all(c["suits"] in ("DRY ROAD","WET ROAD","SNOW ROAD") for c in cards),[c["suits"] for c in cards])
    else:
        check("G06","the compounds on offer are exactly the real ones (%s)"%" + ".join(exp["cards"]),None,"this build prints only the selection")
    if exp["default"]:check("G10","the recommendation is preselected: doing nothing is a valid choice (%s)"%exp["default"],last["sel"]==exp["default"],{"sel":last["sel"]})
    if "who" in last:
        want=who_expected()
        check("G11","the start card names driver and kart of the player (%s)"%want,last.get("who")==want,{"who":last.get("who")})
    else:check("G11","the start card names driver and kart of the player",None,"this build prints no driver line")
    if go:
        g=go[-1]
        check("G12","the kart starts on the compound the panel had selected",g.get("compound")==g.get("grid")==g.get("pick") and g.get("compound")!="None",g)
    check("G13","one countdown and one GO: each phase marker appears exactly once",phase_count("countdown",start)==1 and phase_count("racing",start)==1 and len(go)==1,
        {"countdown":phase_count("countdown",start),"racing":phase_count("racing",start),"go_lines":len(go)})
    try:
        covered=cover(path("countdown-b"),path("go-frame"));fact("kart_zone_changed_percent",covered)
        check("G14","the panel leaves the player's own kart visible (changed share of its zone is small)",covered<=8.0,{"percent":covered,"zone":kart_zone()})
    except Exception as error:fact("kart_zone_error",repr(error))
    # the rule of the wait, read off what the screen shows: it waits exactly when a stretch is not DRY or the recommendation is not SPEED
    dry_forecast=all(c.endswith("DRY") or " DRY" in c and "~" not in c for c in last["chips"]) if last["chips"] else None
    if dry_forecast is not None:
        call=(not dry_forecast) or last["sel"]!="dry"
        check("W01","the grid waits exactly when the forecast asks for a call (a stretch that is not DRY, or a compound other than SPEED recommended)",waiting==call,{"waiting":waiting,"chips":last["chips"],"sel":last["sel"]})
    if waiting and "start" in first:
        check("W02","while it waits the right panel carries START RACE with its key (ENTER / A) and counts the wait (AUTO START 10 S)",
            first.get("start","").replace("_"," ")=="START RACE/ENTER / A" and first.get("lock","").startswith("AUTO START"),{"start":first.get("start"),"lock":first.get("lock")})
        check("W04","Enter ends the wait: the countdown began and no wait is drawn any more",phase_count("countdown",start)==1 and not any(l.get("phase")=="countdown" and l.get("start","-") not in ("-","") for l in shown),
            {"countdown_lines_with_start":[l.get("start") for l in shown if l.get("phase")=="countdown"][:2]})
    a=audit_facts()
    if a:fact("layout_audit_clock2",a)
    check("E01","no engine script or resource error in the whole run",no_errors())

def stand(scenario,use_pad=None):
    """The waiting grid (or, for a dry forecast, the countdown) - the place the choice is made."""
    start,tl,waiting=to_wait(scenario,use_pad)
    return start,tl,waiting
def to_go(start,use_pad=None,waiting=True):
    """The start key (when the grid waits), then GO."""
    if waiting:start_key(use_pad)
    finish_run(start,60)

def case_steer(scenario):
    start,tl,waiting=stand(scenario)
    first=sel_now(start);fact("sel_start",first);fact("waiting",waiting)
    tap_steer("Right");time.sleep(.2);a=sel_now(start)
    tap_steer("Right");time.sleep(.2);b=sel_now(start)
    tap_steer("Left");time.sleep(.2);c=sel_now(start)
    if waiting:fast_shot("changed")          # the compound the recommendation did not pick is selected, the wait still on
    fact("sel_sequence",[first,a,b,c])
    if waiting:
        start_key();wait_panel(start,"countdown")
        tap_steer("Right");time.sleep(.2);d=sel_now(start)         # and the countdown still takes a push
        fact("sel_in_countdown",d)
    else:d=c
    finish_run(start,60)
    go=go_lines(start);fact("go_line",go)
    lines=shown_lines(start);card_sel=[[x["label"] for x in l["card_detail"] if x["selected"]] for l in lines if l["card_detail"]]
    check("S01","a push to the right changes the selection by one step",a!=first,{"first":first,"after":a})
    check("S02","two compounds on offer: the second push to the right toggles back",b==first,{"first":first,"after":b})
    check("S03","a push to the left steps again",c!=b,{"before":b,"after":c})
    if card_sel:check("S04","the panel draws exactly one selected card after every change",all(len(x)==1 for x in card_sel),card_sel)
    check("S05","the kart starts on the last selection (also after a push in the countdown)",bool(go) and go[-1].get("compound")==d,{"go":go,"last":d})
    check("E01","no engine script or resource error in the whole run",no_errors())

def case_held(scenario):
    start,tl,waiting=stand(scenario)
    first=sel_now(start)
    key("Right",1)
    try:
        time.sleep(1.0);during=sel_now(start)
        if waiting:start_key()          # the start key with the steering key still held down
        wait_marker("SHELL_RACE_PHASE racing",start,60);time.sleep(.5);after=sel_now(start)
    finally:key("Right",0)
    time.sleep(.3)
    changes=[l["sel"] for l in shown_lines(start)]
    steps=sum(1 for i in range(1,len(changes)) if changes[i]!=changes[i-1])
    fact("sel_sequence",{"start":first,"held_1s":during,"through_go":after,"steps":steps})
    go=go_lines(start)
    check("H01","a key held down is exactly one step",steps==1 and during!=first,{"steps":steps,"first":first,"during":during})
    check("H02","the selection does not move again while the key is held through the start and GO",after==during,{"during":during,"after":after})
    check("H03","the kart starts on the selection (the held key is not queued up as steering)",bool(go) and go[-1].get("compound")==during,{"go":go,"selection":during})
    check("E01","no engine script or resource error in the whole run",no_errors())

def case_pad(scenario):
    """The pad is the racing device: D-pad left/right and the left stick on the grid, A starts."""
    global pad
    pad=Pad()
    start,tl,waiting=stand(scenario,use_pad=pad)
    time.sleep(.2)
    first=sel_now(start)
    pad.dpad(1);time.sleep(.25);a=sel_now(start)
    pad.dpad(-1);time.sleep(.25);b=sel_now(start)
    pad.stick(32767);time.sleep(.25);c=sel_now(start)
    pad.stick(-32767);time.sleep(.25);d=sel_now(start)
    fact("sel_sequence",{"start":first,"dpad_right":a,"dpad_left":b,"stick_right":c,"stick_left":d,"waiting":waiting})
    started=None
    if waiting:
        pad.a(settle=.05)
        started=wait_marker("SHELL_RACE_PHASE countdown",start,20)
    finish_run(start,60)
    go=go_lines(start);fact("go_line",go)
    check("P01","D-pad right changes the selection by one step",a!=first,{"first":first,"after":a})
    check("P02","D-pad left steps back",b==first,{"first":first,"after":b})
    check("P03","the left stick pushed to the right changes it by one step",c!=b,{"before":b,"after":c})
    check("P04","the left stick pushed to the left steps back",d==b,{"before":c,"after":d})
    if waiting:check("P05","A on the pad ends the wait: the countdown begins",bool(started))
    check("P06","the kart starts on the last selection",bool(go) and go[-1].get("compound")==d,{"go":go,"last":d})
    check("E01","no engine script or resource error in the whole run",no_errors())

def case_pause(scenario):
    start,tl,waiting=stand(scenario)
    first=sel_now(start)
    tap_steer("Right");time.sleep(.25);changed=sel_now(start)
    lock_before=shown_lines(start)[-1].get("lock")
    mid=mark()
    press("Escape",settle=.05)
    paused=wait_marker("SHELL_STATE PAUSE",mid,10)
    time.sleep(1.5)
    resumed_mark=mark()
    if paused:
        press("Escape");wait_marker("SHELL_STATE RACE",resumed_mark,10)
    time.sleep(.4)
    after=shown_lines(start)[-1]
    start_still_waiting=after.get("phase")=="ready" if waiting else None
    if waiting:start_key()
    finish_run(start,60)
    go=go_lines(start);fact("sel_sequence",{"start":first,"changed":changed,"after_pause":sel_now(start),"lock_before":lock_before,"lock_after":after.get("lock")})
    check("A01","Esc on the grid opens Pause",bool(paused))
    check("A02","after Pause and resume the selection is unchanged",sel_now(start)==changed and changed!=first,{"changed":changed,"now":sel_now(start)})
    if waiting:
        check("A03","the grid is still waiting after resume (Pause did not start the race)",start_still_waiting,{"phase":after.get("phase")})
        n_before=int(re.search(r"(\d+)",lock_before or "0").group(1)) if re.search(r"(\d+)",lock_before or "") else None
        n_after=int(re.search(r"(\d+)",after.get("lock","") or "0").group(1)) if re.search(r"(\d+)",after.get("lock","") or "") else None
        check("A04","the paused race did not count the wait down (the counter is within 1 s of where it was)",n_before is not None and n_after is not None and abs(n_before-n_after)<=1,{"before":lock_before,"after":after.get("lock")})
    check("A05","the race starts once, on that selection",len(go)==1 and go[-1].get("compound")==changed,{"go":go})
    check("E01","no engine script or resource error in the whole run",no_errors())

def case_retry(scenario):
    start,tl,waiting=stand(scenario)
    first=sel_now(start);tap_steer("Right");time.sleep(.25);changed=sel_now(start)
    rec_before=[c["label"] for c in shown_lines(start)[-1]["card_detail"] if c["tag"]=="RECOMMENDED"]
    fact("first_run",{"default":first,"changed":changed,"recommended":rec_before})
    to_go(start,waiting=waiting)
    time.sleep(1.0);mid=mark()
    # pause, retry, confirm (the dialog's default is NO: Right selects YES)
    press("Escape");wait_marker("SHELL_STATE PAUSE",mid,10)
    from pause_probe import focus as pause_focus
    pause_focus(run,"retry",lambda name:press(name));press("Return")
    run.wait("SHELL_CONFIRM retry");press("Right");press("Return")
    retry_start=mark()
    if wait_marker("SHELL_STATE RACE_INTRO",retry_start,60):time.sleep(.6);press("Escape",settle=.05)
    wait_marker("HUD_TYRES t=",retry_start,90);time.sleep(.2)
    line=shown_lines(retry_start)[0];again=line["sel"]
    rec_after=[c["label"] for c in line["card_detail"] if c["tag"]=="RECOMMENDED"]
    waiting2=line.get("phase")=="ready"
    if waiting2:start_key()
    finish_run(retry_start,60)
    go=go_lines(retry_start);fact("second_run",{"selection_on_grid":again,"recommended":rec_after,"go":go,"waiting":waiting2})
    check("R01","the new grid shows a selection and the kart starts on exactly that compound",bool(go) and go[-1].get("compound")==again and again is not None,{"again":again,"go":go})
    check("R02","a retry of the same race keeps what was picked (it is selected again)",again==changed and again!=first,{"first":first,"changed":changed,"again":again})
    check("R03","the recommendation is still the forecast's own (the same compound is marked RECOMMENDED), only the selection is carried",rec_after==rec_before and bool(rec_after),{"before":rec_before,"after":rec_after})
    check("E01","no engine script or resource error in the whole run",no_errors())

def case_commit(scenario):
    start,tl,waiting=stand(scenario)
    first=sel_now(start);tap_steer("Right");time.sleep(.25);changed=sel_now(start)
    to_go(start,waiting=waiting)
    time.sleep(.6)
    go=go_lines(start)
    check("C01","the selection was changed once before GO",changed!=first,{"first":first,"changed":changed})
    check("C02","the kart runs on the changed selection at GO (selection = grid compound = kart compound)",len(go)==1 and go[-1].get("compound")==go[-1].get("grid")==go[-1].get("pick")==changed,{"go":go,"changed":changed})
    check("C03","one countdown, one GO, one start (no second start)",phase_count("countdown",start)==1 and phase_count("racing",start)==1 and len(go)==1,
        {"countdown":phase_count("countdown",start),"racing":phase_count("racing",start),"go":len(go)})
    after_go=[l for l in shown_lines(start)]
    check("C04","after GO the panel is gone and the choice is locked (no panel frame after the racing phase)",not any(l.get("phase")=="racing" for l in after_go),[l.get("phase") for l in after_go][-3:])
    tap_steer("Right");time.sleep(.4)
    check("C05","a push after GO changes nothing (the compound stays)",len(go_lines(start))==1 and sel_now(start)==changed,{"sel":sel_now(start)})
    check("E01","no engine script or resource error in the whole run",no_errors())

def case_auto(scenario):
    """Nobody presses anything: the wait ends by itself after ten seconds of game time."""
    start,tl,waiting=stand(scenario)
    fact("waiting",waiting)
    check("T00","this forecast asks for a call, so the grid waits",waiting,{"waiting":waiting})
    first=shown_lines(start)[0]
    wait_marker("SHELL_RACE_PHASE countdown",start,90)
    wait_panel(start,"countdown")
    lines=shown_lines(start)
    countdown_first=next(l for l in lines if l.get("phase")=="countdown")
    waited=hud_clock(countdown_first)-hud_clock(first)
    fact("game_seconds_waited",round(waited,2))
    locks=[l.get("lock") for l in lines if l.get("phase")=="ready"]
    check("T01","the countdown starts by itself after the wait: ten seconds of game time (9.5 to 10.6)",9.5<=waited<=10.6,{"waited":round(waited,2)})
    check("T02","the counter ran from AUTO START 10 S down (first and last drawn values)",bool(locks) and locks[0]=="AUTO START 10 S" and re.fullmatch(r"AUTO START [0-3] S",locks[-1]) is not None,{"first":locks[:1],"last":locks[-1:]})
    finish_run(start,60)
    go=go_lines(start)
    check("T03","the kart starts on the recommendation (nothing was touched)",len(go)==1 and go[-1].get("compound")==first["sel"],{"go":go,"sel":first["sel"]})
    check("T04","one countdown and one GO",phase_count("countdown",start)==1 and phase_count("racing",start)==1)
    check("E01","no engine script or resource error in the whole run",no_errors())

def case_enter(scenario):
    """Enter on the waiting grid starts the race at once, a second Enter (and a held Enter) starts nothing more."""
    start,tl,waiting=stand(scenario)
    check("N00","this forecast asks for a call, so the grid waits",waiting,{"waiting":waiting})
    first=shown_lines(start)[0]
    time.sleep(1.5)
    start_key()
    wait_marker("SHELL_RACE_PHASE countdown",start,20)
    wait_panel(start,"countdown")
    lines=shown_lines(start)
    countdown_first=next(l for l in lines if l.get("phase")=="countdown")
    waited=hud_clock(countdown_first)-hud_clock(first)
    fact("game_seconds_waited",round(waited,2))
    check("N01","Enter ends the wait at once: the countdown began well before the ten seconds (under 4 s of game time)",waited<4.0,{"waited":round(waited,2)})
    time.sleep(.3);press("Return",settle=.05)          # a second Enter in the countdown starts nothing
    finish_run(start,60)
    check("N02","one countdown, one GO even after a second Enter",phase_count("countdown",start)==1 and phase_count("racing",start)==1 and len(go_lines(start))==1)
    check("E01","no engine script or resource error in the whole run",no_errors())

def case_click(scenario):
    """A real pointer: a click on the other compound's card selects it, a click on START RACE ends the wait."""
    start,tl,waiting=stand(scenario)
    check("K00","this forecast asks for a call, so the grid waits",waiting,{"waiting":waiting})
    first=sel_now(start);want=other_compound(start)
    # the card of the compound that is not selected: row 1 is the first compound on offer
    row=1 if shown_lines(start)[-1]["card_detail"][0]["label"]==want else 2
    where=click_part(row);time.sleep(.3)
    after=sel_now(start);fact("clicked",{"card":row,"pixel":where,"before":first,"after":after})
    check("K01","a click on a compound's card selects it (%s)"%want,after!=first and [c["label"] for c in shown_lines(start)[-1]["card_detail"] if c["selected"]]==[want],{"first":first,"after":after})
    click_part(row);time.sleep(.3)
    check("K02","a second click on the same card keeps it selected",sel_now(start)==after)
    where=click_part("start")
    started=wait_marker("SHELL_RACE_PHASE countdown",start,10)
    fact("start_pixel",where)
    check("K03","a click on START RACE ends the wait: the countdown begins",bool(started))
    finish_run(start,60)
    go=go_lines(start)
    check("K04","the kart starts on the compound that was clicked",len(go)==1 and go[-1].get("compound")==after,{"go":go,"clicked":after})
    check("E01","no engine script or resource error in the whole run",no_errors())

def main():
    global pad
    parts=CASE.split("-")
    try:
        if parts[0]=="grid":case_grid(parts[1],parts[2])
        elif parts[0] in ("steer","held","pad","pause","retry","commit","auto","enter","click"):{"steer":case_steer,"held":case_held,"pad":case_pad,"pause":case_pause,"retry":case_retry,"commit":case_commit,"auto":case_auto,"enter":case_enter,"click":case_click}[parts[0]](parts[1])
        else:raise SystemExit("unknown case "+CASE)
    finally:
        try:
            if run is not None:run.close()
        finally:
            if pad is not None:pad.close()
            clean()
        (OUT/("%s__%s__%s.json"%(TAG,SIZE,CASE))).write_text(json.dumps({"result":RESULT,"checks":CHECKS},indent=1))
    failed=[c for c in CHECKS if c["status"]=="FAIL"]
    print("PRE RACE %s %s %s: %d PASS %d FAIL %d N/A"%(TAG,SIZE,CASE,sum(c["status"]=="PASS" for c in CHECKS),len(failed),sum(c["status"]=="N/A" for c in CHECKS)),flush=True)
    if failed and STRICT:sys.exit(1)
if __name__=="__main__":main()
