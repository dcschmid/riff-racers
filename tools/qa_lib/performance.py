"""Compare the preserved baseline with the bridge using the existing render benchmark."""
import json
import sys
from .common import ROOT, Blocked, isolated_command, run_logged


def run(report):
    baseline = ROOT / 'build/qa/baseline/runtime'
    if not (baseline / 'provenance.json').exists():
        raise Blocked('No preserved pre-change build in build/qa/baseline/runtime; see docs/qa-workflow.md')
    engines = [('before', baseline / 'dmengine', baseline / 'game.projectc'),
               ('bridge', ROOT / 'build/bridge/engine/x86_64-linux/dmengine', ROOT / 'build/bridge/game.projectc')]
    rows = {}
    for label, engine, project in engines:
        command = [sys.executable, 'tools/qa_lib/performance_runtime.py', str(engine), str(project), str(report.out), label]
        result = run_logged(isolated_command(command), report.out / (label + '-client.log'), timeout=120)
        assert result.returncode == 0, label + ' benchmark failed'
        rows[label] = json.loads((report.out / (label + '.json')).read_text())
        report.check(label + ' startup/early-race benchmark', **rows[label])
    report.data['performance'] = {'before': rows['before'], 'bridge': rows['bridge'],
        'p95_delta_ms': rows['bridge']['p95_ms'] - rows['before']['p95_ms'],
        'limitations': 'Debug OpenGL under Xvfb; includes startup/countdown after a 3s warmup. Unverified graphics hardware and host load prevent a GPU performance claim.'}
