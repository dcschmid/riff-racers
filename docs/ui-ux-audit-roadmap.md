# [EXECUTION CONTRACT] Riff Racers — UI/UX-Implementierungsplan

Der Audit vom 3. November ist abgeschlossen. Am **4. November 2026** wurde die erste Umsetzung freigegeben:
P0, die für Difficulty nötigen Core-Grundlagen aus P1, P2, der direkte Solo-Einstieg aus P3 und die früheren
Solo-Ergebnisaktionen aus P5. Die übrigen Pakete bleiben die Roadmap für spätere Iterationen.

Referenzen: [Masterplan](ui-ux-audit.md), [vollständiges Inventar](ui-ux-audit-inventory.md).

Der aktuelle Umsetzungs- und Prüfstand dieses freigegebenen Pakets steht in
[Erste UI-Iteration](ui-first-iteration.md); die Nachweise am Ende dieses Plans gehören weiterhin zum historischen Auditstand.
Die erste Iteration ist umgesetzt und geprüft: vollständiger Validator, Defold-Build und die ausgewählten
nativen Menü-/Renn-/Controllerprüfungen bestanden. Die noch nicht freigegebenen übrigen Roadmap-Pakete bleiben offen.

Am selben Tag wurde die zweite Etappe freigegeben: Main Menu und World/Track Select,
anschließend Pause und Solo-/Co-op-HUD. Der aktuelle Vertrag und Prüfstand stehen in
[Zweite UI-Iteration](ui-second-iteration.md). Diese Etappe ist umgesetzt; vollständiger Validator,
Build und gewählte native UI-/Renn-/Controllerprüfungen sind bestanden. Neue Fahrer-/Kartwahl, vollständige Settings-/Dialog-
und Ergebnisüberarbeitung, World-Theming und globale Motion-/Audio-Migration bleiben spätere Pakete.

Die dritte Etappe wurde anschließend freigegeben: Settings, Dialoge/Status und der sichere Reconnect-Abbruch.
Vertrag und tatsächlicher Prüfstand: [Dritte UI-Iteration](ui-third-iteration.md). World-Theming,
globale Motion-/Audio-Regeln und Co-op-Lobby-/Ergebnisgestaltung sind damit noch nicht umgesetzt.
Die dritte Etappe ist abgeschlossen: vollständiger Validator (336 Lua-Dateien / 244 Python-Tests),
Build und die dokumentierten nativen Settings-/Fehler-/Reconnect-/Rennprüfungen bestanden.

## Ziel und unveränderliche Grenzen

Schneller, konsistenter, genre-neutraler Weg vom Hauptmenü zum Rennen und zurück. Vorrang haben Difficulty/Start, Ergebnisaktionen, sichere Rückwege und gemeinsam verwendete visuelle Grundlagen.

- Defold **1.14.0**, native GUI/Lua und vorhandene Render-/Proxy-/Inputverträge.
- Immer zwölf Fahrer; Tier-Runden **3/5/7/9/11**. AI-, Reward-, Physics-, Checkpoint-, Recovery-, Wetter- und Tourregeln bleiben unverändert.
- Keine Änderungen an `assets/source`, keine neue Engine, keine externe UI-Runtime, keine automatische Garage-/Roster-/3D-Rekonstruktion.
- Keine Änderung von `game.project` oder Dependencies ohne den dafür geltenden ausdrücklichen Auftrag. Der Plan benötigt solche Änderungen derzeit nicht.
- Generatorquellen ändern, nicht generierte Registry-/Foundation-Dateien von Hand. Bei tatsächlichen Inhaltsänderungen die passenden Generatoren und Validatoren verwenden.
- Pro Paket ein abnehmbarer Stand; kein Sammelrewrite. Bestehende APIs bewahren; Aufrufer/Probes bei bewusst geänderten UI-Verträgen im selben Paket migrieren.
- Vor neuen Engine-API-Verwendungen Defold-MCP wieder verfügbar machen bzw. versionsgebundene offizielle 1.14.0-Referenz prüfen. Bei MCP-Aufrufen immer `version: "1.14.0"`.

## 1. Reihenfolge und Abhängigkeiten

```mermaid
flowchart LR
    P0["P0: Baseline + isolierte Fehler"] --> P1["P1: Core-Tokens / Fokusvertrag"]
    P1 --> P2["P2: Difficulty + Start"]
    P2 --> P3["P3: Main-/Track-Navigation"]
    P3 --> P4["P4: Auswahlansichten"]
    P2 --> P5["P5: Results / Pause"]
    P5 --> P6["P6: Solo-/Co-op-HUD"]
    P4 --> P7["P7: Settings / Dialoge"]
    P6 --> P8["P8: World-Theming"]
    P7 --> P8
    P8 --> P9["P9: Motion / Audio-Feedback"]
    P9 --> P10["P10: Gesamtregression"]
```

