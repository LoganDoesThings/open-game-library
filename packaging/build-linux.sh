#!/usr/bin/env bash
set -euo pipefail
project_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
: "${PYINSTALLER:=pyinstaller}"
: "${APPIMAGETOOL:?Set APPIMAGETOOL to a verified x86_64 appimagetool executable}"
: "${APPIMAGE_RUNTIME:?Set APPIMAGE_RUNTIME to a verified x86_64 AppImage runtime}"
: "${SDL_LIBRARY:=/usr/lib/x86_64-linux-gnu/libSDL2-2.0.so.0}"
if [[ "$(uname -m)" != x86_64 ]]; then echo "Only x86_64 Linux builds are configured." >&2; exit 1; fi
if [[ ! -f "$SDL_LIBRARY" ]]; then echo "SDL2 runtime not found: $SDL_LIBRARY" >&2; exit 1; fi
for tool in file mksquashfs objdump zip; do
 if ! command -v "$tool" >/dev/null 2>&1; then
  echo "Required build tool not found: $tool. See packaging/README.md for Linux build requirements." >&2
  exit 1
 fi
done
if ! command -v "$PYINSTALLER" >/dev/null 2>&1; then
 echo "PyInstaller executable not found: $PYINSTALLER" >&2; exit 1
fi
if ! command -v "$APPIMAGETOOL" >/dev/null 2>&1; then
 echo "appimagetool executable not found: $APPIMAGETOOL" >&2; exit 1
fi
if [[ ! -f "$APPIMAGE_RUNTIME" ]]; then
 echo "AppImage runtime not found: $APPIMAGE_RUNTIME" >&2; exit 1
fi
pyinstaller_dir=$(dirname "$(command -v "$PYINSTALLER")")
pyinstaller_python=python3
if [[ -x "$pyinstaller_dir/python3" ]]; then pyinstaller_python="$pyinstaller_dir/python3"; fi
if ! "$pyinstaller_python" -c 'from PyInstaller.depend.bindepend import get_python_library_path; assert get_python_library_path()'; then
 echo 'Unable to find the Python shared library for PyInstaller. Check the Python environment and packaging/README.md.' >&2
 exit 1
fi
for output in Project-Savepoint-x86_64.AppImage Project-Savepoint-linux-x86_64.zip SHA256SUMS.txt; do
 if [[ -e "$project_dir/dist/$output" || -L "$project_dir/dist/$output" ]]; then
  echo "Refusing to overwrite existing package output: $project_dir/dist/$output. Move or back it up first." >&2
  exit 1
 fi
done
mkdir -p "$project_dir/dist"
build_dir=$(mktemp -d "$project_dir/dist/.savepoint-build.XXXXXXXX")
trap 'rm -rf "$build_dir"' EXIT
mkdir -p "$project_dir/dist" "$build_dir/appdir/usr/bin" "$build_dir/zip/Project-Savepoint"
cd "$project_dir"
"$PYINSTALLER" --noconfirm --clean --onedir --name Savepoint --distpath "$build_dir/py-dist" --workpath "$build_dir/py-work" --specpath "$build_dir" --add-binary "$SDL_LIBRARY:." launcher.py
cp -a "$build_dir/py-dist/Savepoint/." "$build_dir/appdir/usr/bin/"
cp packaging/linux-system-libraries.sh "$build_dir/appdir/usr/bin/"
cp packaging/Savepoint.desktop packaging/project-savepoint.svg packaging/project-savepoint.png "$build_dir/appdir/"
cat > "$build_dir/appdir/AppRun" <<'RUN'
#!/bin/sh
set -eu
APPDIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$APPDIR/usr/bin/linux-system-libraries.sh"
exec "$APPDIR/usr/bin/Savepoint" "$@"
RUN
chmod +x "$build_dir/appdir/AppRun"
cp -a "$build_dir/py-dist/Savepoint/." "$build_dir/zip/Project-Savepoint/"
cp packaging/linux-system-libraries.sh "$build_dir/zip/Project-Savepoint/"
cp README.md ROADMAP.md LICENSE THIRD-PARTY-NOTICES.md "$build_dir/zip/Project-Savepoint/"
cp -a docs assets packaging "$build_dir/zip/Project-Savepoint/"
mkdir -p "$build_dir/zip/Project-Savepoint/integrations/rps5e-inspector"
cp integrations/rps5e-inspector/Cargo.toml integrations/rps5e-inspector/Cargo.lock integrations/rps5e-inspector/LICENSE "$build_dir/zip/Project-Savepoint/integrations/rps5e-inspector/"
cp -a integrations/rps5e-inspector/src "$build_dir/zip/Project-Savepoint/integrations/rps5e-inspector/"
mkdir -p "$build_dir/zip/Project-Savepoint/integrations/xvalkyrie-bridge"
cp integrations/xvalkyrie-bridge/{bridge.cpp,inject.cmake,LICENSE} "$build_dir/zip/Project-Savepoint/integrations/xvalkyrie-bridge/"
mkdir -p "$build_dir/zip/Project-Savepoint/benchmarks"
cp benchmarks/README.md "$build_dir/zip/Project-Savepoint/benchmarks/"
cp -a benchmarks/results "$build_dir/zip/Project-Savepoint/benchmarks/"
cat > "$build_dir/zip/Project-Savepoint/Start-Savepoint.sh" <<'RUN'
#!/bin/sh
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$DIR/linux-system-libraries.sh"
exec "$DIR/Savepoint" "$@"
RUN
chmod +x "$build_dir/zip/Project-Savepoint/Start-Savepoint.sh"
cat > "$build_dir/zip/Project-Savepoint/PACKAGE-INFO.txt" <<'INFO'
Project Savepoint — experimental Linux x86_64 build

