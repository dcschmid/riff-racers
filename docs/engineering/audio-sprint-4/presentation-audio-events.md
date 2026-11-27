# Sprint 4 (Audio) — S4-31: Finish, Podium und Meisterschaftsabschluss (`presentation-audio-events.md`)

Stand: 2026-11-27, Branch `feat/sprint4-audio-forge`, Basis `e6187c69` (S4-30). Paket S4-31 (Teilbereich F, Adaptiv und Präsentation). Berührt: `game/core/audio/music.lua`, `music_player.lua`, `music_scene.lua`, das neue reine `moments.lua`, fünf Dateien der Oberfläche und des Ablaufs (nur Hook-Aufrufe und die Bindung an die Uhr der Anzeige: §4.2), Tests, Werkzeug, Doku. **Nicht berührt:** `game.project`, jede Datei des Gameplay-Freeze (`game/core/rewind`, `results`, `championship`, `race`, …), `game/ui/results/model.lua` und die Zeiten der Enthüllung, jede Klangdatei, `music.json`.

Kennzeichnung: **VERIFIED** = gemessen oder an Code belegt (Test oder Lauf genannt); `NOT TESTED` / `NOT MEASURED` / `NOT IMPLEMENTED` nach den gemeinsamen Regeln. **Gehört ist nichts.**

## 1. Kurzfassung

**Status: PARTIAL.** Die freigegebenen Stinger sitzen jetzt an den sichtbaren Momenten, ohne Stapel, ohne Wiederholung und ohne Schnitt, auch beim Überspringen, mit dem Jubel des Publikums, in der echten Engine gemessen; **gehört hat es niemand**.

1. **Befund:** im echten Ablauf konnten die Stinger fast nie erklingen (F-21: das 3D-Finish jedes Rennens wechselt sofort in die Szene `podium`, in der der Koordinator sie verwarf oder abschnitt); der Sieg wurde bei der **Klassifizierung** ausgerufen, 0 bis 20 s vor dem Moment, in dem der Sieger zu sehen ist (F-22); das Finale spielte seine beiden Klänge beim Aufbau der Anzeige, zugleich und bei jedem Besuch (F-23); das Vermerkbuch „schon gespielt“ ging mit jedem Wechsel der Musik verloren (F-24); drei Hooks im selben Augenblick wurden **drei Stinger hintereinander** (F-25); ein laufender Stinger wurde hart abgeschnitten (F-26); das Finale schaltete 0,38 s auf die gewöhnliche Menümusik (F-28, in der Engine gemessen); Co-op nach Riff Rewind behielt die Schleife der Wiedergabe (F-27, nur im Code).
2. **Änderung** (§4; die letzten vier Punkte auf Ihre Rückfrage „wenn du da was machen kannst“): der Koordinator spielt Stinger in der Ergebnismusik und in den Szenen `podium` und `champion`, **einen zugleich**, die höchste Priorität zuerst, ein späterer verfällt nach 2 s, **einmal je Ergebnis** (Kennung im Hook), mit **Ausblenden in 0,25 s** statt Schnitt; eine neue reine Hilfe `moments.lua` bindet die Klänge an die **Uhr der Anzeige** (Sieger bei 2,2 s, Meister bei 4,4 s, Pokal bei 7,4 s), bei einer Wiederholung still; die Stufen `world` und `perfect` der Enthüllung fragen ebenfalls den Stinger; der Wechsel in das Finale startet keine Musik; **wer das Podium oder das Finale überspringt, hört den Sieg trotzdem einmal** (beim Schlussbild, nie bei einer Wiederholung); **das Publikum jubelt** im Podium und beim Meister (`crowd_podium_cheer`: die freigegebenen Schnitte des Zielstrich-Jubels, in der Bank `ui` der Shell, keine neue Datei). Keine neue Klangdatei, kein Registerschlüssel von `music.json`, keine Anzeige, kein Ergebnis, kein Gameplay.
3. **Gemessen** (§6, echte Abläufe der Oberfläche unter `xvfb-run` und eine Tonaufnahme): der Sieger-Stinger kommt bei Szenenuhr **2,21 s** (Soll 2,2), im Finale der Meister bei **4,41 s** (4,4) und der Pokal bei **7,43 s** (7,4); der zweite Stinger beginnt, sobald der erste zu Ende ist; beim Überspringen, nach den gespeicherten Highlights, nach PERFORMANCE und beim zweiten Besuch des Finales: **kein** weiterer Stinger; in der Tonaufnahme **3** Stinger-Stimmen für **sechs** Skript-Hooks (Sieg, Rekord, Freischaltung; die anderen verfielen nach 2 s oder waren Wiederholungen), nie mehr als **2** Musikstimmen, 0 Skriptfehler, ein Stinger, der vom nächsten Rennen mitten im Klang beendet wird, blendet aus; **übersprungen** ruft das Schlussbild den Sieg einmal aus (nicht fünfmal bei fünf Esc), **wiederholt** bleibt es still; der echte **Co-op-Ablauf nach Riff Rewind** bringt die Ergebnismusik zurück (§6.4); der Jubel hebt die Mischung messbar (§6.5).
4. **Tests:** `tests/music_presentation.lua` **92 Prüfungen** auf beiden Interpretern (gegen den Stand `e6187c69` scheitert die Datei am Befund F-21), **27 von 30 Mutanten gefangen** (die drei übrigen sind gleichwertig), `tests/test_music_presentation.py`; die Verträge von S4-09, S4-28, S4-29, S4-30 laufen unverändert grün.
5. **Offen:** nichts gehört (§8); die Musikstücke von Podium, Finale und Ergebnis sind vorläufig (`music.json`), gemessen und **nicht ersetzt**, der Anfang des Podiumsstücks ist 14 bis 18 dB leiser (F-30, §5); der Zustand von Co-op nach Rewind **vor** dem Fix ist in der Engine nicht gefahren.

