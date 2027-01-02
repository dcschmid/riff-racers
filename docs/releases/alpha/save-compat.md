# Spielstände: Inventar, Schema, Migration, Backup (ALPHA-15)

Quelle der Wahrheit ist der Code (`game/core/progression/{profile,storage,migrations}.lua`, `game/core/preferences/schema.lua`, `game/core/rewind/storage.lua`); dieses Dokument beschreibt ihn und die Tests dazu. Spieler-Anleitung (Englisch): [install-notes.md](install-notes.md) „If something is wrong with your save“.

## 1. Inventar: was wo gespeichert wird

| Datei | Linux | Windows | Format | Geschrieben von |
|---|---|---|---|---|
| **Profil** `preferences` | `~/.local/share/riff_racers/preferences` | `%APPDATA%\\riff_racers\\preferences` (laut Installationshinweisen; **nicht gemessen**) | Defold-Tabelle (`sys.save`) | `profile.save`, Migration |
| Wiederherstellungskopie `preferences.backup` | daneben | daneben | wie oben | nach jedem erfolgreichen Speichern |
| Upgrade-Sicherung `preferences.migration-backup` | daneben | daneben | wie oben | **vor** jeder Migration (die alte Datei) |
| Beschädigte Datei `preferences.damaged-<Unix-Zeit>` | daneben | daneben | Rohbytes | nur durch RESTORE BACKUP |
| Behaltene Dateien `preferences.kept-<Unix-Zeit>` (und `.backup.kept-…`, `.migration-backup.kept-…`) | daneben | daneben | wie das Original, **umbenannt, nicht kopiert** | nur durch NEW PROFILE |
| Rewind-Highlights `rewind-v1-<Platz>.json` | `~/.local/share/riff-racers/` (**Bindestrich**, anderer Ordner!) | `%APPDATA%\\riff-racers\\` (nicht gemessen) | JSON, `.json.tmp` und Umbenennen | `rewind/storage.lua` |
| Temporäre Dateien `<Name>.defoldtmp_<id>_<n>` | im Profilordner | im Profilordner | — | `sys.save` während des Schreibens; bleiben nur nach einem Abbruch liegen |
| Protokolle | `~/.local/state/riff_racers/startup.*/` | `log.txt` **neben `RiffRacers.exe`** (Installationsordner, keine Nutzerdaten) | Text | Start-Skript / `write_log_file` |
| Nur Entwicklung | `riff_racers_dev`, `racing.preferences`-Dateien | | | nicht im Spielerbetrieb |

- **Nichts davon liegt im Bundle**, außer dem Windows-Protokoll; Profile entstehen über `sys.get_save_file("riff_racers", …)`. `tests/save_compat.lua` S14 prüft, dass nur `preferences`, `.backup` und `.migration-backup` geschrieben werden, mit dem App-Namen `riff_racers`.
- **Zwei App-Namen:** das Profil nutzt `riff_racers` (Unterstrich), die Rewind-Highlights `riff-racers` (Bindestrich). Das ist ein historischer Unterschied; **er wird nicht angeglichen**, weil ein Pfadwechsel ohne Migration jeden vorhandenen Stand verwaisen ließe. Beide Namen sind Teil des Pfadvertrags (§7).
- Inhalt des Profils (alles in einer Datei): Mixer und Einstellungen (`preferences.{audio,controls,graphics,gameplay,accessibility}`, Tasten-Belegung, **Update-Präferenz** `preferences.gameplay.update_check` aus ALPHA-14), Fans, Schwierigkeitsgrad, Assists, Bestzeiten und Statistik (`records`), freigeschaltete Inhalte (`unlocks`, `challenges`, `awarded`, `discoveries`), Kampagne (`campaign`), Koop-Bestzeiten und -Touren, Meisterschaften und Karriere (`championships`, `career`). **Sprache** gibt es nicht (das Spiel ist englisch).

## 2. Schema

