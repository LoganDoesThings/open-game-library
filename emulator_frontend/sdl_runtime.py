"""Locate SDL2, including copies shipped in frozen application builds."""
import ctypes.util
from pathlib import Path
import sys


def find_sdl2():
    bundle = getattr(sys, '_MEIPASS', None)
    if bundle:
        for filename in ('libSDL2-2.0.so.0', 'SDL2.dll', 'libSDL2.dylib', 'libSDL2-2.0.0.dylib'):
            path = Path(bundle) / filename
            if path.is_file():
                return str(path)
    return (ctypes.util.find_library('SDL2') or ctypes.util.find_library('SDL2-2.0') or
            {'win32': 'SDL2.dll', 'darwin': 'libSDL2.dylib'}.get(sys.platform))
