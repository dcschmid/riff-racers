#!/usr/bin/env python3
"""Print every inotify event of one directory (name, kind) until killed: evidence of HOW the game writes a file (temporary file and rename, or in place).

    python3 tools/release/watch_dir.py <dir> [<seconds>]      # prints "<seconds since start> <EVENT,EVENT> <name>"
"""
import ctypes
import ctypes.util
import os
import struct
import sys
import time

MASK = {0x2: 'MODIFY', 0x8: 'CLOSE_WRITE', 0x100: 'CREATE', 0x200: 'DELETE', 0x40: 'MOVED_FROM', 0x80: 'MOVED_TO', 0x20: 'OPEN', 0x4: 'ATTRIB'}
libc = ctypes.CDLL(ctypes.util.find_library('c'), use_errno=True)
fd = libc.inotify_init1(0)
watch = libc.inotify_add_watch(fd, os.fsencode(sys.argv[1]), sum(MASK))
if fd < 0 or watch < 0: raise SystemExit('inotify failed: errno %d' % ctypes.get_errno())
start, limit = time.time(), float(sys.argv[2]) if len(sys.argv) > 2 else 1e9
while time.time() - start < limit:
    data = os.read(fd, 4096)
    offset = 0
    while offset < len(data):
        _, mask, _, length = struct.unpack_from('iIII', data, offset)
        name = data[offset + 16:offset + 16 + length].split(b'\0')[0].decode(errors='replace')
        print('%.3f %s %s' % (time.time() - start, ','.join(n for bit, n in MASK.items() if mask & bit), name), flush=True)
        offset += 16 + length
