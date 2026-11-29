import tempfile
import unittest
import threading
from pathlib import Path
from unittest.mock import patch
from emulator_frontend.core import ScanCancelled, build_command, command_for_game, discover_emulator, load_config, recommendation, retroarch_command, save_config, scan_folder


class CoreTests(unittest.TestCase):
    def test_scan_selects_system_files_recursively(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sub").mkdir()
            (root / "sub" / "A.NDS").touch()
            (root / "B.gba").touch()
            self.assertEqual([g["name"] for g in scan_folder(directory, "Nintendo DS")], ["A"])

    def test_command_handles_spaces_without_shell(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory) / "A game.nds"
            game.touch()
            self.assertEqual(build_command('python3 -m example {game}', str(game))[-1], str(game))
            with self.assertRaises(ValueError):
                build_command('python3 --game={game}', str(game))

    def test_configuration_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data" / "config.json"
            data = {"games": [{"name": "A", "system": "Nintendo DS", "path": "/a"}], "commands": {}, "folders": [], "control_commands": {}, "core_profiles": {}, "active_cores": {}}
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

    def test_cancel_scan_discards_results(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "game.nds").touch()
            cancel = threading.Event()
            cancel.set()
            with self.assertRaises(ScanCancelled):
                scan_folder(directory, "Nintendo DS", cancel)

    def test_discovery_uses_known_program_and_no_shell(self):
        with patch("emulator_frontend.core.shutil.which", return_value="/opt/my emulators/dolphin-emu"):
            result = discover_emulator("Wii")
            self.assertIn("dolphin-emu", result)
            self.assertTrue(result.endswith("-e {game}"))
            self.assertIsNone(discover_emulator("Nintendo DS"))

    def test_retroarch_setup_preserves_paths_with_spaces(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "Retro Arch"
            core = Path(directory) / "Core File.so"
            game = Path(directory) / "Game File.nds"
            for path in (executable, core, game):
                path.touch()
            command = retroarch_command(str(executable), str(core))
            self.assertEqual(build_command(command, str(game)), [str(executable), "-L", str(core), str(game)])
            with self.assertRaises(ValueError):
                retroarch_command(str(executable), str(core) + '.missing')

    def test_game_command_overrides_system_and_falls_back(self):
        defaults = {"Wii": "default {game}"}
        game = {"system": "Wii", "command": "specific {game}"}
        self.assertEqual(command_for_game(game, defaults), "specific {game}")
        game["command"] = "  "
        self.assertEqual(command_for_game(game, defaults), "default {game}")
        del game["command"]
        self.assertEqual(command_for_game(game, defaults), "default {game}")

    def test_selected_core_priority_and_unavailable_core(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "retroarch"
            first = Path(directory) / "first.so"
            second = Path(directory) / "second.so"
            gamefile = Path(directory) / "game.nds"
            for path in (executable, first, second, gamefile):
                path.touch()
            profiles = {"Nintendo DS": [{"executable": str(executable), "core": str(first)}, {"executable": str(executable), "core": str(second)}]}
            game = {"system": "Nintendo DS", "path": str(gamefile)}
            active = {"Nintendo DS": str(first)}
            defaults = {"Nintendo DS": "default {game}"}
            self.assertEqual(build_command(command_for_game(game, defaults, profiles, active), str(gamefile))[2], str(first))
            active["Nintendo DS"] = str(second)
            self.assertEqual(build_command(command_for_game(game, defaults, profiles, active), str(gamefile))[2], str(second))
            game["command"] = "custom {game}"
            self.assertEqual(command_for_game(game, defaults, profiles, active), "custom {game}")
            game["command"] = ""
            second.unlink()
            with self.assertRaises(ValueError):
                command_for_game(game, defaults, profiles, active)

if __name__ == "__main__":
    unittest.main()
