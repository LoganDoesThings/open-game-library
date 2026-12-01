#!/bin/sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
python="$(brew --prefix python@3.13)/bin/python3.13"
sdl2_lib="$(brew --prefix sdl2)/lib"

if ! "$python" -c 'import tkinter' >/dev/null 2>&1; then
    echo "Tk is unavailable. Install the project dependencies with:" >&2
    echo "  brew bundle --file=\"$project_dir/packaging/macos/Brewfile\"" >&2
    exit 1
fi

export DYLD_LIBRARY_PATH="$sdl2_lib${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"
cd "$project_dir"
exec "$python" -m emulator_frontend.app
