# Sprint 3 (Partikel-FX und lebende Strecken): Rollback (AP-24)

Stand: 2026-11-22, Stand des Repositorys `b9e0073`, Basis `f4e953f` (`main`, `demo` und `origin/main` stehen alle dort). **Nichts ist gepusht oder in `main`/`demo` integriert; es gibt nichts, was zurückgebaut werden müsste, bevor der Auftraggeber integriert.** Alle Aussagen dieses Dokuments sind **ausprobiert**: `python3 tools/vfx_integration_report.py rollback` führt jeden Rückbau in einem **getrennten Scratch-Klon** aus (kein Branch und kein Worktree in diesem Repository) und vergleicht den entstehenden Baum mit dem erwarteten (Belege: [`integration/rollback.json`](integration/rollback.json)).

## 1. Kurzfassung

* **Alles auf einmal zurück: geprüft, exakt.** Alle 125 Commits, neueste zuerst, ergeben **genau den Baum von `f4e953f`** (`full.equals_base_tree = True`).
* **Als Merge-Commit integriert: geprüft, exakt.** `git merge --no-ff` in `f4e953f`, danach `git revert -m 1` ergibt genau den Baum von `f4e953f` (`True`).
* **Ein Paket samt allem, was danach kam (Stapel-Leiter): geprüft, exakt für 26 von 26 Paketgruppen**: der Baum entspricht jeweils genau dem Stand direkt vor dem Paket.
* **Ein einzelner Commit oder ein einzelnes Paket allein: nur eingeschränkt, das Paket-Stapel ist echt.** 25 von 125 Commits lassen sich allein sauber zurückbauen (Code-Commits: 22 von 89). Die **Laufzeitteile** (`game/`, `assets/`) allein lassen sich bei nur 5 von 21 Paketgruppen mit Spielanteil zurückbauen (AP-04, AP-15-FU, AP-20, AP-22, AP-23): bei allen anderen haben spätere Pakete dieselben Spieldateien weitergeführt (vor allem `vfx.json`/`vfx.lua`, `devcap.lua`, `effects.lua`). Der geprüfte Weg für ein einzelnes Paket ist die Leiter (Abschnitt 3). Ob ein zurückgebauter Stand die Tests besteht, ist **nicht geprüft** (`NOT TESTED`, Abschnitt 6).
* **Die Entwicklungsschalter (`racing.cap_*`) sind kein Rückbau für Spieler**: `dev_config` liefert in einem Release den Standardwert (`game/core/build_info.lua`).

## 2. Gesamt-Rollback

### 2.1 Vor der Integration

Der Zweig `sprint3-particle-fx-living-tracks` liegt lokal (und bis AP-05 auf `origin`). `main` und `demo` sind unverändert (`f4e953f`). Verwerfen heißt: den Zweig nicht integrieren; `main` bleibt, wie es ist. Was außerhalb des Repositorys entstand (`build/`, Videos, Memory), gehört nicht dazu.

### 2.2 Nach einer Integration ohne Merge-Commit (Fast-Forward)

`main` ist ein Vorfahr des Zweigs, ein Fast-Forward ist möglich. Zurück auf den Stand `f4e953f` (getestet, ergibt exakt dessen Baum):

```
git revert --no-commit $(git rev-list f4e953f..HEAD)     # neueste zuerst, wie getestet
git commit -m "Revert Sprint 3 (AP-01 bis AP-24)"
```

### 2.3 Nach einer Integration mit Merge-Commit (`--no-ff`)

Ein einziger Rückbaupunkt (getestet, ergibt exakt den Baum von `f4e953f`):

```
git revert -m 1 <Merge-Commit>
```

Welche der beiden Formen gewählt wird, entscheidet der Auftraggeber; der Merge-Commit macht den Gesamt-Rollback zu **einem** Befehl.

## 3. Rollback-Leiter: ein Paket samt allem Späteren

Für jede Paketgruppe: alle Commits vom Kopf bis zum ersten Commit des Pakets, neueste zuerst (Dokumentations-Commits eingeschlossen). Getestet ist, dass der Rückbau **ohne Konflikt** anwendbar ist und der Baum **genau** dem Stand direkt vor dem Paket entspricht.

```
git revert --no-commit $(git rev-list <erster Commit>^..HEAD)
git commit -m "Revert Sprint 3 ab <Paket>"
```

