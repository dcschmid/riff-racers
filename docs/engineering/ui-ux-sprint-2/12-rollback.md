# 12 — Rollback

Stand: 2026-11-12. Sprint 2 (Pakete 1–5) ist in `main` gemergt und gepusht (`65bdcd0`, Ausgangspunkt `406a0d0`); Sprint 2b (Branch `ui-ux-sprint-2b-open-items`, Ausgangspunkt `main @ 7b67993`) ist per Fast-Forward in `main` gemergt und gepusht (`76650ae`).
`game.project`, KI, Rivalitäten, Fahrphysik, Reifen, Boxenstrategie, Wetter, Balance, Meisterschaftsregeln, Riff Rewind, Audio, Modelle und Strecken sind unverändert
(`git diff 406a0d0 --stat -- game.project game/core/ai game/core/kart game/core/pit game/core/weather game/core/championship game/core/rewind game/core/audio` ist leer; die Datei
`game/core/preferences/*` ist Präferenzlogik, nicht Fachlogik).

## Gesamt-Rückbau

```sh
git switch main                      # der Ausgangsstand ist unverändert
git branch -D ui-ux-sprint-2         # nur wenn der Branch verworfen werden soll
```

Spielstände: keine Format- oder `VERSION`-Änderung. Der neue Anzeigewert `BORDERLESS` wird von einer älteren Version nicht gelesen und fällt dort über die Erlaubnisliste auf den
Default `FULLSCREEN` zurück (`schema.clean`): ein Downgrade verliert höchstens diese eine Einstellung.

## Rückbau je Paket

| Paket | Inhalt | Rückbau |
|---|---|---|
| 1 Audit, Tests, Werkzeuge | `docs/engineering/ui-ux-sprint-2/*`, `tests/ui_contrast.lua`, `tests/test_ui_rendered_size.py`, `tests/test_riff_window.py`, `tools/validation/ui_compare.py`, `RIFF_EXTRA_CONFIG` in `engine_args.py`, Gruppe `AV` in `perf_groups.py` | Dateien löschen; die eine Zeile `require 'tests.ui_contrast'` in `tools/validation/validate.py` entfernen |
| 2 Menü-Korrekturen | `track_select/world.lua` (A-01…A-03), `app/input_router.lua` (A-04), `main_menu/panels.lua` (A-05), `common/tokens.lua` (`text.disabled`, A-06), `settings/screen.lua` (A-07, Equalizer) | `git revert` des Commits „UI sprint 2: menu fixes"; jede Datei ist eigenständig, jede Änderung wenige Zeilen |
| 3 Fenstermanager-Fullscreen | `native/riff_window/*` (neue native Extension), `core/preferences/wm_fullscreen.lua`, `display.lua`, `schema.lua` (Wert `BORDERLESS`), `settings/model.lua`, `settings/screen.lua`, `app/controller.script` (3 Zeilen), Tests | `git revert` des Commits „Fullscreen". Ohne den Ordner `native/riff_window/` baut Defold die Engine wieder ohne Extension; `riff_window` ist dann `nil`, alle Lua-Aufrufe sind dagegen abgesichert (`wm_fullscreen.available()` = `false`) |
| 4 Vector-Font-Pilot (**in Paket 18 zurückgebaut**) | `fonts/hud_display_vector.font`, Template-Knoten in `hud.gui`, `hud/ui.lua`, `hud/w_position.lua` | `git revert`; der Pilot war standardmäßig aus (`racing.hud_vector_font` nur per Entwicklerschalter), ein Zurückdrehen änderte das gelieferte Bild nicht. Wieder einführen: den Rückbau von Paket 18 zurücknehmen (siehe unten) |

## Sprint 2b (in `main` seit `76650ae`; Rückbau per `git revert` der genannten Commits)

| Paket | Inhalt | Rückbau |
|---|---|---|
| 2b-1 HUD DETAIL | `game/ui/hud/detail.lua` (neu), `hud/present.lua` (`pit.machine`, ein Aufruf), `hud/hud.lua` (Einstellung lesen, Dev-Schalter), `hud/w_times.lua` (BEST-Zeile), `core/preferences/schema.lua` (Zeile `hud_detail`, kürzere DISPLAY-MODE-Beschreibung), `tests/hud_detail.lua`, Settings-Probe | `git revert` des Commits „package 1". Ein gespeichertes `hud_detail` wird von älteren Ständen ignoriert (unbekannter Schlüssel fällt weg, Default `FULL`); keine Schema-`VERSION` geändert |
| 2b-2 Ergebnisseite | `results/model.lua` (`gap`, `margin_row`), `results/field.lua`, `results/panels.lua`, `results/layout.lua` (`max_row`), `tests/results_model.lua` | `git revert` des Commits „package 2"; reine Präsentation der schon committeten Ergebniszeiten |
| 2b-3 Probes, Szenarien | `tools/validation/hud_shots_probe.py` (drei Szenarien), `settings_probe.py` | mit dem jeweiligen Paket zurückrollen |

Schnellster Weg zurück ohne Revert: Einstellung `HUD DETAIL` auf `FULL` (Standard) — das HUD ist dann bildidentisch zum Stand vor 2b.

## Umsetzungspaket 01 — Tokens und UI-Bausteine (Branch `ui-ux-sprint-2-package-01-design-tokens`, Ausgangspunkt `main @ 24b4d30`, gemergt in `main` @ `36a520e`)

Nur UI-Code, Tests, Probe und Dokumentation; **kein** Eingriff in `game.project`, App-Manifeste, Spiel-/KI-/Audio-/Speicherlogik. Vier Commits (Hashes im Abschlussbericht), unabhängig voneinander rückbaubar:

| Commit | Inhalt | Rückbau |
|---|---|---|
| (1/4) Messgerüst | `game/app/ui_kit_probe.lua`, 1 Zeile in `app/controller.script`, `tools/validation/ui_kit_probe.py`, Aktion `ui-kit-shots` in `tools/defold`, Platzhalter `kit_sheet.lua` | `git revert`; nur Probe-Werkzeug, kein Spielverhalten |
| (2/4) Tokens, Banner, Pilot | `common/{tokens,button_style,buttons,banner,dialog,widgets,controls,chrome,kit_sheet}.lua`, `hud/tokens.lua`, `controls/{screen,table}.lua`, `shell.gui_script`, `tests/ui_kit.lua`, `lua_modules.py`, `test_validate_suite.py` | `git revert`. Wertgleiche Token-Verschiebungen und neue Bausteine haben keinen anderen Verbraucher als den Controls-Pilot und das QA-Blatt; Controls sieht danach wieder aus wie vorher (altes `view.button`, Klartext-Warnzeile) |
| (3/4) Warn-Fixture | `game/app/ui_kit_probe.lua`, `ui_kit_probe.py` | mit (1/4) zurückrollen |
| (4/4) Dokumentation, Belege | `docs/engineering/ui-ux-sprint-2/*`, `docs/ui-*.md`, `CHANGELOG.md`, Bilder | `git revert` |

Der Branch ist per Fast-Forward in `main` gemergt und gepusht (`36a520e`); der Rückbau erfolgt daher per Revert in `main`, nicht durch Löschen des Branches:

```sh
git revert --no-commit 36a520e 906a926 25fbba1 4a6eab2 4f4a90f d469535   # in dieser Reihenfolge, neueste zuerst
git commit -m "Revert UI sprint 2 package 01"
```

Teil-Reverts sind nur in umgekehrter Reihenfolge (neueste zuerst) sinnvoll, weil jeder Commit auf dem vorigen aufbaut (das QA-Blatt aus (2/4) ersetzt den Platzhalter aus (1/4)).
Nach einem Teil-Rückbau von (2/4) muss `tests/test_validate_suite.py` wieder 105 Module zählen und `'ui_kit'` aus `tools/validation/lua_modules.py` verschwinden (der Revert tut beides in einem Schritt).
Spielstände: keine Format- oder `VERSION`-Änderung. Die lokalen Roh-Messläufe liegen unter `build/uikit-*` und `build/evidence/ui-kit/` (gitignoriert) und können gelöscht werden.

## Umsetzungspaket 02 — Controller-First-Navigation und Fokus (Branch `ui-ux-sprint-2-package-02-controller-focus`, Ausgangspunkt `main @ edeedcc`, per Fast-Forward in `main` gemergt und gepusht; der Branch wurde danach lokal und auf `origin` gelöscht)

Nur UI-/Eingabecode, Tests, Probe und Dokumentation; **kein** Eingriff in `game.project`, `game/main/controls.input_binding`, App-Manifeste, Spiel-/KI-/Audio-/Speicherlogik. Dreizehn Commits (Folgeauftrag 3: (9/10) Code und Probes, (10/10) Dokumentation; zuvor `efcae12` (1/4), `e08ac43` (2/4), `a51b7c1` (3/4), `cb33c3a` (4/4), Folgeauftrag 1: (5/6) Code und Probes, (6/6) Dokumentation, Folgeauftrag 2: (7/8) Code und Probes, (8/8) Dokumentation, dazu drei kleine Dokumentations-Korrekturen zum Branch-Stand; Hashes mit `git log edeedcc..main --grep "package 02" --oneline`), jeder baut auf dem vorigen auf:

| Commit | Inhalt | Rückbau |
|---|---|---|
| (1/4) Messgerüst | `tools/validation/focus_gamepad_probe.py`, Aktion `focus-gamepad-smoke` in `tools/defold`, Diagnosezeile `depth=` in `pause/screen.lua` | `git revert` |
| (2/4) Fokusmodell, Wiederholung, Router-Urteil, Hinweise | `common/focus.lua`, `common/hints.lua`, `common/navigation.lua` (`role`, `direction`, `owner`, Wiederholung der neuesten Richtung), `app/input_router.lua` (Aufzeichnung, `SHELL_CONFIRM_GAP`, Intro-Überspringen), `app/state.lua`, `app/controller.script` (Feld `double`), `tests/ui_focus.lua`, `lua_modules.py`, Modulzähler in `tests/test_validate_suite.py` | `git revert` (Zähler 107 → 106 geht mit) |
| (3/4) Piloten | `common/view.lua` (`items`, `move`, `move_row`, `context`, `finish`), `pause/screen.lua`, `pause/model.lua`, `main_menu/panels.lua`, `main_menu/screen.lua`, `common/widgets.lua` (Hinweise), Probe-Anpassungen `menu_probe.py`, `settings_hud_probe.py`, `intro_lifecycle_probe.py` | `git revert` |
| (4/4) Dokumentation, Belege | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `docs/engineering/ui-ux-sprint-2/artifacts/focus/*` | `git revert` |
| (5/6) Folgeauftrag: Setup-Seiten, Klicks, QA-Fokusseite | `common/focus.lua` (`carried`, `CARRY_AGE`; `hold`/`held`/`SENT_GUARD` entfernt), `common/view.lua` (`carried`, `hidden`, `SHELL_SEND`), `app/flow.lua` + `app/state.lua` (`entered_at`), `app/input_router.lua` (Klicks als Bestätigung, `SHELL_CONFIRM_GAP`), `track_select/screen.lua`, `difficulty/screen.lua`, `main_menu/screen.lua`, `pause/screen.lua` (Sperre entfernt), `common/buttons.lua`, `common/kit_sheet.lua` (Seite `focus`), `tests/ui_focus.lua`, Probe-Anpassungen (`menu_probe`, `menu_gamepad_probe`, `championship_ui_probe`, `pit_shots_probe`, `assists_probe`, `pre_race_probe`, `settings_hud_probe`, `hud_shots_probe`, `coop_probe`, `focus_gamepad_probe`) | `git revert` (setzt den Stand von (4/4) wieder her) |
| (6/6) Folgeauftrag: Dokumentation, Belege | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `artifacts/focus/*` | `git revert` |
| (7/8) Meisterschaft, Karriere, Co-op, `coop-smoke` | `championship/{common,hub,driver_select,ceremony}.lua`, `coop/select.lua`, `app/input_router.lua` (Co-op-Lobby), `tests/ui_focus.lua`, `tools/validation/{coop_probe,coop_shots_probe,focus_gamepad_probe}.py` | `git revert` |
| (8/8) Dokumentation, Belege dazu | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `artifacts/focus/*championship-coop*` | `git revert` |
| (9/10) Folgeauftrag 3: Einstellungen, Credits, Rewind, `intro-lifecycle-smoke` | `settings/screen.lua`, `credits/screen.lua`, `rewind/screen.lua`, `tools/defold` (Aktion `intro-lifecycle-smoke`), `tools/validation/{focus_gamepad_probe,settings_hud_probe}.py` | `git revert` |
| (10/10) Dokumentation, Belege dazu | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `artifacts/focus/*settings-credits-rewind*`, `*39-cases*`, `run-before-c8.txt` | `git revert` |