## 2. Die Abläufe: was bei jedem sichtbaren Moment erklingt (VERIFIED: Code, Test und Lauf je Zeile genannt)

Alle Quellen sind Zeilen im Spiel; **niemand außer den hier genannten Dateien sendet einen Stinger** (`tests/test_music_presentation.py`: jeder `music_hook("victory" | "new_record" | "reward_unlock")` im Spiel steht in einer dieser vier Dateien und trägt die Kennung des Ergebnisses). Der Zustand „vorher“ ist der Stand von `e6187c69` (S4-30).

### 2.1 Vom Zielstrich zum Podium (Solo: Quick Race und Meisterschaftsrennen)

| Nr. | sichtbarer Moment | Quelle | was erklingt | vorher → nachher |
|---|---|---|---|---|
| A1 | der Mensch fährt über die Linie | `core/audio/feedback.lua:77`, `core/audio/crowd.lua` (S4-27) | SFX `finish` des Karts, der Jubel-Einzelklang `crowd_finish_swell` der Strecke (Rennbank) | unverändert |
| A2 | alle Menschen im Ziel | `core/audio/feedback.lua:79` (Hook `results`, Duck 0,8 s) | die Ergebnismusik `results_main` blendet in 1,5 s ein, die Rennschleife aus | unverändert |
| A3 | das Feld ist klassifiziert (alle im Ziel oder 20 s nach dem Letzten) | `app/results_flow.lua:41` | **Solo: nichts** (kein sichtbarer Moment: die Anzeige steht noch im Auslauf oder im Warteraum); **Co-op:** Hook `victory` bei Platz 1, die Tabelle ist in diesem Augenblick die Anzeige | **vorher:** Hook `victory` bei Platz 1 in **jedem** Modus, 0 bis 20 s vor dem Podium (§3, F-21) |
| A4 | das 3D-Finish erscheint (Auslauf 1,9 s) | `app/flow.lua:23` (`screen_transition` 0,4), `ui/championship/finish.lua:118` | UI-Klang `race_results` (`challenge_complete`, Gain 0,55) und der Wechsel der Musik zur Szene `podium` (`global_podium`, Blende 1 s) | unverändert |
| A5 | der Sieger tritt auf das Podest (Szenenuhr **2,2 s**, `podium.RACE_ENTER[1]`; das Konfetti folgt bei 2,4 s) | `ui/championship/finish.lua:154` (neu), `core/audio/moments.lua` (neu) | der Stinger `victory` (3,59 s) über der Podiumsmusik **und der Jubel des Publikums** (`crowd_podium_cheer`, die freigegebenen Schnitte des Zielstrich-Jubels, 4 s), **nur bei Platz 1, einmal je Rennen** | **vorher: nichts** (der Stinger wurde in A3 eingereiht und vom Wechsel in A4 gekappt oder lief im Warteraum, F-21, F-22; ein Jubel war im Podium nicht zu hören, F-29) |
| A6 | Überspringen (Bestätigen/Zurück in den ersten 3,4 s) | `ui/championship/finish.lua` `skip`, `state.ceremony_skip` | wer **überspringt, hört den Sieg trotzdem einmal**: in dem Augenblick, in dem das Schlussbild mit dem Sieger erscheint, kommen der Stinger und der Jubel (kam der Moment schon, kommt nichts mehr) | neu (die erste Fassung war hier still) |
| A7 | PERFORMANCE und zurück, GESPEICHERTE HIGHLIGHTS und zurück (`self.replay`) | `ui/championship/finish.lua` (`model.replay`), `core/audio/music.lua` | **nichts**: die Show läuft nicht noch einmal (Modus `replay`), die Musik läuft durch (dieselbe Szene startet nicht neu); der Koordinator merkt sich das Ergebnis über jeden Wechsel | vorher: der Vermerk „schon gespielt“ ging mit jedem Wechsel verloren (F-24) |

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
| der Meister erscheint (Szenenuhr **4,4 s**, `podium.FINAL.enter[1]`) | `ui/championship/ceremony.lua:137` (neu) | UI-Klang `championship_victory`; bei einem Spieler als Meister der Stinger `victory` und der Jubel `crowd_podium_cheer` | **vorher** beide Klänge beim **Aufbau** der Anzeige, vor der 3D-Szene, und bei jedem Besuch noch einmal (F-23) |
| der Pokal fängt das Licht (Szenenuhr **7,4 s**, `podium.GLINT.at`) | `ui/championship/ceremony.lua:144` (neu) | wenn **diese** Serie den Pokal gewonnen hat und er noch nicht gesehen wurde: UI-Klang `trophy_unlocked` und der Stinger `reward_unlock` (er folgt dem Stinger des Meisters nach dessen Ende, 0,6 s später, und ist noch innerhalb seiner 2 s) | vorher: der Klang beim Aufbau |
| Überspringen (Bestätigen/Zurück), auch fünf Taps in 0,6 s | `ui/championship/ceremony.lua` | **der Meister wird einmal ausgerufen** (Chime, bei einem Spieler als Meister Stinger und Jubel), der Pokal nicht (er steht im Rückblick) | neu |
| das Finale schon gesehen (`ceremony_seen`: das Finale noch einmal ansehen) | `app/championship_flow.lua:119` (`state.ceremony_skip=r.ceremony_seen`), `ui/championship/ceremony.lua` (`carry.replay`) | **nichts** außer der Musik: alle Momente werden still verbraucht | neu: vorher spielten beide Klänge bei jedem Besuch |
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
| F-27 | **Co-op nach Riff Rewind:** nichts beendete die Musik der Wiedergabe (`rewind`), sie lief unter der Ergebnistabelle weiter (das Solo-Finish hookt die Szene `podium` selbst) | `main/rewind.lua:14`, `app/flow.lua` (kein Hook für `RESULTS`); behoben und **in der Engine bestätigt** (§6.4); der Zustand davor ist nur aus dem Code und dem Lua-Ablauf belegt |
| F-29 | **Im 3D-Finish und im Finale war kein Jubel zu hören**, obwohl das Publikum auf dem Bild jubelt: der Jubel-Einzelklang der Ziellinie liegt in der Rennbank, die dort entladen ist | Registry (`bank: race`); das Finish ist ein Bild der Shell |
| F-30 | **Die ersten 8 s des Podiumsstücks sind fast still** (14 bis 20 dB unter dem Stück; die Sieger erscheinen bei 0,9 bis 2,2 s): Stinger und Jubel stehen über einer leisen Musik, die erst bei etwa 8 s einsetzt. **Gemessen, nicht geändert** (§5) | `presentation_music.py`, `presentation-music.json` |
| F-28 | **Das Finale schaltete für 0,38 s auf die gewöhnliche Menümusik**: der Zustandswechsel `CHAMPIONSHIP_CEREMONY` stand in der Liste der Menüs und startete `menu_main` (auch wenn noch nichts spielte), die Anzeige sagte erst Bilder später `champion` | Engine, Baseline `demo-finale skip`: `MUSIC_CUE menu_main` 0,381 s vor `global_champion` |

