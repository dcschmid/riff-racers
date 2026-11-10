"""Compare demand with configured capacity and recommend values.

Status vocabulary (never a green light without evidence):
  OK       demand below the warning threshold
  WARN     demand >= WARN_AT of the configured capacity (default 80 %)
  FAIL     demand above the configured capacity
  UNKNOWN  no demand model for this limit (stated, not guessed)
  INFO     informational (budget limits that the code throttles by design, global limits without a demand model)
"""
import math

WARN_AT = 0.80
# Headroom classes: dynamic = measurable pools with spawn-time fluctuation (25 %), static = counted exactly from the resources and only
# growing with content (10 %, at least 2 slots), budget = the game throttles itself against the limit (no recommendation, pin it).
POLICY = {'dynamic': (0.25, 8), 'static': (0.10, 2)}


def round_up(value):
    """Round to a step that grows with the magnitude (4 / 16 / 64): 306 * 1.25 = 382.5 -> 384."""
    step = 4 if value < 64 else 16 if value < 512 else 64
    return int(math.ceil(value / step) * step)


def suggest(required, policy):
    if policy not in POLICY or required is None:
        return None
    reserve, minimum = POLICY[policy]
    return round_up(max(required * (1 + reserve), required + minimum))


def status(required, configured, certainty):
    """A bound proves safety only on its safe side: an upper bound below the limit is OK, above it UNKNOWN (the real need was not measured);
    a lower bound above the limit is a real FAIL, below it proves nothing."""
    if required is None or configured is None:
        return 'UNKNOWN'
    if certainty == 'upper-bound' and required > configured:
        return 'UNKNOWN'
    if certainty == 'lower-bound' and required <= configured:
        return 'UNKNOWN'
    if required > configured:
        return 'FAIL'
    if certainty == 'budget':
        return 'INFO'
    return 'WARN' if required >= WARN_AT * configured else 'OK'


def rows_for_world(world, label, limits, demand_by_scenario, certainty='modelled'):
    """One row per (limit, scenario): the worst scenario is flagged by the caller via `worst`."""
    rows = []
    for key, row in limits.table.items():
        if row['scope'] != 'world':
            continue
        configured, source = limits.configured(key)
        for scenario, counts in demand_by_scenario.items():
            required = counts.get(row['demand'], 0)
            if required == 0 and row['demand'] not in ('instances',):
                continue
            rows.append({'world': world, 'label': label, 'scenario': scenario, 'key': key, 'unit': row['unit'], 'required': required,
                         'configured': configured, 'source': source, 'policy': row['policy'], 'certainty': certainty,
                         'percent': round(100.0 * required / configured, 1) if configured else None,
                         'status': status(required, configured, certainty), 'suggested': suggest(required, row['policy'])})
    return rows


def worst_by_key(rows):
    """Per (world, key) the scenario row with the highest demand: this is what the build gate judges."""
    best = {}
    for r in rows:
        k = (r['world'], r['key'])
        if k not in best or r['required'] > best[k]['required']:
            best[k] = r
    return list(best.values())


def verdict(rows):
    order = {'FAIL': 3, 'WARN': 2, 'UNKNOWN': 1, 'INFO': 0, 'OK': 0}
    return max((r['status'] for r in rows), key=lambda s: order[s], default='OK')


def recommendation(rows, limits):
    """Per key: the value that covers the worst world, never lower than the configured value. {key: (suggested, why)}"""
    out = {}
    for r in worst_by_key(rows):
        if r['suggested'] is None or r['configured'] is None:
            continue
        need = r['suggested'] if r['status'] in ('FAIL', 'WARN') else None
        if need and need > r['configured'] and (r['key'] not in out or need > out[r['key']][0]):
            out[r['key']] = (need, '%s needs %d %s on %s (%s), %.0f %% of %d' % (r['key'], r['required'], r['unit'], r['label'], r['scenario'], r['percent'], r['configured']))
    return out