Diese Reihenfolge zieht Ergebnisse/Pause vor den großen HUD-Feinschliff: Der schnelle Wiederholungsweg ist neben Difficulty der größte belegte UX-Gewinn. Der Co-op-Guidance- und Save-Status-Fehler wird zuvor klein und isoliert behandelt, damit er nicht auf eine spätere Designmigration warten muss.

## 2. Konkrete Arbeitspakete

### P0 — Reproduzierbare Baseline und zwei isolierte Korrekturen

**Ziel:** Auditbefunde reproduzieren, Screenshots/Launchdaten sichern; H02 und H04 ohne sonstige Umgestaltung beheben.

**Reihenfolge / Dateien:**

1. Aktuellen Arbeitsbaum und bestehende Nutzerarbeit erfassen, Referenzbilder aufnehmen; keine unversionierten Assets zurücksetzen.
2. [coop/hud.lua](../game/ui/coop/hud.lua): Richtung gegen die vorhandene Konvention von `hud/derive.lua`/`w_guidance.lua` korrigieren. Wenn nur Textzuordnung betroffen ist, zunächst genau dort begrenzt ändern.
3. `game/ui/results/{reveal,screen}.lua` und gegebenenfalls vorhandene `layout.lua`: Save-Pending-Zeile im Solo-Rahmen ergänzen; `result.save_pending`/Profile-Pending lesen. Kein Commit-/Save-Rewrite.
4. Bestehende Testdateien `tests/hud_ui.lua`, `tests/results_model.lua`, `tools/validation/results_shots_probe.py` um gezielte Links-/Rechts- bzw. Save-Failure-Fälle erweitern, soweit die reinen Modelle die jeweilige Aussage prüfen können. Darstellung zusätzlich nativ prüfen.

**Risiken:** Vorzeichen nicht versehentlich in Physics/Steering ändern; Fehlerhinweis darf Footer/Actionbar nicht verdecken; Save-Failure braucht isoliertes QA-Profil.

**Abnahme:** Beide Co-op-Spieler erhalten richtigen Richtungshinweis; Solo zeigt Speicherproblem sichtbar, beim Verlassen bleibt bestehender Retry erhalten. Normaler Rennlauf identisch.

**Rücknahme:** Nur die beiden darstellenden Änderungen zurücknehmen; keine Save-/Contentmigration entsteht.

### P1 — Gemeinsame visuelle Grundlage und kleiner Fokusvertrag

**Ziel:** Eine semantische Tokenquelle ohne globale Layoutumstellung.

**Dateien, in dieser Reihenfolge:**

1. **Neu vorgeschlagen:** `game/ui/common/tokens.lua`, reines Lua mit Farbrollen, Typorollen, Abständen und wenigen Motionwerten. Keine `gui`-/`vmath`-/App-Imports.
2. `game/ui/title/hud.lua`, `common/view.lua`, `common/setup/tokens.lua`, `hud/tokens.lua`: Kompatibilitätsfelder aus Core ableiten. Zunächst Farbe/Größe unverändert abbilden, dann bewusst die freigegebene Palette in einem Pilot-Screen anwenden.
3. `common/chrome.lua`, `common/setup/skin.lua`: identische semantische Primary-/Secondary-/Focuszustände konsumieren; Scaffolds noch nicht zusammenlegen.
4. Fokusverbindungen zuerst in `common/view.lua` erweitern, falls innerhalb der Modulgröße sinnvoll. **Nur bei Bedarf neu:** `common/focus.lua`, eine kleine pure Zuordnung für semantische Keys und Richtungsverbindungen. Bestehende `view.focus/move/move_row`-Aufrufer bleiben gültig.
5. `tests/ui_motion.lua`, `tests/setup_model.lua`, `tests/hud_ui.lua`: nur echte Token-/Fokusinvarianten, kein Snapshot jeder Koordinate.

**Wiederverwendung:** `view.button/target/hit`, `controls.fit`, `widgets.help`, vorhandene Fonts/Icons/Surface-Texturen.

**Risiken:** Farben als 3er/4er-Tabelle, Premultiplied-Alpha-/Additivkontrakte und getrennte Fontbasisgrößen erhalten. Title-HUD darf danach nicht über Rückimporte einen Zyklus zu Tokens erzeugen.

**Abnahme:** Pure Tokens laden ohne Engine; bestehende API-Felder funktionieren; ein Pilot zeigt Focus/Selected/Disabled unterscheidbar und mit geprüften Kontrastpaaren. Keine neue Font-/Atlasdatei.

### P2 — Difficulty und unmittelbarer Rennstart

**Ziel:** Hauptbaustelle H01 vollständig lösen, nicht nur die Karten anders anordnen.

**Dateien, in dieser Reihenfolge:**