`SAVE_VERSION` steht in `game/core/version.lua` (**5**) und ist **unabhängig von der Spielversion**; die Datei trägt sie als `version`. Eine Datei ohne `version` ist Schema 1. Die Einstellungen haben zusätzlich ein eigenes, rein additives `preferences.version = 1` (neue Optionen brauchen keine Migration: fehlende Schlüssel nehmen ihren dokumentierten Standardwert, unbekannte werden verworfen).

| Schema | Neu in dieser Version | Schritt (`migrations.steps`) | Synthetische Fixture |
|---|---|---|---|
| 1 | nur fünf Mixer-Werte, `deadzone`, `intro_seen` (kein `version`-Schlüssel) | 1→2: `fans`, `assists`, `records`, `unlocks`, `challenges` | `schema1-unversioned.preferences` |
| 2 | Fortschritt, Belohnungen, Bestzeiten | 2→3: `coop_records`, `coop_tours` | `schema2.preferences` |
| 3 | Koop getrennt von Solo | 3→4: `campaign` | `schema3.preferences` |
| 4 | Kampagne und Pokale | 4→5: `championships`, `career` | `schema4.preferences` |
| 5 | Meisterschaften, Karriere (**aktuell**) | — | `schema5-written-by-the-game.preferences` |

Jeder Schritt ergänzt fehlende Felder mit Standardwerten und erhöht `version` um genau eins; `migrations.run` prüft das (ein Schritt, der nicht genau um eins erhöht, oder der abstürzt, ist ein benannter Fehler). Danach läuft `profile.sanitize` (Typen, Grenzen, abgeleitete Werte neu berechnet, nie gespeicherten Summen vertraut). Die Schritte sind deterministisch, ändern ihre Eingabe nicht (`clone`) und sind wiederholbar.

## 3. Laden: was passiert bei welcher Datei

| Zustand | Verhalten | Schutz | Dateien danach |
|---|---|---|---|
| keine Datei und keine Kopie | Standardwerte, **nichts wird geschrieben** (der erste Start speichert dann das Intro-Flag) | nein | — |
| aktuelles Schema | laden, nichts schreiben | nein | unverändert |
| älteres Schema | `.migration-backup` schreiben → Schritte → bereinigen → Profil ersetzen | nein; scheitert eines davon: **ja, Art `migration`** | alte Datei bleibt, wenn der Austausch scheitert |
| Datei fehlt, `.backup` lesbar | die Kopie wird geladen | nein | — |
| Datei beschädigt oder leer | die letzte gute Kopie (`.backup`, sonst `.migration-backup`) wird **nur angezeigt** | **ja, Art `unreadable`** | unverändert |
| Schema neuer als das Spiel | Standardwerte/Anzeige der bekannten Teile | **ja, Art `newer`** | unverändert, auch `.backup` |
| `version` kein Schema (Text, 0, negativ, 2,5, NaN, ∞, Tabelle, Wahrheitswert) | wie neuer | **ja, Art `invalid`** | unverändert |

**Schutzmodus:** `profile.read_only`: es wird **nichts** geschrieben (das Original bleibt), Änderungen wirken nur in dieser Sitzung. Seit ALPHA-15 sagt das Spiel es dem Spieler **auch im Hauptmenü** (Karte „PROFILE PROTECTED“ mit einem Satz zum Grund) und in den Einstellungen mit dem ganzen Satz; vorher stand es nur in den Einstellungen, ein Spieler im Hauptmenü oder im Rennen merkte nicht, dass der Fortschritt nicht gespeichert wird.