Gesamt-Rückbau (das Paket ist in `main`, ein Branch existiert nicht mehr): alle Commits des Pakets per Revert zurücknehmen, neueste zuerst:

```sh
git revert --no-commit $(git log --format=%h --grep="UI sprint 2, package 02" edeedcc..main)   # Hashes neueste zuerst
git commit -m "Revert UI sprint 2 package 02"
```

Teil-Reverts nur neueste zuerst (jeder Commit baut auf dem vorigen auf). Spielstände: keine Format- oder `VERSION`-Änderung; die neuen Felder `menu_return`, `entered_at`, `confirm_prev`, `confirm_at`, `confirm_double` liegen nur im Laufzeitzustand (`game/app/state.lua`), nie im Profil.

**Schnelle Abschaltung ohne Revert** (je eine Konstante bzw. Zeile):
* Doppeltipp-Schutz überall aus: `DOUBLE_TAP=0` in `game/ui/common/focus.lua` (dann ist `confirm_double` nie wahr; Hauptmenü, Streckenwahl, Schwierigkeit und Rennintro verhalten sich wie vorher).
* Nur der Eintrittsschutz der Setup-Bildschirme aus (Hauptmenü, Streckenwahl, Schwierigkeit): `CARRY_AGE=0` ebenda; das Rennintro bleibt geschützt.
* Fokus-Wiederherstellung im Hauptmenü aus: den Block `if not c.entered then … end` in `main_menu/panels.lua` entfernen (der Fokus ist dann immer Zeile 1).
* Alte Wiederholung (jede gehaltene Richtung für sich): nur per Revert von (2/4); es gibt dafür keinen Schalter.

Die lokalen Roh-Messläufe liegen unter `build/focus-*` und `build/evidence/focus-*` (gitignoriert) und können gelöscht werden; `build/focus-baseline-frozen` ist der unveränderte Ausgangsstand und kann mit `rm -rf build/focus-baseline build/focus-baseline-frozen build/focus-after` entfernt werden.

## Umsetzungspaket 03 — Responsive Layouts, Safe Areas und Basis-Typografie (Branch `ui-ux-sprint-2-package-03-responsive-layout`, Ausgangspunkt `main @ 3cf4eaa`; **per Fast-Forward in `main` gemergt und gepusht** (`main` = `origin/main` @ `7070390`), der Branch besteht lokal weiter)

Nur UI-Code (zwei Piloten, ein reines Layoutmodul, ein Entwicklungs-Audit), Tests, Probe und Dokumentation; **kein** Eingriff in `game.project`, `game/main`, `game/core`, `game/render`, App-Manifeste, Eingabebelegung, Spiel-/KI-/Audio-/Speicherlogik. Commits (alle mit „UI sprint 2, package 03“ im Titel, Hashes mit `git log 3cf4eaa..HEAD --oneline`), jeder baut auf dem vorigen auf:

| Commit | Inhalt | Rückbau |
|---|---|---|
| (1/6) `575a925` Messgerüst | `common/layout.lua`, `common/layout_audit.lua`, `frame.lua` (Stufen `menu`, `hud`, `MIN_MARGIN`), QA-Seite `type`, Fixture `racing.boot_mode=screen`, `layout_probe.py`, Aktion `layout-shots`, `tests/ui_layout.lua`, Modulzähler 107 → 108 | `git revert` (Zähler geht mit) |
| (2/6) `f72c9a3` Audit-Verfeinerung, HUD liest die Stufe | Tinten-Rechteck, harte Randgrenze, Kopien, Pixelkontrast; `hud/layout.lua` liest `frame.MARGIN.hud` (gleiche Werte) | `git revert` |
| (3/6) `3f55086` **Piloten** | `assists/{screen,panel}.lua`, `hud/{layout,w_rivals,w_speed,w_position}.lua`, `common/frame.lua` (Stufe `setup`, `FOOTER`), `common/setup/tokens.lua`, `common/layout.lua` (`clamp`), `tests/hud_ui.lua` (gepinntes Backing), `tests/test_ui_layout_rules.py`, `layout_report.py` | `git revert` stellt den Stand vor den Piloten her (Driving Assists und HUD sehen wieder aus wie vorher) |
| (4/6) `9d32517` Witwenkontrolle | `layout.balanced`, `assists/*` benutzen sie | `git revert` |
| (5/6) `344f478`, (5b/6) `f29cd35`, (5c/6) `662f988` | Audit misst im Ruhezustand, `layout_pixels.py`, Stufe je Screen, Buttonrechtecke, Fall `dialog` | `git revert` (nur Entwicklungswerkzeug) |
| `0c19f99`, `49eae66` (6/6) | Probe-Protokolle je Lauf getrennt; Dokumentation und Belege (`docs/engineering/ui-ux-sprint-2/*`, `docs/ui-design-system.md`, `CHANGELOG.md`, `screenshots/package-03/`, `artifacts/layout/`) | `git revert` |
| **Folgeauftrag** (1/8) `b56509b` | Audit: Alter des Aufbaus statt `view.time` (E-05), exakte Textfarben, Flächen und Text über Fläche (`layout_audit.lua`, `layout.lua`, `layout_pixels.py`) | `git revert` (nur Entwicklungswerkzeug) |
| (2/8) `cabe390` | Fixes: `controls.fit`, Einstellungs-Unterzeilen (`schema.lua`, `settings/model.lua`), Boxenassistent (`hud/w_pit.lua`, `hud/layout.lua`, `core/pit/advisor.lua`), vier gemessene Umbrüche (`difficulty/detail`, `track_select/{track,world}`, `results/upnext`; `widgets.wrap` gelöscht), Hilfeleiste (`frame.lua`, `widgets.lua`, `chrome.lua`, `results/reveal.lua`), Controls-Spalte (`controls/model.lua`), `tests/ui_text_fit.lua`, Modulzähler 108 → 109 | `git revert` (Zähler geht mit; stellt den Stand des ersten Durchgangs wieder her) |
| (3/8) `4dccd37` | HUD-Token `soft` (Rivalennamen, `KM/H`), Probe-Fall `results`, `tests/ui_contrast.lua` | `git revert` |
| (4/8) `5303cc2` und weitere | Statuszeile der Strecken, Probe-Fall `tracks`; danach Dokumentation und Belege (`docs/engineering/ui-ux-sprint-2/*`, `screenshots/package-03-followup/`, `artifacts/layout-followup/`, `docs/ui-design-system.md`, `CHANGELOG.md`) | `git revert` |

Gesamt-Rückbau — das Paket liegt in `main` und auf `origin` (Fast-Forward, `7070390`), ein Rückbau ist deshalb ein `git revert` in `main`:

```sh
git revert --no-commit $(git log --format=%h --grep="UI sprint 2, package 03" 3cf4eaa..main)   # neueste zuerst
git commit -m "Revert UI sprint 2 package 03"
```

Der lokale Branch `ui-ux-sprint-2-package-03-responsive-layout` ist ein Vorfahr von `main` (`git merge-base --is-ancestor`) und kann mit `git branch -d` gelöscht werden. Teil-Reverts nur neueste zuerst. Spielstände: keine Format- oder `VERSION`-Änderung; es gibt keine neuen Felder in Profil oder Laufzeitzustand.

**Schnelle Abschaltung ohne Revert** (je eine Zeile):
* HUD-Wertstufe zurück: `M.TEXT.value=core.type.caption` in `game/ui/hud/layout.lua` (Rivalen-Abstand und `OFF TRACK` wieder 18 Einheiten; `KM/H`, Feldgröße und Rundenzahl dann 18 statt der früheren 20, also zwei Einheiten kleiner als vor dem Paket; der Zeilenabstand der Rivalen bleibt 22).
* Driving-Assists-Schalter wie vorher: die drei `label_on=…,label_off=…` in `assists/screen.lua` und `assists/panel.lua` entfernen (Wort ON wieder weiß auf Orange, 2,5:1).
* Altes Umbruchverhalten der Driving Assists: nur per Revert von (3/6) und (4/6).
* Das Audit ist ohne `racing.menu_probe=1` **und** `racing.layout_audit=1` inaktiv; es gibt nichts abzuschalten.
* **Folgeauftrag, je Änderung ohne Revert:** Hilfeleiste wieder wie vorher: `M.FOOTER=30` in `game/ui/common/frame.lua`. Controls-Spalte wie vorher: `M.DIM=.55` in `game/ui/controls/model.lua`. Boxenzeile wieder 18 Einheiten und altes Band: `PIT_LINE_W`/`PIT_BAND`/`extent.BR` in `game/ui/hud/layout.lua` und die `scale` in `hud/w_pit.lua` (der alte Meldungstext „TYRE DAMAGE - PIT RECOMMENDED“ steht in `core/pit/advisor.lua`). HUD-Namen und Einheit wieder gedimmt: `tokens.soft` durch `tokens.muted` in `hud/w_rivals.lua` und `hud/w_speed.lua`. Der Rundungsfehler in `controls.fit` ist ein Fehler, kein Schalter: nicht zurückdrehen. Der gelöschte `widgets.wrap` und die Umbrüche kommen nur per Revert von (2/8) zurück.

Die lokalen Roh-Messläufe liegen unter `build/evidence/layout/` (gitignoriert), die eingefrorenen Vorher-/Nachher-Archive und -Engines unter `build/layout-*-frozen/` (je ≈ 181 MB; für den Folgeauftrag `layout-base-frozen` und `layout-after4-frozen`; gitignoriert); beides kann mit `rm -rf build/layout-*-frozen build/evidence/layout build/layout-*.log` gelöscht werden.

## Umsetzungspaket 04 — Hauptmenü und vorhandene Modusauswahl (Branch `ui-ux-sprint-2-package-04-main-menu`, Ausgangspunkt `main @ 7070390`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` @ `7c62d59`), der Branch ist gelöscht**)

Nur UI-Code des Hauptmenüs, ein kleiner Router-Zweig, zwei reine Regeln in `common/focus.lua`/`common/view.lua`, Tests, Probe und Dokumentation; **kein** Eingriff in `game.project`, `game/main`, `game/core`, `game/render`, App-Manifeste, Eingabebelegung, Spiel-/KI-/Audio-/Speicher-/Meisterschaftslogik (`git diff 7070390 --` über diese Pfade leer).

| Commit | Inhalt | Rückbau |
|---|---|---|
| (1/4) `d3cbf1c` Probe und Fixtures | `tools/validation/menu_entry_probe.py`, `menu_entry_check.py`, Aktion `menu-entry-smoke` (`tools/defold`), `game/app/campaign_probe.lua` und drei Zeilen in `game/app/controller.script` (`racing.menu_series`, `racing.menu_savefail`, `racing.menu_reduced`; nur Entwicklungsbuilds mit `racing.menu_probe=1`) | `git revert` (nur Entwicklungswerkzeug) |
| (2/4) `99ada19` Menü | `ui/main_menu/{model (neu),panels,screen,hud,layout}.lua`, `ui/common/{focus,view}.lua`, `app/input_router.lua`, `tests/ui_main_menu.lua`, `lua_modules.py` und Modulzähler in `tests/test_validate_suite.py` (109 → 110) | `git revert` (Zähler 110 → 109 geht mit) |
| (3/4) `2a77e45` | Probe-Härtung (Zeiger parken, Fokus vor jedem Enter, frische Aufnahmen), Hover-Protokollzeile (nur mit `racing.menu_probe=1`), Banner-Dauer unter der Probe, Dokumentation und Belege (`docs/engineering/ui-ux-sprint-2/*`, `docs/main-menu.md`, `CHANGELOG.md`, `screenshots/package-04/`, `artifacts/menu-entry/`) | `git revert` |
| (4/4) `7c62d59` (Folgeauftrag „fix das“) | QUIT-Frage (`main_menu/{model,panels,screen,layout}.lua`), Hover-Liste `common/hover.lua` und Hover in `pause/screen.lua`, `assists/screen.lua`, Router, Probe-Fälle `quit`/`hover-*`, frische Aufnahmen für jeden Screenshot, Berichtigung Paket 03 in `README.md`/`12-rollback.md`, Dokumentation und Belege | `git revert` |

