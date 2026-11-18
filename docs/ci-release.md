# CI release preparation

No remote CI existed; none is required to use the local pipeline. GitHub Actions
or GitLab CI should invoke the **same** Linux scripts, not duplicate Bob commands.

Runner prerequisites: Linux x86_64, Python 3.10+, Java 25+, Git/curl/binutils/
dpkg-deb, Lua/shared library. Native smoke additionally uses Xvfb, ImageMagick and
xdotool plus normal game runtime libraries. Browser QA needs a real WASM/WebGL2
browser; browser tooling is optional QA infrastructure, not a game build dependency.
Do not treat software-rendered smoke as hardware/controller/listening QA.

Minimal job outline:

```sh
# Checkout a clean candidate/tag; read the version source instead of inventing a constant.
VERSION=$(python3 -c 'import sys; sys.path.insert(0,"tools"); from release.versioning import read_version; print(read_version()["GAME_VERSION"])')
./scripts/build-release.sh "$VERSION" beta
./tools/defold build
./tools/defold smoke
./tools/defold input-smoke
(cd "dist/beta/$VERSION" && sha256sum -c checksums/SHA256SUMS.txt)
# Upload dist/beta/$VERSION as private CI job artifacts for review, not a public store release.
```

Cache `.cache/defold` with keys containing Defold version/Bob SHA/runtime-lock
hash. Cached downloads remain checksum-verified. Preserve `reports/` even after
failure. Release builds use `build/releases/<channel>-<version>`; never cache stale
compiled data as a substitute for running Bob. Bob's 1.14.0 HTML bundler reads its
merged engine template from `build/wasm-web`, so the backend deliberately keeps that
binary path while isolating data/reports. Build locks serialize shared state.

Optional tag trigger: `demo-v*`; verify tag version equals the Lua source, require a
clean committed checkout, run a stable build and require platform QA approval.
The script never creates or pushes tags. Remote CI/publication configuration is
future explicit work, not an implicit upload in this foundation.

Use ephemeral workers and adequate disk/time for all platform engines, packaged
runtime sources and full track validation (`docs/validation.md`: the release builder runs the full gate once per
source tree and reuses the pass for the other platforms; `--revalidate` forces a run). Defold remote engine compilation and
the initial verified runtime downloads need network access. ZIP metadata uses the
Git commit epoch, or an explicit `SOURCE_DATE_EPOCH`.

Store itch tokens, Steam credentials, signing certificates/passwords and private
manifest keys only in the CI secret store or private local configuration. Never
echo secrets in commands/reports, bake them into game settings, or upload local
credential files as artifacts. Publishing jobs must be separate, protected and
explicitly approved; builds work with no publishing secrets.

Real Windows QA requires a Windows runner/device; Wine cannot replace it.
Future macOS signing/notarization requires a macOS runner and actual Apple setup.
