#!/usr/bin/env python3
"""Real Linux desktop QA: backend, F1 overlay, resize, minimize/restore, launch fullscreen."""
import argparse
import ctypes
import ctypes.util
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/linux'))
from graphics_evidence import glxinfo,inspect
from graphics_window import find_window


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine',required=True);p.add_argument('--project-file',default=__import__('engine_args').project_file())
    p.add_argument('--backend',choices=['auto','vulkan','opengl'],default='auto');p.add_argument('--label',required=True)
    p.add_argument('--fullscreen',action='store_true');p.add_argument('--software-diagnostic',action='store_true')
    p.add_argument('--release',action='store_true');p.add_argument('--track',default='iron_chorus')
    p.add_argument('--config',action='append',default=[]);p.add_argument('--skip-input',action='store_true',help='Render/shader QA without repeating F1 input checks')
    a=p.parse_args();out=ROOT/'build/evidence/graphics';out.mkdir(parents=True,exist_ok=True)
    engine=Path(a.engine).resolve();log=out/(a.label+'.log')
    args=['--backend='+a.backend] if engine.name=='riffcharged-racing' else ([] if a.backend=='auto' else ['--graphics-adapter='+a.backend])
    configs=['racing.boot_mode=race','racing.preferences=graphics_qa','racing.graphics_probe=1','racing.input_debug=1','racing.menu_probe=1',
             'racing.track='+a.track,'display.display_device_info=1','display.fullscreen='+str(int(a.fullscreen)),
             'display.high_dpi=0','sound.device=null','profiler.port=0','engine.run_while_iconified=1',*a.config]
    os_info=glxinfo();(out/(a.label+'-glxinfo.txt')).write_text(os_info)
    with log.open('w') as stream:
        proc=subprocess.Popen([str(engine),*args,*['--config='+c for c in configs],str((ROOT/a.project_file).resolve())],
            stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT,env={**os.environ,'RIFF_NO_DIALOG':'1','DM_SERVICE_PORT':'dynamic'},start_new_session=True)
        def logs():
            text=log.read_text();session=re.search(r'Riffcharged Racing startup log: (.+)',text)
            if session:
                directory=Path(session[1].strip());name='opengl' if (directory/'opengl.log').exists() else 'primary'
                native=directory/(name+'.native/log.txt')
                path=native if native.exists() else directory/(name+'.log')
                if path.exists():text=path.read_text()
            return text
        try:
            deadline=time.monotonic()+(90 if a.software_diagnostic else 30);window=None
            while time.monotonic()<deadline and proc.poll() is None:
                owned=find_window(proc.pid)
                if owned:
                    if window!=owned:
                        subprocess.run(['wmctrl','-ia',owned],check=True)
                        if a.software_diagnostic:
                            subprocess.run(['wmctrl','-ir',owned,'-b','remove,maximized_vert,maximized_horz'],check=True)
                            subprocess.run(['wmctrl','-ir',owned,'-e','0,-1,-1,640,360'],check=True)
                    window=owned
                if window and 'RIFF_GRAPHICS_RACE_READY' in logs():break
                time.sleep(.1)
            if not window or 'RIFF_GRAPHICS_RACE_READY' not in logs():raise RuntimeError('Race did not finish loading')
            subprocess.run(['wmctrl','-ia',window],check=True)
            if a.software_diagnostic:
                # Explicit CPU QA stays small; it is never a performance baseline.
                subprocess.run(['wmctrl','-ir',window,'-b','remove,maximized_vert,maximized_horz'],check=True)
                subprocess.run(['wmctrl','-ir',window,'-e','0,-1,-1,640,360'],check=True)
            time.sleep(2)
            def screenshot(suffix):
                subprocess.run(['import','-window',window,str(out/(a.label+'-'+suffix+'.png'))],check=True,timeout=10)
            screenshot('startup')
            state=subprocess.run(['xprop','-id',window,'_NET_WM_STATE'],capture_output=True,text=True,check=True).stdout
            geometry=subprocess.run(['xwininfo','-id',window],capture_output=True,text=True,check=True).stdout
            fullscreen_geometry=False
            if a.fullscreen:
                # Defold 1.13.1+ uses an undecorated monitor-sized window, not EWMH exclusive fullscreen.
                xwin=lambda name:int(re.search(r'(?m)^\s*'+name+r':\s*(-?\d+)',geometry)[1])
                bounds=(xwin('Absolute upper-left X'),xwin('Absolute upper-left Y'),xwin('Width'),xwin('Height'))
                for monitor in subprocess.run(['xrandr','--listmonitors'],capture_output=True,text=True,check=True).stdout.splitlines()[1:]:
                    m=re.search(r'(\d+)/\d+x(\d+)/\d+([+-]\d+)([+-]\d+)',monitor)
                    if m and bounds==(int(m[3]),int(m[4]),int(m[1]),int(m[2])):fullscreen_geometry=True
                if not fullscreen_geometry:
                    # RandR monitor rectangles can describe a scaled logical framebuffer.
                    query=subprocess.run(['xrandr','--query'],capture_output=True,text=True,check=True).stdout
                    for output in re.split(r'(?m)^(?=\S)',query):
                        header=output.splitlines()[0] if output else ''
                        origin=re.search(r' connected.*?\d+x\d+([+-]\d+)([+-]\d+)',header)
                        active=re.search(r'(?m)^\s+(\d+)x(\d+)\s+[^\n]*\*',output)
                        if origin and active and bounds==(int(origin[1]),int(origin[2]),int(active[1]),int(active[2])):fullscreen_geometry=True
                if not fullscreen_geometry:raise RuntimeError('Fullscreen window does not cover the monitor mode: '+str(bounds))
            if a.software_diagnostic or a.skip_input:
                screenshot('software-warning' if a.software_diagnostic else 'render')
            else:
                # F1 travels through the existing developer input mechanism.
                x=ctypes.CDLL(ctypes.util.find_library('X11'));xt=ctypes.CDLL(ctypes.util.find_library('Xtst'))
                x.XOpenDisplay.restype=ctypes.c_void_p;x.XOpenDisplay.argtypes=[ctypes.c_char_p]
                display=x.XOpenDisplay(None);x.XStringToKeysym.restype=ctypes.c_ulong
                x.XStringToKeysym.argtypes=[ctypes.c_char_p]
                x.XKeysymToKeycode.argtypes=[ctypes.c_void_p,ctypes.c_ulong];x.XKeysymToKeycode.restype=ctypes.c_uint
                xt.XTestFakeKeyEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
                x.XFlush.argtypes=[ctypes.c_void_p];x.XCloseDisplay.argtypes=[ctypes.c_void_p]
                x.XSetInputFocus.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
                x.XSetInputFocus(display,int(window,16),2,0);x.XFlush(display);time.sleep(.2)
                code=x.XKeysymToKeycode(display,x.XStringToKeysym(b'F1'))
                for pressed in (1,0):xt.XTestFakeKeyEvent(display,code,pressed,0);x.XFlush(display);time.sleep(.15)
                x.XCloseDisplay(display)
                deadline=time.monotonic()+8
                while not a.release and 'RIFF_GRAPHICS_PANEL_VISIBLE' not in logs() and time.monotonic()<deadline:time.sleep(.2)
                time.sleep(.7);screenshot('f1')
                if not a.release and 'RIFF_GRAPHICS_PANEL_VISIBLE' not in logs():raise RuntimeError('F1 graphics panel did not open')
                if a.release and 'RIFF_GRAPHICS_PANEL_VISIBLE' in logs():raise RuntimeError('Release graphics panel was enabled')
            if not a.fullscreen:
                subprocess.run(['wmctrl','-ir',window,'-b','remove,maximized_vert,maximized_horz'],check=True)
                subprocess.run(['wmctrl','-ir',window,'-e','0,-1,-1,980,650'],check=True);time.sleep(1)
                deadline=time.monotonic()+8
                while not a.release and not re.search(r'RIFF_GRAPHICS_VIEW.*"width":980',logs()) and time.monotonic()<deadline:time.sleep(.2)
                screenshot('resized')
                if not a.release and not re.search(r'RIFF_GRAPHICS_VIEW.*"width":980',logs()):raise RuntimeError('Renderer did not follow resize')
                subprocess.run(['wmctrl','-ir',window,'-b','add,hidden'],check=True);time.sleep(.3)
                subprocess.run(['wmctrl','-ia',window],check=True);time.sleep(.5)
            text=logs()
            if re.search(r'ERROR:(SCRIPT|RESOURCE)',text):raise RuntimeError('Script/resource error')
            evidence=inspect(text,os_info)
            if a.software_diagnostic and evidence['hardware']=='software' and 'RIFF_GRAPHICS_WARNING software renderer confirmed' not in text:raise RuntimeError('Software fallback did not warn')
            family=re.search(r"Installed graphics device 'ADAPTER_FAMILY_(\w+)'",text)
            qa=re.search(r'RIFF_GRAPHICS_QA (\{[^\n]+\})',text)
            backend=json.loads(qa[1])['backend'] if qa else family[1].lower() if family else 'unknown'
            if not a.software_diagnostic and evidence['hardware']!='hardware':raise RuntimeError('Hardware not confirmed: '+str(evidence))
            if a.backend!='auto' and backend!=a.backend:raise RuntimeError('Wrong backend: '+backend)
            if text.count('Installed graphics device')>1 or text.count('RIFF_GRAPHICS_QA')!=1:raise RuntimeError('Backend was recreated')
            if a.release and 'Riff Racers Graphics\n' in text:raise RuntimeError('Release startup diagnostics leaked')
            result={**evidence,'backend':backend,'fullscreen':a.fullscreen,'x11_state':state.strip(),'fullscreen_monitor_bounds':fullscreen_geometry,'release':a.release,'track':a.track,'config':a.config,'f1_tested':not (a.software_diagnostic or a.skip_input)}
            (out/(a.label+'.json')).write_text(json.dumps(result,indent=2)+'\n');log.write_text(text)
            print('GRAPHICS QA PASS '+json.dumps(result))
        finally:
            if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=5)


if __name__=='__main__':main()
