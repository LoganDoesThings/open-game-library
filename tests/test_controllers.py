import ctypes
import unittest
from emulator_frontend.controllers import (
    ControllerError,
    ControllerMonitor,
    GamepadInput,
    STANDARD_BTN_MAP,
    normalize_input_bindings,
)
from emulator_frontend.sdl_runtime import find_sdl2


class ControllerTests(unittest.TestCase):
    def test_existing_keyboard_overrides_and_right_stick_remapping(self):
        bindings = normalize_input_bindings({'keyboard': {'8': 30, '18': 7}})
        self.assertEqual(bindings['keyboard'][8], 30)
        self.assertEqual(bindings['keyboard'][18], 7)
        self.assertEqual(bindings['keyboard'][12], 225)

    def test_standard_gamecontroller_mapping_uses_normalized_buttons_and_axes(self):
        class SDLJoystickGUID(ctypes.Structure):
            _fields_ = [("data", ctypes.c_uint8 * 16)]

        name = find_sdl2()
        if not name:
            self.skipTest("SDL2 runtime is unavailable")
        try:
            sdl = ctypes.CDLL(name)
            sdl.SDL_InitSubSystem.argtypes = [ctypes.c_uint32]
            sdl.SDL_InitSubSystem.restype = ctypes.c_int
            sdl.SDL_QuitSubSystem.argtypes = [ctypes.c_uint32]
            sdl.SDL_JoystickAttachVirtual.argtypes = [ctypes.c_int] * 4
            sdl.SDL_JoystickAttachVirtual.restype = ctypes.c_int
        except AttributeError as exc:
            self.skipTest(f"SDL virtual controller API unavailable: {exc}")
        if sdl.SDL_InitSubSystem(0x00000200) != 0:
            self.skipTest("SDL joystick subsystem could not initialize")

        sdl.SDL_JoystickDetachVirtual.argtypes = [ctypes.c_int]
        sdl.SDL_JoystickDetachVirtual.restype = ctypes.c_int
        sdl.SDL_JoystickGetDeviceGUID.argtypes = [ctypes.c_int]
        sdl.SDL_JoystickGetDeviceGUID.restype = SDLJoystickGUID
        sdl.SDL_JoystickGetGUIDString.argtypes = [
            SDLJoystickGUID, ctypes.POINTER(ctypes.c_char), ctypes.c_int,
        ]
        sdl.SDL_GameControllerAddMapping.argtypes = [ctypes.c_char_p]
        sdl.SDL_GameControllerAddMapping.restype = ctypes.c_int
        sdl.SDL_IsGameController.argtypes = [ctypes.c_int]
        sdl.SDL_IsGameController.restype = ctypes.c_int
        sdl.SDL_JoystickOpen.argtypes = [ctypes.c_int]
        sdl.SDL_JoystickOpen.restype = ctypes.c_void_p
        sdl.SDL_JoystickClose.argtypes = [ctypes.c_void_p]
        sdl.SDL_JoystickSetVirtualButton.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_uint8,
        ]
        sdl.SDL_JoystickSetVirtualButton.restype = ctypes.c_int
        sdl.SDL_JoystickSetVirtualAxis.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int16,
        ]
        sdl.SDL_JoystickSetVirtualAxis.restype = ctypes.c_int

        index = sdl.SDL_JoystickAttachVirtual(1, 4, 10, 1)
        if index < 0:
            sdl.SDL_QuitSubSystem(0x00000200)
            self.skipTest("Could not create SDL virtual game controller")
        if index >= 4:
            sdl.SDL_JoystickDetachVirtual(index)
            sdl.SDL_QuitSubSystem(0x00000200)
            self.skipTest("Virtual controller is outside the four supported player ports")
        gamepad = None
        joystick = None
        try:
            guid = ctypes.create_string_buffer(33)
            sdl.SDL_JoystickGetGUIDString(
                sdl.SDL_JoystickGetDeviceGUID(index), guid, len(guid),
            )
            mapping = (
                guid.value.decode() +
                ",Savepoint Virtual,a:b0,b:b1,x:b2,y:b3,leftx:a0,lefty:a1,"
                "rightx:a2,righty:a3,leftshoulder:b4,rightshoulder:b5,"
                "back:b6,start:b7,leftstick:b8,rightstick:b9,"
                "lefttrigger:+a2,righttrigger:+a3,"
                "dpup:h0.1,dpdown:h0.4,dpleft:h0.8,dpright:h0.2"
            ).encode()
            self.assertGreaterEqual(sdl.SDL_GameControllerAddMapping(mapping), 0)
            self.assertTrue(sdl.SDL_IsGameController(index))

            gamepad = GamepadInput(sdl)
            joystick = sdl.SDL_JoystickOpen(index)
            self.assertTrue(joystick)
            self.assertEqual(sdl.SDL_JoystickSetVirtualButton(joystick, 1, 1), 0)
            self.assertEqual(sdl.SDL_JoystickSetVirtualAxis(joystick, 0, 16000), 0)
            gamepad.poll()
            port = index
            self.assertEqual(gamepad.button_state(port, 8), 1)
            self.assertEqual(gamepad.analog_state(port, 0, 0), 16000)
            self.assertEqual(STANDARD_BTN_MAP[8], 1)
        finally:
            if joystick:
                sdl.SDL_JoystickClose(joystick)
            if gamepad:
                gamepad.close()
            sdl.SDL_JoystickDetachVirtual(index)
            sdl.SDL_QuitSubSystem(0x00000200)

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
            gamepad = GamepadInput(sdl, bindings={"btn": {"0": 2}})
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

