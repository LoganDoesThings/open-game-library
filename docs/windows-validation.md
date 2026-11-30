# Windows package validation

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
license texts; that source has not yet been rebuilt and validated as a new
release package. Microsoft's redistribution and end-user agreement conditions
remain pending authoritative review.
