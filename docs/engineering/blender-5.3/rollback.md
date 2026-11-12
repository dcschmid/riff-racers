# Rollback (Phase I) — reproduzierbar

Stand: 2026-11-11 (Abend, nach FR-1…FR-7). Alles, was dieser Sprint auf der Maschine oder im Repository geändert hat, ist hier aufgelistet und einzeln umkehrbar. **Nichts Produktives wurde ohne Sicherung überschrieben**; die zu Sprintbeginn laufende Live-Session (PID 1771272, Port 9876) wurde vom Sprint nie angefasst (sie wurde später um 17:40:13 sauber beendet, siehe `blender-upgrade.md` §4).

## 1. Was geändert wurde (vollständig)

| Wo | Änderung | Vorher |
|---|---|---|
| `~/.local/opt/` | **neu:** `blender-5.3.0-linux-x64/`; **entfernt auf Wunsch des Owners:** `blender-5.2.2-linux-x64/` und `blender-5.2.4-linux-x64/` | `blender-5.2.2-linux-x64/` (nicht mehr vorhanden, re-downloadbar) |
| `~/.local/bin/` | Symlinks: `blender`, `blender-5.3` → 5.3.0; `blender-5.2`, `blender-5.2.2` entfernt | `blender` → 5.2.2 |
| `~/.local/bin/blender` | → `…/blender-5.3.0-linux-x64/blender` (Owner-Wunsch nach dem Sprint) | Ziel: `/home/danielschmid/.local/opt/blender-5.2.2-linux-x64/blender` (nur noch als Pfadangabe in `…/backup/bin/blender.symlink-target`; die Installation existiert nicht mehr) |
| `~/.config/blender/5.3/` | **neu:** `scripts/addons/blender_mcp.py` (am Nachmittag die produktive 2.2.0-Datei sha256 `b4c17eb8…`, **am Abend ersetzt durch die 2.2.7-Datei** sha256 `a7b3873a…`), der von Blender selbst erzeugte Erweiterungs-Cache und `config/userpref.blend` (seit 17:40, von Blender geschrieben) | Verzeichnis existierte nicht |
| `~/.config/blender/5.2/` | Add-on, Bookmarks, Recent-Files **unverändert**; von Blender selbst geändert: `config/userpref.blend` (17:40:12 — Speichern beim Beenden der Live-Session, nicht durch Sprint-Läufe) und der generierte Cache `extensions/.cache/compat.dat` | Sicherung in `backup/blender-5.2-config/` |
| `~/.cache/blender-upgrade-sprint-20261111/` | **neu:** `backup/` (Sicherung), `dl/` (Tarballs + Prüfsummen), `mcp/` (PyPI-Wheels 2.2.0/2.2.7, entpackt, nie ausgeführt) | — |
| MCP-/Agent-Konfiguration | **Abend (FR-2, nach Freigabe):** Pin `mcp-for-blender@2.2.0` → `@2.2.7` in `~/.local/bin/codex-private`, `~/.local/share/frontend-ai-stack/mcp/private-blender.json` und `~/.omp/profiles/private/agent/mcp.json` (nur der Blender-Eintrag); unverändert: `claude-private`, `omp-private`, `~/.codex/config.toml`, alle Working-Profile | Sicherung `…/backup/` (Wrapper, `private-blender.json`, OMP-Profil) |
| Stack-Repo `dev-setup/frontend-ai-optimized-stack` | Commit `dea04a3` (v3.15.1), am 2026-11-12 nach `origin/main` **gepusht** (Fast-Forward, `f0851a0..dea04a3`); der lokale Branch `blender-mcp-2.2.7` ist gelöscht | `main @ f0851a0` |
| Repository: Pipeline-Patch (FR-7) | `tools/blender/circuit_chunks.py` (Commit `5796a91`; Kopie des Patches in `patches/0001-…`; am Nachmittag mit `c55a3b5` angewendet und mit `7b1bbd4` zurückgenommen, am Abend wieder angewendet) und die fünf neu gebauten Strecken (Commit `98f5a5d`, 110 GLBs + 5 Manifeste) | Stand von `main` (5.2.0-LTS-Build) |
| Repository: Versionsangaben (FR-5) | Commit `6709327` (AGENTS.md, CLAUDE.md, README.md, normative Docs, `docs/defold-mcp.md`) | Stand von `main` |
| Defold-MCP-Cache (FR-5) | `~/.cache/defold-mcp/engine/1.14.1/` und `refdoc/1.14.1/` ergänzt (`doctor.sh --setup`); `bob/1.14.1/` war schon vorhanden | nur 1.14.0 (und bob 1.14.1) |
| Gltfpack (FR-3) | `~/.cache/blender-upgrade-sprint-20261111/gltfpack/` (Vendor-Zip + entpacktes Binary, außerhalb des Repos) | — |
| Repository | Branch `sprint/blender-5.3-pipeline` im Worktree `../riff-racers-blender53` (Basis `main @ 34d8069`) | `main` unverändert |
| `~/.claude/projects/…/memory/` | Notiz `project_blender_53_sprint.md` + Zeile in `MEMORY.md` (am Abend aktualisiert) | — |

