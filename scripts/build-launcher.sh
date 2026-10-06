#!/bin/sh
set -eu
exec python3 "$(dirname "$0")/../tools/launcher_build.py" "$@"
