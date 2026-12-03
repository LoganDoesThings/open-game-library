"""Import a user-prepared Wii SD image into a game's isolated save folder."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import subprocess
import re


def wii_sd_path(root, game):
    identity = hashlib.sha256(os.fsencode(str(Path(game).absolute()))).hexdigest()[:20]
    base = (Path(root) / 'saves').resolve()
    dest = base / identity / 'User' / 'Load' / 'WiiSD.raw'
    if not dest.resolve().is_relative_to(base):
        raise ValueError('Wii SD destination is outside the save directory.')
    return dest


def import_wii_sd(root, game, source):
    source = Path(source)
    if not Path(game).is_file() or not source.is_file():
        raise ValueError('Choose an existing game and SD image.')
    with source.open('rb') as image:
        header = image.read(512)
    if len(header) < 512 or header[510:512] != b'\x55\xaa':
        raise ValueError('The SD image does not have a recognized boot-sector signature.')
    destination = wii_sd_path(root, game)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination = wii_sd_path(root, game)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('The game already has an SD image; it was not replaced.')
    temporary = None
    try:
        with source.open('rb') as src, tempfile.NamedTemporaryFile(prefix='.savepoint-sd-', dir=destination.parent, delete=False) as dst:
            temporary = Path(dst.name)
            shutil.copyfileobj(src, dst, 1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        os.link(temporary, destination)
        return destination
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def create_homebrew_sd(root, game):
    """Create a new image containing the selected boot.dol's app folder."""
    game = Path(game).absolute()
    if not game.is_file() or game.name.lower() not in ('boot.dol', 'boot.elf'):
        raise ValueError('Select a Wii homebrew boot.dol or boot.elf inside its app folder.')
    folder = game.parent
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', folder.name):
        raise ValueError('The homebrew folder name must use letters, numbers, underscores or hyphens.')
    total = 0
    for directory, dirs, files in os.walk(folder, followlinks=False):
        for name in dirs + files:
            item = Path(directory) / name
            if item.is_symlink() or (not item.is_file() and not item.is_dir()):
                raise ValueError('Homebrew folders containing links or special files are not supported.')
            if item.is_file():
                total += item.stat().st_size
    if total > 96 * 1024 * 1024:
        raise ValueError('This homebrew folder is too large for the 128 MiB SD image.')
    programs = [shutil.which(name) for name in ('mformat', 'mmd', 'mcopy')]
    if not all(programs):
        raise ValueError('Wii SD creation requires mtools (mformat, mmd and mcopy) installed on this computer.')
    destination = wii_sd_path(root, game)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination = wii_sd_path(root, game)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('The game already has an SD image; it was not replaced.')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix='.savepoint-sd-', dir=destination.parent, delete=False) as out:
            temporary = Path(out.name)
            out.truncate(128 * 1024 * 1024)
        for args in ([programs[0], '-i', str(temporary), '-v', 'SAVEPOINT', '::'],
                     [programs[1], '-i', str(temporary), '::/apps'],
                     [programs[2], '-s', '-i', str(temporary), str(folder), '::/apps/']):
            try:
                subprocess.run(args, check=True, capture_output=True, text=True, timeout=120)
            except (subprocess.SubprocessError, OSError) as exc:
                raise ValueError('Could not prepare the Wii SD image with mtools: ' + str(exc)) from exc
        with temporary.open('r+b') as image:
            os.fsync(image.fileno())
        os.link(temporary, destination)
        return destination
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