## 4. Änderungen

### 4.1 Der Koordinator (`game/core/audio/music.lua`, `music_player.lua`, `music_scene.lua`)

**Drei Versprechen für Stinger** (`music.lua` `sting`, `STING_LATE`, `STING_PRIORITY`; `tests/music_presentation.lua` §2 bis §6):

1. **Ein Stinger zugleich**, und ein zweiter, der ankommt, während der erste klingt, wird danach **nicht** mehr gespielt: ein Stinger, der nicht innerhalb von `STING_LATE` = 2,0 s nach seinem Hook beginnen kann, verfällt (sein Moment ist vorbei). Kommen mehrere zugleich, beginnt der mit der höchsten Priorität: `victory` (3), `reward_unlock` (2), `new_record` (1). Zwei Momente, die weiter auseinander liegen als der erste Stinger lang ist, sind zwei Stinger.
2. **Einmal je Ergebnis:** der Hook trägt die Kennung dessen, worum es geht (`data.result`: das Rennen `race_id`, die Serie `instance_id`), und das Vermerkbuch (`sting_ledger`, Schlüssel `Kennung:Name`) übersteht jeden Wechsel der Musik; es wird geleert, wenn ein **neues Rennen** beginnt.
3. **Nur dort, wo die Musik die einer Präsentation ist:** die Ergebnismusik (Modus `results`) und die Szenen `podium` und `champion` des Menüs (das 3D-Finish, das Finale). Nicht im Rennen, nicht in anderen Menüszenen.

**Neu seit der Rückfrage des Inhabers („wenn du da was machen kannst“):** (1) `moments.step` kennt drei Arten: lebend (der Moment im Augenblick, höchstens `LATE` = 1 s zu spät), **übersprungen** (der Spieler springt zum Schlussbild: **ein** Moment mit `skip=true` wird dann einmal gehört, der Sieger, der Meister) und **wiederholt** (nichts, nie); (2) **der Jubel des Publikums im Podium und im Finale** (`crowd_podium_cheer`): derselbe freigegebene Schnitt wie der Jubel der Ziellinie (`crowd_finish_swell`, zwei Aufnahmen, CC0, gehört am 2026-11-23: `approved-assets.csv`), **keine neue Datei**, als Klang der Bank `ui` der Shell registriert (`sounds.json`: Bank `ui`, Kategorie `sfx`, Gain 0,8, Priorität 60; erzeugt: zwei Komponenten in `app.collection`, zwei `.sound`), damit er dort klingt, wo die Rennbank entladen ist; (3) die Werkzeuge `tools/audio_pipeline/coop_rewind_probe.py` (der echte Co-op-Ablauf mit dem angesehenen Replay) und `presentation_music.py` (die vorläufigen Stücke, gemessen).

Dazu: **ein Stinger, dessen Kontext endet, blendet in `STING_OUT` = 0,25 s aus** (`music_player.lua` `release_sting`, gehalten wird seine Bank, bis er still ist); `racing.music_script` kennt die Schritte `results`, `victory`, `record`, `unlock`, `podium`, `champion`, `rewind`, `menu`, `newrace` und die Uhr `t` (Sekunden seit dem Ziel), die Entwicklerzeilen `MUSIC_CUE` und `MUSIC_STING` (nur mit `racing.audio_state=1`); `music_scene.defers` (neu): der Wechsel in `CHAMPIONSHIP_CEREMONY` startet keine Musik, auch nicht, wenn noch nichts spielt (F-28).

