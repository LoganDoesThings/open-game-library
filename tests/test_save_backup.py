import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from emulator_frontend.save_backup import SaveBackupError, create_backup, recover_backup


class SaveBackupTests(unittest.TestCase):
    def test_backup_and_recover_into_new_folder_preserves_original(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'live'; source.mkdir()
            (source / 'nested').mkdir()
            (source / 'nested' / 'save.bin').write_bytes(b'original')
            (source / 'INCOMPLETE.txt').write_text('real game file')
            backup = create_backup(source, root)
            (source / 'nested' / 'save.bin').write_bytes(b'new progress')
            recovered = recover_backup(backup, root)
            self.assertEqual((recovered / 'nested' / 'save.bin').read_bytes(), b'original')
            self.assertEqual((recovered / 'INCOMPLETE.txt').read_text(), 'real game file')
            self.assertEqual((source / 'nested' / 'save.bin').read_bytes(), b'new progress')
            self.assertFalse((backup / 'INCOMPLETE.txt').exists())
            self.assertFalse((recovered.parent / 'INCOMPLETE.txt').exists())
            self.assertNotEqual(backup, create_backup(source, root))

    def test_tampering_and_manifest_traversal_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root / 'live'; source.mkdir()
            (source / 'save').write_bytes(b'good')
            backup = create_backup(source, root)
            (backup / 'data' / 'save').write_bytes(b'evil')
            with self.assertRaises(SaveBackupError):
                recover_backup(backup, root)
            self.assertTrue(any(root.glob('Savepoint-recovered-*/INCOMPLETE.txt')))
            manifest = json.loads((backup / 'manifest.json').read_text())
            manifest['files']['../../escape'] = manifest['files'].pop('save')
            (backup / 'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(SaveBackupError):
                recover_backup(backup, root)
            self.assertFalse((root / 'escape').exists())

    def test_rejects_symlinks_and_nested_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root / 'live'; source.mkdir()
            with self.assertRaises(SaveBackupError):
                create_backup(source, source)
            target = root / 'outside'; target.write_text('private')
            try:
                (source / 'link').symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest('symlinks unavailable')
            with self.assertRaises(SaveBackupError):
                create_backup(source, root)
            self.assertEqual(target.read_text(), 'private')

    def test_changed_source_leaves_incomplete_backup(self):
        from emulator_frontend import save_backup
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root / 'live'; source.mkdir()
            (source / 'save').write_bytes(b'data')
            original = save_backup._verify_copy
            def mutate_after_copy(path, expected):
                original(path, expected)
                (source / 'new-save').write_bytes(b'changed')
            with patch('emulator_frontend.save_backup._verify_copy', side_effect=mutate_after_copy):
                with self.assertRaises(SaveBackupError):
                    create_backup(source, root)
            partial = next(root.glob('Savepoint-backup-*'))
            self.assertTrue((partial / 'INCOMPLETE.txt').exists())

    def test_source_content_changed_after_earlier_copy_is_rejected(self):
        from emulator_frontend import save_backup
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root / 'live'; source.mkdir()
            (source / 'a').write_bytes(b'old')
            (source / 'b').write_bytes(b'later')
            original = save_backup._copy_file
            def mutate_earlier(src, dst, expected=None):
                result = original(src, dst, expected)
                if Path(src).name == 'b':
                    (source / 'a').write_bytes(b'new')
                return result
            with patch('emulator_frontend.save_backup._copy_file', side_effect=mutate_earlier):
                with self.assertRaises(SaveBackupError):
                    create_backup(source, root)
            self.assertTrue(next(root.glob('Savepoint-backup-*')).joinpath('INCOMPLETE.txt').exists())

    def test_recovery_detects_corrupted_written_copy(self):
        from emulator_frontend import save_backup
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root / 'live'; source.mkdir()
            (source / 'save').write_bytes(b'good')
            backup = create_backup(source, root)
            original = save_backup._copy_file
            def corrupt_destination(src, dst, expected=None):
                result = original(src, dst, expected)
                Path(dst).write_bytes(b'evil')
                return result
            with patch('emulator_frontend.save_backup._copy_file', side_effect=corrupt_destination):
                with self.assertRaises(SaveBackupError):
                    recover_backup(backup, root)
            self.assertTrue(next(root.glob('Savepoint-recovered-*')).joinpath('INCOMPLETE.txt').exists())
            self.assertEqual((source / 'save').read_bytes(), b'good')

    def test_failed_copy_leaves_incomplete_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root / 'live'; source.mkdir()
            (source / 'save').write_bytes(b'data')
            with patch('emulator_frontend.save_backup._copy_file', side_effect=OSError('disk full')):
                with self.assertRaises(OSError):
                    create_backup(source, root)
            partial = next(root.glob('Savepoint-backup-*'))
            self.assertTrue((partial / 'INCOMPLETE.txt').exists())
            with self.assertRaises(SaveBackupError):
                recover_backup(partial, root)


if __name__ == '__main__':
    unittest.main()
