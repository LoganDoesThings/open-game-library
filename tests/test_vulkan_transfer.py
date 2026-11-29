import unittest
from emulator_frontend.vulkan_transfer import select_memory_type


class VulkanTransferTests(unittest.TestCase):
    def test_selects_only_allowed_visible_coherent_memory(self):
        self.assertEqual(select_memory_type([0x6, 0x2, 0x6], 0b110, 0x6), 2)

    def test_missing_compatible_memory_fails(self):
        with self.assertRaisesRegex(RuntimeError, 'host-visible coherent'):
            select_memory_type([0x2, 0x6], 0b01, 0x6)


if __name__ == '__main__':
    unittest.main()