### 4.2 Die Bindung an sichtbare Momente

| Datei | Änderung |
|---|---|
| `game/core/audio/moments.lua` (neu, rein) | `new(list)`, `step(s, t, mode)`: ein Moment `{name, at, skip}` auf der Uhr einer Anzeige feuert **einmal**. **Lebend** (`mode` nil): wenn die Uhr ihn erreicht, höchstens `LATE` = 1,0 s danach, sonst still. **Übersprungen** (`"skip"`: der Spieler springt zum Schlussbild, die Uhr geht auf 99): alle werden verbraucht, **einer** mit `skip=true` wird gehört, sofort (der Sieger, der Meister: das Ergebnis steht im Schlussbild; ein Moment, der schon klang, wird nicht noch einmal gerufen). **Wiederholt** (`"replay"` oder `true`: die Anzeige wird noch einmal gezeigt oder das Finale war schon gesehen): nichts, nie. Die erste Fassung ließ das Überspringen still (der Brauch von `cues.step`); die Rückfrage des Inhabers hat es geändert |
| `game/ui/championship/finish.lua` | ein Moment `victory` bei `podium.RACE_ENTER[1]` (nur wenn der Spieler gewinnt: `m.you.tone=="win"`; `skip=true`): Stinger und Jubel; der Modus aus `self.replay` und `state.ceremony_skip`; das Vermerkbuch im `carry` der Anzeige |
| `game/ui/championship/ceremony.lua` | zwei Momente `champion` (`podium.FINAL.enter[1]`, 4,4 s, `skip=true`) und `trophy` (`podium.GLINT.at`, 7,4 s); die beiden UI-Klänge wandern vom Aufbau dorthin, beim Meister kommen Stinger und Jubel dazu; `carry.replay` hält fest, dass das Finale schon gesehen war; die Musik-Szene wird einmal gesetzt |
| `game/ui/results/cues.lua` | Hooks der Stufen mit der Kennung des Ergebnisses; `world` und `perfect` fragen den Stinger `reward_unlock`; die Co-op-Seite sendet die Kennung mit |
| `game/app/results_flow.lua:41` | der Hook `victory` der Klassifizierung nur noch in Co-op (dort ist sie der sichtbare Moment) |
| `game/app/flow.lua:32` | Co-op: Rückkehr aus Riff Rewind auf `RESULTS` holt die Ergebnismusik zurück |
| `game/content/audio/sounds.json` und was `generate.py` daraus macht (`sounds.lua`, `banks.lua`, `app.collection`, `banks/a_crowd_podium_cheer_*.sound`) | der Klang `crowd_podium_cheer` (s. o.) |

**Ausnahmen von der Freeze-Regel** (`00-scope-and-safety.md` §5): die fünf Dateien oben außerhalb `game/core/audio/` sind Dateien der Oberfläche und des Ablaufs; die Änderungen sind die Hook-Aufrufe und die Uhr-Bindung, **keine** Anzeige, kein Ergebnis, keine Speicherung, kein Gameplay wird berührt (`game/core/rewind`, `game/core/results`, `game/core/championship`, `game/ui/results/model.lua` bleiben leer).

## 5. Nicht gebaut, mit Grund

| Was | Grund |
|---|---|
| **Der Anfang des Podiumsstücks** (die ersten 8 s sind 14 bis 20 dB unter dem Stück, F-30) | ein Einstieg bei 8 s wäre ein Eingriff in ein Stück, das niemand geprüft hat (`music.json`: „human review pending“); er braucht ein Ohr. Die Zahlen und die Hörprobe liegen bereit (§6.5, §8); der Mechanismus (ein `entry` je Stück, wie `final_lap_entry` von S4-29) wäre eine Datenzeile und 15 Zeilen Code |
| Stinger bei Platz 2 oder 3 | die Stinger sind die freigegebenen drei (Sieg, Rekord, Freischaltung); ein Stinger für Platz 2/3 wäre ein viertes Stück; das 3D-Finish zeigt sie mit dem UI-Klang `race_results` und der Musik |
| neue Musik für Podium, Finale, Ergebnis | die Stücke `global_podium`, `global_champion`, `results_main`, `menu_main` sind **vorläufig** (`music.json`: „Provisional local ACE-Step; human review pending“); sie zu ersetzen wäre ein eigenes Paket mit Hörfreigabe |
| Änderungen an Anzeige, Zeiten, Ergebnissen, Stufen der Enthüllung, `ui/results/model.lua` | Audio ist Konsument; die Zeiten des Modells sind die sichtbaren Momente |

## 6. Messungen (VERIFIED, echte Engine 1.14.1)

**Bedingungen.** Defold 1.14.1 (Debug-Engine), `sound.device=null` für die Abläufe der Oberfläche (der Koordinator läuft mit allen Stimmen und Entscheidungen; die Aufnahme ist eine eigene), die Proben der Oberfläche unter `xvfb-run` (1280 × 720, die echten Bildschirme, die echte 3D-Szene, die Fixtures `racing.show_review` für die Rennen, die die Proben selbst benutzen), `racing.audio_state=1` für die Zeilen `MUSIC_CUE` und `MUSIC_STING`, `racing.menu_probe=1` für `SHELL_MOMENT` und `SHOW_MOMENT`; die Auswertung steht in `tests/fixtures/presentation_audio_engine_1_14_1.json` (`presentation_evidence.py`). Ein Neubau mit dem endgültigen Code vor allen Läufen. **Gehört ist nichts.**

