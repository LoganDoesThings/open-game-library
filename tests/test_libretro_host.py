import ctypes
import ctypes.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from emulator_frontend.libretro_host import Host, CoreMessage
from emulator_frontend.libretro_types import HardwareRender
from emulator_frontend.vulkan_core import NegotiationV1


class LibretroHostTests(unittest.TestCase):
    def test_mgba_gba_short_save_restores_and_only_replaces_matching_size(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as directory:
            host = object.__new__(Host)
            host.save_dir = Path(directory)
            host.game_path = Path('game.gba')
            host.core_name = b'mGBA'
            host.partial_save_size = None
            memory = ctypes.create_string_buffer(131072)
            host.core = Mock()
            host.core.retro_get_memory_data.return_value = ctypes.addressof(memory)
            host.core.retro_get_memory_size.return_value = len(memory)
            save = host.save_dir / 'save.ram'
            original = b'\x42' * 32768
            save.write_bytes(original)
            host.restore_save()
            self.assertEqual(memory.raw[:32768], original)
            with self.assertRaisesRegex(RuntimeError, 'refusing to overwrite'):
                host.write_save()
            self.assertEqual(save.read_bytes(), original)
            host.core.retro_get_memory_size.return_value = 32768
            host.write_save()
            self.assertEqual(save.read_bytes(), original)

    def test_short_save_is_rejected_for_other_cores(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as directory:
            host = object.__new__(Host)
            host.save_dir = Path(directory)
            host.game_path = Path('game.gba')
            host.core_name = b'Another core'
            memory = ctypes.create_string_buffer(131072)
            host.core = Mock()
            host.core.retro_get_memory_data.return_value = ctypes.addressof(memory)
            host.core.retro_get_memory_size.return_value = len(memory)
            save = host.save_dir / 'save.ram'; save.write_bytes(b'\x42' * 32768)
            with self.assertRaisesRegex(RuntimeError, 'size does not match'):
                host.restore_save()
            self.assertEqual(save.stat().st_size, 32768)

    def test_audio_batch_bounds_and_queue_failure(self):
        from unittest.mock import Mock
        host = object.__new__(Host)
        host.audio_device = 1
        host.audio_frames_received = host.audio_frames_queued = 0
        host.audio_queue_error = False
        host.s = Mock()
        host.s.SDL_GetQueuedAudioSize.return_value = 0
        host.s.SDL_QueueAudio.return_value = -1
        samples = (ctypes.c_int16 * 2)(0, 0)
        self.assertEqual(host.audio_batch(None, 1), 0)
        self.assertEqual(host.audio_batch(samples, 65537), 0)
        self.assertEqual(host.audio_batch(samples, 1), 1)
        self.assertEqual(host.audio_frames_received, 1)
        self.assertEqual(host.audio_frames_queued, 0)
        self.assertTrue(host.audio_queue_error)

    def test_cleanup_error_results_in_failure_exit_code(self):
        from unittest.mock import Mock, patch
        from emulator_frontend.libretro_host import main
        host = Mock()
        host.close.side_effect = OSError('save failed')
        with patch('sys.argv', ['host', '--core', 'core', '--game', 'game']), \
                patch('emulator_frontend.libretro_host.Host', return_value=host), \
                patch('sys.stderr'):
            self.assertEqual(main(), 1)
        host.run.assert_called_once()

    def test_oversized_existing_save_is_rejected_without_replacement(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as directory:
            host = object.__new__(Host)
            host.save_dir = Path(directory)
            memory = ctypes.create_string_buffer(4)
            host.core = Mock()
            host.core.retro_get_memory_data.return_value = ctypes.addressof(memory)
            host.core.retro_get_memory_size.return_value = 4
            save = host.save_dir / 'save.ram'
            save.write_bytes(b'12345')
            with self.assertRaisesRegex(RuntimeError, 'size does not match'):
                host.restore_save()
            self.assertEqual(save.read_bytes(), b'12345')

    def test_core_message_is_reported(self):
        from unittest.mock import patch
        host = object.__new__(Host)
        message = CoreMessage(b'Cannot load encrypted content', 120)
        with patch('builtins.print') as output:
            self.assertTrue(host.environment(6, ctypes.byref(message)))
        output.assert_called_once_with('Core message:', 'Cannot load encrypted content', flush=True)

    def test_extended_core_message_is_reported(self):
        from unittest.mock import patch
        host = object.__new__(Host)
        message = CoreMessage(b'Failed to load game', 1000)
        with patch('builtins.print') as output:
            self.assertTrue(host.environment(60, ctypes.byref(message)))
        output.assert_called_once_with('Core message:', 'Failed to load game', flush=True)

    def test_pointer_uses_visible_frame_and_ignores_black_borders(self):
        class SDL:
            x, y = 500, 450
            def SDL_GetMouseState(self, x, y):
                ctypes.cast(x, ctypes.POINTER(ctypes.c_int))[0] = self.x
                ctypes.cast(y, ctypes.POINTER(ctypes.c_int))[0] = self.y
                return 1
            def SDL_GetWindowSize(self, window, w, h):
                ctypes.cast(w, ctypes.POINTER(ctypes.c_int))[0] = 1000
                ctypes.cast(h, ctypes.POINTER(ctypes.c_int))[0] = 600
        host = object.__new__(Host)
        host.s, host.window, host.frame_size = SDL(), 1, (400, 480)
        self.assertEqual(host.input_state(0, 6, 0, 2), 1)
        self.assertGreater(host.input_state(0, 6, 0, 1), 15000)
        host.s.x = 50
        self.assertEqual(host.input_state(0, 6, 0, 2), 0)

    def test_opengl_context_destroy_precedes_unload_and_context_release(self):
        from unittest.mock import Mock
        host = object.__new__(Host)
        events = []
        host.loaded = True
        host.save_writes_allowed = True
        host.write_save = lambda: events.append('save')
        host.hardware = Mock()
        host.hardware.notify_context_destroy.side_effect = lambda: events.append('context_destroy')
        host.hardware.close.side_effect = lambda: events.append('context_release')
        host.core = Mock()
        host.core.retro_unload_game.side_effect = lambda: events.append('unload')
        host.core.retro_deinit.side_effect = lambda: events.append('deinit')
        host.initialized = True
        host.vulkan = host.gamepad = host.window = host.texture = host.renderer = None
        host.audio_device = 0
        host.s = Mock()
        host.close()
        self.assertEqual(events, ['save', 'context_destroy', 'unload', 'context_release', 'deinit'])

    def test_vulkan_hardware_request_requires_opt_in_and_reset_callback(self):
        host = object.__new__(Host)
        host.experimental_vulkan = False
        host.hardware_render_requested = False
        host.hardware_request = None
        request = HardwareRender()
        request.context_type = 6
        request.context_reset = 1
        data = ctypes.cast(ctypes.byref(request), ctypes.c_void_p)

        self.assertFalse(host.environment(14, data))
        self.assertTrue(host.hardware_render_requested)

        host.experimental_vulkan = True
        self.assertTrue(host.environment(14, data))
        self.assertEqual(host.hardware_request.context_type, 6)
        self.assertEqual(host.hardware_request.context_reset, 1)

        request.context_reset = None
        self.assertFalse(host.environment(14, data))

    def test_vulkan_context_preference_and_negotiation_are_validated(self):
        host = object.__new__(Host)
        host.experimental_vulkan = True
        host.vulkan_negotiation = None
        preferred = ctypes.c_uint()
        self.assertTrue(host.environment(56, ctypes.byref(preferred)))
        self.assertEqual(preferred.value, 6)

        negotiation = NegotiationV1(0, 1, 1, 2, 3)
        data = ctypes.cast(ctypes.byref(negotiation), ctypes.c_void_p)
        self.assertTrue(host.environment(43 | 0x10000, data))
        self.assertEqual(host.vulkan_negotiation.interface_type, 0)
        self.assertEqual(host.vulkan_negotiation.interface_version, 1)
        self.assertEqual(host.vulkan_negotiation.create_device, 2)

        negotiation.interface_type = 1
        self.assertFalse(host.environment(43 | 0x10000, data))

        class VulkanStub:
            interface = ctypes.c_int()

        host.vulkan = VulkanStub()
        interface = ctypes.c_void_p()
        self.assertTrue(host.environment(41 | 0x10000, ctypes.byref(interface)))
        self.assertEqual(interface.value, ctypes.addressof(host.vulkan.interface))

    def test_keyboard_bindings_route_to_libretro_button_ids(self):
        host = object.__new__(Host)
        host.keyboard_bindings = {0: 30}
        host.keys = (ctypes.c_uint8 * 512)()
        host.keys[30] = 1
        host.gamepad = None
        host.window = None
        self.assertEqual(host.input_state(0, 1, 0, 0), 1)
        self.assertEqual(host.input_state(0, 1, 0, 8), 0)
        self.assertEqual(host.input_state(1, 1, 0, 0), 0)

    def test_keyboard_direction_can_drive_left_analog_stick(self):
        host = object.__new__(Host)
        host.keyboard_bindings = {4: 10, 5: 11, 6: 12, 7: 13}
        host.keys = (ctypes.c_uint8 * 512)()
        host.keys[12] = 1
        host.gamepad = None
        self.assertEqual(host.input_state(0, 5, 0, 0), -32767)
        self.assertEqual(host.input_state(0, 5, 1, 0), 0)

    def test_gamecube_right_stick_and_trigger_keyboard_bindings(self):
        from emulator_frontend.controllers import normalize_input_bindings
        host = object.__new__(Host)
        host.keyboard_bindings = normalize_input_bindings()['keyboard']
        host.keys = (ctypes.c_uint8 * 512)()
        host.gamepad = None
        host.keys[13] = 1  # J: right stick left
        host.keys[225] = 1  # left Shift: GameCube L
        self.assertEqual(host.input_state(0, 5, 1, 0), -32767)
        self.assertEqual(host.input_state(0, 1, 0, 12), 1)
        self.assertEqual(host.input_state(0, 1, 0, 16), 0)
        host.keys[15] = 1  # Opposite directions cancel.
        self.assertEqual(host.input_state(0, 5, 1, 0), 0)

    def test_wii_gamecube_movement_and_attacks_can_be_held_independently(self):
        from emulator_frontend.controllers import normalize_input_bindings
        host = object.__new__(Host)
        host.keyboard_bindings = normalize_input_bindings()['keyboard']
        host.keys = (ctypes.c_uint8 * 512)()
        host.gamepad = None
        host.system = 'Wii'
        host.core_name = b'dolphin-emu'
        host.settings = {'wii_controller': 'GameCube'}
        for scancode, axis, expected in ((82, 1, -32767), (81, 1, 32767),
                                         (80, 0, -32767), (79, 0, 32767)):
            with self.subTest(scancode=scancode):
                host.keys[scancode] = 1
                self.assertEqual(host.input_state(0, 5, 0, axis), expected)
                host.keys[scancode] = 0
        host.keys[224] = host.keys[79] = 1  # Left Ctrl + Right: half tilt.
        self.assertEqual(host.input_state(0, 5, 0, 0), 16384)
        host.keys[224] = host.keys[79] = 0
        # Up + B remains held across polls; it must not also send D-pad up.
        host.keys[82] = 1
        host.keys[27] = 1
        host.keys[29] = 1
        for _ in range(3):
            self.assertEqual(host.input_state(0, 5, 0, 1), -32767)
            self.assertEqual(host.input_state(0, 1, 0, 0), 1)
            self.assertEqual(host.input_state(0, 1, 0, 8), 1)
            self.assertEqual(host.input_state(0, 1, 0, 4), 0)
        host.keys[23] = 1  # T is the separate GameCube D-pad up.
        self.assertEqual(host.input_state(0, 1, 0, 4), 1)
        host.keys[82] = host.keys[27] = host.keys[29] = host.keys[23] = 0
        self.assertEqual(host.input_state(0, 5, 0, 1), 0)
        self.assertEqual(host.input_state(0, 1, 0, 0), 0)
        # Other cores retain their existing arrow-to-D-pad behavior.
        host.system = 'Nintendo 3DS'
        host.keys[82] = 1
        self.assertEqual(host.input_state(0, 1, 0, 4), 1)

    def test_gamecube_device_selection_is_limited_to_wii_dolphin(self):
        from unittest.mock import Mock
        host = object.__new__(Host)
        host.core = Mock()
        host.system = 'Wii'
        host.core_name = b'dolphin-emu'
        host.settings = {'wii_controller': 'GameCube'}
        host.configure_wii_controller()
        host.core.retro_set_controller_port_device.assert_called_once_with(0, 1537)
        host.core.reset_mock()
        for system, core, mode in [('Wii', b'other', 'GameCube'),
                                   ('GameCube', b'dolphin-emu', 'GameCube'),
                                   ('Wii', b'dolphin-emu', 'core default')]:
            host.system, host.core_name, host.settings = system, core, {'wii_controller': mode}
            host.configure_wii_controller()
        host.core.retro_set_controller_port_device.assert_not_called()

    def test_dolphin_resolution_uses_only_advertised_core_values(self):
        from emulator_frontend.libretro_host import Variable
        host = object.__new__(Host)
        host.option_overrides = {b'dolphin_efb_scale': b'2'}
        host.variables = {}
        advertised = (Variable * 2)(Variable(b'dolphin_efb_scale', b'Resolution; 1|2|3'), Variable(None, None))
        self.assertTrue(host.environment(16, ctypes.cast(advertised, ctypes.c_void_p)))
        self.assertEqual(host.variables[b'dolphin_efb_scale'], b'2')
        unavailable = (Variable * 2)(Variable(b'dolphin_efb_scale', b'Resolution; 1|3'), Variable(None, None))
        self.assertTrue(host.environment(16, ctypes.cast(unavailable, ctypes.c_void_p)))
        self.assertEqual(host.variables[b'dolphin_efb_scale'], b'1')

    def test_azahar_resolution_uses_only_advertised_core_values(self):
        from emulator_frontend.libretro_host import Variable
        host = object.__new__(Host)
        host.option_overrides = {b'citra_resolution_factor': b'2'}
        host.variables = {}
        supported = (Variable * 2)(Variable(b'citra_resolution_factor', b'Resolution; 1|2|3|4'), Variable(None, None))
        self.assertTrue(host.environment(16, ctypes.cast(supported, ctypes.c_void_p)))
        self.assertEqual(host.variables[b'citra_resolution_factor'], b'2')
        unsupported = (Variable * 2)(Variable(b'citra_resolution_factor', b'Resolution; 1|3'), Variable(None, None))
        self.assertTrue(host.environment(16, ctypes.cast(unsupported, ctypes.c_void_p)))
        self.assertEqual(host.variables[b'citra_resolution_factor'], b'1')

    def test_azahar_custom_textures_use_advertised_value(self):
        from emulator_frontend.libretro_host import Variable
        host = object.__new__(Host)
        host.option_overrides = {b'citra_custom_textures': b'enabled'}
        host.variables = {}
        advertised = (Variable * 2)(Variable(b'citra_custom_textures', b'Custom textures; disabled|enabled'), Variable(None, None))
        self.assertTrue(host.environment(16, ctypes.cast(advertised, ctypes.c_void_p)))
        self.assertEqual(host.variables[b'citra_custom_textures'], b'enabled')
        unavailable = (Variable * 2)(Variable(b'citra_custom_textures', b'Custom textures; disabled'), Variable(None, None))
        self.assertTrue(host.environment(16, ctypes.cast(unavailable, ctypes.c_void_p)))
        self.assertEqual(host.variables[b'citra_custom_textures'], b'disabled')

    def test_invalid_software_frame_pitch_is_reported(self):
        host = object.__new__(Host)
        host.pixel_format = 1
        host.video_error = None
        host.video(1, 4, 2, 1)
        self.assertEqual(host.video_error, 'Invalid software frame pitch')

    def test_host_runs_synthetic_core_and_persists_save(self):
        if sys.platform != 'linux' or not shutil.which('gcc') or not (ctypes.util.find_library('SDL2') or ctypes.util.find_library('SDL2-2.0')):
            self.skipTest('Requires Linux, gcc and SDL2 runtime')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = root / 'test core.so'
            game = root / 'game.test'
            game.write_bytes(b'test content')
            source = Path(__file__).parent / 'fixtures' / 'test_libretro_core.c'
            subprocess.run(['gcc', '-shared', '-fPIC', str(source), '-o', str(core)], check=True, capture_output=True)
            environment = os.environ.copy()
            environment.update({'XDG_CONFIG_HOME': str(root), 'SDL_VIDEODRIVER': 'dummy', 'SDL_AUDIODRIVER': 'dummy'})
            command = [sys.executable, '-m', 'emulator_frontend.libretro_host', '--core', str(core), '--game', str(game), '--frames', '5', '--screenshot', str(root/'frame.ppm'), '--bindings', '{"keyboard":{"0":30},"controller":{"btn":{"0":2}}}', '--settings', '{"ds_threads":"2"}']
            first = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
            self.assertIn('Ran 5 frames.', first.stdout)
            self.assertIn('Audio device opened: dummy; 44100 Hz, 2 channels.', first.stdout)
            self.assertIn('Audio frames: received 10, queued 10.', first.stdout)
            self.assertIn('No controllers detected; keyboard input only.', first.stdout)
            self.assertTrue((root/'frame.ppm').read_bytes().startswith(b'P6\n2 2\n255\n'))
            save = next(root.glob('open-game-library/saves/*/save.ram'))
            self.assertEqual(save.read_bytes(), bytes([6,2,3,4]))
            second = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(second.returncode, 0, second.stderr + second.stdout)
            self.assertEqual(save.read_bytes(), bytes([11,2,3,4]))
            command[-1] = '{"ds_threads":"4", "renderer":"software", "filter":"linear", "scale":"3", "ds_external_bios":"enabled"}'
            configured = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(configured.returncode, 0, configured.stderr + configured.stdout)
            self.assertIn('Core option desmume_num_cores: 4', configured.stdout)
            self.assertIn('Core option desmume_use_external_bios: enabled', configured.stdout)
            self.assertIn('Core option rpcs3_renderer: opengl', configured.stdout)
            self.assertIn('Core option xemu_renderer: opengl', configured.stdout)
            self.assertIn('Renderer: software', configured.stdout)
            self.assertIn('scaling: linear; window scale: 3x', configured.stdout)
            self.assertEqual(save.read_bytes(), bytes([16,4,3,4]))
            command[-1] = '{"ds_threads":"3"}'
            unavailable = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(unavailable.returncode, 0, unavailable.stderr + unavailable.stdout)
            self.assertIn('requested value unavailable', unavailable.stdout)
            self.assertEqual(save.read_bytes(), bytes([21,1,3,4]))
            shutdown_environment = dict(environment, SAVEPOINT_TEST_SHUTDOWN='1')
            shutdown = subprocess.run(command, env=shutdown_environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(shutdown.returncode, 0, shutdown.stderr + shutdown.stdout)
            self.assertIn('Ran 1 frames.', shutdown.stdout)
            invalid_bindings = command.copy()
            invalid_bindings[invalid_bindings.index('--bindings') + 1] = '{"keyboard":{"0":999}}'
            invalid = subprocess.run(invalid_bindings, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(invalid.returncode, 1)
            self.assertIn('SDL scancode', invalid.stderr)
            save.write_bytes(b'wrong length')
            bad = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertNotEqual(bad.returncode, 0)
            self.assertEqual(save.read_bytes(), b'wrong length')
            environment['SAVEPOINT_TEST_REJECT'] = '1'
            rejected = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(rejected.returncode, 1, rejected.stderr)
            self.assertIn('Core rejected this game', rejected.stderr)
            self.assertEqual(save.read_bytes(), b'wrong length')

    def test_hardware_core_fails_cleanly_when_no_gl_context_available(self):
        if sys.platform != 'linux' or not shutil.which('gcc') or not (ctypes.util.find_library('SDL2') or ctypes.util.find_library('SDL2-2.0')):
            self.skipTest('Requires Linux, gcc and SDL2 runtime')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = root / 'gl-core.so'
            game = root / 'game.test'
            game.write_bytes(b'test')
            source = Path(__file__).parent / 'fixtures' / 'test_gl_core.c'
            subprocess.run(['gcc', '-shared', '-fPIC', str(source), '-o', str(core)], check=True, capture_output=True)
            environment = os.environ.copy()
            environment.update({'XDG_CONFIG_HOME': str(root), 'SDL_VIDEODRIVER': 'dummy', 'SDL_AUDIODRIVER': 'dummy'})
            command = [sys.executable, '-m', 'emulator_frontend.libretro_host', '--core', str(core), '--game', str(game), '--frames', '5']
            process = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(process.returncode, 1, process.stderr + process.stdout)
            self.assertIn('OpenGL', process.stderr)
            environment['SAVEPOINT_TEST_VULKAN'] = '1'
            unsupported = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(unsupported.returncode, 1, unsupported.stderr + unsupported.stdout)
            self.assertIn('Unsupported hardware context type: 6', unsupported.stdout)

    def test_gl_core_renders_and_tears_down_on_available_desktop(self):
        if sys.platform != 'linux' or not shutil.which('gcc') or not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
            self.skipTest('Requires Linux, gcc and a graphical desktop')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = root / 'gl-core.so'
            game = root / 'game.test'
            game.write_bytes(b'test')
            source = Path(__file__).parent / 'fixtures' / 'test_gl_core.c'
            subprocess.run(['gcc', '-shared', '-fPIC', str(source), '-o', str(core)], check=True, capture_output=True)
            environment = os.environ.copy()
            environment.update({'XDG_CONFIG_HOME': str(root), 'SDL_AUDIODRIVER': 'dummy'})
            environment.pop('SDL_VIDEODRIVER', None)
            screenshot = root / 'gl.ppm'
            command = [sys.executable, '-m', 'emulator_frontend.libretro_host', '--core', str(core), '--game', str(game), '--frames', '5', '--screenshot', str(screenshot)]
            process = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(process.returncode, 0, process.stderr + process.stdout)
            self.assertIn('Synthetic GL context reset', process.stdout)
            self.assertIn('Synthetic GL context destroyed', process.stdout)
            self.assertEqual(screenshot.read_bytes(), b'P6\n2 2\n255\n' + b'\xff\x00\x00' * 4)


if __name__ == '__main__':
    unittest.main()
