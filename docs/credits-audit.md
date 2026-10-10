# Credits redesign and focused attribution audit — 2026-10-09

The player-facing Credits screen now has six sections, ten external entries and one reusable legal reader. This audit covers the registered shipped content, game font resources, project dependency configuration, pinned Defold notices and the desktop runtime lock. It is not a claim that every possible distribution has complete licensing approval.

1. **Overall redesign.** The existing concert showcase is darkened behind translucent navy panels. Shared angular surfaces, cyan focus, magenta/orange accents, italic headings, native category icons and the device footer match the redesigned menus. Body and legal text use readable Lato labels. Entry and section transitions use the shared clock; no animation timers or raster mockup assets were added.

2. **Final structure.** Development; Art & 3D; Music & Audio; Tools; Third-party & Licenses; Special Thanks. The right rail changes sections immediately. Legal content is a short list with item details and an exact-file reader.

3. **Old count.** The supplied current screen had 53 numbered pages. That page-book architecture and its runtime pagination have been removed.

4. **New count.** Six sections, derived from the editorial data; ten external entries; 27 distinct legal resources available to the reader. These resources are optional detail content, not extra numbered Credits pages. Shared CC0 files are referenced by several entries without duplicating their bodies.

5. **Asset Provenance.** Removed as a top-level section. Real external visual exceptions are merged into Third-party & Licenses. Developer provenance remains in ASSETS.md and the registry.

6. **Audio Provenance.** Removed as a top-level section. Real external SFX are merged into Third-party & Licenses. AUDIO_ASSETS.md and the original source checksums remain available for development.

7. **Daniel Schmid.** Clearly credited as Creator / Developer, with Game Design, Programming, Gameplay, UI / UX, Production and Technical Direction. No collaborators or departments were invented.

8. **Original Blender art.** Daniel Schmid is credited for Art & Visual Direction. The description says most visual assets were created specifically for Riff Racers using Blender. The original content has no per-asset external provenance pages; the real imported Car Kit exception is credited separately.

9. **Original soundtrack.** “Original soundtrack created by Daniel Schmid using AceMusic.” All seven original project-music registry entries now name Daniel Schmid and AceMusic as the creation tool. PROJECT-MUSIC.txt and the generated audio document were corrected using the user's authoritative ownership information. Historical master paths, audio files and checksums were preserved. No unsupported claim about authorship of all SFX was added.

10. **Major tools.** Defold — Game engine; Blender — 3D asset creation; AceMusic — Music production. No manually maintained version strings or development package inventory.

11. **External visuals.** One registered external model pack: Car Kit by Kenney, CC0-1.0, used for the imported kart/fallback assets. No separate registered external texture pack. No internal Blender assets were reclassified as external.

12. **External audio.** Nine registered source records, presented as seven groups:

    | Entry | Verified creator | Registered license |
    | --- | --- | --- |
    | Racing car engine sound loops | domasx2 | CC0-1.0 |
    | Mechanical Sounds: clank1, rattle1, mechanical1 | BMacZero (Brian MacIntosh) | CC0-1.0 |
    | Impact Sounds | Kenney | CC0-1.0 |
    | UI Audio | Kenney | CC0-1.0 |
    | Karting.flac | qubodup | CC0-1.0 |
    | AF Crowd Cheer Clapping LOOP.wav | mglennsound | CC0-1.0 |
    | industrial steam pipes hiss hum.flac | kyles | CC0-1.0 |

    Creator, source URL and license values come from the existing registry. Kenney package notices remain included alongside the existing CC0 notice. No external soundtrack music was found in the registered game music.

13. **Fonts.** Two shipped font files, one family: Lato-BlackItalic.ttf and Lato-Bold.ttf, by Lukasz Dziedzic (tyPoland), OFL-1.1. The existing full OFL and copyright text is retained. Display headings use the italic face; body/legal text uses the label face. Required legal punctuation was added to the label font's character set, without altering either font binary.

14. **Icons, extensions and runtime libraries.** No imported icon pack: icons use native shared GUI primitives. No game.project external dependency URLs, ext.manifest native extension or separately vendored Lua module was found. The Defold engine is the distributed dependency. Its pinned notices cover mbedTLS, Basis Universal, Lua/LuaJIT, LuaCJson, LuaSocket, XHR2, xxtea, cgltf, LZ4, Tremolo, Vector Math and OpenAL; debug notices for Remotery and vpx/vp8 are retained in the aggregate engine entry. Exact notices for miniz and zip were added. The BSD notice for the offline SampleRateConverter is retained with the generated filter-coefficient provenance, without presenting it as a game extension or creation-tool credit.

    The desktop lock contains seven Linux packages: libopenal1, libopenal-data, libsndio7.0, libbsd0, libmd0, libglu1-mesa and libopengl0. Their source distributions cover OpenAL Soft, sndio, libbsd, libmd, GLU and libglvnd. The Windows lock contains LunarG Vulkan Runtime 1.4.357.0. Platform package notices remain distribution files rather than seven additional Credits categories. The optional launcher has its separate LICENSE and THIRD-PARTY.md.

