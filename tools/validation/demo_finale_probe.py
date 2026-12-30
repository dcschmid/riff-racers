#!/usr/bin/env python3
"""Metal World 1 demo finale probe (UI sprint 2, package 15): the recap of the five stages in the championship finale, skipping it, Tab / Y, and the way back to the main menu.

    demo_finale_probe.py <engine> <WxH> <case> <tag>

Every case is one engine run with its own throwaway profile. The finale is the real CHAMPIONSHIP_CEREMONY screen with the real 3D stage; its data comes from a saved series:
  * `racing.show_review=ceremony` (game/app/show_review_probe.lua) classifies five synthetic races through the production rules (manager.accept) for a player who wins the title;
  * `racing.menu_series=done` (game/app/campaign_probe.lua) saves the same kind of series for a player who finishes 2nd, 4th, 1st, 6th, 3rd, reached from the main menu.
What the screen says is read from the engine's own lines (SHOW_RECAP, SHOW_RECAP_VIEW, SHOW_FOOTER; only with racing.menu_probe=1) and compared with an oracle written here from the
championship points table and the way the fixtures classify the races, never from the screen under test. The saved profile file is read back as well (SHELL_SAVE_PATH).

Cases:
  recap        fixture ceremony (the player wins the title): the recap's five stages, winners, the player's finishes and points, the season and the trophy equal the oracle; the footer
               follows the state (SKIP SHOW while the show plays, CONTINUE after it, CLOSE RECAP with the recap open); the recap never opens by itself; Tab opens and closes it, Esc with
               it open closes only the recap (the finale stays), Enter then leaves for the hub; a picture of the recap and of the closed finale
  recap-calm   the same with REDUCED MOTION and REDUCED STAGE FLASHES: the recap is the same
  recap-lost   the player does not win the title (racing.show_champion=daniel_stormforge): the real champion, the player's real place, no trophy claimed, the line says what earns it
  skip         the finale is skippable and not intrusive: Esc (skip) and Enter (continue) are the only two presses to the hub, the recap is never opened, no repeat of the show
  pad          a virtual pad, no keyboard: A skips, Y opens the recap, B closes it (and does not leave), RB / LB open and close it, A continues to the hub
  mouse        the pointer: a click on RECAP & STANDINGS opens the recap, CLOSE RECAP closes it, CELEBRATE & CONTINUE leaves for the hub
  series       a REAL saved series (finished, finale not watched): main menu -> WORLD CHAMPIONSHIP -> WATCH THE FINALE -> recap -> CONTINUE -> hub -> main menu; the main menu offers no
               CONTINUE for the finished series; the finale can be watched again from the hub (the show is not replayed, the recap is the same); then the engine is STARTED AGAIN on the
               same profile (the save is loaded from disk): the hub remembers that the finale was seen and the recap is still the same

Output: CHECK lines (PASS/FAIL), RESULT lines, <evidence>/<tag>__<size>__<case>.json and screenshots <evidence>/<tag>__<size>__<case>__<name>.png. RIFF_FINALE_EVIDENCE sets the directory
(default build/evidence/demo-finale), RIFF_FINALE_STRICT=0 records every case and never fails. Run it inside xvfb-run (build/scratch/bin/xvfb-run): the probe injects keys and clicks.
"""
import ctypes,hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
os.environ.setdefault("RIFF_FINALE_EVIDENCE",str(ROOT/"build/evidence/demo-finale"))
OUT=Path(os.environ["RIFF_FINALE_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)
STRICT=os.environ.get("RIFF_FINALE_STRICT","1")!="0"
import menu_probe
from menu_probe import Run,key

W,H=(int(v) for v in SIZE.split("x"))
SCALE=min(W/1280,H/720)
BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back","Tab":"menu_tab"}
RESULT={"tag":TAG,"size":SIZE,"case":CASE};CHECKS=[]
run=None;pad=None
INPUTS=[]

# --- the oracle ------------------------------------------------------------------------------------------------------------------------------
POINTS=json.load(open(ROOT/"game/content/foundation/results.json"))["championship_points"]
TRACKS=json.load(open(ROOT/"game/content/foundation/championships.json"))["metal_world_1"]["races"]
RACERS=json.load(open(ROOT/"game/content/racers.json"))["drivers"]
GRID=[i for i,d in sorted(RACERS.items(),key=lambda kv:kv[1]["roster_index"]) if d.get("available",True)]
def ordinal(n): return "%d%s"%(n,"TH" if 10<=n%100<=20 else {1:"ST",2:"ND",3:"RD"}.get(n%10,"TH"))

def oracle_fixture(champion="mika_blaze",player="mika_blaze"):
    """The ceremony fixture: `champion` is the first of the order, in race 2 the first three rotate (position i % 3 + 1), everyone else keeps their slot; 11th and 12th do not score.
    The trophy is claimed only when the player ends first (the fixture's player is Mika; a champion other than Mika wins the title, Mika does not)."""
    order=[champion]+[g for g in GRID if g!=champion];me=order.index(player)+1
    stages=[];wins=podiums=points=0
    for race in range(1,6):
        pos={i:i for i in range(1,13)}
        if race==2:
            for i in range(1,4):pos[i]=i%3+1
        winner=next(order[i-1] for i in pos if pos[i]==1)
        place=pos[me];pts=POINTS[place-1]
        stages.append("%s:%s:%s:%d"%(TRACKS[race-1],winner,ordinal(place),pts))
        wins+=place==1;podiums+=place<=3;points+=pts
    trophy="earned/METAL_CHAMPION_TROPHY_EARNED/HEADLINER" if player==champion else "open/METAL_CHAMPION_TROPHY/WIN_THE_TITLE_ON_HEADLINER_TO_EARN_IT"
    return {"stages":"|".join(stages),"season":"%d/%d/%d"%(wins,podiums,points),"trophy":trophy}
PLAYER_PLACE=[2,4,1,6,3]
def oracle_series():
    """The saved series of racing.menu_series=done: the player (first of the grid) finishes PLAYER_PLACE, the other eleven fill the other places rotated by one each race.
    champion: the driver with the most points (the oracle checks that nobody shares them, so the tie-break is not needed)."""
    player,others=GRID[0],GRID[1:]
    stages=[];wins=podiums=points=0;table={g:0 for g in GRID}
    for race in range(1,6):
        place=PLAYER_PLACE[race-1];n=0;winner=player if place==1 else None
        table[player]+=POINTS[place-1]
        for position in range(1,13):
            if position!=place:
                n+=1;driver=others[(n-1+race-1)%len(others)];table[driver]+=POINTS[position-1]
                if position==1:winner=driver
        pts=POINTS[place-1]
        stages.append("%s:%s:%s:%d"%(TRACKS[race-1],winner,ordinal(place),pts))
        wins+=place==1;podiums+=place<=3;points+=pts
    best=max(table.values());leaders=[g for g in GRID if table[g]==best]
    assert len(leaders)==1,"a tie at the top: the oracle would need the tie-break"
    trophy="earned/METAL_CHAMPION_TROPHY_EARNED/HEADLINER" if leaders[0]==player else "open/METAL_CHAMPION_TROPHY/WIN_THE_TITLE_ON_HEADLINER_TO_EARN_IT"
    return {"stages":"|".join(stages),"season":"%d/%d/%d"%(wins,podiums,points),"trophy":trophy,"champion":leaders[0],"points":table}

# --- harness (the same helpers as the other shell probes) ----------------------------------------------------------------------------------------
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
    for attempt in range(tries):
        time.sleep(wait if attempt==0 else .6)
        subprocess.run(["import","-window","root","-define","png:compression-level=1",str(path(label))],check=True,timeout=30)
        digest=hashlib.md5(path(label).read_bytes()).hexdigest()
        if digest!=_LAST[0]:break
    else:fact("stale_"+label,True)
    _LAST[0]=digest;return digest
def wait_marker(marker,start,timeout=8.0):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if marker in tail(start):return time.monotonic()
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.003)
def press(label,settle=.3):
    binding=BINDING[label];start=mark();key(label,1);INPUTS.append(("key",label))
    try:
        if wait_marker("[%s]"%binding,start,5) is None:raise RuntimeError("no engine acknowledgement of "+label)
    finally:key(label,0)
    if run.process.poll() is None:wait_marker("SHELL_RELEASE",start,5)
    time.sleep(settle)
xt=menu_probe.xt;xlib=menu_probe.x;xdisplay=menu_probe.display
xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
def pointer(x,y):
    xt.XTestFakeMotionEvent(xdisplay,-1,x,y,0);xlib.XFlush(xdisplay)
def canvas_px(x,y): return int(round(W/2+(x-640)*SCALE)),int(round(H/2+(360-y)*SCALE))
def click_at(x,y):
    px,py=canvas_px(x,y)
    for attempt in range(2):
        pointer(px-25,py+30);time.sleep(.05);pointer(px,py);time.sleep(.25)
        start=mark();xt.XTestFakeButtonEvent(xdisplay,1,1,0);xlib.XFlush(xdisplay)
        try:
            if wait_marker("[click]",start,3) is not None:INPUTS.append(("click","%d,%d"%(x,y)))
        finally:xt.XTestFakeButtonEvent(xdisplay,1,0,0);xlib.XFlush(xdisplay)
        wait_marker("SHELL_RELEASE",start,5);time.sleep(.3)
        if "[click]" in tail(start):break
    pointer(W-3,H-3)
class Pad:
    """Virtual Linux pad (real joystick driver); each press is held until the engine has reported it."""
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
    def y(self):self.press(1,308,1,"pad_recover","Y")
    def rb(self):self.press(1,311,1,"pad_drift","RB")
    def lb(self):self.press(1,310,1,"pad_remix","LB")
    def close(self):self.pad.close()

# --- reading the engine ------------------------------------------------------------------------------------------------------------------------
def states(start=0): return re.findall(r"SHELL_STATE (\w+)",tail(start))
def errors_clean(): return "ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text()
def recap_facts(start=0):
    found=re.findall(r"SHOW_RECAP stages=(\S*) season=(\S*) trophy=(\S*)",tail(start))
    return {"stages":found[-1][0],"season":found[-1][1],"trophy":found[-1][2]} if found else None
def views(start=0): return re.findall(r"SHOW_RECAP_VIEW open=(\w+)",tail(start))
def footers(start=0): return re.findall(r"SHOW_FOOTER mode=(\w+) text=(\S+)",tail(start))
def nodes(name,start=0):
    found=re.findall(r"SHELL_NODES %s (\d+)"%name,tail(start))
    return int(found[-1]) if found else None
def finale_boot(extra=()):
    global run
    profile="show-review-demo-finale-%s-%d"%(CASE,os.getpid())
    args=["--config=racing.show_review=ceremony","--config=racing.show_write=1","--config=racing.menu_window="+SIZE,*extra]
    run=Run("demo-finale-%s-%s-%s"%(TAG,CASE,SIZE),profile,args);menu_probe.run=run
    run.wait("SHOW_REVIEW_FIXTURE",60);run.wait("SHOW_FINALE",60);run.wait("SHOW_FOOTER",20)
    return 0            # the facts of the finale (SHOW_RECAP, the first SHOW_FOOTER) are printed while it is built: read the log from its start
def same_recap(got,want,label,case_id="R01"):
    ok=got is not None and got["stages"]==want["stages"] and got["season"]==want["season"] and ("trophy" not in want or got["trophy"]==want["trophy"])
    check(case_id,"the recap's stages (track : winner : the player's finish : points), season (wins / podiums / points) and trophy equal the oracle: "+label,ok,{"got":got,"want":want})
def stage_count(got): return len(got["stages"].split("|")) if got else 0

# --- cases ---------------------------------------------------------------------------------------------------------------------------------------
def recap_case(calm=False,champion="mika_blaze"):
    extra=[]
    if calm:extra.append("--config=racing.show_calm=1")
    if champion!="mika_blaze":extra.append("--config=racing.show_champion="+champion)
    start=finale_boot(tuple(extra))
    got=recap_facts(start);fact("recap",got);want=oracle_fixture(champion);fact("oracle",want)
    same_recap(got,want,"%s, five synthetic races through the production rules"%("a title winner" if champion=="mika_blaze" else "the title goes to "+champion))
    if champion!="mika_blaze":
        finale=re.findall(r"SHOW_FINALE champion=(\w+) player_place=(\d+) player_champion=(\w+)",text());fact("finale",finale)
        check("R14","the finale names the real champion and the player's real place (2nd) and does not call the player champion",finale[-1:]==[(champion,"2","false")],finale[-1:])
    check("R02","five stages, one per track of the championship, in route order",stage_count(got)==5 and [s.split(":")[0] for s in got["stages"].split("|")]==TRACKS,got and got["stages"])
    first=footers(start);fact("footers",first)
    check("R03","while the show plays the footer says ESC / B SKIP SHOW" if not calm else "with REDUCED MOTION the show still starts on its first state and the footer says SKIP SHOW",bool(first) and first[0][0]=="show" and first[0][1].endswith("ESC_/_B_SKIP_SHOW"),first[:1])
    n0=nodes("CHAMPIONSHIP_CEREMONY",start);fact("nodes",n0)
    check("R04","the finale stays inside the audit's guide value for stage screens (500 GUI nodes; 429 before the recap at 1280x800, the hard limit of shell.gui is 1024)",n0 is not None and n0<500,n0)
    press("Escape",.8);shot("closed",.6)
    check("R05","one Esc skips the show once",text().count("SHOW_CEREMONY_SKIP")==1,text().count("SHOW_CEREMONY_SKIP"))
    f=footers(start);fact("footers_after_skip",f)
    check("R06","after the show the footer says ESC / B CONTINUE (it said SKIP SHOW)",f[-1][0]=="calm" and f[-1][1].endswith("ESC_/_B_CONTINUE") and "RECAP_&_STANDINGS" in f[-1][1],f[-1:])
    check("R07","the recap does not open by itself",views(start)==[],views(start))
    m=mark();press("Tab",1.0);shot("recap",.6)
    check("R08","Tab opens the recap",views(m)==["true"],views(m))
    f=footers(m);check("R09","with the recap open the footer names what closes it",bool(f) and f[-1][0]=="open" and "ESC_/_B_CLOSE_RECAP" in f[-1][1] and "Y_/_TAB_CLOSE_RECAP" in f[-1][1],f[-1:])
    m=mark();press("Escape",.8)
    check("R10","Esc with the recap open closes only the recap (the finale stays, nothing is saved or left)",views(m)==["false"] and states(m)==[] ,{"views":views(m),"states":states(m)})
    m=mark();press("Tab",.6);press("Tab",.8)
    check("R11","Tab opens it and Tab closes it again",views(m)==["true","false"],views(m))
    m=mark();press("Return",1.5)
    check("R12","Enter on CELEBRATE & CONTINUE leaves for the hub (one confirmation)",states(m)==["CHAMPIONSHIP_SETUP"],states(m))
    check("R13","no script or resource error",errors_clean())

def skip_case():
    start=finale_boot()
    press("Escape",.8);press("Return",1.5)
    check("S01","Esc (skip) and Enter (continue): two presses reach the hub",states(start)[-1:]==["CHAMPIONSHIP_SETUP"] and len(INPUTS)==2,{"states":states(start),"inputs":INPUTS})
    check("S02","the recap was never opened on the way",views(start)==[],views(start))
    check("S03","the show was skipped once",text().count("SHOW_CEREMONY_SKIP")==1,text().count("SHOW_CEREMONY_SKIP"))
    check("S04","no script or resource error",errors_clean())

def pad_case():
    global pad
    pad=Pad()
    start=finale_boot()
    pad.a();time.sleep(.6)
    check("P01","A in the show skips it (one skip, the finale stays)",text().count("SHOW_CEREMONY_SKIP")==1 and "CHAMPIONSHIP_SETUP" not in states(start),states(start))
    m=mark();pad.y();time.sleep(.8);shot("recap",.5)
    check("P02","Y opens the recap",views(m)==["true"],views(m))
    m=mark();pad.b();time.sleep(.8)
    check("P03","B closes only the recap",views(m)==["false"] and states(m)==[],{"views":views(m),"states":states(m)})
    m=mark();pad.rb();time.sleep(.6);pad.lb();time.sleep(.6)
    check("P04","RB opens it and LB closes it",views(m)==["true","false"],views(m))
    m=mark();pad.a();time.sleep(1.5)
    check("P05","A on CELEBRATE & CONTINUE leaves for the hub",states(m)==["CHAMPIONSHIP_SETUP"],states(m))
    check("P06","the pad needed no keyboard",all(k=="pad" for k,_ in INPUTS),INPUTS)
    check("P07","no script or resource error",errors_clean())

def mouse_case():
    start=finale_boot()
    press("Escape",.8)
    m=mark();click_at(680,88);time.sleep(.8);shot("recap",.5)
    check("M01","a click on RECAP & STANDINGS opens the recap",views(m)==["true"],views(m))
    f=footers(m);check("M02","the button now reads CLOSE RECAP and the footer follows",bool(f) and f[-1][0]=="open",f[-1:])
    m=mark();click_at(680,88);time.sleep(.8)
    check("M03","a click on CLOSE RECAP closes it",views(m)==["false"],views(m))
    m=mark();click_at(275,88);time.sleep(1.5)
    check("M04","a click on CELEBRATE & CONTINUE leaves for the hub",states(m)==["CHAMPIONSHIP_SETUP"],states(m))
    check("M05","no script or resource error",errors_clean())

def main_actions():
    current=text()[text().rfind("SHELL_STATE MAIN_MENU"):]
    found=re.findall(r"SHELL_MAIN_ACTIONS ([^\r\n]+)",current)
    return found[-1].split("|") if found else []
def hub_line(start=0):
    found=re.findall(r"SHELL_HUB ([^\r\n]+?) focus=(\d+)",tail(start))
    return (found[-1][0].split("|"),int(found[-1][1])) if found else ([],0)
def to_main_menu():
    """A fresh profile starts with the intro, a profile that has seen it opens on the title screen."""
    deadline=time.monotonic()+50
    while "SHELL_STATE INTRO" not in text() and "SHELL_STATE TITLE" not in text():
        if time.monotonic()>deadline or run.process.poll() is not None:raise RuntimeError("no intro or title")
        time.sleep(.2)
    pointer(W-3,H-3);time.sleep(.2)
    # The key that skips the intro is sometimes not seen in the first second of a freshly started nested window (measured: 2 of 4 first attempts of `series` aborted with
    # "no engine acknowledgement of Escape"), so it is repeated; a Return on the title or an Escape on the menu would not be a mistake of the probe, only of the tool.
    for attempt in range(4):
        if "SHELL_STATE TITLE" in text():break
        try:press("Escape")
        except RuntimeError:time.sleep(.8)
    run.wait("SHELL_STATE TITLE");run.wait("SHELL_SCENE showcase");time.sleep(.5)
    press("Return");run.wait("SHELL_STATE MAIN_MENU");time.sleep(1.2)
def open_hub():
    """Main menu -> WORLD CHAMPIONSHIP -> the hub; returns (commands, focus, mark before the Enter)."""
    menu_probe.main_focus(run,"championship",press);start=mark();press("Return")
    deadline=time.monotonic()+20
    while "SHELL_HUB_FACTS" not in tail(start):
        if time.monotonic()>deadline:raise RuntimeError("no hub")
        time.sleep(.05)
    time.sleep(1.6)
    commands,focus=hub_line(start)
    return commands,focus,start
def watch_again(label,want):
    """The hub of a finished series whose finale was seen: the new series first, WATCH THE FINALE one row down; the seen show stands on its final state at once, the recap is the same."""
    commands,focus,start=open_hub();fact("hub_"+label,[commands,focus])
    check(label+"1","the hub offers a new championship first and the finale as a secondary action (the finale was seen)",commands.index("champ_start")<commands.index("champ_ceremony") and commands[focus-1]=="champ_start",{"commands":commands,"focus":focus})
    m=mark();press("Down",.4);press("Return");wait_marker("SHOW_RECAP ",m,20);time.sleep(.8)
    again=recap_facts(m)
    check(label+"2","WATCH THE FINALE (one row down, one Enter) opens the finale; its recap is the same as the first time, from the saved series",again==want,{"first":want,"again":again})
    f=footers(m);fact("footers_"+label,f)
    check(label+"3","the seen show is not replayed: it stands on its final state at once (footer CONTINUE, never SKIP SHOW)",bool(f) and f[0][0]=="calm" and "SKIP_SHOW" not in f[0][1],f[:2])
    shot("again-"+label,.6)
    m=mark();press("Escape",1.6)
    check(label+"4","Esc leaves the finale for the hub (one press, nothing to skip)",states(m)==["CHAMPIONSHIP_SETUP"],states(m))
    m=mark();press("Escape",1.5)
    check(label+"5","Esc returns to the main menu",states(m)[-1:]==["MAIN_MENU"],states(m))
def series_case():
    global run
    profile="demo-finale-series-%s-%d"%(SIZE,os.getpid())
    run=Run("demo-finale-%s-%s-%s"%(TAG,CASE,SIZE),profile,("--config=racing.menu_window="+SIZE,"--config=racing.menu_series=done"));menu_probe.run=run
    to_main_menu()
    commands,focus,start=open_hub();fact("hub",[commands,focus])
    check("V01","the finished series offers WATCH THE FINALE first, focused",commands[focus-1:focus]==["champ_ceremony"],{"commands":commands,"focus":focus})
    t0=mark();press("Return");wait_marker("SHOW_RECAP ",t0,20);time.sleep(.6)
    got=recap_facts(t0);want=oracle_series();fact("recap",got);fact("oracle",{k:v for k,v in want.items() if k!="points"});fact("table",want["points"])
    check("V02","the finale opened from the hub","CHAMPIONSHIP_CEREMONY" in states(t0),states(t0))
    same_recap(got,want,"a REAL saved series (finale not yet watched); the trophy follows the oracle's champion (%s)"%want["champion"],"V03")
    press("Escape",.8);m=mark();press("Tab",1.0);shot("recap",.6)
    check("V05","Tab opens the recap of the saved series",views(m)==["true"],views(m))
    m=mark();press("Escape",.8)
    check("V06","Esc closes only the recap",views(m)==["false"] and states(m)==[],{"views":views(m),"states":states(m)})
    m=mark();press("Return",1.6)
    check("V07","Enter on the primary button leaves for the hub",states(m)==["CHAMPIONSHIP_SETUP"],states(m))
    commands,focus=hub_line(m);fact("hub_after",[commands,focus])
    check("V08","the hub now offers a new championship first and the finale as a secondary action",commands.index("champ_start")<commands.index("champ_ceremony"),commands)
    m=mark();press("Escape",1.5)
    check("V10","Esc in the hub returns to the main menu",states(m)[-1:]==["MAIN_MENU"],states(m))
    actions=main_actions();fact("main_actions",actions)
    check("V11","the main menu offers no CONTINUE CHAMPIONSHIP for a finished series",not any(a.startswith("champ_resume") for a in actions) and "championship" in actions,actions)
    watch_again("W",got)
    check("V18","no script or resource error in the first run",errors_clean())
    # the save is loaded from disk: a second engine on the SAME profile, without the seeding fixture
    run.close()
    run=Run("demo-finale-%s-%s-%s-reload"%(TAG,CASE,SIZE),profile,("--config=racing.menu_window="+SIZE,));menu_probe.run=run
    to_main_menu()
    actions=main_actions();fact("main_actions_reload",actions)
    check("V19","after a restart the main menu still offers no CONTINUE CHAMPIONSHIP for the finished series (it was loaded from the save)",not any(a.startswith("champ_resume") for a in actions),actions)
    watch_again("L",got)
    check("V28","no script or resource error after the restart",errors_clean())

CASES={"recap":recap_case,"recap-calm":lambda:recap_case(True),"recap-lost":lambda:recap_case(False,"daniel_stormforge"),"skip":skip_case,"pad":pad_case,"mouse":mouse_case,"series":series_case}
if __name__=="__main__":
    try:
        if CASE not in CASES:raise SystemExit("unknown case "+CASE)
        if CASE=="series":
            profile="demo-finale-series-%s-%d"%(SIZE,os.getpid())
            run=Run("demo-finale-%s-%s-%s"%(TAG,CASE,SIZE),profile,("--config=racing.menu_window="+SIZE,"--config=racing.menu_series=done"));menu_probe.run=run
        CASES[CASE]()
    except Exception as error:
        import traceback;traceback.print_exc()
        RESULT["aborted"]=str(error)[:600];print("ABORT",error,flush=True);check("ABORT","the case ran to its end",False,str(error)[:300])
    finally:
        if pad:pad.close()
        if run:run.close()
        RESULT["checks"]=CHECKS;RESULT["inputs"]=INPUTS
        (OUT/("%s__%s__%s.json"%(TAG,SIZE,CASE))).write_text(json.dumps(RESULT,indent=1))
    bad=[c for c in CHECKS if c["status"]=="FAIL"]
    print("DEMO FINALE %s %s %s: %d PASS, %d FAIL, %d N/A"%(TAG,SIZE,CASE,sum(c["status"]=="PASS" for c in CHECKS),len(bad),sum(c["status"]=="N/A" for c in CHECKS)),flush=True)
    sys.exit(1 if bad and STRICT else 0)
