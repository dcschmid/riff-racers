"""Rebuild Mika Blaze to the Golden Sample standard as an isolated candidate.

Run inside Blender after tools/blender is on sys.path:
    blender --background --python tools/scripts/build_mika_hero.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "blender"))

import bpy

import golden_mika


def main():
    golden_mika.main()
    print("MIKA_HERO_BUILD complete", flush=True)


main()
