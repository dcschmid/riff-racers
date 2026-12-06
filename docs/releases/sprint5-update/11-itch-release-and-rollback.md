# S5U-11 — itch.io-Release `0.2.0-alpha.1` und Rollback-Plan

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Freeze-Commit **`7c36f2c9ff4e92323fc084e8937ab15ed25361d9`**.

**Status: PUBLISHED (4 Kanäle), mit offenen Prüfungen.** Der Push lief auf der öffentlichen Seite `brimframe/riff-racers`; `butler status` zeigt alle vier Builds als verarbeitet. **Nicht bewiesen:** ein Download und Start von itch.io aus (itch-App, manueller Download), Windows auf echter Hardware, **jeder Mac-Lauf**. Die macOS-Kanäle sind **veröffentlicht, aber ungetestet und nicht signiert**.

## 1. Freigaben

| Freigabe | Beleg |
|---|---|
| Version `0.2.0-alpha.1`, macOS im Release | Inhaber, 2026-12-06 („osx nehmen wir als Release mit dazu“) |
| Mac-Laufzeittest nicht abwarten, Release ausdrücklich ungetestet | Inhaber, 2026-12-06 („2 ja ist okay und 1 mach den Release“) |
| Öffentlicher Push auf vier Kanäle, sofort sichtbar, ohne `--hidden`; Probe erlassen; neues Gate | Inhaber, 2026-12-06, wörtlich „ja mach das“, auf die Frage mit allen Aktionen; Eintrag im [Release-Gate](../alpha/release-gate.md) (Nachtrag 2026-12-06) |
| `game.project` | nicht geändert in diesem Paket |
| Probe auf der Testseite | **entfällt**: `butler status brimframe/riff-racers-upload-test` antwortet `invalid game` (Seite existiert nicht); Verzicht im Ledger vermerkt |

## 2. Was geändert wurde (Werkzeug)

Commit `7c36f2c9`: `publish_itch.py` kennt `windows`, `linux`, `macos-arm64`, `macos-intel` (Reihenfolge so; macOS nur, wenn das Release es enthält; je Kanal ein freigegebener Hash; macOS-Prüfung: genau ein `.app`, Mach-O der richtigen CPU, Ausführbit, Engine-Daten). `stage_macos.py --release` stellt eine Mac-App in ein gebautes Release, nur wenn Commit, Build-ID, Fingerabdruck, Version und Kanal übereinstimmen. Packaging, Release-Schema und `itch-targets.json` kennen die zwei Mac-Ziele. Zwei neue Tests; `./tools/validate --quick` PASS.

## 3. Build und Einfrieren

* **Alle vier aus demselben Commit** (Befund F-2 aus S5U-10 behoben): Build-ID `0.2.0-alpha.1-beta-7c36f2c-c22a2b113f76`, Fingerabdruck `c22a2b113f76…`. Windows und Linux mit `tools/release/build.py … --distribution itch` (volle Validierung); Mac-Apps mit Bob aus einem `git archive`-Export von `7c36f2c9` (Einstellungs-Überlagerung aus `versioning.settings()`, Architektur je Mac), Erweiterung über `build.defold.com`.
* **RC-Manifest** `release-s5u11/rc-manifest.json`: Status `frozen`, `rc_manifest verify` PASS (Dateien: Linux 103, Windows 57, macOS je 57); `butler push --dry-run` meldete für alle vier Kanäle die erwartete Dateizahl.

| Kanal | ZIP | SHA-256 | Größe |
|---|---|---|---|
| `windows` | `RiffRacers-Alpha-v0.2.0-alpha.1-beta-Windows-x86_64.zip` | `8a155fc37c85eacd24df79a4674f72a5393eb6d0824ea21b64e9ddc41d38a9f9` | 141 919 635 |
| `linux` | `…-Linux-x86_64.zip` | `1c36f3c375bb3cc26b7afce9adf70e1534a0c4e16db020f1706b2b336ed1f584` | 148 423 285 |
| `macos-arm64` | `…-macOS-AppleSilicon.zip` | `4a5a0af259daf3a86f33469e79e8d05f0799f83ad2454411f14a4c674e9ae7ab` | 141 779 249 |
| `macos-intel` | `…-macOS-Intel.zip` | `285713cb456890e191ab6404082f17738edf6ff25f03885b77ed01e2e630cf5c` | 142 003 869 |

