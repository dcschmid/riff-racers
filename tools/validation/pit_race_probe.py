#!/usr/bin/env python3
"""A whole race of twelve karts in the ENGINE, to the flag, with the AI's own pit stops (Sprint 6 P09): ./tools/defold pit-race [--track <id>] [--difficulty warm_up|opening_act|headliner|encore|legendary_set]

The real shell route (track select, difficulty, loading, countdown), autoplay (every kart is driven by the shared AI), a pinned heavy-rain draw with a fixed seed so that stops happen (the strategy asks
for one only when tyres, damage or the road call for it; a dry draw can pass without any: see pit_shots_probe.py). The probe reads the engine's own log and states the facts it can count:
the race reached the flag, how many stops were served (`service=tyres`) and merged (`released`), which bays were used, recoveries, wall/kart contacts the engine logged, script errors.
The log is kept (build/evidence/pit-race/<track>-<difficulty>.log). Nothing in the game is changed; this is a measurement, never a rule.
"""
import os,re,shutil,sys,time
from pathlib import Path
import menu_probe
from menu_probe import Run,ROOT
from pit_shots_probe import to_race,clean,PINNED_DRAW

OUT=ROOT/'build/evidence/pit-race'
def main():
    engine,size=sys.argv[1],sys.argv[2]
    track=os.environ.get('RIFF_TRACK') or 'iron_chorus'
    difficulty=os.environ.get('RIFF_RACE_DIFFICULTY') or 'opening_act'
    limit=int(os.environ.get('RIFF_RACE_LIMIT') or 2400)                       # wall seconds to the flag
    OUT.mkdir(parents=True,exist_ok=True)
    pinned=tuple('--config='+c for c in os.environ.get('RIFF_PIT_SHOTS_CONFIG',PINNED_DRAW).split() if c)
    run=Run('pit-race','pit-race-%d'%os.getpid(),('--config=racing.menu_window='+size,'--config=racing.boot_mode=track_select','--config=racing.autoplay=1','--config=racing.difficulty='+difficulty,*pinned))
    menu_probe.run=run
    started=time.monotonic()
    try:
        to_race(run)
        run.wait('SHELL_RACE_PHASE racing',180)
        raced=time.monotonic()
        finished=True
        try:run.wait('SHELL_STATE RACE_FINISH',limit)
        except RuntimeError as error:
            finished=False;print('PIT RACE no flag:',str(error)[:300],flush=True)
        text=run.log.read_text()
        served=text.count('service=tyres');merged=text.count('RIFF_PIT state=RACING released')
        bays=sorted({int(m) for m in re.findall(r'state=PIT_STOPPED s=[\d.]+ bay=(\d+)',text)})
        entries=text.count('RIFF_PIT state=PIT_ENTRY')
        recoveries=len(re.findall(r'FOUNDATION_RECOVERY|RECOVERY',text))
        errors=text.count('ERROR:SCRIPT:')+text.count('ERROR:RESOURCE:')
        walls=len(re.findall(r'wall_contact|WALL_CONTACT',text))
        kept=OUT/('%s-%s.log'%(track,difficulty));shutil.copy(run.log,kept)
        summary='%s %s flag=%s entries=%d served=%d merged=%d bays=%s recoveries=%d wall_events=%d errors=%d race_wall_s=%.0f log=%s'%(track,difficulty,finished,entries,served,merged,bays,recoveries,walls,errors,time.monotonic()-raced,kept)
        print('PIT RACE',summary,flush=True)
        assert finished and errors==0,'the race did not reach the flag cleanly: '+summary
    finally:
        run.close();clean(run)
if __name__=='__main__':main()
