#!/usr/bin/env python3
"""Collect Debian notices for native libraries in a built bundle."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess


SYSTEM_LIBRARY_ROOTS = (
    Path('/lib/x86_64-linux-gnu'),
    Path('/usr/lib/x86_64-linux-gnu'),
    # Some distro packages, including Ubuntu's Tk BLT extension, install
    # directly under /usr/lib instead of the multiarch directory.
    Path('/usr/lib'),
    Path('/lib'),
)


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.digest()


def package_owners(bundle_libraries, query_output, roots=SYSTEM_LIBRARY_ROOTS):
    candidates = {}
    for line in query_output.splitlines():
        if ': ' not in line:
            continue
        owners, raw_path = line.split(': ', 1)
        path = Path(raw_path)
        if not path.is_absolute() or not path.is_file():
            continue
        for root in roots:
            try:
                relative_path = path.relative_to(root)
            except ValueError:
                continue
            package_names = {
                owner.strip().split(':')[0]
                for owner in owners.split(',')
                if owner.strip()
            }
            if package_names:
                candidates.setdefault(path.name, []).append(
                    (len(relative_path.parts), path, package_names)
                )
            break

    packages = set()
    missing = set()
    hash_cache = {}
    for library in bundle_libraries:
        library_hash = sha256(library)
        matching = []
        for depth, source, owners in candidates.get(library.name, []):
            if source not in hash_cache:
                hash_cache[source] = sha256(source)
            if hash_cache[source] == library_hash:
                matching.append((depth, owners))
        if not matching:
            missing.add(library.name)
            continue
        nearest_depth = min(depth for depth, _ in matching)
        for depth, owners in matching:
            if depth == nearest_depth:
                packages.update(owners)
    return packages, missing


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('bundle', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)

    libraries = [
        path for path in args.bundle.rglob('*')
        if path.is_file() and '.so' in path.name and path.name.startswith('lib')
    ]
    packages = set()
    missing = {path.name for path in libraries}
    if libraries and shutil.which('dpkg-query'):
        result = subprocess.run(
            [
                'dpkg-query',
                '-S',
                *(f'*/{name}' for name in sorted({path.name for path in libraries})),
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        packages, missing = package_owners(libraries, result.stdout)

    for package in sorted(packages):
        notice = Path('/usr/share/doc') / package / 'copyright'
        if notice.is_file():
            shutil.copyfile(notice, args.destination / (package + '-copyright'))
        else:
            missing.add('copyright notice for ' + package)

    (args.destination / 'COLLECTION-INFO.txt').write_text(
        'Package notices matched to bundled native libraries by SHA-256 against '
        'Debian package-owned files.\n'
        'The following library names or notices could not be matched automatically:\n'
        + ('\n'.join(sorted(missing)) if missing else '(none)') + '\n',
        encoding='utf-8',
    )


if __name__ == '__main__':
    main()
