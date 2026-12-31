# Defold automation

Use the pinned Bob wrapper for headless work. An open graphical editor is optional.

```sh
./tools/assets data             # when roster/environment presentation content changes
./tools/validate
./tools/defold build
./tools/defold smoke --probe-timeout 600
./tools/defold input-smoke       # after input changes
```

`./tools/defold run` builds and launches the game in the current desktop session.
The wrapper removes the archive of an earlier build first: an old `game.dmanifest` otherwise
hides the newer loose compiled files (Defold 1.14.2 packs an archive only in `bundle`). Do not replace the engine or Bob pin merely
to make an automation example work.

## Open editor HTTP API

Open this repository's `game.project` in the pinned Defold version (`tools/defold-version.json`) first. The editor publishes
its ephemeral port in `.internal/editor.port`. Wait for that file and a valid
`GET http://127.0.0.1:<port>/openapi.json`; the running editor's schema is the source
of truth. The API is experimental. Do not assume endpoint availability from a
newer manual alone.

The provided standard-library client discovers the port, checks the advertised
POST operation, bounds request time/response size, refuses redirects, and requires
HTTP 200 plus `success: true`:

```sh
python3 tools/editor_http.py inspect
python3 tools/editor_http.py compile --timeout 120
python3 tools/editor_http.py run --timeout 120
```

`POST /command/compile` compiles without launching. `POST /command/run` compiles
and launches the game. Avoid `/command/build`: it is the deprecated alias for
run, not a compile-only command. Do not repeatedly POST run while a prior request
is pending. If compilation fails, inspect the returned issues before retrying.
There is no automatic fallback after an HTTP command fails; choose Bob explicitly
when the editor is unavailable. The engine service API and editor API are separate.

Keep automation on loopback. Never print or commit `.internal/editor.token`;
`/eval` is unnecessary for compile/run and is not exposed by this client.
Do not alter editor preferences or install editor plugins for this workflow.

Validation here: mock HTTP tests cover compile-only routing, missing advertised
commands, HTTP 422, unsuccessful HTTP 200, and missing editor discovery. No open
editor was available during this audit, so live editor compile/run is **not**
claimed. Bob compilation and engine launch were exercised directly.

Source: [official editor HTTP manual](https://defold.com/manuals/editor-http-api/).
