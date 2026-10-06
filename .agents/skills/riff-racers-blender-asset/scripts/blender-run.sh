#!/usr/bin/env bash
set -euo pipefail

# Riff Racers Blender launcher.
# Prefer a native Blender binary if explicitly selected, otherwise support Flatpak.
#
# Optional:
#   RIFF_BLENDER_MODE=flatpak ./blender-run.sh ...
#   RIFF_BLENDER_MODE=native  ./blender-run.sh ...

mode="${RIFF_BLENDER_MODE:-auto}"

# Flatpak's Blender wrapper starts in /app/blender, not the caller's directory.
# Resolve existing file arguments (the .blend and --python script) on the host.
flatpak_args=()
for arg in "$@"; do
  if [[ -f "$arg" ]]; then
    flatpak_args+=("$(realpath -- "$arg")")
  else
    flatpak_args+=("$arg")
  fi
done

if [[ "$mode" == "flatpak" ]]; then
  exec flatpak run org.blender.Blender "${flatpak_args[@]}"
fi

if [[ "$mode" == "native" ]]; then
  exec blender "$@"
fi

if command -v blender >/dev/null 2>&1; then
  exec blender "$@"
fi

if command -v flatpak >/dev/null 2>&1 && flatpak info org.blender.Blender >/dev/null 2>&1; then
  exec flatpak run org.blender.Blender "${flatpak_args[@]}"
fi

echo "Riff Racers: Blender not found." >&2
echo "Expected either a native 'blender' executable or Flatpak org.blender.Blender." >&2
exit 127
