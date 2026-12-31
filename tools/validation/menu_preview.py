#!/usr/bin/env python3
"""Take the menu pictures of the tracks again: five karts on the way to the landmark of the start straight, real frames of the game without HUD.

  python3 tools/validation/menu_preview.py [--track ID ...] [--out assets/processed/ui]

Needs a current ./tools/defold build and an unlocked desktop (tools/render_audit/track_photos.py opens a small window per picture). Every picture is
taken at 2560x1440 and only scaled down to 1280x720, which smooths the edges. track_photos.py refuses a run that loaded another track.
After a change of drivers, karts, a start straight or the name of the game: run it, LOOK at the pictures, then ./tools/defold build.
"""
import argparse,subprocess,sys,tempfile,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
ROOT=Path(__file__).resolve().parents[2]
# The lead kart drives right of the middle (the track name stands at the bottom left of the card); the four starter karts are placed ahead of it.
# lead: driver of kart 1; node: racing-line node of kart 1; field: (nodes ahead, metres to the left of the line) per kart 2..5;
# pos/look: camera and target in the frame of kart 1 (left, up, ahead)
USUAL=dict(speed=22,freeze=.3,field=[(1,2.7),(2,-3.8),(2,.4),(3,3.9)],pos=(1.5,2.8,-7),look=(1.2,2.0,16),fov=63)
SHOTS={
    'iron_chorus':dict(USUAL,lead='mika_blaze',node=369),
    'razorline_riot':dict(USUAL,lead='jax_monroe',node=371,look=(1.2,1.9,16)),
    'cathedral_of_ash':dict(USUAL,lead='rhythm_kaur',node=3,fov=58),
    'machine_reign':dict(USUAL,lead='daniel_stormforge',node=277,field=[(1,2.9),(1,-.4),(2,-4.2),(3,3.9)],look=(1.2,1.8,16),fov=58),
    'frostfire_run':dict(USUAL,lead='leo_cruz',node=336,speed=18,freeze=.2,field=[(1,2.9),(1,-.4),(2,-4.2),(3,3.9)],pos=(1.5,2.8,-6.6),look=(1.2,2.2,16),fov=66),
}
LANE=-2.3
start=Lock()
def numbers(values): return ','.join('%g'%v for v in values)
def take(track,out,work):
    s=SHOTS[track];name='menu-'+track.replace('_','-')
    photo='rel=1;pos=%s;look=%s;fov=%g;freeze=%g;field_n=%s;field_l=%s'%(numbers(s['pos']),numbers(s['look']),s['fov'],s['freeze'],
        numbers(n for n,_ in s['field']),numbers(l for _,l in s['field']))
    command=[sys.executable,str(ROOT/'tools/render_audit/track_photos.py'),'--track',track,'--name',name,'--size','2560x1440','--photo',photo,
        '--weather','clear','--review-node','%d:%g:%g'%(s['node'],s['speed'],LANE),'--quality-override','shadow_distance=200,shadow_size=4096,prop_distance=3',
        '--config','racing.atmosphere=no_fog','--config','racing.review_driver='+s['lead'],'--settle','2.5','--timeout','30','--out',str(work)]
    for _ in range(3):                       # an engine now and then hangs while it starts in the nested display
        with start: time.sleep(1.5)          # two starts at the same moment would choose the same display number
        result=subprocess.run(command,capture_output=True,text=True)
        if result.returncode==0:
            target=out/(track.replace('_','-')+'.png')
            subprocess.run(['magick',str(work/(name+'.png')),'-filter','Lanczos','-resize','1280x720','-strip','PNG24:'+str(target)],check=True)
            return 'PREVIEW PASS '+track+' -> '+str(target)
    return 'PREVIEW FAIL '+track+' '+result.stderr[-300:]
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--track',nargs='+',choices=sorted(SHOTS),default=list(SHOTS))
    p.add_argument('--out',type=Path,default=ROOT/'assets/processed/ui')
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as work,ThreadPoolExecutor(2) as pool:
        lines=list(pool.map(lambda t:take(t,a.out,Path(work)),a.track))
    print('\n'.join(lines))
    return any('PREVIEW FAIL' in line for line in lines)
if __name__=='__main__': sys.exit(main())