Gesamt-Rückbau — die Commits liegen in `main` und auf `origin`; zurückgenommen wird mit einem Revert-Commit (nie mit einem Umschreiben der Historie):

```sh
git revert --no-commit 7c62d59 2a77e45 99ada19 d3cbf1c     # neueste zuerst; oder: $(git log --format=%h --grep="UI sprint 2, package 04" 7070390..main)
git commit -m "Revert UI sprint 2 package 04"
```

Der Branch `ui-ux-sprint-2-package-04-main-menu` existiert nicht mehr (gemergt, gelöscht). Spielstände: keine Formatänderung, nichts zu migrieren; die Probe-Fixtures schreiben nur in Wegwerf-Profile.

**Schnelle Abschaltung ohne Revert** (je eine Zeile):
* Hover aus: den Zweig `if id==nil and action.x and hover.enabled(state.current) …` in `game/app/input_router.lua` entfernen (Zeiger bewegt den Fokus dann nirgends); einzelne Screens aus: ihren Eintrag in `game/ui/common/hover.lua` streichen.
* QUIT wieder ohne Frage: in `game/ui/main_menu/model.lua` die Zeile `if command=="quit" then return "ask" end` aus `M.act` entfernen (QUIT beendet dann wieder sofort; nicht empfohlen).
* CONTINUE wie vorher (auch für Serien, die der Ablauf ablehnt): in `ui/main_menu/model.lua` den Rumpf von `M.resumable` auf `return type(run)=="table" and not run.completed` setzen. Das Menü bleibt dann nach einer Ablehnung dank der Rückkehr (`give_back`) bedienbar, bietet die Zeile aber wieder an.
* Altes Austrittsverhalten bei REDUCED MOTION: in `ui/main_menu/screen.lua` `(motion.reduced and motion.REDUCED_FADE or LEAVE)` durch `LEAVE` ersetzen; die Verschiebungen wieder einschalten: `motion.travel(` in `panels.lua` und `hud.lua` entfernen (nur Revert von (2/4) stellt beides zugleich her).
* Rückkehr nach abgelehntem Befehl aus: in `ui/main_menu/screen.lua` den Block `if c.sent then … end` in `M.update` entfernen (das Menü bleibt dann nach einer Ablehnung tot wie vorher: nicht empfohlen).

Die Roh-Messläufe liegen unter `build/evidence/menu-entry-*/` (gitignoriert, 88 MB), die eingefrorenen Archive samt Engine unter `build/menu-pkg04-before-frozen/` und `build/menu-pkg04-after5-frozen/` (je ≈ 181 MB).

## Umsetzungspaket 05 — Fahrerwahl und vorhandene Kart-Vorschau (Branch `ui-ux-sprint-2-package-05-driver-select`, Ausgangspunkt `main @ 7c62d59`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` @ `d573c89`), der Branch ist gelöscht**)

Nur UI-Code der Fahrerwahl und der gemeinsamen 3D-Vorschau (`ui/championship/{driver_select,hub_model}.lua`, `ui/presentation/{select_scene,select_view,kart_preview}.lua`, `scene.script`), Tests, Probe und Dokumentation; **kein** Eingriff in `game.project`, `game/main`, `game/core`, `game/render`, App-Manifeste, Eingabebelegung, Assets, Fahrer-/Kart-Werte, Spiel-/KI-/Audio-/Speicher-/Meisterschaftslogik (`git diff 7c62d59 --` über diese Pfade leer).

| Commit | Inhalt | Rückbau |
|---|---|---|
| (1/3) `ce81ab1` Fahrerwahl und Vorschau | `ui/championship/{driver_select,hub_model}.lua`, `ui/presentation/{select_scene,select_view,kart_preview}.lua`, `ui/presentation/scene.script`, `tests/ui_driver_select.lua`, `tests/championship_setup.lua`, `tools/validation/lua_modules.py`, Modulzähler in `tests/test_validate_suite.py` (110 → 111) | `git revert` (Zähler 111 → 110 geht mit) |
| (2/3) `8805838` Probe | `tools/validation/driver_select_probe.py`, `driver_select_check.py`, Aktion `driver-select-smoke` in `tools/defold` | `git revert` (nur Entwicklungswerkzeug) |
| (3/3) `d573c89` Dokumentation und Belege | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `docs/ui-rework-2-0.md` (Berichtigung), `screenshots/package-05/`, `artifacts/driver-select/` | `git revert` |

Gesamt-Rückbau — die Commits liegen in `main` und auf `origin`; zurückgenommen wird mit einem Revert-Commit (nie mit einem Umschreiben der Historie):

```sh
git revert --no-commit d573c89 8805838 ce81ab1     # neueste zuerst; oder: $(git log --format=%h --grep="UI sprint 2, package 05" 7c62d59..main)
git commit -m "Revert UI sprint 2 package 05"
```

Der Branch `ui-ux-sprint-2-package-05-driver-select` existiert nicht mehr (gemergt, gelöscht). Spielstände: keine Formatänderung, nichts zu migrieren.

**Schnelle Abschaltung ohne Revert** (je eine Zeile):
* Kart wieder an der alten Stelle (kann wieder abgeschnitten sein): in `ui/presentation/select_scene.lua` `s.fit=fit_kart(s)` durch `s.fit=0` ersetzen.
* Kamera wieder mit Sprung: `s.cam_h=view.ease(s.cam_h,s.height,dt)` durch `s.cam_h=s.height` ersetzen. Kart-Aufbauzeit wie vorher: `KART_POP=.35`.
* Rigs wie vorher (alle Zeitgeber zurücksetzen; häuft bei gehaltener Taste bis zu zwölf Rigs an, nicht empfohlen): in `set_driver` die Zeile mit `view.retire` durch `for _,a in ipairs(self.actors) do a.leaving=.16 end` ersetzen.
* Kart bleibt nach Hub → Finale wieder stehen (nicht empfohlen): die Zeile mit `self.sel.kart` in `clear()` von `scene.script` entfernen.
* Ohne BACK-Schaltfläche: in `driver_select.lua` die Zeile `self.back=P.button(…)` und die zwei Zeilen, die `self.back` setzen, entfernen und in `hub_model.grid_move` die Zeilen für 14 (`edge`) wieder auf `13` setzen; Test `tests/ui_driver_select.lua` und `championship_setup.lua` passen dann nicht mehr (nur Revert von (1/3) stellt alles zugleich her).
* Ohne Platte hinter dem Text: die Zeilen `self.plate=…`, `self.plate_bar=…` und das `gui.set_color(self.plate_bar,…)` in `driver_select.lua` entfernen.

Die Roh-Messläufe liegen unter `build/evidence/driver-select/` (gitignoriert), die eingefrorenen Archive samt Engine unter `build/driver-pkg05-before-frozen/` und `build/driver-pkg05-after-frozen/` (je ≈ 181 MB; löschbar mit `rm -rf build/driver-pkg05-*-frozen build/evidence/driver-select*`).

## Umsetzungspaket 06 — Streckenwahl und Schwierigkeitsauswahl (Branch `ui-ux-sprint-2-package-06-track-difficulty`, Ausgangspunkt `main @ 27ee798`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main`), der Branch ist gelöscht**)

| Commit | Inhalt | Rückbau |
|---|---|---|
| (1/3) `5d0d327` Kacheln, Stufe in der Rundenzeile, Sperrtexte, Charakterzeile | `ui/track_select/{rail,layout,world,track,model,screen}.lua`, `ui/difficulty/{cards,screen}.lua`, `app/controller.script` (nur Protokollzeile), `tests/{select_model,setup_motion,ui_text_fit}.lua` | `git revert 5d0d327` (Reihenfolge: zuerst (3/3), dann (2/3), dann (1/3)) |
| (2/3) `4c8ca71` Probe und `track-select-smoke` | `tools/validation/track_select_probe.py`, `tools/defold` | `git revert 4c8ca71` (nur Werkzeug; der Spielcode bleibt) |
| (3/3) Dokumentation und Belege (`git log --grep "package 06 (3/3)"`) | `docs/engineering/ui-ux-sprint-2/*`, `docs/difficulty.md`, `CHANGELOG.md`, `screenshots/package-06/`, `artifacts/track-select/` | `git revert` dieses Commits |

**Folgeauftrag H-02 / H-04** (zwei weitere Commits auf demselben Branch): follow-up (1/2) `473b914` Namen unter den Kacheln und BACK (`ui/track_select/{layout,rail,track,world,screen}.lua`, `tests/{setup_motion,ui_text_fit}.lua`, `tools/validation/track_select_probe.py`), follow-up (2/2) Dokumentation und Belege (`git log --grep "package 06 follow-up (2/2)"`). Rückbau je Commit mit `git revert` (zuerst (2/2), dann (1/2)); damit kehrt das Paket zum Stand von (1/3)–(3/3) zurück.
Schnelle Abschaltung ohne Revert: **BACK**: in `screen.lua` den Block `local b=require("game.ui.track_select.layout").back … view.button(…"BACK"…)` entfernen. **Namen/Karte**: `layout.lua` auf `card={x=857,y=358,w=660,h=371.25}`, `rail_x=857`, `rail_y=110`, `rail_w=672`, `rail_gap=12`, `rail_max=128` setzen, in `rail.lua` die Namensschleife (`L.name_lines`) und das NEW-Etikett oben rechts durch das alte (`skin.display(self,x-16,y+h/2+15,"NEW",…)`) ersetzen, in `world.lua` die Beschriftung `"TRACKS IN THIS WORLD"` (y 156) wieder einfügen (die Tests `ui_text_fit` Abschnitt 6 und `setup_motion` müssen dann angepasst werden).

Rückbau des ganzen Pakets: die Commits liegen in `main` und auf `origin`, zurückgenommen wird mit einem Revert-Commit (nie mit einem Umschreiben der Historie); der Branch `ui-ux-sprint-2-package-06-track-difficulty` existiert nicht mehr:

```sh
git revert --no-commit <follow-up (2/2)> 473b914 <(3/3)> 4c8ca71 5d0d327     # neueste zuerst; oder: $(git log --format=%h --grep="package 06" 27ee798..HEAD)
git commit -m "Revert UI sprint 2 package 06"
```

Spielstände: keine Formatänderung (die Schwierigkeit wird weiter als `settings.difficulty` gespeichert), nichts zu migrieren. `game.project`, App-Manifest, `game/main`, `game/core`, `game/content`, Assets: nie angefasst.

**Schnelle Abschaltung ohne Revert** (je eine Zeile):
* Nummernchips statt Kacheln: `rail.lua` aus `27ee798` holen (`git show 27ee798:game/ui/track_select/rail.lua`), in `layout.lua` `rail_y=112` und `rail_world_y` entfernen, in `world.lua` `L.rail_world_y` wieder `L.rail_y` und die Beschriftung `y=151`, in `tests/setup_motion.lua` die Höhe wieder `46`.
* Rundenzeile ohne Stufe: in `track.lua` die Zeile mit `self.laps_line` auf `…lap_count.." LAPS"` zurücksetzen.
* Alter Sperrtext: in `model.lua` `row_text` den `elseif first_locked …`-Zweig entfernen (der Test `select_model` muss dann die alten Texte erwarten).
* Karten ohne Charakterzeile: in `difficulty/cards.lua` die Zeile mit `local feel=` und `feel=feel` entfernen, `dy=25` → `16` und die Beschriftungshöhe `c.y-4` → `c.y-19`.

