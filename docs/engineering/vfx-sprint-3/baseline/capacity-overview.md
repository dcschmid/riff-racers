# Sprint 3 — Kapazitätsübersicht des Ausgangsstands (AP-03)

Gehört zu [`../09-performance-baseline.md`](../09-performance-baseline.md). **Nur gelesen:** `game.project` wurde nicht verändert, `./tools/riff-capacity check --all` und `check --driver imani_reed` laufen ohne Schreibzugriff, `riff-capacity measure` (das Limits per `--config` überschreibt) wurde **nicht** ausgeführt. Stand: Commit `f4e953f` (Spielcode), Messung 2026-11-19.

## 1. Tatsächliche Limits in `game.project`

Aus `environment.json` (`game_project_values`, gelesen aus der Datei, SHA-256 identisch mit `HEAD`):

| Schlüssel | Wert | Anmerkung |
|---|---:|---|
| `collection.max_instances` | 4096 | Spielobjekte je Welt |
| `model.max_count` | 400 | Model-Komponenten je Welt |
| `factory.max_count` | 256 | Factory-Komponenten je Welt |
| `particle_fx.max_count` | 256 | ParticleFX-Komponenten je Welt |
| `particle_fx.max_particle_count` | 4096 | global; Auslastung zur Laufzeit **UNBEKANNT** |
| `particle_fx.max_emitter_count` | **nicht gesetzt** | Engine-Standard 64 (von `fx.lua` mit 52 + 12 selbst begrenzt) |
| `physics.max_collision_object_count` | 1600 | |
| `light.max_count` | 8 | |
| `collection_proxy.max_count` | 12 | |
| `resource.max_resources` | 8192 | Archiv enthält mehr Ressourcen als geladen sind |
| `sound.max_component_count` / `sound.max_sound_instances` | 192 / 48 | |
| `display` | 1280 × 720, `fullscreen = 1`, `vsync = 1`, `swap_interval = 1`, `samples = 0` | |

## 2. Je Strecke: Limit, Modell, Engine-Zähler

„Modell“ = `riff-capacity` (aus Ressourcengraph und Spawn-Code, 12 Fahrer). „Engine“ = Median der vier Profilbilder bei Rennzeit 10 bis 14,5 s (Rennanfang, **ohne** Boxendienste, siehe `../baseline/profile-results.json`). „Mit Boxen“ = Modell plus zwei Boxendienste (vom Code erzwungenes Maximum); **zur Laufzeit nicht gemessen** (`NOT MEASURED`).

| Strecke | `model.max_count` 400: Modell / mit Boxen / Engine | `factory.max_count` 256: Modell / Engine | `collection.max_instances` 4096: Modell / mit Boxen / Engine | ParticleFX-Komp. 256: Modell |
|---|---|---|---|---:|
| Iron Chorus | 270 / 288 (72,0 %) / 270 | 127 (49,6 %) / 127 | 2023 / 2041 (49,8 %) / 2025 | 87 |
| Razorline Riot | 290 / 308 (77,0 %) / 290 | 135 (52,7 %) / 135 | 2090 / 2108 (51,5 %) / 2092 | 104 |
| Into the Cathedral | 283 / 301 (75,2 %) / 283 | 137 (53,5 %) / 137 | 2105 / 2123 (51,8 %) / 2107 | 81 |
| Thunderforge | 278 / 296 (74,0 %) / 278 | 140 (54,7 %) / 140 | 1815 / 1833 (44,8 %) / 1821 | 28 |
| Frostfire Run | 292 / **310 (77,5 %)** / 292 | 137 (53,5 %) / 137 | 2113 / 2131 (52,0 %) / 2119 | 91 |

* **Model- und Factory-Komponenten stimmen in allen fünf Strecken exakt** zwischen Modell und Engine überein. Spielobjekte liegen in der Engine 2 bis 6 über dem Modell (Ursache nicht aufgeklärt).
* Prozentwerte beziehen sich auf die Spalte „mit Boxen“ bzw. das Modell (Factory); die Warnschwelle des Werkzeugs liegt bei 80 %.
* **ParticleFX-Komponenten:** das Modell nennt die *angelegten* Komponenten (Quellen + 3 Startrauch + 2 je fallendem Block, in AP-02 aus den Dateien nachgerechnet); `rmtp_ParticleFx` der Engine zählt dagegen die *spielenden* (Iron Chorus 9 bis 19). Beide Zahlen sind nicht vergleichbar.
* **Emitter:** es gibt keinen Emitterzähler (`NOT MEASURED`); das Spiel hält sich per Code an 52 + 12 (Staub kommt mit bis zu 4 dazu, AP-02 V-05).
* `riff-capacity check --all`: kein FAIL, Gesamturteil **UNKNOWN** (Grenzen, die nur zur Laufzeit zu beurteilen sind). Die Ausgabe trägt noch das Etikett „Defold 1.14.0“.

## 3. Frostfire Run mit Imani Reed

`./tools/riff-capacity check --driver imani_reed` (identisch auf allen Strecken): **Imani Reed (Kart `neo_soul_kart`) = 60 Spielobjekte (davon 50 Knochenobjekte) und 10 Model-Komponenten.**

* Frostfire Run mit allen zwölf Fahrern: 292 Model-Komponenten, 137 Factory-Komponenten, 2113 Spielobjekte (Modell). **Kein Limit ist verletzt**; in den 21 Engine-Logs der Frostfire-Run-Läufe (insgesamt 91 Logs dieses Pakets) steht **kein** Kapazitäts-, Skript- oder Ressourcenfehler (Suche nach `buffer is full`, `could not find component`, `ERROR:SCRIPT`, `ERROR:RESOURCE`, `Max number of emitters`); der einzige `ERROR`-Typ ist der bekannte Socket-Hinweis des privaten Netzwerks (`SOCKET: Unknown result code 19`).
* Der engste Wert ist `model.max_count` mit 310 von 400 bei zwei Boxendiensten: **10 Komponenten bis zur Warnschwelle (320)**, 90 bis zum Limit. Rechnerisch ohne Imani wären es 300 (Boxen) bzw. 282.
* Die Bone-Objekte der zwölf Fahrer (553 Spielobjekte, 25 bis 30 % einer Rennwelt) sind der größte einzelne Posten; `create_go_bones: false` ist in `docs/DEFOLD_CAPACITY_MANAGEMENT.md` als **nicht angewendete** Option dokumentiert und gehört nicht zu diesem Sprint.

## 4. Folgerungen für die nächsten Pakete

* Jeder **modellbasierte** Effekt (spawnende Objekte statt Partikel oder GPU-Feld) belastet `model.max_count` auf Frostfire Run am stärksten (10 Komponenten Spielraum bis zur Warnschwelle); eine Erhöhung wäre eine `game.project`-Änderung und braucht eine Freigabe (AP-01, F-03).
* Jeder **neue CPU-Emitter** läuft gegen die Reserve 52 + 12 (kein Emitterzähler, keine Messung möglich; `particle_fx.max_emitter_count` ist nicht gesetzt).
* Jede **neue Fabrik** zählt in allen fünf Rennkollektionen und gehört in den Generator der Asset-Pipeline (Sprint 1, AP-01 F-05).
* Die Engine bietet `rmtp_DrawCalls`, `rmtp_ModelVertexCount`, `rmtp_ParticleVertexCount`, `rmtp_Model`, `rmtp_Factory`, `rmtp_GOInstances` über `racing.profile_dump=1` (Profilbild-Lauf von `tools/vfx_baseline.py profile`); `rmtp_ParticlesAlive` ist unbrauchbar.