## 4. Push (Schritt 5)

Befehl: `publish_itch.py 0.2.0-alpha.1 beta --mode push --target public --confirm-public --rc-manifest … --approve-version … --approve-commit 7c36f2c9ff4e --approve-hash-<Kanal> …` (vier Hashes, `--waive-rehearsal` mit Grund). Log: `release-s5u11/push-log.txt`. Reihenfolge `windows`, `linux`, `macos-arm64`, `macos-intel`, ein Versuch je Kanal, nach jedem Push `butler status` bis „verarbeitet“.

`butler status brimframe/riff-racers` nach dem Push:

| Kanal | Upload | Build | Version |
|---|---|---|---|
| linux | #20973459 | ✓ #2619743 (aus #2554711) | 0.2.0-alpha.1 |
| macos-arm64 | #21161754 | ✓ #2619747 | 0.2.0-alpha.1 |
| macos-intel | #21161782 | ✓ #2619751 | 0.2.0-alpha.1 |
| windows | #20973427 | ✓ #2619736 (aus #2554699) | 0.2.0-alpha.1 |

Linux und Windows wurden als Differenz zum Vorgänger (`0.1.0-alpha.1`) hochgeladen; die zwei Mac-Kanäle sind neu. Das Ledger (`docs/releases/alpha/artifacts/ledger/deploy-ledger.json`) hält vier Einträge `pushed` mit dem Hash des RC-Manifests.

## 5. Was nicht geprüft ist

| Punkt | Stand |
|---|---|
| Download aus itch.io, `verify_download.py` | **PASS** für alle vier Kanäle (§9) |
| Ingame-Update-Hinweis des ausgelieferten `0.1.0-alpha.1` | **PASS** auf Linux (§9) |
| Installieren und Aktualisieren **mit der itch-App** (Flatpak `io.itch.itch` ist installiert, wurde nicht bedient), manueller ZIP-Download von der Seite | **NOT RUN** |
| Windows auf echter Hardware | **NOT TESTED** (nur Wine, S5U-10) |
| macOS Intel und Apple Silicon: Start, Gatekeeper, Rendering, Eingabe, Audio | **NOT TESTED**; Testblatt `macos-tester-checklist.md` offen |
| Itch-Seite: Plattform-Haken, Seitentext, macOS-Hinweis | **Inhaber im Dashboard**, offen |

## 6. Text für die itch-Seite (Update-Hinweis, Englisch)

> **0.2.0-alpha.1** — Windows, Linux and (new) macOS builds.
> New: game icon on every platform (Windows executable, Linux desktop entry, macOS app icon). macOS Intel and Apple Silicon are untested on real Macs and unsigned: on first start macOS may block the app. Use right-click → Open, or System Settings → Privacy & Security → Open Anyway (see README.txt in the download). Linux: run `./install-desktop-entry` once to get the menu entry. Saves of 0.1.0-alpha.1 are read as before (save format 5, unchanged). Please report problems with the build line from `log.txt` (written next to the game).

## 7. Rollback und Archiv