1. `game/ui/difficulty/model.lua`: ein aktiver Index/ID, keine unabhängige Preview/Committed-Darstellung. Daten weiterhin von `core/race/difficulty`.
2. `difficulty/layout.lua`, `cards.lua`, `detail.lua`: horizontale fünfteilige Auswahl, zentraler 12-Racers/Laps-Wertblock, Fans/Skill sekundär, feste CTA-Zone.
3. `difficulty/screen.lua`: Left/Right/Klick selektiert direkt; Enter/A auf Auswahl/Start sendet `launch_race`; Down erreicht Start unmittelbar. Assists/Back haben explizite Verbindungen und eigene Confirm-Wirkung.
4. `common/view.lua`/optionales `common/focus.lua`: nur notwendige Pointer-/Fokushelfer; Klick außerhalb Buttons bleibt wirkungslos.
5. `shell.gui_script`: Fokusrestoration über bestehende Carry-/Screenwechselgrenze ergänzen, soweit P2 es braucht. Keine GUI-Nodes in `state` speichern.
6. `app/flow.lua`, `app/race_options.lua`, `core/race/difficulty.lua` zunächst **nur als geprüfte Abhängigkeiten**. Nur wenn die Auswahlübergabe es tatsächlich benötigt, Flow anpassen; Race-Regeln nicht ändern.
7. `tests/setup_model.lua` und die betroffenen QA-Aufrufer an den bewussten UX-Vertrag anpassen.

**Betroffene Probes:** `tools/validation/setup_shots_probe.py`, `menu_probe.py`, `menu_gamepad_probe.py`, `pre_race_probe.py`, `assists_probe.py`; weitere Treffer auf `SHELL_FOCUS DIFFICULTY 6`, dreimal Down und `SHELL_DIFFICULTY` prüfen. Alte Fokusnummern sind Testannahmen, keine Produktanforderung.

**Persistenz:** Bewusste Auswahl aktualisiert bestehendes `state.settings.difficulty` und nutzt `save_settings`. Hover/Fokusrestoration speichert nicht. Bei gemessenem Write-Spam nur Save-Aufträge bündeln, kein zweites Difficulty-Saveformat. Back- und Start-Flush testen.

**Risiken:** Enter darf Assists/Back nicht als Start behandeln; Alias-/Held-Key-Doppelauslösung; Return aus Assists; Error-Rebuild; Co-op-Tourstart vs. gelocktes Resume; ungültige gespeicherte ID.

**Abnahme:** AC01–05 für Difficulty, fünf Tiers × fünf Tracks × Solo/Co-op; Start vom Auswahlbereich mit einem Confirm. Fahrerzahl, Laps, AI-/Rewards/Assists-Snapshot identisch zur Baseline.

**Rücknahme:** Präsentation und Probes zusammen revertierbar; keine Core-Datenmigration.

### P3 — Main Menu, Back und direkter Trackeinstieg

**Ziel:** Main Menu → Track → Setup → Start; World Select optional, Kontext erhalten.

**Dateien:** `app/flow.lua`, `app/results_nav.lua`, `app/state.lua`, `ui/main_menu/{screen,panels,hud}.lua`, `ui/track_select/{screen,model}.lua`, `tests/shell.lua`, `tests/select_model.lua`, Menü-/Pre-Race-Probes.

**Schritte:**

1. `play` setzt Solo und öffnet Track-Stufe mit gültigem aktuellem oder Campaign-empfohlenem Track. Erstbesuch vs. Rückkehr explizit behandeln.
2. World-Stufe bleibt über Change World und später Weltleiste erreichbar. Keine Freischaltung wird verändert.
3. Rückkehrziel/Fokus als kleine Datenwerte im existierenden State/Carry halten. Kein universeller Stack mit paralleler Screen-State-Machine.
4. Back-Kette, New-Unlock-Marker und Co-op-Single-Race-Return prüfen. `flow.showcase` bleibt bis P8 bei tatsächlichem Welt-Content, ohne fiktive Welten zu laden.

**Risiken:** Pausenabbruch benutzt heute denselben `track_select`-Befehl; diese destruktive Route muss weiterhin bestätigen. Catalog-Locks auch bei Results/Next Track als zweite Guard beibehalten.

**Abnahme:** Startauftrag in drei Confirms ab SOLO; Locked-Tracks starten nie; zweimal Back aus Setup führt verständlich über Track zum Main Menu. Kontext bleibt während eines Besuchs stabil, Spielstandschema unverändert.

### P4 — Track-/World-/Spieleridentitätskarten konsolidieren

**Ziel:** Bestehende Auswahlansichten visuell und sprachlich vereinheitlichen.

**Dateien:** `ui/track_select/{world,track,rail,layout,model}.lua`, `ui/coop/{card,identity,layout,model,select}.lua`, `common/setup/skin.lua`, `common/{icons,widgets}.lua`, `tests/select_model.lua`, `tests/lobby_model.lua`, `select_shots_probe.py`, `coop_shots_probe.py`.

**Schritte:** Name/Bild/Handlung priorisieren; Intensität vs. Difficulty erklären; Selected/Focused/Locked gemeinsam darstellen; Trackrail und Weltübersicht behalten; lange Namen messen. Co-op-Moduswahl nach gleichen Tokens gestalten, ohne Beitrittslogik umzuschreiben.

