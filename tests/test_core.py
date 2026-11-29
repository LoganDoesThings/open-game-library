import tempfile
import unittest
import threading
from pathlib import Path
from emulator_frontend.core import ScanCancelled, load_config, performance_settings, recommendation, save_config, scan_folder


class CoreTests(unittest.TestCase):
    def test_scan_selects_system_files_recursively(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sub").mkdir()
            (root / "sub" / "A.NDS").touch()
            (root / "B.gba").touch()
            self.assertEqual([g["name"] for g in scan_folder(directory, "Nintendo DS")], ["A"])

    def test_configuration_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data" / "config.json"
            data = {"games": [{"name": "A", "system": "Nintendo DS", "path": "/a"}], "commands": {}, "folders": [], "control_commands": {}, "core_profiles": {}, "active_cores": {}, "performance": {}}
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

    def test_performance_auto_and_invalid_values(self):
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
