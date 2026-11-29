import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from emulator_frontend.modern_inspection import inspect_game


class ModernInspectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.game = self.root / 'test.xvc'

    def test_xvd_header_and_truncated_files(self):
        data = bytearray(4096)
        data[0x200:0x208] = b'msft-xvd'
        struct.pack_into('<II', data, 0x208, 2, 7)
        self.game.write_bytes(data)
        report = inspect_game('Xbox One', self.game)
        self.assertIn('Header format version: 7', report)
        self.assertIn('Data encryption flag: disabled', report)
        self.assertIn('not integrated', report)
        self.game.write_bytes(data[:0x208])
        self.assertIn('truncated', inspect_game('Xbox One', self.game))
        self.game.write_bytes(b'bad')
        self.assertIn('too short', inspect_game('Xbox One', self.game))

    def test_real_rps5e_adapter_on_synthetic_self(self):
        adapter = Path(__file__).resolve().parents[1] / 'integrations/rps5e-inspector/target/release/savepoint-rps5e-inspector'
        if not adapter.is_file():
            self.skipTest('build optional RPS5E adapter to exercise upstream parser')
        tools = self.root / 'tools'
        tools.mkdir()
        (tools / adapter.name).symlink_to(adapter)
        # Minimal synthetic signed SELF containing an empty ELF64 header.
        data = bytearray(96)
        data[:12] = bytes.fromhex('5414f5ee1001013201030010')
        data[32:36] = b'\x7fELF'
        struct.pack_into('<H', data, 48, 0xfe10)
        self.game.write_bytes(data)
        with patch('emulator_frontend.modern_inspection.data_dir', return_value=self.root):
            report = inspect_game('PlayStation 5', self.game)
        self.assertIn('SELF headers parsed by RPS5E ps5elf', report)
        self.assertIn('Signed form: yes', report)
        self.assertIn('not integrated', report)
        self.game.write_bytes(b'\x54\x14\xf5\xee')
        with patch('emulator_frontend.modern_inspection.data_dir', return_value=self.root):
            self.assertIn('Could not parse', inspect_game('PlayStation 5', self.game))

    def test_xbox_one_xvalkyrie_preflight_when_built(self):
        bridge_path = os.environ.get('SAVEPOINT_XV_BRIDGE')
        if not bridge_path:
            self.skipTest('Set SAVEPOINT_XV_BRIDGE to exercise upstream XValkyrie')
        bridge = Path(bridge_path)
        if not bridge.is_file():
            self.skipTest('Optional XValkyrie bridge is not built')
        tools = self.root / 'tools'
        tools.mkdir()
        (tools / bridge.name).symlink_to(bridge)
        self.game.write_bytes(b'MZnot a real PE')
        with patch('emulator_frontend.modern_inspection.data_dir', return_value=self.root):
            report = inspect_game('Xbox One', self.game)
        self.assertIn('XValkyrie preflight status: invalid image', report)
        self.assertIn('Xbox One emulation', report)
        data = bytearray(4096)
        data[0x200:0x208] = b'msft-xvd'
        self.game.write_bytes(data)
        with patch('emulator_frontend.modern_inspection.data_dir', return_value=self.root):
            report = inspect_game('Xbox One', self.game)
        self.assertIn('XValkyrie preflight status: package unsupported', report)
        manifest = self.root / 'AppxManifest.xml'
        manifest.write_text('<Package><Identity Name="Sample"/><Applications><Application Id="Test" Executable="game.exe"/></Applications></Package>')
        (self.root / 'game.exe').write_bytes(b'MZnot a real PE')
        with patch('emulator_frontend.modern_inspection.data_dir', return_value=self.root):
            report = inspect_game('Xbox One', manifest)
        self.assertIn('Unpacked title manifest selected', report)
        self.assertIn('executable game.exe', report)
        self.assertIn('XValkyrie preflight status: invalid image', report)
        # A manifest may not point through a symlink to a file outside its title folder.
        title = self.root / 'nested-title'
        title.mkdir()
        (title / 'escape.exe').symlink_to(self.root / 'game.exe')
        escaped = title / 'AppxManifest.xml'
        escaped.write_text('<Package><Identity Name="Sample"/><Applications><Application Id="Test" Executable="escape.exe"/></Applications></Package>')
        with patch('emulator_frontend.modern_inspection.data_dir', return_value=self.root):
            report = inspect_game('Xbox One', escaped)
        self.assertIn('Refusing an executable outside the title directory', report)

    def test_missing_adapter_and_unsupported_system(self):
        self.game.write_bytes(b'\x4f\x15\x3d\x1d')
        with patch('emulator_frontend.modern_inspection.data_dir', return_value=self.root):
            self.assertIn('not installed', inspect_game('PlayStation 5', self.game))
        with self.assertRaises(ValueError):
            inspect_game('Wii', self.game)
