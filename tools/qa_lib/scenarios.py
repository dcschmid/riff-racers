"""Assertions over startup-only fixtures, observed through the existing race state."""
from .common import write_json


def run(journey, case, track):
    assert track == 'iron_chorus', 'Scenario fixtures currently support Iron Chorus'
    checks, out = journey.checks, journey.out
    journey.wait(lambda s: s['screen'] == 'RACE')
    if case == 'pitstop':
        journey.tap('T')
    seen = set()

    def complete(race):
        q = race.get('scenario')
        if not q:
            return False
        assert q['name'] == case and race['racers'] == len(race['drivers']) == 12
        assert race['difficulty'] == 'headliner' and race['laps'] == 7
        for row in q['history']:
            label = row['event']
            if label not in seen:
                seen.add(label)
                current = race['drivers'][q['actor']-1]
                active = (label == 'PIT_SERVICING' and current['vehicle']['pit_state'] == label or
                          label == 'OVERTAKE:1' and q['history'][-1]['event'] == label or
                          label in ('pitstop_complete', 'pass_complete') and q['status'] == 'PASSED')
                if active:
                    journey.shot('scenario-' + label.replace(':', '-'))
        write_json(out / 'scenario.json', q)
        write_json(out / 'scenario-race.json', race)
        if q['status'] == 'FAILED':
            raise AssertionError(q['reason'])
        return q['status'] == 'PASSED'

    race = journey.wait(complete, name='race', timeout=240)
    journey.shot('scenario-complete')
    checks.append({'name': case + ' real runtime completion', 'status': 'PASSED', 'file': 'scenario.json',
                   'fixture': 'Initial pose and request only; no trait/physics changes, all later movement is runtime-owned',
                   'observed': race['scenario']})
