# Komponenten- und Factory-Limits (Phase E)

Stand: 2026-11-11. Datenbasis: `./tools/riff-capacity check --all` / `report` auf dem **sauberen Kandidaten-Worktree** (Commit `70ed8cf`, 12 Fahrer, Pin 1.14.1),
`verify-keys`, `docs/DEFOLD_CAPACITY_MANAGEMENT.md`. **`game.project` wurde nicht verändert; es wird keine Änderung vorgeschlagen.**
Die Werte unten sind *modelliert* (aus dem Ressourcengraph und dem Spawn-Code abgeleitet); den Engine-Beweis liefert `riff-capacity measure` (siehe „Offen").

## Eindeutige Aussage

**Defold 1.14.1 löst die Komponentenlimits nicht und verändert sie nicht.** Die Pool-Schlüssel sind identisch: der Diff der `meta.properties` (1.14.0 → 1.14.1) enthält keinen Kapazitätsschlüssel,
`riff-capacity verify-keys` bestätigt die Schlüssel gegen das 1.14.1-Bob und die 1.14.1-Engine. Dass die Limits heute tragen, liegt an den owner-approved Anhebungen (`afc5510`, `5463bba`, `70ed8cf`), nicht an der Engine.

## E1 — Kapazität pro Rennwelt (modelliert, 12 Fahrer, Start / mit zwei Pit-Services)

| Strecke | Game Objects (Limit 4096) | Model-Komponenten (400) | Factory-Komponenten (256) | Kollisionsobjekte (1600) | Partikel-FX (256) | Sound-Komponenten (192) |
|---|---|---|---|---|---|---|
| Iron Chorus | 2023 / 2041 (49,8 %) | 270 / 288 (72,0 %) | 127 (49,6 %) | 1093 (68,3 %) | 87 (34 %) | 112 (58 %) |
| Razorline Riot | 2090 / 2108 (51,5 %) | 290 / 308 (77,0 %) | 135 (52,7 %) | 1113 (69,6 %) | 104 (40,6 %) | 128 (66,7 %) |
| Into the Cathedral | 2105 / 2123 (51,8 %) | 283 / 301 (75,2 %) | 137 (53,5 %) | 1147 (71,7 %) | 81 (31,6 %) | 128 (66,7 %) |
| Thunderforge | 1815 / 1833 (44,8 %) | 278 / 296 (74,0 %) | 140 (54,7 %) | 925 (57,8 %) | 28 (10,9 %) | 128 (66,7 %) |
| Frostfire Run | 2113 / 2131 (52,0 %) | 292 / **310 (77,5 %)** | 137 (53,5 %) | 1160 (72,5 %) | 91 (35,5 %) | 128 (66,7 %) |

Weitere Werte: `collection_proxy.max_count` 12 (Bedarf 7, 58 %), `collectionfactory.max_count` 128 (Bedarf 17), `physics.world_count` 4 (Bedarf 2), `gui.max_count` 64 (1), `light.max_count` 8 (2).
**UNBEKANNT** (nur Laufzeit/obere Schranke): `particle_fx.max_particle_count` (4096), `sound.max_sound_instances` (48), `rig.max_instance_count` (Schlüssel fehlt in `meta.properties`), `resource.max_resources`
(8192 konfiguriert; das Archiv enthält 12092 Ressourcen, das ist eine obere Schranke dessen, was *gleichzeitig* geladen sein könnte, kein Bedarf). Gesamtverdikt des Analysators: **UNKNOWN, kein WARN/FAIL**.

Hinweis zum Vergleich mit dem ersten Bericht: dort standen für Iron Chorus 2235 Objekte/1256 Kollisionsobjekte; das schloss nicht eingecheckte V7-Collider ein (V7 wurde verworfen). Auf dem sauberen Commit sind es 2041/1093.

## E2 — Frostfire Run mit Imani Reed

* **306/304 war keine Engine-Messung**, sondern die Handformel in `presentation_assets.validate_content`. Der Analysator zählt aus dem Ressourcengraph **292 Model-Komponenten beim Rennstart und 310 mit zwei Pit-Services** (18 Pit-Objekte: 8 Techniker, 2 Chefs, 8 Räder).
  304 war also tatsächlich zu klein; 400 deckt 310 mit 29 % Reserve. (Die Engine-Bisektion 292/310 stammt aus dem ersten Durchlauf auf 1.14.0; eine Wiederholung auf 1.14.1 ist unten als offen geführt.)
* **Imani selbst** ist kein Ausreißer: 50 Joints, 10 Modelle; kein doppelt instanziiertes Modell, keine Cleanup-Lücke im Code (Welt-Lifecycle: nur der Proxy-Unload räumt ab; `restart()` erzeugt nichts neu).
* **Factory-Limit** (der zweite, unabhängige Teil): 127–140 Factory-**Komponenten** je Welt gegen den früheren Default 128; heute 256 (Bedarf ≤ 55 %). `factory.create` kostet Objekte + Komponenten des Prototyps, nicht Factory-Slots; eine Erhöhung von `factory.max_count` hätte nie mehr Karts erlaubt.
* **Einordnung:** legitimer Bedarf (12 Fahrer × Rigs + Pit-Crew + Leben/Pools). Kein Duplikat, kein Leak im Code gefunden. Ein Speicherleck wäre nur durch wiederholte Abläufe belegbar (`07`, dort NOT MEASURED).
* **Größter Strukturposten (Effizienz, nicht Fehler):** 553 Bone-Game-Objects der zwölf Fahrer-Rigs (`create_go_bones` ist Default) = **≈ 25–27 % jeder Rennwelt** (z. B. 553 von 2041), jeden Frame transformiert. Nichts im Rennen liest sie (`model.get_go` nur in `driver_preview.lua` mit eigenem Model).
  `create_go_bones: false` würde 553 Objekte und Transform-Arbeit sparen; **nicht angewendet** (ändert generierte Model-Dateien; braucht Skin-/Optik-Sichtprüfung).

## E3 — Empfehlung

| Frage | Antwort |
|---|---|
| Aktueller Grenzwert / Spitzenbedarf | siehe E1; knappstes Limit: `model.max_count` 400 gegen 310 (77,5 %) |
| Technische Ursache der früheren Überschreitung | Handformel statt Messung (306/304); Rosterwachstum auf 12 Fahrer; Pit-Crews |
| Minimal erforderlicher Zielwert | **kein neuer Wert nötig**: alle modellierten Limits sind ≤ 78 % ausgelastet |
| Erforderliche Reserve | vorhanden (22 % beim knappsten Limit); der Analysator schlägt als Zielwerte 2688 / 400 / 160 vor, die heutigen Werte liegen darüber bzw. gleich |
| `game.project`-Diff | **keiner** |

**Optionale, freigabepflichtige Punkte (nicht umgesetzt, nicht Teil der Migration):**

1. `[particle_fx] max_emitter_count = 64` explizit setzen: das Emitter-Budget des Spiels (`fx.lua` 52 + `start_fx.lua` 12 = 64) hängt am **Default** 64 = 100 % Auslastung. Diff: `[particle_fx]` um `max_emitter_count = 64` ergänzen. Verhalten unverändert, nur eine verdeckte Kopplung wird sichtbar — **braucht Ihre Freigabe (game.project)**.
2. `create_go_bones: false` für die Renn-Fahrer-Modelle: größter struktureller Hebel (kein `game.project`-Eingriff, aber Asset-/Optik-Änderung); Freigabe und Sichtvergleich nötig.
3. `riff-capacity`-Metadaten: `tools/riff_capacity/limits.json` (`engine_version: "1.14.0"`) und mehrere Docstrings tragen noch das alte Label; rein kosmetisch (`verify-keys` ist grün), separat zu bereinigen.

## Engine-Beweis auf 1.14.1 (ausgeführt)

`./tools/riff-capacity measure frostfire_run model` (Bisektion im echten Engine-Lauf; `--config`-Override nur **nach unten** zur Messung, `game.project` und Produktbetrieb unberührt, `git diff -- game.project` leer):

```
{"track": "frostfire_run", "key": "model.max_count", "predicted": 292, "measured": 292, "scenario": "grid (12 racers, race start + 12s)", "inputs_stable": true}
```

Das kleinste fehlerfreie Limit beim Rennstart ist **292** — Vorhersage des Modells und Ergebnis der 1.14.0-Messung aus dem ersten Durchlauf stimmen exakt überein. Die Engine-Version ändert den Bedarf also nicht. Der 310-Fall (zwei Pit-Services, 18 weitere Objekte) entsteht erst im Rennverlauf und wurde auf 1.14.1 **nicht** erneut gemessen (modelliert, Übertrag von 1.14.0 begründet).
