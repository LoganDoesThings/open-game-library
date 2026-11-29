# Linux package build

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

Windows source-snapshot build results from November 29, 2026 are recorded in [the validation report](../docs/windows-package-validation.md). The report identifies the tested snapshot, checks, and remaining limitations.
