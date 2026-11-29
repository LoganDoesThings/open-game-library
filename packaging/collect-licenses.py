#!/usr/bin/env python3
"""Collect Debian package notices for native libraries in a built bundle."""
import argparse
from pathlib import Path
import shutil
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument('bundle', type=Path)
parser.add_argument('destination', type=Path)
args = parser.parse_args()
args.destination.mkdir(parents=True, exist_ok=True)
libs = {p.name for p in args.bundle.rglob('*') if p.is_file() and '.so' in p.name and p.name.startswith('lib')}
packages = set()
missing = set(libs)
if libs and shutil.which('dpkg-query'):
    result = subprocess.run(['dpkg-query', '-S', *(f'*/{name}' for name in sorted(libs))],
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
    for line in result.stdout.splitlines():
        if ': /' not in line:
            continue
        owners, path = line.split(': /', 1)
        name = Path(path).name
        if name not in libs or '/i386-' in '/' + path:
            continue
        missing.discard(name)
        packages.update(owner.strip().split(':')[0] for owner in owners.split(','))
for package in sorted(packages):
    notice = Path('/usr/share/doc') / package / 'copyright'
    if notice.is_file():
        shutil.copyfile(notice, args.destination / (package + '-copyright'))
    else:
        missing.add('copyright notice for ' + package)
(args.destination / 'COLLECTION-INFO.txt').write_text(
    'Package notices collected from the build system for bundled native libraries.\n'
    'The following library names or notices could not be matched automatically:\n' +
    ('\n'.join(sorted(missing)) if missing else '(none)') + '\n', encoding='utf-8')
