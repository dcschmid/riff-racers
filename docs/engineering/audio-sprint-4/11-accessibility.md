# Sprint 4 (Audio) — Zugänglichkeit des Tons (`11-accessibility.md`)

Stand: 2026-11-27, Branch `feat/sprint4-audio-forge`. Dieses Dokument sammelt, was der Ton für Spielerinnen und Spieler tut, die ihn leiser, gar nicht oder nicht allein nutzen; **S4-35** (Audiooptionen, Persistenz, Sprint-2-Übergabe) erweitert es um die Optionen. Heute steht hier der Beitrag von **S4-32** (Menüklänge). Kennzeichnung wie in den anderen Dokumenten: **VERIFIED** = Code oder Messung genannt; `NOT TESTED` / `NOT MEASURED` / `NOT IMPLEMENTED` nach den gemeinsamen Regeln. **Gehört ist nichts.**

## 1. Zweck und Grenzen

Kein Menüklang ist ein **Pflichtsignal**: jeder hat eine sichtbare Entsprechung (§3), und das Spiel ist ohne Ton bedienbar. Dieses Dokument behauptet **nichts** über Gehörlose, Hörgeräte, Mono oder reduzierte Dynamik: das ist S4-35 (`NOT IMPLEMENTED` hier).

## 2. S4-32: was der Ton der Menüs für die Zugänglichkeit tut (VERIFIED)

| Eigenschaft | Wie | Beleg |
|---|---|---|
| **Kein dauernder Klickspam** | ein Governor (`game/core/audio/ui_cue.lua`): ein Tippen klingt, eine Wiederholung (gehaltene Richtung) höchstens alle 0,25 s und 4 dB leiser, nach 2,4 s alle 0,4 s und 6 dB leiser; eine Verweigerung höchstens alle 0,8 s; der Bildschirmwechsel höchstens alle 0,3 s | `tests/ui_cue.lua`; Engine: Halten 4,5 → 3,0 Klicks je Sekunde, Mittel −3,7 dB (`ui-audio-handoff.md` §7) |
| **Stummschaltung wirkt vollständig** | UI-Lautstärke 0, Master 0 oder ein Fenster ohne Fokus: `play_ui` startet **keine Stimme** (vorher startete es Stimmen ohne Gehör, die die Kategorie belegten) | `tests/ui_cue.lua` §8; Engine: 8 → 0 gestartete Stimmen bei UI-Lautstärke 0 |
| **Die Lautstärkevorschau stimmt** | der Klick der Vorschau (Master, UI, Umgebung) ist vom Governor ausgenommen (`exact`): er ist so laut wie die Einstellung; bei 0 ist er stumm | `tests/ui_cue.lua` §5b; Engine: Pegel 0,0 dB |
| **Ein Schritt, ein Klang** | die Fahrerwahl spielte zwei Klänge je Schritt; zwei Anforderungen innerhalb 40 ms sind ein Ereignis | `tests/ui_cue.lua` §9; Engine: `same event` |
| **Die Klänge sind kurz und leise** | `navigate` 0,16 s, die anderen 0,4 s, Spitze −12 dBFS, −26 bis −29,5 LUFS; unverändert | `ui-audio-handoff.md` §2 (Messung der Dateien, K-gewichtet) |
| **Der Rand klingt nicht** | stößt der Fokus an einen Rand, gibt es keinen Aufruf (kein Fehlerklang für „nichts passiert“) | Code: `view.move`, `focus.step` |

## 3. Jeder Menüklang hat eine sichtbare Entsprechung (VERIFIED, Code; das Spiel ist ohne Ton bedienbar)

| Klang | sichtbar | Stelle |
|---|---|---|
| `navigate` (Fokus) | der Fokus selbst: Markierung `>` am Knopf, Hervorhebung und Balken (`view.focus`, `button_style`) | `ui/common/view.lua`, `ui/common/button_style.lua` |
| `confirm` | der Antwortimpuls des Knopfes (`feedback.mark`, 120 ms) und der Wechsel des Bildschirms | `ui/common/feedback.lua` |
| `back` | der Wechsel zurück; im Dialog das Schließen | die Bildschirme |
| `disabled` (Verweigerung) | **Schütteln** des Eintrags (Streckenwahl `c.shake_at`), die Antwort `disabled` des Knopfes (`feedback.mark(..., "disabled")`), die Meldung im Eintrag (`SHELL_LOCKED`) | `ui/track_select/screen.lua`, `ui/common/feedback.lua` |
| `screen_transition` | der Bildschirm selbst | `app/flow.lua` |
| Ergebnis-Chimes und Stinger | die Anzeige des Ergebnisses, der Pokal, das Konfetti | S4-31 |

Das ist eine **Lesung des Codes**, keine Prüfung durch einen Menschen mit abgeschaltetem Ton. Die Proben der Oberfläche laufen mit dem Null-Gerät (`sound.device=null`): keine ihrer Zusicherungen hängt am Ton, die Menüs sind in der Engine ohne Gehör vollständig bedient worden (Bestehen einer Probe heißt: jeder Schritt war am Bild zu erkennen, das die Probe liest).

## 4. Offen für S4-35 (nicht Teil von S4-32)

Ein Regler „Klicks“ (aus / leise / normal) für die Menüs, reduzierte Dynamik, Mono-Verträglichkeit, Speichern und Laden der Optionen: **NOT IMPLEMENTED**. Die Nahtstelle ist `ui_cue.lua` (die Zahlen `REPEAT_DB`, `LONG_DB`, `REFUSE_GAP` als Optionen, `decide(..., muted)` als Schalter); die Persistenz gehört in die Einstellungen der Oberfläche (**Sprint 2**, nicht ungefragt).
