"""DefTest in a separate Defold collection/archive; never alter normal bootstrap."""
import os
import re
from .common import ROOT, fetch, free_port, isolated_command, run_logged


def run(report, pattern=''):
    import defold_build
    fetch(ROOT / 'tools/qa_lib/deftest.json')
    output = ROOT / 'build/qa/unit'
    defold_build.build(cache_path(), data_output=output / 'data', binary_output=output / 'engine',
                       settings_paths=[ROOT / 'tools/qa_lib/unit.settings'], log=report.out / 'build.log')
    # Verify what Bob actually fetched, not just our download.
    import hashlib, json
    pin = json.loads((ROOT / 'tools/qa_lib/deftest.json').read_text())
    assert any(hashlib.sha256(p.read_bytes()).hexdigest() == pin['sha256']
               for p in (ROOT / '.internal/lib').glob('*.zip')), 'Bob dependency checksum differs'
    command = [output / 'engine/x86_64-linux/dmengine', '--graphics-adapter=opengl',
               '--config=engine.webserver_port=' + str(free_port()), '--config=profiler.remotery_port=' + str(free_port()),
               '--config=qa.pattern=' + pattern, output / 'data/game.projectc']
    result = run_logged(isolated_command(command), report.out / 'unit.log', timeout=180)
    text = (report.out / 'unit.log').read_text()
    match = re.search(r'(\d+) tests?\s+(\d+) passed', text)
    assert result.returncode == 0, 'DefTest failed; see unit.log'
    assert match and int(match[1]) > 0 and int(match[1]) == int(match[2]), 'DefTest ran zero tests or had incomplete tests'
    report.check('DefTest', tests=int(match[1]), passed=int(match[2]), pattern=pattern, log='unit.log')


def cache_path():
    from pathlib import Path
    return Path(os.environ.get('DEFOLD_CACHE', ROOT / '.cache/defold')).resolve()