Die Roh-Messläufe liegen unter `build/evidence/track-select/` und `build/evidence/layout/pkg06-*` (gitignoriert), die eingefrorenen Archive unter `build/track-pkg06-before-frozen/` und `build/track-pkg06-after-frozen/` (je ≈ 174 MB; löschbar mit `rm -rf build/track-pkg06-*-frozen build/track-pkg06-before build/track-pkg06-after`).

## Umsetzungspaket 07 — Vorrennansicht, Wetterprognose und Reifenwahl (Branch `ui-ux-sprint-2-package-07-pre-race`, Ausgangspunkt `main @ 87e485a`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main`), der Branch ist gelöscht**)

| Commit | Inhalt | Rückbau |
|---|---|---|
| (1/3) `552322e` Reifen-Panels, Lenkung im Countdown, Griffzeilen, Fahrer/Kart in der Startkarte | `app/input_router.lua`, `core/pit/choice.lua`, `ui/hud/{w_tyres,layout,hud,present,preview,w_start}.lua`, `tests/{grid_tyre_input,tyre_choice,ui_text_fit,test_validate_suite}`, `tools/validation/lua_modules.py`, `docs/pit-strategy.md` | `git revert 552322e` |
| (2/3) `8605c17` Probe und `pre-race-view-smoke` | `tools/validation/pre_race_view_probe.py`, `tools/defold` | `git revert 8605c17` (nur Werkzeug; der Spielcode bleibt) |
| (3/3) Dokumentation und Belege (`git log --grep "package 07 (3/3)"`) | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `screenshots/package-07/`, `artifacts/pre-race/` | `git revert` dieses Commits |

Die Commits liegen in `main` und auf `origin`, zurückgenommen wird mit einem Revert-Commit (nie mit einem Umschreiben der Historie); der Branch `ui-ux-sprint-2-package-07-pre-race` existiert nicht mehr. Alle sechs Commits des Pakets einschließlich Folgeauftrag:

```sh
git revert --no-commit 386e5c1 96fbf5a 61c8372 71ae130 8605c17 552322e      # neueste zuerst; oder: $(git log --format=%h --grep="package 07" 87e485a..HEAD)
git commit -m "Revert UI sprint 2 package 07"
```

Spielstände: keine Formatänderung, nichts zu migrieren. `game.project`, App-Manifest, `game/content`, Assets: nie angefasst; `game/main` nur `shell.lua` im Folgeauftrag (+11 Zeilen).

**Schnelle Abschaltung ohne Revert** (je eine Zeile):
* Lenkung im Countdown wieder wie vorher (die Wahl bleibt unveränderbar): in `app/input_router.lua` den Aufruf `grid_choice(device,slot)` im `countdown`-Zweig entfernen.
* Altes Band statt der beiden Ecken: `w_tyres.lua`, `layout.lua` (`GROUPS`, `exclusive`, `extent`, `anchors`) und `hud.lua` (`SPECS`) aus `87e485a` holen (`git show 87e485a:game/ui/hud/w_tyres.lua` usw.), die Felder `now/road/sure/head/lock/suits/grip` in `present.lua` und die Tests `ui_text_fit` (Abschnitt 6) dazu zurückdrehen.
* Ohne Fahrer/Kart-Zeile: in `present.lua` die Zeile `st.who=…` auf `st.who=""` setzen.

**Folgeauftrag „fix das“ (Warten auf dem Grid, START RACE, Mausauswahl, Wiederholen behält die Wahl, Co-op-Streifen), drei weitere Commits auf demselben Branch:** (1/3) `61c8372` Spielcode und Tests (`core/race/manager.lua`, `core/pit/choice.lua`, `main/shell.lua`, `app/{flow,input_router,race_options}.lua`, `ui/hud/{tyre_layout,w_tyres,present,layout,hud}.lua`, `ui/coop/{tyres,hud,hud_layout}.lua`, `tests/{grid_hold,grid_tyre_input,ui_text_fit,test_validate_suite}`, `tools/validation/lua_modules.py`), (2/3) `96fbf5a` Probe (`pre_race_view_probe.py`, `coop_tyres_probe.py`, `tools/defold`, `menu_probe.py`), (3/3) Dokumentation und Belege (`git log --grep "follow-up (3/3)"`). Rückbau: `git revert` in dieser Reihenfolge, neueste zuerst.
Schnelle Abschaltung ohne Revert: **Warten auf dem Grid** (alter automatischer Start): in `game/main/shell.lua` `grid_hold` mit `if true then return end` beginnen lassen oder zum Prüfen `--config=racing.grid_hold=0` setzen; **Mausauswahl**: in `app/input_router.lua` die Zeile mit `grid_click(self,flow,action,waiting)` im RACE-Zweig entfernen; **Wahl bei Wiederholen**: in `app/flow.lua` die Zeile `remember_tyres` entfernen; **Co-op-Streifen**: in `ui/coop/hud.lua` die zwei Zeilen mit `ui.coop.tyres` entfernen; **START-Reihe**: in `ui/hud/present.lua` den Block `if view.hold then … else t.hold=nil end` auf `t.hold=nil` kürzen.

Die Roh-Messläufe liegen unter `build/evidence/pre-race-{before,after}/` (gitignoriert), die eingefrorenen Archive samt Engine unter `build/prerace-pkg07-before-frozen/` und `build/prerace-pkg07-after-frozen/` (je ≈ 175 MB; löschbar mit `rm -rf build/prerace-pkg07-*-frozen build/evidence/pre-race*`).

## Umsetzungspaket 08 — Meisterschaftsübersicht und Fortsetzen-Flow (Branch `ui-ux-sprint-2-package-08-championship-overview`, Ausgangspunkt `main @ f7c2a7e`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` = `74628d4`); der Branch ist gelöscht**)

| Commit | Inhalt | Rückbau |
|---|---|---|
| (1/3) `e4a061a` Karte, Route, Finale zuerst, benannte Spielstand-Probleme | `ui/championship/{hub_model,hub_card,hub_route,hub,setup}.lua`, `app/{campaign_probe.lua,controller.script}` (nur Probe-Fixtures und Protokollzeilen), `tests/{championship_hub,ui_text_fit}`, `docs/{ui-rework-2-0,game-flow}.md` | `git revert e4a061a` |
| (2/3) `2620457` Probe und `championship-overview-smoke` | `tools/validation/championship_overview_probe.py`, `tools/defold` | `git revert 2620457` (nur Werkzeug; der Spielcode bleibt) |
| (3/3) Dokumentation und Belege (`git log --grep "package 08 (3/3)"`) | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `screenshots/package-08/`, `artifacts/championship-overview/` | `git revert` dieses Commits |
| Nachtrag 2026-11-15 (1/3) `1e680e0` Standings einer gehaltenen Serie | `ui/championship/{presentation,standings,track_card}.lua` | `git revert 1e680e0` (die Seite bricht bei entferntem Fahrer wieder ab und bietet wieder `NEXT RACE`) |
| Nachtrag (2/3) `8d88331` Fixtures, Probe-Fälle, Lua-Test, Bot von `championship-smoke` | `app/{campaign_probe,championship_probe}.lua` (nur Dev), `tests/championship_hub.lua`, `tools/defold`, `tools/validation/championship_overview_probe.py` | `git revert 8d88331` (`championship-smoke` bleibt dann wieder bei `REWIND_OFFER` stehen) |
| Nachtrag (3/3) Dokumentation und Belege (`git log --grep "package 08 follow-up (3/3)"`) | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `screenshots/package-08/`, `artifacts/championship-overview/` | `git revert` dieses Commits |
| Nachtrag zum Nachtrag (1/2) `c43a27f` Audit der Standings-Seite, Fall `blocked-enter` | `tools/defold`, `tools/validation/championship_overview_probe.py` (nur Werkzeug) | `git revert c43a27f` |
| Nachtrag zum Nachtrag (2/2) `d31050c` Dokumentation und Belege (O-07, P-01, Audit) | `docs/engineering/ui-ux-sprint-2/*`, `artifacts/championship-overview/` | `git revert d31050c` |
| Zweiter Blick (1/3) `bfaff58` lesbarer Name eines unbekannten Fahrers, Fall `legacy` | `ui/championship/common.lua`, `tests/championship_hub.lua`, `tools/validation/championship_overview_probe.py` | `git revert bfaff58` (ein unbekannter Fahrer erscheint wieder mit der rohen Id) |
| Zweiter Blick (2/3) `3ecbfbe` Startlimit der Probe | `tools/validation/championship_overview_probe.py` (nur Werkzeug) | `git revert 3ecbfbe` |
| Zweiter Blick (3/3) Dokumentation und Belege (`git log --grep "follow-up 2 (2/2)"`) | `docs/engineering/ui-ux-sprint-2/*`, `CHANGELOG.md`, `screenshots/package-08/`, `artifacts/championship-overview/` | `git revert` dieses Commits |

Die Commits liegen in `main` und auf `origin`; zurückgenommen wird mit Revert-Commits, nie mit einem Umschreiben der Historie (der Branch `ui-ux-sprint-2-package-08-championship-overview` existiert nicht mehr; sein letzter Stand war `74628d4`):

```sh
git revert --no-commit $(git log --format=%h --grep="package 08" f7c2a7e..HEAD)      # neueste zuerst
git commit -m "Revert UI sprint 2 package 08"
```

Spielstände: **keine Formatänderung, nichts zu migrieren**; das Paket schreibt nirgends ins Profil (die Probe vergleicht die Profildatei vor und nach jedem Weg). `game.project`, App-Manifest, `game/main`, `game/content`, Assets, `game/core`: nie angefasst.

**Schnelle Abschaltung ohne Revert** (je eine Zeile):
* Karte oben rechts weg: in `ui/championship/hub.lua` die Zeile `self.card=require(...hub_card).build(self,m)` durch `self.card={}` ersetzen (das Facts-Log liest dann `none`).
* Altes Wort der Route: in `hub_model.lua` `label=` auf `"UP NEXT"` / `"IN SEQUENCE"` und `chip=nil` setzen.
* Finale wieder zweiter Knopf: in `hub_model.lua` die Zeile `if run.ceremony_seen then` durch `if true then` ersetzen (dann gilt immer der Zweig „gesehen“).
* Eine nicht fortsetzbare Serie wieder als `CONTINUE`: in `hub_model.lua` `local blocked=nil` setzen (die Serie wird wieder als laufend gezeigt, das Fortsetzen verweigert wie vorher der Flow).
* Nachtrag 2026-11-15, Standings einer gehaltenen Serie: in `ui/championship/standings.lua` die Zeile `local held=` auf `local held=false` setzen (die Seite bietet wieder `NEXT RACE`); in `ui/championship/presentation.lua` den Block `if head and not … then … end` entfernen (die Kachel für entfernte Fahrer entfällt, die Seite bricht dann wieder ab); in `app/championship_probe.lua` den `REWIND_OFFER`-Zweig entfernen (`championship-smoke` bleibt dann wieder stehen).
* Zweiter Blick, lesbarer Name: in `ui/championship/common.lua` `return d and d.display_name or readable(id)` durch `… or id` ersetzen (die rohe Id wie vorher).
* Die allgemeine Frage statt der benannten: in `ui/championship/setup.lua` die Zweige `if m.recovery` / `elseif m.blocked` entfernen.

Die Roh-Messläufe liegen unter `build/evidence/champ-overview-*/` (gitignoriert), die eingefrorenen Archive samt Engine unter `build/champ-pkg08-{before,after,final}-frozen/` (je ≈ 180 MB; löschbar mit `rm -rf build/champ-pkg08-*-frozen build/evidence/champ-overview*`).

## Schnelle Abschaltung ohne Revert

* Fenstermanager-Fullscreen aus: Einstellung `DISPLAY MODE` → `BORDERLESS` (ohne Neustart) oder `WINDOWED`. Entwickler: `--config=racing.display_sync=0`.
* Vector-Font-Pilot war ohne Schalter nie aktiv (in Paket 18 zurückgebaut).

## Was ein Rollback nicht zurückholt

Die Extension wird vom Defold-Extender (Cloud-Build) in die Engine gelinkt; ein Rollback erzeugt beim nächsten Build wieder die vorherige Engine (gleiche Einstellungen, gleiche
`desktop.appmanifest`). Es gibt keine Binärdateien im Repository, die zurückgesetzt werden müssten.

