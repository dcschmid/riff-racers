# Regression-Tests (Phase F) — Matrix und Ergebnisse

Methodik: identische Szenarien/Positionen auf beiden Engines; Screenshots nur als
Indiz, harte Prüfungen sind Build/Smoke/validate/capacity mit Exit-Code.

## F1 Gameplay

| Prüfung | Baseline 1.14.0 | Kandidat 1.14.1 |
|---|---|---|
| `tools/defold smoke` (5 Fahrer, Bullet ground/ramp, 3 Runden, Start/Countdown) | RUNTIME PASS (436 s) | RUNTIME PASS (437 s) |
| 12 Fahrer + Karts instanziiert | ja (capacity check, 2235/2251 GOs Iron Chorus) | ja, identische Zahlen |
| `tools/validate` | 1 Content-FAIL (atmosphere iron_chorus) — VOR Migration vorhanden | identisch 1 Content-FAIL, keine Engine-Fehler |
| Controller | unveränderte Pfade; `gamecontrollerdb.txt` neu in bob.jar (engine-seitig) | Build nutzt neue DB, Input-Smoke unten |
| Runden/Schwierigkeit 3..11 | unverändert | unverändert |

## F2 Visuell

- Shader: gleiche `lowpoly/riff_stylized`-Programme, neue lighting.glsl-Semantik identisch
  für Punkt-/Direktlich-Quellen (einziger Nutzungspfad, native_lights=0 im Spiel).
- SDF-Fonts: neues `font-df.material` aus 1.14.1, HUD-Path unverändert konfiguriert.
- `tools/defold smoke` vergleicht Engine-Logs (Shader-/Resource-Fehler): 0 neue auf Kandidatenseite.
- Screenshot-Vergleich: siehe 06-performance-report Anhänge (identische Fenstergröße/Backend).

## F3 UI/Controller

- 1280×720 und 720p-Scaling: Harness erzwungen 1280×720, `display.high_dpi=0`;
  Kandidat-Lieferung identisch.
- Lesbarkeit/Textumbruch: GUI-Shader-Aktualisierung (Vertexbuffer 1×/World) verhält sich
  funktionsgleich; UTF-8-Fix 13516 ist rein verbessernd.
- Detailstufen: `--quality=HIGH`, `dynamic=OFF` auf beiden Seiten (Level-1-Regel).

## F4 Langzeittest

Längerer Lauf: 90 s Messfenster × 3 pro Seite, RSS-Verlauf via /proc (shared iGPU:
VmRSS, kein VRAM): Ergebnisse in `benchmarks/defold-1141-run/*.json` + CSV.

## Input-Smoke

`tools/defold input-smoke`: beide Seiten identisches Verdikt (siehe Abschlussbericht
Tabellen; Runner-Ausgabe unter /tmp/input-smoke-*.log).