Run Start-Savepoint.sh to apply Linux library compatibility handling. Cores, firmware and games are not included. This build was made on the builder's Linux distribution and may not run on older distributions; see README.md and docs/getting-started.md. SDL2, Python, and Tk are bundled. Project data and logs are stored in the user's configuration directory.
INFO
mkdir -p "$build_dir/zip/Project-Savepoint/licenses" "$build_dir/appdir/usr/share/licenses/Savepoint"
cp packaging/licenses/appimage-runtime/* "$build_dir/zip/Project-Savepoint/licenses/"
cp packaging/licenses/appimage-runtime/* "$build_dir/appdir/usr/share/licenses/Savepoint/"
cp LICENSE THIRD-PARTY-NOTICES.md "$build_dir/appdir/usr/share/licenses/Savepoint/"
for license in /usr/share/doc/libsdl2-2.0-0/copyright /usr/share/doc/python3.14/copyright /usr/share/doc/libtk8.6/copyright /usr/share/doc/libtcl8.6/copyright; do
 if [[ -f "$license" ]]; then
  name=$(basename "$(dirname "$license")")-copyright
  cp "$license" "$build_dir/zip/Project-Savepoint/licenses/$name"
  cp "$license" "$build_dir/appdir/usr/share/licenses/Savepoint/$name"
 fi
done
python3 packaging/collect-licenses.py "$build_dir/py-dist/Savepoint" "$build_dir/zip/Project-Savepoint/licenses"
cp -a "$build_dir/zip/Project-Savepoint/licenses/." "$build_dir/appdir/usr/share/licenses/Savepoint/"
pyinstaller_license=$("$pyinstaller_python" -c "from importlib.metadata import distribution; d=distribution('pyinstaller'); print(next((str(d.locate_file(f)) for f in (d.files or []) if f.name == 'COPYING.txt'), ''))")
if [[ -z "$pyinstaller_license" || ! -f "$pyinstaller_license" ]]; then
 echo 'PyInstaller COPYING.txt was not found in the build environment.' >&2; exit 1
fi
cp "$pyinstaller_license" "$build_dir/zip/Project-Savepoint/licenses/pyinstaller-COPYING.txt"
cp "$pyinstaller_license" "$build_dir/appdir/usr/share/licenses/Savepoint/pyinstaller-COPYING.txt"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$APPIMAGETOOL" --runtime-file "$APPIMAGE_RUNTIME" "$build_dir/appdir" "$build_dir/Project-Savepoint-x86_64.AppImage"
(cd "$build_dir/zip" && zip -q -9 -r "$build_dir/Project-Savepoint-linux-x86_64.zip" Project-Savepoint)
(cd "$build_dir" && sha256sum Project-Savepoint-x86_64.AppImage Project-Savepoint-linux-x86_64.zip > SHA256SUMS.txt)
# Hard links publish without overwriting even if another build finishes first.
for output in Project-Savepoint-x86_64.AppImage Project-Savepoint-linux-x86_64.zip SHA256SUMS.txt; do
 ln "$build_dir/$output" "$project_dir/dist/$output"
done
