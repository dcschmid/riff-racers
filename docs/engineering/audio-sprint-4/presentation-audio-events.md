# Sprint 4 (Audio) — S4-31: Finish, Podium und Meisterschaftsabschluss (`presentation-audio-events.md`)

Stand: 2026-11-27, Branch `feat/sprint4-audio-forge`, Basis `e6187c69` (S4-30). Paket S4-31 (Teilbereich F, Adaptiv und Präsentation). Berührt: `game/core/audio/music.lua`, `music_player.lua`, `music_scene.lua`, das neue reine `moments.lua`, fünf Dateien der Oberfläche und des Ablaufs (nur Hook-Aufrufe und die Bindung an die Uhr der Anzeige: §4.2), Tests, Werkzeug, Doku. **Nicht berührt:** `game.project`, jede Datei des Gameplay-Freeze (`game/core/rewind`, `results`, `championship`, `race`, …), `game/ui/results/model.lua` und die Zeiten der Enthüllung, jede Klangdatei, `music.json`.

Kennzeichnung: **VERIFIED** = gemessen oder an Code belegt (Test oder Lauf genannt); `NOT TESTED` / `NOT MEASURED` / `NOT IMPLEMENTED` nach den gemeinsamen Regeln. **Gehört ist nichts.**

## 1. Kurzfassung

**Status: PARTIAL.** Die freigegebenen Stinger sitzen jetzt an den sichtbaren Momenten, ohne Stapel, ohne Wiederholung und ohne Schnitt, in der echten Engine gemessen; **gehört hat es niemand**, und der Jubel des Publikums im Podium und im Finale ist **nicht gebaut** (§5).

1. **Befund:** im echten Ablauf konnten die Stinger fast nie erklingen (F-21: das 3D-Finish jedes Rennens wechselt sofort in die Szene `podium`, in der der Koordinator sie verwarf oder abschnitt); der Sieg wurde bei der **Klassifizierung** ausgerufen, 0 bis 20 s vor dem Moment, in dem der Sieger zu sehen ist (F-22); das Finale spielte seine beiden Klänge beim Aufbau der Anzeige, zugleich und bei jedem Besuch (F-23); das Vermerkbuch „schon gespielt“ ging mit jedem Wechsel der Musik verloren (F-24); drei Hooks im selben Augenblick wurden **drei Stinger hintereinander** (F-25); ein laufender Stinger wurde hart abgeschnitten (F-26); das Finale schaltete 0,38 s auf die gewöhnliche Menümusik (F-28, in der Engine gemessen); Co-op nach Riff Rewind behielt die Schleife der Wiedergabe (F-27, nur im Code).
2. **Änderung** (§4): der Koordinator spielt Stinger in der Ergebnismusik und in den Szenen `podium` und `champion`, **einen zugleich**, die höchste Priorität zuerst, ein späterer verfällt nach 2 s, **einmal je Ergebnis** (Kennung im Hook), mit **Ausblenden in 0,25 s** statt Schnitt; eine neue reine Hilfe `moments.lua` bindet die Klänge an die **Uhr der Anzeige** (Sieger bei 2,2 s, Meister bei 4,4 s, Pokal bei 7,4 s), still beim Überspringen und bei jeder Wiederholung; die Stufen `world` und `perfect` der Enthüllung fragen ebenfalls den Stinger; der Wechsel in das Finale startet keine Musik. Kein Asset, kein Registerschlüssel, keine Anzeige, kein Ergebnis, kein Gameplay.
3. **Gemessen** (§6, echte Abläufe der Oberfläche unter `xvfb-run` und eine Tonaufnahme): der Sieger-Stinger kommt bei Szenenuhr **2,20 s** (Soll 2,2), im Finale der Meister bei **4,42 s** (4,4) und der Pokal bei **7,42 s** (7,4); der zweite Stinger beginnt, sobald der erste zu Ende ist; beim Überspringen, nach den gespeicherten Highlights, nach PERFORMANCE und beim zweiten Besuch des Finales: **kein** weiterer Stinger; in der Tonaufnahme **3** Stinger-Stimmen für **sechs** Skript-Hooks (Sieg, Rekord, Freischaltung; die anderen verfielen nach 2 s oder waren Wiederholungen), nie mehr als **2** Musikstimmen, 0 Skriptfehler, ein Stinger, der vom nächsten Rennen mitten im Klang beendet wird, blendet aus.
4. **Tests:** `tests/music_presentation.lua` **78 Prüfungen** auf beiden Interpretern (gegen den Stand `e6187c69` scheitert die Datei am Befund F-21), **24 von 27 Mutanten gefangen** (die drei übrigen sind gleichwertig), `tests/test_music_presentation.py`; die Verträge von S4-09, S4-28, S4-29, S4-30 laufen unverändert grün.
5. **Offen:** nichts gehört (§8); der Jubel im Podium und im Finale (§5); Co-op nach Riff Rewind nicht in der Engine; die Musikstücke von Podium, Finale und Ergebnis sind vorläufig (`music.json`).

## 2. Die Abläufe: was bei jedem sichtbaren Moment erklingt (VERIFIED: Code, Test und Lauf je Zeile genannt)

