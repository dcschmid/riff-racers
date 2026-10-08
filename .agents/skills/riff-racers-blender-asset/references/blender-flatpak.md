# Blender Flatpak Notes

Riff Racers currently uses the Flathub Blender package:

`org.blender.Blender`

Use Flatpak-aware commands when launching Blender from the shell.

## Version check

```bash
flatpak run org.blender.Blender --version
```

## Open Blender

```bash
flatpak run org.blender.Blender
```

## Background validation

From the project root:

```bash
flatpak run org.blender.Blender   assets/blender/metal/wall-of-sound.blend   --background   --python .agents/skills/riff-racers-blender-asset/scripts/validate_scene.py
```

## Background asset report

```bash
flatpak run org.blender.Blender   assets/blender/metal/wall-of-sound.blend   --background   --python .agents/skills/riff-racers-blender-asset/scripts/quick_asset_report.py
```

## Background GLB export

Use an absolute host path for the output to avoid ambiguity:

```bash
flatpak run org.blender.Blender   assets/blender/metal/wall-of-sound.blend   --background   --python .agents/skills/riff-racers-blender-asset/scripts/export_glb.py   -- "$PWD/assets/processed/metal/wall-of-sound.glb"
```

## Filesystem

The current Flathub Blender manifest grants broad host filesystem access, but Flatpak still has reserved sandbox paths such as parts of `/usr`, `/app`, and `/run`.

Keep all project files under the normal project directory in the user's home folder.

Do not make the asset pipeline depend on host Python packages located in system paths.

## Python dependencies

Prefer:
1. Blender's bundled Python modules
2. self-contained Blender extensions/add-ons
3. vendored pure-Python dependencies when licensing permits

Do not assume that `pip install` into Blender's own Flatpak installation directory will work. The Flatpak application image contains read-only locations.

For Riff Racers, the bundled validation/export scripts intentionally use only Blender's built-in Python API.

## MCP networking

The Flathub manifest currently includes network sharing, so local network communication is generally available to the sandbox.

However, if an MCP/add-on cannot bind or connect using the hostname `localhost`, try using the literal loopback address:

`127.0.0.1`

before changing sandbox permissions.

Do not grant broader Flatpak permissions unless a concrete failure shows they are required.

The MCP is MCP for Blender (add-on `blender_mcp.py` on `localhost:9876`, server `uvx mcp-for-blender@2.1.9` started by the client); the add-on must be
enabled in Blender and listen on loopback only (`ss -ltnp | grep 9876`). The server also accepts `BLENDER_HOST=127.0.0.1`. Nothing else may listen on
9876 (the retired Blender Lab extension used the same port and is deleted; do not reinstall it). A connection error is not a Flatpak networking problem. The sandbox's `/tmp` is private:
files exchanged with the MCP (`look` image paths, renders, exports) belong under `build/scratch/`, and the server's own capture files need `TMPDIR` set to a
host folder in the client config (otherwise `look` fails on `/tmp/blender_look_*.png`). See `docs/blender-mcp.md` before changing anything.

## Diagnose permissions

```bash
flatpak info --show-permissions org.blender.Blender
```

## Interactive shell in the Blender sandbox

Useful for debugging only:

```bash
flatpak run --command=sh org.blender.Blender
```

Do not install random packages into the sandbox as part of the normal asset workflow.

## Rule for agents

If the host does not provide a normal `blender` executable but the Flatpak is installed, use:

```text
flatpak run org.blender.Blender
```

All Blender automation in Riff Racers must support that launch method.
