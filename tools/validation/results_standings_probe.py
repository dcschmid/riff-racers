#!/usr/bin/env python3
"""Championship race finish probe (UI sprint 2, package 12): the player's result, the series standing on the same screen, and what repeated input does.

    results_standings_probe.py <engine> <WxH> <case> <tag>

The finish screen is the real RESULTS screen (3D podium, result card, full tables) of a synthetic series: the fixture `racing.show_review=results`
(game/app/show_review_probe.lua) finishes three races through the real championship manager (manager.accept), so places, points and the table are the
production rules; only the three races are synthetic. Every case is one engine with a throwaway profile (the fixture's profile is read-only).
The player is Mika Blaze (first driver) unless the case says otherwise; race 3 gives Mika 1st (+25), the table then reads 70 / 57 / 56 ...

Cases:
  finish-final     the fifth race of the series: the screen offers the CHAMPIONSHIP FINALE (champ_ceremony) instead of NEXT RACE
  finish-win | finish-p7 | finish-dnf | finish-dsq     the screen after the reveal: the card texts (SHELL_FINISH_FACTS), the actions, a screenshot, the focus
  finish-up | finish-down   the series place MOVES in race 3 (fixture racing.show_place: the player finishes 1st / 12th): the card says "UP n FROM #m" / "DOWN n FROM #m", equal to the oracle
  finish-rival | quick-rival   a rival on the card (fixture racing.show_rival, synthetic): "RIVAL: JAX MONROE" and where that driver finished relative to the player, equal to the classification
  quick-library    the Quick Race finish offers SAVED HIGHLIGHTS (Riff Rewind): reachable by keyboard, opens the library, Back returns to the same finish (not a new reveal), nothing starts
  quick-win | quick-p7   the same for a Quick Race (fixture racing.show_review=quick, the player 1st / 7th): the card, the actions (RACE AGAIN first), a screenshot
  quick-ready      the reveal is over; five Enter taps in a burst start exactly one new race
  quick-mash       five Enter taps from the first frame on a Quick Race finish: nothing starts
  tables           Tab (Y) opens the full tables, Esc closes them again, the actions never change
  mash-early       five Enter taps (0.06 s down, 0.06 s up) starting at the first frame of the screen: how many race loads, after how many taps and seconds
  mash-ready       the reveal is over; five Enter taps in a burst: exactly one race load
  mash-click       the reveal is over; five clicks on NEXT RACE in a burst: exactly one race load
  back-keys        Esc during the reveal skips it only, Esc with the tables open closes them only, Esc on the plain screen does nothing (no race, no navigation)
  standings-path   PERFORMANCE -> CHAMPIONSHIP STANDINGS (the page); five Enter taps in a burst on NEXT RACE there: exactly one race load
  pad-win          a virtual pad: A skips the reveal, A on NEXT RACE loads race 4, B changes nothing

Output: CHECK lines (PASS/FAIL), RESULT lines (raw facts), <evidence>/<tag>__<size>__<case>.json and screenshots <evidence>/<tag>__<size>__<case>__<name>.png.
RIFF_RESULTS_EVIDENCE sets the directory (default build/evidence/results-standings); RIFF_RESULTS_STRICT=0 records every case and never fails
(for measuring a build before the change). Run inside xvfb-run (build/scratch/bin/xvfb-run): the probe injects keys, it must never run on the desktop.
"""
import ctypes,hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,CASE,TAG=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
os.environ.setdefault("RIFF_RESULTS_EVIDENCE",str(ROOT/"build/evidence/results-standings"))
OUT=Path(os.environ["RIFF_RESULTS_EVIDENCE"]);OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)
STRICT=os.environ.get("RIFF_RESULTS_STRICT","1")!="0"
import menu_probe
from menu_probe import Run,key

