#!/usr/bin/env python3
"""Run one Lua file from the repository root on LuaJIT (the engine's own Lua) through the `lupa` package: the fast tuning loop.

`pip install --user lupa` provides LuaJIT 2.1. Same ARGS convention as run_lua.py. Development tool, not part of ./tools/validate:
the validation suite keeps running on the plain Lua runner, and the native probes remain the authority for Bullet and rendering.
"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
from lupa import luajit21 as lupa
rt = lupa.LuaRuntime(unpack_returned_tuples=True)
rt.execute('package.path = "./?.lua;" .. package.path')
args = sys.argv[2:]
if args:
    rt.execute('ARGS = {' + ','.join('"' + a.replace('\\', '\\\\').replace('"', '\\"') + '"' for a in args) + '}')
sys.stdout.flush()
try:
    rt.execute(Path(sys.argv[1]).read_text())
except lupa.LuaError as e:
    print('LUA FAIL:', e); sys.exit(1)
sys.stdout.flush()
