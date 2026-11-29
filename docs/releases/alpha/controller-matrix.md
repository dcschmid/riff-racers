# ALPHA-03 — Controller- und Eingabematrix

Stand: 2026-11-29, Baseline `a1e93c59` (Code unverändert gegenüber ALPHA-02). Status: PASS / FAIL / NOT RUN / N/A. **Eine Zeile `PASS` heißt: auf diesem Gerät mit dieser Methode bestanden — keine Zeile belegt echte Controller-Hardware.**

Prüfumgebung: Linux x86_64 (Fedora 44), Debug-Engine, privater Xvfb (Software-Rendering), Eingabe über XTest (Tastatur, Maus) und ein **virtuelles Xbox-360-Gamepad über Linux-`uinput`** (die Engine liest es über den echten Kernel-Gerätepfad und die SDL-Controller-Datenbank, also dieselbe Abbildung wie bei einem echten Xbox-Controller, aber ohne USB/Bluetooth, ohne Treiber des Herstellers und ohne Haptik). Am Rechner hängt **kein** echter Controller (`/proc/bus/input/devices`: nur Tastaturmodul und Touchpad; das Framework-Tastaturmodul meldet sich der Engine als „Gamepad 0 ohne Zuordnung“ und löst die Meldung „NO CONTROLLER MAPPING“ aus, ist aber kein Controller).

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
| Totzone (Lenkung, Gas, Bremse) und Empfindlichkeit | Linux | Einstellung + Unit | **PASS** (Logik) | `tests/controls_model.lua` (100), `tests/settings_persistence.lua`, `settings-gamepad-smoke` (Achsen); Standard Lenkung 20 %. **Gefühl an einem echten Stick: NOT RUN** |
| Fokuswechsel / Fensterfokus-Verlust | Linux | Engine | **PASS** | `intro-lifecycle-smoke` (Fokusverlust überspringt, pausierter Countdown, Fortsetzen, Retry) |
| Xbox-Controller (echt, USB/Bluetooth) | Linux | — | **NOT RUN** | kein Gerät am Rechner (E-5 offen) |
| PlayStation-Controller (echt, DualSense/DualShock) und PS-Tastenwörter | Linux | — | **NOT RUN** | kein Gerät; die PS-Beschriftungen und die Zuordnung sind nur über die SDL-Datenbank vorgesehen, nicht geprüft |
| Nintendo-/Generic-Controller | Linux | — | **NOT RUN** | kein Gerät |
| Steam Deck (Steam Input, Handheld-Auflösung) | Linux | — | **NOT RUN** | kein Gerät; keine „Verified“-Behauptung |
| Alle Eingabegeräte | **Windows** | — | **NOT RUN** | keine Windows-Hardware (E-5 offen): weder Tastatur noch Maus noch Controller noch XInput |
| Touch | alle | — | N/A | kein Touch-Bedienkonzept im Alpha-Umfang |

## 2. Aussage für Store und Beschreibung

Belegt und ankündbar: **Tastatur und Maus** (Linux; Windows ungetestet). Controller-Bedienung ist über ein virtuelles Xbox-Pad vollständig durchgespielt (Menüs, Einstellungen, Rennen, Boxen, Co-op), aber **nicht an echter Hardware geprüft**: die Alpha-Beschreibung darf Controller nicht als „unterstützt“ oder „getestet“ nennen, höchstens „Controller-Eingabe ist enthalten, an Hardware noch ungetestet“. PlayStation- und Steam-Deck-Aussagen entfallen.

## 3. Was für „NOT RUN“ nötig wäre

| Zeile | Voraussetzung |
|---|---|
| Echte Controller (Linux) | ein Xbox- und ein PlayStation-Controller am Linux-Rechner; ALPHA-03-Probes (`menu-gamepad-smoke`, `settings-gamepad-smoke`, `focus-gamepad-smoke`) lassen sich mit `--display real` an echter Hardware wiederholen, plus 10 Minuten Handtest (Menü, Rennen, Pause, Ab- und Anstecken) |
| Windows | Windows-10/11-Gerät mit dem Release-ZIP aus ALPHA-06; Tastatur, Maus, Xbox-Controller (XInput) |
| Steam Deck | Gerät, Steam-Eingabe; nicht Teil des Alpha-Umfangs |
