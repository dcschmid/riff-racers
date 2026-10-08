#!/usr/bin/env python3
"""Actual native main-menu captures, focus/return checks and isolated profile cleanup."""
import os,re,socket,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SIZE=sys.argv[2] if len(sys.argv)>2 else "1280x720"
OUT=Path(os.environ.get("RIFF_MENU_EVIDENCE",str(ROOT/"build/evidence/main-menu")))/SIZE
os.environ["RIFF_SHELL_EVIDENCE"]=str(OUT)
import menu_probe
from menu_probe import Run,key

def press(run,name,binding,settle=.16):
    start=run.log.stat().st_size
    def ack(prefix):
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            if any(prefix in line and "[%s]"%binding in line for line in run.log.read_text()[start:].splitlines()):return
            time.sleep(.01)
        raise RuntimeError("No engine acknowledgement: "+prefix+" "+binding)
    key(name,1)
    try:ack("SHELL_INPUT")
    finally:key(name,0)
    if run.process.poll() is None:ack("SHELL_RELEASE")
    time.sleep(settle)

def capture(name):
    subprocess.run(["import","-window","root","-define","png:compression-level=1",str(OUT/(name+".png"))],check=True,timeout=30)

def main():
    # The editor or another probe can own the default debug service/profiler ports.
    os.environ["DM_SERVICE_PORT"]="dynamic"
    with socket.socket() as free_port:
        free_port.bind(("127.0.0.1",0));port=free_port.getsockname()[1]
    run=Run("menu","main-menu-shots-"+SIZE+"-"+str(os.getpid()),
        ("--config=racing.menu_window="+SIZE,"--config=profiler.remotery_port="+str(port)))
    menu_probe.run=run
    try:
        run.wait("SHELL_STATE INTRO");press(run,"Escape","back");run.wait("SHELL_STATE TITLE")
        run.wait("SHELL_SCENE showcase");time.sleep(.5)
        press(run,"Return","start");run.wait("SHELL_STATE MAIN_MENU")
        # Navigate while entrance is still active: no wait-for-animation requirement.
        press(run,"s","brake");run.wait("SHELL_FOCUS MAIN_MENU 2")
        press(run,"w","throttle");run.wait("SHELL_FOCUS MAIN_MENU 1")
        time.sleep(.8);capture("main-menu")
        press(run,"Down","brake");run.wait("SHELL_FOCUS MAIN_MENU 2")
        time.sleep(.25);capture("co-op-selected")
        press(run,"Up","throttle");run.wait("SHELL_FOCUS MAIN_MENU 1")
        # Reopening builds a fresh entrance/leave; each view has the same bounded node count.
        press(run,"Escape","back");run.wait("SHELL_STATE TITLE")
        press(run,"Return","start");run.wait("SHELL_STATE MAIN_MENU")
        time.sleep(.8);capture("returned")
        text=run.log.read_text()
        counts=[int(v) for v in re.findall(r"SHELL_NODES MAIN_MENU (\d+)",text)]
        assert len(counts)==2 and len(set(counts))==1 and counts[0]<240,counts
        assert "ERROR:" not in text,text[-2000:]
        assert "SHELL_PROFILE fans=0" in text,"fresh dynamic profile did not load"
        print("MAIN MENU PASS",SIZE,"native captures; WASD/arrows/Enter/Esc, early navigation, reentry; nodes",counts)
    finally:
        run.close()
        for line in run.log.read_text().splitlines():
            if "SHELL_SAVE_PATH " in line:
                save=Path(line.split("SHELL_SAVE_PATH ",1)[1]);save.unlink(missing_ok=True);Path(str(save)+".backup").unlink(missing_ok=True)
if __name__=="__main__":main()
