# Messwerkzeuge und Belege (Umsetzungspaket 00)

Einmalige Hilfsskripte dieses Pakets, **keine** Gates des Repositorys. Die Skripte enthalten absolute Pfade dieses Rechners (`/home/danielschmid/dev/github/riff-racers`, Scratchpad der Sitzung) und müssen für einen anderen Rechner angepasst werden.

| Datei | Zweck |
|---|---|
| `ui_baseline.py` | Rennmessung (`race`) und Menüweg (`menu`) mit RR_PERF, CPU/GPU, Latenzen, Knoten |
| `drawcalls.py` | Draw Calls aus der Engine-Profileranzeige (Bildschirmfoto, von Hand gelesen) |
| `aggregate.py` | Markdown-Tabellen aus den JSON-Dateien in `data/` |
| `transition_matrix.py` | Übergangsmatrix für 03 aus dem Kantenlisten-Inventar |
| `finish_back_probe.py` | R-01: Esc während `RACE_FINISH` (hazard) gegen Kontrolle |
| `display-guarded-chain.sh`, `display-guarded-extras.sh` | Messkette mit Anzeigewache (Bildschirm an und entsperrt) |
| `data/` | Rohdaten der gültigen Rennläufe (`R-*.json`), Menüläufe (`M-*.json`) und des Rauchlaufs (`SMOKE-b.json`) |
| `logs/` | Kettenstatus `status-chain5..12.txt` (`display_bad=1` = verworfener Versuch), Logs der Fehlschläge und Wiederholungen (Pfade durch `<repo>`/`<scratch>` ersetzt), R-01-Logs |