| Paket (Gruppe) | erster Commit | Commits zurückzubauen | Baum = Stand davor | Stand davor |
|---|---|---|---|---|
| AP-01 | `9a365d7` | 125 | ja | `f4e953f` |
| AP-02 | `f251d59` | 124 | ja | `9a365d7` |
| AP-03 | `230e8d5` | 123 | ja | `f251d59` |
| AP-04 | `ccc18da` | 120 | ja | `ac8b7e5` |
| AP-05 | `df5fb6d` | 117 | ja | `b7c4456` |
| AP-06 | `97cf8e9` | 112 | ja | `2f8da7d` |
| AP-07 | `758cbae` | 107 | ja | `cd2cbc5` |
| AP-08 | `913cfb2` | 103 | ja | `9093a1c` |
| AP-09 | `74e255d` | 94 | ja | `2ff765c` |
| AP-10 | `fdb30f4` | 81 | ja | `316b50a` |
| AP-11 | `75540cd` | 77 | ja | `18e92e3` |
| AP-12 | `744438c` | 73 | ja | `264210e` |
| AP-13 | `6793342` | 69 | ja | `f6f19e6` |
| AP-14 | `65c423f` | 65 | ja | `b97423f` |
| AP-15 | `d3ce638` | 61 | ja | `546965a` |
| AP-16 | `414e98a` | 57 | ja | `87414e8` |
| AP-15-FU | `75316ac` | 53 | ja | `b06d232` |
| AP-16-FU | `5370c1f` | 51 | ja | `9ec5c0b` |
| AP-17 | `6f3faf4` | 44 | ja | `4e6f89f` |
| AP-18 | `ad2e0c3` | 40 | ja | `68a0004` |
| AP-19 | `d6607c4` | 35 | ja | `cea8641` |
| AP-20 | `426d91e` | 30 | ja | `9c4c252` |
| AP-21 | `9d9eb50` | 25 | ja | `dda3dcc` |
| AP-22 | `7fd56fc` | 22 | ja | `0f7c292` |
| AP-23 | `fcd3315` | 18 | ja | `22bdc7d` |
| AP-24 | `899e0f6` | 3 | ja | `314fa50` |

(`-FU` bezeichnet die Folgeaufträge, die ein Paket nachträglich ergänzten: `AP-15-FU` das weichere Dampfstrahl-Modell, `AP-16-FU` Dampfpuff und Fallblock-Staub.)

## 4. Ein Paket allein (nur seine Nicht-Dokumentations-Commits)

Zwei Fragen je Paket, beide auf dem Endstand und ohne die Dokumentations-Commits:

1. **Alle Dateien** (`alone`): lassen sich die Code-, Test- und Werkzeug-Commits des Pakets zusammen mit `git revert` sauber zurückbauen? `git revert` bricht beim **ersten** Konflikt ab; die Spalte nennt nur dessen Dateien, nicht alle, die kollidieren würden.
2. **Nur die Laufzeitdateien** (`runtime`): lassen sich die Teile dieser Commits in `game/`, `assets/` und `game.project` (was das laufende Spiel ausmacht) allein rückwärts anwenden, während Tests und Werkzeuge stehen bleiben? Das ist der Rückbau, den ein Spieler bemerken würde. Ein Patch, der nicht mehr passt, gilt als Konflikt (kein 3-Wege-Merge); genannt sind der erste scheiternde Commit und die Dateien seines Patches. Die Tests und Werkzeuge des Pakets zeigten danach ins Leere (Abschnitt 6).

