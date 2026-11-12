# Blender-MCP-Upgrade (Phase B2–B5) — Prüfung, Entscheidung, Rollout

Stand: 2026-11-11. Vorher: `blender-mcp-audit.md`. Tests: `tools/blender_upgrade/mcp_selftest.py` (Rohdaten `benchmarks/blender-5.3/mcp-selftest/`).

## 1. Kandidat und Herkunft

PyPI `mcp-for-blender` hat seit 2.2.0 (2026-10-18) sieben Releases: 2.2.1 (10-20), 2.2.2 (10-20), 2.2.3 (10-23), 2.2.4 (10-24), 2.2.5 (10-28), 2.2.6 (10-28), **2.2.7 (2026-11-04, aktuell)**.
Die Wheels beider Versionen wurden geladen, **gegen die PyPI-Digests geprüft und nur entpackt, nie ausgeführt**:

| Version | Wheel | SHA-256 | Add-on-Protokoll |
|---|---|---|---|
| 2.2.0 (produktiv) | `mcp_for_blender-2.2.0-py3-none-any.whl` | `160eb5e075b3933ed70d2de58445e27e08db0d5cc589f8f122d6027998ab9ce1` | 13 |
| 2.2.7 (Kandidat) | `mcp_for_blender-2.2.7-py3-none-any.whl` | `2fd2ad6f9304f8217167c08dc61c18642bc08a9f43fb2c3988eee4851640472c` | **15** |

Herkunft: derselbe Autor/Paketname/Repository wie die produktive Version (`ahujasid`, MIT). Kein Fork, kein neues Paket.

## 2. Was ändert sich von 2.2.0 → 2.2.7 (Diff gelesen)

