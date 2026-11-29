"""Experimental XValkyrie worker boundary; not enabled in the library UI.

The Windows bridge executes guest code in a separate process, not a sandbox.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from .core import data_dir

MAX_EXECUTABLE_SIZE = 256 * 1024 * 1024


def prepare_launch(game, bridge, root, *, platform=None):
    """Validate inputs and capability before constructing a shell-free command."""
    if (platform or sys.platform) != 'win32':
        raise ValueError('XValkyrie execution is Windows-only; this machine cannot run this backend.')
    game, bridge, root = Path(game).absolute(), Path(bridge).absolute(), Path(root).absolute()
    if not bridge.is_file():
        raise ValueError('The experimental XValkyrie bridge executable is not installed.')
    if not game.is_file() or game.suffix.lower() != '.exe':
        raise ValueError('Select an existing unpacked Xbox One .exe; XVC packages are not supported.')
    if game.stat().st_size > MAX_EXECUTABLE_SIZE:
        raise ValueError('The executable exceeds the 256 MiB upstream snapshot limit.')
    with game.open('rb') as file:
        if file.read(2) != b'MZ':
            raise ValueError('The selected file does not have a PE executable signature.')
    try:
        result = subprocess.run([str(bridge), 'capabilities'], capture_output=True, text=True,
                                timeout=10, check=True)
        capabilities = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise ValueError(f'Could not query the XValkyrie bridge: {exc}') from exc
    if not isinstance(capabilities, dict) or capabilities.get('protocol') != 1:
        raise ValueError('The XValkyrie bridge protocol is incompatible.')
    if capabilities.get('execution') is not True:
        raise ValueError('This bridge was built for inspection only; experimental execution is unavailable.')
    identity = hashlib.sha256(os.fsencode(str(game))).hexdigest()[:20]
    storage = root / 'xbox-one' / identity
    return {'command': [str(bridge), 'experimental-run', str(game), str(storage)],
            'storage': str(storage), 'experimental': True}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Experimental Xbox One backend test harness')
    parser.add_argument('--bridge', required=True, help='Built Savepoint XValkyrie bridge')
    parser.add_argument('--game', required=True, help='Unpacked Xbox One executable')
    parser.add_argument('--execute', action='store_true', help='Run guest code on Windows (not sandboxed)')
    args = parser.parse_args(argv)
    try:
        plan = prepare_launch(args.game, args.bridge, data_dir())
        if not args.execute:
            print(json.dumps({'ready_for_experimental_trial': True, 'storage': plan['storage']}))
            return 0
        Path(plan['storage']).mkdir(parents=True, exist_ok=True)
        print('Starting experimental Xbox One worker; guest code is not sandboxed.', flush=True)
        return subprocess.run(plan['command'], check=False).returncode
    except (OSError, ValueError) as exc:
        print(f'Xbox One backend unavailable: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