### 6.1 Die echten Abläufe der Oberfläche (Proben von UI-Paket 12, 13 und 15, unverändert; nur der Rekorder ist an)

| Lauf | was | Musik (Folge der Stücke) | Momente (Szenenuhr, s) | Stinger |
|---|---|---|---|---|
| `plain` | das 3D-Finish eines Sieges (Quick Race, Fixture), bis das Podium steht | global_podium | victory 2,21 | victory (1 gespielt) |
| `skip-early` | Überspringen in den ersten Bildern (Esc) | global_podium | victory 99,00 | victory (1 gespielt) |
| `pad` | Überspringen mit dem virtuellen Pad (A) | global_podium | victory 99,00 | victory (1 gespielt) |
| `replay` | GESPEICHERTE HIGHLIGHTS und zurück, dreimal (Quick Race) | global_podium | victory 2,22 | victory (1 gespielt) |
| `repeat` | PERFORMANCE und zurück, viermal (Meisterschaftsrennen) | global_podium | victory 2,22 | victory (1 gespielt) |
| `rs-quick-win` | Quick-Race-Sieg mit den Tabellen | global_podium | victory 2,21 | victory (1 gespielt) |
| `rs-finish-win` | Meisterschaftsrennen mit Sieg | global_podium | victory 2,23 | victory (1 gespielt) |
| `finale-glint` | das Finale, das Spiel läuft bis nach dem Pokal | global_champion | champion 4,41, trophy 7,43 | victory, reward_unlock (2 gespielt) |
| `finale-glint-skip` | das Finale, übersprungen | global_champion | champion 99,00 | victory (1 gespielt) |
| `finale-mash` | das Finale, fünf Esc in 0,6 s von Bild 1 an | global_champion | champion 99,00 | victory (1 gespielt) |
| `finale-deliberate` | das Finale: Esc überspringt, ein Esc nach einer Pause geht weiter | global_champion → global_championship | champion 99,00 | victory (1 gespielt) |
| `df-recap` | das Demo-Finale mit dem Rückblick (Tab) | global_champion → global_championship | champion 99,00 | victory (1 gespielt) |
| `df-skip` | das Demo-Finale: Esc, Enter | global_champion → global_championship | champion 99,00 | victory (0 gespielt) |
| `df-series` | die echte gespeicherte Serie: das Finale ansehen, noch einmal ansehen, neu starten | menu_main → menu_main → global_championship → global_champion → global_championship → menu_main → global_championship → global_champion → global_championship → menu_main | champion 99,00 | victory (1 gespielt) |

Gelesen: **ein** Sieger-Stinger je Rennen, bei der Szenenuhr des Siegers; **keiner** beim Überspringen, bei der Rückkehr aus den gespeicherten Highlights, beim Wechsel der Seiten, bei einem zweiten Besuch des Finales; im Finale Meister und Pokal an ihren Uhrzeiten, der zweite Stinger 0,6 s nach dem Ende des ersten; und **keine gewöhnliche Menümusik** im Finale (F-28: vorher 0,38 s `menu_main`).

### 6.2 Das Skript des Koordinators als Ton (`racing.audio_music_only=1`, OpenAL-Soft-`wave`, nur Musik; Razorline Riot, Rundenfixture)

Das Skript (Sekunden seit der Flagge): `t2:podium` (das 3D-Finish übernimmt), `t4.2:victory`, `t4.3:record`, `t4.4:unlock` (drei Hooks im Abstand von 0,1 s), `t9:victory` (dasselbe Ergebnis noch einmal), `t10:record`, `t16:champion` (das Finale), `t20.4:unlock`, `t22.5:newrace` (das nächste Rennen, **mitten im Stinger**).

Musik: razorline_riot_continuous (nil, 3,7 s) → razorline_riot_final_lap (nil, 82,0 s) → razorline_riot_main (nil, 151,2 s) → results_main (nil, 152,9 s) → global_podium (podium, 154,9 s) → global_champion (champion, 168,9 s) → razorline_riot_continuous (nil, 175,4 s).

| Stinger | Beginn (Aufnahme, s) | Länge (s) | Pegel davor → darin (LUFS, K-gewichtet) | Spitze (dBFS) |
|---|---:|---:|---|---:|
| `victory` | 157,08 | 3,61 | −29,6 → −23,1 | −14,6 |
| `new_record` | 162,88 | 3,36 | −29,5 → −21,9 | −9,0 |
| `reward_unlock` | 173,28 | 2,10 | −29,1 → −21,5 | −10,8 |

Verworfen (Grund): new_record: late; reward_unlock: late; victory: already played. Musikstimmen in der Spitze: 2, Skriptfehler: 0.

### 6.2b Das Finale als Ton (zweites Skript: `t2:champion`, `t6.4:victory` + `t6.4:cheer`, `t9.4:unlock`)

| Stinger | Beginn (Aufnahme, s) | Länge (s) | Pegel davor → darin (LUFS) | Spitze (dBFS) | 10-ms-Schritt am Ende |
|---|---:|---:|---|---:|---:|
| `victory` | 159,13 | 3,61 | −29,1 → −22,3 | −14,0 | 0,74 |
| `reward_unlock` | 162,73 | 3,25 | −22,5 → −22,3 | −11,6 | 0,72 |