* **Archiv** (nicht im Repository, nicht auf itch): `~/dev/backups/riff-racers-alpha/0.2.0-alpha.1-final-7c36f2c9/` (packages, manifests, checksums, reports, `rc-manifest.json`, Release-Gate, Push-Log; `sha256sum -c` OK). Vorgänger: `…/0.1.0-alpha.1-final-1db484ef/`.
* **Rollback eines Kanals:** den Bundle-Ordner des letzten guten Builds aus dem ZIP des Archivs entpacken und mit einer **neuen, höheren Versionsnummer** und neuer Freigabe pushen (`0.2.0-alpha.2`); dieselbe Versionsnummer mit anderem Inhalt lehnt das Ledger ab. itch.io hat keinen Knopf „alte Version zurück“: butler zeigt den Stand als neuen Build.
* **Spielstände:** Save-Schema bleibt 5; `0.1.0-alpha.1` und `0.2.0-alpha.1` lesen einander (28 native Szenarien, S5U-10). Ein Rollback ist daher für Saves unkritisch.
* **Schlimmster Fall:** Kanal im Dashboard ausblenden oder die Seite auf Entwurf/Restricted setzen (Inhaber). Bereits geladene Builds kann niemand zurückrufen; macOS-Nutzer bleiben bei Gatekeeper-Fragen auf den README-Hinweis angewiesen.
* **Teilupload:** wäre durch `RELEASE INCOMPLETE` (Exit 2) sichtbar; derselbe Befehl pusht nur die fehlenden Kanäle.

## 8. Nach dem Push

Die Datei `docs/releases/alpha/release-gate.md` und das Ledger wurden erst **nach** dem Einfrieren geändert; der Commit dieser Dokumente verschiebt `HEAD`, die Builds bleiben `7c36f2c9`. Pull-Request #5 ist **nicht** gemergt und es gibt **keinen** GitHub-Release; beides nur auf Anweisung des Inhabers.

## 9. Nachtrag: Download-Probe (2026-12-06, nach dem Push)

Alle Läufe auf dieser Maschine; `butler fetch` lädt über den Konto-Zugang des Inhabers den neuesten Build des Kanals von itch.io (kein Browser, keine itch-App).

| Prüfung | Ergebnis |
|---|---|
| `butler fetch brimframe/riff-racers:<Kanal>` für `windows`, `linux`, `macos-arm64`, `macos-intel` | alle vier erfolgreich (57, 103, 57, 57 Dateien) |
| `verify_download.py rc-manifest.json --platform <…>` je Kanal (jede Datei: Größe, SHA-256, Ausführbit; keine fremden, keine fehlenden Dateien) | **PASS** ×4 („every file matches“). Dafür kennt `verify_download.py` jetzt auch `macos-x86_64` und `macos-arm64` |
| `https://api.itch.io/wharf/latest?target=brimframe/riff-racers&channel_name=<Kanal>` | `{"latest":"0.2.0-alpha.1"}` für alle vier Kanäle |
| Das **ausgelieferte `0.1.0-alpha.1`** (Linux, aus dem Archiv, Commit `1db484ef`) startet gegen die echte itch.io-API | Hauptmenü zeigt **„UPDATE AVAILABLE — 0.2.0-alpha.1 is out. You have 0.1.0-alpha.1.“** mit „VISIT DOWNLOAD PAGE“ und „LATER“ (`update-notice-0.1.0-alpha.1.jpg`) |
| Der von itch.io heruntergeladene Linux-Build startet über `riff-racers` | Hauptmenü ohne Hinweis, da aktuell (`downloaded-linux-0.2.0-alpha.1-mainmenu.jpg`); keine Fehlerzeile im Engine-Log |

**Befund F-5 (kein Fehler im Ausgelieferten, aber eine Lücke):** `game/core/update_check.lua` kennt nur die Kanäle `windows` und `linux` (`channel_for`). Die macOS-Builds fragen daher **nie** nach einem Update und zeigen keinen Hinweis; sie melden „no itch.io channel for this platform“, schaden also nicht. Eine spätere Version könnte `Darwin` und die Architektur (`[release] architecture`) auf `macos-arm64`/`macos-intel` abbilden. Geändert wurde das nicht (Spielcode, nicht beauftragt, und es würde den eingefrorenen Build verändern).

**Offen:** das Aktualisieren **mit der itch-App** (Wharf-Patch von Build #2554711 auf #2619743) und der manuelle ZIP-Download der Seite. `butler status` zeigt, dass itch.io die Linux- und Windows-Builds als Patch zum Vorgänger angelegt hat; ob die App ihn anwendet, ist nicht gesehen. Sinnvoller Ablauf für den Inhaber: App öffnen, `RIFF RACERS` aktualisieren lassen, starten, Versionszeile prüfen.
