# ALPHA-03 — UI, Input & Accessibility QA

Datum: 2026-11-29 · Branch `demo` · Basis `a1e93c59` (ALPHA-02, gepusht). **Es wurde kein Spielcode, keine Konfiguration und kein Asset geändert**; dieses WP besteht aus Prüfläufen und Berichten.

**WP-Status: PASS mit Auflagen.** Alle Menüpfade, Pause, Einstellungen, Bestätigen/Zurück, Neustart, Verlassen, Fokus und drei Fenstergrößen sind mit Tastatur, Maus und einem virtuellen Xbox-Pad in der echten Engine bestanden (kein Fokus-Softlock, keine abgeschnittene Anzeige in 126 Layout-Fällen, 0 Überlappungen). **Nachtrag desselben Tages:** ein echter Controller (8BitDo Ultimate 2C, USB) wurde angesteckt und vom Inhaber von Hand durchgespielt: bestanden laut Inhaber ([controller-matrix.md §1b](controller-matrix.md)). **Nicht geprüft und nicht zu bewerben:** Xbox- und PlayStation-Controller, Windows, Steam Deck. **Deutsch:** der Inhaber hat entschieden, dass das Spiel in der Alpha **englisch bleibt** (kein Sprachschalter, keine Lokalisierung). Auflage: die Tastenläufe sind nur bei einem Lauf zur Zeit belegt (siehe §3), ein Fall der Pause-Matrix war einmal intermittierend rot.

Artefakte: [ui-test-protocol.md](ui-test-protocol.md) (UI-Testprotokoll) · [controller-matrix.md](controller-matrix.md) (Controller-Matrix) · Bilder und Rohdaten unter [artifacts/alpha03/](artifacts/alpha03/) · [defects.md](defects.md) Abschnitt E. Screenshots „der relevanten Fehler/Fixes“: es gab keinen Fehler mit Bildwirkung und keinen Fix; als Beleg liegen sechs Bilder der geprüften Zustände bei (Hauptmenü, Einstellungen Steuerung und Barrierefreiheit, Hilfe, Dialog, Wrong-Way-Warnung).

## 1. Abhängigkeit

ALPHA-01 und ALPHA-02: `PASS mit Auflagen`, gepusht (`a1e93c59`). E-5 (Windows- und Controller-Tester) ist weiter offen und bestimmt die Auflagen dieses WP.

## 2. Tatsächliche Änderungen

Keine am Spielcode. Neu: die Berichte unter `docs/releases/alpha/` (diese Datei, `ui-test-protocol.md`, `controller-matrix.md`, `artifacts/alpha03/`), Ergänzungen in `defects.md` und `scope-matrix.md`.

## 3. Ausgeführte Befehle und Ergebnisse

Einzelheiten je Befehl: [ui-test-protocol.md §1](ui-test-protocol.md). Kurz:

- **21 Befehle** (UI-Smokes, Layout, Pause-Matrix, Ergebnis-/Meisterschafts-/Zielruf-Proben), alle endgültig **PASS**; Layout-Audit `layout-shots --strict` über 1280×800, 1280×720, 1920×1080: 126 Fälle, 0 Befunde (abgeschnitten, Rand, zu klein, Überlappung).
- **Fehlschläge im ersten Lauf (6 Befehle):** `menu-smoke`, `settings-save-smoke` (Engine-Datei gleichzeitig überschrieben), `settings-smoke`, `driver-select-smoke`, `intro-pause-smoke` Tastatur und Pad (zeitempfindliche Tastenproben bei zwei gleichzeitigen Engines). Alle bestehen allein und nacheinander; die Pause-Matrix mit Tastatur war im ersten Einzellauf nochmals in zwei Fällen (P7, P8) rot und beim zweiten Lauf grün (26/26), die Fälle einzeln 2/2 grün. Kein Fehlschlag blieb bestehen, aber P7 bleibt als intermittierender Befund (A3-01).
- Die Voll-Validierung wurde **nicht** wiederholt: kein Code seit ALPHA-02 (`a1e93c59`) geändert; ihr Ergebnis (142 Lua-Module, 1438 Python-Tests) gilt unverändert. Die UI-Unit-Zahlen stehen im Protokoll.

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Kernnavigation vollständig per angekündigter Eingabemethode nutzbar; kein Fokus-Softlock | **erfüllt für Tastatur und Maus (Linux)**; für Controller virtuell voll durchgespielt (39 Fokusfälle, 2 × 26 Pausefälle) und an **einem echten Gerät** (8BitDo Ultimate 2C, USB, Linux) vom Inhaber von Hand bestanden; Xbox/PlayStation und Windows NOT RUN. Als „angekündigte Eingabemethode“ sind belegt: **Tastatur, Maus, ein getesteter Controller (Linux)** |
| Keine abgeschnittenen kritischen Anzeigen; DE/EN-Kernpfade ohne Platzhalter | **erfüllt**: das Spiel ist bewusst **nur Englisch** (Entscheidung des Inhabers 2026-11-29), 0 abgeschnittene Texte in 126 Fällen, 21073 Text-Passungs-Prüfungen, kein erreichbarer Platzhalter. Deutsch wird nicht angekündigt |
| Nicht durchführbare Controller-/OS-Tests explizit NOT RUN; keine entsprechende Support-Behauptung | **erfüllt**: [controller-matrix.md](controller-matrix.md) führt echte Xbox-/PlayStation-Controller, Windows und Steam Deck als NOT RUN und formuliert, was die Beschreibung nicht sagen darf |