| Paket | Code-Commits (neueste zuerst) | alle Dateien allein | erster Konflikt (Dateien) | nur Laufzeitdateien allein | Laufzeit: gescheiterter Commit und Dateien | mitzunehmen, damit alle Dateien zurückgehen |
|---|---|---|---|---|---|---|
| AP-03 | `0f2c73e`, `230e8d5` | nein | `tools/vfx_baseline.py` | keine Spieldatei | – | 1 Pakete (1 Commits) |
| AP-04 | `8035585`, `ccc18da` | ja | – | ja (1 Patches) | – | – |
| AP-05 | `c62a707`, `ea3c5ad`, `dbb8a76`, `df5fb6d` | nein | `game/main/render_benchmark.lua` | nein | `dbb8a76`: `game/main/render_benchmark.lua` | 19 Pakete (47 Commits) |
| AP-06 | `537ddcc`, `2fd1c98`, `b8f7dbf`, `97cf8e9` | nein | `tests/vfx_events.lua` | nein | `b8f7dbf`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/feedback/gate.lua` | 19 Pakete (64 Commits) |
| AP-07 | `7656b21`, `09c8f1f`, `758cbae` | nein | `tools/vfx_drift_capture.py` | nein | `09c8f1f`: `game/render/tyre_smoke.lua`, `game/render/wx_smoke.material`, `game/render/wx_smoke.vp` | 14 Pakete (24 Commits) |
| AP-08 | `2ff765c`, `575dea3`, `3cb2d45`, `fd99b43`, `91bd202`, `8753f41`, `c7aa3f0`, `913cfb2` | nein | `tools/vfx_surface_capture.py` | nein | `575dea3`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/racers/tyres.lua`, `game/core/track/material.lua` | 15 Pakete (40 Commits) |
| AP-09 | `d5f5aa6`, `358958d`, `e7a1e0b`, `0f933bb`, `2f1736a`, `73398f6`, `84c5fce`, `2450157`, `1a9c0f6`, `74e255d` | nein | `tools/vfx_rewind_capture.py`, `tools/vfx_surface_capture.py` | nein | `e7a1e0b`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/feedback/effects.lua`, `game/core/feedback/hits.lua`, `game/main/bootstrap.script`, `game/main/devcap.lua` | 16 Pakete (49 Commits) |
| AP-10 | `0063318`, `3c774a3`, `fdb30f4` | nein | `tools/vfx_surface_bench.lua` | nein | `fdb30f4`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/feedback/effects.lua`, `game/core/feedback/hits.lua`, `game/core/feedback/jumps.lua`, `game/core/racers/tyres.lua`, `game/main/devcap.lua`, `game/render/tyre_smoke.lua` | 14 Pakete (38 Commits) |
| AP-11 | `2bebe85`, `aa3ad3e`, `75540cd` | nein | `tools/vfx_surface_bench.lua` | nein | `75540cd`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/feedback/effects.lua`, `game/core/feedback/gate.lua`, `game/core/feedback/hits.lua`, `game/core/feedback/jumps.lua`, `game/main/devcap.lua`, `game/render/tyre_smoke.lua` | 13 Pakete (35 Commits) |
| AP-12 | `2981f55`, `2f511f8`, `744438c` | nein | `tools/vfx_surface_bench.lua` | nein | `744438c`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/audio/presentation.lua`, `game/core/environment/cheer.lua`, `game/core/environment/life.lua`, `game/core/feedback/effects.lua`, `game/main/devcap.lua` | 12 Pakete (32 Commits) |
| AP-13 | `eb997a1`, `07301a4`, `6793342` | nein | `tools/vfx_razor_ab.py`, `tools/vfx_razor_look.py`, `tools/vfx_surface_bench.lua` | nein | `6793342`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/cheer.lua`, `game/core/feedback/effects.lua`, `game/core/feedback/strikes.lua`, `game/main/devcap.lua` | 11 Pakete (29 Commits) |
| AP-14 | `925b21c`, `4975cfc`, `65c423f` | nein | `tools/vfx_surface_bench.lua` | nein | `65c423f`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/depth.lua`, `game/core/environment/fx.lua`, `game/core/environment/life.lua`, `game/main/bootstrap.script`, `game/main/devcap.lua`, `game/render/lighting.lua` | 10 Pakete (26 Commits) |
| AP-15 | `852ccda`, `e090a32`, `d3ce638` | nein | `tools/vfx_razor_ab.py`, `tools/vfx_surface_bench.lua` | nein | `d3ce638`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/fx.lua`, `game/core/environment/steam.lua`, `game/core/feedback/strikes.lua`, `game/main/bootstrap.script`, `game/main/devcap.lua` | 9 Pakete (22 Commits) |
| AP-15-FU | `75316ac` | ja | – | ja (1 Patches) | – | – |
| AP-16 | `11bc098`, `0a82422`, `414e98a` | nein | `tools/vfx_razor_ab.py`, `tools/vfx_surface_bench.lua` | nein | `414e98a`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/steam.lua`, `game/core/feedback/strikes.lua` | 8 Pakete (20 Commits) |
| AP-16-FU | `abde257`, `51ba098`, `7b7abfc`, `3a20f63`, `5370c1f` | nein | `tools/vfx_razor_ab.py` | nein | `5370c1f`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/fx.lua` | 7 Pakete (15 Commits) |
| AP-17 | `2a8527e`, `ca7acbb`, `6f3faf4` | nein | `tools/vfx_razor_ab.py`, `tools/vfx_surface_bench.lua` | nein | `6f3faf4`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/audio/presentation.lua`, `game/core/environment/cheer.lua`, `game/core/environment/crowd.lua`, `game/core/environment/life.lua`, `game/main/devcap.lua` | 6 Pakete (12 Commits) |
| AP-18 | `c471c2d`, `9a041b8`, `aff9723`, `ad2e0c3` | nein | `tests/test_validate_suite.py`, `tests/test_vfx_stage.py`, `tools/validation/lua_modules.py` | nein | `aff9723`: `game/content/foundation/vfx.json`, `game/content/foundation/vfx.lua`, `game/core/environment/cheer.lua`, `game/core/environment/crowd.lua`, `game/core/environment/life.lua`, `game/core/environment/passes.lua`, `game/main/devcap.lua` | 5 Pakete (9 Commits) |
| AP-19 | `364b7b1`, `b182392`, `e61d457`, `d6607c4` | nein | `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | nein | `e61d457`: `game/main/devcap.lua`, `game/main/render_benchmark.lua` | 4 Pakete (6 Commits) |
| AP-20 | `fa1993f`, `b11e5ba`, `9d0c8c9`, `426d91e` | nein | `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | ja (2 Patches) | – | 3 Pakete (3 Commits) |
| AP-21 | `fb25982`, `9d9eb50` | nein | `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | keine Spieldatei | – | 2 Pakete (2 Commits) |
| AP-22 | `31579f3`, `7fa91b4`, `7fd56fc` | nein | `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | ja (1 Patches) | – | 1 Pakete (1 Commits) |
| AP-23 | `3725629`, `c0fb25f`, `8844e08`, `43e7af2`, `149353a`, `fcd3315` | nein | `tests/test_vfx_soak.py` | ja (2 Patches) | – | 1 Pakete (3 Commits) |
| AP-24 | `b9e0073`, `193d86d`, `899e0f6` | ja | – | keine Spieldatei | – | – |

**Alle Dateien:** allein sauber rückbaubar sind AP-04, AP-15-FU, AP-24.

**Nur Laufzeitdateien:** 21 der 24 Paketgruppen ändern Dateien in `game/`, `assets/` oder `game.project`. Die Laufzeitteile von **5** davon lassen sich allein zurückbauen (AP-04, AP-15-FU, AP-20, AP-22, AP-23). Bei **16** haben spätere Pakete **dieselben Spieldateien weiter geändert**, der Rückbau allein passt nicht mehr (AP-05, AP-06, AP-07, AP-08, AP-09, AP-10, AP-11, AP-12, AP-13, AP-14, AP-15, AP-16, AP-16-FU, AP-17, AP-18, AP-19). Die Pakete bauen also in den **Spieldateien** aufeinander auf, am häufigsten in `game/content/foundation/vfx.json` und der daraus erzeugten `vfx.lua` (jedes Paket hat Profile angehängt), `game/main/devcap.lua`, `game/core/feedback/effects.lua`.