**Nicht Teil dieses Pakets:** Neue Solo-Fahrerwahl, Kartwahl oder Garage. Ein späterer Produktauftrag müsste verfügbare Roster-Einträge, Paarung, Animation/Preview, Default, Speichern und Launch-Schnittstelle gesondert definieren. Vorhandene festen Co-op-Portraits sind keine fertige Auswahlbibliothek für zwölf Fahrer.

**Risiken:** Korrekte Roster-/Kartzuordnung und `driver.kart_asset` behalten; keine Render-/Assetneuproduktion aus UI-Polish ableiten.

**Abnahme:** Aktuelle fünf Tracks inklusive Lock-/Trophäen-/NEW-Zuständen; zwei Co-op-Identitäten; Bildseitenverhältnisse und lange Copy passen in alle Zielgrößen.

### P5 — Ergebnisaktionen, Pause und sichere Rückwege

**Ziel:** Wiederholen mit einem Confirm nach Finalisierung; Difficulty/Track/Main Menu direkt erreichbar; Settings näher im Pausemenü.

**Dateien:** `ui/results/{model,reveal,screen,layout,pages,upnext}.lua`, `ui/coop/results.lua`, `app/{results_nav,flow,pause_flow}.lua`, `ui/pause/{model,screen}.lua`, `ui/race/screen.lua`, `app/input_router.lua`.

**Schritte:**

1. Im bestehenden Results-Modell Aktionen vom gewählten Detailpage lösen. Ergebnis-/Performance-/Field-Module weiterverwenden.
2. **Bei nachgewiesener Wiederverwendung** eine kleine `common/actionbar.lua` für Layout/Button-Aufbau und semantische Fokuskeys hinzufügen. Sonst bestehende Button-/Skin-Helfer direkt nutzen. Keine Actionbar als neuen Command-Router.
3. `results_nav.lua` um Same-track-Setup erweitern; Lock, Mode, Tour und aktuellen Track korrekt übernehmen. Der neue Befehl ist vorgeschlagen, noch nicht vorhanden.
4. Permanent sichtbare Actions nach `results_final`: Race Again, Change Difficulty, Change Track, Next Track sofern verfügbar, Details, Main Menu. Race Again Default; bei gelockter Tour passende Touraktionen statt ungültigem Retry.
5. Results-Back einheitlich zu Track Select. Detailseiten können im gemeinsamen Result-Rahmen wechseln, die Actions bleiben verfügbar.
6. Pause-Reihenfolge auf Resume, Settings, Retry, Track Select, Controls, Main Menu ändern. Confirm-No und Öffnerfokus erhalten.
7. Reconnect-Back vor Rennabbruch über vorhandenen sicheren Dialogvertrag führen; Claim-/Restore-Routing bleibt im Router.

**Nur gelesene Abhängigkeiten:** `app/results_flow.lua`, `core/results/complete.lua`, `core/progression/profile.lua`, `core/coop/tour.lua`. Klassifikation, 20-s-Timeout, immutable Finishzeiten und race-id-Commit unverändert.

**Tests:** `tests/results_model.lua`, `tests/pause_model.lua`, `tests/shell.lua`, `tests/lobby_router.lua`; `results_shots_probe.py`, `menu_finish_probe.py`, `menu_probe.py`, `coop_probe.py`. Rebuild/Resize/Skip während Reveal; Save-Failure; bereits vergebene Rewards; finale Tourleg; Continue ohne Next Track.

**Risiken:** Frühe Actions dürfen keinen zweiten Award auslösen oder ein unfinalisiertes Resultat verlassen. Optionales Performance darf bei neuem Render/Rebuild keine Cue-Ledger verlieren.

**Abnahme:** AC06/08/13/15; keine Pflicht-Performance-Seite vor Retry; kein Race-Resume aus Settings-Back; sicherer Reconnect-Abbruch.

### P6 — HUD-Lesbarkeit und Co-op angleichen

**Ziel:** Verständliche Informationen über alle Umgebungen, ohne Gameplay- oder Render-Rewrite.

**Dateien:** `ui/hud/{layout,tokens,ui,hud,present,derive}.lua`, `w_position.lua`, `w_times.lua`, `w_weather.lua`, `w_guidance.lua`, `w_groove.lua`, `w_callouts.lua`; `ui/coop/hud.lua`, `hud.gui_script`.

**Schritte:**

1. Wetter zu echten TR-Extents/Scrim aufnehmen; Skalierung 90–120 % bei Bounds-Berechnung berücksichtigen. Erst Vertrag korrigieren, dann Layout.
2. Kontrastflächen und Typorollen über Core-Tokens; Position/Lap priorisieren; Guidance gegen reale Streckensicht optimieren.
3. Gemeinsame Datenableitungen für Co-op verwenden. Entrant-aware Solo-Modell pro Spieler nur dann instanziieren, wenn es ohne unerwünschte Audio-/Event-/Queue-Duplikation funktioniert.
4. Co-op-Viewportlayout als eigene Geometrie behalten. Gemeinsame Wetteranzeige nur bei gemeinsamem Zustand; kein doppelter langer Text.
5. Bestehende Sessionreset-/Pause-/Finish-/Queue-Invarianten unverändert testen.

