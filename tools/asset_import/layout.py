#!/usr/bin/env python3
"""Lap layout CLI. Every registry track is authored in tools/asset_import/tracks/<id>.py (Iron Chorus included).

  python3 tools/asset_import/layout.py [--track <id>] [--write] [--plot out.svg]

Without --track the default track (iron_chorus) is used. See tracklayout.py for the spec contract.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tracklayout

if __name__ == '__main__':
    argv = sys.argv[1:]
    if '--track' not in argv:
        argv += ['--track', 'iron_chorus']
    sys.exit(tracklayout.main(argv))
