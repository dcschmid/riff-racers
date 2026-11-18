# Feature-Review 1.14.1 (Phase D) — Bewertung gegen Riff Racers

Stand: 2026-11-11. Grundlage: offizielle Ankündigung (<https://defold.com/2026/11/10/Defold-1-14-1/>), 1.14.1-API-Referenz
(`ref-doc.zip` des sha1), Handbücher, `bob.jar`-Diff und **eigene Tests** in einem isolierten Probe-Projekt
(`benchmarks/defold-1.14.1/probes/`, Ergebnisse unter `probes/results/`). Kategorien: AUTOMATISCH WIRKSAM · INTEGRIERT+GETESTET ·
NUR ALS TEST UMGESETZT · BEWUSST NICHT ÜBERNOMMEN · BLOCKIERT. Seit dem ersten Durchlauf wurden D4–D8 nicht mehr nur bewertet,
sondern tatsächlich ausgeführt. In dieser Migration wurde **kein** Feature in das Spiel integriert (Gameplay-Freeze).

| ID | Feature | Status | Kernbefund |
|---|---|---|---|
| D1 | schnellere Game-Object-Transforms / Model-Updates | AUTOMATISCH WIRKSAM | siehe D1; Messung in `06-performance-report.md` |
| D2 | Draco/Meshopt-glTF, KTX2, Material-Vorschau | NICHT ÜBERNOMMEN (nachgewiesen ohne Nutzen für diese Pipeline) | D2 |
| D3 | kompakteres Partikel-Vertexformat | AUTOMATISCH WIRKSAM (Wirkung auf eigene Materialien unbelegt) | D3 |
| D4 | Runtime-Vektor-Fonts | NUR ALS TEST UMGESETZT | schärfer, ASCII+Sonderzeichen identisch, kein Eingriff ohne Freigabe |
| D5 | Gain/Pan pro Play-ID | NUR ALS TEST UMGESETZT | Funktion belegt (A/B 1.14.0 vs 1.14.1); keine Gameplay-Audiologik |
| D6 | Nativer Lua-Debugger (DAP) | NUR ALS TEST UMGESETZT; standardmäßig aus | Breakpoints in Funktion, Koroutine, GUI-Script belegt |
| D7 | Ressourcen-Ladeprofil | NUR ALS TEST UMGESETZT (Engine-Override, `game.project` unverändert) | Zeilenformat belegt; Spielwerte in `06` |
| D8 | MP4-Aufnahme | NUR ALS TEST UMGESETZT; nur Debug-Engines | 1280×800 H.264 belegt; Release-Engine enthält den Code nicht |
| D9 | iOS/Android/HTML5/Windows | NICHT RELEVANT | keine dieser Plattformen wird gebaut |

## D1 — Game-Object-/Model-Optimierung

Laut Hersteller: Transform-/Animations-Updates in einem 100 000-Objekt-Szenario 1,17–3,25× schneller. Das Spiel hat pro Rennwelt rund
2000 Game Objects, davon 553 Bone-Game-Objects der zwölf Fahrer-Rigs (`create_go_bones` ist Default), die jeden Frame transformiert werden.
Wirksam ohne Projektänderung. Die Wirkung ist **nicht** aus der Ankündigung ableitbar, sondern aus dem A/B in `06-performance-report.md`
(Engine-Hauptthread-CPU und Frametime je Strecke). Nicht angefasst: `create_go_bones: false` (Strukturvorschlag, braucht Skin-Sichtprüfung,
siehe `08-limits-report.md`).

## D2 — glTF/PBR/KTX2 (Inventur statt Annahme)

`benchmarks/defold-1.14.1/inventory-assets.py` auf dem sauberen Kandidaten-Stand:

| Befund | Wert |
|---|---|
| GLB-Dateien | 1217, zusammen **508 MiB** (845 Meshes, 845 Materialien, 167 Skins, 378 Animationen) |
| eingebettete Bilder in GLBs | **0** — alle Modelle sind textur-los (Materialfarben/Vertexfarben) |
| glTF-Extensions | nur `KHR_materials_emissive_strength` (13 Dateien), `KHR_materials_specular` (46); keine Draco-/Meshopt-/BasisU-Extension |
| `.texture_profiles` | keine (Standardprofil) |
| Build-Ausgabe | `.meshsetc` **702 MiB** (666 Dateien), `.texturec` 170 MiB (12 Dateien: 6 Himmels-Cubemaps je 18 MiB, UI-Atlanten), `.arcd` 170 MiB, `.animationsetc` 24 MiB |

Bewertung: Die Ankündigung sagt ausdrücklich, dass komprimiertes glTF nur das **Einlesen/Importieren** betrifft und die Engine zur Laufzeit
**nicht** Draco/Meshopt dekomprimiert. Bob erzeugt aus den (dekomprimierten) Puffern dieselben `.meshsetc`; Laufzeit-RAM, Archivgröße und
Ladezeit ändern sich dadurch nicht. Einzig Quelldatei-Größe im Repository (508 MiB) und Importzeit könnten sinken. KTX2 betrifft **GLB-Texturen**
— es gibt keine. Die 170 MiB `.texturec` sind Cubemaps/Atlanten, deren Kompression über ein Texture Profile (`game.project` → freigabepflichtig,
Sichtprüfung nötig) liefe, nicht über glTF.
**Nicht getestet:** ein tatsächlich Meshopt-/Draco-komprimiertes Probe-GLB (kein Werkzeug installiert; ein Blender-Exportwechsel verstieße gegen
die Pipelineregeln und würde Referenztreue berühren). Die Schlussfolgerung stützt sich auf Herstellerangabe plus die Inventurzahlen.
**Entscheidung:** nicht übernommen, keine Asset-Neuerstellung.

## D3 — Partikeleffekte

Sechs `.particlefx`, alle mit eigenen Materialien (`fx.material` ×6, `fx_smoke.material` ×3; Wetter über `wx_*.material`). Die Ankündigung nennt die
94–95 % schnellere Vertex-Erzeugung ausdrücklich für die *getesteten Standardmaterialien* (kompakteres Vertexformat). Ob die Eigenmaterialien den
neuen Pfad nutzen, ist aus dem Material nicht ablesbar. Es wurde nichts verändert; die Wirkung wäre nur in den Effekt-reichen Szenarien
(Thunderforge `machine_reign`, Frostfire) als Frametime-/CPU-Unterschied im A/B sichtbar (`06`). Optik: Bildvergleich in `05`.

## D4 — Runtime-Vektor-Fonts (Probe: `probes/results/fonts_*.png`, `probe-results-fonts.json`)

Aufbau: dieselben zwei Fonts (Lato-Bold 22, Lato-BlackItalic 56, identische Zeichensätze inkl. `● ○ × — •`) einmal als SDF
(wie im Spiel), einmal als **Vector (Static)**; sieben HUD-nahe Textzeilen bei Skalierung 0,5–1,5; 1280×800, 1280×720 und OpenGL-Rettungspfad.

| Messgröße | SDF (Spiel) | Vector (static) |
|---|---:|---:|
| mittlerer Kantengradient, 1280×800 / 1280×720 | 77,05 / 76,69 | **99,96 / 99,90** (≈ +30 %, schärfer) |
| Layout/Zeilenlänge | Referenz | gleich (Sichtprüfung, 4×-Zoom `fonts_zoom_1280x800.png`) |
| Glyphen (`● ○ × — •`, Umlaute-Satz des Spiels) | vollständig | vollständig |
| Build-Größe der Glyph-Banks | **114 KB** (37 600 + 76 617; das sind die Banks der ausgelieferten SDF-Schriften, im Spielbuild `build/default/_generated_Lato-*.glyph_bankc` nachprüfbar) | 447 KB (168 794 + 278 083) mit Outline-Daten wie im Spiel; 198 KB (102 092 + 95 876) ohne Effekt-Daten *(Korrektur 2026-11-16, Paket 18: die Spalten waren vertauscht; Vector ist größer, nicht kleiner)* |
| OpenGL-Rettungspfad (radeonsi) | — | **funktioniert**, 0 Fehler, identische Werte |
| Prozess-RSS der Probe (beide Fonts zusammen geladen) | 121 MB (nicht trennbar) | |

Ergebnis: Qualität bei kleinen HUD-Größen klar besser, Build-Daten **größer** (Korrektur 2026-11-16: ursprünglich als kleiner berichtet, weil die Banks vertauscht zugeordnet waren). **Aber:** (1) Vector braucht `RGBA16F` + `R32UI`-Texturen
und hat *keinen* automatischen SDF-Rückfall — auf Hardware ohne diese Formate fiele der Text aus; (2) die Größe kommt aus der Knoten-Eigenschaft
„Font Size" der `.gui`-Szene (nicht aus der `.font`-Größe) – jede HUD-Szene müsste angepasst werden; (3) das HUD nutzt SDF-Outline-/Schatten-Stile,
deren Aussehen unter Vector (Bitmap-Effekte) separat zu prüfen wäre; (4) *Dynamic* braucht eine Änderung am App-Manifest. Es gibt keinen belegten
Zwang zur Migration; die zwei SDF-Fonts laufen unverändert. **Empfehlung:** nicht migrieren; falls gewünscht, als eigener Auftrag eine HUD-Szene
umstellen (1280×720/800 Screenshots gegen SDF, Hardware-Matrix).

## D5 — Gain/Pan pro Play-ID (Probe: `probe-results-audio.json`)

Kontrolliertes A/B mit demselben Lua: dreimal derselbe 440-Hz-Ton (Segment 1: Stimme B allein rechts, voll; Segment 2: Stimme A allein links,
Gain 0,25; Segment 3: beide gleichzeitig gestartet, danach `sound.set_gain/set_pan(url, v, {play_id = id})`); OpenAL-Soft-Wave-Ausgabe pro Kanal analysiert.

| Segment 3 | links | rechts | Urteil |
|---|---:|---:|---|
| **1.14.1** | −21,06 dB (= Stimme A allein) | −9,02 dB (= Stimme B allein) | **unabhängig** (Abweichung 0,00 dB) |
| 1.14.0 | −155 dB (stumm) | −3,00 dB (+6 dB) | **nicht unabhängig** — `play_id` wird ignoriert, alle Stimmen gemeinsam umgestellt |

Gain 0,25 entspricht −12,04 dB (linear). Die Aufrufe sind abwärtskompatibel (kein Fehler auf 1.14.0). Mehrere Stimmen derselben Komponente
(bis 32) sind unabhängig steuerbar. **Nicht** aktiviert: keine Pegelanpassung, keine neue Audiologik; ACE-Step-Musiksystem und Crossfades unberührt.
Nutzbar später für räumliche Motorgeräusche/Duelle; die Architektur (`game/core/audio/service`) ist von dieser Migration unberührt.

## D6 — Lua-Debugger über DAP (Probe: `probe-results-debugger.json`, `debugger_debug_dap_transcript.json`)

Aktivierung ausschließlich per Engine-Startkonfiguration: `debugger.enabled=1`, `debugger.address`, `debugger.port`, `debugger.wait` (keine `game.project`-Einträge,
Standard aus). Belegt mit einem DAP-Client auf dem Debug-Engine des Probe-Projekts:

* Ablauf: `initialize` → `attach` → `initialized`-Event → `setBreakpoints` → `configurationDone` (der Adapter verlangt `attach` zuerst).
* Capabilities: bedingte Breakpoints, Hit-Conditions, Logpoints, `setVariable`/`setExpression`, Completions, Exception-Info.
* **Breakpoint in Funktion:** Halt in `probe_target:59`, Locals `n = 1`, korrekter Aufrufer-Frame.
* **Breakpoint in Koroutine:** eigener Thread (`threadId 5`), Local `step = 1`.
* **Breakpoint im GUI-Script:** Zeile 10, Locals `self`, `dt`.
* Stack-Traces und Variablen korrekt.
* Sicherheit: der Listener bindet nur `127.0.0.1` (`ss`: `127.0.0.1:PORT`, Backlog 1). In keinem Lauf ohne `debugger.enabled` erscheint die Zeile
  „Lua DAP debugger listening"; die **Release-Engine** (Extender-Build mit dem Spiel-Manifest) enthält 0 Debugger-Strings und öffnet trotz
  `debugger.enabled=1` keinen Port.

Offen/nicht geprüft: Stepping/`evaluate` (nur Breakpoint/Stack/Variablen), Editor-Integration (kein Editor gestartet).

## D7 — Ressourcen-Ladeprofil

Schalter `resource.profile` (Bob-Key `profile` im Abschnitt `[resource]`, Default 0). Als **Engine-Startoverride** `--config=resource.profile=1` getestet; `game.project`
bleibt unverändert. Format pro Ressource: `INFO:RESOURCE: <pfad> took X ms (pre, read, create, post [n calls], queue, wait)`. Verschachtelte Ladevorgänge
(z. B. Collection → Komponenten) werden von der Engine verschachtelt gemeldet und hier nicht addiert. Probe: `profile_0.log` (aus) hat keine Zeilen, `profile_1.log`
(an) 30 zusätzliche. Messungen am echten Spiel: `06-performance-report.md` (Ladezeit).

## D8 — MP4-Aufnahme (Probe: `probe-results-recorder.json`)

`recorder.start({path, fps=30, audio=false}, callback)` auf dem Linux-Debug-Engine: Ereignisse `started` → `stopped`, **H.264, 1280×800, 91 Frames in 3,02 s**,
77 KB, Frame mit Inhalt (kein Schwarzbild). Linux ist video-only. Das `recorder`-Modul ist in Release-Engines **nicht vorhanden** (0 Recorder/openh264-Strings im
Extender-Release-Engine). Hinweis Sicherheit: dieselbe Funktion ist auch über den HTTP-Service des Debug-Engines steuerbar, der (wie bisher) auf der dynamischen
Service-Port-Adresse lauscht; Debug-Engines gehören nicht in Verteilung. Keine Entwicklerfunktion implementiert: kein nachgewiesener Bedarf neben dem
vorhandenen `./tools/qa smoke`-Screenshot-Pfad. Falls gewünscht, wäre die kleinste Umsetzung ein `--record`-Schalter im Wrapper (rein Tool-seitig).

## D9 — nicht relevante Features

Windows-Backend-Wahl, iOS Home Indicator, Android-Controller-Maps, HTML5-Pixel-Ratio, Tilesource-Animationen, Editor-Gizmo: keine Zielplattform bzw. kein Editor-Workflow dieses Projekts.
