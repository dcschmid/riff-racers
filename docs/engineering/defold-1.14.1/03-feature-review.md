# Feature-Review 1.14.1 (Phase D) — Bewertung gegen Riff Racers

Grundlage: echte 1.14.1-Release-Notes + diff gegen bob.jar 1.14.0 + echter Projektbaum.
Kategorien: AUTOMATISCH WIRKSAM / INTEGRIERT+GETESTET / NUR TEST / NICHT ÜBERNOMMEN / BLOCKIERT.

| Feature (1.14.1) | Entscheidung | Begründung |
|---|---|---|
| Lighting-API `sample_light`/Spot, `diffuse_lambert(…, view_matrix)` | AUTOMATISCH (Pflichtanpassung) + kein Feature-Einsatz | Build-Blocker, 2 Zeilen Signatur-Fix. Neue Spot-/API-Pfade werden nicht genutzt; `native_lights=0` im Projekt, native Lichter nur Debug-Pfad. |
| Transform-/Model-Optimierungen (PR 13428/13487/13391) | AUTOMATISCH WIRKSAM (messbar) | Engine-intern, keine Projektänderung; Wirkung in `06-performance-report.md` (Median/P99-Vergleich Level 1). |
| Default-Particleformat optimiert (13409) | AUTOMATISCH | `fx.material`/`fx_smoke.material` sind eigene Materialien → Teilwirkung nur für Default-Assets; Messung läuft; keine Änderung nötig. |
| Sound-Gain/Pan pro Play-ID (13423) | NICHT ÜBERNOMMEN (API nur geprüft) | Architektur nutzt Session-Verstärker; keine Änderung ohne Audio-Freigabe. Instanz-Unabhängigkeit existiert bereits über Play-IDs. |
| Native Lua DAP Debugger (13321/13331/13332) | NICHT AKTIVIERT | Debug-Builds laufen im Projekt ohne Debugger; Debugger-Port wäre neue Angriffsfläche/Abweichung — Standard aus. |
| Resource-Loading-Profiler (13523, Bob-Key `profile`) | NUR DOKUMENTIERT (D7) | Aktivierung wäre ein neuer Build-Schalter; ohne Messbedarf nicht gesetzt; `--config=profile=1` als dokumentierter Debug-Override verfügbar. |
| MP4-Aufzeichnung (13501) | NICHT ÜBERNOMMEN | Linux: Video ohne Spielaudio; kein Ersatz für Riff Rewind; kein dokumentierter Bedarf in dieser Migration. |
| Draco/Meshopt/KTX2 glTF-Import (13302/13263) | NICHT ÜBERNOMMEN | Pipeline-Ausgang sind unkomprimierte GLBs mit Surface/Color-Contract; Import ist Build-Seite — kein Laufzeit-RAM-Vorteil; Referenztreue zuerst, keine Asset-Rebuilds. |
| Vector-Fonts (editor+runtime `font-vector.*`) | NICHT MIGRIERT | HUD läuft auf SDF `font-df.material` (in 1.14.1 aktualisiert, nutzbar ohne Projektänderung). Keine globale Font-Migration ohne positiven Test — Test wäre separates Fenster, siehe 09-open-issues. |
| GLES2/WebGL1 default-excluded | AUTOMATISCH WIRKSAM, keine Wirkung | Projekt-Shader sind GLSL140/GLES3+ (Linux Vulkan/GL); kein GLES2-Ziel gebaut. |
| GUI-Vertexbuffer 1×/World (13470), sprite-quad-Gen (13429), deferred GUI-Layout (13491), UTF-8-GUI-Fix (13516) | AUTOMATISCH WIRKSAM | Engine-intern; GUI-Regression in F3-Tests. |
| Input `on_input` source-Feld, Gamepad-GUID-Fixes (Android/iOS), Home-Indicator, resize-after-orientation | NICHT RELEVANT | Mobile Ziele werden nicht gebaut; Desktop-Input-Pipeline unverändert. |
| Live-Update-ZIP-Streamfixes, HTML5-Startfixes, Windows-Audio-Switch, TLS/CA-Refresh | AUTOMATISCH / NICHT GENUTZT | Kein Live-Update/Web-Ziel im Linux-Release; CA-PEM ist ausgetauscht (lokal, ohne Netzabhängigkeit des Spiels). |
| `gamecontrollerdb.txt` aktualisiert | AUTOMATISCH WIRKSAM | Projekt nutzt `/builtins/input/gamecontrollerdb.txt` → neue DB greift ohne Edit; Controller-Regression in F1/F3. |
| Editor-only (Scene-View-Gizmo, VRAM-Optimierungen, player window memory) | AUTOMATISCH / IRRELEVANT | Editor-Workflow, nicht Laufzeit; DAP gehört in Editor-Kategorie. |

Grundsatz erfüllt: keine Spekulationsintegration; jede Änderung außerhalb des
Signatur-Fixes wäre zusätzlich freigabepflichtig und ist hier nur bewertet.