Der zweite Stinger (Pokal) beginnt in dem Augenblick, in dem der erste (Meister) endet, und läuft **zu Ende** (3,25 s von 3,23 s des Klangs).

### 6.3 Vorher / Nachher auf demselben Ablauf (Lua, der **unveränderte** Koordinator `e6187c69` gegen den neuen, dasselbe Skript)

| Ablauf | vorher | nachher |
|---|---|---|
| der Sieg wird ausgerufen, 0,5 s später wechselt das 3D-Finish in die Szene `podium` | der Stinger **wird hart abgeschnitten** (`leave_context`) | er **blendet in 0,25 s aus** |
| Rekord und Freischaltung kommen in der Szene `podium` an | **beide verworfen** (nur der Modus `results` galt) | gespielt (der Stinger mit der höheren Priorität; der zweite verfällt, wenn er nicht innerhalb 2 s beginnen kann) |
| drei Hooks im selben Augenblick in der Ergebnismusik | **drei Stinger hintereinander** (`victory_sting → new_record_sting → reward_unlock_sting`, 10 s) | **einer** (`victory_sting`) |
| dasselbe Ergebnis noch einmal, nach einem Wechsel der Musik | wieder gespielt (der Vermerk war weg) | nicht (Kennung des Ergebnisses) |

### 6.4 Co-op nach Riff Rewind (F-27)

Der echte Co-op-Ablauf von `tools/validation/coop_probe.py` (Tastatur und virtuelles Pad, die Fixture-Taste F8 beendet das Rennen) bis zum Angebot, dann **das Replay angesehen** (der Teil, den jene Probe überspringt): Bildschirme `RACE_FINISH, REWIND_OFFER, REWIND_PLAY, REWIND_SAVE, RESULTS`; Musik `results_main(results/nil) → global_riff_rewind(menu/rewind) → results_main(results/rewind)`: **PASS**. Auf der Co-op-Tabelle spielt wieder die Ergebnismusik im Modus `results`, nicht die Schleife der Wiedergabe (`tools/audio_pipeline/coop_rewind_probe.py`). Der Zustand **ohne** die Zeile in `flow.lua` ist in der Engine **nicht** gefahren (ein Neubau des alten Stands); belegt ist er durch den Code (kein Hook beendet die Szene `rewind`) und den Lua-Ablauf (`tests/music_presentation.lua` §10).

### 6.5 Der Jubel des Publikums im Podium und im Finale (`crowd_podium_cheer`)

Dasselbe Skript zweimal im **echten Mix** (Effekte an: der Jubel liegt in der Kategorie `sfx`, die `racing.audio_music_only=1` stumm schaltet), ohne und mit dem Schritt `cheer` bei Aufnahmesekunde 156,52, beide mit dem Sieger-Stinger; die zwei Aufnahmen auf ihren Skriptschritt `podium` ausgerichtet (das Podiumsstück beginnt in beiden bei Null). Der Pegel (K-gewichtet, 400 ms) in den Sekunden 0,4 bis 3 nach dem Jubel: **−21,4 LUFS mit, −23,0 LUFS ohne** (davor −40,8 LUFS): der Jubel hebt die Mischung um **1,3 dB** (Median; 0,3 bis 3,5 dB); die Messunruhe der Methode vor dem Jubel: höchstens 0,3 dB. Die Aufnahme ist die Engine selbst; ob der Pegel (Gain 0,8) und die Länge (4 s) zum Sieger-Stinger (3,6 s) passen, entscheidet das Ohr (§8).

### 6.6 Die vorläufigen Stücke von Podium, Finale und Ergebnis, gemessen (`presentation_music.py`, `presentation-music.json`; **nicht ersetzt**)

| Stück (Klang) | Länge | LUFS | True Peak (dBTP) | Schleifennaht / Ende | die ersten 8 s gegen das Stück (dB, 2-s-Blöcke) | Stand |
|---|---:|---:|---:|---|---|---|
| `menu_main` | 36,9 s | −17,9 | −4,6 | Naht −0,5 dB | −1 / −1 / −2 / −0 | vorläufig, ungehört |
| `results_main` | 37,2 s | −18,0 | −4,7 | Naht −0,6 dB | −1 / −0 / 1 / 0 | vorläufig, ungehört |
| `global_podium` | 69,8 s | −18,0 | −7,3 | faded to silence | −17 / −18 / −15 / −14 | vorläufig, ungehört |
| `global_champion` | 124,8 s | −18,0 | −6,4 | faded to silence | −4 / −4 / −1 / −2 | vorläufig, ungehört |
| `global_championship` | 41,7 s | −18,3 | −4,0 | Naht 0,2 dB | 0 / −0 / −2 / −7 | vorläufig, ungehört |
| `global_garage` | 43,2 s | −17,9 | −5,0 | Naht 0,7 dB | −1 / −0 / 1 / −1 | vorläufig, ungehört |
| `global_riff_rewind` | 44,3 s | −19,5 | −3,7 | Naht −4,0 dB | −2 / −0 / 0 / 0 | vorläufig, ungehört |
| `victory_sting` | 3,6 s | −16,0 | −4,9 | open end | 0 | freigegeben (Hörprobe S4-09) |
| `new_record_sting` | 3,3 s | −16,1 | −2,6 | ring-out | 0 | freigegeben (Hörprobe S4-09) |
| `reward_unlock_sting` | 3,2 s | −16,1 | −4,0 | open end | 0 | freigegeben (Hörprobe S4-09) |
| (die fünf Rennstücke zum Vergleich) | – | −19,1 bis −18,0 | – | – | – | vorläufig, ungehört |

