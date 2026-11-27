# Sprint 4 (Audio) — S4-35: Übergabe der Audio-Einstellungen an Sprint 2 (`sprint2-audio-settings-handoff.md`)

Stand: 2026-11-27, Branch `feat/sprint4-audio-forge`, Basis `HEAD` `65c757f8` (S4-34). Dieses Dokument ist der **Vertrag** zwischen dem Ton (Sprint 4) und der Oberfläche (Sprint 2): welche Einstellungen es gibt, wie sie heißen, was sie tun, wo sie gespeichert werden, wie sie wirken, wie man sie prüft, und die **drei Zeilen**, die die Optionen im Menü zeigen. **Der Inhaber hat die Übernahme am 2026-11-27 freigegeben** (A-04, Ausnahme S4-E7 in `00-scope-and-safety.md`): die Zeilen stehen jetzt in `game/core/preferences/schema.lua`; dazu zwei kleine Anpassungen an Sprint-2-Werkzeug (§9). Sonst ist keine Datei von Sprint 2 oder der Oberfläche geändert (`game/ui/**`, `game/app/**` bis auf das Entwickler-Fixture `settings_probe.lua`). Eine Probe (`tests/audio_access_persistence.lua`) und eine Engine-Probe (`tools/audio_pipeline/access_ui_probe.py`) zeigen, dass sie mit dem **echten** Speichern, Laden, Zurücksetzen und der **echten** Einstellungs-Maske zusammenspielen.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt (Test oder Lauf genannt); `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln.

## 1. Kurzfassung

1. **Bestand** (§2): fünf Regler (MASTER, MUSIC, SFX, AMBIENCE, UI) und drei Schalter (MENU MUSIC, DYNAMIC MUSIC, MUTE WHEN UNFOCUSED) gibt es, sie werden gespeichert, beim Start geladen, wirken sofort und lassen sich zurücksetzen. **Daran ändert dieses Paket nichts.**
2. **Neu, nur Ton-Seite** (`game/core/audio/access.lua`, Muster des Sprint-3-Adapters `comfort.lua`): drei Optionen, die der Ton **liest**, sobald das Schema sie kennt (es kennt sie jetzt), und die ohne sie **nichts tun** (jeder Faktor ist 1, der Klang ist wie vor S4-35): `audio.reduced_dynamics` (OFF / MODERATE / STRONG), `audio.stereo_width` (FULL / NARROW / CENTRE), `audio.engine_level` (100 % bis 20 %). Dazu eine stabile Schnittstelle für einen Pegel je Bus (`service.set_bus_trim`).
3. **Was im Schema steht** (§4, freigegeben und übernommen): **drei Zeilen** in `schema.lua`. Sie sind Selektoren (keine Regler), deshalb braucht **keine** weitere Datei eine Änderung: die Maske zeigt jede Definition der Kategorie `audio` selbst, `schema.sanitize` speichert Selektoren in `preferences.audio`, `schema.reset` setzt sie zurück, `tests/settings_persistence.lua` und `tests/settings_model.lua` prüfen sie ohne Anpassung.
4. **Gemessen** (§7): jede Option wirkt in der echten Engine auf Zehntel dB genau und wird **überblendet** (Halbwertszeit 0,20 s, kein Sprung); die zwei Selektor-Tests von Sprint 2 laufen mit den drei Zeilen grün.
5. **Grenzen, ehrlich** (§6): *keine* Verkleinerung des Dynamikumfangs der Musikdateien (kein Kompressor in Defold 1.14.1), *kein* Mono-Mix des Soundtracks (stereo Dateien, keine Engine-Funktion für Mid/Side oder Faltung); das Stereo der **Effekte** lässt sich vollständig auf die Mitte legen.

## 2. Der Bestand (VERIFIED, Code, `tests/settings_persistence.lua`)

| Einstellung | Schlüssel | Typ, Bereich | Standard | gespeichert in | wirkt | Zurücksetzen |
|---|---|---|---|---|---|---|
| MASTER | `audio.master` | Regler 0 bis 1, Schritt 0,05 | 1 | **Wurzel** des Profils (`profile.master`) | sofort (`preferences.apply` → `service.set_category_volume`, auch beim Start) | RESET AUDIO / RESET ALL (`schema.reset`) |
| MUSIC | `audio.music` | dito | 1 | Wurzel (`profile.music`) | sofort | dito |
| SFX | `audio.sfx` | dito | 1 | Wurzel (`profile.sfx`) | sofort | dito |
| AMBIENCE | `audio.ambience` | dito | 1 | Wurzel (`profile.ambience`) | sofort | dito |
| UI | `audio.ui` | dito | 1 | Wurzel (`profile.ui`) | sofort | dito |
| MENU MUSIC | `audio.menu_music` | Schalter | an | `preferences.audio.menu_music` | sofort | dito |
| DYNAMIC MUSIC | `audio.dynamic_music` | Schalter | an | `preferences.audio.dynamic_music` | sofort (`music.lua` liest je Bild) | dito |
| MUTE WHEN UNFOCUSED | `audio.mute_unfocused` | Schalter (nur Desktop) | aus | `preferences.audio.mute_unfocused` | sofort (Fokus-Ereignis) | dito |

* **Wo gespeichert wird:** die fünf Regler stehen als Zahlen an der **Wurzel** des Profils (`profile.sanitize` nennt sie einzeln: `master`, `music`, `sfx`, `ambience`, `ui`); alles andere liegt in `profile.preferences.<kategorie>.<schlüssel>`, und `schema.sanitize` füllt diese Tabelle **aus den Definitionen** (jede Definition, die kein `audio`-Regler ist). **Darum ist ein neuer *Regler* der Kategorie `audio` eine Änderung an `profile.lua`, ein neuer *Selektor oder Schalter* keine.**
* **Vorgaben** QUIET / BALANCED / LOUD (`ui/settings/model.lua` `M.presets.audio`) setzen nur die fünf Regler; die neuen Optionen verändern sie nicht und werden von ihnen nicht verändert („CUSTOM“ bleibt CUSTOM nur durch Regler).
* **Live-Anpassung heute:** der Einstellungsschirm schreibt `schema.set(state.settings, id, value)` in **dasselbe** Profil, das `preferences.runtime.use` hält; für die Regler folgt `audio_preview` (ein Klang in der Gruppe). **Der Ton liest die neuen Optionen aus genau diesem Profil**: eine Änderung gilt ab dem nächsten Bild.

## 3. Der Parametervertrag der drei neuen Optionen

| Option | Schlüssel | Typ | Werte | Standard | Wirkung (nur Ton) |
|---|---|---|---|---|---|
| **REDUCED DYNAMICS** | `audio.reduced_dynamics` | Selektor | `OFF`, `MODERATE`, `STRONG` | `OFF` | (1) ein Einmalklang, dessen **statische Spitze** (Dateispitze + Registry-Gain, `peak` in `sounds.lua`) über **−18 dBFS** liegt, wird um den Überschuss mal Anteil (0,5 / 1) gesenkt: STRONG legt die Spitze auf −18 dBFS, MODERATE halbiert den Überschuss in dB; **nie** berührt: Rennsignale (Zählung, Los, Runde, Ziel), Klänge der Menüs, Schleifen, die Motoren, die Musik; (2) die Ducks der Musik, der Duell-Mix und der Energieschub sind `1 − 0,5 × Anteil` (Energie `1 − Anteil`) so tief; der Pit-Duck behält seine Tiefe |
| **STEREO WIDTH** | `audio.stereo_width` | Selektor | `FULL`, `NARROW`, `CENTRE` | `FULL` | der Schwenk **jedes** Effekts mal 1 / 0,5 / 0 (alle Klänge der Registry sind Mono-Dateien); der Soundtrack bleibt stereo |
| **ENGINE LEVEL** | `audio.engine_level` | Selektor | `100%`, `80%`, `60%`, `40%`, `20%` | `100%` | der Bus `engines` (die zwei Schichten des Spielers und die Rivalen) mal der Zahl; SFX skaliert die Motoren weiter mit |

* **Überblendung:** jede Änderung läuft mit der Zeitkonstante **0,25 s** (Halbwertszeit 0,17 s, 90 % nach 0,58 s) auf ihr Ziel: ein Umschalten ist eine kurze Rampe, kein Sprung. Lebende Stimmen bekommen Faktor und Schwenk während der Rampe laufend neu (Zustand der Rampe `access.state`, Zähler `access.version`); steht alles still, kostet es nichts (kein Aufruf je Bild).
* **Vorrang:** `access.set{...}` (Test, Entwickler, eine andere Oberfläche) vor dem Entwicklerschalter (`racing.audio_reduced_dynamics=off|moderate|strong`, `racing.audio_stereo_width=full|narrow|centre`, `racing.audio_engine_level=<Prozent>`, nur Debug-Builds) vor der Einstellung vor dem Standard. Ein unbekanntes Wort, ein falscher Typ, NaN und ein Wert außerhalb 0 bis 1 sind der Standard bzw. begrenzt, **nie ein Fehler**.
* **Environment** wird **nicht** angeboten: Publikum und Umgebung teilen die Gruppe `ambience`, der Regler AMBIENCE **ist** der Umgebungsregler (`audio-bus-map.md`). Ein eigener Regler wäre dasselbe zweimal.
* **Die stabile Schnittstelle des Tons** (nichts davon ändert sich ohne Ankündigung): `service.set_category_volume(gruppe, wert)` (`master`, `music`, `sfx`, `ambience`, `ui`; 0 bis 1; NaN wird ignoriert), `service.apply_group`, `service.focus_gain`, `service.volumes` (lesen), **neu** `service.set_bus_trim(bus, wert)` (jeder Bus von `tools/audio_pipeline/buses.py` außer `master`/`music`; 0 bis 1, `nil` nimmt ihn weg; überblendet), `access.set(optionen)`, `access.clear()`, `access.read()`, `access.state` (lesen).

## 4. Die drei Zeilen im Schema (`game/core/preferences/schema.lua`, nach `mute_unfocused`; übernommen 2026-11-27)

Drei Zeilen, **vom Inhaber freigegeben und übernommen**. `tests/audio_access_persistence.lua` liest den Block unten, prüft, dass das echte Schema ihn Zeichen für Zeichen enthält, und lässt darauf Sprint 2s eigene Tests laufen (fehlte der Block, hängt der Test ihn an eine Kopie).

```lua
-- BEGIN S4-35 schema
add("audio","reduced_dynamics","selector","REDUCED DYNAMICS","Fewer sudden loud accents","Turns down the loudest one-shot accents (impacts, pit tools, crowd cheers) and makes the music dip less. Race cues, menu sounds and engines are never turned down.","OFF",{values={"OFF","MODERATE","STRONG"}})
add("audio","stereo_width","selector","STEREO WIDTH","Effects nearer the centre","NARROW halves the left-right placement of effects; CENTRE puts every effect in the middle of both ears (one ear or one speaker). The soundtrack keeps its stereo mix.","FULL",{values={"FULL","NARROW","CENTRE"}})
add("audio","engine_level","selector","ENGINE LEVEL","Kart engines only","Lowers only the engine sound of your kart and the rivals. SFX still scales everything, engines included. Race cues, collisions and the music keep their own level.","100%",{values={"100%","80%","60%","40%","20%"}})
-- END S4-35 schema
```

**Was daraus von selbst folgt** (und was Sprint 2 nicht schreiben muss): die drei Zeilen erscheinen in der Seite AUDIO unter MUTE WHEN UNFOCUSED (`ui/settings/model.lua` `rows` listet jede Definition der Kategorie), werden mit `←/→` durchgeschaltet (`model.adjust`), als Wort angezeigt (`model.value`: `tostring`), mit „APPLIES NOW“ beschriftet (`model.effect`), in `preferences.audio` gespeichert und beim Start geladen (`schema.sanitize`), mit RESET AUDIO auf den Standard gesetzt (`schema.reset`), und ein beschädigter Wert ist der Standard (`schema.clean`). Die Seite hat dann elf Zeilen; das Fenster der Maske zeigt sieben und rollt (`M.VISIBLE`, `M.window`).

**Optional, nicht nötig:** (a) ein Hinweis „APPLIES OVER A QUARTER SECOND“ in `model.effect`; (b) wer ENGINE LEVEL lieber als Regler (0 bis 100 % in 5-%-Schritten) hätte, braucht dazu **zwei** weitere Änderungen (die Zeile als `slider` und den Namen in `profile.sanitize` neben `ui`): die Probe deckt nur die Selektor-Fassung ab.

**Rücknahme:** die drei Zeilen löschen. Gespeicherte Werte in `preferences.audio` bleiben im Profil liegen und werden von `schema.sanitize` beim nächsten Speichern verworfen (es schreibt nur Definitionen); der Ton liest nichts mehr und ist wie vorher.

## 5. Speichern, Laden, Standard, Neustart, Live (VERIFIED)

| Eigenschaft | Beleg |
|---|---|
| **Standardwerte:** erster Start = die Standards der Definitionen (`OFF`, `FULL`, `100%`); jeder Standard ist ein erlaubter Wert und übersteht seine eigene Prüfung | `tests/settings_persistence.lua` §1, §2 (Sprint 2s Test, **mit den drei Zeilen** gelaufen) |
| **Beschädigte Werte** (Zahlen, `NaN`, `inf`, Wörter, Tabellen, `nil`): immer ein erlaubter Wert | dito §3 |
| **Neustart:** eine gespeicherte Wahl kommt zurück (`sys.save` / `sys.load` als Speicher im Test, Kopie in beide Richtungen) | dito, und `tests/audio_access_persistence.lua` §3 für die drei Optionen |
| **Alte Spielstände** (ohne die Schlüssel) laden mit den Standards | dito §4 und `audio_access_persistence.lua` §3 |
| **Zurücksetzen** der Kategorie `audio` setzt die drei Optionen und die acht bisherigen | `audio_access_persistence.lua` §4 (`schema.reset(profile, "audio")`) |
| **Live:** `schema.set` im Profil, das `preferences.runtime.use` hält ⇒ `access.read()` im nächsten Bild; ohne Neustart, ohne `apply` | `audio_access_persistence.lua` §5; Engine: §7 |
| **Ohne die Zeilen** (das Schema von heute) | `access.lua` fragt den Schlüssel nur, wenn `schema.by_id` ihn kennt: Standard, kein Fehler | `tests/audio_access.lua` §2 |
| **Die Maske** zeigt, schaltet durch und beschriftet die drei Zeilen; die Texte passen in ihre Felder | `settings_model.lua`, `ui_text_fit.lua` mit dem Schema samt den drei Zeilen |
| **Der Einstellungsschirm in der echten Engine** (ändern, speichern, **Neustart der Engine**, Wert da) | **VERIFIED:** `tools/audio_pipeline/access_ui_probe.py` (echte Tasten im echten Menü: die drei Zeilen durchschalten, `SHELL_PREFERENCES` trägt jedes neue Wort, zurück ins Hauptmenü, Engine beenden und neu starten: die drei Wörter kommen aus der Datei, Profil unverändert); `settings-save-smoke` (die Fälle hostile / old / partial; `partial` schreibt die drei Optionen in den Spielstand, `hostile` beschädigte Werte, die der Standard werden): **PASS**; `settings-smoke` und `settings-gamepad-smoke`: **PASS** mit elf Zeilen (Seite „2-8 / 11“) |

## 6. Machbarkeit (was der Ton kann und was nicht)

| Wunsch | Stand | Grund |
|---|---|---|
| **Reduzierte Dynamik: weniger plötzlich laute Akzente** | **machbar, gebaut** | der Ton kennt die statische Spitze jedes Einmalklangs; ein Faktor je Stimme (`set_gain` je `play_id`) reicht. Wirkt auf die lautesten Akzente (Aufprall an Wänden, Pit-Werkzeug, Jubel: bis 10,6 dB), nicht auf Rennsignale |
| **Reduzierte Dynamik: eine ruhigere Musik** | **machbar, gebaut** (Ducks, Duell-Mix, Energie flacher) | die Hebel sind die Gains der Musikstimmen (S4-30, S4-34) |
| **Reduzierte Dynamik: den Dynamikumfang der Musikdateien verkleinern** | **nicht machbar** | kein Kompressor, kein Begrenzer, keine Effektfunktion in `sound` (die Zeile `AUDIO_API` listet sie: `get_group_gain`, `get_groups`, `get_peak`, `get_rms`, `play`, `set_gain`, `set_group_gain`, `set_pan`, `stop` …); ein Regelkreis über `get_peak` käme der Spitze immer hinterher (`10-mixing.md` §13.6) |
| **Schmaleres Stereo** | **machbar für alle Effekte, gebaut**; **nicht für die Musik** | alle 98 Registry-Klänge (122 Dateien) sind Mono-Dateien, ihr Stereobild entsteht allein aus `pan`: ein Faktor auf `pan` genügt. Die Musik sind Stereo-Dateien (alle 28 Musikdateien); die Engine hat keine Mid/Side-Funktion |
| **Mono für Spieler mit einem Ohr** | **Effekte: ja** (`CENTRE`: beide Kanäle gleich laut, gemessen), **Musik: nein im Spiel** | die Musik in beiden Kanälen **enthält** dieselben Musiker (Korrelation der Kanäle 0,79, keine negative: nichts löscht sich aus, §7); ein echter Mono-Mix der Musik bräuchte Mono-Dateien (Bundle-Größe, S4-36) oder die Mono-Einstellung des Betriebssystems, die dank der Verträglichkeit funktioniert |
| **Mono-Verträglichkeit des Mixes** | **gemessen, in Ordnung** | Verlust der Faltung 0,0 bis −0,55 LU in allen Aufnahmen, 0 % der Fenster mit negativer Korrelation (`10-mixing.md` §13.5, §7 unten) |
| **Ein Regler je Bus** (Engine, Environment …) | **Schnittstelle ja, Oberfläche nur für den Motor** | `service.set_bus_trim` gilt für jeden Bus; als Einstellung vorgeschlagen ist nur der Motor (Environment ist AMBIENCE) |
| **Untertitel / Beschriftung** | **n/a** | das Spiel hat keine Sprache (`05-accessibility.md` §7.4) |

## 7. Nachweise

Die Zahlen der Engine stehen in `11-accessibility.md` §5 (Messbedingungen dort) und im Fixture `tests/fixtures/audio_access_engine_1_14_1.json`; die Tests:

| Datei | Prüft | Befehl |
|---|---|---|
| `tests/audio_access.lua` | das Modell (Standards, Wörter, Vorrang, NaN, Rampe auf jeder Bildrate, 90 % nach 0,58 s), den Faktor **jedes** Registry-Klangs (Standard genau 1; STRONG legt jede Spitze auf −18 dBFS; Signale, Menüs, Motoren, Schleifen, Musik nie), den **echten Dienst** (Gain und Schwenk einer lebenden Schleife während der Rampe, nichts gesendet, wenn alles still steht), den echten Koordinator (die Ducks), das Schema ohne die Schlüssel | `python3 tools/validation/run_lua.py tests/audio_access.lua` |
| `tests/audio_access_persistence.lua` | die drei Zeilen aus §4 gegen das **echte** `schema.lua`, `profile.sanitize`, `schema.reset`, `settings/model.lua`; dazu Sprint 2s `settings_persistence.lua`, `settings_model.lua`, `ui_text_fit.lua` mit dem erweiterten Schema | `python3 tools/validation/run_lua.py tests/audio_access_persistence.lua` |
| `tests/test_audio_access.py` | beide Lua-Spuren, die Verdrahtung, die Fixtures der Engine, die Sichtbarkeitstabelle (`11-accessibility.md` §6), die Dokumente | `.cache/ui-qa/bin/python -m unittest tests.test_audio_access` |
| Engine | `world_mix.py capture --mode access` + `access_protocol.py analyze`: jede Option, jeder Wechsel, die Überblendung | `11-accessibility.md` §5 |

## 8. Offene Entscheidungen (Sprint 2 und der Inhaber)

1. **Die drei Zeilen übernehmen?** **Erledigt** (Freigabe des Inhabers 2026-11-27): übernommen; die Sprint-2-Tests und die drei Einstellungs-Smokes laufen (§5).
2. **Namen und Texte** sind Vorschläge (Englisch wie die Maske): REDUCED DYNAMICS / STEREO WIDTH / ENGINE LEVEL.
3. **ENGINE LEVEL als Selektor oder Regler?** **Entschieden (2026-11-27, der Inhaber überließ die Wahl mir): Selektor.** Eine Zeile statt dreier Änderungen in zwei weiteren Sprint-2-Dateien, die fünf Stufen (100 bis 20 %) reichen für eine Zugänglichkeitsoption, und die Probe deckt genau diese Fassung ab. Ein Regler bleibt später möglich (der Schlüssel und der Ton-Teil ändern sich dafür nicht).
4. **Reihenfolge** in der Seite: heute hinter MUTE WHEN UNFOCUSED (die Reihenfolge der Definitionen im Schema ist die der Zeilen).
5. **Eine Taste „Klicks“ für die Menüs** (S4-32 §4) ist **nicht** Teil dieser Übergabe: ihre Nahtstelle (`ui_cue.lua`) ist unverändert.
6. **Hören:** die Wirkung auf den Klang ist gemessen, **nicht gehört**.

## 9. Ein Fund in Sprint-2-Werkzeug: Wettlauf in `settings_save_probe.py` (behoben nach der Freigabe)

`./tools/defold settings-save-smoke` bricht ab mit `json.decoder.JSONDecodeError: Unterminated string starting at: line 1 column 84`. Ursache (**VERIFIED**): `first_prefs` in `tools/validation/settings_save_probe.py` wartet mit `run.wait('SHELL_PREFERENCES ', 40)` nur auf den **Anfang** der Zeile und liest die Datei sofort danach neu; die Engine schreibt ihre (lange) Zeile gepuffert, die Probe sieht einen Teil davon. Mit einer Kopie im Scratch-Verzeichnis, die so lange wartet, bis die Zeile als JSON liest, bestanden alle drei Fälle in der echten Engine (`SETTINGS SAVE ALL PASS 1280x720 hostile,old,partial`). **Behoben** (Freigabe 2026-11-27) mit dieser Fassung, als Funktion `preferences_line(run, index)` für beide Lesestellen der Probe:

```python
def first_prefs(run):
    run.wait('SHELL_PREFERENCES ',40)
    deadline=time.monotonic()+10
    while True:
        for line in re.findall(r'SHELL_PREFERENCES (.+)',run.log.read_text()):
            try: return json.loads(line)
            except ValueError: pass
        assert time.monotonic()<deadline,'SHELL_PREFERENCES line never completed'
        time.sleep(.05)
```

Dieselbe Lesart stand in der Probe noch einmal (nach der Änderung der HUD-Größe); sie benutzt jetzt dieselbe Funktion. **Nicht** angepasst, aber mit demselben Risiko: `prefs()` in `tools/validation/settings_probe.py` (liest ebenfalls die letzte Zeile sofort; sie ist in diesem Paket nicht gescheitert). Dazu bekam die Probe die Standardwerte der drei Optionen im Orakel (`DEFAULTS`) und `partial` die drei Wörter, das Fixture `game/app/settings_probe.lua` schreibt sie (und in `hostile` beschädigte Werte) in den Spielstand.