## Umsetzungspaket 09 — Core-HUD (Branch `ui-ux-sprint-2-package-09-race-hud`, Ausgangspunkt `main @ a6167e8`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` = `aa2c1f9`); der Branch ist gelöscht**, ein Rückbau ist deshalb ein `git revert` in `main`)

Nur Präsentation, Messwerkzeuge, Tests und Dokumentation; **kein** Eingriff in `game.project`, App-Manifeste, `game/core`, Content, Assets. Fünf Commits, in dieser Reihenfolge von hinten nach vorn rückbaubar:

| Commit | Inhalt | Rückbau |
|---|---|---|
| `6fc2daf` (1/3) Messwerkzeuge | `hud/preview.lua` (Szenarien `core_*`), `hud/line_audit.lua` und `tools/validation/hud_line_probe.py` (neu), `tools/defold` (`hud-line-audit`), `layout_probe.py` (Fälle `hud_core_*`), `hud.gui_script` (`racing.hud_off`), `tests/hud_model.lua` | `git revert 6fc2daf` (ohne Schalter ändert sich im Spiel nichts) — zuletzt, nach den anderen |
| `6de4e66` (2/3) HUD-Änderungen, erste Fassung | `hud/layout.lua`, `w_times.lua` (schrumpfende Zeit), `w_speed.lua`, `w_map.lua`, `present.lua`, `hud.lua`, Tests | durch `a2b7e22` teilweise ersetzt; ein Revert von `6de4e66` allein nach `a2b7e22` führt zu Konflikten: zuerst `a2b7e22` zurückrollen |
| `406de15` (3/3) Dokumentation, erste Fassung | Teil B in `08-hud-improvements.md`, README, 09–12, `artifacts/hud-core/`, `screenshots/package-09/` | `git revert 406de15` (nach dem Revert der Nachbesserungs-Dokumentation) |
| `a2b7e22` Nachbesserung (1/2) | `layout.lua` (`times_label_x`, `map_grid_dy`, Extent und Hinterlegung `TR`), `w_times.lua` (Label-Spalte), `hud.lua` (Karte über dem Reifenpanel), `hud.gui_script` (`racing.hud_cost`), `line_audit.lua` (`BL`, Fahrstil), `hud_line_probe.py`, `layout_probe.py`, Tests, `hud_ab.py` | `git revert a2b7e22`: Zeit schrumpft wieder ab 10:00, Karte auf der Startaufstellung wieder verborgen |
| Nachbesserung (2/2) Dokumentation | `08` B1/B5–B9/B11/B12, 09 Teil F, 10 Teil C, 11 Teil K, README, `docs/hud.md`, `artifacts/hud-core/`, `screenshots/package-09/` | `git revert` des Dokumentations-Commits |

Teilrückbau ohne Revert: die Karte allein zurück an den linken Rand in Originalgröße = in `layout.lua` den Anker `MM` auf `{e.l,e.cy-8}` und den Extent auf `{0,-80,172,80}`, in `w_map.lua` `CX=86` und den Pool 236×220, in `present.lua` `MAP.size=140`, in `hud.lua` `MM={3,-24}` und den Versatz `map_dy` entfernen (`map_on` auf 1 lassen).
Spielstände: keine Format- oder `VERSION`-Änderung; eine ältere Version liest alles unverändert. Eingefrorene Archive und Roh-Messläufe (gitignoriert, löschbar): `build/pkg09-{before,scaffold,after,after2,cost-before,cost-after,cost-after2}` (je ≈ 180 MB), `build/evidence/{layout/pkg09-*,hud-line,hud-ab}`.

## Umsetzungspaket 10 — Taktisches HUD (Branch `ui-ux-sprint-2-package-10-tactical-hud`, Ausgangspunkt `main @ 1651d62`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` = `ab4267f`); der Branch ist gelöscht**, ein Rückbau ist deshalb ein `git revert` in `main`)

Nur Präsentation, Messwerkzeuge, Tests und Dokumentation; **kein** Eingriff in `game.project`, App-Manifeste, `game/core`, `game/main`, `game/render`, Content, Assets. Fünf Commits, von hinten nach vorn rückbaubar:

| Commit | Inhalt | Rückbau |
|---|---|---|
| `32a0585` (1/5) | `game/ui/hud/{keys,present,w_pit,layout,triggers,model,tokens,preview,hud}.lua`, `game/ui/hud.gui_script`, `tests/hud_tactics.lua`, `tests/ui_text_fit.lua`, `tools/validation/{hud_shots_probe,layout_probe,lua_modules}.py` | `git revert 32a0585` (nach dem Revert von (2/3)) |
| `9641bf2` (2/5) Wortlaut des Callouts | `triggers.lua`, `tokens.lua`, `tests/hud_tactics.lua`, `tests/ui_text_fit.lua`: Tag `TYRES`, Titel = Ursache (vorher `TYRE DAMAGE`, in der Ecke dasselbe Wort) | `git revert` dieses Commits |
| `0a1f6ef` (3/5) Dokumentation | Teil C in `08-hud-improvements.md`, 11 Teil L, 12, README, `docs/hud.md`, `docs/pit-strategy.md`, `screenshots/package-10/` | `git revert 0a1f6ef` (nach den Reverts von (5/5) und (4/5)) |
| `e6b7681` (4/5) Hinterlegung der Ruhezeile | `w_pit.lua`, `layout.lua` (`PIT_ROW_BAND`), `tests/ui_text_fit.lua` | `git revert` dieses Commits (ohne Rückbau: in `w_pit.lua` `mode=…` auf `nil` für `"row"`, dann steht die Ruhezeile wieder ohne Band) |
| (5/5) Dokumentation der Entscheidungen | Teil C10, 11 L-09, 12, README, neue `pit-corner-states-*.jpg` | `git revert` dieses Commits (zuerst) |

Der Branch ist in `main` gemergt und gepusht: ein Rückbau ist `git revert` der Commits in `main` (neueste zuerst, dann `git push`).
Teilrückbau ohne Revert, jeweils eine Stelle: (a) nur die Kicker-Zeile weg: in `present.lua` (`pit()`) `out.kicker` und `out.hint` leer lassen (alle `out.kicker=…`, `out.hint=…`-Zuweisungen löschen), `layout.lua` `BR` wieder `{-280,0,0,144}`; (b) nur der Schaden-Callout weg: in `triggers.lua` den Aufruf `tyre_damage(m,s,racing,d.finished)` in `detect` entfernen; (c) nur die Anzeige weg: in `w_pit.lua` `draw_gauge` leer lassen. Spielstände: keine Format- oder `VERSION`-Änderung. Lokale Roh-Messläufe (gitignoriert, löschbar): `build/pkg10-{before,after}` (je ≈ 180 MB), `build/evidence/hud/*/tactic-*.png`.

## Umsetzungspaket 11 — Rennintro, Start-Countdown und Pausenmenü (Branch `ui-ux-sprint-2-package-11-intro-pause`, Ausgangspunkt `main @ 57e6eff`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` = `7476dd5`); der Branch ist gelöscht**, ein Rückbau ist deshalb ein `git revert` in `main`)

Nur Eingabe-Urteil, Eröffnungs-Overlay, eine Beschriftung, Messwerkzeuge, Tests und Dokumentation; **kein** Eingriff in `game.project`, App-Manifeste, `game/core`, `game/main`, `game/render`, Content, Assets. Vier Commits, von hinten nach vorn rückbaubar (der vierte trägt nur die Hashes in dieser Tabelle):

| Commit | Inhalt | Rückbau |
|---|---|---|
| `aeed684` (1/4) Messwerkzeug | `tools/validation/intro_pause_probe.py`, `intro_pause_shots_probe.py`, `tools/defold` (`intro-pause-smoke`, `intro-pause-shots`) | `git revert aeed684` (nur Werkzeug, kein Spielverhalten) |
| `98165d2` (2/4) Eingabe und Anzeige | `game/app/input_router.lua`, `game/ui/race/intro.lua`, `game/ui/pause/model.lua`, `tests/ui_focus.lua`, `tests/pause_model.lua`, `docs/race-intro.md` | `git revert 98165d2` (danach ist der Skip-Hinweis wieder der freie Text, ein Klick überspringt nicht, Esc-Hämmern öffnet wieder Pause, Start pausiert den Countdown nicht, die Zeile heißt `RESUME`) |
| `687b86e` Wächter | `tests/test_validate_suite.py` (113 → 114 Module; vorbestehender Fehler seit Paket 10) | **nicht zurückrollen** (der Wert stimmt mit `lua_modules.py` überein) |
| `3b41977` (3/4) Dokumentation, Belege | Teil G in `07-menu-improvements.md`, 03 Teil E, 10 Teil D, 11 Teil M, 12, README, `CHANGELOG.md`, `artifacts/intro-pause/*`, `screenshots/package-11/*` | `git revert 3b41977` (zuerst; das Hash-Nachtrags-Commit (4/4) davor mitnehmen) |

Teilrückbau ohne Revert, jeweils eine Stelle: (a) nur der Controller-Start im Countdown: in `input_router.lua` die Bedingung `not (counting and id==pad_start)` zu `true` machen (Start wird dort wieder verschluckt); (b) nur der Schutz gegen gehämmerte Skips: in `input_router.lua` die Verzweigung `if focus.double_tap(state.skip_at,at) then … else … end` auf ihren `else`-Teil (`self.pause_owner=device.id;flow.pause(self)`) kürzen (Pause öffnet wieder sofort); (c) nur der Klick-Skip: in der `RACE_INTRO`-Bedingung den dritten Term (`id==click …`) streichen; (d) nur der neue Hinweis: in `intro.lua` den Block ab `self.hint_plate=…` durch das alte `view.text(self,1185,62,"Skip Intro  /  ENTER / A",20,view.white)` ersetzen (und in `update` die drei Zeilen zu `hint_*` entfernen); (e) nur die Beschriftung: `RESUME RACE` → `RESUME` in `pause/model.lua` (`tests/pause_model.lua` pinnt den Text).
Die Eingabe-Probes `menu_probe.py`, `focus_gamepad_probe.py`, `menu_gamepad_probe.py`, `intro_lifecycle_probe.py` sind unverändert und gelten für beide Stände. Spielstände: keine Format- oder `VERSION`-Änderung. Lokale Rohdaten: `build/intro-pause-pkg11-{before,after}-frozen`, `build/evidence/intro-pause/` (gitignoriert, löschbar).
Der Branch ist in `main` gemergt und gepusht: ein Rückbau ist `git revert` der Commits in `main` (neueste zuerst, dann `git push`); `git switch main && git branch -D …` entfällt.

## Umsetzungspaket 12 — Rennergebnisse und Meisterschafts-Zwischenwertung (Branch `ui-ux-sprint-2-package-12-results-standings`, Ausgangspunkt `main @ 4298507`; **2026-11-16 per Fast-Forward in `main` gemergt und gepusht**, die sechs Commits sind jetzt Teil von `main`)

Nur Ergebnisseite, Eingabe-Urteil, eine Race-Seite, Entwicklungs-Fixtures, Messwerkzeuge, Tests und Dokumentation; **kein** Eingriff in `game.project`, App-Manifeste, `game/core`, `game/main`, `game/render`, Content, Assets. Vier Commits, von hinten nach vorn rückbaubar (der vierte trägt nur die Hashes in dieser Tabelle):

| Commit | Inhalt | Rückbau |
|---|---|---|
| `c1ab879` (1/4) Messwerkzeug | `tools/validation/results_standings_probe.py`, `tools/defold` (`results-standings-smoke`), `game/app/results_probe.lua`, `game/app/show_review_probe.lua` (nur Entwicklungs-Fixtures) | `git revert c1ab879` (nur Werkzeug und Fixtures, kein Spielverhalten) |
| `e82d55c` (2/4) Anzeige und Eingabe | `game/ui/championship/{finish,finish_card,finish_model}.lua`, `game/ui/common/focus.lua`, `game/ui/results/reveal.lua`, `game/ui/race/screen.lua`, `tests/{championship_finish,ui_focus,ui_text_fit,results_model}.lua`, `docs/ui-rework-2-0.md` | `git revert e82d55c` (danach: ein gehämmertes Enter startet das nächste Rennen unbesehen, die PERFORMANCE-Seite öffnet auf `MAIN MENU`, die Ergebniszeile wird abgeschnitten, kein Abstand auf der Karte, `CLOSE TABLES` steht immer in der Fußzeile, der Pfeil liegt auf dem ersten Buchstaben, **und Esc im Auslaufen verliert das Rennen wieder**) |
| `fff616e` (3/4) Dokumentation, Belege | Teil H in `07-menu-improvements.md`, 03 Teil F, 11 Teil N, 12, README, `CHANGELOG.md`, `artifacts/results-standings/*`, `screenshots/package-12/*` | `git revert fff616e` (zuerst; das Hash-Nachtrags-Commit (4/4) davor mitnehmen) |