**Tests:** `tests/hud_ui.lua`, `tests/hud_model.lua`, bestehende `hud_shots_probe.py`, `settings_hud_probe.py`, `coop_probe.py`; offizielle Engine-Screenshots bei Tageslicht, Nacht, Regen, Schnee, Thunderforge-Umgebung und tatsächlichen hellen Blitzframes.

**Risiken:** 256-Node-Limit und beide HUDs können zeitweise innerhalb derselben GUI existieren. Build-/Node-Peak messen; kein pauschales Limitanheben. Geometriechecks müssen reale Widgetmaße lesen statt nur alte Gruppenboxen zu bestätigen.

**Abnahme:** AC09–14, keine HUDüberlappung/Viewportüberschreitung; gleiche Gameplay-Snapshots; keine Behauptung, dass reine Lua-Tests Renderlesbarkeit beweisen.

### P7 — Settings, Dialoge, Status und Text

**Ziel:** Bestehende leistungsfähige Settings leichter verständlich machen.

**Dateien:** `ui/settings/{screen,sections,widgets,detail,dialogs,model}.lua`, `common/{dialog,widgets,controls}.lua`, `ui/credits/{measure,wrap}.lua` als geprüfte Wiederverwendung; ggf. `core/preferences/schema.lua` nur für eindeutig nötige Beschreibungs-/Metadaten.

**Schritte:** Wirkungszeitpunkt pro Option, klare Fokuszonen, verständlicher Save-/Gerätestatus; Modal-Aktionsverben präzisieren; vorhandene Dialog-Reducer beibehalten. Einheitliche Textmessung für lange Copy; erst bei tatsächlicher Lokalisierung Glyphen erweitern.

**Neue Module:** Kein globaler Notification-Eventbus. Falls mehrere Besitzer denselben Notice-Aufbau brauchen, kleine `common/widgets`-Funktion; Lebensdauer/Recovery bleiben beim Besitzer. Keine neue Preferences-Storage-Schicht.

**Tests:** `tests/settings_model.lua`, `tests/controls_model.lua`, `tests/credits_ui.lua`, `tests/test_credits_parse.py`; `settings_probe.py`, `settings_gamepad_probe.py`, `settings_hud_probe.py`, `credits_probe.py`. Reset-All/Category/Device, Capture/Swap/Cancel/Disconnect, Display Restart/Later, Read-only-Profil, Save-Failure und Pause-Rückweg.

**Risiken:** „Reset UI“ darf nicht Progress löschen; Fontglyphen erweitern kann Cache/Atlasgröße ändern. Native Screenreader-Unterstützung ist kein durch UI-Nodes automatisch verfügbares Feature; nicht als Ergebnis dieses Pakets versprechen.

**Abnahme:** Alle Optionen weiterhin erreichbar; bestehende gebündelte Lizenztexte und Einstellungen bleiben erhalten; keine Pflichttexte unlesbar verkleinert.

### P8 — Datenbasierter World Theme Layer

**Ziel:** Core unabhängig vom Musikgenre; keine duplizierten Screens pro Welt.

**Dateien:** **Neu vorgeschlagen** `game/ui/common/theme.lua`, optional reine `game/content/ui_themes.lua`; bestehende `common/tokens.lua`, `app/flow.lua`, `common/chrome.lua`, `results/reveal.lua`, `hud/tokens.lua`; bei tatsächlicher Registry-Erweiterung `game/content/worlds.json`, [tools/asset_import/shell_assets.py](../tools/asset_import/shell_assets.py) und `tests/test_shell_assets.py`.

**Schritte:**

1. Minimalen Theme-Datenvertrag und erlaubte Overrides validieren. Ein Default und ein Metal-Mapping genügen; keine Genres für unregistrierte Welten festlegen.
2. Weltakzent überall über denselben Resolver beziehen. Status, Focus, CTA-Position und Input unveränderlich halten.
3. `flow.showcase` nur dann auf den gewählten Weltkatalogeintrag umstellen, wenn dieser einen gültigen registrierten Proxy/Kamera enthält; sinnvoller Core-Fallback. Kein ungefragtes Erzeugen neuer Stage-Collections.
4. Vorhandene Audioservice-Cues optional per Theme-ID referenzieren; UI-Mixbus und Musik-Hooks getrennt.
5. Mit einem **Test-Datenobjekt**, nicht erfundener Produktionswelt, nachweisen, dass zusätzliche Themes ohne Screenkopie funktionieren.
6. Atlas-/Resident-Speicher für den späteren 50-Track-Zielumfang schätzen/messen; erst bei Bedarf bestehende Preview-Ladegrenzen erweitern.

