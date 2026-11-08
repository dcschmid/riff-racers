"""One durable JSON/HTML report per invocation, including failed/blocked runs."""
import html
import json
import subprocess
import time
import uuid
from pathlib import Path
from .common import ROOT, write_json


class Report:
    def __init__(self, command):
        self.out = ROOT / 'build/qa/runs' / (time.strftime('%Y%m%d-%H%M%S') + '-' + command + '-' + uuid.uuid4().hex[:6])
        self.out.mkdir(parents=True)
        self.start = time.monotonic()
        self.data = {'command': command, 'status': 'RUNNING', 'checks': [],
                     'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                     'dirty': bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT)),
                     'defold': json.loads((ROOT / 'tools/defold-version.json').read_text())['version']}

    def check(self, name, status='PASSED', **details):
        self.data['checks'].append({'name': name, 'status': status, **details})

    def finish(self, status, error=None):
        self.data.update(status=status, elapsed_seconds=round(time.monotonic()-self.start, 3))
        if error:
            self.data['error'] = str(error)
        write_json(self.out / 'report.json', self.data)
        rows = ''.join('<tr><td>' + html.escape(c['name']) + '</td><td>' + c['status'] + '</td><td><pre>' +
                       html.escape(json.dumps({k: v for k, v in c.items() if k not in ('name', 'status')}, indent=2)) +
                       '</pre></td></tr>' for c in self.data['checks'])
        artifacts = ''.join(f'<li><a href="{html.escape(p.name)}">{html.escape(p.name)}</a></li>'
                            for p in sorted(self.out.iterdir()) if p.name != 'report.html')
        previews = ''.join('<figure><a href="' + html.escape(c['file']) + '"><img width="640" src="' +
                          html.escape(c['file']) + '" alt="' + html.escape(c['name']) + '"></a><figcaption>' +
                          html.escape(c['name']) + '</figcaption></figure>' for c in self.data['checks']
                          if c.get('file', '').endswith('.png'))
        (self.out / 'report.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<title>Riff Racers QA</title><h1>Riff Racers QA: ' + status + '</h1><p>' +
            html.escape(str(error or '')) + '</p><table><tr><th>Check</th><th>Status</th><th>Evidence</th></tr>' +
            rows + '</table><h2>Captures for manual review</h2>' + previews + '<h2>Artifacts</h2><ul>' + artifacts + '</ul></html>')
        latest = ROOT / 'build/qa/latest'
        if latest.is_symlink():
            latest.unlink()
        latest.symlink_to(self.out.relative_to(latest.parent), target_is_directory=True)
        print(f'{status}: {self.out / "report.html"}', flush=True)
