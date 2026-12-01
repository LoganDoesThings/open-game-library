#!/bin/sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)

if command -v python3.13 >/dev/null 2>&1; then
    python=$(command -v python3.13)
elif command -v python3 >/dev/null 2>&1; then
    python=$(command -v python3)
else
    echo "Python 3.10+ with Tk is required. Install a macOS Python distribution that includes Tk." >&2
    exit 1
fi

sdl2_lib="$(brew --prefix sdl2)/lib"

if ! "$python" -c 'import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
    echo "Python 3.10+ with Tk is required. Install a macOS Python distribution that includes Tk." >&2
    echo "Homebrew SDL2 can be installed with:" >&2
    echo "  brew bundle --file=\"$project_dir/packaging/macos/Brewfile\"" >&2
    exit 1
fi

export DYLD_LIBRARY_PATH="$sdl2_lib${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"
cd "$project_dir"
exec "$python" -m emulator_frontend.app