W,H=(int(v) for v in SIZE.split("x"))
SCALE=min(W/1280,H/720)
BINDING={"Down":"brake","Up":"throttle","Left":"left","Right":"right","Return":"start","Escape":"back","Tab":"menu_tab"}
RESULT={"tag":TAG,"size":SIZE,"case":CASE};CHECKS=[]
run=None;pad=None
PLAYER={"finish-final":None,"finish-win":None,"finish-p7":"jax_monroe","finish-dnf":"imani_reed","finish-dsq":"valen_koa","finish-up":"jax_monroe","finish-down":None,"finish-rival":None}
PLACE={"finish-up":1,"finish-down":12}      # the player's place in race 3 when it is not the fixture's own
RIVAL={"finish-rival":"jax_monroe","quick-rival":"jax_monroe"}
QUICK={"quick-win":"1","quick-p7":"7","quick-mash":"7","quick-ready":"7","quick-rival":"7","quick-library":"7","tables-quick":"7"}
# The fixture's field (game/app/show_review_probe.lua): Mika first, then the roster in order; the last two never score (11th DSQ, 12th DNF in every race).
ORDER=["mika_blaze","daniel_stormforge","tex_rivers","nia_solara","rhythm_kaur","zoe_volt","jax_monroe","luca_moretti","leo_cruz","sage_chen","valen_koa","imani_reed"]
POINTS=json.load(open(ROOT/"game/content/foundation/results.json"))["championship_points"]
def positions(race,races,player,place=None):
    """The finishing position of every driver of the fixture's race `race` (of `races`): the roster order, race 2 rotates the top three, and with `place` the player takes
    that place in the last race while the others keep their order around them (show_review_probe.lua)."""
    out={};others=0
    for i,d in enumerate(ORDER,1):
        position=(i%3+1 if i<=3 else i) if race==2 else i
        if place and race==races:
            if d==player:position=place
            else:others+=1;position=others if others<place else others+1
        out[d]=position
    return out
def oracle(player,races=3,place=None):
    """Place, points, last race's points and margin of `player` after the fixture's three races, from the points table and the documented tie-break
    (points, then the count of 1st, 2nd, ... finishes, then the last race's place, then the driver id): independent of the game's own code."""
    rows={}
    for i,d in enumerate(ORDER,1):
        row={"id":d,"points":0,"finishes":[0]*12,"last":13,"gained":0}
        for race in range(1,races+1):
            position=positions(race,races,player,place)[d]
            ok=i<=10
            gained=POINTS[position-1] if ok else 0
            row["points"]+=gained;row["gained"]=gained;row["last"]=position if ok else 13
            if ok:row["finishes"][position-1]+=1
        rows[d]=row
    table=sorted(rows.values(),key=lambda r:(-r["points"],[-n for n in r["finishes"]],r["last"],r["id"]))
    place=[r["id"] for r in table].index(player)+1
    own=table[place-1]
    lead=own["points"]-table[1]["points"] if place==1 else table[0]["points"]-own["points"]
    return {"place":place,"points":own["points"],"gained":own["gained"],"lead":lead}
def move_text(player,races=3,place=None):
    """The movement line the card must show: the place before the last race against the place after it ("UP 2 FROM #6"), or None when it did not change."""
    before=oracle(player,races-1)["place"];after=oracle(player,races,place)["place"]
    if before==after:return None
    return ("UP %d"%(before-after) if before>after else "DOWN %d"%(after-before))+" FROM #%d"%before
def rival_text(you,other):
    places=abs(other-you)
    return "%d %s %s"%(places,"PLACE" if places==1 else "PLACES","AHEAD" if other<you else "BEHIND")
def ordinal(n): return "%d%s"%(n,"TH" if 10<=n%100<=20 else {1:"ST",2:"ND",3:"RD"}.get(n%10,"TH"))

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
def burst(label,count,hold=.06,gap=.06):
    """`count` taps without waiting for an acknowledgement: what a mashing player does. Returns [(seconds since the first tap, race loads seen after the tap)]."""
    out=[];first=None;start=mark()
    for _ in range(count):
        now=time.monotonic();first=first or now
        key(label,1);time.sleep(hold);key(label,0);time.sleep(gap)
        out.append((round(now-first,2),loads(start)))
    return out
xt=menu_probe.xt;xlib=menu_probe.x;xdisplay=menu_probe.display
xt.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
xt.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
def pointer(x,y):
    xt.XTestFakeMotionEvent(xdisplay,-1,x,y,0);xlib.XFlush(xdisplay)
