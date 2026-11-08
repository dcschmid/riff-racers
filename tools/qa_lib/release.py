"""Build and boot the actual release engine; verify absent debug HTTP surface."""
import secrets
import subprocess
import sys
from .common import ROOT, isolated_command, run_logged


def run(report):
    import defold_build
    from .unit import cache_path
    output = ROOT / 'build/qa/release'
    defold_build.build(cache_path(), variant='release', data_output=output / 'data', binary_output=output / 'engine',
                       log=report.out / 'build.log')
    binary = output / 'engine/x86_64-linux/dmengine'
    assert b'automation-bridge/v2' not in binary.read_bytes(), 'Release engine contains bridge HTTP routes'
    report.check('Release engine excludes Automation Bridge', engine=str(binary))
    graph = (output / 'data/game.graph.json').read_text()
    for marker in ('deftest/', '/tests/qa/', 'automation_bridge/'):
        assert marker not in graph, 'Release resource graph includes QA dependency: ' + marker
    report.check('Release resources exclude DefTest, test collection and Bridge library')
    command = [sys.executable, 'tools/qa_lib/release_runtime.py', str(binary),
               str(output / 'data/game.projectc'), str(report.out), secrets.token_hex(24)]
    result = run_logged(isolated_command(command, 1600, 900), report.out / 'release-client.log', timeout=90)
    assert result.returncode == 0, 'Release runtime check failed; see release-client.log'
    report.check('Release engine starts in fullscreen; debug health unreachable', log='release.log')
