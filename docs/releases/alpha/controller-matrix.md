# ALPHA-03 — Controller- und Eingabematrix

Stand: 2026-11-29, Baseline `a1e93c59` (Code unverändert gegenüber ALPHA-02). Status: PASS / FAIL / NOT RUN / N/A. **Eine Zeile `PASS` heißt: auf diesem Gerät mit dieser Methode bestanden — keine Zeile belegt echte Controller-Hardware.**

Prüfumgebung: Linux x86_64 (Fedora 44), Debug-Engine, privater Xvfb (Software-Rendering), Eingabe über XTest (Tastatur, Maus) und ein **virtuelles Xbox-360-Gamepad über Linux-`uinput`** (die Engine liest es über den echten Kernel-Gerätepfad und die SDL-Controller-Datenbank, also dieselbe Abbildung wie bei einem echten Xbox-Controller, aber ohne USB/Bluetooth, ohne Treiber des Herstellers und ohne Haptik). Beim ersten Durchgang hing kein echter Controller am Rechner (nur Tastaturmodul und Touchpad; das Framework-Tastaturmodul meldet sich der Engine als „Gamepad ohne Zuordnung“ und löst die Meldung „NO CONTROLLER MAPPING“ aus, ist aber kein Controller). **Nachtrag 2026-11-29 18:38:** ein **8BitDo Ultimate 2C Wireless Controller** (USB, `2dc8:310a`, SDL-GUID `03000000c82d00000a31000014010000`) wurde angesteckt und vom Inhaber von Hand durchgespielt (§1b).

## 1. Matrix

| Gerät / Pfad | Plattform | Methode | Status | Beleg |
|---|---|---|---|---|
| Tastatur: Menüs, Pause, Einstellungen, Rennen, Ergebnisse | Linux | XTest | **PASS** | `menu-smoke`, `menu-entry-smoke`, `settings-smoke`, `settings-save-smoke`, `input-smoke` (ALPHA-02), `track-select-smoke`, `driver-select-smoke`, `pre-race-smoke`, `pre-race-view-smoke`, `intro-pause-smoke --devices keyboard` (26 Fälle), `results-standings-smoke`, `championship-overview-smoke`, `finish-call-smoke` |
| Tastatur: Tasten frei belegen, Konflikt-Dialog, Zurücksetzen | Linux | XTest | **PASS** | `settings-smoke` (Controls/Keyboard), `settings-save-smoke`, `tests/settings_persistence.lua` (2111 Prüfungen, Validierung) |
| Maus / Zeiger in Menüs (Klick, Doppelklick, Hover, Rad) | Linux | XTest | **PASS** | `driver-select-smoke` (mouse), `track-select-smoke` (mouse), `pre-race-view-smoke` (click-rain), `championship-overview-smoke` (mouse), `settings-gamepad-smoke` (Maus und Rad) |
| Virtuelles Xbox-Pad: Menüs, Pause, Einstellungen, Credits, Beenden | Linux | `uinput` | **PASS** | `menu-gamepad-smoke` („real Linux driver, A/B/Start, D-pad, stick axes, world/track, race pause/return, confirmations, nested Controls/Settings, credits bumpers, disconnect and QUIT by controller“) |
| Virtuelles Pad: Fokusmodell, Wiederholung, Doppeltipp-Schutz | Linux | `uinput` | **PASS** | `focus-gamepad-smoke` (39 Fälle), `intro-pause-smoke --devices pad` (26 Fälle), `driver-select-smoke` (pad), `track-select-smoke` (pad) |
| Virtuelles Pad: Einstellungen, Belegung, Konflikt, Zurücksetzen, Achsen | Linux | `uinput` | **PASS** | `settings-gamepad-smoke` (native Xbox-Belegung, Achsen, Capture/Konflikt, Reset, Disconnect/Reconnect, Geräte-Hinweise; 283 Knoten) |
| Virtuelles Pad: Rennen und Boxenstopp | Linux | `uinput` | **PASS** | `pit-gamepad-probe` (ALPHA-02), `coop-smoke` (zwei Pads, Tastatur+Pad) |
| Hotplug / Disconnect / Reconnect im Menü und im Rennen (virtuell) | Linux | `uinput` | **PASS** | `menu-gamepad-smoke` (disconnect), `settings-gamepad-smoke` (disconnect/reconnect, Hinweise), `coop-smoke` (Hot-Plug, Pause-Besitz, Reconnect), `intro-pause-smoke` C6 (Pad-Reconnect im Countdown) |
| Totzone (Lenkung, Gas, Bremse) und Empfindlichkeit | Linux | Einstellung + Unit + Hardware | **PASS** (Logik); Ruhezustand des 8BitDo gemessen, Gefühl laut Inhaber ohne Auffälligkeit | `tests/controls_model.lua` (100), `tests/settings_persistence.lua`, `settings-gamepad-smoke` (Achsen); Standard Lenkung 20 %. Ruhezustand echter Sticks: alle Achsen 0, Trigger −32767, keine Ereignisse in 3 s (kein Drift) |
| Fokuswechsel / Fensterfokus-Verlust | Linux | Engine | **PASS** | `intro-lifecycle-smoke` (Fokusverlust überspringt, pausierter Countdown, Fortsetzen, Retry) |
| 8BitDo Ultimate 2C (echt, USB), Handtest durch den Inhaber | Linux | Hand | **PASS (laut Inhaber)** | §1b; Erkennung und Ruhezustand von mir gemessen, die Bedienung selbst nur vom Inhaber beurteilt |
| Xbox-Controller (echt, USB/Bluetooth) | Linux | — | **NOT RUN** | kein Xbox-Gerät; der 8BitDo ist ein anderes Gerät mit eigener Zuordnung |
| PlayStation-Controller (echt, DualSense/DualShock) und PS-Tastenwörter | Linux | — | **NOT RUN** | kein Gerät; die PS-Beschriftungen und die Zuordnung sind nur über die SDL-Datenbank vorgesehen, nicht geprüft |
| Nintendo-/Generic-Controller | Linux | — | **NOT RUN** | kein Gerät |
| Steam Deck (Steam Input, Handheld-Auflösung) | Linux | — | **NOT RUN** | kein Gerät; keine „Verified“-Behauptung |
| Alle Eingabegeräte | **Windows** | — | **NOT RUN** | keine Windows-Hardware (E-5, Windows-Teil offen): weder Tastatur noch Maus noch Controller noch XInput |
| Touch | alle | — | N/A | kein Touch-Bedienkonzept im Alpha-Umfang |