Alle Quellen sind Zeilen im Spiel; **niemand außer den hier genannten Dateien sendet einen Stinger** (`tests/test_music_presentation.py`: jeder `music_hook("victory" | "new_record" | "reward_unlock")` im Spiel steht in einer dieser vier Dateien und trägt die Kennung des Ergebnisses). Der Zustand „vorher“ ist der Stand von `e6187c69` (S4-30).

### 2.1 Vom Zielstrich zum Podium (Solo: Quick Race und Meisterschaftsrennen)

| Nr. | sichtbarer Moment | Quelle | was erklingt | vorher → nachher |
|---|---|---|---|---|
| A1 | der Mensch fährt über die Linie | `core/audio/feedback.lua:77`, `core/audio/crowd.lua` (S4-27) | SFX `finish` des Karts, der Jubel-Einzelklang `crowd_finish_swell` der Strecke (Rennbank) | unverändert |
| A2 | alle Menschen im Ziel | `core/audio/feedback.lua:79` (Hook `results`, Duck 0,8 s) | die Ergebnismusik `results_main` blendet in 1,5 s ein, die Rennschleife aus | unverändert |
| A3 | das Feld ist klassifiziert (alle im Ziel oder 20 s nach dem Letzten) | `app/results_flow.lua:41` | **Solo: nichts** (kein sichtbarer Moment: die Anzeige steht noch im Auslauf oder im Warteraum); **Co-op:** Hook `victory` bei Platz 1, die Tabelle ist in diesem Augenblick die Anzeige | **vorher:** Hook `victory` bei Platz 1 in **jedem** Modus, 0 bis 20 s vor dem Podium (§3, F-21) |
| A4 | das 3D-Finish erscheint (Auslauf 1,9 s) | `app/flow.lua:23` (`screen_transition` 0,4), `ui/championship/finish.lua:118` | UI-Klang `race_results` (`challenge_complete`, Gain 0,55) und der Wechsel der Musik zur Szene `podium` (`global_podium`, Blende 1 s) | unverändert |
| A5 | der Sieger tritt auf das Podest (Szenenuhr **2,2 s**, `podium.RACE_ENTER[1]`; das Konfetti folgt bei 2,4 s) | `ui/championship/finish.lua:154` (neu), `core/audio/moments.lua` (neu) | der Stinger `victory` (3,59 s) über der Podiumsmusik, **nur bei Platz 1, nur im lebenden Ablauf, einmal je Rennen** | **vorher: nichts** (er wurde in A3 eingereiht und vom Wechsel in A4 gekappt oder lief im Warteraum; F-21, F-22) |
| A6 | Überspringen (Bestätigen/Zurück in den ersten 3,4 s) | `ui/championship/finish.lua` `skip`, `state.ceremony_skip` | **nichts nachträglich**: der Stinger wird still verbraucht, `race_results` ist schon gespielt | neu |
| A7 | PERFORMANCE und zurück, GESPEICHERTE HIGHLIGHTS und zurück (`self.replay`) | `ui/championship/finish.lua` (`model.replay`), `core/audio/music.lua` | nichts: die Show läuft nicht noch einmal, die Musik läuft durch (dieselbe Szene startet nicht neu); der Koordinator merkt sich das Ergebnis über jeden Wechsel | vorher: der Vermerk „schon gespielt“ ging mit jedem Wechsel verloren (F-24) |

### 2.2 Die Seiten des Ergebnisses (PERFORMANCE, WAS KOMMT, und die Ergebnisseite des Meisterschaftsrennens)

Die Seiten laufen auf ihrer eigenen Uhr (`ui/results/reveal.lua`, `model.timeline`); die Klänge hängen an den **Stufen** der Enthüllung (`ui/results/cues.lua`, die einzige Stelle, die eine Stufe auf registrierte Klänge abbildet).

| Stufe (Name im Modell) | UI-Klang | Stinger | vorher → nachher |
|---|---|---|---|
| `reveal` | `screen_transition` (0,4) | – | unverändert |
| `trophy` (Platz 1 bis 3), `best` (Bestwert-Plaketten), `challenge` | `reward_unlock`, `personal_best`, `challenge_complete` | – | unverändert |
| `record` (neue Bestzeit) | `personal_best` | `new_record` | Stinger vorher: **verworfen** in der Szene `podium` (F-21), jetzt gespielt |
| `unlock` (neue Strecke) | `reward_unlock` | `reward_unlock` | dasselbe |
| `world` (Welt abgeschlossen), `perfect` (alle Preise) | `challenge_complete` + `reward_unlock` (+ `personal_best` bei `perfect`) | **`reward_unlock` (neu)** | vorher gar kein Stinger, obwohl es größer ist als eine freigeschaltete Strecke (F-25) |
| Überspringen (Bestätigen/Zurück vor dem Ende der Seite) | nichts: `cues.step` verbraucht fällige Stufen ohne Klang | nichts | unverändert (es galt schon für die Klänge, jetzt auch für die Stinger, die an derselben Stelle hängen) |
| Seite noch einmal besucht | nichts (das Vermerkbuch `played` der Seite) | nichts | unverändert |
| Seite nach einer Rückkehr neu aufgebaut (die Anzeige verliert dabei ihren Zustand, S4-/UI-Paket 13: P13-02) | die Klänge der Stufen laufen noch einmal | **nichts**: der Hook trägt die Kennung des Ergebnisses, der Koordinator spielt einen Stinger je Ergebnis einmal | vorher: jeder Aufbau konnte denselben Stinger erneut auslösen |

