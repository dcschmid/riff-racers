#!/usr/bin/env python3
"""Co-op grid tyre strip (UI sprint 2, package 07 follow-up): real route keyboard (P1) + virtual pad (P2) -> co-op lobby -> tour -> countdown.

    coop_tyres_probe.py <engine> <WxH> <tag>

Two frames inside the 3 s countdown (the strip of each viewport with its default selection, then after P1 pushed Right on the keyboard and P2 pushed the left
stick to the right), and the compound each kart really starts on (HUD_TYRES_GO is solo-only, so the co-op strip is judged by the frames). Weather is steered
(heavy rain on Iron Chorus) so that both viewports have a panel. Screenshots: <evidence>/<tag>__<size>__coop-grid-{a,b}.png (RIFF_PRERACE_EVIDENCE, default
build/evidence/pre-race). Run inside xvfb-run (build/scratch/bin/xvfb-run): it injects keys and a pad.
"""
import os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE,SIZE,TAG=sys.argv[1],sys.argv[2],sys.argv[3]
OUT=Path(os.environ.setdefault("RIFF_PRERACE_EVIDENCE",str(ROOT/"build/evidence/pre-race")));OUT.mkdir(parents=True,exist_ok=True)
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)
import menu_probe as fixture
from virtual_gamepad import Gamepad
W,H=(int(v) for v in SIZE.split("x"))
run=None;pads=[]
def tap(name):fixture.run=run;fixture.tap(name)
def mark():return run.log.stat().st_size
def button(pad,code=304,binding="pad_confirm"):
    start=mark();pad.event(1,code,1)
    deadline=time.monotonic()+8
    while time.monotonic()<deadline and not any("SHELL_INPUT" in l and "["+binding+"]" in l for l in run.log.read_text()[start:].splitlines()):time.sleep(.02)
    pad.event(1,code,0)
    while time.monotonic()<deadline and not any("SHELL_RELEASE" in l and "["+binding+"]" in l for l in run.log.read_text()[start:].splitlines()):time.sleep(.02)
    time.sleep(.25)
def fast_shot(label):
    subprocess.run(["ffmpeg","-v","error","-y","-f","x11grab","-video_size",SIZE,"-i",os.environ["DISPLAY"],"-frames:v","1",str(OUT/("%s__%s__%s.png"%(TAG,SIZE,label)))],check=True,timeout=30)
checks=[]
def check(ident,text,ok):
    checks.append(ok);print("CHECK %-4s %-4s %s"%("PASS" if ok else "FAIL",ident,text),flush=True)
try:
    profile="coop-tyres-"+str(os.getpid())
    run=fixture.Run("coop-tyres-"+TAG,profile,("--config=racing.menu_window="+SIZE,"--config=racing.coop_probe=1","--config=racing.input_debug=1","--config=racing.grid_hold=1",
        "--config=racing.weather_state=heavy_rain","--config=racing.weather_seed=731"));fixture.run=run
    run.wait("SHELL_STATE INTRO");tap("Return");run.wait("SHELL_STATE TITLE");tap("Return");run.wait("SHELL_STATE MAIN_MENU")
    fixture.main_focus(run,"coop_lobby",tap);tap("Return");run.wait("SHELL_STATE COOP_LOBBY");tap("Return");tap("Return")
    pad=Gamepad();pads.append(pad);time.sleep(1);button(pad)
    pad.close();run.wait("SHELL_DISCONNECTED COOP_LOBBY")
    pad=Gamepad();pads.append(pad);time.sleep(1);button(pad);tap("Return")
    run.wait("SHELL_STATE COOP_SELECT");time.sleep(.6);tap("Down");tap("Return");run.wait("SHELL_STATE DIFFICULTY");tap("Down")
    start=mark();tap("Return");run.wait("SHELL_STATE RACE_INTRO");time.sleep(.6);tap("Return")
    run.wait("SHELL_STATE RACE\n");run.wait("SHELL_RACE_PHASE countdown",60)
    fast_shot("coop-grid-a")
    fixture.key("Right",1);time.sleep(.15);fixture.key("Right",0)
    pad.event(3,0,32767);time.sleep(.15);pad.event(3,0,0)
    time.sleep(.15);fast_shot("coop-grid-b")
    run.wait("SHELL_RACE_PHASE racing",30)
    text=run.log.read_text()
    check("C01","a co-op race reached the countdown and GO with the strips built (no script or resource error)","ERROR:SCRIPT" not in text and "ERROR:RESOURCE" not in text)
    check("C02","the co-op HUD reported its nodes",bool(re.search(r"HUD_COMBINED_NODES \d+",text)))
    nodes=re.findall(r"HUD_COMBINED_NODES (\d+)",text)
    print("RESULT hud_combined_nodes=%s"%(nodes[-1] if nodes else None),flush=True)
finally:
    if run and run.process.poll() is None:run.close()
    for p in pads:p.close()
    for log in OUT.glob("coop-tyres-*.log"):
        for line in log.read_text().splitlines():
            if "SHELL_SAVE_PATH " in line:
                save=Path(line.split("SHELL_SAVE_PATH ",1)[1])
                if save.name==profile:save.unlink(missing_ok=True);Path(str(save)+".backup").unlink(missing_ok=True)
sys.exit(0 if checks and all(checks) else 1)
