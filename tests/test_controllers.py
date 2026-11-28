import ctypes
import unittest
from emulator_frontend.controllers import ControllerError, ControllerMonitor


class ControllerTests(unittest.TestCase):
    def test_sdl_virtual_controller_input(self):
        try:
            monitor = ControllerMonitor()
        except ControllerError as exc:
            self.skipTest(str(exc))
        sdl = monitor.sdl
        if not hasattr(sdl, 'SDL_JoystickAttachVirtual'):
            monitor.close()
            self.skipTest('SDL2 does not support virtual joysticks')
        sdl.SDL_JoystickAttachVirtual.argtypes = [ctypes.c_int] * 4
        sdl.SDL_JoystickAttachVirtual.restype = ctypes.c_int
        sdl.SDL_JoystickDetachVirtual.argtypes = [ctypes.c_int]
        sdl.SDL_JoystickDetachVirtual.restype = ctypes.c_int
        sdl.SDL_JoystickSetVirtualButton.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint8]
        sdl.SDL_JoystickSetVirtualButton.restype = ctypes.c_int
        index = sdl.SDL_JoystickAttachVirtual(1, 2, 4, 1)
        if index < 0:
            monitor.close()
            self.skipTest('Could not create SDL virtual joystick')
        handle = None
        try:
            names = monitor.refresh()
            self.assertEqual(len(names), len(monitor.handles))
            handle = sdl.SDL_JoystickOpen(index)
            self.assertTrue(handle)
            self.assertEqual(sdl.SDL_JoystickSetVirtualButton(handle, 2, 1), 0)
            # The newly attached device is last in SDL's device list.
            self.assertIn('Pressed buttons: 2', monitor.read(len(monitor.handles) - 1))
        finally:
            if handle:
                sdl.SDL_JoystickClose(handle)
            sdl.SDL_JoystickDetachVirtual(index)
            monitor.close()