### 2.3 Co-op

| Moment | Quelle | was erklingt |
|---|---|---|
| die Tabelle ist klassifiziert | `ui/results/cues.lua` `classified` (+0,2 s `personal_best`, +0,7 s `challenge_complete`, +1,2 s `reward_unlock`) und `app/results_flow.lua:41` | die drei UI-Klänge; die Stinger `new_record` / `reward_unlock` / `victory` mit der Kennung des Ergebnisses; **eine** Hörprobe davon (die Priorität: `victory`, `reward_unlock`, `new_record`, die anderen verfallen nach 2 s, §4) |

### 2.4 Riff Rewind als Umweg

| Moment | Quelle | was erklingt |
|---|---|---|
| Angebot (REWIND_OFFER) | `app/rewind_flow.lua` | die Ergebnismusik läuft weiter; kein Stinger (der Sieger ist noch nicht zu sehen) |
| Wiedergabe | `main/rewind.lua:14` (Hook `menu`, Szene `rewind`) | `global_riff_rewind` |
| zurück zum Ergebnis, **solo** | `ui/championship/finish.lua:118` | die Szene `podium` kommt zurück (neue Anzeige, Hook `menu`); unverändert |
| zurück zum Ergebnis, **Co-op** | `app/flow.lua:32` (neu: Hook `results`) | die Ergebnismusik; **vorher** lief die Schleife der Wiedergabe unter der Co-op-Tabelle weiter (F-27) |

### 2.5 Das Meisterschaftsfinale (und das Demo-Ende: die fünf Rennen der Metal-Welt enden in diesem Finale; UI-Paket 15 hängt den Rückblick dazu)

| Moment | Quelle | was erklingt | vorher → nachher |
|---|---|---|---|
| Wechsel in das Finale | `app/flow.lua:23/28` | `screen_transition` (0,4); der Hook `menu` mit der Szene `CHAMPIONSHIP_CEREMONY` | **vorher** startete er die gewöhnliche Menümusik `menu_main` und ersetzte sie 0,38 s später durch die Finalemusik (Engine, §6); **nachher** startet der Wechsel der Anzeige keine Musik (`music_scene.defers`), die Anzeige des Finales sagt wenige Bilder später selbst `champion` oder `podium` |
| das Finale baut seine Anzeige | `ui/championship/ceremony.lua:104` | Hook `menu` Szene `champion` (der Spieler ist Meister) oder `podium`, **einmal**; die Finalemusik `global_champion` (124,8 s) bzw. `global_podium` | unverändert |
| der Meister erscheint (Szenenuhr **4,4 s**, `podium.FINAL.enter[1]`) | `ui/championship/ceremony.lua:137` (neu) | UI-Klang `championship_victory`; bei einem Spieler als Meister der Stinger `victory` | **vorher** beide Klänge beim **Aufbau** der Anzeige, vor der 3D-Szene, und bei jedem Besuch noch einmal (F-23) |
| der Pokal fängt das Licht (Szenenuhr **7,4 s**, `podium.GLINT.at`) | `ui/championship/ceremony.lua:144` (neu) | wenn **diese** Serie den Pokal gewonnen hat und er noch nicht gesehen wurde: UI-Klang `trophy_unlocked` und der Stinger `reward_unlock` (er folgt dem Stinger des Meisters nach dessen Ende, 0,6 s später, und ist noch innerhalb seiner 2 s) | vorher: der Klang beim Aufbau |
| Überspringen (Bestätigen/Zurück), das Finale schon gesehen (`ceremony_seen`: das Finale noch einmal ansehen), fünf Taps in 0,6 s | `ui/championship/ceremony.lua`, `app/championship_flow.lua:119` (`state.ceremony_skip=r.ceremony_seen`) | **nichts** außer der Musik: alle Momente werden still verbraucht | neu: vorher spielten beide Klänge bei jedem Besuch |
| Rückblick (TAB / Y, `RECAP & STANDINGS`) | `ui/common/navigation` (UI-Paket 15) | die Navigationsklänge der Oberfläche; kein Stinger | unverändert |
| WEITER (`champ_done`) / MEINE KARRIERE (`champ_finish`) | `app/championship_flow.lua:121/125` | Hook `menu` der nächsten Szene (`global_championship`, Karriere): ein laufender Stinger **blendet in 0,25 s aus**; `screen_transition` | vorher: der Stinger wurde abgeschnitten (§3, F-26) |

### 2.6 Der Weg weiter

| Moment | Quelle | was erklingt |
|---|---|---|
| NÄCHSTES RENNEN, NOCHMAL, Neustart aus dem Pausenmenü | `core/audio/session.lua:25` (Hook `race_start`), `music.start_race_music(force)` | die Rennmusik beginnt; ein laufender Stinger blendet in 0,25 s aus; die Warteschlange ist leer; **das Vermerkbuch der Ergebnisse ist leer** (das neue Rennen hat Ergebnisse, die es noch nie gab) |
| HAUPTMENÜ, STRECKENWAHL | `app/flow.lua:28` | die Menümusik; dasselbe |
| Pause im Finale oder auf dem Ergebnis | – | **es gibt keine** (das Pausenmenü gehört zum laufenden Rennen) |

