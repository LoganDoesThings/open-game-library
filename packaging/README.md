# Package builds

## Windows x86-64 (experimental)

Build on 64-bit Windows with Python 3.10 or newer, Tk, PyInstaller, and the
64-bit SDL2 runtime. Download SDL2 from its official release and retain its
license file. The SDL2 DLL and Python must have the same architecture.
In PowerShell from the project root, with PyInstaller installed in the chosen
Python environment, run:

```powershell
python -m pip install pyinstaller
.\packaging\build-windows.ps1 -SdlDll C:\path\to\SDL2.dll -SdlLicense C:\path\to\SDL2-LICENSE.txt
```

You can also trigger the [Windows package workflow](../.github/workflows/package-windows.yml) to build the ZIP from the current Git revision and upload it to an existing draft release. The workflow verifies the SDL2 archive digest and refuses to upload to a published release.

The script produces `dist/Project-Savepoint-windows-x86_64.zip` and a SHA-256
file. Extract the entire ZIP and run `Savepoint\Savepoint.exe`; the executable
depends on files alongside it and is not a standalone single-file installer.
It does not include cores, firmware or games. It deliberately refuses to
overwrite an existing Windows archive. A Windows 11 x64 build passed startup
and synthetic-core smoke tests; see [Windows validation](../docs/windows-validation.md)
for the exact scope. Real games, production cores, controllers and hardware
rendering still require testing. Complete the distribution license review before
public distribution.
The console window is retained for diagnostic output. Xbox One support remains
experimental and the normal Play button does not run Xbox One games.

## Linux

The packaging script creates a Linux x86-64 AppImage and a ZIP containing a PyInstaller one-directory build, plus SHA-256 checksums. It bundles the Python runtime, Tk and SDL2. Emulator cores, firmware, ROMs, user configuration and saves are deliberately excluded. The AppImage and ZIP use the same user configuration directory as the source version.

The packages include the project license and third-party notices. On Debian-family build systems, the build also collects installed copyright files for identifiable bundled libraries; check `licenses/COLLECTION-INFO.txt` for unmatched items.

The packages inherit native ABI requirements from the build machine. The current artifacts were built and tested on Ubuntu with glibc 2.43; they may fail on older distributions or systems with incompatible graphics/audio drivers. Build on an older supported Linux environment to improve portability and verify it on actual target distributions before release. These are Linux x86-64 builds, not Windows or macOS packages.

Build requirements: Python with Tk and PyInstaller, SDL2 runtime and its native dependencies, `zip`, `mksquashfs`, a verified x86-64 `appimagetool`, and its verified type-2 runtime. Obtain AppImage tools from their official releases and verify the published SHA-256 digests before use.

```bash
PYINSTALLER=/path/to/pyinstaller \
APPIMAGETOOL=/path/to/appimagetool-x86_64.AppImage \
APPIMAGE_RUNTIME=/path/to/runtime-x86_64 \
packaging/build-linux.sh
```

The tools used for the current build were AppImage's continuous x86-64 releases; their GitHub release asset digests were checked before packaging. Outputs are placed in `dist/` and are not committed to Git. To run without FUSE where supported, use `APPIMAGE_EXTRACT_AND_RUN=1 ./Project-Savepoint-x86_64.AppImage`. The ZIP can be extracted and started with `Start-Savepoint.sh`.