15. **Legal files found and retained.** Eight pre-existing game legal text files: assets/licenses/{kenney-car-kit.txt,lato-ofl-1.1.txt,RIFF-LOGO.txt}; assets/audio/licenses/{CC0-1.0.txt,PROJECT-MUSIC.txt,kenney-impact.txt,kenney-ui.txt}; tools/release/Defold-LICENSE.txt. The existing Lato file contains the full OFL; the CC0 file is the project's existing notice with source links, not a newly generated full legal code. The logo remains user-supplied project artwork with its existing narrow permission, outside the third-party list.

    Added 21 exact Defold/legal texts under assets/licenses/defold/: NOTICE.txt; NOTICE-{mbedtls,basisuniversal,remotery,lua,luacjson,luajit,luasocket,xhr2,xxtea,cgltf,lz4,vpx-vp8,tremolo,vecmath,openal,miniz,zip,samplerateconverter}.txt; Apache-2.0.txt; LGPL-2.0.txt. sources.json records actual source URLs and SHA-256 values. Source-header extractions also record the complete source hash and exact line ranges. Repeated identical miniz license blocks are included once; distinct copyright blocks are preserved verbatim.

    Full GNU GPL-2.0, GPL-3.0 and LGPL-2.1 texts are bundled under assets/licenses/runtime/ for the locked Linux notices and distributed sources, with their own source/hash manifest. That gives 32 game legal text files, including original project permissions and platform files. No real legal file was removed. There is no root project LICENSE or pre-existing standalone ATTRIBUTION/NOTICE file; the registry, ASSETS.md, AUDIO_ASSETS.md and launcher/THIRD-PARTY.md provide the existing attribution records. Generated THIRD_PARTY_NOTICES.txt now indexes the real external content and bundle-relative legal paths.

16. **Attribution and inclusion requirements.** Lato's real copyright and OFL travel with the font. Engine license/notice inclusion follows the pinned [Defold guidance](https://github.com/defold/defold/blob/1.13.2/COMPLYING_WITH_LICENSES.md). MIT/BSD copyright and permission notices and the relevant full Apache/GNU texts are preserved. The registered CC0 asset/SFX creators remain acknowledged; they are not falsely described as attribution obligations under a different license. Blender and AceMusic are production acknowledgements, with no invented runtime license requirement.

17. **Missing or uncertain legal metadata.** No empty creator/license/source field was found among the registered external content used by this view. Release-specific OpenAL LGPL source/relink obligations, particularly the engine bundled for Windows, still require review against the actual final binary/distribution. The existing Linux installer includes locked corresponding source archives and permits replacement of shared libraries; this task checked the seven package hashes/copyright files, not a complete production release. No inference about AceMusic subscription terms was substituted for the user's authoritative original-music declaration. Unregistered content and future platform/dependency changes must be audited when introduced.

18. **GUI files.** shell.gui and its atlas were reused unchanged. Dynamic Credits views changed in game/ui/credits/{screen,layout,model,measure}.lua; content.lua and icons.lua were added; wrap.lua was reused. Obsolete atoms.lua, page.lua, paginate.lua and rail.lua were removed. hud_label.font only gains characters needed by actual notices. showcase/pose.lua applies the existing calm setup stage pose to Credits. No unused GUI nodes or new atlas entries were left behind.

19. **Scripts.** Small additions in game/app/input_router.lua, game/ui/common/navigation.lua and game/main/controls.input_binding scope bumper/wheel handling to Credits. tools/asset_import/{credits_parse,credits_audit,shell_assets}.py generate and validate the data/index; obsolete credits_md.py was removed. tools/audio_pipeline/content.py derives original-music ownership/tool wording from metadata. tools/release/runtime.py copies notices and the index without changing bytes. Native probes changed in tools/validation/{credits_probe,menu_probe,menu_gamepad_probe,shell_shots_probe}.py; tests/credits_ui.lua and tests/test_credits_parse.py now verify the new contracts. Architecture and this audit document the changes. Concurrent track/render/review changes elsewhere in the working tree are outside this task.

