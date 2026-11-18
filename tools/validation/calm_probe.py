#!/usr/bin/env python3
"""Real-engine proof that REDUCED MOTION and REDUCED STAGE FLASHES act separately on the opening intro and the Credits screen (UI sprint 2, package 17).

Run under Xvfb: python3 tools/validation/calm_probe.py <engine> <WxH>      (./tools/defold calm-smoke)

Each case runs on its own isolated profile in four modes, seeded with racing.menu_reduced: 0 = as shipped, 1 = REDUCED MOTION, 2 = REDUCED STAGE FLASHES, 3 = both.

* intro:   the ~7.8 s opening plays out and prints SHELL_INTRO_LIGHT at its natural end: the brightest full-screen flash (alpha of the flash layer), the
           number of frames with the sweep bar and the largest visible logo scale. The flash is a brightness change (REDUCED STAGE FLASHES only), the
           sweep and the slam of the logo move (REDUCED MOTION; the sweep is also a light, so REDUCED STAGE FLASHES stills it too).
* credits: the Credits screen is booted directly, one section change is made with the keyboard, and the engine prints SHELL_CREDITS_SLIDE for every frame of
           the swap (offset of the content layer, alpha). The slide is REDUCED MOTION; REDUCED STAGE FLASHES leaves it.
"""
import re,sys,time
from menu_probe import Run
import credits_probe

def intro(mode):
    """One opening on a fresh profile; a stray input event on a machine whose keyboard registers as a joystick skips the intro: repeat (up to 3 times)."""
    for attempt in range(3):
        extra=['--config=racing.menu_window='+SIZE]+(['--config=racing.menu_reduced=%d'%mode] if mode else [])
        run=Run('calm-intro-%d-%d'%(mode,attempt),'calm-intro-%d-%d-%d'%(mode,attempt,PID),extra)
        try:
            run.wait('SHELL_STATE INTRO');run.wait('SHELL_INTRO_LIGHT ',30)
            text=run.log.read_text();line=re.findall(r'SHELL_INTRO_LIGHT ([^\r\n]+)',text)[-1]
            data=dict(re.findall(r'(\w+)=(\S+)',line))
            if float(data['duration'])>=7.0:return data
        finally:run.close()
    raise RuntimeError('the intro was skipped three times')

def credits(mode):
    extra=['--config=racing.menu_window='+SIZE,'--config=racing.boot_mode=screen','--config=racing.boot_screen=CREDITS']+(['--config=racing.menu_reduced=%d'%mode] if mode else [])
    run=Run('calm-credits-%d'%mode,'calm-credits-%d-%d'%(mode,PID),extra)
    try:
        run.wait('SHELL_STATE CREDITS');run.wait('SHELL_CREDITS 1/6');time.sleep(1.0)
        mark=len(run.log.read_text())
        credits_probe.press(run,'Right');run.wait('SHELL_CREDITS 2/6');time.sleep(.6)
        frames=[dict(re.findall(r'(\w+)=(\S+)',l)) for l in re.findall(r'SHELL_CREDITS_SLIDE ([^\r\n]+)',run.log.read_text()[mark:])]
        return frames
    finally:run.close()

def main():
    global SIZE,PID
    import os
    SIZE=sys.argv[2] if len(sys.argv)>2 else '1280x800';PID=os.getpid()
    for mode in (0,1,2,3):
        motion,flashes=mode in (1,3),mode in (2,3)
        d=intro(mode)
        flash,sweep,scale=float(d['flash_max']),int(d['sweep_frames']),float(d['logo_scale_max'])
        assert (d['motion'],d['flashes'])==(str(motion).lower(),str(flashes).lower()),'the engine did not read the options as seeded: %s'%d
        if flashes: assert flash==0,'REDUCED STAGE FLASHES: the intro still flashes (%s)'%d
        else: assert flash>.3,'without REDUCED STAGE FLASHES the intro lost its flash (%s)'%d
        if motion or flashes: assert sweep==0,'a reduction option: the intro still sweeps (%s)'%d
        else: assert sweep>5,'as shipped the intro lost its sweep (%s)'%d
        if motion: assert scale<=1.0001,'REDUCED MOTION: the logo still slams in from %.2f'%scale
        else: assert scale>1.3,'without REDUCED MOTION the logo lost its slam (%.2f)'%scale
        print('INTRO mode=%d motion=%s flashes=%s %s'%(mode,motion,flashes,d),flush=True)
    for mode in (0,1,2,3):
        motion=mode in (1,3)
        frames=credits(mode)
        assert frames,'no SHELL_CREDITS_SLIDE line: the swap did not run'
        far=max(abs(float(f['x'])) for f in frames);last=float(frames[-1]['a']);span=float(frames[-1]['age'])
        if motion:
            assert far==0,'REDUCED MOTION: the Credits content still slides (%.2f units)'%far
            assert last>=.99 and span<=.2,'REDUCED MOTION: the swap is not a short fade (alpha %.2f after %.3f s)'%(last,span)
        else:
            assert far>=5,'without REDUCED MOTION the swap lost its slide (%.2f units)'%far
        print('CREDITS mode=%d motion=%s frames=%d max_offset=%.2f final_alpha=%.2f swap=%.3f s'%(mode,motion,len(frames),far,last,span),flush=True)
    print('CALM PASS: REDUCED MOTION and REDUCED STAGE FLASHES act separately on the opening intro and the Credits swap in the real engine at '+SIZE,flush=True)

if __name__=='__main__':main()
