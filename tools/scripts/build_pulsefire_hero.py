"""Rebuild Pulsefire GT-1 (kart + wheel) to the Golden Sample standard.

Run inside Blender after tools/blender is on sys.path:
    blender --background --python tools/scripts/build_pulsefire_hero.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "blender"))

import bpy

import pulsefire
import refine_roster


def main():
    refine_roster.main(['karts/pulsefire-gt-1','karts/pulsefire-wheel'])
    print("PULSEFIRE_HERO_BUILD complete", flush=True)


main()