20. **Content files.** New game/content/credits.json owns editorial sections and grouping, referencing registry pack IDs. Generated game/content/credits.lua and THIRD_PARTY_NOTICES.txt come from that data and real files. assets/licenses/registry.json only corrects original-music creator/tool metadata; original source checksums remain unchanged. PROJECT-MUSIC.txt and generated AUDIO_ASSETS.md carry the same original soundtrack facts. Legal bodies remain in real legal files, not copied into Lua.

21. **Shared UI reused.** common/view; setup/flow, skin, tokens and surface; setup scene/pose; common device footer, navigation, audio and preferences; shared icon primitives; existing main-menu ambience. Rendering/accessibility settings continue through the existing renderer and preference system.

22. **License viewer.** sys.load_resource reads the selected bundled file on demand. Real font metrics and UTF-8-safe wrapping preserve its text while changing visual line breaks. Twelve visible reader nodes are reused. The footer remains fixed, with a scrollbar and line position. Only the active file's wrapped text/metric cache is kept by the view. Left/right selects notices, PageUp/PageDown moves twelve lines and Up/Down or wheel scrolls. Back returns license → item → list → section → actual parent menu.

23. **Controller result.** PASS with the real Linux engine driver and temporary Xbox-compatible uinput device: A/B, bumpers, D-pad and left stick; list selection, legal scrolling and hierarchical Back. Shared race, Pause, Controls, Settings, Garage and disconnect handling also passed the gamepad journey. Physical controller hardware, Windows and browser gamepads remain manual platform checks.

24. **Keyboard and mouse result.** PASS in the native engine: arrows and all four WASD keys, section boundaries, all ten entries, all 27 legal resources, line/page/end clamps, mouse category clicks and wheel scrolling, repeated open/close and Credits entered from Settings returning to Settings. Test acknowledgements match the specific key so unrelated wheel/release events cannot coalesce consecutive Page Down tests. Pure input tests also verify aliases. Hover does not take controller focus.

25. **Accessibility result.** PASS with actual Settings high contrast, reduced flashing and reduced brightness controls. Credits further darkens the reading background and freezes its decorative GUI ambience/equalizer when flashing is reduced; the shared stage/renderer receives the global preferences. There is no separate menu UI/text-size setting in the current project: HUD scale is an in-race HUD preference. Credits follows the same native FIT canvas scaling as the existing menus. No claim of a new global text-size option or formal WCAG certification.

26. **Resolutions.** PASS and visually reviewed: 1280×720, 1920×1080, 2560×1440, 1920×1200, 2560×1080 and 960×540. Reading columns remain bounded on ultrawide; footer/panels fit at 16:10 and the lower resolution. Native overflow checks report zero. Fixed-size launches were exercised; live resize was not separately tested.

27. **Performance.** Peak 191 view nodes plus one root (192 total), including the external list. Only the active view is instantiated; no 50+ invisible pages, license-body startup nodes, new render targets, particles, textures or expensive blur. Scroll updates reuse twelve text nodes. Entry/section animation is clock-derived, with no duplicate timers. Xvfb uses CPU rasterization, so these checks are not a GPU/FPS benchmark.

28. **Validation and release gate.** Defold native build PASS; ./tools/defold smoke PASS; input-smoke PASS; native keyboard/mouse resolution journeys PASS; menu-gamepad-smoke PASS; 52 Credits Lua assertions and the shared shell/UI Lua regressions PASS; 124 Python tests PASS; focused coverage/hash/glyph/bundling/generated-content audit PASS; Semgrep Python/secrets scan PASS with zero findings. Byte-copy verification covers every game legal text and the generated release index. The final repository-wide ./tools/validate remains BLOCKED by separate in-progress Razorline Riot content: catwalk_cut has airborne legs on a non-drop route and the landmark source changed, requiring an asset rebuild. Earlier checks also caught stale generated track content while that work was changing. No unrelated track files were repaired or regenerated by this task. Credits checks do not prove that the entire concurrent working tree is release-ready.

29. **Remaining review and cleanup.** Resolve the separate track validation failures before a release. Review OpenAL source/relink distribution requirements for each final target; exercise physical controllers and Windows/HTML5 release binaries; measure GPU performance on target hardware if needed. Temporary Credits screenshots, isolated QA saves, downloaded audit packages, staged legal copies and test bundles were removed after review. Real license files, source assets and concurrent work were preserved. No fake contributors, legal placeholders, discarded page GUI, unused atlas assets or release debug prints remain. Git status was inspected; intentional Credits changes remain uncommitted alongside the user's other work.
