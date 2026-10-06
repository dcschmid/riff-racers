"""Read-only master analysis and a local listening worksheet (never musical approval)."""
import html, json, re, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf


def inspect(root, config):
    destination = root / 'build/music-review'
    destination.mkdir(parents=True, exist_ok=True)
    report = {}
    cards = []
    for key, master in config['masters'].items():
        path = root / master['source']
        samples, rate = sf.read(path, dtype='float32', always_2d=True)
        output = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(path),
            '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True, check=True).stderr
        summary = output.rsplit('Summary:', 1)[-1]
        def number(pattern):
            match = re.search(pattern, summary)
            return float(match.group(1)) if match else None
        seconds = []
        for offset in range(0, len(samples), rate):
            x = samples[offset:offset+rate]
            seconds.append(round(float(20*np.log10(max(1e-9, np.sqrt(np.mean(x*x))))), 2))
        item = dict(seconds=len(samples)/rate, sample_rate=rate, channels=samples.shape[1],
            integrated_lufs=number(r'I:\s+([-\d.]+)'), lra_lu=number(r'LRA:\s+([-\d.]+)'),
            true_peak_db=number(r'Peak:\s+([-\d.]+)'), rms_db_per_second=seconds,
            loudest_windows=sorted(range(max(0, len(seconds)-5)),
                key=lambda i: sum(seconds[i:i+5]), reverse=True)[:8],
            status='Numerical inspection only. Arrangement and edit regions require listening review.')
        report[key] = item
        label = html.escape(master['title'])
        cards.append(f'<article><h2>{label}</h2><p>{html.escape(master["subgenre"])} · '
            f'{item["seconds"]:.2f}s · {item["integrated_lufs"]} LUFS · {item["true_peak_db"]} dBTP</p>'
            f'<audio controls preload="none" src="../../{html.escape(master["source"])}"></audio>'
            '<p class="time"></p><label>Intro; main riff; secondary; break; solo/none; high energy; outro; '
            'main/menu/results loop; final lap; preview (timestamps in seconds)<br>'
            f'<textarea data-id="{key}" rows="5"></textarea></label></article>')
    (destination/'analysis.json').write_text(json.dumps(report, indent=2)+'\n')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>Riff Racers music review</title>
<style>body{font:16px system-ui;background:#17191e;color:#eee;max-width:980px;margin:32px auto;padding:16px}
article{border-top:1px solid #555;padding:18px 0}audio,textarea{width:100%}textarea{background:#242830;color:#fff}
button{padding:12px}label{display:block}.time{font-variant-numeric:tabular-nums}</style>
<h1>Metal World 1 — master listening review</h1><p>Original masters, played without processing.
Waveform measurements cannot identify riffs, solos or phrase boundaries. Please annotate each composition.
No region is marked approved until heard. Listen through once, then select phrase boundaries and excerpts.</p>
<button id="export">Save timestamp notes</button>''' + ''.join(cards) + '''
<script>document.querySelectorAll('audio').forEach(a=>{a.ontimeupdate=()=>a.nextElementSibling.textContent=
'Position: '+a.currentTime.toFixed(2)+' s';a.onplay=()=>document.querySelectorAll('audio').forEach(b=>{if(a!==b)b.pause()})});
document.querySelectorAll('textarea').forEach(t=>{t.value=localStorage['riff-music-'+t.dataset.id]||'';
t.oninput=()=>localStorage['riff-music-'+t.dataset.id]=t.value});
document.querySelector('#export').onclick=()=>{let notes={};document.querySelectorAll('textarea').forEach(t=>notes[t.dataset.id]=t.value);
let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(notes,null,2)],{type:'application/json'}));
a.download='metal-music-review.json';a.click()};</script></html>'''
    (destination/'index.html').write_text(page)
    return report