Die am häufigsten kollidierenden Spieldateien (Zahl der Pakete, deren Rückbau dort scheitert): `game/content/foundation/vfx.json` (13), `game/content/foundation/vfx.lua` (13), `game/main/devcap.lua` (10), `game/core/feedback/effects.lua` (5), `game/core/environment/cheer.lua` (4), `game/core/environment/life.lua` (4), `game/render/tyre_smoke.lua` (3), `game/core/feedback/hits.lua` (3).

**Folge:** für ein Paket ist **die Leiter** (Abschnitt 3) der geprüfte Weg; ein Herausziehen einzelner Pakete aus der Mitte erfordert Handarbeit in diesen Dateien (Zeilen des Pakets entfernen, alles prüfen). Diesen Handweg habe ich **nicht** ausprobiert (`NOT TESTED`).

### Einzelne Commits

Von 125 Commits lassen sich allein sauber zurückbauen: **25** (Code: 22, Dokumentation: 3); mit Konflikt: **100** (Code: 67, Dokumentation: 33). Die Liste je Commit steht in `integration/rollback.json` (`single.commits`).

## 5. Was ein Rollback außer Code berührt

| Gegenstand | Wirkung des Rückbaus |
|---|---|
| `assets/processed/metal/tf-steam-jet.glb`, `assets/licenses/registry.json`, `assets/blender/metal/README.md` | kehren mit dem Rückbau von `75316ac` (AP-15-FU) zum Stand vor Sprint 3 zurück; die Metal-Assets von Sprint 1 sind sonst nicht berührt |
| Rennkollektionen, Generator (`presentation_assets.py`) | unverändert: es gibt nichts neu zu erzeugen |
| `game.project`, Limits | unverändert: nichts zurückzunehmen |
| `game/core/track/material.lua` (neu), `game/core/audio/presentation.lua`, `game/core/kart/body.script` | der Gesamt-Rollback entfernt die Datei bzw. stellt die Zeilen wieder her (der Baum ist exakt der von `f4e953f`); ein Teil-Rollback von AP-08 oder AP-09 betrifft sie |
| Entwicklungsschalter `racing.cap_*`, Zeile `FX_BUS` in `render_benchmark.lua` | nur in Entwicklungs-Builds wirksam; im Release ohne Wirkung |
| Spielstände, Einstellungen | keine neue Einstellung und kein neues Speicherfeld (die Freigabe F-06 der Liste von AP-01 wurde nie ausgelöst) |
| `build/`, Memory, Videos | nicht Teil des Repositorys; bleiben liegen |

## 6. Was nicht geprüft ist

* **Verhalten nach einem Teil-Rollback** (`./tools/validate`, Build, Smoke auf dem zurückgebauten Stand): `NOT TESTED`. Beim **Gesamt-Rollback** ist der Baum identisch mit `f4e953f`, dem Stand, der in AP-22 und AP-23 gebaut und in mehreren Engine-Läufen gefahren wurde (`build/ap22/before`: Langzeitpläne `same`, `repeat`, `snow`, Audio-Smoke).
* **Handweg** zum Herausziehen eines Pakets aus der Mitte (Abschnitt 4): `NOT TESTED`.
* **Rückbau nach weiteren Commits anderer Sprints** auf `main`: nicht prüfbar, solange es keine gibt (`main` steht auf `f4e953f`); dann muss die Probe (`tools/vfx_integration_report.py rollback --base main --head <Zweig>`) wiederholt werden.

## 7. Befehle (Wiederholung der Probe)

```
python3 tools/vfx_integration_report.py commits   --out build/ap24/commits.json
python3 tools/vfx_integration_report.py ownership --out build/ap24/ownership.json
python3 tools/vfx_integration_report.py rollback  --out build/ap24/rollback.json     # etwa zwei Minuten, Scratch-Klon in /tmp
python3 -m unittest tests.test_vfx_integration                                       # 20 Tests, 20 Mutationen gefangen
```

## Anhang A: Commitliste (alle 125 Commits, älteste zuerst)

„allein rückbaubar“ = `git revert` dieses einen Commits auf dem Endstand ohne Konflikt (die Probe läuft über `b9e0073`, jeder spätere Commit fehlt deshalb in dieser Spalte: `–`).

