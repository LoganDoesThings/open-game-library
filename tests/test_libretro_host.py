import ctypes.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class LibretroHostTests(unittest.TestCase):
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
            command = [sys.executable, '-m', 'emulator_frontend.libretro_host', '--core', str(core), '--game', str(game), '--frames', '5', '--screenshot', str(root/'frame.ppm'), '--settings', '{"ds_threads":"2"}']
            first = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
            self.assertIn('Ran 5 frames.', first.stdout)
            self.assertTrue((root/'frame.ppm').read_bytes().startswith(b'P6\n2 2\n255\n'))
            save = next(root.glob('open-game-library/saves/*/save.ram'))
            self.assertEqual(save.read_bytes(), bytes([6,2,3,4]))
            second = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(second.returncode, 0, second.stderr + second.stdout)
            self.assertEqual(save.read_bytes(), bytes([11,2,3,4]))
            command[-1] = '{"ds_threads":"4", "renderer":"software", "filter":"linear", "scale":"3"}'
            configured = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(configured.returncode, 0, configured.stderr + configured.stdout)
            self.assertIn('Core option desmume_num_cores: 4', configured.stdout)
            self.assertIn('Renderer: software', configured.stdout)
            self.assertIn('scaling: linear; window scale: 3x', configured.stdout)
            self.assertEqual(save.read_bytes(), bytes([16,4,3,4]))
            command[-1] = '{"ds_threads":"3"}'
            unavailable = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(unavailable.returncode, 0, unavailable.stderr + unavailable.stdout)
            self.assertIn('requested value unavailable', unavailable.stdout)
            self.assertEqual(save.read_bytes(), bytes([21,1,3,4]))
            save.write_bytes(b'wrong length')
            bad = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertNotEqual(bad.returncode, 0)
            self.assertEqual(save.read_bytes(), b'wrong length')
            environment['SAVEPOINT_TEST_REJECT'] = '1'
            rejected = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(rejected.returncode, 1, rejected.stderr)
            self.assertIn('Core rejected this game', rejected.stderr)
            self.assertEqual(save.read_bytes(), b'wrong length')


if __name__ == '__main__':
    unittest.main()
