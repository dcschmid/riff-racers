# Blender-MCP-Audit (Phase B1) — Ausgangszustand

Stand: 2026-11-11, gemessen vor jeder Änderung. Rohdaten: `00-sprint-log.md`, Sicherung: `~/.cache/blender-upgrade-sprint-20261111/backup/`.

> **Historischer Ausgangszustand.** Die hier beschriebenen Pins (`mcp-for-blender@2.2.0`, Protokoll 13) waren am Nachmittag gültig; am Abend wurde auf **2.2.7** (Protokoll 15) umgestellt (FR-2, siehe `blender-mcp-upgrade.md` §5–7 und `docs/blender-mcp.md`). Die Orte, an denen der Pin steht, sind dieselben geblieben.

## 1. Gefundene Implementierungen

| Kandidat | Befund |
|---|---|
| **MCP for Blender** (`ahujasid/mcp-for-blender`, PyPI `mcp-for-blender`) | **die einzige aktive Implementierung.** Server `2.2.0` (uvx), Add-on identisch zum Wheel (`blender_mcp.py`, sha256 `b4c17eb88e0d4ec2a1cb5ce40b695cef5b9360116ae1707a0cac80fc2f065865`, `bl_info` 1.8, Protokoll 13) |
| Offizieller Blender Lab MCP (`projects.blender.org/lab/blender_mcp`) | nicht installiert; früher (Okt 2026) benutzt, Erweiterung gelöscht. Würde dieselbe Portnummer 9876 mit anderem Protokoll belegen. |
| `blender-ai-mcp` (PatrykIti) | gelöscht (Container, Image, Add-on) am 2026-10-08 |
| Eigene Server / lokale Bridges | keine. (Defold-MCP und Automation Bridge sind eigene, nicht-Blender-Dienste.) |

Tool-Namen der Implementierungen sind **nicht** austauschbar. Verfügbar (9): `get_addon_status`, `get_scene_info`, `execute_blender_code`, `look`, `search_assets`, `import_asset`, `generate_3d`,
`disable_telemetry`, `record_trajectory_feedback`. Externe Skills nennen oft `get_viewport_screenshot` o. ä.; hier gilt `look` (siehe Skill-Audit).

## 2. Wer startet was — und wo der Pin wirklich liegt

```
claude-private  → claude --append-system-prompt … --mcp-config ~/.local/share/frontend-ai-stack/mcp/private-blender.json
codex-private   → codex -c 'mcp_servers.blender={command=uvx,args=["mcp-for-blender@2.2.0"],env={…}}'
omp-private     → omp --profile private   (~/.omp/profiles/private/agent/mcp.json)
```

Die drei Dateien/Wrapper sind **generiert** aus dem Stack-Repo `~/dev/github/dev-setup/frontend-ai-optimized-stack`:
`payload/bin/codex-private` (Pin im Klartext), `setup-global-mcps.sh` (Zeile 63/73: *Assertion* auf `args == ['mcp-for-blender@2.2.0']`), `scripts/migrate_global_blender.py`
(erkennt nur genau diese Registrierung als migrierbar), dazu `README.md`, `docs/GLOBAL_MCPS.md`, `CHANGELOG.md` (v3.12.3).
Gemeinsame Umgebung aller drei: `BLENDER_HOST=127.0.0.1`, `BLENDER_PORT=9876`, `BLENDER_MCP_SAFE_MODE=1`, `DISABLE_TELEMETRY=true`.

* **Claude Code** und **OMP** (Private-Profil) und **Codex** (nur über `codex-private`) sprechen denselben Blender; reine `claude`/`codex`/`omp`-Aufrufe haben bewusst keinen Blender-Server, Working-Profile nie.
* `~/.codex/config.toml` enthält **keinen** Blender-Eintrag (nur `tinysearch`, `mm-tinycontext`, `local-image-ai`); das ist Absicht (kein globaler Server).
* Die in `docs/blender-mcp.md` beschriebenen projektlokalen `.mcp.json` / `.codex/config.toml` / `.omp/mcp.json` gibt es nicht mehr → die Doku war stale und ist neu geschrieben.

## 3. Laufzeitzustand

| Punkt | Messwert |
|---|---|
| Live-Blender | PID 1771272, seit 8. Nov, `~/.local/bin/blender` → 5.2.2 LTS (nativ), `source: native` laut `get_addon_status` |
| *(später)* | die Session wurde um 17:40:13 sauber beendet (Journal), nicht durch den Sprint; `blender` zeigt seit 17:41 auf 5.2.4 |
| Port | `127.0.0.1:9876` nur Loopback (`ss`), kein 8765 (altes blender-ai-mcp) |
| `get_addon_status` | `up_to_date: true`, `protocol_version 13 = expected 13`, Bibliotheken/Generatoren aus, `telemetry_consent: false` |
| Live-Szene | leer, ungespeichert (nichts zu verlieren; wurde dennoch **nicht** angefasst) |
| Server-Python | 3.14 (uv-verwaltet), Abhängigkeiten `mcp<2,>=1.26`, `httpx>=0.27` |
| Blender-Python | 3.13.13 |
| Erweiterungen | keine installiert (`~/.config/blender/5.2/extensions/.cache/compat.dat` nur Cache); MCP als Legacy-Add-on in `scripts/addons/` |

## 4. Unterstützung von Blender 5.3

Upstream nennt „Blender 3.0+". Der Nachweis für 5.3.0 (und 5.2.4) steht in `blender-mcp-upgrade.md` (6 Server/Add-on-Paarungen × 21 Prüfungen, alle bestanden).
