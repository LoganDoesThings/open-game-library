#!/bin/bash
set -euo pipefail

project_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
if [[ "$(uname -s)" != Darwin ]]; then
  echo 'Build the macOS preview on a Mac or a macOS CI runner.' >&2
  exit 1
fi
: "${PYINSTALLER:=pyinstaller}"
: "${SDL2_LIBRARY:=$(brew --prefix sdl2)/lib/libSDL2-2.0.0.dylib}"
[[ -f "$SDL2_LIBRARY" ]] || { echo "SDL2 library not found: $SDL2_LIBRARY" >&2; exit 1; }
arch=$(uname -m)
case "$arch" in arm64|x86_64) ;; *) echo "Unsupported architecture: $arch" >&2; exit 1;; esac
output="$project_dir/dist/Savepoint-macos-$arch.app"
if [[ -e "$output" || -L "$output" ]]; then
  echo "Refusing to replace existing bundle: $output" >&2
  exit 1
fi
mkdir -p "$project_dir/dist"
build_dir=$(mktemp -d "$project_dir/dist/.savepoint-macos.XXXXXXXX")
trap 'rm -rf "$build_dir"' EXIT
cd "$project_dir"
"$PYINSTALLER" --noconfirm --clean --onedir --windowed --name Savepoint \
  --osx-bundle-identifier org.savepoint.preview \
  --distpath "$build_dir/out" --workpath "$build_dir/work" --specpath "$build_dir" \
  --add-binary "$SDL2_LIBRARY:." launcher.py
[[ -d "$build_dir/out/Savepoint.app" ]] || { echo 'App bundle was not produced.' >&2; exit 1; }
# Rename only after a successful build and do not silently overwrite another bundle.
if [[ -e "$output" || -L "$output" ]]; then echo "Output already exists: $output" >&2; exit 1; fi
mv "$build_dir/out/Savepoint.app" "$output"
echo "Built local preview: $output"
echo 'Unsigned for distribution: no Developer ID signature or notarization is provided.'