**RESTORE BACKUP** (Einstellungen, nur bei Art `unreadable` mit lesbarer Kopie): behält die beschädigte Datei als `preferences.damaged-<Zeit>`, legt die Kopie an ihre Stelle, lädt neu (ein älteres Schema wird dabei wieder migriert). Schlägt ein Schritt fehl, bleibt die beschädigte Datei, wo sie ist. **NEW PROFILE** (Einstellungen, bei **jeder** Art des Schutzes, mit Rückfrage „START A NEW PROFILE?“, Standard „KEEP MY SAVE“): benennt `preferences`, `.backup` und `.migration-backup` in `<Name>.kept-<Zeit>` um (nie löschen, nie überschreiben; ein belegter Name bekommt `-1`, `-2` …), startet ein leeres Profil und schreibt es sofort. Scheitert ein Umbenennen, werden die schon erledigten zurückgenommen und nichts ist verändert. Nur im Schutzmodus verfügbar. Zurück zum alten Stand: Spiel schließen, die `.kept-`-Dateien wieder auf die Originalnamen umbenennen (Anleitung in den Installationshinweisen).

## 4. Schreiben

`profile.save`: zuerst `preferences`, danach `preferences.backup`. Jeder Schreibaufruf ist `pcall(sys.save, …)` und prüft den **Rückgabewert** (Fehler, `false` und `nil` sind alle ein Fehlschlag): `pending` bleibt gesetzt, die Einstellungen zeigen „NOT SAVED“ mit RETRY SAVE, die Auswahl gilt im Speicher weiter. Schlägt nur die Kopie fehl, ist das eine Warnung, kein Verlust.

**Atomarität: gemessen, nicht angenommen.** Mit inotify auf dem Profilordner (`tools/release/watch_dir.py`) während die Engine speichert (Linux, Defold 1.14.1; der Quelltext dahinter ist in 1.14.2 derselbe): jede Datei entsteht als `<Name>.defoldtmp_<id>_<n>` (CREATE, MODIFY, CLOSE_WRITE) und wird dann auf den Zielnamen **umbenannt** (MOVED_FROM → MOVED_TO). Das ist Temp-Datei plus Rename. Der Kommentar „atomic in pinned Defold“ in `storage.lua` stimmte also für Linux, war aber unbelegt. **Nicht belegt:** Dauerhaftigkeit bei Stromausfall (kein fsync gemessen) und **jedes Verhalten unter Windows**. Deshalb gilt die Wiederherstellungskette (Kopie → Upgrade-Sicherung) auch für eine zerrissene Datei.

## 5. Backup und Wiederherstellung

- **Vor jeder Migration:** `.migration-backup` = die alte Datei (als Tabelle neu geschrieben, **inhaltsgleich, aber nicht byte-gleich**: Defold schreibt Tabellenschlüssel nicht in fester Reihenfolge; native Prüfung: ein Start allein von dieser Datei führt zum selben Ergebnis).
- **Nach jedem Speichern:** `.backup`.
- **Zerrissener Austausch während der Migration** (kein atomares Umbenennen, z. B. auf einem Dateisystem, das es nicht kann): die frische `.migration-backup` ist die letzte gute Kopie; das Spiel findet sie jetzt auch dann, wenn es noch keine `.backup` gibt (**Lücke in ALPHA-15 geschlossen**).
- Von Hand: siehe [install-notes.md](install-notes.md).

## 6. Downgrade und Rollback

- **Neueres Schema → ältere Version:** nie überschrieben, Schutzmodus mit Hinweis „Saved by a newer game version“; die neuere Version findet ihre Datei unverändert. **Ein Verlust neuer Fortschritte in der älteren Version wird dem Spieler gesagt** (Karte im Menü), aber nicht verhindert: er spielt ohne zu speichern.
- **Gleiches Schema, anderer Build** (Alpha → Alpha, Rollback eines Hotfixes): ohne Einschränkung, beide Richtungen nativ geprüft (§8).
- Es gibt **kein** echtes Schema 6: ein Format-Wechsel ist noch nicht entschieden und wird hier nicht vorgetäuscht.

## 7. Pfad- und Schema-Vertrag für Alpha → Beta

