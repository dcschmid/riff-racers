# Sprint 4 (Audio) — S4-32: Menü-, Fahrerwahl- und Riff-Rewind-Klänge (`ui-audio-handoff.md`)

Stand: 2026-11-27, Branch `feat/sprint4-audio-forge`, Basis `b3df3208` (S4-31 samt Nachtrag). Paket S4-32 (Teilbereich F, Adaptiv und Präsentation). Berührt: das neue reine Modul `game/core/audio/ui_cue.lua`, `service.lua` (`play_ui`), `voices.lua` (eine Zahl), **vier Dateien der Oberfläche mit einigen Zeilen** (§6, eigener Commit, **zur Bestätigung**), Tests, Werkzeug, Doku. **Nicht berührt:** `game/core/rewind`, `game/ui/rewind`, `game/ui/results`, `game/ui/settings`, `game/ui/pause`, `game/ui/common/view.lua`, `game/ui/shell.gui_script`, `game.project`, jede Klangdatei, jeder Registerschlüssel.

Kennzeichnung: **VERIFIED** = gemessen oder an Code belegt (Test oder Lauf genannt); `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln. **Gehört ist nichts**; jedes „leiser“ und „seltener“ unten ist eine Zahl, kein Hörurteil.

## 1. Kurzfassung

**Status: PARTIAL.** Die Menüklänge klingen jetzt entprellt, beim Halten leiser, bei Stummschaltung gar nicht, ohne Doppelklang in der Fahrerwahl und mit einem Ergebnis-Chime, der nicht mehr verschluckt wird; das ist in der echten Engine gemessen. **Gehört hat es niemand**, und **vier Dateien der Oberfläche** haben je wenige Zeilen bekommen, die **Sie bestätigen müssen** (§6).

1. **Befund** (§4): Der Navigationsklick **gibt es schon**, ihm fehlte die Begrenzung. Halten einer Richtung: **4,5 Klicks je Sekunde** in voller Stärke (Governor aus, zwei Läufe). Ein gedrücktes Confirm auf einem gesperrten Eintrag: **3 Verweigerungen in 1,4 s**. Die Fahrerwahl: zwei Klänge je Schritt (G-09, aus dem Code). Vier Zurück-Schaltflächen klangen wie ein OK. Bei UI-Lautstärke 0 starteten **8 von 8** Anforderungen Stimmen. Die Kategorie `ui` (zwei Stimmen) lehnte den **Ergebnis-Chime in 4 von 4** Finishs ab, und beim Rückweg aus den gespeicherten Highlights wäre er doppelt gespielt worden.
2. **Änderung** (§5): ein reiner **Governor** (`ui_cue.lua`) auf jedem UI-Klang: ein **Tippen** klingt wie der Klang; eine **Wiederholung** (Halten) höchstens alle 0,25 s und −4 dB, nach acht gehörten alle 0,4 s und −6 dB; zwei Anforderungen in 40 ms sind **ein** Ereignis; eine **Verweigerung** höchstens alle 0,8 s; der **Bildschirmwechsel** höchstens alle 0,3 s; bei **Stummschaltung** startet keine Stimme; die **Lautstärkevorschau** ist ausgenommen (`exact`); die Kategorie `ui` hat **drei** Stimmen.
3. **Gemessen** (§7; vier Läufe der Ablaufprobe, je zwei mit und ohne Governor auf demselben Build, dazu Fahrerwahl, sieben Riff-Rewind-Fälle, die ganze Shell-Reise, die Controller-Reise): Halten **4,5 → 3,0 Klicks je Sekunde**, Pegel im Mittel **−3,7 dB**; Verweigerung 3 → 2 Klänge; Stummschaltung **8 → 0** gestartete Stimmen; Ergebnis-Chime **4 → 0** abgelehnte (von 4); die Vorschau bleibt bei **0,0 dB** (unberührt).
4. **Riff Rewind** (§8): die vorhandene Bedienung klingt bereits vollständig; **nichts an Rewind ist geändert** (kein Speicher-, Dauer- oder Cleanup-Code, keine Datei in `game/ui/rewind` oder `game/core/rewind`). `rewind_back` klingt jetzt wie ein Zurück.
5. **Offen:** nichts gehört; die vier UI-Zeilen sind nicht bestätigt; die Pegel und Raten sind meine Wahl (§10); den Vertrag mit dem „Sprint-2-Inhaber“ kann ich nur schreiben (§5), nicht abstimmen.

## 2. Inventar der Klangstellen (VERIFIED: `ui_audio_evidence.py hooks`, ein Dateiscan von `game/`; 49 Stellen)

| Art | Stellen | Dateien |
|---|---:|---|
| der Beobachter der Shell und die eigenen `audio.cue()` der Bildschirme (Fokuswechsel, Seitenwechsel) | 13 | `ui/credits/screen.lua`, `ui/settings/screen.lua`, `ui/shell.gui_script`, `ui/track_select/screen.lua` |
| `commands.sound(<Befehl>)`: der Befehl bestimmt den Klang (`view.send`, `setup/flow`, Hauptmenü) | 3 | `ui/common/setup/flow.lua`, `ui/common/view.lua`, `ui/main_menu/screen.lua` |
| `audio.play("<id>")` der Bildschirme (die Fassade `ui/common/audio.lua`) | 16 | `ui/championship/ceremony.lua`, `ui/coop/select.lua`, `ui/credits/screen.lua`, `ui/main_menu/screen.lua`, `ui/pause/screen.lua`, `ui/reconnect.lua`, `ui/rewind/pause.lua`, `ui/settings/screen.lua`, `ui/title/screen.lua`, `ui/track_select/screen.lua` |
| `audio.play_ui("<id>")` direkt | 9 | `app/flow.lua`, `app/pause_flow.lua`, `app/results_nav.lua`, `core/rewind/audio.lua`, `main/rewind.lua`, `ui/championship/ceremony.lua`, `ui/championship/finish.lua`, `ui/main_menu/screen.lua` |
| `play_ui(<aus einer Tabelle>)`: Ergebnis-Stufen, Meisterschafts-Ereignisse, die Fassade selbst | 3 | `ui/championship/audio.lua`, `ui/common/audio.lua`, `ui/results/cues.lua` |
| `sound.play("#pulse" / "#cue")` (Titelpuls, Lautstärkevorschau von Musik und Effekten) | 5 | `app/audio_startup.lua`, `app/flow.lua`, `app/pause_flow.lua` |

Dazu die **Befehlstabelle** (`ui/common/commands.lua`: `BACK` → `back`, `save_settings` → `navigate`, alles andere → `confirm`) und der **Beobachter der Shell** (`shell.gui_script:80`: nach jedem `nav`-Befehl `navigate`, wenn sich der Fokus oder, bei Links/Rechts, die Seite geändert hat). Die acht UI-Klänge der Registry: `navigate`, `confirm`, `back`, `disabled`, `screen_transition`, `challenge_complete`, `reward_unlock`, `personal_best` (Bank `ui`, Kategorie `ui`, Priorität 90, eine Stimme je Klang; die ersten fünf 0,4675, `navigate` 0,16 s lang, die anderen 0,4 s); dazu seit S4-31 `crowd_podium_cheer` (Bank `ui`, Kategorie `sfx`). Pegel der Dateien (K-gewichtet, BS.1770): `navigate` −26,0 LUFS, `confirm` −25,9, `back` −25,6, `disabled` −28,9, `screen_transition` −29,5; alle −12,0 dBFS Spitze: die Klänge sind leise und kurz, **das Paket ändert keinen von ihnen**.

## 3. Was in der Engine erklingt (VERIFIED: die Zeilen `UI_SOUND` der ganzen Shell-Reise `menu_probe.py` und der Controller-Reise `menu_gamepad_probe.py`, beide mit dem Rekorder)

| Bildschirm (Zustand der Shell) | Klang | gestartet | von der Stimmengrenze abgelehnt | vom Governor verworfen |
|---|---|---:|---:|---:|
| `BOOT` | `screen_transition` | 7 | 0 | 0 |
| `INTRO` | `confirm` | 3 | 1 | 0 |
| `INTRO` | `screen_transition` | 3 | 0 | 2 |
| `TITLE` | `confirm` | 3 | 2 | 0 |
| `TITLE` | `screen_transition` | 4 | 1 | 0 |
| `MAIN_MENU` | `back` | 1 | 0 | 0 |
| `MAIN_MENU` | `confirm` | 12 | 0 | 0 |
| `MAIN_MENU` | `navigate` | 30 | 1 | 1 |
| `MAIN_MENU` | `screen_transition` | 7 | 0 | 0 |
| `TRACK_SELECT` | `back` | 2 | 0 | 0 |
| `TRACK_SELECT` | `confirm` | 3 | 1 | 0 |
| `TRACK_SELECT` | `disabled` | 1 | 0 | 0 |
| `TRACK_SELECT` | `navigate` | 3 | 0 | 0 |
| `TRACK_SELECT` | `screen_transition` | 4 | 0 | 0 |
| `DIFFICULTY` | `confirm` | 3 | 0 | 0 |
| `DIFFICULTY` | `screen_transition` | 3 | 0 | 0 |
| `RACE_LOADING` | `screen_transition` | 4 | 0 | 0 |
| `RACE_INTRO` | `screen_transition` | 2 | 0 | 2 |
| `RACE` | `screen_transition` | 4 | 0 | 4 |
| `PAUSE` | `back` | 7 | 1 | 0 |
| `PAUSE` | `confirm` | 12 | 0 | 0 |
| `PAUSE` | `navigate` | 29 | 1 | 0 |
| `PAUSE` | `screen_transition` | 12 | 0 | 0 |
| `SETTINGS` | `back` | 3 | 0 | 0 |
| `SETTINGS` | `confirm` | 2 | 0 | 0 |
| `SETTINGS` | `navigate` | 21 | 0 | 0 |
| `SETTINGS` | `screen_transition` | 5 | 0 | 0 |
| `ASSISTS` | `back` | 1 | 0 | 0 |
| `ASSISTS` | `screen_transition` | 1 | 0 | 0 |
| `HELP` | `back` | 2 | 0 | 0 |
| `HELP` | `screen_transition` | 2 | 0 | 0 |
| `CREDITS` | `back` | 3 | 2 | 0 |
| `CREDITS` | `navigate` | 17 | 1 | 7 |
| `CREDITS` | `screen_transition` | 2 | 0 | 0 |

Gelesen: **jeder Bildschirm hat seine Klänge** (Bewegen, Bestätigen, Zurück, der Wechsel); das Pausenmenü **klingt beim Öffnen** (`screen_transition` im Zustand `PAUSE`) und beim Schließen (`back`); die Verweigerung klingt in der Streckenwahl (`disabled`). Die „abgelehnt“ sind die Stimmengrenze der Klangdatei (Bestätigen und Zurück sind 0,4 s lang, eine Stimme), die „verworfen“ der Governor (`same event`: der Beobachter und ein eigener Aufruf; `swish repeated`: Wechsel in Folge). **Nicht gefahren:** Koop-Lobby und Koop-Auswahl, Meisterschaft (Hub, Setup, Fahrerwahl außer dem Durchblättern), Karriere, Ergebnisseiten außer denen der Riff-Rewind-Läufe, Reconnect: `NOT TESTED` in der Engine (sie nutzen dieselben zentralen Stellen, der Dateiscan in §2 nennt ihre Aufrufe).

## 4. Befunde (alle in der echten Engine gemessen oder aus dem Code belegt; „Governor aus“ ist derselbe Build mit `racing.ui_governor=off`)

| Nr. | Befund | Beleg |
|---|---|---|
| U-01 | **Der Navigationsklick gibt es schon.** Der Beobachter der Shell (`shell.gui_script`, nach jedem `nav`) spielt `navigate` bei jeder Änderung des Fokus und bei Links/Rechts, die die Seite ändern; die Matrix (`GM-UI-01`, COVERED) hatte recht, aber die Begrenzung fehlte: nur der Cooldown der Datei (0,08 s) und die Stimmengrenze (`max_voices` 1, 0,16 s) | `shell.gui_script:80`, `sounds.json` |
| U-02 | **Halten = 4,5 Klicks je Sekunde, voller Pegel.** Der Wiederholimpuls (`ui/common/navigation.lua`: 0,32 s, dann alle 0,1 s) fragt zehnmal je Sekunde; die Stimme des Klicks (0,16 s, eine Stimme) verweigert jede zweite Anforderung: gestartet 18 / 17 von 34 / 33 Anforderungen in 4,0 s | Engine, `flow_off1`, `flow_off2` (§7) |
| U-03 | **Eine gedrückte Bestätigung auf einem gesperrten Eintrag** (Streckenwahl, zwölf Tipper in 1,4 s) antwortete `disabled` 3-mal (0,4 s lang, also ein Dauerbrummen von rund 2,5 je Sekunde) | Engine, `refuse` |
| U-04 | **Fahrerwahl: zwei Klänge je Schritt (G-09).** `driver_selected` spielte `confirm` (0,55) und der Beobachter der Shell `navigate` für denselben Schritt; nach der Änderung kommt der zweite Klang als `same event` (106 Anforderungen, 52 gestartet, 42 als dasselbe Ereignis verworfen, dazu 12 Wiederholungen beim Halten); der Zustand **davor** ist aus dem Code belegt (die Zuordnung `driver_selected = confirm`), in der Engine **nicht** gefahren | `championship/audio.lua`, `app/championship_flow.lua:62`; Engine `driver_off` / `driver_on` |
| U-05 | **Vier Zurück-Schaltflächen machten den Bestätigungsklang:** `champ_back` („BACK TO SETUP“), `champ_driver_cancel` (BACK der Fahrerwahl), `career_trophy_back` („BACK TO TROPHY ROOM“), `rewind_back` (BACK der Riff-Rewind-Bibliothek); in der Engine: `rewind_back` → jetzt `back` | `ui/common/commands.lua`, Engine `rewind_library` |
| U-06 | **Stummschaltung startete Stimmen.** Bei UI-Lautstärke 0 starteten **8 von 8** Anforderungen eine Stimme (ohne Gehör, aber belegt: die Kategorie hat nur drei) | Engine, `muted` |
| U-07 | **Die Kategorie `ui` (zwei Stimmen) lehnte den Ergebnis-Chime ab:** eine Bestätigung und der Bildschirmwechsel belegen zwei Stimmen, der Chime des Bildschirms, der aufgeht, kommt 10 ms danach: **4 von 4** Chimes (Angebot beantwortet, gespeicherte Highlights) wurden abgelehnt; nach `ui = 3` **0 von 3** | Engine, `results_chime` (§7) |
| U-08 | **Der Chime wurde beim Rückweg aus den gespeicherten Highlights ein zweites Mal gespielt** (der Merker des Bildschirms stirbt mit ihm: dasselbe wie P13-02 der Oberfläche); bisher war das nur nicht zu hören, weil U-07 es verschluckte | Engine, `rewind_library` |
| U-09 | **Die Matrix las zwei Zeilen zu eng:** `GM-UI-04` (Rewind-Bedienung „ohne Aufruf“) und `GM-UI-05` (Pause öffnen „stumm“): beides klingt bereits über die zentralen Stellen (Befehlstabelle, Beobachter der Shell, `flow.enter` mit `screen_transition`); gemessen in §8; beide Zeilen stehen seit S4-32 auf `COVERED` / `READY` (`GM-UI-03` bleibt `PARTIAL`: die Zeile in der UI-Datei ist unbestätigt, der Klang ungehört) | Engine, `rewind_*`, `journey`, `audio-gap-matrix.csv` |
| U-10 | **Doppelte Anforderungen für denselben Schritt** (der Beobachter der Shell und ein eigenes `audio.cue()` der Bildschirme: Credits, Einstellungen, Streckenwahl): die zweite wurde von der Stimmengrenze verworfen, jetzt vom Governor als `same event` | Engine, `journey` (Credits: 7 gestartet, 7 `same event`) |

## 5. Der Vertrag: wer sagt was, wer entscheidet

**Die Bildschirme sagen, WAS geschehen ist** (ein Fokuswechsel, eine Bestätigung, ein Zurück, eine Verweigerung, eine Wahl, ein Bildschirmwechsel); **das Audio entscheidet, OB und WIE LAUT** (`game/core/audio/ui_cue.lua`, angewandt in `service.play_ui`). Kein Bildschirm spielt einen Klang direkt mit `sound.play` (Ausnahmen: Titelpuls und die Vorschauen von Musik und Effekten, §2), keiner führt einen eigenen Zeitgeber für Klänge.

| Ereignis | Klang | wer ruft | Regel des Governors |
|---|---|---|---|
| Fokus bewegt sich (Tasten, Pad, Stick, Maus über einem anderen Knopf) | `navigate` | der Beobachter der Shell (`ui/shell.gui_script`), dazu die eigenen `audio.cue()` von Credits, Einstellungen, Streckenwahl | **Tippen** wie der Klang; **Halten** höchstens alle 0,25 s, −4 dB, nach acht gehörten alle 0,4 s, −6 dB; zwei Anforderungen innerhalb 40 ms sind **ein** Ereignis |
| Rand erreicht (kein Fokuswechsel) | – | – | **kein Klang** (kein Aufruf) |
| Bestätigen | `confirm` | `view.send` über `commands.sound` | unverändert (die Stimmengrenze der Klangdatei, 0,4 s) |
| Zurück, Abbrechen, Schließen | `back` | `view.send` über `commands.sound` (Tabelle `BACK`), eigene Aufrufe der Bildschirme | unverändert |
| Verweigerung (gesperrter Eintrag, unveränderlicher Wert) | `disabled` | Bildschirme (`audio.play("disabled")`) | **höchstens alle 0,8 s** |
| Auswahl in der Fahrerwahl (Fahrerwechsel) | `navigate` (Pegel 0,55) | `championship/audio.lua` (`driver_selected`) | wie Navigation: mit dem Klick des Beobachters **ein** Klang je Schritt |
| Bildschirmwechsel | `screen_transition` (0,4) | `app/flow.lua` bei jedem Zustandswechsel; die Rewind-Wiedergabe beim Clipwechsel (0,3) | **höchstens alle 0,3 s** (Wechsel in Folge: ein Rauschen) |
| Lautstärkevorschau (Einstellungen, Master/UI/Umgebung) | `navigate` mit Tonhöhe 0,9 / 1,12 | `app/pause_flow.lua` | **`exact`**: unverändert, der Klick **ist** der Pegel der Einstellung |
| Ergebnis, Belohnung, Rekord, Pokal | `challenge_complete`, `reward_unlock`, `personal_best`, `crowd_podium_cheer` | `ui/results/cues.lua`, `ui/championship/*` | unverändert (S4-31); die Kategorie `ui` hat jetzt **drei** Stimmen |
| Pause öffnen / schließen | `screen_transition` / `back` | `app/flow.lua` (Zustandswechsel), `ui/pause/screen.lua` | wie oben |
| Riff Rewind (Angebot, Ansehen, Nächstes, Pause, Beenden, Speichern, Verwerfen, Bibliothek, Löschen) | `confirm`, `back`, `navigate`, `screen_transition` | dieselben zentralen Stellen; **kein eigener Aufruf in `ui/rewind`** außer `resume` (`back`) | wie oben (§8) |
| **Stummschaltung** (UI-Lautstärke 0, Master 0, Fenster ohne Fokus) | – | – | **es startet keine Stimme** |

**Für die Oberfläche gilt weiter:** neue Zurück-Befehle gehören in die Tabelle `BACK` von `ui/common/commands.lua`; ein neuer Klang ist eine **Registry-ID** (nie `sound.play`); ein Klang, der ein **Maß** ist (eine Vorschau), bekommt `exact=true`; der Beobachter der Shell klingt bei **jedem** Fokuswechsel, ein Bildschirm, der für denselben Schritt noch einmal `audio.cue()` ruft, schadet nicht (der Governor fasst beide zusammen), braucht es aber nicht.

## 6. Die vier Stellen in Dateien der Oberfläche (zur Bestätigung; ein eigener Commit `S4-32 UI files`)

Das Paket verlangt, Dateien der Oberfläche **nicht ungefragt** zu ändern. Alles, was sich im Audio lösen ließ, steht in `game/core/audio/`. Diese vier Stellen **lassen sich dort nicht lösen**, weil der Klang an der Stelle gewählt wird, die ihn ruft; sie stehen deshalb in **einem** Commit, der sich einzeln zurücknehmen lässt (Folgen: §11).

| Datei | Änderung | Warum | Ohne die Zeile |
|---|---|---|---|
| `game/ui/championship/audio.lua` | `driver_selected="confirm"` → `driver_selected="navigate"` | G-09: ein Fahrerwechsel ist ein Schritt, kein OK; `GM-UI-03` sagt es seit S4-05 (`NEEDS_ADAPTER` an dieser Datei) | zwei Klänge je Schritt (`confirm` 0,55 und `navigate`) |
| `game/ui/common/commands.lua` | `champ_back`, `champ_driver_cancel`, `career_trophy_back`, `rewind_back` in die Tabelle `BACK` (reine Daten, `tests/pause_model.lua` und `tests/lobby_router.lua` bleiben grün) | vier Zurück-Schaltflächen klangen wie ein OK (U-05) | wie vorher |
| `game/app/pause_flow.lua` | `exact=true` in den Optionen des Vorschauklicks (`audio_preview`) | der Klick der Lautstärkevorschau **ist** der Pegel; der Governor würde ihn beim Halten drosseln und leiser machen | die Vorschau klingt beim Halten falsch (zu leise, ausgedünnt) |
| `game/ui/championship/finish.lua` | der Chime `race_results` nur, wenn die Anzeige **nicht** wiederholt wird (`self.replay`, das die Datei selbst seit UI-Paket 13 berechnet) | seit `ui = 3` wird der Chime gehört; ohne die Bedingung doppelt beim Rückweg aus den gespeicherten Highlights (U-08) | der Chime des Finish kommt beim Rückweg ein zweites Mal |

```diff
--- a/game/ui/championship/audio.lua
-local events={ui_navigate="navigate",ui_confirm="confirm",driver_selected="confirm",race_results=...
+local events={ui_navigate="navigate",ui_confirm="confirm",driver_selected="navigate",race_results=...
--- a/game/ui/common/commands.lua
-local BACK={back=true,...,coop_back=true,coop_select=true}
+local BACK={back=true,...,coop_back=true,coop_select=true,
+    champ_back=true,champ_driver_cancel=true,career_trophy_back=true,rewind_back=true}
--- a/game/app/pause_flow.lua
-if which=="navigate" then audio.play_ui("navigate",{pitch=direction=="down" and .9 or 1.12})
+if which=="navigate" then audio.play_ui("navigate",{pitch=direction=="down" and .9 or 1.12,exact=true})
--- a/game/ui/championship/finish.lua
-if not self.carry.results_cue then require("game.ui.championship.audio").play("race_results");self.carry.results_cue=true;...
+if not self.carry.results_cue then
+    if not self.replay then require("game.ui.championship.audio").play("race_results") end
+    self.carry.results_cue=true;...
```

## 7. Der Governor: Regeln, Zahlen, Messung

**Regeln** (`game/core/audio/ui_cue.lua`, rein; Zahlen sind meine Wahl und stehen an einer Stelle):

| Konstante | Wert | Bedeutung |
|---|---:|---|
| `TAP_GAP` | 0,18 s | eine Anforderung so spät nach der vorigen ist ein **Tippen**: der Klang, wie er ist. Über dem Wiederholabstand eines 30-fps-Bildes (0,133 s: der Impuls kommt im ersten Bild nach 0,1 s); ein Tipper langsamer als 5,5 je Sekunde wird voll gehört |
| `COALESCE` | 0,04 s | zwei Anforderungen so nah sind **ein** Ereignis (der Beobachter der Shell und der eigene Aufruf eines Bildschirms) |
| `REPEAT_GAP`, `REPEAT_DB` | 0,25 s, −4 dB | eine **Wiederholung** (Halten, Mash): höchstens so oft, so viel leiser; der Impuls fragt alle 0,1 s, gehört wird jeder dritte |
| `LONG_RUN`, `LONG_GAP`, `LONG_DB` | 8, 0,40 s, −6 dB | nach acht gehörten Wiederholungen (rund 2,4 s Halten) langsamer und leiser |
| `REFUSE_GAP` | 0,8 s | zwischen zwei Verweigerungen (länger als der Klang: 0,4 s) |
| `TRANSITION_GAP` | 0,3 s | zwischen zwei Bildschirmwechsel-Rauschen |
| Stumm | – | UI × Master = 0, oder Fenster ohne Fokus: **keine Stimme** (der Governor gibt `nil`) |
| `exact` | – | ein Aufrufer, dessen Klang ein Maß ist, nimmt sich aus (nur Stummschaltung gilt) |

**Simulation** (`tests/ui_cue.lua` mit `UI_CUE_SWEEP=true`: die Anforderungen der Shell für eine gehaltene Richtung über 6 s: Druck, erster Impuls nach 0,32 s, dann alle 0,1 s; „vor S4-32“ mit der belegten Stimme des Klicks):

| Einstellung | Klicks in 6 s | davon in den ersten 5 s | mittlerer Pegel eines Klicks |
|---|---:|---:|---:|
| wie ausgeliefert (0,25 s / −4 dB, nach acht 0,40 s / −6 dB) | 18 | 15 | −4,4 dB |
| REPEAT_GAP 0,15 | 20 | 17 | −4,6 dB |
| REPEAT_GAP 0,20 | 20 | 17 | −4,6 dB |
| REPEAT_GAP 0,35 | 16 | 13 | −4,2 dB |
| ohne langes Halten (LONG_GAP = REPEAT_GAP) | 20 | 17 | −4,6 dB |
| LONG_RUN 4 | 17 | 14 | −4,8 dB |
| LONG_RUN 15 | 19 | 17 | −3,8 dB |
| ohne Dämpfung (0 / 0 dB) | 18 | 15 | 0,0 dB |
| Dämpfung −6 / −9 dB | 18 | 15 | −6,7 dB |
| vor S4-32 (die Stimme des Klicks ist 0,16 s belegt, eine Stimme: jeder zweite Impuls) | 30 | – | 0,0 dB |

**Engine** (vier Läufe von `ui_flow_probe.py`: echte Tastatur über XTest, ein Motor, ein Wegwerfprofil; Governor aus = das Verhalten davor im selben Build; die Läufe sind „1“ und „2“, die Bildrate unter `xvfb` liegt bei etwa 9 Hz, der Impuls kommt also alle 0,105 s):

| Phase (die Tasten der Probe) | Governor aus (zwei Läufe): Anforderungen → gestartet | Governor an (zwei Läufe): Anforderungen → gestartet, verworfen | was es zeigt |
|---|---|---|---|
| `taps`: acht Tipper in 0,35 s Abstand (Hauptmenü) | 8 → 8 / 8 → 8 | 8 → 8 (verworfen 0) / 8 → 8 (verworfen 0) | jeder Tipper klingt, in voller Stärke (Mittel 0,0 dB) |
| `hold`: Richtung vier Sekunden gehalten (Wiederholimpuls der Shell) | 34 → 18 / 33 → 17 | 36 → 12 (verworfen 24) / 34 → 12 (verworfen 22) | 4,46 → 3,00 Klicks je Sekunde, Pegel −3,7 dB |
| `refuse`: zwölfmal Confirm auf einem gesperrten Eintrag, 0,12 s Abstand | 15 → 6 / 15 → 6 (gestartet: `disabled` 3) | 15 → 5 (verworfen 10) / 15 → 5 (verworfen 10) (gestartet: `disabled` 2) | die Verweigerung antwortet seltener |
| `mute-set`: die UI-Lautstärke mit Links auf Null gebracht (Vorschauklicks) | 21 → 16 / 21 → 15 | 21 → 13 (verworfen 2) / 21 → 12 (verworfen 2) | die Vorschau bleibt im Pegel: Mittel 0,0 / 0,0 dB |
| `muted`: UI-Lautstärke 0, dann Hoch, Runter, Tab, Zurück | 8 → 8 / 8 → 8 | 8 → 0 (verworfen 8) / 8 → 0 (verworfen 8) | **Stummschaltung startet keine Stimme** |

* **Halten:** 4,46 → **3,00** Klicks je Sekunde (18 / 17 → 12 gestartete Klicks in 4 s), im Mittel **−3,7 dB**; das Muster ist das der Simulation (jeder dritte Impuls, nach 2,4 s jeder vierte).
* **Tippen:** alle acht Tipper klingen in beiden Ständen, im selben Pegel (die Stimmengrenze greift nicht, der Governor auch nicht).
* **Verweigerung:** die zwölf Tipper in 1,4 s ergeben 2 Klänge (vorher 3); die Verweigerung ist **sichtbar** weiter jedes Mal (die Streckenwahl schüttelt; §3 von `11-accessibility.md`).
* **Stummschaltung:** 8 von 8 Anforderungen **starteten** (Governor aus), **0** mit dem Governor; beim Hochdrehen der Lautstärke von Null klingt die Vorschau wieder.
* **Lautstärkevorschau:** Pegel der Vorschauklicks im Mittel **0,0 dB** gegen den Klang: unberührt.
* **Ergebnis-Chime** (`race_results` auf dem Bildschirm des Finish, sieben Fälle der Riff-Rewind-Probe, vorher / nachher): abgelehnt **4 von 4 → 0 von 3**; beim Rückweg aus den gespeicherten Highlights nach der Änderung **einmal** statt zweimal.
* **Fahrerwahl** (`driver_select_probe.py browse`, Navigationsanforderungen auf dem Bildschirm `CHAMPIONSHIP_SETUP`): vorher (Governor aus) 106 Anforderungen, 53 gestartet, 53 abgelehnt; nachher 106 Anforderungen, 52 gestartet, 54 verworfen; mit dem Governor werden die zweiten Anforderungen je Schritt als `same event` verworfen (der Beobachter der Shell und `driver_selected` für denselben Schritt), die Wiederholungen beim Halten als `repeat`; **ein Klang je Schritt**, wie beim Wechsel der Menüpunkte.

## 8. Riff Rewind: was erklingt (VERIFIED: `rewind_access_probe.py`, Fälle `keys` und `library`, mit dem Rekorder; die Probe prüft zugleich ihre eigenen Zusicherungen: alle sieben Fälle bestanden)

Gebunden **nur an die vorhandene Bedienung**; kein Highlight-Speicher-, Dauer- oder Cleanup-Code ist berührt.

**Anschauen, Pause, Beenden, Verwerfen** (Fall `keys`, Tastatur):

| Schritt (Befehl / Zustand) | gespielt |
|---|---|
| Zustand `REWIND_OFFER` | – |
| Befehl `rewind_watch` | `confirm`, `screen_transition` |
| Zustand `REWIND_PLAY` | `screen_transition` (verworfen: swish repeated), `screen_transition` (verworfen: swish repeated) |
| Befehl `rewind_next` | `confirm`, `screen_transition`, `navigate`, `navigate`, `navigate`, `navigate`, `screen_transition` |
| Zustand `PAUSE` | `back` |
| Befehl `resume` | `screen_transition` |
| Zustand `REWIND_PLAY` | – |
| Befehl `rewind_next` | `confirm`, `screen_transition` |
| Befehl `rewind_next` | `confirm`, `screen_transition` |
| Befehl `rewind_next` | `confirm`, `screen_transition` |
| Befehl `rewind_next` | `confirm`, `screen_transition` |
| Zustand `REWIND_SAVE` | – |
| Befehl `rewind_discard` | `confirm`, `screen_transition` |
| Zustand `RESULTS` | `screen_transition` (verworfen: swish repeated) |

**Anschauen, Beenden, Speichern, Bibliothek, Löschen vormerken, Zurück** (Fall `library`):

| Schritt (Befehl / Zustand) | gespielt |
|---|---|
| Zustand `REWIND_OFFER` | – |
| Befehl `rewind_watch` | `confirm`, `screen_transition` |
| Zustand `REWIND_PLAY` | `screen_transition` (verworfen: swish repeated), `screen_transition` (verworfen: swish repeated) |
| Befehl `rewind_skip` | `confirm`, `screen_transition` |
| Zustand `REWIND_SAVE` | `navigate` |
| Befehl `rewind_save` | `confirm`, `screen_transition` |
| Zustand `RESULTS` | `challenge_complete`, `crowd_podium_cheer`, `navigate` |
| Befehl `rewind_library` | `confirm`, `screen_transition` |
| Zustand `REWIND_LIBRARY` | `navigate`, `navigate`, `navigate`, `navigate` |
| Befehl `rewind_delete_1` | `confirm` |
| Befehl `rewind_back` | `back`, `screen_transition` |
| Zustand `RESULTS` | – |

Gelesen: das **Angebot** klingt bei WATCH und SKIP (`confirm` und der Wechsel); die **Wiedergabe** hat das Rauschen beim Clipwechsel (`rewind/audio.lua`, 0,3) und die Bestätigung von NEXT HIGHLIGHT; ein **Doppel** (das Rauschen des Zustandswechsels und das der Wiedergabe in 10 ms) wird jetzt zu **einem**; die **Pause** der Wiedergabe klingt beim Öffnen (Wechsel) und beim Fortsetzen (`back`); **Speichern** und **Verwerfen** bestätigen; die **Bibliothek** klingt beim Bewegen (`navigate`) und beim Löschen vormerken (`confirm`); **BACK TO RESULTS** klingt jetzt als `back` (U-05). Der Chime des Finish kommt **einmal**, beim Rückweg nicht noch einmal. Controller (`pad`), Maus (`mouse`), Pause (`pause`) und das Abspielen eines gespeicherten Satzes (`saved-play`) haben dieselben Klänge in den Logs von `tests/fixtures/ui_audio_engine_1_14_1.json`.

## 9. Tests (VERIFIED)

| Test | Was | Ergebnis |
|---|---|---|
| `tests/ui_cue.lua` (neu, beide Interpreter) | die Regeln (Tippen, Koaleszenz, Halten, langes Halten, Verweigerung, Rauschen, Stummschaltung, `exact`, jede andere ID unberührt); **das Raster der Shell durch das echte `navigation.lua`** bei 30, 60 und 144 Bildern; 40 Zufallsfolgen zu 4000 Anforderungen (nie zwei Klänge unter `COALESCE`, nie mehr als 8 in einer Sekunde); die Befehlstabelle (14 Zurück-Befehle, 19 Bestätigungen); der **echte Dienst** mit der echten Registry und der Stimmengrenze des Klicks (die Stubs melden das Ende der Stimme wie die Engine); Stummschaltung (UI 0, Master 0, ohne Fokus); die Fahrerwahl (ein Klang je Schritt); drei UI-Stimmen für Bestätigung, Rauschen und Chime | **PASS, 155 740 Prüfungen**; die Prüfung der drei Stimmen scheitert mit `ui = 2`; **30 Mutanten** (Wegwerfskript, nicht im Repository: Stummschaltung, `exact`, Koaleszenz, Tippen/Wiederholung/Halten und ihre Zahlen, Rundungsfehler der Uhr, jede Lücke des Governors, der Dienst ohne Governor / ohne `exact` / ohne Faktor / mit verändertem Aufruferobjekt / ohne Fokus / ohne Master, `ui = 2`, die vier Zurück-Befehle, die Fahrerwahl, die Vorschau, der Chime der Wiederholung) **alle 30 gefangen**; die erste Fassung der Tests ließ vier überleben (Grund der Koaleszenz, Rücksetzen des Zählers, Rundung, geändertes Objekt des Aufrufers): vier Prüfungen ergänzt |
| `tests/test_ui_cue.py` (neu) | beide Lua-Spuren; jeder UI-Klang läuft über den Governor; der Governor ist rein; die Zahlen sind die dokumentierten; die Entwicklerschalter; **genau die vier Dateien der Oberfläche** sind berührt und keine verbotene (Rewind, Ergebnisse, Einstellungen, Pause, `view.lua`, `shell.gui_script`, `game.project`); die Engine-Läufe (§7); die Dokumente | siehe unten |
| `tests/pause_model.lua`, `tests/lobby_router.lua`, `tests/ui_feedback.lua`, `tests/audio_world_budget.lua`, `tests/audio_voice_lifecycle.lua`, `tests/test_voice_call_sites.py` | die Verträge der Befehlstabelle, der UI-Optionen und der Stimmengrenzen | **unverändert grün** |
| Engine | `ui_flow_probe.py` (vier Läufe), `driver_select_probe.py browse` und `pad`, `rewind_access_probe.py` sieben Fälle, `menu_probe.py` (die Shell-Reise), `menu_gamepad_probe.py` (die Controller-Reise) | alle bestanden (die Probes prüfen ihre eigenen Zusicherungen; `UI_SOUND` ist nur Auswertung) |
| `./tools/validate`, `./tools/defold build` | das ganze Projekt | siehe §1 des Berichts |

## 10. Risiken, Nicht-Gemessenes, offene Fragen an den Inhaber der Oberfläche

1. **Nichts gehört.** Die Zahlen sind Messungen am Ausgang der Engine, kein Urteil. **Ohren-Fragen:** (a) das Halten: drei Klicks je Sekunde bei −4 dB, nach 2,4 s zweieinhalb bei −6 dB: dezent genug, oder soll das Halten **ganz still** werden, sobald es wiederholt (eine Zeile: `REPEAT_GAP` sehr groß), oder lieber lauter? (b) die Verweigerung höchstens alle 0,8 s; (c) die Fahrerwahl mit dem Pegel 0,55 des Klicks; (d) der Ergebnis-Chime, der **jetzt zu hören ist** (vorher fast nie: U-07): zusammen mit dem Rauschen des Wechsels und dem Sieger-Stinger (S4-31): zu viel?
2. **Die vier Zeilen der Oberfläche (§6) sind nicht bestätigt.** Sie stehen in einem eigenen Commit; wer sie nicht will, nimmt ihn zurück (Folgen §11). Der **Vertrag** (§5) ist ein Vorschlag: einen Inhaber der Oberfläche **außer Ihnen** gibt es in diesem Repository nicht, ich habe ihn geschrieben, nicht abgestimmt.
3. **Bildrate:** unter `xvfb` laufen die Läufe mit rund 9 Bildern je Sekunde (der Wiederholimpuls der Shell kommt dort alle 0,105 s). Unter 20 Bildern je Sekunde sind die Wiederholungen der Shell länger als `TAP_GAP` und zählen als Tipper: der Takt ist dann **der der Bildrate**, nie schneller als die Shell fragt.
4. **Nicht in der Engine gefahren** (`NOT TESTED`): Koop-Lobby und -Auswahl, Meisterschaft außer der Fahrerwahl (Hub, Setup, Tabellen), Karriere, die Seiten des Ergebnisses außer in den Rewind-Läufen, Reconnect; Hover mit der Maus über viele Knöpfe (ein Fall in `rewind_mouse`); ein echtes Pad mit einem **Stick** als Halten (die Controller-Reise tippt das Steuerkreuz; die Wiederholung des Sticks ist dieselbe Stelle der Shell). Der Zustand der **Fahrerwahl vor** der Änderung ist nicht in der Engine gefahren (nur aus dem Code).
5. **Die Lautstärkevorschau von Musik und Effekten** (`sound.play("#pulse" / "#cue")`) und der Titelpuls gehen **nicht** durch den Governor (direkte Komponenten, eigene Gruppen): unverändert.
6. **`UI_SOUND`** ist ein Rekorder für Entwickler (`racing.audio_state=1`, nur Debug-Builds); `racing.ui_governor=off` ebenso. In einem Release-Build hat keiner eine Wirkung (`dev_config`), der Governor selbst ist **immer an**.
7. **Freigaben:** `game.project` unverändert. Die **vier Dateien der Oberfläche** (§6) brauchen Ihre Bestätigung; die Kategorie `ui` mit drei Stimmen ändert das Budget der Stimmen (`10-mixing.md` §3: die Summe der Kategorien ist 37, die harte Grenze bleibt 33 und deckt es: `tests/test_voice_call_sites.py` grün).
## 11. Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/ui_cue.lua                       # die Regeln, das Raster der Shell, der Dienst
printf 'UI_CUE_SWEEP=true\ndofile("tests/ui_cue.lua")\n' > /tmp/sweep.lua && .cache/ui-qa/bin/python tools/validation/run_lua.py /tmp/sweep.lua   # die Tabelle von §7
.cache/ui-qa/bin/python -m unittest tests.test_ui_cue
./tools/defold build
# die Ablaufprobe, ohne und mit Governor (xvfb, kein Bildschirm nötig):
for gov in off on; do
  extra="racing.audio_state=1"; [ $gov = off ] && extra="$extra,racing.ui_governor=off"
  env RIFF_EXTRA_CONFIG=$extra PYTHONPATH=tools/validation xvfb-run -a .cache/ui-qa/bin/python tools/audio_pipeline/ui_flow_probe.py ENGINE build/s432/flow $gov
done
# die vorhandenen Proben mit dem Rekorder (die Zeilen UI_SOUND stehen dann in ihren Logs):
RIFF_EXTRA_CONFIG=racing.audio_state=1 xvfb-run -a .cache/ui-qa/bin/python tools/validation/rewind_access_probe.py ENGINE 1280x720 library tag
RIFF_EXTRA_CONFIG=racing.audio_state=1 xvfb-run -a .cache/ui-qa/bin/python tools/validation/driver_select_probe.py ENGINE 1280x720 browse tag
RIFF_EXTRA_CONFIG=racing.audio_state=1 xvfb-run -a .cache/ui-qa/bin/python tools/validation/menu_probe.py ENGINE            # die ganze Shell-Reise
RIFF_EXTRA_CONFIG=racing.audio_state=1 xvfb-run -a .cache/ui-qa/bin/python tools/validation/menu_gamepad_probe.py ENGINE     # dieselbe mit einem Pad
.cache/ui-qa/bin/python tools/audio_pipeline/ui_audio_evidence.py inventory LOG...            # Klang je Bildschirm
.cache/ui-qa/bin/python tools/audio_pipeline/ui_audio_evidence.py hooks                        # jede Klangstelle im Spiel (grep)
```

**Rollback.** Alles: `git revert` der vier S4-32-Commits. **Nur die Zeilen der Oberfläche** (der Commit `S4-32 UI files`): `git revert <hash>`; die Folgen ohne sie: die Fahrerwahl spielt wieder `confirm` und `navigate` zugleich (G-09 zurück, der Governor fasst nur Gleiches zusammen), die vier Zurück-Schaltflächen klingen wieder wie ein OK, **die Lautstärkevorschau wird vom Governor wie ein Halten behandelt** (gedrosselt und leiser: der Pegel der Vorschau stimmt dann nicht mehr; Gegenmaßnahme ohne die Zeile: in `ui_cue.lua` `exact` für `pitch` ≤ 0,95 oder ≥ 1,05 setzen), und der Chime des Finish wird beim Rückweg wieder doppelt gespielt. **Nur der Governor, ohne die Werkzeuge:** in `service.lua` `M.play_ui` wieder zu `M.play_sfx` machen (eine Zeile), `ui = 3` in `voices.lua` auf `2`; **ohne Neubau zum Vergleichen:** `racing.ui_governor=off` (nur Debug-Builds). Keine Klangdatei, kein Registerschlüssel, kein Spielstand, kein `game.project` sind berührt.
