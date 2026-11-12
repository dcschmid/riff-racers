# Gameplay-Capture-Studio (Phase I)

Stand: 2026-11-12. Code: `tools/dev_lib/capture_studio.py`, Kommando `./tools/dev capture [CAP-01 … CAP-08] [--fps 60] [--size 1280x720] [--audio] [--seconds N]`. Ausgabe: `build/dev/capture/<zeit>-studio/`
(ignoriert; Videos werden nicht eingecheckt). Es wurde **kein Release-Trailer** erstellt, nur Prototyp-Material und der Workflow dafür.

## 1. Zwei Aufnahmewege (nach Messung gewählt)

| Weg | Wofür | Gemessen |
|---|---|---|
| `native` (Engine-Recorder, HTTP, `./tools/dev record`) | Bugreports | ≈ 5–15 effektive fps, egal was angefragt wird (`04-mp4-recorder.md`) |
| **`x11grab`** (ffmpeg auf dem privaten nested-Display, `libopenh264`, 16 Mbit/s) | **Trailer-Prototypen, Artikelmaterial** | 60,00 fps, 100 % eindeutige Bilder, 0 Dekodierfehler, Maus-Zeiger ausgeblendet (`-draw_mouse 0`) |

Keine Debug-Overlays: das Capture-Studio startet nie `racing.debug`; die Dev-Tools haben kein Overlay (Entscheidung H3: kein Overlay nötig — Zustand liegt im Log). Im Bild ist die **normale Spiel-HUD** zu sehen (Platz,
Runde, Zeit, Tempo, Minimap); eine HUD-freie Variante gibt es im Spiel nicht und wurde nicht gebaut (keine UI-Änderung).

Kameras: ausschließlich der vorhandene **Medien-Director des Spiels** (`game/main/devcap.lua`, `racing.cap_plan="T:MODE;…"`, Modi `chase|low|wide|mid|lowwide|high|…`, plus `racing.cap_log=1` für `CAPEV`-Ereigniszeilen). Es gibt
keine neue Kameraarchitektur, die normale Rennkamera ist unverändert.

## 2. Szenarien (reproduzierbar: Seed 731, Autoplay, Headliner-Feld mit 12 Fahrern, trocken außer CAP-05)

| ID | Inhalt | Kameraplan | Länge | Ergebnis |
|---|---|---|---:|---|
| CAP-01 | Iron Chorus: Startaufstellung, Feld von zwölf | `0:wide;8:chase;22:low` | 40 s | **PASS** (60,0 fps, 2400/2400 Bilder, 75 MB). **Streckenintro: NOT CAPTURED** — `boot_mode=race` überspringt das Intro; es gibt keinen Dev-Schalter ohne Menüeingabe |
| CAP-02 | Razorline Riot: Drifts, enge Kurven | `0:chase;10:low;24:lowwide` | 40 s | **PASS** (60,0 fps, 2400 Bilder, 72 CAP-Ereigniszeilen) — **aber** die ersten beiden Starts dieses Szenarios blieben ohne Fehlermeldung vor dem Rennstart hängen (240 s Timeout); vier Starts derselben Strecke danach (mit und ohne Kameraplan/`cap_log`) liefen. Ursache ungeklärt (siehe `12`) |
| CAP-03 | Into the Cathedral (`cathedral_of_ash`): Architektur | `0:wide;10:high;22:chase` | 40 s | **PASS** (60,0 fps, 2400 Bilder) |
| CAP-04 | Thunderforge (`machine_reign`): Industrie, Funken | `0:chase;12:low;26:high` | 40 s | **PASS** (60,0 fps, 2400 Bilder) |
| CAP-05 | Frostfire Run: Frost, Schnee, Sprünge | `0:chase;14:low;30:wide` + `racing.weather_preset=snow` | 45 s | **PASS** (60,0 fps, 2700 Bilder; HUD „SNOW ON ROAD“; Sprung-/Boost-Ereignisse im CAP-Log). **Mit Imani: NOT CAPTURED** — der Dev-Einstieg fährt `mika_blaze`, es gibt keinen Fahrer-Schalter |
| CAP-06 | Boxenstopp | `racing.qa_scenario=ai_pitstop` | – | **BLOCKED** — es tritt kein Stopp auf (`03-debug-scenarios.md`); ein Clip einer leeren Boxengasse wäre irreführend, deshalb nichts aufgenommen |
| CAP-07 | Riff Rewind: erkannte Highlights, Wiedergabe | – | – | **NOT CAPTURED** — Wiedergabe braucht den Ergebnis-Flow nach einem fertigen Rennen; nicht geskriptet |
| CAP-08 | Sieg: Ziel, Podium, Trophäe | – | – | **PARTIAL** — `lua-record --case race-end` nahm ein volles Warm-Up (247 s, native Aufnahme, 8,85 fps) über Ziel und Ergebnis auf; ein 60-fps-Podium-Schnitt wurde nicht aufgenommen |

