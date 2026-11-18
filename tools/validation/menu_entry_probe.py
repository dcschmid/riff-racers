#!/usr/bin/env python3
"""Main-menu entry probe (UI sprint 2, package 04): what the menu offers, how fast it leaves, what the pointer does, whether re-entry is stable.

    menu_entry_probe.py <engine> <WxH> <case> <tag>

Cases (one engine run each, every run has its own throwaway profile):
  fresh    no save: the action list, default focus, hover, click, ten open/close cycles, a Confirm mash during the leave
  shots    no save: screenshots of the menu and of the hover state only; "shots-series" / "shots-roster" with such a profile
  path-quick / path-champ   inputs from the opened menu to the race loading screen: QUICK RACE, WORLD CHAMPIONSHIP (fresh profile)
  quit     QUIT asks first (Enter, stray Enter, Back, pointer), only YES ends the engine
  hover-assists / hover-pause   pointer focus on a listed screen; hover-track_select / hover-settings: a screen that is not listed ignores the pointer
  savefail a valid running championship whose save fails: CONTINUE is refused with "Saving unavailable"
  series   a valid running championship (racing.menu_series=valid): the list, one Confirm from the menu to the race
  roster   a running championship that cannot be resumed (one of its drivers no longer exists), then the same through the hub
  tracks   a running championship whose track list changed
  timing   Confirm -> next screen latency on SETTINGS, five trials; with RIFF_MENU_REDUCED=1 the profile has REDUCED MOTION on

Output: one RESULT line per measured fact (also written to <evidence>/<tag>__<size>__<case>.json) and screenshots
<evidence>/<tag>__<size>__<case>__<name>.png. The evidence directory is RIFF_SHELL_EVIDENCE (default build/evidence/menu-entry).
Run it inside xvfb-run; a probe that injects keys must never run on the real desktop. The pointer is moved with XTest in the probe's own X screen.
"""
import ctypes,json,os,re,socket,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,FULL_CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
CASE,_,FLAG=FULL_CASE.partition("-")   # "shots-series" = the shots case on a profile with a resumable series
os.environ.setdefault("RIFF_SHELL_EVIDENCE",str(ROOT/"build/evidence/menu-entry"))
OUT=Path(os.environ["RIFF_SHELL_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
import menu_probe
from menu_probe import Run,key

BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back"}
RESULT={"tag":TAG,"size":SIZE,"case":FULL_CASE}
W,H=(int(v) for v in SIZE.split("x"))
SCALE=W/1280   # 1280x800, 1280x720 and 1920x1080 are all width-limited on the 1280 x 720 canvas
run=None
def name(label): return OUT/("%s__%s__%s__%s.png"%(TAG,SIZE,FULL_CASE,label))
_LAST_SHOT=[None]
def shot(label,wait=.25,expect_new=True,tries=3):
    """A screenshot of the nested display. That display often hands back the previous frame (the same bytes twice), so unless `expect_new` is False the capture
    is repeated (up to `tries`) while it is byte-identical to this run's previous capture; if it still is, the fact stale_<label> says so and the image is no evidence."""
    import hashlib
    for attempt in range(tries if expect_new else 1):
        time.sleep(wait if attempt==0 else .5)
        subprocess.run(["import","-window","root","-define","png:compression-level=1",str(name(label))],check=True,timeout=30)
        digest=hashlib.md5(name(label).read_bytes()).hexdigest()
        if not expect_new or digest!=_LAST_SHOT[0]:break
    else:
        fact("stale_"+label,True)
    _LAST_SHOT[0]=digest
    return digest
def shot_fresh(label,differs_from,tries=3,wait=.2):
    """The nested display often hands back the previous frame (the same bytes twice): capture again until the picture differs from every md5 in `differs_from`;
    after `tries` captures the fact stale_<label> says so and the image is not evidence of a change."""
    import hashlib
    for _ in range(tries):
        shot(label,wait=wait,expect_new=False)
        digest=hashlib.md5(name(label).read_bytes()).hexdigest()
        if digest not in differs_from:return digest
        time.sleep(.5)
    fact("stale_"+label,True);return digest
def fact(key_,value):
    RESULT[key_]=value;print("RESULT %s=%s"%(key_,json.dumps(value)),flush=True)
def text(): return run.log.read_text()
def wait_marker(marker,start,timeout=8.0):
    """Monotonic time at which `marker` first appears after byte offset `start`; None on timeout."""
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if marker in run.log.read_text()[start:]:return time.monotonic()
        if run.process.poll() is not None:raise RuntimeError("engine exited: "+text()[-1500:])
        time.sleep(.002)
def press(label,settle=.16,marker=None,timeout=8.0):
    """Hold a key until the engine has seen it, release, and return (t_press, t_marker) with the time `marker` showed up."""
    binding=BINDING[label]
    start=run.log.stat().st_size;t0=time.monotonic();key(label,1)
    try:
        if wait_marker("[%s]"%binding,start,5) is None:raise RuntimeError("no engine acknowledgement of "+label)
        t_ack=time.monotonic()
        t_mark=wait_marker(marker,start,timeout) if marker else None
        if marker and t_mark is None:raise RuntimeError("timeout waiting for "+marker)
    finally:key(label,0)
    if run.process.poll() is None:wait_marker("SHELL_RELEASE",start,5)
    time.sleep(settle)
    return t_ack,t_mark
def last_focus():
    current=text()[text().rfind("SHELL_STATE MAIN_MENU"):]
    found=re.findall(r"SHELL_FOCUS MAIN_MENU (\d+)",current)
    return int(found[-1]) if found else None
def actions():
    current=text()[text().rfind("SHELL_STATE MAIN_MENU"):]
    found=re.findall(r"SHELL_MAIN_ACTIONS ([^\r\n]+)",current)
    return found[-1].split("|") if found else []
def states():
    return re.findall(r"SHELL_STATE (\w+)",text())
def confirm_on(index,**kw):
    """A Confirm on row `index`, never blind: a real pointer crossing the nested window (the owner's mouse) focuses rows by hover, and QUIT exits without a question.
    The focus is put on the row immediately before the key; press() takes the same arguments."""
    focus_to(index)
    return press("Return",**kw)
def row_xy(index):
    """Pixel position of main-menu row `index` (1-based): button column x = 68..486 canvas units, first row y = 408, step 46 (game/ui/main_menu/layout.lua)."""
    x=W/2+(68+200-640)*SCALE
    y=H/2+(360-(408-46*(index-1)))*SCALE
    return int(round(x)),int(round(y))
def move_pointer(x,y):
    menu_probe.xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    menu_probe.xt.XTestFakeMotionEvent(menu_probe.display,-1,x,y,0);menu_probe.x.XFlush(menu_probe.display)
def click():
    menu_probe.xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    menu_probe.xt.XTestFakeButtonEvent(menu_probe.display,1,1,0);menu_probe.x.XFlush(menu_probe.display)
    time.sleep(.08)
    menu_probe.xt.XTestFakeButtonEvent(menu_probe.display,1,0,0);menu_probe.x.XFlush(menu_probe.display)
def hover_row(index,jiggle=True):
    """Move the pointer onto a row the way a hand does (a few small steps), so the engine sees real motion deltas."""
    x,y=row_xy(index)
    if jiggle:
        move_pointer(x-30,y+60);time.sleep(.05);move_pointer(x-10,y+10);time.sleep(.05)
    move_pointer(x,y);time.sleep(.05);move_pointer(x+6,y+1);time.sleep(.35)

def to_main_menu():
    run.wait("SHELL_STATE INTRO")
    # Park the pointer in the corner of the nested display: a pointer that sits over a row when the menu opens (or a real mouse crossing the nested window)
    # would focus that row by hover (found when a blind Confirm hit QUIT in one run); the hover cases move it themselves.
    move_pointer(W-3,H-3);time.sleep(.2)
    press("Escape");run.wait("SHELL_STATE TITLE")
    run.wait("SHELL_SCENE showcase");time.sleep(.5)
    press("Return");run.wait("SHELL_STATE MAIN_MENU")
    deadline=time.monotonic()+10
    while not (actions() and last_focus()) and time.monotonic()<deadline:time.sleep(.02)
    time.sleep(.9)
def back_to_main(settle=1.0):
    """Esc from a screen that returns to the main menu; wait out the carried-confirm window (0.6 s) before the next Confirm."""
    n=states().count("MAIN_MENU");press("Escape")
    deadline=time.monotonic()+6
    while states().count("MAIN_MENU")<=n:
        if time.monotonic()>deadline:raise RuntimeError("Esc did not lead back to the main menu; states %s"%states()[-4:])
        time.sleep(.01)
    time.sleep(settle)
def focus_to(index):
    """Press Up/Down (shortest way round the wrapping list) until the engine reports `index`; reads the real focus after every key."""
    total=len(actions())
    for _ in range(total+3):
        at=last_focus()
        if at==index:return
        down=(index-at)%total;press("Down" if down<=total-down else "Up",settle=.2)
    raise RuntimeError("focus never reached row %d (at %s)"%(index,last_focus()))

def case_fresh():
    acts=actions();fact("actions",acts);fact("default_focus",last_focus())
    # --- pointer: hover over row 4 must (after the change) move the focus there without activating anything
    before=last_focus();count=len(states())
    start=run.log.stat().st_size
    hover_row(4)
    after=last_focus()
    fact("hover_row4",{"focus_before":before,"focus_after":after,"moved":after==4,"state_changed":len(states())!=count,
        "click_events":text()[start:].count("[click]")})
    # the pointer at rest must not fight the keyboard: Up moves one row from where the focus is, and the focus stays there
    at=last_focus();press("Up",settle=.3);up=last_focus();time.sleep(.5)
    fact("keyboard_after_hover",{"from":at,"after_up":up,"after_rest":last_focus(),"one_row_up":up==(at-2)%len(acts)+1})
    # moving the pointer again inside the same row hands the focus back to that row
    hover_row(4,jiggle=False);fact("pointer_moves_again",last_focus())
    # --- click on a row still focuses and activates it (existing behaviour, must not regress): SETTINGS
    sx,sy=row_xy(acts.index("settings")+1);move_pointer(sx-20,sy+40);time.sleep(.05);move_pointer(sx,sy);time.sleep(.3)
    n=len(states());start=run.log.stat().st_size;click()
    t=wait_marker("SHELL_STATE SETTINGS",start,6)
    fact("click_settings",{"opened":t is not None,"click_events":text()[start:].count("[click]"),"state_changes":len(states())-n})
    if t is None:raise RuntimeError("click did not open SETTINGS; the pointer test is not valid")
    time.sleep(.9);back_to_main()
    fact("focus_after_click_return",last_focus())
    # --- ten open/close cycles of CREDITS via keyboard: focus returns to the same row, bounded node count, no engine error
    row=acts.index("credits")+1;focus_to(row)
    ret=[];disturbed=[]
    for i in range(10):
        confirm_on(row,marker="SHELL_STATE CREDITS");time.sleep(.9)
        mark=len(text());back_to_main(settle=.4);ret.append(last_focus())
        # a pointer that is not the probe's (the owner's mouse over the nested window) can move the focus by hover while the probe waits: the log says so
        if re.search(r"SHELL_HOVER \d+ \d+ row \d+ focus \d+ -> \d",text()[mark:]):disturbed.append(i)
        time.sleep(.6)
    nodes=[int(v) for v in re.findall(r"SHELL_NODES MAIN_MENU (\d+)",text())]
    fact("cycles",{"count":10,"focus_returns":ret,"node_counts":sorted(set(nodes)),"all_returned_to_credits":all(r==row for i,r in enumerate(ret) if i not in disturbed),"disturbed_by_pointer":disturbed,"errors":"ERROR:" in text()})
    # --- a Confirm mash: six presses 25 ms apart (inside the 230 ms leave) must cause exactly one screen change
    focus_to(acts.index("settings")+1);time.sleep(.5)
    n=len(states())
    for _ in range(6):
        k0=time.monotonic();key("Return",1);time.sleep(.012);key("Return",0);time.sleep(max(0,.025-(time.monotonic()-k0)))
    time.sleep(1.2)
    fact("confirm_mash",{"presses":6,"new_states":states()[n:]})
    fact("errors","ERROR:" in text())

def case_shots():
    """Screenshots only (a capture stalls the window for seconds, so it never sits between two input steps)."""
    fact("actions",actions());fact("default_focus",last_focus())
    import hashlib
    shot("menu",wait=.3);menu_md5=hashlib.md5(name("menu").read_bytes()).hexdigest()
    if os.environ.get("RIFF_MENU_HOVER","1")=="1":
        time.sleep(1.5);hover_row(4)
        # before the change nothing happens on hover, so the picture is expected to equal the menu: one capture is enough there
        shot_fresh("hover-row4",{menu_md5},tries=3 if TAG.startswith("after") else 1,wait=.2)
        fact("focus_while_hovering",last_focus())

def case_series():
    acts=actions();fact("actions",acts);fact("default_focus",last_focus())
    start=run.log.stat().st_size;t0=time.monotonic()
    t_ack,t_mark=confirm_on(1,marker="SHELL_STATE RACE_LOADING",timeout=20)
    fact("confirm_to_race_loading",{"inputs":1,"first_action":acts[0] if acts else None,"seconds":round(t_mark-t_ack,3) if t_mark else None})

def case_refused():
    acts=actions();fact("actions",acts);fact("default_focus",last_focus())
    first=acts[0] if acts else None
    n=len(states())
    confirm_on(1,settle=.2)
    time.sleep(2.4)
    new=states()[n:]
    fact("first_row_confirm",{"command":first,"new_states":new,"stayed_on_menu":not new})
    if new:
        # the row led somewhere else (QUICK RACE once a series that cannot be resumed is no longer offered): nothing was refused
        time.sleep(.9);back_to_main()
    else:
        # The command was refused. Is the menu operable again? (The capture comes first: it stalls the window for seconds, so no input step follows it closely.)
        shot("after-refusal",wait=.1);time.sleep(2.0)
        f0=last_focus();press("Down",settle=.4);f1=last_focus()
        fact("input_after_refusal",{"focus_before":f0,"focus_after_down":f1,"moved":f1!=f0})
        fact("notice",re.findall(r"SHELL_MENU_NOTICE ([^\r\n]+)",text()))
        if CASE=="savefail" or f1==f0:return
    # through the hub: the refusal is written there (championship/common.lua draws state.error)
    focus_to(acts.index("championship")+1)
    press("Return",marker="SHELL_HUB",timeout=10);time.sleep(1.0)
    n=len(states());press("Return");time.sleep(1.2)
    fact("hub_confirm",{"new_states":states()[n:],"state_after":states()[-1]})
    shot("hub-after-confirm",wait=.3)

def journey(label,keys,goal="SHELL_STATE RACE_LOADING"):
    """Typical start paths, counted in key presses a player makes from the freshly opened main menu: `keys` = [(key, extra wait after it)].
    The waits are the pauses of a person reading a new screen (a Confirm within 0.4 s of the last one on a screen younger than 0.6 s is dropped as a double tap)."""
    start=run.log.stat().st_size;pressed=[]
    for key_,wait in keys:
        if key_=="Return" and "Return" not in pressed:focus_to(1 if "quick" in label else actions().index("championship")+1)   # the first Confirm acts on the menu row, the later ones on other screens
        press(key_,settle=.2);pressed.append(key_);time.sleep(wait)
        if goal in run.log.read_text()[start:]:break
    reached=wait_marker(goal,start,20) is not None
    fact(label,{"inputs":len(pressed),"keys":pressed,"reached":reached,"first_action":(actions() or [None])[0],"final_state":states()[-1]})

def case_path_quick():
    # QUICK RACE -> track screen -> RACE SETUP (difficulty) -> START (the pre-focused tier): three Confirms
    journey("quick_race_to_race_loading",[("Return",.9),("Return",.9),("Return",.9)])

def case_path_champ():
    acts=actions();fact("actions",acts)
    # WORLD CHAMPIONSHIP -> hub -> START: Down (or none when CONTINUE leads the list is not this case) + two Confirms
    steps=[("Down",.3)]*(acts.index("championship"))+[("Return",1.0),("Return",.9)]
    journey("world_championship_to_race_loading",steps)

def poll_exit(seconds):
    """True when the engine process ended within `seconds`."""
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        if run.process.poll() is not None:return True
        time.sleep(.02)
    return run.process.poll() is not None

def dialog_xy(which):
    """Pixel centre of the QUIT question's NO (1) or YES (2) button: card x = 68 (the list's left edge), buttons at +24 / +244, 208 / 202 wide, centre 45 above its bottom (200)."""
    x=68+(24+104 if which==1 else 244+101);y=200+45
    return int(round(W/2+(x-640)*SCALE)),int(round(H/2+(360-y)*SCALE))

def case_quit():
    """QUIT asks first: Enter on it, a stray Enter, Back and a click on NO never exit; only YES does."""
    acts=actions();row=acts.index("quit")+1
    focus_to(row)
    start=run.log.stat().st_size
    press("Return",settle=.3);time.sleep(1.0)
    fact("enter_on_quit",{"alive":run.process.poll() is None,"dialog_shown":"SHELL_MAIN_DIALOG quit" in text()[start:],"focus":last_focus(),"default_is_no":last_focus()==1})
    shot("quit-dialog",wait=.2)
    # a second, blind Enter lands on NO: the question closes and the focus is back on QUIT
    n=text().count("SHELL_MAIN_ACTIONS");press("Return",settle=.5);time.sleep(.8)
    fact("stray_enter_closes",{"alive":run.process.poll() is None,"list_back":text().count("SHELL_MAIN_ACTIONS")>n,"focus":last_focus(),"on_quit_row":last_focus()==row})
    # Back closes it too
    press("Return",settle=.5);time.sleep(.6);n=text().count("SHELL_MAIN_ACTIONS");press("Escape",settle=.5);time.sleep(.8)
    fact("back_closes",{"alive":run.process.poll() is None,"list_back":text().count("SHELL_MAIN_ACTIONS")>n,"on_quit_row":last_focus()==row})
    # the pointer: over YES it focuses YES (and does not choose it), over NO it focuses NO again
    press("Return",settle=.5);time.sleep(.6)
    nx,ny=dialog_xy(1);yx,yy=dialog_xy(2)
    move_pointer(yx-40,yy+30);time.sleep(.05);move_pointer(yx,yy);time.sleep(.05);move_pointer(yx+4,yy+1);time.sleep(.4)
    over_yes=last_focus();alive_yes=run.process.poll() is None
    move_pointer(nx-40,ny+30);time.sleep(.05);move_pointer(nx,ny);time.sleep(.05);move_pointer(nx+4,ny+1);time.sleep(.4)
    over_no=last_focus()
    fact("pointer_in_question",{"over_yes_focus":over_yes,"alive_over_yes":alive_yes,"over_no_focus":over_no})
    # YES quits (keyboard: Right, Enter); the engine ends after the 230 ms leave
    press("Right",settle=.3)
    if last_focus()!=2:raise RuntimeError("Right did not reach YES (focus %s)"%last_focus())
    t0=time.monotonic();key("Return",1);time.sleep(.03);key("Return",0)
    ended=poll_exit(6)
    fact("yes_quits",{"exited":ended,"seconds":round(time.monotonic()-t0,2) if ended else None})

def case_quit_old():
    """The unchanged menu: Enter on QUIT ends the engine at once."""
    acts=actions();focus_to(acts.index("quit")+1)
    t0=time.monotonic();key("Return",1);time.sleep(.03);key("Return",0)
    ended=poll_exit(6)
    fact("enter_on_quit_old",{"exited":ended,"seconds":round(time.monotonic()-t0,2) if ended else None})

def buttons_in_log(state_name):
    """(label, x, y) pixel centres (X convention, y down) of the buttons the layout audit measured for the last report of `state_name`."""
    t=text();begin=t.rfind("LAYOUT_BEGIN "+state_name+"\n")
    out=[]
    if begin<0:return out
    for line in t[begin:].splitlines()[1:]:
        if "LAYOUT_AUDIT " in line:break
        if "LAYOUT_ITEM\t" in line:
            f=line.split("LAYOUT_ITEM\t",1)[1].split("\t")
            if f[1]=="button":out.append((f[12],(float(f[4])+float(f[6]))/2,H-(float(f[5])+float(f[7]))/2))
    return out

def case_hover_screen():
    """Pointer focus on one screen booted directly (FLAG names it): a screen on the list focuses the button under the pointer without choosing it,
    a screen off the list ignores pointer motion. The buttons' pixel rectangles come from the development layout audit."""
    screen={"assists":"ASSISTS","track_select":"TRACK_SELECT","settings":"SETTINGS"}[FLAG]
    run.wait("SHELL_STATE "+screen)
    deadline=time.monotonic()+20
    while "LAYOUT_AUDIT "+screen not in text() and time.monotonic()<deadline:time.sleep(.1)
    time.sleep(1.0)
    buttons=buttons_in_log(screen)
    before=int(re.findall(r"SHELL_FOCUS %s (\d+)"%screen,text())[-1])
    candidates=[i for i in range(len(buttons)) if i+1!=before]
    if not candidates:raise RuntimeError("no second button on "+screen)
    target=candidates[0]+1;label,bx,by=buttons[target-1]
    n=len(states());h0=text().count("SHELL_HOVER")
    move_pointer(int(bx)-25,int(by)+25);time.sleep(.05);move_pointer(int(bx),int(by));time.sleep(.05);move_pointer(int(bx)+5,int(by)+1);time.sleep(.5)
    after=int(re.findall(r"SHELL_FOCUS %s (\d+)"%screen,text())[-1])
    fact("hover_"+FLAG,{"screen":screen,"buttons":len(buttons),"target":target,"target_label":label,"focus_before":before,"focus_after":after,
        "moved":after==target,"hover_events":text().count("SHELL_HOVER")-h0,"state_changed":len(states())!=n})
    shot("hover-"+FLAG,wait=.2)

def case_hover_pause():
    """Pointer focus in the pause menu of a real race (and, through the same code, its dialog)."""
    acts=actions();assert acts[0]=="play"
    confirm_on(1,settle=.2);time.sleep(.9)
    press("Return",settle=.2);time.sleep(.9)
    press("Return",settle=.2)
    menu_probe.reach_live_race(run)
    menu_probe.tap("Escape");run.wait("SHELL_STATE PAUSE");run.wait("SHELL_PAUSE_ACTIONS");time.sleep(1.2)
    pause_acts=re.findall(r"SHELL_PAUSE_ACTIONS ([^\r\n]+)",text())[-1].split("|")
    target=pause_acts.index("track_select")+1
    x=int(round(W/2+(70+220-640)*SCALE));y=int(round(H/2+(360-(488-(target-1)*64))*SCALE))
    before=int(re.findall(r"SHELL_FOCUS PAUSE (\d+)",text())[-1]);n=len(states());h0=text().count("SHELL_HOVER")
    move_pointer(x-25,y+25);time.sleep(.05);move_pointer(x,y);time.sleep(.05);move_pointer(x+5,y+1);time.sleep(.5)
    after=int(re.findall(r"SHELL_FOCUS PAUSE (\d+)",text())[-1])
    fact("hover_pause",{"screen":"PAUSE","target":target,"target_command":"track_select","focus_before":before,"focus_after":after,"moved":after==target,
        "hover_events":text().count("SHELL_HOVER")-h0,"state_changed":len(states())!=n})
    shot("hover-pause",wait=.2)

def case_timing():
    acts=actions();fact("actions",acts);fact("reduced",os.environ.get("RIFF_MENU_REDUCED")=="1")
    focus_to(acts.index("settings")+1)
    runs=[]
    for i in range(5):
        t_ack,t_mark=confirm_on(acts.index("settings")+1,marker="SHELL_STATE SETTINGS",timeout=10)
        runs.append(round(t_mark-t_ack,3));time.sleep(.9)
        back_to_main()
    fact("confirm_to_settings_seconds",runs)
    fact("median",sorted(runs)[len(runs)//2])

def main():
    global run
    os.environ["DM_SERVICE_PORT"]="dynamic"
    with socket.socket() as free_port:
        free_port.bind(("127.0.0.1",0));port=free_port.getsockname()[1]
    extra=["--config=racing.menu_window="+SIZE,"--config=profiler.remotery_port="+str(port)]
    series={"series":"valid","roster":"roster","tracks":"tracks","savefail":"valid"}.get(FLAG or CASE)
    if series:extra.append("--config=racing.menu_series="+series)
    if CASE=="savefail" or FLAG=="savefail":extra.append("--config=racing.menu_savefail=1")
    if os.environ.get("RIFF_MENU_REDUCED")=="1":extra.append("--config=racing.menu_reduced=1")
    boot=CASE=="hover" and FLAG!="pause"
    if boot:
        extra+=["--config=racing.layout_audit=1","--config=racing.boot_mode=screen","--config=racing.boot_screen="+{"assists":"ASSISTS","track_select":"TRACK_SELECT","settings":"SETTINGS"}[FLAG]]
    run=Run("entry-%s-%s-%s"%(TAG,FULL_CASE,SIZE),"menu-entry-%s-%s-%s-%d"%(TAG,FULL_CASE,SIZE,os.getpid()),tuple(extra))
    menu_probe.run=run
    try:
        if not boot:to_main_menu()
        if CASE not in ("fresh","shots","quit") and not boot:focus_to(1)    # never press Confirm blind: the row under a stray pointer may hold the focus (QUIT exits without a question)
        {"fresh":case_fresh,"shots":case_shots,"series":case_series,"roster":case_refused,"tracks":case_refused,"savefail":case_refused,"timing":case_timing,"quit":(case_quit_old if FLAG=="old" else case_quit),"hover":(case_hover_pause if FLAG=="pause" else case_hover_screen),
         "path":(case_path_quick if FLAG=="quick" else case_path_champ)}[CASE]()
    finally:
        run.close()
        RESULT["engine_errors"]=[l for l in run.log.read_text().splitlines() if "ERROR:" in l][:5]
        (OUT/("%s__%s__%s.json"%(TAG,SIZE,FULL_CASE))).write_text(json.dumps(RESULT,indent=1))
        for line in run.log.read_text().splitlines():
            if "SHELL_SAVE_PATH " in line:
                save=Path(line.split("SHELL_SAVE_PATH ",1)[1]);save.unlink(missing_ok=True);Path(str(save)+".backup").unlink(missing_ok=True)
    print("MENU ENTRY DONE",TAG,SIZE,CASE)
if __name__=="__main__":main()
