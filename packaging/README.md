# Package builds

## Windows x86-64 (experimental)

Build on 64-bit Windows with Python 3.13.17 x64, OpenSSL 3.5.9, Tcl/Tk,
PyInstaller 6.22.3, and SDL2 2.32.10 x64. These versions are pinned so the
bundled files match the license inventory in
[`licenses/windows/SOURCES.md`](licenses/windows/SOURCES.md). Download SDL2
from its official release; the pinned SDL2 license text is included in this
repository.
In PowerShell from the project root, with PyInstaller installed in the chosen
Python environment, run:

```powershell
python -m pip install PyInstaller==6.22.3
.\packaging\build-windows.ps1 -SdlDll C:\path\to\SDL2.dll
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
The package includes the upstream dependency license texts, but the
Microsoft-specific redistribution and end-user agreement requirements have
not been cleared; keep the Windows release unpublished until they are reviewed.

## Linux

The packaging script creates a Linux x86-64 AppImage and a ZIP containing a PyInstaller one-directory build, plus SHA-256 checksums. It bundles the Python runtime, Tk and SDL2. Emulator cores, firmware, ROMs, user configuration and saves are deliberately excluded. The AppImage and ZIP use the same user configuration directory as the source version.

The packages include the project license and third-party notices, including
the AppImage runtime and statically linked component license texts. On
Debian-family build systems, the build matches each bundled native library by
SHA-256 to package-owned files before collecting copyright notices; check
`licenses/COLLECTION-INFO.txt` for unmatched items.

The packages inherit native ABI requirements from the build machine. Earlier artifacts used Ubuntu with glibc 2.43; check each release's build notes for its baseline. They may fail on older distributions or systems with incompatible graphics/audio drivers. The AppImage and ZIP launch scripts prefer the system OpenSSL 3 crypto library when available to reduce conflicts with newer system libraries loaded by cores; otherwise they use the bundled copy. Launch the ZIP with `Start-Savepoint.sh` to use this compatibility handling. Build on an older supported Linux environment to improve portability and verify it on actual target distributions before release. These are Linux x86-64 builds, not Windows or macOS packages.

Build requirements: Python with Tk, its matching shared library and PyInstaller, SDL2 runtime and its native dependencies, `file`, `zip`, `mksquashfs`, `objdump`, a verified x86-64 `appimagetool`, and its verified type-2 runtime. On Ubuntu 22.04 with system Python 3.10, the shared library is provided by `libpython3.10`; the `file`, `squashfs-tools`, and `binutils` packages provide the corresponding utilities. Install the library matching the Python interpreter used by PyInstaller. Obtain AppImage tools from their official releases and verify the published SHA-256 digests before use.

```bash
PYINSTALLER=/path/to/pyinstaller \
APPIMAGETOOL=/path/to/appimagetool-x86_64.AppImage \
APPIMAGE_RUNTIME=/path/to/runtime-x86_64 \
packaging/build-linux.sh
```

The tools used for the current build were AppImage's continuous x86-64 releases; their GitHub release asset digests were checked before packaging. Outputs are placed in `dist/` and are not committed to Git. To run without FUSE where supported, use `APPIMAGE_EXTRACT_AND_RUN=1 ./Project-Savepoint-x86_64.AppImage`. The ZIP can be extracted and started with `Start-Savepoint.sh`.

The Linux build refuses to overwrite existing artifacts or `SHA256SUMS.txt`.
Move or back them up before rebuilding. Both packages are built in a temporary
directory before publication; an interrupted publication can leave partial
outputs in `dist/`, so check the checksum file before using them.