## 3. Befunde (alle am **unveränderten** Stand gemessen oder aus dem Code belegt; die Engine-Zeilen stehen in §6)

| Nr. | Befund | Beleg |
|---|---|---|
| F-21 | **Die Stinger konnten im echten Ablauf fast nie erklingen.** `music.sting` nahm nur den Modus `results` an; das 3D-Finish jedes echten Rennens wechselt aber **sofort** in die Szene `podium` (Modus `menu`): `new_record` und `reward_unlock` der PERFORMANCE-Seite wurden dort **verworfen**, der `victory` der Klassifizierung stand in der Warteschlange und wurde vom Wechsel **abgeschnitten** (`leave_context` stoppte die Stimme hart) oder lief im Warteraum, bevor das Podium zu sehen war | `tests/music_presentation.lua` §2 gegen den Stand `e6187c69`: scheitert an dieser Stelle; Quellen `music.lua` `sting`, `finish.lua:118`, `music_player.lua` `leave_context` |
| F-22 | **Der Sieg wurde an der falschen Stelle ausgerufen.** Der Hook `victory` hing an der Klassifizierung (`results_flow.lua`), 0 bis 20 s vor dem Moment, in dem der Sieger auf dem Podest erscheint (2,2 s der Szenenuhr), und in Co-op wie in Solo | Quellen; §2.1 |
| F-23 | **Das Finale spielte seine beiden Klänge beim Aufbau der Anzeige**, vor der 3D-Szene, **gleichzeitig** (`challenge_complete` und `reward_unlock`), und **bei jedem Besuch** (die Anzeige hatte nur einen Vermerk je Aufbau) | `ceremony.lua` vor S4-31: `if not self.carry.cue then … audio.play(…)` |
| F-24 | **Das Vermerkbuch der Stinger (`sting_seen`) ging mit jedem Wechsel der Musik verloren** (`reset_context`): eine Rückkehr aus den gespeicherten Highlights hätte dieselben Stinger noch einmal gespielt (die Seiten bauen sich dabei neu auf) | `music.lua` `reset_context` vor S4-31; `tests/music_presentation.lua` §5 |
| F-25 | **Stapel:** drei Stinger im selben Augenblick (Sieg, Rekord, Freischaltung) liefen **hintereinander** (3,6 + 3,3 + 3,2 s Stinger über der Musik), `world` und `perfect` hatten gar keinen | `music.lua` `stingers` (eine Warteschlange ohne Verfall); `cues.lua` |
| F-26 | **Ein laufender Stinger wurde hart abgeschnitten**, wenn die Musik wechselte (Weiter, nächstes Rennen, Menü) | `music_player.lua` `leave_context`: `stop(state.sting)` |
| F-27 | **Co-op nach Riff Rewind:** nichts beendete die Musik der Wiedergabe (`rewind`), sie lief unter der Ergebnistabelle weiter (das Solo-Finish hookt die Szene `podium` selbst) | `main/rewind.lua:14`, `app/flow.lua` (kein Hook für `RESULTS`); **NOT TESTED in der Engine** (kein Co-op-Rewind-Lauf möglich) |
| F-28 | **Das Finale schaltete für 0,38 s auf die gewöhnliche Menümusik**: der Zustandswechsel `CHAMPIONSHIP_CEREMONY` stand in der Liste der Menüs und startete `menu_main` (auch wenn noch nichts spielte), die Anzeige sagte erst Bilder später `champion` | Engine, Baseline `demo-finale skip`: `MUSIC_CUE menu_main` 0,381 s vor `global_champion` |

## 4. Änderungen

### 4.1 Der Koordinator (`game/core/audio/music.lua`, `music_player.lua`, `music_scene.lua`)

**Drei Versprechen für Stinger** (`music.lua` `sting`, `STING_LATE`, `STING_PRIORITY`; `tests/music_presentation.lua` §2 bis §6):

1. **Ein Stinger zugleich**, und ein zweiter, der ankommt, während der erste klingt, wird danach **nicht** mehr gespielt: ein Stinger, der nicht innerhalb von `STING_LATE` = 2,0 s nach seinem Hook beginnen kann, verfällt (sein Moment ist vorbei). Kommen mehrere zugleich, beginnt der mit der höchsten Priorität: `victory` (3), `reward_unlock` (2), `new_record` (1). Zwei Momente, die weiter auseinander liegen als der erste Stinger lang ist, sind zwei Stinger.
2. **Einmal je Ergebnis:** der Hook trägt die Kennung dessen, worum es geht (`data.result`: das Rennen `race_id`, die Serie `instance_id`), und das Vermerkbuch (`sting_ledger`, Schlüssel `Kennung:Name`) übersteht jeden Wechsel der Musik; es wird geleert, wenn ein **neues Rennen** beginnt.
3. **Nur dort, wo die Musik die einer Präsentation ist:** die Ergebnismusik (Modus `results`) und die Szenen `podium` und `champion` des Menüs (das 3D-Finish, das Finale). Nicht im Rennen, nicht in anderen Menüszenen.

