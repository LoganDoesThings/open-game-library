# Windows package validation

On November 29, 2026, the supplied Windows build source snapshot produced an experimental x86-64 package on Windows 11. The snapshot was a downloaded source tree without Git metadata, so these results cannot be attributed to a repository commit. It included a Windows packaging script and runtime changes beyond the repository revision available during this session.

## Build

The build followed the snapshot's `packaging/readme.md` and `packaging/build-windows.ps1`, using Python 3.13.1 x64, Tcl/Tk 8.6.15, PyInstaller 6.22.3, and SDL2 2.32.10 x64 from its official release. PyInstaller was installed in an isolated virtual environment. A process-only PowerShell execution-policy override allowed the downloaded script to run. Build scratch directories were placed inside the workspace after a sandbox denied access to Python's user-site directory.

The resulting `Project-Savepoint-windows-x86_64.zip` is 12,635,245 bytes. Its SHA-256 is

```text
2a8cfd831f430dac7c6e4d625d49eb51beee0547dae1c48facc63b5851bf160a
```

Extract the entire ZIP and run `Savepoint/Savepoint.exe`, retaining the adjacent files. The package excludes cores, firmware and games. The artifacts and handoff bundle are retained locally under `dist/` and have not been published as a release.

## Checks completed

- The automated suite ran 36 tests with 31 passing and five skipped. The SDL virtual-controller test passed. Three skipped tests require Linux, and two require optional RPS5E or XValkyrie integrations.
- ZIP CRC checks, the SHA-256 checksum and x64 executable metadata passed.
- The extracted executable opened its Tk window from a different working directory with an isolated application-data profile, then closed normally with exit code zero and no stderr.
- A temporary Windows DLL compiled from the repository's synthetic libretro core ran through the packaged executable and bundled SDL2 with dummy video and audio drivers.
- Two five-frame runs produced a valid 2-by-2 PPM capture and persisted save RAM across launches. A forced game rejection returned the expected error while preserving the existing save.

## Remaining validation

Production cores, actual games, physical controllers, real audio and video output, and hardware rendering remain untested in this Windows package. Xbox One gameplay remains unsupported by the normal Play button.

The package contains the project license, SDL2 license and Tk license file. Python, Tcl, PyInstaller and Microsoft runtime redistribution notices still need review and completion before public distribution. A full license audit was not completed.

The tested source snapshot must be reconciled with the repository before these results can establish a reproducible build from a committed revision.


## Follow-up source integration

The subsequent `Project-Savepoint-windows-source-current.zip` was integrated
into the local Git checkout on 2026-11-29, including the Windows packaging
script and Vulkan bridge. The historical results above describe the earlier
archive. See [current Windows validation](windows-validation.md) for the updated
source test totals and Windows GPU diagnostics.
