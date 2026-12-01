# Windows package validation

## December 1 PS4 source investigation

The Windows checkout was fast-forwarded to `ff4ea91`. The laptop runs Windows
11 x64 build 28120 with a Ryzen 7 3700U. Windows
`IsProcessorFeaturePresent(PF_AVX2_INSTRUCTIONS_AVAILABLE)` returned true.
The AMD Radeon driver is 31.0.21923.14000; Savepoint's Vulkan probe reported
Vulkan 1.3.260. These checks do not establish PS4 compatibility.

The [upstream shadPS4 libretro release](https://github.com/WizzardSK/shadps4-libretro/releases/tag/libretro-test)
Windows x64 ZIP matched GitHub's published SHA-256:
`75cdabffd977b9f14f4fe61ff6103a6baac5bb20cf2a9dd823b133b1fcc1d645`.
The DLL identifies itself as shadPS4 0.20.1 WIP, revision
`6dacacb2da0f46b98e97fea71e068e1679ac7e1f`. It loaded successfully.
The [developer-published AvPlayer 0.02 homebrew](https://github.com/kalaposfos13/ps4-homebrew-base/releases/tag/avplayer-0.02)
folder archive `KALA00009.zip` matched the published SHA-256
`a1b7e30ce0c15cc8b64540767bffa11b2070722292b4cd142126a36b38d2fc6b`.
Its `eboot.bin` was used with an isolated profile, without downloaded firmware
or extra system modules. Third-party files and private logs remain outside Git.

- A 120-host-frame run exited zero, but its 1920x1080 capture was entirely black.
- A longer run requested 1800 host frames with a 60-second timeout. It stopped
  after 379 frames when the core reported an unexpected emulator exit
  `-1073740791` (`0xC0000409`). Its capture was also entirely black. The Python
  host exited zero because the core requested normal libretro shutdown.
- Windows Application Error evidence from this test window also recorded
  `rundll32.exe_shadps4_libretro.dll`, exception `0xC0000005`, module offset
  `0x7e20b`. The core's own log was empty. These observations do not identify
  the native root cause; the event exception and reported exit code differ.
- An automated Tk integration run added and selected the core, selected a
  homebrew library row, and invoked the real launch callback. It did not finish
  within 45 seconds and its test-owned host was terminated. This was not a
  manual mouse/controller gameplay test.
- Savepoint now retains the last core message in its final status even when
  the host exits zero. Neutral wording also preserves informational messages
  without labeling them failures. Regression tests cover both cases and normal
  exits without messages.
- The final source suite ran 75 tests: 70 passed and 5 skipped. Skips cover
  Linux-only integration and optional native adapters.

No PS4 title image, interactive gameplay, audio, or persistence was verified.
The next step is to diagnose the upstream Windows child-process crash with
symbols or compare the same core/content in another libretro frontend before
changing Savepoint's rendering path. No new Windows package was built for this
investigation; existing ZIPs predate these source changes.

The following results were reported in the Windows build handoff dated
2026-11-29. They describe one experimental x86-64 package, not a compatibility
claim for Windows in general or for any console.

- Windows 11 x64 (reported build 10.0.28120), Python 3.13.1, Tcl/Tk 8.6.15,
  PyInstaller 6.22.3 and SDL2 2.32.10 x64.
- The Windows build script produced an application ZIP. Its SHA-256 is
  `2a8cfd831f430dac7c6e4d625d49eb51beee0547dae1c48facc63b5851bf160a`.
  The desktop session independently verified the transferred archive's
  checksum and ZIP CRCs; the Windows execution results are from the handoff.
- The source test suite reported 36 tests: 31 passed and five skipped.
  Skips included Linux-only integration tests and optional bridge tests.
- The extracted application opened its Tk window from a different working
  directory and exited normally. A separately compiled synthetic core ran
  with dummy video/audio drivers, generated a 2x2 frame, preserved and
  reloaded save RAM, and rejected synthetic content correctly.

Production cores, real games, physical controllers, real audio/video output,
and hardware rendering were not tested. This does not validate Xbox, Xbox 360,
or Xbox One game execution. Xbox One remains unavailable through normal Play.
The distribution license audit is incomplete, including Python, Tcl,
PyInstaller, Microsoft runtime, and any other bundled component notices.


## Updated source package validation on Windows

Later on 2026-11-29, the supplied `Project-Savepoint-windows-source-current.zip`
was integrated into the local Git checkout. It adds the experimental Xbox 360
Vulkan bridge, extensionless Xbox 360 package detection, graphics diagnostics,
and updated original Xbox and Xbox 360 Linux test reports.

The updated source suite passed 40 of 45 tests on Windows, with the same five
Linux-only or optional-integration skips. On this computer, AMD Radeon(TM)
Graphics reported Vulkan 1.3.260. The graphics-queue test verified 64 bytes of
GPU image readback. The hidden-window presentation test submitted a 64-by-64
frame and verified swapchain pixels. These results exercise synthetic graphics
on Windows. Windows Xbox and Xbox 360 core and game execution remain untested.

The previous package checksum and 36-test totals above identify the earlier
build. The updated archive has its own adjacent SHA-256 file. Production cores,
games and firmware continue to be supplied separately.

The historical ZIP referenced above predates the complete license inventory
and must not be treated as cleared for public redistribution. The current
packaging source now pins the Windows runtime versions and stages upstream
license texts; it was rebuilt for the UI refresh below. Microsoft's
redistribution and end-user agreement conditions remain pending authoritative
review.

## Windows UI refresh package

On 2026-11-30, the Windows x64 package was rebuilt from the local `main`
checkout based on `760fdfb`, plus this task's Savepoint title, themed sidebar,
and display-adaptive initial window sizing in `emulator_frontend/app.py`. The
previous archive and checksum were preserved under
`dist/previous-before-ui-20261130/`.

- Python 3.13.17 x64, PyInstaller 6.22.3, and the pinned SDL2 2.32.10 x64 DLL.
- The source test suite passed: 52 tests run, 7 skipped.
- A source UI smoke test created the Tk app, verified the Savepoint title, and
  switched between navigation pages.
- The extracted packaged app opened with the Savepoint window title and closed
  normally from an isolated application-data profile.
- The packaged `--xbox-one-worker --help` command ran successfully, confirming
  the Python worker is bundled in the executable.
- Archive CRC validation and its adjacent SHA-256 checksum passed.

The optional GPL-3.0-only XValkyrie bridge executable is not in this package.
The source worker and bridge preflight checks do not prove Xbox One gameplay;
no title was executed, and the normal Play action remains disabled for Xbox
One. The package is not an Xbox One compatibility release. The redistribution
review noted above remains outstanding.