Dazu: **ein Stinger, dessen Kontext endet, blendet in `STING_OUT` = 0,25 s aus** (`music_player.lua` `release_sting`, gehalten wird seine Bank, bis er still ist); `racing.music_script` kennt die Schritte `results`, `victory`, `record`, `unlock`, `podium`, `champion`, `rewind`, `menu`, `newrace` und die Uhr `t` (Sekunden seit dem Ziel), die Entwicklerzeilen `MUSIC_CUE` und `MUSIC_STING` (nur mit `racing.audio_state=1`); `music_scene.defers` (neu): der Wechsel in `CHAMPIONSHIP_CEREMONY` startet keine Musik, auch nicht, wenn noch nichts spielt (F-28).

### 4.2 Die Bindung an sichtbare Momente

| Datei | Änderung |
|---|---|
| `game/core/audio/moments.lua` (neu, rein) | `new(list)`, `step(s, t, skipped)`: ein Moment `{name, at}` auf der Uhr einer Anzeige feuert **einmal**, wenn die Uhr ihn erreicht und er nicht länger als `LATE` = 1,0 s her ist; ein übersprungener oder wiederholter Ablauf verbraucht ihn **still** (derselbe Brauch wie `cues.step`: „Skipping consumes due entries without replaying them“) |
| `game/ui/championship/finish.lua` | ein Moment `victory` bei `podium.RACE_ENTER[1]` (nur wenn der Spieler gewinnt: `m.you.tone=="win"`), das Vermerkbuch im `carry` der Anzeige |
| `game/ui/championship/ceremony.lua` | zwei Momente `champion` (`podium.FINAL.enter[1]`, 4,4 s) und `trophy` (`podium.GLINT.at`, 7,4 s); die beiden UI-Klänge wandern vom Aufbau dorthin; die Musik-Szene wird einmal gesetzt |
| `game/ui/results/cues.lua` | Hooks der Stufen mit der Kennung des Ergebnisses; `world` und `perfect` fragen den Stinger `reward_unlock`; die Co-op-Seite sendet die Kennung mit |
| `game/app/results_flow.lua:41` | der Hook `victory` der Klassifizierung nur noch in Co-op (dort ist sie der sichtbare Moment) |
| `game/app/flow.lua:32` | Co-op: Rückkehr aus Riff Rewind auf `RESULTS` holt die Ergebnismusik zurück |

**Ausnahmen von der Freeze-Regel** (`00-scope-and-safety.md` §5): die fünf Dateien oben außerhalb `game/core/audio/` sind Dateien der Oberfläche und des Ablaufs; die Änderungen sind die Hook-Aufrufe und die Uhr-Bindung, **keine** Anzeige, kein Ergebnis, keine Speicherung, kein Gameplay wird berührt (`game/core/rewind`, `game/core/results`, `game/core/championship`, `game/ui/results/model.lua` bleiben leer).

## 5. Nicht gebaut, mit Grund

| Was | Grund |
|---|---|
| **Publikumsjubel im 3D-Finish und im Finale** | Die Jubel-Einzelklänge (S4-27) liegen in der **Rennbank**; sie ist im Finish und im Finale entladen, und sie sind **ungehört** (Freigabe offen, `sprint3-audio-handoff.md`). Der Jubel an der Ziellinie (A1) bleibt, wo er sichtbar ist. Ein hörbares Publikum im Podium bräuchte einen Klang in der Bank `ui` (neues Asset, Freigabe, Kapazität): ein **Vorschlag**, kein Teil dieses Pakets. Die Publikumsfiguren der Anzeige (`ui/stage/crowd.lua`) sind stumm, wie bisher |
| Stinger bei Platz 2 oder 3 | die Stinger sind die freigegebenen drei (Sieg, Rekord, Freischaltung); ein Stinger für Platz 2/3 wäre ein viertes Stück; das 3D-Finish zeigt sie mit dem UI-Klang `race_results` und der Musik |
| neue Musik für Podium, Finale, Ergebnis | die Stücke `global_podium`, `global_champion`, `results_main`, `menu_main` sind **vorläufig** (`music.json`: „Provisional local ACE-Step; human review pending“); sie zu ersetzen wäre ein eigenes Paket mit Hörfreigabe |
| Änderungen an Anzeige, Zeiten, Ergebnissen, Stufen der Enthüllung, `ui/results/model.lua` | Audio ist Konsument; die Zeiten des Modells sind die sichtbaren Momente |

## 6. Messungen (VERIFIED, echte Engine 1.14.1)

**Bedingungen.** Defold 1.14.1 (Debug-Engine), `sound.device=null` für die Abläufe der Oberfläche (der Koordinator läuft mit allen Stimmen und Entscheidungen; die Aufnahme ist eine eigene), die Proben der Oberfläche unter `xvfb-run` (1280 × 720, die echten Bildschirme, die echte 3D-Szene, die Fixtures `racing.show_review` für die Rennen, die die Proben selbst benutzen), `racing.audio_state=1` für die Zeilen `MUSIC_CUE` und `MUSIC_STING`, `racing.menu_probe=1` für `SHELL_MOMENT` und `SHOW_MOMENT`; die Auswertung steht in `tests/fixtures/presentation_audio_engine_1_14_1.json` (`presentation_evidence.py`). Ein Neubau mit dem endgültigen Code vor allen Läufen. **Gehört ist nichts.**

