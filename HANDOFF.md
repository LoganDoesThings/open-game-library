# Savepoint project handoff

Updated 2026-12-01 for the next Codex/Copilot session. This is a project-only
handoff: use it with `PROJECT-FILES.md`, `README.md`, and the private journal
copies described there. Do not use old extracted source snapshots as the
canonical project.

## Canonical checkout

- Repository: `https://github.com/LoganDoesThings/open-game-library`
- Branch: `main`
- Current `main`: `fdfe1bf` (`Add security reporting policy`). The code
  validation results below are from `6c4aa55` (`Publish verified platform
  smoke-test status`); all commits since then changed documentation or Git
  configuration, not application source.
- Canonical source lives in this Git checkout. Local outputs under `dist/` are
  not source and are ignored by Git.

## What Savepoint is

Savepoint is an early desktop frontend, not a finished emulator suite. The Tk
UI manages a game library and launches a separate Python/libretro host process.
The host loads a compatible third-party libretro core and uses SDL2 for
windowing, input, and audio. Software video is the baseline; OpenGL is
experimental and Vulkan support is limited to an experimental Xbox 360 path.
Process separation is not a security sandbox.

## Work across the recent sessions

- Synchronized the canonical source with Windows UI and package work; added
  keyboard-accessible navigation, display-adaptive sizing, package/license
  checks, and Xbox One bridge preflight notes.
- Refreshed the UI and added extension recognition for GameCube/Wii homebrew.
- Installed local upstream libretro cores and creator-published homebrew
  candidates for eight console categories. Updated the private test report.
- Added Linux distro and macOS source smoke-test CI; improved SDL's standard
  controller mapping while retaining raw joystick fallback; documented
  controller and platform boundaries.
- Fixed macOS CI's Intel Homebrew Python link conflict and SDL2 library search
  path. Updated platform status pages and deployed them.
- Added `SECURITY.md` and enabled GitHub private vulnerability reporting.

Commits of particular interest: `30bdc1e` (Linux UI/core compatibility),
`67c8750` (cross-platform/controller foundations), `aab4b3d` and `353505c`
(macOS CI fixes), and `6c4aa55` (verified platform status).

## Security reporting

The public vulnerability policy is in `SECURITY.md`. GitHub private
vulnerability reporting is enabled for this repository; use **Security** >
**Report a vulnerability**, not a public issue, for unpatched vulnerabilities.

## Current validation

Local checks on the latest source:

- `python3 -m pytest -ra`: 56 passed, 3 skipped. Skips require a graphical
  desktop or optional RPS5E/XValkyrie integrations.
- Python byte-compilation, shell syntax for Linux/macOS launch scripts, and
  YAML parsing for all four GitHub workflows passed.
- The local Windows ZIP passed its stored SHA-256 and ZIP integrity checks.
- GitHub Linux source CI passed on Debian 12/13, Ubuntu 22.04/24.04, Fedora 45,
  and Arch. macOS source CI passed on macOS 15/26 Apple Silicon and macOS 26
  Intel. Pages deployment passed and the live site was fetched to verify its
  compatibility status.

These are source/runtime and package-integrity checks, not full desktop or
gameplay certification. This Linux session has no X11 or Wayland display and
cannot visually exercise Tk. No physical controllers or macOS hardware were
tested. The CI-supported Linux images are only a subset of the 15 listed
targets.

## Console smoke-test status

| Category | Result | Boundary |
| --- | --- | --- |
| GB / GBC / GBA | mGBA completed 120 frames for each homebrew candidate. | Launch/render smoke only; not interactive gameplay. |
| GameCube | Dolphin completed 120 frames with homebrew. | Launch/render smoke only. |
| Xbox 360 | Xenia Edge completed 120 frames through the experimental Vulkan path. | Not gameplay validation. |
| Nintendo 3DS | Azahar completed 120 frames and then crashed during unload. | Upstream teardown failure remains unresolved. |
| Wii | Dolphin booted briefly, then the longer run stalled/timed out. | Data/layout and core behavior need investigation. |
| Original Xbox | xemu rejected the tested ISO. | MCPX boot ROM and flash BIOS were absent; use only user-owned dumps. |
| Nintendo DS / PlayStation 3 | Earlier 120-frame host runs passed. | Interactive input, sound, saves, and stability remain unverified. |
| Switch / PS4 / PS5 / Xbox One | Library-only or experimental inspection/preflight. | No supported in-app gameplay path is established. |

The private console report contains per-run logs and context. Do not describe
frame-count tests as playable games.

## Platforms and packaging

- **Linux:** Source CI passes on six distro images. The 15-distro guide is a
  target list, not certification. No `.deb`, `.rpm`, Arch package, or Flatpak
  is published. AppImage/ZIP compatibility still depends on the build ABI.
  No new Linux package was built here; PyInstaller/AppImage tools are absent.
- **macOS:** Homebrew source preview and CI only; there is no signed/notarized
  app bundle or release. GUI, cores, gameplay, audio, and physical controllers
  still need real Mac testing.
- **Windows:** A local x86-64 ZIP exists and its checksum/integrity were
  checked. Keep the optional Xbox One bridge experimental. Windows
  redistribution/license review and real gameplay/controller validation are
  still open.

## Safe handling and next steps

- User-local cores, games, firmware, saves, configuration, and logs live under
  the Savepoint user-data directory, not in Git. Do not move them: the app
  expects their current locations. Never download or redistribute console BIOS.
- `dist/` contains local package outputs and historical handoffs; it is ignored
  by Git and is not the canonical source. Check checksums before relying on any
  old package.
- Continue by diagnosing Azahar's unload crash and the Wii stall, then run
  interactive gameplay with authorized files in a real desktop session.
- Validate physical controller models/transports on real OS hardware. Keep
  Linux distro and macOS claims limited to the exact tests completed.
- Establish and test a deliberate glibc baseline before calling Linux
  artifacts portable. Revisit Windows redistribution terms before release.

Useful commands from the repository root:

```sh
python3 -m pytest -ra
python3 -m compileall -q launcher.py emulator_frontend tests
python3 -m emulator_frontend.app
```

See `PROJECT-FILES.md` for the source, docs, local artifacts, and private-note
map.