**Nachtrag 2026-11-16 (Folgeauftrag „fix das alles“), zwei weitere Commits (ohne `game.project`, ohne `game/core|main|render|content`, Assets):**

| Commit | Inhalt | Rückbau |
|---|---|---|
| `792d40a` (Nachtrag 1/2) Code, Tests, Fixtures, Probe | `game/app/result.lua` (`rival`, `result.rival`), `game/app/rewind_flow.lua`, `game/ui/rewind/screen.lua`, `game/ui/championship/{finish,finish_card,finish_model}.lua`, `game/app/{results_probe,show_review_probe}.lua` (nur Entwicklungs-Fixtures), `tests/{championship_finish,ui_text_fit,rewind_flow}.lua`, `tools/validation/results_standings_probe.py` | `git revert 792d40a` (danach: keine Rivalen-Zeile, kein `SAVED HIGHLIGHTS` auf dem Quick-Race-Finish, `FULL RESULTS` wieder 262 breit; die Esc-Änderung und alle Änderungen des ersten Berichts bleiben) |
| dieser Dokumentations-Commit, der letzte des Zweigs (Nachtrag 2/2) | Teil H Nachtrag in `07-menu-improvements.md`, 03 Teil F, 11 Teil N, 12, README, `CHANGELOG.md`, `docs/ui-rework-2-0.md`, `artifacts/results-standings/followup/*`, `screenshots/package-12/{finish-up,finish-down,finish-rival,quick-rival,quick-library}*` | `git revert HEAD` auf dem Stand des Zweigs ende (zuerst; er trägt nur Dokumentation und Belege) |

Teilrückbau ohne Revert, jeweils eine Stelle: (f) nur die Rivalen-Zeile: in `app/result.lua` die Zeile `if r and r.mode~="coop" then r.rival=M.rival(session,1) end` löschen (die Karte zeigt dann keine Zeilen, `finish_model.rival` gibt `nil`); (g) nur der Rewind-Zugang: in `finish_model.lua` die Zeile `m.library=…` löschen (der Knopf verschwindet; `rewind_flow` lässt `rewind_library` aus `RESULTS` zu, ohne dass ein Knopf es sendet: harmlos) oder in `rewind_flow.lua` `or from_results` aus der Bedingung nehmen.

Teilrückbau ohne Revert, jeweils eine Stelle: (a) nur der Schutz gegen gehämmertes Enter: in `finish.lua` den Block `if not pointer then … end` im Zweig `name=="confirm"` auf `if skipped and not pointer then return end` kürzen; (b) nur die Abstandszeilen: in `finish_model.lua` `m.series.line` und `m.series.move` auf `nil` setzen (die Karte schrumpft von selbst auf 176); (c) nur der Fokus der Meisterschaftsseiten: in `reveal.lua` die Zeile `if r.championship then self.focus=1 end` löschen und in `finish.lua` die Zeile `if self.carry.page then self.focus=1;self.carry.page=nil end`; (d) nur die Fußzeile: in `finish.lua` `model.footer(…)` durch den alten Festtext ersetzen; (e) nur die Knopfreihe: `finish_model.EXIT.pad` auf 16 und `size_rest` auf 19; (f) nur Z-07: in `race/screen.lua` in `back_command` die Zeile `if current=="RACE_FINISH" then return nil end` streichen (**nicht empfohlen**: das Rennen geht wieder verloren, `tests/results_model.lua` pinnt das).
Die Probes `menu_probe.py`, `menu_finish_probe.py`, `championship_probe.py`, `results_shots_probe.py` sind unverändert und gelten für beide Stände. Spielstände: keine Format- oder `VERSION`-Änderung. Lokale Rohdaten (gitignoriert, löschbar): `build/results-pkg12-{before,after,after2,after3,after4,after5,after6}-frozen` (je ≈ 180 MB), `build/evidence/results-pkg12/`.
Der Branch ist per Fast-Forward in `main` gemergt und gepusht; ein Rückbau ist jetzt ein `git revert` der Commits (neueste zuerst, die Reihenfolge steht in den Tabellen oben), kein Verwerfen des Branches mehr.

## Umsetzungspaket 13 — Foto-Finish und Siegerehrung (Branch `ui-ux-sprint-2-package-13-photo-finish-podium`, Ausgangspunkt `main @ 7ae4741`; **2026-11-16 per Fast-Forward in `main` gemergt und gepusht (`bc21e59`), der Branch ist gelöscht**)

Nur Finish-/Podium-/Finale-Darstellung, ein reiner Podiumsplan, Entwicklungs-Fixtures, Messwerkzeuge, Tests und Dokumentation; **kein** Eingriff in `game.project`, App-Manifeste, `game/main`, `game/render`, `game/content`, Assets, Zielzeitmessung, Ergebnisse, Punkte, KI, Rivalitäten, Reaktionsdaten. `game/core` nur `core/reactions/podium.lua`.

| Commit | Inhalt | Rückbau |
|---|---|---|
| `5beaac1` (1/3) Messwerkzeug | `game/app/{results_probe,show_review_probe}.lua` (nur Entwicklungs-Fixtures), `tools/validation/finish_call_probe.py`, `tools/defold` (`finish-call-smoke`) | `git revert 5beaac1` (nur Werkzeug; **nach** (2/3) zurücknehmen, weil die Probe dessen Markierungen liest) |
| `fd61072` (2/3) Anzeige, Blitz, Wiederholung, Finale, Zerwürfnis | `game/ui/championship/{close_finish,finish_call,finish,finish_model,stage_data,ceremony}.lua`, `game/ui/presentation/{podium,podium_scene}.lua`, `game/core/reactions/podium.lua`, `tests/{championship_finish,reactions,ui_text_fit}.lua`, `tools/validation/results_standings_probe.py` (L-04) | `git revert fd61072` (danach: ein Foto-Finish ist wieder unbenannt, die Enthüllung läuft nach `SAVED HIGHLIGHTS` erneut, gehämmertes Esc/Enter verlässt das Finale bis zum Titelbild, die Platte des Champions ist in der Totalen verdeckt, ein übersprungenes Podium jubelt noch einmal, die Gesten kennen kein Zerwürfnis; Paket 12 bleibt) |
| `7c6860b` (3/3) Dokumentation, Belege | Teil I in `07-menu-improvements.md`, 03 Teil G (und die Berichtigung in F3), 11 Teil O, 12, README, `CHANGELOG.md`, `docs/character-reactions.md`, `docs/ui-rework-2-0.md`, `artifacts/finish-call/*`, `screenshots/package-13/*` (`git log --grep "package 13 (3/3)"`) | `git revert 7c6860b` (zuerst; das Hash-Nachtrags-Commit (4/4) davor mitnehmen) |

**Folgeauftrag („bitte fixen“), zwei weitere Commits:**

| Commit | Inhalt | Rückbau |
|---|---|---|
| `f23607a` (Folgeauftrag 1/2) Code, Tests, Werkzeug | `game/content/foundation/reactions.{json,lua}` (nur der Schlüssel `photo_gap` → `close_gap`), `game/core/reactions/{controller,finish}.lua`, `game/app/flow.lua`, `game/ui/presentation/{driver_preview,podium,podium_scene}.lua`, `game/ui/championship/{ceremony,finish}.lua`, `tests/{championship_finish,reactions}.lua`, `tools/defold`, `tools/validation/finish_call_probe.py` | `git revert f23607a` (danach: `photo_gap` heißt wieder so, Esc nach der Enthüllung beendet die Gesten nicht mehr, kein Pokal-Schwenk im Finale; Paket 13 (1/3)–(4/4) bleibt) |
| dieser Dokumentations-Commit (Folgeauftrag 2/2, `git log --grep "package 13 follow-up (2/2)"`) | Teil I7 in `07-menu-improvements.md`, 03 Teil G, 11 Teil O, 12, README, CHANGELOG, `artifacts/finish-call/*`, `screenshots/package-13/*` | `git revert` dieses Commits (zuerst) |

Teilrückbau des Folgeauftrags ohne Revert: (h) nur der Pokal-Schwenk: in `podium.lua` `M.GLINT.gain` auf `0` setzen; (i) nur das Beenden der Gesten mit Esc: in `finish.lua` `else state.podium_hush=true end` durch `end` ersetzen; (j) nur die Umbenennung: `close_gap` in `reactions.json` / `controller.lua` zurück auf `photo_gap` und den Lua-Zwilling mit `tools/asset_import/shell_assets.py` (`generate.lua`) neu erzeugen.

Teilrückbau ohne Revert, jeweils eine Stelle: (a) nur die Plakette: in `finish.lua` die Zeile `local call_texts=finish_call.build(self,m)` und `finish_call.update(…)` streichen (die Karte und das Podium bleiben); (b) nur der Lichtblitz: in `podium.lua` `M.FLASH.gain` auf `0` setzen (oder in `M.pools` die Zeile `if flash>0 …` streichen; ohne Blitz ist `podium.flash` schon bei `reduced` null); (c) nur die Wiederholungs-Erkennung über Bildschirme hinweg: in `finish.lua` `model.replay(self.carry.result_id,state.finish_seen,r.race_id)` durch `self.carry.result_id==r.race_id` ersetzen (**nicht empfohlen**: die Enthüllung läuft nach dem Highlight wieder ab); (d) nur die Esc-/Enter-Sperre im Finale: in `ceremony.lua` die lokale Funktion `swallowed` auf `return false` kürzen (**nicht empfohlen**: bis zum Titelbild); (e) nur der Plattenabstand: in `ceremony.lua` `at_x=podium.spread(at_x)` streichen (die Platte des Champions ist dann in der Totalen wieder verdeckt); (f) nur die Endpose beim Überspringen: in `podium_scene.lua` `skipped and hold or intro` durch `intro` ersetzen (zweimal); (g) nur das Zerwürfnis: in `core/reactions/podium.lua` die Zeile `if feud then partner,partner_place=feud,feud_place end` streichen und `grudge=grudge` aus `ctx` nehmen (oder in `stage_data.lua` die Zeile `if mine and type(result.rival)…` streichen: dann trägt das Podium kein Zerwürfnis).
Die Probes `results_standings_probe.py` (außer L-04), `menu_probe.py`, `menu_finish_probe.py`, `championship_probe.py` sind für beide Stände gültig. Spielstände: keine Format- oder `VERSION`-Änderung (`state.finish_seen` lebt nur in der Sitzung). Lokale Rohdaten (gitignoriert, löschbar): `build/finish-pkg13-{before,after,after2,after3,final,commit,fix1,fix2,fix3,final2}-frozen` (je ≈ 180 MB), `build/evidence/finish-pkg13/`, die Hilfsskripte `build/finish-pkg13-*.sh|py` und `build/results-pkg12-p13final-frozen` (Verknüpfung).
Die Commits liegen in `main` und auf `origin`; zurückgenommen wird mit einem Revert-Commit (nie mit einem Umschreiben der Historie), neueste zuerst: `git revert --no-commit bc21e59 f23607a 3dedbea 7c6860b fd61072 5beaac1 && git commit -m "Revert UI sprint 2 package 13"` (oder `$(git log --format=%h --grep="package 13" 7ae4741..main)`). Der Branch `ui-ux-sprint-2-package-13-photo-finish-podium` existiert nicht mehr.