## 2. Standard-Launcher `~/.local/bin/blender`

Aktueller Stand und Zurücksetzen:

```bash
readlink ~/.local/bin/blender                                  # aktuelles Ziel
cat ~/.cache/blender-upgrade-sprint-20261111/backup/bin/blender.symlink-target   # ursprüngliches Ziel (5.2.2)
ln -sfn "$(cat ~/.cache/blender-upgrade-sprint-20261111/backup/bin/blender.symlink-target)" ~/.local/bin/blender   # zurück auf 5.2.2
~/.local/bin/blender --version | head -1
```

Ein bereits laufender Blender-Prozess ist vom Symlink unabhängig. (Die zu Sprintbeginn laufende Live-Session wurde um 17:40:13 sauber beendet — nicht durch den Sprint; siehe `blender-upgrade.md` §4. Am Abend wurde die Live-Session als **5.3.0** neu gestartet; `blender` zeigt auf 5.3.0. Ein Zurück auf 5.2.2 setzt voraus, dass die Installation neu geladen wird: `download.blender.org/release/Blender5.2/`, Tarball nach `~/.local/opt/` entpacken, dann der `ln -sfn` oben.)

## 3. Blender-Builds entfernen (vollständiger Rückbau)

```bash
rm -f ~/.local/bin/blender ~/.local/bin/blender-5.3
rm -rf ~/.local/opt/blender-5.3.0-linux-x64      # 5.2.x ist schon entfernt; danach eine 5.2-Installation neu laden und `blender` darauf zeigen lassen
rm -rf ~/.config/blender/5.3                                                         # nur das neue Profil (enthält nur das Add-on)
rm -rf ~/.cache/blender-upgrade-sprint-20261111/dl ~/.cache/blender-upgrade-sprint-20261111/mcp
```

Das **5.2-Profil** ist bis auf die zwei oben genannten, von Blender selbst geschriebenen Dateien unverändert; Vergleich mit der Sicherung:

```bash
cd ~/.cache/blender-upgrade-sprint-20261111/backup && sha256sum -c ../backup.sha256      # prüft die Sicherung selbst
diff -rq ~/.config/blender/5.2 ~/.cache/blender-upgrade-sprint-20261111/backup/blender-5.2-config   # Live-Profil vs. Sicherung
```

(`userpref.blend`/`recent-files.txt` können sich legitim ändern, wenn der Owner die Live-Session benutzt.) Wiederherstellung einer Datei: `cp -a …/backup/blender-5.2-config/<pfad> ~/.config/blender/5.2/<pfad>`.

## 4. MCP (FR-2 rückgängig machen)

