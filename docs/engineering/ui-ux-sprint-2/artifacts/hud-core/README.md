# Paket 09 — Belege des Core-HUD (Stand 2026-11-15, mit Nachbesserung)

Auswertung: [../../08-hud-improvements.md](../../08-hud-improvements.md) Teil B. Alles hier ist Rohausgabe oder Werkzeug; die Bilder liegen in `../../screenshots/package-09/`.

| Datei | Inhalt |
|---|---|
| `layout-before.txt` | Zusammenfassungen des Layout-Audits (`./tools/defold layout-shots`) am unveränderten HUD (Stand `6fc2daf`): `hud_race`, `hud_core_*`, `hud_pit`, `hud_grid`, `hud_finish` in 1280×800, 1280×720, 1920×1080 |
| `layout-after2.txt` | dasselbe am Endstand (`a2b7e22`), dazu `hud_grid_s90/s110/s120`; **die Fälle `hud_grid_s90` und `hud_grid_s120` bei 1280×800 darin sind ungültig** (der Bildschirm war gesperrt, Pixelwerte „unlocated“) und stehen gültig in `layout-after2-grid-800.txt` |
| `layout-after2-grid-800.txt`, `layout-before-grid.txt` | die Startaufstellungsfälle bei 1280×800 einzeln wiederholt; `hud_grid_s90` bei 1280×720 am Vorher-Stand (zeigt, dass die 21 „tight“-Texte bei HUD SCALE 90 % schon vorher bestanden) |
| `line-before-800.txt`, `line-before-1280x800.json` | Fahrlinienmessung am unveränderten HUD, 1280×800, fünf Strecken, mit den damaligen Kandidatenboxen (`MM_UP50`, `MM_S75`, `MM_R`, …); der 1280×720-Teil dieses Laufs wurde durch eine Dateiänderung mitten im Lauf abgebrochen und nicht verwendet |
| `line-first-fix.txt`, `line-first-fix-*.json` | Fahrlinienmessung der ersten Fassung (`6de4e66`), beide Größen |
| `line-final-1280x800.json`, `line-final-1280x720.json` | Fahrlinienmessung am Endstand (Autoplay): Boxen `TL`, `TR`, `BL` (tatsächlich), `BL_MAX` (fest), `BR`, `MM`, `MM_R100`, `MM_OLD` auf denselben Bildern |
| `line-novice-1280x800.json`, `line-expert-1280x800.json` | dasselbe mit den KI-Profilen `novice` und `expert` des Rundenzeit-Fixtures (`RIFF_LINE_DRIVER=lap:<Profil>`, das Feld steht) |
| `ab-run1.json` … `ab-run4.json`, `ab-run*-log.txt`, `hud_ab.py` | Frametime-Messreihen 1–4 (B7) und das Skript dazu; Reihe 4 enthält die HUD-Lua-Zeit (`hud_cost_us`) |

Nachstellen: `./tools/defold layout-shots --cases hud_core_long,hud_core_final,hud_core_first,hud_grid,hud_grid_s90,hud_grid_s110,hud_grid_s120 --sizes 1280x800,1280x720,1920x1080`,
`./tools/defold hud-line-audit --sizes 1280x800,1280x720` (`RIFF_LINE_DRIVER=lap:novice` für einen anderen Fahrstil; **nie zwei Läufe gleichzeitig starten**: `xvfb-run -a` kann dieselbe Anzeige vergeben),
`python3 docs/engineering/ui-ux-sprint-2/artifacts/hud-core/hud_ab.py --out build/evidence/hud-ab/<name> --variants c_before,c_after,c_after2 --rounds 4` (braucht die Archive aus `./tools/defold build --output <Verzeichnis>`: `build/pkg09-cost-before` mit `git checkout a6167e8 -- game/ui/hud`, `-cost-after` mit `6de4e66`, `-cost-after2` am Endstand; der Pfad der Anzeigewache in `GUARD` ist rechnerspezifisch und muss angepasst werden).