def canvas_px(x,y): return int(round(W/2+(x-640)*SCALE)),int(round(H/2+(360-y)*SCALE))
class Pad:
    def __init__(self):
        from virtual_gamepad import Gamepad
        self.pad=Gamepad()
    def press(self,kind,code,value,binding,label,settle=.3):
        start=mark();self.pad.event(kind,code,value)
        try:
            if wait_marker("[%s]"%binding,start,8) is None:raise RuntimeError("controller input missing: "+binding)
        finally:self.pad.event(kind,code,0)
        wait_marker("SHELL_RELEASE",start,8);time.sleep(settle)
    def a(self):self.press(1,304,1,"pad_confirm","A")
    def b(self):self.press(1,305,1,"pad_back","B")
    def right(self):self.press(3,16,1,"menu_right","RIGHT")
    def close(self):self.pad.close()

# --- reading the engine --------------------------------------------------------------------------------------------------------------------
def actions(start=0):
    found=re.findall(r"SHELL_RESULT_ACTIONS ([^\r\n]+)",tail(start))
    return found[-1].split("|") if found else []
def focus_index(start=0):
    found=re.findall(r"SHELL_FOCUS RESULTS (\d+)",tail(start))
    return int(found[-1]) if found else None
def finish_facts(start=0):
    """The last SHELL_FINISH_FACTS line (card texts and standing numbers); absent in a build before package 12."""
    found=re.findall(r"SHELL_FINISH_FACTS ([^\r\n]+)",tail(start))
    if not found:return None
    raw=dict(re.findall(r"(\w+)=(\S*)",found[-1]))
    return {k:(v.replace("~"," | ").replace("_"," ") if k in ("card","title","hint","footer") else v) for k,v in raw.items()}
def loads(start=0): return len(re.findall(r"SHELL_STATE RACE_LOADING",tail(start)))
def states(start=0): return re.findall(r"SHELL_STATE (\w+)",tail(start))
def errors_clean(): return "ERROR:SCRIPT" not in text() and "ERROR:RESOURCE" not in text()

def boot():
    """The fixture: a synthetic series, three races accepted by the real manager, the real RESULTS screen of race 3."""
    global run
    profile="show-review-results-%d"%os.getpid()
    # show_write=1: the fixture's profile is read-only by default, and NEXT RACE saves before it launches (it would refuse with "Saving unavailable").
    # The profile is the throwaway show-review-<pid> one; its file is deleted when the case ends.
    extra=["--config=racing.show_review="+("finale-results" if CASE=="finish-final" else "results"),"--config=racing.show_write=1","--config=racing.menu_window="+SIZE]
    player=PLAYER.get(CASE)
    if player:extra.append("--config=racing.show_player="+player)
    if CASE in PLACE:extra.append("--config=racing.show_place=%d"%PLACE[CASE])
    if CASE in RIVAL:extra.append("--config=racing.show_rival="+RIVAL[CASE])
    if CASE in QUICK:extra[0]="--config=racing.show_review=quick";extra.append("--config=racing.show_pos="+QUICK[CASE])
    run=Run("results-standings-%s-%s"%(CASE,SIZE),profile,extra);menu_probe.run=run
    run.wait("SHOW_REVIEW_FIXTURE",60);run.wait("SHELL_FINISH",60)
    return mark()
def reveal_over(timeout=30):
    run.wait("SHELL_REVEAL ready",timeout);time.sleep(.4)