## 1b. Handtest mit dem echten 8BitDo Ultimate 2C (Linux, USB)

| | |
|---|---|
| Gerät | 8BitDo Ultimate 2C Wireless Controller, per USB (`usb-8BitDo_8BitDo_Ultimate_2C_Wireless_Controller`, `/dev/input/js0`, 8 Tasten, 8 Achsen), Linux-Kernel-Treiber, keine Herstellersoftware |
| Gemessen (von mir) | Die Engine meldet `Gamepad 0 '8BitDo Ultimate 2C Wireless Controller' guid=03000000c82d00000a31000014010000` **ohne** die Warnung „No gamepad map found“: die eingebaute SDL-Zuordnung greift (das Framework-Tastaturmodul dagegen meldet sie). Ruhezustand: Sticks 0, Trigger −32767 (Ruhelage), 0 Ereignisse in 3 s, also kein Drift |
| Ablauf | geführt, 7 Schritte, vom Inhaber ohne Tastatur ausgeführt: Intro überspringen (B), Titel (A), Hauptmenü mit D-Pad und linkem Stick, Bestätigen/Zurück, Einstellungen öffnen/ändern/verlassen, Schnelles Rennen (Strecke, Schwierigkeit, Fahrer), Lenken, Gas/Bremse (Trigger), Drift/Boost, Pause (Start), Fortsetzen, Retry bestätigen, **USB ab- und wieder einstecken**, Rennen verlassen oder beenden |
| Ergebnis | **„Fertig, das passt“ (Inhaber, 2026-11-29)**: keine Auffälligkeit gemeldet (keine verzögerten oder falsch belegten Tasten, kein Stickdrift, kein Ruckeln) |
| Was das Protokoll belegt | Das Spiel lief auf dem echten Display mit dem Pad; nach dem Start zeigte das Log **keinen** Skriptfehler in der laufenden Sitzung; der menschliche Fahrer löste dreimal die Boxenanforderung aus und nahm sie wieder zurück (`RIFF_PIT … PIT_REQUESTED` / `cancelled`, Zweitdruck bricht ab, wie vorgesehen). **Nicht belegt:** eine Aufzeichnung der einzelnen Eingaben und des Hot-Plugs — die Eingabeprotokollierung (`racing.menu_probe`) ging beim Neustart des Spiels in den Vollbildmodus verloren (siehe A3-07), und die Engine protokolliert An- und Abstecken nicht. Die Aussage „Menü, Rennen, Pause, Hot-Plug ohne Auffälligkeit“ beruht deshalb allein auf dem Urteil des Inhabers |
| Grenzen | genau ein Gerätetyp, ein Betriebssystem, kein Bluetooth, keine Tasten-/Latenzmessung, kein Windows (XInput), kein Xbox- oder PlayStation-Controller |

## 2. Aussage für Store und Beschreibung

Belegt und ankündbar: **Tastatur und Maus** (Linux) sowie **ein Controller-Handtest unter Linux** mit dem 8BitDo Ultimate 2C (USB), bestanden laut Inhaber. Erlaubte Formulierung: „Controller-Unterstützung (getestet mit einem 8BitDo Ultimate 2C unter Linux; weitere Controller und Windows ungetestet)“. **Nicht** erlaubt: „Xbox- und PlayStation-Controller unterstützt“, „Steam Deck“, jede Windows-Controller-Aussage, „Plug and Play mit allen Controllern“. Die übrige Controller-Bedienung (Xbox-Layout) ist über das virtuelle Pad vollständig durchgespielt, aber nicht an Xbox-/PlayStation-Hardware geprüft.

## 3. Was für „NOT RUN“ nötig wäre

| Zeile | Voraussetzung |
|---|---|
| Weitere echte Controller (Linux) | ein Xbox- und ein PlayStation-Controller am Linux-Rechner; ALPHA-03-Probes (`menu-gamepad-smoke`, `settings-gamepad-smoke`, `focus-gamepad-smoke`) lassen sich mit `--display real` an echter Hardware wiederholen, plus 10 Minuten Handtest (Menü, Rennen, Pause, Ab- und Anstecken) |
| Windows | Windows-10/11-Gerät mit dem Release-ZIP aus ALPHA-06; Tastatur, Maus, Xbox-Controller (XInput) |
| Steam Deck | Gerät, Steam-Eingabe; nicht Teil des Alpha-Umfangs |
