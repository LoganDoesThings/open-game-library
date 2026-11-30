import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from emulator_frontend.app import App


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


class LaunchTests(unittest.TestCase):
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


if __name__ == '__main__':
    unittest.main()
