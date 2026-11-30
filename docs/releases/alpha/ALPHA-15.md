# ALPHA-15 — Savegame Compatibility & Migration (Defold/Lua)

Datum: 2026-11-30 · Branch `demo` · Basis `a51d0205` (ALPHA-14, gepusht). **Nichts veröffentlicht, nichts hochgeladen.** Alle Läufe mit der echten Engine nutzten Wegwerf-Profile unter `build/` (eigener HOME je Szenario), **nie** Ihr echtes Profil.

**Nachtrag 2026-12-01 (auf Ihr „ja bitte“):** (1) **UPDATE CHECK bleibt standardmäßig AN** (Entscheidung des Inhabers, ALPHA-14 A14-03 erledigt); (2) **NEW PROFILE** ist gebaut: bei jedem Schutzfall in den Einstellungen, mit Rückfrage (Standard „KEEP MY SAVE“), benennt es die Dateien in `*.kept-<Zeit>` um (nie löschen, nie überschreiben, Rücknahme bei einem Fehler) und startet ein leeres Profil. Belegt: 56 weitere Lua-Prüfungen (S16, insgesamt 307) und **28 von 28 nativen Szenarien**, darunter zwei in der echten Oberfläche bis zur Bestätigung geklickt (neueres Schema, beschädigt mit Kopie): die `.kept-`-Dateien sind Byte für Byte die Originale, das neue Profil entsteht, der Neustart ist gesund und leer.

**WP-Status: PASS mit Auflagen.** Das Speichersystem war schon ausgereift (Schema 5, Migrationen 1→5, Wiederherstellungskopie, Schutzmodus); die Prüfung fand **fünf Lücken**, vier davon sind behoben, eine ist dokumentiert. Jetzt belegt: 251 Prüfungen im virtuellen Dateisystem und **28 von 28 Szenarien in der echten Engine** (Linux). **Offen (NOT RUN):** Windows (Pfad, `sys.save`, Temp-Rename), das Update über die itch-App und ein echter Formatwechsel (es gibt kein Schema 6 und es wird keines vorgetäuscht).

Artefakte: [save-compat.md](save-compat.md) (Inventar, Schema, Laden/Schreiben, Schutzmodus, Backup, Pfad-/Schema-Vertrag, Testmatrix) · `tests/save_compat.lua` · `tests/fixtures/save/` (synthetische, echte Defold-Dateien, Prüfsummen) · `tools/release/save_scenarios.py` · [artifacts/alpha15/](artifacts/alpha15/) (Ergebnisse, Messung, Bilder) · [install-notes.md](install-notes.md) und `FEEDBACK.txt` (Spieleranleitung) · [defects.md](defects.md) Abschnitt R.

## 1. Abhängigkeit

WP06 (Bundles, Release-Kandidat) und WP14 (Update-Präferenz) liegen vor. Inventar zuerst: [save-compat.md](save-compat.md) §1. Vorhandene Mechanik **beibehalten**: `sys.save`/`sys.load`, die Dateinamen, `SAVE_VERSION` (unabhängig von der Spielversion), die sequentiellen Schritte.

## 2. Befunde und Änderungen

| # | Befund | Behebung |
|---|---|---|
| 1 | **Stiller Verlust:** im Schutzmodus (neuere oder beschädigte Datei, gescheiterte Migration) zeigte nur der Einstellungsbildschirm „PROFILE PROTECTED“. Wer im Hauptmenü startete und Rennen fuhr, erfuhr nicht, dass **nichts gespeichert wird** | Karte im Hauptmenü („WARNING – PROFILE PROTECTED – Newer save: nothing is saved this session.“) mit Grund je Art (`newer`, `invalid`, `unreadable`, `migration`); in den Einstellungen derselbe Grund statt „Changes work for this session.“ |
| 2 | **Zerrissene Datei nach einer Migration ohne `.backup`:** die frische `.migration-backup` (die letzte gute Kopie) wurde bei der Wiederherstellung nicht gesucht | `.migration-backup` ist zweite Quelle (nur gebraucht, wenn das Umbenennen nicht atomar ist, etwa auf Windows, ungeprüft) |
| 3 | **Keine bewusste Wiederherstellung und kein bewusster Neuanfang** | **NEW PROFILE** (siehe Nachtrag) und **RESTORE BACKUP** in den Einstellungen: behält die beschädigte Datei als `preferences.damaged-<Zeit>` und legt die Kopie an ihre Stelle; ein Reset wird nicht angeboten (nur von Hand, Anleitung) |
| 4 | **„atomic in pinned Defold“ stand unbelegt in `storage.lua`** | gemessen mit inotify (Linux, Defold 1.14.1): temporäre Datei, dann Umbenennen; Dauerhaftigkeit (fsync) und Windows bleiben ungeprüft und sind so dokumentiert |
| 5 | **Zwei App-Namen:** Profil `riff_racers`, Rewind-Highlights `riff-racers` (Bindestrich, anderer Ordner) | **nicht geändert** (ohne Migration wäre jeder Stand verwaist); dokumentiert und in den Pfadvertrag aufgenommen |

