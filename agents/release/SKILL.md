---
name: release
description: Cut a MonoBrowser release end to end — preflight checks, macOS .app build, ditto zip and GitHub Release. Use when asked to release, tag v*, publish a version or review a release run.
---

# Release

MonoBrowser releases are macOS-only (arm64, `macos-15`). The automation is in [`../../.github/workflows/release.yml`](../../.github/workflows/release.yml) and the build steps in [`../../build.sh`](../../build.sh); this skill is the task-oriented recipe for cutting a release by hand or reviewing an automated one.

## 1. Preflight

Run from the repo root for tag `v<version>`:

- **Never publish a release without the user's explicit go-ahead.** Prepare the release notes, run the checks below and show the result. The user reviews what is about to ship and confirms; only after that confirmation create/push the tag and run the publish steps.
- `uv sync --frozen`
- `release/<version>.md` must exist — it becomes the release notes (`--notes-file`). See "Release notes" below.
- `[project].version` in `pyproject.toml` must equal `<version>`.
- `gh release view "v<version>"` must fail: there must be no release for that tag yet.
- Verify, in order: `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src tests`, `uv run pytest -q`. Tests are headless-safe (no `QGuiApplication`); do not add GUI tests.

## 2. Release notes

Create `release/<version>.md` with the exact structure below (replace `<version>` with the tag version, e.g. `1.7.1`). Write it in a neutral, factual tone: describe what changed for the user in short bullet points, grouped under `###` theme headings. No marketing language, no internal implementation jargon, no mention of issue numbers. Copy the Installation, warning and Requirements blocks verbatim — only the version in the zip name changes.

```markdown
## What's new in <version>

### <Theme>

- <What changed for the user>

## Installation

1. Download the `MonoBrowser-<version>-macOS-arm64.zip` attached below
2. Unzip and drag `MonoBrowser.app` to `/Applications`
3. Launch it

> [!WARNING]
> The app is not code-signed (no Apple Developer account yet). On first launch macOS may refuse to open it ("developer cannot be verified"). Workaround: right-click → Open, or run `xattr -cr /Applications/MonoBrowser.app`.

## Requirements

- macOS on Apple Silicon
- No Python installation needed, everything is bundled
```

## 3. Build

`./build.sh` produces `dist/MonoBrowser.app`; `open dist/MonoBrowser.app` for a smoke test.

The script is macOS-only (`sips`, `iconutil`), destructively wipes `dist/` and `build/` and regenerates `src/assets/icons/icon.icns`. PyInstaller runs with `--paths src`, the three WebEngine hidden imports and `--add-data` for `icon.icns`, `icon.png`, `svg`, `searchEngine`, `filters`, `pyproject.toml`, `src/monobrowser/qml` (as `qml`) and `src/monobrowser/about-pages` (as `about-pages`).

It ends with three manual post-steps:

1. `QtWebEngineCore.framework` fixup: copy `Helpers` and `Resources` from `Versions/Resources/` under `Versions/A/`. A blank page in the built app means this step broke.
2. SDK stamp: `vtool -set-build-version macos 11.0 27.0 -replace -output dist/MonoBrowser.app/Contents/MacOS/MonoBrowser dist/MonoBrowser.app/Contents/MacOS/MonoBrowser`, keeping `minos 11.0`. AppKit picks the window-design generation from the main executable's linked SDK: below 26 the traffic lights render flat/legacy, above 26 they get the macOS 27 Liquid Glass style. PyInstaller writes the build Python's linked SDK instead (15.5 with uv-managed interpreters) — do not remove the stamp.
3. Ad-hoc re-sign: `codesign --force --deep --sign - --timestamp=none dist/MonoBrowser.app`.

The build is unsigned, so the Gatekeeper warning applies. Dev runs take the traffic-light generation from the venv interpreter's linked SDK (`vtool -show-build .venv/bin/python`); judge the glass appearance from `dist/MonoBrowser.app`, not a dev run.

## 4. Zip and publish

```bash
VERSION="${TAG#v}"
ditto -c -k --sequesterRsrc --keepParent \
  dist/MonoBrowser.app "dist/MonoBrowser-${VERSION}-macOS-arm64.zip"

gh release create "$TAG" \
  "dist/MonoBrowser-${VERSION}-macOS-arm64.zip" \
  --title "MonoBrowser $VERSION" \
  --notes-file "release/${VERSION}.md"
```

Publishing needs a GitHub token with `contents: write` (CI uses its built-in token).

## 5. Gotchas

- Do not push a tag or call `gh release create` directly: the user must first review the prepared release notes and checks and explicitly confirm that everything is good.
- The workflow is only registered once `.github/workflows/` exists on remote `main`; pushing a tag alone never triggers a run.
- Moving or re-pushing a tag retriggers the build and fails at `gh release create` if the release already exists — run `gh workflow disable release` first.
- Never delete a release's tag: GitHub orphans the release into an asset-less draft (`gh release delete --cleanup-tag` also removes the local tag).
- Keep `--paths src` in `build.sh` in sync with the package imports, and add every new asset, about-page or QML file to `--add-data` (`src/monobrowser/qml` is bundled as `qml`).
- `MonoBrowser.spec` and `src/assets/icons/icon.icns` are gitignored build artifacts; do not commit them. The source icon is `src/assets/icons/icon.png`.
