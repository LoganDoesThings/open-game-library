import tempfile
import unittest
from pathlib import Path

from emulator_frontend.three_ds_audio import (
    create_homebrew_audio_marker, homebrew_audio_marker,
    missing_homebrew_audio_marker,
)


class HomebrewAudioTests(unittest.TestCase):
    def test_marker_is_created_for_the_selected_game_without_replacing_existing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / 'homebrew.3dsx'
            game.write_bytes(b'test')
            marker = create_homebrew_audio_marker(root, game)
            self.assertEqual(marker, homebrew_audio_marker(root, game))
            self.assertEqual(marker.read_bytes(), bytes(32768))
            marker.write_bytes(b'preserve real user data')
            with self.assertRaises(FileExistsError):
                create_homebrew_audio_marker(root, game)
            self.assertEqual(marker.read_bytes(), b'preserve real user data')

    def test_rejects_non_homebrew_and_paths_outside_save_root(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            wrong = root / 'game.3ds'
            wrong.write_bytes(b'test')
            with self.assertRaises(ValueError):
                create_homebrew_audio_marker(root, wrong)
            game = root / 'game.3dsx'
            game.write_bytes(b'test')
            marker = homebrew_audio_marker(root, game)
            marker.parent.mkdir(parents=True)
            try:
                marker.symlink_to(Path(outside) / 'do-not-create')
            except (OSError, NotImplementedError):
                self.skipTest('Creating symbolic links is unavailable')
            with self.assertRaises(ValueError):
                create_homebrew_audio_marker(root, game)
            self.assertFalse((Path(outside) / 'do-not-create').exists())

    def test_publish_failure_leaves_no_partial_marker(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / 'game.3dsx'
            game.write_bytes(b'test')
            marker = homebrew_audio_marker(root, game)
            with patch('emulator_frontend.three_ds_audio.os.link', side_effect=OSError('unsupported')):
                with self.assertRaises(OSError):
                    create_homebrew_audio_marker(root, game)
            self.assertFalse(marker.exists())
            self.assertEqual(list(marker.parent.glob('.savepoint-dsp-*')), [])

    def test_ui_cancel_does_not_create_marker(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        from emulator_frontend.app import App
        app = SimpleNamespace(selected=lambda: 0, status=Mock(),
                              config_data={'games': [{'system': 'Nintendo 3DS', 'path': 'game.3dsx'}]})
        with patch('emulator_frontend.app.messagebox.askyesno', return_value=False), \
             patch('emulator_frontend.app.create_homebrew_audio_marker') as create:
            App.prepare_3ds_homebrew_audio(app)
            create.assert_not_called()

    def test_hint_is_restricted_to_silent_azahar_homebrew_without_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            save = Path(directory)
            self.assertTrue(missing_homebrew_audio_marker(b'Azahar', 'game.3dsx', save, 0))
            self.assertFalse(missing_homebrew_audio_marker(b'Azahar', 'game.3dsx', save, 1))
            self.assertFalse(missing_homebrew_audio_marker(b'Other', 'game.3dsx', save, 0))
            self.assertFalse(missing_homebrew_audio_marker(b'Azahar', 'game.3ds', save, 0))
            marker = save / 'Azahar/sdmc/3ds/dspfirm.cdc'
            marker.parent.mkdir(parents=True)
            marker.touch()
            self.assertFalse(missing_homebrew_audio_marker(b'Azahar', 'game.3dsx', save, 0))
