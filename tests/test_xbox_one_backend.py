import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from emulator_frontend.xbox_one_backend import prepare_launch


class XboxOneBackendTests(unittest.TestCase):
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
        run.return_value = SimpleNamespace(stdout=json.dumps({'protocol': 1, 'execution': True}))
        plan = prepare_launch(self.game, self.bridge, self.root, platform='win32')
        self.assertEqual(plan['command'][:3], [str(self.bridge), 'experimental-run', str(self.game)])
        self.assertTrue(Path(plan['storage']).is_relative_to(self.root / 'xbox-one'))
        self.assertFalse(Path(plan['storage']).exists())
        self.assertEqual(run.call_args.args[0], [str(self.bridge), 'capabilities'])

    @patch('emulator_frontend.xbox_one_backend.subprocess.run')
    def test_manifest_plan_and_bounds(self, run):
        run.return_value = SimpleNamespace(stdout=json.dumps({'protocol': 1, 'execution': True}))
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


if __name__ == '__main__':
    unittest.main()
