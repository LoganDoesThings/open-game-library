import json
import subprocess
import sys
import unittest
from unittest.mock import patch
from emulator_frontend.vulkan_queue import run_queue_test, _check


class VulkanQueueTests(unittest.TestCase):
    @patch('emulator_frontend.vulkan_queue.sys.platform', 'linux')
    @patch('emulator_frontend.vulkan_queue.ctypes.util.find_library', return_value=None)
    def test_missing_loader(self, _find):
        self.assertFalse(run_queue_test()['success'])

    def test_error_codes_are_reported(self):
        with self.assertRaisesRegex(RuntimeError, 'result -4'):
            _check(-4, 'Device creation')

    def test_subprocess_reports_queue_outcome(self):
        result = subprocess.run([sys.executable, '-m', 'emulator_frontend.vulkan_queue'],
                                capture_output=True, text=True, timeout=25)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertIsInstance(report['success'], bool)
        self.assertTrue(report['message'])
        if report['success']:
            self.assertTrue(report['device'])
            self.assertIn('readback verified', report['message'])
            self.assertEqual(report['bytes_verified'], 64)


if __name__ == '__main__':
    unittest.main()
