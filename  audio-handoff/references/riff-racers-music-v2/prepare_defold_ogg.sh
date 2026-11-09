#!/usr/bin/env bash
# Convert a manually edited, verified seamless WAV loop to Defold-friendly Ogg Vorbis.
# Usage: bash prepare_defold_ogg.sh path/to/approved_loop.wav path/to/game/assets/audio/music/iron_chorus.ogg
set -euo pipefail
[[ $# -eq 2 ]] || { echo "Usage: $0 approved_loop.wav dest.ogg" >&2; exit 2; }
command -v ffmpeg >/dev/null || { echo 'ffmpeg not found' >&2; exit 1; }
[[ -f "$1" ]] || { echo "Input missing: $1" >&2; exit 1; }
[[ "${2##*.}" == ogg ]] || { echo 'Output must end in .ogg' >&2; exit 2; }
[[ ! -e "$2" ]] || { echo "Refusing to overwrite: $2" >&2; exit 2; }
mkdir -p "$(dirname "$2")"
ffmpeg -hide_banner -loglevel warning -n -i "$1" -vn -c:a libvorbis -q:a 5 -ar 48000 -ac 2 "$2"
echo "Created: $2. Listen across loop seam IN DEFOLD; format conversion cannot fix musical boundaries."