| Commit | Paket | Art | Dateien | allein rückbaubar | Betreff (gekürzt) |
|---|---|---|---|---|---|
| `9a365d7` | AP-01 | Doku | 1 | ja | Sprint 3 AP-01: repository check and guardrails (docs only) |
| `f251d59` | AP-02 | Doku | 1 | nein | Sprint 3 AP-02: VFX and render inventory (docs only) |
| `230e8d5` | AP-03 | Code | 1 | nein | Sprint 3 AP-03: baseline runner for stills, profiler frames, load time and frame times |
| `0f2c73e` | AP-03 | Code | 1 | nein | Sprint 3 AP-03: baseline runner fixes found while measuring |
| `ac8b7e5` | AP-03 | Doku | 105 | ja | Sprint 3 AP-03: performance baseline, image references and capacity overview |
| `ccc18da` | AP-04 | Code | 2 | ja | Sprint 3 AP-04: compact colour vertex attribute for the particle materials |
| `8035585` | AP-04 | Code | 9 | ja | Sprint 3 AP-04: particle material A/B probe |
| `b7c4456` | AP-04 | Doku | 20 | nein | Sprint 3 AP-04: particle material matrix, findings and probe results |
| `df5fb6d` | AP-05 | Code | 1 | nein | Sprint 3 AP-05: world particle effects: no second instance over a dying one, clear on a focus cut |
| `dbb8a76` | AP-05 | Code | 1 | nein | Sprint 3 AP-05: opt-in FX census for the development profiler |
| `ea3c5ad` | AP-05 | Code | 2 | ja | Sprint 3 AP-05: regression tests for the particle lifecycle |
| `c62a707` | AP-05 | Code | 13 | ja | Sprint 3 AP-05: lifecycle probe, engine run driver, report and simulation tools |
| `2f8da7d` | AP-05 | Doku | 11 | nein | Sprint 3 AP-05: lifecycle table, findings, measurements and regression test list |
| `97cf8e9` | AP-06 | Code | 1 | nein | Sprint 3 AP-06: effects feedback binds one listener set per bus |
| `b8f7dbf` | AP-06 | Code | 3 | nein | Sprint 3 AP-06: VFX event profiles and the cue gate over the existing race bus |
| `2fd1c98` | AP-06 | Code | 2 | nein | Sprint 3 AP-06: tests for event duplicates, missing data, listener sets and decoupling |
| `537ddcc` | AP-06 | Code | 3 | ja | Sprint 3 AP-06: race bus census tool and its 200 s results on five tracks |
| `cd2cbc5` | AP-06 | Doku | 2 | nein | Sprint 3 AP-06: VFX event architecture document and regression test list |
| `758cbae` | AP-07 | Code | 2 | nein | Sprint 3 AP-07: drift smoke follows the slide and the boost tier, with a trail of its own smoke |
| `09c8f1f` | AP-07 | Code | 3 | nein | Sprint 3 AP-07: a smoke puff takes the smoke its wheel made when the puff was emitted |
| `7656b21` | AP-07 | Code | 5 | nein | Sprint 3 AP-07: drift census, shader simulation, CPU bench and engine drift capture tools |
| `9093a1c` | AP-07 | Doku | 6 | nein | Sprint 3 AP-07: driving effects document (drift section), before/after images, regression list |
| `913cfb2` | AP-08 | Code | 3 | nein | Sprint 3 AP-08: shared trail module, generic dust beside the road, ground height trail |
| `c7aa3f0` | AP-08 | Code | 8 | nein | Sprint 3 AP-08: tan dust in the smoke field, spray and smoke born with the value and the ground of their emission |
| `8753f41` | AP-08 | Code | 4 | nein | Sprint 3 AP-08: surface census, local weather census, CPU bench and engine surface capture tools |
| `4159aea` | AP-08 | Doku | 10 | nein | Sprint 3 AP-08: surfaces and tyre particles section, before/after images, regression list |
| `91bd202` | AP-08 | Code | 6 | nein | Sprint 3 AP-08: track material (asphalt, pit, route, metal, kerb, deck, ground), read-only |
| `fd99b43` | AP-08 | Code | 5 | nein | Sprint 3 AP-08: dust only on the ground material, in the colour of the track's floor |
| `3cb2d45` | AP-08 | Code | 8 | nein | Sprint 3 AP-08: material section, material probes before/after, doc corrections |
| `575dea3` | AP-08 | Code | 7 | nein | Sprint 3 AP-08: shoulder deck throws a light grit (45 %), dust design data in vfx.json |
| `2ff765c` | AP-08 | Code | 6 | nein | Sprint 3 AP-08: material decisions documented, Frostfire/deck/Cathedral probe images, capture tool labels |
| `74e255d` | AP-09 | Code | 6 | nein | Sprint 3 AP-09: contact sparks for hard hits, scrapes and hard landings from the existing spark pool |
| `1a9c0f6` | AP-09 | Code | 5 | nein | Sprint 3 AP-09: spark tests against the real contact resolver, tracks and pool, plus the race-unchanged proof |
| `2450157` | AP-09 | Code | 4 | nein | Sprint 3 AP-09: spark census, spark capture scenarios with two-point clock calibration, CPU bench cases |
| `c949d8a` | AP-09 | Doku | 7 | nein | Sprint 3 AP-09: sparks section (triggers, fallbacks, measurements), contact images, regression list |
| `84c5fce` | AP-09 | Code | 1 | ja | Sprint 3 AP-09: wall events carry the contact point and the normal (additive payload fields only) |
| `73398f6` | AP-09 | Code | 6 | nein | Sprint 3 AP-09: real contact data, wall material (chips of stone and ice), metal-route colour at walls, sparks in the  |
| `2f1736a` | AP-09 | Code | 2 | nein | Sprint 3 AP-09: tests for the real contact, wall materials, chips and the playback derivation |
| `0f933bb` | AP-09 | Code | 1 | ja | Sprint 3 AP-09: capture scenarios for the ice and stone walls |
| `1a66500` | AP-09 | Doku | 6 | nein | Sprint 3 AP-09: follow-up documented: contact data, wall materials, chips, playback, physics-unchanged evidence |
| `e7a1e0b` | AP-09 | Code | 6 | nein | Sprint 3 AP-09: contact sparks that glow, stretch and cool; tumbling chips; fix false wall contacts in the Riff Rewind |
| `358958d` | AP-09 | Code | 2 | ja | Sprint 3 AP-09: tests for the spark look, walls without a roadside barrier, a four-kart pile-up and the playback false |
| `d5f5aa6` | AP-09 | Code | 4 | nein | Sprint 3 AP-09: tools: wall captures on all five tracks, co-op and OpenGL, the Riff Rewind playback in the engine, GPU |
| `316b50a` | AP-09 | Doku | 12 | nein | Sprint 3 AP-09: documentation of the new look, the closed open points, the playback in the engine, GPU cost and the co |
| `fdb30f4` | AP-10 | Code | 8 | nein | Sprint 3 AP-10: take-off kick and touch-down puff of the ramp jumps, in the tyre smoke field |
| `3c774a3` | AP-10 | Code | 6 | nein | Sprint 3 AP-10: tests for the jump puffs, the silent squeal, the clean flight and the unchanged flight path |
| `0063318` | AP-10 | Code | 5 | nein | Sprint 3 AP-10: tools: jump census, controlled jump captures on all five tracks, puff benchmark |
| `18e92e3` | AP-10 | Doku | 12 | nein | Sprint 3 AP-10: documentation: jump events and sites per track, the puffs, before/after pictures, tests |
| `75540cd` | AP-11 | Code | 8 | nein | Sprint 3 AP-11: twelve-driver effect priorities: a rank per kart, room held back in the gate, a pool that respects the |
| `aa3ad3e` | AP-11 | Code | 6 | nein | Sprint 3 AP-11: tests for the rank, the reserved room, the rank-aware pool, the continuous twelve-kart smoke picture a |
| `2bebe85` | AP-11 | Code | 2 | nein | Sprint 3 AP-11: tools: dense-field census in the real engine, CPU benchmark of the rank |
| `264210e` | AP-11 | Doku | 8 | nein | Sprint 3 AP-11: documentation: priorities and capacity report, before/after, visibility and leak checks, raw census da |
| `744438c` | AP-12 | Code | 7 | nein | Sprint 3 AP-12: Iron Chorus arena atmosphere: a swell on GO, last lap and flag that crowd, flame towers and emissive a |
| `2f511f8` | AP-12 | Code | 4 | nein | Sprint 3 AP-12: tests for the arena swell, the confetti, the unchanged beat pulse and a real twelve-kart race with and |
| `2981f55` | AP-12 | Code | 4 | nein | Sprint 3 AP-12: tools: same-build A/B films of start and finish, stills of all moments, music tempo against the visual |
| `f6f19e6` | AP-12 | Doku | 8 | nein | Sprint 3 AP-12: documentation: Iron Chorus effect profile and report, tempo measurement, A/B pictures, tests, limits a |
| `6793342` | AP-13 | Code | 6 | nein | Sprint 3 AP-13: Razorline Riot controlled intensity: sparks where a press ram lands (race-clock cycle, spark pool, cue |
| `07301a4` | AP-13 | Code | 7 | nein | Sprint 3 AP-13: tests for the press strikes, the route landing swell, the polled gate source and a real twelve-kart ra |
| `eb997a1` | AP-13 | Code | 3 | nein | Sprint 3 AP-13: tools: same-build A/B films of press strikes and the swell, stills at the problem spots by lap metre,  |
| `b97423f` | AP-13 | Doku | 9 | nein | Sprint 3 AP-13: documentation: Razorline Riot profile and report, problem spots, A/B pictures, measured first version  |
| `65c423f` | AP-14 | Code | 10 | nein | Sprint 3 AP-14: Into the Cathedral monumental depth: warm ember motes high over the road (existing ember effect, same  |
| `4975cfc` | AP-14 | Code | 6 | nein | Sprint 3 AP-14: tests for the Cathedral motes and light pools: data, clearance to hazards and ramps, resolving, extra  |
| `925b21c` | AP-14 | Code | 3 | nein | Sprint 3 AP-14: tools: same-build off/on stills by lap metre for any track and both target sizes, off/on montage with  |
| `546965a` | AP-14 | Doku | 10 | nein | Sprint 3 AP-14: documentation: Into the Cathedral profile and report, off/on pictures in 1280x720 and 1280x800, depth  |
| `d3ce638` | AP-15 | Code | 9 | nein | Sprint 3 AP-15: Thunderforge forge, sparks, steam: sparks where a steel hammer lands (strikes with hazard ids) and one |
| `e090a32` | AP-15 | Code | 8 | nein | Sprint 3 AP-15: tests for the hammer sparks and the vent puffs: data, hazard cycle edge, resolving, clearance to reada |
| `852ccda` | AP-15 | Code | 3 | nein | Sprint 3 AP-15: tools: same-build films of the hammer and the vents in both target sizes, aligned by the HUD clock, pa |
| `87414e8` | AP-15 | Doku | 9 | nein | Sprint 3 AP-15: documentation: Thunderforge profile and report, hammer and vent films in 1280x720 and 1280x800, census |
| `414e98a` | AP-16 | Code | 5 | nein | Sprint 3 AP-16: Frostfire Run, ice meets fire without a new limit: chips of ice where a falling shelf lands (strikes w |
| `0a82422` | AP-16 | Code | 8 | nein | Sprint 3 AP-16: tests for the ice chips and the ash puffs: data, hazard cycle, own stack on the hazard's side, clearan |
| `11bc098` | AP-16 | Code | 2 | nein | Sprint 3 AP-16: tools: same-build films of the ice fall and the lava vents in both target sizes and with the weather s |
| `b06d232` | AP-16 | Doku | 17 | nein | Sprint 3 AP-16: documentation: Frostfire Run profile and report, limit table before and after with Imani and twelve dr |
| `75316ac` | AP-15-FU | Code | 3 | ja | Sprint 3 follow-up to AP-15/AP-16 (owner approval): softer steam jet model tf-steam-jet shared by Thunderforge and Fro |
| `9ec5c0b` | AP-15-FU | Doku | 6 | nein | Sprint 3 follow-up to AP-15/AP-16: documentation: section 4.12 on the softer steam jet model, before and after picture |
| `5370c1f` | AP-16-FU | Code | 3 | nein | Sprint 3 follow-up to AP-16 (owner: "ja mach das"): the pale steam puff is back on Frostfire Run, and every puff objec |
| `3a20f63` | AP-16-FU | Code | 4 | nein | Sprint 3 follow-up to AP-16: tests for the four Frostfire puffs and for the turn to face the kart before the play (Lua |
| `8ac1d06` | AP-16-FU | Doku | 11 | nein | Sprint 3 follow-up to AP-16: documentation: the steam puff back with its real cause (sprite orientation) corrected in  |
| `7b7abfc` | AP-16-FU | Code | 1 | ja | Sprint 3 follow-up 2 to AP-16 (owner: "ja mach das"): the dust of the falling blocks (Cathedral, Thunderforge, Frostfi |
| `51ba098` | AP-16-FU | Code | 6 | nein | Sprint 3 follow-up 2 to AP-16: tests for the turned fall dust (real life.lua, three tracks, mutation-checked) and for  |
| `abde257` | AP-16-FU | Code | 1 | nein | Sprint 3 follow-up 2 to AP-16: tools: film scenes fall_ice, fall_rock and fall_ruin with a same-build off column (raci |
| `4e6f89f` | AP-16-FU | Doku | 7 | nein | Sprint 3 follow-up 2 to AP-16: documentation: section 5.12 on the steam puff in snow (AUTO pressure sheds it, fixed ME |
| `6f3faf4` | AP-17 | Code | 7 | nein | Sprint 3 AP-17: group reactions of the crowd: the tribunes answer start, last lap, flag, pass and landing by group (ar |
| `ca7acbb` | AP-17 | Code | 11 | nein | Sprint 3 AP-17: tests for the group reactions of the crowd (2005 checks against the real life.step and the real blocks |
| `2a8527e` | AP-17 | Code | 3 | nein | Sprint 3 AP-17: tools: crowd lift probe in pixels, CPU bench block, film scenes crowd_go, crowd_pass and crowd_finish  |
| `68a0004` | AP-17 | Doku | 16 | nein | Sprint 3 AP-17: documentation: 05-crowd-and-event-reactions.md (group control, triggers, interval and load limits, evi |
| `ad2e0c3` | AP-18 | Code | 2 | nein | Sprint 3 AP-18: fix: a native animation without music_gain is no longer cancelled and restarted whenever the quantized |
| `aff9723` | AP-18 | Code | 7 | nein | Sprint 3 AP-18: stage light and banners answer the race: the swell on all five tracks, a small swell for a pass, the b |
| `9a041b8` | AP-18 | Code | 14 | nein | Sprint 3 AP-18: tests for the stage light and banners (766 checks against the real cheer, passes, life and the real ba |
| `c471c2d` | AP-18 | Code | 4 | ja | Sprint 3 AP-18: tools: banner sway analysis from the engine's CAPSWAY lines (flags a jump), luminance with against wit |
| `cea8641` | AP-18 | Doku | 33 | nein | Sprint 3 AP-18: documentation: chapter 13 of 05-crowd-and-event-reactions.md (inventory of the stage light and banners |
| `d6607c4` | AP-19 | Code | 3 | nein | Sprint 3 AP-19: visibility LOD of the scenery: the props no longer pop out at the edge of their reach (a 30 m band wit |
| `e61d457` | AP-19 | Code | 2 | nein | Sprint 3 AP-19: development-only switches: racing.profile_static (the frozen start grid), racing.profile_at (profile d |
| `b182392` | AP-19 | Code | 4 | nein | Sprint 3 AP-19: tests for the visibility LOD (274 checks against the real life.step, the real entries of the five trac |
| `364b7b1` | AP-19 | Code | 3 | ja | Sprint 3 AP-19: tools: the cost of every effect group from the engine's own profiler (arms: one group off in the same  |
| `9c4c252` | AP-19 | Doku | 8 | nein | Sprint 3 AP-19: documentation: 08-lod-and-budgets.md (the measured cost of every effect group, the existing LOD, the A |
| `426d91e` | AP-20 | Code | 10 | ja | Sprint 3 AP-20: the effects follow the accessibility settings of Sprint 2 through one adapter (no new option, no menu, |
| `9d0c8c9` | AP-20 | Code | 1 | ja | Sprint 3 AP-20: development-only probe CAPCOMFORT (racing.cap_comfort=1): what the settings really do to the bolts, th |
| `b11e5ba` | AP-20 | Code | 9 | nein | Sprint 3 AP-20: tests for the accessibility adapter (210 checks against the real adapter, preferences, gate profiles a |
| `fa1993f` | AP-20 | Code | 1 | ja | Sprint 3 AP-20: tools: tools/vfx_comfort_probe.py reads the CAPCOMFORT lines of standard and reduced engine runs side  |
| `dda3dcc` | AP-20 | Doku | 10 | nein | Sprint 3 AP-20: documentation: 07-accessibility.md (settings inventory of Sprint 2, adapter API with defaults and fall |
| `9d9eb50` | AP-21 | Code | 4 | ja | Sprint 3 AP-21: tools: the census of the track data against the places a player has to read (pit mouth and exit, jumps |
| `fb25982` | AP-21 | Code | 4 | nein | Sprint 3 AP-21: tests for the visibility of the five tracks (227 checks against the real track and life data: nothing  |
| `0f7c292` | AP-21 | Doku | 38 | nein | Sprint 3 AP-21: documentation: 07-accessibility.md part 2 (the visibility matrix of the five tracks at 1280x720 and 12 |
| `7fd56fc` | AP-22 | Code | 1 | ja | Sprint 3 AP-22: development module render_benchmark.lua: additive result fields (frames over 20/25/33.4 ms, p99.9, the |
| `7fa91b4` | AP-22 | Code | 2 | ja | Sprint 3 AP-22: tools: before/after A/B on two game trees with the same engine (interleaved, paired, Radeon proof, Rad |
| `31579f3` | AP-22 | Code | 4 | nein | Sprint 3 AP-22: tests: the benchmark result fields (26 checks against the real module, 11 mutations caught) and the be |
| `22bdc7d` | AP-22 | Doku | 37 | nein | Sprint 3 AP-22: documentation: 09-performance.md (before f4e953f against after, eleven scenarios, 239 accepted runs on |
| `fcd3315` | AP-23 | Code | 4 | ja | Sprint 3 AP-23: fix: the arena swell (cheer.lua) no longer reads laps in a Riff Rewind playback |
| `149353a` | AP-23 | Code | 7 | nein | Sprint 3 AP-23: tools and tests: the gameplay freeze (hash of the whole race state, engine A/B against an A/A control) |
| `08659f8` | AP-23 | Doku | 42 | nein | Sprint 3 AP-23: documentation: 10-regression-tests.md part A (the long run and the full VFX regression: method and rul |
| `59c0b40` | AP-23 | Doku | 9 | nein | Sprint 3 AP-23: documentation: F-02 classified by the replicate runs (five `same` runs: baseline x3, HEAD x2; the spre |
| `e18db5b` | AP-23 | Doku | 8 | nein | Sprint 3 AP-23: documentation: the complete standard plan (10 of 10 cycles, two full races with podium, RETRY from the |
| `43e7af2` | AP-23 | Code | 2 | nein | Sprint 3 AP-23: tools and tests: rule R8b of the soak report (inside ONE pause the effects of two census samples never |
| `ae514f8` | AP-23 | Doku | 43 | nein | Sprint 3 AP-23: documentation: the twelve single-driver sessions (11 PASS, 1 R8 failure explained as a measurement art |
| `8844e08` | AP-23 | Code | 2 | nein | Sprint 3 AP-23: tools: the Riff Rewind capture restricts the Vulkan loader to the Radeon driver like the soak and free |
| `97e68ae` | AP-23 | Doku | 3 | nein | Sprint 3 AP-23: documentation: third HEAD replicate of the ten-visit run (same-3b PASS): baseline and HEAD now three r |
| `e266062` | AP-23 | Doku | 3 | nein | Sprint 3 AP-23: documentation: the Riff Rewind playback confirmed in the engine after the fix F-01 (Razorline Riot 0 i |
| `57c1d67` | AP-23 | Doku | 3 | nein | Sprint 3 AP-23: documentation: the gameplay freeze repeated at the final state after the fix F-01 (10 of 10 hash compa |
| `b5a88b3` | AP-23 | Doku | 3 | nein | Sprint 3 AP-23: documentation: final state of 10-regression-tests.md part A (31 engine runs, 255 race starts, 1008 sna |
| `c0fb25f` | AP-23 | Code | 2 | ja | Sprint 3 AP-23: tools: the soak driver waits for the first view of the track stage and lets it settle before its first |
| `3725629` | AP-23 | Code | 2 | ja | Sprint 3 AP-23: tools: the soak driver takes the engine counters of the restart snapshot before the picture (a picture |
| `314fa50` | AP-23 | Doku | 17 | ja | Sprint 3 AP-23: documentation: the replicates after the reboot (snow baseline FAIL / HEAD WARN+PASS, repeat four runs: |
| `899e0f6` | AP-24 | Code | 4 | nein | Sprint 3 AP-24: tools and tests: the integration report (commits per package, ownership of every changed file against  |
| `193d86d` | AP-24 | Code | 2 | nein | Sprint 3 AP-24: tools and tests: the ownership report lists every changed file with owner, matrix row and commit count |
| `b9e0073` | AP-24 | Code | 2 | ja | Sprint 3 AP-24: tools and tests: the rollback probe also tries the runtime part of each package on its own (the parts  |