### 6.1 Die echten Abläufe der Oberfläche (Proben von UI-Paket 12, 13 und 15, unverändert; nur der Rekorder ist an)

| Lauf | was | Musik (Folge der Stücke) | Momente (Szenenuhr, s) | Stinger |
|---|---|---|---|---|
| `plain` | das 3D-Finish eines Sieges (Quick Race, Fixture), bis das Podium steht | global_podium | victory 2,20 | victory (1 gespielt) |
| `skip-early` | Überspringen in den ersten Bildern (Esc) | global_podium | – | keiner |
| `pad` | Überspringen mit dem virtuellen Pad (A) | global_podium | – | keiner |
| `replay` | GESPEICHERTE HIGHLIGHTS und zurück, dreimal (Quick Race) | global_podium | victory 2,20 | victory (1 gespielt) |
| `repeat` | PERFORMANCE und zurück, viermal (Meisterschaftsrennen) | global_podium | victory 2,22 | victory (1 gespielt) |
| `rs-quick-win` | Quick-Race-Sieg mit den Tabellen | global_podium | victory 2,22 | victory (1 gespielt) |
| `rs-finish-win` | Meisterschaftsrennen mit Sieg | global_podium | victory 2,21 | victory (1 gespielt) |
| `finale-glint` | das Finale, das Spiel läuft bis nach dem Pokal | global_champion | champion 4,42, trophy 7,42 | victory, reward_unlock (2 gespielt) |
| `finale-glint-skip` | das Finale, übersprungen | global_champion | – | keiner |
| `finale-mash` | das Finale, fünf Esc in 0,6 s von Bild 1 an | global_champion | – | keiner |
| `finale-deliberate` | das Finale: Esc überspringt, ein Esc nach einer Pause geht weiter | global_champion → global_championship | – | keiner |
| `df-recap` | das Demo-Finale mit dem Rückblick (Tab) | global_champion → global_championship | – | keiner |
| `df-skip` | das Demo-Finale: Esc, Enter | global_champion → global_championship | – | keiner |
| `df-series` | die echte gespeicherte Serie: das Finale ansehen, noch einmal ansehen, neu starten | menu_main → menu_main → global_championship → global_champion → global_championship → menu_main → global_championship → global_champion → global_championship → menu_main | – | keiner |

Gelesen: **ein** Sieger-Stinger je Rennen, bei der Szenenuhr des Siegers; **keiner** beim Überspringen, bei der Rückkehr aus den gespeicherten Highlights, beim Wechsel der Seiten, bei einem zweiten Besuch des Finales; im Finale Meister und Pokal an ihren Uhrzeiten, der zweite Stinger 0,6 s nach dem Ende des ersten; und **keine gewöhnliche Menümusik** im Finale (F-28: vorher 0,38 s `menu_main`).

### 6.2 Das Skript des Koordinators als Ton (`racing.audio_music_only=1`, OpenAL-Soft-`wave`, nur Musik; Razorline Riot, Rundenfixture)

Das Skript (Sekunden seit der Flagge): `t2:podium` (das 3D-Finish übernimmt), `t4.2:victory`, `t4.3:record`, `t4.4:unlock` (drei Hooks im Abstand von 0,1 s), `t9:victory` (dasselbe Ergebnis noch einmal), `t10:record`, `t16:champion` (das Finale), `t20.4:unlock`, `t22.5:newrace` (das nächste Rennen, **mitten im Stinger**).

Musik: razorline_riot_continuous (nil, 3,6 s) → razorline_riot_final_lap (nil, 81,9 s) → razorline_riot_main (nil, 151,1 s) → results_main (nil, 152,4 s) → global_podium (podium, 154,5 s) → global_champion (champion, 168,5 s) → razorline_riot_continuous (nil, 175,0 s).

| Stinger | Beginn (Aufnahme, s) | Länge (s) | Pegel davor → darin (LUFS, K-gewichtet) | Spitze (dBFS) |
|---|---:|---:|---|---:|
| `victory` | 156,65 | 3,60 | −29,6 → −23,1 | −14,6 |
| `new_record` | 162,45 | 3,35 | −29,5 → −21,9 | −9,0 |
| `reward_unlock` | 172,85 | 2,10 | −29,1 → −21,5 | −11,0 |

Verworfen (Grund): new_record: late; reward_unlock: late; victory: already played. Musikstimmen in der Spitze: 2, Skriptfehler: 0.

### 6.3 Vorher / Nachher auf demselben Ablauf (Lua, der **unveränderte** Koordinator `e6187c69` gegen den neuen, dasselbe Skript)