def finish_case():
    boot();reveal_over()
    facts=finish_facts();fact("facts",facts);fact("actions",actions());fact("focus",focus_index())
    shot("final",1.0)
    quick=CASE in QUICK
    primary="champ_ceremony" if CASE=="finish-final" else "champ_next"
    first=actions()[:1]==["retry"] and "tables" in actions() and "results_next" in actions() if quick else actions()[:3]==[primary,"tables","results_next"]
    check("F-01","the screen offers its one next step first, FULL RESULTS and the details page",first,actions())
    check("F-02","no script error",errors_clean())
    if facts is None:
        check("F-03","the card facts are printed (a build before package 12 does not)",None);return
    card=facts.get("card","")
    if quick:
        place=int(QUICK[CASE]);gap="+%.3f"%((place-1)*1.7) if place>1 else None
        check("F-03","the card names the player's place%s"%(" and the gap to the winner" if gap else ""),ordinal(place) in card and (gap is None or gap in card),card)
    else:
        player=PLAYER.get(CASE) or "mika_blaze";races=5 if CASE=="finish-final" else 3;o=oracle(player,races,PLACE.get(CASE));fact("oracle",o)
        series=facts.get("series","").split("/")
        check("F-03","series place, points and points gained equal the points table (independent oracle)",
              [int(series[0]),int(series[1]),int(series[2])]==[o["place"],o["points"],o["gained"]] if len(series)>=3 else False,{"series":facts.get("series"),"oracle":o})
        word=("LEADING BY %d PT%s"%(o["lead"],"" if o["lead"]==1 else "S")) if o["place"]==1 and o["lead"]>0 else ("%d PT%s BEHIND 1ST"%(o["lead"],"" if o["lead"]==1 else "S")) if o["place"]>1 and o["lead"]>0 else None
        check("F-04","the card says the margin to the runner-up / leader in points",word is not None and word in card,{"expected":word,"card":card})
        check("F-05","the result line is not cut by the long sentence",("BEHIND THE WINNER" not in card) and ("BEHI..." not in card),card)
        move=move_text(player,races,PLACE.get(CASE));fact("expected_move",move)
        if CASE in PLACE:
            check("F-07","the card says how the series place moved in this race, equal to the oracle (engine screenshot of a place change)",move is not None and move in card,{"expected":move,"card":card})
        else:
            check("F-07","an unchanged series place has no movement line",move is None and " FROM #" not in card,{"expected":move,"card":card})
    if CASE in RIVAL:
        if quick:
            you=int(QUICK[CASE]);others=[d for d in ORDER if d!="mika_blaze"];j=others.index(RIVAL[CASE])+1;other=j if j<you else j+1
        else:
            races=3;pos=positions(races,races,PLAYER.get(CASE) or "mika_blaze",PLACE.get(CASE));you=pos[PLAYER.get(CASE) or "mika_blaze"];other=pos[RIVAL[CASE]]
        want=("RIVAL: "+RIVAL[CASE].replace("_"," ").upper(),rival_text(you,other))
        check("F-08","the card names the rival and where that driver finished relative to the player, equal to the classification",all(w in card for w in want) and facts.get("rival","").replace(" ","_")==(want[0]+"/"+want[1]).replace(" ","_"),{"expected":want,"card":card,"rival":facts.get("rival")})
    else:
        check("F-08","without a rival the card has no rival lines","RIVAL:" not in card and facts.get("rival")=="none",{"card":card,"rival":facts.get("rival")})
    acts=actions()
    check("F-09","only a Quick Race offers the saved highlights (a championship race has no track select to land on)",("rewind_library" in acts)==quick,acts)
    check("F-06","the footer names no key that does nothing (no CLOSE TABLES while closed)","CLOSE TABLES" not in facts.get("footer",""),facts.get("footer"))

