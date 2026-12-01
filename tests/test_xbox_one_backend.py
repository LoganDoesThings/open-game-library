import json
import os
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from emulator_frontend.xbox_one_backend import prepare_launch


class XboxOneBackendTests(unittest.TestCase):
    @patch('emulator_frontend.xbox_one_backend.subprocess.run')
    def test_native_preflight_rejection_does_not_create_storage(self, run):
        capabilities = SimpleNamespace(stdout=json.dumps(
            {'protocol': 1, 'execution': True, 'preflight': True}))
        run.side_effect = [capabilities, SimpleNamespace(returncode=2,
                           stdout='invalid image', stderr='No guest code ran.')]
        with self.assertRaisesRegex(ValueError, 'invalid image'):
            prepare_launch(self.game, self.bridge, self.root, platform='win32')
        self.assertFalse((self.root / 'xbox-one').exists())
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args.args[0][1], 'preflight')

    @patch('emulator_frontend.xbox_one_backend.subprocess.run')
    def test_preflight_timeout_is_reported(self, run):
        run.side_effect = [SimpleNamespace(stdout=json.dumps(
            {'protocol': 1, 'execution': True, 'preflight': True})),
            subprocess.TimeoutExpired('bridge', 30)]
        with self.assertRaisesRegex(ValueError, 'Could not preflight'):
            prepare_launch(self.game, self.bridge, self.root, platform='win32')
        self.assertFalse((self.root / 'xbox-one').exists())

    @patch('emulator_frontend.xbox_one_backend.subprocess.run')
    def test_old_bridge_requires_rebuild(self, run):
        run.return_value = SimpleNamespace(stdout='{"protocol":1,"execution":true}')
        with self.assertRaisesRegex(ValueError, 'Rebuild'):
            prepare_launch(self.game, self.bridge, self.root, platform='win32')
        self.assertEqual(run.call_count, 1)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.game = self.root / 'game.exe'
        self.game.write_bytes(b'MZtest')
        self.bridge = self.root / 'bridge.exe'
        self.bridge.write_bytes(b'fixture')

    def test_linux_rejected_before_execution(self):
        with patch('emulator_frontend.xbox_one_backend.subprocess.run') as run:
            with self.assertRaisesRegex(ValueError, 'Windows-only'):
                prepare_launch(self.game, self.bridge, self.root, platform='linux')
            run.assert_not_called()

    def test_content_checks_reject_packages_and_bad_files(self):
        package = self.root / 'game.xvc'
        package.write_bytes(b'MZfake')
        with self.assertRaisesRegex(ValueError, 'unpacked'):
            prepare_launch(package, self.bridge, self.root, platform='win32')
        self.game.write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'signature'):
            prepare_launch(self.game, self.bridge, self.root, platform='win32')

    @patch('emulator_frontend.xbox_one_backend.subprocess.run')
    def test_capability_check_and_command_are_explicit(self, run):
        run.return_value = SimpleNamespace(stdout=json.dumps({'protocol': 1, 'execution': False}))
        with self.assertRaisesRegex(ValueError, 'inspection only'):
            prepare_launch(self.game, self.bridge, self.root, platform='win32')
        run.return_value = SimpleNamespace(stdout=json.dumps({'protocol': 1, 'execution': True, 'preflight': True}), returncode=0, stderr='')
        plan = prepare_launch(self.game, self.bridge, self.root, platform='win32')
        self.assertEqual(plan['command'][:3], [str(self.bridge), 'experimental-run', str(self.game)])
        self.assertTrue(Path(plan['storage']).is_relative_to(self.root / 'xbox-one'))
        self.assertFalse(Path(plan['storage']).exists())
        self.assertEqual(run.call_args_list[1].args[0], [str(self.bridge), 'capabilities'])
        self.assertEqual(run.call_args.args[0], [str(self.bridge), 'preflight', str(self.game)])

    @patch('emulator_frontend.xbox_one_backend.subprocess.run')
    def test_manifest_plan_and_bounds(self, run):
        run.return_value = SimpleNamespace(stdout=json.dumps({'protocol': 1, 'execution': True, 'preflight': True}), returncode=0, stderr='')
        manifest = self.root / 'AppxManifest.xml'
        manifest.write_text('<Package/>')
        plan = prepare_launch(manifest, self.bridge, self.root, platform='win32')
        self.assertEqual(plan['command'][2], str(manifest))
        manifest.write_bytes(b'')
        with self.assertRaisesRegex(ValueError, 'manifest'):
            prepare_launch(manifest, self.bridge, self.root, platform='win32')
        unrelated = self.root / 'other.xml'
        unrelated.write_text('<Package/>')
        with self.assertRaisesRegex(ValueError, 'unpacked'):
            prepare_launch(unrelated, self.bridge, self.root, platform='win32')

    @patch('emulator_frontend.xbox_one_backend.subprocess.run')
    def test_incompatible_bridge_rejected(self, run):
        run.return_value = SimpleNamespace(stdout='{"protocol": 2, "execution": true}')
        with self.assertRaisesRegex(ValueError, 'protocol'):
            prepare_launch(self.game, self.bridge, self.root, platform='win32')


@unittest.skipUnless(os.environ.get('SAVEPOINT_XBOX_ONE_BRIDGE'), 'optional native Xbox One bridge')
class NativeXboxOnePreflightTests(unittest.TestCase):
    def test_native_preflight_rejects_invalid_and_non_console_inputs(self):
        bridge = Path(os.environ['SAVEPOINT_XBOX_ONE_BRIDGE']).resolve()
        with tempfile.TemporaryDirectory(prefix='savepoint xbox preflight ') as directory:
            root = Path(directory)
            malformed = root / 'malformed-é.exe'
            malformed.write_bytes(b'MZ\0\0')
            manifest = root / 'AppxManifest.xml'
            manifest.write_text('<Package/>')
            for game in (malformed, manifest, Path(sys.executable)):
                with self.subTest(game=game.name):
                    result = subprocess.run([str(bridge), 'preflight', str(game)],
                                            capture_output=True, text=True, timeout=30)
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertNotIn('Experimental XValkyrie runtime;', result.stderr)
            with self.assertRaisesRegex(ValueError, 'preflight rejected'):
                prepare_launch(malformed, bridge, root, platform='win32')
            self.assertFalse((root / 'xbox-one').exists())


if __name__ == '__main__':
    unittest.main()