## 4b. Nachtrag: echter Controller und Entscheidung zur Sprache

- **Controller:** am Rechner hängt seit 18:38 ein 8BitDo Ultimate 2C. Erkennung mit SDL-Zuordnung und Ruhezustand (kein Drift) gemessen; geführter Handtest durch den Inhaber (7 Schritte) bestanden, Details und Grenzen in [controller-matrix.md §1b](controller-matrix.md).
- **Sprache:** der Inhaber hat entschieden, dass das Spiel englisch bleibt. Damit ist D-02 keine offene Lücke mehr, sondern eine Festlegung (E-8): Alpha nur Englisch.
- **Nebenbefund A3-07:** der Start mit `racing.project_arg` und abweichendem Fenstermodus löst den eingebauten Neustart in den Vollbildmodus aus und schreibt dabei zwei Skriptfehler ins Log (siehe `defects.md`).
- Die dabei angelegten Test-Profile (`alpha03-realpad*`, `a3v*`) habe ich wieder gelöscht.

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Menüs und Rennen von Hand mit Tastatur/Maus bedienen | **NOT RUN** (kein Mensch am Gerät; Skriptläufe) |
| Echter Controller (8BitDo Ultimate 2C, USB, Linux): Menüs, Einstellungen, Rennen, Pause, Retry, An-/Abstecken, Stickgefühl | **PASS laut Inhaber** (7 Schritte, keine Auffälligkeit); Erkennung und Ruhezustand von mir gemessen; Eingaben und Hot-Plug nicht aufgezeichnet |
| Echter Xbox-/PlayStation-Controller | **NOT RUN** |
| Windows (Tastatur, Maus, Controller, Fenster/Vollbild) | **NOT RUN** |
| 2560×1440, 2560×1600, 4:3, Ultrawide, Steam Deck | **NOT RUN** |
| Lesbarkeit des HUD über wechselndem 3D-Hintergrund durch einen Menschen; Farbfehlsichtigkeit | **NOT RUN** (die Kontrastmessung im Rennbild ist nicht belastbar, Sprint 2 S-13) |
| Screenreader, Untertitel, Menü-Textgröße | N/A (nicht implementiert) |

## 6. Verbleibende Risiken und Folgeaufgaben

- **Controller nur an einem Gerät geprüft (B-04):** ein 8BitDo Ultimate 2C unter Linux (vom Inhaber von Hand, ohne Aufzeichnung der Eingaben); alles andere (Xbox, PlayStation, Bluetooth, Windows/XInput) nur über das virtuelle `uinput`-Pad. Die Beschreibung darf nur „getestet mit einem 8BitDo Ultimate 2C unter Linux“ sagen.
- **Windows ungeprüft (B-02):** Fenster-/Vollbildverhalten, Eingabe und Pfade unter Windows sind NOT RUN.
- **Nur Englisch (Entscheidung E-8):** Store, Menüs und Marketing konsistent halten (ALPHA-08); keine Lokalisierungsaussage.
- **Intermittierend verlorenes Bestätigen im Pause-Dialog (A3-01, P3):** einmal in vier Läufen sichtbar, unter Last; keine Wirkung außer einem erneuten Tippen.
- **HUD-Kontrast im Rennbild nicht messbar (A3-04):** menschliche Sichtprüfung (z. B. in ALPHA-09 beim Aufnehmen der Screenshots) nötig.
- **Titel „Demo v…“** bis ALPHA-06 (E-3).
- **QA-Praxis:** Tastenproben nur nacheinander laufen lassen; mehrere gleichzeitige `./tools/defold`-Aufrufe überschreiben sich (A2-09).

Folgeaufgaben: E-5 für Windows klären (Controller teilweise erledigt: ein Gerät unter Linux); die Controller-Proben bei Bedarf mit einem Xbox- oder PlayStation-Controller wiederholen; ALPHA-04 (Audio und FX) kann beginnen.

## 7. Commit-Referenz

Basis `a1e93c59`. Die Berichte stehen im Commit dieses WP (`git log --oneline -3`); kein Code betroffen, Rollback mit `git revert <Commit>`.
