"""Sprint 5 S5-33: the evaluation of the Riff Rewind event probe lines (tools/validation/rewind_events_report.py)."""
import gzip
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'validation'))
import rewind_events_report as rr  # noqa: E402

TAG = 'warm_up iron_chorus 951 11 - slotai'


def emit(kind, focus, other, t, **extra):
    d = dict(kind=kind, focus=focus, other=other, t=t, moment=t, accepted='true', human='true', other_human='false', closed='false', x=10, z=20, speed=25, grounded='true',
             drifting='false', progress=5, position=1, laps=0, finished='false', ox=12, oz=20, oprogress=4, oposition=2, dist=2, nclips=0, phase='racing')
    d.update(extra)
    return 'RW EMIT %s ' % TAG + ' '.join(f'{k}={v}' for k, v in d.items())


def bus(kind, t, driver, other=0, v=0, a=0, ramp='-', info='-'):
    return f'RW BUS {TAG} kind={kind} t={t} driver={driver} other={other} v={v} a={a} ramp={ramp} info={info} phase=racing'


def clip(kind='shortcut', driver=1, t=10.0, lap=1, frames=100, ok=True, **extra):
    d = dict(kind=kind, driver=driver, other=0, time=t, lap=lap, score=80, start=t - 3, stop=t + 4, frames=frames, tfirst=t - 3, tlast=t + 4, nearest_dt=0.01, fx=10, fz=20,
             sorted='true' if ok else 'false', provisional='false')
    d.update(extra)
    return f'RW CLIP {TAG} ' + ' '.join(f'{k}={v}' for k, v in d.items())


def race(lines, drivers=12, laps=3, pool=None, end=None):
    head = f'RW RACE {TAG} laps={laps} drivers={drivers} finished={drivers} elapsed=100 phase=finished slot1=ai'
    pool = pool or f'RW POOL {TAG} clips=1 seconds=7.0 bytes=1000 max_per_kind=1 limit_clips=6 limit_seconds=36 limit_budget=16777216 limit_per_kind=2'
    end = end or f'RW END {TAG} closed=true ring=0 count=0 late_emit_accepted=false clips_after=1'
    return [head] + lines + [pool, end, f'RW DIGEST {TAG} abcd1234']


def load(lines):
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as f:
        f.write('\n'.join(lines) + '\n')
    try:
        races, conflicts = rr.parse([f.name])
    finally:
        os.unlink(f.name)
    return list(races.values())[0], conflicts


class RewindEventsReport(unittest.TestCase):
    def test_sourced_events_are_clean(self):
        lines = race([emit('shortcut', 1, 0, 10.0), bus('special_route_complete', 10.0, 1), emit('collision', 1, 2, 11.0), bus('significant_collision', 11.0, 1, 2, v=9),
                      emit('jump', 1, 0, 12.0), bus('jump_landing', 12.0, 1, info='perfect'), emit('pit', 1, 0, 13.0), bus('pit_release', 13.0, 1),
                      emit('airtime', 1, 0, 14.0, moment=13.0), bus('land', 14.0, 1, v=3, a=2.0, ramp='r1'), clip()])
        r, _ = load(lines)
        self.assertEqual(rr.problems(r), [])

    def test_an_event_without_its_source_is_found(self):
        r, _ = load(race([emit('shortcut', 1, 0, 10.0)]))
        self.assertTrue(any('no special_route_complete' in p for p in rr.problems(r)))
        r, _ = load(race([emit('collision', 1, 2, 11.0), bus('significant_collision', 11.0, 1, 3, v=9)]))
        self.assertTrue(any('no significant_collision' in p for p in rr.problems(r)), 'wrong other kart')
        r, _ = load(race([emit('collision', 1, 2, 11.0), bus('significant_collision', 11.0, 1, 2, v=5)]))
        self.assertTrue(any('no significant_collision' in p for p in rr.problems(r)), 'a light contact')
        r, _ = load(race([emit('jump', 1, 0, 12.0), bus('jump_landing', 12.0, 1, info='good')]))
        self.assertTrue(any('perfect' in p for p in rr.problems(r)))
        r, _ = load(race([emit('airtime', 1, 0, 14.0, moment=14.0), bus('land', 14.0, 1, v=3, a=2.0, ramp='r1')]))
        self.assertTrue(any('middle of the air time' in p for p in rr.problems(r)))

    def test_late_events_use_an_earlier_source(self):
        r, _ = load(race([emit('damage_loss', 1, 0, 40.0), bus('tyre_damage', 12.0, 1, info='true')]))
        self.assertEqual(rr.problems(r), [])
        r, _ = load(race([emit('damage_loss', 1, 0, 40.0)]))
        self.assertTrue(any('earlier tyre_damage' in p for p in rr.problems(r)))

    def test_clip_and_pool_and_cleanup_problems(self):
        r, _ = load(race([clip(lap=9)]))
        self.assertTrue(any('lap 9' in p for p in rr.problems(r)))
        r, _ = load(race([clip(frames=1)]))
        self.assertTrue(any('frames 1' in p for p in rr.problems(r)))
        r, _ = load(race([clip(driver=14)]))
        self.assertTrue(any('outside the field' in p for p in rr.problems(r)))
        r, _ = load(race([clip(ok=False)]))
        self.assertTrue(any('sorted false' in p for p in rr.problems(r)))
        r, _ = load(race([clip()], pool=f'RW POOL {TAG} clips=7 seconds=40 bytes=1 max_per_kind=3 limit_clips=6 limit_seconds=36 limit_budget=16777216 limit_per_kind=2'))
        self.assertTrue(any('pool limits' in p for p in rr.problems(r)))
        r, _ = load(race([clip()], end=f'RW END {TAG} closed=false ring=3 count=3 late_emit_accepted=true clips_after=1'))
        self.assertTrue(any('not clean' in p for p in rr.problems(r)))
        r, _ = load(race([emit('shortcut', 1, 0, 10.0, closed='true'), bus('special_route_complete', 10.0, 1)]))
        self.assertTrue(any('closed' in p for p in rr.problems(r)))

    def test_matrix_runs_and_gz_is_read(self):
        lines = race([emit('shortcut', 1, 0, 10.0), bus('special_route_complete', 10.0, 1), clip()])
        with tempfile.NamedTemporaryFile(suffix='.txt.gz', delete=False) as f:
            pass
        try:
            with gzip.open(f.name, 'wt') as g:
                g.write('\n'.join(lines) + '\n')
            races, _ = rr.parse([f.name])
        finally:
            os.unlink(f.name)
        text = '\n'.join(rr.tables(races))
        self.assertIn('| shortcut |', text)
        self.assertIn('keine', text.split('### Widersprüche')[1])


if __name__ == '__main__':
    unittest.main()