Dazu: synthetische Fixtures (`game/app/save_fixtures.lua` und echte Dateien in `tests/fixtures/save/`), der Entwicklungs-Schalter `racing.settings_save=v1|v2|v3|v4|newer|invalid|corrupt`, `tools/release/{save_scenarios,watch_dir}.py`, `media_capture.py --home`.

## 3. Ausgeführte Befehle und Ergebnisse

| Prüfung | Ergebnis |
|---|---|
| Speicherlogik inventarisiert (Dateien, Pfade, Formate, Schema, Stellen im Code) | [save-compat.md](save-compat.md) §1–§3 |
| `tests/save_compat.lua` | **PASS, 307 Prüfungen** (S1–S16): Neuinstallation, aktuell mit Meisterschaft, v1–v4 mit jedem Feld, Neustart, deterministische Schritte, fehlende und feindliche Werte, beschädigt mit und ohne Kopie, RESTORE BACKUP samt Fehlerpfaden, neuer und 8 ungültige Versionen, fehlende Schreibrechte (Fehler/`false`/`nil` bei Backup, Austausch, Speichern, Kopie), Prozess stirbt bei jedem Schreibvorgang (atomar und zerrissen), manuelle Wiederherstellung, Update-Präferenz, Schreibziele, Texte (Länge ≤ 40/46) |
| inotify auf dem Profilordner während die Engine speichert | `*.defoldtmp_…` CREATE/MODIFY/CLOSE_WRITE → MOVED_FROM/MOVED_TO auf den Zielnamen, für `preferences` und `.backup` ([artifacts/alpha15/inotify-sys-save-events.txt](artifacts/alpha15/inotify-sys-save-events.txt)) |
| Echte Defold-Dateien aus der echten Engine als Fixtures (v1–v4 aus `.migration-backup`, v5, neuer, ungültig, beschädigt) | 8 Dateien, SHA-256 in `tests/fixtures/save/SHA256SUMS` |
| `save_scenarios.py` mit dem Release-Kandidaten als Build A | **28 von 28 PASS** ([native-results.json](artifacts/alpha15/native-results.json)); Szenarien: Erstinstallation, Änderung speichern, Neustart; Upgrade v1–v4 (Daten, Backup-Kopie, Neustart); beschädigt mit/ohne Kopie; neuer/ungültiger Stand mit Änderungsversuch; keine Schreibrechte (Speichern, Upgrade); **SIGKILL beim Entstehen der 1. und 2. temporären Datei**; manuelle Wiederherstellung; Release-Kandidat schreibt, aktueller Stand liest, Kandidat startet zurück |
| Feindliche Werte (`settings_save=hostile`) in der echten Engine | Version 5, nicht geschützt, Lautstärke 1 (aus 7), Fans 1234 erhalten |
| RESTORE BACKUP in der Oberfläche bis zum Klick | `preferences.damaged-…` **Byte für Byte** gleich dem beschädigten Original, Status „PROFILE PROTECTED → SAVED → SAVES AUTOMATICALLY“, Neustart gesund (Lautstärke 0,8), keine Datei verändert ([Bild](artifacts/alpha15/restore-backup-before-after.png)) |
| Hauptmenü-Karte bei neuerem Stand | [Bild](artifacts/alpha15/main-menu-protected-newer-save.png) |
| `./tools/validate --quick`, `tests/test_save_fixtures.py` (Prüfsummen, synthetisch, Ergebnisse grün) | **PASS** (266 s, Lua und Python Exit 0). Die vorhandenen nativen Menü-Proben (`menu-entry-smoke` u. a.) und `./tools/defold smoke` sind **NOT RUN** (kein `xvfb-run` auf dieser Maschine; Rennen und Physik sind nicht berührt) |

