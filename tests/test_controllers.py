import ctypes
import unittest
from emulator_frontend.controllers import (
    ControllerError,
    ControllerMonitor,
    GamepadInput,
    normalize_input_bindings,
)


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

    def test_virtual_controller_maps_buttons_axes_and_hat(self):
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
        sdl.SDL_JoystickSetVirtualAxis.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int16]
        sdl.SDL_JoystickSetVirtualAxis.restype = ctypes.c_int
        sdl.SDL_JoystickSetVirtualHat.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint8]
        sdl.SDL_JoystickSetVirtualHat.restype = ctypes.c_int

        index = sdl.SDL_JoystickAttachVirtual(1, 4, 10, 1)
        if index < 0:
            monitor.close()
            self.skipTest('Could not create SDL virtual joystick')
        gamepad = None
        try:
            gamepad = GamepadInput(sdl)
            if index >= len(gamepad.handles):
                self.skipTest('Virtual joystick is outside the four supported player ports')
            handle = gamepad.handles[index]
            self.assertEqual(sdl.SDL_JoystickSetVirtualButton(handle, 2, 1), 0)
            self.assertEqual(sdl.SDL_JoystickSetVirtualAxis(handle, 0, 16000), 0)
            self.assertEqual(sdl.SDL_JoystickSetVirtualHat(handle, 0, 0x01), 0)
            gamepad.poll()
            self.assertEqual(gamepad.button_state(index, 1), 1)
            self.assertEqual(gamepad.button_state(index, 7), 1)
            self.assertEqual(gamepad.button_state(index, 4), 1)
            self.assertEqual(gamepad.analog_state(index, 0, 0), 16000)
            self.assertEqual(gamepad.button_state(-1, 1), 0)
            self.assertEqual(gamepad.analog_state(-1, 0, 0), 0)

            remapped = GamepadInput(sdl, bindings={"btn": {"0": 2}})
            try:
                remapped.poll()
                self.assertEqual(remapped.button_state(index, 0), 1)
            finally:
                remapped.close()
        finally:
            if gamepad:
                gamepad.close()
            sdl.SDL_JoystickDetachVirtual(index)
            monitor.close()

    def test_invalid_input_bindings_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'scancode'):
            normalize_input_bindings({"keyboard": {"0": 999}})
        with self.assertRaisesRegex(ValueError, 'SDL buttons'):
            normalize_input_bindings({"controller": {"btn": {"0": 128}}})