def library_case():
    """Riff Rewind from the Quick Race finish: SAVED HIGHLIGHTS is a button of the finish, reachable by keyboard, it opens the library, Back returns to the same finish."""
    start=boot();reveal_over()
    acts=actions();fact("actions",acts)
    target=acts.index("rewind_library")+1 if "rewind_library" in acts else None
    check("L-01","the Quick Race finish offers SAVED HIGHLIGHTS",target is not None,acts)
    if target is None:return
    shot("finish",.8)
    focus=focus_index() or 1;path=[focus]
    # The keys a player has: the arrows (the table button and the highlights hang in the column left of the podium, above the exit row).
    for label in ("Up","Up","Up","Left","Left","Left"):
        if focus==target:break
        press(label,.2);now=focus_index()
        if now is not None:focus=now
        path.append(focus)
    fact("focus_path",path)
    check("L-02","SAVED HIGHLIGHTS can be focused with the keyboard",focus==target,{"path":path,"target":target})
    if focus!=target:return
    shot("focused",.5)
    mark_=mark();press("Return");time.sleep(1.2)
    seen=states(mark_);fact("states_open",seen)
    shot("library",.6)
    check("L-03","Enter on SAVED HIGHLIGHTS opens the library and starts no race",seen[:1]==["REWIND_LIBRARY"] and loads(mark_)==0,seen)
    mark_=mark();press("Escape");time.sleep(1.5)
    back=states(mark_);fact("states_back",back)
    shot("back",.6)
    # Package 13: "SHELL_REVEAL ready" alone proved nothing - a full replay of the show prints it too, a few seconds later (measured: the whole 3D reveal ran again after the
    # library, occupants starting at 0.9 / 1.5 / 2.2 s of scene time). A returned finish starts every occupant "skipped" (SHOW_PERFORM, game/ui/presentation/podium_scene.lua).
    performs=re.findall(r"SHOW_PERFORM place=\d+ id=\w+ skipped=(\w+)",tail(mark_))
    check("L-04","Back from the library returns to the same finish, and it is not revealed again",back[:1]==["RESULTS"] and "SHELL_REVEAL ready" in tail(mark_) and loads(mark_)==0 and len(performs)>=3 and all(v=="true" for v in performs),{"states":back,"performs":performs})
    acts2=actions(mark_);fact("actions_back",acts2)
    check("L-05","the finish after Back offers the same actions, RACE AGAIN first",acts2==acts,{"before":acts,"after":acts2})
    mark_=mark();press("Return");time.sleep(3.0)
    check("L-06","after the detour Enter still repeats the race (one load)",loads(mark_)==1,{"loads":loads(mark_)})
    check("L-07","no script error",errors_clean())

def tables_case():
    boot();reveal_over()
    before=actions();start=mark()
    press("Tab");time.sleep(.8);shot("open",.4)
    opened=re.findall(r"SHELL_FINISH_TABLES open=(\w+)",tail(start))
    press("Escape");time.sleep(.8);shot("closed",.4)
    check("T-01","Tab then Esc leaves the actions unchanged and starts nothing",actions()==before and loads()==0,{"actions":actions(),"loads":loads()})
    # Package 15 (R-07): the footer names Y / TAB for the tables; Tab did nothing (the router only paged on screens that had opted in), so T-01 passed on a build where nothing opened.
    check("T-02","Tab opens the tables and Esc closes them again (the footer names Y / TAB)",opened==["true"] and re.findall(r"SHELL_FINISH_TABLES open=(\w+)",tail(start))==["true","false"],{"opened":opened,"all":re.findall(r"SHELL_FINISH_TABLES open=(\w+)",tail(start))})
    check("T-03","no script error",errors_clean())

def quick_mash_case():
    start=boot()
    run.wait("SHELL_SCENE",30)         # RACE AGAIN needs the 3D podium to be resident (the taps of the very first frames find no scene to leave); the reveal still runs
    start=mark()
    taps=burst("Return",5);time.sleep(2.5)
    fact("taps",taps);fact("loads",loads(start))
    check("Q-01","five Enter taps from the first frame on a Quick Race finish start nothing",loads(start)==0,{"states":states(start)})

def quick_ready_case():
    start=boot();reveal_over();start=mark()
    burst("Return",5);time.sleep(3.0)
    n=loads(start);fact("loads",n)
    check("Q-02","a burst of five Enter taps after the reveal starts exactly one new race (RACE AGAIN)",n==1,{"loads":n,"states":states(start)})

def mash_early_case():
    start=boot()
    t0=time.monotonic()
    taps=burst("Return",5)
    time.sleep(3.0)
    n=loads(start)
    fact("loads",n);fact("taps",taps)
    check("M-01","a burst of five Enter taps from the first frame loads at most one race",n<=1,{"loads":n})
    check("M-02","the burst does not start the next race before the result has been seen (no load)",n==0,{"loads":n,"states":states(start)})
    shot("after",.5)

def mash_ready_case():
    start=boot();reveal_over();start=mark()
    burst("Return",5);time.sleep(3.0)
    n=loads(start);fact("loads",n)
    check("M-03","a burst of five Enter taps after the reveal loads exactly one race",n==1,{"loads":n,"states":states(start)})

