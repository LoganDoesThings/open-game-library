import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from emulator_frontend.sdl_runtime import find_sdl2


class SDLRuntimeTests(unittest.TestCase):
    def test_finds_packaged_macos_sdl_name(self):
        with tempfile.TemporaryDirectory() as directory:
            library = Path(directory) / 'libSDL2-2.0.0.dylib'
            library.touch()
            with patch('emulator_frontend.sdl_runtime.sys._MEIPASS', directory, create=True):
                self.assertEqual(find_sdl2(), str(library))
