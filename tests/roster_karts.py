"""The footprint of the twelve roster karts as they stand on the road: body and the four wheels at their hubs, taken from game/content/racers.json (not from file names)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'validation'))
import asset_export_qa  # noqa: E402


def _box(path):
    record, _ = asset_export_qa.inspect(path, ROOT)
    return [[float(v) for v in record[key].split()] for key in ('bbox_min', 'bbox_max')]


def footprints():
    """{kart id: (width across, length along) in metres}"""
    karts = json.loads((ROOT / 'game/content/racers.json').read_text())['karts']
    out = {}
    for kid, kart in karts.items():
        body = ROOT / kart['model']
        low, high = _box(body)
        for hub, factory in zip(kart['wheels'], kart['wheel_factories'], strict=True):
            wheel = factory.rsplit('wheel_', 1)[1]
            a, b = _box(body.with_name(body.stem + '-wheel-' + wheel + '.glb'))
            low = [min(v, w + h) for v, w, h in zip(low, a, hub)]
            high = [max(v, w + h) for v, w, h in zip(high, b, hub)]
        out[kid] = (high[0] - low[0], high[2] - low[2])
    return out
