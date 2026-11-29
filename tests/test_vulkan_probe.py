import json
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from emulator_frontend.vulkan_probe import inspect_vulkan, version


class VulkanProbeTests(unittest.TestCase):
    def test_version_decoding(self):
        self.assertEqual(version((1 << 22) | (3 << 12) | 275), '1.3.275')

    @patch('emulator_frontend.vulkan_probe.sys.platform', 'linux')
    @patch('emulator_frontend.vulkan_probe.ctypes.util.find_library', return_value=None)
    def test_missing_loader_reports_unavailable(self, _find):
        result = inspect_vulkan()
        self.assertFalse(result['available'])
        self.assertEqual(result['devices'], [])
        self.assertIn('not found', result['message'])

    def test_isolated_probe_emits_json(self):
        result = subprocess.run([sys.executable, '-m', 'emulator_frontend.vulkan_probe'],
                                capture_output=True, text=True, timeout=20, env=os.environ.copy())
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertIsInstance(report['available'], bool)
        self.assertIsInstance(report['devices'], list)
        for device in report['devices']:
            self.assertTrue(device['name'])
            self.assertRegex(device['api'], r'^\d+\.\d+\.\d+$')


if __name__ == '__main__':
    unittest.main()