1. App-Namen `riff_racers` (Profil) und `riff-racers` (Rewind) und die Dateinamen `preferences`, `preferences.backup`, `preferences.migration-backup` ändern sich **nicht**. Eine Änderung braucht eine Migration, die den alten Pfad liest.
2. Ein neues Schema heißt: `SAVE_VERSION` +1, **genau ein** neuer Schritt in `migrations.steps`, ein neuer Zustand in `profile.sanitize`, eine neue synthetische Fixture für den **alten** Stand (`game/app/save_fixtures.lua` und eine echte Datei in `tests/fixtures/save/`), Einträge in `tests/save_compat.lua` und `tools/release/save_scenarios.py`. Bestehende Schritte werden **nie** geändert.
3. Neue Einstellungen sind additiv (`preferences.version` bleibt), mit Standardwert.
4. Der Spiel- oder Build-Name (`0.1.0-alpha.N`, `+rc.N`) hat auf die Datei keinen Einfluss.
5. Die Fixtures sind **synthetisch** (keine Spielerdaten), siehe [tests/fixtures/save/README.md](../../../tests/fixtures/save/README.md).

## 8. Testmatrix und Ergebnisse

Alle Zeilen: **Lua** = `tests/save_compat.lua` (virtuelles Dateisystem mit Fehlereinspeisung, 307 Prüfungen), **nativ** = `tools/release/save_scenarios.py` (echte Engine, echte Dateien, Hash vorher/nachher, Linux; Ergebnisse in [artifacts/alpha15/native-results.json](artifacts/alpha15/native-results.json), 28 von 28 bestanden).

