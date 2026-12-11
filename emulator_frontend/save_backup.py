"""Create verified save copies and recover them to new directories.

These operations deliberately never replace a live save folder. They are not
an atomic snapshot of a running core; close the game before copying.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile


class SaveBackupError(ValueError):
    """The save data or backup cannot be copied safely."""


def _tree(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise SaveBackupError('Select an existing directory that is not a symbolic link.')
    base = root.resolve()
    files, directories = [], []
    def visit(directory):
        with os.scandir(directory) as entries:
            for entry in sorted(entries, key=lambda item: item.name):
                path = Path(entry.path)
                if entry.is_symlink() or not path.resolve().is_relative_to(base):
                    raise SaveBackupError('Symbolic links or paths outside the selected folder are not supported.')
                relative = path.relative_to(root).as_posix()
                if entry.is_dir(follow_symlinks=False):
                    directories.append(relative)
                    visit(path)
                elif entry.is_file(follow_symlinks=False):
                    files.append(relative)
                else:
                    raise SaveBackupError('Special files are not supported in a save backup.')
    visit(root)
    return directories, files


def _copy_file(source, destination, expected=None):
    source, destination = Path(source), Path(destination)
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
    before_path = source.lstat()
    if not stat.S_ISREG(before_path.st_mode):
        raise SaveBackupError('Save data must contain regular files only.')
    fd = os.open(source, flags)
    with os.fdopen(fd, 'rb') as src:
        before = os.fstat(src.fileno())
        if not stat.S_ISREG(before.st_mode) or (before.st_dev, before.st_ino) != (before_path.st_dev, before_path.st_ino):
            raise SaveBackupError('A save file changed while being opened.')
        digest, size = hashlib.sha256(), 0
        with destination.open('xb') as dst:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                dst.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        after = os.fstat(src.fileno())
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or size != before.st_size:
            raise SaveBackupError('A save file changed during copying. Close the game and try again.')
    result = {'size': size, 'sha256': digest.hexdigest()}
    if expected is not None and result != expected:
        raise SaveBackupError('A backup file failed its size or checksum check.')
    return result


def _verify_copy(path, expected):
    """Read a regular file without following a final symlink and check its hash."""
    path = Path(path)
    before_path = path.lstat()
    if not stat.S_ISREG(before_path.st_mode):
        raise SaveBackupError('A file to verify is not a regular file.')
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(path, flags)
    digest, size = hashlib.sha256(), 0
    with os.fdopen(fd, 'rb') as src:
        before = os.fstat(src.fileno())
        if not stat.S_ISREG(before.st_mode) or (before.st_dev, before.st_ino) != (before_path.st_dev, before_path.st_ino):
            raise SaveBackupError('A file changed while being opened for verification.')
        while True:
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
        after = os.fstat(src.fileno())
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise SaveBackupError('A file changed while being verified.')
    if {'size': size, 'sha256': digest.hexdigest()} != expected:
        raise SaveBackupError('A file failed its size or checksum check.')


def _new_folder(parent, source, prefix):
    parent = Path(parent)
    if not parent.is_dir():
        raise SaveBackupError('Choose an existing destination folder.')
    if parent.resolve().is_relative_to(Path(source).resolve()):
        raise SaveBackupError('Choose a destination outside the folder being copied.')
    return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))


def create_backup(source, destination_parent):
    """Create a uniquely named directory with save files and SHA-256 manifest."""
    source = Path(source)
    directories, files = _tree(source)
    destination = _new_folder(destination_parent, source, 'Savepoint-backup-')
    marker = destination / 'INCOMPLETE.txt'
    marker.write_text('This backup is incomplete; do not use it for recovery.\n', encoding='utf-8')
    data = destination / 'data'
    data.mkdir()
    for relative in directories:
        (data / relative).mkdir(parents=True, exist_ok=True)
    manifest = {'format': 1, 'directories': directories, 'files': {}}
    for relative in files:
        manifest['files'][relative] = _copy_file(source / relative, data / relative)
        _verify_copy(data / relative, manifest['files'][relative])
    if _tree(source) != (directories, files):
        raise SaveBackupError('The save folder changed during copying. Close the game and try again.')
    for relative in files:
        _verify_copy(source / relative, manifest['files'][relative])
    (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    marker.unlink()
    return destination


def recover_backup(backup, destination_parent):
    """Verify and copy a backup into a new folder, never a live save folder."""
    backup = Path(backup)
    if backup.is_symlink() or not backup.is_dir() or (backup / 'INCOMPLETE.txt').exists() or (backup / 'INCOMPLETE.txt').is_symlink():
        raise SaveBackupError('The selected backup is missing or incomplete.')
    manifest_path = backup / 'manifest.json'
    if manifest_path.is_symlink() or not manifest_path.is_file() or manifest_path.stat().st_size > 10_000_000:
        raise SaveBackupError('The backup manifest is missing or invalid.')
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise SaveBackupError('The backup manifest could not be read.') from exc
    if not isinstance(manifest, dict) or manifest.get('format') != 1 or not isinstance(manifest.get('directories'), list) or not isinstance(manifest.get('files'), dict):
        raise SaveBackupError('The backup manifest has an unsupported format.')
    data = backup / 'data'
    directories, files = _tree(data)
    if directories != manifest['directories'] or sorted(files) != sorted(manifest['files']):
        raise SaveBackupError('The backup contents do not match the manifest.')
    destination = _new_folder(destination_parent, backup, 'Savepoint-recovered-')
    marker = destination / 'INCOMPLETE.txt'
    marker.write_text('Recovery is incomplete; do not use this folder.\n', encoding='utf-8')
    recovered_data = destination / 'data'
    recovered_data.mkdir()
    for relative in directories:
        (recovered_data / relative).mkdir(parents=True, exist_ok=True)
    for relative in files:
        _copy_file(data / relative, recovered_data / relative, manifest['files'][relative])
        _verify_copy(recovered_data / relative, manifest['files'][relative])
    marker.unlink()
    return recovered_data