* **Server** (`server.py`): Tripo als Eigenschlüssel-Generator, Meshy-Pose-Modus, Premium-Hinweis-Link; Telemetrie-Metadaten (Add-on-Version/Protokoll an Events). Keine Änderung an `execute_blender_code`, `look`, `get_scene_info`.
* **`safe_mode.py`: unverändert.**
* **Add-on** (+686 Zeilen): neue Voreinstellung **Bind Address** (Default `localhost`; Nicht-Loopback nur mit zusätzlichem „Allow Remote Connections"), SSRF-Härtung beim Bildabruf (`allow_redirects=False`, Host-Auflösungsprüfung), Tripo-Endpunkte.
  Keine Blender-5.x-spezifische Anpassung. Update-Prüfung beim Start weiter per `BLENDERMCP_NO_UPDATE_CHECK` abschaltbar.
* `setup_cli.py`: robusterer TOML-Leser für den (von uns nicht benutzten) `setup`-Befehl.

→ Für Riff Racers **kein Funktionsgewinn** (Generatoren/Bibliotheken sind aus), aber eine harmlose Sicherheitsoption (Bind Address) und Protokoll 15.

## 3. Funktionstest (B5) — 21 Prüfungen je Paarung

Isolierte GUI-Instanzen auf **Port 9877** (die Live-Session auf 9876 blieb unberührt), echter MCP-Server über stdio exakt wie ihn die Clients starten, frisch erzeugte Szene:
Verbindung + Tool-Liste · Add-on-Status · Szene inspizieren · Objekt erstellen/transformieren · Material (Shader-Knoten per *Typ*) · Mesh-Daten lesen · Kamera positionieren · `look` (angles, material) ·
`look` (Kamera, rendered/EEVEE) · Test-Render · bmesh/Python-API · `.blend` speichern · **GLB exportieren** (Magic `glTF`) · Safe-Mode lehnt `import os` ab · Laufzeitfehler wird gemeldet · Syntaxfehler wird gemeldet ·
ungültiges Argument wird abgelehnt · Server gesund nach Fehlern · Blender beendet → klare Meldung („Not connected to Blender") · **dieselbe MCP-Session verbindet nach Blender-Neustart wieder** · neue Instanz = saubere Szene.

| Blender | Server | Add-on | Ergebnis | Bemerkung |
|---|---|---|---|---|
| 5.3.0 | 2.2.0 | 2.2.0 (produktiv) | **21/21** | |
| 5.3.0 | 2.2.7 | 2.2.7 | 21/21 | |
| 5.3.0 | 2.2.7 | 2.2.0 | 21/21 | `up_to_date:false` + Warnung |
| 5.3.0 | 2.2.0 | 2.2.7 | 21/21 | `up_to_date:true` → Rollout „erst Add-on" möglich |
| 5.2.4 | 2.2.0 | 2.2.0 | 21/21 | |
| 5.2.4 | 2.2.7 | 2.2.7 | 21/21 | |

Zusätzlich: Vulkan-Viewport-Capture in 5.3 (`look`) liefert korrekte Mehrfachansichten; `look` rendered nutzt EEVEE; kein Blender-Absturz in den 6 × (Start, Test, Kill, Neustart).

## 4. Sicherheit (B4)

* Alle Testinstanzen lauschen **nur auf `127.0.0.1:9877`** (`ss` geprüft), Safe Mode an, Telemetrie aus, `BLENDERMCP_NO_UPDATE_CHECK=1`; keine Bibliotheken/Generatoren, keine API-Schlüssel, kein Netzwerkzugriff der Skripte.
* Der „Update addon"-Knopf (lädt Upstream-`main`) und `uvx mcp-for-blender setup` / `curl | sh` wurden nie benutzt. Das Add-on in 5.3 ist die **byte-identische** produktive Datei, nicht neu heruntergeladen.
* Safe Mode blockiert weiterhin `os`/`sys`/`subprocess`/`socket`/`numpy`, `open`/`eval`/`exec`, `class`-Anweisungen (bestätigt in den Tests 12a/12c).
* Rohe Add-on-Socket-Verbindung bleibt unauthentifiziert → nur Loopback (bestätigt).

## 5. Entscheidung

**Nachtrag (2026-11-11, Abend): FR-2 wurde nach der Freigabe des Owners („mach das alles bitte“) durchgeführt — Details in §6/§7.** Der folgende Text hält die Entscheidungslage des Nachmittags fest, in der das Pin-Update zunächst **bewusst nicht** durchgeführt wurde; die Kompatibilität war belegt. Gründe (alle geprüft):

1. Der Pin steht an vier Stellen und wird im Stack-Repo durch eine **Assertion** erzwungen (`setup-global-mcps.sh`). Ein Handedit der generierten Dateien würde beim nächsten Stack-Setup überschrieben bzw. die Doctors auslösen — das ist ein Stack-Release im Repository `dev-setup`, nicht Teil des Riff-Racers-Sprints.
2. 2.2.7 hat Protokoll 15: Das Live-Add-on (Protokoll 13) müsste getauscht und Blender neu gestartet werden; das betrifft die laufende gemeinsame Session von Claude/OMP.
3. Kein Funktionsgewinn für unsere Pipeline (nur Generator-/Sicherheitsoptionen).

Die Anforderung „aktualisieren, wenn kompatibel" ist damit **nachgewiesen erfüllbar**, aber nur als koordinierte Änderung sinnvoll → als Freigabe-Punkt in `open-issues.md` geführt.

## 6. Rollout — zweistufig, jederzeit umkehrbar (am Abend durchgeführt)

1. **Add-on zuerst** (bleibt mit Server 2.2.0 funktionsfähig, 21/21): `blender_mcp.py` aus dem 2.2.7-Wheel in `~/.config/blender/5.3/scripts/addons/` (sha256 `a7b3873aed8405bd2785292ab9b916a4392129f82a02a336b62ac14aa121828b`). Das 5.2-Profil behält die alte Datei (unbenutzt, weil 5.2 nicht mehr installiert ist).
2. **Dann der Pin als Stack-Release v3.15.1** im Repo `dev-setup/frontend-ai-optimized-stack` (Commit `dea04a3`; am 2026-11-12 per Fast-Forward nach `origin/main` gepusht, `f0851a0..dea04a3`): `codex-private`, das generierte `private-blender.json`, das OMP-Private-Profil und der Add-on-Installer nutzen `@2.2.7`; `configure_yolo_omp.py` erkennt `@2.2.0` als *früheren Pin dieses Stacks* und hebt ihn an, **jede andere Abweichung wird weiter abgelehnt** (neuer Test `tests/blender-pin-upgrade-smoke.sh`, die Gegenprobe ohne die Regel schlägt erwartungsgemäß fehl); `migrate_global_blender.py` kennt 2.2.0 und 2.2.7; `tests/fedora-direct-cli-smoke.sh` erwartet den neuen Pin. Verifikation des Stacks: alle Smoke-Tests, `test_profile_maintenance.py`, `verify-profiles.sh` → `VERIFICATION_PASS v3.15.1`.
3. **Auf die Laufzeit angewendet:** `~/.local/bin/codex-private`, `~/.local/share/frontend-ai-stack/mcp/private-blender.json`, `~/.omp/profiles/private/agent/mcp.json` (nur der Blender-Pin; alle anderen OMP-Einträge unverändert).
4. **Neustart der Live-Session:** Blender 5.3.0 (PID 3563247) mit dem 2.2.7-Add-on, Listener nur `127.0.0.1:9876`. Erste Verbindung direkt nach dem Start scheiterte einmal (*„Connection closed before receiving any data“*, Add-on noch beim Initialisieren), die Wiederholung lieferte `up_to_date: true`, Protokoll 15, Add-on 1.8, Blender 5.3.0.
5. **Prüfung über die echten Client-Wege (mit dem neuen Pin):** `claude-private -p` → *blender_version 5.3.0, protocol_version 15, expected_protocol_version 15, up_to_date true, addon_version [1, 8]*; `codex-private exec` (mit `default_tools_approval_mode="approve"` nur für diesen Aufruf) → dieselben Werte. OMP wurde **nicht** live befragt (separater Agentenlauf); sein Pin ist per Konfigurationsdatei und Stack-Verifikation belegt. Hinweis: Die Claude-Sitzung, in der dieser Sprint lief, hielt noch einen *alten* 2.2.0-Serverprozess (`expected_protocol_version: 13`) — ein Client übernimmt den neuen Pin erst nach einem Neustart.
6. Rückbau: Pin auf `@2.2.0` zurück (Stack-Branch verwerfen bzw. die gesicherten Dateien aus `~/.cache/blender-upgrade-sprint-20261111/backup/` zurückkopieren), Add-on aus `…/backup/blender-5.2-config/scripts/addons/blender_mcp.py` wiederherstellen (siehe `rollback.md`).

## 7. Was an der MCP-Konfiguration geändert wurde

* **Nachmittag (Sprint):** nichts an `private-blender.json`, `codex-private`, `claude-private`, `omp-private`, `~/.codex/config.toml`, OMP-Profil oder `~/.claude*`; neu nur `~/.config/blender/5.3/scripts/addons/blender_mcp.py` (damals die produktive 2.2.0-Datei) und die Testwerkzeuge unter `tools/blender_upgrade/`.
* **Abend (nach Freigabe):** die drei Laufzeitdateien (Pin 2.2.7, siehe §6.3), das Add-on in `~/.config/blender/5.3/scripts/addons/` (2.2.7), der Stack-Release `v3.15.1` (lokal). Unverändert: `~/.codex/config.toml`, `claude-private`, `omp-private`, `~/.claude*`, alle Working-Profile.
* Dokumentation: `docs/blender-mcp.md` (neu geschrieben, war falsch; am Abend auf 2.2.7 nachgezogen).
