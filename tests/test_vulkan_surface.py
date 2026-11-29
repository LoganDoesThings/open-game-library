import json
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from emulator_frontend.vulkan_surface import run_surface_test
from emulator_frontend.vulkan_present import SurfaceCapabilities, Extent2D, choose_extent


class VulkanSurfaceTests(unittest.TestCase):
    @patch('emulator_frontend.vulkan_surface.find_sdl2', return_value=None)
    def test_missing_sdl_is_reported(self, _find):
        report = run_surface_test()
        self.assertFalse(report['success'])
        self.assertIn('SDL2', report['message'])

    def test_dummy_video_failure_is_reported_by_worker(self):
        env = os.environ.copy()
        env['SDL_VIDEODRIVER'] = 'dummy'
        proc = subprocess.run([sys.executable, '-m', 'emulator_frontend.vulkan_surface'],
                              capture_output=True, text=True, timeout=20, env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertFalse(report['success'])
        self.assertTrue(report['message'])

    def test_worker_reports_surface_result(self):
        proc = subprocess.run([sys.executable, '-m', 'emulator_frontend.vulkan_surface'],
                              capture_output=True, text=True, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertIsInstance(report['success'], bool)
        self.assertTrue(report['message'])
        if report['success']:
            self.assertTrue(any(item['queue_families'] for item in report['devices']))

    def test_swapchain_extent_obeys_surface_bounds(self):
        caps = SurfaceCapabilities()
        caps.currentExtent = Extent2D(0xffffffff, 0xffffffff)
        caps.minImageExtent = Extent2D(80, 20)
        caps.maxImageExtent = Extent2D(100, 50)
        extent = choose_extent(caps)
        self.assertEqual((extent.width, extent.height), (80, 50))
        caps.currentExtent = Extent2D(320, 240)
        extent = choose_extent(caps)
        self.assertEqual((extent.width, extent.height), (320, 240))

    def test_present_worker_reports_result(self):
        proc = subprocess.run([sys.executable, 'launcher.py', '--vulkan-present-test'],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertIsInstance(report['success'], bool)
        if report['success']:
            self.assertGreater(report['frame']['width'], 0)
            self.assertGreater(report['frame']['height'], 0)
            self.assertTrue(report['frame']['source_image_blitted'])
            self.assertIsInstance(report['frame']['swapchain_pixels_verified'], bool)
            self.assertIn('submitted', report['message'])
        else:
            self.assertTrue(report['message'])


if __name__ == '__main__':
    unittest.main()
