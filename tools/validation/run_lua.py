#!/usr/bin/env python3
"""Run one Lua file from the repository root with the shared Lua runner (liblua or lua exe)."""
import os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/validation'))
from lua import run
os.chdir(ROOT)
source=Path(sys.argv[1]).read_text()
if len(sys.argv)>2: source='ARGS='+repr(sys.argv[2:]).replace("'",'"').replace('[','{').replace(']','}')+'\n'+source
sys.exit(run(source))
