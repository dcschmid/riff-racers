# ALPHA-09 — Gameplay Media & Release Communication

Datum: 2026-11-30 · Branch `demo` · Basis `9a5c3666` (ALPHA-08 und Folgearbeiten, gepusht). **Am Spiel nichts geändert; nichts veröffentlicht oder hochgeladen; das Website-Repository `riff-racers-website` wurde nicht angefasst.** Neu ist ein Aufnahmewerkzeug (`tools/release/media_capture.py`).

**WP-Status: PASS mit Auflagen.** Echte Bilder, ein Teaser, ein Devlog-Entwurf und Ankündigungsentwürfe liegen vor; die Store-Seite ist mit Bildern, Cover und Reihenfolge vervollständigt. **Auflagen:** (1) die Bilder von vier Strecken und vom Zielablauf kommen aus der **Entwicklungs-Engine** (gleicher Inhalt, offen gekennzeichnet), nur Menüs und Iron Chorus aus der Release-Engine des Kandidaten; (2) der **Ton des Teasers** ist der Spielton, der Soundtrack ist als Ganzes nicht abgehört — **der Inhaber hat am 2026-11-30 die Fassung mit Ton gewählt** (die stumme Fassung bleibt in Reserve); (3) Links sind Platzhalter, bis der Inhaber die Seite bestätigt; (4) die KI-Angabe und „What comes next“ im Devlog schreibt der Inhaber.

Artefakte: [media/](media/) (`README.md`, `shotlist.md`, `shotlist.generated.md`, `shots.json`, `screenshots/` 39 JPEGs, `cover-630x500.jpg`, `curate.py`, `teaser/`, `drafts/`) · [itch-store-page.md](itch-store-page.md) (Bilder, Reihenfolge, Teaser) · [defects.md](defects.md) Abschnitt L. Die Videos liegen unter `build/alpha09/teaser/` (nicht in Git).

## 1. Abhängigkeit

ALPHA-06 (Release-Kandidat `dcc468cd`, `0.1.0-alpha.1+rc.1`) und ALPHA-08 (Store-Entwurf) liegen vor. Der Kandidat ist nicht die finale Fassung (Neubau nach ALPHA-14/15); Bilder mit geänderter Oberfläche sind danach zu wiederholen.

## 2. Tatsächliche Änderungen

| Änderung | Datei |
|---|---|
| Aufnahmewerkzeug: Screenshots (`gamescopectl screenshot`) und Video (PipeWire-Strom des Compositors per GStreamer, Spielton als OpenAL-Wave-Datei, nichts über Lautsprecher) für Release- und Entwicklungs-Engine unter `gamescope --backend headless` | `tools/release/media_capture.py` |
| 39 echte Bilder, Auswahl- und Umwandlungsskript, Manifest mit Hashes, Alt-Texten, Quelle und Build je Bild, Shotlist | `docs/releases/alpha/media/` |
| Teaser: Schnitt-Skript, README mit Hashes, Poster; Videos außerhalb von Git | `media/teaser/` |
| Devlog-Entwurf (Astro-Frontmatter nach den Konventionen der Website, `publish: draft`), Ankündigungen (itch.io, LinkedIn, Kurzpost, Community-Post) | `media/drafts/` |
| Store-Entwurf: Bildreihenfolge, Cover, Teaser; Checkliste §6 | `itch-store-page.md`, `itch-metadata-checklist.md` |
| Test: Bilder, Hashes, Alt-Texte, Engine-Angabe, keine Konzept-/Key-Art-Bilder, keine erfundenen Links in den Entwürfen | `tests/test_releases.py` (16 Tests) |

## 3. Ausgeführte Befehle und Ergebnisse

