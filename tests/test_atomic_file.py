import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from emulator_frontend.atomic_file import atomic_write
from emulator_frontend.core import save_config


class AtomicFileTests(unittest.TestCase):
    @unittest.skipUnless(hasattr(os, 'symlink'), 'symlinks unavailable')
    def test_legacy_temporary_symlink_is_not_followed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / 'victim'; target.write_bytes(b'protected')
            try:
                (root / 'config.tmp').symlink_to(target)
            except OSError as exc:
                self.skipTest(f'Symlinks unavailable: {exc}')
            save_config({'test': True}, root / 'config.json')
            self.assertEqual(target.read_bytes(), b'protected')
            self.assertTrue((root / 'config.json').is_file())

    def test_failed_replace_preserves_original_and_cleans_temporary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); target = root / 'save.ram'
            target.write_bytes(b'original')
            with patch('emulator_frontend.atomic_file.os.replace', side_effect=OSError('failed')):
                with self.assertRaises(OSError):
                    atomic_write(target, b'new')
            self.assertEqual(target.read_bytes(), b'original')
            self.assertEqual(list(root.glob('.savepoint-write-*')), [])
