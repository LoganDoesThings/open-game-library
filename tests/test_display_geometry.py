import unittest
from emulator_frontend.display_geometry import fitted_rect, pointer_position


class DisplayGeometryTests(unittest.TestCase):
    def test_stacked_screens_fit_a_wide_window(self):
        self.assertEqual(fitted_rect(1000, 600, 400, 480), (250, 0, 500, 600))
        self.assertEqual(pointer_position(0, 300, 1000, 600, 400, 480)[2], False)
        x, y, inside = pointer_position(500, 450, 1000, 600, 400, 480)
        self.assertTrue(inside)
        self.assertLess(abs(x), 100)
        self.assertGreater(y, 15000)

    def test_side_by_side_and_bounds(self):
        self.assertEqual(fitted_rect(600, 600, 640, 240), (0, 187, 600, 225))
        self.assertEqual(pointer_position(0, 187, 600, 600, 640, 240), (-32767, -32767, True))
        self.assertEqual(pointer_position(599, 411, 600, 600, 640, 240), (32767, 32767, True))
        self.assertFalse(pointer_position(300, 412, 600, 600, 640, 240)[2])
        self.assertEqual(fitted_rect(0, 600, 400, 480), (0, 0, 0, 0))
