# Xbox One bridge: Windows laptop test

This is a development check for Savepoint's optional XValkyrie bridge. The
normal Play button does not launch Xbox One titles. A successful build or
preflight does not demonstrate game execution.

## Prepare

Open the Savepoint source checkout in the laptop's Codex session. Use a fresh
folder for the XValkyrie source and build, separate from the Savepoint checkout.
Windows 10/11 x64, Visual Studio 2022 Desktop C++, Git, CMake 3.25+, and Python
3 are required. The bridge depends on GPL-3.0-only code and is not bundled with
Savepoint. XValkyrie fetches third-party build dependencies during configuration.

The reference build is the manual GitHub Actions workflow
`.github/workflows/xbox-one-bridge.yml`: it checks out XValkyrie revision
`66e6cafaac631539e446f43a0d5c211bcd7c2aef`, configures with
`SAVEPOINT_XV_EXPERIMENTAL_EXECUTION=ON`, builds the bridge, checks protocol
capabilities, and inspects a synthetic malformed PE. The successful CI run is
linked from `docs/xvalkyrie-bridge.md`.

## Test sequence

1. Run the worker tests: `python -m unittest discover -s tests -p test_xbox_one_backend.py -v`.
2. Build the bridge by following the workflow's configure and build steps.
   Normalize Windows paths passed to CMake to forward slashes as in the workflow.
3. Run `savepoint-xvalkyrie-bridge.exe capabilities` and confirm protocol 1 and
   `execution: true` and `preflight: true`. Run `inspect` on a small synthetic malformed PE and
   confirm it reports an invalid image. These steps do not execute a title.
4. If a trusted compatible unpacked title executable or manifest is available,
   first run the Savepoint worker without `--execute`:
   `python -m emulator_frontend.xbox_one_backend --bridge PATH_TO_BRIDGE_EXE --game PATH_TO_TITLE`.
   Use a separate Windows user-data directory for the experiment. A successful
   response means that XValkyrie classified it as an Xbox One candidate with
   a statically resolved import plan; it does not establish compatibility or
   run the game. Older bridges without `preflight: true` must be rebuilt.
   XVC/XVD packages are not supported.
5. Only after reviewing the specific title and the execution boundary, a
   separate authorized execution trial may use `--execute`. XValkyrie's guest
   code executes without a security sandbox; a separate process and offline
   network setting do not make untrusted code safe. Record exit status, output,
   graphics, audio, input and save behavior separately. Never commit game files,
   firmware, saves, private paths or credentials.

Record Windows version, hardware, Savepoint commit, XValkyrie revision and
sanitized logs with the result. Do not mark Xbox One playable based on a build,
capability response, or preflight alone.

## December 1 Windows validation

The existing pinned XValkyrie checkout was rebuilt successfully on Windows 11
x64 build 28120 using Visual Studio 2022 and CMake 4.4.5. The laptop has a Ryzen
7 3700U and AMD Radeon graphics (driver 31.0.21923.14000). The new `preflight`
command never invokes the execution runtime and returns nonzero unless the
upstream classifier identifies a runnable Xbox One target. `inspect` retains
its existing informational exit behavior.

All nine worker/native tests passed, including actual native rejection of a
four-byte MZ executable with a Unicode filename, an invalid manifest, and the
Python Windows executable. Rejected worker preflight did not create storage.
The source suite passed 74 tests with five skipped when the optional native
bridge test was enabled. No guest code was executed. Missing-import rejection
and positive real-title readiness still need title-specific native fixtures;
mocked worker success tests are not game compatibility evidence.

Local output is under `dist/xbox-one-laptop-test/bridge/`, with a report in
`dist/xbox-one-laptop-test/RESULTS.md`. It is a separate experimental build,
not bundled in the Windows app ZIP or published as a release. A trusted,
compatible unpacked title is required before the next execution trial.
