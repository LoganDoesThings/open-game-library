import unittest

from emulator_frontend.opengl_host import _safe_framebuffer_size


class OpenGLHostTests(unittest.TestCase):
    def test_oversized_core_maximum_uses_base_dimensions(self):
        self.assertEqual(
            _safe_framebuffer_size(400, 480, 7200, 4800),
            (400, 480),
        )

    def test_reasonable_core_maximum_is_preserved(self):
        self.assertEqual(
            _safe_framebuffer_size(400, 480, 800, 960),
            (800, 960),
        )


if __name__ == "__main__":
    unittest.main()