## Umsetzungspaket 14 — Riff Rewind: Einstieg, Highlight-Auswahl und Playback-Bedienung (Branch `ui-ux-sprint-2-package-14-riff-rewind-access`, Ausgangspunkt `main @ e253d1d`; **per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht; `main` = `origin/main` @ `31c4561` (plus ein Dokumentations-Commit zum Merge-Stand)**)

Nur die Darstellung und Bedienung der vier Rewind-Bildschirme, ein Schritt-Adapter der Wiedergabe in `game/main`, ein Entwicklungs-Fixture, Messwerkzeug, Tests und Dokumentation; **kein** Eingriff in `game.project`, App-Manifeste, `assets`, `game/content`, `game/worlds` und **keine Datei unter `game/core`** (`git diff e253d1d -- game.project game/core game/content game/worlds assets` ist leer). Spielstände: keine Format- oder `VERSION`-Änderung (die Rewind-Dateien `rewind-v1-N.json` sind unberührt).

| Commit | Inhalt | Rückbau |
|---|---|---|
| `0cc1e95` (1/3) Messwerkzeug | `tools/validation/rewind_access_probe.py`, `tools/defold` (`rewind-access-smoke`), `game/main/rewind_probe.lua` + zwei Zeilen in `game/main/runtime.lua` (nur Entwicklung: `racing.rewind_fixture`) | `git revert 0cc1e95` (nach dem Revert von `e7ed721`) |
| `e7ed721` (2/3) Oberfläche, Bedienung, Schutz, Bibliothek | `game/ui/rewind/{screen,model}.lua`, `game/app/{rewind_flow,input_router}.lua`, `game/main/{rewind,shell}.lua`, `game/ui/common/hover.lua`, `tests/{rewind_ui,rewind_flow,rewind_input,ui_text_fit,ui_main_menu}.lua`, `tests/test_rewind.py` | `git revert e7ed721` (die vier Bildschirme und der Router sind dann wieder wie auf `e253d1d`; die Tests und die Probe-Fälle, die die neue Bedienung prüfen, fallen mit) |
| `5be6358` (Probe) | `tools/validation/rewind_access_probe.py`: die NEXT-Prüfungen vertragen eine Wiedergabe, die auf einem langsamen Fenster von selbst weiterlief | `git revert 5be6358` |
| `954c04b` (2b) REDUCED MOTION | `model.dims` und seine drei Zeilen in `screen.lua`, `tests/rewind_ui.lua` | `git revert 954c04b` |
| `70899a7` (2c) Probe | `rewind_access_probe.py` (Fall `saved-play`, Etikett des armierten DELETE), eine Entwicklungs-Print-Zeile in `screen.lua` (`SHELL_REWIND_ARM … label=`), `rewind_probe.py` / `rewind_library_probe.py` (Wartezeit, DELETE mit zwei Drücken) | `git revert 70899a7` |
| dieser Dokumentations-Commit (3/3, `git log --grep "package 14 (3/3)"`) | Teil J in `07-menu-improvements.md`, 03 Teil H, 11 Teil P (und die Zeilen R-09 / R-20 / O-11), 12, README, `CHANGELOG.md`, `docs/riff-rewind.md`, `tools/validation/{rewind_access_probe,rewind_probe,rewind_library_probe}.py` (Fall `saved-play`, Wartezeiten und DELETE mit zweitem Tipp in den älteren Proben), `artifacts/rewind-access/`, `screenshots/package-14/` | `git revert` |

Teilrückbau ohne Revert, jeweils eine Stelle: (a) nur der Eintrittsschutz: in `ui/rewind/screen.lua` die Zeile `local guarded=…` auf `local guarded=false` setzen; (b) nur das zweite Antippen von DELETE: in `M.action` (Bibliothek) den Zweig `if self.carry.armed and … then … else M.arm(…) end` durch `view.send(command)` ersetzen; (c) nur die Space-Pause: in `app/input_router.lua` die zwei Zeilen `-- Space pauses …` und `elseif action.pressed and id==hash("drift") then flow.pause(self)` streichen; (d) nur NEXT / PAUSE / END: in `screen.lua` `playback` die drei `view.button`-Zeilen streichen (die Wiedergabe hat dann wieder nur die Tasten; `rewind_next` / `rewind_pause` bleiben ohne Aufrufer im Ablauf).
Die älteren Proben `rewind_probe.py` und `rewind_library_probe.py` sind für den **neuen** Stand angepasst (längere Wartezeit am Angebot, DELETE mit Rechts und zwei Drücken) und wurden **nicht erneut ausgeführt**; auf dem alten Stand taugt ihr DELETE-Schritt nicht mehr (dort geht man mit Runter zu DELETE). Die Commits liegen in `main` und auf `origin`; zurückgenommen wird mit einem Revert-Commit (nie mit einem Umschreiben der Historie), neueste zuerst: `git revert --no-commit 31c4561 70899a7 954c04b 5be6358 e7ed721 0cc1e95`, dann ein Commit.

## Umsetzungspaket 15 — Metal-World-1-Demo-Finale (Branch `ui-ux-sprint-2-package-15-demo-finale`, Ausgangspunkt `main @ 309d2fe`; **per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht**, ein Rückbau ist deshalb ein `git revert` in `main`)

| Was | Dateien | Rückbau |
|---|---|---|
| Rückblick im Finale (Modell, Spalte, Verdrahtung), Fußzeile je Zustand, Tab / Y, Tests | `game/ui/championship/{ceremony_model,ceremony,finish_tables,finish}.lua`, `game/ui/common/navigation.lua`, `game/app/input_router.lua`, `tests/{championship_finish,ui_text_fit,championship_setup}.lua`, `docs/ui-rework-2-0.md` | `git revert 0bc87ba` (Betreff „(1/3)“, der erste von vier) |
| `1 WIN` statt `1 WINS` | `game/ui/championship/{ceremony_model,ceremony}.lua`, `tests/championship_finish.lua` | `git revert f5fbc35` |
| Probe, Werkzeug-Eintrag, Probe-Fälle für das Rennziel | `tools/validation/demo_finale_probe.py`, `tools/validation/results_standings_probe.py` (Fälle `tables`, `tables-quick`), `tools/defold` (`demo-finale-smoke`) | `git revert e473b58` |
| Dokumentation, Belege | `docs/engineering/ui-ux-sprint-2/*`, `screenshots/package-15/`, `artifacts/demo-finale/`, `CHANGELOG.md` | `git revert` des Dokumentations-Commits (`git log -1 --format=%h -- docs/engineering/ui-ux-sprint-2/screenshots/package-15`) |

Teilrückbau ohne Revert, jeweils eine Stelle: (a) nur der Rückblick: in `ceremony.lua` `tables.build(self,{table_rows=m.rows,stages=m.stages,you=m.you,trophy=m.trophy},run.driver_id)` auf `{table_rows=m.rows}` zurücksetzen (die Ebene zeigt dann wieder nur die Tabelle, zentriert; die Modellfelder bleiben ungenutzt); (b) nur Tab / Y: in `input_router.lua` die Zeile `self.nav.tabs=…` und das Glied `or state.current=="CHAMPIONSHIP_CEREMONY"` in `self.nav.paging` streichen (die Fußzeilen nennen die Tasten dann wieder ohne Wirkung, R-07); (c) nur die Fußzeile: in `ceremony.lua` `model.footer(…)` in `enter` und `update` durch den alten festen Text `ENTER / A  CONTINUE    Y / TAB  FULL STANDINGS    ESC / B  SKIP SHOW` ersetzen.
Es wurde **nichts** am Speicherformat, an `game/core` oder an `game.project` geändert; ein Rückbau braucht deshalb keine Migration, und ein Spielstand, der mit diesem Stand geschrieben wurde, lädt unverändert im alten Stand (`ceremony_seen` und der Karriere-Eintrag sind dieselben Felder wie vorher). Die Commits liegen in `main` und auf `origin` (Fast-Forward-Merge, Branch gelöscht); zurückgenommen wird mit Revert-Commits (nie mit einem Umschreiben der Historie), neueste zuerst: `git revert --no-commit 82ad1ea e473b58 f5fbc35 0bc87ba`, dann ein Commit.

## Umsetzungspaket 16 — Einstellungen, Bedienungsoptionen und sichere Persistenz (Branch `ui-ux-sprint-2-package-16-settings`, Ausgangspunkt `main @ e9e9c43`; **per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht**, ein Rückbau ist deshalb ein `git revert` in `main`)

