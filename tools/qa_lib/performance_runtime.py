"""Run the game's existing wall-clock benchmark and preserve raw diagnostics."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_lib.common import ROOT, free_port, stop, write_json


def main():
    engine, project, directory, label = sys.argv[1:]
    out = Path(directory)
    config = {'racing.boot_mode': 'race', 'racing.autoplay': '1', 'racing.menu_probe': '1',
        'racing.benchmark': '1', 'racing.benchmark_seconds': '25', 'racing.race_seed': '731',
        'racing.track': 'iron_chorus', 'racing.difficulty': 'warm_up', 'racing.weather': 'off',
        'racing.graphics_quality': 'LOW', 'racing.dynamic_resolution': 'OFF', 'racing.frame_limit': '0',
        'racing.vsync': '0', 'display.vsync': '0', 'display.swap_interval': '0', 'display.fullscreen': '0',
        'racing.display_sync': '0', 'racing.menu_window': '640x360',
        'racing.preferences': 'qa-performance-' + out.name + '-' + label,
        'profiler.remotery_port': str(free_port()), 'engine.webserver_port': str(free_port())}
    log = out / (label + '.log')
    with log.open('w') as output:
        process = subprocess.Popen([engine, '--graphics-adapter=opengl',
            *['--config=' + k + '=' + v for k, v in config.items()], project], cwd=ROOT,
            stdout=output, stderr=subprocess.STDOUT,
            env={**os.environ, 'DM_SERVICE_PORT': config['engine.webserver_port'], 'ALSOFT_DRIVERS': 'null', 'LP_NUM_THREADS': '2'})
    try:
        assert process.wait(timeout=90) == 0, 'Benchmark engine failed'
        text = log.read_text()
        assert 'SHELL_RACE_PHASE racing' in text, 'Benchmark never reached racing'
        assert 'ERROR:SCRIPT:' not in text, 'Runtime script error'
        match = re.search(r'RENDER_BENCHMARK (\{[^\n]+\})', text)
        assert match, 'No native benchmark result'
        row = json.loads(match[1])
        assert row['racers'] == 12 and row['frames'] > 10 and row['debug'] is True
        row['scope'] = 'startup and early race; existing benchmark warmup 3s'
        write_json(out / (label + '.json'), row)
    finally:
        stop(process)
        for path in re.findall(r'SHELL_SAVE_PATH ([^\r\n]+)', log.read_text()):
            saved = Path(path)
            if config['racing.preferences'] in saved.name:
                saved.unlink(missing_ok=True)
                Path(str(saved) + '.backup').unlink(missing_ok=True)


if __name__ == '__main__':
    main()