| Ablauf | vorher | nachher |
|---|---|---|
| der Sieg wird ausgerufen, 0,5 s später wechselt das 3D-Finish in die Szene `podium` | der Stinger **wird hart abgeschnitten** (`leave_context`) | er **blendet in 0,25 s aus** |
| Rekord und Freischaltung kommen in der Szene `podium` an | **beide verworfen** (nur der Modus `results` galt) | gespielt (der Stinger mit der höheren Priorität; der zweite verfällt, wenn er nicht innerhalb 2 s beginnen kann) |
| drei Hooks im selben Augenblick in der Ergebnismusik | **drei Stinger hintereinander** (`victory_sting → new_record_sting → reward_unlock_sting`, 10 s) | **einer** (`victory_sting`) |
| dasselbe Ergebnis noch einmal, nach einem Wechsel der Musik | wieder gespielt (der Vermerk war weg) | nicht (Kennung des Ergebnisses) |

## 7. Tests (VERIFIED)

| Test | Was | Ergebnis |
|---|---|---|
| `tests/music_presentation.lua` (neu, beide Interpreter) | der **echte Koordinator** mit der echten Registry (die drei Stinger, die Szenen `podium`, `champion`, `rewind`): wo ein Stinger klingen darf und wo nicht; ein Stinger zugleich, die Priorität, das Verfallen nach `STING_LATE`; einmal je Ergebnis über jeden Wechsel und über den Hook `music_hook`; ein neues Rennen leert das Vermerkbuch; das Ausblenden bei einem Wechsel (der Pegel fällt nur, ohne Sprung, endet in Stille, die Stimme ist beendet); das Finale mit den echten Zeiten von `podium.lua` (Meister 4,4 s, Pokal 7,4 s: beide Stinger, der zweite folgt dem ersten); `moments.lua` (einmal, nie bei Überspringen, nie veraltet, auch nicht im Augenblick der Fälligkeit); die echten Stufen von `cues.lua` mit dem Hook, der Kennung, dem Überspringen und dem Vermerkbuch; `CHAMPIONSHIP_CEREMONY` behält das Bett; Rückkehr aus dem Rewind; Neustart mitten im Stinger | **PASS, 78 Prüfungen** (Referenz-Lua und LuaJIT `-joff`); **gegen den Stand `e6187c69` scheitert die Datei an der ersten Zeile des Befunds F-21** |
| `tests/test_music_presentation.py` (neu) | beide Lua-Spuren; jeder Stinger-Hook im Spiel trägt `result=` und kommt aus einer der vier Dateien; Solo-Sieg nicht bei der Klassifizierung; die Anzeigen binden an `ENTER[1]`, `FINAL.enter[1]`, `GLINT.at` und an `state.ceremony_skip`; die Momente sind rein; die Rekorderzeilen sind Entwicklung; die Skriptschritte; die Zahlen; keine Datei außerhalb der erlaubten Pfade und keine des Freeze; die Läufe der Engine (§6); Doku | **PASS** |
| Mutationen (Wegwerfskript, nicht im Repo) | 27 Mutanten: Stinger nur im Modus `results` / in jeder Menüszene / im Rennen; Vermerkbuch ignoriert / ohne Kennung / nie geschrieben / über ein neues Rennen behalten; derselbe wartende Hook doppelt in der Warteschlange; Warteschlange verfällt nie / bleibt über einen Kontextwechsel / ohne Priorität; Stinger zugleich / während der Blende; Hook ohne Nutzlast; harter Stopp statt Ausblenden / Ausblenden bewegt sich nie / beendet nie / Vollstopp lässt ihn stehen; das Finale behält das Bett nicht; Moment bei Überspringen / veraltet / mehrfach / zu früh; `world` ohne Stinger / `trophy` mit Stinger; Kennung nicht gesendet / Co-op ohne Kennung | **24 von 27 gefangen, 3 überlebt, alle gleichwertig** (der Spieler verweigert einen zweiten Stinger ohnehin: `overlay` gibt bei `state.sting` `false`; der Abbau der Bank beendet eine nicht gestoppte Stimme ohnehin: `M.clean` in beiden anderen); die erste Fassung ließ drei weitere überleben (der Hook-Weg mit Nutzlast, das Ausblenden erreicht Stille, Überspringen im Augenblick der Fälligkeit): drei Prüfungen ergänzt |
| `tests/music.lua`, `music_state.lua`, `music_final.lua`, `music_chase.lua`, `test_music*.py`, `test_final_lap.py`, `results_model.lua`, `championship_finish.lua`, `rewind_flow.lua`, `ui_feedback.lua` | die Verträge der früheren Pakete und der Oberfläche | **unverändert grün** |
| `./tools/validate`, `./tools/defold build` | das ganze Projekt | siehe §1 |
## 8. Risiken, Nicht-Gemessenes, Freigaben