| Was | Dateien | Rückbau |
|---|---|---|
| Router-Fix des Tausch-Dialogs (F-09), REDUCED MOTION in den Einstellungen, Kategoriezeilen, RACE INTRO-Text, Tests (`settings_persistence` neu) | `game/app/input_router.lua`, `game/ui/settings/{screen,widgets,model,detail}.lua`, `tests/{ui_focus,ui_text_fit,settings_model,settings_persistence}.lua`, `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | `git revert 56140bc` (Betreff „(1/3)“) |
| Fixture `racing.settings_save`, `settings-save-smoke` | `game/app/settings_probe.lua`, `game/app/controller.script` (eine Zeile), `tools/validation/settings_save_probe.py`, `tools/defold` | `git revert 2f3af66` |
| Probe-Härtung (`shot()` ohne Doppelgänger, Orakel, Gameplay-Bild), Dokumentation, Belege | `tools/validation/{settings_probe,settings_save_probe}.py`, `docs/settings.md`, `docs/engineering/ui-ux-sprint-2/*`, `screenshots/package-16/`, `artifacts/settings/`, `CHANGELOG.md` | `git revert` des letzten Commits des Branches (`git log -1 --format=%h -- docs/engineering/ui-ux-sprint-2/screenshots/package-16`) |

Teilrückbau ohne Revert, jeweils eine Stelle: (a) nur der Router-Fix: in `input_router.lua` die Zeile `navigation.observe(self.nav,id,action)` im Zweig `state.current=="SETTINGS" and state.settings_binding` streichen (der Tausch-Dialog kann dann wieder von der gehaltenen Taste verstellt werden; `ui_focus` Abschnitt 9 wird rot); (b) nur REDUCED MOTION in den Einstellungen: in `screen.lua` `motion.travel((1-k)*12)` zu `(1-k)*12` und in `widgets.lua` `not motion.reduced and dt or nil` zu `dt` und `motion.reduced and goal or motion.damp(...)` zu `motion.damp(...)`; (c) nur die Texte: die vier Zeichenketten der Kategorien (`model.lua` `categories`, `detail.lua` `COPY`) und die Zeile `if d.id=="gameplay.race_intro" …` in `model.effect` (samt der Prüfung in `settings_model.lua`).
Es wurde **nichts** am Speicherformat, am Schema der Einstellungen, an `game/core` oder an `game.project` geändert; ein Rückbau braucht deshalb **keine Migration**, und ein Spielstand, der mit diesem Stand geschrieben wurde, lädt unverändert im alten Stand (gleiche Schlüssel, gleiche Werte). Die Commits liegen in `main` und auf `origin` (Fast-Forward-Merge, Branch gelöscht); zurückgenommen wird mit Revert-Commits (nie mit einem Umschreiben der Historie), neueste zuerst: `git revert --no-commit 6680786 2f3af66 56140bc`, dann ein Commit.


## Umsetzungspaket 17 — Accessibility, Controller-Feinschliff, Credits und Nebendialoge (Branch `ui-ux-sprint-2-package-17-accessibility`, Ausgangspunkt `main @ d2478fe`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` @ `878e78e`), Branch gelöscht**, ein Rückbau ist deshalb ein `git revert` in `main` (Commits `afb7e07`, `6584cd5`, `ffe5f93`, `baba52e`, `878e78e`, jeweils einzeln oder zusammen))

| Was | Dateien | Rückbau |
|---|---|---|
| Reduktionsoptionen in den Oberflächen (Intro-Blitz, Gleitwege, Pulse, Wackeln, Atmosphäre), ruhige HUD-Pfade, Credits-Robustheit, Tests | `game/ui/{intro,credits,results,coop,championship,pause,assists,race,title,main_menu,track_select,common,hud}/*` (Liste in [07-menu-improvements.md](07-menu-improvements.md) M4), `tests/ui_calm.lua`, `tests/test_ui_reduced_motion.py`, `tests/credits_ui.lua`, `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` (`ui_calm`) | `git revert afb7e07` |
| Engine-Probe, Werkzeug-Eintrag | `tools/validation/calm_probe.py`, `tools/defold` (`calm-smoke`) | `git revert 6584cd5` (die zwei Entwicklungs-Ausgaben `SHELL_INTRO_LIGHT` / `SHELL_CREDITS_SLIDE` stehen im Spiel-Commit `afb7e07` und sind ohne `racing.menu_probe=1` stumm) |
| Dokumentation, Belege | `docs/engineering/ui-ux-sprint-2/*`, `docs/settings.md`, `CHANGELOG.md`, `artifacts/accessibility/`, `screenshots/package-17/` | `git revert` des Dokumentations-Commits (`git log -1 --format=%h -- docs/engineering/ui-ux-sprint-2/artifacts/accessibility`) |

Teilrückbau ohne Revert, jeweils eine Stelle: (a) **nur der Intro-Blitz** wieder an: in `intro/screen.lua` `timeline.sample(self.time,calm)` auf `timeline.sample(self.time)` setzen (der Blitz und der Lichtbalken laufen dann wieder für alle; Logo-Schlag und Genre-Gleiten bleiben von REDUCED MOTION abhängig); (b) **nur die ruhigen Pulse** wieder an: in `calm.lua` `flashes` und `motion` auf `return false` setzen (alle Pfade des Pakets, auch die der Ambiente und des Podiums, verhalten sich dann wie ohne Option; REDUCED MOTION über `motion.reduced` wirkt weiter); (c) **nur REDUCED BRIGHT EFFECTS in den Menüs**: in `main_menu/ambience.lua` und `title/ambience.lua` die Zeile `if …reduced_brightness… then fade=fade*.5 end` streichen und in `credits/screen.lua` `.35` wieder durch `prefs.get("accessibility.reduced_brightness") and .18 or .35` ersetzen; (d) **nur die Credits-Robustheit**: in `credits/content.lua` den Zweig `if not raw then … return out end` in `legal_lines` durch `error(...)` ersetzen.
Es wurde **nichts** am Speicherformat, am Schema der Einstellungen, an `game/core` oder an `game.project` geändert; ein Rückbau braucht deshalb **keine Migration**, und ein Spielstand, der mit diesem Stand geschrieben wurde, lädt unverändert im alten Stand (gleiche Dateien, gleiche Schlüssel).

**Folgeauftrag „fix das" (Branch `ui-ux-sprint-2-package-17-accessibility`, Commits `baba52e` und `878e78e`):** getrennte Optionen (`calm.lua`, zehn Stellen), Optionstexte (`game/core/preferences/schema.lua`), Disabled-Kontrast (`common/tokens.lua`), ein Dialogpfad (`common/dialog.lua`, `settings/dialogs.lua`, `dialog_copy.lua`), Tests, `calm_probe.py` (vier Modi), Dokumentation. Rückbau: `git revert` dieses Commits. Teilrückbau ohne Revert: (a) **Disabled-Label wie vorher:** in `common/tokens.lua` `label={{.4,.44,.54,1},…}` und in `tests/ui_kit.lua` den Wertpin sowie die Untergrenze auf 3 zurücksetzen; (b) **nur die Optionstexte:** die zwei Beschreibungen in `schema.lua` zurücksetzen (Text, keine Migration); (c) **wieder eine ODER-Schaltung:** in `calm.lua` `flashes` und `motion` beide als `return prefs.get("accessibility.reduced_flashing") or prefs.get("accessibility.reduced_motion")` schreiben. Es wurde auch hier **nichts** am Speicherformat und an `game.project` geändert; die zwei Textänderungen im Schema berühren weder Schlüssel noch Werte, ein Spielstand lädt unverändert in beiden Richtungen.


## Umsetzungspaket 18 — Vector Fonts: isolierter Qualitäts- und Performance-Pilot (Branch `ui-ux-sprint-2-package-18-vector-fonts`, Ausgangspunkt `main @ 5c89043`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` @ `b3eb7f5`), Branch gelöscht**, ein Rückbau ist deshalb ein `git revert` in `main`)

| Was | Dateien | Rückbau |
|---|---|---|
| Rückbau des Sprint-2-Pilots (Revert von `0cebd23`, ein Konflikt in `w_position.lua` von Hand gelöst), Perf-Gruppe `AV` entfernt | `game/ui/fonts/hud_display_vector.font` (gelöscht), `game/ui/hud.gui`, `game/ui/hud/ui.lua`, `game/ui/hud/w_position.lua`, `tools/dev_lib/perf_groups.py`, `tools/validation/engine_args.py` (nur Kommentarbeispiel) | `git revert 624c663`; das stellt den Pilot samt Entwicklerschalter `racing.hud_vector_font` wieder her (standardmäßig aus, nichts im ausgelieferten Bild ändert sich) |
| Isolierter Messaufbau, Messdaten, Bilder, Dokumentation, Korrektur der vertauschten Glyph-Bank-Größen | `benchmarks/ui-vector-fonts/*`, `docs/engineering/ui-ux-sprint-2/{01,02,06,09,10,11,12,README}*`, `artifacts/vector-fonts/`, `screenshots/package-18/`, `docs/engineering/defold-1.14.1/{03,07,09,11}*`, `docs/engineering/blender-5.3/resource-profiling.md`, `CHANGELOG.md` | `git revert` des letzten Commits des Branches (`git log -1 --format=%h -- benchmarks/ui-vector-fonts`) |

Zurück auf den Stand vor dem Paket: Revert-Commits in `main`, nie ein Umschreiben der Historie: `git revert --no-commit b3eb7f5 624c663`, dann ein Commit (der Stand davor ist `5c89043`).
Es wurde **nichts** an `game.project` (SHA-256 `ce8129984f02d4da…`, unverändert), am App-Manifest, am Speicherformat, am Schema der Einstellungen, an `game/core`, `game/content`, `game/worlds` und `assets` geändert; ein Rückbau braucht deshalb **keine Migration**. Teilrückbau ohne Revert: nur das Messwerkzeug entfernen = `benchmarks/ui-vector-fonts/` löschen (nichts im Spiel oder in `./tools/validate` verweist darauf; `build/vector-font-ab/` ist erzeugter Zwischenstand und steht nicht im Repository).


## Umsetzungspaket 19 — Abschließender UI-QA-Pass und Integrationsbericht (Branch `ui-ux-sprint-2-package-19-final-qa`, Ausgangspunkt `main @ edb189d`; **per Fast-Forward in `main` gemergt und gepusht (Paket-Commits bis `be0c618`), der Branch ist gelöscht (`git branch -d`, vollständig in `main` enthalten, zuletzt `be0c618`)**, ein Rückbau ist deshalb ein `git revert` in `main`)

Das Paket hat **keinen** Spiel-, UI-, Daten- oder Projektcode geändert (`git diff edb189d -- game game.project native assets` ist leer; `game.project` SHA-256 beginnt mit `ce8129984f02d4da`, unverändert). Es hat ein Probe-Werkzeug erweitert, Messwerkzeuge für diesen Pass hinzugefügt und Dokumentation geschrieben. Ein Rückbau braucht deshalb **keine Migration** und kann das Spiel nicht verändern.

| Was | Dateien | Rückbau |
|---|---|---|
| Messkette, A/B-Wrapper, Tabellengeneratoren, Rohdaten der Performance, Register und Performance-Teil | `docs/engineering/ui-ux-sprint-2/artifacts/final-qa/*` (`chain.py`, `ab_wrapper.py`, `aggregate_ab.py`, `update_doc_tables.py`, `commit_list.py`), `10-performance.md` Teil F, `11-open-issues.md` Teil U | `git revert 4dc0e9e` (Betreff „(1/n)“) |
| Beenden per Controller in `menu-gamepad-smoke` | `tools/validation/menu_gamepad_probe.py` (nur Probe, nicht gebündelt, nicht in der Spiel-Engine) | `git revert b43b99a` |
| Kette in kurzen Schritten, Matrixgenerator, Daten der A/B-Läufe | `artifacts/final-qa/{chain,final_matrix}.py`, `artifacts/final-qa/data/{perf,drawcalls}/` | `git revert 15be1d9` |
| Matrizen, Layoutaudit, Bilder, Dokumentation, Changelog | `artifacts/final-qa/{update_matrix_docs,layout_summary,make_visual,lock_stats}.py`, `artifacts/final-qa/data/*`, `screenshots/package-19/`, `04`, `05`, `09`, `11`, `12`, README, `CHANGELOG.md` | `git revert 1c3c175` (Betreff „(4/n)“) |
| Nachlauf: Stufe 2, Bilder, Boxen-Befund, R-24 | `tools/validation/{pit_shots,championship}_probe.py` (nur Probes), `artifacts/final-qa/*`, `screenshots/package-19/`, `04`, `05`, `09`, `11`, `12`, README, `CHANGELOG.md` | `git revert 99bdd6a` (Betreff „(6/n)"). Das **Löschen der 251 Probe-Profile** macht ein Revert nicht rückgängig (Wegwerf-Profile der Probes, Liste in `data/probe-profiles-deleted.txt`) |
| Nachprüfung U-05: `pit-shots`-Probe korrigiert, Messskript, Rohzeilen | `tools/validation/pit_shots_probe.py` (nur Probe), `artifacts/final-qa/{pit_same_draw,final_matrix}.py`, `artifacts/final-qa/data/{pit-same-draw.txt,status.jsonl}`, `09`, `11`, `12`, README, `CHANGELOG.md` | `git revert` des Commits mit dem Betreff „(8/n)“. Der Baseline-Worktree `build/pkg19-base-tree` wurde dafür neu gebaut (`git worktree add --detach`, Cache-Verweis, `./tools/defold build`) und danach wieder entfernt (`unlink`, `git worktree remove --force`) |
| Commit-Liste im README | `README.md` (nur der Abschnitt zwischen den Markern `COMMITS`) | `git revert` des Commits „(8/n)“ (er hat die Liste bis `b045062` neu erzeugt) |

Zurück auf den Stand vor dem Paket: Revert-Commits in `main`, nie ein Umschreiben der Historie: `git revert --no-commit be0c618 b045062 99bdd6a 9209da4 1c3c175 15be1d9 b43b99a 4dc0e9e`, dann ein Commit (der Stand davor ist `edb189d`). Der lokale Branch `ui-ux-sprint-2-package-19-final-qa` (zuletzt `be0c618`) wurde nach dem Merge mit `git branch -d` gelöscht; die Commits liegen in `main`.

**Aufräumen, das zum Pass gehört (kein Teil der Commits):**

* Der **Baseline-Worktree** `build/pkg19-base-tree` (detached `9c41263`) wurde nach den Messungen **entfernt** (`unlink` des Cache-Verweises, dann `git worktree remove --force`; der gemeinsame Cache `.cache/` blieb unberührt). Die **saubere Engine** `build/pkg19-clean-engine/dmengine` (7,5 MB, gitignoriert) bleibt liegen, weil die Kette sie braucht; entfernen: `rm -r build/pkg19-clean-engine`.
* Die Rohdaten des Passes liegen in `build/evidence/pkg19/` (gitignoriert, auf Wunsch löschbar; die ausgewählten Belege sind in `artifacts/final-qa/data/` und `screenshots/package-19/` committet).
* Die Engine-Läufe hatten 251 isolierte Probe-Spielstände in `~/.local/share/riff_racers/` hinterlassen (R-24). Sie wurden auf Wunsch des Projektinhabers **gelöscht** (Liste: `artifacts/final-qa/data/probe-profiles-deleted.txt`); das ist **nicht rückholbar**, hat aber keinen Einfluss auf das Spiel (es waren Wegwerf-Profile der Probes). Älteres blieb unberührt: [11-open-issues.md](11-open-issues.md) U4.4.
* Die **Bridge-Variante der Debug-Engine** (U-01) wurde nicht zurückgebaut, weil die Ursache nicht gefunden wurde; wer eine saubere Engine im Standardpfad braucht, baut sie in einem frischen Worktree (`./tools/defold build`, die Größe der Datei 7,5 MB gegen 9,0 MB zeigt den Unterschied).
