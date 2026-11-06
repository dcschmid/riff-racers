# Native selection and career presentation evidence

All screenshots are from the running Defold 1.14.0 project. They are not browser mockups.

- [Driver selection](driver-selection.png), [selected Kira](driver-kira.png), [4:3](selection-4x3.png), [Ultrawide](selection-ultrawide.png), [controller](selection-controller.png).
- [Earned career](career-overview.png), [records](career-records.png), [difficulty filter](career-filter.png), [fresh profile](career-empty.png), [4:3 career](career-4x3.png), [Ultrawide career](career-ultrawide.png).

The 83-point career and Warm-Up trophy come from the prior complete real five-race Imani run, reloaded from its isolated saved profile. The fresh profile shows its own genuine incomplete championship and has no completed career points. No screen is seeded with demo statistics.

`race-contexts.txt` proves the UI launched Kira/Legendary, switched to independent Quick Race, and resumed the same locked Kira/Legendary set across four input/layout journeys. Existing complete race journals and player/AI champion evidence remain in the sibling [evidence](../evidence/) directory.

The driver art is rendered from the canonical registered models through live Blender MCP. Registered placeholder mappings are preserved. The festival background is original locally generated MOSS UI illustration; it does not replace playable geometry. Source/output provenance is in `assets/processed/ui/career-art.json` and `metal-career-banner.json`.

The full validator completed successfully; final syntax, current UI tests, real input and saved profile checks cover the final visual revision. Semgrep covers Python only. The final isolated gameplay smoke and input smoke passed. `completion.json` records scope and source hashes; `SHA256SUMS` checks every other file in this directory.

See [the report](../../career-presentation-redesign.md) for scope, assets and verification.
