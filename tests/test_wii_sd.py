import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from emulator_frontend.wii_sd import import_wii_sd, wii_sd_path


class WiiSDTests(unittest.TestCase):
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
