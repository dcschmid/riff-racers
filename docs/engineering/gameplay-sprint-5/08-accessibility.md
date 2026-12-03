# Sprint 5 — Information ohne Ton und Farbe (`08-accessibility.md`)

Stand: 2026-12-03, angelegt mit S5-17 (die Datei steht im Auftrag und existierte nicht). Dieses Dokument hält nur fest, **wie die Reifen- und Boxenhinweise ohne Ton und ohne Farbe verständlich sind**. Die Gestaltung (Größe, Farbe, Kontrast, Platz) gehört der UI-Arbeit (`docs/engineering/ui-ux-sprint-2/`); Sprint 5 ändert daran nichts. Weitere Pakete tragen ihre Abschnitte hier ein.

## 1. S5-17: Reifenwahl vor dem Rennen und Pit-Empfehlungen

| Information | Wo sie steht (Worte) | Zusätzlich (nicht allein tragend) | Ton? |
|---|---|---|---|
| Welche Sorte empfohlen ist | Panel am Gitter: Karte mit `RECOMMENDED`, die gewählte mit `SELECTED`, Zeile mit dem Grund (`reason`, z. B. `RAIN LIKELY early`) und `~ ESTIMATE` oder `~ UNSURE` | Hervorhebung der Karte | keiner |
| Wie viel Grip jede Sorte erwartet | Zahl in Punkten unter der besten Sorte (`BEST GRIP` bei 0) | – | keiner |
| Dass die Wahl bei GO gesperrt ist | Wort `LOCKS AT GO`, Wort `START RACE` | – | keiner |
| Pit-Empfehlung im Rennen | Text der Meldung: `TYRE DAMAGE - PIT ADVISED`, `RAIN TYRES RECOMMENDED`, `PIT RECOMMENDED`, `TYRES WORN`, `TYRE DAMAGE`, `STAY OUT - FINAL LAP` | Gelb (`PLAN`) oder eindringlich (`NOW`) | **keiner**: der Berater sendet kein Ereignis (Gate `tests/pit_advice.lua`, Abschnitt 6) |
| Dringlichkeit | in den Worten: `PIT RECOMMENDED` und `TYRE DAMAGE - PIT ADVISED` (`NOW`) gegen `TYRES WORN` und `TYRE DAMAGE` (`PLAN`); jede Meldung hat einen eigenen Text | Farbe (`warn` und `hot` im HUD-Modell) | keiner |
| Dass ein Stopp freiwillig ist | Kicker `OPTIONAL` über der Meldung, Kicker `ADVICE` bei `STAY OUT - FINAL LAP`; kein Befehlswort (`MUST`, `REQUIRED`, `MANDATORY`, `HAVE TO`: Gate `tests/hud_tactics.lua`) | – | keiner |
| Welche Taste | Zeile `<TASTE>: PIT` mit dem Wort der gebundenen Taste (auch am Gamepad) | – | keiner |
| Was aufgelegt wird | in der Gasse `NEXT SET <SORTE>` und `<TASTE>: CHANGE SET`; im Service `FITTING <SORTE>` | – | Service-Ton gehört `docs/engineering/gameplay-sprint-4/` |
| Warum | Datenfeld `reason` (`road`, `wear`, `damage`) und `compound` an der Meldung, **noch nicht** vom HUD gezeichnet (frei für Sprint 2) | – | – |

Belege: `tests/hud_tactics.lua` (162 Prüfungen: Kicker, Hinweis, Wortlaut, keine Befehle, Flackern), `tests/ui_text_fit.lua` (jede feste Zeile passt in ihre Spalte bei 18 Einheiten), `tests/pit_advice.lua` Abschnitt 2 (jede Meldung ist ein Text in Großbuchstaben von mindestens 8 Zeichen, jede ist eine eigene) und Abschnitt 6 (kein Ereignis).

**Grenzen (NOT TESTED):** kein Screenreader, keine Prüfung mit simulierter Farbfehlsichtigkeit und kein Blick auf das Bild der Meldung in der Engine in diesem Paket; die Aussage „ohne Ton und Farbe verständlich“ gilt für den Text, den das HUD-Modell liefert (O-70).