| Fall aus dem WP | Lua | Nativ (Linux) | Ergebnis |
|---|---|---|---|
| Neuinstallation | S1 | `first-install`: Standardwerte, der erste Start speichert das Intro-Flag (`preferences` + `.backup`) | PASS |
| Vorhandener Spielstand (aktuell) | S2 (inkl. laufender Meisterschaft) | Neustart liest die Lautstärke zurück, **keine Datei verändert** | PASS |
| Alte oder fehlende Version | S3 (v1 ohne `version`, v2, v3, v4): jedes Feld bleibt, neue Felder bekommen Standardwerte | `upgrade-v1…v4` mit echten Defold-Dateien: Version 5, Mixer, Fans und Kampagne erhalten | PASS |
| Erneute Migration | S4 (Neustart ändert keine Datei), S5 (deterministisch, schrittweise = ganze Kette, Eingabe unverändert) | `schema N: a restart does not migrate again` (je 4) | PASS |
| Backup vor Migration | S3 (Backup zuerst, dann Austausch, nichts sonst) | `upgrade backup is a valid copy`: ein Start allein von der Sicherung ergibt denselben Zustand (je 4); Bytes sind nicht gleich, Schlüsselreihenfolge | PASS |
| Korrupte Datei, mit Kopie | S7 (angezeigt, geschützt, nichts geschrieben, RESTORE BACKUP, Fehlerpfade) | `damaged-with-copy`: Kopie sichtbar, Karte „restore“, Hashes gleich; **RESTORE BACKUP in der Oberfläche geklickt**: beschädigte Datei Byte für Byte als `.damaged-…` behalten, danach gesund | PASS |
| Korrupte Datei, ohne Kopie | S8 (auch leere Datei, beschädigte Kopie) | `damaged-no-copy`: geschützt, Datei unverändert, Hinweis | PASS |
| Neues Profil bewusst starten (NEW PROFILE) | S16 (5 Arten: neuer, ungültig, beschädigt mit/ohne Kopie, Upgrade gescheitert; alle Dateien byte-gleich umbenannt, Rollback bei Fehler, kein Überschreiben, nur im Schutzmodus) | `new-profile-newer`, `new-profile-damaged`: in der echten Oberfläche bis zur Bestätigung geklickt; `.kept-`-Dateien **Byte für Byte** gleich den Originalen, neues Profil entsteht, Neustart gesund und leer | PASS |
| Ungültige Werte | S6 (fehlende Felder, Tabellen falschen Typs, NaN, ∞, Text, außerhalb des Bereichs) | `racing.settings_save=hostile` (Lautstärke 7 / −3 / NaN / ∞, Text statt Zahl, Optionen außerhalb ihrer Menge) in der echten Engine: Version 5, **nicht geschützt**, Lautstärke auf 1 begrenzt, Fans 1234 erhalten | PASS |
| Fehlende Schreibrechte | S10 (Fehler, `false`, `nil`; beim Backup, beim Austausch, beim Speichern, bei der Kopie) | `no-permission-save`: `SAVE ERROR`, Spiel läuft weiter, keine Datei; `no-permission-upgrade`: geschützt (`migration`), alte Datei und Fortschritt unverändert | PASS |
| Unterbrechung | S11 (Prozess stirbt bei jedem Schreibvorgang, atomar und zerrissen; zerrissener Austausch → Upgrade-Sicherung als letzte gute Kopie) | `killed-during-write-1/2`: **SIGKILL** genau beim Entstehen der ersten und zweiten temporären Datei (Upgrade-Sicherung, Profil-Austausch), Neustart: Version 5, Fans 1500, nicht geschützt | PASS |
| Backup-Restore | S12 (von Hand), S7 (RESTORE BACKUP) | `manual-restore`: `.backup` über `preferences` kopiert, alles wieder da | PASS |
| Neueres Schema / Downgrade | S9 (neuer, 8 ungültige Versionen; nie überschrieben, auch `.backup` nicht) | `protected-newer`, `protected-invalid`: geschützt, auch nach einer Einstellungsänderung **keine Datei verändert**, Banner im Hauptmenü | PASS |
| Update-Präferenz (ALPHA-14) | S13 (bleibt AUS nach Neustart; alte Saves starten mit AN) | — | PASS (Lua) |
| Wohin das Spiel schreibt | S14 (nur `preferences`, `.backup`, `.migration-backup`; App-Name `riff_racers`; `storage.lua` ohne eigenen Pfad) | alle Läufe mit HOME-Ordner unter `build/`; **kein Schreiben in den Installationsordner** | PASS |
| Zwei echte Test-Builds: Daten in A erzeugen, Update auf B, wieder starten | — | `release-roundtrip`: **A = Release-Kandidat** `0.1.0-alpha.1+rc.1` (Release-Engine, echte Tasten) schreibt das Profil, **B = aktueller Stand** liest es; A in diesem Test ohne Änderung nachgestartet | PASS (Linux, gleiches Schema) |
| Rollback | S9 (neuere Datei bleibt für die neuere Version) | `release-roundtrip`: A startet auf dem Profil, das B hinterlassen hat, ohne Schutz und ohne eine Datei zu ändern | PASS (Linux, gleiches Schema) |
| **Windows** | — | — | **NOT RUN** (kein Windows-Lauf; der Pfad `%APPDATA%\riff_racers`, das Verhalten von `sys.save` und Temp-Rename dort sind ungeprüft) |
| **itch-App-Update, manuelles Austauschen des Ordners** | — | Ordnerwechsel ist durch „Profil liegt außerhalb des Bundles“ und den Rundlauf A→B belegt; die **itch-App selbst** ist NOT RUN (es gibt erst eine hochgeladene Version) | teilweise |
| Schema 6 / echter Formatwechsel | — | — | **nicht vorhanden**, nicht vorgetäuscht |

**Befunde dieses WP (mit Behebung):** (1) im Schutzmodus (neuere oder beschädigte Datei) sah der Spieler es nur in den Einstellungen; der Fortschritt der Sitzung ging still verloren → Karte im Hauptmenü mit dem Grund; (2) bei einer zerrissenen Datei nach einer Migration ohne `.backup` wurde die frische Upgrade-Sicherung nicht gefunden → sie ist jetzt zweite Quelle der Wiederherstellung; (3) keine bewusste Wiederherstellung → RESTORE BACKUP, und für jeden Schutzfall ein bewusster Neuanfang → NEW PROFILE (Rückfrage, nichts wird gelöscht); (4) die Atomaritätsbehauptung in `storage.lua` war unbelegt → gemessen (Linux) und eingeschränkt dokumentiert; (5) zwei App-Namen (`riff_racers`, `riff-racers`) → dokumentiert, nicht geändert.

