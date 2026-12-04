import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from emulator_frontend.console_setup import import_file, prepare_directories, safe_destination, slots_for


class ConsoleSetupTests(unittest.TestCase):
    def test_layout_is_idempotent_and_does_not_populate_research_platforms(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / 'system/rpcs3'
            folder.mkdir(parents=True)
            sentinel = folder / 'existing-save'
            sentinel.write_bytes(b'untouched')
            prepare_directories(root, 'PlayStation 3')
            prepare_directories(root, 'PlayStation 3')
            self.assertEqual(sentinel.read_bytes(), b'untouched')
            self.assertEqual(prepare_directories(root, 'PlayStation 5'), [root / 'system'])

    def test_firmware_import_is_checked_atomic_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'update.pup'
            source.write_bytes(b'SCEUF' + b'test')
            slot = slots_for('PlayStation 3')[0]
            target = import_file(root, slot, source)
            self.assertEqual(target.read_bytes(), source.read_bytes())
            source.write_bytes(b'SCEUF' + b'different')
            with self.assertRaises(FileExistsError):
                import_file(root, slot, source)
            self.assertEqual(target.read_bytes(), b'SCEUFtest')
            self.assertEqual(list(target.parent.glob('.savepoint-import-*')), [])

    def test_handheld_slots_validate_and_copy_without_overwriting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'dump.bin'
            for system, sizes in [('Nintendo DS', (16384, 4096, 262144)),
                                  ('Game Boy / Color', (256, 2304)),
                                  ('Game Boy Advance', (16384,))]:
                for slot, size in zip(slots_for(system), sizes):
                    with self.subTest(slot=slot.name):
                        source.write_bytes(b'bad')
                        with self.assertRaises(ValueError):
                            import_file(root, slot, source)
                        source.write_bytes(bytes(size))
                        destination = import_file(root, slot, source)
                        self.assertEqual(destination.stat().st_size, size)
                        with self.assertRaises(FileExistsError):
                            import_file(root, slot, source)

    def test_wrong_file_formats_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'wrong.bin'
            source.write_bytes(b'not firmware')
            for slot in [slots_for('PlayStation 3')[0], *slots_for('Xbox')]:
                with self.subTest(slot=slot.name), self.assertRaises(ValueError):
                    import_file(root, slot, source)
            self.assertFalse((root / 'system').exists())

    def test_race_does_not_overwrite_existing_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'boot.bin'
            source.write_bytes(bytes(512))
            slot = slots_for('Xbox')[0]
            target = root / 'system' / slot.relative_path
            def race(temp, destination):
                Path(destination).write_bytes(b'existing')
                raise FileExistsError('created concurrently')
            with patch('emulator_frontend.console_setup.os.link', side_effect=race):
                with self.assertRaises(FileExistsError):
                    import_file(root, slot, source)
            self.assertEqual(target.read_bytes(), b'existing')
            self.assertEqual(list(target.parent.glob('.savepoint-import-*')), [])

    @unittest.skipUnless(hasattr(os, 'symlink'), 'requires symlink support')
    def test_symlink_outside_root_rejected(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            (root / 'system').mkdir()
            try:
                (root / 'system/xemu').symlink_to(Path(outside), target_is_directory=True)
            except OSError as exc:
                self.skipTest(f'Symlinks unavailable: {exc}')
            with self.assertRaises(ValueError):
                safe_destination(root, 'xemu/mcpx_1.0.bin')

if __name__ == '__main__':
    unittest.main()
