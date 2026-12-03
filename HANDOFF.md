# Savepoint project handoff

Updated 2026-12-01 for the next Codex/Copilot session. This is a project-only
handoff: use it with `PROJECT-FILES.md`, `README.md`, and the private journal
copies described there. Do not use old extracted source snapshots as the
canonical project.

## December 2: save security and GPU diagnostics

- After restart the loaded NVIDIA driver and `nvidia-smi` both reported
  580.196.07. The previously failing synthetic OpenGL test passed. In isolated
  profiles with dummy audio, the modified Super Haxagon 3DS homebrew displayed
  its title and exited after 220 frames; Pingus Wii displayed its menu and
  exited after 300 frames once its data was added to a copied virtual SD image.
  The first Wii attempt stalled until a 45-second timeout; both available
  local source SD images had empty root directories. Existing images were not
  modified. Captures and logs are in ignored `.savepoint-private/validation/`
  under `2026-12-02-driver-retest`. Physical inputs, audio, save/reload and
  gameplay were not tested.
- The core-host command now returns failure if cleanup or save writing fails,
  so a failed save is not reported as a successful launch. Regression-tested.
- Configuration and libretro save RAM use unique temporary files, flushed
  before atomic replacement; errors preserve the previous file. Save reads are
  bounded and save RAM larger than 512 MiB is rejected. Regression tests cover
  predictable-temp symlinks, write failure and oversized existing saves.
- The OpenGL desktop synthetic-core test failed during GLX context creation.
  `nvidia-smi` reports a driver/library mismatch: loaded NVIDIA kernel module
  580.178.04 versus NVML library 580.196. Resolve the system driver mismatch,
  then repeat GPU and Wii/3DS tests; see the successful retests above.
  The computer information page now reports this specific NVIDIA diagnostic.
  Non-graphics tests passed with the affected test deselected.

## December 2: Linux packaging and Wii investigation

- The library now offers **Import Wii SD…** for a selected Wii game. It copies a
  prepared image to the Dolphin per-game location on a worker thread and refuses
  to overwrite existing files. The header check is not full FAT validation.
  Imported a real 128 MiB local Dolphin SD image into an isolated temporary
  profile successfully; no core was launched with the imported copy. Automated
  tests cover rejection, no-overwrite and a destination race. Image creation,
  in-app population, real gameplay and UI interaction remain unverified.
- Dolphin's Wii SD image in the locally tested core is per game at
  `saves/<game-path-hash>/User/Load/WiiSD.raw`, not in the shared system
  directory. `docs/wii-test.md` now documents how to locate it and preserve it.
  Guided image creation and an interactive Wii test remain unfinished.
- Linux packaging refuses to overwrite existing outputs and stages both
  artifacts before publication. Existing artifacts passed their SHA-256 checks;
  the refusal path and shell syntax were tested. A new package was not built:
  existing outputs were preserved and PyInstaller is not on PATH. Publication
  interrupted midway can leave partial outputs, as the package guide explains.
- The host rejects implausible software video pitch values before copying frame
  memory. A synthetic test exercises the error path. The Linux suite reported
  76 passed, 4 skipped and 1476 subtests passed. No new Wii gameplay test was run.

## December 1: Xbox One native preflight

Xbox One bridge follow-up: rebuilt the pinned Windows bridge with native
`preflight FILE` support. The worker now requires that capability and a successful
Xbox One candidate classification before reporting readiness. Nine worker/native
tests passed; full Windows suite: 74 passed, five skipped with the native bridge
enabled. No guest code ran. See `docs/xbox-one-windows-laptop-test.md`; the local
bridge and report are in `dist/xbox-one-laptop-test/`. Existing bridge binaries
must be rebuilt for the updated worker. Real title execution remains pending.

## December 1: PS4 core investigation

- Windows follow-up: AVX2 is available on the Ryzen 7 3700U laptop and Vulkan
  reports 1.3.260. The upstream Windows shadPS4 DLL loads, but the tested
  AvPlayer homebrew produced black frames and a native child-process crash;
  the separate Tk launch was stopped after 45 seconds. Savepoint now surfaces
  core messages after zero host exits. Windows suite: 70 passed, 5 skipped.
  See `docs/windows-validation.md` and `WINDOWS-PS4-HANDOFF.md`. No PS4 gameplay
  was demonstrated and no new ZIP was built during this investigation.

- Tested the upstream shadPS4 libretro Linux x86-64 release with a dummy package.
  It exited with an illegal instruction before initialization on this desktop;
  the upstream build requires AVX2, which this i7-2600 does not report. The
  verified downloaded release archive SHA-256 was
  `09c845ea03b7db6c345a742d8d606abedb04f6fe9694a7b480ed7a5b3d0d6ba7`.
  The core and dummy content were kept outside the repository in temporary
  storage. No PS4 game was tested, and PS4 gameplay is not validated.
- The host now reports the missing AVX2 requirement before loading the known
  Linux x86-64 core filename, and honors libretro core shutdown requests. A
  synthetic core verified the shutdown path. On an AVX2-capable machine with
  supported Vulkan and glibc, the next step is an actual PS4 homebrew boot,
  followed by input, audio, saves and compatible game testing. Windows and
  renamed cores do not yet receive this CPU preflight.
- Automated verification: 71 passed, 2 skipped, 1470 subtests passed.

## December 1: 3DS and Wii investigation

