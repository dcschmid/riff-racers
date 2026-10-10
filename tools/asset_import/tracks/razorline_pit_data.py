"""Derived pit lane data of Razorline Riot (Round 4): see pit_data.py (shared builder) and razorline_pit.py (this track's lane)."""
from pit_data import (CORRIDOR, tidy as _tidy, headings, offset, arclength, at_s, nearest_node, barrier_distance, barrier_point, wall_runs as _wall_runs,
                      lane_contains, openings, crossings, gate_spans, gantry_s, build as _build)
from tracks import razorline_pit as spec


def build(ctx):
    """The `pitlane` feature (track.json) and the checkpoint `gate_spans`."""
    return _build(ctx, spec)
