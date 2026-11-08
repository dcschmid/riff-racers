"""Drive the real shell using key receipts and live application state."""
import hashlib
import shutil
from .common import poll, write_json


class Journey:
    def __init__(self, game, out, log, checks):
        self.game, self.out, self.log, self.checks = game, out, log, checks

    def state(self, name='app'):
        return self.game.state('riff_racers.' + name).value

    def wait(self, predicate, name='app', timeout=90):
        def ready():
            text = self.log.read_text()
            if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text or 'AUTOMATION_ERROR' in text:
                raise RuntimeError('Runtime error; see engine.log')
            try:
                value = self.state(name)
            except self.game_error:
                return None
            return value if predicate(value) else None
        try:
            return poll(ready, timeout, 'Expected ' + name + ' state was not reached')
        except TimeoutError:
            write_json(self.out / ('timeout-' + name + '.json'), self.state(name))
            raise

    def tap(self, key):
        receipt = self.game.key(key, wait='released', timeout=10)
        self.checks.append({'name': 'Input ' + key, 'status': 'PASSED', 'receipt': dict(receipt)})
        return receipt

    def shot(self, label):
        receipt = self.game.screenshot(wait=True, timeout=20, after_frames=3)
        assert (receipt.width, receipt.height) == self.size, 'Capture dimensions differ from the requested window'
        data = receipt.read_bytes()
        assert data.startswith(b'\x89PNG\r\n\x1a\n'), 'Not a PNG'
        assert hashlib.sha256(data).hexdigest() == receipt.sha256, 'Screenshot checksum differs'
        dest = self.out / (label + '.png')
        shutil.copyfile(receipt.path, dest)
        write_json(self.out / (label + '.json'), dict(receipt.raw))
        self.checks.append({'name': 'Screenshot ' + label, 'status': 'PASSED', 'file': dest.name,
                            'sha256': receipt.sha256, 'width': receipt.width, 'height': receipt.height})

    def menu(self, track):
        current = self.wait(lambda s: s['screen'] in ('INTRO', 'TITLE'))
        if current['screen'] == 'INTRO':
            self.tap('SPACE')
        self.wait(lambda s: s['screen'] == 'TITLE')
        self.tap('ENTER')
        self.wait(lambda s: s['screen'] == 'MAIN_MENU')
        self.shot('main-menu')
        self.tap('ENTER')
        current = self.wait(lambda s: s['screen'] == 'TRACK_SELECT' and s['scene_ready'])
        if current['track_stage'] == 'world':
            self.tap('ENTER')
            self.wait(lambda s: s['screen'] == 'TRACK_SELECT' and s['track_stage'] == 'track')
        if self.state()['track'] != track:
            raise RuntimeError('Selected track differs; use --case race for matrix tests')
        self.shot('track-select')
        self.tap('ENTER')
        current = self.wait(lambda s: s['screen'] == 'DIFFICULTY')
        while current['difficulty'] != 'warm_up':
            previous = current['difficulty']
            self.tap('LEFT')
            current = self.wait(lambda s: s['difficulty'] != previous)
        self.shot('warm-up')
        self.tap('ENTER')
        self.wait(lambda s: s['screen'] in ('RACE_INTRO', 'RACE'))
        self.shot('race-start')
        self.checks.append({'name': 'Solo driver and kart selection', 'status': 'SKIPPED',
                            'reason': current['solo_selection']})
        self.checks.append({'name': 'Main menu to Iron Chorus via real input', 'status': 'PASSED'})
