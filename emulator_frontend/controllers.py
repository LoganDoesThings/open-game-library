"""Optional SDL2 joystick diagnostics; emulator input settings remain separate."""
from __future__ import annotations

import ctypes
import ctypes.util
import sys


class ControllerError(Exception):
    pass


class ControllerMonitor:
    """Read connected SDL joystick devices without grabbing input."""
    def __init__(self):
        name = ctypes.util.find_library("SDL2") or ctypes.util.find_library("SDL2-2.0")
        if not name:
            names = {"win32": "SDL2.dll", "darwin": "libSDL2.dylib"}
            name = names.get(sys.platform)
        if not name:
            raise ControllerError("SDL2 was not found. Install the SDL2 runtime to test controllers.")
        try:
            self.sdl = ctypes.CDLL(name)
            self._configure()
            if self.sdl.SDL_InitSubSystem(0x00000200) != 0:  # SDL_INIT_JOYSTICK
                raise ControllerError("SDL2 could not initialize joystick input.")
        except (OSError, AttributeError) as exc:
            raise ControllerError(f"Could not load SDL2 controller support: {exc}") from exc
        self.handles = []

    def _configure(self):
        sdl = self.sdl
        signatures = {
            "SDL_InitSubSystem": ([ctypes.c_uint32], ctypes.c_int),
            "SDL_QuitSubSystem": ([ctypes.c_uint32], None),
            "SDL_NumJoysticks": ([], ctypes.c_int),
            "SDL_JoystickUpdate": ([], None),
            "SDL_JoystickOpen": ([ctypes.c_int], ctypes.c_void_p),
            "SDL_JoystickClose": ([ctypes.c_void_p], None),
            "SDL_JoystickName": ([ctypes.c_void_p], ctypes.c_char_p),
            "SDL_JoystickGetAttached": ([ctypes.c_void_p], ctypes.c_int),
            "SDL_JoystickNumButtons": ([ctypes.c_void_p], ctypes.c_int),
            "SDL_JoystickNumAxes": ([ctypes.c_void_p], ctypes.c_int),
            "SDL_JoystickNumHats": ([ctypes.c_void_p], ctypes.c_int),
            "SDL_JoystickGetButton": ([ctypes.c_void_p, ctypes.c_int], ctypes.c_uint8),
            "SDL_JoystickGetAxis": ([ctypes.c_void_p, ctypes.c_int], ctypes.c_int16),
            "SDL_JoystickGetHat": ([ctypes.c_void_p, ctypes.c_int], ctypes.c_uint8),
        }
        for function, (args, result) in signatures.items():
            fn = getattr(sdl, function)
            fn.argtypes, fn.restype = args, result

    def refresh(self):
        self._close_handles()
        count = self.sdl.SDL_NumJoysticks()
        if count < 0:
            raise ControllerError("SDL2 could not enumerate controllers.")
        self.handles = [handle for index in range(count)
                        if (handle := self.sdl.SDL_JoystickOpen(index))]
        return [self.name(handle) for handle in self.handles]

    def name(self, handle):
        raw = self.sdl.SDL_JoystickName(handle)
        return raw.decode("utf-8", errors="replace") if raw else "Unknown controller"

    def read(self, index):
        if index < 0 or index >= len(self.handles):
            return "Select a controller, then press a button or move a stick."
        s = self.sdl
        s.SDL_JoystickUpdate()
        handle = self.handles[index]
        if not s.SDL_JoystickGetAttached(handle):
            return "Controller disconnected. Select Refresh devices."
        buttons = [str(i) for i in range(min(128, max(0, s.SDL_JoystickNumButtons(handle)))) if s.SDL_JoystickGetButton(handle, i)]
        axes = [f"{i}: {s.SDL_JoystickGetAxis(handle, i)}" for i in range(min(32, max(0, s.SDL_JoystickNumAxes(handle))))]
        hats = [f"{i}: {s.SDL_JoystickGetHat(handle, i)}" for i in range(min(16, max(0, s.SDL_JoystickNumHats(handle))))]
        return f"Pressed buttons: {', '.join(buttons) or 'none'}\nAxes: {', '.join(axes) or 'none'}\nHats: {', '.join(hats) or 'none'}"

    def _close_handles(self):
        for handle in self.handles:
            self.sdl.SDL_JoystickClose(handle)
        self.handles = []

    def close(self):
        self._close_handles()
        self.sdl.SDL_QuitSubSystem(0x00000200)