**Risiken:** `registry.lua` ist generiert; verändertes Schema darf Generator/Validator nicht umgehen. Laden weiterer Weltbilder kann den persistenten Shell-Speicher vergrößern. Audio-/Showcase-Lifetime nicht vom Theme-Resolver mutieren lassen.

**Abnahme:** AC16/18; Default-Fallback; identischer Fokusgraph/CTA-Bounds über Themes; keine doppelte GUI, keine neue Runtime-Library.

### P9 — Gemeinsame Motion- und Feedback-Policy

**Ziel:** Lebendig, aber unmittelbar bedienbar und ruhig schaltbar.

**Dateien:** `common/{motion,transition,commands,audio}.lua`, `common/setup/{flow,scene,tokens}.lua`, `intro/{screen,timeline}.lua`, `title/{screen,ambience}.lua`, `main_menu/{screen,panels,ambience}.lua`, `credits/screen.lua`, `results/cues.lua`, HUD-Widgets.

**Schritte:** Fokus-/Press-/Übergangsdauern vereinheitlichen; `reduced_flashing`/`reduced_brightness` zentral anwenden; unnötige Eingabesperren beim Eintritt entfernen, Leave-/Release-Gates behalten. Sounds aus vorhandener Registry verwenden, keine Audioasset-Produktion voraussetzen.

**Risiken:** UI-Animation darf keinen Rennzeitpunkt kontrollieren; Guard-Entfernung kann Doppelauslösung erzeugen. Eine neue Reduced-Motion-Preference erst nach expliziter Produktentscheidung und dann über vorhandenes Schema.

**Abnahme:** AC05/12/13; mit UI-Sound null vollständig verständlich; ruhige Variante auf allen Screens. Tatsächliche Blitzsequenzen gesondert messen.

### P10 — Vollständige UX-/Regression-Abnahme

**Ziel:** Vorher-/Nachher-Beleg statt nur optischer Freigabe.

**Dateien:** Bestehende Tests/Probes aus P0–P9; `docs/{ui-architecture,game-flow,pre-race-ui,hud,results,settings,local-coop-ui}.md` an endgültiges Verhalten anpassen.

**Ausführung:**

1. Alle Tests auf bewusst geänderte UI-Verträge prüfen; alte festgeschriebene Fokusnummern nur dort ersetzen, wo die Produktinteraktion geändert wurde.
2. Aktionszahlen aus §6 des Masterplans mit festen Start-Fixtures wiederholen; Median-/Fehlbedienungszeiten anschließend in kurzen Nutzertests messen. Keine Zeitersparnis aus Tastenzahlen allein behaupten.
3. Auflösungs-/Wetter-/HUDskalierungs- und Inputmatrix ausführen; physische Controller und mehrere angeschlossene Geräte einschließen.
4. Normaler Flow, Reconnect, Hold/Repeat, Error-Rebuild, Save-Failure, Read-only-Profil, Retry/Next Track/Tour und mehrfaches Zurück testen.
5. Gleiche Seeds/Launchdaten gegen Baseline vergleichen; AI-/Reward-/Difficultydateien dürfen keinen beiläufigen Diff haben.
6. Draw-/Node-/Textur-/Speicherprofil vor/nach wiederholten Wechseln dokumentieren. Erst dann zusätzliche Optimierungen begründen.

**Abnahme:** Alle AC01–19 erfüllt oder explizit mit Scope/Begründung offen geführt. Kein Release allein aufgrund eines erfolgreichen Builds.

## 3. Testanforderungen und autoritative Werkzeuge

Nach Code-/Contentänderungen mindestens:

```sh
./tools/validate
./tools/defold build
```

Nach Rendering-/HUD-/Gameplaydarstellung zusätzlich:

```sh
./tools/defold smoke
```

Nach Navigation/Input-/Controlleränderungen zusätzlich:

```sh
./tools/defold input-smoke
```

Je betroffenem Paket vorhandene Prüfpfade auswählen, zum Beispiel:

```sh
./tools/defold menu-smoke
./tools/defold menu-gamepad-smoke
./tools/defold pre-race-smoke --cases keyboard,gamepad,layout
./tools/defold setup-shots --cases difficulty,assists,rebuild
./tools/defold select-shots
./tools/defold menu-finish-smoke
./tools/defold results-shots
./tools/defold settings-smoke
./tools/defold settings-gamepad-smoke
./tools/defold settings-hud-smoke
./tools/defold assists-smoke
./tools/defold coop-smoke
./tools/defold hud-shots
./tools/defold shell-shots
```

Nicht jede Zeile nach jeder Farbänderung wiederholen. Tests nach neuem Risiko wählen und erst bei neuen Fehlern/Änderungen ausweiten. Wrapper bauen vor vielen Probes erneut; nicht parallel starten und nicht gleichzeitig mit MCP-Builds ausführen. Ein archivierter Lauf braucht nach Edits einen neuen Build/Restart; Hot Reload allein reicht hier nicht.

