import tempfile
import unittest
import threading
from pathlib import Path
from emulator_frontend.core import LIBRARY_ONLY, SYSTEMS, ScanCancelled, game_name, game_save_directory, is_game_file, load_config, performance_settings, recommendation, save_config, scan_folder
from emulator_frontend.libretro_host import MAX_IN_MEMORY_CONTENT, read_in_memory_content


class CoreTests(unittest.TestCase):
    def test_game_save_directory_matches_host_identity_and_rejects_escape(self):
        import hashlib
        import os
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            game = root / 'game.nds'
            expected = hashlib.sha256(os.fsencode(str(game.absolute()))).hexdigest()[:20]
            folder = game_save_directory(root, str(game))
            self.assertEqual(folder, (root / 'saves' / expected).resolve())
            self.assertFalse(folder.exists())
            with self.assertRaises(ValueError):
                game_save_directory(root, '')
            folder.parent.mkdir()
            outside = root / 'outside'
            outside.mkdir()
            try:
                folder.symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest('directory symlinks are unavailable')
            with self.assertRaises(ValueError):
                game_save_directory(root, str(game))

    def test_nvidia_driver_mismatch_is_reported(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from emulator_frontend.core import machine_info
        def run(args, **kwargs):
            if args[0] == 'nvidia-smi':
                return SimpleNamespace(returncode=1, stdout='', stderr='Driver/library version mismatch')
            return SimpleNamespace(returncode=0, stdout='', stderr='')
        with patch('emulator_frontend.core.sys.platform', 'linux'), patch('emulator_frontend.core.subprocess.run', side_effect=run):
            self.assertIn('do not match', machine_info()['graphics_warning'])

    def test_scan_selects_system_files_recursively(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sub").mkdir()
            (root / "sub" / "A.NDS").touch()
            (root / "B.gba").touch()
            self.assertEqual([g["name"] for g in scan_folder(directory, "Nintendo DS")], ["A"])

    def test_modern_systems_and_shared_extensions_require_selected_console(self):
        self.assertTrue({'PlayStation 3', 'PlayStation 4', 'PlayStation 5', 'Xbox', 'Xbox 360', 'Xbox One'}.issubset(SYSTEMS))
        self.assertEqual(LIBRARY_ONLY, {'PlayStation 5', 'Xbox One', 'Nintendo Switch'})
        self.assertTrue(is_game_file(Path('game.nsp'), 'Nintendo Switch'))
        self.assertTrue(is_game_file(Path('game.exe'), 'Xbox One'))
        self.assertTrue(is_game_file(Path('AppxManifest.xml'), 'Xbox One'))
        self.assertTrue(is_game_file(Path('MicrosoftGame.config'), 'Xbox One'))
        self.assertFalse(is_game_file(Path('random.xml'), 'Xbox One'))
        self.assertEqual(game_name(Path('Title/AppxManifest.xml'), 'Xbox One'), 'Title')
        self.assertFalse(is_game_file(Path('game.exe'), 'Xbox 360'))
        self.assertTrue(is_game_file(Path('game.iso'), 'Xbox'))
        self.assertTrue(is_game_file(Path('game.iso'), 'Xbox 360'))
        self.assertFalse(is_game_file(Path('save.bin'), 'PlayStation 4'))
        self.assertTrue(is_game_file(Path('EBOOT.BIN'), 'PlayStation 4'))

    def test_dolphin_homebrew_formats_are_recognized_for_the_selected_system(self):
        self.assertTrue(is_game_file(Path('snowlords.dol'), 'GameCube'))
        self.assertTrue(is_game_file(Path('homebrew.elf'), 'GameCube'))
        self.assertTrue(is_game_file(Path('boot.dol'), 'Wii'))
        self.assertTrue(is_game_file(Path('game.wad'), 'Wii'))
        self.assertTrue(is_game_file(Path('discs.m3u'), 'Wii'))
        self.assertFalse(is_game_file(Path('boot.dol'), 'Nintendo DS'))

    def test_scan_ps3_disc_prefers_single_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'Example game'
            usrdir = root / 'PS3_GAME' / 'USRDIR'
            usrdir.mkdir(parents=True)
            (root / 'PS3_DISC.SFB').touch()
            (root / 'PS3_GAME' / 'PARAM.SFO').touch()
            (usrdir / 'EBOOT.BIN').touch()
            (usrdir / 'unrelated.bin').touch()
            games = scan_folder(directory, 'PlayStation 3')
            self.assertEqual(len(games), 1)
            self.assertEqual(games[0]['name'], 'Example game')
            self.assertTrue(games[0]['path'].endswith('PS3_DISC.SFB'))
            self.assertEqual(game_name(usrdir / 'EBOOT.BIN', 'PlayStation 3'), 'Example game')

    def test_xbox_360_extensionless_packages_require_a_recognized_header(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for signature in (b'LIVE', b'PIRS', b'CON '):
                (root / (signature.decode().strip() + '_fixture')).write_bytes(signature + b'test')
            (root / 'other').write_bytes(b'nope')
            self.assertEqual(len(scan_folder(directory, 'Xbox 360')), 3)
            self.assertFalse(is_game_file(root / 'missing', 'Xbox 360'))
            self.assertFalse(is_game_file(root / 'other', 'Xbox 360'))
            self.assertFalse(is_game_file(root / 'LIVE_fixture', 'Xbox'))

    def test_large_in_memory_content_is_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'large.iso'
            with path.open('wb') as file:
                file.truncate(MAX_IN_MEMORY_CONTENT + 1)
            with self.assertRaisesRegex(RuntimeError, '512 MiB'):
                read_in_memory_content(path)

    def test_configuration_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data" / "config.json"
            data = {"games": [{"name": "A", "system": "Nintendo DS", "path": "/a"}], "commands": {}, "folders": [], "control_commands": {}, "core_profiles": {}, "active_cores": {}, "performance": {}, "input_bindings": {"keyboard": {"0": 3}, "controller": {"btn": {"0": 5}}}}
            save_config(data, path)
            self.assertEqual(load_config(path), data)

    def test_unknown_machine_does_not_claim_performance(self):
        self.assertIn("Unknown", recommendation({}))

    def test_old_config_gains_folders(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text('{"games": [], "commands": {}}')
            self.assertEqual(load_config(path)["folders"], [])
            self.assertEqual(load_config(path)["control_commands"], {})
            self.assertEqual(load_config(path)["core_profiles"], {})
            self.assertEqual(load_config(path)["active_cores"], {})
            self.assertEqual(load_config(path)["performance"], {})
            self.assertEqual(load_config(path)["input_bindings"], {})

    def test_performance_auto_and_invalid_values(self):
        self.assertEqual(performance_settings({})['three_ds_custom_textures'], 'disabled')
        self.assertEqual(performance_settings({'three_ds_custom_textures': 'enabled'})['three_ds_custom_textures'], 'enabled')
        self.assertEqual(performance_settings({'three_ds_custom_textures': 'unexpected'})['three_ds_custom_textures'], 'disabled')
        self.assertEqual(performance_settings({})['three_ds_resolution'], 'native')
        self.assertEqual(performance_settings({'three_ds_resolution': '2x'})['three_ds_resolution'], '2x')
        self.assertEqual(performance_settings({'three_ds_resolution': '99x'})['three_ds_resolution'], 'native')
        self.assertEqual(performance_settings({}, {"threads": 8})['ds_threads'], '2')
        self.assertEqual(performance_settings({}, {"threads": 2})['ds_threads'], 'default')
        settings = performance_settings({'renderer': 'invalid', 'scale': '99', 'ds_threads': '4'}, {'threads': 8})
        self.assertEqual(settings['renderer'], 'auto')
        self.assertEqual(settings['scale'], '2')
        self.assertEqual(settings['ds_threads'], '4')

    def test_cancel_scan_discards_results(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "game.nds").touch()
            cancel = threading.Event()
            cancel.set()
            with self.assertRaises(ScanCancelled):
                scan_folder(directory, "Nintendo DS", cancel)

if __name__ == "__main__":
    unittest.main()