1. **Nichts gehört.** Die Zahlen sind Messungen am Ausgang der Engine und Protokolle; ob der Stinger zur richtigen Sekunde „sitzt“, ob 2,2 s nach dem Beginn des Finish zum Konfetti passen, ob der Stinger über der Podiumsmusik hochwertig klingt, ist **Ihre** Hörprobe. Die Stinger selbst sind von Ihnen freigegeben (S4-09: „ich finde die alle gut geworden“), die Musikstücke von Podium, Finale und Ergebnis nicht (`music.json`: vorläufig). **Hörproben** (nicht im Repository, `build/s431/script_razorline_riot/`): die Aufnahme der Engine mit dem Skript (nur Musik) und das Protokoll dazu; **Ohren-Fragen:** (a) Pegel des Stingers (0,65) über der Podiumsmusik, die dabei um 3 dB sinkt; (b) der Sieger-Stinger bei 2,2 s, das Konfetti bei 2,4 s; (c) im Finale der Meister-Stinger bei 4,4 s und, 0,6 s nach dessen Ende, der des Pokals; (d) klingt der UI-Klang gleichzeitig mit dem Stinger (Rekord: `personal_best` und `new_record`; Freischaltung: `reward_unlock` zweimal) doppelt? Es ist eine Ebene, kein zweiter Stinger; wenn nicht, ist der UI-Klang die Stelle, die zu ändern ist (`cues.lua`).
2. **Überspringen heißt still.** Wer das Podium oder das Finale in den ersten Sekunden überspringt, hört den Sieger-Stinger nie (der Brauch der Oberfläche für ihre eigenen Klänge, ich habe ihn übernommen). Der Sieg ist dann nur in der Anzeige, im UI-Klang `race_results` und in der Musik. Eine andere Wahl (der Stinger beim Überspringen, weil der Sieger dann sichtbar wird) ist eine Zeile in `moments.lua`.
3. **Die Zeit 2,2 s / 4,4 s / 7,4 s sind die der Anzeigen** (`podium.RACE_ENTER`, `FINAL.enter`, `GLINT.at`); ändert die Oberfläche sie, ziehen die Stinger mit (der Test hält die Bindung an die Konstanten, nicht an die Zahlen). Bei einer Verzögerung der Anzeige über 1 s verfällt ein Moment still.
4. **Co-op:** der Stinger `victory` bleibt an der Klassifizierung (dort ist die Tabelle sichtbar); die Co-op-Seiten selbst und die Rückkehr aus Riff Rewind sind **nicht in der Engine geprüft** (`NOT TESTED`: kein Co-op-Rewind-Lauf möglich; der Koordinator-Teil ist Lua mit dem echten Koordinator).
5. **Der Jubel des Publikums** erklingt an der Ziellinie (S4-27, ungehört); im 3D-Finish und im Finale **nicht** (§5): das ist die offene Entscheidung dieses Pakets (Asset in der Bank `ui`, Freigabe).
6. **Neustart der Anzeige:** die Uhr einer neu aufgebauten Anzeige beginnt bei 0 (die Oberfläche tut das schon vorher, `t0` je Anzeige); ein Moment, der vor dem Neuaufbau noch nicht gefeuert hat, kommt dann entsprechend später. Gefeuerte kommen nie wieder (das Vermerkbuch liegt im `carry`).
7. **Ausnahmen/Freigaben:** `game.project` unverändert; fünf Dateien der Oberfläche und des Ablaufs sind **mit Absicht** angefasst (§4.2, nur Audio-Hooks und die Bindung an die Uhr); in `00-scope-and-safety.md` §5 eingetragen. **Keine weitere Freigabe nötig.**
## 9. Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/music_presentation.lua            # der Koordinator, die Momente, die Stufen
.cache/ui-qa/bin/python -m unittest tests.test_music_presentation tests.test_music tests.test_music_state tests.test_music_chase tests.test_final_lap
./tools/defold build
# die echten Abläufe der Oberfläche mit dem Rekorder (xvfb, kein Bildschirm nötig):
export RIFF_EXTRA_CONFIG=racing.audio_state=1,racing.ui_feedback_probe=1
for c in plain skip-early replay pad repeat finale-glint finale-glint-skip finale-mash finale-deliberate; do xvfb-run -a python3 tools/validation/finish_call_probe.py ENGINE 1280x720 $c new; done
for c in recap skip series; do xvfb-run -a python3 tools/validation/demo_finale_probe.py ENGINE 1280x720 $c new; done
for c in quick-win finish-win; do xvfb-run -a python3 tools/validation/results_standings_probe.py ENGINE 1280x720 $c new; done
# das Skript des Koordinators, als Ton aufgenommen (entsperrter Bildschirm):
S="t2:podium,t4.2:victory,t4.3:record,t4.4:unlock,t9:victory,t10:record,t16:champion,t20.4:unlock,t22.5:newrace"
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track razorline_riot --mode music --out build/s431/script_razorline_riot --tail 32 --set racing.audio_music_only=1 --set "racing.music_script=$S"
.cache/ui-qa/bin/python tools/audio_pipeline/presentation_evidence.py fixture --flows new=build/s431/new --script razorline_riot=build/s431/script_razorline_riot --out tests/fixtures/presentation_audio_engine_1_14_1.json
```

**Rollback:** `git revert` der S4-31-Commits stellt alles her. Nur der Koordinator ohne die Anzeigen: `git checkout <Basis> -- game/core/audio/music.lua game/core/audio/music_player.lua game/core/audio/music_scene.lua` und `game/core/audio/moments.lua` löschen, dazu die fünf Dateien der Oberfläche (§4.2): dann gilt wieder der Stand von S4-30 (der Hook `victory` an der Klassifizierung, die Stinger nur im Modus `results`). Kein Spielstand, keine Asset- und keine Konfigurationsdatei und kein `game.project` sind berührt.
