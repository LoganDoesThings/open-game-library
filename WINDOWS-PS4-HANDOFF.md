# Savepoint PS4: Windows development handoff

Updated December 1, 2026. This file is for the development session on the user's
Windows laptop. The user wants PS4 titles to work inside Savepoint's own
interface using a switchable libretro core, with Linux and Windows supported.
Continue implementation and hands-on testing where the laptop permits. The
Linux desktop is the main project machine; preserve work on both machines.

## Get the current project

Repository: <https://github.com/LoganDoesThings/open-game-library>

The PS4 investigation and host changes are in commit `aa3cd44` on `main`.
This handoff is in a later commit. In an existing Windows checkout, inspect
`git status` and the current branch before syncing; preserve any local edits.
If the checkout is clean, update `main` from GitHub. Otherwise reconcile the
local work without discarding it. If there is no checkout, clone the repository.
Read `HANDOFF.md`, `PROJECT-FILES.md`, and `docs/windows-validation.md` as well.

## What has actually been tested

Windows follow-up on December 1: the Ryzen 7 3700U laptop reports AVX2 and
Vulkan 1.3.260. The verified upstream Windows core loads, but AvPlayer 0.02
homebrew produced only black captures; the longer run reported a native
emulator-child crash. An automated Tk launch was stopped after 45 seconds.
Savepoint now preserves core messages even after a zero host exit. The suite
passed 70 tests with 5 skipped. See `docs/windows-validation.md` for digests,
exception evidence and limits. Local evidence is in the ignored
`.savepoint-private/validation/2026-12-01-ps4-windows/` folder on the laptop.
Next: diagnose the upstream child process or compare another libretro frontend
with the exact core/content. No PS4 gameplay or new Windows ZIP is validated.

- **PS4 gameplay has not been demonstrated in Savepoint**, on Windows or
  Linux. A placeholder package is not a game or a boot test.
- On the Linux desktop, the upstream experimental
  [shadPS4 libretro core](https://github.com/WizzardSK/shadps4-libretro)
  crashed with an illegal instruction before initialization when invoked with
  a dummy package. Its upstream Linux x86-64 build requires AVX2; the desktop's
  i7-2600 does not report AVX2. Savepoint now checks this known Linux core
  filename before loading it and explains the missing requirement. Windows,
  renamed cores, and unknown CPU feature reports are not covered by this check.
- The host now honors the libretro `RETRO_ENVIRONMENT_SHUTDOWN` request, which
  shadPS4 uses when its emulation worker ends. A synthetic core verified that
  the host stops after the request. Linux suite: 71 passed, 2 skipped and
  1,470 subtests passed. These are host tests, not a PS4 boot.
- The shadPS4 core normally renders using its own Vulkan implementation and
  passes software frames to the frontend by default. Do not assume the Xbox
  360 experimental Vulkan bridge is needed for this default path.
- An earlier Windows package passed source tests, packaged startup and a
  synthetic core test. This did **not** test a production PS4 core or game;
  the existing package may predate the latest source changes. See
  `docs/windows-validation.md` for its precise scope.

## Work to do on the laptop

1. Check Windows version, CPU architecture and AVX2 availability using a
   reliable OS or CPU-feature check; report unknown results as unknown. Check
   the GPU, Vulkan driver and actual upstream Windows core requirements. Do not
   assume Linux requirements or the presence of Vulkan alone guarantee success.
2. Obtain the official Windows x64 shadPS4 **libretro core**, not the standalone
   GUI, from its upstream release. Verify the origin and any published digest;
   record the release, filename and SHA-256. Keep third-party binaries, firmware,
   game files and private data out of Git. Review upstream licensing before any
   redistribution. The Linux-tested archive was a different build, SHA-256
   `09c845ea03b7db6c345a742d8d606abedb04f6fe9694a7b480ed7a5b3d0d6ba7`.
3. Use a trusted, developer-published PS4 homebrew test that is compatible with
   the core, or user-supplied content. Check the core's current instructions for
   its accepted formats and any required system modules. Do not claim that a
   package was installed, decrypted, or booted without observing it. Savepoint
   does not supply firmware or automate game installation.
4. Start with a bounded source-host test and capture console output, exit code,
   and, if a frame is actually rendered, a screenshot. `python -m
   emulator_frontend.libretro_host --help` lists supported options. Then test
   through Savepoint's UI: add the title under PlayStation 4, add the core under
   **Cores & engines**, select it, and choose **Play selected**. Capture any
   error or visible result. Use a test profile and do not overwrite existing
   saves or configuration. A separate process is not a security sandbox; only
   run binaries and content whose source you trust.
5. Investigate and fix concrete missing libretro host behavior discovered by
   the test, with appropriate tests. Check dynamic video geometry and audio,
   core messages, shutdown and Windows DLL dependency loading as needed. Avoid
   enabling unrelated hardware bridges without evidence the core requests them.
   Verify display, input, audio and persistence separately; distinguish a title
   screen from interactive gameplay. If hardware or content prevents progress,
   report the exact blocker and preserve the evidence rather than claiming success.
6. Run `python -m unittest discover -s tests -v` and relevant Windows-specific
   tests. Update the project handoff and documentation with exact observed
   results and limitations. If a new Windows ZIP is requested, follow
   `packaging/README.md`; test the extracted EXE and checksum and keep license
   review separate from technical validation. Do not publish a release solely
   because packaging succeeded.

## Useful paths and links

- `emulator_frontend/libretro_host.py`: standalone host and callbacks.
- `emulator_frontend/core_requirements.py`: current Linux AVX2 preflight.
- `tests/test_libretro_host.py` and `tests/test_ps4_requirements.py`: tests.
- `docs/modern-consoles.md`: current PS4 status and setup limits.
- `packaging/README.md`: Windows package instructions.
- GitHub project: <https://github.com/LoganDoesThings/open-game-library>

Keep the user informed of the laptop's actual capabilities and what is still
needed. Commit and push completed changes when appropriate, preserving any
unrelated work already present in the Windows checkout.
