#!/usr/bin/env python3
"""Does the race HUD stand on the racing line? (UI sprint 2, package 09)

./tools/defold hud-line-audit [--sizes 1280x800,1280x720] [--tracks iron_chorus,...] [--seconds 130] [--scale 100]

For each track an autoplay race (the shared AI drives the player's kart through the whole lap loop) runs with racing.hud_line_audit=1
(game/ui/hud/line_audit.lua): the road ahead of the player is projected through the real race camera and tested against the content boxes of the corner
clusters and the mini-map. The engine prints cumulative HUD_LINE counters every 10 HUD seconds; this probe waits until `--seconds` of HUD time have passed,
takes the last line and prints, per cluster, the share of the sampled frames in which the centre line / either road edge of the next 70 m lies inside its box,
overall and separately for curves (20 degrees within 45 m). Results are also written to build/evidence/hud-line/<label>/<size>.json.
The measure is geometric (camera + track data), not a pixel comparison: it cannot see an object the road passes behind, only the HUD boxes it passes under."""
import json,os,re,sys
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from hud_shots_probe import clean,capture

TRACKS=['iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run']
NAMES=['TL','TR','BL','BL_MAX','BR','MM','MM_R100','MM_OLD']


def parse(line):
    fields=dict(re.findall(r'(\w+)=(\S+)',line))
    def table(key):return {k:int(v) for k,v in (pair.split(':') for pair in fields[key].split(','))}
    return {'t':int(fields['t']),'frames':int(fields['frames']),'curve_frames':int(fields['curve_frames']),
        'centre':table('centre'),'edge':table('edge'),'curve_centre':table('curve_centre'),'curve_edge':table('curve_edge')}


def driver():
    """Who drives the player's kart: the race AI (autoplay, default) or the lap-probe fixture at a skill profile (RIFF_LINE_DRIVER=lap:novice|normal|main_fast|expert, the field parked),
    which gives other lines: a human drives neither, the profiles show how much the measure depends on the style."""
    choice=os.environ.get('RIFF_LINE_DRIVER','autoplay')
    if choice.startswith('lap:'):return ('--config=racing.lap_probe='+choice[4:],'--config=racing.lap_probe_laps=12')
    return ('--config=racing.autoplay=1',)


def percent(part,whole):return 100.0*part/whole if whole else float('nan')


def run_track(size,track,seconds,extra,out):
    run=Run('hudline-%s-%s-%s'%(os.environ.get('RIFF_LINE_LABEL','run'),track,size),'hud-line-%s-%s-%d'%(track,size,os.getpid()),
        ('--config=racing.menu_window='+size,'--config=racing.boot_mode=race','--config=racing.track='+track,*driver(),'--config=racing.hud_line_audit=1',*extra))
    menu_probe.run=run
    try:
        run.wait('HUD_LINE t=%d'%seconds,seconds*6+120)
        capture(out,'%s-%s'%(track,size))        # one frame of the racing view, to check the projected kart position (kart=x,y in HUD canvas units) by eye
        text=run.log.read_text()
        assert 'ERROR:SCRIPT:' not in text and 'ERROR:RESOURCE:' not in text,'engine reported an error on '+track
        line=[l for l in text.splitlines() if 'HUD_LINE t=' in l][-1]
        result=parse(line)
        result['track'],result['size']=track,size
        return result
    finally:
        clean(run);run.close()


def main():
    engine,size=sys.argv[1],sys.argv[2]
    seconds=int(os.environ.get('RIFF_LINE_SECONDS','130'))
    tracks=sys.argv[3:] or TRACKS
    extra=os.environ.get('RIFF_EXTRA_CONFIG','').split()
    label=os.environ.get('RIFF_LINE_LABEL','run')
    out=ROOT/'build/evidence/hud-line'/label;out.mkdir(parents=True,exist_ok=True)
    results=[]
    for track in tracks:
        r=run_track(size,track,seconds,extra,out);results.append(r)
        n,c=r['frames'],r['curve_frames']
        print('HUD LINE %-9s %-17s frames=%d curve=%d (%.0f%%)'%(size,track,n,c,percent(c,n)),flush=True)
        for name in NAMES:
            print('   %-11s centre line under it: %5.1f%% of frames (curves %5.1f%%) | either edge: %5.1f%% (curves %5.1f%%)'%(
                name,percent(r['centre'][name],n),percent(r['curve_centre'][name],c),percent(r['edge'][name],n),percent(r['curve_edge'][name],c)),flush=True)
    (out/(size+'.json')).write_text(json.dumps(results,indent=1))
    total=sum(r['frames'] for r in results);curves=sum(r['curve_frames'] for r in results)
    print('HUD LINE TOTAL %s: %d sampled frames, %d in curves'%(size,total,curves))
    for name in NAMES:
        print('   %-11s centre %5.1f%% (curves %5.1f%%) | edge %5.1f%% (curves %5.1f%%)'%(name,
            percent(sum(r['centre'][name] for r in results),total),percent(sum(r['curve_centre'][name] for r in results),curves),
            percent(sum(r['edge'][name] for r in results),total),percent(sum(r['curve_edge'][name] for r in results),curves)))


if __name__=='__main__':main()