Zwei Dinge, die ich unterwegs falsch erwartet habe und die **keine Spielfehler** waren: die Sicherung `.migration-backup` ist inhaltsgleich, aber nicht byte-gleich zur alten Datei (Defold schreibt Tabellenschlüssel nicht in fester Reihenfolge; belegt durch einen Start allein von der Sicherung), und der erste Start einer Neuinstallation schreibt schon das Intro-Flag. Außerdem ein Layout-Fehler **von mir** (die Schaltfläche RESTORE BACKUP war 240 breit und überdeckte den Titel, der Hinweissatz war zu lang): im Bild gefunden und behoben, ein Test begrenzt jetzt die Textlänge.

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Neuinstallation, vorhandener Save, alte/fehlende Version, erneute Migration, korrupte Datei, ungültige Werte, fehlende Schreibrechte, Unterbrechung, Backup-Restore, neueres Schema/Downgrade; kein stiller Datenverlust | **erfüllt** (Lua und nativ, [save-compat.md](save-compat.md) §8); der stille Verlust im Schutzmodus (Befund 1) ist behoben |
| Zwei echte Test-Builds: Daten in A erzeugen, Update auf B, alle Daten prüfen, wieder starten; Rollback | **Linux, gleiches Schema:** A = Release-Kandidat `0.1.0-alpha.1+rc.1`, B = aktueller Stand (Entwicklungs-Engine, die dasselbe Spiel mit Log-Zeilen laufen lässt), in beide Richtungen. **Kein Formatwechsel:** beide Builds haben Schema 5. **Kein zweiter Release-Bau** (die finale Version steht noch aus) |
| Windows/Linux getrennt belegen | Linux **belegt**; Windows **NOT RUN** |
| Fixtures synthetisch markiert, keine privaten Spielerdaten in Git | erfüllt: `tests/fixtures/save/README.md`, `game/app/save_fixtures.lua` („SYNTHETIC“), Test auf Größe und Kennzeichnung |
| Update über die itch-App und Austausch manuell installierter Bundles bei unverändertem Profil | Profil liegt außerhalb des Bundles (S14, alle Läufe), A→B belegt den Wechsel des Programms; die **itch-App selbst: NOT RUN** (es gibt erst eine hochgeladene Version) |

## 5. Verbleibende Risiken

- **Windows ungeprüft:** `sys.save` und Umbenennen dort, der Pfad `%APPDATA%\\riff_racers`, und ob dort der zerrissene Austausch möglich ist (dafür gibt es jetzt die Wiederherstellung über die Upgrade-Sicherung, aber sie ist dort nicht gelaufen).
- **Dauerhaftigkeit bei Stromausfall** nicht gemessen (kein fsync-Nachweis, auch unter Linux).
- **Echter Formatwechsel:** die Migrationen 1→5 sind belegt, die nächste ist nicht bekannt. Der Vertrag in [save-compat.md](save-compat.md) §7 verlangt Schritt, Fixture, Tests und Szenario beim ersten Schema 6.
- **Im Schutzmodus gespielt:** der Spieler verliert den Fortschritt der Sitzung (er wird gewarnt und kann NEW PROFILE oder RESTORE BACKUP wählen); wer ein neues Profil startet und später zum alten zurück will, muss die `.kept-`-Dateien von Hand zurückbenennen (Installationshinweise).
- **Rewind-Highlights** liegen in einem anderen Ordner (`riff-racers`) mit eigenem Format (`rewind-v1`); die Prüfung dieses WP deckt das Profil ab, nicht die Highlight-Dateien (Alpha: „Highlights gehen nicht auf die nächste Alpha über“).
- **Entwicklungs-Engine als Build B:** sie lädt dasselbe Spiel, nicht das gepackte Release; ein zweiter Release-Kandidat ist für den finalen Bau vorgesehen (dann `save_scenarios.py --bundle` erneut).

## 6. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Alle Szenarien in der echten Engine (Linux) | **PASS**, 26 von 26, mit Wegwerf-Profilen |
| Windows (Start, Speichern, Update, Rollback mit zwei Builds) | **NOT RUN** |
| Update mit der itch-App, zwei hochgeladene Versionen | **NOT RUN** |
| Controller im Einstellungen-Bildschirm (RESTORE BACKUP) | **NOT RUN** (Tastatur belegt) |

## 7. Was der Inhaber tun soll

1. Nach dem finalen Bau auf Windows mit `%APPDATA%\\riff_racers` prüfen: Profil entsteht, ein Neustart behält es, ein zweiter Build (anderer Ordner) liest es. Die Fixtures aus `tests/fixtures/save/` lassen sich dorthin kopieren (README).
2. ~~„Neues Profil“-Knopf~~ entschieden und gebaut (siehe Nachtrag).
3. Zum ersten Schemawechsel (z. B. Beta) den Vertrag in [save-compat.md](save-compat.md) §7 einhalten.

## 8. Commit-Referenz

Basis `a51d0205`; Commit dieses WP folgt (`git log --oneline -3`). Rollback mit `git revert <Commit>`. Kein nächstes WP wurde begonnen.
