import json
import os
import queue
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from emulator_frontend.app import App, launch_failure_detail, selected_game_diagnostics


class Value:
    def set(self, value):
        self.value = value


class FakeApp:
    def __init__(self, system, core, game):
        self.config_data = {'games': [{'system': system, 'path': str(game), 'name': 'Test'}],
                            'active_cores': {system: str(core)},
                            'core_profiles': {system: [{'core': str(core)}]}, 'performance': {},
                            'input_bindings': {'keyboard': {'0': 30}, 'controller': {'btn': {'0': 2}}}}
        self.status = Value()
        self.last_log = None
    def selected(self):
        return 0
    def after(self, *args):
        pass


class FakeInspectionApp:
    def __init__(self):
        self.config_data = {'games': [{'system': 'PlayStation 5', 'path': '/tmp/game.pkg'}]}
        self.status = Value()
        self.inspect_busy = False
        self.inspect_results = queue.Queue()
        self.inspect_timer = None
        self.scheduled = []

    def selected(self):
        return 0

    def after(self, delay, callback):
        self.scheduled.append((delay, callback))
        return 'timer'

    def poll_inspection(self):
        return App.poll_inspection(self)


class LaunchTests(unittest.TestCase):
    def test_selected_game_diagnostics_reports_missing_and_present_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / 'game.3dsx'
            core = root / 'core.so'
            entry = {'name': 'Test', 'system': 'Nintendo 3DS', 'path': str(game)}
            missing = selected_game_diagnostics(entry, {}, None)
            self.assertIn('missing or unavailable', missing)
            self.assertIn('none selected', missing)
            game.touch()
            core.touch()
            present = selected_game_diagnostics(entry, {'Nintendo 3DS': str(core)}, None)
            self.assertIn('Game file: found', present)
            self.assertIn('Core file: found', present)
            self.assertIn('does not establish compatibility', present)
            self.assertIn('library-only', selected_game_diagnostics(
                {'name': 'Test', 'system': 'Xbox One', 'path': str(game)}, {}, None))

    def test_save_copy_destination_must_be_outside_live_saves(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app = SimpleNamespace(save_job_busy=False, status=Value())
            with patch('emulator_frontend.app.data_dir', return_value=root), \
                 patch('emulator_frontend.app.messagebox.showerror') as error:
                App._start_save_job(app, lambda *_: None, root / 'backup', root / 'saves' / 'game')
            self.assertFalse(app.save_job_busy)
            error.assert_called_once()

    def test_save_operations_block_running_game_and_concurrent_launch(self):
        app = SimpleNamespace(save_job_busy=False,
                              active_game_processes=[SimpleNamespace(poll=lambda: None)],
                              status=Value())
        with patch('emulator_frontend.app.messagebox.showinfo') as notice, \
             patch('emulator_frontend.app.messagebox.askokcancel') as confirm:
            self.assertFalse(App._save_copy_ready(app))
            notice.assert_called_once()
            confirm.assert_not_called()
        app.save_job_busy = True
        App.launch(app)
        self.assertIn('Wait for the save copy', app.status.value)

    def test_open_3ds_texture_folder_and_reject_escape(self):
        from emulator_frontend.core import game_save_directory
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / 'game.3ds'
            app = FakeApp('Nintendo 3DS', root / 'core.so', game)
            app.open_external = lambda target: setattr(app, 'opened', target)
            with patch('emulator_frontend.app.data_dir', return_value=root):
                App.open_selected_3ds_texture_folder(app)
                folder = game_save_directory(root, str(game)) / 'Azahar' / 'load' / 'textures'
                self.assertEqual(app.opened, str(folder))
                self.assertTrue(folder.is_dir())
        if os.name == 'nt':
            return  # Creating symlinks may require Windows developer privileges.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / 'game.3ds'
            app = FakeApp('Nintendo 3DS', root / 'core.so', game)
            app.open_external = lambda target: self.fail('Should not open an escaped folder')
            save = game_save_directory(root, str(game)); save.mkdir(parents=True)
            (save / 'Azahar').symlink_to(root, target_is_directory=True)
            with patch('emulator_frontend.app.data_dir', return_value=root), \
                 patch('emulator_frontend.app.messagebox.showerror') as error:
                App.open_selected_3ds_texture_folder(app)
                error.assert_called_once()

    def test_open_save_folder_never_creates_missing_folder(self):
        from emulator_frontend.core import game_save_directory
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / 'game.nds'
            app = FakeApp('Nintendo DS', root / 'core.so', game)
            app.open_external = lambda target: setattr(app, 'opened', target)
            with patch('emulator_frontend.app.data_dir', return_value=root), \
                 patch('emulator_frontend.app.messagebox.showinfo'):
                App.open_selected_save_folder(app)
                folder = game_save_directory(root, str(game))
                self.assertFalse(folder.exists())
                folder.mkdir(parents=True)
                App.open_selected_save_folder(app)
            self.assertEqual(app.opened, str(folder))

    def test_core_message_survives_successful_host_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'launch.log'
            for message in ('shadPS4: the emulator stopped unexpectedly (-1073740791)',
                            'Game finished normally'):
                with self.subTest(message=message):
                    log.write_text('Core message: ' + message + '\nRan 379 frames.\n')
                    app = SimpleNamespace(status=Value())
                    App.check_process(app, SimpleNamespace(poll=lambda: 0), 'Test game', log)
                    self.assertIn(message, app.status.value)
                    self.assertIn('closed with a core message', app.status.value)
                    self.assertNotIn('could not start', app.status.value)

    def test_normal_exit_without_core_message(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'launch.log'
            log.write_text('Ran 120 frames.\n')
            app = SimpleNamespace(status=Value())
            App.check_process(app, SimpleNamespace(poll=lambda: 0), 'Test game', log)
            self.assertIn('exited with code 0', app.status.value)

    def test_launch_error_reports_core_reason_in_status(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'launch.log'
            log.write_text('Core message: This ROM is encrypted.\nHost error: Core rejected this game.\n')
            app = SimpleNamespace(status=Value())
            App.check_process(app, SimpleNamespace(poll=lambda: 1), 'Test game', log)
            self.assertIn('This ROM is encrypted.', app.status.value)
            self.assertIn('Process exit code: 1', log.read_text())

    def test_launch_error_handles_missing_log(self):
        self.assertIsNone(launch_failure_detail(Path('/no/such/savepoint-log')))

    def test_wii_launch_passes_system_to_host(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = root / 'core.so'; core.touch()
            game = root / 'game.rvz'; game.touch()
            app = FakeApp('Wii', core, game)
            with patch('emulator_frontend.app.data_dir', return_value=root), \
                 patch('emulator_frontend.app.subprocess.Popen') as popen:
                App.launch(app)
            args = popen.call_args.args[0]
            self.assertEqual(args[args.index('--system') + 1], 'Wii')

    def test_xbox_360_launch_enables_bridge(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = root / 'core.so'; core.touch()
            game = root / 'game.xex'; game.touch()
            app = FakeApp('Xbox 360', core, game)
            with patch('emulator_frontend.app.data_dir', return_value=root), \
                 patch('emulator_frontend.app.subprocess.Popen') as popen:
                App.launch(app)
            self.assertEqual(popen.call_args.kwargs['env']['SAVEPOINT_EXPERIMENTAL_VULKAN'], '1')
            self.assertIn('Experimental Vulkan bridge enabled', app.last_log.read_text())
            command = popen.call_args.args[0]
            self.assertEqual(json.loads(command[command.index('--bindings') + 1]), app.config_data['input_bindings'])

    def test_other_console_does_not_enable_bridge(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = root / 'core.so'; core.touch()
            game = root / 'game.nds'; game.touch()
            app = FakeApp('Nintendo DS', core, game)
            with patch('emulator_frontend.app.data_dir', return_value=root), \
                 patch.dict('os.environ', {'SAVEPOINT_EXPERIMENTAL_VULKAN': '0'}), \
                 patch('emulator_frontend.app.subprocess.Popen') as popen:
                App.launch(app)
            self.assertEqual(popen.call_args.kwargs['env']['SAVEPOINT_EXPERIMENTAL_VULKAN'], '0')

    def test_inspection_result_is_shown_from_the_ui_poll(self):
        app = FakeInspectionApp()
        thread_factory = lambda *, target, daemon: SimpleNamespace(start=target)
        with patch('emulator_frontend.app.inspect_game', return_value='Header details'), \
                 patch('emulator_frontend.app.threading.Thread', side_effect=thread_factory), \
                 patch('emulator_frontend.app.messagebox.showinfo') as showinfo:
            App.inspect_selected(app)
            self.assertEqual(len(app.scheduled), 1)
            showinfo.assert_not_called()
            App.poll_inspection(app)
        self.assertEqual(app.status.value, 'Inspection finished.')
        showinfo.assert_called_once_with('Game inspection', 'Header details', parent=app)

    def test_inspection_errors_are_reported_as_errors(self):
        app = FakeInspectionApp()
        thread_factory = lambda *, target, daemon: SimpleNamespace(start=target)
        with patch('emulator_frontend.app.inspect_game', side_effect=ValueError('bad header')), \
                 patch('emulator_frontend.app.threading.Thread', side_effect=thread_factory), \
                 patch('emulator_frontend.app.messagebox.showerror') as showerror:
            App.inspect_selected(app)
            App.poll_inspection(app)
        self.assertEqual(app.status.value, 'Inspection failed.')
        showerror.assert_called_once_with('Inspection failed', 'bad header', parent=app)

    def test_vulkan_failure_is_reported_as_an_error(self):
        app = SimpleNamespace(
            vulkan_results=queue.Queue(),
            vulkan_busy=True,
            vulkan_status=Value(),
        )
        app.vulkan_results.put((False, 'probe failed'))
        with patch('emulator_frontend.app.messagebox.showerror') as showerror, \
                 patch('emulator_frontend.app.messagebox.showinfo') as showinfo:
            App.poll_vulkan(app)
        self.assertEqual(app.vulkan_status.value, 'Vulkan check failed.')
        showerror.assert_called_once_with('Vulkan device check failed', 'probe failed', parent=app)
        showinfo.assert_not_called()


if __name__ == '__main__':
    unittest.main()
