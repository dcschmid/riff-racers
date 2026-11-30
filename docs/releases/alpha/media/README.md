# ALPHA-09 media folder

| Path | What | In Git |
|---|---|---|
| `screenshots/` | 39 real in-game JPEGs, 1920×1080 | yes (11 MB) |
| `shots.json` | per picture: file, caption, alt text, engine, source run, build, SHA-256 of original and JPEG | yes |
| `shotlist.md`, `shotlist.generated.md` | coverage, method, rules; the generated picture list | yes |
| `curate.py` | selects and converts the captures into `screenshots/` | yes |
| `teaser/` | `make_teaser.py`, `README.md`, `poster.jpg`; the video files stay under `build/alpha09/teaser/` | script yes, video no |
| `drafts/` | devlog draft (Astro front matter) and social drafts | yes |

Capturing tool: `tools/release/media_capture.py`. Nothing in this folder has been published or uploaded.
