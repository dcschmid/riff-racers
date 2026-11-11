# Performance-Vergleich (Phase G)

Regeln: keine erfundenen Zahlen; NICHT MEASURED = nicht gemessen; NICHT COMPARABLE =
Randbedingungen divergieren. Ebene 1 und Ebene 2 nie vermischt.

## Zielhardware (environment.json, identisch für beide Seiten)

Fedora 44, AMD Ryzen AI 9 HX 370, Radeon 890M (RADV STRIX1, Mesa 26.2.5, Vulkan 1.4.354),
64 GB RAM shared — kein dedizierter VRAM-Wert (iGPU), GTT/Treiber-Kategorien werden
nicht aufaddiert. NVIDIA RTX 5070 anwesend, ungenutzt (Engine-Log: RADV STRIX1 gewählt).
Messung: Solo-Rennlast (autoplay), 90 s Fenster, Qualität HIGH, dynamische Auflösung
OFF, vsync/cap aus, Backend vulkan, 3 Wiederholungen je Engine, Median der Wiederholungen.
Tatsächliche Rendergröße 1920×1080 auf beiden Seiten (GNOME-Skalierung überschreibt die
1280×720-Anfrage identisch — Vergleichbarkeit über Backend/Größe/Tier geprüft, `comparable: true`).

## Ebene 1 — reine Engine (Pin + 2 Signaturzeilen, identischer Datenbestand)

| Kennzahl | 1.14.0 | 1.14.1 | Δ | Urteil |
|---|---:|---:|---:|---|
| Mittlere FPS (Median üb. 3 Runs) | 72,15 | 74,19 | +2,8 % | PASS |
| Median-Frametime ms | 13,997 | 13,558 | −3,1 % | PASS |
| P95 ms | 17,602 | 18,101 | +2,8 % | PASS |
| P99 ms (≡ 1%-Low-Definition, einheitlich) | 22,166 | 22,433 | +1,2 % | PASS |
| Max ms | 30,537 | 33,821 | +10,7 % | WARN — Einzel-Ausreißer (Einzelspitze pro 90-s-Fenster; P99 unbetroffen) |
| RAM VmRSS peak | NICHT MEASURED | NICHT MEASURED | — | Engine-Prozess für den Runner nicht /proc-sichtbar (Session-PID-Namespace); RSS-Abtastung liefern 0 Samples — ehrlich NICHT MEASURED statt Schätzwert |
| GPU-Auslastung/Speicher | NICHT MEASURED (amdgpu_top fehlt; shared iGPU ohne ehrlichen VRAM-Einzelwert) | | | |
| CPU-Thread-Zeiten | NICHT MEASURED (profiler.port=0 auf beiden Seiten) | | | |
| Komponenten/Objekte | identisch (capacity check: 2235/2251 GO Iron Chorus, 310 model Frostfire) | | | |
| Stabilität | Smoke PASS 436 s | Smoke PASS 437 s, je 0 Shader-/Script-Fehler | | PASS |
| Ladezeit | im Smoke-Fenster enthalten, seitenidentische Builds | | | |

Einzelwerte: `benchmarks/defold-1.14.1/results/*_run{1..3}.json` (fps
72,15/71,87/78,28 vs 74,19/71,81/77,69 — Run-streuungsdominiert, Median der Mediane).
Kein wiedertretender Frametime-Anstieg, keine Drosselungs-/Throttle-Signale in den Logs.

## Ebene 2 — optionale Optimierungen

Keine integriert (Level-1-Schutz). Anstehende Kandidaten mit separatem Vergleich:
`create_go_bones:false` (553 Bone-GOs), Emitter-Pin 64, Vector-Fonts — offen, 09-open-issues.

## Interpretation

Bei 1920×1080 auf der 890M ist CPU-Seite (Engine-Thread) der erwartete Flaschenhals;
Debug-Engine-Kombination auf beiden Seiten identisch — vergleichbar, aber keine
Release-Zahlen. +2,8 % FPS / −3,1 % Median-Frametime liegen innerhalb der Run-Streuung
(~±4 % zwischen Runs) — als "mindestens gleichwertig" belegt, nicht als Victory.
Max-ms-Warnung reproduciert nicht in P99; bei nächster Serie mit longer window prüfen.