Gelesen: alle Stücke liegen im Pegel der Rennstücke (−17,9 bis −19,5 LUFS gegen −18,0 bis −19,1), die Schleifen springen an der Naht um höchstens 0,7 dB, die zwei einmaligen Stücke enden in einer Blende. Die Stinger liegen 2 LU über den Stücken (−16,0 bis −16,1 LUFS) und stehen mit dem Duck der Musik (−3 dB) etwa 5 dB über ihr. **Auffällig ist nur der Anfang von `global_podium`:** die ersten 8 s sind 14 bis 18 dB unter dem Stück (die Einleitung), die Sieger erscheinen bei 0,9 bis 2,2 s, der Sieger-Stinger steht bei 2,2 s über einer fast stillen Musik. Der Einstieg erst bei 8 s wäre eine Zeile Daten, aber ein Eingriff in ein ungeprüftes Stück (§5).

## 7. Tests (VERIFIED)

| Test | Was | Ergebnis |
|---|---|---|
| `tests/music_presentation.lua` (neu, beide Interpreter) | der **echte Koordinator** mit der echten Registry (die drei Stinger, die Szenen `podium`, `champion`, `rewind`): wo ein Stinger klingen darf und wo nicht; ein Stinger zugleich, die Priorität, das Verfallen nach `STING_LATE`; einmal je Ergebnis über jeden Wechsel und über den Hook `music_hook`; ein neues Rennen leert das Vermerkbuch; das Ausblenden bei einem Wechsel (der Pegel fällt nur, ohne Sprung, endet in Stille, die Stimme ist beendet); das Finale mit den echten Zeiten von `podium.lua` (Meister 4,4 s, Pokal 7,4 s: beide Stinger, der zweite folgt dem ersten); `moments.lua` (einmal, nie bei Überspringen, nie veraltet, auch nicht im Augenblick der Fälligkeit); die echten Stufen von `cues.lua` mit dem Hook, der Kennung, dem Überspringen und dem Vermerkbuch; `CHAMPIONSHIP_CEREMONY` behält das Bett; Rückkehr aus dem Rewind; Neustart mitten im Stinger | **PASS, 92 Prüfungen** (Referenz-Lua und LuaJIT `-joff`); **gegen den Stand `e6187c69` scheitert die Datei an der ersten Zeile des Befunds F-21** |
| `tests/test_music_presentation.py` (neu) | beide Lua-Spuren; jeder Stinger-Hook im Spiel trägt `result=` und kommt aus einer der vier Dateien; Solo-Sieg nicht bei der Klassifizierung; die Anzeigen binden an `ENTER[1]`, `FINAL.enter[1]`, `GLINT.at` und an `state.ceremony_skip`; die Momente sind rein; die Rekorderzeilen sind Entwicklung; die Skriptschritte; die Zahlen; keine Datei außerhalb der erlaubten Pfade und keine des Freeze; die Läufe der Engine (§6); Doku | **PASS** |
| Mutationen (Wegwerfskript, nicht im Repo) | 30 Mutanten: Stinger nur im Modus `results` / in jeder Menüszene / im Rennen; Vermerkbuch ignoriert / ohne Kennung / nie geschrieben / über ein neues Rennen behalten; derselbe wartende Hook doppelt in der Warteschlange; Warteschlange verfällt nie / bleibt über einen Kontextwechsel / ohne Priorität; Stinger zugleich / während der Blende; Hook ohne Nutzlast; harter Stopp statt Ausblenden / Ausblenden bewegt sich nie / beendet nie / Vollstopp lässt ihn stehen; das Finale behält das Bett nicht; Moment: eine Wiederholung wird gehört / ein Überspringen ruft nichts aus / alle markierten / auch unmarkierte aus / ein lebender Moment ignoriert `LATE` / mehrfach / zu früh; `world` ohne Stinger / `trophy` mit Stinger; Kennung nicht gesendet / Co-op ohne Kennung | **27 von 30 gefangen, 3 überlebt, alle gleichwertig** (der Spieler verweigert einen zweiten Stinger ohnehin: `overlay` gibt bei `state.sting` `false`; der Abbau der Bank beendet eine nicht gestoppte Stimme ohnehin: `M.clean` in beiden anderen); die erste Fassung ließ drei weitere überleben (der Hook-Weg mit Nutzlast, das Ausblenden erreicht Stille, Überspringen im Augenblick der Fälligkeit): drei Prüfungen ergänzt |
| `tests/music.lua`, `music_state.lua`, `music_final.lua`, `music_chase.lua`, `test_music*.py`, `test_final_lap.py`, `results_model.lua`, `championship_finish.lua`, `rewind_flow.lua`, `ui_feedback.lua` | die Verträge der früheren Pakete und der Oberfläche | **unverändert grün** |
| `./tools/validate`, `./tools/defold build` | das ganze Projekt | siehe §1 |
## 8. Risiken, Nicht-Gemessenes, Freigaben