```bash
# 1. Pin zurück auf 2.2.0: die gesicherten Dateien zurückkopieren (Sicherung vom Nachmittag, vor jeder Änderung)
ls ~/.cache/blender-upgrade-sprint-20261111/backup/                      # Wrapper, private-blender.json, OMP-Profil
#    (oder im Stack-Repo auf `main` bleiben und `./setup-global-mcps.sh`/die Profil-Installation von main ausführen)
# 2. Add-on 2.2.0 zurück (passt zum Pin 2.2.0, Protokoll 13)
cp -a ~/.cache/blender-upgrade-sprint-20261111/backup/blender-5.2-config/scripts/addons/blender_mcp.py ~/.config/blender/5.3/scripts/addons/blender_mcp.py
# 3. Blender neu starten, in einem frischen Client: get_addon_status -> expected_protocol_version 13, up_to_date true
```

Der Stack-Release ist gepusht: ein Rückbau im Stack-Repo ist ein neuer Revert-Commit (`git -C ~/dev/github/dev-setup revert dea04a3`), kein Verwerfen eines Branches. Testinstanzen auf Port 9877 sind alle beendet (`ss -ltnp | grep 9877` leer); `kill <PID>` nur mit exakter PID (ein `pkill -f <muster>` trifft die eigene Shell).

## 5. Repository

```bash
cd ~/dev/github/riff-racers
git worktree remove --force ../riff-racers-blender53       # entfernt Arbeitsverzeichnis inkl. build/ (nur Scratch-Daten)
git branch -D sprint/blender-5.3-pipeline                    # nur wenn der Branch verworfen wird
```

Einzelne Teile zurücknehmen (jeder Commit ist logisch getrennt):

| Teil | Rückbau |
|---|---|
| Skill-Symlink (`.claude/skills/riff-racers-reference-to-3d`) | `git checkout main -- .claude/skills/riff-racers-reference-to-3d` stellt die zweite Kopie wieder her (Achtung: dann driften die Kopien erneut) |
| Kamera-Gate | `git revert` des Commits „skills: objective camera-direction gate"; `validate_review.py` bleibt ohne Flag abwärtskompatibel |
| Doku-Korrekturen (`docs/blender-mcp.md`, Versionsstrings) | `git revert 6709327 7b31f81` (Abend) bzw. die älteren Doku-Commits; die alte `blender-mcp.md` beschreibt eine nicht mehr existierende Flatpak-Welt |
| FR-7: Patch und Strecken-Rebuild | `git revert 98f5a5d 5796a91` stellt den 5.2.0-LTS-Stand der fünf Strecken und den ungepatchten `circuit_chunks.py` wieder her (dann ist `./tools/assets build` unter 5.3 wieder blockiert) |
| FR-1: Texture-Profile | nichts zurückzubauen — **nicht aktiviert**; der Opt-in-Patch ist nicht angewendet (`git apply -R`, falls er später angewendet wurde) |
| Test-Harness/Benchmarks | `git rm -r tools/blender_upgrade benchmarks/blender-5.3 docs/engineering/blender-5.3` — Laufzeit und Spiel sind davon unabhängig |

Spiel-/Asset-Dateien: `game/` und `game.project` sind **unverändert** gegenüber `main` (Kontrolle: `git diff --stat main -- game game.project` leer); `assets/processed/` enthält **nur** die fünf Strecken-Rebuilds von `98f5a5d` (110 GLBs mit gleichem Binärchunk, 5 Manifeste; Kontrolle: `python3 tools/blender_upgrade/verify_rebuild.py --worktree . --base main --only assets/processed`). Die Zwischenstände der Rebuild- und Build-Tests liegen nur unter `build/` (Scratch, ignoriert).

## 6. Kontrolle nach einem Rollback

```bash
~/.local/bin/blender --version | head -1 ; ss -ltnp | grep -E '9876|9877'     # 9876: nur die Live-Session, 9877: leer
cd ~/dev/github/riff-racers && git status --short | head                        # main unverändert
```
