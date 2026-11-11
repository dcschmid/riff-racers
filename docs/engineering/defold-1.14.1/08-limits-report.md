# Komponenten- und Factory-Limits (Phase E) — Bericht

Datenbasis: `docs/DEFOLD_CAPACITY_MANAGEMENT.md` + `tools/riff-capacity` am echten Baum
(12-Fahrer-Roster, Stand `afc5510` + uncommitted 4096). 1.14.1 ändert keine Pool-Schlüssel:
`meta.properties`-Diff 1.14.0→1.14.1 enthält keine Limt-Key-Änderung; `verify-keys` bestätigt
die Keys gegen die neue bob.jar.

## E1 — Kapazitätslage pro Limit (unverändert durch 1.14.1)

| Limit | Konfiguriert | Spitzenbedarf (12 Fahrer) | Status |
|---|---:|---:|---|
| `collection.max_instances` | 4096 (uncommitted) | 2235 (Iron Chorus, mit Pit) | OK |
| `model.max_count` | 400 | 310 (Frostfire Run, mit 2 Pit-Services) | OK |
| `factory.max_count` | 256 | 140 (Thunderforge) | OK |
| `physics.max_collision_object_count` | 1600 | 1256 (Iron Chorus) | OK |
| `collection_proxy.max_count` | 12 | 7 (App-Welt) | OK |
| `particle_fx.max_emitter_count` | Default 64 | 64 (Budget fx.lua 52 + start_fx 12) | INFO |
| `particle_fx.max_count` | 256 | 104 | OK |
| `sound.max_component_count` | 192 | 128 | OK |
| `rig.max_instance_count`, `sound.max_sound_instances`, `particle_fx.max_particle_count`, `resource.max_resources` | — | — | UNBEKANNT (nur Laufzeit/Obere Schranke) |

Kandidaten-Betrieb: `riff-capacity check` auf 1.14.1 = identisches UNKNOWN-Verdikt,
keine FAIL/WARN — keine neue Pool-Knappheit durch die Engine.

## E2 — Frostfire Run mit Imani (das gemeldete 306/304)

Aufgelöst vor der Migration, hier nur die Fakten:

- 306/304 war die Handformel in `presentation_assets.validate_content`, keine Engine-Messung.
- Engine-Bisection (`riff-capacity measure frostfire_run model`, 1.14.0, 7 Runs, value−1 fällt):
  **292** bei Rennstart, **310** mit zwei Pit-Services (18 Objekte: 8 Techniker, 2 Chefs, 8 Räder).
  304 war also zu klein — die Meldung war berechtigt; 400 deckt es mit 29 % Reserve.
- Imani-Reed selbst: 50 Bones, 10 Modelle — kein Ausreißer, kein Duplikat, kein Cleanup-Fehler.
- Factory-Limit (der zweite, unabhängige Teil): 134–146 Factory-**Komponenten** pro Collection
  gegen Default 128; heute 256. Fabric-Instanzen (`factory.create`) kosten Objekte+Komponenten
  des Prototyps, nicht Factory-Slots — Erhöhung hätte Karts nie erlaubt, nur Komponenten.
- Lebenszyklus: `life.lua`/`view.lua` löschen nicht, der Proxy-Unload tut es; `restart()`
  erzeugt nichts neu. Kein Leak-Beweis im Code, wiederholte Rennen sind开放 Messpunkt.
- Größter Strukturposten: 553 Bone-Game-Objects (12 Rig-Skelette, `create_go_bones=1` Default)
  = 25–30 % eines Renn-Welts. `create_go_bones: false` würde 553 Objekte + per-Frame-Transforms
  sparen — **nicht angewendet** (generierte Model-Dateien + Sichtprüfung nötig; 1.14.1 ändert
  daran nichts: Bone-Kosten sind Engine-Verhalten beider Versionen).

## E3 — Empfehlung

**Kein Limit muss für 1.14.1 geändert werden.** Kein `game.project`-Diff ist nötig oder
vorgeschlagen; die bestehenden Werte tragen den 12-Fahrer-Betrieb auf beiden Engines.

Optionale, separat entscheidbare Punkte (unabhängig von der Migration, jeweils mit
Begründung im Capacity-Dokument):

1. `[particle_fx] max_emitter_count = 64` explizit pinsen (Budget hängt am Default) — Freigabe offen.
2. `create_go_bones: false` für Renn-Fahrer-Modelle — größter struktureller Hebel, braucht
   Skin-Sichtvergleich + Neueinmessung — Vorschlag, nicht angewendet.