Die `*-shots`-/Smoke-Pfade benötigen teilweise `xvfb-run`; auf diesem Rechner fehlte es im Audit. Das ist ein Laufzeitwerkzeugproblem, kein Grund, einen erfolgreichen Grafiktest zu behaupten. Für die Auditaufnahmen wurde die bestehende Automation Bridge mit aktuellem separaten Archiv und isoliertem Profil benutzt. Diese Alternative ersetzt nicht automatisch alle autoritativen Wrapperprüfungen.

## 4. Kompakte Risikomatrix

| Risiko | Schutz / passendes Paket |
|---|---|
| Falsche Difficulty gestartet | Ein aktiver Wert, Launch-Snapshot und 25-Kombinationen-Test; P2 |
| Weniger/mehr als zwölf Fahrer | Coredaten unverändert; Trackkapazität zwölf validieren; P2/P10 |
| Doppelte Rewards oder Tourleg | `race_id`-/Tour-Ledger unangetastet; Result-Rebuild/Retry/Skip testen; P5 |
| Rennen läuft hinter Settings weiter | `pause_ui`, Zeitfaktor, Audio und Owner im bestehenden Stack; P5/P7 |
| Fremder Controller steuert Menü | Geräte-/Owner-Gates beibehalten; echte Hotplug-/Mehrgeräteabnahme; P3/P5 |
| Kleine Schrift durch Fit/Localization | echte Fontmetriken, Mindestgrößen, verlängerte Copy; P4/P7 |
| Theme verschlechtert Warnung/Fokus | Begrenzte Overrides, Default-Fallback und geometrisch identischer Test; P8 |
| Node-Overflow bei Rebuild | Peak beider Views + persistenter Diagnose-/HUD-Nodes messen; P1/P6 |
| Speicherfehler bleibt unsichtbar | Notice im gemeinsamen Result-Rahmen, Safe Save-Retry; P0/P5 |
| Unbeabsichtigter Content-Rebuild | Kein Track-/Roster-/3D-Assetauftrag; nur relevante Generatoren; alle Pakete |
| Zu große Refactorfläche | Kleine opt-in Helfer; APIs erhalten; erst Pilot, dann nächste Screenfamilie |

## Nachweise dieser Analyse

### Build und Laufzeit

- `./tools/defold build`: **bestanden**, aktueller Archive-Build am 03.11.2026; Engine-Log bestätigt 1.14.0 (`a81dbb0`), Vulkan auf AMD Radeon 890M.
- `./tools/defold build --bridge`: **bestanden**, separate bereits eingerichtete Debug-Variante; kein Eintrag in `game.project`/Dependencies geändert.
- Eigener temporärer QA-Client außerhalb produktiver Quellen, offizieller vorhandener Bridge-HTTP-Input/Screenshotpfad; Engine und Client in `unshare -rn` mit aktiviertem Loopback. Null-Audiobackend und eigene `ui-audit-...`-Profile. Erzeugte eigene QA-Profil-/Backupdateien nach jedem Lauf entfernt.
- Journey **bestanden**: World → Main Menu → World → Track → Difficulty; Opening Act nur fokussiert und anschließend committed; vier Down-Schritte zum Start; Rennen mit fünf Runden; Pause → Settings → Pause → Race. Log enthält Eingabe-/State-/Focusmarker; keine `ERROR:SCRIPT`-/`ERROR:RESOURCE`-Meldung in diesen Läufen.
- Difficulty nativ aufgenommen in **1280×720, 1024×768, 1920×1080, 2560×1080**. Start sichtbar; 4:3 nutzt FIT mit zusätzlicher vertikaler Fläche. Kein kompletter Responsive-Pass aller Screens daraus abgeleitet.
- Solo-Results mit isolierter synthetischer, über bestehende Regeln übernommener Fixture aufgenommen: RESULTS → PERFORMANCE → WHAT'S NEXT. Diese Fixture belegt die UI-Seiten, keinen gefahrenen Rennabschluss.
- Fünf weitere native **OpenGL**-Aufnahmen echter Autoplay-Races mit ausdrücklich aktiviertem Wetter und Seed 731: Clear und Heavy Rain auf Iron Chorus, Heavy Snow auf Frostfire Run, Clear in Cathedral Circuit sowie Heavy Rain auf Thunderforge. Visueller Abgleich bei 1280×720; kein kompletter Blitzpeak-/120%-HUD-Test.

Lokale Originalnachweise liegen unter [build/evidence/ui-ux-audit](../build/evidence/ui-ux-audit). Dieses Buildverzeichnis ist nicht versioniert und kann später bereinigt werden; ausgewählte Bildbelege werden mit Herkunft/Hash unter `docs/ui-ux-audit/evidence` archiviert.

Die archivierten [Bildbelege mit SHA-256 und Herkunft](ui-ux-audit/evidence/README.md) sowie gekürzten State-/Input-/Focusprotokolle gehören zur Dokumentation. Sie wurden aus eigenen Engineaufnahmen kopiert; keine UI-Rasterassets wurden für die Produktion erstellt oder ersetzt.