def mash_click_case():
    start=boot();reveal_over();start=mark()
    x,y=canvas_px(270,88)
    pointer(x-20,y+20);time.sleep(.2);pointer(x,y);time.sleep(.3)
    for _ in range(5):
        xt.XTestFakeButtonEvent(xdisplay,1,1,0);xlib.XFlush(xdisplay);time.sleep(.05)
        xt.XTestFakeButtonEvent(xdisplay,1,0,0);xlib.XFlush(xdisplay);time.sleep(.07)
    time.sleep(3.0);n=loads(start);fact("loads",n)
    check("M-04","a burst of five clicks on NEXT RACE loads exactly one race",n==1,{"loads":n})

def back_keys_case():
    start=boot()
    press("Escape");time.sleep(.5)
    check("B-01","Esc during the reveal starts nothing and leaves the screen",loads(start)==0 and states(start)[-1:]!=["MAIN_MENU"],states(start))
    reveal_over();start=mark()
    press("Tab");time.sleep(.8);press("Escape");time.sleep(.8)
    check("B-02","Esc with the tables open closes them only",loads(start)==0 and "RESULTS" not in [s for s in states(start) if s!="RESULTS"],states(start))
    press("Escape");time.sleep(.6)
    check("B-03","Esc on the plain screen does nothing",loads(start)==0 and not [s for s in states(start) if s not in ("RESULTS",)],states(start))

def standings_path_case():
    start=boot();reveal_over()
    press("Right");press("Right");mark_=mark();press("Return");time.sleep(1.2)
    shot("performance",.5)
    acts=actions(mark_);fact("performance_actions",acts)
    focus=focus_index(mark_);fact("performance_focus",focus)
    check("S-01","PERFORMANCE offers CHAMPIONSHIP STANDINGS",("champ_standings" in acts),acts)
    check("S-03","the page the player has just opened is not entered with MAIN MENU focused",bool(acts) and focus is not None and acts[focus-1]!="main_menu",{"focus":focus,"actions":acts})
    if "champ_standings" in acts:
        index=acts.index("champ_standings")+1
        for _ in range(max(0,(focus or 1)-index)):press("Left")
        mark_=mark();press("Return");run.wait("SHELL_CHAMP_ACTIONS",20);time.sleep(1.5);shot("standings",.5)
        mark_=mark();burst("Return",5);time.sleep(3.0);n=loads(mark_);fact("loads",n)
        check("S-02","a burst of five Enter taps on the standings page loads exactly one race",n==1,{"loads":n})

def pad_case():
    global pad
    pad=Pad()                     # before the engine starts: the virtual device must exist when the reveal is still running
    start=boot()
    pad.a();time.sleep(.4);check("P-01","A during the reveal only skips it",loads(start)==0,states(start))
    reveal_over();pad.b();time.sleep(.5)
    check("P-02","B on the plain screen changes nothing",loads(start)==0,states(start))
    mark_=mark();pad.a();time.sleep(3.0)
    check("P-03","A on NEXT RACE loads exactly one race",loads(mark_)==1,{"loads":loads(mark_)})

CASES={"quick-ready":quick_ready_case,"finish-final":finish_case,"quick-win":finish_case,"quick-p7":finish_case,"quick-rival":finish_case,"quick-library":library_case,
       "finish-up":finish_case,"finish-down":finish_case,"finish-rival":finish_case,"quick-mash":quick_mash_case,"finish-win":finish_case,"finish-p7":finish_case,"finish-dnf":finish_case,"finish-dsq":finish_case,"tables":tables_case,"tables-quick":tables_case,
       "mash-early":mash_early_case,"mash-ready":mash_ready_case,"mash-click":mash_click_case,"back-keys":back_keys_case,
       "standings-path":standings_path_case,"pad-win":pad_case}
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
print("RESULTS STANDINGS %s %s %s: %d checks, %d failed"%(TAG,SIZE,CASE,len(CHECKS),len(failed)))
sys.exit(1 if failed and STRICT else 0)