Nichts wurde manipuliert: keine Ergebnisse, keine Rennzustände. Verwendet wurden nur die dokumentierten Dev-Schalter des Spiels (`cap_plan`, `weather_preset` = rein optische Wetterwahl, Fixture `ai_pitstop` nur als
Startposition). Jede `CAP-0x.json` nennt Methode, Startargumente, gemessene Medienwerte und die Zahl/Art der `CAPEV`-Ereignisse im Take (z. B. CAP-05: 21 Boost-Pads, 9 Abkürzungen, 7 Rennvorfälle, 2 Rivalitätswechsel,
2 Drift-Boosts im Log), damit sich spannende Momente schneiden lassen.

## 3. Video-Qualität (I3), aus den Dateien gemessen

| Prüfung | CAP-02 … CAP-05 |
|---|---|
| Auflösung | 1280×720 |
| Framerate | 60,00 effektiv (2400 Pakete in 40,0 s, Lücken > 1,5× Median: 0) |
| Bewegungsdarstellung | 100 % eindeutige aufeinanderfolgende Bilder (160×90-Vergleich); das Spiel lief dabei mit ≈ 100 fps (nicht auf 60 gedeckelt: Bewegung kann ruckeln, weil 100 Spielbilder auf 60 Videobilder abgetastet werden) |
| Decodierbarkeit | `ffmpeg` → Rohbilder: 0 Fehler |
| Codec/Farbe | H.264 Baseline, yuv420p; Farbraum nicht gekennzeichnet (`color_space` leer) |
| Dateigröße | 74–85 MB je 40–45 s (16 Mbit/s) |
| Bildinhalt | mittleres Bild nicht schwarz; Standbild je Szenario (`CAP-0x-still.png`) |
| Aufnahme-Artefakte | Der Maus-Zeiger war in den Standbildern des ersten CAP-01-Laufs und von CAP-05 sichtbar (die Clips CAP-02–05 entstanden mit demselben Standard, nicht einzeln geprüft); `-draw_mouse 0` ist seither im Code und im Standbild des zweiten CAP-01-Laufs (mit Audio) nachweislich wirksam. Bilder und Clips wurden **nicht** per Augenschein auf Stottern geprüft |

`x11grab` greift das Display, nicht den Engine-Framebuffer: Fensterrahmen/Overlays des Desktops sind im privaten Display nicht vorhanden; was die Engine zeichnet, ist exakt das Bild.

## 4. Screenshot-Workflow

`capture_studio.screenshot()` = ein Einzelbild des privaten Displays per `ffmpeg -f x11grab … -frames:v 1` (kein Overlay, kein Zeiger). Jede Capture-Szene legt `CAP-0x-still.png` ab. Für Videos der nativen Aufnahme
extrahiert `media.extract_frame()` Einzelbilder. Die Bridge-/`tools/render_audit`-Wege bleiben unverändert für ihre Zwecke.

## 5. Reproduzierbarkeit

Zwei Läufe von CAP-01 (ohne/mit Audio) zeigen bei der Standbild-Aufnahme dieselbe Rennzeit (≈ 3,2–3,3 s) und dasselbe Bild der Startaufstellung. Das belegt **Startgleichheit**, nicht Determinismus des ganzen Rennens
(`06-bugreport-system.md` §3).
