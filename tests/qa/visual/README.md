# Visual smoke evidence

`tools/qa smoke` captures the actual framebuffer through Automation Bridge, checks
PNG signature, requested dimensions and the atomic receipt's SHA-256, and copies
the image plus frame/scene metadata into that run's report directory.

These are **visual smoke captures**, not approved pixel regression baselines.
Review the menu, selection, race start and HUD images after every rendering change.
Use `--size 1280x720` and `--size 1920x1080` for layout checks. The runner changes
the window through the existing `racing.menu_window` hook; changing the engine's
design width/height would change the GUI reference coordinates and invalidate
the layout check.

Pixel comparisons remain SKIPPED until approved, platform-specific references,
masks for animated/weather regions and measured rendering tolerances exist.
Shader warm-up, animations, weather seed, GPU/backend and resolution must be part
of the baseline metadata. A changed checksum alone is not a visual failure.
Driver/kart likeness remains an independent multi-view review with the project's
90/100 target, never inferred from a matching framebuffer.
