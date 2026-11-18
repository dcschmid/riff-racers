# Speicheranalyse (RAM und GPU-Speicher) — Level 1

Stand: 2026-11-11. Messung: dieselbe Serie wie in `06-performance-report.md` (30 gültige Läufe, 60-s-Fenster, 1280×800, Debug-Engine). Rohwerte in
`benchmarks/defold-1.14.1/results/level1-1280x800/*_rN.json` (`host.*`) und `*_rN.samples.csv` (Zeitreihe, 0,5-s-Takt).

## Wie gemessen wird — und was nicht addiert werden darf

Die Radeon 890M ist eine APU: Prozess-RAM, „VRAM" und GTT liegen im selben physischen DRAM. Deshalb werden die Kategorien **nie summiert**:

| Größe | Quelle | Bedeutung |
|---|---|---|
| RSS (`VmRSS`), Peak (`VmHWM`) | `/proc/PID/status` | resident gemappter Speicher des Engine-Prozesses |
| PSS, PSS-anon, PSS-file | `/proc/PID/smaps_rollup` | proportional zugeordnet (geteilte Seiten anteilig) – genauer als RSS |
| Treiber „VRAM" | amdgpu-fdinfo `drm-memory-vram` des Prozesses | BIOS-Carve-out von System-DRAM (16 GiB), **kein dediziertes VRAM** |
| Treiber „GTT" | amdgpu-fdinfo `drm-memory-gtt` | in den GPU-Adressraum gemapptes System-DRAM |
| Systemweit | sysfs `mem_info_*` | in der Zeitreihe, enthält Compositor/andere Prozesse – nicht dem Spiel zuordenbar |

Ein „dedizierter VRAM-Verbrauch" wird nicht angegeben, weil keiner existiert. Die RTX 5070 wird nicht genutzt.

## Ergebnis je Strecke (Median über 3 Läufe, MiB)

| Strecke | RSS-Mittel 1.14.0 → 1.14.1 | PSS-Mittel | Treiber-GTT-Peak | Treiber-VRAM-Peak |
|---|---|---|---|---|
| Iron Chorus | 430,3 → 442,2 (+2,8 %, im Rauschen) | 387,6 → 388,5 (+0,2 %) | 253,4 → 254,7 | 180,1 → 180,1 |
| Razorline Riot | 545,1 → 516,8 (**−5,2 %**) | 502,1 → 473,9 (−5,6 %) | 367,9 → 369,1 | 180,1 → 180,2 |
| Into the Cathedral | 327,0 → 333,1 (+1,9 %) | 284,1 → 290,4 (+2,2 %) | 135,6 → 137,5 | 180,1 → 180,2 |
| Thunderforge | 359,0 → 347,0 (**−3,4 %**) | 314,1 → 304,1 (−3,2 %) | 161,2 → 162,4 | 180,1 → 180,2 |
| Frostfire Run | 341,0 → 345,0 (+1,2 %) | 296,3 → 299,1 (+0,9 %) | 164,3 → 165,2 | 180,1 → 180,2 |

* **Kein auffälliger, reproduzierbarer RAM-Anstieg** (Schwelle laut Auftrag: „auffällig"; größter Wert +2,8 %, davon keiner über 10 %). Das Vorzeichen wechselt zwischen Strecken, es gibt keinen systematischen Mehrverbrauch von 1.14.1.
* Die Streuung zwischen Läufen derselben Seite ist teils größer als der Versionsunterschied (Iron Chorus: ein früher verworfener, kontaminierter 1.14.1-Lauf lag bei 494 MiB, die ruhigen Läufe bei ≈ 442 MiB — nur die ruhigen Läufe zählen).
* **Zusammensetzung (alle Läufe, Median):** PSS-anon 232 → 220 MiB (Heap, Lua, Puffer), PSS-file 90,4 → 90,0 MiB (gemappte Archive/Bibliotheken) — Unterschied liegt im anonymen Anteil und ist gering.
* Treiber-VRAM-Kategorie 180 MiB und GTT 136–368 MiB sind bei beiden Versionen praktisch gleich (+0,04 % bzw. +0,3…1,4 %). Der Bedarf variiert mit der Strecke (Razorline am größten), nicht mit der Engine.
* RSS-Anstieg im 60-s-Fenster (Steigung, kB/min) ist Aufwärm-/Lade-Rest und liegt bei beiden Seiten und allen Strecken im Rauschen (±20–55 % Streuung der Steigung selbst). **Kein Leak-Beleg** — und auch kein Gegenbeleg: das Fenster ist zu kurz.

## Nicht gemessen

| Punkt | Status |
|---|---|
| Langzeitverlauf (Minuten bis Stunden), Streckenwechsel, Leak-Verdacht | **NOT MEASURED**. Vorbereitet: `benchmarks/defold-1.14.1/rss-watch.py` + `./tools/defold championship-smoke` (mehrere Rennwelten in einer Engine-Sitzung); ein erster passiver Mitschnitt wurde abgebrochen, ohne Auswertung |
| Speicher von Draco/Meshopt/KTX2 | nicht anwendbar – keine solchen Assets (`03-feature-review.md`, D2) |
| Vektor- gegen SDF-Fonts, RAM | nur Prozess-Gesamtwert der Probe (121 MB, nicht trennbar); Build-Daten SDF 114 KB, Vector 447 KB mit Outline-Daten (198 KB ohne; ursprünglich vertauscht berichtet, korrigiert in Paket 18) |
| Release-Engine | NOT MEASURED |
