# Project Savepoint handoff

Updated 2026-11-30 for continuing this project with Codex or Copilot on Linux.

## Canonical project

Use the Git checkout, not the older extracted Windows source snapshot:

- Windows checkout: `C:\Users\Logan\Documents\GitHub\open-game-library`
- Remote: `https://github.com/LoganDoesThings/open-game-library`
- Main branch before this task: `760fdfb` (`Fix Windows license checks and preserve pinned license bytes`)
- The extracted copy under `Downloads\Project-Savepoint-windows-build-source` predates the current source and has no Git metadata.

This handoff is intentionally project-scoped. It records the current task and relevant project history, not unrelated machine-wide Codex conversations, credentials, or personal data.

## Current task

Polish the Windows desktop UI without changing its feature set. The current source changes give the window its Savepoint name, use a themed and keyboard-accessible sidebar, and center/adapt the initial window size to the display. Changes are in `emulator_frontend/app.py`.

The user also requested a readable continuation file, local project files, and a confirmation of Xbox One status and packaging. Keep project files and any updated build outputs in this checkout's `dist/`; preserve prior artifacts rather than silently replacing them.

## Xbox One status

- The normal Play action treats Xbox One as library-only. There is no working in-app Xbox One launch path.
- `emulator_frontend/xbox_one_backend.py` is an experimental Windows worker. It validates an unpacked executable or title manifest and asks a bridge for its capability; XVC/XVD packages are rejected.
- The optional XValkyrie bridge is separately built, GPL-3.0-only, and not included in the Windows app ZIP. The packaged app includes the Python worker, not the bridge executable.
- Windows CI built the execution-enabled bridge and passed worker, capability, and malformed-PE preflight checks. Local test artifacts also show the worker rejecting unsupported package and malformed executable inputs.
- No Xbox One title was executed or shown compatible. Graphics, audio, input, saves, title compatibility, and execution safety are not validated. The separate process is not a security sandbox; do not run untrusted content.
- See `docs/xvalkyrie-bridge.md` and `docs/xbox-one-windows-laptop-test.md` for scope and setup.

## Windows package

The latest existing package and checksum are under `dist/`. Confirm both against
`dist/Project-Savepoint-windows-x86_64.sha256` before relying on them. The
Windows build script pins Python 3.13.17 x64, PyInstaller 6.22.3, SDL2 2.32.10
x64, and associated license texts. It refuses to overwrite an existing output.
The packaged worker's `--help` command starts, but the optional bridge is not
shipped and Xbox gameplay is not supported.

Current package: `dist/Project-Savepoint-windows-x86_64.zip`, 11,981,145 bytes.
SHA-256: `9565944692482d704121e12b113e58aea5763563884e6ba14abc59d81c1d0c0f`.
The archive passed CRC and checksum checks; the extracted UI opened with the
Savepoint title and closed normally. The prior archive and checksum are
preserved under `dist/previous-before-ui-20261130/`.

The package excludes games, cores, firmware, and the optional XValkyrie bridge.
Review `docs/windows-validation.md` for the tested scope and outstanding
redistribution review. Do not describe the package as Xbox-compatible.

## Validation and continuation

Run the project tests from the repository root:

```sh
python3 -m unittest discover -s tests -q
```

Run the desktop app from source with:

```sh
python3 -m emulator_frontend.app
```

The Windows app was smoke-tested from source after the UI changes by creating
the Tk window, checking the Savepoint title, and switching navigation pages.
The project test suite passed with platform/optional skips. Verify the final
Windows archive separately if it is rebuilt.

Recent project history and test evidence are documented in
`dist/WINDOWS-BUILD-HANDOFF.txt`, `dist/xbox-one-laptop-test/`, and the Windows
validation docs. Never copy game files, firmware, saves, credentials, or
unsanitized personal paths into a handoff.
