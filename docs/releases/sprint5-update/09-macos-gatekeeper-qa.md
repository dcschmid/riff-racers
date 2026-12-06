# S5U-09 — macOS: Gatekeeper-Entscheidung und Laufzeit-QA

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Start-Commit `e8389bbf`. Eingaben: `dist/s5u08-macos-intel` und `dist/s5u08-macos-arm64` (Staging) und die beiden ZIPs aus S5U-08. **Nichts hochgeladen, `game.project` unverändert, kein Bundle verändert.**

**Status: BLOCKED für den öffentlichen macOS-Release; Laufzeit `NOT TESTED`.** Dieses Paket verlangt Laufzeitbelege von echten Macs. Es gibt in diesem Auftrag keinen Mac und bisher keinen genannten Tester. Die Build-Artefakte (S5U-06 bis S5U-08) bleiben als **interner Testbuild** nutzbar. Es gibt keine Aussage „läuft auf macOS“.

## 1. Verfügbarkeit von Macs und Testern (Schritt 1)

| Punkt | Befund |
|---|---|
| Intel-Mac / Apple-Silicon-Mac in diesem Auftrag | **keiner.** Arbeitsmaschine ist Fedora x86_64 (`uname`), kein macOS, keine VM oder Hardware, `sw_vers` nicht vorhanden |
| Tester | Eigentümer, 2026-12-06: **Kollegen mit Macs vorhanden, meist Apple Silicon**; ein Intel-Mac ist **nicht** bestätigt. Namen, Termine und Ergebnisse liegen noch nicht vor |
| Folge | Paketregel: Laufzeit `NOT TESTED`, öffentlicher Release `BLOCKED`, bis ein Tester das Blatt ausgefüllt hat. Wahrscheinlich ist zuerst **nur Apple Silicon** prüfbar; ohne Intel-Mac bliebe das Intel-Paket `NOT TESTED` und würde nicht angeboten (Entscheidung beim Eigentümer) |
| Vorbereitung für einen Tester | `macos-tester-checklist.md` (englisch, für externe Tester): 13 Schritte, Antwortfelder, drei lesende Terminal-Befehle (`xattr -l`, `codesign -dv`, `spctl --assess`), Abnahmeregel; verlangt ausdrücklich **kein** Abschalten von Gatekeeper |

## 2. Was ich auf Linux messen konnte (Schritt 2 bis 4, Negativtests)

| Messung | Intel | arm64 |
|---|---|---|
| Codesignatur im Mach-O (`LC_CODE_SIGNATURE`) | **keine** | vorhanden: **Ad-hoc**, vom Linker erzeugt (`flags 0x20002`), Kennung `dmengine`, 1 Blob (CodeDirectory) |
| Signatur-Integrität | – | alle **1522** Seiten (4096 Byte, SHA-256) der Programmdatei stimmen mit der CodeDirectory überein, im Staging-Ordner **und** im ZIP (0 Abweichungen); Staging-Datei bitgleich mit der Bob-Ausgabe |
| Bundle-Siegel (`Contents/_CodeSignature`) | fehlt | fehlt: das `.app` ist **nicht** als Bundle signiert, nur die arm64-Programmdatei trägt die Linker-Signatur |
| `com.apple.quarantine` an den Dateien | keine (0 Treffer) | keine (0 Treffer) |
| Unbemerkte Änderungen am Bundle durch das Staging | nur `chmod 755` der Programmdatei (Rechte sind nicht Teil der Signatur); Programmdatei bitgleich, Hashes in `SHA256SUMS.txt` | dasselbe |

Einordnung (keine Messung auf einem Mac!): Apple-Silicon-Macs verlangen für ausgeführten Code mindestens eine gültige Ad-hoc-Signatur; die arm64-Datei hat eine, und sie ist intakt. Ob macOS das `.app` ohne Bundle-Siegel **tatsächlich** startet, ist **nicht belegt**. Die Quarantäne-Markierung setzt erst der Download auf dem Mac (Browser, itch-Client oder Chat); wie sich der itch-Client dabei verhält, ist hier **nicht** gemessen.

