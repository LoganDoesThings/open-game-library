import tempfile
import unittest
from pathlib import Path
from emulator_frontend.core import build_command, load_config, recommendation, save_config, scan_folder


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
            data = {"games": [{"name": "A", "system": "Nintendo DS", "path": "/a"}], "commands": {}}
            save_config(data, path)
            self.assertEqual(load_config(path), data)

    def test_unknown_machine_does_not_claim_performance(self):
        self.assertIn("Unknown", recommendation({}))

if __name__ == "__main__":
    unittest.main()
