"""Bounded, local inspection of modern-console files; this does not run games."""
from pathlib import Path
import subprocess
import sys

from .core import data_dir

SELF_MAGIC = (b'\x4f\x15\x3d\x1d', b'\x54\x14\xf5\xee')


def inspect_game(system, path):
    path = Path(path)
    if system not in {'PlayStation 5', 'Xbox One'}:
        raise ValueError('Inspection is currently available for PlayStation 5 and Xbox One entries.')
    if not path.is_file():
        raise ValueError('The selected game file no longer exists.')
    with path.open('rb') as source:
        prefix = source.read(4096)
    result = [f'System: {system}', f'File: {path.name}', f'Size: {path.stat().st_size:,} bytes', '']
    if system == 'Xbox One':
        if path.name.casefold() in {'appxmanifest.xml', 'microsoftgame.config'}:
            result.append('Unpacked title manifest selected; its executable needs upstream inspection.')
        elif prefix.startswith(b'MZ'):
            result.append('Windows PE signature found; the target and playability are not established.')
        elif len(prefix) < 0x208:
            result.append('File is too short to contain an XVD signature.')
        elif prefix[0x200:0x208] != b'msft-xvd':
            result.append('XVD signature not found. The file format is unrecognized.')
        elif len(prefix) < 4096:
            result.append('XVD signature found, but the header is truncated.')
        else:
            flags = int.from_bytes(prefix[0x208:0x20c], 'little')
            version = int.from_bytes(prefix[0x20c:0x210], 'little')
            result.extend(['XVD container signature found (header only).', f'Header format version: {version}',
                           'Data encryption flag: ' + ('disabled' if flags & 2 else 'enabled'),
                           'Signature and integrity have not been verified.'])
        bridge = data_dir() / 'tools' / ('savepoint-xvalkyrie-bridge.exe' if sys.platform == 'win32' else 'savepoint-xvalkyrie-bridge')
        if bridge.is_file():
            try:
                trial = subprocess.run([str(bridge), 'inspect', str(path)], capture_output=True, text=True, timeout=15, errors='replace')
                detail = (trial.stdout if trial.returncode == 0 else trial.stderr).strip()[:4000]
                result.append(detail or 'XValkyrie preflight returned no details.')
            except (OSError, subprocess.TimeoutExpired) as exc:
                result.append(f'XValkyrie preflight could not finish: {exc}')
        elif prefix.startswith(b'MZ') or path.name.casefold() in {'appxmanifest.xml', 'microsoftgame.config'}:
            result.append('Optional XValkyrie preflight bridge is not installed; see docs/xvalkyrie-bridge.md.')
        result.append('Xbox One emulation and XVC package opening are not integrated.')
    else:
        if prefix[:4] in SELF_MAGIC:
            result.append('SELF signature found; this alone does not identify a PS5 game.')
            adapter = data_dir() / 'tools' / ('savepoint-rps5e-inspector.exe' if sys.platform == 'win32' else 'savepoint-rps5e-inspector')
            if not adapter.is_file():
                result.append('RPS5E header inspector is not installed. See docs/modern-console-inspection.md.')
            else:
                try:
                    run = subprocess.run([str(adapter), str(path)], capture_output=True, text=True, timeout=10, errors='replace')
                    result.append((run.stdout if run.returncode == 0 else run.stderr).strip()[:4000] or 'Inspector returned no details.')
                except (OSError, subprocess.TimeoutExpired) as exc:
                    result.append(f'Inspector could not finish: {exc}')
        elif prefix.startswith(b'\x7fELF'):
            result.append('ELF signature found; this does not confirm console, compatibility, or playability.')
        else:
            result.append('No supported SELF or ELF signature found. Package contents are not opened.')
        result.append('PS5 emulation and package decryption are not integrated.')
    return '\n'.join(result)
