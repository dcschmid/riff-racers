# Fahrerauswahl und Racing Career – visuelle Überarbeitung

Die Championship-Auswahl zeigt alle zwölf registrierten Fahrer als Porträts in einem Raster aus vier Spalten und drei Reihen. Eine große Fahreransicht mit Bio, Genre-Farblicht und kurzem Bildübergang ergänzt die Auswahl. Alle fünf Schwierigkeiten und Start/Continue bleiben direkt sichtbar. Tab und Controller-Bumper springen weiterhin zwischen Bereichen.

Die Karriere zeigt persönliche Gesamtpunkte, Titel, Rennsiege und Podiumsplätze in einer klaren Hauptanzeige. Bebilderte Weltkarten enthalten den tatsächlichen Bestversuchsfahrer; fünf größere Musik-Trophäen zeigen die gewonnenen Schwierigkeiten. Weltrekorde behalten die getrennten Fahrerreferenzen für beste Punkte, beste Platzierung und Trophäe. Bei einem Schwierigkeitsfilter werden zusätzlich die fünf tatsächlichen Rennergebnisse des Bestversuchs angezeigt.

Die Weltkarte ist beim Öffnen bereits fokussiert. Ein Bestätigen öffnet die Rekorde; Hoch/Runter wechselt direkt zwischen Filtern, Weltkarten und Hauptaktionen. Die Oberfläche verwendet vorhandene Defold-GUI-, Schrift-, Fokus- und Eingabekomponenten. Karriereberechnung und Rennwertung bleiben bei den bestehenden Managern.

## Ansichten aus dem laufenden Spiel

- [Fahrerauswahl](world-championships/presentation/driver-selection.png), [Kira ausgewählt](world-championships/presentation/driver-kira.png).
- [Karriere mit echten 83 Punkten](world-championships/presentation/career-overview.png), [Weltrekorde](world-championships/presentation/career-records.png), [Schwierigkeitsfilter](world-championships/presentation/career-filter.png).
- [Neues Profil mit laufendem, nicht gewertetem Versuch](world-championships/presentation/career-empty.png).
- [Auswahl 4:3](world-championships/presentation/selection-4x3.png), [Auswahl Ultrawide](world-championships/presentation/selection-ultrawide.png), [Karriere 4:3](world-championships/presentation/career-4x3.png), [Karriere Ultrawide](world-championships/presentation/career-ultrawide.png).

Die 83 Punkte und die Warm-Up-Trophäe stammen aus dem vollständig gefahrenen nativen Metal-Test mit Imani. Das separate neue Profil enthält ausschließlich seinen tatsächlichen aktiven Versuch. Die Oberfläche zeigt keine eingesetzten Beispielpunkte.

## Assets und Erweiterbarkeit

24 transparente UI-Renders – je ein Porträt und eine Nahaufnahme pro stabiler Fahrer-ID – stammen aus den aktuell registrierten Modellen. Registrierte Ersatzmodelle bleiben als solche zugeordnet; die Modelle selbst wurden nicht geändert. Die Bilder wurden über den live verbundenen Blender-MCP in getrennten Szenen gerendert. Die vorherige Szene wurde wiederhergestellt. Aufgezeichnete Eingangs-/Ausgangsprüfsummen stehen in [career-art.json](../assets/processed/ui/career-art.json).

Die Trophäe ist seit dem 2027-01-01 ein Bild des Pokals der Metal World: [PNG](../assets/processed/ui/career-trophy.png), Herkunft in [trophies.md](trophies.md). Vorher war sie eine eigene SVG-Grafik. Das Festival-Artwork wurde lokal mit MOSS SFT erzeugt: [PNG](../assets/processed/ui/metal-career-banner.png), [Prompt, Modell und Prüfsumme](../assets/processed/ui/metal-career-banner.json). Es ist UI-Illustration; Streckengeometrie und Kollisionen werden daraus nicht abgeleitet. Die Herkunft ist in der vorhandenen lokalen Asset-Registry registriert.

Welten können optional `presentation_art` in ihrer bestehenden Championship-Konfiguration bereitstellen. Das Feld benennt einen registrierten Atlas-Eintrag; ohne dieses Feld verwendet die Karriere die reale Streckenvorschau. Es werden weiterhin ausschließlich installierte Welten angeboten. Die Übersicht enthält bis zu zehn Welten in zwei Spalten, ohne neue Meisterschaftslogik.

## Wichtige Dateien dieser Überarbeitung

Neu sind `game/ui/championship/presentation.lua`, die Karrierebausteine `overview.lua`, `detail.lua`, `trophies.lua`, `championship/art.atlas`, `tests/test_career_art.py` sowie die in den Asset-Manifesten aufgelisteten Bilder und Metadaten. Überarbeitet wurden die vier Setup-Module, `career/screen.lua`, `shell.gui`, der optionale Artwork-Adapter in `core/championship/worlds.lua`, die bestehende Championship-Konfiguration, der Auswahltest und die native Bedienprüfung. Herkunft und Lizenzen stehen in der vorhandenen Asset-Registry; die Architekturhinweise wurden angepasst.

## Tatsächlich ausgeführte Prüfungen

| Prüfung | Ergebnis |
| --- | --- |
| Vollständiges `./tools/validate` | Exit 0, 364 Lua-Dateien und 248 Python-Tests bestanden |
| Aktuelle Syntax | Alle 364 Lua-Dateien bestanden |
| Porträt-/Provenienztests | Zwei Prüfungen für kanonische IDs, Modell-/Bildprüfsummen, Bildmaße, Atlas und Artwork bestanden |
| Auswahlmodell | 111 Layout-/Navigationsprüfungen bestanden |
| Meisterschaftsregeln | 159 Prüfungen erneut bestanden |
| Native Bedienung | Tastatur/Maus in 1280×720, 1024×768 und 2560×1080; virtueller Linux-Xbox-Controller bestanden |
| Gespeicherte Karriere | Echte 83 Punkte und Trophäe mit Records, Filter und erneuter Ansicht in drei Formaten korrekt |
| Quick Race / Continue | Unabhängiges Quick Race und Wiederaufnahme mit gesperrtem Fahrer/Schwierigkeit bestanden |
| Defold-Build | 1.14.0 erfolgreich |
| Abschließender Fahr-/Eingabetest | Bestanden: regulärer Input-Smoke und drei gültige Runden mit Bullet, Boosts, Sprüngen und Landungen |
| Semgrep | 151 Python-Regeln auf den zwei geänderten/neuen Python-Dateien, keine Funde; keine Lua-Scan-Behauptung |

Der lange vollständige Validator wurde während des visuellen Feinschliffs gestartet. Die endgültige UI-Fassung wurde deshalb zusätzlich mit aktueller Syntax, UI-Suite und nativer Bedienung geprüft. Bestehende reale Fünf-Rennen-Journale und KI-Champion-Nachweise bleiben im [Meisterschaftsbericht](world-championship-delivery.md) erhalten. Ein neuer kompletter Meisterschaftsdurchlauf war für diese Präsentationsänderung nicht erforderlich.

Die abschließenden Screenshots, Logs und Prüfsummen liegen unter [presentation](world-championships/presentation/). Controller wurden über den wirklichen Defold-Linux-Treiber mit einem virtuellen Gerät geprüft; physische Hardware-Zertifizierung ist damit nicht behauptet.
