# Native championship evidence

These screenshots and result rows come from the running Defold 1.14.0 project and isolated profiles. No production screen contains seeded example standings.

- [Career overview](career-overview.png), [world records and earned trophy](career-records.png), [difficulty filter](career-legendary-filter.png).
- [Main menu and Continue](main-menu.png), [one-screen setup](championship-setup.png), [4:3 setup](championship-setup-4x3.png), [Ultrawide setup](championship-setup-ultrawide.png), [controller setup](championship-setup-controller.png).
- [Real final standings](standings.png), [AI champion ceremony](ceremony-ai.png), [4:3](career-4x3.png), [Ultrawide](career-ultrawide.png).

`native-player-win.json` contains the five real race classifications for Imani's 83-point championship, a restart after race two, and the completed career/trophy reload check. `native-ai-win.json` contains Mika's five real race classifications: Valen and Mika tied on 74 points and one win; Valen's second place won countback. `saved-ai.txt` also verifies that completed AI-winning series after another restart. The raw phase logs are `native-player-detail.txt` and `native-ai-detail.txt`.

The existing Autoplay driver supplies normal controls to the real race/Bullet runtime. Collection time is accelerated by four; the complete three Warm-Up laps remain intact on all five tracks. Other difficulties were launched natively at 3/5/7/9/11 laps with twelve participants; their rule/progression cases are also exercised by unit tests. `native-formats.log` records the exact native formats and the 302528-byte capacity result.

The serialization-capacity fixture alone is synthetic, never saved, and never displayed as gameplay. It exercises ten worlds and fifty track record sets under Defold's 524288-byte save limit. It is separate from the real race proofs above.

The UI uses actual keyboard/mouse input and a temporary Linux uinput Xbox device through Defold's real controller driver. `ui-race-contexts.txt` verifies Kira/Legendary start, independent Quick Race and unchanged resumed Kira/Legendary across all four UI journeys. The selected driver and all five difficulties share one screen; the default Start requires one further confirm, and Tab/bumpers jump between sections. `ui-unit.txt` and `latest-syntax.txt` additionally cover the final setup revision after the long full validator was started. A physical controller-family certification is not claimed. `semgrep.json` is a 151-rule Python scan of five files with no findings. `semgrep-expanded.json` covers 18 changed/new Python files; its one existing local CLI engine-selection finding is reviewed in `semgrep-review.txt` (argv list, no shell). No Lua security coverage is claimed.

See [the delivery report](../../world-championship-delivery.md) for the complete file inventory, definitions and known limits, and [the architecture](../../world-championships.md) for reproducible commands. The full authoritative validator passed with Exit 0; see `validate.txt` and `validate-result.json`. `completion.json` records verified coverage and source hashes; `SHA256SUMS` checks every other file in this folder.
