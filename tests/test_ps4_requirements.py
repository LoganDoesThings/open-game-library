import unittest
from unittest.mock import patch

from emulator_frontend.core_requirements import check_core_requirements, linux_avx2_available


class PS4RequirementsTests(unittest.TestCase):
    @patch('emulator_frontend.core_requirements.Path.read_text')
    def test_linux_flags_require_avx2_on_all_reported_processors(self, read):
        read.return_value = 'flags : sse avx2\nflags : sse avx2\n'
        self.assertIs(linux_avx2_available(), True)
        read.return_value = 'flags : sse avx2\nflags : sse\n'
        self.assertIs(linux_avx2_available(), False)
        read.return_value = 'processor : 0\n'
        self.assertIsNone(linux_avx2_available())
        read.side_effect = OSError('unavailable')
        self.assertIsNone(linux_avx2_available())

    @patch('emulator_frontend.core_requirements.sys.platform', 'linux')
    @patch('emulator_frontend.core_requirements.platform.machine', return_value='x86_64')
    @patch('emulator_frontend.core_requirements.linux_avx2_available')
    def test_only_known_core_is_blocked_when_avx2_is_missing(self, available, machine):
        available.return_value = False
        with self.assertRaisesRegex(RuntimeError, 'requires AVX2'):
            check_core_requirements('/cores/shadps4_libretro.so')
        check_core_requirements('/cores/other_libretro.so')
        for value in (True, None):
            available.return_value = value
            check_core_requirements('/cores/shadps4_libretro.so')
        available.return_value = False
        machine.return_value = 'aarch64'
        check_core_requirements('/cores/shadps4_libretro.so')
