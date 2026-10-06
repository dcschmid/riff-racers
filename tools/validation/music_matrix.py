#!/usr/bin/env python3
"""Sequential native soundtrack captures; human audition remains a separate gate."""
import argparse
import html
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import shutil
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import defold_build


def write_review(output,records):
    rows=[]
    for record in records:
        relative=record['capture']
        metrics=record['metrics']
        clock='Music events use wall time; lap durations use simulation time.' if metrics.get('timestamp_clock')=='wall' else 'Earlier capture: event times use simulation time and can differ from recording time at low frame rates.'
        rows.append('<article><h2>'+html.escape(record['track']+' / '+record['pace'])+
                    '</h2><p>'+str(metrics['laps'])+' laps, '+str(round(metrics['seconds'],1))+
                    ' s. Peak '+str(round(metrics['peak_db'],1))+' dBFS; RSS '+
                    str(round(metrics['max_rss_kib']/1024))+' MiB.</p><audio controls preload="none" src="'+
                     html.escape(relative)+'.wav"></audio><p>'+clock+'</p><details><summary>Cue and gameplay timestamps</summary><pre>'+
                    html.escape('\n'.join(record['events']))+'</pre></details><p><a href="'+
                    html.escape(relative)+'.png">Race image</a> · <a href="'+
                    html.escape(relative)+'-results.png">Finish image</a></p></article>')
    (output/'music-races.html').write_text('<!doctype html><meta charset="utf-8"><title>Riff Racers music races</title>'+
        '<style>body{background:#15151c;color:#eee;font:17px system-ui;max-width:960px;margin:2em auto;padding:1em}'
        'article{padding:1em;border:1px solid #555;margin:1em 0}audio{width:100%}a{color:#9ef}pre{white-space:pre-wrap}</style>'+
        '<h1>Native Metal World soundtrack captures</h1><p>Real Bullet checkpoint races with music, engine, drift, boost, '
        'Solo Routes, Amplify, Final Lap and results. Bots drive; numerical passes do not approve musical edits or the mix. '
        'Review every normal race and compare the expert and extended novice races.</p>'+''.join(rows))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tracks',default='iron_chorus,razorline_riot,cathedral_of_ash,machine_reign,frostfire_run')
    parser.add_argument('--paces',default='normal,expert,novice')
    parser.add_argument('--novice-laps',type=int,default=6)
    parser.add_argument('--resume',action='store_true',help='reuse existing successful captures from this code build')
    parser.add_argument('--cases',help='bounded capture selection, e.g. iron_chorus:normal,frostfire_run:novice')
    args=parser.parse_args()
    os.chdir(ROOT)
    subprocess.run(['./tools/defold','build'],check=True)
    output=ROOT/'build/audio-evidence';output.mkdir(parents=True,exist_ok=True)
    snapshot=Path(tempfile.mkdtemp(prefix='music-runtime-',dir=output))
    for name in ('game.projectc','game.arci','game.arcd','game.dmanifest'):
        shutil.copy2(ROOT/'build/default'/name,snapshot/name)
    shutil.copy2(defold_build.engine('debug'),snapshot/'dmengine')
    engine=str(snapshot/'dmengine')
    archive_sha=hashlib.sha256((snapshot/'game.arcd').read_bytes()).hexdigest()
    print('MUSIC MATRIX SNAPSHOT',snapshot.relative_to(ROOT),archive_sha,flush=True)
    path=output/'music-matrix.json'
    records=json.loads(path.read_text()) if path.exists() else []
    cases=[tuple(case.split(':',1)) for case in args.cases.split(',')] if args.cases else [(track,pace) for pace in args.paces.split(',') for track in args.tracks.split(',')]
    for track,pace in cases:
            laps=args.novice_laps if pace=='novice' else 3
            name='music-'+pace+('-'+str(laps)+'laps' if laps!=3 else '')+'-music2'
            folder=output if track=='iron_chorus' else output/track
            capture=(folder/name).relative_to(output).as_posix()
            log=folder/(name+'.log');metrics_path=folder/(name+'.json')
            complete=metrics_path.exists() and log.exists() and 'MUSIC_PROBE_PASS' in log.read_text() and json.loads(metrics_path.read_text()).get('archive_sha256')==archive_sha
            if not (args.resume and complete):
                print('MUSIC MATRIX START',track,pace,laps,'laps',flush=True)
                env={**os.environ,'RIFF_TRACK':track,'RIFF_MUSIC_PACE':pace,'RIFF_MUSIC_LAPS':str(laps),'DEFOLD_PROBE_TIMEOUT':'900',
                     'RIFF_PROJECT_FILE':str(snapshot/'game.projectc')}
                subprocess.run(['xvfb-run','-a','-s','-screen 0 1280x720x24','python3','tools/validation/audio_probe.py',
                                engine,'music','2','headliner'],env=env,check=True)
            events=[line.split('DEBUG:SCRIPT: ',1)[-1] for line in log.read_text().splitlines()
                    if any(marker in line for marker in ('MUSIC_','LAP_PROBE_PASS','LAP_PROBE_LAP'))]
            records=[r for r in records if (r['track'],r['pace'])!=(track,pace)]
            records.append(dict(track=track,pace=pace,capture=capture,metrics=json.loads(metrics_path.read_text()),events=events))
            (output/'music-matrix.json').write_text(json.dumps(records,indent=2)+'\n')
            write_review(output,records)
            print('MUSIC MATRIX PASS',track,pace,flush=True)
    print('MUSIC MATRIX COMPLETE',len(records),'native races; listening review pending',flush=True)


if __name__=='__main__':
    main()