## 3. Gatekeeper-Entscheidung (Schritte 4 bis 6)

**Entscheidung (Vorschlag, zur Bestätigung durch dich):**

1. **Kein öffentlicher macOS-Release** (`BLOCKED`), solange (a) kein Laufzeitnachweis auf einem echten Mac je Architektur vorliegt, (b) die Nutzerfreigabe-Schritte nicht auf einem aktuellen macOS bestätigt sind und (c) du nicht ausdrücklich zustimmst. Alle drei Bedingungen fehlen heute.
2. Die Mac-Builds bleiben **interner Testbuild**: weitergeben nur an benannte Tester, mit dem README (Hinweis auf fehlende Apple-Signatur, Architektur, Freigabeweg) und `macos-tester-checklist.md`.
3. **Kein** pauschales Abschalten von Gatekeeper empfehlen, kein `xattr -c/-cr`, kein `sudo`. Als Nutzerweg gilt nur der von Apple vorgesehene: macOS 15 und neuer „Open Anyway“ unter System Settings > Privacy & Security (nach einem ersten Öffnungsversuch), ältere Versionen Control-Klick > Öffnen. Das steht so im README der Staging-Ordner; **ob es auf dem aktuellen macOS genau so verläuft, ist noch nicht an einem Mac bestätigt.**
4. Beschriftung: README sagt sichtbar, dass der Build unsigniert/nicht notarisiert und nicht auf einem Mac getestet ist; für die itch-Seite braucht es denselben Hinweis (S5U-11).
5. Optional später: Developer-ID-Signierung und Notarisierung (Apple Developer Program, kostenpflichtig, **nicht** vorausgesetzt und **nicht** gekauft). Dann würde statt Linker-Signatur eine Developer-ID-Signatur mit Hardened Runtime und den Entitlements aus dem Defold-Handbuch (`allow-jit`, `allow-unsigned-executable-memory`, …) gebraucht, plus `notarytool` und `stapler` **auf einem Mac**. Das ist eine eigene Entscheidung und ein eigenes Paket.

## 4. Was für PASS fehlt

| Anforderung | Stand |
|---|---|
| Laufzeitbeleg Intel (Start über Finder, Gatekeeper, Audio, Grafik, Eingaben, Controller, Menüs, Rennen, Speichern, Beenden) | **fehlt** (`NOT TESTED`) |
| Laufzeitbeleg Apple Silicon (gleiche Liste) | **fehlt** (`NOT TESTED`) |
| Build aus dem **tatsächlichen Download-/Butler-Pfad** bezogen (nicht aus dem Staging-Ordner kopiert) | **fehlt**; der Butler-Pfad für macOS existiert noch nicht (`publish_itch.py` kennt nur Windows/Linux, S5U-11) |
| Dokumentierte Gatekeeper-Entscheidung | **vorhanden** (§3), mit deiner Bestätigung offen |

## 5. Offene Punkte und Rücknahme

* **Tester:** Kollegen mit Apple-Silicon-Macs sind vorhanden (Eigentümer). `macos-tester-checklist.md` und das ZIP `RiffRacers-Alpha-v0.2.0-alpha.1-beta-macOS-AppleSilicon.zip` (S5U-08) sind die Übergabe. Offen: Weitergabeweg des ZIP (nicht öffentlich; **kein** Upload ohne deine Freigabe), Ergebnisse, und ob ein Intel-Mac erreichbar ist. Bis Ergebnisse vorliegen, steht macOS in S5U-10/S5U-11 als `NOT PUBLISHED`.
* Bestätigung der Entscheidung in §3.
* Rücknahme: `git revert <Commit>` (nur Dokumente); keine Dateien außerhalb des Repositorys geändert.
