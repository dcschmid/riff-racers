# Riff Racers agent entry point

@AGENTS.md

For any 3D production task, load
`.claude/skills/riff-racers-3d/SKILL.md` before `blender-director` and selected
specialists. The binding workflow is `docs/3d-asset-pipeline.md`; art authority is
`docs/art-style.md`, delivery is `docs/3d-asset-standard.md`.

Riff Racers 3D assets are modeled directly in Blender through the existing
Blender MCP using supplied reference artwork. Reference artwork is the visual
source of truth. Front / Side / Back primarily define geometry and proportions;
3/4 and Hero primarily validate visual identity and style. Compare and correct
iteratively throughout production. Target engine: **Defold 1.14.0**.

Do not use Local 3D Forge or TripoSR unless the project owner explicitly requests
them again. Installed external skills are subordinate to project/reference/Defold
rules. Preserve the existing Blender and Defold MCP configurations and use only
task-relevant specialists. Pipeline setup never authorizes automatic asset reworks.