- Root cause and local workaround for Super Haxagon clipping: its 3DS source
  turns off wide mode only for a 2DS or emulator profile names `LIME3DS`,
  `ENCORE`, and `CITRA`. Azahar's default profile name is `AZAHAR`, so the
  homebrew enables wide mode and its title appears cut off. An isolated
  `CITRA` profile displayed the complete title. A second, user-local copy of
  the 3.9.1 homebrew (`test-content/3ds/SuperHaxagon-Azahar.3dsx`) replaces
  the same-length `ENCORE` detector string with `AZAHAR`; it also displayed
  the complete title and exited after 220 frames. Its SHA-256 is
  `96440a6b884bbf6605b609c437004f126b5da3e95c219a432940e8de7eb51bca`.
  The copy was added as a separate library entry, with the previous config
  backed up as `config-before-superhaxagon-compat-20261201.json` in the user
  data directory. The original game and profile were not modified. This is a game-specific
  compatibility copy, not a generic 3DS core fix; it has its own save path.
  No game binary is stored in Git. Screenshots are in the private validation
  directory below.
- A second 3DS program, NSA v1.1.4, displayed both screens in stacked and
  side-by-side modes in Azahar 2127.1. A synthetic pointer press on its lower
  screen opened its guide; physical mouse interaction remains unverified.
  Super Haxagon 3.9.0 and 3.9.1 both showed the same cut-off title in Azahar
  2127.0.1 and 2127.1; 3.9.1 also showed it using software rendering. The
  compatibility copy and profile experiment above explain the cause. Captures are in the ignored
  `.savepoint-private/validation/2026-12-01-3ds-investigation/` directory.
- Failed launches now surface a core-provided message in the app's status,
  including Azahar's encrypted-ROM rejection. The host records legacy and
  extended libretro core messages; it does not display an in-game OSD.

- Added a Settings choice for stacked or side-by-side screens in DeSmuME and
  Azahar, aspect-preserving window presentation, pointer mapping that ignores
  black borders, and a keyboard fallback for the left analog stick. Mouse
  pointer coordinates and layout were unit-tested; real touch interaction
  still needs verification. Super Haxagon's in-screen clipping also occurred
  with Azahar's software renderer; see the game-specific workaround above.
- An externally sourced Omega Ruby `.3ds` image was isolated and tested; the
  Azahar core reported that it is encrypted and rejected it. Its SHA-1 does
  not match the published decrypted No-Intro record for the labeled revision.
  No game frame was rendered. The host now logs standard libretro core messages
  to make such errors visible. The image and logs are user-local, not in Git.

- Savepoint now notifies an OpenGL core of context destruction before unloading
  its game, while retaining the actual GL context until unload completes. This
  fixes a reproducible Azahar 2127.1 shutdown segfault on the local NVIDIA
  Linux desktop: Super Haxagon ran 300 frames and exited normally. Its captured
  image appears cropped, and input, audio, saves and commercial games remain
  unverified. This is not a general 3DS gameplay certification.
- Pingus Wii stalled without its data on Dolphin's virtual SD card. With a
  separate test data directory and its distribution's `apps/pingus` files
  copied into the virtual SD image, it reached its main menu, rendered 120
  frames, and exited normally. EasingDemo also completed 120 frames, and a
  GameCube homebrew regression run completed 120 frames. These do not establish
  interactive gameplay. The isolated SD image is a test artifact; this setup is
  not automatically provisioned by the application.
- The latest local suite reported 66 passed, 2 skipped and 11 subtests passed.
  Screenshots and logs are in the ignored `.savepoint-private/validation/`
  directory. Test content and cores remain user-local.

## Canonical checkout

- Repository: `https://github.com/LoganDoesThings/open-game-library`
- Branch: `main`
- Use `git log -1` for the current revision. The cross-platform CI results
  below were recorded at `6c4aa55`; later source changes need their own CI.
- Canonical source lives in this Git checkout. Local outputs under `dist/` are
  not source and are ignored by Git.

## Latest package draft

Alpha.3 is a GitHub draft built from `1e13ce1`, with local copies under
`dist/v0.1.0-alpha.3/`. The Linux AppImage and ZIP were built on Ubuntu 22.04
(glibc 2.35), passed checksum and synthetic-core checks, and the AppImage ran
220 frames of locally supplied 3DS homebrew. The Windows ZIP passed its
checksum, archive integrity and extracted host `--host --help` startup on a
Windows runner. Real gameplay, audio and devices remain unverified for these
packages. Distribution review remains open; see
`docs/package-validation.md` and `THIRD-PARTY-NOTICES.md`.

## Documentation website

The GitHub Pages site is generated from the Markdown guides and roadmap using
`tools/build-docs-site.py`; generated pages, the search index and the
architecture image are checked in under `docs/`. After changing a guide, run
the generator and link tests described in `PROJECT-FILES.md`. The
documentation workflow verifies that generated pages are current. The site
is static and GitHub Pages serves it from the `main` branch's `docs/` folder.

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

- `python3 -m pytest -q`: 66 passed, 2 skipped, 11 subtests passed at the
  December 1 validation. Skips cover optional native adapters.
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
| Nintendo 3DS | Azahar completed 300 homebrew frames and exited cleanly after the OpenGL teardown fix. | Image appears cropped; gameplay, audio and saves unverified. |
| Wii | Pingus reached its menu after supplying its data on an isolated virtual SD card; 120 frames completed. | SD setup is manual; gameplay, audio and saves unverified. |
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
- Validate the Super Haxagon compatibility copy interactively, design
  non-destructive Wii virtual SD setup, and test suitable 3DS titles, audio,
  and saves in a real desktop session. Revalidate on other systems and cores
  after the OpenGL teardown change.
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
