# Riff Racers · Reference-to-3D v2.0.0

**Ein eigener, auf Vorlagen-Treue optimierter Skill für Claude Code und Codex.** Builds no geometry by itself: agents model **directly through your existing Blender MCP** with Blender 5.2.4 LTS (5.3.0 qualified), evidence gates, and staged Defold 1.14.1 handoff. Especially designed to prevent generic, poorly matched driver faces and incorrect blueprints.

## Selected, not blindly copied

Three open-source sources inform the methodology, with clear license credit and no vendored third-party code:

- [RobLe3/cc-blender-skill](https://github.com/RobLe3/cc-blender-skill) (MIT): reference-lock, orthographic registration, multi-view repair.
- [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (MIT): sculpting, hard-surface, rigging, geometry nodes, materials, optimizing and QA.
- [majidmanzarpour/blender-game-skills](https://github.com/majidmanzarpour/blender-game-skills) (MIT): measured gates, silhouette/width profiles, evidence and GLB clean-reimport tests.

None is required to install our standalone skill. If other skills are already installed, the agent may read/use relevant ones. **No third-party Blender MCP servers will be installed or activated by this package.** The existing Blender MCP stays in Private and never Working.

> **Single source (2026-11-11):** `.agents/skills/riff-racers-reference-to-3d/` is the only real copy. `.claude/skills/riff-racers-reference-to-3d` is a **symlink** to it (like `riff-racers-blender-asset`), so Claude Code and Codex always read the same files. Do not re-run `install.sh --agent claude`/`--agent all`: it would replace the symlink by a second copy that drifts. Use `--agent codex` or restore the symlink afterwards (`ln -s ../../.agents/skills/riff-racers-reference-to-3d .claude/skills/riff-racers-reference-to-3d`).

## Install or upgrade on Fedora

```bash
cd ~/Downloads
unzip riff-racers-reference-to-3d-v2.0.0.zip
cd riff-racers-reference-to-3d

# first install; supply the *real* absolute path to the game repo
bash install.sh --project /ABSOLUTE/PATH/TO/riff-racers --dry-run
bash install.sh --project /ABSOLUTE/PATH/TO/riff-racers

# if v1.0.0 or previous version is already installed:
bash install.sh --project /ABSOLUTE/PATH/TO/riff-racers --force
```

Creates both:

```
<project>/.claude/skills/riff-racers-reference-to-3d/SKILL.md
<project>/.agents/skills/riff-racers-reference-to-3d/SKILL.md
```

Install for only one agent with `--agent claude` or `--agent codex`. Does not write root `CLAUDE.md` / `AGENTS.md`; if you want automatic adoption, add the one-line pointer below to both files manually:

> For any Riff Racers reference-to-Blender asset task, load the project skill `riff-racers-reference-to-3d` and follow its independent face-fidelity, view QA, LOD, and Defold gates.

If Claude/Codex don't discover the new skill, restart the agent from the repository root.

## Invoke

**Claude Code**

```text
/riff-racers-reference-to-3d Reconstruct Imani Reed from the approved Hero/blueprints.
Start with the isolated neutral face, matching front/profile/threequarter evidence.
Do not rig, export or integrate until the independent facial gate passes.
```

**Codex**

```text
$riff-racers-reference-to-3d Rebuild Imani Reed's face through the existing Blender MCP.
Compare actual Blender renders with locked Hero Art and blueprint crops.
Document three visual corrections per pass. No Defold integration yet.
```

For a kart: `Reconstruct Imani Reed's kart from validated front/side/back/top/hero sheets; compare wheelbase, wheels, seat and silhouette, then fit the driver.`

For a track: `Reconstruct Iron Chorus from the approved concept but preserve the tested track topology, pitlane, shortcuts, jumps and collision path. No Defold replacement until gameplay QA.`

## Quick inspection of the Imani overview crop plan

From the supplied 2048×527 design overview (`design-overview(1).png`), you can extract ten **approximate** individual crops:

```bash
# Optional dependency for image utilities (no venv dependency for the skill itself)
python3 -m venv .venv
. .venv/bin/activate
python -m pip install Pillow

python scripts/crop_blueprints.py \
  --sheet '/PATH/TO/design-overview(1).png' \
  --layout examples/imani-sheet-layout.json \
  --out ./demo-imani-crops
```

The output includes `crop-provenance.json` with original image hash, dimensions and rectangles. **Manually inspect angle/orientation.** The combined overview contains relatively small face panels; for actual facial fidelity, supply the original high-resolution Hero image whenever possible.

## Compare real Blender renders, not imagined scores

```bash
python scripts/compose_review.py \
  --reference ./ref/face_front.png \
  --render ./review/face_front_render.png \
  --output ./review/face_front_compare.png

# Only for explicitly authored black/white masks of aligned views!
python scripts/measure_masks.py \
  --reference-mask ./review/masks/ref.png \
  --render-mask ./review/masks/render.png \
  --output ./review/mask-report.json

# Only for manually annotated landmark pairs from registered views!
python scripts/compare_landmarks.py \
  --annotations ./review/landmarks.json \
  --output ./review/landmark-report.json

# QA template is deliberately NOT_READY (example scores unfilled):
python scripts/validate_review.py \
  --manifest examples/quality-manifest-template.json
```

The validator exits nonzero for `NOT_READY`. With AI-only preliminary assessment it returns `PRELIMINARY_VISUAL` even when numerical gates are met. Human approval is needed for `VISUAL_READY`.

## Verify package tests

```bash
python -m unittest discover -s tests -v
bash -n install.sh
```

Pillow is needed for crop, masks and comparison-sheet scripts, not for ordinary skill loading or the gate validator. Tests include generated dummy images and installation behavior; **they do not prove 90/100 facial fidelity or an actual Blender MCP/Defold build**.

## Files

- `SKILL.md`: agent entry point + execution gates
- `references/FACES.md`, `references/FACE_FAILURE_RESCUE.md`: detailed head, eye, nose, lip, curl and helmet fidelity
- `references/REFERENCE_CAPTURE.md`: view crops, orientation and perspective locks
- `references/PREMIUM_LOWPOLY.md`, `references/OPTIMIZATION.md`: rendering style, LOD, frame time and instancing
- `references/KARTS.md`, `references/WORLDS.md`, `references/DEFOLD.md`, `references/REVIEW.md`: other assets, gameplay and acceptance
- `references/UPSTREAM_SELECTION.md`: external skill selection and integration boundary
- `scripts/crop_blueprints.py`, `compose_review.py`, `measure_masks.py`, `compare_landmarks.py`, `validate_review.py`: reference-only/QA utilities; **no modeling scripts**
- `examples/`: Imani crop layout, neutral landmark example (illustrative, not real Imani points), v2 quality manifest, ready-to-use agent prompts
- `tests/`: self-contained checks

## Changelog v2 versus v1

- Stronger optional upstream skill selection (no whole ecosystems blindly installed).
- Full reference crop/provenance utility with example layout for user-provided Imani design overview.
- Independent silhouette mask IoU / ten-band diagnostics and landmark difference reports.
- Face failure rescue loop and premium-low-poly style reference.
- Review schema v2: camera registration, angle confirmation, per-view rationales, AI-preliminary vs human final, evidence for technical stages.
- Safer non-destructive `--force` upgrade and strict skill identity checks.

**Status:** Scripts and installer can be tested locally. Blender modeling and actual Defold integration require running the skill on your Framework 16 and reviewing resulting reference comparisons.