| Befehl / Prüfung | Ergebnis |
|---|---|
| `media_capture.py --engine dev` für fünf Strecken × zwei Saaten, 1920×1080, je 76 s, Bild alle 3 s (Video für Saat 731) | 10 Läufe, 11 GB Rohdaten unter `build/alpha09/`; Videoausrichtung Ton/Bild: Motorstart 0,075 s nach Videostart |
| `media_capture.py --engine release` gegen das ZIP-Bundle des Kandidaten (frisches Profil, echte Tasten): Titel, Menü, Streckenwahl, Schwierigkeit, Intro, Startaufstellung mit Wetter, GO!, Fahren, Pause, Meisterschaft, Fahrerwahl, Karriere, Einstellungen | 5 Läufe, alle Menüs bis zum Rennen wie vorgesehen; Fahrbilder mit HUD (Boxenempfehlung bei Reifenschaden) |
| `media_capture.py --engine dev … --difficulty warm_up` bis ins Ziel und durch die Ergebnisse | Podium, Ergebnistabelle, Riff-Rewind-Angebot, Wiedergabe und „Save these highlights?“ aufgenommen (3 Läufe, der Autopilot wurde Vierter) |
| `curate.py` | 39 Bilder (19 Spielbilder von allen fünf Strecken, 20 Menü-/Release-/Ziel-Bilder), 11,5 MiB, Hashes im Manifest |
| `make_teaser.py` | 44,6 s, 1920×1080 bei 60 fps, H.264/AAC, −16,8 LUFS, Spitze −1,2 dBFS; Einzelbilder des Titels, der sechs Clips und der Endkarte geprüft (Beschriftung außerhalb des HUD) |
| Human-Writing-Linter auf Devlog und Ankündigungen (EN) | keine Mustertreffer; nur Wiederholungshinweise (Frontmatter, „on the page“, Produktnamen) |
| `tests.test_releases` | **PASS** (16 Tests) |

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Echte, repräsentative Screenshots; Trailer vorhanden oder genehmigt verschoben | **erfüllt:** 39 echte Bilder (alle fünf Strecken, Rennen, HUD, Fahrer/Karts, Wetter, Effekte, Zielablauf, Menüs), Teaser vorhanden. Herkunft je Bild offen angegeben (Release- oder Entwicklungs-Engine) |
| Texte stimmen mit dem Release-Scope überein, Link erst nach Bestätigung | **erfüllt:** Texte aus Scope, Known Issues und Testbericht; Links sind Platzhalter (`[ITCH_URL]`), im Teaser steht keine URL |
| Astro-Repo nur mit Zugriff und nach dessen Konventionen, sonst Markdown-Entwurf | **Markdown-Entwurf:** Frontmatter und Figure-Syntax der bestehenden Devlog-Beiträge, `publish: draft`; das Website-Repository wurde **nicht** bearbeitet (eigene Inhaltsablage, Bildpipeline und Tests) |

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Alle 39 Bilder in voller Größe einzeln angesehen | **NOT RUN** (Kontaktbögen aller Aufnahmen und der Auswahl angesehen; jedes gewählte Bild in der Auswahl-Übersicht) |
| **Teaser anhören und ansehen** (Ton, Schnitte, Lesbarkeit der Texte) | **NOT RUN** (ich kann nicht hören; geprüft: Dauer, Pegel, nicht stumm, Einzelbilder; der Inhaber sieht und hört ihn) |
| Teaser auf itch.io, LinkedIn oder anderen Plattformen abspielen | **NOT RUN** (nichts hochgeladen) |
| Devlog in der Astro-Website bauen | **NOT RUN** (Website-Repository nicht angefasst) |
| Ankündigungen posten | **NOT RUN** (nur Entwürfe, auf Wunsch des WP) |

## 6. Verbleibende Risiken

- **Entwicklungs-Engine statt Release-Engine** für vier Strecken und den Zielablauf (A9-01); optisch gleich, aber kein Beleg, dass die Release-Engine diese Szenen identisch zeigt. Nach dem Neubau die geänderten Bilder wiederholen.
- **Teaser-Ton ungehört** (A9-03); Wahl der Fassung beim Inhaber.
- **Devlog und Posts enthalten Aussagen in der Ich-Form des Inhabers** (Tests der Builds auf Linux und Windows 11, Controller); sie stützen sich auf dessen Angaben und die Testberichte; „How AI was used“ und „What comes next“ sind seine.
- **Kein Beweis der Wirkung:** Reichweite und Annahme der Texte sind nicht prüfbar.
- **Videodateien liegen nur lokal** (65 MB je Datei); ohne Sicherung gehen sie mit `build/` verloren (das Skript erzeugt sie neu, solange die Rohaufnahmen existieren).

## 7. Folgeaufgaben

1. **Inhaber:** Bilder, Cover und Teaser ansehen/anhören; Fassung mit oder ohne Ton; Devlog-Abschnitte „How AI was used“ und „What comes next“; Link bestätigen und in die Entwürfe einsetzen; Veröffentlichung nach eigener Entscheidung.
2. **Nach dem finalen Neubau:** Settings-/Credits-Bilder und alles mit geänderter Oberfläche aus der Release-Engine neu aufnehmen (`media_capture.py --engine release`), `curate.py` ausführen, Hashes erneuern; Dateinamen und Prüfsummen in den Store-Dateien nachziehen.
3. ALPHA-10 beginne ich erst auf Anweisung.

## 8. Commit-Referenz

Basis `9a5c3666`; der Commit dieses WP enthält Werkzeug, Medienordner (ohne Videos), Entwürfe, Test und Berichte (`git log --oneline -3`). Rollback mit `git revert <Commit>`.