| Aktueller beobachteter Nodeaufbau | Nodes laut Shell-Probe |
|---|---:|
| Main Menu | 106 |
| World Select | 159 |
| Track Select | 144 |
| Difficulty | 168 |
| Loading / Intro | 19 / 15 |
| Pause | 77 |
| Settings Audio | 312 |
| Solo Results / Performance / What's Next | 151 / 67 / 48 |
| Solo-HUD in Wetterläufen | 181 |

Das sind View-Nodezahlen mit dem konkreten Gerätefehlerhinweis. Sie beweisen keinen maximalen GUI-Speicherverbrauch über alle Zustände; unter anderem Diagnoseoverlays, alte noch nicht freigegebene Views und parallele HUD-Nodes können hinzukommen. Ein pauschales 240-Node-Ziel für alle Screens wäre schon heute für Settings falsch.

### Daten- und Modelltests

Die tatsächlichen Laufzeitmodule wurden mit LuaJIT gelesen: alle fünf Tracks besitzen zwölf Spawns und `max_grid_size=12`; alle 25 Difficulty-/Trackkombinationen ergeben zwölf Fahrer und die verbindlichen Runden. Die fünf Datenzeilen und deren AI-/Rewardparameter wurden nicht geändert.

Erfolgreich separat ausgeführt:

| Bestehender Test | Gemeldete Assertions / Umfang |
|---|---|
| `tests/setup_model.lua` | 166; Tiers, Racer/Laps/Fans, Preview/Commit-Istvertrag, Assists |
| `tests/select_model.lua` | 47; Locks, Zusammenfassung, Copy |
| `tests/results_model.lua` | 319; Trophäen, Unlock-once, Persistenz, Navigation/Reveal |
| `tests/settings_model.lua` | 44; Migration, Reset, Presets, Remapping |
| `tests/pause_model.lua` | 69 |
| `tests/controls_model.lua` | 100 |
| `tests/credits_ui.lua` | 52 |
| `tests/input_devices.lua` | 33 |
| `tests/lobby_model.lua` | 70 |
| `tests/lobby_router.lua` | 40 |
| `tests/hud_ui.lua` | 322 |
| `tests/hud_model.lua` | 172; Trigger, Debounce, Restart und simulierte Rennen aller registrierten Tracks |
| `tests/ui_motion.lua` | Safe-Area-/Setup-Motion-/Surface-Verträge |

Zusätzlich bestand der vollständige vorhandene UI-Lua-Prüfblock in derselben Reihenfolge wie im Repository-Validator: `shell`, `input_devices`, `ui_motion`, `select_model`, `setup_model`, `results_model`, `hud_ui`, `hud_model`, `pause_model`, `settings_model`, `controls_model`, `credits_ui`, `lobby_model`, `lobby_router`. Das [Prüfprotokoll](ui-ux-audit/evidence/ui-model-tests.txt) ist archiviert; `shell` bestätigt insbesondere Registry-, Preference-, Inputownership- und Proxy-Cancellation-Verträge. Dieser isolierte UI-Prüfblock ersetzt den blockierten Gesamtvalidator nicht.

Die geräteabhängigen Modelltests wurden mit dem vorhandenen Test-Hash-Stubschema (`hash` als Identitätsfunktion) geladen. Ein erster ungestubbter Einzelaufruf von `lobby_model.lua` scheiterte erwartungsgemäß an fehlendem Engine-`hash`; der anschließende gemeinsame Testlauf mit dem vorhandenen Testkontext bestand. Das ist kein Produktfehler und kein Hardware-Test.

### Nicht bestanden / nicht behauptet

`./tools/validate` wurde versucht, endet aber bereits bei `tools/audio_pipeline/content.py: import soundfile` mit **`ModuleNotFoundError: No module named 'soundfile'`**. Der vollständige Validator einschließlich nachfolgender Python-Tests hat daher **nicht bestanden**. Keine Paketinstallation oder Projektabhängigkeit wurde als Teil dieses Dokumentationsauftrags geändert.

Der erste Desktop-X11-Eingabeversuch lieferte keinen bestätigten Input und wurde beendet; die spätere Bridge-Journey ist der belastbare Inputbeleg. Das fehlende MCP-Buildartefakt und fehlendes `xvfb-run` bleiben Umgebungsgrenzen.

Nicht als bestanden behauptet: physische Controller-/Familienabnahme, Co-op-Mehrgerätefahrt, tatsächlicher Save-Failure auf allen Screens, Screenreaderanbindung, vollständige FPS-/Draw-Call-/GPU-Speicherprofilierung, Windows-/HTML5-Ausführung, alle 25 Rennen bis Finish, Blitzfrequenz-/Pixelkontrastanalyse und vollständige siebenformatige Auflösungsmatrix. Die Auditphase hat keine produktiven Änderungen vorgenommen; autoritative `smoke`-/`input-smoke` wurden für diesen Dokumentationsstand nicht als ausgeführt ausgegeben.