1. **Nichts gehört.** Die Zahlen sind Messungen am Ausgang der Engine und Protokolle; ob die Stinger zur richtigen Sekunde „sitzen“, ob 2,2 s nach dem Beginn des Finish zum Konfetti passen, ob der Stinger mit dem Jubel über der Podiumsmusik hochwertig klingt, ist **Ihre** Hörprobe. Die Stinger selbst sind von Ihnen freigegeben (S4-09: „ich finde die alle gut geworden“), der Jubel ist der von Ihnen gehörte Schnitt (2026-11-23: „ja die sind jetzt alle gut“), die Musikstücke von Podium, Finale und Ergebnis nicht (`music.json`: vorläufig). **Hörproben** (nicht im Repository, `build/s431/`): `script_finish/output.wav` (das Finish: Podium, Sieger-Stinger, Rekord, der Stapel, das Finale, das nächste Rennen; nur Musik), `script_finale/output.wav` (das Finale mit Meister und Pokal), `cheer_b/output.wav` und `cheer_a/output.wav` (das Finish **mit** und **ohne** Jubel, im echten Mix). **Ohren-Fragen:** (a) Pegel des Stingers (0,65) über der Podiumsmusik, die dabei um 3 dB sinkt, und des Jubels (Gain 0,8) darüber: eine Zeile in `sounds.json` für den Jubel, `STING_GAIN` für den Stinger; (b) der Sieger-Stinger bei 2,2 s, das Konfetti bei 2,4 s; (c) im Finale der Meister-Stinger bei 4,4 s und, sobald er zu Ende ist, der des Pokals; (d) klingt ein UI-Klang gleichzeitig mit dem Stinger (Rekord: `personal_best` und `new_record`; Freischaltung: `reward_unlock` zweimal) doppelt? Es ist eine Ebene, kein zweiter Stinger; wenn nicht, ist der UI-Klang die Stelle (`cues.lua`); (e) die Stille am Anfang des Podiumsstücks (F-30).
2. **Überspringen:** wer das Podium oder das Finale überspringt, hört den Sieg **einmal** im Augenblick des Schlussbildes (Stinger und Jubel; im Finale der Meister, der Pokal nicht), bei einer Wiederholung nichts. Das ist eine Entscheidung, keine Messung: ein Stinger **nach** einem Tastendruck, der die Show beenden soll, kann auffallen; wer ihn lieber still hat, nimmt `skip=true` aus den zwei Momenten (eine Zeile je Anzeige). Wird der Bildschirm gleich nach dem Überspringen verlassen, kommt der Stinger gar nicht mehr (die Warteschlange ist beim Wechsel leer) oder blendet in 0,25 s aus.
3. **Die Zeiten 2,2 s / 4,4 s / 7,4 s sind die der Anzeigen** (`podium.RACE_ENTER`, `FINAL.enter`, `GLINT.at`); ändert die Oberfläche sie, ziehen die Stinger mit (der Test hält die Bindung an die Konstanten, nicht an die Zahlen). Bei einer Verzögerung der Anzeige über 1 s verfällt ein lebender Moment still.
4. **Co-op nach Riff Rewind** ist in der Engine geprüft (§6.4: der echte Ablauf mit angesehenem Replay, die Ergebnismusik kommt zurück); der Zustand **davor** ist in der Engine nicht gefahren (ein Neubau des alten Stands), sondern aus dem Code und dem Lua-Ablauf belegt. Der Stinger `victory` bleibt in Co-op an der Klassifizierung (dort ist die Tabelle sichtbar); Co-op hat **keinen** Jubel im Podium (es hat kein Podium: die Tabelle).
5. **Der Jubel** ist eine Ebene aus den zwei freigegebenen Aufnahmen, kein neues Material; er klingt am Podium und beim Meister (Sieger und Meister, die Spieler sind), nicht bei Platz 2 oder 3 und nicht beim Pokal. Der Jubel der Ziellinie (S4-27) bleibt, wo er ist. Die Bank `ui` der Shell wächst um zwei Komponenten (dieselben Dateien wie die der Rennbank: kein zusätzlicher Klangspeicher; die Kapazitätsprüfung des Builds ist grün).
6. **Neustart der Anzeige:** die Uhr einer neu aufgebauten Anzeige beginnt bei 0 (die Oberfläche tut das schon vorher, `t0` je Anzeige); ein Moment, der vor dem Neuaufbau noch nicht gefeuert hat, kommt dann entsprechend später. Gefeuerte kommen nie wieder (das Vermerkbuch liegt im `carry`).
7. **Die vorläufigen Stücke** (Podium, Finale, Ergebnis, Menü, Garage, Meisterschaft, Rewind) sind **gemessen** (§6.6) und **nicht ersetzt**: ein Ersatz ohne Hörprobe wäre eine Behauptung, kein Fortschritt, und für „Keine Ersetzung ohne Qualitätsgrund“ gibt es keinen messbaren Grund außer dem stillen Anfang des Podiumsstücks. **Freigabe offen:** Ihr Ohr für die sieben Stücke (`listening-approvals.json` kennt sie nicht); wenn der Einstieg des Podiums bei 8 s besser klingt, ist das eine Zeile Daten.
8. **Ausnahmen/Freigaben:** `game.project` unverändert; sechs Dateien der Oberfläche, des Ablaufs und des Inhalts sind **mit Absicht** angefasst (§4.2: die fünf Hook-Dateien, dazu die erzeugte `app.collection`); in `00-scope-and-safety.md` §5 eingetragen. **Keine weitere Freigabe nötig.**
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
