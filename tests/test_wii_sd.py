import tempfile
import unittest
import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

from emulator_frontend.wii_sd import create_homebrew_sd, import_wii_sd, wii_sd_path


class WiiSDTests(unittest.TestCase):
    @unittest.skipUnless(all(shutil.which(p) for p in ('mformat', 'mmd', 'mcopy', 'mdir')), 'mtools required')
    def test_create_image_contains_homebrew_and_preserves_existing_image(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); folder = root / 'pingus'; folder.mkdir()
            game = folder / 'boot.dol'; game.write_bytes(b'homebrew')
            (folder / 'data').mkdir(); (folder / 'data' / 'test.txt').write_text('asset')
            target = create_homebrew_sd(root, game)
            listing = subprocess.run(['mdir', '-i', str(target), '::/apps/pingus/data'], capture_output=True, text=True, check=True)
            self.assertIn('test', listing.stdout.lower())
            with self.assertRaises(FileExistsError):
                create_homebrew_sd(root, game)

    def test_rejects_homebrew_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); folder = root / 'app'; folder.mkdir()
            game = folder / 'boot.dol'; game.touch()
            try:
                (folder / 'link').symlink_to(root, target_is_directory=True)
            except OSError as exc:
                self.skipTest(f'Symlinks unavailable: {exc}')
            with self.assertRaisesRegex(ValueError, 'links or special'):
                create_homebrew_sd(root, game)
    def test_import_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game = root / 'boot.dol'
            game.touch()
            image = root / 'sd.raw'
            image.write_bytes(bytes(510) + b'\x55\xaa' + b'data')
            target = import_wii_sd(root, game, image)
            self.assertEqual(target, wii_sd_path(root, game))
            self.assertEqual(target.read_bytes(), image.read_bytes())
            with self.assertRaises(FileExistsError):
                import_wii_sd(root, game, image)
            self.assertEqual(target.read_bytes(), image.read_bytes())

    def test_bad_image_and_racing_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game = root / 'boot.dol'; game.touch()
            image = root / 'sd.raw'; image.write_bytes(b'bad')
            with self.assertRaises(ValueError):
                import_wii_sd(root, game, image)
            image.write_bytes(bytes(510) + b'\x55\xaa')
            def race(src, dst):
                Path(dst).write_bytes(b'existing')
                raise FileExistsError('race')
            with patch('emulator_frontend.wii_sd.os.link', side_effect=race):
                with self.assertRaises(FileExistsError):
                    import_wii_sd(root, game, image)
            target = wii_sd_path(root, game)
            self.assertEqual(target.read_bytes(), b'existing')
            self.assertEqual(list(target.parent.glob('.savepoint-sd-*')), [])
